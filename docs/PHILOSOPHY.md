# Article philosophy (draft for discussion)

What NoNews believes a story is for, what it owes the reader, and how those beliefs turn into
the rules in [`editorial_policy.md`](../backend/src/nonews/editorial_policy.md). The policy
says *what* the filter does. This document says *why*, so that future changes to the policy can
be checked against it.

Status: draft. Decided on 2026-12-02: balanced coverage (2.1), Decisions chosen by everyday
impact (2.3), and production model chosen by eval score (2.6). The other sections still end
with the decisions they ask for. The agenda in
[EDITORIAL_POLICY_REVIEW.md](EDITORIAL_POLICY_REVIEW.md) still applies. This document should
settle its "why" questions first.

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

1. **Measure first.** The classifier tags each Decisions and Good News story with the
   political actors involved: who decided, and whose cause it advances, where that's stated in
   the source. A monthly report counts them. (Needs a classifier field; not built yet.)
2. **Fix the inputs, not the stories.** When counts are uneven, first add sources that cover the
   under-represented side's decisions well, especially primary sources such as state
   legislatures, court opinions and agency records, which aren't slanted by an outlet's choices.
3. **Rebalance the feed only after that.** If the inputs are fixed and the counts are still
   uneven, ranking can promote stories from the under-covered side, among stories that already
   passed the filter. Never let a story in that would otherwise be rejected just to even the
   count.
4. **Publish the counts** on the About tab or a transparency page.

Still to decide:
- [ ] What counts as a "side" for counting: parties only, or also branches, levels of
      government, and countries?
- [ ] What window and tolerance trigger action (e.g. 30 days, more than 60/40)?

### 2.2 Facts from the source, and only the source

The rewrite rules forbid adding anything the source didn't say. This is the strongest
protection against the model inventing facts, and it should stay absolute.

It has a cost: a story can be accurate and still misleading through what it leaves out. For
example, "Agency finalizes rule" says nothing about the earlier court ruling that forced the
agency's hand.

**Recommendation:** keep the rule. Solve missing context by linking more sources, not by
letting the model fill gaps from memory. Roadmap item 6, linking Decisions stories to the
primary document, does exactly that. Item 5, merging coverage of the same story, does the rest.

Decide:
- [ ] Keep "facts only from the source" absolute, with no exceptions for well-known context?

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

Still to decide:
- [ ] What reject rate for one topic should trigger a review?

### 2.4 Attention is the reader's, not ours

NoNews should not optimize for time in app, sessions per day, or clicks. Those are the metrics
that turned news into outrage.

- Feeds end. The app should say "You're caught up" rather than loading more forever.
- No streaks, no "breaking" badges, and no push notifications except an optional daily digest.
- No ranking by predicted engagement, ever. Ranking uses substance, recency, and the reader's
  chosen topics (see [PERSONALIZATION.md](PERSONALIZATION.md)).
- Success is "readers come back and trust it", not "readers stay longer".

Decide:
- [ ] Make "we never optimize for engagement" a public commitment?
- [ ] What should NoNews measure instead? (Candidates: weekly returning readers, story-level
      "this was useful" taps, and "report a problem" rates.)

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

Decide:
- [ ] Which of these come before launch? (Suggested: "Why is this here?" and corrections.)

### 2.6 A machine editor with human accountability

A model makes every editorial call. That brings consistency and scale, but the model can make
mistakes and can be manipulated through article text.

- A person owns the policy, the source list, and every reported problem. Readers should be
  told who that is.
- Policy changes are tested against a labelled eval set before they ship (roadmap item 3).
- The model can change too: Claude in production, local models in development. Their verdicts
  must be compared on the same eval set before any model is used for the public feed.
  An early local run already showed differences, such as an obituary included as Sports and a
  transfer analysis rejected as "trivial".

**Decided:** the production model is whichever model scores best for its cost on the eval set.
A cheaper model replaces Opus 5.5 only if it matches Opus 5.5's eval results. See
[MONETIZATION.md](MONETIZATION.md) section 2.

Still to decide:
- [ ] Who is the named human editor?
- [ ] What eval score must a policy or model change reach before it ships?

## 3. Hard cases the policy doesn't settle yet

Concrete cases to rule on, because the rules come from rulings like these. Each should become
an eval-set entry with the agreed answer.

| Case | Current behavior | Question |
| --- | --- | --- |
| Death of a major sports figure | Included as Sports (local model run) | Are obituaries "what happened in sport", or personal lives? Suggest: include, focused on career facts only. |
| A court ruling on a culture-war issue | Often rejected (`partisan_framing`) | Should the decisions override in 2.3 apply? |
| A disaster with a policy response | Disaster rejected, response allowed | Is that line clear enough to the model? |
| Election results | Certified results count as Decisions; races do not | What about projected winners on election night? |
| A company's product that solves a real problem | Rejected (`commercial`) | Can it be Good News if the source is independent? |
| A government announcement, not yet in effect | Unclear | Is an announced plan a "decision", or only a final, enacted one? |
| International decisions | Allowed, no rule on scope | US-first, or treat all jurisdictions equally? |
| A scientific preprint | Allowed under Deep Dives | Should unreviewed findings be labelled as such? |
| A technical correction to a rule (Federal Register) | Policy v0.3 says none; the local model still included two | Add explicit examples to the policy, and eval cases. |
| A roundup covering several stories (e.g. a PBS segment) | The local model wrote up only one item, so the headline no longer matched the link | Reject roundups, or require the rewrite to match the item the headline is about? |
| The source's loaded verb stated as fact (e.g. a bill "weakens" laws) | The local model kept it | Attribute or neutralize characterizations ("would change", "critics say it weakens"). |

## 4. What this means for the policy text

Policy v0.3 (2026-12-02) applies the decisions in 2.1 and 2.3: Decisions by everyday impact,
equal treatment of all sides, equal arguments in summaries, and no framing rejections for final
decisions that affect everyday life.

A first test of v0.3 with the local model (gpt-oss:20b) on 45 real articles produced the new
hard cases in section 3. It also shows that some rules need worked examples in the policy, not
just definitions. Claude has not been tested on v0.3 yet.

Still to come:

1. A one-paragraph statement of the core promise and the three tests, at the top of the policy.
2. Explicit rulings and short examples for the hard cases in section 3.
3. A classifier field for the political actors in a story, so counts can be balanced (2.1).

The policy change ships only with the eval set (roadmap item 3), so the change can be measured.
