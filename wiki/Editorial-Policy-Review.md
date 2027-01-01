# Editorial policy review

The policy Claude applies to each article lives in
[`backend/src/nonews/editorial_policy.md`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/editorial_policy.md)
(v0.6.2 at the time of this review). This page began as a list of open questions for the v0.2 draft. Most had already been answered
by later policy versions or by [[Philosophy]]. The owner decided the rest on 2026-12-04 (roadmap
item 1).

## Decided in the review (2026-12-04)

- **Markets and weather: decisions in, noise out.** Central bank rate decisions and official
  policy responses (a declared emergency, a relief program) are Decisions. Daily market moves,
  stock prices, forecasts and storm coverage are trivial.
- **Sports scope.** Postseason games, finals, championships, major tournaments, and records or
  milestones go to everyone. Regular-season results go **only to readers who follow one of the
  teams**, as final scores from BALLDONTLIE with no AI call
  ([#69](https://github.com/JustinGOrefice/NoNews/pull/69); see [[Personalization]]). The free tier covers the NBA, NFL, MLB and
  WNBA. Other leagues cost $9.99 a month each ([#74](https://github.com/JustinGOrefice/NoNews/issues/74)).
  Follow-up (2026-12-22): the Premier League's scores are in too, from football-data.org's free
  tier ([#376](https://github.com/JustinGOrefice/NoNews/pull/376)), as the owner decided on 2026-12-21.
  The Champions League's knockout scores go to everyone, as an international competition's
  ([#404](https://github.com/JustinGOrefice/NoNews/issues/404)). So do the College Football
  Playoff's, as postseason games, but not the other bowls'
  ([#461](https://github.com/JustinGOrefice/NoNews/issues/461)). The men's NCAA basketball
  tournament's go to everyone only from the Sweet 16 on: its earlier rounds have too many games
  ([#464](https://github.com/JustinGOrefice/NoNews/issues/464)).
- **Completed trades, transfers and signings** belong in Sports, stated as fact. Rumors and talks
  stay out.
- **Sources: primary sources first.** Prefer official records (laws, rulings, rules, results) to
  coverage of them. Add outlets for balance only if the actor counts (roadmap item 9) show a skew
  past 60/40. The criteria for adding and dropping a source are below.
- **Policy v0.6.3** ([#73](https://github.com/JustinGOrefice/NoNews/pull/73)) puts these rulings in the policy. Feed recaps of regular-season games are
  now trivial for everyone, which also settled eval case r164 (it flipped between runs). It got
  all 14 new and relabelled eval cases right ([[Classifier Eval]]).

## Source criteria

**Another country's sources (2026-12-10, [#218](https://github.com/JustinGOrefice/NoNews/issues/218), [#222](https://github.com/JustinGOrefice/NoNews/issues/222)–[#225](https://github.com/JustinGOrefice/NoNews/issues/225)):**
the source checks are in each country's issue. CBC, ABC and RNZ publish a corrections policy and
a record of corrections. RTÉ was kept by the owner on 2026-12-10 after reading its Journalism &
Content Guidelines (2020): §3.2 commits to correcting mistakes, §14.2 answers complaints within
four weeks, §14.3 corrects significant mistakes on RTÉ's own initiative, and §14.4 carries a
statement when the regulator upholds a complaint. That meets criterion 3. The gap: the guidelines
are written for broadcast, a corrected online article isn't marked as corrected, and there's no
public corrections log (editors log amendments internally). The two-week trial watches for RTÉ
articles revised without a note. India waits for a source that meets the criteria ([#226](https://github.com/JustinGOrefice/NoNews/issues/226)).

**NPR Health and NIH (2026-12-17, [#340](https://github.com/JustinGOrefice/NoNews/issues/340)):** on a two-week trial, after a
check of 12 candidates for Good News (NPR Health's stopped early: below). NPR was already a source. NIH is a primary source, with two
things to watch: it announces its own work, and its site sometimes answers automated readers with
a bot check (it let the server through). If that happens to the server, the feed shows as failing
and NoNews doesn't try to get past it. No corrections policy was found for its releases, so
criterion 3 is judged on the trial. Both were added for Good News but mostly report research, so
expect more Deep Dives than Good News. Also checked: Good Good Good partly republishes other
outlets (criterion 2), bioGraphic's terms forbid aggregating, The Better India has no corrections
policy, and Positive News blocks the server.

**Follow-up on NIH (2026-12-22, [#377](https://github.com/JustinGOrefice/NoNews/issues/377)):** its feed has
answered NoNews with a 403 since 18 December. It refuses readers that say they are automated,
from a home connection as well as from the server, and answers a browser. NoNews doesn't pass
itself off as one, so no new NIH releases come in until NIH allows it. The next step is the
owner's request to NIH.

**The BBC's three feeds, paused (2026-12-23, [#389](https://github.com/JustinGOrefice/NoNews/issues/389)):**
World, UK and Sport. Section 15 of the BBC's
[terms of use](https://www.bbc.co.uk/usingthebbc/terms-of-use/#15metadataandrssfeeds), read by
the owner that day, lets a person add the BBC News feed to a website or social media account if
they don't change it and credit the BBC, and doesn't allow picking metadata out of the feeds.
Business use needs the BBC's permission, and there may be a fee. NoNews picks out single items
and rewrites them, so it needs permission either way. Until the BBC gives it, the feeds aren't
read and their stories are hidden, not retracted: nothing was wrong with them. That day the BBC
led 13 of the 35 stories in Decisions and 31 of the 33 in Sports, so both are thinner until there
is a replacement.

**NPR's three feeds, paused (2026-12-23, [#389](https://github.com/JustinGOrefice/NoNews/issues/389)):**
Politics, Health and Sports. NPR's
[terms of use](https://www.npr.org/about-npr/179876898/terms-of-use), read by the owner that day,
let a person "display, excerpt from, and link to" its feeds on a personal site or application, or
on one of a 501(c)(3) nonprofit that isn't a news organization. Rewriting an item is none of
those, so NoNews needs permission. The feeds themselves say "For Personal Use Only". Their stories
are hidden like the BBC's, and NPR Health's trial stops until NPR answers.

**Five more outlets, paused (2026-12-23, [#404](https://github.com/JustinGOrefice/NoNews/issues/404)):**
a review of every source's terms found that these ask for permission for what NoNews does. Their
stories are hidden the same way until they give it.

| Outlet | What its terms say |
| --- | --- |
| [RNZ](https://www.rnz.co.nz/about/legal) | Its feeds "must not be used to aggregate content on other websites. They are intended for personal use only." Its content may not be used for the "operation of large language models" |
| [RTÉ](https://www.rte.ie/documents/eile/2023/11/terms-and-conditions-for-rte.ie-23-october-2023.pdf) | Its feeds are for "personal and non-commercial use only", and nobody may "produce summaries" of its content beyond personal use |
| [Quanta](https://www.quantamagazine.org/terms-conditions/) | For "personal, non-commercial use only", with no "systematic or automated data collection" |
| [Science News](https://www.societyforscience.org/legal/) | No "derivative works" without written permission |
| [Good News Network](https://www.goodnewsnetwork.org/more/legal/) | Nobody may "enter into a database" or "create derivative works" from its content. Its feed also blocks the server ([#158](https://github.com/JustinGOrefice/NoNews/issues/158)) |

New Zealand has no source of its own until RNZ agrees or another is found. The review's other
results, and the sources that could replace these, are in the issue.

**Three more outlets, paused (2026-12-24, [#404](https://github.com/JustinGOrefice/NoNews/issues/404)):**
pages read that day found that these ask for permission for what NoNews does too. Their stories
are hidden the same way until they give it.

| Outlet | What its terms say |
| --- | --- |
| [ABC (Australia)](https://help.abc.net.au/hc/en-us/articles/360001548096-ABC-Terms-of-Use) | Its content is for "personal, non-commercial use only", and nobody may prepare derivative works from it without "the ABC's prior written permission" |
| [Knowable Magazine](https://knowablemagazine.org/republish) | Its material "cannot be edited" beyond small changes, "Headlines may be altered with the prior approval of Knowable Magazine", and nothing may be republished "automatically or wholesale". Its content is under a [CC BY-ND licence](https://knowablemagazine.org/about). NoNews picks items automatically and writes its own headline and summary |
| [CBC](https://cbc.radio-canada.ca/en/vision/governance/terms-of-use-digital-services) | Its terms, last revised September 2026, cover its feeds: "Any use other than for private purposes must be subject to an agreement with CBC/Radio-Canada". Business or commercial use needs "prior written permission". A link to a CBC page is allowed. Its [help page](https://cbchelp.cbc.ca/hc/en-ca/articles/217732857-How-can-I-use-CBC-audio-video-text-and-photos) allows one that uses "the headline and first sentence"; NoNews writes its own summary instead. The terms page didn't load on the day of the pause, which rested on the help page until the terms were read on 2027-01-01 |

With these, every country's public broadcaster is paused. Canada and Australia keep their newly
enacted Acts and regulations, and Deep Dives loses one science outlet.

**Reasons to be Cheerful, paused (2026-12-26, [#404](https://github.com/JustinGOrefice/NoNews/issues/404)):**
its [About page](https://reasonstobecheerful.world/about) says most of its content is "creative
commons", and doesn't say which licence. Its
[AI policy](https://reasonstobecheerful.world/editorial-and-ethics-policy/) of April 2026 says it
won't "Allow AI to scrape or datamine the content". NoNews doesn't open its pages, but it does send
its feed's text to an AI model, so the owner chose to pause it before asking. Those words were read
once through a page-reading tool, and a second check didn't find them, so this pause rests on that
one reading until someone opens the page. Its stories are hidden the same way until it agrees.

It was the last solutions-journalism outlet NoNews read. Good News now comes only from sources
that also report other things, and from the Department of Conservation (below).

**Seven sources on trial (2026-12-23, [#404](https://github.com/JustinGOrefice/NoNews/issues/404)):** for
two weeks from the day they go live. The same review looked for sources whose terms allow what
NoNews does. Each one's terms and feed were read that day.

| Source | Terms | Left out of its feed |
| --- | --- | --- |
| [Global Voices](https://globalvoices.org/about/global-voices-attribution-policy/) | CC BY 3.0; name the writer | Other outlets' articles, which it carries by agreement |
| [SciDev.Net](https://www.scidev.net/global/content/media.html) | CC BY 2.0; name the writer where possible | Pieces on what its reporting led to, and paid ones |
| [European Commission](https://commission.europa.eu/legal-notice_en) | CC BY 4.0 | Daily roundups, and factsheets |
| [Court of Justice of the EU](https://curia.europa.eu/site/jcms/d2_5167/en/copyright) | Name the Court, say what changed, keep the meaning | Advocates General's opinions, which aren't rulings |
| [ECDC](https://www.ecdc.europa.eu/en/copyright), the EU's disease agency | CC BY 4.0 | Nothing |
| [Federal Reserve Board](https://www.federalreserve.gov/disclaimer.htm) | Public domain | Nothing |
| [FDA](https://www.fda.gov/about-fda/about-website/website-policies) | Public domain | Nothing |

- **Corrections (criterion 3):** Global Voices and SciDev.Net publish a policy. The other five are
  primary sources, judged on the trial, as NIH was.
- **A new source kind, nonprofit media:** Global Voices calls itself a community of "writers,
  translators, and human rights activists", so none of the other kinds is true of it. Some of its
  pieces argue a case. The trial watches whether the policy keeps those out.
- **Thin descriptions:** the Federal Reserve's repeat the headline, so "Federal Reserve issues
  FOMC statement" doesn't say what was decided. If few of its items can be used, it goes.

**New Zealand's Department of Conservation, on trial (2026-12-26, [#404](https://github.com/JustinGOrefice/NoNews/issues/404)):**
for two weeks from the day it goes live, for Good News. Its [media releases](https://www.doc.govt.nz/news/media-releases/)
are under [CC BY 4.0](https://www.doc.govt.nz/footer-links/copyright/), which asks for the credit
"Source: Department of Conservation (NZ)" and not to use the text in a misleading way. It was the
best of more than 200 publishers checked for Good News that day: most don't allow a changed text,
have no feed NoNews can read, or post announcements rather than results. The issue has the others.

- **A small yield:** 3 to 5 of its 37 items over two months passed, such as a native parrot's
  recovery, so about 2 or 3 stories a month. The rest is mostly track closures, parking and visitor
  notices.
- **Shown to everyone,** not only to readers in New Zealand, who still have no national news of
  their own while RNZ is paused.
- **It reports its own work.** One headline says a weed was "stamped out", where the release says
  the visible plants were removed and monitoring continues. The trial watches whether the rewrites
  overstate a result.
- **Joint releases:** some are written with a partner, which only the article page says. The feed
  carries the Department's own title and one sentence, so nothing is left out of it.
- **Corrections (criterion 3):** no policy was found, so judged on the trial.

**The Law Library of Congress, checked and not added (2026-12-26, [#404](https://github.com/JustinGOrefice/NoNews/issues/404)):**
its [Global Legal Monitor](https://www.loc.gov/collections/global-legal-monitor/) reports new laws
and rulings around the world, and its text is free to reuse. But its feed answers NoNews's server
with a 403, and NoNews doesn't try to get past a block. It would need the Library to let the
reader in. It also runs late: the newest date an item mentions was a median of 65 days before it
was posted, so a decision another source had already brought could come round again.

A source is added when it meets all of these:
1. **It fits a source kind:** a primary source, a public broadcaster, science and research,
   solutions journalism, nonprofit media, or sports media.
2. **Original work:** its own reporting or official records, not aggregation or rewrites of
   other outlets.
3. **A public corrections policy**, and a record of using it.
4. **A working feed or API** that gives the headline, a description and a stable link.
5. **A two-week trial:** after two weeks in production, the editor checks its include rate
   (the share of its articles the policy publishes; `nonews sources --days 14`) and any reader reports. Keep it if enough of what it
   publishes passes the policy to be worth its classifier cost, and nothing it contributed needed
   a correction for slant or accuracy.

A source is dropped when any of these holds:
- Its include rate stays so low that it mostly costs classifier calls (a month under about 5% is
  the starting point for a look).
- Stories from it need repeated corrections, or it drops its corrections policy.
- Its feed has been broken for two weeks with no fix in sight.

ESPN was the first source checked, and was dropped before launch ([#75](https://github.com/JustinGOrefice/NoNews/issues/75), [#156](https://github.com/JustinGOrefice/NoNews/pull/156)).
From the server, its feed answers with a bot check instead of the feed, and NoNews doesn't
pass itself off as another client to get past one. Most of what it carried was punditry,
rumor and betting anyway. With BBC Sport and NPR Sports paused (above), only the final scores
cover sports.
A feed that answers with anything but a feed is now a source error in the ingest report,
so a block like that shows on the first run. For the other sources, the include rate is
measured on the server's data with `nonews sources`. The same command lists the sources failing
now and marks any broken for two weeks or more
([#159](https://github.com/JustinGOrefice/NoNews/pull/159)).

## Already answered

| Question (v0.2) | Answer |
|---|---|
| What "apolitical" means; balanced selection, not only wording | [[Philosophy]] 2.1: neutral wording and balanced coverage, measured by counts of whose decisions appear |
| How to measure balance | The reviewer pass and its slant eval pairs ([[Classifier Eval]]), and the actor counts (roadmap item 9) |
| When party affiliation appears | The policy's neutral-wording rules: only when essential, and then for all sides equally |
| Which jurisdictions; state and local decisions | The policy's Decisions scope; state laws shipped in [#63](https://github.com/JustinGOrefice/NoNews/pull/63), city councils in [#79](https://github.com/JustinGOrefice/NoNews/pull/79) |
| The line between good news and fluff or PR | The policy's Good News section and the `commercial` reject reason |
| Opinion from academic outlets (The Conversation) | Judged per article: `opinion` is a reject reason |
| Obituaries of sports figures | The policy's sports rules |
| Corrections when a source updates or retracts | Shipped: revisions are reclassified, and public corrections are listed at `/v1/corrections` |
| Links to primary documents | Shipped: Decisions stories link to the bill, rule or ruling when one is found |
| Versioning, eval set, report button | Shipped: each article records its policy version and model; the eval set has 276 labelled cases (December 2026); the app has "Report a problem" |
