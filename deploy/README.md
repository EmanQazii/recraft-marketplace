# Deploying the ReCraft API (task 2.9)

One server runs PostGIS, the API, the admin dashboard and Caddy in front (plus the nightly
backup container). Migrations run each time the API starts. The exit check is that `/docs`
loads on the server URL.

## What you need

- A Linux server (Ubuntu 22.04 or 24.04; 1 vCPU and 2 GB RAM are enough) with ports 80 and
  443 open, and 8080 for the admin dashboard on the server IP.
- Docker Engine with the Compose plugin: https://docs.docker.com/engine/install/ubuntu/
- Optional: a domain whose DNS A record points at the server, for HTTPS.

## First deployment

```bash
git clone <repo-url> recraft && cd recraft/deploy
cp .env.example .env
nano .env        # set POSTGRES_PASSWORD, JWT_SECRET_KEY, MEDIA_BASE_URL, CORS_ORIGINS
docker compose up -d --build
docker compose logs -f api    # wait for "Uvicorn running on http://0.0.0.0:8000"
```

Then open `http://SERVER_IP/docs` and `http://SERVER_IP/api/v1/health`.

Create the first admin:

```bash
docker compose exec -it api python -m scripts.create_admin admin@example.com --create \
    --full-name "ReCraft Admin" --phone 03001234567     # asks for the password
```

Then sign in to the admin dashboard at `http://SERVER_IP:8080` with that account.

Templates in `backend/templates/` load on every start. A reload keeps the publish status
the admin set. To load demo data (8 sellers, 100 listings, 6 craftsmen, 10 products, all
labelled as seeded), run the command below. A production run needs its own `SEED_PASSWORD`.
Each run replaces the earlier seed data.

```bash
docker compose exec -e SEED_PASSWORD='choose-a-demo-password' api python -m scripts.seed_demo
```

## HTTPS

Set `SITE_ADDRESS=api.example.com` in `deploy/.env`, change `MEDIA_BASE_URL` to
`https://api.example.com/media`, and run `docker compose up -d`. Caddy fetches and renews the
certificate by itself.

For the admin dashboard, point a second DNS name at the server and set
`ADMIN_ADDRESS=admin.example.com` and `ADMIN_COOKIE_SECURE=true`. Caddy gets that certificate
too, and the dashboard is then at `https://admin.example.com`. Port 8080 can be closed.

## Redeploying (daily after the first deployment)

```bash
cd recraft && git pull
cd deploy && docker compose up -d --build
```

Database data, uploads and certificates live in named volumes, so they survive a rebuild.

## Backups (task 7.6)

The `backup` service takes a backup every night at `BACKUP_AT` (default 03:00, time zone
`TZ`, default Asia/Karachi). Each backup is a `pg_dump` of the database plus an archive of the
uploads volume, saved in the `backups` volume. A dump is kept only once `pg_restore` can read
it back, and the newest `BACKUP_KEEP` (default 14) of each are kept. Its log shows each run:
`docker compose logs backup`.

```bash
docker compose exec backup sh /scripts/backup.sh once   # take one now (e.g. before a risky change)
sh backup/restore.sh list                               # what is on hand
sh backup/restore.sh check                              # restore drill, see below
sh backup/restore.sh database recraft-20261129T030000.dump   # replace the live database
sh backup/restore.sh media media-20261129T030000.tar.gz      # replace the uploads
```

`check` restores the newest dump (or the one named) into a scratch database, checks the
migration version and PostGIS, prints each table's rows next to the live count, and drops the
scratch database. Live data is not touched. Run it once a month, and before relying on a
backup. CI runs the same drill on every push (`backup-drill` job).

`database` asks you to type `restore`, stops the API, replaces the database, and starts the
API again (which applies any migrations newer than the dump).

The backups volume is on the same server, so it covers mistakes and bad deploys, not losing
the server. Copy a dump off the server now and then:

```bash
docker compose cp backup:/backups/recraft-20261129T030000.dump .   # then scp it to your laptop
```

## Fallback

If no server is available, run the same stack on a laptop with `SITE_ADDRESS=:80` and open
`http://localhost/docs`. The plan's backup for the demo is this laptop setup plus the screen
recording.
