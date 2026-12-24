# NoNews

**News that matters, without the noise.** NoNews is an app for iPhone and Android, not yet in
the App Store or Google Play
([Publishing](https://github.com/JustinGOrefice/NoNews/wiki/Publishing)), that collects news from
trusted sources and keeps only four kinds of stories:

- **Decisions**: laws, court rulings, regulations, and treaties that were actually decided.
- **Good News**: people and communities doing constructive things with real results.
- **Deep Dives**: science, technology, and ideas worth understanding.
- **Sports**: final scores, of the playoffs for everyone and of the regular season for the teams
  you follow.

It leaves out celebrities, feuds, outrage, horse-race politics, opinion pieces, rumors, and
clickbait. It aims to be apolitical: headlines and summaries are rewritten in neutral language
using only facts from the source, and every story links to the original.

> The editorial policy has been reviewed: the owner's decisions are on
> [Editorial Policy Review](https://github.com/JustinGOrefice/NoNews/wiki/Editorial-Policy-Review) in the wiki.

## How it works

Stories come from a short allowlist of trusted RSS feeds, plus laws signed in each state (from
Open States), city council decisions, and final scores. State and city stories are shown only
to readers there. Final scores are written straight from the score, with no classifier call: a
regular-season game goes only to readers who follow one of the teams, and a playoff game (NBA,
NFL, MLB, WNBA) to every reader. Everything else is deduplicated and passed through a keyword
prefilter. Claude then classifies each story against
the [editorial policy](backend/src/nonews/editorial_policy.md), rewrites the headline and summary
neutrally, and scores it. The API serves only stories that pass, and also takes readers' problem
reports, feedback, and anonymous weekly check-ins. Details are in
[How It Works](https://github.com/JustinGOrefice/NoNews/wiki/How-It-Works).

## Quick start

```bash
# Backend: API on http://localhost:8000
cd backend && uv sync
export ANTHROPIC_API_KEY=sk-ant-...
uv run nonews -v ingest && uv run nonews serve

# App
cd app && cp .env.example .env && npm install && npx expo start
```

## Documentation

Everything else is in the **[wiki](https://github.com/JustinGOrefice/NoNews/wiki)**. Its pages are kept in
[`wiki/`](wiki) and published from there, so edit them in this repository:

- Running NoNews: [Backend Setup](https://github.com/JustinGOrefice/NoNews/wiki/Backend-Setup), [App Setup](https://github.com/JustinGOrefice/NoNews/wiki/App-Setup),
  [Testing on a Phone](https://github.com/JustinGOrefice/NoNews/wiki/Testing-on-a-Phone), [Donate Button](https://github.com/JustinGOrefice/NoNews/wiki/Donate-Button),
  [Publishing](https://github.com/JustinGOrefice/NoNews/wiki/Publishing)
- Working on NoNews: [Development](https://github.com/JustinGOrefice/NoNews/wiki/Development) (pre-commit, checks, CI),
  [Contributing](https://github.com/JustinGOrefice/NoNews/wiki/Contributing)
- Planning: [Philosophy](https://github.com/JustinGOrefice/NoNews/wiki/Philosophy), [Monetization](https://github.com/JustinGOrefice/NoNews/wiki/Monetization), [Roadmap](https://github.com/JustinGOrefice/NoNews/wiki/Roadmap),
  [Editorial Policy Review](https://github.com/JustinGOrefice/NoNews/wiki/Editorial-Policy-Review), [Personalization](https://github.com/JustinGOrefice/NoNews/wiki/Personalization)

## Repository layout

```
backend/   Python 3.15 + uv: ingest pipeline, Claude classifier, FastAPI API, tests
app/       Expo SDK 59 (React Native + TypeScript, Expo Router): iOS, Android, web
```

## License

NoNews, including the editorial policy, is licensed under the
[GNU Affero General Public License v3.0](LICENSE) (`AGPL-3.0-only`). You may use, modify, and
share it. If you distribute a modified version, or run one as a service that others use over a
network, you must make its source code available under the same license. The app's About
screen links to this repository for that.

Code from elsewhere keeps its own licence. The app started from Expo's MIT-licensed template:
its notice, and the files that came from it, are in
[`app/THIRD_PARTY_NOTICES.md`](app/THIRD_PARTY_NOTICES.md). The web version serves the licences
of the npm packages it's built from at `/licences.txt`, written by `app/scripts/write-licences.js`
when it's built, and About links to them.
