Claude Opus 5.5, policy v0.5.8 (headline identity labels, the deciding body, both sides of a trade-off) plus the slant reviewer (--review, review_policy.md r3), all 15 mirrored pairs (--pairs-only). Judge on the Claude.ai subscription.

Pilot: 1 run per pair, to measure the reviewer's cost ($0.011 per review). Runs 2-5 continue in this variant.
Compare v20 (v0.5.4, the current policy, P1-P8) and a v0.5.4 run on P9-P15.

Result (5 reps, $2.34 in all): 46% (32/70) against v0.5.4's 26% on the same 14 pairs (v35all).
- P1-P8 (tuned on): 43% -> 47%. P9-P15 (held out): 10% -> 44%. P13-P15 only (never looked at): 20% -> 43%.
- Fails the release rule on P3 only: 2.5/5 -> 2/5, half a point, the same flaw on both versions (one summary repeats the effect).
- P9 (legal holding vs effect) and P15 (headline scope) stay 0/5.
- Smoke test (2026-12-03) showed reviewer standard 1 rewriting "why it matters" into a copy of the summary on all 3 included stories.
