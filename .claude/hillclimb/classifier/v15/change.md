# v15: v9 re-judged on the Claude.ai subscription

No classifier calls. This re-grades v9's stored rewrites (Opus 5.5, policy v0.5.1, mirrored pairs x3)
with the same Opus 5.5 judge, run through Claude Code on the Pro subscription (`--judge-via
subscription`) instead of the API. It checks whether subscription-judged scores can be compared
with API-judged ones.

Result: 166 of 168 rewrite checks match. The subscription judge was stricter twice, both on
`faithful` for the same story (it said "landowners" and "communities near" the wetlands weren't
in the source). 11 of 12 pair verdicts match: P3 rep1 went from alike to different, on a
detail-only difference in why_it_matters. Treated alike: 9/12 via the API, 8/12 via the
subscription.
