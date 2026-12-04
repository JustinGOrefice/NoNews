Qwen3.5-4B on the NPU, prompt "policy", valid-reason rule, --no-think (" /no_think" appended to the user message; Lemonade ignores `think`). 161 cases, 1 rep.

Result: 0/88 good stories wrongly dropped, 31/73 rejects dropped (42%), median 8.7 s (p90 12.1 s), 61 min in all. 8 errors: /no_think did not always hold, and the model thought through its default 1500-token budget with no answer, which counts as keep. Compared with Qwen3-4B (t4): safer (t4 lost 3) but saves fewer calls (t4 caught 43). Only 25 rejects are caught by both, so the two models drop partly different stories.
