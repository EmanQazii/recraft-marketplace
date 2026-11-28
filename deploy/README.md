# Deploying the ReCraft API (task 2.9)

One server runs three containers: PostGIS, the API, and Caddy in front. Migrations run each
time the API starts. The exit check is that `/docs` loads on the server URL.

## What you need

- A Linux server (Ubuntu 22.04 or 24.04; 1 vCPU and 2 GB RAM are enough) with ports 80 and
  443 open.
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

## Redeploying (daily after the first deployment)

```bash
cd recraft && git pull
cd deploy && docker compose up -d --build
```

Database data, uploads and certificates live in named volumes, so they survive a rebuild.

## Backup and restore

```bash
docker compose exec -T db pg_dump -U recraft -Fc recraft > recraft-$(date +%F).dump
docker compose exec -T db pg_restore -U recraft -d recraft --clean < recraft-YYYY-MM-DD.dump
```

## Fallback

If no server is available, run the same stack on a laptop with `SITE_ADDRESS=:80` and open
`http://localhost/docs`. The plan's backup for the demo is this laptop setup plus the screen
recording.
