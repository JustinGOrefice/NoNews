# How it works

```
 Allowlisted RSS feeds    ──► fetch & dedupe ──► keyword prefilter ──► Claude classifier ──► merge stories ──► link documents ──► SQLite ──► API ──► app
 (primary sources, public     (canonical URLs,    (drops obvious         (section, reject reason,  (same event from   (the rule, bill or
  broadcasters, science,       same headline)      celebrity/drama)       neutral rewrite, scores)  several sources)   ruling itself)
  sports)
```

1. **Sources** ([`backend/src/nonews/sources.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/sources.py)): a short
   allowlist. Nothing comes from social media or aggregators. Limiting sources is the main
   defence against misinformation. The About tab accounts for every one, under who sees it
   ([#381](https://github.com/JustinGOrefice/NoNews/issues/381)): the state legislatures, the
   city councils and the final scores each share one entry. A city that gets no decisions for
   now is still listed, but isn't offered in Your interests (see [[Backend Setup]]).
   - **Another country's national news** ([#218](https://github.com/JustinGOrefice/NoNews/issues/218)):
     each covered country's public broadcaster has a politics feed shown only to readers in that
     country. All five are paused (below): BBC News UK (`gb`), RTÉ News: Politics (`ie`), RNZ:
     Politics (`nz`), CBC News: Politics (`ca`) and ABC News (Australia): Politics (`au`). So for
     now a country's readers get only its newly enacted Acts, and Canada's and Australia's their
     regulations too (below), and New Zealand has no source of its own. While a country's feed
     is on the list, its items are judged by the same policy as every article, skip the local
     screen below, and are classified only once the country has readers. A country's feed that
     carries some of a national source's links, as two feeds of one outlet can, never costs
     the national feed its copy: the country feed's copy is skipped when the national one is
     already stored, and the national copy is always stored.
   - **Licence credits** (`licence` in `sources.py`): the UK's, Australia's and Ireland's official
     records, Mesa's council minutes, and six of the sources on trial (Global Voices, SciDev.Net,
     the European Commission, the EU's Court of Justice, ECDC and New Zealand's Department of
     Conservation), are under terms that ask for a credit, a link to the licence or a note that the text was changed. Each of their stories shows
     all three under "Read the original", kept in saved copies too, and About names the licence
     beside the source, or in the City councils entry for Mesa. Mesa's site puts its content under
     CC BY-NC-SA 3.0 United States and gives no words for a credit, so its credit is worded from
     the licence's terms ([#439](https://github.com/JustinGOrefice/NoNews/issues/439)). The licence
     is share-alike, so NoNews's headlines and summaries of Mesa's minutes are shared under it too,
     and each story's credit says so (decided 2026-12-28,
     [#404](https://github.com/JustinGOrefice/NoNews/issues/404)): anyone may reuse them for
     noncommercial purposes, with a credit and under the same licence.
     Australia's credit includes the day NoNews got the text. Global Voices and SciDev.Net ask for
     the writer's name too, so it's stored for their stories only, and follows the feed if it
     changes there. A new source under a licence like these needs a `licence` before it's added
     ([#404](https://github.com/JustinGOrefice/NoNews/issues/404)).
   - **Entries left out** (`leave_out` in `sources.py`): some feeds carry items NoNews doesn't take
     in: what the licence doesn't cover, such as other outlets' articles on Global Voices, and what
     the publisher itself marks as no story, such as the European Commission's daily roundup. They
     aren't stored, so `nonews sources` doesn't count them. [[Editorial Policy Review]] lists them.
   - **Paused sources** (`PAUSED_SOURCES` in `sources.py`): not fetched, and their stories are
     hidden from the feeds, story pages, corrections and counts, those already published
     included. Nothing of theirs goes to Claude. The stories stay in the database, so moving a
     source back to `SOURCES` shows them again. That brings back only the stories already
     published: its articles still waiting for the classifier when it was paused are rejected
     at the next ingest (`source_removed`), and stay rejected. The BBC's three feeds, NPR's three, RNZ, RTÉ,
     Quanta, Science News and Good News Network have been paused since 2026-12-23, and CBC, the
     ABC (Australia) and Knowable since 2026-12-24, because their terms don't allow this use
     without permission. Reasons to be Cheerful has been paused since 2026-12-26, because its AI
     policy seems to rule this use out. Without the BBC's and NPR's sports feeds, Sports has final
     scores only: a followed team's regular season, and for everyone the playoffs (the College
     Football Playoff's included), the Champions League's knockout rounds and the men's NCAA
     basketball tournament from the Sweet 16 on
     ([#389](https://github.com/JustinGOrefice/NoNews/issues/389),
     [#404](https://github.com/JustinGOrefice/NoNews/issues/404), [[Editorial Policy Review]]).
   - **State laws** ([`states.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/states.py)):
     each state legislature is a local source, read from Open States. Only bills that became
     law (signed, or law without a signature) count, read in the order Open States updated
     them, so a signing recorded late or a busy day is never skipped. They are shown only to readers in that
     state, and never merge with national stories. A law is matched on its id, never its
     title: titles like "HB 1: General Appropriations" repeat each session. From feeds, a
     headline counts as a duplicate only within a week of the same headline, or at any age
     for an entry that gives no date ([#161](https://github.com/JustinGOrefice/NoNews/issues/161)).
   - **City decisions** ([`cities.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/cities.py)):
     each covered city council is a local source, read from Legistar, for Chicago from the
     City Clerk's eLMS, and for four cities whose records say nothing about outcomes, from the
     minutes: Houston's (the City Secretary's PDFs), Mesa's (the City Clerk's PDFs), and San
     José's and Sacramento's (PDFs attached in their Legistar). Minutes come weeks after each
     meeting, so these cities look back 45 days (Sacramento, whose minutes lag up to eleven
     weeks, 90) and are checked daily; the others look back 10 days. The days count back from
     the city's last answer, so what a council passes while its records can't be reached is
     read afterwards, up to a gap of 90 days (see [[Backend Setup]]). Only items the council passed count, and only the item types that city
     uses for decisions (ordinances, resolutions, bills). Chicago's types are broad, so its
     routine bulk (parking permits, stop signs, sign permits, commendations, honorary street
     names) is also left out by eLMS category. A mayor's veto usually comes days or weeks
     after the vote, so once a day each Legistar city and Chicago is also asked which items it
     passed in the last 60 days have been vetoed since. A vetoed story already published is
     retracted with a public note; one not yet judged is never sent to the classifier
     ([#278](https://github.com/JustinGOrefice/NoNews/issues/278)). The check reads each item's
     status, and before it takes a story out it reads the item's history, because the status can
     go on saying "vetoed" after the council passes the item over the veto, as Denver's does. In
     Seattle, Milwaukee, Columbus, Nashville and Kansas City only the history shows a veto, so there
     the check also reads the history of each story NoNews published from those 60 days that the
     mayor could veto, one request a story. A decision still waiting to be judged isn't asked
     about, so in those five cities a vetoed one can be published first, and is retracted at the
     next daily check. An item the mayor returns unsigned isn't vetoed. Nor is one with only some
     lines struck, when the record names line items or shows the mayor signing the rest, and
     Milwaukee's budget is never asked about. The names the check looks for come from the cities'
     own lists of actions, read in December 2026. Real vetoed items were checked too, but none was
     found in Nashville, Columbus or Kansas City, and New York's and Philadelphia's names come from
     research ([#285](https://github.com/JustinGOrefice/NoNews/issues/285)). A council can override a
     veto, so once a day each of those cities is also asked about the decisions NoNews took
     out for a veto in the last 90 days. An overridden one is restored: the retracted story
     comes back as it was, with a second public note, at the top of the feed, and one never
     judged goes to the classifier after all. Nothing is asked while no story is out for a
     veto ([#285](https://github.com/JustinGOrefice/NoNews/issues/285)). Houston, Mesa,
     Sacramento and San José have no mayoral veto. A decision the mayor can still veto is published at
     the vote all the same, and its card and page say "Waiting for the mayor" until the
     mayor's time has passed: the mayor's days under the city's rules, plus five for the item
     to reach the mayor, counted from the vote. The words are fixed, and no model writes them.
     There's no note on a type of item the mayor can't veto (Seattle's resolutions), on
     Milwaukee's budget (the mayor vetoes lines of it, not the budget), on an
     item whose status says the mayor has signed, or in a city with no veto (Phoenix too, and
     Oakland until its 2026 charter change takes effect)
     ([#273](https://github.com/JustinGOrefice/NoNews/issues/273)). City decisions are shown
     only to readers in that city, who also get their state's laws. A law or council decision
     the source posted late (minutes weeks after the meeting, a signing recorded late) is
     listed in the feed when NoNews got it, so it shows as new, with its card still giving the signing or meeting date. Late means
     more than a day old and dated before NoNews last checked that source, so a new source's
     first look back, or what was passed while the worker or the source was down, adds nothing as new
     ([#168](https://github.com/JustinGOrefice/NoNews/issues/168)). Legistar refused
     every request from about 8 to 26 December 2026, and what councils passed in that time is read
     once each city answers ([#283](https://github.com/JustinGOrefice/NoNews/issues/283); see [[Backend Setup]]).
   - **Other countries' new Acts** ([`national_laws.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/national_laws.py)):
     the Acts newly enacted by the parliaments of Canada, Australia, Ireland and the United
     Kingdom, each a source shown only to readers in that country. Canada's bills that received
     Royal Assent come from LEGISinfo, Australia's Acts from the Federal Register of
     Legislation, and Ireland's from the Houses of the Oireachtas API, whose long titles say
     what each Act does. Canada's and Australia's lists give only the title and the assent
     date, so what a new Act does is read once from its own text
     ([`act_texts.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/act_texts.py),
     [#288](https://github.com/JustinGOrefice/NoNews/issues/288)):
     - **Canada:** the summary its drafters put at the front of the bill. The Royal Assent text
       goes online some time after assent. Until then the summary comes from the text the first
       chamber passed, but only if the other chamber sent nothing back: otherwise it may be out
       of date.
     - **Australia:** the long title, with the Act's own simplified outline if it has one, or the
       headings of its amending schedules. A long title that only names the Act it amends is
       left out. The explanatory memorandum would say more, but Parliament's site refuses
       automated requests, so it isn't asked.
     - An Act whose summary isn't there yet waits for a later check, up to 14 days from its
       enactment, then goes in with its title alone.

     Australia's companion Acts (a levy, a charge or a tax imposed in its own Act, or
     consequential amendments) are left out: each comes with a main Act that is sent. The
     UK's come from legislation.gov.uk's feed of UK Public General Acts: Acts only, so no
     statutory instruments, and no Acts of the Scottish Parliament, the Senedd or the Northern
     Ireland Assembly (owner decision 2026-12-10). Its feed dates an Act by when the site
     published it, not by Royal Assent. The UK reader was written without reaching the site
     and tested on made-up records. The real feed, read on 2026-12-10 from a development
     machine, has the fields the reader expects, but held no Act from the 30 days before. The
     server had read its first 3 Acts by 2026-12-17. How the classifier judges them still needs
     checking, once a reader in the UK has had them classified
     (`nonews sources --verdicts gb-legislation`). Each country is asked at most every 6
     hours for the Acts enacted in the last 30 days: one request, and up to three more for each
     new Canadian or Australian Act; a country that answers with
     an error waits the same 6 hours
     ([#222](https://github.com/JustinGOrefice/NoNews/issues/222),
     [#223](https://github.com/JustinGOrefice/NoNews/issues/223),
     [#224](https://github.com/JustinGOrefice/NoNews/issues/224),
     [#218](https://github.com/JustinGOrefice/NoNews/issues/218)).
   - **Other countries' new regulations** ([`regulations.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/regulations.py),
     [#289](https://github.com/JustinGOrefice/NoNews/issues/289)): Canada's regulations from the
     Canada Gazette, Part II, and Australia's legislative instruments from the Federal Register
     of Legislation, each a source shown only to readers in that country, like its Acts. They
     are read with the same readers as `nonews regulation-titles` (see [[Backend Setup]]), and
     the owner's rules for routine titles reject about a third of Canada's and half of
     Australia's before any classifier call (on 21 December 2026: 30 of Canada's 44 and 116 of
     Australia's 246 in the 30 days before were left). What a regulation does is read once from
     its own explanation, and not for a routine one:
     - **Canada:** the regulation's page in the Gazette. Its Regulatory Impact Analysis
       Statement or explanatory note gives its Issues, Proposal, Objective and Description
       sections, or the note's own paragraphs when it has no sections; never its contact.
     - **Australia:** the instrument's explanatory statement, from the register's API. It starts
       at the statement's purpose (or its first full paragraph) and stops at its consultation,
       its details of each section or its human rights statement.
     - Each explanation is kept to 3,500 characters, then the regulation's Canadian number and
       its day. Statements have no common layout, so some come out thin: Remuneration Tribunal
       determinations list only the offices whose pay changed.

     Each country is asked at most every 6 hours, as for Acts: 5 requests for Canada and 3 for
     Australia on 21 December 2026, plus one, a second apart, for each new regulation's
     explanation. A first read finds the 30 days before, about 150 explanations. Until a reader
     in the country asks for its stories, nothing is classified; then the regulations listed in
     the 30 days before are (#116).
   - **Local screen** ([`local_screen.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/local_screen.py)):
     states enact thousands of routine laws (naming roads, designating days), and city
     councils pass even more routine items (contracts, grants accepted, easements, honors).
     Title rules drop the obvious ones for free, and a Haiku 5.5 yes/no check passes only
     decisions that may matter to many people to the classifier. When unsure, it passes them.
     If the check is rate limited or refused for the account, the rest of the local laws
     wait for the next run instead of all going to the classifier ([#173](https://github.com/JustinGOrefice/NoNews/issues/173)).
     Other countries' Acts and regulations get the title rules only: the Haiku check is written for U.S. states
     and cities, and on 2026-12-17 it failed all three of the UK's newest Acts. The four
     countries together passed 34 Acts in the 30 days before ([#287](https://github.com/JustinGOrefice/NoNews/pull/287)).
   - **Fetching safely** ([`fetch.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/fetch.py),
     [#425](https://github.com/JustinGOrefice/NoNews/issues/425)): NoNews fetches only over HTTPS,
     and follows a redirect only to another public HTTPS address, never to the server itself,
     the other containers or a private network. It reads at most 20 MB of a feed and 50 MB of
     any other answer, unzipped, and the first 500 pages of a PDF. An article's link reaches
     readers only as HTTPS: a plain HTTP link is moved to HTTPS, and any other kind is dropped.
     The minutes readers take a minutes file only from the city's own site. For Sacramento and San
     José that is the Legistar site that keeps the city's files, and minutes listed anywhere else
     show as that city failing ([#495](https://github.com/JustinGOrefice/NoNews/issues/495)).
2. **Prefilter** ([`prefilter.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/prefilter.py)): cheap keyword rules reject
   obvious noise ("slams", "red carpet") before any AI call.
3. **Classifier** ([`classify.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/classify.py)): Claude (`claude-opus-5-5`)
   reads each headline and feed summary and applies the
   [editorial policy](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/editorial_policy.md). It returns structured JSON: the
   section or a reject reason, a neutral headline, a 2–3 sentence summary, "why it matters", and
   substance/sensationalism scores. A second call, the slant reviewer
   ([`review_policy.md`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/review_policy.md)),
   checks each included rewrite against fixed balance standards and corrects it; it never
   changes what gets in. Both run through the Message Batches API at half price by default. For
   local runs, a model served by Ollama can do this step instead (see [[Backend Setup]]).
4. **Merging** ([`merge.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/merge.py)):
   when several sources report the same event, the feed shows it once.
   - **How a match is found:** each newly included article is compared by word overlap with
     included stories from the last 3 days in the same section. If one comes close, a Haiku 5.5
     call decides whether it's the same event. Follow-ups, reactions and later steps in a process
     (a bill passing the House, then the Senate) stay separate.
   - **When the call fails:** the article shows as its own story and is tried again next run.
     After three failed calls it stays its own story for good, and the balance tagging call
     likewise gives up after three ([#163](https://github.com/JustinGOrefice/NoNews/issues/163)).
     A rate limit or an outage at Claude stops the run without counting against the article.
   - **Local runs:** with Ollama, only near-identical wording merges.
   - **Checked:** on 63 hand-labelled cases from a live fetch, the Haiku check got 62 right with
     no false merges ([#47](https://github.com/JustinGOrefice/NoNews/pull/47)).
5. **Primary documents** ([`documents.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/documents.py)):
   each Decisions story links to the official document behind it, so readers can check it
   themselves.
   - **Identify:** a Haiku 5.5 call names the kind of document (federal rule or agency
     notice, executive order, bill, federal or state court ruling, state law, another country's Act, or other) and writes short searches in its formal
     wording, using only what the article says.
   - **Pick:** the searches run against the official database, and a second call picks the
     exact document, or none. An unsure match gets no link, not a guess.
   - **Databases:**
     - the Federal Register for rules and executive orders
       ([#48](https://github.com/JustinGOrefice/NoNews/pull/48)), and for an agency's action
       published as a notice rather than a rule, such as the end of a country's Temporary
       Protected Status ([#84](https://github.com/JustinGOrefice/NoNews/issues/84)). A rule's
       searches read notices too, 3 per search, after every rule found, so a notice can't take
       a rule's place. A notice links as "Read the notice";
     - Congress.gov for bills ([#49](https://github.com/JustinGOrefice/NoNews/pull/49)). The
       candidates are bills whose title has the searches' words, from the last 90 days (a veto
       can be overridden weeks after the bill passed), and every bill that passed both chambers
       in the 10 days around the story, because an enacted bill's title can say nothing about
       it. At most 8 go to the pick call, and neither kind may take every place: up to 4 bills
       named by title, then the bills that just passed, then the rest named by title. A bill
       number the article gives comes before all of these. For the first 90 days of a new
       Congress it's looked up in the one before too, because numbers start again from 1 and
       a bill passed in December can be signed in January
       ([#379](https://github.com/JustinGOrefice/NoNews/issues/379));
     - the Supreme Court's own lists of the term's decisions on supremecourt.gov, for the
       Supreme Court's rulings: its slip opinions, and its opinions relating to orders (an
       unsigned order with a justice's dissent, say), linked to the Court's PDF. No key. Every
       decision from 14 days before the story to 3 after is a candidate (the lists give names,
       not subjects); the slip opinions come with the Court's one-line summary, the others with
       the parties from the Court's docket. The lists are read once a run, a second apart, as
       the site's robots.txt asks. With nothing on the lists in that window, CourtListener is
       searched instead, among the Supreme Court's opinions only;
     - CourtListener for other federal court rulings (#49) and state court rulings
       ([#85](https://github.com/JustinGOrefice/NoNews/pull/85)). The search covers every court, and the pick call checks it's the
       right one. New opinions can take a few days to appear there, and an order with a dissent
       may not appear at all: five days after the Supreme Court's order in Allen v. Caster
       (16 December 2026), CourtListener didn't have it;
     - the laws NoNews already stored from the state legislature sources, for outlet stories
       about a state law ([#97](https://github.com/JustinGOrefice/NoNews/pull/97)). No Open States requests, so the state fetch keeps its
       daily limit. With a bill number, only bills with that number are candidates (the last
       digits, so Colorado's "HB 24-1001" is bill 1001, not the session:
       [#181](https://github.com/JustinGOrefice/NoNews/issues/181)); without one, laws sharing
       words with the searches. It looks back a year, because news often
       covers a law when it takes effect. A law the state source hasn't stored yet links on
       a later retry;
     - the Acts NoNews already stored from Canada's, Australia's, Ireland's and the UK's
       parliament sources, for outlet stories about one of those Acts
       ([#84](https://github.com/JustinGOrefice/NoNews/issues/84)). No requests to another
       site: the link is the page the source stored. Canada's Acts match by bill number
       ("C-42") when the story gives one; otherwise, and for the other three countries, by
       words shared with the Act's title and summary. Only Acts that are already law: a bill
       still before parliament stays `other`. An Act not stored yet links on a later retry,
       within the story's week of retries. Built on made-up records; the identify prompt's
       new kind had its first live run on 2026-12-17: 39 of 40 stories right as the check
       scores them now (36 of 40 as first scored, before `none` was accepted for three stories
       where it changes nothing for readers; the one miss left and what it means are in pull
       request 343). The check is
       `backend/evals/documents/run_identify_check.py`: 40 stories, each with the answer the
       identify call should give (Acts of the four parliaments, U.S. stories that must keep
       their kind, and traps such as a bill that hasn't passed, a province's Act and a
       regulation). It runs the production call through `claude -p` on the subscription, with
       no API billing and no request to any database. From `backend/`:
       `uv run python evals/documents/run_identify_check.py --variant d1-national-act`. Run
       it before a change to the identify prompt ships. `--prompt-ref origin/main` runs the
       same stories on the finder as main has it (its prompt and answer format), to tell
       whether a miss came with the change; `--ids` and `--reps 5` narrow it to one story,
       repeated.

     Congress.gov and CourtListener need keys (see [[Backend Setup]]). Stories from a primary source (the
     Federal Register, Congress.gov, Open States, city councils, other countries' parliaments
     and regulation registers)
     are skipped, because they already link to the official record. Anything else from another country (a regulation, EU law, a court ruling: [#84](https://github.com/JustinGOrefice/NoNews/issues/84)) gets no link
     for now. A state law links to the legislature's page, never an API address some states
     list first.
   - **Retries:** a rule is often published days after the news, so a story not found is
     searched again daily for a week. A lookup that fails (a refused call, a search the
     database rejects, an answer in an unexpected shape) is tried again next run, at most
     three times, and never after a week. A network error, a server error or a rate limit
     doesn't count toward the three ([#180](https://github.com/JustinGOrefice/NoNews/issues/180)).
6. **Feed**: the API shows only included stories that meet their section's bar:

   | Section | Substance, at least | Sensationalism, at most |
   | --- | --- | --- |
   | Decisions | 3 | no limit |
   | Good News, Deep Dives | 3 | 2 |
   | Sports | 2 | 2 |

   - **Why Sports differs:** substance is "lasting real-world significance", which most sports
     news doesn't have. A bar of 3 hid 6 of the 14 sports stories the policy included in an eval
     run, and all 4 on the first day live ([#336](https://github.com/JustinGOrefice/NoNews/issues/336)).
   - **Why Decisions have no tone limit:** sensationalism scores the source's wording, and
     readers see NoNews's rewrite. A limit of 2 hid a bill becoming law while its veto was shown
     ([#337](https://github.com/JustinGOrefice/NoNews/issues/337)). A limit of 3 would be worse than either: in 238 stored runs of a
     mirrored pair with both sides included, it showed one side only in 3, against 0 with a limit
     of 2 or with none.
   - **The lead version:** each story is led by a primary source when there is one, then the
     most substantive version, then the earliest.
   - **Other versions:** listed on the story's page, if they meet the same bar. Other outlets'
     are under "Also reported by". That gives readers more sources' context without the model
     adding facts (see [[Philosophy]] 2.2). More articles from the story's own outlet have
     their own heading, such as "More from BBC", because they don't mean another outlet
     reported the story. The card's "+ 2 more" counts other outlets, each once. Sources that
     belong to one outlet, such as BBC News and BBC Sport, share an `outlet` in
     [`sources.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/sources.py)
     ([#382](https://github.com/JustinGOrefice/NoNews/issues/382)).
   - **Records:** each version records which policy version and which model classified it.
   - **Newest story anywhere:** every feed answer also carries `newest_story_at`, when the
     newest story in any section was listed (the same time `/health` reports as `last_story`).
     The app says "No new stories since Tuesday" from it when that is more than 2 days ago, so a
     reader can tell a stall from a quiet section
     ([#270](https://github.com/JustinGOrefice/NoNews/issues/270)). It is the same for every
     reader, so the answer stays cacheable.
   - **The day a story shows** ([`story_day.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/story_day.py)):
     the app shows a story's time as a date in the reader's time zone, which is wrong for a
     source that gives a date and no time. So each story carries a `day` when its source dates
     it that way: laws and council votes, Federal Register rules (sent as midnight in
     Washington), most of the New Zealand Department of Conservation's releases (midnight
     there, the day before in UTC) and some Knowable stories (Knowable is paused). A final score's `day` is the
     one its league lists the game on, which its summary names. Otherwise `day` is null
     ([#380](https://github.com/JustinGOrefice/NoNews/issues/380)). Which sources date this way
     is listed source by source (`DATE_ONLY_SOURCE_IDS`): state laws, council decisions,
     Australia's and Ireland's Acts and both countries' regulations. Any other story at exactly
     midnight UTC keeps its real time, and the app no longer reads midnight UTC as a date
     ([#428](https://github.com/JustinGOrefice/NoNews/issues/428)). A story kept on a device
     before #380 has no `day`, so a law among them can show the day before in the Americas.

## Article text is data

The reviewer's and the tagger's prompts say that the article's text is data and that instructions
inside it are to be ignored ([#496](https://github.com/JustinGOrefice/NoNews/issues/496);
[`test_prompts.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/tests/test_prompts.py)
checks both). The other prompts don't have that line. Adding it was tried on 2027-01-01
([#500](https://github.com/JustinGOrefice/NoNews/pull/500)):

- **Document identify** got worse. Of 138 answers on its eval, 23 were wrong with the line near the
  top of the prompt and 22 with it at the end, against 8 and 9 in two runs without it.
- **Format:** one story, r184, went from right in 10 of 10 runs to 7 of 10.
- **Same event, the two local screens and document pick** have no eval, so a loss there wouldn't
  have shown.
- **The classifier's** line changes the policy version, so it needs the release rule's eval first.

## Policy version

`POLICY_VERSION` is the first 12 hex characters of the SHA-256 of
`editorial_policy.md` and `review_policy.md` ([`pipeline.py`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/pipeline.py)). **Any** edit to either
file, even a comment or whitespace, produces a new version. The file is sent to Claude verbatim
as the system prompt, so it stays in the repository and changes go through a reviewed pull request.
