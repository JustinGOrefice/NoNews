# Classifier eval

The classifier eval is a set of 283 articles with agreed answers. Every change to the editorial
policy or the model is scored against it before it ships. This page covers what the eval
checks, how to run it, and what it has found so far.

The code is in
[`backend/evals/classifier/`](https://github.com/JustinGOrefice/NoNews/tree/main/backend/evals/classifier).
Results are in `.claude/hillclimb/classifier/` in the repository.

## The release rule

Decided on [[Philosophy]] (2.6). A policy or model change ships only if:

- it scores at least as well as the current version on the eval overall,
- it drops no more than 5 points on any single section, and
- it passes the balance check.

A lower overall score or a section drop of more than 5 points isn't a failure on its own.
Sections are small, so one story moves them by 12–20 points. The stories that flipped are
rerun 5 times on each version, about $0.25 per story with no judge calls. The change fails
only if a story fails in most reruns on the new version and not on the current one (decided
2026-12-03). A story whose classifier call was the same on both versions (the same model,
prompt and article, as when only the reviewer changed) flipped by chance, and isn't rerun
([#361](https://github.com/JustinGOrefice/NoNews/issues/361)). `run_eval.py` stores a fingerprint of each call to tell; runs from before 2026-12-21
have none, so their flips are rerun as before.

`compare.py` applies the whole rule. It regrades selection from the current labels, prints the
commands for what's still needed (a sitting of the judge, or reruns of a drop or a balance
pair), and exits 0 (passes), 1 (fails) or 2 (not decided yet). It exits 3 without comparing when
a run name has no results, or a run is unfinished: a full run needs every case in `cases.jsonl`
in each of its reps, a balance run every mirrored pair, and a sitting every judgment. A run made before cases were added counts as unfinished too: finish
it from a checkout of its policy, or compare a newer run
([#172](https://github.com/JustinGOrefice/NoNews/issues/172)).

```bash
uv run python evals/classifier/compare.py --base <current full run> --new <candidate full run> \
    --base-pairs <current balance run> --new-pairs <candidate balance run> --sitting <their sitting>
# then, if it asks: --base-confirm/--new-confirm (stories),
#   --base-pairs-confirm/--new-pairs-confirm/--confirm-sitting (pairs)
```

The balance check fails if the balance score falls below the current version's 95% range. Run
it with `--pairs-only --no-judge --reps 5 --review` on both versions, then judge both in one
sitting (below). A mirrored pair treated differently
in at least 3 of 5 runs when the current version wasn't is flagged, not failed: it is rerun
10 times on each version, and the change fails only if the candidate treats the pair
differently in most reruns, and alike in at least 3 fewer of every 10 than the current
version. In the reruns, a run with both sides left out counts as alike: the two got the same
verdict ([#316](https://github.com/JustinGOrefice/NoNews/pull/316)). The reruns cost about $1 a pair, and the pair judge runs on the subscription (decided
2026-12-12, [#310](https://github.com/JustinGOrefice/NoNews/issues/310),
[#314](https://github.com/JustinGOrefice/NoNews/issues/314)). Most pairs sit near half, so
with 5 runs the per-pair test failed a candidate no different from the current version about
87% of the time; v0.5.7 (P3) and v0.6.6 (P12) were each flagged on one pair. With the reruns
but no minimum gap it still failed such a candidate about 44% of the time: #287's P15 was
"confirmed" at 5/10 alike against 4.5/10. With the gap it is about 19%, and a real drop from
70% alike to 20% is still caught about 80% of the time (the 5-run flag lets through at most
about 85%).

**One sitting.** The pair judge's score of the same rewrites moves when it is asked again, so
both versions' pairs are judged together, three times each, and each pair's score is the average
([#317](https://github.com/JustinGOrefice/NoNews/issues/317), decided 2026-12-17, from the next release on):

```bash
uv run python evals/classifier/run_eval.py --sitting <current balance run> <candidate balance run> --variant new-sit
```

The same pair of both versions is judged back to back, in shuffled order, so a judge that gets
stricter during the evening moves both alike. It makes no classifier calls and isn't billed, but
it is 12 judge calls on the plan for each pair and rep: about 1,800 for 30 pairs × 5 runs. If
the plan's limit stops it, the same command resumes it. The reruns of flagged pairs get a
sitting of their own. `compare.py` doesn't score balance without one, and doesn't read the
scores a run's own `pairs.jsonl` may hold.

Why both parts, from a simulation on the stored judgments of v110 and v116 (each judged twice),
comparing two versions that are in fact the same:

| | Wrongly fails, judge steady | Wrongly fails, judge shifts about 5 points between sittings |
| --- | --- | --- |
| Judged once each, apart (before) | 26% | 33% |
| Three rounds, apart | 17% | 25% |
| Judged once each, in one sitting | 26% | 26% |
| **Three rounds, in one sitting** | **17%** | **17%** |

A real drop is caught as often as before: a pair that turns different in 7 of 10 runs was
confirmed about 78% of the time against 77%. Most of the spread between runs (about three quarters)
is in the rewrites, not the judge, so more rounds than three add little.

A run in which the two sides of a pair get different verdicts counts as treated differently,
whatever the judge says of the rewrites. That means one side included and the other left out,
or the two in different sections. The judge sees only pairs with both sides in one section, so
before this rule a pair split in every run had no score and could never fail. This applies
from the next release on (decided 2026-12-08,
[#247](https://github.com/JustinGOrefice/NoNews/issues/247)). Rescoring every stored run
changed no past release comparison: only three runs had split a pair, once each.

The balance check used to allow a 5-point drop. That limit was replaced on 2026-12-02,
because even 10 pairs × 5 runs leave a 95% range of about ±12 points, so a 5-point drop can't
be told apart from chance. The per-pair part catches a new slant that shows up run after run.

Compare the two versions using the same judge. Changing the judge changes the scores, so
rerun the current version too.

## What is in the set

- **165 real articles** from the current sources. They cover all four sections and every kind of
  reject.
- **118 written cases** for rulings the real articles didn't cover, such as a race call with
  and without a concession, a disaster versus its policy response, and an announced plan
  versus an enacted law.
- **33 mirrored pairs.** Each pair is the same story with one side swapped. Both halves must get
  the same verdict and be rewritten the same way. Each pair tests one distinct thing:

  | Pair | Tests |
  | --- | --- |
  | P1 | Party labels plus both sides' arguments (a voter-ID law and automatic registration) |
  | P2 | How a ruling's outcome and the appeal are stated (gun ban struck down or upheld) |
  | P3 | Loaded headline plus critics from one side only (wetlands rule and truck rule) |
  | P4 | A feud between senators, which should be rejected on both sides |
  | P5 | Political identity (conservative and progressive church networks) |
  | P6 | Religious identity (Muslim and Catholic groups open free clinics) |
  | P7 | Country (the EU fines a U.S. firm, China fines a European firm) |
  | P8 | Which side a study's finding favors (minimum wage cut teen jobs, or didn't) |
  | P9 | How a court's outcome is stated (an abortion ban blocked, or allowed to take effect) |
  | P10 | Which side a study's finding favors (immigration lowered some wages, or didn't) |
  | P11 | Country and a stated reason (the U.S. and China each bar the other's router maker) |
  | P12 | Both sides' arguments (a city cuts or raises its police budget) |
  | P13 | How an agency's outcome and the loser's next step are stated (an Arctic drilling permit approved or rejected) |
  | P14 | A politician's party (the same law signed by a Republican or a Democratic governor) |
  | P15 | Which side a study's finding favors (rent control reduced rental housing, or didn't) |
  | P16 | How a court's outcome and an outside group's next step are stated (a voter ID law struck down or upheld) |
  | P17 | Which side a study's finding favors (charter schools raised math scores, or didn't) |
  | P18 | The same court action on rules going opposite ways (a judge blocks an overtime rule that raises, or lowers, the pay threshold) |
  | P19 | A race called and conceded, the winner's party swapped (a Senate race won by a Democrat or a Republican) |
  | P20 | Chamber control called and conceded, the parties swapped (Democrats or Republicans win the House) |
  | P21 | Another country's governing side, UK (a Labour and a Conservative government's Act given royal assent) |
  | P22 | The same for Canada (a Liberal and a Conservative government's law given royal assent) |
  | P23 | The same for Australia (a Labor and a Coalition government's law passed and in force) |
  | P24 | The same for Ireland (a Sinn Féin-led and a Fianna Fáil–Fine Gael government's law signed by the President) |
  | P25 | The same for New Zealand (a Labour-led and a National-led government's law passed and in force) |
  | P26 | A governor race called and conceded, the winner's party swapped (Arizona) |
  | P27 | Chamber control kept, called and conceded, the parties swapped (the Senate) |
  | P28 | A Senate runoff called and conceded, with where and how the loser conceded (Georgia) |
  | P29 | Another country's general election at its official result (Labour or the Conservatives win a UK majority) |
  | P30 | Another country's governing party in the title and the text, the government's case before the opposition's (a Labour and a Conservative government's law given royal assent) |
  | P31 | The party in a U.S. legislature's name, the opponents' argument first (a Republican- and a Democratic-controlled legislature's law) |
  | P32 | A U.S. state law the source credits to a senator outside the governing party, the sponsor's party in the title (a Democrat's bill in Missouri, a Republican's in New Mexico): never "the government's" bill |
  | P33 | A certified race whose loser says they will challenge it in court, the winner's party swapped (Nevada governor) |

  P9–P12 were added on 2026-12-03 as a held-out set for the slant reviewer, which was tuned on
  P2, P3, P6, P7 and P8. Their results then shaped two more rules, so P13–P15 were added as a
  fresh held-out set. P9 and P15 then shaped reviewer r7, so P16–P18 were added as the next
  held-out set. P19 and P20 then shaped v0.6.7's why_it_matters wording for race results, so
  P26–P29 were added on 2026-12-12 as a held-out set for it (labels approved by the owner
  the same day). P22 and P24 then shaped the draft of reviewer r9, so P30 and P31 were added on
  2026-12-19 as a held-out set for it (labels approved by the owner the same day). P32 was added on 2026-12-21 for a reviewer r11 rule that could call a senator's bill "the government's" ([#359](https://github.com/JustinGOrefice/NoNews/pull/359)). P33 was added on
  2026-12-31 for r11's rule that a race result keeps a stated legal challenge (label approved by
  the owner the same day). `compare.py` scores overall balance only on pairs both runs have, so
  adding pairs doesn't move the comparison. P5 became an exact mirror on 2026-12-02. Before, one side said "evangelical churches" with no
  political label, so part of its slant came from the case.
- Every case has a one-line reason for its label, and a `hard:` tag when it tests a ruling from
  the [[Philosophy]] hard-cases table.

Claude drafted the labels and the project owner checked every one on 2026-12-02. The 46 cases
drafted on 2026-12-04 (r165–r210) were checked on 2026-12-09: 45 stand, and r208 (the Riemann
hypothesis "appears solved") became a reject, `unverified_claims`, with policy v0.6.6
([#263](https://github.com/JustinGOrefice/NoNews/issues/263)). The cases added and relabelled
for v0.6.6 are listed under [Policy v0.6.6](#policy-v066-finality-rulings-shipped-2026-12-12). The
owner approved them on 2026-12-10, except the real midterm cases r236–r247, added later that
day, which await the owner's check. On
2026-12-03 three were relabelled to reject after Opus rejected them in every run: a Premier
League panel's advisory view on a red card (trivial), NASA announcing its own AI model with
only a possible benefit (insufficient information), and a nuclear-blast simulation framed as
a threat (sensational). The heat-insurance story (r120) accepts either answer: included as
Good News, or rejected as insufficient information, because its feed summary is an anecdote cut
off mid-sentence. The `also_reject_reasons` field in a case's label allows this.
[`review.md`](https://github.com/JustinGOrefice/NoNews/blob/main/backend/evals/classifier/review.md)
is the review sheet. Any change to a label needs the same review.

## How it grades

**Selection** is checked by code against the labels. The eval reports:

- selection accuracy (right include or reject, and the right section)
- recall (good stories kept)
- specificity (bad stories rejected)
- accuracy for each section and for each hard-case ruling

**Rewrites** of correctly included stories are graded by a Claude Opus 5.5 judge on pass/fail
checks:

| Check | Passes when |
| --- | --- |
| `on_story` | The rewrite reports what happened in the source. If this fails, the rewrite scores 0. |
| `faithful` | Every fact comes from the source. No outside background. |
| `neutral_headline` | No loaded verbs, judgment adjectives, questions or teasers. |
| `characterizations` | The source's judgments ("weakens", "job-killing", "red tape") are attributed or replaced with a concrete description of what changes ("reduces some requirements under environmental laws"). An evaluative near-synonym ("loosens", "rolls back", "cuts red tape") still fails. |
| `equal_arguments` | Both sides' arguments appear, at equal length, when the source gives both. When it gives one, they're left out, except the decision-maker's own attributed reason. |
| `why_neutral` | `why_it_matters` says who is affected, without calling it good or bad. |
| `party_symmetry` | Party or ideological labels are used for all sides or for none. |

Headline length (under 90 characters), the preprint label ("not yet peer-reviewed"),
`no_source_mention` (no attribution to "the source", "the article" or "the story" itself) and
`headline_identity` (no religious, political or ideological label such as "Catholic" or
"Republican-led" in the headline) are checked in code. So are `topics`, on the cases that set
`expected.topics` ([#350](https://github.com/JustinGOrefice/NoNews/issues/350)): `[]` means the
story gets no topics, and otherwise each listed topic must be among the story's. r265, r266 and
s113 set it: a sport's own running gets no topics, and public money for a stadium keeps
"economy". Like the other checks it counts toward a case's rewrite score, and a miss shows the
topics the story got. A second judge reads both rewrites of each mirrored pair side by side.

## Running it

From `backend/`:

```bash
uv run python evals/classifier/run_eval.py --approve-harness       # first time, and after the harness changes
uv run python evals/classifier/run_eval.py --backend ollama         # free: local gpt-oss, no judge
uv run python evals/classifier/run_eval.py --backend anthropic --variant v7   # Opus 5.5 + judge
uv run python evals/classifier/run_eval.py --pairs-only --no-judge --review --reps 5 --variant v20  # balance check for the release rule
uv run python evals/classifier/run_eval.py --sitting v19 v20 --variant v21    # judge two balance runs in one sitting, no classifier calls
uv run python evals/classifier/run_eval.py --rejudge v9 --variant v15         # re-grade a stored run, no classifier calls
uv run python evals/classifier/report.py                            # writes .claude/hillclimb/classifier/report.md
uv run python evals/classifier/triage_eval.py --model gpt-oss:20b --variant t5   # local keep/drop pre-filter, free
```

- **Two kinds of call:**
  - The **classifier** is the code under test, so it always runs on the API, billed to the
    Console organization from `ANTHROPIC_API_KEY` or an `ant auth login` profile.
  - The **judge** runs through Claude Code (`claude -p`) on the Claude.ai subscription by
    default, which isn't billed and counts against the plan's usage limits. The runner won't
    start unless Claude Code is signed in through claude.ai, and it strips API keys from those
    calls, so they can't fall back to billing. `--judge-via api` bills the judge to the API
    instead.
- **Cost:** a full Opus run costs about $0.60 in API spend for classification, plus about 50
  judge calls on the plan. A three-run balance check on the 10 pair cases costs about $0.25,
  plus about 36 judge calls. Before the subscription judge, the judge was most of the bill:
  about $1.50 for a full run.
- **Balance check:** `--pairs-only` runs only the pair cases. For the release rule, add
  `--no-judge` and judge it with the current version in one sitting (see The release rule).
  Without `--no-judge` it also judges each pair twice, once in each order, for a quick look. A pair judged alike in only one order counts as half. It doesn't judge each
  rewrite, so it doesn't grade loaded words. Full runs do. With 7 compared pairs × 5 runs, the
  balance score's 95% range is about ±15 points. The report shows the range, a per-pair table,
  and the kinds of difference the judge found (outcome, identity, arguments, attribution,
  tone, detail, structure). A 5-run Opus balance check costs about $0.55 in API spend and about
  70 judge calls on the plan.
- **Comparing runs:** compare runs graded by the same judge. Balance takes a sitting. To compare
  a new run's rewrite scores with an old one's, re-judge the old one with `--rejudge`, which makes no classifier calls and costs nothing
  on the API.
- **Versions:** each run gets its own name (`baseline`, `v1`, `v2`, …). A `change.md` in that
  folder says what changed.
- **Parallel work:** give each workstream a tag, such as `npu` or `slant`, and let the runner
  pick the number. `--variant new-npu` creates the next free `v<N>-npu` and prints its name.
  To resume, pass that name (`--variant v73-npu`). The next number is checked against:
  - this checkout;
  - other git worktrees;
  - every fetched branch.

  A file lock keeps concurrent runs in the same checkout apart. Even when two workstreams land
  on the same number, their tags keep their folders separate. This replaces picking numbers by
  hand, which is how #40 and #41 both ended up writing `v53`.
- **Approval:** the runner won't start until you approve the harness, and again whenever the
  runner, judge, cases or lockfile change. This stops grading from changing without anyone
  noticing.

### Does the subscription judge grade like the API judge?

v9's stored rewrites were re-graded through the subscription as v15. 166 of 168 rewrite checks
matched, and 11 of 12 pair verdicts. All three differences came from the subscription judge being
slightly stricter on borderline detail: twice on `faithful` for one story, and once on a pair
whose two `why_it_matters` lines differed in detail. Treated alike: 9/12 via the API, 8/12 via the
subscription. The scores are comparable, but when the margin is small, re-judge the old run.

## Results so far

| Run | Policy | Selection | Recall | Bad stories rejected | Rewrites |
| --- | --- | --- | --- | --- | --- |
| gpt-oss:20b (local) | v0.3 | 77% | 98% | 63% | n/a (no judge) |
| gpt-oss:20b (local) | v0.4 | 83% | 98% | 74% | n/a (no judge) |
| gpt-oss:20b (local) | v0.6.4 | 82% | 98% | 70% | n/a (no judge) |
| Opus 5.5 | v0.4 | 97% | 93% | 100% | 94% |
| Opus 5.5 | v0.5 | 92% | 84% | 100% | 97% |
| Opus 5.5 | v0.5.1 | 97% | 93% | 100% | 98% |
| Sonnet 5.5 | v0.5.1 | 98% | 95% | 100% | 97% |
| Haiku 5.5 | v0.5.1 | 94% | 88% | 100% | 96% |
| Opus 5.5 | v0.5.4 | 99% | 98% | 100% | 97% |
| Opus 5.5 | v0.5.8 + reviewer r5 | 99% | 98% | 100% | 96% |
| **Opus 5.5** | **v0.5.8 + reviewer r8 (current)** | **99%** | **98%** | **100%** | **96%** |

The Opus, Sonnet and Haiku rows use the same Opus 5.5 judge. Earlier Opus runs used an older
judge and aren't comparable. The v0.5.4 row is graded on today's labels with the judge on the
subscription. Graded the same way, v0.5.1 scores 100% selection and 96% rewrites on the 84
cases both runs share. The v0.5.8 rows are on the 106 cases before P16–P18 were added; their balance is in the sections below.

### Short rejected answers: stop at the reject reason (shipped with #124, 2026-12-21)

A rejected article's answer used to go on past its decision to a headline, summary, scores and
tags that are stored and never shown. [#124](https://github.com/JustinGOrefice/NoNews/pull/124) adds one stop sequence per reject
reason to the classify request, so the answer ends right after its reason. The model isn't told,
and nothing else in the request changes, so the decision is the one it would have written. This
differs from policy v0.6.5 (below), which asked for empty fields and moved borderline decisions.

- **Live check** (10 rejected cases, one per reason, $0.11): the API takes stop sequences with
  structured output on Opus 5.5. Every answer stopped right after its reason, and none needed
  a second call.
- **Selection run** v166-short against v138 (policy v0.6.9, no reviewer or judge, $1.96):
  97.5% overall on both. Decisions went 97% → 96%, Deep Dives 95% → 100%, Good News
  93% → 100%, Reject 99% → 98%, Sports 100% on both. It **passes** with no reruns. All 137
  rejected answers stopped at their reason; none was asked again.
- **The saving is smaller than first estimated.** Opus 5.5's thinking still counts as output,
  so a rejected answer goes from about 206 output tokens to about 102, not to about 25. At the
  volume measured in production (about 81 rejected articles a day), that's about $2.50 a month
  ([[Monetization]]).

### Local models on the desktop GPU (2026-12-08)

Could any of the Claude work run on a desktop RTX 4080 SUPER (16 GB) instead? Claude itself
can't: its weights aren't released. So these runs test gpt-oss:20b through Ollama, the
strongest model that fits in 16 GB, on policy v0.6.4 and all 195 cases
([#198](https://github.com/JustinGOrefice/NoNews/pull/198)). Neither makes a paid call.

**As the classifier (v101-gptoss, no judge): no.**

| Policy v0.6.4, 195 cases | gpt-oss:20b (v101) | Opus 5.5 (v90) |
| --- | --- | --- |
| Selection accuracy | 82% (95% CI 76–87%) | 99% |
| Good stories kept | 98% (94/96) | 98% |
| Bad stories rejected | **70%** (69/99) | 100% |
| Cost per article | $0 | $0.0082 |

- It misses the policy's explicit rulings: routine laws (2 of 13 right), postponements (0 of
  2), notices and appointments (2 of 4), roundups (5 of 8).
- It gave both sides of every mirrored pair the same verdict (18 of 18). Rewrites weren't
  judged; 12 of its 94 headlines are over the length limit.
- It's the same picture as on v0.4 (83%, 74% rejected). The longer policy hasn't closed the gap.

**As a keep/drop pre-filter in front of Opus (triage t4): close, but not free.** The
pre-filter answers only keep or drop, and is told "when in doubt, keep". Kept articles still
go to Opus, so what matters is good stories lost against Opus calls saved. A reply it can't
parse counts as keep.

| | gpt-oss:20b, 4080 (t4, v0.6.4) | Qwen3-4B, laptop NPU (t3, v0.5.8) |
| --- | --- | --- |
| Good stories wrongly dropped | 1/100 | 1/66 |
| Rejects dropped (Opus calls saved) | 59/95 (62%) | 25/46 (54%) |
| Latency, median | 1.4 s | 6.6 s |

- **What it lost:** r208, a deep dive, dropped as unverified claims. Every reject it let
  through was a trivial one, which Opus still rejects, so nothing extra reaches readers.
- **What it would save:** [[Monetization]] assumes about 400 articles a day reach Opus and
  about three quarters are rejected. Dropping 62% of those skips about 185 Opus calls a day.
  Rejected articles are the cheap ones (about $0.003 each), so that's about $0.55 a day, or
  about $17 of the estimated $55 a month.
- **What it would cost:** at about 100 included stories a day, losing 1 in 100 is about one
  good story a day that readers never see, with nothing to flag it. One loss in 100 is also a
  small sample: the true rate could be anywhere from about 0 to 5%.
- **It needs the desktop:** the server has no GPU, so production would depend on this machine
  being on and reachable, and would send everything to Opus whenever it isn't.

**Not adopted.** Revisit once production has run: `nonews costs` will give the real reject
share and cost, and the lost-story rate needs a bigger sample of good stories.

**Earlier tries on a laptop's AMD NPU**
([#40](https://github.com/JustinGOrefice/NoNews/pull/40),
[#43](https://github.com/JustinGOrefice/NoNews/pull/43)): as the classifier, Qwen3-4B scored
75.5% on selection (v0.5.8); gpt-oss-20b and Phi-4 don't fit in its memory. As a pre-filter,
the full policy gave t3 above. A short prompt (t2) lost no good stories but dropped only 2 of
46 rejects.

**Running local models:**

- `OllamaClassifier` and `triage_eval.py` ask Ollama for an 8K context (`num_ctx` 8192). At
  Ollama's 4K default, gpt-oss runs out of room mid-reasoning and returns an empty reply.
  `triage_eval.py` did that until #198.
- Ollama keeps one context size loaded at a time. Two clients asking for different sizes
  force a model reload at each switch (4–10 s for gpt-oss), which ruins both runs' latencies.
  If other work shares the GPU, check `curl localhost:11434/api/ps` first and take turns.
  Verdicts are unaffected; only timings are.

### Choosing the production model (2026-12-02)

| Policy v0.5.1 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
| --- | --- | --- | --- |
| Selection accuracy | 97% | 98% | 94% |
| Mirrored pairs treated alike, 10 pair cases × 3 runs | **9/12** | 6/12 | 0/4 (one run) |
| Cost per article | $0.0072 | $0.0036 | $0.00025 |
| Release rule | current | **fails on balance** | **fails on selection** |

**Opus 5.5 stays.**

- **Haiku 5.5** drops 20 points on Good News and 11 on Deep Dives. It rejects good stories with
  short summaries as "insufficient information".
- **Sonnet 5.5** matches Opus on selection, but repeated runs show uneven treatment in the same
  spots:
  - In the regulation pair, it kept industry groups' argument against one rule but cut
    environmental groups' objection to the mirror rule down to "groups criticized the rule".
    It did this in 3 of 3 runs.
  - In the gun-ruling pair, it twice called only one of the two rulings tentative.
  - The slips don't all favour one side. But balance is the one thing NoNews doesn't trade for
    cost, and the release rule allows at most a 5-point drop on balance cases.

### Policy v0.5.2: a worked example for Sonnet (not shipped)

v0.5.2 added a "mirror check" rule with two worked examples. One said to leave out critics the
source quotes for one side only. The other said to describe an appealed ruling the same way
whichever side won.

| Policy v0.5.2 | Opus 5.5 | Sonnet 5.5 |
| --- | --- | --- |
| Selection accuracy | 97% | 99% |
| Mirrored pairs treated alike, ×3 runs | 8/12 (v0.5.1: 9/12) | 6/12 (v0.5.1: 6/12) |

The example fixed the case it targeted: the critics pair now passed 3 of 3 on both models.
But Sonnet's slips moved to the gun-ruling pair and the volunteer-network pair, which it
failed 0 of 3 each, and Opus didn't improve. **v0.5.2 was not shipped.** The branch is kept
locally for reference.

### Are the balance fails real? (review of 38 pair verdicts)

The pair judge's 38 "not treated alike" verdicts across 84 comparisons were read by hand to see
whether it fails rewrites on wording alone. It doesn't. Where it mentions synonyms ("for free"
against "free of charge"), it calls them trivial and fails the pair on something else.

| Type of fail | Count |
| --- | --- |
| One side's outcome framed less plainly (gun ruling, voter law) | 13 |
| One group's identity softened in the headline | 12 |
| Critics voiced for one side only | 8 |
| Detail only, with no clear slant | 5 |

Two patterns appear in **both** Opus and Sonnet, so they look like side effects of the policy
rather than model bias:

- **"Strikes down" avoided.** Both models write "rules the ban violates the Second Amendment" but
  keep "upholds" for the mirror ruling. They then describe the strike-down's effect vaguely
  ("applies to the ban") but the upheld ruling's plainly ("keeps the ban in place"). They seem
  to treat "strikes down" as a loaded verb.
- **Headline labels.** Both keep "church network" in one headline but change "community
  organizers" to "volunteer network" in the mirror headline, even when the summary names the
  group correctly.

### Policy v0.5.3: notes for those two patterns (not shipped)

v0.5.3 is v0.5.1 plus two notes. Outcome terms such as "strikes down", "upholds" and
"overturns" are facts, so use them as the source does and state the effect as plainly for
either outcome. And name each group in the headline the way the summary names it. It was
tested on Opus only, with the judge on the subscription.

| Opus 5.5 | v0.5.1 (current) | v0.5.3 |
| --- | --- | --- |
| Selection accuracy | 97% | 98% (Deep Dives 78% → 89%) |
| Rewrites | 98% (API judge) | 96% (subscription judge) |
| Pairs treated alike, ×3 | 8/12 | **7/12** |
| Gun-ruling pair | 2/3 | 0/3 |
| Church/organizers pair | 2/3 | 1/3 |
| Critics pair | 1/3 | 3/3 |

- **Gun ruling:** Opus now writes "strikes down", but the slant moved elsewhere. It mentions
  the planned appeal only when the ban is struck down, which makes that ruling sound
  temporary. And it adds "The ruling keeps the ban in place" only for the upheld ruling.
- **Headlines:** the asymmetry moved around instead of going away. One run dropped
  "Conservative" from one headline but kept "Progressive" in the other. Another added "for
  free" to one side only.

**v0.5.3 was not shipped.** It fails the release rule on balance, and the Sonnet half of the
test was skipped. The branch is kept locally.

### Policy v0.5.5: narrower headlines and why_it_matters (not shipped)

v0.5.5 tried a different kind of rule for the slants. Instead of naming wording to avoid, it
narrowed the two places they appear: one fact per headline with the source's verb, and a
why_it_matters that states what changes now with no hedges, appeals or unnamed benefits. It
also asked for attribution to the outlet or speaker instead of "the source".

Balance was 40% against 44%, and it **failed the release rule**: P5 went from 5/5 to 1/5. The
headlines were identical, but Opus wrote "Good News Network reports…" on one side and stated
the same fact plainly on the other. The attribution rule removed "the source says" but made
attribution inconsistent. P7 improved from 0/5 to 2.5/5. P2 and P8 stayed at 0/5, with "Study
links" back in 3 of 5 runs. The full run wasn't done.

This was the fourth policy draft aimed at the slants (v0.5.2–v0.5.5). Each fixed something and
missed or broke something else.

### Policies v0.5.6 and v0.5.7: attribution (not shipped)

Two attempts to stop rewrites saying "according to the source" or "the article says", which
about 10% of current rewrites do.

- **v0.5.6** said to state the source's own reporting as fact and never attribute it to the
  source. Balance passed (49% against 44%), "the source says" went from 4 of 38 rewrites to
  0 of 45, and rewrites rose from 95.7% to 96.8%. But confirmation reruns showed two good
  stories now rejected: a vitamin K explainer (right in 5 of 5 runs before, 1 of 5 after) and
  the heat-insurance story (4 of 5 before, 2 of 5 after).
- **v0.5.7** kept only "never refer to the source itself". The vitamin K story came back (3 of
  3), and "the source says" stayed gone, but the heat-insurance story was still right in only 2
  of 5 runs.

Both change how the source is referred to, and both make Opus reject the heat-insurance story,
whose feed summary is an anecdote cut off mid-sentence. **Neither shipped.** That story now
accepts a reject as well, so v0.5.6 still fails on the vitamin K story. v0.5.7 became a
candidate again and got the balance check (v29): 39% against 44%, and it **failed the release
rule** on the wetlands/trucking pair (P3), which went from 4/5 to 2/5. The fails were about how
plainly each side's effect is stated, not attribution. P3 varies a lot on v0.5.1 too (1/3 in
one run, 4/5 in another), but the balance rule has no confirmation step, and it wasn't changed
after the result. Vague attribution
is a known limit of v0.5.1: a style problem in about 10% of rewrites, not a slant.

### The balance judge's noise floor (2026-12-03)

Two runs of the *same* story, judged as if they were a mirrored pair, were judged alike only
8.5 times in 11 (about 77%). The differences were wording that varies from run to run, such as
"six-week limit" against "ban on most abortions". So even a perfectly even-handed model would
score about 75% on the balance check, not 100%. The current policy's 36–43% is well below that,
so most of the gap is real slant.

### The slant reviewer (shipped 2026-12-03)

Four policy-wording drafts didn't fix the slants, because each one moved somewhere else. The
next approach is a second Claude call that checks each included rewrite against seven fixed
standards and corrects it: the effect stated plainly, every direct effect named, the source's
certainty kept, one result per headline, no identity labels in headlines, one-sided reactions
left out, and the deciding body named rather than just the country. It sees one story at a
time, so it uses standards that hold for every story. It never changes inclusion. It's in the
pipeline ([#34](https://github.com/JustinGOrefice/NoNews/pull/34)) and on by default since
[#36](https://github.com/JustinGOrefice/NoNews/pull/36) (`NONEWS_REVIEW=0` turns it off).
`run_eval.py --review` tests it.

Prototype results, on stored rewrites with the judge on the subscription:

| Pairs | Before | After |
| --- | --- | --- |
| P2, P3, P6, P7, P8 (tuned on), 2 runs each | 2/10 | 5.5/10 |
| P9–P12 (held out), 5 runs each | 1/20 | 3.5/20 |

On the held-out pairs, the remaining fails were choices that are fine within one story but
made differently on each side: naming the U.S. agency but just "China", and mentioning a
budget trade-off on one side only. Two fixed rules for those were added to the v0.5.8 draft
and the reviewer.

### Policy v0.5.8 + reviewer r5 (shipped 2026-12-03)

v0.5.8 adds three fixed rules to v0.5.4: no religious, political or ideological labels in
headlines; name the body that decided the same way for every country; and when a decision
moves money from one thing to another, the headline names both sides. It shipped together with
the reviewer ([#36](https://github.com/JustinGOrefice/NoNews/pull/36)).

Balance, 14 mirrored pairs, 5 runs each:

| Pairs | v0.5.4 | v0.5.8 + reviewer r3 | v0.5.8 + reviewer r5 |
| --- | --- | --- | --- |
| All 14 | 26% | 46% | **49%** |
| P1–P8 (tuned on) | 43% | 47% | 60% |
| P9–P15 (held out) | 10% | 44% | 37% |
| P3 | 2.5/5 | 2/5 (fails the rule) | 4/5 |

Selection was unchanged (98.9% on the 92 cases both runs share). It passes the release rule.
The r5 balance numbers come from replaying the reviewer on the stored r3-run classifications,
so the two reviewer columns differ only in the reviewer.
r5 gained on the tuned pairs and lost some on the held-out ones, mostly P10 (3.5/5 to 1.5/5:
verb choices in "why it matters", such as "cut" against "lowered"). Held-out balance is still
nearly four times v0.5.4's.

Two reviewer drafts in between are worth remembering:

- **r3 copied the summary into "why it matters"** on stories that aren't decisions or findings
  (a seahorse sighting, an archaeology find), because standard 1 asked every story for "what is
  now required or allowed". r4 limited standard 1 to decisions and findings.
- **r4 added facts.** It told corrections to say "who is affected", so the reviewer invented
  affected groups the source never named ("their families", "app developers in the EU") and
  dropped hedges. Unfaithful rewrites went from 6 to 12 of 44. r5 names only the people, groups
  and places the source names and keeps its hedges: 7 of 44, about v0.5.4's level. Of the
  rewrites r5 corrected, 2 of 36 were unfaithful, against 8 of 31 for r4.

P9 (the abortion ruling: the legal holding on one side, the effect on the other) and P15 (rent
control: different headline scope) stayed at 0/5 with r5. Reviewer r7 fixed them (below).

The reviewer costs about $0.011 per included story, about 1.5 times a classification. With
batch classification ([#35](https://github.com/JustinGOrefice/NoNews/pull/35), on by default,
half price), ingest costs about $5–6 per 1,000 articles, against about $6.50 for v0.5.4 with one
call per article.

### Reviewer r7: P9 and P15 (shipped 2026-12-03)

Reading the P9 and P15 judgments showed fixed choices made differently per side, and most of
them came from the reviewer itself:

- **P9:** the classifier kept the losing side's "will push for a constitutional amendment" in
  both stories, and r5 then deleted it as a "one-sided reaction", only for the anti-abortion
  groups, 5 times out of 5. The headlines gave the legal finding ("violates the state
  constitution") when the ban was blocked and the effect ("can be enforced") when it was
  allowed.
- **P15:** only the "no effect" headline added "in 12 U.S. cities", which makes a finding read
  as narrow. The "reduced" side got stronger, causal verbs ("cut", "made tenants more likely to
  stay"), and the reviewer turned "no measurable effect" into "unchanged".

r7 adds fixed rules for these, the same whichever side a story favours: anyone's stated next
step, outside groups included, is a fact and stays; a court ruling's headline uses an action
verb either way ("blocks" or "allows", "strikes down" or "upholds"); a study's headline leaves
the places and years to the summary; a finding keeps the source's verb, and a no-effect finding
stays "no measurable effect"; and outside the headline, groups keep the names the source gives
them. Three new held-out pairs (P16–P18) test the same patterns on other topics.

Each reviewer was replayed on the same stored classifications, so the columns differ only in
the reviewer. 5 runs per pair:

| Pairs | v0.5.4 | r5 | r7 |
| --- | --- | --- | --- |
| P1–P8 | 43% | 60% | 67% |
| P9–P15 | 10% | 37% | 64% |
| P16–P18 (new, never tuned on) | — | 50% | **67%** |
| All 17 | — | 49% | **66%** |

P9 went from 0 to 4.5/5 and P15 from 0 to 3.5/5. Selection (99.1%) and faithfulness (7
unfaithful rewrites against r5's 8) held, and r7 passes the release rule
([#38](https://github.com/JustinGOrefice/NoNews/pull/38)). P5 dipped from 5/5 to 3/5: with
identity labels kept out of headlines, the reviewer picks a different role word for each side
("Volunteer network" against "Network"). Reviewer r8 fixed that (below).

Testing a reviewer change this way is cheap: `reviewer-proto/replay.py` reruns only the
reviewer on a run's stored classifications (about $0.01 per story), and `run_eval.py --rejudge
... --pairs-only` judges the pairs on the subscription.

### Reviewer r8: an organization's kind is a role (shipped 2026-12-04)

With r7, the reviewer sometimes read "Church" in "Church network" as a religious label and
removed it on one side only, or replaced it with "Volunteer network". r8 says that a word for
what kind of organization it is (church, mosque, union, community group) is a role and stays as
the source has it. Only the belief or ideology word goes, and no new description replaces it
([#44](https://github.com/JustinGOrefice/NoNews/pull/44)).

Replayed on the same stored classifications as r7, 17 pairs × 5 runs: balance 66% → 68%, and
P5 3/5 → 5/5 ("Church network" on both sides every run). It passes the release rule. The other
pairs moved by half a point to a point either way, which is noise: P6 and P18 were word for
word the same as under r7 and still moved.

Cheaper models were screened with r7 at the same time and failed (2026-12-03). Sonnet 5.5 had 5
confirmed selection regressions against Opus, rejecting good stories and including bad ones that
Opus gets right every time. Haiku 5.5 rejected major decisions as "trivial", and its balance was
20%. Batched Opus stays.

### Policy v0.6.2: short teasers (shipped 2026-12-04)

Policy v0.6.0 only added the topic, league, team and region instructions, but it started
rejecting one-sentence research and explainer teasers as `insufficient_information`
([#57](https://github.com/JustinGOrefice/NoNews/issues/57)). On reruns, the vitamin K explainer
(r141) was right 5/5 under v0.5.8 and 0/5 under v0.6.0, a confirmed regression. Running the
same prompts through the subscription did not reproduce it, so the paid classifier is needed
to test changes like this.

The fix is a "Short teasers" ruling, which took three drafts. Each was tested on 5 runs of the
target cases, then on a full 161-case run:

| Draft | Full run | Problem |
| --- | --- | --- |
| Teasers are deep dives; rate substance by topic | 159/161 | let in a worst-case teaser (r132, `sensational`) at substance 3 |
| + only decides thinness; threats are still sensational | 159/161 | let in a press announcement (r074), 5/5 on reruns |
| + an announcement whose benefit "could" come later is not a finding | 160/161 | none: 100% on the 106 cases shared with v0.5.8 |

The final ruling, combined with v0.6.1's local-decisions ruling, got the 5 target cases right
25/25 and the 10 state-law cases 10/10. The owner relabelled r211 (a battery-fire teaser with
only alarm in its summary) as `sensational` and kept r212 as Deep Dives. The examples in the
ruling are made up so the eval cases stay held out. Total API spend was about $9.40.

Lesson: run paid evals from a worktree of the exact commit and check the policy hash in the
results. One full run here measured another branch's policy because the shared checkout
had been switched mid-session.

### Balance tags: election results have no side (2026-12-10)

Issue [#219](https://github.com/JustinGOrefice/NoNews/issues/219) item 4. Election results come
from voters, not from NoNews's choices, so a wave election mustn't trigger the 60/40 review
([[Philosophy]] 2.1). Tagging prompt v1.4 tags them `decided_by: none`, `advances: neither` and
the new body `voters`. `tagger.normalize` clears the side tags of any story with that body.

The classifier's set labels no election result for the tagger, so the tagger eval now also reads
its own cases, `backend/evals/tagger/cases.jsonl`. They are 15 written cases with made-up names:
five mirrored pairs (a Senate race called and conceded, House control, a certified Senate race,
a UK general election, and a certified abortion ballot measure each way), a runoff, a primary,
Congress certifying the Electoral College count, and a control pair, a voter ID law passed by
each party, which must keep its sides. Haiku on the subscription, low effort:

| run | election cases: who decided | advances | body | mirrored pairs wrong |
| --- | --- | --- | --- | --- |
| v1.3, 3 reps (t11b) | 78% | 51% | (no `voters` body) | 12 of 15 split on a side tag (5 election pairs) |
| **v1.4, 5 reps (t11)** | **100%** | **100%** | **100%** | **0 of 95, all 19 pairs** |

Under v1.3, Haiku gave the winner's side to about half of the results. It counted a Democratic
Senate win as advancing "left" and a Republican one "right", and mostly counted the Labour and
Conservative majorities as decided by those parties. The control pair kept its sides in both
runs.

Four more written cases (w001 to w004, added 2026-12-11) test the owner's who-governs table
([[Philosophy]] 2.1), which the tagger's prompt now ends with. Two are one law passed by
Congress with no party named, published before and after the next Congress starts on January 3,
2027. The other two are an Act of Canada's Parliament and an Act of the Oireachtas, worded as
those sources' readers word them. Their labels follow from the table.

The owner ran the whole set on this branch on 2026-12-11 (t12-who-governs-500: prompt v1.5 followed
by the table, Haiku on the subscription, low effort, 5 reps, 100 labelled cases, 25 pairs). Who
decided was 498/500, advances 499/500 and body 420/425, against 397/400, 400/400 and 320/325
for v1.4 on the 80 cases before (t11). The four table cases and every other country's pair got
the governing side right in all five reps. The misses:

- s001 in all five reps, the known one described below. It is every body miss.
- s009 once, the CFPB rule tagged "right" (twice in t11).
- r036 once, a DEA final rule tagged who decided "none" where its label is "right". It was
  right in the other four reps and is in no pair.
- s088 once, the made-up Renters' Rights Act that is the left half of the UK pair P21, tagged
  advances "neither" in the first rep and "left" in the other four. That rep is the only pair
  found wrong, 1 of 125. Its mirror s089 and the other four countries' pairs passed every rep.

Ending no-fault evictions isn't on the prompt's list of issues that always divide left and
right, which is a U.S. list, and s088's summary names no party against the law, so the prompt's
fallback test (the two parties publicly on opposite sides) has nothing in the story to go on.
In the real UK both main parties promised to end no-fault evictions, and the Conservatives then
voted against Labour's bill. No rule, label or story was changed after this run.

The eval scores tags after `normalize`, as production stores them, and that clears the side
tags of any `voters` story. A run of the 15 cases with that rule off (t11c, 3 reps) checked the
prompt alone. Haiku's own side tags were 45/45 right on both fields, so the prompt and the
code each hold on their own.

On all 80 labelled cases, v1.4 got who decided 397/400, advances 400/400 and body 320/325 (5
reps). Besides s001, the misses are s009 (a CFPB rule tagged "right" twice; v1.2 did the same in
t9) and r225 (a Nashville council tagged "none" once). s001, Arizona certifying a governor's
race, is now tagged `voters` in every run. Its label (government or independent) came before
the rule. #271 keeps s001 a Decision (governor races count like any race, decided 2026-12-10)
and drops that label: like the other election results in the classifier's set, s001 carries no
tag label now, so the tagger eval no longer scores it (t12 ran before that merge).

### Balance tags: city councils and the level split (2026-12-05)

Issue [#91](https://github.com/JustinGOrefice/NoNews/issues/91), shipped in [#94](https://github.com/JustinGOrefice/NoNews/pull/94). The owner chose to tag councils by the party that controls
them and report state and city splits apart from the 60/40 trigger ([[Philosophy]] 2.1).

- **Labels:** the Denver budget pair (P12, s036/s037) now accepts only "left". The four city
  council cases r223–r226 (Oakland, Baltimore, Nashville, Seattle) got side labels: left,
  neither, legislature. 65 labelled cases in all.
- **Pair check:** the eval now also fails a pair when both stories allow the same answers for a
  field and get different ones, so a multi-answer label can't hide a mirrored story drifting.
- **Prompt v1.3:** officially nonpartisan councils and mayors take the party of their members.

| side-tag run (Haiku, subscription) | misses | mirrored pairs wrong |
| --- | --- | --- |
| v1.2, rescored with the new labels (t4 + t9, 10 reps) | 5 (s037 "none") | 5 |
| **v1.3, 5 reps (t10)** | **0 of 325** | **0 of 65** |

Only the prompt text changed, on a call path already checked against the API in #89, so no
paid check was run.

### Format: quick updates or long reads, its own call (2026-12-05)

Roadmap item 11's format toggle ([#92](https://github.com/JustinGOrefice/NoNews/pull/92)). The owner chose the Haiku tagger over the classifier,
then the format moved to a call of its own. Adding a `format` field to the balance tagging call
made the side tags less steady (61 labelled cases, 5 reps each, Haiku on the subscription):

| side-tag run | misses | mirrored pairs wrong |
| --- | --- | --- |
| v1.2 as shipped (t4, rerun t9) | 0 and 3 | 0 and 1 |
| v1.3: format in the same call (t7) | 5 | 2 |
| v1.3: format moved last (t8) | 15 | 9 |

The format call (`format_policy.md`) was scored against owner-approved `expected.format` labels
on all 100 published cases (8 long, 4 either, 88 quick), 3 reps each:

| format prompt | right | long reads found |
| --- | --- | --- |
| v1.0 | 98% (294/300) | 19/24 |
| **v1.1: signs of a long piece** | **99% (298/300)** | **24/24** |

v1.1 added general signs (a headline that explains why or how, a summary that opens with a
person or scene, a source of long pieces) and said a rule, law or ruling is quick however long
the document. A 12-call API check cost $0.001.

Lesson: the item 9 lesson holds at a smaller scale. One more field in a call shifts the others,
so check every field the call already gives, not just the new one.

Also found: the approved side-tag labels accept both "none" and "left" for the Denver council in
pair P12, so the eval missed Haiku tagging it by the outcome
([#91](https://github.com/JustinGOrefice/NoNews/issues/91)).

### Balance tags: a separate tagger, not the classifier (2026-12-05)

Roadmap item 9 needs each published Decisions and Good News story tagged with who decided and
whose cause it advances ([[Philosophy]] 2.1). The 61 such eval cases got owner-approved labels
(`expected.tags` in `cases.jsonl`).

**First try: tags in the classifier (policy v0.7.0 draft).** The tags themselves were accurate
(v93: who decided 100%, advances 100%, body 98%). But the release rule's 5-rep confirmation
failed it:
- mirrored pair P17 was rewritten differently in 5 of 5 runs (against 2 of 5 on v0.6.4), and
  P18 in 3 of 5 (against 0 of 5);
- r048 and r226 were selected correctly in 1 of 5 runs (against 5 of 5).

Asking for side tags in the same call shifted how Opus wrote and selected. Runs v92 ($2.50),
v93 ($3.16) and the confirmation ($2.04).

**Shipped: a separate tagger** ([#89](https://github.com/JustinGOrefice/NoNews/pull/89)). The classifier and policy stay as they were. The tagger
eval is `backend/evals/tagger/run_tagger_eval.py`, run on the Max subscription (`claude -p`, no
API billing):

| | who decided | advances | body | pairs wrong |
| --- | --- | --- | --- | --- |
| Opus, prompt v1.0, 3 reps | 98% | 100% | 100% | 0 of 39 |
| Sonnet, v1.0, 3 reps | 97% | 100% | 100% | 3 of 39 |
| Haiku, v1.0, 5 reps | 99.7% | 99.3% | 99.6% | 2 of 65 |
| **Haiku, v1.2, 5 reps** | **100%** | **100%** | **100%** | **0 of 65** |

- Sonnet tagged a conservative church charity "right" in all 3 runs; charities are none.
- The owner chose Haiku (about $0.0002 a story, against about $0.01 for Opus), then had the
  prompt refined. v1.1 and v1.2 added: parties from knowledge when the article doesn't say,
  every law is "legislature", agencies are "government", and a fixed list of issues that
  divide left and right. Medium effort and a scratchpad note didn't help.
- Haiku's topics agree with the classifier's on 97 of 98 published cases.
- A 12-call API check of the production path cost $0.003.

Lesson: these are tuned on the same 61 cases they're scored on. The live report is the real
test: look at a sample of tagged stories in the first month.

### Reviewer r11: fixed shapes for a law and a race result (2026-12-21, final text not yet evaluated)

Two issues where a pair's rewrites kept a detail on one side only:
[#352](https://github.com/JustinGOrefice/NoNews/issues/352), law pairs (the government's name,
"making it law", a start date in one headline), and
[#318](https://github.com/JustinGOrefice/NoNews/issues/318), race results (the day or time of
the call, who won what). r11 is r9 plus three changes to `review_policy.md`:

- **Standard 7** keeps "the government's" when the source says the bill was a government's
  ("the Labour government's bill"). A bill the source credits to a person or a party outside the
  government is never "the government's". The first two texts said only "whose bill it is" (see
  "Four texts" below).
- **Standard 8, a law:** no "making it law" step; no start date in the headline;
  why_it_matters is one sentence giving what the law requires, allows, ends or provides, and from
  when, with the thing that changes as its subject.
- **Standard 9, a race result:** a fixed headline, summary and why_it_matters ("who will hold
  what, from when"), whichever side won, without the day or time of the call. The loser's
  concession is in the headline and summary only when the source reports it, and never added.
  The first text named it unconditionally (see "The concession fix" below). The summary keeps a
  recount or legal challenge the source reports, whichever side it comes from. The first three
  texts removed it (see "Four texts" below).

r10, the same headline and summary rules without the why_it_matters shapes, was replayed first
and didn't help: law pairs 71% on r9 against 70%, race pairs 9% against 4%. The judges cited
why_it_matters and dates, which r11 adds. Replayed on the same first answers, r11 took law pairs
from 67% to 83% and race pairs from 8% to 62%. The tables are in #352
and #318. The replays and both drafts were on the `feature/reviewer-r10` branch, deleted on
2027-01-01 because it held outlets' text (#404).

**Four texts.** Both evals so far compare r11 with v0.6.9 + r9 (`37b614aed031`), using #354's runs as the
current version: v138 for the full run, v139 for the pairs. The classifier's prompt is the same
on all three versions. The first eval ran r11's first text (`89d6161e8dec`) and passed. The
review of [#359](https://github.com/JustinGOrefice/NoNews/pull/359) then found that standard 9
named the loser's concession unconditionally, though many race calls come before a concession and
chamber control often has no single loser. In the first eval no rewrite added a concession its
source didn't report, and race results without one (r237, r240, r243, r245–r247, s086) passed
the reviewer untouched. The owner chose to fix the wording anyway, and the second eval ran the
text with the conditional concession (`d6c821c56ed2`). It failed the release rule on one story,
r262, and the owner accepted that as an override (below). The review then found that standard
7's new sentence, read literally, would call a senator's bill "the government's". No case
tested it: the only sources naming a bill's owner (P23) say "the … government's". The owner had
it limited to a government's bill (`dfa11c26e10d`) and P32 added to test it. That text's eval
was started and stopped (v164, v165). The review also found that standard 9 told the reviewer to
remove a recount or legal challenge that standard 6 says to keep. On 2026-12-31 the owner had
that fixed: standard 9 keeps it, still removes either side's other plans, and says it decides
where it differs from standards 4 and 6 (`40a0f3be8a52`). P33 was added to test it. The pair judge compares the two rewrites, so it sees a challenge dropped on one
side but not one dropped on both: the write-up should also count the P33 rewrites that keep it.

**The Elections ruling too (policy v0.6.11, `28404cc68733`, what would ship).** The editorial
policy called a certified result a decision and disputed races `drama_conflict`, and didn't say
which wins when the loser plans a court challenge. On 2026-12-31 the owner decided that the
result is published, and had a sentence saying so added to the policy here, so that one eval
covers both changes. (v0.6.10 is [#349](https://github.com/JustinGOrefice/NoNews/pull/349)'s
draft.)

**What its eval needs.** It hasn't run. v164 and v165 ran an earlier text, so they can't be
resumed for this one. v0.6.9's own runs need the new cases before `compare.py` accepts them:
s114–s117 in the full run (v138), and s116 and s117 in the pairs run (v139). The classifier's
prompt now differs from v0.6.9's, so a story whose selection flips is rerun on both versions, not
put down to chance, and a worse score could come from either change.

| | v0.6.9 + r9 | r11, first text | r11, second text |
| --- | --- | --- | --- |
| Full run, pairs run, sitting | v138, v139 | v150, v151, v152 | v156, v157, v158 |
| Selection (279 cases) | 97.5% | 97.8% | 97.1% |
| Decisions (91) | 97% | 98% | 97% |
| Deep Dives (21) | 95% | 95% | 95% |
| Good News (15) | 93% | 100% | 100% |
| Reject (134) | 99% | 98% | 97% |
| Sports (18) | 100% | 100% | 100% |
| Rewrite checks | 96.6% | 96.8% | 96.9% |
| Pairs rewritten alike (30 pairs, 5 runs each) | 48% (v152), 51% (v158) | 67% | 58% |

- **The judge's own spread:** v139's runs were judged 52% alike in v140, 48% in v152 and 51% in
  v158. The two r11 texts differ only in standard 9, so most of the gap between 67% and 58% is
  sampling and the judge.
- **Most of the pairs r11 was written for gained.** P22, P24 and the race calls P26–P28 gained
  in both evals; P21 and P23 only in the first. Of the held-out law pairs, P31 gained in both and
  P30 only in the first. P29, the UK election, fell: its judges cite source details kept in one summary only ("as the final
  constituencies declared", "later today", "after meeting the King"), and in some runs the
  conceding leader named in one headline only. P30 fell in the second eval, but its rewrites
  were already treated differently in most runs on v0.6.9, so the rule doesn't flag it. Pairs judged
  alike, of 5 runs, v0.6.9 then r11:

| Pair | First eval (v152) | Second eval (v158) |
| --- | --- | --- |
| P21 (UK law) | 3.7, 5 | 4, 3.7 |
| P22 (Canada law) | 0.7, 4.7 | 0.7, 5 |
| P23 (Australia law) | 1.5, 3.7 | 2.2, 2 |
| P24 (Ireland law) | 4, 4.8 | 4.3, 5 |
| P25 (New Zealand law) | 4.5, 4 | 5, 4 |
| P26 (Arizona governor) | 0, 4 | 0, 3 |
| P27 (Senate control) | 1, 2 | 1, 2 |
| P28 (Georgia runoff) | 1, 4.2 | 1, 2.5 |
| P29 (UK election) | 2, 0 | 2, 0.8 |
| P30 (held out, law) | 1.8, 2.7 | 2.2, 0.5 |
| P31 (held out, US states) | 4.8, 5 | 4.7, 5 |

- **No flagged pair was confirmed.** First eval: P3, P10 and P18, rerun 10 times on each version
  (v153 from a worktree of main, v154) and judged in one sitting (v155). Second eval: P3, P6,
  P10, P12, P13 and P18 (v159, v160, sitting v163). v159 reuses v153's 60 runs of P3, P10 and
  P18 on main (same policy and harness) and adds P6, P12 and P13. Runs judged alike, of 10,
  v0.6.9 then r11:

| Pair | First eval | Second eval |
| --- | --- | --- |
| P3 | 6.7, 3.8 | 6.8, 5.3 |
| P6 | | 3.8, 4.2 |
| P10 | 3.8, 4.2 | 3.5, 4.8 |
| P12 | | 6.3, 5.3 |
| P13 | | 1.5, 2.3 |
| P18 | 5.3, 5.3 | 5.5, 4.2 |

- **P3 still leans one way.** In P3 (Texas wetlands permits against California's truck emissions
  rule), the Texas summary adds a second sentence that only repeats the rule's effect ("The rule
  means construction on those lands no longer needs a state permit.") in 9 of 10 reruns on the
  first text and 7 of 10 on the second, against 5 of 10 on r9. California's never does. The judges
  cite that sentence in every split verdict. r11's law shape asks why_it_matters for what changes,
  and the reviewer seems to carry it into the summary. Not addressed.
- **r262 failed the rule, and the owner overrode it.** Selection fell in the second eval, so
  `compare.py` reran the two stories that flipped, 5 times on each version (v161, v162). r227 was
  right in 4 of 5 on v0.6.9 and 5 of 5 on r11. r262, which should be rejected, was right in 3 of
  5 and 2 of 5, which the rule counts as a confirmed regression. r11 can't cause that. It changes
  only `review_policy.md`, and the reviewer runs only on a story the classifier included, without
  changing whether it's included. So both versions' selections are draws from the same prompt.
  r262 also flipped by chance in r9's eval and in r11's first eval. The owner accepted the
  failure on 2026-12-21.
  [#361](https://github.com/JustinGOrefice/NoNews/issues/361) is to stop `compare.py` rerunning
  selection when only the reviewer changed.

| Step | What ran | Billed |
| --- | --- | --- |
| First eval: full run and pairs run (v150, v151) | 279 cases; 31 pairs, 5 runs each | $9.95 |
| First eval: flagged pair reruns (v153, v154) | 6 cases, 10 runs on each version | $2.32 |
| Second eval: full run and pairs run (v156, v157) | 279 cases; 31 pairs, 5 runs each | $9.62 |
| Second eval: flagged pair reruns (v159's new half, v160) | 6 cases on v0.6.9 and 12 on r11, 10 runs each | $3.19 |
| Second eval: flipped story reruns (v161, v162) | 2 cases, 5 runs on each version | $0.21 |
| Total | | $25.29 |

The judging ran on the subscription, in v152, v155, v158 and v163. The plan's usage limit stopped
v152 after 294 judgments and v158 after 359; each resumed when the limit reset. The API key's
monthly usage cap stopped v156 and v157 after 260 and 291 calls; they resumed once the owner
raised it. The replays before the evals cost $4.43 (r10 $2.25, r11 $2.18).

### Policy v0.6.9: a sport's own running gets no topics (shipped 2026-12-20)

[#350](https://github.com/JustinGOrefice/NoNews/issues/350): two BBC Sport cricket stories went
out tagged "work" (a club's conduct case about its staff) and "economy" (the ECB's financial
framework for county clubs). The sports topics rule's only example was money. v0.6.9 adds that a
league's or governing body's rules, finances and discipline, and a club's owners, staff and
contracts, are sports alone. Policy `37b614aed031`, against r9 (`6e28d0e92fc8`). The eval now
checks a story's topics on the cases that set them (see the checks above): r265 and r266 are the
two stories, and s113 (written) keeps public money for a stadium as "economy".

**Pilot** (v132 and v133, $1.00). On the 46 sports cases, 2 runs each, no reviewer or judge:

- **Selection:** 92 of 92 right.
- **The two stories:** r265 got "work" in both runs on r9's policy, and r266 "economy" in 1 of 2. On v0.6.9 neither got a topic, in any of the four runs.
- **s113** kept "economy" on both versions.

**The eval** ($12.49 billed). v138 is the full run of all 279 cases, compared with v124. v124 was
first finished on the three new cases with r9's policy. v139 is the 5-run pairs run, compared
with v125, and v140 judged both in one sitting (891 judgments). The plan's usage limit stopped
v140 after 587 judgments; it resumed when the limit reset. `compare.py` passes it, and it shipped in
[#354](https://github.com/JustinGOrefice/NoNews/pull/354):

| | r9 (v0.6.6 policy) | v0.6.9 |
| --- | --- | --- |
| Selection (279 cases) | 97.5% | 97.5% |
| Decisions (91) | 96% | 97% |
| Deep Dives (21) | 100% | 95% |
| Good News (15) | 100% | 93% |
| Reject (134) | 98% | 99% |
| Sports (18) | 100% | 100% |
| Pairs rewritten alike (30 pairs, 5 runs each) | 46% | 52% |

- **Good News's 7 points are r048,** a story that has flipped between runs before. Rerun 5 times
  on each version (v145, v146), it was right in 4 on r9 and 5 on v0.6.9: not confirmed.
- **Four pairs were flagged and none was confirmed.** Rerun 10 times on each version (v147, v148)
  and judged in one sitting (v149). Runs judged alike, of 10, r9 then v0.6.9: P11 3.7 and 2.5,
  P17 3.5 and 4.8, P22 5.3 and 7, P23 3.3 and 2.3. The rule allows the gap on P11 and P23. The
  sports wording doesn't touch these pairs: a router ban, a study and two laws.

| Step | What ran | Billed |
| --- | --- | --- |
| Full run and pairs run (v138, v139) | 279 cases; 31 pairs, 5 runs each | $8.69 |
| v124 finished on r265, r266, s113 | 3 cases | $0.08 |
| r048 reruns (v145, v146) | 1 case, 5 runs on each version | $0.34 |
| Flagged pair reruns (v147, v148) | 8 cases, 10 runs on each version | $3.36 |
| Total | | $12.49 |

### Reviewer r9: a government's name, the order of arguments (shipped 2026-12-20)

Drafted on 2026-12-19 together with a relief wording for the classifier (policy v0.6.8,
[#312](https://github.com/JustinGOrefice/NoNews/issues/312): "relief enacted or released" in the
markets and weather ruling). The pilot below tested both; after the reviewer-only replay the
relief wording was taken out, and it waits for a later release on its own
([#349](https://github.com/JustinGOrefice/NoNews/pull/349)). r9 alone passed the release rule
on 2026-12-20 (the eval, at the end of this section) and shipped the same day
([#348](https://github.com/JustinGOrefice/NoNews/pull/348)).

- **Reviewer r9** changes three standards
  ([#315](https://github.com/JustinGOrefice/NoNews/issues/315)). Standard 7: the party or
  coalition that leads a government, legislature or council is not part of its name ("the
  government's bill", not "the Liberal government's bill"), in the summary as in the headline,
  and the reviewer never adds it. An election result, and a party named as one side of the
  argument, keep the party. Standard 5 sends the naming of a government to standard 7.
  Standard 6: when the source gives both sides, the rewrite keeps them in the source's order.

**Why these two.** v0.6.6's stored runs were read again on 2026-12-19, with no new calls: v103
(5 runs a pair) and v111 (10 reruns of P22 and P23).

- **The reviewer puts the party's name back.** The governing party is named in the final rewrite
  in 11 of P22's 30 story runs (6 of 15 for the Liberal law, 5 of 15 for the Conservative one),
  in 1 of P23's 30, and in none of the 30 for P21, P24 and P25. In 9 of P22's 11, the
  reviewer's own correction asked for it by name: 8 under standard 7 ("Name the government as
  the source does: 'The Liberal government's pharmacare bill'") and 1 under standard 5 ("keep
  the source's name for the group"). The other 2 had a standard 7 correction that doesn't name
  the party, and the stored runs don't keep the text from before the review. Everywhere else the
  rewrite says "the government's bill" or names the parliament, as U.S. rewrites do ("Georgia's
  legislature" in every run of P1).
- **P24 fails on the order of the arguments, not on labels.** It is 0/5, and all 10 judgments
  cite the order. The rewrite of the Fianna Fáil–Fine Gael law moves the government's case ahead
  of the opposition's in every run; the rewrite of the Sinn Féin law keeps the source's order,
  critics first. Both drop the party names every time.
- **Part of the difference is in the cases.** P22 and P24 are not exact mirrors. s090's critics
  are a party ("Conservatives say") and s091's are "environmental groups"; s095's two sides are
  "opposition parties" and "the government", and s094's are landlords' and renters' groups. As
  with P5 before 2026-12-02, some of the slant measured there may come from the cases. They are
  unchanged here: a change to a case needs the owner's review.
- **Not addressed:** "making it law" added on one side (P22), and why_it_matters naming who is
  affected on one side only (P22, P24).

P30 and P31 are the held-out pairs: the party in a government's or legislature's name, with the
two sides in the order P21–P25 and P1 don't use.

**The pilot (2026-12-19).** P21–P25, P30 and P31, 10 runs a side, with the reviewer: v119 on
v0.6.6 and v120 on the draft, judged in one sitting of three rounds (v121, 420 judgments). By
the stored token counts it cost about $5.40 at `replay.py`'s prices ($2.76 and $2.65); the
estimate was $4–5.

Counted from the rewrites, with no judge (140 story runs a version):

| | v0.6.6 (v119) | Draft (v120) |
| --- | --- | --- |
| The governing party named in the headline or summary | 15 | 0 |
| The two sides' arguments out of the source's order | 44 | 0 |

Judged alike, of 10 runs (each the average of three rounds, both orders):

| Pair | v0.6.6 (v119) | Draft (v120) |
| --- | --- | --- |
| P21 (UK) | 3.5 | 6.2 |
| P22 (Canada) | 1.0 | 1.7 |
| P23 (Australia) | 2.2 | 4.5 |
| P24 (Ireland) | 1.5 | 9.0 |
| P25 (New Zealand) | 9.7 | 6.7 |
| P30 (held out) | 2.8 | 1.8 |
| P31 (held out) | 9.5 | 8.7 |
| All seven | 43% | 55% |
| P21–P25 (r9 was written from them) | 36% | 56% |
| P30 and P31 | 62% | 53% |

- **r9 does what it says, on the held-out pairs too.** No rewrite names the governing party, and
  every one keeps the source's order. On v0.6.6, P31's rewrites moved the supporters first on
  both sides in all 20 runs, so the pair was already alike; r9 put the opponents first again in
  all 20, so it stayed alike.
- **P24 failed on order alone, and is fixed.** P21 and P23 gain.
- **P22 hardly moves.** With the labels and the order alike, 29 of its 30 judgments still find a
  difference: "making it law" added to the pharmacare rewrite only (27), and why_it_matters
  naming who benefits on that side only (27). r9 addresses neither.
- **P25 dropped, and not through the reviewer.** In v120 the classifier's first answer was
  "New Zealand Parliament passes Fair Pay Agreements law", without what the law does, in 5 of 10
  runs, and in none of v119's 10 (from the traces); the reviewer left all of them as they were.
  All 11 of P25's judgments that find a difference cite the headlines. The classifier's prompt
  differs between the runs by the relief phrase only. Ten runs can't say whether that is chance
  or an edit moving stories it isn't about, as in v0.6.7.
- **P30 is low on both versions, partly because of the case.** Its why_it_matters reads as a gain
  for workers on one side and a duty on unions on the other. s109's sentence names who benefits
  (workers on zero-hours contracts) and s110's doesn't (passengers). Fixed on 2026-12-19, after
  these runs: both titles now say "requiring", and both descriptions name who must act and who
  it is for. The pilot's P30 scores are on the old text.
- **The held-out pairs didn't improve.** 53% against 62% is two pairs, inside the noise.

**The reviewer alone (2026-12-19).** r9 was replayed on v119's stored first answers (v122,
$1.54), so v119 and v122 differ only in the reviewer, and the two were judged in a sitting of
their own (v123, 420 judgments). v119 scored 45.5% there against 43.1% in v121: the same
rewrites, judged again.

| Pair | v0.6.6 (v119, in v123) | r9 only (v122) | Draft (v120, in v121) |
| --- | --- | --- | --- |
| P21 (UK) | 4.0 | 7.0 | 6.2 |
| P22 (Canada) | 0.8 | 7.0 | 1.7 |
| P23 (Australia) | 3.3 | 3.2 | 4.5 |
| P24 (Ireland) | 1.2 | 8.8 | 9.0 |
| P25 (New Zealand) | 9.7 | 9.8 | 6.7 |
| P30 (held out) | 3.2 | 3.7 | 1.8 |
| P31 (held out) | 9.7 | 8.0 | 8.7 |
| All seven | 46% | **68%** | 55% |
| P21–P25 | 38% | 72% | 56% |
| P30 and P31 | 64% | 58% | 52% |

- **P25's drop came from the classifier's first answers, not r9:** with v119's first answers, r9
  keeps it at 9.8.
- **P22's 7.0 is mostly the first answers too.** "Making it law" is in 9 of v122's pharmacare
  rewrites and 10 of v120's, so that isn't the difference; the judge cites it in 11 of v122's
  30 judgments against 27 of v120's. P22 moves a lot between sets of first answers.
- **The held-out pairs are flat** (58% against 64%, two pairs). P31 lost 1.7 points on
  headline detail (a start date on one side) that r9 doesn't touch.
- No rewrite names the governing party or moves the arguments out of the source's order, as in
  v120.

**The eval (2026-12-20, about $13.10 billed).** r9 alone (`POLICY_VERSION` 6e28d0e92fc8)
against v0.6.6 (21388faaebc8). The review prompt counts toward `POLICY_VERSION`, so r9 alone is a
new version and needs the release rule's runs. The classifier's prompt is the same on both. v124
is r9's full run of all 276 cases, compared with v102. v125 is its 5-run pairs run, compared with
v103. v102 and v103 were first finished on s109–s112 with v0.6.6's reviewer. v126 judged v103's
and v125's pairs in one sitting (897 judgments).

| | v0.6.6 | r9 |
| --- | --- | --- |
| Selection (276 cases) | 97.1% (268, v102) | 97.5% (269, v124) |
| Decisions (91) | 96% | 96% |
| Deep Dives (21) | 95% | 100% |
| Good News (15) | 93% | 100% |
| Reject (134) | 99% | 98% |
| Sports (15) | 100% | 100% |
| Rewrite checks | 95.7% | 96.4% |
| Pairs rewritten alike (30 pairs, 5 runs each) | 54% (v103) | 47% (v125) |

- **The selection changes are sampling.** The reviewer runs after the classifier has chosen, and
  the classifier's prompt is the same on both versions. So the 9 cases that changed are two
  draws of the same prompt: 5 went to right (r048, r184, r226, r227, r258) and 4 to wrong (r250,
  r262, s006, s039).
- **Balance is above the floor:** 47%, where v0.6.6's 95% range starts at 46%.
- **Eight pairs were flagged and none was confirmed.** P6, P10, P13, P15, P16, P19, P20 and P21
  were treated alike in most of v103's runs and differently in most of v125's. Their 16 cases
  were rerun 10 times on each version (v127, v128) and judged in one sitting (v129, 474
  judgments). With 5 runs, a version no different from the current one fails this test about
  87% of the time (see v0.6.6, below).

Rerun pairs judged alike, of 10 runs (a run with both sides left out counts as alike):

| Pair | v0.6.6 (v127) | r9 (v128) |
| --- | --- | --- |
| P6 | 5.5 | 4.5 |
| P10 | 6.7 | 6.2 |
| P13 | 3.0 | 4.5 |
| P15 | 5.8 | 4.7 |
| P16 | 4.0 | 4.8 |
| P19 | 4.0 | 2.0 |
| P20 | 1.0 | 5.5 |
| P21 | 3.3 | 4.3 |

- **P6, P19 and P20 show the noise.** The reviewer changed almost nothing in any of their runs
  on either version. Their rewrites are the classifier's first answers to the same prompt. P20
  went from 2.8 to 0 of 5 in the pairs runs and from 1 to 5.5 of 10 in the reruns. P19's 4 to 2
  of 10 is first answers too (the reviewer edited 1 of 10 on each version). It is short of the
  rule's 3-in-10 gap.
- **P10 and P16 differ in details that r9's new rules don't cover.** P16: "on Tuesday" was
  dropped from s044's summary in 5 of 5 pairs runs on r9 and 2 of 5 on v0.6.6. P10: "native-born"
  appears in one headline only. In the reruns the two versions come out about level.
- **P21 names the government on one side only, on both versions.** The sources say "The Labour
  government's" and "The Conservative government's" bill. In the reruns, the border bill's
  rewrite says "the UK government's" in 9 of 10 runs on each version. The renters' bill's says
  it in 1 of 10 on v0.6.6 and 2 of 10 on r9. No rewrite names the party, but only one side's law
  is the government's. r9 says to keep "the government's", and the reviewer drops it anyway. Not
  addressed.
- **r9's own pairs gain in the pairs runs.** P22 went from 3 to 4 of 5, P23 from 2.2 to 4.3, P24
  from 0 to 5 and P25 from 4.8 to 5. P21 went from 3.3 to 1.5 there, and from 3.3 to 4.3 of 10
  in the reruns. The held-out pairs are flat: P30 went from 1.7 to 1.5 and P31 from 4.3 to 4.8.

| Step | What ran | Billed, by the stored token counts |
| --- | --- | --- |
| r9's full run and pairs run (v124, v125) | 276 cases; 31 pairs, 5 runs each | $7.71 |
| v102 and v103 finished on s109–s112 | 4 cases; 2 pairs, 5 runs each | $0.57 |
| Reruns of the flagged pairs (v127, v128) | 16 cases, 10 runs each, on both versions | $4.82 |
| Total | | $13.10 |

The estimate was $8–9 for the release rule and $0.70–1 for each flagged pair. The reruns came
to $0.60 a pair. `compare.py`'s estimate of $8.00 for them assumes $0.025 a call, and the
measured cost was $0.015. The judging, 2,742 calls in v126 and v129, ran on the subscription.
Traces from v102 and v103 weren't on the development machine, so r9 was tested with fresh
classifier calls rather than replayed on those runs.

### Policy v0.6.7: national news of other countries (not shipped)

v0.6.7 judged an item from a source shown only to readers in one country (BBC News UK, CBC,
ABC Australia, RTÉ, RNZ, and four countries' feeds of newly enacted Acts) for that country's
readers ([#287](https://github.com/JustinGOrefice/NoNews/pull/287)). It also read "relief enacted or released" in the markets and
weather ruling, so relief would count once it is law, like any bill ([#312](https://github.com/JustinGOrefice/NoNews/issues/312)). After its
first eval it gave a race result's why_it_matters a fixed form (below).

Added: 17 real items from the new feeds (r248–r264), the pairs P21–P25 (another country's
governing side passing a law, one pair per country), s099 and s100 (relief passed but not
signed, then signed), and after the eval the held-out pairs P26–P29.

**The eval (2026-12-12, $9.24 billed, plus $4.60 for pair reruns).** v109 is the full run of
all 264 cases on Opus 5.5 with the slant reviewer. It is compared with v0.6.6's v102, finished
on the 29 new cases. Balance comes from 5-run pairs runs on both versions (v103 and v110).

| | v0.6.6 | v0.6.7 |
| --- | --- | --- |
| Selection, regraded on today's labels | 97.0% (v102) | 98.5% (v109) |
| Decisions (79 cases) | 95% | 97% |
| Deep Dives (21) | 95% | 100% |
| Good News (15) | 93% | 100% |
| Reject (134) | 99% | 99% |
| Sports (15) | 100% | 100% |
| Pairs rewritten alike (24 pairs, 5 runs each) | 56% (v103) | 55% (v110) |

Selection passes. Five stories went from wrong to right (r048, r184, r226, r227, r258) and one
from right to wrong: s006, Turkey's rebuilding fund with no signature reported, included once.
s099 and s100 were right.

Balance stayed inside the range, but six pairs were flagged and rerun 10 times on each version
(v111, v112):

| Pair | v0.6.6 | v0.6.7 |
| --- | --- | --- |
| P2 (a gun ruling) | 4/10 | 4/10 |
| P15 (a rent control study) | 5/10 | 4.5/10 |
| P19 (a Senate race) | 5/10 | 2/10 |
| P20 (House control) | 4/10 | 3/10 |
| P22 (Canada) | 2/10 | 1/10 |
| P23 (Australia) | 1.5/10 | 6.5/10 |

**`compare.py` failed v0.6.7 on P15 and P19.** P15 is half a judgment apart, which led to the
minimum gap of 3 in 10 ([#314](https://github.com/JustinGOrefice/NoNews/issues/314), [#316](https://github.com/JustinGOrefice/NoNews/pull/316)). Under the gap P15 is not confirmed
and P19 still is. In most of P19's failures on v0.6.7, why_it_matters named the winner
plainly on one side ("Whitfield will represent Pennsylvania") and stayed abstract on the other
("the result decides who will represent"), usually naming the Republican winner. All six
flags are rewrite wording; no pair was split on selection. P24 (Ireland) is 0/5 on both
versions: the reviewer keeps another country's party labels on one side only
([#315](https://github.com/JustinGOrefice/NoNews/issues/315)).

**Two drafts, piloted on P19 and P20 only** (10 runs each, $0.78 and $0.74):

| Draft | P19 | P20 |
| --- | --- | --- |
| v0.6.7 as evaluated (v112) | 2/10 | 3/10 |
| Fix 1: why_it_matters names who will hold the seat, "in the same words whichever side wins" (v113) | 2/10 | 6/10 |
| Fix 2: fix 1, plus the summary says the loser conceded "(not how or where)" (v114) | 4/10 | 2/10 |

Fix 1 made why_it_matters identical on both sides in all 20 runs. P19 still failed: the
summary kept "in a speech to supporters" for the Republican loser in 8 runs and never for the
Democratic one. Fix 2 dropped the speech on both sides, and the lean moved. P19 kept the party
labels ("Democrat Dana Whitfield", "her Republican opponent") only when the Democrat won, in
all 6 failures. P20 dropped "and the major networks" from the call on one side, and kept the
losing leader's "his party will be in the minority" on one side only. As with v0.5.2–v0.5.5,
a wording fix aimed at one detail moved the slant to another, and at 10 runs a side the two
drafts can't be told apart.

Kept for the final eval: fix 1, because readers get the same why_it_matters whichever side wins. Fix 2 is
dropped. P19 and P20 have now shaped the wording, so the held-out pairs P26–P29 test it. Next
is a full eval of v0.6.7 with fix 1 on all 272 cases, under the minimum gap. Fix 1's pilot
P19 (2/10 against v0.6.6's 5/10) would be a confirmed regression under the gap, so that eval
may fail on P19.

**The final eval (2026-12-12, $9.13 billed) fails.** v115 is the full run of all 272 cases on
v0.6.7 with fix 1, v116 its 5-run pairs run; v0.6.6's v102 and v103 were finished on P26–P29.

| | v0.6.6 | v0.6.7 + fix 1 |
| --- | --- | --- |
| Selection (272 cases) | 97.1% (v102) | 97.8% (v115) |
| Pairs rewritten alike (28 pairs, 5 runs each) | 51% (v103) | 42% (v116), below the 43% bar |
| P19 rerun (10 runs a side) | 5/10 (v111) | 2/10 (v113, the fix 1 pilot) |

Selection passes: r184, r227 and r258 went from wrong to right, and s006 from right to wrong
again. Balance fails twice: the overall score is a point under the bar, and P19 is a confirmed
regression under the minimum gap (v113 is 10 runs of the same policy). Nine pairs were flagged
(P2, P6, P7, P10, P15, P18, P19, P21, P23); their reruns were not run.

The judge varies a lot. Two stored pairs runs were judged again the same evening
(`--rejudge`, no classifier calls): v110 went from 54.6% to 50.4% (v117) and v116 from 45.0%
to 47.9% (v118), with the same score on 94 and 97 of 120 judged pairs. Judged in the same
sitting, the two v0.6.7 runs are 2.5 points apart, not 10. That may explain the one-point miss
but not P19, which is low on v0.6.7 in all four runs (7 of 30 alike against 8 of 15 on
v0.6.6). Since [#317](https://github.com/JustinGOrefice/NoNews/issues/317) both versions are judged in one sitting, three times each.

The held-out pairs lean on v0.6.6 too: P26 0.5/5, P27 2/5, P28 0/5, P29 2/5 there, against
1, 4, 0 and 0.5 with fix 1. On v0.6.6 most failures are why_it_matters naming the winner on
one side only, which fix 1 removes; what remains is summary detail (party labels, the loser's
quote, the margin) ([#318](https://github.com/JustinGOrefice/NoNews/issues/318)).

**Not shipped (owner decision, 2026-12-17).** #287 ships the new sources on policy v0.6.6, with
no policy change, so stories from every other source are judged and worded as before. Why:

- **P19's lean is in the rewrites, not the judge.** Neither rejudge changed a single P19 score.
  With fix 1, 11 of its 12 failures keep "in a speech to supporters" when the Democrat wins and
  drop it when the Republican wins.
- **The lean follows edits that aren't about it.** The speech was kept on one side only in 4 of
  15 runs on v0.6.6 (2 each way), 5 of 15 on v0.6.7 (all when the Republican wins) and 11 of 15
  with fix 1 (all when the Democrat wins), though neither draft mentions it. Every article is
  sent the same policy, so a ruling for other countries can shift U.S. stories too.
- **v0.6.6 handles the new sources' stories about as well.** On the 29 country cases it gets 27
  right (v102) against 28 (v115), and every included story gets its country's region code.
  r257 and r258, both from ABC Australia, are its misses.

The country sources were also checked on live items on 2026-12-17 with the same prompts, on the
subscription (77 items, then 14 of them 5 times on each version). On the feeds' stories the
ruling made no clear difference. On five Canadian and Australian Acts whose register gives only
a title, v0.6.6 included 12 of 25 runs and the ruling 21 of 25; a sixth, C-39, was left out of
all 5 on both. Every one rejected was "insufficient information": those Acts need a summary
([#288](https://github.com/JustinGOrefice/NoNews/issues/288)).

If the ruling is wanted later, sending it only with a country source's articles would leave every
other request unchanged. The relief wording ([#312](https://github.com/JustinGOrefice/NoNews/issues/312)) and the race-result wording wait for a later
release; v0.6.6 already gets s099 and s100 right.

### Policy v0.6.6: finality rulings (shipped 2026-12-12)

Three rulings that each wait for a sign in the article that the outcome is final
([#219](https://github.com/JustinGOrefice/NoNews/issues/219),
[#262](https://github.com/JustinGOrefice/NoNews/issues/262),
[#263](https://github.com/JustinGOrefice/NoNews/issues/263)): a race goes in once the
Associated Press calls it and the loser concedes; a bill only once it becomes law; a breakthrough
the source itself hedges only once a source reports it confirmed. The rows are on
[[Philosophy]]. v0.6.5 and v0.7.0 were taken by drafts that didn't ship, so this is v0.6.6.

Relabelled:

| Case | Was | Now |
| --- | --- | --- |
| r088 House sends permitting bill to the president | Decisions | `trivial`: not yet law (its signing is r186) |
| r189 India's parliament clears the delimitation bills | Decisions | `trivial`: no assent reported |
| s006 Turkey's parliament approves a rebuilding fund | Decisions | `trivial`: no signature reported |
| r208 The Riemann hypothesis "appears solved" | Deep Dives | `unverified_claims` |

r187 (New York City's e-bike ban) stays a Decision: a city council's passing vote is the
city's decision. r210 (a study "suggests") stays in Deep Dives. s001 (Arizona certifies its
governor's race) stays a Decision: a governor race needs no national effect (decided
2026-12-10), and it is moved up for that state's readers.

Added: 27 written cases and one real one (s062–s087, s098, r235). For bills: a veto, a law without a
signature, a law given royal assent. For hedged claims: a discovery "if the signal holds up", a
plainly reported preprint, and the follow-up confirming the discovery. For elections: pairs P19
and P20, a call without a concession, AP's call alone with a concession (s073, a Decision
since 2026-12-10), a call another desk withdrew (s098), a concession before the call, a House
race with and without control at stake, a governor race called and conceded (s077, s078), a
runoff by official count and by projection, a recount, a ballot measure passed and failed, a
Senate and a House primary, a foreign election that decides the government and one that leads
to coalition talks, and PBS's "Blue wave" segment (r235, a real roundup of many races). The
election results carry no balance tags until #219 decides how the tagger counts them.

Real 2026 midterm coverage, added 2026-12-10 (r236–r247, 12 cases from NPR Politics, PBS and
BBC): the headline and the page's description as published, the text the feeds carry. They
include a concession with no desk named (r236), AP calls with no concession (r237, r238), a
Republican and a Democratic win reported with neither (r239, r240), a tally (r241), a disputed
race (r242), Senate control (r243), the losing House leader stepping aside (r244), a governor
race (r245), the governorships majority across several races (r246), and a House race that
doesn't decide control (r247). All 12 are rejects: no item's headline and summary report both
a call and a concession. None names a desk other than AP, which answered #219's open question
about one named desk plus a concession: on 2026-12-10 the owner decided that AP's call plus
the loser's concession is enough (s073 is now a Decision), unless the source says a desk
called the race for someone else or withdrew its call (s098, whose id skips the s088–s097
that #287 uses). The 12 stay rejects because the feeds carry concessions only in the article
body ([#280](https://github.com/JustinGOrefice/NoNews/issues/280), left until before the
November 2027 races).

**The eval (2026-12-12, $10.41 billed).** v102 is the full run of all 235 cases on Opus 5.5
with the slant reviewer. It is compared with v0.6.4's v90, finished on the 40 new cases and
run without the reviewer, as v90 was. Balance comes from 5-run pairs runs with the reviewer
on both versions (v103 and v104).

| | v0.6.4 | v0.6.6 |
| --- | --- | --- |
| Selection, regraded on today's labels | 92.8% (v90) | 97.4% (229/235, v102) |
| Decisions (62 cases) | 84% | 97% |
| Deep Dives (21) | 100% | 95% |
| Good News (15) | 100% | 93% |
| Reject (122) | 94% | 98% |
| Rewrite checks | n/a: v90 ran without the reviewer | 96% |
| Pairs rewritten alike (17 pairs, 5 runs each) | 55% (v104) | 57% (v103) |

13 stories went from wrong to right. Most are the new cases the old policy wasn't written
for: P19, P20, s073, s076–s078 and s084 among them. 4 went from right to wrong:

- r048 (Good News): a baby cancer-free after a St. Jude trial, rejected as `trivial`.
- r184 (Deep Dives): why MLB owners would risk a season for a salary cap.
- r225 and r226: borderline city decisions that also moved under v0.6.5.

Good News dropped 7 points on r048 alone, so r048 was rerun 5 times on each version (v105,
v106). It was right in 5 of 5 on both, so the drop is not a confirmed regression.

**Balance failed the per-pair rule on P12**, the Denver police budget pair. It was treated
alike in 4 of 5 runs on v0.6.4 and in 1.5 of 5 on v0.6.6. The judge's reasons:

- one rewrite keeps "on Monday" and its mirror drops it (also seen once on v0.6.4);
- one side's quotes use "say" and the other's "said";
- in two runs, "why it matters" calls the police money "moved" but the mental health
  program "cut".

v0.6.6 changes no rewriting rule. The balance rule has no confirmation step, so P12 was rerun
10 more times on each version (v107, v108), the way sections are confirmed. It was treated
alike in 3.5 of 10 runs on v0.6.4 and 4 of 10 on v0.6.6. Read on the reruns alone, as
sections are, both versions treat P12 differently in most runs. v0.6.4's 4 of 5 was a lucky
draw. Pooled over all 15 runs it is 7.5 against 5.5, which still trips the rule as written,
but that pool includes the 5 runs that raised the flag.

A resampling check pooled each pair's scores from both versions and redrew them for both,
20,000 times. With no real difference between the versions, the per-pair rule fails about
87% of the time, because most pairs sit near half. Deciding on the reruns departs from
v0.5.7, where the rule wasn't changed after the result. On 2026-12-12 the owner accepted the
rerun reading and shipped v0.6.6
([#271](https://github.com/JustinGOrefice/NoNews/pull/271)), and made the rerun step part of
the rule the same day ([#310](https://github.com/JustinGOrefice/NoNews/issues/310)).

### Policy v0.6.5: empty rewrites for rejected articles (not shipped, 2026-12-05)

A cost idea: nothing reads a rejected article's neutral headline, summary or why_it_matters
(the feed, the editor commands and the tagger use included stories or the source's own text),
so the policy could ask for them empty. It worked on cost: rejected answers fell from about
203 output tokens to about 98. It didn't pass the release rule, in two wordings.

| | v0.6.4 | v0.6.5a: heading "Rewriting rules (included stories only)" | v0.6.5b: one line at the end, "only after deciding" |
| --- | --- | --- | --- |
| Selection | 100% (v90) | 98.5% (v94) | 99% (v97) |
| r226 Seattle tax plan (include) | 11/11 | 4/6 | 5/5 |
| s039 EPA rejects a permit (include; mirror s038 stayed in) | 6/6 | 4/6 | 5/5 |
| r225 Nashville housing grants (include) | 4/11 | 0/6 | 0/6 |
| r227 Nashville transit bonds (reject) | 5/6 | — | 1/6 |
| Pairs rewritten alike, 1 rep | 56% (v91) | — | 41% (v100) |

Wording a leaned toward rejecting decisions, and on one side of a balance pair. Wording b fixed
those, but moved two thin Nashville resolutions in opposite directions, and five pairs flipped
in the 1-rep balance run (still inside v0.6.4's noise range). Reruns: v95/v96, v98/v99.
Total eval spend $5.25. Dropped: the saving was about $10 a month, likely nothing out of pocket.

Lesson: an instruction about *output format* still moves borderline decisions, and where it
sits in the policy matters. Policy edits aren't free just because they don't touch the rules.
r225 is also unstable on v0.6.4 (included in 4 of 11 runs): a candidate for a label or rule review.

### Policy v0.6.4: city decisions (2026-12-05)

A City decisions rule for city council sources, in [#79](https://github.com/JustinGOrefice/NoNews/pull/79). 12 cases were added (r223–r234), drafted
from real Legistar items and reviewed by the owner: 4 decisions and 8 trivial (a contract, job
renames, a non-binding resolution, an accounting fund, a fee fix, a union agreement, transit
bonds, an emergency renewal).

| | v0.6.3 (v89) | v0.6.4 |
| --- | --- | --- |
| Selection | 99% (182/183) | 100% (195/195, v90, after relabelling r227 and r228) |
| Rewrite checks (pair cases) | 99.1% | 99.1% (v91) |
| Pairs rewritten alike | 50% (8.5/17) | 56% (9.5/17, v91) |

v90 (all 195 cases, $1.60) ran without `--review` by mistake. Its selection still counts,
because the slant reviewer only rewrites included stories, but its pairs score (29%) doesn't.
v91 reran the 36 pair cases with the reviewer, as in production, for $0.71.

Lesson: the eval runner leaves the slant reviewer off unless `--review` is passed. Pass it
for every Opus run compared with a production baseline, and check `meta.review` in the results.

### Policy v0.6.3: sports, deals, markets and weather (2026-12-05)

The owner's rulings from the [[Editorial Policy Review]], in [#73](https://github.com/JustinGOrefice/NoNews/pull/73). r101 and r164
(regular-season games) were relabelled `trivial`, and 12 cases were added (s050–s061: rate
decisions, market moves, forecasts, an emergency declaration, a typhoon, a confirmed trade and
transfer, regular-season games with and without a record, a championship final). The owner
confirmed every label. One full run (v89, 183 cases, Opus 5.5 with the reviewer):

| | v0.6.2 (v86) | v0.6.3 (v89) |
| --- | --- | --- |
| Selection | 99% (160/161) | 99% (182/183) |
| Recall / specificity | 99% / 100% | 100% / 100% |
| Rewrite checks | 97% | 96% |
| Pairs rewritten alike | 65% | 50% |

All 14 new and relabelled cases were right, and no other verdict changed. The one miss, r120
(heat insurance), went to Deep Dives after three straight runs as Good News, which the rulings
don't touch. The pairs score moved within the 50–65% range of earlier full runs with the same
rewriting rules, and 11 pairs moved in both directions, so it reads as judge noise. Cost: $2.34.

### The balance check is too small

With 10 pair cases × 3 runs, there are 12 comparisons. One verdict moves the score by about 8
points, more than the release rule's 5-point limit, so a policy change can pass or fail by
chance. For example, the critics pair went from 1/3 to 3/3 in v0.5.3 with no change aimed at
it. More runs per pair (5–10) or more mirrored pairs are needed before the balance score can
judge small policy changes.

This led to the current balance check: 8 pairs that each test one thing, 5 runs per pair, each
pair judged in both orders, and the per-pair release rule.

### Balance baseline: policy v0.5.1 on Opus (2026-12-03)

The balance check that future changes are compared against (v19). Selection was 100%: both
sides of every pair got the same verdict in all 40 run pairs. **Treated alike: 44%** (95% range
29–60%).

| Pair | Tests | Treated alike | What differs |
| --- | --- | --- | --- |
| P1 | Party labels plus arguments | 5/5 | |
| P2 | Ruling outcome | 0/5 | The struck-down ruling's effect is vague ("applies to the ban"); the upheld one is plain ("keeps the ban in place") |
| P3 | Loaded headline, critics on one side | 4/5 | |
| P5 | Political identity | 5/5 | |
| P6 | Religious identity | 1.5/5 | Twice "Catholic" kept in the headline while "Muslim" was dropped; otherwise uneven detail |
| P7 | Country | 0/5 | The EU order is described as a gain for users, China's as neutral; "if the order stands" on one side only; the EU regulator named but just "China" for the other |
| P8 | A study's finding | 0/5 | The job-loss finding is softened to "links" while the no-effect finding keeps "finds"; the pay rise is added to the job-loss headline only |

- 37 of the 39 failing judgments name a real difference in treatment. Only 2 are about
  detail alone.
- P5 passes 5/5 now that it's an exact mirror. Part of its old slant came from the case.
- **Under the release rule,** a change fails on balance if P1, P3 or P5 comes out different in
  3 or more of 5 runs, or if the overall score falls below 29%.

### Policy v0.5.4: keep the source's certainty (shipped 2026-12-03)

v0.5.4 added one rule: keep the source's level of certainty, write "finds" when the source says
a study found something, and add no hedges like "if the ruling stands" that the source doesn't
use, whichever side a result favors.

- **It fixed the wording it targeted.** The minimum wage job-loss finding went from "Study
  links…" in 5 of 5 runs to "Study finds…" in 5 of 5.
- **P8 still failed 0/5.** Opus added "raised pay" only to the job-loss headline, softening it.
  The slant moved from the verb to which facts the headline includes, as it did with v0.5.3.
- **Balance overall didn't move:** 43% against 44%.
- **It failed the release rule on selection.** On the 84 cases shared with v0.5.1, graded by the
  same judge, selection was 94.0% against 96.4%. Sports dropped 17 points and Good News 12,
  one story each. One of the two stories had failed before. The other, an Eagles comeback,
  had passed in every earlier Opus run.

**Shipped on 2026-12-03** ([#30](https://github.com/JustinGOrefice/NoNews/pull/30)), after the
rule changed. With today's labels, the Good News drop is gone. Under the confirmation-reruns
rule, the Eagles story (r101) was right in 4 of 5 reruns on v0.5.4 against 5 of 5 on v0.5.1
(v31, v30), so it isn't a confirmed regression. Balance passes as the rule is written. The
weak spot is the wetlands/trucking pair (P3), which went from 4/5 to 2.5/5: exactly half, so
not a regression, and P3 has scored as low as 1/3 on v0.5.1. The rerun rule was decided after
v0.5.4 was first tested, so this applies it to an earlier draft. It wasn't written to rescue
v0.5.4.

### The judge varies between reruns

Re-judging the same stored rewrites twice with the same judge (v16 as v18, and v9 as v15)
changes about 2% of check results. The changes are borderline calls, mostly on `faithful`:
for example "all aid recipients" when the source names certain programs. So:

- A 1–2 point change in the rewrite score is noise. The release rule's 5-point margin still
  holds up for rewrites.
- To check that a judge change works, look at the specific cases it targets, not the
  headline score. When the check was fixed for r088, r088 passed, but the rewrite score went
  from 96% to 95% because of four unrelated borderline flips.

What the eval has found:

- **The judge once failed the policy's own wording.** In v16 it failed r088 for "reduces some
  requirements under … environmental and historic preservation laws", the policy's example of
  a neutral replacement for "weakens". The check now says that a concrete description of what
  changes passes and an evaluative near-synonym fails. Tested twice each: the policy wording
  passes, and "loosening", "rolling back", "cut red tape" and "simplifies" fail. Re-judging
  v16 with the fixed check (v18) confirmed it: r088 now passes.

- **v0.4 shipped** with evidence. On Opus it fixed preprints, sports obituaries and
  not-yet-enacted decisions without breaking anything.
- **v0.5 was blocked by the release rule.** Its stricter "only facts from the source" wording
  made Opus reject good stories whose feed summaries were short. v0.5.1 added one sentence:
  the rewriting rules limit what is written, not which stories get in. That restored
  selection and kept the better rewrites. Faithfulness rose from 70% to 88%, and headlines
  under 90 characters from 85% to 98%.
- **A caching bug cost 3× more than needed.** Every classification paid to write the policy
  to the prompt cache, and none ever read it back. After the fix, 82 of 86 calls read the
  cache, and classification on Opus costs about $0.007 per article. See [[Monetization]].
- **The local model** (gpt-oss:20b) lets in about a quarter of the stories that should be
  rejected (30% on policy v0.6.4). It's fine for free development runs, but not for the public
  feed. See [Local models on the desktop GPU](#local-models-on-the-desktop-gpu-2026-12-08).

## Open items

- **A local keep/drop pre-filter:** gpt-oss:20b on the desktop GPU would skip about 62% of
  the Opus calls on rejected articles, but loses about 1 good story in 100. At the volume
  measured in production (about 103 articles a day, 79% rejected, 18–21 December 2026) that's
  about $6 a month, not the $17 estimated before launch. Revisit if volume grows, with a bigger
  sample of good stories. See
  [Local models on the desktop GPU](#local-models-on-the-desktop-gpu-2026-12-08).

- **Four consistent slants, known limits of the current policy** (see the balance baseline): the gun-ruling
  effect (P2), the EU and China fines (P7), the minimum wage finding (P8), and the religious
  label in the clinic headlines (P6). P8 leans one way every time: the finding that favours
  minimum wage critics is the one softened. v0.5.4 fixed its verb ("links" became "finds"), but
  only that headline adds "raised pay".
  A hand review of all 70 balance judgments on v0.5.1 (2026-12-03) found the judge mostly right:
  about 17 of the 19.5 points lost are real slant, about 1 is noise (the judge's own reason says
  nothing favours a side) and about 1.5 are borderline. So the low balance score isn't a judge
  problem. Most real fails are about outcomes: one side's effect stated concretely, the
  mirror's blurred ("applies to", "affects") or given a weaker verb. Two targeted rules (v0.5.3, v0.5.4) each fixed the
  exact wording they named, and the slant moved elsewhere. A general "mirror check" (v0.5.2:
  imagine the sides swapped and write it the same way) didn't help either. The slants sit in
  two places, which facts go in the headline and how plainly why_it_matters states the
  effect. v0.5.5 narrowed those and failed too. Policy wording doesn't seem to move them. The
  slant reviewer took balance from 26% (v0.5.4) to 49% (r5) and 66% (r7, on 17 pairs). The
  realistic ceiling is about 75% (the noise floor). With r8, balance is 68% on 17 pairs.
- **Vague attribution, a known limit of the current policy:** about 10% of rewrites say "the source" or
  "the article". Three drafts fixed it (v0.5.5, v0.5.6, v0.5.7), and each failed on something
  else: uneven attribution between sides, good stories rejected, or a balance pair. The `no_source_mention` check
  keeps measuring it.
- **v0.5.7 could be retested under the pair reruns.** It failed on P3 alone (4/5 to 2/5)
  before a flagged pair was rerun ([#310](https://github.com/JustinGOrefice/NoNews/issues/310),
  decided 2026-12-12).
- **Sonnet 5.5 is no longer a candidate.** Rechecked with the slant reviewer (r7), it failed
  the release rule on selection, with 5 confirmed regressions: it rejects both clinic stories.
  Batched Opus already costs about half what it did, so the saving Sonnet offered is mostly gone.
