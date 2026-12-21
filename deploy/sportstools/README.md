# No SportsTools site

Caddy imports SportsTools's site from the folder that `SPORTSTOOLS_CADDY_DIR` in `deploy/.env`
names (wiki: Hosting). Until it is set, `compose.yaml` mounts this folder in its place. It has no
`*.caddy` file, so there is nothing to import.
