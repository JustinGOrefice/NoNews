# Personalization (to design)

Goal: make each reader's feed feel relevant and interesting, without undermining what
NoNews promises: no spin, no outrage, no filter bubble. Starting notes for a design session.

## Guardrail: personalize interests, not viewpoints
- Personalize by **topic** (climate, space, health), **sport and team**, **region**
  (country, state, city), and **format** (quick updates or long reads).
- Never personalize by political viewpoint or rank stories by how much they confirm what
  the reader already believes. Every reader sees the same neutral write-up of a decision.
- Some Decisions stay visible to everyone (major national laws and rulings), whatever the
  reader's settings, so personalization can't hide what matters.

## Ideas to evaluate
- **Onboarding picker**: choose topics, sports and teams, and a location. Store it on the
  device, with no account needed.
- **Follow a topic or team** from any story's tags.
- **Local Decisions**: state legislatures and city councils, through primary sources.
- **Ranking** within a section: blend recency, the classifier's `substance` score, and the
  reader's topic matches. Keep the formula simple and explainable ("Why am I seeing this?").
- **Variety**: guarantee some stories from outside the reader's interests (the "interesting"
  part of the brief).
- **Daily digest**: a short, finite list ("you're caught up") instead of an endless scroll.
- **Feedback**: "more like this" and "less like this", applied to topics, never to viewpoints.

## Open questions
- On-device only (private, simple) or accounts (sync across devices)?
- How much does the backend need to change? Topic tags exist already. Region and team
  tags would need adding to the classifier's output.
- How do we measure "interesting" without optimizing for engagement and outrage?
