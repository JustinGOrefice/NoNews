Held-out check of t9 (run 2026-12-05). No prompt change: t9's exact setup (Qwen3.5-4B-NPU, prompt "rulings", --prefill-think, --defer-thin, --max-tokens 1500) on articles it was not tuned on.

Data: 321 feed items fetched 2026-12-05 from all 15 sources, minus anything whose title is already in cases.jsonl (63). 318 unique articles (3 appeared in two feeds; counted once, first occurrence). Reference: the production Claude classifier (claude-opus-5-5, review on, no batch) on every NPU drop plus a random 60 of the NPU's keeps (seed 61). 180 Claude calls, $1.27 in all.

Result:
- Good stories wrongly dropped: 0 of 118 drops. Claude rejected every article the NPU dropped.
- Rejects caught: about 48% (95% range 44-54%). 38 of the 60 sampled keeps were Claude rejects, which puts about 127 rejects among the 200 keeps (range 101-149).
  On the 161-case set t9 caught 62%, so part of that gain was fit to the set, as feared.
- The NPU dropped 37% of all articles, so it would cut about that share of Claude calls.
- Missed rejects in the sample: 16 trivial, 15 insufficient_information (--defer-thin keeps 7 of those on purpose; the NPU answered keep on the other 8), 2 drama_conflict, 2 crime_or_tragedy_spectacle, 2 opinion, 1 sensational.
- 0 unusable replies, median 8.3 s.
- By Claude's verdicts, about 77% of fresh feed articles are rejects (range 69-84%).
- Claude cost per article was $0.007 with the policy prompt cached (calls ran 4 at a time), against the earlier rough guess of a few cents. One cold call cost $0.03.

Files: fresh.jsonl (articles), npu.jsonl (NPU replies), claude.jsonl (Claude verdicts), review.md (the sampled keeps Claude rejected; there were no lost stories to review). Scripts ran from backend/: count_fresh.py, run_npu.py, run_claude.py, analyze.py.
