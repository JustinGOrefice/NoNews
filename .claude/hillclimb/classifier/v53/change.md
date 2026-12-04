Variant v53 (first run as v42, renamed after main took v42–v52).

Qwen3-4B-Instruct-2507 on the laptop's AMD XDNA2 NPU (Lemonade Server 2026.49.0, `ryzenai-llm:npu` v1.9.0), through the unchanged `OllamaClassifier` (Lemonade serves Ollama's /api/chat). Policy v0.5.8 (b9961fbca9fa), no reviewer, all 106 cases, 1 rep, no judge. Free.

Result: selection 75.5% vs Opus 99.1% (v36). include_ok 83.0%, category_ok 83.3% (n=48), reason_ok 37.1%. 11 false rejects, 6 false includes, 8 wrong sections (mostly deep_dives labeled decisions or good_news). 6/106 format failures: the model invented enum values (e.g. category "drama_conflict"), because Lemonade's format=json is not schema-constrained. Median 15.0 s per article (p90 19.2 s), 24.6 min in all, vs Opus 3.5 s.

Larger NPU models did not load on this 32 GB laptop: gpt-oss-20b-NPU and Phi-4-NPU fail in ryzenai-server with "Not enough video memory" (0xc01e0100).
