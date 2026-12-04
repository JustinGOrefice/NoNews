t3's setup (Qwen3-4B-Instruct-2507 on the NPU, prompt "policy", valid-reason rule) on the 161-case set: 49 new real cases r164–r212 (labels pending owner review). The first 112 rows are copied from t3, because temperature 0 is deterministic on this server; only the 49 new cases were run.

Result: 3/88 good stories wrongly dropped (r092 MLB lockout as drama_conflict; r186 signed permitting bill as partisan_framing; r188 Woolworths court ruling as drama_conflict), 43/73 rejects dropped (59%), 0 errors, median 6.8 s.
