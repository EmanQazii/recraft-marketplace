#!/bin/sh
# Restore from a nightly backup (task 7.6). Run on the server from anywhere:
#
#   deploy/backup/restore.sh list                  backups on hand, newest first
#   deploy/backup/restore.sh check [FILE]          restore drill: load FILE (default newest) into a
#                                                  scratch database, check it, drop it. Live data
#                                                  is not touched.
#   deploy/backup/restore.sh database FILE         replace the live database with FILE.
#                                                  Stops the API while it runs.
#   deploy/backup/restore.sh media FILE            replace the uploads volume with a media-*.tar.gz
#
# FILE is a name from `list`, e.g. recraft-20261129T030000.dump.
set -eu

cd "$(dirname "$0")/.."
dc() { docker compose "$@"; }
psql_db() { dc exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -qtA -U "$POSTGRES_USER" "$@"' psql "$@"; }

newest() { dc exec -T backup sh -c "ls -1 /backups | grep '^$1-' | sort -r | head -n 1"; }

need_file() {
    [ -n "${1:-}" ] || { echo "No backup file given and none found. See: $0 list" >&2; exit 2; }
    case "$1" in */*) echo "Give the file name only, as shown by: $0 list" >&2; exit 2 ;; esac
    dc exec -T backup test -f "/backups/$1" || { echo "No such backup: $1" >&2; exit 2; }
}

counts() {  # counts <database>: "table rows" for every table in public, sorted
    psql_db -d "$1" -c "
        SELECT format('%s %s', table_name,
               (xpath('/row/n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I', table_name), false, true, '')))[1]::text)
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE' AND table_name <> 'spatial_ref_sys'
        ORDER BY table_name"
}

case "${1:-}" in
list)
    dc exec -T backup sh -c 'ls -1sh /backups | grep -v "^total" | sort -k2 -r'
    ;;

check)
    file=${2:-$(newest recraft)}
    need_file "$file"
    scratch=recraft_restore_check
    live=$(dc exec -T db sh -c 'echo "$POSTGRES_DB"')
    echo "Restore drill: $file -> scratch database $scratch"
    psql_db -d postgres -c "DROP DATABASE IF EXISTS $scratch" -c "CREATE DATABASE $scratch"
    trap 'psql_db -d postgres -c "DROP DATABASE IF EXISTS '"$scratch"'" >/dev/null' EXIT
    dc exec -T db sh -c "pg_restore -U \"\$POSTGRES_USER\" -d $scratch --no-owner --exit-on-error /backups/$file"

    version=$(psql_db -d "$scratch" -c "SELECT version_num FROM alembic_version")
    psql_db -d "$scratch" -c "SELECT PostGIS_Version()" > /dev/null
    [ -n "$version" ] || { echo "FAILED: restored database has no alembic version" >&2; exit 1; }

    echo "Migration $version, PostGIS works. Rows (backup vs live now):"
    { counts "$scratch" | sed 's/^/B /'; counts "$live" | sed 's/^/L /'; } | awk '
        $1 == "B" { b[$2] = $3; seen[$2] = 1 }
        $1 == "L" { l[$2] = $3; seen[$2] = 1 }
        END { for (t in seen) printf "  %-32s %10s %10s\n", t, (t in b ? b[t] : "-"), (t in l ? l[t] : "-") }' | sort
    echo "OK: $file restores cleanly."
    ;;

database)
    need_file "${2:-}"
    echo "This replaces the live database with $2. The API is stopped while it runs."
    if [ "${RESTORE_YES:-}" != "1" ]; then
        printf 'Type "restore" to continue: '
        read -r answer
        [ "$answer" = "restore" ] || { echo "Cancelled."; exit 1; }
    fi
    dc stop api
    trap 'dc start api' EXIT
    dc exec -T db sh -c "pg_restore -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" --clean --if-exists --no-owner --exit-on-error /backups/$2"
    echo "Restored $2. Starting the API (it runs any newer migrations on start)."
    ;;

media)
    need_file "${2:-}"
    case "$2" in media-*.tar.gz) ;; *) echo "Not a media backup: $2" >&2; exit 2 ;; esac
    dc stop api
    trap 'dc start api' EXIT
    dc run --rm --no-deps --entrypoint sh backup -c \
        "find /media -mindepth 1 -delete && tar -xzf /backups/$2 -C /media"
    echo "Restored uploads from $2."
    ;;

*)
    sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
