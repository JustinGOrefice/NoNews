Short rejected answers (#124, #117): Claude Opus 5.5, policy v0.6.9 (as v138), effort low, single calls, no reviewer, no judge.

The classify request carries one stop sequence per reject reason, so a rejected article's answer ends right after its reason. Everything else in the request is unchanged. Compared with v138-v069full on selection (compare.py, 2026-12-21): 97.5% -> 97.5% overall, no section down more than 1 point, passes with no reruns.

- All 137 rejected answers stopped at their reason ("stop_sequence"), and none was asked again. Their output fell from 206 tokens (v138) to 102; thinking still counts as output. The 142 included answers ran to their end as before.
- Classifier spend: $1.96. v138 cost $3.46, but it ran the reviewer.
- The reviewer and the judge were off: neither changes a selection. Rewrites weren't judged.
