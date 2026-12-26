# Personalization

Goal: make each reader's feed feel relevant and interesting, without undermining what
NoNews promises: no spin, no outrage, no filter bubble. Starting notes for a design session.

## Guardrail: personalize interests, not viewpoints
- Personalize by **topic** (climate, space, health), **sport and team**, **region**
  (country, state, city), and **format** (quick updates or long reads).
- Never personalize by political viewpoint or rank stories by how much they confirm what
  the reader already believes. Every reader sees the same neutral write-up of a decision.
- Some Decisions stay visible to everyone (major national laws and rulings), whatever the
  reader's settings, so personalization can't hide what matters.

## Decided (2026-12-04)
- **Reorder, never hide.** Followed interests move stories up within a section, and "see less"
  moves them down. Nothing is removed, so there's no filter bubble, and the most significant
  Decisions (substance 5) stay at the top, except that readers outside the U.S. get those only
  about the U.S. last (decided 2026-12-08, see "Readers outside the U.S." below). Cards say
  why: "Because you follow Climate".
- **A fixed topic list** in the editorial policy, chosen by the classifier. The free-form tags
  were too messy for a picker: 122 different tags on 87 eval stories.
- **First version:** topics, sports leagues, teams, region (country, U.S. state), and following
  or "see less" from any story's tags. Stored on the device only, with no account.
- **Feeds end:** each section shows the last 3 days (Good News the last 14), then "You're caught
  up", with a "Show earlier stories" button that loads one more page per tap.

## How it works (shipped in #55 and #56)
- **Tags.** The classifier picks 1-4 topics from a fixed list of 23
  ([interests.py](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/interests.py)).
  Sports stories also get leagues (or the sport) and teams. Every story gets regions: where a
  decision applies, as "us", "us-oh", "gb" or "eu". Editorial policy v0.6.0.
  A sports story gets no topics unless it is also about one, such as public money for a stadium
  ("economy"). How a sport is run (a governing body's rules, finances and discipline, a club's
  owners, staff and contracts) is sports alone, not "economy" or "work" (policy v0.6.9,
  [#350](https://github.com/JustinGOrefice/NoNews/issues/350)).
- **Order within a section:** (1) substance-5 Decisions, for everyone; (2) stories matching
  something the reader follows or their region; (3) everything else; (4) stories only about
  things they see less of. Within each group, newest first. A reader in a U.S. state also gets
  national stories first.
- **Readers outside the U.S.** ([#218](https://github.com/JustinGOrefice/NoNews/issues/218), decided 2026-12-08): for a reader whose region is another
  country, a story only about the U.S. (every region "us" or a state or city) that matches nothing
  they follow goes in group 4, labelled "About the United States". That includes substance-5
  Decisions, and it never gets a variety place. Nothing is hidden. Stories with no regions
  (worldwide) or also about the reader's country keep their place, and nothing changes for readers
  in the U.S. or with no region.
- **Variety** ([#86](https://github.com/JustinGOrefice/NoNews/pull/86), decided 2026-12-05): while matched stories remain, every 4th
  place after the substance-5 Decisions goes to the newest story from outside the reader's
  interests, labelled "Outside your interests". See-less stories are never pulled up, and nothing
  changes for a reader whose stories match nothing.
- **Local decisions** ([#63](https://github.com/JustinGOrefice/NoNews/pull/63)): a reader who chooses a U.S. state also gets the laws it enacts in
  Decisions. No one else sees them in a feed, though a direct link works for anyone. They come
  from Open States, pass a cheap screen (title rules, then Haiku), then the classifier, which
  judges their substance for that state (policy v0.6.1).
- **Other countries' new Acts** ([#222](https://github.com/JustinGOrefice/NoNews/issues/222), [#223](https://github.com/JustinGOrefice/NoNews/issues/223), [#224](https://github.com/JustinGOrefice/NoNews/issues/224)): a reader who chooses Canada, Australia,
  Ireland or the United Kingdom also gets the Acts its parliament enacts, from the parliament's
  or register's own records, and in Canada and Australia the new regulations too
  ([#289](https://github.com/JustinGOrefice/NoNews/issues/289)). No one else sees them in a feed.
- **City decisions** ([#79](https://github.com/JustinGOrefice/NoNews/pull/79)): a reader in one of 24 covered cities can choose it under their state,
  and also gets what its council passes. The reason line names the closest place ("Because
  you're in Columbus"). Policy v0.6.4 judges their substance for that city. The
  picker offers only Chicago, Houston and Mesa for now: Legistar, which the others are read
  through, refused every request from about 8 December 2026
  ([#283](https://github.com/JustinGOrefice/NoNews/issues/283); see [[Backend Setup]]). It shows the cities whose council the server's `/v1/sources`
  marks as offered, which a city that gets nothing for now isn't (Philadelphia has no token yet,
  [#81](https://github.com/JustinGOrefice/NoNews/issues/81)). A reader who picked one of the
  others before keeps it: their city still shows as picked, and the note under Your city says
  it gets no new decisions for now in place of "can take a few hours". Until the list is in, or
  if it can't be had, the picker shows only the reader's own city.
- **Only regions with readers are classified** ([#116](https://github.com/JustinGOrefice/NoNews/issues/116), [#227](https://github.com/JustinGOrefice/NoNews/issues/227), decided 2026-12-09): every
  local source is still fetched and stored, but a state's laws and a city's decisions go through
  the screen and the classifier, and a country's own sources through the classifier, only while a
  reader has asked for that region in the last 30 days. A feed request with a region notes the local scopes it
  covers (a Columbus reader: Columbus and Ohio) in `wanted_scopes`: **only the scope and the UTC
  day**, at most once a day, with no count, reader ID, address or time of day. When a place gets
  its first reader, its items from the last 30 days are classified at the next ingest; older ones
  stay pending. The state and city pickers say the first stories can take a few hours. Local
  work gets only a share of the daily budget (`NONEWS_LOCAL_SHARE`, half by default, see
  [[Backend Setup]]), and each run takes national articles first, so requests for every region
  can't stop national stories ([#424](https://github.com/JustinGOrefice/NoNews/issues/424)).
- **Team results** ([#69](https://github.com/JustinGOrefice/NoNews/pull/69)): a reader who follows an NBA, NFL, MLB or WNBA team
  gets its regular-season final scores in Sports, ranked up like any followed story. Everyone
  else's Sports section keeps only postseason games, records and other significant results
  (decided in the [[Editorial Policy Review]]). Those leagues' playoff scores come from
  BALLDONTLIE too, for every reader, in the main feed
  ([#404](https://github.com/JustinGOrefice/NoNews/issues/404)). The scores come from BALLDONTLIE and are written
  from the game data with no AI call ("Boston Celtics beat New York Knicks 112-104"). The app
  asks `/v1/feed/sports/results` for every league with scores, only when the reader follows a
  team, and keeps that team's games on the device, so the server never learns which teams anyone
  follows. It asks for 200 games at a time, the most the server sends, and when a busy few days
  fill that, it reads on from the answer's `next_cursor` (up to five answers in all), so a
  followed team's older games aren't cut off.
  Teams match by full name. The classifier's team tags are rewritten to BALLDONTLIE's names for
  those four leagues (`backend/src/nonews/teams.py`): "Los Angeles Clippers" becomes "LA Clippers",
  and a nickname alone counts only on a story from those leagues, when only one of their teams has it
  ([#171](https://github.com/JustinGOrefice/NoNews/issues/171)).
  A reader who follows a Premier League club gets its league results the same way, from
  football-data.org's free tier ([#74](https://github.com/JustinGOrefice/NoNews/issues/74), decided 2026-12-21): "Manchester United beat Bournemouth
  2-1". Clubs are written one way in the scores and in stories' team tags (`teams.CLUBS`, and
  `EUROPEAN_CLUBS` for other countries' clubs): "Man Utd", "Manchester United FC" and "Manchester
  United" are one club, on Premier League and other club soccer stories. Each score credits
  football-data.org, as its terms require. The Champions League's knockout scores come from there
  too, for every reader, in the main feed
  ([#404](https://github.com/JustinGOrefice/NoNews/issues/404)): "Arsenal beat Bayern Munich 4-2
  on aggregate". The College Football Playoff's come from College Football Data, also for every
  reader ([#461](https://github.com/JustinGOrefice/NoNews/issues/461)), and so do the men's NCAA
  basketball tournament's from the Sweet 16 on, from College Basketball Data
  ([#464](https://github.com/JustinGOrefice/NoNews/issues/464)).
  The NHL (its terms forbid automated compiling) and MLS (no free source) stay out.
- **Format** ([#92](https://github.com/JustinGOrefice/NoNews/pull/92), decided 2026-12-05): a reader can prefer quick updates or long reads. A
  separate Haiku call judges each published story's format from the source's headline and summary
  (`format_policy.md`; many feeds carry only a summary, so there is no word count). Within
  each group below the substance-5 Decisions, the preferred format comes first, newest first
  otherwise. Long reads that moved up say "Because you prefer long reads"; quick updates aren't
  labelled, since nearly every story is one. "Why is this here?" shows the format. It is not in
  the classifier or the balance tagging call: adding it to the tagging call made the side tags
  less steady ([[Classifier Eval]]).
- **Where readers choose:** the Your interests screen (from About, and a one-time card at the top
  of the feeds), and the topic, sport and team chips on every story page. Teams are followed
  only from stories.
- **Region from the phone** ([#218](https://github.com/JustinGOrefice/NoNews/issues/218)): while a reader has no region, the one-time card and
  the Your region section offer the country the phone's Region setting names, if the section
  lists it ("Your phone's region is the United Kingdom. Use it"). It is read on the device with
  `expo-localization` and never sent; only a tap sets it. On the web it comes from the browser's
  language, and may be missing.
- **Feeds end:** the last 3 days, then "You're caught up", then "Show earlier stories" one page
  per tap. Good News goes back 14 days: few stories report a real result, and they don't go out
  of date in days (decided 2026-12-17, [#340](https://github.com/JustinGOrefice/NoNews/issues/340)). "Last 3 days" counts from when a story is listed: a local decision NoNews got more
  than a day late, posted after NoNews last checked its source, is listed when NoNews got it
  (#168). When no section has had a new story for more than 2 days, the top of every section
  also says "No new stories since Tuesday" (the date instead, a week or more back), so a quiet
  section isn't mistaken for a stalled NoNews, or the other way round. Offline, it goes by what
  the server said when the kept feed was loaded
  ([#270](https://github.com/JustinGOrefice/NoNews/issues/270)).
- **Coming back to a section** more than 15 minutes later loads its stories again. The earlier
  stories the reader has opened stay, and are loaded again too, so a retracted one leaves
  ([#385](https://github.com/JustinGOrefice/NoNews/issues/385)). A pull to refresh or another
  region starts over, with only the recent stories.
- **Stories already opened** ([#257](https://github.com/JustinGOrefice/NoNews/issues/257)): a story the reader has opened keeps its
  place on its card, more quietly: the headline in the secondary text color and "Read" after the
  date, which screen readers also say. It is never hidden or moved down. The device keeps only
  the story ids and when each was opened (`nonews.opened.v1`), and drops ids opened more than
  18 days ago (the 14 days Good News shows, plus a margin). Nothing is sent to the server.
- **Kept on the device only**, with no account: the reader's interests (topics, sports, teams,
  region, format), saved stories, opened stories, the daily digest setting, feedback answers, the
  last week the app checked in, and each section's last feed.
- **The app's lists** in `app/src/lib/interests.ts` must stay in step with `interests.py`.

## Feedback (decided 2026-12-04, shipped in #58)
- **"Was this story useful?"** at the end of each story page: **This was useful** or **Not for
  me**. "Not for me" asks why: **see less of** one of the story's topics, sports or teams (this
  reorders on the device, like the chips), **too minor to matter**, or **not interesting to me**.
- **"Was this the right amount?"** at "You're caught up" in each section: too few, about right or
  too many. It's asked at most once a week per section.
- **Counted, never ranked.** Answers go to the backend anonymously (story, kind, reason, time; no
  reader ID) and never change the order of stories. Only "see less of" does, on the reader's own
  device. The editor reads them with `nonews feedback [--days 7]`: useful taps against stories
  published per section, not-for-me reasons and tags, section-length answers, and the most
  useful and most often not-for-me stories.
- The device remembers what a reader answered (`nonews.feedback.v1`) so they aren't asked twice.

## Ideas to evaluate
- ~~**Onboarding picker**: choose topics, sports and teams, and a location. Store it on the
  device, with no account needed.~~ Done: the Your interests screen and its one-time card, see
  Where readers choose above. Teams are followed from stories.
- ~~**Follow a topic or team** from any story's tags.~~ Done, see Where readers choose above.
- **Local Decisions**: one more city: Los Angeles ([#100](https://github.com/JustinGOrefice/NoNews/issues/100)), which waits on the City Clerk.
- **Ranking** within a section: blend recency, the classifier's `substance` score, and the
  reader's topic matches. Keep the formula simple and explainable ("Why am I seeing this?").
- ~~**Variety**: guarantee some stories from outside the reader's interests (the "interesting"
  part of the brief).~~ Done, see Variety above.
- ~~**Format** (quick updates or long reads).~~ Done, see Format above.
- ~~**Daily digest**: a short, finite list ("you're caught up") instead of an endless scroll.~~
  Done: sections end, and a daily reminder is optional
  ([#54](https://github.com/JustinGOrefice/NoNews/pull/54)).
- ~~**Feedback**: "more like this" and "less like this", applied to topics, never to
  viewpoints.~~ Done, see Feedback above. "More like this" was left out: following a chip does it.

## Open questions
- How do we measure "interesting" without optimizing for engagement and outrage?
