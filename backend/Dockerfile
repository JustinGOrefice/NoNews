# The NoNews backend: the API (`nonews serve`) and the scheduled ingest (`nonews worker`) run
# from this one image. See the wiki's Hosting page and deploy/compose.yaml.
# Pinned by digest, beside the tag, so a build gets the image CI tested; Dependabot updates both
# (.github/dependabot.yml, #427).
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a
COPY --from=uv /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1

# Dependencies first, so a code change doesn't reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --no-editable

# Run as an unprivileged user. /data holds the database and its backups (a volume).
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin nonews \
    && mkdir /data && chown nonews:nonews /data
USER nonews
ENV PATH=/app/.venv/bin:$PATH \
    NONEWS_DB=/data/nonews.db
VOLUME /data
EXPOSE 8000

# /health/live, not /health: /health answers 503 when ingest stalls (for the uptime monitor), and
# an unhealthy API would keep `docker compose up` from starting Caddy and the worker.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=4)"]
CMD ["nonews", "serve", "--host", "0.0.0.0", "--behind-proxy"]
