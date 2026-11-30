#!/bin/sh
# Nightly backups (task 7.6). Runs inside the `backup` service of deploy/docker-compose.yml.
#
#   backup.sh          loop: one backup every day at BACKUP_AT (server time zone TZ)
#   backup.sh once     one backup now, then exit
#
# Each run writes into /backups:
#   recraft-<stamp>.dump        pg_dump custom format (restore with deploy/backup/restore.sh)
#   media-<stamp>.tar.gz        the uploads volume, when STORAGE_BACKEND=local
# A dump is written under a temporary name and renamed only after pg_restore can read it,
# so a half-written file never looks like a good backup. Only the newest BACKUP_KEEP of each
# kind are kept.
set -eu

: "${PGHOST:=db}" "${PGUSER:?}" "${PGDATABASE:?}" "${PGPASSWORD:?}"
export PGHOST PGUSER PGDATABASE PGPASSWORD
BACKUP_DIR=${BACKUP_DIR:-/backups}
BACKUP_KEEP=${BACKUP_KEEP:-14}
BACKUP_AT=${BACKUP_AT:-03:00}
MEDIA_DIR=${MEDIA_DIR:-/media}

log() { echo "$(date '+%F %T') backup: $*"; }

prune() {  # prune <prefix>: keep the newest BACKUP_KEEP files starting with <prefix>
    ls -1 "$BACKUP_DIR" | grep "^$1-" | sort -r | tail -n +"$((BACKUP_KEEP + 1))" | while read -r old; do
        rm -f "$BACKUP_DIR/$old" && log "removed old $old"
    done
}

run_once() {
    stamp=$(date +%Y%m%dT%H%M%S)
    mkdir -p "$BACKUP_DIR"
    dump="$BACKUP_DIR/recraft-$stamp.dump"

    pg_dump -Fc --no-owner -f "$dump.partial"
    pg_restore --list "$dump.partial" > /dev/null   # fails on a truncated or corrupt dump
    mv "$dump.partial" "$dump"
    log "wrote $(basename "$dump") ($(du -h "$dump" | cut -f1))"

    if [ -d "$MEDIA_DIR" ] && [ -n "$(ls -A "$MEDIA_DIR" 2>/dev/null)" ]; then
        tar -czf "$BACKUP_DIR/media-$stamp.tar.gz.partial" -C "$MEDIA_DIR" .
        mv "$BACKUP_DIR/media-$stamp.tar.gz.partial" "$BACKUP_DIR/media-$stamp.tar.gz"
        log "wrote media-$stamp.tar.gz"
    fi

    rm -f "$BACKUP_DIR"/*.partial
    prune recraft
    prune media
}

seconds_until() {  # seconds from now until the next HH:MM
    now=$(date +%s)
    next=$(date -d "today $1" +%s)
    [ "$next" -gt "$now" ] || next=$(date -d "tomorrow $1" +%s)
    echo $((next - now))
}

if [ "${1:-}" = "once" ]; then
    run_once
    exit 0
fi

log "daily at $BACKUP_AT ($(date +%Z)), keeping $BACKUP_KEEP"
while true; do
    sleep "$(seconds_until "$BACKUP_AT")"
    # A failed night is logged and retried the next night; the container keeps running.
    run_once || log "FAILED, see the lines above"
done
