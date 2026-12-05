t8's setup (Qwen3.5-4B on the NPU, valid-reason rule, --prefill-think, --defer-thin, --max-tokens 1500) with prompt "rulings": "policy" plus one paragraph naming the policy's own hard-case rulings (not yet decided, corrections, internal appointments and retirements, minor deaths, roundups, non-result sports items) as clear drops. It adds no new rule. 161 cases on the owner-reviewed labels, 1 rep.

Result: 0/89 good stories wrongly dropped, 45/72 rejects dropped (62%), 0 errors, median 7.6 s (p90 7.8 s). All 39 decisions kept: the wording did not make it mistake final rules for proposals.

Against t8 (34 caught): 14 newly caught (r025, r026, r039, r041, r083, r091, r093, r143, s007, s011, r172, r176, r179, r201), 3 no longer caught (r006, s005 now answered keep; r180 dropped as insufficient_information, which --defer-thin keeps). 2 more were dropped with "corrections", not a reject reason, so the valid-reason rule kept them. Beats Qwen3-4B (t4: 3 lost, 43 caught) on both counts.

Caveat: the paragraph was written after looking at t8's misses on this same set, so the gain is partly fit to it. It needs a check on fresh, unseen articles before it means much.
