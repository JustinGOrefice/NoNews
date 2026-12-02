# NoNews

**News that matters, without the noise.** NoNews is an iPhone and Android app that collects
news from trusted sources and keeps only four kinds of stories:

- **Decisions**: laws, court rulings, regulations, and treaties that were actually decided.
- **Good News**: people and communities doing constructive things with real results.
- **Deep Dives**: science, technology, and ideas worth understanding.
- **Sports**: results, records, achievements, and league decisions, without rumors or hot takes.

It leaves out celebrities, feuds, outrage, horse-race politics, opinion pieces, rumors, and
clickbait. It aims to be apolitical: headlines and summaries are rewritten in neutral language
using only facts from the source, and every story links to the original.

> **Status: MVP.** The editorial policy is a first draft and needs a full review before launch.
> See [docs/EDITORIAL_POLICY_REVIEW.md](docs/EDITORIAL_POLICY_REVIEW.md).

## How it works

```
 15 allowlisted RSS feeds ──► fetch & dedupe ──► keyword prefilter ──► Claude classifier ──► SQLite ──► API ──► app
 (primary sources, public     (canonical URLs,    (drops obvious         (section, reject reason,
  broadcasters, science,       same headline)      celebrity/drama)       neutral rewrite, scores)
  sports)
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
   substance/sensationalism scores. For local runs, a model served by Ollama can do this step
   instead (see [Classifying with a local model](#classifying-with-a-local-model-ollama)).
4. **Feed**: the API shows only included stories with substance ≥ 3 and sensationalism ≤ 2.
   Each story records which policy version and which model classified it.

## Repository layout

```
backend/   Python 3.12 + uv: ingest pipeline, Claude classifier, FastAPI read-only API, tests
app/       Expo SDK 58 (React Native + TypeScript, Expo Router): iOS, Android, web
docs/      Philosophy, monetization, editorial policy review, personalization
```

## Setup

### Backend

```bash
cd backend
uv sync
export ANTHROPIC_API_KEY=sk-ant-...        # from https://platform.claude.com
uv run nonews -v ingest                    # fetch feeds and classify new articles
uv run nonews serve                        # API on http://localhost:8000
```

Useful options:

- `uv run nonews ingest --fetch-only`: fetch and store without calling Claude (free).
- `--per-source 15 --classify-limit 200`: cap how much one run fetches and classifies.
- `NONEWS_EFFORT=medium`: more careful classification at higher cost (default `low`).
- `NONEWS_DB=path/to/nonews.db`: database location (default `./nonews.db`).

### Classifying with a local model (Ollama)

`ingest` can use a model running on your own GPU instead of Claude. It's free and private,
and useful for development and for comparing verdicts. Claude is still the default, and the
editorial policy and quality checks are the same for both.

```bash
ollama pull gpt-oss:20b                    # once; about 14 GB, fits in 16 GB of VRAM
NONEWS_BACKEND=ollama uv run nonews -v ingest
```

- `NONEWS_OLLAMA_MODEL`: another Ollama model (default `gpt-oss:20b`).
- `OLLAMA_API_BASE`: where Ollama listens (default `http://127.0.0.1:11434`). aider reads
  the same variable.
- `NONEWS_OLLAMA_NUM_CTX`: context size (default `8192`, enough for the policy and one article).
- `NONEWS_EFFORT` sets gpt-oss's reasoning level (`xhigh` and `max` map to `high`).

Each stored verdict records the model that made it, in the `classified_by` column. If Ollama
isn't running, the run stops and leaves articles pending, so they don't use up retries.
Small local models make more judgment errors than Claude, so check the feed before you rely on
them in production.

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

**Donate button:** the About tab shows a "Support NoNews" card that links to the
[NoNews Ko-fi page](https://ko-fi.com/justino93266). Set `EXPO_PUBLIC_DONATE_URL` to use a
different page, or to an empty string to hide it. It always appears on web. On iOS and Android it appears only
if you also set `EXPO_PUBLIC_DONATE_ON_NATIVE=true`. App Store and Google Play rules on donation
links to individuals vary by country and are enforced unevenly, so check both before turning it on
for a store build.

**Testing on a phone:** install **Expo Go** from the App Store or Play Store. The phone must
reach both the Expo dev server and the backend:

- Start the API with `uv run nonews serve --host 0.0.0.0`. By default it only accepts
  connections from this computer.
- Set `EXPO_PUBLIC_API_URL` to your computer's LAN IP (e.g. `http://192.168.1.20:8000`).
- WSL2 hides its ports from your network by default. Either enable mirrored networking
  (add `networkingMode=mirrored` under `[wsl2]` in `%UserProfile%\.wslconfig`, then run
  `wsl --shutdown`), or start Expo with `npx expo start --tunnel`. The tunnel only covers the
  Expo dev server, so the backend still needs to be reachable.

**Publishing to the App Store and Google Play** uses EAS (`npx eas-cli@latest build`), which
builds in the cloud, so no Mac is needed for the iOS build. You'll need an Apple Developer
account ($99/yr) and a Google Play developer account ($25 once). First set
`ios.bundleIdentifier` and `android.package` in `app/app.json`.

## Development

### One-time setup

```bash
uv tool install pre-commit
pre-commit install                 # runs checks on every commit and push
cd app && npm run typegen          # Expo route types (fresh clones only)
```

### Checks

| What | Backend (`cd backend`) | App (`cd app`) |
| --- | --- | --- |
| Lint and code smells | `uv run ruff check` | `npm run lint` |
| Formatting | `uv run ruff format` | `npm run format` |
| Types | `uv run mypy` | `npm run typecheck` |
| Tests (80% coverage floor) | `uv run pytest` | n/a |
| Vulnerable dependencies | `uv run pip-audit` | `npm run audit` |
| Everything | | `npm run check` |

`pre-commit run --all-files` runs every hook across the repo.

- **Code smells:** ruff (bugbear, pylint rules, complexity of at most 10) and ESLint with
  SonarJS (cognitive complexity, duplication, dead code).
- **Security:** ruff's bandit rules, gitleaks secret scanning (blocks commits containing keys),
  dependency audits, and CodeQL analysis on GitHub.

### CI (GitHub Actions)

Once the repo is on GitHub, every push and pull request runs:

- [`ci.yml`](.github/workflows/ci.yml): all the checks above, plus a secret scan of the full history.
- [`codeql.yml`](.github/workflows/codeql.yml): security analysis for Python and TypeScript,
  also weekly.
- [Dependabot](.github/dependabot.yml): weekly grouped update PRs. Upgrade Expo SDK packages
  with `npx expo install --fix`, not one at a time.

## Next steps

The thinking behind these is in [docs/PHILOSOPHY.md](docs/PHILOSOPHY.md) (what a story is for)
and [docs/MONETIZATION.md](docs/MONETIZATION.md) (how NoNews pays for itself). Both are drafts
for discussion.

1. **Editorial policy review** (planned): neutrality, source balance, section scope. See
   [docs/EDITORIAL_POLICY_REVIEW.md](docs/EDITORIAL_POLICY_REVIEW.md).
2. **Personalization** (planned): topics, teams, and region, without filter bubbles. See
   [docs/PERSONALIZATION.md](docs/PERSONALIZATION.md).
3. An eval set of labelled headlines, so policy changes can be measured.
4. Host the backend (any small VM or container) and schedule `ingest`.
5. Merge the same story when several sources cover it.
6. Link Decisions stories to the primary document (bill text, ruling, rule).
7. App polish: icon and splash screen, saved stories, "report a problem" button, and an
   optional daily digest notification.

## License

NoNews, including the editorial policy, is licensed under the
[GNU Affero General Public License v3.0](LICENSE) (`AGPL-3.0-only`). You may use, modify, and
share it. If you distribute a modified version, or run one as a service that others use over a
network, you must make its source code available under the same license.
