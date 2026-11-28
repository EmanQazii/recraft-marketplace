# ReCraft API image (task 2.9). Built by deploy/docker-compose.yml and by CI.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini pyproject.toml ./
COPY app ./app
COPY migrations ./migrations
COPY scripts ./scripts
COPY templates ./templates

# Runs as a normal user. media/ holds uploads when STORAGE_BACKEND=local (mounted as a volume).
RUN useradd --create-home --uid 10001 recraft && mkdir -p /app/media && chown -R recraft:recraft /app/media
USER recraft

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4)"

# Migrations and the template loader run on every start, then the API. Both are safe to
# re-run: alembic applies only what is missing, and the loader skips unchanged files and keeps
# the publish status the admin set. WEB_CONCURRENCY sets the worker count.
CMD ["sh", "-c", "alembic upgrade head && python -m scripts.load_templates && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' --workers ${WEB_CONCURRENCY:-2}"]
