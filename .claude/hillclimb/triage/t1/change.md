Triage (keep/drop pre-filter) with Qwen3-4B-Instruct-2507 on the AMD NPU via Lemonade. Prompt "policy": the full editorial policy v0.5.8 plus a first-pass task that says "when in doubt, keep" and asks for only {"keep", "reason"}. 112 cases (cases.jsonl as of main c736026), 1 rep.

Result: 2/66 good stories wrongly dropped (r092 MLB lockout as drama_conflict; r101 Eagles comeback with reason "sports"), 27/46 rejects dropped, median 7.2 s. Recorded before the valid-reason rule: a drop with reason "sports" counted as a drop here. See t3.
