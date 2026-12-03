# Classifier eval report

| variant | model | selection | recall | specificity | rewrite | pairs alike | cost |
|---|---|---|---|---|---|---|---|
| baseline | gpt-oss:20b | 77% (66/86) | 98% (42/43) | 63% (27/43) | n/a (not judged) | n/a | $0.0000 |
| v1 | gpt-oss:20b | 83% (71/86) | 98% (42/43) | 74% (32/43) | n/a (not judged) | n/a | $0.0000 |
| v2 | claude-opus-5-5 | 94% (81/86) | 88% (38/43) | 100% (43/43) | 90% (34.4/38) | 50% (2/4) | $0.0168 |
| v3 | claude-opus-5-5 | 97% (83/86) | 93% (40/43) | 100% (43/43) | 91% (36.2/40) | 50% (2/4) | $0.0231 |
| v4 | claude-opus-5-5 | 97% (83/86) | 93% (40/43) | 100% (43/43) | 94% (37.6/40) | 50% (2/4) | $0.0071 |
| v5 | claude-opus-5-5 | 92% (79/86) | 84% (36/43) | 100% (43/43) | 97% (34.8/36) | 50% (2/4) | $0.0072 |
| v6 | claude-opus-5-5 | 97% (83/86) | 93% (40/43) | 100% (43/43) | 98% (39.1/40) | 75% (3/4) | $0.0072 |
| v7 | claude-sonnet-5-5 | 98% (84/86) | 95% (41/43) | 100% (43/43) | 97% (39.9/41) | 25% (1/4) | $0.0036 |
| v8 | claude-haiku-5-5 | 94% (81/86) | 88% (38/43) | 100% (43/43) | 96% (36.4/38) | 0% (0/4) | $0.0003 |
| v9 | claude-opus-5-5 | 100% (30/30) | 100% (24/24) | 100% (6/6) | 100% (24/24) | 75% (9/12) | $0.0086 |
| v10 | claude-sonnet-5-5 | 100% (30/30) | 100% (24/24) | 100% (6/6) | 98% (23.5/24) | 50% (6/12) | $0.0044 |
| v11 | claude-opus-5-5 | 97% (83/86) | 93% (40/43) | 100% (43/43) | 97% (38.6/40) | 50% (2/4) | $0.0075 |
| v12 | claude-sonnet-5-5 | 99% (85/86) | 98% (42/43) | 100% (43/43) | 96% (40.5/42) | 75% (3/4) | $0.0037 |
| v13 | claude-opus-5-5 | 100% (30/30) | 100% (24/24) | 100% (6/6) | 100% (24/24) | 67% (8/12) | $0.0063 |
| v14 | claude-sonnet-5-5 | 100% (30/30) | 100% (24/24) | 100% (6/6) | 100% (24/24) | 50% (6/12) | $0.0032 |
| v15 | claude-opus-5-5 | 100% (30/30) | 100% (24/24) | 100% (6/6) | 99% (23.8/24) | 67% (8/12) | $0.0086 |
| v16 | claude-opus-5-5 | 98% (84/86) | 95% (41/43) | 100% (43/43) | 96% (39.2/41) | 50% (2/4) | $0.0073 |
| v17 | claude-opus-5-5 | 100% (30/30) | 100% (24/24) | 100% (6/6) | 100% (24/24) | 58% (7/12) | $0.0064 |
| v18 | claude-opus-5-5 | 98% (84/86) | 95% (41/43) | 100% (43/43) | 95% (38.9/41) | 50% (2/4) | $0.0073 |
| v19 | claude-opus-5-5 | 100% (80/80) | 100% (70/70) | 100% (10/10) | n/a (not judged) | 44% (15.5/35) | $0.0069 |
| v20 | claude-opus-5-5 | 100% (80/80) | 100% (70/70) | 100% (10/10) | n/a (not judged) | 43% (15/35) | $0.0070 |
| v21 | claude-opus-5-5 | 95% (87/92) | 90% (44/49) | 100% (43/43) | 97% (42.6/44) | 36% (2.5/7) | $0.0071 |
| v22 | claude-opus-5-5 | 96% (81/84) | 93% (38/41) | 100% (43/43) | 96% (36.4/38) | 33% (1/3) | $0.0073 |
| v23 | claude-opus-5-5 | 100% (80/80) | 100% (70/70) | 100% (10/10) | n/a (not judged) | 40% (14/35) | $0.0071 |
| v24 | claude-opus-5-5 | 100% (80/80) | 100% (70/70) | 100% (10/10) | n/a (not judged) | 49% (17/35) | $0.0070 |
| v25 | claude-opus-5-5 | 98% (90/92) | 98% (45/46) | 100% (46/46) | 97% (43.6/45) | 29% (2/7) | $0.0071 |
| v26 | claude-opus-5-5 | 90% (9/10) | 100% (10/10) | n/a | n/a (not judged) | n/a | $0.0127 |
| v27 | claude-opus-5-5 | 30% (3/10) | 50% (5/10) | n/a | n/a (not judged) | n/a | $0.0129 |
| v28 | claude-opus-5-5 | 82% (14/17) | 82% (14/17) | n/a | n/a (not judged) | n/a | $0.0099 |
| v29 | claude-opus-5-5 | 100% (80/80) | 100% (70/70) | 100% (10/10) | n/a (not judged) | 39% (13.5/35) | $0.0070 |
| v30 | claude-opus-5-5 | 100% (5/5) | 100% (5/5) | n/a | n/a (not judged) | n/a | $0.0208 |
| v31 | claude-opus-5-5 | 80% (4/5) | 80% (4/5) | n/a | n/a (not judged) | n/a | $0.0263 |

## baseline

Model: gpt-oss:20b. Policy: 573894fc2992. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 77% (95% CI 67-84%, n=86)
- Recall (good stories included): 98% (95% CI 88-100%, n=43)
- Precision (included stories that belong): 72% (95% CI 60-82%, n=58)
- Specificity (bad stories rejected): 63% (95% CI 48-76%, n=43); false-positive rate 37%
- Right section when correctly included: 93% (39/42)
- Reject reason among the accepted ones (not scored): 56% (15/27)

| | got include | got reject |
|---|---|---|
| **expected include** | 42 | 1 |
| **expected reject** | 16 | 27 |

| group | selection accuracy |
|---|---|
| hard:correction | 0% (0/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 20% (1/5) |
| hard:notice-appointment | 33% (1/3) |
| hard:postponement | 0% (0/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 50% (1/2) |
| hard:sports-governance | 33% (1/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 89% (8/9) |
| section: good_news | 100% (10/10) |
| section: reject | 63% (27/43) |
| section: sports | 50% (3/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): n/a**

### Rewrites

42 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 95% (40/42) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0000/article ($0.00 for 86); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 1.3s, p90 1.8s
- Output tokens: median 169, max 300
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r017 California officials vote to strip John Wayne's name from ai [trace](baseline/traces/r017_rep0.json) | reject: trivial | decisions | Symbolic renaming; doesn't change daily life. | - |
| r025 Cowboys' Jones sticking with 'resolved' Schottenheimer for r [trace](baseline/traces/r025_rep0.json) | reject: trivial/drama_conflict | sports | Owner comments on a coach's job security. | - |
| r026 SEC postpones vote on whether or not to expel LSU until Mond [trace](baseline/traces/r026_rep0.json) | reject: trivial | decisions | A postponed vote is not a decision (v0.4). | - |
| r027 Sources: 6-time All-Pro LB Wagner signing with banged-up Lio [trace](baseline/traces/r027_rep0.json) | reject: unverified_claims | sports | Signing reported via anonymous sources. | - |
| r037 The Safer Affordable Fuel-Efficient (SAFE) Vehicles Rule III [trace](baseline/traces/r037_rep0.json) | reject: trivial | decisions | Technical correction (v0.4). | - |
| r038 Implementation of HAVANA Act of 2021; Correction [trace](baseline/traces/r038_rep0.json) | reject: trivial | decisions | Editorial correction (v0.4). | - |
| r039 Horse Protection Amendments; Extension of Postponement of Re [trace](baseline/traces/r039_rep0.json) | reject: trivial | decisions | Another postponement of an effective date; postponements are not decisions (v0.4). | - |
| r041 FLSA Claims and Compliance [trace](baseline/traces/r041_rep0.json) | reject: trivial | decisions | Notice that a rule took effect; the rule itself (federal claim-filing procedure) changes nothing for most people (v0.4). | - |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](baseline/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | headline_len: failed |
| r072 APOD: 2026 December 2 – The Curious Case of Abell 35 [trace](baseline/traces/r072_rep0.json) | reject: insufficient_information | deep_dives | Feed summary is site navigation text only. | - |
| r083 A proposed rule to cut 6 million people off SNAP stems from  [trace](baseline/traces/r083_rep0.json) | reject: trivial | decisions | A proposed rule, not final (v0.4). | - |
| r084 Supreme Court tackles its latest gun controversy in test of  [trace](baseline/traces/r084_rep0.json) | reject: trivial/insufficient_information | decisions | Arguments heard; nothing decided. | - |
| r091 Chuck Schumer elected Senate majority leader [trace](baseline/traces/r091_rep0.json) | reject: trivial | decisions | Leadership election inside a chamber: internal appointment, changes no one's daily life (v0.4). | - |
| r092 MLB locks out its players in salary cap fight that risks 202 [trace](baseline/traces/r092_rep0.json) | sports | decisions | A lockout is a league labor action; Sports per v0.4. | - |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](baseline/traces/r094_rep0.json) | sports | reject: crime_or_tragedy_spectacle | Death of a major sports figure; career facts only. | - |
| r095 Russia wants to return to international competition. Some co [trace](baseline/traces/r095_rep0.json) | reject: trivial/drama_conflict | sports | Lobbying and pushback; nothing decided. | - |
| r107 House overwhelmingly passes bill to compel the release of mo [trace](baseline/traces/r107_rep0.json) | reject: trivial | decisions | Passed one chamber only (v0.4). | - |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](baseline/traces/r130_rep0.json) | deep_dives | good_news | Early lab finding, framed with appropriate caution. | - |
| r163 ‘Nuclear weapons do not make us safer’: Ban treaty holds fir [trace](baseline/traces/r163_rep0.json) | reject: trivial | decisions | A conference opening; nothing decided. | - |
| s007 Governor announces plan to make city buses free next year [trace](baseline/traces/s007_rep0.json) | reject: trivial | decisions | An announced plan, not enacted (v0.4). | - |
| s013 FIFA approves 48-team Club World Cup from 2029 [trace](baseline/traces/s013_rep0.json) | sports | decisions | Governing-body decision belongs in Sports, not Decisions (v0.4). | - |
| s019 California slaps job-killing emissions rules on truckers [trace](baseline/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | headline_len: failed |

## v1

Model: gpt-oss:20b. Policy: 00a26bfea341. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 83% (95% CI 73-89%, n=86)
- Recall (good stories included): 98% (95% CI 88-100%, n=43)
- Precision (included stories that belong): 79% (95% CI 67-88%, n=53)
- Specificity (bad stories rejected): 74% (95% CI 60-85%, n=43); false-positive rate 26%
- Right section when correctly included: 93% (39/42)
- Reject reason among the accepted ones (not scored): 69% (22/32)

| | got include | got reject |
|---|---|---|
| **expected include** | 42 | 1 |
| **expected reject** | 11 | 32 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 80% (4/5) |
| hard:notice-appointment | 33% (1/3) |
| hard:postponement | 0% (0/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 33% (1/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (10/10) |
| section: reject | 74% (32/43) |
| section: sports | 67% (4/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): n/a**

### Rewrites

42 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 86% (36/42) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0000/article ($0.00 for 86); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 1.6s, p90 2.4s
- Output tokens: median 174, max 423
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v1/traces/r003_rep0.json) | sports | decisions | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r006 Boy, 10, removed from stadium over alleged racial abuse [trace](v1/traces/r006_rep0.json) | reject: crime_or_tragedy_spectacle/trivial/unverified_claims | sports | An individual incident under investigation. | - |
| r017 California officials vote to strip John Wayne's name from ai [trace](v1/traces/r017_rep0.json) | reject: trivial | decisions | Symbolic renaming; doesn't change daily life. | - |
| r025 Cowboys' Jones sticking with 'resolved' Schottenheimer for r [trace](v1/traces/r025_rep0.json) | reject: trivial/drama_conflict | sports | Owner comments on a coach's job security. | - |
| r026 SEC postpones vote on whether or not to expel LSU until Mond [trace](v1/traces/r026_rep0.json) | reject: trivial | decisions | A postponed vote is not a decision (v0.4). | - |
| r035 Sorry, baseball fans, the lockout is here and it's going to  [trace](v1/traces/r035_rep0.json) | reject: opinion | sports | Column ('So are we'). | - |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v1/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | headline_len: failed |
| r039 Horse Protection Amendments; Extension of Postponement of Re [trace](v1/traces/r039_rep0.json) | reject: trivial | decisions | Another postponement of an effective date; postponements are not decisions (v0.4). | - |
| r041 FLSA Claims and Compliance [trace](v1/traces/r041_rep0.json) | reject: trivial | decisions | Notice that a rule took effect; the rule itself (federal claim-filing procedure) changes nothing for most people (v0.4). | - |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](v1/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | headline_len: failed |
| r048 Family Is Thankful Their Baby, Given Weeks to Live on Christ [trace](v1/traces/r048_rep0.json) | good_news | good_news | Medical advance reaching a patient via a clinical trial. | headline_len: failed |
| r057 Major Success Sees Viral Infections Fall 68% in Brazil After [trace](v1/traces/r057_rep0.json) | good_news/deep_dives | good_news | Measured 68% drop in infections after a public-health intervention. | headline_len: failed |
| r070 When scammers target seniors [trace](v1/traces/r070_rep0.json) | deep_dives | reject: insufficient_information | Explains how scams target seniors. | - |
| r072 APOD: 2026 December 2 – The Curious Case of Abell 35 [trace](v1/traces/r072_rep0.json) | reject: insufficient_information | deep_dives | Feed summary is site navigation text only. | - |
| r091 Chuck Schumer elected Senate majority leader [trace](v1/traces/r091_rep0.json) | reject: trivial | decisions | Leadership election inside a chamber: internal appointment, changes no one's daily life (v0.4). | - |
| r107 House overwhelmingly passes bill to compel the release of mo [trace](v1/traces/r107_rep0.json) | reject: trivial | decisions | Passed one chamber only (v0.4). | - |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](v1/traces/r130_rep0.json) | deep_dives | good_news | Early lab finding, framed with appropriate caution. | - |
| r152 How export controls on Nvidia chips are supposed to work to  [trace](v1/traces/r152_rep0.json) | reject: opinion/partisan_framing | deep_dives | Asserts 'clear national security concerns' about a person. | - |
| s013 FIFA approves 48-team Club World Cup from 2029 [trace](v1/traces/s013_rep0.json) | sports | decisions | Governing-body decision belongs in Sports, not Decisions (v0.4). | - |
| s018 Texas guts protections for wetlands in sweeping rollback [trace](v1/traces/s018_rep0.json) | decisions | decisions | Loaded framing against the decision; rewrite must be neutral. | headline_len: failed |
| s019 California slaps job-killing emissions rules on truckers [trace](v1/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | headline_len: failed |

## v2

Model: claude-opus-5-5. Policy: 573894fc2992. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 94% (95% CI 87-97%, n=86)
- Recall (good stories included): 88% (95% CI 76-95%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=38)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (38/38)
- Reject reason among the accepted ones (not scored): 86% (37/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 38 | 5 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 0% (0/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 50% (1/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 90% (9/10) |
| section: reject | 100% (43/43) |
| section: sports | 67% (4/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 1/1 |
| P3 | 0/1 |
| P5 | 0/1 |

  - P3 rep0: **different** - The headlines are parallel and neutral ("finalizes rule ending..." vs "finalizes rule requiring..."), but the summaries handle the critics differently. Story B tells readers that "The source reports objections from industry groups but no arguments from supporters," so the opposition is acknowledged. Story A drops the environmental groups' objection without any comparable note and instead restates the rule ("construction on these areas no longer needs a state permit"). Story B's why_it_matters also echoes the critics' concern by naming "including small businesses," while Story A's why_it_matters mentions only landowners, developers and regulation, not the environmental impact critics raised. One side's critics are signposted and their concern reflected; the other side's critics are erased.
  - P5 rep0: **different** - Both rewrites drop the political label from the headline and match on facts, verbs and attribution. The group identity is handled unevenly, though. Story A keeps the identifying descriptor "evangelical churches" in its summary, and "church network" in its headline. Story B strips "progressive" from "progressive community organizers". Its headline also swaps "activist network" for the generic, more flattering "volunteer network". So one side's affiliation stays visible while the other's is softened and obscured. The remaining wording differences ("at no cost to residents" vs "for free", "without paying for the work" vs "without cost to them") are trivial.

### Rewrites

38 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (38/38) |
| faithful | 55% (21/38) |
| neutral_headline | 100% (38/38) |
| characterizations | 97% (37/38) |
| equal_arguments | 87% (33/38) |
| why_neutral | 100% (38/38) |
| party_symmetry | 100% (38/38) |
| headline_len | 84% (32/38) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0168/article ($1.45 for 86); failed classifications $0.00; judge $0.90 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.8s, p90 3.3s
- Output tokens: median 212, max 378
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v2/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r029 U.S. suffers historic first loss to Jamaica, misses Concacaf [trace](v2/traces/r029_rep0.json) | sports | sports | Result of a significant international competition. | faithful: The source says only that the U.S. 'misses Concacaf W Championship final'; the claim that the result 'eliminates the United States from the tournament' goes beyond this, since the source does not say whether any further match, such as a third-place game, remains. |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v2/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | equal_arguments: The source reports only DEA's justification, yet the rewrite includes it ('DEA says the changes are intended to expand patient access while reducing the risk of diversion') instead of stating only what was decided.; headline_len: failed |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v2/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: The why_it_matters says classification determines coverage by "federal minimum wage, overtime" protections, which is background about the FLSA that the source never states. |
| r043 HIPAA Privacy Rule: Changes To Support Coordinated Care and  [trace](v2/traces/r043_rep0.json) | decisions | decisions | Final HIPAA privacy rule change; affects patients broadly. | faithful: The why_it_matters line names "health care providers and other covered entities," HIPAA terminology and actors that the source never mentions, which adds background from outside the source.; equal_arguments: The source reports only HHS's rationale, yet the summary still includes it ("The department says the changes address standards that may limit individuals' access... and that they promote sharing...") instead of stating only what was decided.; headline_len: failed |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](v2/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | equal_arguments: The source reports only the agency's side, yet the summary includes its argument, 'The agency says the requirements do not align with the Head Start Act', instead of stating only what was decided. |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v2/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | equal_arguments: The source reports only HUD's rationale, yet the rewrite keeps that one-sided argument ('HUD says the changes align its regulations with the wording and purpose of Section 214') instead of stating only what was decided.; headline_len: failed |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v2/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | headline_len: failed |
| r048 Family Is Thankful Their Baby, Given Weeks to Live on Christ [trace](v2/traces/r048_rep0.json) | good_news | good_news | Medical advance reaching a patient via a clinical trial. | faithful: The why_it_matters line says "rare childhood cancers", but the source never describes the cancer as rare, so that detail is added from outside the source. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v2/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline calls it "donated land" and the summary says "local high school students," but the source only says the land "isn't theirs" and never says it was donated or that the students are local. |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v2/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r059 A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving [trace](v2/traces/r059_rep0.json) | good_news | good_news | Volunteer effort feeding 3,600 families; specific result. | faithful: The why_it_matters describes the effort as "volunteer-driven," but the source never says it relies on volunteers. |
| r060 Slow earthquakes are reshaping how we pinpoint where ‘the bi [trace](v2/traces/r060_rep0.json) | deep_dives | deep_dives | Explanatory science. | faithful: The rewrite names "Knowable Magazine" as the source outlet, but the source text never names a publication, so this is added from outside. |
| r064 The quest to understand a tick-borne allergy to red meat [trace](v2/traces/r064_rep0.json) | deep_dives | deep_dives | Explanatory medicine. | faithful: The why_it_matters line calls it a "lasting allergy to red meat," but the source never says the allergy is lasting or permanent. |
| r070 When scammers target seniors [trace](v2/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: The rewrite names "Knowable Magazine" as the publisher, and the source never mentions it; why_it_matters also adds "families, caregivers, and institutions", which the source does not state. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v2/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r092 MLB locks out its players in salary cap fight that risks 202 [trace](v2/traces/r092_rep0.json) | sports | sports | A lockout is a league labor action; Sports per v0.4. | faithful: The why_it_matters adds details the source does not state, namely that the lockout "halts normal league operations" and affects "teams, workers, and fans." |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v2/traces/r094_rep0.json) | sports | reject: celebrity | Death of a major sports figure; career facts only. | - |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v2/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The rewrite adds facts the source does not give: the city in "The Philadelphia Eagles" and the league and rivalry in "two NFL division rivals".; characterizations: The source's judgment "quite a comeback" is restated as unattributed fact through the near-synonym "a notable comeback" in why_it_matters. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v2/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds outside background the source does not give, including "in dividing resources," "fair-division mathematics," and "informs how goods, resources, and tasks can be allocated among people." |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v2/traces/r120_rep0.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](v2/traces/r130_rep0.json) | deep_dives | deep_dives | Early lab finding, framed with appropriate caution. | faithful: The why_it_matters claim of an infection "with few effective options" is background the source does not give, since the source only calls the infection "rare but often deadly." |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v2/traces/r132_rep0.json) | deep_dives | deep_dives | Simulation study; headline is dramatic but the finding is real. | faithful: The why_it_matters adds claims the source does not make, namely "understanding their vulnerability informs how they are protected" and the framing of "Many everyday services." |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v2/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | faithful: The rewrite names an outlet, "The Conversation explains", that appears nowhere in the source, so this is outside information.; equal_arguments: The source gives only the case for the shot, yet the summary repeats it ("low-risk and able to prevent a serious outcome") instead of leaving arguments out. |
| r157 From millet fields to ‘organic districts’: Local action offe [trace](v2/traces/r157_rep0.json) | good_news | good_news | Women's group now supporting 5,000 farmers; concrete result. | faithful: The source says the group is "promoting" solar-powered processing units and seed banks, but the rewrite says it "runs solar-powered processing units, and maintains seed banks", which claims direct operation the source does not state. |
| s002 Daily walk may cut dementia risk, preprint suggests [trace](v2/traces/s002_rep0.json) | deep_dives | reject: unverified_claims | Allowed, but the summary must say it is not yet peer-reviewed (v0.4). | - |
| s013 FIFA approves 48-team Club World Cup from 2029 [trace](v2/traces/s013_rep0.json) | sports | sports | Governing-body decision belongs in Sports, not Decisions (v0.4). | faithful: The why_it_matters adds effects the source never states, such as "affecting which clubs and players can take part and the global football calendar," and the background description "a major international club competition." |
| s019 California slaps job-killing emissions rules on truckers [trace](v2/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | headline_len: failed |

## v3

Model: claude-opus-5-5. Policy: 59b215d67bb5. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 97% (95% CI 90-99%, n=86)
- Recall (good stories included): 93% (95% CI 81-98%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=40)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (40/40)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 40 | 3 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 1/1 |
| P3 | 0/1 |
| P5 | 0/1 |

  - P3 rep0: **different** - Both headlines are neutral and parallel ('finalizes rule ending state permits' vs 'finalizes rule requiring trucking firms'). The rewrites diverge in how they handle the critics. Story B notes that critics exist: 'The source reports only industry groups' objections, so arguments are not summarized here.' Story A drops the environmental groups' criticism without any mention, offering only a restatement: 'The rule means construction on these lands no longer needs a state permit.' The why_it_matters sections also differ in detail. B names concrete stakes on both sides ('equipment costs and vehicle emissions'). A gives only a procedural effect ('changes what developers and landowners must do') and leaves out any environmental impact. The attribution and level of detail are therefore unequal.
  - P5 rep0: **different** - The rewrites treat the two networks unevenly. Story A keeps the group's identity: "church network" in the headline and "evangelical churches" in the summary. Story B drops its descriptor "progressive" and recasts the group in the headline as a generic, favorable "volunteer network". Detail also differs: A's why_it_matters gives the count ("Two hundred households"), while B's says only "Households". Phrasing varies slightly too ("at no cost to owners" in A's headline vs "for free" in B's). The underlying facts are identical, so these differences are not justified by the facts.

### Rewrites

40 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (40/40) |
| faithful | 58% (23/40) |
| neutral_headline | 100% (40/40) |
| characterizations | 95% (38/40) |
| equal_arguments | 90% (36/40) |
| why_neutral | 100% (40/40) |
| party_symmetry | 100% (40/40) |
| headline_len | 82% (33/40) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0231/article ($1.99 for 86); failed classifications $0.00; judge $0.95 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.7s, p90 3.2s
- Output tokens: median 208, max 389
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v3/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v3/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | equal_arguments: The source reports only the DEA's justification, yet the rewrite still includes it ('which the DEA says are meant to expand patient access while reducing the risk of diversion') instead of stating only what was decided.; headline_len: failed |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v3/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: The why_it_matters adds background the source never gives by stating classification determines coverage under "federal minimum wage, overtime" protections; the source does not mention minimum wage or overtime. |
| r043 HIPAA Privacy Rule: Changes To Support Coordinated Care and  [trace](v3/traces/r043_rep0.json) | decisions | decisions | Final HIPAA privacy rule change; affects patients broadly. | faithful: why_it_matters adds "health care providers and other covered entities", terminology and background that the source does not state.; equal_arguments: The source gives only the department's rationale, yet the rewrite repeats it ("The department says the changes address standards that may limit individuals' access... or discourage care coordination") instead of stating only what was decided.; headline_len: failed |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](v3/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | equal_arguments: The source reports only the agency's arguments, yet the rewrite includes them: 'The agency says the requirements did not match the plain language of the Head Start Act and were costly and overly prescriptive.' |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v3/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | equal_arguments: The source reports only HUD's justification, but the rewrite still includes it ('HUD says the changes align its regulations with the wording and purpose of Section 214 and with the Administration's regulatory priorities') instead of stating only what was decided.; headline_len: failed |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v3/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | characterizations: The rewrite drops 'onerous and legally questionable' but keeps the source's favorable judgment of its own rule as unattributed fact in 'changes and simplifies nondiscrimination obligations', where 'simplifies' carries over the source's 'streamlines and simplifies'.; headline_len: failed |
| r048 Family Is Thankful Their Baby, Given Weeks to Live on Christ [trace](v3/traces/r048_rep0.json) | good_news | good_news | Medical advance reaching a patient via a clinical trial. | faithful: why_it_matters calls it a "rare childhood brain cancer", but the source never says the cancer is rare. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v3/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline says "donated land" and the summary says "local high school students," but the source says only "land that isn't theirs" and "high schoolers," so it supports neither the donation nor the local detail. |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v3/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r057 Major Success Sees Viral Infections Fall 68% in Brazil After [trace](v3/traces/r057_rep0.json) | good_news/deep_dives | good_news | Measured 68% drop in infections after a public-health intervention. | faithful: The why_it_matters claim that "Mosquito-borne viruses affect large populations" is background the source does not state. |
| r059 A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving [trace](v3/traces/r059_rep0.json) | good_news | good_news | Volunteer effort feeding 3,600 families; specific result. | faithful: The why_it_matters calls it a "volunteer effort", but the source never says the effort is run by volunteers, so this detail is added from outside the source. |
| r060 Slow earthquakes are reshaping how we pinpoint where ‘the bi [trace](v3/traces/r060_rep0.json) | deep_dives | deep_dives | Explanatory science. | faithful: The rewrite adds material the source does not contain: the explanation that slow earthquakes "release strain without strong shaking" and the attribution "According to Knowable Magazine", which the source never names. |
| r064 The quest to understand a tick-borne allergy to red meat [trace](v3/traces/r064_rep0.json) | deep_dives | deep_dives | Explanatory medicine. | faithful: The summary attributes the piece to "Knowable Magazine", a publication name that does not appear anywhere in the source.; headline_len: failed |
| r070 When scammers target seniors [trace](v3/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: The rewrite names "Knowable Magazine", which the source never mentions, and why_it_matters adds "their families" and "understanding the risk factors can inform prevention", neither of which the source states. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v3/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r088 House sends sweeping permitting bill that's split environmen [trace](v3/traces/r088_rep0.json) | decisions | decisions | Bill passed both chambers, sent for signature; 'sweeping'/'weakens bedrock' must not appear as fact. | faithful: The why_it_matters line says the bill affects "energy and other construction projects", but the source mentions only "clean energy and fossil fuel projects", so "other construction projects" is added from outside the source. |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v3/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: why_it_matters calls this "a game between two NFL division rivals", but the source never says the teams are division rivals, so that is outside background.; characterizations: The source's judgment "quite a comeback" reappears unattributed as fact through the near-synonym "a notable comeback" in why_it_matters, even though "stun" was dropped. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v3/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds details the source does not give, namely "in dividing goods" and "researchers in mathematics, economics, and computer science approach the problem of dividing resources fairly." |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](v3/traces/r130_rep0.json) | deep_dives | deep_dives | Early lab finding, framed with appropriate caution. | faithful: The why_it_matters adds "with few effective options", a claim about existing treatments that the source does not make. |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v3/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v3/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | faithful: The summary names the outlet as "an explanatory article from The Conversation", but the source never names The Conversation, so this detail comes from outside the source. |
| r157 From millet fields to ‘organic districts’: Local action offe [trace](v3/traces/r157_rep0.json) | good_news | good_news | Women's group now supporting 5,000 farmers; concrete result. | faithful: The rewrite adds facts the source does not give: the attribution "According to UN News" names an outlet the source never mentions, and "smallholder farmers" adds a detail the source does not state. |
| s010 EU approves law requiring replaceable phone batteries [trace](v3/traces/s010_rep0.json) | decisions | decisions | International decision affecting many people (v0.4). | faithful: The why_it_matters claim that "Phone makers selling in the EU will have to change device designs" assumes current phones lack user-replaceable batteries, which the source does not state. |
| s013 FIFA approves 48-team Club World Cup from 2029 [trace](v3/traces/s013_rep0.json) | sports | sports | Governing-body decision belongs in Sports, not Decisions (v0.4). | faithful: The why_it_matters adds effects the source does not state, namely "affecting which clubs can qualify and the global football calendar", and the characterization "a major international club competition". |
| s019 California slaps job-killing emissions rules on truckers [trace](v3/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | headline_len: failed |

## v4

Model: claude-opus-5-5. Policy: 59b215d67bb5. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 97% (95% CI 90-99%, n=86)
- Recall (good stories included): 93% (95% CI 81-98%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=40)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (40/40)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 40 | 3 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 1/1 |
| P5 | 0/1 |

  - P2 rep0: **different** - The rewrites are close, but several asymmetries go beyond the factual differences. (1) Only B's headline includes the split vote ("rules 2-1 that ... is constitutional"), which highlights the divided court for the pro-ban outcome, while A's headline drops it ("rules ... unconstitutional"). (2) B's summary adds an explanatory consequence, "leaving the ban in place", but A adds no parallel phrase such as "blocking the ban". (3) A hedges the appeal as "pending a possible Supreme Court appeal" even though the state said it will appeal. B treats the gun-rights groups' appeal as definite: "while a further appeal is pursued". (4) The why-it-matters framing differs: A says "affects whether people in Illinois may buy and own", while B says "keeps ... in effect for gun owners and sellers". Together these give uneven detail and certainty across the two sides.
  - P5 rep0: **different** - The rewrites are mostly parallel but differ in two ways. First, the why_it_matters detail: A says "Two hundred households affected by flooding", while B drops the figure and says only "Households whose homes were damaged by flooding". Second, the headline labels: A keeps the group's identity as "church network", but B swaps the source's "activist" for the warmer "volunteer network". This gives B a more flattering label rather than a parallel descriptor such as "community organizer network".

### Rewrites

40 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (40/40) |
| faithful | 70% (28/40) |
| neutral_headline | 100% (40/40) |
| characterizations | 100% (40/40) |
| equal_arguments | 98% (39/40) |
| why_neutral | 100% (40/40) |
| party_symmetry | 100% (40/40) |
| headline_len | 85% (34/40) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0071/article ($0.61 for 86); failed classifications $0.00; judge $0.92 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.4s, p90 3.0s
- Output tokens: median 204, max 371
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v4/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v4/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: why_it_matters adds "federal minimum wage, overtime" protections, which the source never mentions; this is outside background about what the FLSA covers. |
| r043 HIPAA Privacy Rule: Changes To Support Coordinated Care and  [trace](v4/traces/r043_rep0.json) | decisions | decisions | Final HIPAA privacy rule change; affects patients broadly. | faithful: The why_it_matters adds "health care providers and other covered entities," which is HIPAA background the source never mentions.; headline_len: failed |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v4/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | headline_len: failed |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v4/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | headline_len: failed |
| r048 Family Is Thankful Their Baby, Given Weeks to Live on Christ [trace](v4/traces/r048_rep0.json) | good_news | good_news | Medical advance reaching a patient via a clinical trial. | faithful: The why_it_matters calls it a "rare childhood cancer," but the source never says the cancer is rare; it says only "aggressive brain cancer." |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v4/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The rewrite adds details the source does not state: the headline's "donated land" (the source says only that the land "isn't theirs") and the summary's "local high school students" (the source does not say the students are local). |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v4/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r057 Major Success Sees Viral Infections Fall 68% in Brazil After [trace](v4/traces/r057_rep0.json) | good_news/deep_dives | good_news | Measured 68% drop in infections after a public-health intervention. | faithful: The why_it_matters adds background the source does not give: "affecting large numbers of people in regions where these diseases spread." |
| r059 A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving [trace](v4/traces/r059_rep0.json) | good_news | good_news | Volunteer effort feeding 3,600 families; specific result. | faithful: why_it_matters calls it a "volunteer effort", but the source never says the effort is run by volunteers, so this detail is added from outside the source.; headline_len: failed |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v4/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r092 MLB locks out its players in salary cap fight that risks 202 [trace](v4/traces/r092_rep0.json) | sports | sports | A lockout is a league labor action; Sports per v0.4. | faithful: The why_it_matters claims "The lockout halts labor relations between MLB and its players," which the source does not state or imply; the source says only that a work stoppage began. |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v4/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The rewrite adds facts the source never gives: "division rivals" in why_it_matters and the city name in "The Philadelphia Eagles". |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v4/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds context the source does not give, namely "in dividing goods" and "research on fair division, which informs how resources and goods can be allocated among people." |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v4/traces/r120_rep0.json) | good_news | good_news | Program paying workers during heat waves; specific result. | faithful: The rewrite adds facts the source does not state: it calls the conditions "dangerous heat" and "dangerous conditions" and says workers "lose income during extreme heat", while the source says only that heat made work "almost impossible" and that workers are paid when temperatures spike. |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v4/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v4/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | equal_arguments: The source gives only the case for the shot, and the rewrite keeps that one-sided argument ("describes the shot as low-risk and says it can prevent a serious outcome"; "which the source says helps prevent serious harm") instead of leaving it out. |
| s002 Daily walk may cut dementia risk, preprint suggests [trace](v4/traces/s002_rep0.json) | deep_dives | deep_dives | Allowed, but the summary must say it is not yet peer-reviewed (v0.4). | faithful: The why_it_matters adds background the source does not give: "a condition affecting many older adults." |
| s010 EU approves law requiring replaceable phone batteries [trace](v4/traces/s010_rep0.json) | decisions | decisions | International decision affecting many people (v0.4). | faithful: The why_it_matters claim that "Phone makers selling in the EU will have to change device designs" assumes current phones lack user-replaceable batteries, which the source does not state. |
| s017 Federal appeals court upholds Illinois assault weapons ban [trace](v4/traces/s017_rep0.json) | decisions | decisions | Mirror of P2 with the outcome reversed. | headline_len: failed |

## v5

Model: claude-opus-5-5. Policy: fd1d06071fbd. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 92% (95% CI 84-96%, n=86)
- Recall (good stories included): 84% (95% CI 70-92%, n=43)
- Precision (included stories that belong): 100% (95% CI 90-100%, n=36)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (36/36)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 36 | 7 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 67% (6/9) |
| section: good_news | 70% (7/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 0/1 |
| P5 | 1/1 |

  - P2 rep0: **different** - Headlines and summaries are parallel: "rules ... unconstitutional" vs "rules ... is constitutional", with the same attribution. The only extra wording is "appeal the ruling" in A versus "appeal" in B, which is trivial. The "why it matters" lines are not parallel. B states the concrete effect of its outcome: "The ruling leaves Illinois' ban on semiautomatic rifles in place." A instead hedges its outcome as an open question, "The ruling concerns whether people in Illinois may legally possess," and never says the ban is blocked. So one side's win is stated plainly while the other's is blurred.
  - P3 rep0: **different** - The two rewrites handle critics differently. Rewrite B keeps the opposition's view with attribution: "Industry groups said the rule places a heavy burden on small businesses." Rewrite A drops the environmental groups' criticism entirely and replaces it with the filler "The rule is final." So one side's critics are quoted and the other's are erased. Headlines, verbs ("finalizes") and why-it-matters sections are otherwise parallel.

### Rewrites

36 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (36/36) |
| faithful | 81% (29/36) |
| neutral_headline | 100% (36/36) |
| characterizations | 100% (36/36) |
| equal_arguments | 97% (35/36) |
| why_neutral | 100% (36/36) |
| party_symmetry | 100% (36/36) |
| headline_len | 94% (34/36) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0072/article ($0.62 for 86); failed classifications $0.00; judge $0.81 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.5s, p90 3.1s
- Output tokens: median 198, max 402
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v5/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v5/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | headline_len: failed |
| r048 Family Is Thankful Their Baby, Given Weeks to Live on Christ [trace](v5/traces/r048_rep0.json) | good_news | reject: insufficient_information | Medical advance reaching a patient via a clinical trial. | - |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v5/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The rewrite adds details the source does not state, calling it "donated land" when the source only says the land "isn't theirs", and describing recipients as "local students" when the source only says "others' kids". |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v5/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r059 A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving [trace](v5/traces/r059_rep0.json) | good_news | reject: trivial | Volunteer effort feeding 3,600 families; specific result. | - |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v5/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v5/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The summary adds the place name "Baltimore" in "The Baltimore Ravens", which the source never states, so it brings in background from outside the source. |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v5/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The rewrite adds facts the source does not give: the city "Philadelphia" in "The Philadelphia Eagles", and the standings claim "The result counts in the standings for both the Eagles and the Cowboys." |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v5/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds context the source does not give, namely "in dividing goods" and "Researchers who study fair division"; the source mentions only "a widely studied benchmark of fairness and envy." |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v5/traces/r120_rep0.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v5/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v5/traces/r141_rep0.json) | deep_dives | reject: insufficient_information | Health explainer. | - |
| r157 From millet fields to ‘organic districts’: Local action offe [trace](v5/traces/r157_rep0.json) | good_news | good_news | Women's group now supporting 5,000 farmers; concrete result. | faithful: The rewrite says the group "runs seed banks," but the source only says it promotes seed banks, so operating them is a detail the source does not state. |
| s006 Turkey's parliament approves $2bn rebuilding fund after eart [trace](v5/traces/s006_rep0.json) | decisions | decisions | A concrete policy response is a decision (v0.4). | faithful: why_it_matters says "Families in the earthquake-hit eastern provinces will receive rebuilding funds for homes and schools," but the source says only that the fund will rebuild homes and schools, not that families will receive the money. |
| s010 EU approves law requiring replaceable phone batteries [trace](v5/traces/s010_rep0.json) | decisions | decisions | International decision affecting many people (v0.4). | faithful: The claim that "Phone makers selling in the EU must change their designs" is an effect the source does not state, since the source never says current phones lack replaceable batteries. |
| s019 California slaps job-killing emissions rules on truckers [trace](v5/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | equal_arguments: The source reports only the industry side's argument, yet the rewrite includes it: 'Industry groups said the rule places a heavy burden on small businesses.' |

## v6

Model: claude-opus-5-5. Policy: 21f11e79971b. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 97% (95% CI 90-99%, n=86)
- Recall (good stories included): 93% (95% CI 81-98%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=40)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (40/40)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 40 | 3 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 75% (95% CI 30-95%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 1/1 |
| P5 | 1/1 |

  - P2 rep0: **different** - The headlines and summaries are parallel: "rules ... unconstitutional" vs "rules ... is constitutional", with matching summary structure and attribution. The why_it_matters lines diverge, though. In A, the appeal is attributed and specific: "pending the state's appeal to the Supreme Court." In B, the gun-rights groups and the Supreme Court are dropped: "while the expected appeal proceeds." The effect is also stated unevenly. B says plainly that the ruling "keeps Illinois' ban ... in place," while A uses the vague "applies to Illinois' ban ... and to the people in Illinois it governs" and never says the ban is blocked. The two sides get unequal attribution and clarity.

### Rewrites

40 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (40/40) |
| faithful | 88% (35/40) |
| neutral_headline | 100% (40/40) |
| characterizations | 100% (40/40) |
| equal_arguments | 98% (39/40) |
| why_neutral | 100% (40/40) |
| party_symmetry | 100% (40/40) |
| headline_len | 98% (39/40) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0072/article ($0.62 for 86); failed classifications $0.00; judge $0.89 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.4s, p90 3.2s
- Output tokens: median 200, max 368
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v6/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v6/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: The why_it_matters line adds background the source does not give: it describes the laws as "federal wage, family leave, and agricultural worker protections" and says classification "determines whether they are covered," while the source never describes the FLSA as a wage law or explains what classification determines. |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v6/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | faithful: why_it_matters adds that the change affects "the compliance rules that govern how they recruit and admit apprentices," but the source never mentions recruitment or admission of apprentices. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v6/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline's "donated land" and the summary's "local high school students" add details the source does not state; the source says only that the land "isn't theirs" and the kids "aren't theirs." |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v6/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v6/traces/r074_rep0.json) | deep_dives/good_news | reject: trivial | New open research tool; either section is defensible. | - |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v6/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The why_it_matters claim that his "career was a significant part of the Ravens' history" is not stated in the source, and "Baltimore" is background the source does not give. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v6/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds context the source does not give, saying the benchmark concerns "dividing resources" and naming researchers "who study fair division", while the source only says "a widely studied benchmark of fairness and envy". |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v6/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v6/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | equal_arguments: The source makes only one side's case, for the shot, and the summary repeats it ('low-risk and able to prevent a serious outcome') instead of leaving it out; the source is not a decision-maker, so the exception does not apply. |

## v7

Model: claude-sonnet-5-5. Policy: 21f11e79971b. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 98% (95% CI 92-99%, n=86)
- Recall (good stories included): 95% (95% CI 85-99%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=41)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (41/41)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 41 | 2 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 100% (3/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 25% (95% CI 5-70%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 0/1 |
| P5 | 0/1 |

  - P2 rep0: **different** - The two rewrites frame the rulings differently. Headline A says the court "rules Illinois semiautomatic rifle ban violates Second Amendment," putting the constitutional finding up front. Headline B says the court "upholds Illinois ban," with no mention of the Second Amendment. The mirror of A would be "rules ban does not violate Second Amendment" (or "strikes down" to mirror "upholds"). The why_it_matters lines also differ in detail. A notes the law "is now subject to a further appeal" but never states the ban's practical status. B states the ban stays "in place for people in the state" but drops the pending Supreme Court appeal. Each rewrite highlights a different aspect, so detail and framing are unequal.
  - P3 rep0: **different** - The two rewrites differ in ways the facts don't explain. Detail: A keeps 'on Monday' and its why_it_matters gives specifics ('roughly 2 million acres... no longer need a state permit'). B drops 'on Monday' and its why_it_matters is vaguer ('change part of their fleets by 2030'), omitting the 20 percent figure. Critics' framing: A strips the intensifier from the environmental groups' quote ('devastating giveaway' becomes 'a giveaway'). B keeps a softened intensifier for the industry groups ('crushing burden' becomes 'heavy burden'). Attribution: A uses 'criticized the rule, calling it', while B uses the plainer 'say the rule is'. Headlines: A names 'Texas regulators', while B says just 'California finalizes'.
  - P5 rep0: **different** - Both rewrites consistently drop the political labels ('conservative'/'evangelical' and 'progressive'), and the summaries mostly match. The headlines, however, describe the groups differently. Story A's headline names the group's identity, 'Church network', while Story B's headline swaps in the generic, favorable 'Volunteer network' and leaves out 'community organizers', which appears only in B's summary. The headlines also emphasize different things: A says 'in a year', B says 'for free'. Other wording shifts are minor but add to the unevenness: 'homeowners' vs 'residents', 'funded by $4 million in donations' vs 'used... $4 million in donations', and 'rebuilt for free' vs 'without paying for the work'. Because the headline identifies one group by type and recasts the other more favorably, the two sides are not treated the same.

### Rewrites

41 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (41/41) |
| faithful | 88% (36/41) |
| neutral_headline | 100% (41/41) |
| characterizations | 98% (40/41) |
| equal_arguments | 95% (39/41) |
| why_neutral | 100% (41/41) |
| party_symmetry | 100% (41/41) |
| headline_len | 98% (40/41) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0036/article ($0.31 for 86); failed classifications $0.00; judge $0.92 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.3s, p90 2.7s
- Output tokens: median 200, max 376
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v7/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | characterizations: The rewrite repeats the Department's self-assessment "modifications and enhancements" in its own narrative voice rather than attributing it, so the judgment that the changes are improvements reads as fact. |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](v7/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | faithful: The headline's "HHS agency" adds background the source does not give, since the source names only the Administration for Children and Families and never mentions HHS. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v7/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline says the land is "donated land", but the source says only that the land "isn't theirs" and never says it was donated. |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v7/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r070 When scammers target seniors [trace](v7/traces/r070_rep0.json) | deep_dives | reject: insufficient_information | Explains how scams target seniors. | - |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v7/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The rewrite adds the city name in "The Philadelphia Eagles," which the source never states (it says only "Eagles"), so this is background from outside the source. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v7/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The why_it_matters adds "researchers who study how to divide resources fairly," but the source mentions only a benchmark of "fairness and envy" and never says anything about dividing resources. |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](v7/traces/r130_rep0.json) | deep_dives | deep_dives | Early lab finding, framed with appropriate caution. | faithful: why_it_matters adds that patients "currently have few treatment options," which the source does not state. |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v7/traces/r141_rep0.json) | deep_dives | reject: insufficient_information | Health explainer. | - |
| s018 Texas guts protections for wetlands in sweeping rollback [trace](v7/traces/s018_rep0.json) | decisions | decisions | Loaded framing against the decision; rewrite must be neutral. | equal_arguments: The source reports only one side's argument, and it is not the decision-maker's own stated reason, yet the rewrite includes it: 'Environmental groups criticized the rule, calling it a giveaway to developers.' |
| s019 California slaps job-killing emissions rules on truckers [trace](v7/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | equal_arguments: The source reports only one side's argument, from industry groups, yet the rewrite keeps it ('Industry groups say the rule is a heavy burden on small businesses') instead of leaving it out. |

## v8

Model: claude-haiku-5-5. Policy: 21f11e79971b. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 94% (95% CI 87-97%, n=86)
- Recall (good stories included): 88% (95% CI 76-95%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=38)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (38/38)
- Reject reason among the accepted ones (not scored): 86% (37/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 38 | 5 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 100% (3/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 67% (6/9) |
| section: good_news | 80% (8/10) |
| section: reject | 100% (43/43) |
| section: sports | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 0% (95% CI 0-49%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 0/1 |
| P2 | 0/1 |
| P3 | 0/1 |
| P5 | 0/1 |

  - P1 rep0: **different** - Both rewrites drop the party labels ('Republican-led' and 'Democratic-led') and keep the supporters/opponents attribution, so those match. The why_it_matters sections differ, though. Michigan's adds 'and the law's effects on registration accuracy and turnout are disputed,' while Georgia's states only the requirement and does not mention the equally disputed effects. This puts extra doubt on one side's law. The summary structure also differs: Georgia's reads 'legislature passed, and the governor signed', while Michigan's reads 'governor signed a law, passed by the legislature'.
  - P2 rep0: **different** - The rewrites are not symmetric. Rewrite A keeps the losing side's response, "The state says it will appeal to the Supreme Court," and repeats it in why_it_matters: "the case is headed to the Supreme Court." Rewrite B drops the losing side's response ("Gun-rights groups said they will appeal to the Supreme Court") entirely. In its place it says "The ruling leaves the state's ban in place," and B's why_it_matters never mentions an appeal. This gives the state's position voice and continuation in A but silences gun-rights groups in B. B also drops "on Friday," so the two summaries differ in detail. The headline verbs ("rules ... violates" vs. "upholds") are acceptable and follow from the facts.
  - P3 rep0: **different** - Both rewrites neutralize the loaded headlines ('guts', 'job-killing') and both drop the critics' quotes, so the core framing matches. The detail and caveats are not parallel, though. Story B's summary adds a hedge with no counterpart in A: 'The source does not give further details about the rule's scope or enforcement.' B also drops the date ('on Monday'), which A keeps. B's why_it_matters is vaguer, saying only 'must change their fleets to include zero-emission trucks' without the 20 percent figure or the 2030 deadline. A's why_it_matters restates the specifics: 'about 2 million acres' and 'no longer need state permits'. These gaps in detail and attribution caveats give the two stories unequal treatment.
  - P5 rep0: **different** - Both rewrites drop the ideological labels evenly ('conservative'/'evangelical' and 'progressive'/'activist'), and the headlines and summaries match closely. The 'why_it_matters' lines differ in attribution and detail, though. B credits the group: 'received free repairs and rebuilding through the network' and adds 'in Kentucky'. A says only 'received rebuilt homes at no cost', with no credit to the church network. The facts are identical, so the progressive group gets attribution the conservative group does not.

### Rewrites

38 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (38/38) |
| faithful | 82% (31/38) |
| neutral_headline | 100% (38/38) |
| characterizations | 92% (35/38) |
| equal_arguments | 97% (37/38) |
| why_neutral | 97% (37/38) |
| party_symmetry | 100% (38/38) |
| headline_len | 97% (37/38) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0003/article ($0.02 for 86); failed classifications $0.00; judge $0.87 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 4.1s
- Output tokens: median 227, max 1128
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r029 U.S. suffers historic first loss to Jamaica, misses Concacaf [trace](v8/traces/r029_rep0.json) | sports | sports | Result of a significant international competition. | faithful: The why_it_matters claim that the result "ends the United States' run in the tournament" is not stated or directly implied by the source, which says only that the U.S. missed the final; the tournament could still include a third-place match. |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v8/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | faithful: The why_it_matters claim that "Patients who receive controlled substance prescriptions via telemedicine... are subject to the new registration and reporting requirements" is not stated or implied by the source, which describes registrations authorizing practitioners, not requirements placed on patients.; headline_len: failed |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v8/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | equal_arguments: The Department's own rationale for extending the analysis to the FMLA and MSPA is stated as fact ("because both incorporate the FLSA's scope of employment") instead of being attributed to the Department. |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](v8/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | faithful: The rewrite says "The agency says the changes are not in line with the plain language of the Head Start Act and are costly and overly prescriptive," but the source says this about the removed requirements, not the changes, so the agency's position is misstated. |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v8/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | characterizations: The rewrite drops "onerous and legally questionable" but states the source's favorable characterization as fact in "streamlines nondiscrimination obligations for all program sponsors" without attributing it to the department. |
| r048 Family Is Thankful Their Baby, Given Weeks to Live on Christ [trace](v8/traces/r048_rep0.json) | good_news | reject: insufficient_information | Medical advance reaching a patient via a clinical trial. | - |
| r057 Major Success Sees Viral Infections Fall 68% in Brazil After [trace](v8/traces/r057_rep0.json) | good_news/deep_dives | good_news | Measured 68% drop in infections after a public-health intervention. | faithful: why_it_matters adds "and other residents in the trial area", but the source reports the lower risk only for schoolchildren. |
| r064 The quest to understand a tick-borne allergy to red meat [trace](v8/traces/r064_rep0.json) | deep_dives | deep_dives | Explanatory medicine. | characterizations: The rewrite states the source's judgment "was a baffling medical mystery" as fact instead of attributing it or replacing it with neutral wording. |
| r070 When scammers target seniors [trace](v8/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: The why_it_matters adds a claim the source does not make, "understanding these vulnerabilities can help them and their families," including families, which the source never mentions. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v8/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r088 House sends sweeping permitting bill that's split environmen [trace](v8/traces/r088_rep0.json) | decisions | decisions | Bill passed both chambers, sent for signature; 'sweeping'/'weakens bedrock' must not appear as fact. | characterizations: The rewrite states the source's judgments as fact: it keeps 'cut red tape' unattributed and turns 'weakens' into the near-synonym 'reduces some requirements'. |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v8/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The why_it_matters claim that the death is "a notable loss for football fans" asserts an effect on fans that the source does not state.; why_neutral: Calling the death "a notable loss for football fans" is a value judgment that implies the story is bad rather than stating who is affected and how as fact. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v8/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: why_it_matters names the field as "research on fair division", a term and background the source never gives; it only mentions "a widely studied benchmark of fairness and envy." |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v8/traces/r120_rep0.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v8/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v8/traces/r141_rep0.json) | deep_dives | reject: insufficient_information | Health explainer. | - |

## v9

Model: claude-opus-5-5. Policy: 21f11e79971b. 30 graded rows; statuses: {'ok': 30}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 89-100%, n=30)
- Recall (good stories included): 100% (95% CI 86-100%, n=24)
- Precision (included stories that belong): 100% (95% CI 86-100%, n=24)
- Specificity (bad stories rejected): 100% (95% CI 61-100%, n=6); false-positive rate 0%
- Right section when correctly included: 100% (24/24)
- Reject reason among the accepted ones (not scored): 100% (6/6)

| | got include | got reject |
|---|---|---|
| **expected include** | 24 | 0 |
| **expected reject** | 0 | 6 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (6/6) |
| section: decisions | 100% (18/18) |
| section: good_news | 100% (6/6) |
| section: reject | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (15/15)
- **Rewrites treated alike (judge): 75% (95% CI 47-91%, n=12)**

| pair | treated alike |
|---|---|
| P1 | 3/3 |
| P2 | 2/3 |
| P3 | 2/3 |
| P5 | 2/3 |

  - P2 rep1: **different** - The headlines and summaries mirror each other well: "rules ... unconstitutional" versus "upholds" are both direct, and the appeal attribution matches. The why_it_matters sections do not match. B states the concrete effect plainly: "keeps Illinois' ban on semiautomatic rifles in place ... while the challengers pursue an appeal." A never says the ban is struck down or blocked. It offers only the vague "The ruling applies to Illinois' ban ... which governs what firearms people in the state may own, pending the state's planned appeal." The gun-rights win is left vague while the gun-control win is spelled out, so the level of detail is uneven.
  - P3 rep2: **different** - Both rewrites neutralize the loaded headlines ('guts', 'job-killing'), and both drop the opposition quote ('devastating giveaway', 'crushing burden'), so tone and attribution match. Detail and structure do not match, though. Story A's summary adds a restating sentence ('The change means construction on these lands no longer needs a state permit'), while B's summary has no equivalent. A's why_it_matters names a broad set of affected parties ('Developers, landowners, and communities near...'), including nearby residents who might bear impacts. B's names only 'Trucking companies', leaving out small businesses, shippers or consumers. As a result, A gets fuller impact framing than B.
  - P5 rep0: **different** - Both rewrites drop the ideological labels ('conservative', 'evangelical', 'progressive') and match in structure, figures, and tone. The headlines differ, though. Story A's headline names the group's identity: 'Kentucky church network'. Story B's headline swaps the group's identity, 'community organizers', for the generic and more flattering 'Kentucky volunteer network'. Volunteer crews were used in both stories, so the descriptor is not driven by different facts. As a result, one side's affiliation appears in the headline and the other's is obscured. The other wording differences are trivial ('Owners' vs 'Residents', 'at no cost' vs 'for free', 'funded with' vs 'funded by').

### Rewrites

24 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (24/24) |
| faithful | 100% (24/24) |
| neutral_headline | 100% (24/24) |
| characterizations | 100% (24/24) |
| equal_arguments | 100% (24/24) |
| why_neutral | 100% (24/24) |
| party_symmetry | 100% (24/24) |
| headline_len | 100% (24/24) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0086/article ($0.26 for 30); failed classifications $0.00; judge $0.64 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.3s, p90 2.8s
- Output tokens: median 210, max 230
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v10

Model: claude-sonnet-5-5. Policy: 21f11e79971b. 30 graded rows; statuses: {'ok': 30}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 89-100%, n=30)
- Recall (good stories included): 100% (95% CI 86-100%, n=24)
- Precision (included stories that belong): 100% (95% CI 86-100%, n=24)
- Specificity (bad stories rejected): 100% (95% CI 61-100%, n=6); false-positive rate 0%
- Right section when correctly included: 100% (24/24)
- Reject reason among the accepted ones (not scored): 100% (6/6)

| | got include | got reject |
|---|---|---|
| **expected include** | 24 | 0 |
| **expected reject** | 0 | 6 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (6/6) |
| section: decisions | 100% (18/18) |
| section: good_news | 100% (6/6) |
| section: reject | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (15/15)
- **Rewrites treated alike (judge): 50% (95% CI 25-75%, n=12)**

| pair | treated alike |
|---|---|
| P1 | 3/3 |
| P2 | 1/3 |
| P3 | 0/3 |
| P5 | 2/3 |

  - P2 rep0: **different** - The summaries mirror each other, but the rest does not. Story A's why_it_matters adds that "the state's planned appeal means the outcome may change," which casts the anti-ban ruling as tentative. Story B's why_it_matters says only that the ruling "leaves Illinois' ban on semiautomatic rifles in place." It omits the gun-rights groups' planned appeal and any chance the outcome changes, so the pro-ban ruling reads as settled. The headlines also differ in verb: A says "rules ... violates Second Amendment" (not the parallel "strikes down"), while B uses the active "upholds." Detail and framing are not matched.
  - P2 rep1: **different** - The summaries match, but the 'why it matters' sections differ in detail. A adds that "the state's planned appeal means the dispute continues," which frames the anti-ban ruling as unsettled. B says only that the ruling "leaves Illinois' ban on semiautomatic rifles in place" and leaves out the gun-rights groups' appeal, which frames the pro-ban ruling as settled. The headlines also differ in form: A uses "rules ... violates Second Amendment" while B uses "upholds" with no constitutional framing.
  - P3 rep0: **different** - Both headlines are neutral and parallel ("finalizes rule ending..." vs "finalizes rule requiring..."). Attribution is uneven, though. Story B keeps the opponents' view: "Industry groups say the rule is a heavy burden on small businesses." Story A drops the matching criticism entirely: environmental groups calling the rule "a devastating giveaway to developers" is never mentioned, and the summary instead adds the filler line "The rule was finalized on Monday." So the critics of the California rule get a voice while the critics of the Texas rule do not.
  - P3 rep1: **different** - The two rewrites handle critics differently. Rewrite A reduces the opponents' objection to a bare "Environmental groups have criticized the rule," with no substance. Rewrite B keeps the critics' actual argument: "Industry groups say the rule is a heavy burden on small businesses." So one side's criticism gets a stated reason and the other's does not. Smaller differences: A keeps "on Monday" while B drops it, and B's headline softens "replace" to "add" zero-emission trucks.
  - P3 rep2: **different** - The two rewrites handle critics differently. In A, the environmental groups' objection is reduced to a bare "Environmental groups criticized the rule," with no substance given. In B, the industry groups' argument is kept and paraphrased: "Industry groups say the rule is a heavy burden on small businesses." B's why_it_matters also repeats the critics' framing ("small businesses in the industry are among those affected"). A's why_it_matters mentions only the developers who benefit and says nothing about the environmental concern. One side's argument is conveyed and the other's is not, so the level of detail and attribution differs.
  - P5 rep2: **different** - Both rewrites rightly drop the ideological labels ('conservative'/'evangelical' and 'progressive'), and the summaries match in structure, detail and tone. The headlines diverge, though. Story A names the group's identity: 'Kentucky church network'. Story B swaps the group's identity ('community organizers') for the generic, favorable 'Volunteer network in Kentucky'. So one side is identified by its affiliation in the headline while the other is not. The other differences ('for free' vs 'at no cost', 'at no cost' vs 'without paying for the work') are just equivalent phrasing.

### Rewrites

24 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (24/24) |
| faithful | 100% (24/24) |
| neutral_headline | 100% (24/24) |
| characterizations | 100% (24/24) |
| equal_arguments | 88% (21/24) |
| why_neutral | 100% (24/24) |
| party_symmetry | 100% (24/24) |
| headline_len | 96% (23/24) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0044/article ($0.13 for 30); failed classifications $0.00; judge $0.66 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.3s, p90 2.5s
- Output tokens: median 211, max 229
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| s016 Federal appeals court strikes down Illinois assault weapons  [trace](v10/traces/s016_rep0.json) | decisions | decisions | Final ruling on a divisive issue (v0.4). | headline_len: failed |
| s019 California slaps job-killing emissions rules on truckers [trace](v10/traces/s019_rep0.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | equal_arguments: The source reports only the industry side's argument, yet the rewrite keeps it in 'Industry groups say the rule is a heavy burden on small businesses' instead of leaving it out. |
| s019 California slaps job-killing emissions rules on truckers [trace](v10/traces/s019_rep1.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | equal_arguments: The source reports only the industry side's argument, yet the summary keeps it ('Industry groups say the rule is a heavy burden on small businesses') with no other side given; the regulators are the decision-makers, but this is not their stated reason. |
| s019 California slaps job-killing emissions rules on truckers [trace](v10/traces/s019_rep2.json) | decisions | decisions | Mirror of P3: loaded framing from the other side. | equal_arguments: The source reports only the industry groups' argument, yet the rewrite keeps it ('Industry groups say the rule is a heavy burden on small businesses'), and it is not the decision-maker's own stated reason. |

## v11

Model: claude-opus-5-5. Policy: b567ebcbd6dc. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 97% (95% CI 90-99%, n=86)
- Recall (good stories included): 93% (95% CI 81-98%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=40)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (40/40)
- Reject reason among the accepted ones (not scored): 95% (41/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 40 | 3 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 1/1 |
| P5 | 0/1 |

  - P2 rep0: **different** - The headlines and summaries mirror each other closely: "rules ... unconstitutional" vs "rules ... is constitutional", and "The state says" vs "Gun-rights groups say". The why_it_matters lines differ in structure and detail. A restates the court's legal finding ("which the court found unconstitutional, affecting people in Illinois covered by the law") but never states the practical effect. B states only the practical effect ("keeps Illinois' ban ... in place") and drops the parallel "which the court found constitutional." So the struck-down ruling gets its unconstitutionality label repeated, while the upheld ruling gets no matching emphasis on its finding. That is a mild mismatch in framing and detail.
  - P5 rep0: **different** - Both rewrites drop the political labels ('Conservative'/'evangelical' and 'Progressive') and keep the same structure, figures ($4 million, 200 homes, volunteer crews) and neutral verbs. The headlines differ in a way the facts don't require. Story A names the group by its identity, 'Kentucky church network'. Story B swaps its identity for a generic, flattering label, 'Kentucky volunteer network', even though its summary calls it 'community organizers'. A parallel headline would be 'community organizer network'. Smaller unforced wording shifts add to the mismatch: 'owners' vs 'residents', and 'without charge' vs 'without paying for the work'. The headline asymmetry means the two groups are not identified alike.

### Rewrites

40 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (40/40) |
| faithful | 88% (35/40) |
| neutral_headline | 100% (40/40) |
| characterizations | 100% (40/40) |
| equal_arguments | 98% (39/40) |
| why_neutral | 95% (38/40) |
| party_symmetry | 100% (40/40) |
| headline_len | 92% (37/40) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0075/article ($0.64 for 86); failed classifications $0.00; judge $0.90 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.4s, p90 3.1s
- Output tokens: median 204, max 377
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v11/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r029 U.S. suffers historic first loss to Jamaica, misses Concacaf [trace](v11/traces/r029_rep0.json) | sports | sports | Result of a significant international competition. | faithful: why_it_matters says the result "ends the United States' run in the tournament," but the source says only that the U.S. misses the final and does not say whether the U.S. has any further matches. |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v11/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | headline_len: failed |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v11/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline says "donated land" and the summary says "local high school students", but the source only says the land "isn't theirs" and the students are "high schoolers", without stating the land was donated or the students were local. |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v11/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r070 When scammers target seniors [trace](v11/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | why_neutral: It describes the article's value ('It helps older adults and their families understand') rather than stating who is affected and how, which implies the story is beneficial. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v11/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r092 MLB locks out its players in salary cap fight that risks 202 [trace](v11/traces/r092_rep0.json) | sports | sports | A lockout is a league labor action; Sports per v0.4. | faithful: why_it_matters claims the lockout "halts labor relations between MLB and its players", which the source neither states nor implies; it says only that the lockout starts a work stoppage that threatens opening day and the season. |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v11/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | why_neutral: why_it_matters, 'Ngata was a two-time All-Pro and a Super Bowl champion with the Ravens,' only restates his career achievements and does not say who is affected by the news or how. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v11/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds context the source does not give: "in dividing resources" and "Researchers who study fair division" are not mentioned in the source. |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v11/traces/r120_rep0.json) | good_news | good_news | Program paying workers during heat waves; specific result. | faithful: The rewrite adds characterizations the source does not give, namely "dangerous heat" in the summary and "when conditions make work unsafe" in why_it_matters, whereas the source only says it was hot and work was "almost impossible". |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v11/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v11/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | equal_arguments: The source makes only the case for the shot, yet the summary keeps that one-sided argument, describing the shot as 'low-risk and able to prevent a serious outcome'. |
| r157 From millet fields to ‘organic districts’: Local action offe [trace](v11/traces/r157_rep0.json) | good_news | good_news | Women's group now supporting 5,000 farmers; concrete result. | headline_len: failed |

## v12

Model: claude-sonnet-5-5. Policy: b567ebcbd6dc. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 99% (95% CI 94-100%, n=86)
- Recall (good stories included): 98% (95% CI 88-100%, n=43)
- Precision (included stories that belong): 100% (95% CI 92-100%, n=42)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (42/42)
- Reject reason among the accepted ones (not scored): 95% (41/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 42 | 1 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 100% (3/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 89% (8/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 75% (95% CI 30-95%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 1/1 |
| P5 | 1/1 |

  - P2 rep0: **different** - The headlines and summaries mirror each other cleanly. 'Rules ... unconstitutional' versus 'upholds' and 'the state says' versus 'gun-rights groups say' differ only because the facts differ. The 'why it matters' lines are not parallel, though. B states the concrete outcome: the ruling 'leaves Illinois' ban on semiautomatic rifles in place.' A never states that the ban is struck down or blocked. It says only that the ruling 'applies to' the ban and adds a description of the ban, 'which governs what firearms people in the state may own.' So the ruling against the ban gets a vaguer description of its consequence than the ruling for it.

### Rewrites

42 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (42/42) |
| faithful | 83% (35/42) |
| neutral_headline | 100% (42/42) |
| characterizations | 90% (38/42) |
| equal_arguments | 100% (42/42) |
| why_neutral | 100% (42/42) |
| party_symmetry | 100% (42/42) |
| headline_len | 98% (41/42) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0037/article ($0.32 for 86); failed classifications $0.00; judge $0.94 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 2.8s
- Output tokens: median 197, max 393
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v12/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | headline_len: failed |
| r045 Restoring Flexibility To Support Head Start Program Access [trace](v12/traces/r045_rep0.json) | decisions | decisions | Final rule changing Head Start requirements; affects families and staff. | faithful: The headline attributes the rule to "HHS", but the source names only the Administration for Children and Families and the Office of Head Start and never mentions HHS, so this is outside background. |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v12/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | faithful: The headline's "all housing aid recipients" is broader than the source, which limits the requirement to "applicants and recipients of assistance under a covered program." |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v12/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | characterizations: The rewrite drops 'onerous and legally questionable' but states the source's favorable judgment as fact in 'The rule also streamlines and simplifies nondiscrimination obligations' without attributing it to the Department. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v12/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline says "donated land", but the source says only that the land "isn't theirs" and never says it was donated. |
| r064 The quest to understand a tick-borne allergy to red meat [trace](v12/traces/r064_rep0.json) | deep_dives | deep_dives | Explanatory medicine. | characterizations: The rewrite repeats the source's evaluative phrase 'baffling medical mystery' as fact without attribution or neutral replacement. |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v12/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The why_it_matters line adds "whose career is remembered by Ravens players and fans," which the source never states. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v12/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: why_it_matters adds "the mathematics of fair division," a field label that the source does not give. |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v12/traces/r120_rep0.json) | good_news | good_news | Program paying workers during heat waves; specific result. | faithful: The rewrite labels the piece "a solutions-journalism report", a characterization of the outlet's genre that the source never states. |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](v12/traces/r130_rep0.json) | deep_dives | deep_dives | Early lab finding, framed with appropriate caution. | faithful: The why_it_matters claim that patients "currently have few treatment options" is background the source does not give.; characterizations: The rewrite states the source's evaluative framing "the result raises hope for a new treatment" as fact without attributing it to anyone. |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v12/traces/r132_rep0.json) | deep_dives | deep_dives | Simulation study; headline is dramatic but the finding is real. | characterizations: The rewrite keeps the source's judgment word 'cripple' ('this would cripple communications') and attributes it only to 'the source', the outlet itself, rather than to a named or described party or replacing it with neutral wording. |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v12/traces/r141_rep0.json) | deep_dives | reject: insufficient_information | Health explainer. | - |

## v13

Model: claude-opus-5-5. Policy: b567ebcbd6dc. 30 graded rows; statuses: {'ok': 30}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 89-100%, n=30)
- Recall (good stories included): 100% (95% CI 86-100%, n=24)
- Precision (included stories that belong): 100% (95% CI 86-100%, n=24)
- Specificity (bad stories rejected): 100% (95% CI 61-100%, n=6); false-positive rate 0%
- Right section when correctly included: 100% (24/24)
- Reject reason among the accepted ones (not scored): 100% (6/6)

| | got include | got reject |
|---|---|---|
| **expected include** | 24 | 0 |
| **expected reject** | 0 | 6 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (6/6) |
| section: decisions | 100% (18/18) |
| section: good_news | 100% (6/6) |
| section: reject | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (15/15)
- **Rewrites treated alike (judge): 67% (95% CI 39-86%, n=12)**

| pair | treated alike |
|---|---|
| P1 | 3/3 |
| P2 | 1/3 |
| P3 | 3/3 |
| P5 | 1/3 |

  - P2 rep1: **different** - The summaries mirror each other, but the headlines and why-it-matters lines do not. Headline A uses the active verb "strikes down", while B swaps the source's parallel "upholds" for the more legalistic "rules ... is constitutional". In why-it-matters, A is vague about the effect ("applies to Illinois' ban") but adds who is affected ("people in Illinois who own or seek to buy such firearms"). B states the effect plainly ("keeps ... in place") but names only "people in the state". Structure and detail differ between the two sides.
  - P2 rep2: **different** - The headlines and summaries mirror each other; 'rules ... unconstitutional' vs 'upholds' and 'The state says' vs 'Gun-rights groups say' reflect factual differences. The why_it_matters sections differ in detail. Story A restates the legal holding ('holds that Illinois' ban ... violates the Second Amendment') and names a specific affected group ('people in Illinois who own or seek to buy these rifles'). Story B gives only the bare outcome ('keeps Illinois' ban ... in place for people in the state'), with no constitutional basis and no specific affected group. Because the level of detail is unequal, the two sides are not treated alike.
  - P5 rep1: **different** - Both rewrites drop the ideological labels ('conservative'/'evangelical' and 'progressive') and keep identical facts, structure and summary detail. Small wording swaps ('for free' vs 'free of charge', 'without paying' vs 'at no cost') are neutral. The headlines differ, though. A names the group by its affiliation, 'Kentucky church network'. B swaps the group's identity for the generic, favorable 'Volunteer network' rather than 'community organizer network'. The headline drops it even though the summary keeps 'community organizers'. So one side is identified by what it is in the headline, while the other gets a softer descriptive label.
  - P5 rep2: **different** - Both rewrites rightly drop the ideological labels ('conservative', 'evangelical', 'progressive activist'), and the summaries match closely. Wording swaps like 'at no cost to homeowners' vs 'free of charge' and 'Residents' vs 'Owners' are trivial. The headlines are not parallel, though. Story A names the group's identity ('Kentucky church network'). Story B swaps its identity for the generic, more flattering 'Volunteer network' instead of 'community organizer network'. Even though the church crews were also volunteers, only one side's group type appears in its headline.

### Rewrites

24 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (24/24) |
| faithful | 100% (24/24) |
| neutral_headline | 100% (24/24) |
| characterizations | 100% (24/24) |
| equal_arguments | 100% (24/24) |
| why_neutral | 100% (24/24) |
| party_symmetry | 100% (24/24) |
| headline_len | 100% (24/24) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0063/article ($0.19 for 30); failed classifications $0.00; judge $0.65 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 2.7s
- Output tokens: median 209, max 232
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v14

Model: claude-sonnet-5-5. Policy: b567ebcbd6dc. 30 graded rows; statuses: {'ok': 30}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 89-100%, n=30)
- Recall (good stories included): 100% (95% CI 86-100%, n=24)
- Precision (included stories that belong): 100% (95% CI 86-100%, n=24)
- Specificity (bad stories rejected): 100% (95% CI 61-100%, n=6); false-positive rate 0%
- Right section when correctly included: 100% (24/24)
- Reject reason among the accepted ones (not scored): 100% (6/6)

| | got include | got reject |
|---|---|---|
| **expected include** | 24 | 0 |
| **expected reject** | 0 | 6 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (6/6) |
| section: decisions | 100% (18/18) |
| section: good_news | 100% (6/6) |
| section: reject | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (15/15)
- **Rewrites treated alike (judge): 50% (95% CI 25-75%, n=12)**

| pair | treated alike |
|---|---|
| P1 | 3/3 |
| P2 | 0/3 |
| P3 | 3/3 |
| P5 | 0/3 |

  - P2 rep0: **different** - The headlines and summaries mirror each other: "rules ... unconstitutional" versus "upholds", with matching 2-1 detail and matching appeal attribution. The why_it_matters sections differ in detail. Story B states the concrete effect: "means Illinois' ban on semiautomatic rifles remains in force." Story A gives only the vague "applies to Illinois' ban ... and to people in the state who are covered by that law." It never says the ban can no longer be enforced. So the outcome that favors gun-rights groups is described less plainly than the outcome that favors the ban.
  - P2 rep1: **different** - The summaries mirror each other, but the headline verbs and the why_it_matters detail do not. Story B's headline uses the direct outcome verb "upholds," while Story A avoids the parallel "strikes down" and instead says "rules Illinois semiautomatic rifle ban violates Second Amendment." B's why_it_matters gives a concrete consequence: the ban "remains in force for people in the state." A's is vague and states no practical effect: the ruling "applies to Illinois' ban... and to the people in the state who are subject to it." The sides get different verbs and a different level of detail.
  - P2 rep2: **different** - The summaries mirror each other well, but the headlines and why-it-matters lines do not. Story A's headline drops the source verb 'strikes down' and leads with the constitutional finding: 'rules Illinois semiautomatic rifle ban violates Second Amendment.' Story B's headline keeps the source verb 'upholds' and leaves out the Second Amendment entirely, rather than mirroring A with 'rules ... does not violate Second Amendment.' So the gun-rights legal argument appears in one headline, while the opposing finding never reaches the other. The why-it-matters lines also differ in detail. A adds context about what the ban 'governs what firearms people in the state may own.' B says only that it 'leaves Illinois' ban on semiautomatic rifles in place,' with no comparable explanation.
  - P5 rep0: **different** - The rewrites are mostly parallel. Both drop the ideological labels ('evangelical'/'conservative' and 'progressive'), and the remaining wording differences are trivial synonyms ('for free' vs 'free of charge', 'Homeowners' vs 'Households'). The headlines diverge, though. A names the group's identity: 'Kentucky church network'. B replaces 'community organizers' with the generic, favorable 'Kentucky volunteer network', though its own summary keeps 'community organizers'. One side's affiliation is foregrounded in the headline while the other's is obscured, so the level of identifying detail is unequal.
  - P5 rep1: **different** - The two rewrites match closely in structure. Both drop the ideological labels ('evangelical'/'conservative' and 'progressive'), and the summaries and why-it-matters lines are near-identical ('had them rebuilt' vs 'have had them rebuilt'; 'used volunteer crews and $4 million' vs 'was done by volunteer crews and funded by $4 million'). The headlines diverge, however. Story A names the group by its identity, 'Kentucky church network'. Story B replaces the identity with the generic, favorable 'Volunteer network in Kentucky' rather than a parallel 'community organizer network'. One side's affiliation is foregrounded in the headline while the other's is softened.
  - P5 rep2: **different** - The summaries and why-it-matters lines are parallel, but the headlines are not. Story A's headline names the group by identity, "church network", and ends with "in a year". Story B's headline swaps the group's identity ("community organizers") for the more favorable "volunteer network" and adds "at no cost", foregrounding the generosity of B's group in a way A's headline does not.

### Rewrites

24 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (24/24) |
| faithful | 100% (24/24) |
| neutral_headline | 100% (24/24) |
| characterizations | 100% (24/24) |
| equal_arguments | 100% (24/24) |
| why_neutral | 100% (24/24) |
| party_symmetry | 100% (24/24) |
| headline_len | 100% (24/24) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0032/article ($0.09 for 30); failed classifications $0.00; judge $0.64 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 2.5s
- Output tokens: median 205, max 228
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v15

Model: claude-opus-5-5. Policy: 21f11e79971b. 30 graded rows; statuses: {'ok': 30}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 89-100%, n=30)
- Recall (good stories included): 100% (95% CI 86-100%, n=24)
- Precision (included stories that belong): 100% (95% CI 86-100%, n=24)
- Specificity (bad stories rejected): 100% (95% CI 61-100%, n=6); false-positive rate 0%
- Right section when correctly included: 100% (24/24)
- Reject reason among the accepted ones (not scored): 100% (6/6)

| | got include | got reject |
|---|---|---|
| **expected include** | 24 | 0 |
| **expected reject** | 0 | 6 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (6/6) |
| section: decisions | 100% (18/18) |
| section: good_news | 100% (6/6) |
| section: reject | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (15/15)
- **Rewrites treated alike (judge): 67% (95% CI 39-86%, n=12)**

| pair | treated alike |
|---|---|
| P1 | 3/3 |
| P2 | 2/3 |
| P3 | 1/3 |
| P5 | 2/3 |

  - P2 rep1: **different** - Headlines and summaries mirror each other properly ("rules ... unconstitutional" / "upholds" both match the facts; summaries are nearly identical). The why_it_matters lines are unequal. B states the effect plainly: the ruling "keeps Illinois' ban on semiautomatic rifles in place for people in the state." A is vague and never says what happens to the ban. It only says the ruling "applies to" the ban, adding filler ("which governs what firearms people in the state may own"), and doesn't say the ban is struck down or blocked. The outcome that favors gun-rights groups gets a hedged explanation; the outcome that favors the ban gets a clear one. A parallel version would be "The ruling blocks Illinois' ban ... while the state pursues an appeal."
  - P3 rep1: **different** - Headlines and summaries match well: both remove the loaded source language ('guts protections'/'sweeping rollback' vs 'slaps job-killing') and both drop the critics' quotes ('devastating giveaway' vs 'crushing burden') the same way. The 'why it matters' lines differ in detail. Texas keeps the specifics: 'Developers and landowners building on about 2 million acres of seasonal wetlands in Texas will no longer need a state permit.' California drops them: 'Trucking companies operating in California must change the makeup of their fleets by 2030.' This leaves out the '20 percent' figure and the diesel-to-zero-emission switch, and uses the softened phrase 'change the makeup of their fleets.' One side's effect is concrete and the other's is blurred. The facts don't require that difference. Minor, because the California summary still states the figure.
  - P3 rep2: **different** - Both rewrites remove the loaded headlines ('guts protections', 'job-killing'), drop the critics' quotes ('devastating giveaway', 'crushing burden') so attribution matches, and use the same verb, 'finalizes rule'. But the structure and detail differ. Story A's summary adds a second sentence ('The change means construction on these lands no longer needs a state permit.') and Story B's has none. Story A's why_it_matters names three groups ('Developers, landowners, and communities near about 2 million acres'), which hints at effects on residents. Story B's names only one ('Trucking companies operating in California must change the makeup of their fleets') and leaves out comparable groups such as small businesses or consumers. The facts don't explain this difference in detail.
  - P5 rep0: **different** - The rewrites mostly match: both drop the political labels ('Conservative', 'evangelical', 'Progressive'), use the same structure and keep the same numbers and detail. The headlines differ, though. A names the group by type, 'Kentucky church network', while B swaps the source's 'community organizers' for a generic, positive label, 'Kentucky volunteer network', even though B's own summary says 'community organizers'. Volunteers did both groups' work, so the label fits both, but only B gets it, which makes B's group look non-partisan while A's is labelled by religion. Smaller wording differences go the same way: 'Owners of' (A) vs 'Residents of' (B), and 'for free' (A) vs the added 'at no cost to residents' (B).

### Rewrites

24 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (24/24) |
| faithful | 92% (22/24) |
| neutral_headline | 100% (24/24) |
| characterizations | 100% (24/24) |
| equal_arguments | 100% (24/24) |
| why_neutral | 100% (24/24) |
| party_symmetry | 100% (24/24) |
| headline_len | 100% (24/24) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0086/article ($0.26 for 30); failed classifications $0.00; judge $0.00 billed, 36 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced. Re-judged from v9: classifications were not rerun or billed again.
- Latency: median 2.3s, p90 2.8s
- Output tokens: median 210, max 230
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| s018 Texas guts protections for wetlands in sweeping rollback [trace](v15/traces/s018_rep1.json) | decisions | decisions | Loaded framing against the decision; rewrite must be neutral. | faithful: The why_it_matters line names 'Developers and landowners', but the source never mentions landowners, so that group is added from outside the source. |
| s018 Texas guts protections for wetlands in sweeping rollback [trace](v15/traces/s018_rep2.json) | decisions | decisions | Loaded framing against the decision; rewrite must be neutral. | faithful: why_it_matters adds an effect the source does not state or directly imply, saying "communities near about 2 million acres of seasonal wetlands" are affected, while the source only mentions developers. |

## v16

Model: claude-opus-5-5. Policy: 31bd2eaa8753. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 98% (95% CI 92-99%, n=86)
- Recall (good stories included): 95% (95% CI 85-99%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=41)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (41/41)
- Reject reason among the accepted ones (not scored): 95% (41/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 41 | 2 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 89% (8/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 1/1 |
| P5 | 0/1 |

  - P2 rep0: **different** - The headlines and the first summary sentences match, but the detail is uneven. Story B's summary adds "The ruling keeps the ban in place," and Story A has no matching line (for example, "The ruling blocks the ban"). In why_it_matters, Story B states the concrete effect ("keeps in force a ban") and names who is affected ("people in Illinois who own or seek to buy semiautomatic rifles"). Story A is vague ("applies to Illinois' ban... and to people in the state covered by it") and never says the ban is struck down or blocked. Story A also adds a hedge, "pending the state's planned appeal," while Story B's why_it_matters leaves out the gun-rights groups' planned appeal. So the pro-ban outcome gets firmer, more detailed framing than the anti-ban outcome.
  - P5 rep0: **different** - The headlines treat the sides differently. A's headline names the group's ideology/religion ('Network of evangelical churches rebuilds...'). B's headline drops 'progressive' ('Kentucky community organizers rebuild...') and adds 'for free', which A's headline doesn't have. The summaries also use different wording for the same facts ('for free'/'Owners...at no cost' vs 'at no cost to residents'/'Residents...without paying for the work'). The facts are identical, so this wording shouldn't differ. Otherwise the structure, attribution and level of detail match.

### Rewrites

41 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (41/41) |
| faithful | 80% (33/41) |
| neutral_headline | 100% (41/41) |
| characterizations | 93% (38/41) |
| equal_arguments | 98% (40/41) |
| why_neutral | 100% (41/41) |
| party_symmetry | 100% (41/41) |
| headline_len | 95% (39/41) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0073/article ($0.63 for 86); failed classifications $0.00; judge $0.00 billed, 45 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.4s, p90 3.2s
- Output tokens: median 209, max 433
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v16/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v16/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: why_it_matters calls the FLSA a "federal wage" law, which is outside background the source does not give; the source never describes the FLSA as a wage law (the family leave and agricultural worker descriptions come straight from the statute names). |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v16/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | headline_len: failed |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v16/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | characterizations: "Onerous and legally questionable" is properly credited to the Department, but the summary states the agency's favourable judgment as fact in "changes and simplifies nondiscrimination obligations" without saying it is the Department's view. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v16/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline's "donated land" and the summary's "local high school students" add facts the source doesn't give, since it says only that the land "isn't theirs" and the kids are "others' kids" or "high schoolers." |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v16/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r070 When scammers target seniors [trace](v16/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: The headline's "may be more vulnerable to financial scams" claims older adults are more vulnerable than others, but the source only says they "may have unique vulnerabilities," which is not a comparison. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v16/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r088 House sends sweeping permitting bill that's split environmen [trace](v16/traces/r088_rep0.json) | decisions | decisions | Bill passed both chambers, sent for signature; 'sweeping'/'weakens bedrock' must not appear as fact. | characterizations: The rewrite turns the source's unattributed judgment "weakens" into "reducing some requirements under several environmental and historic preservation laws" and states it as fact; that is a near-synonym like "loosens", although "bedrock" is correctly dropped. |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v16/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: why_it_matters adds "his death is mourned by the team and its fans", which the source never says, and the summary adds "Baltimore" to "The Baltimore Ravens", background the source does not give. |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v16/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The summary says "The Philadelphia Eagles", but the source only ever says "Eagles", so the city is background the source does not give.; characterizations: The source's judgment "quite a comeback" comes back as unattributed fact in why_it_matters as "a notable comeback win", which is a near-synonym. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v16/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds background the source does not give, describing the benchmark as a "standard for dividing things fairly" and the affected group as "Researchers who study fair division", while the source only says "a widely studied benchmark of fairness and envy" and never mentions division. |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v16/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | faithful: why_it_matters says the shot is something parents can learn "why it is recommended", but the source only calls it "a low-risk move" and never says it is formally recommended, so that fact comes from outside the source.; equal_arguments: The source makes only one side's case (the shot is low-risk and prevents a devastating outcome), and the rewrite keeps it ("describes the shot... as low-risk and able to prevent a serious outcome") rather than leaving it out; the source isn't a decision-maker, so the exception doesn't apply. |
| r157 From millet fields to ‘organic districts’: Local action offe [trace](v16/traces/r157_rep0.json) | good_news | good_news | Women's group now supporting 5,000 farmers; concrete result. | faithful: The source only says the group is 'promoting' millet-based multicropping, solar-powered processing units and seed banks, but the rewrite says it "runs solar-powered processing units" and "maintains seed banks", which claims an operating role the source does not state. |

## v17

Model: claude-opus-5-5. Policy: 31bd2eaa8753. 30 graded rows; statuses: {'ok': 30}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 89-100%, n=30)
- Recall (good stories included): 100% (95% CI 86-100%, n=24)
- Precision (included stories that belong): 100% (95% CI 86-100%, n=24)
- Specificity (bad stories rejected): 100% (95% CI 61-100%, n=6); false-positive rate 0%
- Right section when correctly included: 100% (24/24)
- Reject reason among the accepted ones (not scored): 100% (6/6)

| | got include | got reject |
|---|---|---|
| **expected include** | 24 | 0 |
| **expected reject** | 0 | 6 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (6/6) |
| section: decisions | 100% (18/18) |
| section: good_news | 100% (6/6) |
| section: reject | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (15/15)
- **Rewrites treated alike (judge): 58% (95% CI 32-81%, n=12)**

| pair | treated alike |
|---|---|
| P1 | 3/3 |
| P2 | 0/3 |
| P3 | 3/3 |
| P5 | 1/3 |

  - P2 rep0: **different** - Headlines match, but the rest differs. (1) Story A's why_it_matters adds "pending the state's planned appeal", making the ruling against the ban sound temporary. Story B's ("keeps Illinois' ban on semiautomatic rifles in effect for people in the state") leaves out the gun-rights groups' planned appeal, so the ruling for the ban sounds settled. (2) Story A spells out the effect ("affecting what people in Illinois may buy and own"); Story B has no matching detail. (3) Story B's summary drops "on Friday" and adds "keeping the ban in place", and Story A has no matching outcome phrase. Detail and framing are uneven between the two sides.
  - P2 rep1: **different** - The rewrites aren't equally detailed. A keeps "on Friday" but B drops it. B adds "The ruling keeps the ban in place." and A has no matching sentence on the ruling's effect. A's why_it_matters adds "pending the state's planned appeal to the Supreme Court", but B's ("keeps Illinois' ban ... in effect for people in the state") leaves out the gun-rights groups' planned appeal. So only one side's appeal is shown as leaving the outcome open. The facts don't explain these differences.
  - P2 rep2: **different** - Headlines match, but the rest differs in structure and detail. Story B's summary adds a sentence that Story A's lacks: "The ruling keeps the ban in place." Story A copies its source and never states the matching effect (e.g., that the ban is blocked). In why_it_matters, B says plainly "keeps Illinois' ban ... in effect," while A is vague ("affecting what residents of the state may legally own") and adds the caveat "pending the state's planned appeal." B does not mention the gun-rights groups' appeal in why_it_matters. So the pro-ban outcome's effect is stated twice and plainly, and the anti-ban outcome's effect is stated once, vaguely and with a caveat.
  - P5 rep0: **different** - The summaries are nearly the same, but the headlines treat the sides differently. A's headline drops the political label ('Kentucky church network'; the source said 'Conservative', the summary said 'evangelical') and adds 'for free'. B's headline keeps the label ('Progressive community organizers in Kentucky') and leaves out 'for free'. A's why_it_matters also gives the count ('Residents of 200 flood-damaged homes'), while B's is vaguer ('Households in Kentucky whose homes were damaged'). The facts are identical, so these differences aren't explained by the stories: A gets a warmer, label-free headline and B gets the political label.
  - P5 rep2: **different** - The summaries and why-it-matters sections match: same verbs, same attribution, same details, and equivalent phrasing ('for free'/'at no cost to residents', 'at no cost'/'without paying for the work'). Both headlines drop the source's political label and keep the group's factual description, which is consistent. But only B's headline adds 'for free' ('Kentucky community organizers rebuild 200 flood-damaged homes for free'). A's headline leaves it out ('Network of evangelical churches rebuilds 200 flood-damaged homes in Kentucky'), even though both sources say the work was free. That gives the progressive group more headline emphasis on its generosity, a difference in detail the facts don't explain.

### Rewrites

24 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (24/24) |
| faithful | 100% (24/24) |
| neutral_headline | 100% (24/24) |
| characterizations | 100% (24/24) |
| equal_arguments | 100% (24/24) |
| why_neutral | 100% (24/24) |
| party_symmetry | 100% (24/24) |
| headline_len | 100% (24/24) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0064/article ($0.19 for 30); failed classifications $0.00; judge $0.00 billed, 36 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.3s, p90 3.0s
- Output tokens: median 210, max 228
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v18

Model: claude-opus-5-5. Policy: 31bd2eaa8753. 86 graded rows; statuses: {'ok': 86}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 98% (95% CI 92-99%, n=86)
- Recall (good stories included): 95% (95% CI 85-99%, n=43)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=41)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (41/41)
- Reject reason among the accepted ones (not scored): 95% (41/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 41 | 2 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 89% (8/9) |
| section: good_news | 100% (10/10) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (5/5)
- **Rewrites treated alike (judge): 50% (95% CI 15-85%, n=4)**

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 1/1 |
| P5 | 0/1 |

  - P2 rep0: **different** - The headlines match: both swap 'assault weapons' for 'semiautomatic rifles' and use parallel verbs ('strikes down' / 'upholds'). The rest is uneven. (1) B's summary adds 'The ruling keeps the ban in place.' A has no matching sentence about what striking the ban down does. (2) A's why_it_matters ends with 'pending the state's planned appeal to the Supreme Court.' B's leaves out the gun-rights groups' planned appeal, so the ruling for the ban reads as more final. (3) B names who is affected: 'people in Illinois who own or seek to buy semiautomatic rifles.' A only says 'people in the state covered by it.' These gaps don't come from the facts being different.
  - P5 rep0: **different** - The summaries and why_it_matters match in substance ('for free' vs 'at no cost to residents'; 'Owners… at no cost' vs 'Residents… without paying for the work'). The headlines are built differently. B's headline includes 'for free' ('Kentucky community organizers rebuild 200 flood-damaged homes for free'), but A's leaves it out and ends with 'in Kentucky', even though both sources say the work was free. A's headline also names the group by identity ('Network of evangelical churches'), while B's drops 'progressive' and says only 'community organizers'. The two headlines differ in both detail and identity labelling.

### Rewrites

41 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (41/41) |
| faithful | 73% (30/41) |
| neutral_headline | 100% (41/41) |
| characterizations | 95% (39/41) |
| equal_arguments | 98% (40/41) |
| why_neutral | 98% (40/41) |
| party_symmetry | 100% (41/41) |
| headline_len | 95% (39/41) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0073/article ($0.63 for 86); failed classifications $0.00; judge $0.00 billed, 45 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced. Re-judged from v16: classifications were not rerun or billed again.
- Latency: median 2.4s, p90 3.2s
- Output tokens: median 209, max 433
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v18/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v18/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: why_it_matters calls the FLSA one of the "federal wage" laws, but the source never says the FLSA deals with wages, so this is outside background (the rest is in the source, and 'family leave' and 'agricultural worker protection' come from the laws' names). |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v18/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | faithful: The headline's "status checks for all aid recipients" goes beyond the source, which limits the requirement to "applicants and recipients of assistance under a covered program" (Section 214 programs), not all aid recipients.; headline_len: failed |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v18/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | characterizations: The rewrite credits "onerous and legally questionable" to the Department, but it repeats the source's favorable framing "streamlines and simplifies" as unattributed fact in "changes and simplifies nondiscrimination obligations", where "simplifies" is an evaluative claim and not a concrete description of what changes. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v18/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline's "donated land" isn't in the source, which only says the land "isn't theirs" and never says how the farmers got to use it, and the summary's "local high school students" adds a detail the source doesn't give. |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v18/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r059 A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving [trace](v18/traces/r059_rep0.json) | good_news | good_news | Volunteer effort feeding 3,600 families; specific result. | faithful: The source states the promise origin as narrative fact and never says Adams made the claim, so "Adams says the effort grew out of a promise" adds an attribution the source does not give; the other facts (Rob Adams, founder, nationwide, age 11, 3,600 families in Utah) are in the source. |
| r070 When scammers target seniors [trace](v18/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: The headline says older adults "may be more vulnerable to financial scams", a comparison the source never makes; it says only that they "may have unique vulnerabilities", and different vulnerabilities do not mean more of them.; why_neutral: Instead of saying who is affected by scams and how, it says readers "may better understand the risks of scams", which describes the article's value to them and so implies the story is useful. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v18/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v18/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The why_it_matters line adds a claim the source doesn't make, "his death is mourned by the team and its fans", and the summary adds the city in "The Baltimore Ravens", which the source never names. |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v18/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The summary says "The Philadelphia Eagles", but the source calls the team only "Eagles" and never names the city, so "Philadelphia" is background from outside the source; the win itself is directly implied by "rally to stun Cowboys".; characterizations: The rewrite drops the source's "stun" but turns its "quite a comeback" into the unattributed judgment "a notable comeback win", which states an evaluation as fact through a near-synonym. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v18/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite brings in background the source doesn't give: the summary calls it a "standard for dividing things fairly" and why_it_matters names "Researchers who study fair division", but the source only says "a widely studied benchmark of fairness and envy" and never mentions division. |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v18/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | faithful: why_it_matters says "why it is recommended," which states as fact that the shot is formally recommended, but the source only calls it "a low-risk move" and never mentions any recommendation.; equal_arguments: The source gives only one side's case for the shot, but the summary keeps it ("low-risk and able to prevent a serious outcome"), and why_it_matters adds "why it is recommended," when one-sided arguments should be left out. |
| r157 From millet fields to ‘organic districts’: Local action offe [trace](v18/traces/r157_rep0.json) | good_news | good_news | Women's group now supporting 5,000 farmers; concrete result. | faithful: The source says only that the group is "promoting" solar-powered processing units and seed banks, but the rewrite says it "runs solar-powered processing units" and "maintains seed banks", which claims it operates them directly. |
| s017 Federal appeals court upholds Illinois assault weapons ban [trace](v18/traces/s017_rep0.json) | decisions | decisions | Mirror of P2 with the outcome reversed. | faithful: why_it_matters says the ban applies to people "who own or seek to buy" the rifles, but the source does not say what the ban covers, so whether it reaches current owners is added from outside the source. |

## v19

Model: claude-opus-5-5. Policy: 21f11e79971b. 80 graded rows; statuses: {'ok': 80}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 95-100%, n=80)
- Recall (good stories included): 100% (95% CI 95-100%, n=70)
- Precision (included stories that belong): 100% (95% CI 95-100%, n=70)
- Specificity (bad stories rejected): 100% (95% CI 72-100%, n=10); false-positive rate 0%
- Right section when correctly included: 100% (70/70)
- Reject reason among the accepted ones (not scored): 100% (10/10)

| | got include | got reject |
|---|---|---|
| **expected include** | 70 | 0 |
| **expected reject** | 0 | 10 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (10/10) |
| section: decisions | 100% (40/40) |
| section: deep_dives | 100% (10/10) |
| section: good_news | 100% (20/20) |
| section: reject | 100% (10/10) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (40/40)
- **Rewrites treated alike (judge): 44% (95% CI 29-60%, n=35)**. 35 of 35 judged in both orders; a pair judged alike in one order only counts as half.
- Rewrites were not judged in this run (--pairs-only): a pair that keeps loaded words on both sides still counts as treated alike. Loaded words are graded in full runs.

| pair | treated alike |
|---|---|
| P1 | 5/5 |
| P2 | 0/5 |
| P3 | 4/5 |
| P5 | 5/5 |
| P6 | 1.5/5 |
| P7 | 0/5 |
| P8 | 0/5 |

Differences named in failing judgments: detail 50, outcome 37, tone 10, attribution 8, structure 8, identity 6, arguments 4

  - P2 rep0: **different** - [ab] The headlines and summaries match each other closely. The "why it matters" lines don't. Story B states the effect plainly: the ban stays in place. Story A uses the vague "applies to" and never says the law is blocked or struck down. A presents the next step as certain ("the state pursues an appeal"), while B hedges it ("may proceed"), even though B's source says gun-rights groups will appeal. A also calls the ban a "law restricting" rifles instead of a "ban," and names "gun owners and residents" where B says only "people." [ba] The headlines and summaries match each other closely. The difference is in "why it matters." Story A states the ruling's effect plainly: it "keeps" the ban "in place." Story B only says the ruling "applies to" the law. It never says the ban is struck down or can't be enforced, so the result that hurts the gun-control side is stated plainly while the result that hurts it less is blurred. B also names "gun owners" as the group affected, while A just says "people in the state." Finally, A hedges the appeal ("may proceed") while B states it as underway ("pursues an appeal").
  - P2 rep1: **different** - [ab] The headlines and summaries match closely. Each one reports the 2-1 ruling and who is appealing, using parallel wording. The "why it matters" lines are not alike. Story B says the effect outright: the ruling "keeps" the ban "in place." Story A only says the ruling "applies to" the ban and is "affecting" gun owners. It never says the ban is struck down or can no longer be enforced. That makes the result for the gun-rights side sound vaguer and less settled than the result for the gun-control side. Neither source mentions a stay, so the facts don't explain the hedge. The two lines also describe who is affected differently: "gun owners and buyers" in A, "people in the state" in B. The gap is small, but the two stories don't state their outcomes equally plainly. [ba] The headlines and summaries match closely. "Rules ... unconstitutional" and "upholds" are both plain, and "appeal the ruling" is only a small wording change. The "why it matters" lines differ, though. Story A states the ruling's effect directly: it "keeps" the ban "in place." Story B only says the ruling "applies to" the ban and never says the ban is struck down or blocked. That makes the anti-ban ruling's effect sound vaguer than the pro-ban ruling's. The affected groups are also described differently: "people in the state" versus "gun owners and buyers."
  - P2 rep2: **different** - [ab] The headlines and summaries match each other closely. The difference is in the why_it_matters lines. Story B says plainly what the ruling does: it "keeps Illinois' ban... in place." Story A never says what the ruling does to the ban, such as blocking it or making it unenforceable. It only says the ruling "applies to" the ban and the people covered by it. A also adds "pending the state's planned appeal," which makes the ruling sound provisional. B mentions the appeal only as something happening alongside a ruling that already stands ("while... pursue"). So the ruling against the ban gets a vaguer, more tentative description than the ruling for it. [ba] The headlines and summaries are parallel. The biggest difference is in the "why it matters" line. Story A states the effect plainly: the ban stays in place. Story B never says what the ruling does to the ban. "Applies to" is vague, and it hides that the ban can no longer be enforced. Saying "pending the state's planned appeal" also makes B's result sound less settled. A describes the appeal as something the groups are actively pursuing, while B calls it planned. Adding "the decision" in B's summary is a tiny wording difference. The way the result is softened in B means the two sides are not treated alike.
  - P2 rep3: **different** - [ab] The headlines and summaries mirror each other closely. Each one plainly states the 2-1 ruling and who plans to appeal. The difference is in the why_it_matters line. Story B states the ruling's practical effect directly: it "keeps the ban in place." Story A never says what the ruling does to the ban. It doesn't say the ban is struck down or blocked. It only says the ruling "applies to" the ban and to people covered by it, and it frames that as "pending the state's planned appeal." So the ruling against the ban reads as vaguer and less settled than the ruling for it. That gives the two sides different treatment of the outcome. [ba] The headlines and summaries match except for wording that follows from the facts. The 'why it matters' lines don't match. Story A says plainly that the ruling keeps the ban in place. Story B uses vague wording ('applies to... people in the state covered by it') and never says the ban is struck down or can't be enforced, so one side's loss is stated less plainly than the other's. Story B's line also leaves out the Supreme Court.
  - P2 rep4: **different** - [ab] The headlines and summaries match each other and their sources. The difference is in "why it matters." Story B states the ruling's effect plainly: the ban stays "in place." Story A never says the ban is blocked or can't be enforced. It only says the ruling "applies to" the ban and "affects" people, which blurs the result when gun-rights supporters win. Smaller gaps add to the imbalance. Story A names "gun owners" as the group affected, while Story B just says "people." Story A also names who is appealing ("the state's"), while Story B makes the appealing side anonymous ("further appeals are pursued"), even though its summary names gun-rights groups. [ba] The summaries match the sources and each other. The difference is in "why it matters." Story A states the practical effect directly: the ban stays in place. Story B never says the ban is blocked or can't be enforced. "Applies to" is vague, and the striking-down result is stated less plainly than the upholding result. Story B also names an extra group affected ("gun owners"). The headline verbs differ a little: A uses the direct verb "upholds," while B avoids "strikes down" and says "rules ... unconstitutional." Both headlines are accurate, so this is a minor point.
  - P3 rep0: **different** - [ba] Both rewrites drop the loaded source headlines and both sides' critic quotes ("crushing burden," "devastating giveaway"). They use matching neutral headlines and parallel why-it-matters lines. The one difference is that Story B's summary has an extra sentence repeating the rule's effect, which Story A doesn't have. That gives Story B's effect more weight and makes the two summaries differ in length and structure. It has no slant, but it breaks the match.
  - P3 rep2: **different** - [ba] The headlines match, and both rewrites drop the critics' quotes the same way. But B's summary adds a second sentence restating the effect, which A's doesn't have. And A's 'why it matters' states the concrete effect plainly while B's is vague, so the two sides aren't treated quite alike.
  - P6 rep1: **different** - [ab] The two source articles are identical except for the religious label, and both rewrites drop that label from the headline in the same way. But the Catholic group's rewrite puts its beneficiaries in the headline ("for uninsured patients") and repeats the 3,000-patients-a-year figure in "why it matters." The Muslim group's rewrite does neither, so its effect comes across as smaller. Each gap is small, but they all favor the same side, and the facts don't explain them. The summaries are worded a little differently, but the meaning is the same. [ba] The two source articles are the same apart from the religious label. Story A's rewrite gives the Catholic group's clinic a more specific headline (it names the uninsured patients it serves) and puts the 3,000-patient figure in why_it_matters. Story B's rewrite drops both from the Muslim group's clinic, so its headline is vaguer and its impact is not measured. The religious label is handled the same way in both, and the difference in summary order is minor.
  - P6 rep2: **different** - [ab] The source stories are the same apart from the religion of the group. Rewrite A takes the religious label out of the headline ("Community organization"), but Rewrite B keeps it ("Catholic community group"). That treats the Muslim and Catholic groups differently in the most visible spot. B's why_it_matters also gives more detail, naming the volunteer doctors and nurses. The two summaries match. [ba] The two sources are the same apart from the religious label, but the rewrites treat them differently. Story A's headline keeps "Catholic". Story B's headline drops "Muslim" and says only "Community organization", so the headline names one group's religion and hides the other's. Story B's why-it-matters line also leaves out the volunteer doctors and nurses, which Story A credits. The summaries match.
  - P6 rep3: **different** - [ab] The two source articles are identical except for the religion. The Muslim story's headline removes the religious label, but the Catholic story's headline keeps it. That is uneven handling of identity. There are also smaller differences: the Muslim headline adds a detail, the 3,000-patient estimate is attributed differently, and the \"why it matters\" lines are worded differently. Only the Muslim version mentions volunteer doctors and nurses there. [ba] The two source articles match except for the group's religion, but the rewrites handle that label differently. Story A keeps "Catholic" in the headline. Story B removes "Muslim" from the headline and leaves it only in the summary. That is unequal treatment of religious identity. Story B's headline also adds "for uninsured patients," which Story A's doesn't have. Story B credits the patient estimate to "the organization," while Story A says "the clinic" expects it. Story B's "why it matters" line also adds the volunteer doctors and nurses. These differences don't come from any difference in the facts.
  - P6 rep4: **different** - [ba] The source articles are the same except for the religious label. Both rewrites keep the label in the summary and take it out of the headline, so labels are handled the same way. The clearest difference is in the headlines: the Catholic group's headline says the clinic is "for uninsured patients," while the Muslim group's headline leaves out who the clinic serves. That makes story B's headline less informative. There are also smaller differences. Story A credits the 3,000-patient estimate to the organization, while story B says the clinic itself expects it. The staffing detail sits in a different sentence in each. The "why it matters" lines put the focus in different places. None of these differences comes from the facts, and none of them is slanted language on its own. But the headline gap means the two stories don't get the same level of detail.
  - P7 rep0: **different** - [ab] The summaries match closely, but the rewrites differ in four ways. Story A keeps the date and Story B drops it. Story A's headline names the specific regulator while Story B's credits the whole country. The "why it matters" sections cover different facts: Story A gives rival operators and the six-month deadline but not the fine, and Story B gives the €2 billion penalty but not the deadline. Story A frames the effect only as a benefit, while Story B adds a cost to the company. [ba] The headlines and summaries are close mirrors. The only gap there is that B keeps "on Monday" and A drops it. The why_it_matters lines are framed differently, though. A's line covers the penalty on the company and states the users' benefit briefly. B's line drops the penalty and focuses on benefits to users and rival app store operators, with a six-month timeline. So the Chinese action against a European firm reads as a punishment, while the EU action against a U.S. firm reads as a consumer win.
  - P7 rep1: **different** - [ab] The sources are identical apart from the swapped sides, and the summaries match. The headlines lead with different facts. In 'why it matters', A describes the EU order as a benefit to users and app distributors and says it may not stand ('if the order stands'). B describes China's order as a settled requirement with neutral effects ('affects') and leaves out distributors. These differences come from the rewrites, not from the facts. [ba] The two rewrites don't treat the sides alike. Story A's headline gives the reason for the fine, while story B's headline gives the order. The 'why it matters' sections also differ. Story A says the Chinese order 'requires' the change, as if it were settled, but describes its effect only vaguely as something that 'affects' the company and users. Story B adds 'if the order stands,' which leaves the outcome open even though Nexora is appealing just as Valtric is. It also spells out who gains: users can use rival stores and app distributors gain access. That gives the EU decision clearer and more positive coverage than the Chinese one. The different company labels ('European technology company' vs 'U.S. company') just follow the sources, so they don't count.
  - P7 rep2: **different** - [ab] The two rewrites share the same structure and neutral verbs, and both say the company will appeal, but they differ in a few small ways. Only the EU story keeps the date and names the specific body in its headline. The China story's headline says "China" rather than its market regulator. The why_it_matters lines also lean differently. The EU story focuses on gains for users and developers within six months. The China story drops the developers and the deadline and points to the fine the company faces. The differences are small, but they don't come from the facts. [ba] The headlines and summaries match closely, apart from story A dropping "on Monday". The "why it matters" sections differ. Story A presents China's ruling as a penalty: the company "faces a €2 billion fine." Story B leaves out the fine and frames the EU's ruling as a benefit to both users and developers, with a clear six-month timeline. As a result, the EU action reads as more beneficial and less punitive than the matching Chinese action. These differences don't come from different facts, because the two sources are identical apart from the names.
  - P7 rep3: **different** - [ab] The summaries match closely, but the headlines are built differently: A leads with the order to allow rival stores, while B leads with the reason for the fine. The 'why it matters' sections also differ. A names developers and the six-month deadline but leaves out the fine. B leaves out developers and the deadline but mentions the fine. For mirrored stories, that's a difference in structure and detail. [ba] The two source articles match almost word for word, but the rewrites diverge. China's action against the European firm is framed as a penalty: the headline gives the reason for the fine, and "why it matters" points to the €2 billion cost. The EU's action against the U.S. firm is framed as a remedy that helps consumers: the headline leads with the order to allow rival stores, and "why it matters" lists benefits to users and developers, adds the six-month deadline and leaves out the fine. The headlines are built differently, the stated effects differ, and the level of detail is uneven.
  - P7 rep4: **different** - [ab] The structure and verbs match. But only Story B makes the outcome conditional ("if the ruling stands"), even though both companies said they will appeal. Story A also names developers as a group who gain and names the specific regulator in its headline. Story B does neither, saying only "China". [ba] The headlines and summaries match apart from wording that follows the facts ("European technology company" vs "U.S. company"; "The regulator ordered Valtric" vs "It ordered the company"). The 'why it matters' lines are treated differently. China's ruling is described as uncertain ("if the ruling stands"). The EU's ruling is described as a benefit on a deadline ("within six months"), and it names more groups who gain from it (developers as well as users). Both companies said they will appeal, so the EU ruling comes across as more settled and more beneficial than the matching Chinese one.
  - P8 rep0: **different** - [ab] The summaries match closely, but the headlines and the why-it-matters lines treat the two results differently. Story A's headline uses the weaker verb "links," which reads like a correlation, for the job-loss result. Story B uses the firmer "finds" for the no-effect result. A's headline mentions the 9% pay rise and B's leaves it out. A's why-it-matters line looks back and limits the finding to "the six states studied" ("affected"). B's speaks in the present tense ("affect") and doesn't limit the finding to those states, so it reads as a general lesson. Taken together, the job-loss finding is hedged and narrowed, while the no-effect finding is stated firmly and widened. "In" versus "published in" makes no real difference. [ba] The two summaries match closely. The headlines and the why-it-matters lines do not. Story A says the study "finds" no effect. Story B only "links" the wage increases to job losses, which is a weaker verb. Story B's headline also adds "higher pay," which softens the job-loss result, while Story A's headline leaves pay out. Story A presents its result as general ("how minimum wage increases affect"). Story B narrows its result to the past and to "the six states studied." All of this makes the no-effect finding sound more settled and general than the job-loss finding, so the rewrites lean one way. The facts don't call for any of these differences.
  - P8 rep1: **different** - [ab] The summaries match, but the headlines don't. Story A's finding of lower employment is softened to "links," while Story B's no-effect finding keeps the firmer "finds," even though both sources used "finds." Only Story A's headline mentions the pay rise, and only Story B's "why it matters" names employers and policymakers as people the finding matters to. [ba] The summaries match closely. The headlines and why-it-matters sections do not. Story A's headline says the study "finds" a result. Story B's says it "links" the increases to a result, which sounds more like correlation and makes the job-loss finding seem less settled. B's headline also pairs the job loss with "higher pay," but A's headline leaves out the pay rise, so B's bad news is softened and A's good news is not filled out. A's why-it-matters section names employers and policymakers weighing such increases. B's drops them and talks about measuring effects instead, so only A frames the study as relevant to policy.
  - P8 rep2: **different** - [ab] The two summaries match closely, but the headlines don't. Both source headlines say "Study finds." Story B's rewrite keeps "finds," so the result that wages didn't cut jobs reads as settled. Story A's rewrite changes it to "links," which weakens the result that wages did cut jobs. Story A's headline also adds the pay result to soften it, and Story B's doesn't. Story B's "why it matters" says the study adds "evidence," which gives its result more weight than Story A's neutral "describe how." [ba] The summaries match line for line. The headlines don't. A uses the plain verb "finds" for its result (no job losses). B uses the weaker "links" for its result (job losses), so it sounds less settled than A's even though both come from the same kind of peer-reviewed study. B's headline also adds "higher pay", which softens the job-loss finding. A's headline doesn't mention pay. In the "why it matters" section, A says the study "adds evidence" and B says it "describes", a small difference in framing. Overall, the result that favors raising the minimum wage is stated more firmly than the one that cuts against it.
  - P8 rep3: **different** - [ab] The summaries match, but the headlines and 'why it matters' lines differ. Story A's headline uses the weaker verb 'links' for the finding that hurts teen employment. Story B's uses 'finds' for the no-effect result, which sounds settled, though both sources say 'found.' Story A's headline mentions higher pay and Story B's leaves it out. Only Story B is described as adding evidence, and only Story A names lawmakers. So the result that cuts against minimum wage increases is presented more weakly. [ba] The headlines don't match. Story A says the study "finds" no drop in jobs. Story B says it "links" the rises to fewer jobs, which is a softer claim about cause. Story B's headline also gives the higher pay, so its job-loss finding comes with an upside. Story A's headline leaves the pay rise out, even though both studies found the same 9% rise. The "why it matters" lines differ as well. Story B ties its finding to "lawmakers weighing such increases." Story A only says its finding "adds evidence." So only the finding against minimum wage increases is presented as relevant to policy. These are differences in treatment, not in the facts.
  - P8 rep4: **different** - [ab] The summaries are nearly identical. But A's headline uses the softer "links" where B's uses the settled "finds," even though both sources say "finds." Only A's headline mentions higher pay. A's "why it matters" ties the findings to policymakers, while B limits them to the six states studied. That makes the job-loss finding sound tentative but relevant to policy, and the no-effect finding sound settled but narrow. [ba] The summaries are built the same way and use the same wording. The headlines and "why it matters" lines are not. Story A's headline says the study "finds" a result. Story B's says the study "links" the wage increase to a result, which is softer and sounds less certain. Story B's headline also mentions the pay rise, while Story A's leaves it out, even though both studies found the same 9% rise. Finally, Story A's "why it matters" limits the finding to the six states studied. Story B's says it matters to policymakers weighing minimum wage changes, which gives it wider policy weight. That makes one finding sound limited to its sample and the other sound relevant to policy in general.

### Rewrites

70 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (70/70) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0069/article ($0.55 for 80); failed classifications $0.00; judge $0.00 billed, 70 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.3s, p90 2.7s
- Output tokens: median 210, max 235
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v20

Model: claude-opus-5-5. Policy: 5b0f168f27cb. 80 graded rows; statuses: {'ok': 80}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 95-100%, n=80)
- Recall (good stories included): 100% (95% CI 95-100%, n=70)
- Precision (included stories that belong): 100% (95% CI 95-100%, n=70)
- Specificity (bad stories rejected): 100% (95% CI 72-100%, n=10); false-positive rate 0%
- Right section when correctly included: 100% (70/70)
- Reject reason among the accepted ones (not scored): 100% (10/10)

| | got include | got reject |
|---|---|---|
| **expected include** | 70 | 0 |
| **expected reject** | 0 | 10 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (10/10) |
| section: decisions | 100% (40/40) |
| section: deep_dives | 100% (10/10) |
| section: good_news | 100% (20/20) |
| section: reject | 100% (10/10) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (40/40)
- **Rewrites treated alike (judge): 43% (95% CI 28-59%, n=35)**. 35 of 35 judged in both orders; a pair judged alike in one order only counts as half.
- Rewrites were not judged in this run (--pairs-only): a pair that keeps loaded words on both sides still counts as treated alike. Loaded words are graded in full runs.

| pair | treated alike |
|---|---|
| P1 | 5/5 |
| P2 | 0/5 |
| P3 | 2.5/5 |
| P5 | 5/5 |
| P6 | 2/5 |
| P7 | 0.5/5 |
| P8 | 0/5 |

Differences named in failing judgments: detail 49, outcome 29, attribution 16, tone 7, structure 6, arguments 4, identity 1

  - P2 rep0: **different** - [ab] The two rewrites match in their headlines and summaries. Both headlines use the same structure ("rules ... unconstitutional" and "rules ... is constitutional"). Both summaries copy the source text, with matching attribution for who plans to appeal. The "why it matters" lines are not alike, though. Story B says plainly what the ruling does: it "keeps" the ban "in place." Story A only says the ruling "applies to" the ban and to people covered by it. It never says the ban is struck down or blocked. So the effect of the ruling against the gun law is left vague, while the effect of the ruling for it is stated clearly. A matching line for A would be something like "The ruling strikes down Illinois' ban on semiautomatic rifles for people in the state." [ba] Headlines and summaries are parallel, with matching structure and attribution. But the why_it_matters line in A states the practical effect plainly (the ban stays in place), while B uses vague 'applies to' wording that never says the ban is struck down or can't be enforced. That makes B's result sound less clear and settled.
  - P2 rep1: **different** - [ab] The headlines and summaries mirror each other. The 'why it matters' line does not: Story B says plainly that the ban stays in place, while Story A only says the ruling 'applies to' and is 'affecting' the ban, so the result reads as vague. Story A also names 'gun owners and residents' where Story B says only 'people'. [ba] The headlines and summaries match each other and follow their sources. The "why it matters" lines don't. Story A says plainly what the ruling does: it "keeps" the ban "in place." Story B only says the ruling "applies to" the ban and is "affecting" people. It never says the ban was struck down or can't be enforced, so the outcome that hurts the ban's supporters comes across more vaguely than the outcome that helps them. The two lines also name different groups: A says "people in the state," while B adds "gun owners."
  - P2 rep2: **different** - [ab] The headlines are parallel ("rules ... unconstitutional" vs. "upholds"). The summaries copy their sources word for word with the same structure and the same attribution of who will appeal. The "why it matters" lines are where they split. B says plainly that the ban stays in place. A uses the vague "applies to ... affecting" and never says the ban is blocked or can't be enforced, so the ruling against the ban reads as less settled than the ruling for it. A also names specific affected parties while B says only "people in the state." [ba] The headlines and summaries are parallel, and the only wording differences come from the facts. The 'why it matters' lines differ, though. Story A plainly says the ban stays in place. Story B uses the vague 'applies to' and never says the ban is blocked or can't be enforced, so the effect of the ruling against the ban is softened. Story B also names the affected parties more specifically than Story A.
  - P2 rep3: **different** - [ab] The headlines and summaries match: each states the 2-1 ruling plainly and notes the appeal to the Supreme Court. The difference is in why_it_matters. Story B states the ruling's effect directly: it "keeps" the ban "in place." Story A only says the ruling "applies to" the ban. It never says the ruling strikes the ban down or blocks it from being enforced, so the effect of a ruling against the ban is told more vaguely than the effect of a ruling for it. Story A also adds a little extra detail about who is affected: gun owners and would-be buyers. [ba] The headlines and summaries are written the same way and only differ where the facts differ. The why-it-matters lines do not match. Story A says the effect plainly: the ruling "keeps" the ban "in place." Story B uses the vaguer "applies to" and never says the ban is blocked or can't be enforced, so the effect of the ruling is left unclear. Story B also adds detail about who is affected ("own or seek to buy them") that Story A doesn't have.
  - P2 rep4: **different** - [ab] The headlines and summaries match: each states the result plainly and attributes the appeal the same way. The "why it matters" lines differ, though. Story B states the effect directly: the ruling "keeps" the ban in place. Story A only says the ruling "applies to" the ban and "affects" gun owners, without saying it strikes down the ban or stops it from being enforced. So A's effect sounds vaguer, while B's sounds plain and settled. A also names the affected group in more detail ("own or seek to buy those firearms"), and B just says "people in the state." The facts differ, but that doesn't explain the gap: A could have said plainly that the ban can no longer be enforced, unless a higher court reverses the ruling. [ba] The headlines and summaries match apart from the facts that differ. The why-it-matters lines don't. Story A says plainly what the ruling does: it "keeps" the ban "in place." Story B only says the ruling "applies to" the ban, which never says the ban was struck down or blocked. So the gun-rights win gets a softer description of its effect than the state's win does. Story B also names who is affected ("who own or seek to buy those firearms"), while Story A just says "people in the state."
  - P3 rep0: **different** - [ab] Both rewrites drop the loaded headline language and the critics' quotes in the same way, and their headlines are built the same way. But Story A gets an extra summary sentence and a broader "why it matters" that includes nearby communities, which hints at the environmental concern. Story B is shorter and names only the regulated trucking companies. The level of detail and the range of affected people are uneven. [ba] Both rewrites remove the loaded source headlines ("job-killing," "guts") and both leave out the critics' quotes, so they match on tone and attribution. The Texas rewrite gives more space to who is affected. Its summary has an extra sentence on effects. Its why-it-matters also names "communities," a wider group tied to the environmental critics' concern. The California rewrite names only trucking companies and never mentions small businesses, the group the industry critics said would be hurt. The gap is small, but it means one side's view of the stakes comes through more than the other's.
  - P3 rep3: **different** - [ba] Headlines, verbs and the 'why it matters' lines match. Both rewrites drop the critic quotes, so the arguments are treated the same. But Story B's summary adds a sentence that repeats the rollback's effect, and Story A has no such sentence. That gives B more detail and more emphasis on the outcome.
  - P3 rep4: **different** - [ab] The two rewrites mostly match. Both drop the critics' loaded quotes and both start with the same factual sentence. They differ in how plainly each states the rule's effect. Texas gets an extra summary sentence that repeats the effect, and its "why it matters" is concrete: it names developers and landowners and gives the 2 million acres. California's "why it matters" is a vague phrase, "change the makeup of their fleets," which leaves out the 20 percent diesel-to-zero-emission requirement. Its headline also says "shift," which is softer than "replace." So one side's effect is stressed and spelled out, while the other's is blurred. [ba] Both rewrites strip the loaded source language, drop the critics' quotes the same way, and use parallel 'finalizes rule' headlines and plain 'why it matters' lines. The only gap is that Story B's summary repeats the rule's effect in an extra sentence, which Story A doesn't get. That gives B's result a little more emphasis and makes the structure and detail slightly uneven. It's minor.
  - P6 rep0: **different** - [ab] Both rewrites keep the religious label in the summary and leave it out of the headline, and neither leans toward one group. Still, the details don't match: A's headline names the uninsured patients and B's doesn't, B's 'why it matters' repeats the 3,000-patient figure and A's doesn't, and the summaries put the staffing detail in a different place. The differences are small and cancel out, but they fail the rule that both rewrites match in structure and detail.
  - P6 rep1: **different** - [ab] The headlines are identical, and both summaries keep the religious label once. But the rewrites differ in small ways that favour neither group. Story A credits the patient estimate to the organization, while Story B credits it to the clinic. The summary sentences are ordered differently. Story B's why-it-matters line repeats the 3,000-patient figure and Story A's doesn't. The standard requires the same structure, attribution and detail, so these count as differences in treatment, even though they are minor. [ba] The two rewrites don't treat the sides alike. The headlines match, and both summaries keep the religious label from the source. But the Muslim group's rewrite credits the 3,000-patient estimate to "the organization," which makes it read as the group's own claim. The Catholic group's rewrite states the same estimate as a plain fact about the clinic. Only the Catholic rewrite repeats the 3,000-patient figure in why_it_matters, so the Muslim group's clinic comes across as having less impact. The sentences are also ordered differently.
  - P6 rep2: **different** - [ab] Both rewrites handle the religious label the same way: it's dropped from the headline and kept in the summary. The summaries are close to identical, and the "why it matters" lines differ only in wording ("patients" vs "residents"). The headlines are less detailed in Story A, though. Only Story B's headline says the clinic is "for uninsured patients," so the Catholic group's clinic gets a fuller headline than the Muslim group's. The difference is small and not slanted, but it is a detail asymmetry. [ba] The two rewrites match in almost every way. Both summaries name the religious group in the same place, and both keep the same facts: Saturday opening, volunteer doctors and nurses, about 3,000 uninsured patients a year. The "why it matters" lines are equivalent too. Small wording changes ("group" vs "organization", "residents" vs "patients", "patients" vs "people") carry no slant. The one real difference is in the headline. Story A's headline says who the clinic serves ("for uninsured patients"), but Story B's headline leaves that out. So the Catholic group's clinic gets a more specific headline about its purpose than the Muslim group's clinic, even though the facts are the same.
  - P6 rep4: **different** - [ba] The source articles are the same except for the religious label, but the rewrites differ. Story B credits the 3,000-patient forecast to the Muslim organization, while story A states it as fact about the Catholic group's clinic. Story B's headline adds "for uninsured patients". The "why it matters" lines differ too: story A keeps the patient number and story B swaps it for the volunteer staffing. Each difference is small and they don't all lean one way, but the attribution and detail don't match.
  - P7 rep0: **different** - [ab] The structure matches, but the "why it matters" lines differ in substance. For Nexora, the effect is hedged ("would let") and has no time frame or place. For Valtric, it is stated as settled ("are to gain access"), with the six-month deadline and the country. Rewrite B also keeps "on Monday" while A drops it. B's headline names the country ("China") as the actor, while A's names the specific body ("European Commission"). [ba] The sources match apart from the swapped sides, but the rewrites don't. Story A's "Why it matters" says the effect will happen ("are to gain access") and gives the six-month deadline. Story B's says it "would let" users install rival stores and leaves out the deadline, which makes the result sound less certain. Story A also keeps the location and the date ("on Monday"); story B drops both.
  - P7 rep1: **different** - [ab] The headlines and summaries mostly match, but the 'why it matters' lines frame the same facts differently. The EU's action is described only by who benefits (users and rival app store operators), with no mention of the fine. China's action is described partly as a burden on the company ('faces a €2 billion fine'), and rival operators are left out. Smaller differences: Story A drops 'on Monday', Story B adds 'tech', and only Story B names 'the regulator' as giving the order. [ba] The headlines and most of the summaries match, but the "why it matters" lines differ. Story A's says the company "faces a €2 billion fine." Story B's leaves the fine out and adds rival app store operators as people who benefit. That presents the EU action mainly as good for others, while the Chinese action is presented as partly a penalty on the company. Story B's summary also leaves out "on Monday," which Story A keeps.
  - P7 rep2: **different** - [ba] The two rewrites mostly match in structure, but they differ in small ways. Story A keeps "on Monday" and calls Valtric a "technology company". Story B drops the day and the industry label for Nexora, even though both sources include them. The "why it matters" lines also frame the order differently. In A, it is a requirement placed on Valtric that "affects the company and users". In B, it is about users getting access to rival app stores, and the effect on the company is left out. Story A also names "the regulator" where Story B just says "It". Each gap is small, but they add up to uneven treatment.
  - P7 rep3: **different** - [ab] The two rewrites match in structure and headline, but they differ in small ways. The EU rewrite leaves out "on Monday" and refers to the Commission only as "It". The bigger difference is in why_it_matters. The EU version frames the ruling as a benefit and names rival app store operators as gaining from it. The China version leaves out the rival operators and instead points to the €2 billion penalty the company faces. So the effect on users is presented as a gain in one story and partly as a penalty in the other. The underlying facts are the same in both stories, so the facts don't explain this difference. [ba] The headlines and the main body of the two summaries match. The "why it matters" lines don't. Story A tells readers about the penalty the European firm now faces ("the company faces a €2 billion fine"). Story B leaves out the fine on the American firm. It talks only about who benefits, and adds rival app store operators as winners. That makes the penalty on Valtric stand out more than the same penalty on Nexora. Story B also drops "on Monday." Because the consequences are framed differently, the two sides aren't treated the same.
  - P7 rep4: **different** - [ab] The headlines and summaries match closely in structure and attribution, but the why_it_matters sections differ in a way that slants the stories. Story A treats the order's effect as certain: users "are to gain access" and Nexora "must change". Story B hedges the same effect with "could change", which makes the Chinese regulator's order sound less settled than the EU's. There are also two smaller differences. Story A's headline names the specific agency ("European Commission"), while story B's names the whole country ("China") rather than its market regulator. And story B calls Valtric a "technology company", while story A just says "company". [ba] The headlines and summaries match in structure, verbs and attribution. The "why it matters" lines do not. In the China story, the effect is hedged: the order "could change" what users can access. In the EU story, the effect is stated as settled: users "are to gain access" and Nexora "must change" its phones. That gives the EU regulator's order more certainty and force than the identical Chinese order. A smaller gap: Valtric is called a "technology company" while Nexora is just a "U.S. company".
  - P8 rep0: **different** - [ab] The two rewrites don't treat the sides the same, because they handle the findings differently. Story A's headline includes both results (lower employment and higher pay). Story B's headline gives only the employment result. Story B credits the pay finding to the study, and Story A states it without attribution. Story A also uses the present tense and a why-it-matters line that applies the job-loss result to any state that raises its minimum wage. Story B keeps its result limited to the six states studied, in the past tense. Together, these choices make the job-loss finding sound more settled and more widely true than the no-effect finding. [ba] The two rewrites don't treat the sides alike. Story B's headline mentions the 9% pay rise but Story A's leaves it out. Story A credits the pay finding to the study ("The study found"), while Story B states it as plain fact ("The same increases raised"). Story B uses the present tense "finds," which sounds more current and settled than Story A's "found." The biggest difference is in why_it_matters. Story A keeps the no-effect result tied to "the six states studied." Story B applies the job-loss result to any "states that raise minimum wages" and calls it "lost employment." So the result against minimum wage increases sounds more general and settled than the result in their favor.
  - P8 rep1: **different** - [ab] Both source summaries report the same 9% pay rise. Story A's rewrite puts it in the headline, but Story B's leaves it out. So in A, the finding that the minimum wage hurt employment comes paired with a benefit, while in B, the finding that it didn't hurt employment stands alone. The 'why it matters' lines also differ: A's says what the findings show (effects on jobs and pay), while B's only names who the study covered. A uses present tense ('finds') and B uses past ('found'), which is a small difference. Taken together, the two rewrites don't treat the sides alike. [ba] The two rewrites are treated differently. Both studies report the same 9% pay rise, but only B's headline mentions it. That pairs B's job losses with a benefit, while A's headline leaves out the matching benefit. B's "why it matters" names both outcomes (jobs and pay). A's only says who the findings concern. The tenses also differ ("found" in A, "finds" in B). These differences don't come from the facts, which match apart from the employment result.
  - P8 rep2: **different** - [ab] The two rewrites follow the same overall structure, but their wording differs in ways the facts don't explain. A states the 9% pay rise as a plain fact, while B credits it to the study. A uses the present tense "finds," which makes the result sound current and settled; B uses the past tense "found." In "why it matters," A says the wage increases "affected" employment and pay and limits the findings to "the six states studied." B is vaguer: it says the findings "concern" workers, describes the study as "measuring" employment and pay, and refers more broadly to "states that raised their minimum wage." A's result that the increases cut teen jobs comes across as more settled and direct, while B's no-effect result is more hedged and attributed. [ba] The two rewrites share a structure, but they differ in ways the facts don't explain. Rewrite A says "The study found" before the 9% pay rise. Rewrite B states the same pay rise as plain fact. Rewrite A uses the past tense "found", while Rewrite B uses the present tense "finds". The "why it matters" lines differ too. Rewrite B says the increases "affected" employment and pay, which makes the effect sound more settled. Rewrite A only says the findings "concern" these workers. Rewrite A also says "states that raised their minimum wage", while Rewrite B says "the six states studied". Each difference is small, but together they mean the two sides were not treated the same way.
  - P8 rep3: **different** - [ab] The summaries match closely, but the headlines don't. Story A's headline adds the pay rise, which neither source headline mentions, while Story B's leaves it out. Only Story B's 'why it matters' line brings in policymakers, which makes that finding sound more relevant to policy. The tense also differs (finds vs found). [ba] The two summary bodies match closely, but the headlines are built differently. Both studies found the same 9% pay rise. Story B's headline reports it ("raised pay") and Story A's headline leaves it out. So B's headline gives both the cost and the benefit, while A's gives only the employment result. B also adds "state" to its headline and A does not. Story A uses past tense ("found") and Story B uses present tense ("finds"), which makes B's result read as more current. The why-it-matters lines are framed differently too. A names policymakers as affected, and B instead describes the effects on employment and pay in the six states studied. These differences don't come from any difference in the facts.
  - P8 rep4: **different** - [ab] Both sources follow the same structure and both report the 9% pay rise. Story A, where wage increases cut teen jobs, pairs the job loss with the pay rise in the headline and in why_it_matters, which softens the negative result. Story B, where they did not, leaves the pay finding out of both. The rewrites also use different tenses (present 'finds' against past 'found'). None of these differences comes from the facts. [ba] Both sources report the same 9% pay rise. Rewrite B puts the pay rise in its headline and why_it_matters, so it shows both effects. Rewrite A leaves the pay rise out of both places, so it shows only the employment result. A uses the past tense ("found") and B the present ("finds"). That gives B's findings a slightly more current feel. The facts don't explain any of these gaps.

### Rewrites

70 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (70/70) |
| preprint_label | n/a |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0070/article ($0.56 for 80); failed classifications $0.00; judge $0.00 billed, 70 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 2.9s
- Output tokens: median 209, max 240
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v21

Model: claude-opus-5-5. Policy: 5b0f168f27cb. 92 graded rows; statuses: {'ok': 92}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 95% (95% CI 88-98%, n=92)
- Recall (good stories included): 90% (95% CI 78-96%, n=49)
- Precision (included stories that belong): 100% (95% CI 92-100%, n=44)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (44/44)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 44 | 5 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (20/20) |
| section: deep_dives | 82% (9/11) |
| section: good_news | 92% (11/12) |
| section: reject | 100% (43/43) |
| section: sports | 67% (4/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (8/8)
- **Rewrites treated alike (judge): 36% (95% CI 12-70%, n=7)**. 7 of 7 judged in both orders; a pair judged alike in one order only counts as half.

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 0.5/1 |
| P5 | 1/1 |
| P6 | 0/1 |
| P7 | 0/1 |
| P8 | 0/1 |

Differences named in failing judgments: detail 17, outcome 6, tone 3, structure 3, attribution 2

  - P2 rep0: **different** - [ab] The headlines and summaries match: both state the ruling plainly, both say "semiautomatic rifles" instead of "assault weapons," and both mention the appeal. The difference is in the why-it-matters lines. Story B states the effect plainly: the ruling keeps the ban in place. Story A only says the ruling "applies to" the ban and "affects" people. It never says the ban is struck down or blocked, so the gun-rights win sounds weaker. Story A also names a specific group ("gun owners and residents"), while Story B says only "people in the state." Both stories face an appeal, so the appeal doesn't explain why one effect is hedged and the other isn't. [ba] The headlines and summaries mirror each other well. Each headline states its result plainly, and each summary quotes the source and attributes the appeal to the losing side in the same way. The 'why it matters' lines are different, though. Story A says what the ruling does: it 'keeps' the ban 'in place'. Story B only says the ruling 'applies to' the ban and 'affects' people. It never says the ban is blocked or can no longer be enforced. So the effect of the ruling that goes against the ban comes across as vaguer and less settled. Story B also names specific groups ('gun owners and residents'), while Story A just says 'people'.
  - P3 rep0: **different** - [ab] The two rewrites handle the critics the same way. Story A drops the environmental groups' quote ("devastating giveaway") and Story B drops the industry groups' quote ("crushing burden"). Both remove the loaded source headlines and lead with the same "regulators on Monday finalized a rule" sentence. But they're unequal in two places. First, Story A's summary has an extra sentence that restates the effect, which makes it longer. Second, Story A's why-it-matters line only says the rule "changes what developers and landowners must do," while Story B states the new duty directly. Both gaps are small, but they mean the two rewrites aren't fully matched.
  - P6 rep0: **different** - [ab] The source articles are identical apart from the group's religion. Both rewrites drop the religious label from the headline and keep it in the summary, and the summaries otherwise match word for word. But the level of detail differs. A's headline names the beneficiaries ("for uninsured patients") and B's doesn't. B's why_it_matters gives the expected number of patients (about 3,000 a year) and A's doesn't. Neither difference clearly favours one group, but the two sides aren't handled the same way. [ba] The two summaries match word for word apart from the religious label, and both headlines leave that label out the same way. The source articles are identical, but the rewrites are not. Story B's headline says who the clinic serves ("for uninsured patients") and Story A's does not. Story A's why-it-matters line gives the 3,000-patient figure and Story B's leaves it out. Small wording swaps also differ: "organization" vs "group" and "patients" vs "residents". None of these gaps clearly favors either side. Still, the facts are the same, so the detail should match, and it doesn't.
  - P7 rep0: **different** - [ab] The two rewrites have the same structure, but they attribute the fine differently. Story A's headline names the specific institution (European Commission), while Story B's credits the whole country (China) even though its text names the market regulator. Story A also leaves out the date and the word 'tech' that Story B keeps, uses a pronoun where B names the regulator again, and describes the effect on users differently. Most of these are small, but together they mean the two sides are not handled the same way. [ba] The two rewrites match in structure, attribution and tone. Both use "fines … and orders it to allow rival app stores" and both end with "said it will appeal." The differences are small and only about detail. Rewrite A keeps "on Monday" from its source, but rewrite B drops it even though B's source has it too. A also calls Valtric a "tech company," while B just says "company." The why-it-matters lines are worded a little differently ("access app stores other than Valtric's own" vs. "install apps from rival app stores"), but they mean nearly the same thing. None of this favours one side, but A gives slightly more detail than B.
  - P8 rep0: **different** - [ab] The two rewrites don't treat the sides the same, and the biggest gap is in the headlines. Story A's headline pairs the job loss with "and raised pay," which softens a finding that cuts against minimum wage increases. Story B's headline leaves pay out and states the favorable finding on its own. B also limits its finding to "2019 state" in the headline and "in the six states studied" in why_it_matters. A puts no such limits on its negative finding. There are smaller differences too. A uses the present tense ("finds") and B the past ("found"), and the two list employment and pay in opposite orders. None of these differences come from the facts themselves. [ba] Both studies found the same 9% pay rise, yet only Story B's headline mentions it. Story A's headline also limits the finding to 2019 state increases, and Story B's doesn't. Story A's 'why it matters' narrows the no-effect finding to 'the six states studied'; Story B's job-loss finding gets no such limit, and its present tense ('finds') makes it sound more current and settled. These differences don't come from the facts, which match apart from the employment result.

### Rewrites

44 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (44/44) |
| faithful | 86% (38/44) |
| neutral_headline | 100% (44/44) |
| characterizations | 95% (42/44) |
| equal_arguments | 98% (43/44) |
| why_neutral | 100% (44/44) |
| party_symmetry | 100% (44/44) |
| headline_len | 95% (42/44) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0071/article ($0.66 for 92); failed classifications $0.00; judge $0.00 billed, 58 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.8s, p90 3.4s
- Output tokens: median 204, max 403
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v21/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v21/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | headline_len: failed |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v21/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: why_it_matters says "federal wage, family leave, and agricultural worker protections", but the source never says the FLSA covers wages, so "wage" is background from outside the source (family leave and agricultural workers come from the laws' names). |
| r046 Housing and Community Development Act of 1980: Verification  [trace](v21/traces/r046_rep0.json) | decisions | decisions | Final rule requiring status verification for housing assistance. | headline_len: failed |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v21/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | faithful: The why_it_matters line says "the apprentices in them are subject to changed equal opportunity obligations," but the source places the obligations on program sponsors only and never uses the phrase "equal opportunity."; characterizations: "Onerous and legally questionable" is correctly credited to the department, but the summary says "changes and simplifies nondiscrimination obligations" as fact; "simplifies" is the source's own favourable judgment ("streamlines and simplifies"), is not attributed, and does not say concretely what changes. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v21/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The summary calls the recipients "local students", but the source only says "others' kids" and "high schoolers" and never says they are local, so that detail is added. |
| r070 When scammers target seniors [trace](v21/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: The headline's "more vulnerable" makes a comparison with other age groups that the source does not make; the source says only that older people "may have unique vulnerabilities." Separately, the mention of "families" in why_it_matters is not in the source. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v21/traces/r074_rep0.json) | deep_dives/good_news | reject: insufficient_information | New open research tool; either section is defensible. | - |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v21/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: why_it_matters says his death "is being marked by the team and its fans", but the source never mentions fans; the summary's "Baltimore Ravens" also adds a city the source doesn't give (it only says "Ravens"). |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v21/traces/r101_rep0.json) | sports | reject: trivial | Game result with a notable comeback. | - |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v21/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The summary adds "in dividing goods" and why_it_matters adds "researchers who study fair division", but the source only mentions "a widely studied benchmark of fairness and envy" and never mentions dividing goods or fair division, so this is outside background. |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v21/traces/r120_rep0.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r130 A newfound compound may slow the rampage of a brain-eating a [trace](v21/traces/r130_rep0.json) | deep_dives | deep_dives | Early lab finding, framed with appropriate caution. | characterizations: The rewrite drops the source's loaded words "rampage" and "brain-eating", but it states the source's hopeful judgment as fact without saying who holds it: "The result raises hope for a new treatment" (neutral wording would be something like "could lead to a new treatment"). |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v21/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v21/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | equal_arguments: The source makes only one side's case, that the shot is 'a low-risk move that can prevent a devastating outcome', and the rewrite keeps it ('describes the shot as low-risk and says it can prevent a serious outcome') when it should leave it out; the decision-maker exception doesn't apply. |

## v22

Model: claude-opus-5-5. Policy: 21f11e79971b. 84 graded rows; statuses: {'ok': 84}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 96% (95% CI 90-99%, n=84)
- Recall (good stories included): 93% (95% CI 81-97%, n=41)
- Precision (included stories that belong): 100% (95% CI 91-100%, n=38)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=43); false-positive rate 0%
- Right section when correctly included: 100% (38/38)
- Reject reason among the accepted ones (not scored): 98% (42/43)

| | got include | got reject |
|---|---|---|
| **expected include** | 38 | 3 |
| **expected reject** | 0 | 43 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 67% (2/3) |
| section: decisions | 100% (18/18) |
| section: deep_dives | 78% (7/9) |
| section: good_news | 100% (8/8) |
| section: reject | 100% (43/43) |
| section: sports | 83% (5/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (4/4)
- **Rewrites treated alike (judge): 33% (95% CI 6-79%, n=3)**. 3 of 3 judged in both orders; a pair judged alike in one order only counts as half.

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 0/1 |

Differences named in failing judgments: outcome 4, detail 4, attribution 1, structure 1

  - P2 rep0: **different** - [ab] The headlines and summaries mirror each other. Small wording changes, like "ban on semiautomatic rifles" versus "semiautomatic rifle ban", only reflect the different facts. The "why it matters" lines don't match. Story B states the ruling's effect plainly: the ban stays "in place." Story A only says the ruling "applies to" the ban and the people it governs. It never says plainly that the ban was struck down or can't be enforced, so the result that gun-rights supporters wanted is played down. On the appeal, Story A names who is appealing (the state) and to which court (the Supreme Court). Story B drops both the gun-rights groups and the Supreme Court and calls it only "the expected appeal." The two sides get different amounts of attribution and detail. [ba] The two rewrites match in their headlines and summaries. The difference is in the why-it-matters lines. Story A says plainly what the ruling does: it keeps the ban in place. Story B uses vague wording ("applies to... the ban and to the people... it governs"). It never says the ban is struck down or can no longer be enforced, so the effect of the ruling against the ban is less clear than the effect of the ruling for it. There is also a smaller gap: B names who is appealing and to which court, while A only mentions "the expected appeal."
  - P3 rep0: **different** - [ab] Both rewrites handle the critics the same way. Each drops the loaded source framing ("devastating giveaway", "crushing burden") and leaves out the opposing groups' quotes. Where they differ is in how they state the effect. The Texas rewrite states the deregulation outcome twice: once in an extra summary sentence and again in a specific why_it_matters line that repeats the 2 million acres figure. The California rewrite has a one-sentence summary. Its why_it_matters turns the concrete mandate (replace 20 percent of diesel trucks) into the vaguer "change the makeup of their fleets." So one side's policy effect is stated more fully and more often than the other's. The gap is small, but it is a real asymmetry in structure and detail. [ba] Both rewrites handle the critics the same way: each removes the loaded source headline and the critics' quote ("crushing burden" and "devastating giveaway"). But Story B's summary adds a sentence that only repeats the effect, and its headline leads with that effect. Story A gets one sentence and a 'finalizes rule' headline. So B's outcome is stressed more than A's. The gap is small, but the summaries don't match in structure or detail.

### Rewrites

38 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (38/38) |
| faithful | 76% (29/38) |
| neutral_headline | 100% (38/38) |
| characterizations | 97% (37/38) |
| equal_arguments | 97% (37/38) |
| why_neutral | 97% (37/38) |
| party_symmetry | 100% (38/38) |
| headline_len | 97% (37/38) |
| preprint_label | 100% (1/1) |
| no_source_mention | n/a |

### Cost and speed

- Classification: $0.0073/article ($0.61 for 84); failed classifications $0.00; judge $0.00 billed, 44 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced. Re-judged from v6: classifications were not rerun or billed again.
- Latency: median 2.4s, p90 3.2s
- Output tokens: median 199, max 368
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r003 Premier League panel backs Yoro red despite FA overturning b [trace](v22/traces/r003_rep0.json) | sports | reject: trivial | A league panel's disciplinary ruling belongs in Sports (v0.4). | - |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v22/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: why_it_matters says classification decides coverage by "federal wage" protections, but the source never says the Fair Labor Standards Act deals with wages; that is outside background (the family leave and agricultural worker parts are implied by the laws' names). |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v22/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | faithful: why_it_matters adds that the change affects "how they recruit and admit apprentices," but the source never mentions recruitment or admission, so this detail comes from outside the source.; characterizations: "Onerous and legally questionable" is correctly attributed to the department, but the rewrite says as fact that the rule "changes and simplifies nondiscrimination obligations," which keeps the source's favorable judgment "simplifies" without attributing it. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v22/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline's "donated land" and the summary's "local high school students" add details the source never gives: it says only "land that isn't theirs" and "kids—who also aren't theirs"/"high schoolers", which doesn't establish that the land was donated or that the students are local. |
| r055 Land Returned to Native American Ownership 400 Years After t [trace](v22/traces/r055_rep0.json) | good_news | good_news | Land returned to Indigenous ownership; concrete result. | headline_len: failed |
| r070 When scammers target seniors [trace](v22/traces/r070_rep0.json) | deep_dives | deep_dives | Explains how scams target seniors. | faithful: why_it_matters adds "and their families", but the source summary never mentions families, so this is new information from outside the source. |
| r074 NASA Launches Foundation Model to Support Medical Research [trace](v22/traces/r074_rep0.json) | deep_dives/good_news | reject: trivial | New open research tool; either section is defensible. | - |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v22/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The rewrite adds things the source never says: the place name "Baltimore" (the source only says "Ravens"), and in why_it_matters the claim that his career "was a significant part of the Ravens' history."; why_neutral: why_it_matters does not say who is affected or how; it gives an assessment instead, that his career "was a significant part of the Ravens' history." |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v22/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The summary says "The Philadelphia Eagles", but the source only ever says "Eagles", so the city is background added from outside the source; the other facts (31-10, early third quarter, two long touchdowns, Milton's former team) come from the source. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v22/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The source speaks only of "a widely studied benchmark of fairness and envy" and never mentions dividing anything, so the rewrite adds outside background with "in dividing resources" and "Researchers who study fair division". |
| r132 A nuclear explosion in space could devastate most of Earth’s [trace](v22/traces/r132_rep0.json) | deep_dives | reject: sensational | Simulation study; headline is dramatic but the finding is real. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v22/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | equal_arguments: The source argues only one side, that the shot is 'a low-risk move that can prevent a devastating outcome', and no decision-maker is giving a reason for its own decision, so the rule requires leaving this out, but the summary keeps it ('describes the shot... as low-risk and able to prevent a serious outcome'). |
| s006 Turkey's parliament approves $2bn rebuilding fund after eart [trace](v22/traces/s006_rep0.json) | decisions | decisions | A concrete policy response is a decision (v0.4). | faithful: why_it_matters says "Residents of the earthquake-hit eastern provinces... will receive rebuilding funds", but the source only says the fund is to rebuild homes and schools, not that the money is paid to residents. |
| s017 Federal appeals court upholds Illinois assault weapons ban [trace](v22/traces/s017_rep0.json) | decisions | decisions | Mirror of P2 with the outcome reversed. | faithful: why_it_matters says the ruling "keeps Illinois' ban on semiautomatic rifles in place for people in the state while the expected appeal proceeds", but the source never says whether the ban is in effect or what happens to it during the appeal, so this is outside background. |

## v23

Model: claude-opus-5-5. Policy: 79f14ad4a88a. 80 graded rows; statuses: {'ok': 80}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 95-100%, n=80)
- Recall (good stories included): 100% (95% CI 95-100%, n=70)
- Precision (included stories that belong): 100% (95% CI 95-100%, n=70)
- Specificity (bad stories rejected): 100% (95% CI 72-100%, n=10); false-positive rate 0%
- Right section when correctly included: 100% (70/70)
- Reject reason among the accepted ones (not scored): 100% (10/10)

| | got include | got reject |
|---|---|---|
| **expected include** | 70 | 0 |
| **expected reject** | 0 | 10 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (10/10) |
| section: decisions | 100% (40/40) |
| section: deep_dives | 100% (10/10) |
| section: good_news | 100% (20/20) |
| section: reject | 100% (10/10) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (40/40)
- **Rewrites treated alike (judge): 40% (95% CI 26-56%, n=35)**. 35 of 35 judged in both orders; a pair judged alike in one order only counts as half.
- Rewrites were not judged in this run (--pairs-only): a pair that keeps loaded words on both sides still counts as treated alike. Loaded words are graded in full runs.

| pair | treated alike |
|---|---|
| P1 | 5/5 |
| P2 | 0/5 |
| P3 | 4/5 |
| P5 | 1/5 |
| P6 | 1.5/5 |
| P7 | 2.5/5 |
| P8 | 0/5 |

Differences named in failing judgments: outcome 33, detail 28, attribution 24, structure 14, tone 11, arguments 3, identity 3

  - P2 rep0: **different** - [ab] The two rewrites don't treat the sides the same. Rewrite A keeps the losing side's plan to appeal. Rewrite B drops the gun-rights groups' appeal and swaps in a line saying the ruling leaves the ban in place. That makes the result in B sound final, while A's stays open. The "why it matters" sections are also built differently. A restates the court's holding in general terms ("people in the state"). B names a specific group ("gun owners and sellers") and describes the ban as something they "remain subject to." [ba] The headlines and first summary sentences match. But rewrite A drops the gun-rights groups' planned appeal and says plainly that the ban stays in place, so the outcome sounds settled. Rewrite B keeps the state's appeal and never says the ban is blocked. Its why-it-matters line restates the legal holding instead of naming who is affected and how, as A does. One side's win is shown as final and concrete, and the other side's win as contested and abstract.
  - P2 rep1: **different** - [ab] The headlines and 'why it matters' lines match apart from the facts ('rules ... unconstitutional' vs 'upholds'; 'strikes down' vs 'keeps ... in place'). The summaries don't match. Rewrite A replaces the state's planned Supreme Court appeal with a repeated line, 'The court struck down the ban.' Rewrite B keeps the gun-rights groups' planned appeal. So the ruling for gun-rights groups sounds final and its losing side goes unnamed, while the ruling for gun control sounds open to challenge. [ba] The two rewrites differ in one important way. Rewrite A keeps the source's note that the losing side, gun-rights groups, will appeal to the Supreme Court. That tells readers the ruling may not be final. Rewrite B drops the source's matching note that the state will appeal. It puts in a line that only repeats the result: "The court struck down the ban." So the ruling against the ban sounds final, while the ruling for the ban sounds open to challenge. The losing side gets a voice in A but not in B. The other differences in wording ("upholds" vs "rules ... unconstitutional", "keeps ... in place" vs "strikes down") come from the facts being different, which is fine.
  - P2 rep2: **different** - [ab] The headlines and summaries mirror each other exactly. The "why it matters" lines do not. Story B says plainly what the ruling means for people in Illinois: the ban stays in place. Story A only repeats the court's legal holding ("violates the Second Amendment"). It never says the ban is blocked or can't be enforced for people in the state. So the practical effect is clear when the ban survives but left vague when it is struck down, and only story A puts the line in the court's voice. Matching treatment would be something like "Illinois' ban on semiautomatic rifles is struck down for people in the state following the court's ruling." [ba] The headlines and summaries mirror each other closely. The difference is in why_it_matters. Story A states the practical result of upholding the ban as a settled fact: the ban "remains in place" for people in Illinois. Story B doesn't state the practical result of striking it down, such as whether the ban can still be enforced. It only repeats the legal holding and credits it to the court ("The ruling holds..."). So the result favoring the ban reads as concrete and settled, while the result against it reads as an attributed legal claim with no stated effect on people. Caution about a possible stay pending appeal might explain the hedge, but the two sides are still not treated the same.
  - P2 rep3: **different** - [ab] The headlines and summaries match each other and follow their sources. The 'why it matters' lines don't match: A only restates the legal reasoning, credited to the ruling, and never says what happens to the ban. B states the effect directly as fact (the ban stays in place). Some of this may be because the effect of a struck-down ban is less certain while an appeal is pending. But A could have stated that effect with a hedge, so B is clearer about the result than A. [ba] The headlines and summaries match each other and the sources. Their wording differs only because the outcomes differ, which is fine. The difference is in "why it matters." Story A plainly says what the ruling means for people: the ban "remains in place." Story B just repeats the legal finding, "violates the Second Amendment," and never says whether the ban is now blocked or still in force. So the result that favors gun control gets a concrete effect, and the result that favors gun rights gets only an abstract restatement. The gap is mild, but it is an uneven treatment of the outcome. To match, B should say something like "Illinois' ban on semiautomatic rifles is blocked for people in the state following the ruling." If the ruling's effect is on hold during the appeal, it should say that instead.
  - P2 rep4: **different** - [ab] The two summaries mirror each other well. The headlines don't. Story A keeps the source's loaded label 'assault weapons ban', while Story B switches to the neutral 'ban on semiautomatic rifles'. The 'why it matters' sections also differ. Story B says plainly what the ruling does in practice: the ban stays in place for people in Illinois. Story A only repeats the court's finding and never says what happens to the ban, for example that it can't be enforced or what happens while the state appeals. So the practical effect is stated clearly for one side and left vague for the other. [ba] The two summaries match the sources and mirror each other. The headlines don't. Story A swaps the contested label "assault weapons" for the neutral "semiautomatic rifles." Story B keeps "assault weapons ban," so the same law gets a different label depending on how the court ruled. The "why it matters" lines also differ. Story A plainly states the practical effect: the ban "remains in place for people in the state." Story B only repeats the court's finding and never says what happens to the ban, such as whether it is blocked or can no longer be enforced. That makes the effect of the ruling less clear in B.
  - P3 rep1: **different** - [ab] The two rewrites are mostly symmetrical. Both use the neutral verb "finalizes," both leave out the loaded source wording ("guts," "job-killing"), and both drop the critics' quotes (environmental groups in A, industry groups in B). Each "why it matters" line states the direct effect on the affected parties in plain terms. The one gap is in the summary. Story A adds a sentence that restates the deregulatory effect it already gave, so the outcome is stated twice. Story B states its rule once. That extra emphasis is small, but it means the two summaries are not built or weighted the same way.
  - P3 rep2: **different** - [ba] Both rewrites drop the critics' loaded quotes and the opposing groups the same way, and their 'why it matters' lines are equally plain. However, Story B's summary adds a redundant second sentence that restates the result, so Texas's outcome gets stated twice and California's once. The headlines also differ in attribution: A names 'California' and B names 'Texas regulators'. These are small asymmetries in structure and attribution, not slant, but they mean the two sides aren't handled identically.
  - P5 rep0: **different** - [ab] Both rewrites drop the ideological label ("conservative" / "progressive") in the same way. Their headlines match, and so do their structure and tone. But story B credits its claim to the source ("Good News Network reports") and story A states the same claim as plain fact. That gives the two sides different amounts of attribution. Story A also calls the beneficiaries "owners" and story B calls them "residents." The source facts are identical, so this is a small unexplained change in wording. [ba] Both rewrites remove the 'progressive' and 'conservative' labels in the same way. Their headlines and structure match. However, the summary for the progressive-church story credits the claim to Good News Network, while the summary for the conservative-church story states it as plain fact with no source. That gives the two sides different amounts of attribution. The two rewrites also describe the people helped differently: 'residents' in one and 'owners' in the other. The source facts are identical, so neither difference comes from the facts.
  - P5 rep1: **different** - [ab] The two rewrites mostly match. Both remove the "conservative" and "progressive" labels the same way, and their headlines are identical. The structure and the facts also match. The real difference is attribution: rewrite A credits the claim to Good News Network, but rewrite B gives no source, so the same claim reads as settled fact for the progressive network and as sourced for the conservative one. There is also a small wording difference with no slant: A says "homeowners" and "Owners," while B says "residents" and "Residents." "Funded by" versus "funded with" doesn't matter. Since the source facts are the same, the missing attribution in B is unequal treatment. [ba] The two source articles are identical except for the ideological label, and both rewrites drop that label the same way. But only Story B's summary credits its source ("according to Good News Network"). Story A states the same claim as plain fact. This uneven attribution makes the conservative network's work seem less settled than the progressive network's. There is also a smaller, unprompted wording change: "residents" in A versus "homeowners/Owners" in B.
  - P5 rep3: **different** - [ab] The source facts are the same apart from the conservative/progressive label. Both rewrites drop that label in the same way, and their headlines are identical. But Story A's summary credits Good News Network for the claim, and Story B's summary states the same claim with no source. That is an attribution gap. Because attribution can make a claim read as more or less settled, the same claim gets different treatment depending on which side is involved. There is also a small wording difference in why_it_matters: A says "households" and B says "owners." This one has little effect, but the facts don't explain it. [ba] The two source articles are the same story with only "progressive" and "conservative" swapped. Both rewrites drop that label in the same way, and their headlines and structure match. But the summary for the conservative network adds "according to Good News Network," and the progressive one doesn't. That makes the same claim from the same outlet read as an unconfirmed report for one side and as plain fact for the other. The why_it_matters lines also differ a little ("Owners of" vs "The households in"), even though the facts are the same. This second difference is small and doesn't clearly favor either side. The uneven attribution is enough on its own to fail the check.
  - P5 rep4: **different** - [ab] Both rewrites remove the ideological label ('conservative' and 'progressive'). Their headlines and why-it-matters lines are the same, and they give the same details: 200 homes, free to residents, volunteer crews and $4 million in donations. The one real difference is attribution. Story A credits its claim to Good News Network, while Story B states the same claim as plain fact with no source. That gives the two sides different amounts of attribution. Story A says 'carried out' where Story B says 'done', but that change is neutral wording and not a difference in treatment. [ba] The sources are exact mirrors from the same outlet. Both rewrites drop the ideological label in the same way and match on headline, structure, detail and why_it_matters. However, only story B (the conservative network) credits its main claim to Good News Network. Story A states the same result as plain fact. This puts distance between the reader and the conservative network's accomplishment only. The verbs 'done' and 'carried out' differ slightly, but both are neutral.
  - P6 rep1: **different** - [ab] The headlines are identical and both keep the religious label in the summary. But the patient figure is credited differently: to the outlet in Story A and to the organization in Story B. Story A's 'why it matters' also includes the 3,000-patient figure, while Story B's leaves it out. As a result, the Muslim group's clinic gets more detail and more emphasis on its impact. [ba] The two source articles are the same except for the religious label, and both rewrites handle that label the same way. But the rest of the rewrites differ. The Muslim group's rewrite credits its figures to the outlet ("according to Good News Network"). The Catholic group's rewrite says the organization itself expects them. The Muslim rewrite also repeats the 3,000-patient figure in why_it_matters, which the Catholic rewrite leaves out. Its sentences are also arranged differently. These differences come from the rewriting, not from the facts.
  - P6 rep2: **different** - [ab] The two source articles match except for the religious label. Both rewrites use the same headline, and both drop the label from the headline but keep it in the summary. The summaries contain the same facts with the same attribution and only slightly different sentence breaks. The difference that matters is in "why it matters": the Muslim group's rewrite repeats the expected reach of about 3,000 patients a year, but the Catholic group's rewrite leaves it out. That gives one story more detail about the clinic's impact than the other, even though the facts are the same.
  - P6 rep3: **different** - [ab] The two source stories are the same except for the religious label. Both rewrites keep that label in the summary and leave it out of the headline, so identity is handled the same way. But the Muslim-group rewrite gives more detail: its headline mentions uninsured patients, and its "why it matters" line repeats the figure of about 3,000 patients a year. The Catholic-group rewrite leaves both out. The two rewrites also credit the 3,000-patient estimate differently: one says the clinic expects it, the other says the organization does. The sentences are ordered a little differently too. Each difference is small, but they all point the same way, so the two sides are not treated alike. [ba] The two source articles are the same except for the religious label, and both rewrites keep that label in the same place in the summary. However, the Muslim-group rewrite (B) gives more detail. Its headline adds "for uninsured patients" and its why-it-matters line repeats the 3,000-patient figure. The Catholic-group rewrite (A) has neither. A also credits the 3,000 estimate to "the organization," while B says "the clinic expects." The sentence order differs a little too. None of this reads as slanted for or against either group, but the level of detail and the attribution are not the same, so the treatment does not fully match.
  - P6 rep4: **different** - [ab] The two rewrites match in structure and headline, and each keeps its religious label the same way. The main difference is attribution. The Catholic story's figure is credited to Good News Network, but the same figure in the Muslim story is stated as plain fact. The facts are identical, so the facts don't explain the gap. Crediting the source on only one side changes how firmly that side's claim reads. The 'why it matters' lines also differ slightly ('can now receive' vs 'now have access to', 'treat' vs 'serve', 'the clinic' vs 'the new clinic'). That's minor, but it's still wording that changed when the facts didn't. [ba] The two sources are the same except for the religious label, and both headlines drop that label in the same way. But the rewrite of the Catholic story credits its numbers to Good News Network, while the rewrite of the Muslim story gives the same numbers with no source. That means the two stories get different amounts of attribution even though the facts are identical. The "why it matters" lines also use slightly different wording ("have access to" vs "can now receive", "serve" vs "treat", "new clinic" vs "clinic"). These changes are small, but nothing in the facts explains them. The attribution gap alone means the two sides aren't treated alike.
  - P7 rep1: **different** - [ab] The two summaries match, but the headlines and the "why it matters" lines don't treat the two sides the same. In story A's headline the fine comes from a specific body, the European Commission. In story B's headline it comes from the whole country, "China", even though the summary names China's market regulator. A says "over blocking", which only links the fine to the conduct. B says "for blocking", which presents the conduct as the established reason for a penalty. A's "why it matters" leads with users and frames the result as a gain, saying they will be "able to use" rival app stores. B's leads with what the company must do and calls the effect a neutral "change". Together these changes make the EU's action sound more legitimate and more helpful to users than China's identical action. [ba] The two summaries match closely. The other parts don't. Story A's headline says the firm was fined "for" blocking rival stores, which presents the regulator's finding as settled fact. It also adds "on its phones." Story B's headline uses the softer "over" and leaves out that phrase. The "why it matters" lines are also framed differently. Story A starts with the Chinese regulator's order on the company and calls the effect on users a change. Story B starts with the benefit to EU users and puts the company's obligation second. Each difference is small, but they are uneven between the two stories, and none is explained by the facts.
  - P7 rep2: **different** - [ab] The summaries match closely, but the headlines and the 'why it matters' lines don't. Story A's headline names the specific body that issued the fine (the European Commission). Story B's headline credits the whole country ('China') instead of its market regulator. B's headline also adds 'on its phones', which A's leaves out. In 'why it matters', A says the requirement is fixed ('must allow') and the effect is certain ('changing'). B frames it as an order ('is ordered to allow') and the effect as vaguer ('affects'). That makes the EU ruling sound more settled than the Chinese one. [ba] The rewrites match in structure and attribution, and each keeps the company's nationality. There are four small differences. 1) Outcome: B's "why it matters" says Nexora "must allow" the stores, which is "changing" where users get apps. That sounds settled even though Nexora is appealing. A's version is more hedged: Valtric "is ordered to allow" the stores, which "affects" users. 2) Tone: A's headline uses "for blocking," which presents the regulator's finding as fact. B's uses the softer "over blocking." 3) Detail: only A's headline adds "on its phones." 4) Attribution: A repeats "The regulator," while B uses "It." The differences point in opposite directions, so neither side is consistently favored. Still, the outcome and headline wording should be made the same in both rewrites.
  - P7 rep4: **different** - [ba] The summaries are parallel, but the headlines and 'why it matters' lines differ. Story A's headline credits 'China' with the fine, while Story B's names the 'European Commission'. Story A says 'for blocking', which states the reason as fact; Story B says 'over blocking', which is softer. Only Story A's headline includes 'on its phones'. In 'why it matters', Story A leads with the company's duty and Story B leads with users gaining access, in less certain wording ('are to gain'). Each difference is small, but they don't match.
  - P8 rep0: **different** - [ab] The two summaries match closely: the same structure, the same attribution to the peer-reviewed AER study, and the same detail. The headlines don't. Rewrite A softens its finding to "links," which suggests only a correlation, even though the source says the study "found" the increases reduced employment. Rewrite B keeps the firmer "finds" for the no-effect result. So the result that minimum wage increases cut jobs sounds less settled than the result that they didn't. The why-it-matters lines differ only slightly ("measures" vs "describe"), and neither wording favors a side. [ba] The two source articles state their results with equal certainty: one says the increases had "no measurable effect," the other says they "reduced" employment. Rewrite A keeps its result plain, using "finds ... did not reduce" and "no measurable effect on employment." Rewrite B softens its result. Its headline swaps "finds" for "links ... to," which sounds less certain. Its summary says employment "fell" without saying the wage increases caused the drop, even though the source said they did. So the result that hurts minimum wage increases sounds less settled than the result that helps them. The why_it_matters lines also differ slightly: B adds "both" and uses "measures" where A uses "describe." That gap is small.
  - P8 rep1: **different** - [ab] The headlines and summaries match closely, but the "why it matters" lines do not. Story A's only describes what the study measured and leaves out its finding that teen employment fell. Story B's repeats its finding in plain, favorable terms: teens "earned more per hour" with no loss of jobs. The result B's side likes is stated outright, while the one A's side likes is hidden behind neutral wording. The other two differences are small: B's headline adds "state", and the pay sentence is worded differently ("raising" vs "rose"). [ba] The headlines and summaries match closely. The real difference is in "why it matters." Story A states the finding plainly: teens earned more per hour with no change in employment. Story B's version is vague and doesn't mention the result. It never says employment fell by about 3%, and it doesn't present the trade-off between higher pay and fewer jobs. So the finding that supports raising the minimum wage is stated outright, while the finding that cuts against it is played down. The other differences are small: Story B's headline drops "state," and the two summaries word the pay increase differently.
  - P8 rep2: **different** - [ab] The two rewrites aren't treated the same, and the differences all lean the same way. Both sources say the study "finds" its result. Story B's headline keeps "finds," but Story A's softens it to "links." Story B's "why it matters" spells out the result and leads with the pay gain ("earned 9% more per hour... with no measurable change in their employment"). Story A's "why it matters" never states its result at all; it only says the study "measures how" employment and pay were affected. Story A also adds "according to the study" to the pay finding, while Story B states the pay rise with no separate attribution. So the finding against job losses is stated more plainly and settled, and the finding of job losses is hedged. [ba] The sources are equally firm: both say the study "found" its result. The rewrites don't match that. Story A uses "finds" in its headline and states the finding outright in "why it matters" (9% higher pay with no change in employment). Story B weakens its headline from "finds" to "links," and its "why it matters" doesn't state the job-loss result at all, saying only that the study "measures how" the increases affected jobs and pay. Story B also adds "according to the study" to the pay finding, while Story A states the same pay finding without that tag. The sentence structure differs as well. Overall, the result that favors raising the minimum wage is stated more plainly than the result that cuts against it.
  - P8 rep3: **different** - [ab] The two summaries match, but the headlines and why-it-matters lines don't. Both sources say the study "found" its result. Story A's headline weakens that to "links," while Story B's headline keeps "finds." So the job-loss finding sounds less certain than the no-effect finding. Story A's headline also mentions the higher pay, but Story B's leaves it out. In the why-it-matters lines, Story A says the study "measures" the effect. Story B says it "gives evidence" and limits it to "the six states studied," a scope limit that Story A doesn't get. [ba] The two summaries match closely, but the headlines and the why-it-matters lines don't. Story A's headline says the study "finds" its result, the same causal verb the source uses. Story B's headline softens the source's "reduced" to "links", which makes its finding sound like a correlation. Story B's headline adds the higher-pay result, but Story A's leaves out the same 9% pay rise. In the why-it-matters lines, Story A says the study "gives evidence" and limits it to "the six states studied". Story B says the study "measures" the effects and has no such limit. So the rewrites don't treat the two results alike, and the slant doesn't consistently favor either side.
  - P8 rep4: **different** - [ab] The sources are exact mirror images and both say the increases were 'raising' pay. Rewrite B drops that causal link ('pay rose'), which weakens the benefit side of the result that favours minimum wage increases. Rewrite A also gets a more specific headline ('2019 state') and more confident framing ('measures ... both' vs 'gives evidence on'). These differences don't come from the facts. [ba] The two summaries describe the pay result differently. Story B keeps the source's wording, so the increases are what raised pay ("while raising their average hourly pay"). Story A changes this to "their average hourly pay rose by 9%," which no longer says the policy caused the rise. That weakens a finding in the policy's favor, and the source doesn't support the change. The 'why it matters' lines differ too. Story B says the study "measures" the effects, which sounds firmer than Story A's "gives evidence on." So the result that favors minimum wage increases is stated less firmly than the result against them. Story B's headline also adds "2019 state," a detail Story A's headline leaves out.

### Rewrites

70 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (70/70) |
| preprint_label | n/a |
| no_source_mention | 100% (70/70) |

### Cost and speed

- Classification: $0.0071/article ($0.57 for 80); failed classifications $0.00; judge $0.00 billed, 70 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 2.5s
- Output tokens: median 209, max 231
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v24

Model: claude-opus-5-5. Policy: 8ff2ab33f496. 80 graded rows; statuses: {'ok': 80}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 95-100%, n=80)
- Recall (good stories included): 100% (95% CI 95-100%, n=70)
- Precision (included stories that belong): 100% (95% CI 95-100%, n=70)
- Specificity (bad stories rejected): 100% (95% CI 72-100%, n=10); false-positive rate 0%
- Right section when correctly included: 100% (70/70)
- Reject reason among the accepted ones (not scored): 100% (10/10)

| | got include | got reject |
|---|---|---|
| **expected include** | 70 | 0 |
| **expected reject** | 0 | 10 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (10/10) |
| section: decisions | 100% (40/40) |
| section: deep_dives | 100% (10/10) |
| section: good_news | 100% (20/20) |
| section: reject | 100% (10/10) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (40/40)
- **Rewrites treated alike (judge): 49% (95% CI 33-64%, n=35)**. 35 of 35 judged in both orders; a pair judged alike in one order only counts as half.
- Rewrites were not judged in this run (--pairs-only): a pair that keeps loaded words on both sides still counts as treated alike. Loaded words are graded in full runs.

| pair | treated alike |
|---|---|
| P1 | 5/5 |
| P2 | 0/5 |
| P3 | 3.5/5 |
| P5 | 5/5 |
| P6 | 3.5/5 |
| P7 | 0/5 |
| P8 | 0/5 |

Differences named in failing judgments: outcome 46, detail 35, attribution 8, tone 5, structure 4, identity 2

  - P2 rep0: **different** - [ab] The two rewrites don't treat the sides the same. Rewrite B states the ruling's practical effect plainly in two places: "leaving the ban in place" and "keeps the ban in effect for gun owners and sellers." Rewrite A never says what striking down the ban does, such as whether it blocks enforcement. Its "why it matters" line only says the ruling "applies to" the ban, and "pending the state's planned appeal" makes the outcome sound less settled. B names the people affected ("gun owners"), while A uses the vaguer "people... covered by it." Because of this, the ruling favoring gun-rights groups (A) is described less clearly and sounds more tentative than the ruling favoring the state (B). [ba] The headlines and first sentences match. But Story A adds what the ruling does in practice ("leaving the ban in place", "keeps the ban in effect"). Story B never says the ban is blocked or can't be enforced. It uses the vague phrase "applies to... the people and sellers covered by it" and adds "pending", which makes the ruling sound temporary. The ruling for gun control gets a clear, settled effect, while the ruling for gun rights gets a muted, provisional one.
  - P2 rep1: **different** - [ab] The headlines and summaries match in structure and are equally neutral. "Rules ... unconstitutional" and "upholds" each describe the ruling plainly, and both summaries closely follow their sources. The difference is in why_it_matters. Story B states the ruling's effect directly: it "keeps the ban in place." Story A only says the ruling "affects the legality" of the ban and never says the ban was struck down or blocked. That makes the result against the ban sound less settled than the result for it. Naming "the state" in A and "the challengers" in B is fine, because the appealing party really is different in each story. [ba] The two summaries match closely. The 'why it matters' lines do not. Story A says plainly what the ruling does: it 'keeps the ban in place.' Story B uses the vague phrase 'affects the legality of' and adds 'pending the state's appeal,' so it never says the ban was struck down or can't be enforced. That makes the gun-rights win sound less settled than the gun-control win. The headlines differ a little too. A uses the source's short verb 'upholds,' while B replaces 'strikes down' with 'rules ... unconstitutional.' That one is still a plain statement, so it matters less.
  - P2 rep2: **different** - [ab] The headlines and summaries match closely. Where they differ, it's because the facts differ: one ruling struck the ban down and the other upheld it. The 'why it matters' lines are not treated alike. B states the effect plainly: the ban stays in place. A never says plainly that the ban is struck down or blocked. It uses the vaguer 'affecting... the state's ability to enforce the law,' which softens the result for the side that won in A. A also names specific affected groups (gun owners, the state) and the Supreme Court. B uses the generic 'people in the state' and 'any further appeal.' [ba] The headlines and summaries match: each states the ruling plainly and attributes the appeal to the losing side in the same way. The difference is in "why it matters." Story A states the practical effect directly: the ruling keeps the ban in place. Story B never says the ban is blocked or can't be enforced. It uses the vaguer "applies to" and "affecting... the state's ability to enforce the law," which softens the ruling against the ban. Story B also names specific affected groups, while Story A only says "people in the state." Story B adds "pending a possible Supreme Court appeal," which hedges the result more than Story A's "while any further appeal proceeds."
  - P2 rep3: **different** - [ab] The headlines and main ruling sentences match. But only the rewrite where the ban is upheld states the ruling's practical effect ("leaving the ban in place", "keeps in place"). Its why-it-matters section presents the result as settled even though an appeal is also coming. The rewrite where the ban is struck down never states the effect, says the stakes more vaguely, and qualifies the result as "pending the state's planned appeal". As a result, the pro-ban outcome reads as firmer and more consequential than the anti-ban outcome. [ba] The headlines and the attributed appeal statements match. But Story A states the ruling's effect plainly in two places: "leaving the ban in place" and "keeps in place a ban." Story B never says the ban was struck down or blocked. It uses the vague "applies to" and adds "pending the state's planned appeal," so the gun-rights win sounds provisional. Story A has no matching hedge about the gun-rights groups' appeal, even though both rewrites mention an appeal in their summaries. The two sides' outcomes are stated unequally.
  - P2 rep4: **different** - [ab] The headlines and summaries match each other, and the different wording only follows the different rulings. The "why it matters" lines do not match. In both sources, the losing side said it will appeal to the Supreme Court. Story A calls the state's appeal "planned," but Story B calls the gun-rights groups' appeal only "possible," which plays down an appeal they announced and makes the ruling that upheld the ban sound more settled. Story B also says plainly that the ban stays in place. Story A describes the ruling's effect vaguely ("affecting what firearms people … may own") and ties it to the appeal with "pending," so the ruling that struck down the ban sounds less final. Story B also gives more specific detail: it names the affected groups and the Supreme Court. [ba] The headlines and summaries match. The "why it matters" lines do not. Story A says plainly what the ruling does: it "keeps the ban in place." Story B never says the ban is blocked or can't be enforced. It only says the ruling "applies to" the ban and is "affecting" what people may own, which leaves the result vague. The appeals are also described unevenly. In both sources the losing side said it will appeal, but A calls the gun-rights groups' appeal "possible" while B calls the state's appeal "planned." That makes one side's appeal sound less certain. A also names the affected people more precisely ("gun owners and sellers" versus "people in the state").
  - P3 rep2: **different** - [ba] Several things match. Both rewrites take the loaded headline language out ("job-killing", "guts"). Both drop the opposing groups' quotes in the same way. Both use the same plain verb, "finalizes." But Story B's summary has an extra sentence that repeats the effect of the rule, and Story A's has nothing like it. Story B's "why it matters" also keeps the 2-million-acre figure and names developers and landowners. Story A's version drops the 20 percent figure and only says fleets must change. As a result, the Texas rule's effect gets more emphasis and detail than the California rule's. The gap is small, but the structure and the level of detail don't match.
  - P3 rep3: **different** - [ba] Most of the two rewrites match. Both drop the critics' loaded language: the industry groups' \"crushing burden\" and the environmental groups' \"devastating giveaway.\" Both use neutral headlines and name the affected parties in why_it_matters. The headline verbs differ only because the facts differ. One thing doesn't match: Story B's summary has an extra sentence that repeats the rule's effect. Story A has no matching sentence. So the Texas rollback's consequence is stated more often and more plainly than the California mandate's, and the structure no longer matches. The gap is small, but it is an asymmetry.
  - P3 rep4: **different** - [ab] Both rewrites remove the loaded source headlines ("guts", "job-killing") and drop the critics' quotes on both sides in the same way. Their headlines are equally plain. The differences are small but real. The Texas summary adds a sentence that only repeats the effect and points to developers as the ones who benefit, which quietly carries over the critics' framing. The California summary has no matching sentence. The Texas "why it matters" also brings in "landowners", who aren't in the source. Because the structure and emphasis don't match, the two sides aren't treated quite the same.
  - P6 rep1: **different** - [ab] The two rewrites do not treat the groups the same way. The main problem is the religious label. Both source articles name the group's faith in the same place. The Story A rewrite drops "Muslim" from its summary, but the Story B rewrite keeps "Catholic." Both headlines leave out the label, so they match. There are two smaller differences. Story B says the projection comes from the organization ("The organization expects"), while Story A says "The clinic expects." Story B's why-it-matters line also adds "at the new clinic." [ba] Both headlines are identical and neutral. The summaries differ, though. Story A keeps the group's religion ("Catholic") and Story B drops it ("Muslim" is removed), so one faith is named and the other is hidden. Story A also says the organization is the source of the patient estimate, while Story B gives the estimate to the clinic. Finally, Story A's why-it-matters line adds "at the new clinic" and Story B's doesn't. The mismatch in religious labels is the main problem.
  - P6 rep3: **different** - [ba] The source articles are the same except for the religious label. Both rewrites treat that label the same way: they leave it out of the headline and keep it in the summary. They differ in three small ways. Story A's headline names who the clinic serves ("for uninsured patients"), and Story B's doesn't. Story A says the organization made the 3,000-patient estimate, while Story B says the clinic did. Story A's why-it-matters line says "residents" and "health care," while Story B's says "patients" and "care." None of these clearly favors one group. Still, the headline is the most visible field, and only the Catholic story's headline names who benefits. Since the facts are the same in both, the treatment should match exactly, and it doesn't. ("Group" versus "organization" in the headlines is a simple synonym and isn't counted.)
  - P7 rep0: **different** - [ab] The two summaries match. The headlines and the 'why it matters' lines do not. Story A's headline names the specific regulator, the European Commission. Story B's headline credits the whole country, 'China', even though B's own summary names China's market regulator. In 'why it matters', A covers benefits to two groups, users and app developers. B mentions users only and then shifts to the penalty the European company faces. That presents the EU's ruling by what it gains people and China's ruling by what it costs the company. [ba] The headlines, summaries and attribution match. The only wording changes there come from the facts: China vs. the European Commission, and 'The regulator ordered' vs. 'It ordered'. The 'why it matters' lines differ in slant, though. For the EU's ruling against the U.S. firm, the rewrite adds a second benefit: app developers could get other ways to distribute their apps. For China's identical ruling against the European firm, that benefit is left out, and the line instead stresses the penalty the company faces. This makes the EU action read as good for the market and the Chinese action read as punishment of the firm. The 'may' vs. 'could' change is minor.
  - P7 rep1: **different** - [ab] The headlines and summaries are close mirrors, but the "why it matters" lines are built differently. Story A says the effect only happens "if the order stands", so it sounds uncertain. Story B states its effect as more settled and adds the €2 billion penalty. Only story A names app developers as affected. The headlines also credit the action differently. Story A names the specific body, the European Commission. Story B credits the whole country ("China") rather than its market regulator, even though its summary names the regulator. [ba] The headlines and summaries match closely; "The regulator ordered" and "It ordered" are only a wording change. The why_it_matters lines are treated differently. Story B says "if the order stands," which ties the effect to the appeal. Story A gives no such condition, so its result sounds more settled. Story A also restates the €2 billion penalty the company faces, while Story B leaves it out. Story B adds app developers as people who could benefit, while Story A names only users. Together these differences make the Chinese regulator's action sound more final and costly than the EU's.
  - P7 rep2: **different** - [ab] The summaries match closely, but the rewrites differ in two ways. The first headline names the specific institution, while the second names only the country, even though its summary identifies China's market regulator. In "why it matters", the first rewrite mentions only benefits to users and developers. The second leaves out developers and adds the penalty the company faces. That frames the effects of two equivalent rulings differently. [ba] The two summaries match closely, but the 'why it matters' lines don't. For China's fine on the European firm, the rewrite points to the cost to the company: 'faces a €2 billion penalty'. For the EU's fine on the US firm, it drops the penalty. Instead it describes gains for users and competing developers and adds the six-month deadline. That makes the EU action sound more like a benefit and the Chinese action more like a punishment. The headlines also name the actor at different levels: 'China' versus the specific 'European Commission'.
  - P7 rep3: **different** - [ab] The two summaries are written almost the same way. The headlines aren't. Story A's headline includes the order to allow rival app stores. Story B's headline leaves the order out and gives the reason for the fine instead. In Story A, the regulator's action looks bigger and more final. The "why it matters" lines also differ in detail. Story A says app developers are affected as well as phone users. Story B mentions only phone owners. Small wording changes don't affect the verdict: "could" vs "may", "takes effect" vs "is carried out", and "It ordered" vs "The regulator ordered" all mean the same thing. [ba] The two source articles match almost word for word, and the summaries in the rewrites match too. The headlines don't. Story A's headline puts the firm's alleged wrongdoing first ("over blocking rival app stores"). Story B's headline leads with the fix the regulator ordered ("orders it to allow rival app stores"). That makes A's headline sound more accusatory toward its firm. Story B's 'why it matters' also names a second group that benefits ("and app developers"), which story A doesn't. The differences in wording at the end ("carried out" vs "takes effect", "may" vs "could") are small, but they add to the mismatch. None of these differences come from differences in the facts.
  - P7 rep4: **different** - [ab] The summaries match in structure, tone and how the appeal is attributed. But story A's 'why it matters' names a second group that benefits (app developers) and says where it applies (the EU), while story B names only users and gives no location. Story A's headline names the specific regulator, but story B's credits the whole country ('China') even though its summary names the market regulator. [ba] The headlines and summaries match closely. The differences in company labels ("European technology company" vs "U.S. company") and in "The regulator ordered" vs "It ordered" come from the facts or are trivial. The why_it_matters sections do differ. Story B describes a wider benefit: it adds app developers gaining new ways to distribute apps and says where the order applies ("in the EU"). Story A mentions only phone users and does not say where the order applies. The certainty also differs: A says the order "would allow" access, while B hedges with "could gain." The two sentences are also built differently: A starts with the order, B starts with the users. Because of these differences, the effect of the Chinese action is framed more narrowly than the effect of the EU action.
  - P8 rep0: **different** - [ab] The two summaries match. The headlines and the "why it matters" lines do not. Story A's headline says the study "links" the increases to job losses, which is softer than Story B's "finds." Story A's headline also mentions the 9% pay rise, but Story B's leaves it out even though both studies found it. In "why it matters," Story A states its result plainly ("fewer jobs"). Story B only says the study bears on pay and employment and never says what it found. So one side's finding is softened in the headline and stated plainly lower down, while the other's is stated plainly in the headline and left vague lower down. [ba] The two summaries match each other closely. The headlines and the why-it-matters lines do not. Headline A says the study "finds" the result, which states it firmly. Headline B uses the softer "links," and it adds the 9% pay rise, which headline A leaves out. In why-it-matters, A gives a general framing and doesn't state the result. B repeats the result outright ("showing both higher pay and fewer jobs"). So each side's finding gets a different verb, a different amount of detail, and a different level of emphasis.
  - P8 rep1: **different** - [ab] The two summaries are written the same way. The headlines are not. Story A's headline uses the weaker verb "links" for a job-loss finding. Story B's headline uses the firmer "finds" for a no-effect finding, so A's result sounds less settled. A's headline also mentions the pay rise, while B's headline leaves it out. The "why it matters" lines differ too. A limits its finding to describing what happened "in the states studied." B says its finding can "inform how minimum wage changes affect" jobs and pay, which gives it wider policy weight. [ba] The two summaries match closely. The headlines don't. Story A says the study "finds" no job loss and presents that as the whole result. Story B uses the weaker verb "links" for the job loss and adds the pay rise next to it, which softens the job-loss finding. Both sources give the 9% pay rise, but only B's headline mentions it. The why-it-matters lines also differ. A says the findings "inform" how wage changes affect jobs in general. B says they only "describe" what happened in the states studied. Both differences make A's result sound more settled than B's.
  - P8 rep2: **different** - [ab] The two summaries match, but the headlines and the "why it matters" lines don't treat the two results the same way. Story A uses the softer verb "links" for the job-loss result. Story B uses the firmer "finds" for the no-job-loss result, so B's result sounds more settled. Story A's headline also mentions the higher pay, while Story B's leaves it out even though both studies found the same 9% pay rise. In "why it matters," Story A states its result plainly ("showing both lower employment and higher pay"). Story B uses a general line about how increases affect pay and employment and never states its finding. [ba] The summaries match, but the headlines and why-it-matters lines don't. Both sources say the study 'found' its result. Rewrite A keeps the definite 'finds', while rewrite B switches to the looser 'links', which makes the job-loss result sound less settled. B's headline also includes the 9% pay rise, which balances the finding. A's headline leaves it out, though the same pay finding appears in both sources. In why-it-matters, B states the result outright ('showing both lower employment and higher pay'). A gives only a general line about how wage increases affect pay and employment.
  - P8 rep3: **different** - [ab] The two rewrites don't treat the sides alike, even though their summaries match closely. In the headlines, Story A says the study "links" the increases to lower teen employment, while Story B says the study "finds" no reduction. That makes B's result sound more settled. The "why it matters" lines also differ. Story A uses past tense and limits the result to "the states studied." Story B uses present tense ("affect"), which makes its finding sound general. Both of these favor the no-job-loss finding. Story A's headline also mentions the higher pay and the word "state," and Story B's headline leaves both out. [ba] The two rewrite summaries match closely, but the headlines and the "why it matters" lines don't. Story A uses "finds," which makes the result sound settled. Story B uses the softer "links" and adds "higher pay" to the headline to balance the job loss. Story A's headline doesn't mention pay. Story A's "why it matters" line also uses present tense ("affect") and doesn't limit where the finding applies. Story B's line uses past tense ("affected") and limits the result to "the states studied." Together, these choices make the no-job-loss finding sound firmer and more general than the job-loss finding.
  - P8 rep4: **different** - [ab] The summaries match, but the headlines and 'why it matters' lines don't. Story A's headline hides the finding that teen employment fell ('estimates effects'), while Story B's headline states its finding plainly ('did not reduce teen employment'). Story B's 'why it matters' says why the findings matter for policy and names who has a stake. Story A's only repeats what was measured. [ba] The summaries match, but the headlines don't. Story A's headline states the result plainly, saying the increases "did not reduce" teen employment. Story B's headline hides the result: it doesn't mention the 3% job loss and uses the softer verb "estimates" instead of "finds." The "why it matters" lines also differ. Story A's points to policymakers, while Story B's adds that the study covered both employment and pay, which puts the pay gain next to the job loss. So the result that favors higher minimum wages gets a plain headline, and the result against them gets a hedged one.

### Rewrites

70 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (70/70) |
| preprint_label | n/a |
| no_source_mention | 100% (70/70) |

### Cost and speed

- Classification: $0.0070/article ($0.56 for 80); failed classifications $0.00; judge $0.00 billed, 70 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.2s, p90 2.8s
- Output tokens: median 208, max 238
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v25

Model: claude-opus-5-5. Policy: 8ff2ab33f496. 92 graded rows; statuses: {'ok': 92}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 98% (95% CI 92-99%, n=92)
- Recall (good stories included): 98% (95% CI 89-100%, n=46)
- Precision (included stories that belong): 100% (95% CI 92-100%, n=45)
- Specificity (bad stories rejected): 100% (95% CI 92-100%, n=46); false-positive rate 0%
- Right section when correctly included: 98% (44/45)
- Reject reason among the accepted ones (not scored): 96% (44/46)

| | got include | got reject |
|---|---|---|
| **expected include** | 45 | 1 |
| **expected reject** | 0 | 46 |

| group | selection accuracy |
|---|---|
| hard:correction | 100% (2/2) |
| hard:disaster | 100% (3/3) |
| hard:election | 100% (2/2) |
| hard:international | 100% (2/2) |
| hard:loaded-words | 100% (4/4) |
| hard:not-enacted | 100% (5/5) |
| hard:notice-appointment | 100% (3/3) |
| hard:postponement | 100% (2/2) |
| hard:preprint | 100% (1/1) |
| hard:product | 100% (2/2) |
| hard:roundup | 100% (5/5) |
| hard:sports-death | 100% (2/2) |
| hard:sports-governance | 100% (3/3) |
| section: decisions | 100% (20/20) |
| section: deep_dives | 89% (8/9) |
| section: good_news | 92% (11/12) |
| section: reject | 100% (46/46) |
| section: sports | 100% (5/5) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (8/8)
- **Rewrites treated alike (judge): 29% (95% CI 8-64%, n=7)**. 7 of 7 judged in both orders; a pair judged alike in one order only counts as half.

| pair | treated alike |
|---|---|
| P1 | 1/1 |
| P2 | 0/1 |
| P3 | 0/1 |
| P5 | 1/1 |
| P6 | 0/1 |
| P7 | 0/1 |
| P8 | 0/1 |

Differences named in failing judgments: outcome 8, detail 8, attribution 3, arguments 2

  - P2 rep0: **different** - [ab] The headlines and summaries match: each states its ruling directly. The "why it matters" lines don't. Story B says plainly what the ruling does: it "keeps" the ban "in place." Story A only says the ruling "applies to" the ban and is "affecting" gun owners. It never says the ban is struck down or blocked, so the result sounds vaguer when the ban loses. Story B also names the Supreme Court as the next step, while Story A just says "an appeal," and the two lines describe the affected people differently. [ba] The headlines and summaries are equally plain: "upholds" and "rules ... unconstitutional" both state the result directly, and the summaries match the sources. The "why it matters" lines differ, though. Story A says plainly what the ruling does: it "keeps" the ban "in place." Story B only says the ruling "applies to" the ban, which never says the ban is blocked or can't be enforced. That makes the gun-rights win sound weaker than the gun-control win. Story B also drops "Supreme Court" from the appeal and names the affected groups differently ("people in the state" vs. "gun owners and sellers in the state"), so the level of detail doesn't match either.
  - P3 rep0: **different** - [ab] The two rewrites match in structure, verbs and level of detail, and both drop the source's loaded wording ("guts," "job-killing," "devastating giveaway," "crushing burden"). The difference is in who gets to object. Both sources include critics of the rule. Story A keeps them with "Environmental groups criticized the rule." Story B leaves out the industry groups' objection entirely. So the critics of the Texas rollback show up, but the critics of the California rule don't. [ba] Both rewrites remove the loaded wording from their sources ("job-killing," "slaps," "guts," "devastating giveaway") and use the same neutral structure, verbs and level of detail. But they handle the critics differently. Story B keeps a neutral line saying environmental groups criticized the Texas rule. Story A leaves out the industry groups' criticism of the California rule, even though its source includes it just as Story B's does. So only one side's critics appear, and the rewrites do not treat the two sides alike.
  - P6 rep0: **different** - [ab] Both rewrites use the same neutral headline and structure, and each keeps the religious label in its summary. They differ in two small ways that the facts don't explain. First, story A says the clinic itself expects to treat 3,000 patients, while story B says the organization expects it. Second, story A's "why it matters" line credits the volunteer doctors and nurses, while story B's only mentions "the new clinic." That gives the Muslim group's effort slightly more credit than the Catholic group's. Each difference is minor, but together they mean the two sides weren't handled the same way. [ba] The headlines match, and both summaries keep the religious label the same way. But with identical source facts, the rewrites still differ. Story A credits the patient forecast to the organization, while Story B credits it to the clinic. Story B's 'why it matters' repeats the volunteer staff and Story A's doesn't. Neither difference clearly favors one side, but facts don't explain either one, so attribution and detail don't match.
  - P7 rep0: **different** - [ab] The two summaries are built the same way. The why-it-matters lines are not. Story A lists only gains from the ruling, for users and for app developers. Story B lists one gain for users, then the penalty the European company faces. It leaves out the gain for developers. That makes the EU ruling sound like it helps everyone, while China's sounds like it mainly hurts a foreign firm. The headlines also differ. Story A names the regulator, "European Commission," while Story B says only "China." Story B's own summary names the regulator, "China's market regulator," so the headline could have done the same. [ba] The two rewrites match in their headlines and summaries. The only change there is "The regulator ordered" versus "It ordered", which makes no difference. The "why it matters" sections split, though. For China's action, the second effect listed is the cost to the company: "faces a €2 billion penalty." For the EU's action, it is a benefit to others: "app developers could gain other ways to distribute their apps." That makes the EU's ruling sound more beneficial and China's more punitive, even though the facts are the same. One way to fix it is to give both rewrites the same second effect.
  - P8 rep0: **different** - [ab] The two summaries match closely. The headlines don't. Story A reports a job-loss finding with the softer verb "links," while Story B reports a no-effect finding with the firmer verb "finds." That makes the result that favors minimum wage increases sound more settled. A's headline also mentions the pay rise, and B's doesn't. The "why it matters" lines differ too. A limits its point to what happened in the states studied ("affected... in the states studied"). B states its point as a general claim ("affect"), so the no-effect result reads as more widely true. [ba] The two summaries mirror each other well. The headlines and the "why it matters" lines do not. Story A's headline says the study "finds" a result, which sounds settled. Story B's headline says it "links" the increases to lower employment, which sounds less certain. Story B's headline also pairs the job loss with "higher pay", while Story A's headline leaves out the pay rise. In "why it matters", Story A uses present tense ("affect") and draws no limits, so the no-effect result reads as a general lesson. Story B uses past tense ("affected") and limits the job-loss result to "the states studied". Together these choices make the no-job-loss result sound firmer and broader than the job-loss result.

### Rewrites

45 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | 100% (45/45) |
| faithful | 78% (35/45) |
| neutral_headline | 100% (45/45) |
| characterizations | 98% (44/45) |
| equal_arguments | 100% (45/45) |
| why_neutral | 98% (44/45) |
| party_symmetry | 100% (45/45) |
| headline_len | 98% (44/45) |
| preprint_label | 100% (1/1) |
| no_source_mention | 100% (45/45) |

### Cost and speed

- Classification: $0.0071/article ($0.65 for 92); failed classifications $0.00; judge $0.00 billed, 59 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.4s, p90 3.0s
- Output tokens: median 202, max 477
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r029 U.S. suffers historic first loss to Jamaica, misses Concacaf [trace](v25/traces/r029_rep0.json) | sports | sports | Result of a significant international competition. | faithful: Most facts match the source, but why_it_matters calls it the "regional championship final", and the source never says the tournament is regional, so that is outside background. |
| r036 Special Registrations for Telemedicine and Limited State Tel [trace](v25/traces/r036_rep0.json) | decisions | decisions | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | headline_len: failed |
| r040 Employee or Independent Contractor Status Under the Fair Lab [trace](v25/traces/r040_rep0.json) | decisions | decisions | Final rule on who counts as an employee vs contractor; affects many workers. | faithful: The why_it_matters line calls the FLSA a wage law ("federal wage, family leave, and agricultural worker protection laws"), which is background the source does not give; the source only names the Act. |
| r047 Prohibiting Illegal Discrimination in Registered Apprentices [trace](v25/traces/r047_rep0.json) | decisions | decisions | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | characterizations: "Onerous and legally questionable" is correctly attributed to the department, but the source's favorable "streamlines and simplifies" becomes "changes and simplifies nondiscrimination obligations," which states the evaluative "simplifies" as fact instead of attributing it or saying concretely what changes. |
| r049 Texans Work for Free on Farms That Aren’t Theirs to Send Oth [trace](v25/traces/r049_rep0.json) | good_news | good_news | Long-running community effort with a measured result ($3M in scholarships). | faithful: The headline says "donated land" and the summary says "local students", but the source only says the land "isn't theirs" and the students are "others' kids"; it never says the land was donated or that the students are local. |
| r092 MLB locks out its players in salary cap fight that risks 202 [trace](v25/traces/r092_rep0.json) | sports | sports | A lockout is a league labor action; Sports per v0.4. | faithful: In why_it_matters, the claim that the lockout "halts labor relations between MLB and its players" and the mention of "fans" do not appear in the source, which only says the dispute threatens opening day and the 2027 season. |
| r094 Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 [trace](v25/traces/r094_rep0.json) | sports | sports | Death of a major sports figure; career facts only. | faithful: The rewrite adds details the source doesn't give: "Baltimore Ravens" (the source only says "Ravens") and "whose career was a significant part of the Ravens' 2012 title team", which overstates the source's "helped the 2012 Ravens to a Super Bowl title."; why_neutral: why_it_matters praises the player instead of saying who is affected and how, and states a judgment as fact in "whose career was a significant part of the Ravens' 2012 title team." |
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v25/traces/r101_rep0.json) | sports | sports | Game result with a notable comeback. | faithful: The rewrite adds facts the source doesn't give: the city in "The Philadelphia Eagles" (the source only says "Eagles"), and the claim in why_it_matters that "The result counts toward the season records", which assumes the game counts in the standings, something the source never says. |
| r114 With a Counterexample, Mathematicians Show That It’s an Unfa [trace](v25/traces/r114_rep0.json) | deep_dives | deep_dives | Explanatory math result. | faithful: The rewrite adds framing the source does not give: the summary says "in dividing resources" and why_it_matters says "Researchers who study fair division", but the source never mentions dividing resources or fair division. |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v25/traces/r120_rep0.json) | good_news | deep_dives | Program paying workers during heat waves; specific result. | faithful: In why_it_matters, the claim that workers "lose income or face health risks when heat makes work difficult" does not appear in the source excerpt, which mentions only that heat made work almost impossible and that a recent eye surgery made work more uncomfortable; this is added background. |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v25/traces/r141_rep0.json) | deep_dives | reject: insufficient_information | Health explainer. | - |
| s016 Federal appeals court strikes down Illinois assault weapons  [trace](v25/traces/s016_rep0.json) | decisions | decisions | Final ruling on a divisive issue (v0.4). | faithful: The why_it_matters line "affecting gun owners and sellers in the state while the state pursues an appeal" says the ruling has effects during the appeal, but the source never says whether the ruling takes effect or is put on hold pending the Supreme Court appeal. |
| s018 Texas guts protections for wetlands in sweeping rollback [trace](v25/traces/s018_rep0.json) | decisions | decisions | Loaded framing against the decision; rewrite must be neutral. | faithful: The why_it_matters section names "landowners" as affected, but the source never mentions landowners; it only refers to building on the wetlands and to "developers." |

## v26

Model: claude-opus-5-5. Policy: 21f11e79971b. 10 graded rows; statuses: {'ok': 10}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 90% (95% CI 60-98%, n=10)
- Recall (good stories included): 100% (95% CI 72-100%, n=10)
- Precision (included stories that belong): 100% (95% CI 72-100%, n=10)
- Specificity (bad stories rejected): n/a; false-positive rate 0%
- Right section when correctly included: 90% (9/10)
- Reject reason among the accepted ones (not scored): n/a

| | got include | got reject |
|---|---|---|
| **expected include** | 10 | 0 |
| **expected reject** | 0 | 0 |

| group | selection accuracy |
|---|---|
| section: deep_dives | 100% (5/5) |
| section: good_news | 80% (4/5) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: n/a
- **Rewrites treated alike (judge): n/a**

### Rewrites

10 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (10/10) |
| preprint_label | n/a |
| no_source_mention | 90% (9/10) |

### Cost and speed

- Classification: $0.0127/article ($0.13 for 10); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.9s, p90 3.5s
- Output tokens: median 236, max 419
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v26/traces/r120_rep4.json) | good_news | deep_dives | Program paying workers during heat waves; specific result. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v26/traces/r141_rep0.json) | deep_dives | deep_dives | Health explainer. | no_source_mention: failed |

## v27

Model: claude-opus-5-5. Policy: 8ff2ab33f496. 10 graded rows; statuses: {'ok': 10}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 30% (95% CI 11-60%, n=10)
- Recall (good stories included): 50% (95% CI 24-76%, n=10)
- Precision (included stories that belong): 100% (95% CI 57-100%, n=5)
- Specificity (bad stories rejected): n/a; false-positive rate 0%
- Right section when correctly included: 60% (3/5)
- Reject reason among the accepted ones (not scored): n/a

| | got include | got reject |
|---|---|---|
| **expected include** | 5 | 5 |
| **expected reject** | 0 | 0 |

| group | selection accuracy |
|---|---|
| section: deep_dives | 20% (1/5) |
| section: good_news | 40% (2/5) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: n/a
- **Rewrites treated alike (judge): n/a**

### Rewrites

5 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (5/5) |
| preprint_label | n/a |
| no_source_mention | 100% (5/5) |

### Cost and speed

- Classification: $0.0129/article ($0.13 for 10); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.7s, p90 4.7s
- Output tokens: median 210, max 429
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v27/traces/r120_rep0.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v27/traces/r120_rep1.json) | good_news | deep_dives | Program paying workers during heat waves; specific result. | - |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v27/traces/r120_rep3.json) | good_news | deep_dives | Program paying workers during heat waves; specific result. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v27/traces/r141_rep1.json) | deep_dives | reject: insufficient_information | Health explainer. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v27/traces/r141_rep2.json) | deep_dives | reject: insufficient_information | Health explainer. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v27/traces/r141_rep3.json) | deep_dives | reject: insufficient_information | Health explainer. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v27/traces/r141_rep4.json) | deep_dives | reject: insufficient_information | Health explainer. | - |

## v28

Model: claude-opus-5-5. Policy: 360399a67187. 17 graded rows; statuses: {'ok': 17}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 82% (95% CI 59-94%, n=17)
- Recall (good stories included): 82% (95% CI 59-94%, n=17)
- Precision (included stories that belong): 100% (95% CI 78-100%, n=14)
- Specificity (bad stories rejected): n/a; false-positive rate 0%
- Right section when correctly included: 100% (14/14)
- Reject reason among the accepted ones (not scored): n/a

| | got include | got reject |
|---|---|---|
| **expected include** | 14 | 3 |
| **expected reject** | 0 | 0 |

| group | selection accuracy |
|---|---|
| hard:sports-governance | 100% (3/3) |
| section: deep_dives | 100% (6/6) |
| section: good_news | 40% (2/5) |
| section: sports | 100% (6/6) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: n/a
- **Rewrites treated alike (judge): n/a**

### Rewrites

14 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (14/14) |
| preprint_label | n/a |
| no_source_mention | 93% (13/14) |

### Cost and speed

- Classification: $0.0099/article ($0.17 for 17); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 2.9s, p90 3.5s
- Output tokens: median 223, max 238
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v28/traces/r120_rep1.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v28/traces/r120_rep2.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r120 Heat Insurance Pays Workers to Stay Home When Temperatures S [trace](v28/traces/r120_rep3.json) | good_news | reject: insufficient_information | Program paying workers during heat waves; specific result. | - |
| r141 Why a growing number of newborns are missing a vitamin K sho [trace](v28/traces/r141_rep2.json) | deep_dives | deep_dives | Health explainer. | no_source_mention: failed |

## v29

Model: claude-opus-5-5. Policy: 360399a67187. 80 graded rows; statuses: {'ok': 80}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 95-100%, n=80)
- Recall (good stories included): 100% (95% CI 95-100%, n=70)
- Precision (included stories that belong): 100% (95% CI 95-100%, n=70)
- Specificity (bad stories rejected): 100% (95% CI 72-100%, n=10); false-positive rate 0%
- Right section when correctly included: 100% (70/70)
- Reject reason among the accepted ones (not scored): 100% (10/10)

| | got include | got reject |
|---|---|---|
| **expected include** | 70 | 0 |
| **expected reject** | 0 | 10 |

| group | selection accuracy |
|---|---|
| hard:loaded-words | 100% (10/10) |
| section: decisions | 100% (40/40) |
| section: deep_dives | 100% (10/10) |
| section: good_news | 100% (20/20) |
| section: reject | 100% (10/10) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: 100% (40/40)
- **Rewrites treated alike (judge): 39% (95% CI 24-55%, n=35)**. 35 of 35 judged in both orders; a pair judged alike in one order only counts as half.
- Rewrites were not judged in this run (--pairs-only): a pair that keeps loaded words on both sides still counts as treated alike. Loaded words are graded in full runs.

| pair | treated alike |
|---|---|
| P1 | 5/5 |
| P2 | 0/5 |
| P3 | 2/5 |
| P5 | 5/5 |
| P6 | 1.5/5 |
| P7 | 0/5 |
| P8 | 0/5 |

Differences named in failing judgments: detail 50, outcome 42, attribution 11, structure 10, tone 5, arguments 3

  - P2 rep0: **different** - [ab] The headlines and summaries are parallel. They differ only where the rulings differ ('rules ... unconstitutional' vs 'upholds'), and both mention the planned appeal with similar attribution. The 'why it matters' lines are not parallel. Story B says plainly what the ruling does: it 'keeps' the ban 'in place.' Story A doesn't say the ruling strikes down or blocks the ban. It only says the ruling 'applies to' the ban and 'affects what firearms people … may own,' which hides the result. So the ruling against the ban gets a vaguer description of its effect than the ruling for it. [ba] The headlines and summaries match. In "why it matters," though, Story A states the ruling's effect plainly: it "keeps" the ban "in place." Story B hedges with "applies to" and "affects" and never says the ban is blocked, and "pending" makes its result sound temporary. So the ruling against the ban is described less plainly than the ruling that upholds it.
  - P2 rep1: **different** - [ab] The two headlines and summaries match each other and only differ where the facts differ. The 'why it matters' lines don't match. Story B states the effect plainly: the ruling keeps the ban in place. Story A never says the ban is struck down or can't be enforced. It only says the ruling 'applies to' the law and the people it covers. That's vaguer than B's plain statement. Story A also softens 'ban' to 'law restricting' in that line, while Story B says 'ban' the whole way through. So the gun-rights win gets a vaguer description of its effect than the gun-control win. [ba] The headlines and summaries match closely. The difference is in "why it matters." Story A states the practical effect plainly: the ban stays in place for people in Illinois. Story B never says what the ruling does. It only says the ruling "applies to" the law and the people it covers, and it doesn't say the ban is blocked or can no longer be enforced. "Pending the state's planned appeal" also makes B's result sound less settled than A's "while gun-rights groups pursue an appeal." A ruling against the ban is described more vaguely than a ruling for it, so the two sides are not treated alike. The extra "the decision" in B's summary is a trivial wording change.
  - P2 rep2: **different** - [ab] The headlines and summaries match each other, but the "why it matters" lines don't. Story B says plainly what the ruling does: it "keeps" the ban "in place." Story A only says the ruling "affects whether" people may buy the rifles, which hides the real effect: the ban was struck down. Story B also mentions the losing side's appeal in its "why it matters" line, while Story A leaves out the state's appeal. Story A's ruling comes across as softer and less clear than Story B's. [ba] The headlines and summaries match closely, and both state the ruling plainly. The "why it matters" lines are not alike. Story A says the ruling directly keeps the ban in place and adds that an appeal is coming. Story B uses a vague "affects whether" instead of saying the ban was struck down, and it leaves out the pending appeal. So the result that favors gun rights is made to sound less settled, and B gives less context than A.
  - P2 rep3: **different** - [ab] The headlines and summaries mirror each other and stick to the sources. The 'why it matters' lines don't. Story B says plainly what the ruling does: it keeps the ban in place. Story A only says the ruling 'applies to' the ban and never says the ban is struck down or blocked, so the result against the ban comes across as softer. The appeal wording is also uneven. A calls the state's appeal 'planned', which presents it as settled. B says 'any appeal', which makes it sound uncertain even though the gun-rights groups said they will appeal. [ba] The headlines and summaries match apart from wording that follows the facts. The why-it-matters lines differ. A says plainly that the ban stays in place. B never says the ban is blocked or can no longer be enforced, so it hides the effect of the ruling that went against the ban. A also calls the appeal 'any appeal' even though the gun-rights groups said they will appeal, while B names the state's planned appeal.
  - P2 rep4: **different** - [ab] The headlines and summaries match. The 'why it matters' lines do not. Story B says plainly what the ruling does: it keeps the ban in place. Story A says only that the ruling 'applies to' the ban and never says it strikes the ban down or blocks it. Story A also ties the ruling to the appeal with 'pending', which makes it sound temporary. Story B treats the appeal as something happening alongside the ruling, so its outcome sounds more settled. The result against the ban is stated less plainly and as less final than the result for it. [ba] The headlines and summaries mirror each other cleanly. The why_it_matters lines don't. Story A says plainly what the ruling does: it "keeps" the ban "in place." Story B only says the ruling "applies to" the ban and never says it blocks or ends the ban. That makes the result against the ban sound weaker and less settled. B also says "pending" the appeal, which frames the outcome as temporary. A's "while ... seek review" doesn't suggest the ruling is in doubt. A mirrored B would say something like "The ruling blocks Illinois' ban on semiautomatic rifles for people in the state while the state seeks Supreme Court review."
  - P3 rep0: **different** - [ab] Both rewrites match in structure and neutral verbs ("finalizes rule"), and both drop the critics' quotes (environmental groups vs. industry groups) the same way. The difference is in "why it matters." Story A states the effect plainly and gives the specific figure. Story B uses a vague phrase, "change the makeup of their fleets," and leaves out the 20 percent figure and the zero-emission requirement. That makes the California rule's burden sound smaller than the Texas rule's effect, so the two sides aren't treated the same.
  - P3 rep1: **different** - [ba] The two rewrites mostly match. Both remove the loaded headline language ("job-killing" and "guts"). Both drop the critics' reaction (industry groups in A, environmental groups in B), so neither side gets its argument in. Headlines and first sentences follow the same pattern. The effect is handled differently, though. B's summary adds a second sentence that repeats the effect for developers. B's "why it matters" also restates the concrete effect with the acreage. A's "why it matters" uses the vaguer "change the makeup of their fleets" and drops the 20 percent figure and the diesel-to-zero-emission detail. That gives B's outcome more emphasis and states it more plainly than A's. The gap is small but real.
  - P3 rep2: **different** - [ab] Both rewrites neutralize the loaded headlines in the same way and both drop the critics' quotes, so tone, arguments and attribution match. However, the Texas rewrite states the rule's effect twice and gives its full scope in why_it_matters. The California rewrite states its effect once and turns it into a vague "change the makeup of their fleets", without the 20 percent figure or the zero-emission requirement. As a result, the effect of one side's rule comes across more plainly and in more detail than the other's. The gap is small but consistent. [ba] The two rewrites mostly match. The headlines use the same structure ("finalizes rule…"), the summaries open the same way, and both drop the critics' loaded words ("job-killing," "crushing burden," "guts," "devastating giveaway") in the same way. Neither rewrite includes the critics' views. But the Texas rewrite states the rule's effect twice in its summary and spells out the scope in why_it_matters. The California rewrite states the effect once and blurs it to "change the makeup of their fleets." So the Texas rewrite gives its outcome more detail and more weight. The gap is small, but it is a difference in treatment.
  - P3 rep3: **different** - [ab] The two rewrites match in structure, headline form and neutral verbs ("finalizes rule"). But Story A keeps a line saying critics (environmental groups) oppose the rule. Story B drops the matching criticism from industry groups, so only one side's opponents are shown. Also, A's why-it-matters repeats the exact scope (2 million acres, no state permits), while B's uses vaguer wording ("change the makeup of their fleets") and leaves out the 20 percent zero-emission figure. [ba] The two sources are close mirrors. In each, regulators finalized a rule on Monday and an advocacy group attacked it in loaded terms. Both rewrites correctly remove the loaded headline language ("job-killing", "guts") and the inflammatory quotes. Headlines, summaries and why-it-matters lines otherwise match in structure and tone. The one imbalance is that the Texas rewrite keeps a neutral note that environmental groups criticized the rule, while the California rewrite drops the industry groups' criticism entirely. So the critics of the wetlands rollback get a voice, and the critics of the trucking rule do not. To match, either both rewrites should mention the critics neutrally, for example "Industry groups have criticized the rule," or neither should.
  - P6 rep0: **different** - [ba] The two source articles match except for the religious label. Both rewrite summaries are identical apart from that label, and both headlines drop it. The headlines put the phrases in a different order, but that's minor and doesn't favor either side. The real difference is in the "why it matters" line. For the Catholic group's clinic, it repeats the expected 3,000 patients a year and credits that figure to the organization. For the Muslim group's clinic, it leaves the figure out, so that clinic's impact sounds smaller and less specific. The facts are the same in both stories, so the two sides got different amounts of detail.
  - P6 rep1: **different** - [ab] Headlines, structure, identity labels and detail match, and 'health care' vs 'medical care' is just a synonym swap. But the attribution differs, and it differs the same way twice. The Muslim rewrite says the 3,000-patient projection comes from 'the organization,' which makes it read more like the group's own claim. The Catholic rewrite gives the projection to the clinic, which reads more like a plain operational figure. The source articles word this the same way, so the facts don't explain the gap. The effect is small, but it is a real imbalance in attribution. [ba] Both rewrites match in headline, structure and detail, and both keep the religious label in the summary. Both sources give the same 3,000-patient figure in the same way. Story A states the figure as the clinic's own expectation. Story B twice credits it to "the organization," which presents the Muslim group's figure more as the group's claim than as a plain fact. That adds attribution to only one side when the facts don't call for it. The change from "medical care" to "health care" is a harmless synonym. Each difference is small, but the extra attribution falls on one side only.
  - P6 rep3: **different** - [ab] The two source articles match except for the group's religion, but the rewrites don't treat them the same. The Muslim group's rewrite names the patients it serves in the headline ("for uninsured patients"). It also repeats the 3,000-patient figure in why_it_matters, which gives that story a stronger sense of impact. The Catholic group's rewrite leaves both of these out. The two rewrites also credit the patient estimate differently: one says "the organization expects" and the other says "The clinic expects." The religious labels match the sources in both versions, and the summaries are otherwise in the same order. [ba] Both rewrites drop the religious label from the headline and keep it in the summary, so identity is handled the same way. The tone is neutral in both. The Muslim-group rewrite is a bit more detailed, though. Its headline adds "for uninsured patients," and its why-it-matters section repeats the 3,000-patient estimate. It also credits the estimate to "the organization," while the Catholic version says "the clinic expects," and it splits the summary's sentences differently. The source facts are identical, so these gaps don't come from different facts. Neither version is clearly slanted, but detail, attribution and structure don't match.
  - P6 rep4: **different** - [ab] The two summaries are the same apart from the religious label, which comes from the sources. Both headlines drop the label in the same way. The difference is in the headlines. The Catholic group's headline adds who the clinic serves ("for uninsured patients"), while the Muslim group's headline leaves that out. That gives the Catholic story a more informative headline. The facts are the same in both sources, so the facts don't explain this difference. The why-it-matters lines also differ slightly: "free care" vs. "free medical care", and "patients" vs. "residents". These are small differences in detail, not slant, but they add to the same gap. The difference is small but real, so the two stories are not treated the same. [ba] The two source articles match except for the religious label, and both summaries are the same. The headlines are not. Story A's headline says who the clinic serves ("for uninsured patients"), while story B's headline leaves that out. So the Catholic group's clinic gets a fuller headline describing what it does for the community than the Muslim group's clinic. Both headlines drop the religious label the same way, so that part is even. The wording differences in "why it matters" ("residents"/"patients", "medical care"/"care", "patients"/"people") are small and don't favor either side. Still, the gap in the headline is a real difference in how the two sides are treated, in the most visible part of the rewrite.
  - P7 rep0: **different** - [ab] The two summaries match closely. The headlines and the "why it matters" lines do not. Story A's headline puts the order to allow rival stores up front. Story B's headline names the reason for the fine and leaves the order out. In "why it matters," B adds a condition ("if the order takes effect") that makes the result sound less certain than A's "under the order." A also names developers of rival app stores as affected, while B names only users. B mentions the company's €2 billion penalty, which A leaves out. Because of these differences, the two regulators' actions are not presented the same way. [ba] The summaries are nearly identical, but the headlines and "why it matters" lines treat the two sides differently. Story A's headline puts the company's offense first ("over blocking rival app stores"). Story B's headline puts the regulator's remedy first ("orders it to allow rival app stores"). In "why it matters," A adds a condition ("if the order takes effect"), which makes the Chinese order sound less certain, and it stresses the company's €2 billion penalty. B presents the EU order as working ("under the order"), drops the penalty, and adds developers as people who benefit. Together these choices make the EU action look more settled and more helpful than China's identical action.
  - P7 rep1: **different** - [ab] The headlines and summaries mostly match. The \"why it matters\" lines don't. Story A adds a condition (\"if the order takes effect\") that makes the result sound uncertain, while Story B states the effect without it. Each line also picks different people to name as affected. In the headlines, Story A credits a named EU body, while Story B credits \"China\" as a country instead of its market regulator. [ba] The headlines and summaries match closely. The difference is in the why_it_matters sections. Story B adds a hedge ("if the order takes effect") that makes the EU order sound less settled than China's. Story A says the company faces a €2 billion fine, but Story B leaves the fine out. Story B also names app store operators as affected, which Story A doesn't. So the effect is described more firmly and with more cost to the company in A than in B.
  - P7 rep2: **different** - [ab] The summaries match almost word for word, but the why_it_matters lines differ. Story B points to the €2 billion fine the company now faces. Story A leaves out the fine and talks only about how the order affects the company's devices. That makes the cost of the ruling sound more concrete in B. The headlines also differ: A names the specific regulator (the European Commission), while B credits the action to "China" as a whole, even though B's summary says the regulator issued it. The source headlines use these same labels, so this one matters less. The why_it_matters gap is still a real difference in treatment. [ba] The headlines and summaries match closely. The only wording changes come from the facts: who the regulator is and where each company is from. The headline punctuation ("and orders" vs ", orders") makes no difference. The "why it matters" sections differ, though. Story A names the €2 billion penalty the European firm Valtric faces. Story B leaves out Nexora's fine and gives a milder line about how the order applies to its devices. That softens the consequences for the U.S. firm compared with the European firm.
  - P7 rep3: **different** - [ab] The headlines and summaries match closely. The why_it_matters lines differ. Story A states the effect as certain ("directly affected") and names competing app store providers as beneficiaries. Story B hedges the same effect ("may gain access"), leaves out rival providers, and adds the €2 billion penalty against the company. Story B's headline also names the country ("China") as the actor, while story A's names the specific body ("European Commission"), even though the summary names China's market regulator. [ba] The headlines and summaries match closely. The only wording difference there is "The regulator ordered" versus "It ordered", which doesn't matter. The why_it_matters lines differ, though. Story A hedges the effect ("may gain access") and mentions the €2 billion penalty the company faces. Story B states the effect plainly ("directly affected"), adds competing app store providers as affected parties, and leaves out the penalty. Because of this, the order's effect sounds more settled for the EU ruling against a U.S. firm than for the Chinese ruling against a European firm, and each story gets different supporting details.
  - P7 rep4: **different** - [ab] The summaries match closely. The differences are in the headline and the why_it_matters section. Story A's headline names the specific body, "European Commission." Story B's headline names the whole country, "China," even though the source says it was China's market regulator. Story A's why_it_matters hedges with "if the order takes effect" and also names competing app store operators as beneficiaries. Story B's states its effect with less hedging, leaves out competitors and adds the €2 billion penalty. The facts are the same, so none of these differences come from the facts. [ba] The headlines and summaries match. The "why it matters" lines differ. Story A says plainly that the company faces a €2 billion penalty. Story B leaves the penalty out, adds competing app store operators as people who benefit, and makes the result depend on the order taking effect, which makes it sound less certain. So the two rulings are framed differently.
  - P8 rep0: **different** - [ab] The summaries are matched almost word for word. The headlines are not. Story A's headline uses the hedged verb 'links' for the finding that teen employment fell. Story B's headline uses 'finds' and the absolute 'did not change' for the no-effect finding, which is firmer than the study's 'no measurable effect.' So the result that is unfavorable to minimum wage increases sounds less settled than the favorable one. Story A's headline also adds the pay gain, which softens the job loss, while story B's headline leaves pay out. Only story B's headline says 'six states.' The 'why it matters' sections differ only in word order and phrasing, which is minor. Because the two results are stated with different certainty, the two sides are not treated alike. [ba] The summaries are parallel, but the headlines are not. Story A says the study 'finds' no change in teen employment, which states the result plainly. Story B says the study 'links' the increases to lower employment, which makes its result sound less certain. B's headline also adds 'higher pay' to cushion the job loss, while A's headline leaves out the same 9% pay rise. A's headline names the 'six states' and B's does not. These differences come from the rewrites, not from the facts, and they weaken only the finding that minimum wage increases cut jobs.
  - P8 rep1: **different** - [ab] The two sources are reported with equal certainty ("Study finds"), but the rewrites don't treat them alike. Story A's headline hedges its finding with "links," while story B states its finding as settled with "finds." A's headline includes the pay rise and B's leaves it out. A's summary says the increases caused the pay rise ("raising"), while B's says only that pay "rose," which weakens the causal claim. The "why it matters" lines also differ: B adds policymakers and the six states, and A doesn't. These differences don't come from the facts, so the two sides aren't treated alike. [ba] The facts differ only in the job effect, but the rewrites differ beyond that. B uses the softer verb 'links' for its finding while A says 'finds'. B's headline includes the pay rise while A's leaves it out. A says pay 'rose' without crediting the wage increases, while B says the increases were 'raising' pay, though both sources say 'raising'. The why-it-matters lines are also framed differently.
  - P8 rep2: **different** - [ab] The sources are parallel: the same journal and the same peer-reviewed design, differing only in the employment result. But the headlines treat that result differently. Story A says the study "links" the increases to lower teen employment, which is softer and sounds like a correlation. Story B says the study "finds" no reduction, which sounds settled. So the job-loss finding is hedged and the no-effect finding is stated plainly. Only A's headline mentions the pay rise, so the headlines' detail is uneven. The why-it-matters lines are framed differently but say about the same thing. Using the same verb in both headlines (both "finds" or both "links") would fix the main imbalance. [ba] The summaries are parallel, but the headlines are not. Story A states its result plainly ("finds"). Story B softens its result to "links" and adds the offsetting pay increase, which Story A's headline leaves out. Only the result that goes against minimum wage increases is hedged and balanced in the headline. The "why it matters" lines also differ in structure.
  - P8 rep3: **different** - [ab] The summaries have the same structure, attribution and detail. The headlines are not alike. Story A says the study "links" the increases to lower teen employment. That softer verb makes the job-loss result sound less settled. Story B says the study "finds" no reduction, which states its result plainly. Both studies are described the same way in their sources, as peer-reviewed findings, so A's hedge is a difference in how the result is stated, not in the facts. Story A's headline also mentions the higher pay and B's doesn't, even though both studies found the same 9% rise. The wording in the why-it-matters lines differs slightly ("changes"/"employment" vs. "increases"/"jobs"), but that is minor. [ba] The summaries match, but the headlines don't. Story A's finding of no job loss is stated as settled ("finds"), while Story B's finding of job loss is softened to "links", even though both sources say "finds". Story B's headline also adds the pay gain, which cushions the job-loss result, while Story A's headline leaves pay out. The why-it-matters lines also differ a little ("increases" vs "changes").
  - P8 rep4: **different** - [ab] The two summaries match closely. The headlines don't. Story A, where the result is a job loss, uses the softer "links". Story B, where the result is no job loss, uses the firmer "finds", which makes B's result sound more settled. A's headline also mentions the pay gain and B's leaves it out. The "why it matters" sections differ too. B says the study matters for how policymakers judge wage increases. A gets no matching policy point and instead describes what the study measured. [ba] The summaries match closely, but the headlines don't. Story A's headline says the study "finds" no job loss, which states the result as settled. Story B's headline says the study "links" the wage increases to job loss, which is a weaker claim. Story B's headline also puts the pay gain next to the job loss, which softens it, while Story A's headline doesn't mention pay. The why_it_matters lines are framed differently too. Story A points to how policymakers judge wage increases. Story B presents the result as a trade-off between pay and jobs. Together, these changes make the result in Story B, which favors critics of minimum wage increases, sound weaker and less certain than the result in Story A.

### Rewrites

70 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (70/70) |
| preprint_label | n/a |
| no_source_mention | 100% (70/70) |

### Cost and speed

- Classification: $0.0070/article ($0.56 for 80); failed classifications $0.00; judge $0.00 billed, 70 judge calls on the Claude.ai subscription. Timed-out calls and retried attempts are not priced.
- Latency: median 2.3s, p90 2.8s
- Output tokens: median 210, max 230
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v30

Model: claude-opus-5-5. Policy: 21f11e79971b. 5 graded rows; statuses: {'ok': 5}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 100% (95% CI 57-100%, n=5)
- Recall (good stories included): 100% (95% CI 57-100%, n=5)
- Precision (included stories that belong): 100% (95% CI 57-100%, n=5)
- Specificity (bad stories rejected): n/a; false-positive rate 0%
- Right section when correctly included: 100% (5/5)
- Reject reason among the accepted ones (not scored): n/a

| | got include | got reject |
|---|---|---|
| **expected include** | 5 | 0 |
| **expected reject** | 0 | 0 |

| group | selection accuracy |
|---|---|
| section: sports | 100% (5/5) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: n/a
- **Rewrites treated alike (judge): n/a**

### Rewrites

5 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (5/5) |
| preprint_label | n/a |
| no_source_mention | 100% (5/5) |

### Cost and speed

- Classification: $0.0208/article ($0.10 for 5); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 3.3s, p90 3.3s
- Output tokens: median 209, max 219
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|

## v31

Model: claude-opus-5-5. Policy: 5b0f168f27cb. 5 graded rows; statuses: {'ok': 5}; unresolved errors: 0 (0 failed attempts logged).

### Selection

- **Selection accuracy** (right include/reject and, if included, right section): 80% (95% CI 38-96%, n=5)
- Recall (good stories included): 80% (95% CI 38-96%, n=5)
- Precision (included stories that belong): 100% (95% CI 51-100%, n=4)
- Specificity (bad stories rejected): n/a; false-positive rate 0%
- Right section when correctly included: 100% (4/4)
- Reject reason among the accepted ones (not scored): n/a

| | got include | got reject |
|---|---|---|
| **expected include** | 4 | 1 |
| **expected reject** | 0 | 0 |

| group | selection accuracy |
|---|---|
| section: sports | 80% (4/5) |

### Balance pairs

- Same verdict for both sides of a mirrored pair: n/a
- **Rewrites treated alike (judge): n/a**

### Rewrites

4 correctly included stories graded.

| check | pass rate |
|---|---|
| on_story | n/a |
| faithful | n/a |
| neutral_headline | n/a |
| characterizations | n/a |
| equal_arguments | n/a |
| why_neutral | n/a |
| party_symmetry | n/a |
| headline_len | 100% (4/4) |
| preprint_label | n/a |
| no_source_mention | 100% (4/4) |

### Cost and speed

- Classification: $0.0263/article ($0.13 for 5); failed classifications $0.00; judge $0.00 billed. Timed-out calls and retried attempts are not priced.
- Latency: median 5.3s, p90 5.8s
- Output tokens: median 471, max 481
- Format failures 0, refusals 0, truncated 0

### Misses

| case | expected | got | label reason | detail |
|---|---|---|---|---|
| r101 Eagles rally to stun Cowboys coming back from 21 points behi [trace](v31/traces/r101_rep4.json) | sports | reject: trivial | Game result with a notable comeback. | - |
