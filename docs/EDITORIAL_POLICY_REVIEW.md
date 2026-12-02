# Editorial policy review (to do)

The policy Claude applies to each article lives in
[`backend/src/nonews/editorial_policy.md`](../backend/src/nonews/editorial_policy.md).
It is a **draft (v0.2: sports added)**, written to get the pipeline running. It needs a dedicated
review before launch. These are the open questions for that review.

## Neutrality ("apolitical")
- What does "apolitical" mean in practice: neutral wording only, or also balanced
  story selection? Neutral wording can still produce a slanted feed if one side's
  decisions are covered more often.
- How do we measure balance? Options: an audit set of known stories rated by
  readers from different viewpoints, or tracking coverage of each branch and party
  over time.
- When should party affiliation appear? The current rule says "only if essential,
  and then for all sides equally". Is that enough?
- Is the source list itself balanced? Public broadcasters are perceived as
  left-leaning by part of the audience. Should we lean harder on primary sources
  (Federal Register, court opinions, Congress.gov, parliament records)?

## Scope of each section
- Decisions: which jurisdictions (US only, or international)? Should state and
  local decisions be included? How significant must a rule be?
- Good news: where is the line between substantive good news and fluff or PR?
- Deep dives: should academic outlets that publish opinion (e.g. The Conversation)
  be filtered per article?
- Are markets and weather always out?

## Sports (added in v0.2)
- Which sports and competitions count as "significant"? Global only, or also
  college and local teams?
- Do completed trades and signings belong, or only results and achievements?
- Obituaries of major sports figures: include them, and how?
- ESPN carries a lot of punditry. Watch its reject rate and drop it if the filter
  isn't enough.

## Misinformation
- The allowlist is the main defence. Who maintains it, and what are the criteria
  for adding or removing a source?
- Do we show corrections when a source updates or retracts a story?
- Should every Decisions story link to the primary document when one exists?

## Process
- Version the policy, and record which version classified each article.
- Build an eval set (about 100 labelled headlines, including hard cases) so policy
  changes can be measured before shipping.
- Add a "report a problem with this story" button in the app.
