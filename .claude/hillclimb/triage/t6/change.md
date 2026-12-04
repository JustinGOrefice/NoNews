Qwen3.5-4B on the NPU, prompt "policy", valid-reason rule, reasoning allowed (no /no_think), --max-tokens 6000. 161 cases, 1 rep.

Result: 1/88 good stories wrongly dropped (r070, a deep dive, as insufficient_information), 20/73 rejects dropped (27%), median 6.4 s but p90 293 s, 3.5 h in all. The model reasoned at length on only 49 cases (over 60 s each); on the other 112 it answered directly. 8 errors, all on long reasoning runs: 2 server 500s at the relay's ~600 s mark, 6 replies whose last braces in the thinking were not valid JSON. All count as keep.

Worse than t5 (no reasoning) on every measure: it loses a good story, saves fewer calls (20 vs 31) and is far slower. Reasoning does not help this triage task. Of the three runs, Qwen3-4B (t4) catches the most rejects (43) and Qwen3.5-4B without reasoning (t5) is the only one that lost nothing.
