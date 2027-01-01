# NoNews

**News that matters, without the noise.** NoNews is an app for iPhone and Android, not yet in
the App Store or Google Play
([Publishing](https://github.com/JustinGOrefice/NoNews/wiki/Publishing)), that collects news from
trusted sources and keeps only four kinds of stories:

- **Decisions**: laws, court rulings, regulations, and treaties that were actually decided.
- **Good News**: people and communities doing constructive things with real results.
- **Deep Dives**: science, technology, and ideas worth understanding.
- **Sports**: final scores, of the playoffs, the Champions League's knockout rounds and the men's
  NCAA basketball tournament from the Sweet 16 on for everyone, and of the regular season for the
  teams you follow.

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
NFL, MLB, WNBA, College Football Playoff, and the men's NCAA basketball tournament from the Sweet
16 on) or Champions League knockout match to every reader.
Everything else is deduplicated and passed through a keyword prefilter. Claude then classifies each story against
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
[GNU Affero General Public License v3.0](LICENSE) (`AGPL-3.0-only`), with the additional
permission for app stores below. You may use, modify, and share it. If you distribute a
modified version, or run one as a service that others use over a network, you must make its
source code available under the same license. The app's About screen links to the code of the
version it runs: the commit the build was made from, or this repository's main page when the
build doesn't know its commit.

### Additional permission for app stores (AGPL section 7)

The app stores' own terms add restrictions that the AGPL doesn't allow, so NoNews adds this
permission to it. The `LICENSE` file is the AGPL's own text, unchanged.

> As an additional permission under section 7 of the GNU Affero General Public License,
> version 3, the copyright holders of NoNews give you permission to convey NoNews, or a work
> based on it, through an app store or a similar distribution service, such as Apple's App
> Store or Google Play, even where the service's terms, usage rules or technical measures (such
> as digital rights management or limits on how many devices may install a copy) impose
> restrictions or requirements on recipients that the license would otherwise forbid. The
> permission covers only those restrictions and requirements of the service. Every other
> condition of the license still applies: whoever conveys NoNews this way must still offer its
> Corresponding Source under the license, and may not add restrictions of their own. If you
> modify NoNews, you may extend this permission to your version, but you are not obliged to. If
> you do not wish to, delete this permission from your version.

Contributions are accepted under the AGPL with this permission ([Contributing](https://github.com/JustinGOrefice/NoNews/wiki/Contributing)).

### Code from elsewhere

Code from elsewhere keeps its own licence. The app started from Expo's MIT-licensed template:
its notice, and the files that came from it, are in
[`app/THIRD_PARTY_NOTICES.md`](app/THIRD_PARTY_NOTICES.md). The licences of the npm packages
the app is built from are written by `app/scripts/write-licences.js` when it's built, and About
links to them: the web version serves them at `/licences.txt`, and the iOS and Android apps
show them on an Open-source licences screen built into the app, which works offline.

### Text from other publishers

The AGPL covers what the project wrote, not text written outside it that the repository keeps
to test NoNews: the feeds, pages and API answers saved from their publishers under
`backend/tests/fixtures/`, and the official records quoted in the classifier's eval cases and
results (`backend/evals/` and `.claude/hillclimb/`). That text belongs to its publishers. The news
stories in the eval cases are made up, though each names a real outlet as its source, as the
classifier sees one.

NoNews's headlines and summaries of the Mesa City Council's minutes aren't under the AGPL either.
The City of Mesa publishes the minutes under
[CC BY-NC-SA 3.0 US](https://creativecommons.org/licenses/by-nc-sa/3.0/us/), which is share-alike,
so those stories are shared under the same licence.
