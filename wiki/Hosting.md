# Hosting

How the NoNews backend runs in production: one small Linux server running Docker Compose. The
files are in the repo's [`deploy/`](https://github.com/JustinGOrefice/NoNews/tree/main/deploy)
folder ([#62](https://github.com/JustinGOrefice/NoNews/pull/62)).

| Service | What it does |
| --- | --- |
| `caddy` | HTTPS for the API's hostname, and the web version's, and SportsTools's once configured ([below](#sportstools)). Gets and renews certificates itself. Refuses request bodies over 16 KB. |
| `api` | `nonews serve`, reachable only through Caddy. Gets the settings it reads from `.env`, and none of the keys. |
| `web` | The web version of the app: static files, reachable only through Caddy. Off until configured ([below](#the-web-version)). |
| `worker` | `ingest` every 30 minutes (never two classifying at once; fetch-only while one waits for a batch) and a backup at 03:00 UTC, 7 days kept. Just before the backup, deletes feedback, problem reports and check-ins over 12 months old, keeping weekly counts ([[Privacy]]). Emails the editor about new problem reports and failing sources once configured ([below](#emails-to-the-editor)). Limited to 1 GB of memory, so a runaway ingest stops alone and restarts. |
| `backup-offsite` | Copies the backups to S3-compatible storage every hour. Off until configured. |

The database (`/data/nonews.db`) and its backups (`/data/backups/`) live in the `data` Docker
volume, on the server's own disk.

**What each container may do** ([#427](https://github.com/JustinGOrefice/NoNews/issues/427)):
every service starts with no Linux capabilities (`cap_drop: [ALL]`), and nothing in it can gain
one (`no-new-privileges`), so a hole in one of them can't reach further. Caddy alone gets one
back, `NET_BIND_SERVICE`, for ports 80 and 443. The API, the worker and the web version run as
their own unprivileged users. Caddy and rclone run as root inside their containers, but a root
without capabilities can read only files that it owns or that anyone may read, so the files
mounted into Caddy (`deploy/Caddyfile`, and SportsTools's folder) must be readable by anyone
(mode 644, as `git clone` leaves them). CI starts the services with these settings and checks
that Caddy serves both sites and that the copier can read a backup the worker wrote.

**Images are pinned by digest** beside their tags (`caddy:2@sha256:...`), in
`backend/Dockerfile`, `app/Dockerfile` and `deploy/compose.yaml`, so the server builds and runs
the images CI tested. Dependabot opens a pull request when one changes, even a new release
under the same tag. After it merges, the usual update (below) pulls the new images.

**Running costs:** a server at about $12 a month (DigitalOcean's 1 vCPU / 2 GB plan; 2 GB RAM is
plenty), about $1 a month for the provider's own usage-based backups, a domain at about $12–15 a
year, and nothing for off-server backups within the free tier. Claude calls are the largest
part: about $18 a month at launch volume, measured with `nonews costs` from 18 to 21 December
2026 ([[Monetization]], [[Backend Setup]]).

## First setup

1. **Buy a domain.** The API needs a hostname for HTTPS, for example `api.<your-domain>`. The
   phone apps are built with this address, so pick one you'll keep.
2. **Create the server.** Any provider (Hetzner, DigitalOcean, ...): the current Ubuntu LTS, 1–2
   vCPUs, 2 GB RAM, 20 GB or more of disk. Add your SSH key when creating it.
3. **Point the hostname at it.** Add a DNS `A` record (and `AAAA` for IPv6) for the hostname,
   pointing at the server's address.
4. **Secure the server** (logged in over SSH):
   ```bash
   sudo apt update && sudo apt full-upgrade -y
   sudo apt install -y unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades
   sudo ufw allow OpenSSH && sudo ufw allow 80/tcp && sudo ufw allow 443 && sudo ufw enable
   ```
   Log in with SSH keys only (`PasswordAuthentication no` in `/etc/ssh/sshd_config`). Docker
   publishes only ports 80 and 443; the API's port stays private. On a 2 GB server, add 2 GB of
   swap so building the image can't run out of memory:
   ```bash
   sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```
   If you script these steps as the provider's first-boot "user data", leave out restarting SSH:
   on Ubuntu 24.04 SSH starts on the first connection, so `systemctl reload ssh` fails at boot
   and stops the script. The settings apply to new connections without it.
5. **Install Docker** (Engine and the Compose plugin) following Docker's instructions for Ubuntu:
   https://docs.docker.com/engine/install/ubuntu/
6. **Get the code and settings:**
   ```bash
   git clone https://github.com/JustinGOrefice/NoNews.git && cd NoNews/deploy
   cp .env.example .env && chmod 600 .env
   vim .env    # NONEWS_HOSTNAME, ANTHROPIC_API_KEY, NONEWS_DAILY_BUDGET, and the optional keys
   ```
   Set `NONEWS_DAILY_BUDGET` (US dollars per UTC day; Claude cost $0.49–0.73 a day from 18 to 21
   December 2026, [[Monetization]], so 2–3 times that leaves room for busy days). `ingest` stops
   calling Claude for the day once today's costs reach it ([[Backend Setup]]).
7. **Set a spend limit in the Claude Console** as a backstop that doesn't depend on NoNews's own
   cost records: in the [Claude Console](https://platform.claude.com/), open the workspace the
   API key belongs to and set its monthly spend limit, for example 2–3 times the expected
   monthly cost. When the limit is reached, requests fail until it resets or is raised, and
   `ingest` leaves articles pending instead of marking them failed.
8. **Start it:**
   ```bash
   docker compose up -d --build
   curl https://api.<your-domain>/health      # {"ok":true,...}, see "Is it up?" below
   docker compose logs -f worker              # the first ingest starts right away
   ```
   Caddy gets the certificate on the first request. If it can't, check the DNS record and that
   ports 80 and 443 are open: `docker compose logs caddy`.
9. **Point the app at it:** set `EXPO_PUBLIC_API_URL=https://api.<your-domain>` in the `base`
   profile of `app/eas.json`. Every EAS build (preview, simulator and store) takes it from there,
   not from `.env` ([[App Setup]], [[Publishing]]). NoNews's own builds ask
   `https://api.nonews.dev` ([#154](https://github.com/JustinGOrefice/NoNews/pull/154)).

## The web version

The same app, in a browser, at a hostname of its own. The server builds it and serves it as
static files (`app/Dockerfile`, `app/Caddyfile`); the reader's browser asks the API for the
stories. It needs no store, account or extra server.

1. **Add a DNS `A` record** for the hostname (for example `<your-domain>` itself), pointing at
   the same server. With Cloudflare, set it to "DNS only", like the API's: Caddy gets the
   certificate, and no other company sees who reads what.
2. **Wait until the name answers** with the server's address (`getent hosts <your-domain>`), so
   Caddy's first try for a certificate works.
3. **Turn it on** in `deploy/.env`:
   ```bash
   COMPOSE_PROFILES=web
   NONEWS_WEB_HOSTNAME=<your-domain>
   NONEWS_EDITOR_EMAIL=editor@<your-domain>
   ```
4. **Start it:** `NONEWS_COMMIT=$(git rev-parse HEAD) docker compose up -d --build`, then
   `docker compose ps` should show `web` as healthy. After a change to `deploy/Caddyfile`, also
   `docker compose restart caddy`.

- **Memory:** the build peaked at 660–780 MB with the one worker the Dockerfile sets (3.5 GB with
  Expo's default on a 16-core machine), so it fits a 2 GB server with swap while ingest runs.
  Docker skips it when nothing in `app/` changed.
- **The API's address, the editor's email and the commit are built in**, so changing any of them
  needs `--build`.
- **The commit** (`NONEWS_COMMIT`) is the one the server runs, for About's **Source code** link,
  which the AGPL expects a network service to offer: it goes to that commit's code on GitHub
  ([#429](https://github.com/JustinGOrefice/NoNews/issues/429)). The update command below sets it.
  Built without it (a plain `docker compose up -d --build`), the link goes to the repository's
  main page instead. A new commit is a new build of the web version, so each update rebuilds
  it, even when nothing in `app/` changed.
- **The link preview** (`app/public/index.html`, `app/public/preview.png`) names `nonews.dev`.
  Change it for another site.
- **The packages' licences** are served at `/licences.txt` and linked from About. The build
  writes the file (`app/scripts/write-licences.js`) from the installed packages, after the
  app's own notices (`app/THIRD_PARTY_NOTICES.md`), so it matches each build and isn't
  committed. The iOS and Android apps show the same list on a screen of their own
  ([[App Setup]]).
- **To turn it off:** `docker compose rm -sf web`, then remove the three settings and run
  `docker compose up -d`.

## SportsTools

[SportsTools](https://github.com/JustinGOrefice/SportsTools), the owner's fantasy football
and betting tool, runs on this server too, in a compose project of its own, behind this
Caddy, at a subdomain of the owner's. Only the owner can reach it: Caddy asks each device
for a client certificate signed by the owner's own certificate authority and refuses a
device without one in the TLS handshake. With that on, Caddy also refuses a request whose
`Host` differs from the name the device connected to, so NoNews's hostnames are no way
around it.

NoNews keeps only the hook. SportsTools's repository keeps its site, the certificate
authority's certificate beside it, its container and the steps (its README, Hosting):

- The Caddyfile imports `/etc/caddy/sportstools/*.caddy`. Compose mounts the folder that
  `SPORTSTOOLS_CADDY_DIR` names there, or, until it is set, `deploy/sportstools/`, which has
  no site in it.
- Caddy joins the `sportstools-proxy` network, which this compose file makes and
  SportsTools's joins. Nothing else of NoNews's is on it, and SportsTools's container
  reaches nothing of NoNews's.

To turn it on, after SportsTools's own setup has put its site and the CA's certificate in
place:

1. **Add a DNS `A` record** for its hostname, pointing at this server ("DNS only" with
   Cloudflare).
2. **Set both** in `deploy/.env`:
   ```bash
   SPORTSTOOLS_HOSTNAME=<its hostname>
   SPORTSTOOLS_CADDY_DIR=/home/<you>/SportsTools/deploy/caddy
   ```
3. **Check Caddy's configuration first**, so a mistake there can't take NoNews's sites
   down, then start it. This recreates Caddy, so the API is unreachable for a few seconds:
   ```bash
   docker compose run --rm --no-deps caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
   docker compose up -d
   ```

A change to SportsTools's site needs `docker compose restart caddy` here, like a change to
`deploy/Caddyfile`. To turn it off, remove both settings and run `docker compose up -d`.

## Off-server backups

The nightly backups on the server don't survive losing the server. To copy them off it:

1. Create a **private** bucket at an S3-compatible provider (Backblaze B2 or Cloudflare R2).
2. Add a **lifecycle rule** that deletes files after 30 days.
3. Create an access key limited to that one bucket.
4. Fill in the `OFFSITE_*` settings in `deploy/.env`, then `docker compose up -d backup-offsite`.
   `docker compose logs backup-offsite` shows each copy.

The copier gets only these settings, not the Claude key, and reads the backups without being
able to change them. Copies never overwrite: every backup has its own name.

## Emails to the editor

The worker sends the editor two kinds of email. It looks every round (30 minutes) for either.

**New problem reports** ([#427](https://github.com/JustinGOrefice/NoNews/issues/427)). The privacy
policy says the editor reads every problem report ([[Privacy]]), so the worker emails the editor
when new ones come in. It sends at most one email an hour, listing every open report since the
last one, so a burst of reports is one email. It names up to 20 reports (each one's number, time,
reason and story, and whether it has a note) and counts the rest. The note stays on the server: it
is the reader's own words, and the mail service would otherwise hold a copy. Read the reports with
`nonews reports` (below). A report resolved or deleted before the email goes isn't in it.

**Sources that keep failing** ([#467](https://github.com/JustinGOrefice/NoNews/issues/467)).
`/health` notices only when no source at all is fetched ([below](#day-to-day)), so without this a
feed that moved, a service that refuses NoNews or a key that stopped working shows only in
`nonews sources`. Once a source has been failing for 3 days, the worker emails its name, since when
it has failed, when it last worked and the latest error. Each failure is emailed once: a source
that works again and then fails for another 3 days is a new email. At most one email goes a day, so
a service that takes many sources down is one or two emails. One Open States key reads every state
legislature, and NoNews stops at the first state that refuses it, so that email names one state and
says that none is being read.

It covers the sources under "Failing now" ([[Backend Setup]]), so not an API's rate limit (a city's
counts), a paused source, or one NoNews hasn't asked for 2 days, for example because its key was removed. A city's
daily check for vetoes, or for overrides, is counted by itself: if it fails for 3 days while the
city's decisions are read, the email names the check. Until the veto check works, a decision the
mayor vetoed can stay up as passed. Until the override check works, one the council then passed over
the veto stays out. If the city's decisions can't be read either, only the city is named.

If a city's key is replaced within about a month of failing, no decision is lost: the city's next
good poll reads back over the gap ([[Backend Setup]]). Decisions more than 3 days old by then keep
their own dates, so readers find them only under "Show earlier stories".

Both are off until the mail settings are in `deploy/.env`. They go through a mail service's SMTP
server, with TLS only:

1. **Pick a mail service** with SMTP and a free tier for a few emails a day, for example Brevo
   (`smtp-relay.brevo.com`). **DigitalOcean blocks outbound ports 25, 465 and 587** on every
   droplet, so use a service that also listens on another port, such as 2525, which Brevo
   offers. Any port but 465 must offer STARTTLS; 465 is TLS from the start.
2. **Verify the sender address** with the service (for example `alerts@<your-domain>`), and
   create an SMTP login for NoNews. Keep the password only in `deploy/.env`.
3. **Fill in** `NONEWS_SMTP_HOST`, `NONEWS_SMTP_PORT`, `NONEWS_SMTP_USER`,
   `NONEWS_SMTP_PASSWORD` and `NONEWS_ALERT_FROM` in `deploy/.env`. The email goes to
   `NONEWS_ALERT_TO`, or, without it, to `NONEWS_EDITOR_EMAIL`.
4. **Restart the worker:** `docker compose up -d worker`. With `NONEWS_SMTP_HOST` set and
   another setting missing or a port mistyped, the worker stops at start and says which:
   `docker compose logs worker`.
5. **Send a test email** to check the settings without waiting for a real one
   ([#456](https://github.com/JustinGOrefice/NoNews/issues/456)):
   ```bash
   docker compose exec worker nonews alert-test
   ```
   Run it in the `worker` container: it's the one that gets `deploy/.env`, so it has the mail
   settings, and the `api` container has none. It uses the settings the worker started with, so
   after changing `deploy/.env`, restart the worker (step 4) first. It says whether the mail
   service took the email, or why it didn't (a wrong login, a port the mail service or the
   droplet refuses, or a setting it names as missing), and never prints the password. It
   doesn't open the database, so nothing is marked as emailed. If it says the email was sent
   but nothing arrives, look in spam and in the mail service's log: the service can still drop
   mail from a sender address it hasn't verified.

A failed send is logged (`docker compose logs worker`) and tried again the next round; no
report or source is marked as emailed until the mail service has taken the email. The worker sends with
Python's own mail library, so it needs no more memory.

## Day to day

- **Editor commands** run in the `api` container, against the same database:
  ```bash
  docker compose exec api nonews reports
  docker compose exec api nonews correct ARTICLE_ID --note "..." --summary "..."
  docker compose exec api nonews retag ARTICLE_ID --note "..." --topics
  docker compose exec api nonews feedback
  docker compose exec api nonews metrics
  docker compose exec api nonews costs
  ```
- **A request to delete a report.** The privacy policy ([[Privacy]]) says a reader who emails
  the editor about a problem report they sent gets it deleted. To do that:
  1. Find it from what they wrote: the story and some words of the note. Include resolved
     reports:
     ```bash
     docker compose exec api nonews reports --all --story ARTICLE_ID --note "some words"
     docker compose exec api nonews reports --all --days 30 --note "some words"
     ```
     `--story` also finds reports on other versions of the same story. If more than one report
     could be theirs, ask them before deleting.
  2. Delete it: `docker compose exec api nonews delete-report 12`. It shows the report and asks
     first. The whole row goes (story, reason, note, time, resolution), not only the note. No
     other table holds a copy: metrics and the report rate count the reports table each time
     they're asked.
  3. The command then compacts the database (`VACUUM`, then a checkpoint that empties the
     write-ahead log), because SQLite can keep old copies of a deleted row in free space, in
     free pages and in the log. It needs free disk space of about twice the database's size,
     and holds off ingest's writes while it runs (seconds). If it says the database was busy,
     run `docker compose exec api nonews compact` again; the report is already deleted. If
     there isn't twice the database's size free (`df -h`), it stops before starting, since a
     compaction that fills the disk fails and ingest's writes fail with it: free some space,
     then run it again.

     **How long it holds off ingest,** measured on the server on 2026-12-17 ([#277](https://github.com/JustinGOrefice/NoNews/issues/277)):
     under a second for the real database on its first day (1 MB), and 23 s for a made-up archive
     of 438,000 articles (1 GB), in a separate container held to 80% of the CPU. Ingest waits up
     to 30 s for the lock, so a compact is safe until the database nears 1 GB, which is years
     away at a few hundred articles a day. Nothing else needs to hold ingest until then.

     **Once the database passes 700 MB,** time it first. This doesn't hold off ingest:
     ```bash
     docker compose exec api nonews compact --trial
     ```
     It copies the database beside itself, compacts the copy, prints the database's size, the
     free disk and the seconds it took, then deletes the copy. The database itself isn't
     changed. It needs free disk of about three times the database's size (the copy, and room
     to compact it) and stops before starting if there's less. If the time comes out near
     30 s, run `docker compose stop worker` **before** step 2, because `delete-report` compacts
     as soon as it has deleted, and `docker compose start worker` afterwards. Until then there is
     no ingest and no nightly backup.
  4. Reply to the reader that it's deleted, and that backups still hold it until they age out:
     the server's nightly backups after 7 days, the off-server copies after 30 days (the
     bucket's lifecycle rule). Backups aren't edited: the off-server copier can't change them.

  Compacting removes copies from the database's own files. It can't reach disk blocks the
  files no longer use until the disk reuses them, or a snapshot of the server's disk, if one
  was taken.
- **A manual ingest:** `docker compose exec worker nonews ingest`. If the scheduled one is
  fetching or classifying, the manual one skips that part and lists it in its report's `busy`.
- **Updates:** `git pull && NONEWS_COMMIT=$(git rev-parse HEAD) docker compose up -d --build`.
  `NONEWS_COMMIT` tells the web version which commit it runs, for About's Source code link (see
  "The web version"): leave it out and the link goes to the repository's main page. If the
  update changed
  `deploy/Caddyfile`, also run `docker compose restart caddy`: Caddy reads that file only when
  it starts. An update that changes an image's digest (a Dependabot pull request) pulls the new
  image. Before they were pinned, the server kept the Caddy and rclone it first pulled, since
  compose pulls an image only when it has none. Updating is safe during an ingest run: the
  database keeps the id of each batch sent to Claude, so the restarted worker collects those
  results on its next run instead of sending the articles again. Only an article its source
  revised in between is sent again, from the new text. (A batch still running after 3
  hours is canceled, restart or not. The answers that finished before the cancel are kept,
  [#88](https://github.com/JustinGOrefice/NoNews/pull/88).)
- **Server upgrades.** Ubuntu installs its own security updates every day (step 4 of First
  setup). That leaves three things out: Ubuntu's regular updates, Docker Engine and containerd
  (they come from Docker's own repository), and reboots. The server never reboots by itself, so
  a kernel or library fix isn't fully in use until someone reboots it. A weekly timer does all
  three ([#327](https://github.com/JustinGOrefice/NoNews/issues/327); owner decision
  2026-12-17: the server may reboot weekly).

  **Every Sunday at 09:00 UTC** (4 AM U.S. Eastern and 1 AM Pacific; an hour later in summer)
  it installs every pending package, keeps the server's own version of a config file changed
  here (`sshd_config`, for key-only login), removes packages nothing needs any more, clears old
  Docker images, and reboots **only if an update asks for it** (`/var/run/reboot-required`). A
  step that fails stops the run there, so a broken upgrade never reboots.

  What a run can interrupt: upgrading Docker restarts the containers, and a reboot takes the API
  offline for a minute or two. Both are safe during an ingest, for the reason under Updates
  above. The slot is clear of the nightly backup (03:00 to 04:00 UTC) and of Ubuntu's daily
  security update (06:00 to 07:00, server time), on a day when legislatures, agencies and courts
  rarely publish. A backup the
  worker was down for is written after its next ingest anyway. The downtime alert emails if the
  API stays down for 5 minutes.

  1. **The first time, by hand,** so you see what a run does. Wait until the server has done
     an ingest and written a nightly backup, and stay clear of 03:00 to 04:00 UTC:
     ```bash
     docker compose exec worker ls -lt /data/backups   # last night's file is there
     sudo apt update && sudo apt full-upgrade          # read the list before saying yes
     sudo reboot
     ```
     Check the backup's copy in the off-server bucket too. If `apt` asks about a config file,
     keep the current version.
  2. **Check it came back** (from `NoNews/deploy`, a few minutes later):
     ```bash
     docker compose ps                       # caddy, api, worker and backup-offsite are up (web too, if on)
     curl https://api.<your-domain>/health   # {"ok":true,...}
     docker compose logs --tail 50 worker    # a new ingest has started
     ls /var/run/reboot-required             # "No such file": no reboot is pending
     ```
  3. **Turn the weekly timer on** (from the `NoNews` folder, after a `git pull` that brings
     [`deploy/systemd/`](https://github.com/JustinGOrefice/NoNews/tree/main/deploy/systemd)):
     ```bash
     sudo cp deploy/systemd/nonews-weekly-upgrade.service deploy/systemd/nonews-weekly-upgrade.timer /etc/systemd/system/
     sudo systemctl daemon-reload
     sudo systemctl enable --now nonews-weekly-upgrade.timer
     systemctl list-timers nonews-weekly-upgrade.timer   # the next run: Sunday, 09:00 UTC
     ```
     The two files are copies: a later change to them in the repo reaches the server only when
     these commands are run again.

  Afterwards:
  - **What the last run did:** `journalctl -u nonews-weekly-upgrade.service -n 80 --no-pager`
    lists what it installed and ends with "No reboot needed." or "Rebooting: an update needs
    it." `systemctl status nonews-weekly-upgrade.service` says whether it failed. A failed run
    emails no one, so look after the first few Sundays, and whenever the downtime alert emails
    on a Sunday morning: then run step 2's checks.
  - **Sooner than Sunday,** for a Docker or kernel security release:
    `sudo systemctl start nonews-weekly-upgrade.service` runs it now, reboot included if needed.
  - **Another day or hour:** `sudo systemctl edit --full nonews-weekly-upgrade.timer` and change
    `OnCalendar`. Stay clear of the two windows above.
  - **Off:** `sudo systemctl disable --now nonews-weekly-upgrade.timer`. Security updates still
    install daily, and reboots are by hand again.

  Not part of this: moving from Ubuntu 24.04 to a newer release. 24.04 has standard support
  until 2029; when it's time, a new server restored from a backup is safer than upgrading this
  one in place.

  The timer was installed and active on the server on 2026-12-20, with its first run due at
  09:00 UTC that day ([#327](https://github.com/JustinGOrefice/NoNews/issues/327)). What that run did
  isn't recorded here: the commands above show it.
- **Is it up?** `https://api.<your-domain>/health`. A free uptime monitor on that address
  emails you when it isn't. Besides the API not answering, `/health` answers 503 when ingest has
  stalled ([#256](https://github.com/JustinGOrefice/NoNews/issues/256)) or backups have stopped
  ([#386](https://github.com/JustinGOrefice/NoNews/issues/386)), so the same monitor also
  catches:
  - no source fetched for 3 hours (`last_fetch`): the `worker` container stopped or keeps
    crashing, or every ingest fails (a full disk, a database error);
  - no new story in the feed for 4 days (`last_story`): fetching works but nothing is
    published, for example because classifying keeps failing (a revoked Claude key). It was 36
    hours until the BBC's and NPR's feeds were paused
    ([#389](https://github.com/JustinGOrefice/NoNews/issues/389)), which leaves quiet weekends;
  - no finished backup on the server for 48 hours (`last_backup`): the nightly backup failed,
    and so did the tries after each ingest since (a full disk, a folder it can't write to).

  One source failing while the others work isn't in `/health`: the worker emails the editor about
  that after 3 days ([above](#emails-to-the-editor)).

  The answer gives each check's time, age and limit. The limits allow for quiet days and for a
  day that reaches `NONEWS_DAILY_BUDGET` early, which isn't a fault and isn't checked (`nonews
  costs` shows it). To change them, set `NONEWS_HEALTH_FETCH_HOURS`,
  `NONEWS_HEALTH_PUBLISH_HOURS` or `NONEWS_HEALTH_BACKUP_HOURS` in `deploy/.env`, then
  `docker compose up -d api`. A new server with nothing fetched yet counts from the API's start,
  so it is healthy for the first 3 hours and a worker that never ran is caught too.

  `last_backup` looks only at the names in `backups/` next to the database, where the worker
  writes. It doesn't cover the off-server copies, because the API has no access to the bucket:
  `docker compose logs backup-offsite` shows whether those work. If you run NoNews without the
  worker's backups, or send them to another folder with `--backup-dir`, set
  `NONEWS_HEALTH_BACKUP_HOURS=87600` (ten years), or `/health` answers 503 two days after the API
  starts.

  NoNews's monitor is a DigitalOcean uptime check, `nonews-health`, with two alert rules (in the
  control panel under Insights): `do.uptime.down_global` at 1 or more for 5 minutes, and
  `do.uptime.ssl_cert_expiry` at 14 days or fewer.

  When the monitor emails, check first:
  ```bash
  docker compose ps                          # is the worker running, or restarting?
  docker compose logs --tail 200 worker      # the latest ingest reports and errors
  docker compose exec api nonews sources     # which sources are failing, and since when
  docker compose exec api nonews costs --days 3   # Claude calls by day: none lately means it stopped
  ```
  If it's `last_backup` that isn't `ok`:
  ```bash
  docker compose logs worker | grep -A 30 "backup failed"   # why
  docker compose exec worker df -h /data            # is the disk full?
  docker compose exec worker ls -lt /data/backups   # what is there, newest first
  docker compose exec worker nonews backup          # once it's fixed: writes one now
  ```
  This check passes again as soon as a backup is written.

  Files with `.partial` in their names are a backup being written. One that fails deletes its
  own. One that is killed partway (the container or the server stopped) leaves them, and the
  next backup deletes them first, so there is nothing to clear by hand unless the log says
  `couldn't delete an unfinished backup`. Only one backup is written to a folder at a time: a
  second one stops with `another backup is being written`, so run it again once the first is
  done.

  Docker's own healthcheck uses `/health/live`, which only checks that the API answers: a
  stalled ingest never makes Docker see the API as unhealthy, and Caddy keeps serving the
  stories already published. Readers find out too: after 2 days with no new story in any
  section, the app says "No new stories since …" at the top of each section
  ([#270](https://github.com/JustinGOrefice/NoNews/issues/270)).
- **Disk:** logs rotate (10 MB × 5 per service); backups keep 7 days. `docker system prune`
  clears old images after updates.

## Restoring a backup

```bash
cd NoNews/deploy
docker compose stop worker api
docker compose run --rm --no-deps --entrypoint sh api -c \
  'ls /data/backups && cp /data/backups/nonews-YYYYMMDD-HHMM.db /data/nonews.db && rm -f /data/nonews.db-wal /data/nonews.db-shm'
docker compose up -d
```

To restore from off-server storage, download the file from the bucket, then copy it into the
volume first: `docker compose cp nonews-YYYYMMDD-HHMM.db api:/data/backups/` (while `api` is
running), then follow the steps above. If that file is the only one in the folder and is more
than 2 days old, `/health` answers 503 until the worker writes its next backup.
