Triage (keep/drop pre-filter) with gpt-oss:20b on the RTX 4080 SUPER through Ollama. Prompt "policy" (the full policy 12e298e0d7bd plus "when in doubt, keep"), same as t1/t3. 195 cases (cases.jsonl at main f2f0e35), 1 rep, num_ctx 8192.

Result: 1/100 good stories wrongly dropped (r208, a deep dive, as unverified_claims), 59/95 rejects dropped (62%), 2 empty replies (kept by default). Every reject it kept was labelled trivial, which Claude still rejects.

Latency: the first 29 cases ran while another session's benchmark was reloading the same model with a different num_ctx, so their latencies are inflated; their verdicts are unaffected. On the other 166 cases: median 1.37 s, p90 5.73 s. The printed summary (median 1.28 s, p90 6.1 s) includes the 29.

Without num_ctx (Ollama's 4K default) gpt-oss ran out of room mid-reasoning and returned empty content (done_reason "length"); this run sets num_ctx to OllamaClassifier's 8192.
