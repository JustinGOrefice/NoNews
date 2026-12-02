# NoNews

**News that matters, without the noise.** NoNews is an iPhone and Android app that collects
news from trusted sources and keeps only three kinds of stories:

- **Decisions**: laws, court rulings, regulations, and treaties that were actually decided.
- **Good News**: people and communities doing constructive things with real results.
- **Deep Dives**: science, technology, and ideas worth understanding.

It leaves out celebrities, feuds, outrage, horse-race politics, opinion pieces, rumors, and
clickbait. It aims to be apolitical: headlines and summaries are rewritten in neutral language
using only facts from the source, and every story links to the original.

> **Status: MVP.** The editorial policy is a first draft and needs a full review before launch.
> See [docs/EDITORIAL_POLICY_REVIEW.md](docs/EDITORIAL_POLICY_REVIEW.md).

## How it works

```
 12 allowlisted RSS feeds ──► fetch & dedupe ──► keyword prefilter ──► Claude classifier ──► SQLite ──► API ──► app
 (primary sources, public     (canonical URLs,    (drops obvious         (section, reject reason,
  broadcasters, science)       same headline)      celebrity/drama)       neutral rewrite, scores)
```

1. **Sources** ([`backend/src/nonews/sources.py`](backend/src/nonews/sources.py)): a short
   allowlist. Nothing comes from social media or aggregators. Limiting sources is the main
   defence against misinformation.
2. **Prefilter** ([`prefilter.py`](backend/src/nonews/prefilter.py)): cheap keyword rules reject
   obvious noise ("slams", "red carpet") before any AI call.
3. **Classifier** ([`classify.py`](backend/src/nonews/classify.py)): Claude (`claude-opus-5-5`)
   reads each headline and feed summary and applies the
   [editorial policy](backend/src/nonews/editorial_policy.md). It returns structured JSON: the
   section or a reject reason, a neutral headline, a 2–3 sentence summary, "why it matters", and
   substance/sensationalism scores.
4. **Feed**: the API shows only included stories with substance ≥ 3 and sensationalism ≤ 2.
   Each story records which policy version classified it.

## Repository layout

```
backend/   Python 3.12 + uv: ingest pipeline, Claude classifier, FastAPI read-only API, tests
app/       Expo SDK 58 (React Native + TypeScript, Expo Router): iOS, Android, web
docs/      Editorial policy review agenda
```

## Setup

### Backend

```bash
cd backend
uv sync
export ANTHROPIC_API_KEY=sk-ant-...        # from https://platform.claude.com
uv run nonews ingest -v                    # fetch feeds and classify new articles
uv run nonews serve                        # API on http://localhost:8000
```

Useful options:

- `uv run nonews ingest --fetch-only`: fetch and store without calling Claude (free).
- `--per-source 15 --classify-limit 200`: cap how much one run fetches and classifies.
- `NONEWS_EFFORT=medium`: more careful classification at higher cost (default `low`).
- `NONEWS_DB=path/to/nonews.db`: database location (default `./nonews.db`).

Run `ingest` on a schedule (for example, cron every 30 minutes). Each run classifies only new
articles. Failed classifications are retried up to 3 times.

**Cost:** each article is one short Claude call (about 1.5k input tokens with the policy cached,
and a few hundred output tokens). A run of 150 new articles costs well under a dollar. Check
the Anthropic console after your first runs.

### App

```bash
cd app
cp .env.example .env                        # set EXPO_PUBLIC_API_URL
npm install
npx expo start                              # press w for web, or scan the QR code with Expo Go
```

**Testing on a phone:** install **Expo Go** from the App Store or Play Store. The phone must
reach both the Expo dev server and the backend:

- Set `EXPO_PUBLIC_API_URL` to your computer's LAN IP (e.g. `http://192.168.1.20:8000`).
- WSL2 hides its ports from your network by default. Either enable mirrored networking
  (add `networkingMode=mirrored` under `[wsl2]` in `%UserProfile%\.wslconfig`, then run
  `wsl --shutdown`), or start Expo with `npx expo start --tunnel`. The tunnel only covers the
  Expo dev server, so the backend still needs to be reachable.

**Publishing to the App Store and Google Play** uses EAS (`npx eas-cli@latest build`), which
builds in the cloud, so no Mac is needed for the iOS build. You'll need an Apple Developer
account ($99/yr) and a Google Play developer account ($25 once). First set
`ios.bundleIdentifier` and `android.package` in `app/app.json`.

### Node.js on this WSL machine

Node was installed with nvm. It needs the system library `libatomic1`, which wasn't
installed. Until you run `sudo apt install libatomic1`, prefix Node commands with:

```bash
export LD_LIBRARY_PATH=$HOME/.local/opt/libatomic/usr/lib/x86_64-linux-gnu
```

## Development

```bash
cd backend && uv run pytest && uv run ruff check     # backend tests and lint
cd app && npx tsc --noEmit && npx expo lint          # app typecheck and lint
```

## Next steps

1. **Editorial policy review** (planned): neutrality, source balance, section scope. See
   [docs/EDITORIAL_POLICY_REVIEW.md](docs/EDITORIAL_POLICY_REVIEW.md).
2. An eval set of labelled headlines, so policy changes can be measured.
3. Host the backend (any small VM or container) and schedule `ingest`.
4. Merge the same story when several sources cover it.
5. Link Decisions stories to the primary document (bill text, ruling, rule).
6. App polish: icon and splash screen, saved stories, "report a problem" button, and an
   optional daily digest notification.
