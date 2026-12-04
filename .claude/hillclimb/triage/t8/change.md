t7's setup (Qwen3.5-4B on the NPU, prompt "policy", valid-reason rule, --prefill-think, --max-tokens 1500) plus --defer-thin: a drop with reason insufficient_information is kept and left to the classifier, the same fail-open treatment as the valid-reason rule. Scored on the owner-reviewed labels (r182 is now sports, so 89 should be kept and 72 dropped).

Not rerun: the rows are t7's replies with the rule applied, because temperature 0 is deterministic on this server (t3 reproduced t1 exactly).

Result: 0/89 good stories wrongly dropped, 34/72 rejects dropped (47%), 0 errors, median 7.5 s. t7's 6 insufficient_information drops were r070 (the deep dive with a teaser summary, now kept) and 5 rejects the classifier still rejects (r039, r041, r119, r200, r201). The best zero-loss result so far: t5 lost none and caught 31; t4 (Qwen3-4B) catches 43 but loses 3.
