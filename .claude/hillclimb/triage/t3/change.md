t1's prompt ("policy") with the valid-reason rule: a drop counts only when its reason is a real reject reason; anything else is kept (fail open). Qwen3-4B-Instruct-2507 on the NPU, 112 cases, 1 rep.

Result: 1/66 good stories wrongly dropped (r092, MLB lockout, as drama_conflict; the policy puts lockouts in sports), 25/46 rejects dropped (54%), 0 errors, median 6.6 s. Same replies as t1 (temperature 0 is deterministic here); only r101's "sports" drop is now kept. The rejects it lets through are mostly trivial (12 of 21), which Claude still rejects.
