# Roadmap

The thinking behind these is in [[Philosophy]] (what a story is for) and [[Monetization]]
(how NoNews pays for itself).

1. ~~**Editorial policy review**: neutrality, source balance, section scope.~~ **Done**: the
   owner's decisions and source criteria are on [[Editorial Policy Review]]; regular-season final
   scores for followers of the teams ([#69](https://github.com/JustinGOrefice/NoNews/pull/69), [#71](https://github.com/JustinGOrefice/NoNews/pull/71)); policy v0.6.3 with the rulings ([#73](https://github.com/JustinGOrefice/NoNews/pull/73)).
   Follow-up, done: the Premier League's final scores, live since 2026-12-22
   ([#376](https://github.com/JustinGOrefice/NoNews/pull/376)). The NHL (its terms) and MLS (no free source) stay out by
   the owner's decision ([#74](https://github.com/JustinGOrefice/NoNews/issues/74)). The ESPN check
   ([#75](https://github.com/JustinGOrefice/NoNews/issues/75)) was settled before launch: ESPN's feed answers servers with a bot check, so it was dropped ([#156](https://github.com/JustinGOrefice/NoNews/pull/156)).
2. ~~**Personalization**: topics, teams, and region, without filter bubbles, and feeds that
   end ("You're caught up").~~ **Done**: interest tags in the classifier ([#55](https://github.com/JustinGOrefice/NoNews/pull/55)),
   following and feeds that end in the app ([#56](https://github.com/JustinGOrefice/NoNews/pull/56)). See [[Personalization]].
   Feedback beyond "see less" is done too ([#58](https://github.com/JustinGOrefice/NoNews/pull/58)).
   Local decisions, first step: laws enacted by state legislatures, shown to readers in that
   state ([#63](https://github.com/JustinGOrefice/NoNews/pull/63)). Second step: city council decisions from 19 cities, through Legistar ([#79](https://github.com/JustinGOrefice/NoNews/pull/79); New York and Philadelphia once their tokens are set). Chicago through the City Clerk's eLMS ([#99](https://github.com/JustinGOrefice/NoNews/pull/99)), Houston through the City Secretary's minutes ([#105](https://github.com/JustinGOrefice/NoNews/pull/105)), Mesa through the City Clerk's minutes ([#120](https://github.com/JustinGOrefice/NoNews/pull/120)), and San José and Sacramento through the minutes attached in their Legistar ([#121](https://github.com/JustinGOrefice/NoNews/pull/121), [#122](https://github.com/JustinGOrefice/NoNews/pull/122)). Los Angeles ([#100](https://github.com/JustinGOrefice/NoNews/issues/100)) waits on the City Clerk.
   Since about 8 December 2026 Legistar has refused every request, so only Chicago, Houston and
   Mesa bring new decisions for now, and only they are offered to readers ([#283](https://github.com/JustinGOrefice/NoNews/issues/283); see [[Backend Setup]]).
3. ~~An eval set of labelled headlines, so policy changes can be measured.~~ **Done**
   ([#13](https://github.com/JustinGOrefice/NoNews/pull/13)): 86 reviewed cases with a Claude judge (112 once the balance pairs were extended; 195 since local, city and sports cases were added).
   It measured policies v0.4, v0.5.1, v0.5.4 and v0.5.8 (with the slant reviewer) before they shipped. See [[Classifier Eval]]. Next steps:
   - ~~Test Sonnet 5.5 and Haiku 5.5 against Opus 5.5.~~ Done: Opus stays. Haiku failed
     selection. Sonnet, rechecked with the slant reviewer, failed selection too: it rejects both
     clinic stories. Batching already halves Opus's cost, to about $5–6 per 1,000 articles.
   - ~~Decide the three stories Opus always rejects.~~ Done: relabelled in
     [#25](https://github.com/JustinGOrefice/NoNews/pull/25) (r003, r074, r132).
   - ~~Add more mirrored pairs.~~ Done: 18 pairs, each run 5 times.
4. ~~Host the backend (any small VM or container) and schedule `ingest`.~~ **Done**: live at
   `https://api.nonews.dev` since 2026-12-17. Setup
   ([#62](https://github.com/JustinGOrefice/NoNews/pull/62)): Docker Compose on a small VPS, with
   HTTPS, ingest every 30 minutes and nightly backups copied off the server. See [[Hosting]].
   The domain (`nonews.dev`) and the server are set up, and `api.nonews.dev` points at the
   server. Steps 4–7 on [[Hosting]] are done: the server is secured, Docker is installed,
   `deploy/.env` has the API keys and a $5 daily Claude budget, and the Claude Console has a
   monthly spend limit. Off-server backups go to a private Cloudflare R2 bucket that deletes them
   after 30 days, with a key limited to that bucket (checked with a test copy). The image is
   built, and app builds ask `https://api.nonews.dev` (step 9,
   [#154](https://github.com/JustinGOrefice/NoNews/pull/154)).
   - ~~Resume batches after a restart.~~ **Done**
     ([#77](https://github.com/JustinGOrefice/NoNews/pull/77)): each batch's id is saved as it's
     submitted, so a worker restarted mid-ingest (a deploy) collects the batch on its next run
     rather than paying for it twice. Each verdict is stored as soon as it's final
     ([#80](https://github.com/JustinGOrefice/NoNews/pull/80)), so refusal retries aren't paid
     twice either. A batch canceled at the 3-hour limit keeps the answers that finished
     ([#88](https://github.com/JustinGOrefice/NoNews/pull/88)).
5. ~~Merge the same story when several sources cover it.~~ **Done**
   ([#47](https://github.com/JustinGOrefice/NoNews/pull/47)): see [[How It Works]].
6. Link Decisions stories to the primary document (bill text, ruling, rule). **Done for U.S.
   documents:** rules and executive orders (Federal Register,
   [#48](https://github.com/JustinGOrefice/NoNews/pull/48)) and agencies' notices there
   ([#372](https://github.com/JustinGOrefice/NoNews/pull/372), [#373](https://github.com/JustinGOrefice/NoNews/pull/373)),
   bills (Congress.gov, [#49](https://github.com/JustinGOrefice/NoNews/pull/49),
   [#369](https://github.com/JustinGOrefice/NoNews/pull/369)), the Supreme Court's rulings (its own lists on
   supremecourt.gov, [#370](https://github.com/JustinGOrefice/NoNews/pull/370)), and other federal and state court
   rulings (CourtListener, #49 and [#85](https://github.com/JustinGOrefice/NoNews/pull/85)). State laws and city decisions come straight from the
   official record ([#63](https://github.com/JustinGOrefice/NoNews/pull/63), [#79](https://github.com/JustinGOrefice/NoNews/pull/79)), so those stories already link
   to it. Outlet stories about a state law link to the law when the state source has stored
   it ([#97](https://github.com/JustinGOrefice/NoNews/pull/97), for [#83](https://github.com/JustinGOrefice/NoNews/issues/83)). Stories about an Act of Canada's, Australia's, Ireland's or the UK's parliament link to the Act the parliament source stored (the owner ran the live check of the changed prompt on 2026-12-17: 39 of 40 stories right, see pull request 343). Still open: other countries' other documents, such as UK statutory instruments and EU law ([#84](https://github.com/JustinGOrefice/NoNews/issues/84)).
7. ~~App polish: icon and splash screen, saved stories, "report a problem" button, and an
   optional daily digest notification.~~ **Done**: "report a problem" ([#51](https://github.com/JustinGOrefice/NoNews/pull/51)),
   saved stories kept on the device ([#52](https://github.com/JustinGOrefice/NoNews/pull/52)), the "horizon" icon and
   splash ([#53](https://github.com/JustinGOrefice/NoNews/pull/53)), and an opt-in daily digest, a local
   reminder at a time the reader picks, phones only ([#54](https://github.com/JustinGOrefice/NoNews/pull/54)).
8. ~~**Before launch** (decided on [[Philosophy]]): a "Why is this here?" view on each story,
   published corrections, and the "NoNews never optimizes for engagement" commitment on the
   About tab.~~ **Done** ([#50](https://github.com/JustinGOrefice/NoNews/pull/50)). The editor contact,
   `editor@nonews.dev`, forwards through Cloudflare Email Routing and is in every EAS build
   ([#153](https://github.com/JustinGOrefice/NoNews/pull/153)).
9. ~~Political-actor balance counts and topic silent-gap checks ([[Philosophy]] 2.1 and
   2.3).~~ **Done** ([#89](https://github.com/JustinGOrefice/NoNews/pull/89)): a separate Haiku tagger tags who decided and whose cause it
   advances, and `nonews balance` gives the editor the 30-day counts and silent topics. The
   public Balance page is built and switched off
   ([#155](https://github.com/JustinGOrefice/NoNews/pull/155); what it shows was decided in
   [[Philosophy]] 2.1 and 2.3). Still to do: about a month after launch, check a sample of the
   tags, then set `NONEWS_PUBLISH_BALANCE=1` ([#90](https://github.com/JustinGOrefice/NoNews/issues/90)).
10. ~~Metrics that aren't engagement: weekly returning readers, "this was useful" taps, and the
    report-a-problem rate.~~ **Done**: "this was useful", "not for me" and section-length answers
    ([#58](https://github.com/JustinGOrefice/NoNews/pull/58), `nonews feedback`), and weekly
    returning readers ([#59](https://github.com/JustinGOrefice/NoNews/pull/59)). Once a week the
    app sends only whether it also checked in the week before; the backend keeps the week and
    that flag. `nonews metrics` shows all of these by week, with the report rate.
11. **Personalization options** (see [[Personalization]]):
    - ~~**Variety:** keep a few stories from outside a reader's interests near the top of each
      section, so following topics can't narrow the feed into a bubble.~~ **Done**
      ([#86](https://github.com/JustinGOrefice/NoNews/pull/86)): every 4th place goes to a story outside the reader's interests.
    - ~~**Format toggle:** let readers prefer quick updates or long reads.~~ **Done** ([#92](https://github.com/JustinGOrefice/NoNews/pull/92)): a
      separate Haiku call judges each published story quick or long, and the reader's preferred
      format comes first within each group. Nothing is hidden.
12. ~~**Comprehensive unit and integration testing.**~~ **Done** (#67, #70, #72). The backend has unit tests (about 97%
    coverage) and integration tests; the app has unit tests; end-to-end tests run both together.
    - ~~**App unit tests:** a test setup for the Expo app (Jest with React Native Testing
      Library), starting with the logic that has none yet: personalization ranking, the feed's
      window and "Show earlier stories", saved stories, and the daily digest setting.~~ **Done**
      ([#67](https://github.com/JustinGOrefice/NoNews/pull/67)): 52 tests, 98% line coverage of the app's logic. They found two ranking bugs,
      now fixed: "see less" on mixed stories, and the reason shown on national stories for state
      readers.
    - ~~**Backend integration tests:** the full ingest pipeline (fetch, prefilter and local screen,
      classify, merge, document links) against recorded responses from the real feeds and APIs
      (RSS, Open States, Federal Register, Congress.gov, CourtListener), then the API on the
      resulting database.~~ **Done**
      ([#70](https://github.com/JustinGOrefice/NoNews/pull/70)): one real ingest replayed from recorded responses, with
      Claude scripted. Recording it found Open States' 250-requests-a-day cap, fixed in
      [#68](https://github.com/JustinGOrefice/NoNews/pull/68).
    - ~~**End-to-end:** the app against a local backend seeded with known stories: feeds that end,
      following a topic, a state reader seeing their state's laws, report a problem, corrections.~~ **Done**
      ([#72](https://github.com/JustinGOrefice/NoNews/pull/72)): Playwright drives the web build against a seeded
      backend. It found the web tab bar running off phone-width screens, now fixed.
    - ~~**CI:** run all of it on every pull request, with no real API keys or paid calls.~~
      **Done**: all three suites run on every pull request and are required to merge.
