# Article philosophy

What NoNews believes a story is for, what it owes the reader, and how those beliefs turn into
the rules in [`editorial_policy.md`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/src/nonews/editorial_policy.md). The policy
says *what* the filter does. This document says *why*, so that future changes to the policy can
be checked against it.

Status: all decisions below were made on 2026-12-02. The hard-case rulings in section 3 go
into editorial policy v0.4. The broader [[Editorial Policy Review]] agenda still applies.

## 1. The core promise

> Read NoNews for a few minutes and come away knowing what actually changed in the world,
> without being made angrier, more anxious, or more certain the other side is evil.

Three tests follow from that promise. Every story should pass all three:

1. **It changed something.** A decision, a result, a discovery, a measurable improvement.
   Not a reaction, a prediction, or a fight about something that hasn't happened yet.
2. **It's worth the reader's attention.** Most readers would be better informed for having
   read it, and worse informed for having missed it.
3. **It can be told straight.** The facts can be separated from the framing. If they can't,
   NoNews leaves the story out rather than choosing a framing.

The four sections are just the places stories end up after passing these tests. If a good
story fits none of them, that's evidence the sections need adjusting, not that the story should
be bent to fit.

## 2. Principles and the tensions inside them

### 2.1 Neutral and balanced

**Decided:** NoNews aims for **balanced counts** and **equal evaluation of all arguments**.
Neutral wording alone isn't enough: if the sources cover one side's decisions more often, or
Good News keeps landing on one side's causes, the feed is slanted even when every headline is
neutral.

What this means in practice:

- **Equal evaluation.** The filter applies every rule with the same strictness whatever side a
  story concerns. Its test: "would I make the same call if the sides were swapped?" (now in
  policy v0.3).
- **Equal arguments.** When a decision is contested and the source reports the arguments,
  the summary gives each main side's reasoning, attributed, in matching words and equal space.
  If the source reports only one side, the summary states only what was decided (policy v0.3).
- **Balanced counts.** Over a rolling window, coverage of each side's decisions and causes
  should be roughly even. This is measured, not assumed.

How to get balanced counts without lowering the bar for one side:

1. **Measure first.** Each published Decisions and Good News story is tagged with who decided
   and whose cause the outcome advances, and `nonews balance` counts them. **Built** ([#89](https://github.com/JustinGOrefice/NoNews/pull/89)):
   see "How the counts are measured" below.
2. **Fix the inputs, not the stories.** When counts are uneven, first add sources that cover the
   under-represented side's decisions well, especially primary sources such as state
   legislatures, court opinions and agency records, which aren't slanted by an outlet's choices.
3. **Rebalance the feed only after that.** If the inputs are fixed and the counts are still
   uneven, ranking can promote stories from the under-covered side, among stories that already
   passed the filter. Never let a story in that would otherwise be rejected just to even the
   count.
4. **Publish the counts** on a Balance page linked from About (decided below).

**Decided:**
- **Sides** are parties and ideological camps (left and right). Branches, levels of government
  and countries are counted separately, as coverage-spread statistics, not balance targets.
- **Trigger:** a rolling 30-day window. More than 60/40 triggers a review of sources and ranking.
  Below about 20 tagged stories in the window, the counts are reported but not acted on, because
  small samples swing too much.
- **Local decisions** (decided 2026-12-05, [#91](https://github.com/JustinGOrefice/NoNews/issues/91)): a city council or state legislature gets the side of
  the party that controls it, as any other body does. Only national and international stories
  count toward the 60/40 trigger. State and city splits are reported on their own, never acted
  on: most big cities are run by one party, so the local split follows which places NoNews
  covers, not a choice NoNews makes. A story from a city council source counts as city level.
- **Sources shown to one country** ([#218](https://github.com/JustinGOrefice/NoNews/issues/218)): a story from a source that only one
  country's readers get, such as Canada's Acts, is counted with that country, apart from the
  split above: readers elsewhere never see the story. Each country's split gets the same
  review on its own (decided 2026-12-10): past 60/40 with 20 or more stories with a side, the
  editor reviews that country's sources first, then ranking. A country's split also follows
  who governs it, which the review has to weigh. The same country's decision from a source
  everyone reads still counts toward the main 60/40 trigger.
- **Party facts** (decided 2026-12-05): the tagger may use what the model knows about who holds
  an office and their party. The tags are never shown in a story, and story text still uses only
  the source's facts (2.2).
- **What is tagged:** both who decided (the side of whoever controls the deciding body) and
  whose cause the outcome advances, the latter only on issues that divide left and right.
- **Countries:** all of them, with each country's parties mapped to left or right.
- **Election results** ([#219](https://github.com/JustinGOrefice/NoNews/issues/219)): a race
  won, control of a chamber, a runoff or a ballot measure's result has no side: who decided is
  none, whose cause it advances is neither, and the body is "voters". The voters chose the
  outcome, not NoNews, so a wave election for one party doesn't trigger the 60/40 review.
  Election results show in the spread of bodies. Laws about how elections are run (voter ID,
  mail ballots) are still tagged like any law.
- **Publishing:** an editor report first. The counts go public once hosting is live and a month
  of real counts looks sane.
- **What is published** (decided 2026-12-07, [#90](https://github.com/JustinGOrefice/NoNews/issues/90)): a Balance page linked from About, like the
  Corrections page, with room for the definitions, the 30-day window and both rules. It shows:
  - who decided and whose cause it advances, for national and international stories, as
    left/right shares with the story counts; "reported only" below 20 stories with a side;
  - the 60/40 rule, and when a split is past it, that a review of the sources is under way;
  - state and city splits on their own, with why they're never acted on (#91);
  - the splits of sources shown to one country, by country, each held to the same 60/40 and
    under-20 rules on its own (#218);
  - the spread by kind of body, level of government and country, as counts only;
  - every topic's 30-day reject rate next to the overall rate (2.3).

  Only totals are served. Costs, the per-story tags and the editor's silent-gap flags stay
  private. The page is built ahead and switched off until the check in #90.

**How the counts are measured** ([#89](https://github.com/JustinGOrefice/NoNews/pull/89)): a separate Haiku call (the tagger) runs after the
classifier. It reads the source's own headline and summary, never the rewrite, plus the section
the classifier chose. It gives each published Decisions and Good News story:
- `decided_by`: left, right, both, or none. Courts, central banks, independent regulators,
  companies and charities are none. A government's agencies count as the governing party's side
  whichever way they rule. An officially nonpartisan council or mayor takes the party its
  members belong to (tagging policy v1.3, [#94](https://github.com/JustinGOrefice/NoNews/pull/94)).
  Election results are none (v1.4, [#219](https://github.com/JustinGOrefice/NoNews/issues/219)).
- `advances`: left, right, or neither. Election results are neither.
- for Decisions, the kind of body that decided. An election result's body is "voters", and the
  code clears the side tags of any story with that body, so one slip of the model can't put an
  election result into the split.

The tags live in hidden columns and are never served. They are kept out of the classifier on
purpose: asking the classifier for them made its rewrites of mirrored stories drift apart
([[Classifier Eval]]). The tagger's rules are in `backend/src/nonews/tagging_policy.md`.

**Who governs** (decided 2026-12-11): which party governs a country changes, and the model's
memory of it goes stale without anyone noticing: a prime minister is replaced, a chamber changes
hands in January, a coalition is still being negotiated. So the owner keeps a table,
`backend/src/nonews/who_governs.md`, with one row per country whose national news or laws NoNews
carries: the government, its side, the legislature's majority and the day the row was checked.
The tagger's prompt ends with one line per row, and it is told to go by the list unless the
article itself says a different party decided. A row can carry a date (the U.S. row says when the
next Congress starts), because the tagger sees each story's publication date. States, provinces
and cities still come from what the model knows. When a government, its leader or a majority
changes, edit the row and its date. The tests fail on a malformed row and on a country that has a
source but no row. The table changes the tagger's prompt, not the editorial policy, so a change
needs no paid classifier run. The tagger's own eval ([[Classifier Eval]]) is the check.

### 2.2 Facts from the source, and only the source

The rewrite rules forbid adding anything the source didn't say. This is the strongest
protection against the model inventing facts, and it should stay absolute.

It has a cost: a story can be accurate and still misleading through what it leaves out. For
example, "Agency finalizes rule" says nothing about the earlier court ruling that forced the
agency's hand.

**Decided:** the rule stays absolute, with no exceptions for well-known context. Missing context
is solved by linking more sources, not by letting the model fill gaps from memory. [[Roadmap]]
item 6, linking Decisions stories to the primary document, does exactly that. Item 5, merging
coverage of the same story, does the rest.

### 2.3 "When in doubt, reject", and which decisions matter

The filter prefers missing a good story to showing a bad one. That fits the brand: a calm feed
that rarely wastes your time is worth more than a complete one.

**Decided:** Decisions are chosen because they **affect society and everyday life**, not
because they are officially important. A decision qualifies when it changes what many people
pay, what they may or must do, their rights, safety, health, schools, work, or public services.
Procedural votes, internal appointments and technical corrections don't qualify, however
official (policy v0.3).

That also closes a gap. Contested subjects produce more stories whose facts "cannot be
separated from framing", so they used to disappear from the feed even when real decisions were
made. In policy v0.3, a final decision that affects everyday life is never rejected for framing
alone. The framing is dropped, and the summary states what was decided and who it affects.

**Decided:** a topic is reviewed for a silent gap when, over 30 days, its reject rate is
25 points or more above the overall reject rate, or it has no included stories while its
articles are still being fetched.

**Built** ([#89](https://github.com/JustinGOrefice/NoNews/pull/89)): `nonews balance` lists these topics. The tagger gives every article the
classifier judged, included or rejected, its own hidden topics, so both sides of the comparison
come from one judge.

**Decided** (2026-12-07, [#90](https://github.com/JustinGOrefice/NoNews/issues/90)): the public figure is every topic's reject rate, not a list
of silent gaps. Some gaps are the policy working as written: a topic like crime draws more
sensational coverage, so more of it is rejected. A public "silent topics" list would read as an
admission of bias for those. So the Balance page (2.1) shows each topic's judged, published and
rejected counts next to the overall rate, and readers can see any gap themselves. The flags, and
the editor's review of each one, stay with the editor.

### 2.4 Attention is the reader's, not ours

NoNews should not optimize for time in app, sessions per day, or clicks. Those are the metrics
that turned news into outrage.

- Feeds end. The app should say "You're caught up" rather than loading more forever.
- No streaks, no "breaking" badges, and no push notifications except an optional daily digest.
- No ranking by predicted engagement, ever. Ranking uses substance, recency, and the reader's
  chosen topics (see [[Personalization]]).
- Success is "readers come back and trust it", not "readers stay longer".

**Decided:**
- "NoNews never optimizes for engagement" is a public commitment, stated on the About tab.
- NoNews measures weekly returning readers, story-level "this was useful" taps, and the
  "report a problem" rate. Never time in app.
- Shares are not counted (decided 2026-12-09, [#255](https://github.com/JustinGOrefice/NoNews/issues/255)). Share on a story page passes its neutral
  headline, a line saying AI wrote it, and the source's link ("… (via NoNews)", then "Headline
  written by AI. Read the original: https://…") to the system share sheet, or on the web to the
  Web Share API or the clipboard. Nothing about it is sent to NoNews. Only
  published stories with a source page have it; stories have no public NoNews page yet.
- To save money, local sources are classified only for regions someone reads (decided
  2026-12-09, [#116](https://github.com/JustinGOrefice/NoNews/issues/116)). The server keeps which local regions were asked for on which day, and nothing
  else: no count, no reader ID, no address, no time of day ([[Personalization]]).

### 2.5 Transparency is part of the product

Readers can't verify neutrality by feel. They need to be able to inspect it.

- The editorial policy is public (it's AGPL, in the repo) and versioned. Each story records which
  policy version and which model classified it.
- Add a "Why is this here?" view on each story: its section, its substance and sensationalism
  scores, the policy version, and a link to the policy.
- Publish rejection statistics, so readers can see what NoNews leaves out, not only what it
  shows.
- Publish corrections. If a source corrects or retracts a story, NoNews shows that, rather than
  silently updating or deleting.

**Decided:** "Why is this here?" and published corrections come before launch. Public rejection
statistics and balance counts come after launch. The counts are measured from #89 on (2.1).

**Built** ([#50](https://github.com/JustinGOrefice/NoNews/pull/50)):
- **"Why is this here?"** on every story page: section, scores against the feed's bar, model,
  policy version, and links to both policies and their history.
- **Source revisions:** a published story whose feed item changes is reclassified from the new
  text, and the earlier wording is kept. Its primary document is looked up again from the new
  text, and the old link stays until that lookup replaces it
  ([#177](https://github.com/JustinGOrefice/NoNews/issues/177)). The change is shown
  publicly when the source added a correction note.
- **Editor corrections:** the editor can correct a rewrite (`nonews correct`) or withdraw a
  story (`nonews retract`), with a public note and the earlier wording. An election result that
  later changes (a called race whose call is withdrawn or whose concession is taken back, or a
  result overturned by a recount or a court) goes through the same two commands. There's no
  separate rule and no automatic retraction
  ([#219](https://github.com/JustinGOrefice/NoNews/issues/219)). Wrong topics or regions are
  fixed with `nonews retag`, which keeps the old tags but shows no notice: tags file a story,
  they don't report it ([#350](https://github.com/JustinGOrefice/NoNews/issues/350)).
- **A mayor's veto** ([#278](https://github.com/JustinGOrefice/NoNews/issues/278)): a city
  decision is published at the council's vote, and a mayor can veto it days or weeks later. When
  the city's own record shows the veto, the story is retracted automatically with a public note,
  so readers see what changed. This is the one automatic retraction: the source is the
  government's record, not a judgment call. The veto is read from the item's status, or from its
  history in the cities whose status doesn't show it (Seattle, Milwaukee, Columbus, Nashville and
  Kansas City). When the record shows that the mayor struck only some lines and signed the rest,
  the story stays. A veto the council overrides isn't treated as a veto.
  If the council overrides the veto after the story was retracted, the same story is restored
  with a second public note and listed as new, so there is one story per decision and readers
  see both turns ([#285](https://github.com/JustinGOrefice/NoNews/issues/285)).
- **Waiting for the mayor** ([#273](https://github.com/JustinGOrefice/NoNews/issues/273)): NoNews
  doesn't hold a city decision for the mayor's signature. That would delay most cities' decisions
  by one to two weeks and New York's by up to a month, and some cities' records don't show the
  signing. Instead, while the mayor can still veto it, the story carries a fixed note saying so,
  on its card and its page. The note is the same for every story, and no model writes it.
- **AI label:** NoNews's AI writes every headline and summary, so each card, story page and saved
  story says "Summary by AI" after its source and date, and the Corrections page says so too. A
  final score, written from the game data, isn't labelled. The note under a story says the
  summary was written by AI and that AI can get facts wrong, so check the original before relying
  on it. Anthropic's Commercial Terms ask that readers are told this, and the EU AI Act
  (Article 50) may require AI-written public-interest text to be labelled.
- **No silent removals:** a story that's retracted or no longer meets the policy keeps its page,
  with a banner.
- **Paused sources** ([#422](https://github.com/JustinGOrefice/NoNews/issues/422)): a paused
  source's stories ([#389](https://github.com/JustinGOrefice/NoNews/issues/389),
  [#404](https://github.com/JustinGOrefice/NoNews/issues/404)) are hidden, not retracted. They
  leave the feeds, Corrections and About, and a story's page says its source is paused while
  NoNews asks for its permission, without NoNews's rewrite. A story saved on a device keeps only
  its headline and the link to the original while its source is paused.
- **Corrections list:** every correction is listed on a Corrections page linked from About.
- **About tab:** it states the engagement commitment (2.4).

### 2.6 A machine editor with human accountability

A model makes every editorial call. That brings consistency and scale, but the model can make
mistakes and can be manipulated through article text.

- A person owns the policy, the source list, and every reported problem. Readers should be
  told who that is.
- Policy changes are tested against a labelled eval set before they ship (see [[Classifier Eval]]).
- The model can change too: Claude in production, local models in development. Their verdicts
  must be compared on the same eval set before any model is used for the public feed.
  On the eval (policy v0.6.4), Opus 5.5 scores 99% on selection, and the local gpt-oss:20b
  scores 82% with 30% of the stories that should be rejected let in, so local models stay in
  development.

**Decided:** the production model is whichever model scores best for its cost on the eval set.
A cheaper model replaces Opus 5.5 only if it matches Opus 5.5's eval results. See
[[Monetization]] section 2.

**Decided:**
- **The human editor** is the project owner, shown publicly under the role "NoNews editor" with a
  contact address, not a personal name.
- **Release rule:** a policy or model change ships only if it scores at least as well as the
  current version on the eval set overall, and drops no more than 5 points on any single
  section.
- **Confirming a selection drop** (decided 2026-12-03): sections are small (Sports has 6
  cases), so one story can move a section by 12–20 points. A lower overall score or a section
  drop of more than 5 points triggers a rerun of the stories that flipped, 5 times on each
  version. The change fails only if a story fails in most reruns on the new version and not
  on the current one. A story whose classifier call was the same on both versions, as when
  only the reviewer changed, flipped by chance and isn't rerun (2026-12-21, [#361](https://github.com/JustinGOrefice/NoNews/issues/361)).
- **Balance part of the release rule** (changed 2026-12-02): a change fails on balance if its
  balance score falls below the current version's 95% range. A fixed 5-point limit couldn't be
  enforced: with the number of pairs the eval can afford, a 5-point drop can't be told apart
  from chance.
- **Confirming a balance pair** (decided 2026-12-12,
  [#310](https://github.com/JustinGOrefice/NoNews/issues/310)): a mirrored pair treated
  differently in at least 3 of 5 runs when the current version wasn't is rerun 10 times on
  each version. The change fails only if the candidate treats the pair differently in most
  reruns, and alike in at least 3 fewer of every 10 than the current version
  ([#314](https://github.com/JustinGOrefice/NoNews/issues/314)). Most pairs sit near half, so
  5 runs alone failed a candidate no different from the current version about 87% of the time;
  with the reruns but no minimum gap, about 44%; with the gap, about 19%.

## 3. Hard cases and rulings

Rulings decided on 2026-12-02. Each goes into editorial policy v0.4 with a worked example, and
each should become an eval-set entry with the agreed answer.

| Case | Ruling |
| --- | --- |
| Death of a major sports figure | Include as Sports, for major figures only, written around career facts. Nothing about the cause of death beyond what the source states plainly, and no personal life. |
| A court ruling on a culture-war issue | Include final rulings that affect everyday life, rewritten without framing (the 2.3 decision). |
| A disaster with a policy response | Include the policy response as Decisions. The disaster itself stays out. |
| Election results | A race for President, Senate, House or governor, its primary, or control of a chamber goes in once the source reports both that the Associated Press has called it and that the loser has conceded. Other desks need not have called it yet, but a desk calling it for someone else or withdrawing its call keeps it out. The headline names the winner and the concession; the summary says who called it, and that it isn't certified yet when the source says so. A call alone, a concession before the call, tallies, projections, disputed races and a recount being ordered stay out. A certified result goes in even when the loser says they will challenge it in court. A single House race goes in only if the article says it decides control of the House, at the call and at certification alike. A governor race goes in like any other race, shown to everyone and moved up for that state's readers. A runoff goes in once the official count confirms it. Ballot measures and other offices: certified or official results only. Another country's national election: its official result when it decides who governs; coalition talks stay out. Several races in one article are a roundup (decided 2026-12-08 and 2026-12-09; AP's call alone counts, decided 2026-12-10; policy v0.6.6, [#219](https://github.com/JustinGOrefice/NoNews/issues/219); a certified result under challenge, decided 2026-12-31, policy v0.6.11, [#359](https://github.com/JustinGOrefice/NoNews/pull/359)). |
| A company's product that solves a real problem | Good News only if the source is independent of the company and reports a measured result. Otherwise reject as `commercial`. |
| A government announcement, not yet in effect | Only final, enacted decisions. An announced plan is included when it takes legal effect. |
| A bill passed by a legislature | A Decision only once it becomes law: signed, given assent, law without a signature, or passed over a veto. Until then `trivial`, in every country, including where assent follows automatically. A veto is a Decision. A city council's passing vote stays the city's Decision (decided 2026-12-09, policy v0.6.6, [#262](https://github.com/JustinGOrefice/NoNews/issues/262)). |
| International decisions | For everyone: international decisions that affect many people, such as treaties and major foreign laws; routine foreign domestic politics stays out. Since [#251](https://github.com/JustinGOrefice/NoNews/pull/251) readers outside the US get stories only about the US last, labelled "About the United States" (decided 2026-12-08, [#218](https://github.com/JustinGOrefice/NoNews/issues/218)). |
| Another country's national news | A country's public broadcaster's politics feed is shown only to readers there, and all five are paused for now: the UK's ([#389](https://github.com/JustinGOrefice/NoNews/issues/389)), Ireland's, New Zealand's, Canada's and Australia's ([#404](https://github.com/JustinGOrefice/NoNews/issues/404)). There are also the UK's, Canada's, Australia's and Ireland's newly enacted Acts (the UK's reader is [#301](https://github.com/JustinGOrefice/NoNews/pull/301), Acts only, decided 2026-12-10). Those items are judged by the same rules as every other article: a national law, budget or ruling that affects many people is a Decision; party conflict, polls and proposals are rejected (decided 2026-12-10, [#218](https://github.com/JustinGOrefice/NoNews/issues/218)). A separate ruling to judge them for that country's people was drafted as policy v0.6.7 and not shipped (owner decision 2026-12-17, [#287](https://github.com/JustinGOrefice/NoNews/pull/287)). India waits for a source that meets the criteria ([#226](https://github.com/JustinGOrefice/NoNews/issues/226)). |
| A law from a state legislature | Shown only to readers in that state, and judged for that state's people: a law that changes things for many people there is a Decision even when it wouldn't matter nationally. Laws that name or commemorate things, make technical fixes, or touch only a few officials are `trivial` (decided 2026-12-04, policy v0.6.1, [#63](https://github.com/JustinGOrefice/NoNews/pull/63)). |
| A city council decision | Shown only to readers in that city, and judged for its residents: an ordinance, budget, tax, fee or rate change, citywide rule or new public program is a Decision. Contracts, grants, purchases, one claim, one property's zoning, appointments and honors are `trivial` (decided 2026-12-05, policy v0.6.4, [#79](https://github.com/JustinGOrefice/NoNews/pull/79)). |
| A scientific preprint | Allowed in Deep Dives, labelled "not yet peer-reviewed" in the summary. |
| A claimed breakthrough the source itself hedges ("appears solved", "if confirmed") | `unverified_claims` until a source reports it confirmed: accepted by the field, peer-reviewed, or independently replicated. It applies when the source doubts whether the result is real, not how far it reaches: a study that "suggests" and a plainly reported preprint stay in. The same for every claimant, AI included (decided 2026-12-09, policy v0.6.6, [#263](https://github.com/JustinGOrefice/NoNews/issues/263)). |
| A technical correction to a rule (Federal Register) | Always reject (`trivial`). |
| A notice that a rule took effect, or a leadership election | Judge the change, not the document. Include the notice only if the rule itself changes things for many people. Leadership elections inside a party or chamber are internal appointments: reject. Primaries are elections, under the elections ruling. |
| A roundup covering several stories (e.g. a PBS segment) | Reject. A story must be about one thing. |
| A regular-season game | Trivial for everyone, however close or dramatic, unless it sets a record or reaches a career milestone. Readers who follow a team get its regular-season final scores from team results. Postseason games, finals, major tournaments and international competitions are included (decided 2026-12-04, policy v0.6.3). |
| A completed trade, transfer or signing | Sports, stated as fact, when the team, league or player announced it. Talks and anonymous reports stay out as `unverified_claims` (decided 2026-12-04, policy v0.6.3). |
| Markets and weather | A central bank's rate decision, and an official response such as a declared emergency or approved relief, are Decisions. Daily market moves, stock prices, forecasts and storm coverage are `trivial` (decided 2026-12-04, policy v0.6.3). |
| A research or explainer article with a one-sentence teaser | Deep Dives when the headline and summary say what it found or explains. `insufficient_information` is only for items with nothing to report. An announcement whose benefit "could" come later is still an announcement, and a teaser built on a threat is still `sensational` (decided 2026-12-04, policy v0.6.2). |
| The source's loaded verb stated as fact (e.g. a bill "weakens" laws) | Attribute it ("critics say it weakens…") or replace it with neutral wording ("would change…"). A synonym ("loosens", "rolls back") is still the judgment. |
| A rule where the source gives only the agency's reason | The decision-maker's own stated reason may be included, attributed ("the agency says…"), never as fact. |
| A group's religious or political identity (e.g. "evangelical churches" vs "progressive organizers") | Keep it for every group or for none. Never comment on the source or on what it left out. |

## 4. What this means for the policy text

Policy v0.3 (2026-12-02) applies the decisions in 2.1 and 2.3: Decisions by everyday impact,
equal treatment of all sides, equal arguments in summaries, and no framing rejections for final
decisions that affect everyday life.

A first test of v0.3 with the local model (gpt-oss:20b) on 45 real articles produced the new
hard cases in section 3. It also showed that some rules need worked examples in the policy, not
just definitions.

Policy v0.4 adds the core promise and the three tests at the top of the policy, plus the
section 3 rulings with short worked examples. It shipped on 2026-12-02 after the eval showed it
beat v0.3 on Opus 5.5 (97% against 94% selection).

Policy v0.5.1 adds the rulings on attributed reasons and group identity, and tells
`why_it_matters` to use only what the source states. It also states that the rewriting rules
limit what is written, not which stories get in. Without that sentence, v0.5 rejected good
stories with short feed summaries and failed the release rule. With it, v0.5.1 kept v0.4's 97%
selection and improved the rewrites (faithfulness 70% to 88%). Results are on
[[Classifier Eval]].

Policy v0.5.4 (shipped 2026-12-03) adds one rewriting rule: keep the source's level of
certainty. A study the source says "found" something "finds" it, not "links" or "suggests", and
no hedge the source doesn't use is added, whichever side the result favours. It fixed the
minimum wage headline that softened only the finding against minimum wage increases.

Policy v0.5.8 (shipped 2026-12-03) adds three rules: no religious, political or ideological
labels in headlines; name the deciding body the same way for every country ("China's Ministry
of Commerce", not "China"); and when a decision moves money from one thing to another, the
headline names both sides. A second Claude call, the slant reviewer, then checks each included
rewrite against seven fixed standards and corrects it, without changing what gets in. Together
they nearly doubled the balance score on the mirrored pairs.

Policy v0.6.2 (shipped 2026-12-04) adds a "Short teasers" ruling. The longer field instructions
in v0.6.0 tipped the classifier into rejecting one-sentence research and explainer teasers as
`insufficient_information`, including a health explainer readers used to see
([#57](https://github.com/JustinGOrefice/NoNews/issues/57)). The ruling took three drafts: the
first also let in a worst-case teaser, and the second a press announcement, so the final text
says the ruling only decides whether a teaser is too thin. Results are on [[Classifier Eval]].

Policy v0.6.3 adds the rulings from the [[Editorial Policy Review]]: sports significance,
completed deals, and markets and weather (rows in section 3). It got all 14 new and relabelled
eval cases right and changed no other verdict. Results are on [[Classifier Eval]].

Policy v0.6.1 ([#63](https://github.com/JustinGOrefice/NoNews/pull/63)) and v0.6.4 ([#79](https://github.com/JustinGOrefice/NoNews/pull/79)) add the Local decisions and
City decisions rulings (rows in section 3). Items from a state legislature or a city council
source are judged for the people of that place, and only readers there see them, so a law that
matters to one state can be a Decision without mattering nationally. Results are on
[[Classifier Eval]].

Policy v0.6.6 ([#219](https://github.com/JustinGOrefice/NoNews/issues/219), [#262](https://github.com/JustinGOrefice/NoNews/issues/262), [#263](https://github.com/JustinGOrefice/NoNews/issues/263)) asks for the same thing three
times: a sign in the article that the outcome is final.

- **Elections.** With certified results only, NoNews reported the result everyone was waiting
  for weeks after readers had heard it elsewhere. A call alone isn't enough, because our feeds
  don't confirm each other: NPR and PBS both report AP's calls, so "several sources say so"
  usually means "AP said so". The loser's concession is the independent check, and since the
  classifier judges one article at a time, both have to be in the article. Certification is
  still its own Decision. A single House race matters nationally only when the article says it
  decides control of the House, and that test applies at the call and at certification alike,
  so a race is never left out on election night and included weeks later. A governor is a
  decision for a whole state, so a governor race goes in like any other race and is moved up
  for that state's readers, as a state law is (decided 2026-12-10). A call that's later withdrawn
  goes through `nonews correct` or `nonews retract`, with no new rule.
- **Bills.** A bill sent for signature can still be vetoed, and when it's signed the same law
  would show up a second time. So a bill counts only once it's law. Assent counts the same way
  in every country: the classifier can't know from one article whether a country's assent is a
  formality, and the filter applies one rule to all countries. City councils are the exception:
  a city's records are its council votes, and whether a mayor can veto varies by city.
- **Claimed breakthroughs.** The classifier can't check a result; the source's own hedge is
  the only signal it has. "Appears solved" is the source saying it might not be, so it waits
  for a source that reports it confirmed. A finding stated with care ("suggests") is real but
  limited, and keeps its certainty under the rewriting rules.

The political-actor tags for balance counts (2.1) are not in the classifier: a separate tagger
gives them ([#89](https://github.com/JustinGOrefice/NoNews/pull/89)). Putting them in the classifier (a v0.7.0 draft) failed the release rule;
see [[Classifier Eval]].

Every policy change is measured on the [[Classifier Eval]] before it ships, under the release rule in 2.6.
