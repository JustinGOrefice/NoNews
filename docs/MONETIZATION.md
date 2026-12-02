# Monetization (draft for discussion)

How NoNews can pay for itself without breaking the promises in [PHILOSOPHY.md](PHILOSOPHY.md).
Short term: reader donations through Ko-fi (the donate button on the About tab). This document
covers what NoNews costs to run, which revenue models fit, which ones don't, and a staged plan.

Status: draft. Cost figures are estimates from list prices and should be replaced with real
numbers from the Anthropic console after a week of scheduled runs.

## 1. The constraint: money must not change the editorial calls

Most news monetization pays for attention: ads pay per view, and engagement drives
subscriptions. That incentive is what produces outrage and clickbait, the thing NoNews exists
to avoid. So the test for any revenue source is:

> Would this revenue grow if NoNews made its feed angrier, longer, or more addictive?

If yes, it's out. If it is neutral to that, or grows only when NoNews is more trustworthy, it's
a candidate.

Two more constraints:

- **No funder can influence coverage.** Advertisers, sponsors and grant-makers get no say over
  sources, the policy, or individual stories. This should be written down and published.
- **The code is open source under the AGPL.** Anyone can run their own NoNews. What can't be
  copied is the trust and the hosted service, so the revenue should come from the service, not
  from locking up the code.

## 2. What it costs to run

| Item | Estimate | Notes |
| --- | --- | --- |
| Classification (Claude Opus 5.5, `low` effort) | ~$0.005–0.015 per article | Output tokens (reasoning plus about 300 tokens of JSON) dominate. Input is ~1.2k tokens, cheaper if the policy prompt caches. |
| Same, run through the Batch API | ~half of the above | Fine for a 30-minute schedule, because results don't need to be instant. |
| Volume | ~300–600 new articles/day | 15 sources. The prefilter removes some before any AI call. |
| **Classification total (Opus 5.5)** | **~$50–250 / month** | Lower end with batching. Measure this. |
| Classification with Haiku 5.5 | ~$5–10 / month | Much cheaper. Quality must be checked on the eval set first. |
| Classification with a local model | $0 per article | Needs an always-on GPU machine. Lower quality in early tests. |
| Backend hosting (small VM + SQLite) | ~$5–20 / month | The API is read-only and light. |
| Apple Developer Program | $99 / year | Required for the App Store. |
| Google Play developer account | $25 once | |
| Domain, email | ~$2–5 / month | |

**Rough total: about $70–300 a month, or $1,000–3,500 a year,** mostly the AI. Two cost
levers come before any revenue decision:

1. **Measure caching.** The policy prompt is ~1k tokens, which may be below the model's
   minimum cacheable length. If `cache_read_input_tokens` is zero, the cache isn't working.
2. **Test cheaper models against the eval set.** If Haiku 5.5 or batched Sonnet 5.5 matches
   Opus quality on the labelled headlines, costs drop by 5–40×. This needs the eval set
   (roadmap item 3) anyway.

Costs grow with the number of *sources*, not the number of *readers*. Each article is
classified once, however many people read it. That's unusual, and it's good news: reader growth
barely raises costs, so modest donations can cover a large audience.

## 3. Revenue options

| Option | Fits the constraint? | Revenue potential | Effort | Verdict |
| --- | --- | --- | --- | --- |
| **Donations** (Ko-fi, one-off and monthly) | Yes: grows with trust | Low to medium | Done (PR #5) | **Now** |
| **Membership with extras** (no paywall on news) | Yes, if extras are convenience features, not news | Medium | Medium | **Next, once there's an audience** |
| **Grants** (journalism, civic-tech and media-literacy funders) | Yes, with an independence policy | Medium, one-off | High (applications) | **Worth pursuing** |
| **Nonprofit structure** | Yes, and it improves donation and store rules | Unlocks the above | High (legal) | **Decide within a year** |
| **API/licensing of the filtered feed** to schools, libraries, apps | Yes: buyers pay for neutrality | Medium | Medium | **Later** |
| **Hard paywall / subscription required** | Partly: no engagement incentive, but it shuts out readers | Medium to high | Medium | **No.** Calm, neutral news should be free to read. |
| **Sponsorship** ("Today's feed supported by …") | Risky: the policy rejects `commercial` stories, and a sponsor looks like influence | Medium | Low | **No**, except possibly foundation underwriting with a published independence policy |
| **Display or programmatic ads** | No: they pay for attention and tracking | Low at this size | Low | **No** |
| **Affiliate links** | No: they reward pushing products | Low | Low | **No** |
| **Selling data** | No | — | — | **Never** |

### 3.1 Donations (now)

- Ko-fi, one-off and monthly. The button only appears on the About tab, never in the feed
  (PR #5).
- Tell readers, honestly, what donations pay for. A small public "costs and funding" page
  covering monthly AI and hosting costs against donations fits the transparency principle and
  is one of the best-converting donation pitches.
- **Store rules are the main risk.** Apple and Google treat donations to individuals differently
  from donations to registered nonprofits, and enforcement is uneven. The button is off in phone
  builds by default until the current rules are checked for each store and country. Becoming a
  nonprofit removes most of this uncertainty (see 3.4).
- **Realistic expectations:** donations typically come from a small percentage of regular
  users. Covering ~$150/month needs on the order of 30–50 monthly supporters at $3–5.

### 3.2 Membership with extras (next)

Everyone keeps free access to all the news. Members get conveniences that cost something to
run or build:

- Personalization synced across devices (see [PERSONALIZATION.md](PERSONALIZATION.md); free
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

Journalism, civic-tech and media-literacy funders back projects that reduce polarization and
improve the information ecosystem. That is NoNews's pitch. Grants suit one-off costs: the eval
set, the policy review, local-government sources, and accessibility work.

- **Needs:** a clear mission statement (PHILOSOPHY.md), usage numbers, and often a nonprofit
  or fiscal sponsor.
- **Risk:** funder influence, real or perceived. Publish every funder and the independence
  policy.

### 3.4 Nonprofit structure (decide within a year)

A 501(c)(3), or a fiscal sponsor as a first step, would make donations tax-deductible. It would
also make donation links in the apps much safer under store rules, and is often required for
grants. The cost is legal setup, annual filings, and a board. A fiscal sponsor provides most of
the benefits sooner, for a percentage fee.

### 3.5 Licensing the filtered feed (later)

The output is a neutral, sourced, sectioned stream of what actually changed. That could be
useful to schools (civics and media literacy), libraries, newsletters, and other apps. Charging
institutions for API access or bulk licensing keeps it free for individual readers. Before
this, check each source's terms. Republishing summaries commercially may need permission, even
though NoNews links to every original.

## 4. Staged plan

1. **Now (pre-launch):** ship the Ko-fi button (PR #5). Measure real AI costs for a week. Test
   cheaper models against the eval set. Write and publish the independence policy.
2. **Launch:** a public "costs and funding" page. Donations only.
3. **3–6 months after launch:** if there's a steady audience, add the membership with
   extras. Decide on a fiscal sponsor or nonprofit. Start grant applications.
4. **Later:** offer feed licensing to institutions, if there's demand.

## 5. Decisions needed

- [ ] Adopt the test in section 1 ("would this revenue grow if the feed got angrier?") as the
      rule for all future revenue ideas?
- [ ] Rule out ads, affiliate links and hard paywalls permanently, and say so publicly?
- [ ] Publish a costs-and-funding page?
- [x] Production model: **decided 2026-12-02.** Use the cheapest model that matches Opus 5.5's
      results on the eval set, batched where possible. Until the eval set exists, Opus 5.5 stays.
- [ ] Explore a fiscal sponsor or nonprofit structure now, or after launch?
- [ ] Who handles donor and funder relations, and the independence policy?
