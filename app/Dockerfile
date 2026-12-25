# The web version of the app: built once by Expo, then served as static files by a small Caddy.
# deploy/compose.yaml runs it as `web`, behind the Caddy that has the certificates (wiki: Hosting).
# The two images are pinned by digest, beside the tag, so a build gets the images CI tested;
# Dependabot updates both (.github/dependabot.yml, #427).
FROM node:26-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS build
WORKDIR /app
ENV CI=1 EXPO_NO_TELEMETRY=1

# Dependencies first, so a code change doesn't reinstall them.
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
# The packages' licences, served at /licences.txt and linked from About (#429).
RUN node scripts/write-licences.js
# Built into the JavaScript, so changing any of them needs a new build. The commit is the one
# the server runs, for About's Source code link (#429): without it, the link goes to the
# repository's main page.
ARG EXPO_PUBLIC_API_URL
ARG EXPO_PUBLIC_EDITOR_EMAIL
ARG EXPO_PUBLIC_SOURCE_COMMIT
# One worker: the server it's built on has 2 GB of memory and is running ingest.
RUN test -n "$EXPO_PUBLIC_API_URL" || { echo "set the build argument EXPO_PUBLIC_API_URL"; exit 1; } \
    && npx expo export --platform web --max-workers 1 --output-dir /site

FROM caddy:2@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7
ARG EXPO_PUBLIC_API_URL
ENV NONEWS_API_URL=$EXPO_PUBLIC_API_URL
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /site /srv
# Run as an unprivileged user (nobody): it only reads the files above.
USER 65534:65534
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s \
    CMD ["wget", "-q", "--spider", "http://127.0.0.1:8080/"]
