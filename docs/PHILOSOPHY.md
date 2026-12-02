# Article philosophy (draft for discussion)

What NoNews believes a story is for, what it owes the reader, and how those beliefs turn into
the rules in [`editorial_policy.md`](../backend/src/nonews/editorial_policy.md). The policy
says *what* the filter does. This document says *why*, so that future changes to the policy can
be checked against it.

Status: draft. Each section ends with the decisions it asks for. The agenda in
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

### 2.1 Neutral, not "balanced"

The policy promises that NoNews "takes no side". There are two ways to read that:

- **Neutral wording:** each story is described without judgment. NoNews does this today.
- **Balanced selection:** the *set* of stories doesn't favor anyone. NoNews doesn't measure
  this yet.

Neutral wording alone doesn't make a neutral feed. If the sources cover one party's decisions
more often, or "Good News" keeps landing on one side's causes, the feed is slanted even when
every headline is neutral.

**The risk on the other side is false balance:** adding stories, or softening facts, to make the
two sides look even. That's also spin.

**Recommendation:** commit to *procedural* neutrality, not *outcome* balance. NoNews applies
the same tests to everyone and publishes how it does so. It audits selection on a regular
schedule, and fixes any *process* that's skewed, such as sources or rules. It never adjusts
individual stories to even up a count.

Decide:
- [ ] Is procedural neutrality the commitment, stated publicly on the About tab?
- [ ] What gets audited, and how often? (Suggested: monthly counts of Decisions stories by
      branch, level of government, and party of the deciding body, published.)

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

### 2.3 "When in doubt, reject"

The filter prefers missing a good story to showing a bad one. That fits the brand: a calm feed
that rarely wastes your time is worth more than a complete one.

There is a downside, though. Rejections are uneven across topics. Contested subjects, like
immigration, guns and abortion, produce more stories whose facts "cannot be separated from
framing". So those topics quietly disappear from the feed, even when real decisions are made
on them. Leaving out a whole area of public life is itself a slant.

**Recommendation:** keep the bias toward rejecting, but add an exception for important
decisions. If a story is a final law, ruling or rule with high substance, it should be included
with a strictly factual rewrite rather than rejected for `partisan_framing`. If the article is
too slanted to rewrite, the primary-source feeds (Federal Register, court opinions) should
supply a neutral version. Track the reject rate for each topic, so silent gaps show up.

Decide:
- [ ] Should final, high-substance decisions override `partisan_framing`?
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

Decide:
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

## 4. What this means for the policy text

When the decisions above are made, these changes to `editorial_policy.md` follow:

1. A one-paragraph statement of the core promise and the three tests, at the top of the policy.
2. An exception for final, high-substance decisions in the `partisan_framing` rule (if 2.3
   is adopted).
3. Explicit rulings for the hard cases in section 3.
4. A version bump. Every story already records the policy version that classified it.

The policy change ships only with the eval set (roadmap item 3), so the change can be measured.
