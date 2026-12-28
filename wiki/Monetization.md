# Monetization

How NoNews can pay for itself without breaking the promises in [[Philosophy]].
Short term: reader donations through Ko-fi (the donate button on the About tab). This document
covers what NoNews costs to run, which revenue models fit, which ones don't, and a staged plan.

Status: decisions in section 5 were made on 2026-12-02 and revised on 2026-12-04: NoNews accepts
donations and tracks its costs privately. Nothing about costs or funding is published, and there's
no independence policy, fiscal sponsor or nonprofit for now. The Claude figures in section 2 are
measured in production (`nonews costs`, 18–21 December 2026); the rest are list prices.

## 1. The constraint: money must not change the editorial calls

Most news monetization pays for attention: ads pay per view, and engagement drives
subscriptions. That incentive is what produces outrage and clickbait, the thing NoNews exists
to avoid. So every revenue idea must pass two tests:

> 1. **Incentive:** Would this revenue grow if the feed became more sensational or more addictive?
> 2. **Influence:** Could whoever pays us gain a say over what we cover?

If the answer to either is yes, NoNews doesn't take it. Revenue that is neutral to both, or that
grows only when NoNews is more trustworthy, is a candidate. The first test is about attention,
not length: a member perk such as longer explainers is fine.

Advertisers, sponsors, grant-makers and donors get no say over sources, the policy, or
individual stories.

One more constraint:
- **The code is open source under the AGPL.** Anyone can run their own NoNews. What can't be
  copied is the trust and the hosted service, so the revenue should come from the service, not
  from locking up the code.

## 2. What it costs to run

| Item | Estimate | Notes |
| --- | --- | --- |
| Classification (Claude Opus 5.5, `low` effort) | **$0.007 per article (measured)** | Measured on the [[Classifier Eval]]. About 210 output tokens ($0.004) plus the ~3.8k-token policy read from the prompt cache. Before the caching fix ([#11](https://github.com/JustinGOrefice/NoNews/pull/11)) it was $0.023. |
| Same, run through the Batch API | ~half of the above, if the batch reads the cache | Fine for a 30-minute schedule. Cache hits inside a batch are best-effort (Anthropic quotes 30–98%), and a miss pays 2× the input price to write the policy to the 1-hour cache instead of 0.05× to read it (40 times more), so at low hit rates a batch costs *more* than single calls. Since [#93](https://github.com/JustinGOrefice/NoNews/pull/93) the policies are cached for an hour, so each 30-minute run reads the cache the last one left. |
| What one article costs now (measured, 18–21 Dec 2026) | ~$0.0056 with every task | In production, through batches: $0.0042 per classify call (about 210 output tokens, the ~7.2k-token policy read from the cache), plus $0.0061 per slant-reviewer call on the included ones. The Haiku tasks add about $0.0002. Output is most of the cost. |
| Volume | **~100 articles/day reach Opus (measured)** | 82–142 a day from 18 to 21 December 2026, against 300–600 estimated before launch. About 21% are included. Local sources' articles wait, with no AI call, until a reader wants their region. |
| **Claude total** | **~$18 / month (measured)** | $0.49–0.73 a day from 18 to 21 December 2026, $0.58 on average: classification $0.44, the slant reviewer $0.13, the Haiku tasks (tagger, format, matcher, documents, local screen) about $0.02. The estimate before launch was ~$55, for ~400 articles a day. Classify batches read the cached policy 95–98% of the time; the reviewer's batches 43–82%, so writing its cache is about half of what it costs ([#114](https://github.com/JustinGOrefice/NoNews/issues/114)). |
| Classification with Sonnet 5.5 | ~$11 / month at list prices ($0.0036 per article, measured) | Matches Opus on selection, but failed the eval's balance check (mirrored stories treated alike 6/12 against Opus's 9/12). Not used for now. |
| Classification with Haiku 5.5 | ~$1 / month ($0.00025 per article, measured) | Failed the eval: rejects too many good stories (Good News 80%, Deep Dives 67%). |
| Classification with a local model | $0 per article | Needs an always-on GPU machine. On the eval (policy v0.6.4), gpt-oss:20b let in 30% of the stories that should be rejected, so not for the public feed. As a keep/drop pre-filter in front of Opus it would save about $6 a month at the measured volume, but loses about 1 good story in 100 (lever 6). |
| Backend hosting (small VM + SQLite) | ~$13 / month | DigitalOcean 2 GB ($12) plus usage-based backups ([[Hosting]]). The API is light: mostly reads, plus small writes for reports and feedback. |
| Apple Developer Program | $99 / year | Required for the App Store. |
| Google Play developer account | $25 once | |
| Domain, email | ~$2–5 / month | |

**Rough total: about $45 a month, or ~$500 a year (Claude measured, 2026-12-21),** about 40% of it
the AI. (The estimate before launch was about $75 a month.) Cost levers:

1. ~~**Measure caching.**~~ **Done.** The eval found the cache was written on every call and
   never read. Fixing it ([#11](https://github.com/JustinGOrefice/NoNews/pull/11)) cut
   classification about 3×. Now 82 of 86 calls read the cached policy.
2. ~~**Test cheaper models against the eval set.**~~ **Done 2026-12-02.** Haiku 5.5 failed on
   selection, and Sonnet 5.5 failed on balance, so Opus 5.5 stays (see [[Classifier Eval]]).
   A worked example in the policy might bring Sonnet up to Opus's level, which would halve
   classification cost.
3. ~~**Batch API.**~~ **Done** (the default, `NONEWS_BATCH=1`).
4. ~~**Keep the cache warm for batches.**~~ **Done** ([#93](https://github.com/JustinGOrefice/NoNews/pull/93)): the
   policies are cached for an hour, not 5 minutes. `nonews costs --days 7` shows the real hit
   rate: its "hit" column is the share of cached tokens read rather than written, per task and
   per batch or single call. From 18 to 21 December 2026, classify batches read 95–98%; the
   reviewer's, which run far fewer requests, 43–82%. If batches show writes, set
   `NONEWS_WARM_CACHE=1` ([[Backend Setup]]): one single call then warms the cache
   before a batch that would start cold. It is built but off, and untested against the API
   itself (#114).
5. ~~**Shorter answers for rejected articles.**~~ **Done** ([#124](https://github.com/JustinGOrefice/NoNews/pull/124),
   `NONEWS_SHORT_REJECTS`, on by default). A stop sequence per reject reason ends a rejected
   article's answer right after its reason, without changing the request the model reads, so
   it passed the release rule. It halves a rejected answer's output (about 206 tokens to 102;
   Opus 5.5's thinking still counts), about $2.50 a month at the measured volume. An earlier
   try, asking for empty rewrite fields (policy v0.6.5, 2026-12-05), moved borderline decisions
   and was dropped. See [[Classifier Eval]].
6. **A local keep/drop pre-filter.** **Tested, not adopted (2026-12-08).** gpt-oss:20b on a
   desktop GPU, answering only keep or drop before Opus, dropped 62% of the rejects and 1 of
   100 good stories. At the measured volume (about 81 rejects a day, 79% of what reaches Opus)
   that skips about 50 Opus calls a day, about $6 a month. But it loses about one good story
   every few days, and production would depend on the desktop being on. See
   [[Classifier Eval]] (local models on the desktop GPU).

Costs grow with the number of *sources*, not the number of *readers*. Each article is
classified once, however many people read it. That's unusual, and it's good news: reader growth
barely raises costs, so modest donations can cover a large audience.

## 3. Revenue options

| Option | Fits the constraint? | Revenue potential | Effort | Verdict |
| --- | --- | --- | --- | --- |
| **Donations** (Ko-fi, one-off and monthly) | Yes: grows with trust | Low to medium | Done (PR #5) | **Now** |
| **Membership with extras** (no paywall on news) | Yes, if extras are convenience features, not news | Medium | Medium | **Next, once there's an audience** |
| **Grants** (journalism, civic-tech and media-literacy funders) | Yes, with an independence policy | Medium, one-off | High (applications) | **Not now** (2026-12-04): most need a nonprofit or fiscal sponsor |
| **Nonprofit structure** | Yes, and it improves donation and store rules | Unlocks the above | High (legal) | **Not now** (2026-12-04) |
| **API/licensing of the filtered feed** to schools, libraries, apps | Yes: buyers pay for neutrality | Medium | Medium | **Later** |
| **Hard paywall / subscription required** | Partly: no engagement incentive, but it shuts out readers | Medium to high | Medium | **No.** Calm, neutral news should be free to read. |
| **Sponsorship** ("Today's feed supported by …") | Risky: the policy rejects `commercial` stories, and a sponsor looks like influence | Medium | Low | **No**, except possibly foundation underwriting with a published independence policy |
| **Display or programmatic ads** | No: they pay for attention and tracking | Low at this size | Low | **No** |
| **Affiliate links** | No: they reward pushing products | Low | Low | **No** |
| **Selling data** | No | — | — | **Never** |

### 3.1 Donations (now)

- Ko-fi, one-off and monthly. The button only appears on the About tab, never in the feed
  (PR #5).
- Costs are tracked privately, against donations: `nonews costs` shows what each month's
  Claude calls cost ([#60](https://github.com/JustinGOrefice/NoNews/pull/60); see
  [[Backend Setup]]). A public "costs and funding" page was
  considered and dropped on 2026-12-04: the numbers aren't published.
- **Store rules are the main risk.** Apple and Google treat donations to individuals differently
  from donations to registered nonprofits, and enforcement is uneven. The button is off in phone
  builds by default until the current rules are checked for each store and country. Becoming a
  nonprofit removes most of this uncertainty (see 3.4).
- **Realistic expectations:** donations typically come from a small percentage of regular
  users. Covering ~$150/month needs on the order of 30–50 monthly supporters at $3–5.

### 3.2 Membership with extras (next)

Everyone keeps free access to all the news. Members get conveniences that cost something to
run or build:

- Personalization synced across devices (see [[Personalization]]; free
  personalization stays on-device).
- The daily digest by email.
- Saved stories and reading history across devices.
- Early access to new sections or regions, such as local Decisions.

Two rules: never put a story behind the membership, and never make free readers' feeds worse to
push upgrades. On phones, a membership sold inside the app must go through Apple's and Google's
in-app purchase systems, whose commission (typically 15% for small developers) eats into
revenue. Selling it on the web avoids that, but store rules on linking to web purchases vary by
country.

### 3.3 Grants

Not pursued for now (2026-12-04). Kept here for reference.

Journalism, civic-tech and media-literacy funders back projects that reduce polarization and
improve the information ecosystem. That is NoNews's pitch. Grants suit one-off costs: the eval
set, the policy review, local-government sources, and accessibility work.

- **Needs:** a clear mission statement ([[Philosophy]]), usage numbers, and often a nonprofit
  or fiscal sponsor.
- **Risk:** funder influence, real or perceived. Publish every funder and the independence
  policy.

### 3.4 Nonprofit structure

Not pursued for now (2026-12-04): no fiscal sponsor search, no nonprofit. Kept here for reference.

A 501(c)(3), or a fiscal sponsor as a first step, would make donations tax-deductible. It would
also make donation links in the apps much safer under store rules, and is often required for
grants. The cost is legal setup, annual filings, and a board. A fiscal sponsor provides most of
the benefits sooner, for a percentage fee.

### 3.5 Licensing the filtered feed (later)

The output is a neutral, sourced, sectioned stream of what actually changed. That could be
useful to schools (civics and media literacy), libraries, newsletters, and other apps. Charging
institutions for API access or bulk licensing keeps it free for individual readers. Before
this, check each source's terms. Republishing summaries commercially may need permission, even
though NoNews links to every original. Mesa's council stories would have to be left out, unless
the city gives permission: they're under its noncommercial licence (CC BY-NC-SA 3.0 US,
[#404](https://github.com/JustinGOrefice/NoNews/issues/404)).

## 4. Staged plan

1. **Now (pre-launch):** ship the Ko-fi button (done, PRs #5 and #9). Measure real AI costs for
   a week, and keep tracking them privately. Test cheaper models against the eval set (done).
2. **Launch:** donations only.
3. **3–6 months after launch:** if there's a steady audience, consider the membership with
   extras.
4. **Later:** offer feed licensing to institutions, if there's demand.

## 5. Decisions

Decided on 2026-12-02:

- [x] **Revenue tests:** every revenue idea must pass both tests in section 1, incentive and
      influence.
- [x] **Ruled out permanently, and said publicly:** ads, affiliate links, hard paywalls and
      selling data.
- [ ] ~~**Costs-and-funding page:** published at launch.~~ Dropped 2026-12-04: costs are tracked
      privately and not published.
- [x] Production model: **decided 2026-12-02.** Use the cheapest model that matches Opus 5.5's
      results on the eval set, batched where possible. Until the eval set exists, Opus 5.5 stays.
- [ ] ~~**Fiscal sponsor:** explore one now.~~ Dropped 2026-12-04, along with grants and a
      nonprofit for now.
- [x] **Donors and funders:** the project owner handles donor and funder relations. No
      independence policy is planned while there are no grants (2026-12-04).
