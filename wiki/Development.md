# Development

## One-time setup

```bash
uv tool install pre-commit
pre-commit install                 # runs checks on every commit and push
cd app && npm run typegen          # Expo route types (fresh clones only)
npm run licences                   # the packages' licences list (again after npm install)
```

The app's pre-commit checks run `npm`, so Node 26 must be on the `PATH` where you commit. With
nvm that's your default after `nvm alias default 26`. A git client that doesn't load your shell
profile may not find it.

## Checks

| What | Backend (`cd backend`) | App (`cd app`) |
| --- | --- | --- |
| Lint and code smells | `uv run ruff check` | `npm run lint` |
| Formatting | `uv run ruff format` | `npm run format` |
| Types | `uv run mypy` | `npm run typecheck` |
| Tests (80% coverage floor) | `uv run pytest` | `npm test` |
| Vulnerable dependencies | `uv run pip-audit` | `npm run audit` (the app's own), `npm run audit:all` (with the build and test tools, which run in the web image's build) |
| Everything | | `npm run check` |

`pre-commit run --all-files` runs every hook across the repo.

## Backend integration tests

`backend/tests/integration/` runs one real ingest end to end (fetch, prefilter, local screen,
classify, merge, document links), then checks the API on the database it produced.

- **Recorded, not live:** the tests replay responses recorded from the real feeds and APIs
  (`tests/fixtures/recorded/`). Request headers, where the keys go, are never recorded, and
  email addresses in responses are replaced with `[email removed]` before saving: the
  fixtures are public, and a document can quote a private person's address. A test fails if
  one gets in.
- **The news outlet is made up:** its feed is written in `tests/integration/scenario.py`
  (`OUTLET_STORIES`), not recorded, so no outlet's articles are kept in the repository. The
  one recorded feed is the Federal Register's. The made-up stories' document lookups are real
  requests, recorded like the rest.
- **Claude is scripted:** the classifier, screen, matcher and document finder get stand-ins
  that decide from a hash of the headline. No paid calls, and the same answer every time.
- **The clock is frozen** at the recording time, so date windows match the recorded requests.
- **The tests check invariants** (every article decided, state laws only for that state, merged
  versions shown once, documents from official databases, a second run changes nothing), so a
  new recording needs no new expectations.
- **A request the recording lacks fails the test.** When a change makes the pipeline ask for
  something new, re-record:

  ```bash
  cd backend && uv run python -m tests.integration.record
  ```

  It needs `OPENSTATES_API_KEY`, `CONGRESS_API_KEY` and `COURTLISTENER_TOKEN` in `backend/.env`,
  takes about 2 minutes, and uses about 12 of Open States' 250 daily requests. It refuses to
  save if a key appears in a response or a service failed. It replaces `http.json.gz`,
  `meta.json` and `feeds/`, and leaves the rest of the folder alone: `gazette/` holds the Canada
  Gazette pages saved by hand for `tests/test_canada_gazette.py`. Recordings are byte-exact: the
  whitespace hooks skip them.

## End-to-end tests

`app/e2e/` drives the app's web build in a phone-sized Chromium (Playwright), against
`nonews serve` on a database of known stories (`backend/tests/e2e/seed.py`). No keys, no Claude.

```bash
cd app && npm run e2e
```

- **First time:** `npx playwright install chromium`, and on Linux or WSL its system libraries:
  `sudo env "PATH=$PATH" npx playwright install-deps chromium` (the `env` keeps nvm's Node).
- **Navigate by tapping** tabs, cards and links: `expo serve` answers only `/`, not a
  screen's own address (the live site answers both, `app/Caddyfile`). To test a screen opened
  by its address, use the `visit` helper.
- **Match visible text only** (the `shown` helper): the web stack keeps earlier screens in the
  page, hidden.
- **Stories** are in `app/e2e/stories.ts` and must match the seed. A backend test checks the
  seed.
- **When a test fails on CI,** the job keeps the Playwright report and traces for 7 days
  (artifact `playwright-report`).

## App tests

Jest with React Native Testing Library (`jest-expo`). Tests sit next to the code they test,
as `*.test.ts`, never in `src/app`: Expo Router treats every file there as a screen. Tests of
a screen go in `app/test/` instead, as `*.test.tsx`.

- **Device storage** is an in-memory AsyncStorage mock (`jest.setup.ts`).
- **Modules that keep state** (interests, saved stories, feedback, the digest) load through
  `fresh()` from `app/test/fresh.ts`, so each test starts like a new launch. Mock what a module
  imports with `jest.doMock` inside the loader.
- **Screens** ([#126](https://github.com/JustinGOrefice/NoNews/pull/126)): render the route's
  default export, as `app/test/unknown-section.test.tsx` does for the story page and the Saved
  list.
  - Mock `expo-router` (`useLocalSearchParams`, `Link`) and `expo-web-browser` with
    `jest.mock`, and answer the API by replacing `globalThis.fetch`.
  - `jest.setup.ts` stubs the web stylesheet (`@/global.css`) that `constants/theme.ts`
    imports, which Jest can't parse.
  - Coverage counts only `src/lib` and `hooks/use-feed.ts`, so screen tests don't add to it.
- **Testing Library 14 is async:** `await renderHook(...)`, `await render(...)`,
  `await fireEvent.press(...)`, and `await act(...)`.
- **Story fixtures:** `article(id, overrides)` from `app/test/article.ts`.
- **`EXPO_OS` is fixed when the code is compiled** ("ios" under Jest), so code that depends on
  the platform through it can't be switched in a test. `Platform.OS` can: use
  `jest.replaceProperty`.

- **Code smells:** ruff (bugbear, pylint rules, complexity of at most 10) and ESLint with
  SonarJS (cognitive complexity, duplication, dead code).
- **Security:** ruff's bandit rules, gitleaks secret scanning (blocks commits containing keys),
  dependency audits, and CodeQL analysis on GitHub.

## CI (GitHub Actions)

Every push and pull request runs:

- [`ci.yml`](https://github.com/JustinGOrefice/NoNews/blob/main/.github/workflows/ci.yml): all the checks above, plus a secret scan of the full history.
  The rules on `main` are kept in [`.github/rulesets/`](https://github.com/JustinGOrefice/NoNews/tree/main/.github/rulesets).
  "Protect main" is the same file as in the owner's other repositories and requires these jobs
  by name: `Lint, types, tests` (the backend), `Audit dependencies` (backend and app),
  `Secret scan`, `Review dependencies`, `Analyze code` (passes when both CodeQL analyses do)
  and Claude's `review`.
  "Repository checks" is NoNews's own and requires the App, End-to-end and Deploy jobs. Renaming a job
  blocks merges until the ruleset is updated too. GitHub doesn't read these files: after
  changing one, apply it in the repository's settings under Rules, or with the REST API. Add a
  new required job to the ruleset only after it's on `main`.
- [`codeql.yml`](https://github.com/JustinGOrefice/NoNews/blob/main/.github/workflows/codeql.yml): security analysis for Python and TypeScript,
  also weekly.
- [`claude-review.yml`](https://github.com/JustinGOrefice/NoNews/blob/main/.github/workflows/claude-review.yml): Claude reviews each pull request and approves it if it
  finds nothing. "Protect main" requires its `review` job too, and "Require an approval" needs
  one approval. A pull request that changes recorded feeds, eval cases or eval results is
  reviewed but not approved ([[Contributing]]).
- [`wiki.yml`](https://github.com/JustinGOrefice/NoNews/blob/main/.github/workflows/wiki.yml): on a merge to `main` that changes `wiki/`, publishes those
  pages to the wiki ([[Contributing]]).
- [Dependabot](https://github.com/JustinGOrefice/NoNews/blob/main/.github/dependabot.yml): weekly grouped update PRs for the Python and npm
  packages, the GitHub Actions, the backend image's base and uv (`backend/Dockerfile`), and the
  deploy's images (`deploy/compose.yaml`). Upgrade Expo SDK packages with `npx expo install --fix`,
  not one at a time: `npm run check` fails when a package the Expo SDK pins is at another minor
  or major than the SDK expects, and Dependabot proposes only patches for those (#244).
  Dependabot doesn't update gitleaks: bump it in `.pre-commit-config.yaml` and in `ci.yml`
  with the release's checksum together, since CI fails when the two differ.

Workflows may use only GitHub's own actions (`actions/*`, `github/*`), Claude's
(`anthropics/claude-code-action`, with the `oven-sh/setup-bun` it runs), the owner's,
`astral-sh/setup-uv` and `dependabot/fetch-metadata`. Each is pinned to a commit with its version
in a comment (`actions/checkout@3d3c42e… # v7.0.1`), so a tag its owner moves changes nothing
here, and Dependabot updates the two together. Any other action has to be added in the
repository's Actions settings first, or the workflow fails to start.

See [[Contributing]] for how changes get into `main`.
