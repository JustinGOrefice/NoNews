# Backend setup

Python 3.15 + [uv](https://docs.astral.sh/uv/). The Python version is pinned in
`backend/.python-version`, and `uv sync` downloads it if it isn't installed. The backend is the ingest pipeline, the Claude
classifier, and a FastAPI API. The API serves the feed and also takes problem reports,
feedback, and weekly check-ins.

```bash
cd backend
uv sync
export ANTHROPIC_API_KEY=sk-ant-...        # from https://platform.claude.com
uv run nonews -v ingest                    # fetch feeds and classify new articles
uv run nonews serve                        # API on http://localhost:8000
```

## Keys for primary-document links

Decisions stories link to the official document they come from (see [[How It Works]]). The
Federal Register and the Supreme Court's own lists of its decisions (supremecourt.gov) need no
key. The other two databases are used once their keys are set:

| Database | Documents | Key | Where to get it |
|---|---|---|---|
| Congress.gov (and GovInfo) | U.S. bills | `CONGRESS_API_KEY` | https://api.congress.gov/sign-up/ (free; emailed) |
| CourtListener | Federal and state court rulings (the Supreme Court's when its lists have none) | `COURTLISTENER_TOKEN` | Free account at courtlistener.com; the token is in your profile |

## Key for state laws (local decisions)

Readers who choose a U.S. state see the laws it enacts (see [[How It Works]]). They come from
[Open States](https://openstates.org/) and need a free key: create an account, then request an
API key in your profile. Set it as `OPENSTATES_API_KEY`. Without it, ingest skips state laws.

The free tier allows only a few requests a minute (six in 30 seconds already hit the limit) and
**250 a day**. Ingest spaces requests 12 seconds apart, so a pass over all 50 states and D.C. takes
about 11 minutes, and asks each state once a day however often ingest runs (51 requests, plus extra
pages for states in session). After the minute's limit, the remaining states wait for the next
run. After the day's limit, state laws stop until the next UTC day. If Open States refuses the key
(401 or 403), the run stops at the first state instead of trying all 51; fix the key and the next
run asks every state ([#182](https://github.com/JustinGOrefice/NoNews/issues/182)). A state that
answers with another error waits its usual day, like one that answered.

Each state's bills are read in the order Open States last updated them, from where its last poll
stopped ([#165](https://github.com/JustinGOrefice/NoNews/issues/165),
[#183](https://github.com/JustinGOrefice/NoNews/issues/183)). A signing recorded days late still
updates its bill, so it's read, and counts if it's under 30 days old. A state with more than 100
updated bills in a day (5 pages) continues on the next run, not the next day, so a busy session
costs more requests but skips nothing. In December, California updated about 70 bills a day, Ohio
26 and Massachusetts 12. If the day's limit stops the run, the states left wait, and start from
where they stopped.

Open States sometimes re-imports a whole state: New York updated 10,265 bills between November 25
and December 3, 2026, about 500 requests' worth. When more than 400 bills changed since a state's
last poll and at least three quarters of the first page had no action since then (New York's
re-import: 19 of 20), that poll reads the bills with recent actions instead (the read used before
#165), and the next poll starts from then. A backlog after days unpolled, or a real signing day,
updates bills because they had actions, so it's read by update time over as many runs as it takes.
A late-recorded signing that lands during a re-import can still be missed.

Fetching state laws by hand, or recording test fixtures, uses the same daily allowance.

## Tokens for city councils (local decisions)

Readers who choose a covered city see what its council passes. These decisions come from the
[Legistar Web API](https://webapi.legistar.com/Help), which needs no key for 17 of the 19
cities. New York and Philadelphia require a free token, and ingest skips them without it:

| City | Variable | How to get it |
| --- | --- | --- |
| New York City | `LEGISTAR_TOKEN_NYC` | The form at https://council.nyc.gov/legislation/api (the key arrives by email). The Council asked anyone with a key from before 14 December 2026 to register again for a new one. Neither its page nor Legistar's says that keys expire |
| Philadelphia | `LEGISTAR_TOKEN_PHILA` | No published process: ask the City Council's Chief Clerk |

Legistar takes the token only in the URL. NoNews never logs or stores that URL: its errors
leave it out, and the CLI turns off httpx's request log. Each city is asked at most every
6 hours, about 76 requests a day in all, and once a day for vetoes. In Seattle, Milwaukee, Columbus,
Nashville and Kansas City that check also takes a request for each story published in the last 60
days that the mayor could veto, so only a city readers chose adds any
([#285](https://github.com/JustinGOrefice/NoNews/issues/285)).

**Legistar refused every request from NoNews from about 8 to 26 December 2026**, with or without a
token ([#283](https://github.com/JustinGOrefice/NoNews/issues/283)). It refuses some client
names and not others: names like `NoNewsBot/0.1` got a 403, and plain `NoNews` got data. Since 26
December NoNews asks Legistar under its bare name (`LEGISTAR_USER_AGENT` in
[`fetch.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/fetch.py)). That
day the server got an answer for Seattle, and for New York with its token, and a development machine
got one for all 19 cities that need no token. The 24 covered cities now stand like this:

- **Read through Legistar (20):** the 17 Legistar cities that need no token (Baltimore, Boston,
  Columbus, Denver, Fresno, Kansas City, Louisville, Madison, Milwaukee, Nashville, Newark,
  Oakland, Phoenix, Pittsburgh, Richmond, Saint Paul and Seattle), New York with its token, and
  Sacramento and San José, whose minutes come from there.
- **Read from the city's own site (3):** Chicago, Houston and Mesa.
- **Never asked (1):** Philadelphia, which has no token yet
  ([#81](https://github.com/JustinGOrefice/NoNews/issues/81)).

NoNews won't pass as another client: the bare name is its own, and if Legistar refuses that too,
don't look for another that gets through. A refused city is asked again after its usual interval, 6
hours, or a day for Sacramento and San José, and `nonews sources` lists it under "Failing now" until
it answers.

**Readers are offered only the cities that bring decisions**
([#283](https://github.com/JustinGOrefice/NoNews/issues/283),
[#81](https://github.com/JustinGOrefice/NoNews/issues/81)). The council of a city that gets
nothing, now only Philadelphia, is marked `"offered": false` in `/v1/sources`, so the app's city
picker doesn't offer it. About still lists it, since its stories still reach readers who picked it
earlier. Nothing else changes: the worker still asks every city it has a token for, the city's
stories stay in its readers' feeds, and a reader who picked it earlier keeps it, with a note under
Your city that it gets no new decisions for now. Two sets in
[`sources.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/sources.py)
say which cities wait:

- `SERVICES_ON_HOLD`: services that refuse NoNews, none now. If Legistar refuses again, put
  `"legistar"` here: its cities wait, and so do Sacramento and San José.
- `TOKENS_NOT_SET`: cities whose token the server hasn't got, or that is refused, now
  `{"philadelphia"}`. The API isn't given the tokens (`deploy/compose.yaml`), so this is set by
  hand.

**To offer a city again:** once the city answers with its token, take it out of `TOKENS_NOT_SET`
and deploy: `"philadelphia"` when its token is set. The app reads the list from the server, which
lets a phone keep it for up to a day, so no new build is needed. A build of the app from before
this change still offers every city.

**To check a city's token,** ask Legistar with it on the server, from the `deploy` folder. This
prints the answer's status and never the token: `200` means it works, and `403` that it's missing,
mistyped or refused.

```bash
docker compose exec worker python -c 'from nonews.backends import make_city_fetcher; l = make_city_fetcher().legistar; print(l.http.get("https://webapi.legistar.com/v1/nyc/bodies", params={"token": l.tokens.get("nyc", "")}).status_code)'
```

**What a council passes during an outage is read once its city answers again.** Each poll looks
back 10 days (Houston, Mesa and San José 45, Sacramento 90), counted from the city's last answer
and not from the day of the poll. A city that has never answered counts from the first time it
failed. For the cities Legistar blocked that is 17 December, when the server first started, so
their first good poll reads back to 7 December (San José to 2 November, Sacramento to
18 September). Two limits:

- **A gap of up to 90 days is made up** (`CITY_GAP_MAX`). In a longer one, the oldest decisions
  aren't read. That limit is reached in mid-March 2027 for the block.
- **Decisions more than 30 days old are stored but not shown,** unless they were posted late and
  so are listed as new (see [[How It Works]]). They wait unclassified, like any local backlog,
  and only a city that readers asked for is classified at all (see [[Personalization]]).

The first good poll is usually still one request a city. A Legistar city with more than 1,000
items in that time takes one more for each further 1,000, and San José and Sacramento read each
minutes file from the longer time once.

## Other countries' new Acts and regulations (no key)

Readers in Canada, Australia, Ireland and the United Kingdom see the Acts their parliament
enacts (see [[How It Works]]). LEGISinfo, the Federal Register of Legislation's API, the
Oireachtas API and legislation.gov.uk's feed need no key. Each is asked at most every 6 hours,
one request each: 16 requests a day in all, plus up to three, a second apart, for the text of
each new Canadian or Australian Act (about 30 Acts a month). LEGISinfo answers with every bill
of the session at once, about 1 MB. All of these addresses answered the server on 2026-12-17,
and the UK reader had read its first 3 Acts there by then
([#218](https://github.com/JustinGOrefice/NoNews/issues/218)). They are classified only once a
reader in the UK asks for their stories: check them after that with
`uv run nonews sources --verdicts gb-legislation`.

Readers in Canada and Australia also see their country's new regulations: Canada's from the
Canada Gazette, Part II, and Australia's legislative instruments from the Federal Register of
Legislation's API ([#289](https://github.com/JustinGOrefice/NoNews/issues/289)). Neither needs a
key. Each is asked at most every 6 hours: 5 requests for the Gazette and 3 for the register on
21 December 2026, plus one, a second apart, for each new regulation's explanation (about 1 a
day for Canada and 3 for Australia, once routine titles are left out). The first fetch looks
back 30 days and asks for about 150 explanations, a few minutes once. Check them after it with
`uv run nonews sources --verdicts ca-gazette` (or `au-instruments`) once a reader there has
had them classified.

## Key for team results (final scores)

Readers who follow an NBA, NFL, MLB or WNBA team get its regular-season final scores in Sports
(see [[Personalization]]), and every reader gets those leagues' playoff scores
([#404](https://github.com/JustinGOrefice/NoNews/issues/404)). They come from
[BALLDONTLIE](https://www.balldontlie.io/): create a free account, then copy the key from the
dashboard. Set it as `BALLDONTLIE_API_KEY`. Without it, ingest skips those four leagues.

Playoff scores are their own sources (`playoffs-nba` and so on, `POSTSEASON_SOURCES` in
`sources.py`), asked for with each league's postseason filter, and only in the months its
playoffs can have games: the NFL in January and February, the NBA April to June, the WNBA
September and October, MLB September to November. That adds one request an hour per league in
those months, and for the NFL its schedule's (below). They're written up like the other scores,
with no AI call, and shown in the main Sports feed. The NBA's play-in and NBA Cup final aren't
included, nor is an NFL playoff game whose sides aren't both NFL clubs, such as the Pro Bowl. All
four filters were checked with real answers on 2026-12-26, and the NBA's left out the play-in's days
([#423](https://github.com/JustinGOrefice/NoNews/issues/423)). The Champions League's knockout
rounds are a postseason source too, from football-data.org. So are the College Football Playoff,
from College Football Data, and the men's NCAA basketball tournament, from College Basketball Data
(all below).

The Super Bowl is written up without "at home" or "on the road", since its stadium is picked years
ahead, whichever teams play ([#486](https://github.com/JustinGOrefice/NoNews/issues/486)). So is any
other NFL game that isn't at the home team's own stadium, such as the ones played abroad. A team's
own stadium is the one where the season's schedule puts more than half of its home games. If the
schedule can't be read, the scores are published without those words.

The free tier covers game results for those four leagues, at 5 requests a minute. Ingest spaces
requests 13 seconds apart and asks each source at most once an hour, for yesterday and today
(UTC): the four regular-season sources all year, and each playoff source in its months. That's
4 requests an hour, 5 in a month with one league's playoffs (January, February, April to June,
November), and 6 in September and October, when the WNBA's and MLB's overlap. While a finished NFL
game is among those two days', it's 3 more an hour, for the season's schedule (above). A list of
games can take up to three pages (`MAX_PAGES` in `results.py`): two days of any league's games fit
in one, and the NFL's schedule needs all three. Its terms allow commercial use on the free plan,
with no attribution required. Other leagues cost $9.99 a month each (the NWSL isn't covered).

After an outage, the service's or the worker's, a source is asked from the day before it last
answered, up to 7 days back (`RESULTS_GAP_MAX` in `pipeline.py`), so the scores in between still
come in ([#487](https://github.com/JustinGOrefice/NoNews/issues/487)). So are football-data.org's
sources (below). The two college services' readers look back a week on every run instead.

Scores are written from the game data with no AI call, so they add nothing to the Claude bill.
Each regular-season request asks for the regular season only, since by default MLB's includes
spring training. The NBA's would also include its play-in and the NBA Cup final. A game marked as
another season type is skipped as well ([#184](https://github.com/JustinGOrefice/NoNews/issues/184)).
A game asked for again with a different score (a stat correction, or one marked final before
its last points) has its write-up replaced, and the old one is kept as a public correction
([#428](https://github.com/JustinGOrefice/NoNews/issues/428)). The same game with new wording
alone is left as it is.

Put the keys in `backend/.env`, one `NAME=value` per line. `nonews` reads that file at startup, and
git ignores it. A variable already set in your shell wins over the file.


### Premier League and Champions League (football-data.org)

Readers who follow a Premier League club get its league results the same way
([#74](https://github.com/JustinGOrefice/NoNews/issues/74), decided 2026-12-21). They come from
[football-data.org](https://www.football-data.org/)'s free tier: register at
football-data.org/client/register (it asks for an email address), then set the key it sends as
`FOOTBALL_DATA_API_KEY`. Without it, ingest skips both leagues. The free tier has the
Premier League at 10 requests a minute, with scores "delayed" (it doesn't say by how long), so
ingest asks once an hour for the finished matches from two days back to today (further back after
an outage, as above): 1 request an hour.

Every reader gets the Champions League's knockout scores, from the play-offs in February to the
final ([#404](https://github.com/JustinGOrefice/NoNews/issues/404)). They're a source of their
own (`playoffs-champions-league`), asked for once an hour from February to June only, so 2
requests an hour go to football-data.org in those months. Each request reads the whole season:
a second leg's score says who goes through on aggregate, which takes the first leg's score. The
league phase and the qualifying rounds aren't included. The service counts a shootout's goals in
its full-time score (the 2026 final, 1-1 and 4-3 on penalties, is given as 5-4), so NoNews adds
the match up from its parts. The first scores are due with the play-offs on 16 February 2027:
`uv run nonews sources --verdicts playoffs-champions-league` lists them. Without `--verdicts`,
the report shows a scores source only when its last fetch failed. The 2026-27 season's clubs all
have their English names (`EUROPEAN_CLUBS` in `teams.py`). A later season's new clubs keep the
service's names until they're added there.

Its terms (on the registration page) ask that:

- the app credits it with "Football data provided by the Football-Data.org API" where readers
  see the data (each score's page and its "Why is this here?" do, and the About tab's sources),
- a key serves one application and is never kept in a code repository (it goes in
  `deploy/.env` on the server only),
- club crests aren't used without their owners' consent (NoNews shows none).

If the account is ever cancelled, its scores may no longer be shown. The key has been on the
server since 2026-12-22, and the first five scores came in with the right club names. To check
the league later, run `uv run nonews sources --verdicts results-premier-league`.

### College Football Playoff (College Football Data)

Every reader gets the College Football Playoff's final scores, from the first round in December to
the final in January ([#461](https://github.com/JustinGOrefice/NoNews/issues/461)).
They come from [College Football Data](https://collegefootballdata.com/)'s free tier: ask for a key at
collegefootballdata.com/key (it takes an email address), then set it as `CFBD_API_KEY`. Without
it, ingest skips the playoff, and the men's NCAA basketball tournament below.

The free tier allows 1,000 calls a month for each person, and its terms forbid a second account to
get more. So if another project of yours has a key, use the same one here. NoNews shares its owner's
with SportsTools, whose script stops while 450 calls are left. NoNews asks every two hours, in
December and January only, and a failed request waits as long, so it never makes more than 372 in a
month.

The source is `playoffs-college-football`. Each answer is the season's whole playoff. The service
doesn't say how soon a finished game gets its score, so ingest takes games from the last week. The
regular season and the other bowls aren't included. The reader wrote up all 11 games of the 2025
season's playoff correctly on 2026-12-26. To see this season's, run
`uv run nonews sources --verdicts playoffs-college-football`.

Its [terms](https://collegefootballdata.com/terms) (read 2026-12-26) allow an app to show its data,
commercial use included. They ask that the key is never published, and that the data isn't resold
or passed on as a dataset. A credit isn't required, but NoNews gives the one they suggest, "Data
provided by CollegeFootballData.com", in the same places as football-data.org's.

### Men's NCAA basketball tournament (College Basketball Data)

Every reader gets the final scores of the men's NCAA tournament ("March Madness") from the Sweet 16
to the final, 15 games ([#464](https://github.com/JustinGOrefice/NoNews/issues/464)). The earlier
rounds are left out: 32 games in two days would crowd out the rest of Sports.

They come from [College Basketball Data](https://collegebasketballdata.com/), College Football Data's
sister site. The key is the same `CFBD_API_KEY`, and so is the allowance: 1,000 calls a month for both
sites together. NoNews asks every two hours from 20 March to 16 April only, at most 192 times in a
month, and never in the football playoff's months.

The source is `playoffs-college-basketball`. A game's round is only in a line of text, such as "NCAA
Men's Basketball Championship - East Region - Sweet 16". The reader goes by the round's name at the
end, and logs "is in an unknown round" for one it doesn't know. It wrote up the last 15 games of the
2022, 2025 and 2026 tournaments correctly on 2026-12-26. Two things can't be known before the 2027
one: how soon a finished game gets its score, and whether the round names stay the same. **Check on
26 March 2027**, the morning after the first Sweet 16 games:
`uv run nonews sources --verdicts playoffs-college-basketball`.

Its [terms](https://collegebasketballdata.com/terms) (read 2026-12-26) are the same as the football
site's, and NoNews gives the credit they suggest, "Data provided by CollegeBasketballData.com". It has
no women's games that its documentation shows.

## Corrections (the NoNews editor)

```bash
uv run nonews correct ARTICLE_ID --note "The vote was 6-3, not 7-2." --summary "The council voted 6-3 ..."
uv run nonews retract ARTICLE_ID --note "The source withdrew its report."
uv run nonews retag ARTICLE_ID --note "A club's staff is sports, not work." --topics
```

Readers' problem reports (the app's "Report a problem" form):

```bash
uv run nonews reports            # open reports, oldest first, and the last 7 days' report rate
uv run nonews reports --all --days 30 --story ARTICLE_ID --note "vote"   # find one, resolved too
uv run nonews resolve 12 --note "corrected"
uv run nonews delete-report 12   # at its writer's request: asks first (--yes doesn't)
```

`--story` finds reports on that article or on any other version of the same story; `--note`
matches part of the note, in any case. `delete-report` is for a reader who asks for their report
to be removed ([[Privacy]]); the steps are on [[Hosting]] ("A request to delete a report").

`correct` changes NoNews's headline, summary or why-it-matters (`--headline`, `--summary`,
`--why`); `retract` takes the story out of the feed. Both publish the note and keep the earlier
wording; nothing is changed silently. See them at `/v1/corrections` or on the app's Corrections
page.

`retag` fixes a story's topics or regions (`--topics`, `--regions`; the flag with nothing after it
clears them) when the classifier filed it wrongly, such as a sport's own finances under "Economy
& business" ([#350](https://github.com/JustinGOrefice/NoNews/issues/350)). Tags only decide where
a story sorts and which chips it shows, so this isn't a public correction: the old tags and the
note are kept in the database, and readers see no notice. It changes the one version named and
lists the story's other versions with their tags, to fix those too. A topic must be one of the
followable topics (`interests.py`). A source revision reclassifies the story, and its tags then
come from the new verdict.

An election result that later changes uses the same two commands
([#219](https://github.com/JustinGOrefice/NoNews/issues/219)). If the desks withdraw a race call,
the loser takes back a concession, or a recount or court overturns a result, `retract` the story
with a note saying what changed. Use `correct` when the story still stands but a detail was
wrong, such as the margin or who called it. The new result goes in on its own once it meets the
Elections ruling. A race call goes in only once the loser has conceded
([#271](https://github.com/JustinGOrefice/NoNews/pull/271)), which should make this rare.

## Readers' feedback, weekly metrics, costs and balance (editor only)

```bash
uv run nonews feedback --days 7    # "this was useful", "not for me" and section-length answers
uv run nonews metrics --weeks 8    # readers, returning readers, useful taps, report rate, by week
uv run nonews costs --months 3     # what the Claude calls cost, by month, task and model
uv run nonews costs --days 7       # the same by UTC day, to spot a run that missed the cache
uv run nonews balance --days 30    # whose decisions and causes were published, and silent topics
uv run nonews balance --sample 30  # 30 tagged stories with their tags, to check the tagger
uv run nonews sources --days 30    # what each source yields for its cost, and which are failing
uv run nonews sources --verdicts au-legislation  # one source: each article and its verdict
uv run nonews documents --days 30  # document links found, and the countries with no database
uv run nonews regulation-titles --days 90  # Australia's regulation titles, routine-title rules counted
```

`nonews balance` reads hidden tags that a Haiku tagger adds during `ingest`, after
classification (`tag` in `nonews costs`, about $0.0002 a story). Stories still waiting for tags
are counted separately. Stories from a source shown only to one country's readers are listed
by country, and each country's split is marked `REVIEW` on its own once it is past 60/40 with
20 or more stories with a side. See [[Philosophy]] 2.1 and 2.3. The tagger's models can be
changed with
`NONEWS_TAG_SIDE_MODEL` and `NONEWS_TAG_TOPIC_MODEL` (both `claude-haiku-5-5`). A second Haiku
call gives each published story its format, quick update or long read, for the app's format
preference (`format` in `nonews costs`; model `NONEWS_FORMAT_MODEL`, default `claude-haiku-5-5`).

The public version of these counts, the app's Balance page, is built but off
([#155](https://github.com/JustinGOrefice/NoNews/pull/155)). It serves only totals: the national
split with the 60/40 and under-20 rules, state and city splits separately, the splits of
sources shown only to one country's readers (Canada's Acts, for example) by country, each under
the same two rules on its own, the spread of Decisions, and every topic's reject rate. The
tags, costs and silent-gap flags stay private.
`GET /v1/balance` answers 404 and About shows no link until `NONEWS_PUBLISH_BALANCE=1` (below).
Turn it on only after the month-after-launch check of the tags in
[#90](https://github.com/JustinGOrefice/NoNews/issues/90). For that check,
`nonews balance --sample 30` lists tagged stories from the window with the source's own headline
and summary (what the tagger read) and the tags it gave, to compare with
`backend/src/nonews/tagging_policy.md` and, for who governs a country,
`backend/src/nonews/who_governs.md`. Stories tagged left, right, both and neither get equal
shares, so both sides are read however lopsided the month was. The pick is by a hash of each
story's id, so the same window gives the same stories. It's private, like the tags.

`nonews documents` counts the Decisions articles the document finder covers by where their lookup
stands: linked, searched and not found, waiting for a key, skipped, or never looked up and now
past the 7 days the finder tries. Those skipped as `other`
(a document with no database here) are also counted by country and by the issuer the finder
named: the countries that come up most are where a new database would link the most stories
([#84](https://github.com/JustinGOrefice/NoNews/issues/84)).

`nonews regulation-titles` is a look at another country's regulations as the source of them
reads them, not a reading of NoNews's own articles: it asks Australia's Federal Register of Legislation for the titles of the legislative
instruments registered in the window and counts how many each rule for routine titles would
reject before the classifier ([#289](https://github.com/JustinGOrefice/NoNews/issues/289)). It
calls no classifier, reads and writes no database and costs nothing. Below the counts it lists
the titles no rule matches, which are what the classifier would be paid to read;
`--matched` lists what each rule matches instead, to see what a rule would wrongly throw
away. The rules live in `regulation_titles.py` (`ROUTINE`), and the source of Australia's
regulations applies them: an instrument they match is rejected with no classifier call. The
owner chose them on 21 December 2026 from 90 days of titles (510 for
Australia, 120 for Canada), as `CHICAGO_ROUTINE` was chosen from Chicago's. Each is a family of
titles that never changes things for many people: APRA's reporting and prudential standards,
ASIC's relief instruments, the PBS's prices and stock levels, veterans' Statements of
Principles, fishery catch limits, airworthiness directives and the like. A title that might
matter is left to the classifier, so some families were left out on purpose: repeals (one
ended the Rifle Company Butterworth determinations), the monthly listing of new PBS medicines,
payments to the states other than the numbered instalments, food standards other than residue
limits and processing aids, and Canada's orders fixing the day an Act comes into force. On
those 90 days the rules leave about 2.7 titles a day for Australia and 0.8 for Canada.

`--country ca` reads Canada's regulations instead, from the Canada Gazette, Part II, with its
own rules in `canada_gazette.py`. The Gazette has no API: the reader takes the editions listed
in the Gazette's feed and on its page of the year's issues, then each regular issue's index page
for the numbers and titles of the regulations in it. The feed falls behind: on 21 December 2026
it still ended at the issue of 2 December, and the issue of 16 December was only on the year's
page. So the reader reads this year's page, and last year's when the window reaches into it. An
extra edition has no index page: the feed and the year's page list each of its regulations, and
the reader opens those at their own pages. The feed is kept by hand and has misspelt folders and
pages (`2025-03-15x2`, `sor-dor242`), so an edition is matched across the two lists by its
folder in one spelling, and the year's page's addresses are used first. A regular issue lists
again a regulation an extra edition published before it; it is counted once, from the extra
edition, and not at all when the extra edition is before the window. An entry the index marks
"erratum" corrects a regulation published before, so it isn't counted as a new one. The index
writes a title with its subject first ("Employment Equity Regulations — Regulations Amending
the"); the report shows it in the order it is read in. The reader was first written against made-up records and
gave titles with the index's other columns in them. It now rests on the Gazette's own feed, an
index page and its not-found page as saved on 17 December 2026, and on the page of the one
regulation in the extra edition of 7 December 2026 as saved on 20 December, and the page of
2026's issues as saved on 21 December (`backend/tests/fixtures/recorded/gazette/`). The saved
index page, regulation's page and year's page aren't exact copies: the site's inline search-box
script was taken out of each, because the code scan reads a saved page's scripts as this
repository's code. A regulation of an extra edition gets its title from its own page's main
heading, and only when that heading carries the regulation's own number, as the saved page's
does ("…: SOR/2026-242"). **That part rests on one real page:** a page whose heading is written
another way shows as a `!` line, not as a wrong title. Where the reader can't read something the
report says so in a line starting `!` (an issue whose index page isn't where the reader looked,
an issue with no regulation found, entries with no title, a regulation of an extra edition whose
page or title it can't read, a feed item it can't place, a year's page that isn't there once the
feed lists an issue of that year or that lists no edition, issues that don't reach back the
whole window) and doesn't count a part as the whole. It reads the newest 60 editions at most, so
a long `--days` is cut there.

Feedback, check-ins and the regions readers ask for (`wanted_scopes`, only a region and a day) are anonymous (see [[Personalization]] and [[Roadmap]] item 10). The worker deletes feedback, reports and check-ins over 12 months old each night and keeps their weekly counts (`weekly_totals`), so `nonews metrics` and `nonews feedback` still count those weeks, by whole weeks ([#421](https://github.com/JustinGOrefice/NoNews/issues/421)). Costs
are recorded during `ingest` from each Claude response's token counts, at the list prices in
`backend/src/nonews/costs.py` (`PRICES`). Update those when Anthropic's prices change. Cost
figures are private and never published or served by the API ([[Monetization]]). The Anthropic
console is the actual bill; `nonews costs` splits it by what each call was for, batch or single
call, and input tokens into new, written to the prompt cache, and read from it. Its "hit" column
is the share of cached tokens that were reads: well under 100% means runs started with a cold
cache, which costs 40 times more for the policy ([#114](https://github.com/JustinGOrefice/NoNews/issues/114)).

`nonews sources` follows each source's articles fetched in the window: how many the free
keyword rules rejected, and for state and city sources the title rules and the Haiku screen;
how many are waiting; how many the classifier judged and published; the include rate; and an
estimated classifier cost, the window's average classify call and review call times those
counts ([#115](https://github.com/JustinGOrefice/NoNews/issues/115)). A call made again (a
refusal, an unusable answer, a revised story) isn't added, so a long window's total can be a
little under `nonews costs`. Sources come worst first: the lowest include rate, which is the
highest cost per published story. One under 5% on at least 20 verdicts is marked, the starting
point of the source criteria ([[Editorial Policy Review]]). National sources that fetched
nothing are named: a feed that stays empty is probably broken.

The "waiting" column counts articles with no verdict stored yet. In a batch, a rejection is
stored as soon as the batch is read, but a story the classifier accepts is stored only after its
review. So while an ingest runs, the include rate counts mostly rejections and can show 0.0% for
a source whose accepted stories are still in this column: read the rate once it is back to 0.
A state, city or country item counts as waiting only while a reader there wants it
([#116](https://github.com/JustinGOrefice/NoNews/issues/116)). The others are counted as
fetched and nothing more, as are articles the classifier failed on.

`nonews sources --verdicts <source id>` lists one source's articles from the window instead,
newest first ([#288](https://github.com/JustinGOrefice/NoNews/issues/288)). Each has the
source's own title and the description the classifier read with it, and what became of it:
included (with its category and substance), rejected and why, rejected before the classifier by
a free rule, waiting (here with the local items no reader wants yet), or failed. It is how a new
source's trial is read: whether a thin description is enough to judge an item by, and which
titles a rule could reject for free. The ids are those in the table. `--days` works with it.

Below the table, "Failing now" lists the sources whose latest fetch failed, longest first: since
when, when each last worked, and the latest error
([#159](https://github.com/JustinGOrefice/NoNews/pull/159)). Every ingest records each source's
outcome, so this outlasts the run's own report and Docker's logs. One source failing never
stops the run: the others are still fetched and everything is still classified. A state, city
or scores source that answers with something unexpected (a maintenance page in place of JSON,
a broken minutes file) waits its usual interval before it's asked again
([#164](https://github.com/JustinGOrefice/NoNews/issues/164)). So does a city that refuses the
request (401 or 403: a block, or a token it won't take), since a source that says no isn't
asked every 30 minutes; once the token is fixed or the block lifts, the city comes back within
that interval, 6 hours for most
([#305](https://github.com/JustinGOrefice/NoNews/issues/305)). For Houston, Mesa, Sacramento and
San José, a list with no council minutes in it at all counts as an unexpected answer too: the page
or the files have changed, and the council would otherwise look like one with nothing new
([#490](https://github.com/JustinGOrefice/NoNews/issues/490)). A source failing for 14 days or
more is marked `!`: the source criteria drop a feed broken that long with no fix in sight. On a
server with the mail settings, the worker also emails the editor about a source once it has failed
for 3 days ([#467](https://github.com/JustinGOrefice/NoNews/issues/467), [[Hosting]]). A city's daily
veto or override check that fails is listed by itself ("denver-council veto check") while the city's
decisions are read. If they fail too, only the city is listed. A check whose latest failure is over 2
days old, because the city was down or its token was removed, isn't listed until it fails again.
Two things don't count as a source failing:
- **An API's rate limit (429).** NoNews used up its own quota, so the error is in that run's report
  only. A feed or a city that answers 429 does count: NoNews has no quota there, so it's being
  turned away. The run then asks nothing more of that city's service, and goes on to the cities on
  other services. The next run asks again, unlike after a 401 or 403, and starts with the cities
  that weren't failing ([#489](https://github.com/JustinGOrefice/NoNews/issues/489)).
- **A source NoNews stopped asking**, for example after its city token or API key was removed.
  When its latest failure is more than two days old, it's listed apart, under "Not asked since
  failing", and never marked.

Every request NoNews makes, feeds and APIs alike, sends the User-Agent
`NoNewsBot/0.1 (+https://github.com/JustinGOrefice/NoNews; RSS reader)`, so a site owner can see
who's asking. Legistar is the exception: it gets plain `NoNews` ([#283](https://github.com/JustinGOrefice/NoNews/issues/283)).

## Options

- `uv run nonews ingest --fetch-only`: fetch and store without calling Claude (free).
- `--per-source 15 --classify-limit 200`: cap how much one run fetches and classifies.
- `NONEWS_EFFORT=medium`: more careful classification at higher cost (default `low`).
- `NONEWS_DB=path/to/nonews.db`: database location (default `./nonews.db`).
- `NONEWS_BATCH=0`: one Claude call per article, with results right away. By default `ingest`
  sends all articles as one batch, at half the cost; most batches finish in a few minutes, a few
  take up to an hour, and `ingest` waits (with `-v` it logs the batch id). The batch id is saved
  in the database, so an `ingest` stopped while it waits collects that batch on its next run
  instead of paying for it again. A batch still running 3 hours after it was sent is cancelled.
  The answers that already finished are still used, since they're paid for, and only the
  articles that didn't run are classified on the next run ([#88](https://github.com/JustinGOrefice/NoNews/pull/88)).
  A failed poll is tried again on the next poll. If polling keeps failing (5 minutes), or the
  results can't be read, classifying stops for that run and the rest of it carries on; the batch
  stays saved, and the next run collects it and records its cost once
  ([#162](https://github.com/JustinGOrefice/NoNews/issues/162)).
- `NONEWS_WARM_CACHE=1`: warm the prompt cache before a batch (default: off). A batch's requests
  run at once, so when the policy has left the cache most of them pay to write it and none
  read it. With this on, when no classify call was recorded in the last 50 minutes, `ingest`
  sends the batch's first article as a single call and submits the batch for the rest once it
  has answered; the same for the review. The single call costs the full price, not the batch's
  half (about $0.003 more each time), and shows in `nonews costs` as a single call. A batch of
  one article isn't warmed, and a failed warm-up leaves the article in the batch. It is off
  because it has only been tested against stand-ins for the API: turn it on if
  `nonews costs --days 7` shows batches writing to the cache, then check that the writes drop
  ([#114](https://github.com/JustinGOrefice/NoNews/issues/114)).
- `NONEWS_MATCH_MODEL`, `NONEWS_DOC_MODEL`: the models for merging stories and finding
  documents (default `claude-haiku-5-5` for both).
- `NONEWS_REVIEW=0`: skip the slant reviewer, a second call that checks each included rewrite
  for even-handedness (see [[Classifier Eval]]). It adds about $0.011 per included story.
- `NONEWS_SHORT_REJECTS=0`: ask for whole answers from rejected articles (default: on). With it
  on, the classify request carries one stop sequence per reject reason, so a rejected article's
  answer ends right after its reason: about 100 output tokens instead of about 200, and its
  rewrite, scores and tags, which nobody is shown, are never written. A stored rejection keeps
  only its decision. An answer stopped anywhere else is asked again whole
  ([#117](https://github.com/JustinGOrefice/NoNews/issues/117), [#124](https://github.com/JustinGOrefice/NoNews/pull/124)).
- `NONEWS_DAILY_BUDGET=5`: the most Claude may cost in one UTC day, in US dollars (default: no
  cap). Before each step that calls Claude (classifying, merging, finding documents, tagging),
  `ingest` adds up today's recorded costs. Once they reach the budget it skips the remaining
  steps, logs a warning, and reports `"over_budget": true`. The articles stay pending and are
  judged the next day; fetching and final scores carry on. One run can go over by up to its own
  cost (at most `--classify-limit` articles), and batches are counted when their results are
  read. Every report includes `spent_today` ([#119](https://github.com/JustinGOrefice/NoNews/issues/119)).
  A call answered by a model with no price in `costs.PRICES` counts at the highest listed
  rates, so the cap still holds ([#178](https://github.com/JustinGOrefice/NoNews/issues/178));
  `nonews costs` shows it as unpriced, and the log asks for the price to be added.
- `NONEWS_LOCAL_SHARE=0.5`: the part of `NONEWS_DAILY_BUDGET`, from 0 to 1, that states',
  cities' and other countries' new articles may use (default: 0.5). Readers' requests decide
  which of those are classified (#116), so without a share one request per region could use up
  the whole budget and stop national stories for the day
  ([#424](https://github.com/JustinGOrefice/NoNews/issues/424)). Once today's costs, national
  ones included, reach that part of the budget, the local articles wait for the next UTC day
  (the report says `"local_over_budget": true`), and national ones carry on until the whole
  budget is used. Each run also takes national articles before local ones. A published local
  story the source revised, and articles in a batch already sent, aren't held back. No effect
  without `NONEWS_DAILY_BUDGET`; 1 turns the share off.
- `NONEWS_PUBLISH_BALANCE=1`: publish the 30-day balance counts at `/v1/balance`, and with them
  the app's Balance page (default: off, a 404). The API reads it at start, so restart it after a
  change: on the server, `docker compose up -d api` ([[Hosting]]). See
  [#90](https://github.com/JustinGOrefice/NoNews/issues/90) for the check to do first.
- `NONEWS_HEALTH_FETCH_HOURS=3`, `NONEWS_HEALTH_PUBLISH_HOURS=96`,
  `NONEWS_HEALTH_BACKUP_HOURS=48`: how long `/health` waits, since any source last answered,
  since a story was last listed and since the last backup, before answering 503 for the uptime
  monitor ([[Hosting]], [#256](https://github.com/JustinGOrefice/NoNews/issues/256),
  [#386](https://github.com/JustinGOrefice/NoNews/issues/386)).
  A number of hours above 0; anything else stops the API at start. The API reads them at start,
  like `NONEWS_PUBLISH_BALANCE`.

The on/off settings (`NONEWS_BATCH`, `NONEWS_WARM_CACHE`, `NONEWS_REVIEW`,
`NONEWS_SHORT_REJECTS`, `NONEWS_PUBLISH_BALANCE`) take `1` or `0`.
Empty means the default. Anything else, such as `true` or `yes`, stops `ingest` or the API at
start with an error, instead of quietly reading as off ([#176](https://github.com/JustinGOrefice/NoNews/issues/176)).

If the API refuses the account itself (a bad or revoked key, no credit left, a billing problem, a
spend limit set in the Console, a key without access, an organization on hold), each step of
`ingest` stops calling Claude for that run. The classifier reports it as `classifier_error`; the
other steps only log it. No article is marked failed for it, and no story is published without its
review, so nothing is lost once the account is fixed, except that a story over a week old by then
gets no link to its official document.

- **Lack of credit, or a limit set in the Console,** gets the same 400 error as a request the API
  can't use, so NoNews tells it by how the message starts (`OUT_OF_CREDIT` in `costs.py`,
  [#510](https://github.com/JustinGOrefice/NoNews/issues/510)). If Anthropic changes that wording,
  update it there: until then, the refusals count against articles again.
- **The monthly spend cap of the account's tier** gets a 429, as a rate limit does. That stops the
  classifier too, without a `classifier_error`. But if it comes at a review sent as a single call
  (`NONEWS_BATCH=0`, or a story asked about again after its batch), the story is published without
  that review.

## Classifying with a local model (Ollama)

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

## Scheduling

In production, `nonews worker` runs `ingest` every 30 minutes and a nightly backup ([[Hosting]]).
Each run classifies only new articles. Failed classifications are retried up to 3 times.

An ingest has two parts, and only one ingest does each part at a time per database:

- **Fetching** (feeds, state laws, council decisions, final scores). No Claude calls.
- **Classifying** (then grouping, document links and tags). In batch mode this can wait up to
  three hours for each batch.

A second ingest does whichever part is free and lists the other in its report's `busy`. So while
a full ingest waits for a batch, the worker runs `ingest --fetch-only` every 30 minutes, and
final scores still publish on time
([#110](https://github.com/JustinGOrefice/NoNews/issues/110)). The next full ingest starts as soon
as the long one ends. If a source revises an article while its answer is awaited, the answer
isn't stored: the article is classified from the new text on the next run (`revised_meanwhile`
in the report).

```bash
uv run nonews worker --every 30 --backup-hour 3 --keep 7   # what the server runs
uv run nonews backup                                        # a snapshot in backups/ now
```

## Cost

Each article is one short Claude call (about 1.5k input tokens with the policy cached, and a few
hundred output tokens). A run of 150 new articles costs well under a dollar. Check the Anthropic
console after your first runs. [[Monetization]] has monthly estimates and the levers for
reducing them.
