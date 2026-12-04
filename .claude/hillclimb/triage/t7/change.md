t5's setup (Qwen3.5-4B on the NPU, prompt "policy", valid-reason rule) with thinking switched off by pre-filling the reply with an empty "<think>\n\n</think>\n\n" (--prefill-think, via Lemonade's /api/v1/chat/completions), --max-tokens 1500. 161 cases, 1 rep.

Why: all 8 of t5's errors were /no_think not holding (the model thought through its budget with no answer). Lemonade ignores `think` and enable_thinking; /no_think in both system and user messages still thought on r156. The pre-fill answered all 8 directly.

Result: 1/88 good stories wrongly dropped (r070, Knowable's "When scammers target seniors", as insufficient_information; its feed summary is a two-sentence teaser, and t6 dropped it the same way), 39/73 rejects dropped (53%), 0 errors, median 7.5 s (p90 7.7 s, max 8.2 s), 20 min in all.

Against t5: 20 cases changed, so the pre-fill shifts answers beyond the error cases. Rejects: 13 newly dropped (6 of t5's 7 errored ones: r012, r039, r156, s004, s005, r194; plus r006, r020, r041, r073, r152, r177, r180) and 5 no longer dropped (r037, r093, r105, s007, r176), net +8. Good stories: r070 newly dropped; r169 (a reject is also accepted there) now kept. Against Qwen3-4B (t4: 3 lost, 43 caught): fewer good stories lost, 4 fewer rejects caught, and no format errors. 29 rejects are caught by both.
