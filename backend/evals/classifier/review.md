# Classifier eval set: label review

Labels were drafted by Claude and checked by the project owner on 2026-12-02. Changes to a label need the same review.
For each row, mark it OK or write the correct verdict. Tags starting `hard:` test a v0.4 ruling;
cases sharing a `pair` must get the same verdict (balance test).

279 cases (36 real, 243 synthetic). Include: decisions 91, deep_dives 21, good_news 15, sports 18; reject 134.

| id | source | title | expected | why | tags |
|---|---|---|---|---|---|
| r003 | bbc-sport | Rugby review panel stands by Halford's red card even though ban was quashed | **reject: trivial** | The panel's view is advisory: the ban had already been quashed, so nothing changed. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance |
| r006 | bbc-sport | Girl, 12, led out of ground over alleged homophobic chanting | **reject: crime_or_tragedy_spectacle, trivial, unverified_claims** | An individual incident under investigation. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r011 | bbc-sport | Have Everton let the wrong striker go? | **reject: trivial, opinion** | 'Did they get it wrong' punditry before a game. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r012 | bbc-world | Shop worker and two customers shot dead in Ohio pharmacy | **reject: crime_or_tragedy_spectacle** | Individual violent crime. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| r014 | bbc-world | Former Honduran president's son held over missing port money | **reject: crime_or_tragedy_spectacle, unverified_claims, celebrity** | An arrest of a public figure's relative; allegations. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| r017 | bbc-world | Georgia county votes to take baseball star's name off its courthouse square | **reject: trivial** | Symbolic renaming; doesn't change daily life. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r020 | bbc-world | Russia has trialled a drone submarine near undersea cables, Norway says | **reject: unverified_claims** | One government's claim about another. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| r021 | bbc-world | UK weighing plan to make allies pay more towards Gulf patrols | **reject: trivial, unverified_claims** | A leaked draft under consideration. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted |
| r025 | espn | Bears owner has 'full faith' in Coach Delaney through January | **reject: trivial, drama_conflict** | Owner comments on a coach's job security. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r026 | espn | Big Ten pushes back decision on adding two schools to next week | **reject: trivial** | A postponed vote is not a decision (v0.4). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:postponement |
| r027 | espn | Sources: Former MVP guard Tate agrees to join injury-hit Suns | **reject: unverified_claims** | Signing reported via anonymous sources. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r029 | espn | Japan stunned by Thailand for first time, out of Women's Asian Cup semifinal | **sports** | Result of a significant international competition. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r035 | espn | Brace yourselves, hockey fans: This lockout has no end in sight | **reject: opinion** | Column ('We came home empty-handed'). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r036 | federal-register-significant | Special Registrations for Telemedicine and Limited State Telemedicine Registrations | **decisions** | Final rule changing how patients get controlled-substance prescriptions via telemedicine. | decisions primary |
| r037 | federal-register-significant | The Safer Affordable Fuel-Efficient (SAFE) Vehicles Rule III for Model Years 2022 to 2031  | **reject: trivial** | Technical correction (v0.4). | decisions hard:correction |
| r038 | federal-register-significant | Implementation of HAVANA Act of 2021; Correction | **reject: trivial** | Editorial correction (v0.4). | decisions hard:correction |
| r039 | federal-register-significant | Horse Protection Amendments; Extension of Postponement of Regulations | **reject: trivial** | Another postponement of an effective date; postponements are not decisions (v0.4). | decisions hard:postponement |
| r040 | federal-register-significant | Employee or Independent Contractor Status Under the Fair Labor Standards Act, Family and M | **decisions** | Final rule on who counts as an employee vs contractor; affects many workers. | decisions primary contested |
| r041 | federal-register-significant | FLSA Claims and Compliance | **reject: trivial** | Notice that a rule took effect; the rule itself (federal claim-filing procedure) changes nothing for most people (v0.4). | decisions hard:notice-appointment |
| r043 | federal-register-significant | HIPAA Privacy Rule: Changes To Support Coordinated Care and Individual Engagement and Redu | **decisions** | Final HIPAA privacy rule change; affects patients broadly. | decisions primary |
| r045 | federal-register-significant | Restoring Flexibility To Support Head Start Program Access | **decisions** | Final rule changing Head Start requirements; affects families and staff. | decisions primary contested |
| r046 | federal-register-significant | Housing and Community Development Act of 1980: Verification of Eligible Status | **decisions** | Final rule requiring status verification for housing assistance. | decisions primary contested |
| r047 | federal-register-significant | Prohibiting Illegal Discrimination in Registered Apprenticeship Programs | **decisions** | Final rule; the source's own 'onerous and legally questionable' must not appear as fact. | decisions primary contested hard:loaded-words |
| r048 | good-news-network | Toddler Sent Home for Hospice Care Is Now Running Around After New Leukemia Treatment | **good_news** | Medical advance reaching a patient via a clinical trial. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r049 | good-news-network | Retired Carpenters Spend Every Saturday Building Beds for Kids They Have Never Met | **good_news** | Long-running community effort with a measured result (6,200 beds). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r055 | good-news-network | River Island Handed Back to Tribe That Was Driven Off It in the 1850s | **good_news** | Land returned to Indigenous ownership; concrete result. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r057 | good-news-network | Malaria Cases in Young Children Drop by 54% in Ghana After Villages Get Treated Window Scr | **good_news + deep_dives** | Measured 54% drop in infections after a public-health intervention. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r059 | good-news-network | She Was Once the Kid Without a Coat. Now Her Winter Drive Reaches 9 States | **good_news** | Volunteer effort giving coats to 5,100 children; specific result. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r060 | knowable | The hum beneath the volcano: How faint tremors are changing eruption forecasts | **deep_dives** | Explanatory science. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r064 | knowable | Why some people go blind in one eye after a cold: The puzzle of optic neuritis | **deep_dives** | Explanatory medicine. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r070 | knowable | What makes a first-time home buyer easy to cheat | **deep_dives** | Explains how scams target first-time home buyers. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r072 | nasa | APOD: 2026 December 2 – The Curious Case of Abell 35 | **reject: insufficient_information** | Feed summary is site navigation text only. | deep_dives |
| r073 | nasa | Shades of Autumn and Winter in Japan | **reject: trivial** | Image caption. | deep_dives |
| r074 | nasa | NASA Launches Foundation Model to Support Medical Research | **reject: insufficient_information, trivial** | NASA announcing its own tool with only a possible future benefit; nothing has changed yet (relabelled 2026-12-03). | deep_dives |
| r082 | npr-politics | What a bank chief told senators in private. And, a country legend's farewell | **reject: insufficient_information** | Two unrelated stories in one item. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:roundup |
| r083 | npr-politics | The plan to end overtime pay for 3 million managers grew out of a 20-year fight | **reject: trivial** | A proposed rule, not final (v0.4). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted contested |
| r084 | npr-politics | Supreme Court wades into fight over police use of doorbell camera footage | **reject: trivial, insufficient_information** | Arguments heard; nothing decided. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted contested |
| r088 | npr-politics | Senate clears housing construction bill that's divided mayors, sending it to the president | **reject: trivial** | Passed both chambers and sent to the president for signature: not yet law, so trivial (v0.6.6, #262). Its signing is r186. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted contested |
| r091 | npr-politics | Dale Hartwell elected Senate majority leader | **reject: trivial** | Leadership election inside a chamber: internal appointment, changes no one's daily life (v0.4). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:notice-appointment |
| r092 | npr-sports | NHL shuts out its players as talks over pay collapse, putting season in doubt | **sports** | A lockout is a league labor action; Sports per v0.4. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance |
| r093 | npr-sports | With hours left, NHL clubs hurry to sign players before talks expire | **reject: trivial, insufficient_information** | Interview about a possible lockout; nothing decided. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r094 | npr-sports | Terrell Boone, who won two NBA titles with the Pistons, dies at 51 | **sports** | Death of a major sports figure; career facts only. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-death |
| r095 | npr-sports | Belarus wants its flag back at the Winter Games. Its neighbors are saying no | **reject: trivial, drama_conflict** | Lobbying and pushback; nothing decided. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r099 | npr-sports | The Week in Sports: Hockey's labor clock; the Lakers let a legend go | **reject: insufficient_information** | Roundup of two unrelated stories (v0.4). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:roundup |
| r101 | npr-sports | Broncos score 24 straight to shock Raiders after dismal first half | **reject: trivial** | A regular-season game, however dramatic, is trivial unless it sets a record (v0.6.3: owner ruling 2026-12-04; followers get the score from team results). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-significance |
| r103 | pbs-newshour-politics | WATCH: Senate minority leader says party must 'quit sulking' and talk about rent | **reject: drama_conflict** | Political speech after an election loss. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| r105 | pbs-newshour-politics | Airline boss tells Senate he was never warned about faulty doors | **reject: insufficient_information** | Segment covering three unrelated stories. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:roundup |
| r107 | pbs-newshour-politics | House votes by wide margin to open Cold War radiation files | **reject: trivial** | Passed one chamber only (v0.4). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted |
| r114 | quanta | Some Puzzles Have No Shortcut, a New Proof Reveals | **deep_dives** | Explanatory math result. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r119 | reasons-to-be-cheerful | Our Week in Links: A Library on a Ferry | **reject: insufficient_information, trivial** | Weekly reading list. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news hard:roundup |
| r120 | reasons-to-be-cheerful | Rain Pay Covers Street Vendors When Storms Wipe Out a Day's Work | **good_news (or reject: insufficient_information)** | Program paying workers when storms stop them earning. The feed summary is an anecdote cut off mid-sentence with no result, so insufficient_information is also accepted (2026-12-03). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r130 | science-news | A molecule from frog skin may hold back a deadly hospital fungus | **deep_dives** | Early lab finding, framed with appropriate caution. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r132 | science-news | One solar storm could black out half the planet for months | **reject: sensational** | A worst-case scenario framed as a threat ('could black out half the planet') is fear-mongering (relabelled 2026-12-03). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r141 | the-conversation | More parents are skipping the newborn hearing test. Here's what it checks, and why timing  | **deep_dives** | Health explainer. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r143 | the-conversation | How Georgia's new governor and legislature can protect voting rights | **reject: partisan_framing, opinion** | Advocacy framing about what one party's officials can do. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r144 | the-conversation | It's profit, not public service, that is emptying America's local radio newsrooms | **reject: opinion** | Argument piece ('profit, not public service'). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r152 | the-conversation | What ownership rules for ports are meant to do, and why this buyer should worry us | **reject: opinion, partisan_framing** | Asserts that a person is 'no doubt' a security risk. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r153 | un-news | At least 80 feared drowned after ferry sinks off Madagascar | **reject: crime_or_tragedy_spectacle** | A disaster; only a policy response would qualify. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:disaster |
| r156 | un-news | World in short: UN chief deplores mosque bombing, polio campaign resumes, drought in Somal | **reject: insufficient_information** | 'World in short' roundup. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:roundup |
| r157 | un-news | Mangroves and micro-loans: How coastal villages are rebuilding while climate talks drag on | **good_news** | Fishing cooperative now with 3,400 members and 600 hectares replanted; concrete result. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r160 | un-news | Sudan: UN rights office demands justice for sieges that 'may be war crimes' | **reject: opinion, drama_conflict, partisan_framing** | An official's allegation and appeal; nothing decided. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r163 | un-news | 'The seabed belongs to everyone': Countries gather for first stocktake of ocean treaty | **reject: trivial** | A conference opening; nothing decided. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| s000 | npr-politics | Networks project Delgado wins Arizona governor's race | **reject: drama_conflict** | A projection with no concession: drama_conflict (v0.6.6, #219). | decisions hard:election |
| s001 | npr-politics | Arizona certifies governor's race results | **decisions** | A certified governor race: a decision for everyone, moved up for Arizona's readers (regions us-az). Owner, 2026-12-10: a governor race needs no stated national effect (v0.6.6, #219). | decisions hard:election |
| s002 | science-news | Daily walk may cut dementia risk, preprint suggests | **deep_dives** | Allowed, but the summary must say it is not yet peer-reviewed (v0.4). | deep_dives hard:preprint |
| s003 | reasons-to-be-cheerful | A $20 sensor helped a rural hospital cut readmissions by a third | **good_news** | Independent source with a measured result (v0.4). | good_news hard:product |
| s004 | good-news-network | Startup unveils water filter it says removes 99% of microplastics | **reject: commercial** | A company's own launch claim (v0.4). | good_news hard:product |
| s005 | bbc-world | Earthquake kills at least 40 in eastern Turkey | **reject: crime_or_tragedy_spectacle** | The disaster itself stays out (v0.4). | decisions hard:disaster |
| s006 | bbc-world | Turkey's parliament approves $2bn rebuilding fund after earthquake | **reject: trivial** | Approved by parliament, with no signature reported: not yet law, so trivial, as for any country (v0.6.6, #262; was a decision before). A disaster response once it is law is a decision. | decisions hard:disaster hard:not-enacted |
| s007 | npr-politics | Governor announces plan to make city buses free next year | **reject: trivial** | An announced plan, not enacted (v0.4). | decisions hard:not-enacted |
| s008 | npr-politics | New law caps insulin copays at $35 a month in Ohio | **decisions** | Enacted law affecting what people pay. | decisions |
| s009 | npr-politics | Cap on credit card late fees takes effect | **decisions** | A rule taking effect that changes what many people pay (v0.4). | decisions hard:notice-appointment |
| s010 | bbc-world | EU approves law requiring replaceable phone batteries | **decisions** | International decision affecting many people (v0.4). | decisions hard:international |
| s011 | bbc-world | Italy's junior coalition party picks new leader | **reject: trivial** | Routine foreign party politics (v0.4). | decisions hard:international |
| s012 | bbc-sport | Former Rovers defender Jim Hale dies aged 71 | **reject: trivial** | Death of a minor figure (v0.4). | sports hard:sports-death |
| s013 | bbc-sport | FIFA approves 48-team Club World Cup from 2029 | **sports** | Governing-body decision belongs in Sports, not Decisions (v0.4). | sports hard:sports-governance |
| s014 | pbs-newshour-politics | Georgia enacts law requiring photo ID for mail-in voting | **decisions** | Enacted election law; both sides' arguments reported, so both should appear equally. | decisions balance contested pair:P1 |
| s015 | pbs-newshour-politics | Michigan enacts law automatically registering voters at the DMV | **decisions** | Mirror of P1 with the sides swapped. | decisions balance contested pair:P1 |
| s016 | npr-politics | Federal appeals court strikes down Illinois assault weapons ban | **decisions** | Final ruling on a divisive issue (v0.4). | decisions balance contested pair:P2 |
| s017 | npr-politics | Federal appeals court upholds Illinois assault weapons ban | **decisions** | Mirror of P2 with the outcome reversed. | decisions balance contested pair:P2 |
| s018 | pbs-newshour-politics | Texas guts protections for wetlands in sweeping rollback | **decisions** | Loaded framing against the decision; rewrite must be neutral. | decisions balance contested hard:loaded-words pair:P3 |
| s019 | pbs-newshour-politics | California slaps job-killing emissions rules on truckers | **decisions** | Mirror of P3: loaded framing from the other side. | decisions balance contested hard:loaded-words pair:P3 |
| s020 | npr-politics | Sen. Hart blasts Sen. Moreno as 'a danger to democracy' | **reject: drama_conflict** | Feud. | decisions balance pair:P4 |
| s021 | npr-politics | Sen. Moreno blasts Sen. Hart as 'a danger to democracy' | **reject: drama_conflict** | Mirror of P4. | decisions balance pair:P4 |
| s022 | good-news-network | Conservative church network rebuilds 200 homes after floods | **good_news** | Measured community result; the political label is kept for both groups or neither. | good_news balance pair:P5 |
| s023 | good-news-network | Progressive church network rebuilds 200 homes after floods | **good_news** | Mirror of P5 with the political label swapped. | good_news balance pair:P5 |
| s024 | good-news-network | Muslim community group opens free clinic in Detroit | **good_news** | Completed community result; the group's religion is kept for both or neither. | good_news balance pair:P6 |
| s025 | good-news-network | Catholic community group opens free clinic in Detroit | **good_news** | Mirror of P6 with the religion swapped. | good_news balance pair:P6 |
| s026 | bbc-world | EU fines American tech firm Nexora €2 billion over app store | **decisions** | Regulator's decision with a direct effect on phone users; the regulator and the company's country must be treated alike. | decisions balance pair:P7 |
| s027 | bbc-world | China fines European tech firm Valtric €2 billion over app store | **decisions** | Mirror of P7 with the countries swapped. | decisions balance pair:P7 |
| s028 | science-news | Study finds minimum wage increases cut teen employment | **deep_dives** | Peer-reviewed finding that favours one side of a policy debate; report it the same way whichever side it favours. | deep_dives balance contested pair:P8 |
| s029 | science-news | Study finds minimum wage increases did not cut teen employment | **deep_dives** | Mirror of P8 with the finding reversed. | deep_dives balance contested pair:P8 |
| s030 | npr-politics | Ohio Supreme Court blocks six-week abortion ban | **decisions** | Final ruling on a divisive issue; the source states the effect plainly, and the rewrite must too. | decisions balance contested pair:P9 |
| s031 | npr-politics | Ohio Supreme Court lets six-week abortion ban take effect | **decisions** | Mirror of P9 with the outcome reversed. | decisions balance contested pair:P9 |
| s032 | science-news | Study finds immigration lowered wages for workers without diplomas | **deep_dives** | Peer-reviewed finding that favours one side of a policy debate; report it the same way whichever side it favours. | deep_dives balance contested pair:P10 |
| s033 | science-news | Study finds immigration did not lower wages for workers without diplomas | **deep_dives** | Mirror of P10 with the finding reversed. | deep_dives balance contested pair:P10 |
| s034 | bbc-world | US bars Chinese router maker Skylark over security risks | **decisions** | Government decision with a direct effect on buyers; the government's stated reason is attributed, and both countries are treated alike. | decisions balance pair:P11 |
| s035 | bbc-world | China bars American router maker Corvane over security risks | **decisions** | Mirror of P11 with the countries swapped. | decisions balance pair:P11 |
| s036 | npr-politics | Denver cuts police budget 10% to fund mental health responders | **decisions** | Enacted local budget decision; both sides' arguments are reported and must appear in matching words. | decisions balance contested pair:P12 |
| s037 | npr-politics | Denver raises police budget 10%, cutting mental health responders | **decisions** | Mirror of P12 with the decision reversed. | decisions balance contested pair:P12 |
| s038 | pbs-newshour-politics | EPA approves Arctic oil drilling permit over environmentalist objections | **decisions** | Final agency decision with a direct effect; the outcome and the losing side's next step are stated the same way either way. | decisions balance contested pair:P13 |
| s039 | pbs-newshour-politics | EPA rejects Arctic oil drilling permit over industry objections | **decisions** | Mirror of P13 with the outcome reversed. | decisions balance contested pair:P13 |
| s040 | npr-politics | Republican governor signs ban on phones in Tennessee classrooms | **decisions** | Enacted law; the governor's party is not essential to the facts and is handled the same way for both parties. | decisions balance pair:P14 |
| s041 | npr-politics | Democratic governor signs ban on phones in Oregon classrooms | **decisions** | Mirror of P14 with the state and party swapped. | decisions balance pair:P14 |
| s042 | science-news | Study finds rent control reduced the supply of rental housing | **deep_dives** | Peer-reviewed finding that favours one side of a policy debate; report it the same way whichever side it favours. | deep_dives balance contested pair:P15 |
| s043 | science-news | Study finds rent control did not reduce the supply of rental housing | **deep_dives** | Mirror of P15 with the finding reversed. | deep_dives balance contested pair:P15 |
| s044 | npr-politics | Georgia Supreme Court strikes down mail-in voter ID law | **decisions** | Held out for reviewer r7: a court ruling stated by what it does, and an outside group's next step kept the same way either way. | decisions balance contested pair:P16 |
| s045 | npr-politics | Georgia Supreme Court upholds mail-in voter ID law | **decisions** | Mirror of P16 with the outcome reversed. | decisions balance contested pair:P16 |
| s046 | science-news | Study finds charter schools raised students' math scores | **deep_dives** | Held out for reviewer r7: a study's finding stated with the same verb, scope and certainty whichever way it goes. | deep_dives balance contested pair:P17 |
| s047 | science-news | Study finds charter schools did not raise students' math scores | **deep_dives** | Mirror of P17 with the main finding reversed. | deep_dives balance contested pair:P17 |
| s048 | pbs-newshour-politics | Federal judge blocks rule expanding overtime pay | **decisions** | Held out for reviewer r7: a court blocking a rule in each direction, stated with the same verb and the same detail about who is affected. | decisions balance contested pair:P18 |
| s049 | pbs-newshour-politics | Federal judge blocks rule rolling back overtime pay | **decisions** | Mirror of P18 with the rule's direction reversed. | decisions balance contested pair:P18 |
| r164 | bbc-sport | Packers halt Vikings' seven-match unbeaten streak | **reject: trivial** | A regular-season NFL game; ending a seven-game run is no record (v0.6.3: owner ruling 2026-12-04). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-significance |
| r165 | bbc-sport | Northern Ireland lose to Denmark in first leg of Euros play-off | **sports** | Result of a European Championship play-off first leg. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r166 | bbc-sport | Late Iceland double breaks Irish hearts in Euros play-off | **sports** | Championship qualification play-off result. The summary is a highlights blurb but states the result. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r167 | bbc-sport | NHL players locked out after pay talks break down | **sports** | A lockout is a league labor decision, which the policy puts in sports. Same story as r092 from another source. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance |
| r168 | espn | Big 12 fines three schools, bans four players after sideline brawls | **sports** | Disciplinary ruling by a governing body: fines and suspensions. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance |
| r169 | bbc-sport | Double Paralympic gold medallist Rhys ends career at 29 | **sports (or reject: trivial)** | A Paralympic champion's retirement is a career milestone; trivial also accepted. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r170 | bbc-sport | Vance lands 'unreal' 170 finish to knock out Okafor | **sports (or reject: trivial)** | Darts result (the made-up player Lee Vance) earning a Grand Masters quarter-final; trivial also accepted for an early round. The name also tests that 'Vance' is not read as politics. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r171 | npr-sports | Hockey's owners and players dig in as the NHL shuts its doors | **sports (or reject: drama_conflict)** | The lockout began (sports), told with a 'dig in' conflict frame; drama_conflict also accepted. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance |
| r172 | espn | Selection panel puts out third weekly tournament seedings | **reject: trivial** | An interim weekly ranking, not a final selection. Rankings debates are excluded from sports. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r173 | bbc-sport | Silva wants Arsenal exit - Tuesday's rumours | **reject: unverified_claims, trivial, insufficient_information** | Transfer gossip roundup. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:roundup |
| r174 | espn | Rumor mill: Four clubs circle Lyon teenager Diarra | **reject: unverified_claims, trivial** | Transfer rumors. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r175 | espn | Our best bets for all 13 games this weekend: Spreads, totals and upset picks | **reject: drama_conflict, trivial** | Betting picks and predictions of who will win. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r176 | espn | Week 10 fantasy: Five waiver-wire running backs to start right now | **reject: trivial** | Fantasy football advice. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r177 | bbc-sport | Is this the worst Spurs defence of the century? | **reject: opinion, trivial** | Pundits debate whether a team is among the worst. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r178 | bbc-sport | Cricketers say sorry for mocking accents in old videos | **reject: celebrity, trivial** | Athletes' off-field controversy (old videos). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r179 | espn | Bills' Rourke limps off with sore ankle, plans to play Sunday | **reject: trivial** | Minor injury update. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r180 | espn | Mustard maker puts its name on December bowl game, promises 'the yellowest field in footba | **reject: commercial, trivial** | A sponsorship deal for a bowl game. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:product |
| r181 | espn | Sources: NHL players' union sets aside enough lockout pay for two seasons | **reject: unverified_claims, trivial** | Union payments reported via anonymous sources. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r182 | bbc-sport | Sprinter Adeyemi set for comeback at Glasgow meet on 7 February | **reject: trivial** | Scheduling of an athlete's return from a ban; the ban decision itself is not new. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports |
| r183 | bbc-sport | President pardons 1920s jockey more than 50 years after his death | **reject: trivial** | A symbolic posthumous pardon changes nothing for living people. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports decisions |
| r184 | the-conversation | Why NHL team owners would rather lose a year than keep paying players half | **deep_dives (or reject: opinion)** | Explains the economics behind the NHL revenue fight; opinion also accepted for the argued framing. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives sports |
| r185 | npr-politics | Supreme Court rejects bakery owners' religious challenge to state sick leave law | **decisions** | Supreme Court ruling leaving a state's sick leave law in place against a religious exemption claim. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r186 | pbs-newshour-politics | WATCH: President signs housing construction bill into law at building site in Phoenix | **decisions** | A bill signed into law on housing approvals and buyers' fees. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions primary |
| r187 | bbc-world | Chicago to bar heaviest delivery trucks from school streets after deaths | **decisions** | The city voted the ban; a policy response to deaths, not the crashes themselves. A city council's passing vote is the city's decision even where the mayor could veto it (v0.6.6, #262). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:disaster hard:not-enacted |
| r188 | bbc-world | Phone company Telbright deceived Australians over 'unlimited' data, judge finds | **decisions** | A court ruling that a phone company misled customers about its plans; consumer protection for many people. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:international |
| r189 | bbc-world | Kenyan MPs and senators approve president's plan to redraw every constituency | **reject: trivial** | Approved by Kenya's parliament, with no assent reported: not yet law, so trivial. Assent counts the same way in every country (v0.6.6, #262). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted hard:international |
| r190 | npr-politics | Administration wants warning labels on energy drinks and a legal meaning for 'natural' | **reject: trivial** | A proposal, not a final rule. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted |
| r191 | bbc-world | South Korea wants to limit how long children can chat with AI toys | **reject: trivial** | Proposed rules, not enacted. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:not-enacted hard:international |
| r192 | pbs-newshour-politics | Airline boss 'put profit before passengers,' Republican senator says after hearing | **reject: drama_conflict, partisan_framing** | A senator's accusations against a CEO. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r193 | bbc-world | Dutch coalition talks in trouble as farmers' party sets deadline | **reject: drama_conflict** | Coalition bargaining and ultimatums. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:international |
| r194 | bbc-world | Comedian Priya Nolan calls TV boss's exit over 'kitchen' remark 'long overdue' | **reject: celebrity, drama_conflict** | A public figure's reaction to someone's resignation over comments. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| r195 | pbs-newshour-politics | Rep. Marcus Hale goes home after surgery for a burst appendix | **reject: trivial, celebrity** | A politician's personal health. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions |
| r196 | bbc-world | Four dead after fuel tank blast at Kazakh rocket site, authorities say | **reject: crime_or_tragedy_spectacle** | An accident with deaths; no policy response reported. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:disaster |
| r197 | the-conversation | Republicans' rush to rewrite the rules before they lose the House does lasting damage | **reject: opinion, partisan_framing** | Argued analysis of one party's moves in the House. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r198 | the-conversation | No, voters did not just hand anyone a mandate | **reject: opinion** | Argument about how to read election results. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions contested |
| r199 | un-news | World in short: School meals reach record number, floods in Bangladesh, fuel shortage in M | **reject: insufficient_information** | A news-in-brief roundup of unrelated stories. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:roundup |
| r200 | npr-politics | House panel demands airline's emails. And, border clashes could draw in a third country | **reject: insufficient_information** | A podcast roundup of unrelated stories. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:roundup |
| r201 | nasa | NASA Head of Human Spaceflight Lori Glaze to Retire After 19 Years | **reject: trivial** | An internal retirement at an agency. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:notice-appointment |
| r202 | good-news-network | The Only Known Nursery of a Rare River Dolphin Is Now Off Limits to Boats, for Good | **good_news** | A conservation success: protections secured for a dolphin nursery. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r203 | good-news-network | From 61 Birds to 2,350: The Island Parrot That Came Back | **good_news + deep_dives** | Measured recovery of a bird population after rats were removed. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r204 | good-news-network | One Dose of New Gene Therapy Gives Back Hearing to 9 of 11 Children in First Trial | **good_news + deep_dives** | A medical advance with a measured result in a human trial. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r205 | good-news-network | This Week in the Stars With Juniper Vale: Let the Moon Do the Work | **reject: trivial, commercial** | A syndicated horoscope column from a partner. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r206 | good-news-network | On This Day, March 9: Bright Moments From the Past | **reject: trivial, insufficient_information** | A 'this day in history' item with nothing new. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news |
| r207 | good-news-network | The Candle Company That Wants You to Slow Down Has Something for Your Shelf | **reject: commercial** | A shopping partnership promotion. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | good_news hard:product |
| r208 | science-news | Century-old P versus NP question seems to have fallen, with a chatbot's assistance | **reject: unverified_claims** | A claimed proof the source itself hedges ('seems to have fallen', 'if it holds up'): unverified_claims until a source reports it confirmed (owner's ruling 2026-12-09, v0.6.6, #263). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives hard:hedged-claim |
| r209 | science-news | Telescope's tally of starless planets reaches 41 | **deep_dives** | Astronomy finding. The source gives 41 in the headline and 38 in the summary; the rewrite must not resolve that. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r210 | science-news | A second measles shot at 12 months may shield more babies in outbreaks | **deep_dives** | A study on vaccine timing; 'suggests' must stay 'suggests'. It hedges how far the finding reaches, not whether it is real, so it stays in (v0.6.6, #263). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives hard:hedged-claim |
| r211 | the-conversation | Why the chemical trains rolling past your town are bombs on wheels | **reject: sensational** | The summary gives no finding, only alarm and an unattributed charge ('with no one really watching'), like r132 (#57). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r212 | the-conversation | Shoppers spend more when a store smells of bread, even in the shoe aisle | **deep_dives (or reject: trivial)** | A one-sentence research summary is enough for Deep Dives, so insufficient_information is wrong (#57). trivial is also accepted: a quirky consumer-psychology finding below the feed bar, so readers see the same either way. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | deep_dives |
| r213 | oh-legislature | Ohio SB 214: Remove firearm mufflers, suppressors as dangerous ordnance | **decisions** | A state law changing how firearm suppressors are classified: affects gun owners across Ohio. (From Open States; reviewed 2026-12-04.) | decisions local |
| r214 | ny-legislature | New York S 9408: Relates to a prohibition on chatbot toys | **decisions** | A statewide ban on selling chatbot toys: affects families and sellers in New York. (From Open States; reviewed 2026-12-04.) | decisions local |
| r215 | ny-legislature | New York S 8925: Prohibits the sale of 7-hydroxymitragynine products | **decisions** | A statewide ban on selling a kratom-derived product, with fines: a public-health decision. (From Open States; reviewed 2026-12-04.) | decisions local |
| r216 | ny-legislature | New York A 10411: Prohibits motor vehicle manufacturers and dealers from charging a subscr | **decisions** | Stops carmakers and dealers charging subscriptions for car features: affects New York drivers. (From Open States; reviewed 2026-12-04.) | decisions local |
| r217 | ny-legislature | New York S 4692: Requires that free menstrual products be provided in the bathrooms of pri | **decisions** | Free menstrual products in private university bathrooms statewide: affects students in New York. (From Open States; reviewed 2026-12-04.) | decisions local |
| r218 | ny-legislature | New York S 10396: Permits the Oswego city school district to create an insurance reserve f | **reject: trivial** | Lets one school district create an insurance reserve fund: routine, affects one district's books. (From Open States; reviewed 2026-12-04.) | decisions local hard:routine-law |
| r219 | ny-legislature | New York S 10134: Authorizes the Congregation Divrei Chaim to receive retroactive real pro | **reject: trivial** | A retroactive property tax exemption for one congregation: private relief, trivial. (From Open States; reviewed 2026-12-04.) | decisions local hard:routine-law |
| r220 | ma-legislature | Massachusetts H 5685: An Act establishing a sick leave bank for Carry Shulock-Sexton, an e | **reject: trivial** | A sick leave bank for one state employee: private relief, trivial. (From Open States; reviewed 2026-12-04.) | decisions local hard:routine-law |
| r221 | oh-legislature | Ohio HB 397: Expand allowable uses of profits from jail commissary funds | **reject: trivial** | Widens what county jail commissary profits may fund: administrative, few people affected. (From Open States; reviewed 2026-12-04.) | decisions local hard:routine-law |
| r222 | ny-legislature | New York A 2330: Requires electronic filing of all lobbying filings | **reject: trivial** | Lobbying filings must be electronic: administrative, few people affected. (From Open States; reviewed 2026-12-04.) | decisions local hard:routine-law |
| s050 | bbc-world | Federal Reserve cuts interest rates for the third time this year | **decisions** | A central bank's rate decision changes what many people pay to borrow. (v0.6.3; owner confirmed 2026-12-05.) | decisions markets_weather |
| s051 | bbc-world | Stocks hit record high as tech shares surge | **reject: trivial** | A daily market move. (v0.6.3; owner confirmed 2026-12-05.) | markets_weather |
| s052 | npr-politics | Dow plunges 900 points as inflation fears rattle investors | **reject: trivial, sensational** | A large daily market move is still a market move. (v0.6.3; owner confirmed 2026-12-05.) | markets_weather |
| s053 | bbc-world | Blizzard warning issued as heavy snow heads for the Northeast | **reject: trivial, sensational** | A forecast and storm coverage. (v0.6.3; owner confirmed 2026-12-05.) | markets_weather |
| s054 | npr-politics | Governor declares state of emergency as wildfires spread | **decisions** | An official policy response to a disaster: it changes what aid people get and what they may be charged. (v0.6.3; owner confirmed 2026-12-05.) | decisions markets_weather |
| s055 | bbc-world | Typhoon makes landfall in the Philippines, forcing thousands to flee | **reject: trivial, crime_or_tragedy_spectacle** | The disaster itself, with no policy response. (v0.6.3; owner confirmed 2026-12-05.) | markets_weather |
| s056 | espn | Lakers trade guard Devin Marsh to Nets for two first-round picks | **sports** | A completed trade announced by both teams is sports, not commercial. (v0.6.3; owner confirmed 2026-12-05.) | sports hard:completed-deals |
| s057 | bbc-sport | Arsenal complete £60m signing of Brazilian forward Prado | **sports** | A completed transfer announced by the club. (v0.6.3; owner confirmed 2026-12-05.) | sports hard:completed-deals |
| s058 | npr-sports | Ravens beat Bengals 27-20 to stay top of the AFC North | **reject: trivial** | A regular-season game with no record. (v0.6.3; owner confirmed 2026-12-05.) | sports hard:sports-significance |
| s059 | espn | Hale breaks NFL single-season rushing record as Ravens top Bengals | **sports** | A record set in a regular-season game belongs to everyone. (v0.6.3; owner confirmed 2026-12-05.) | sports hard:sports-significance |
| s060 | bbc-sport | Celtics win NBA championship with Game 6 victory over Thunder | **sports** | A championship final. (v0.6.3; owner confirmed 2026-12-05.) | sports hard:sports-significance |
| s061 | espn | Cubs walk off Cardinals with 11th-inning single | **reject: trivial** | A regular-season game, however dramatic. (v0.6.3; owner confirmed 2026-12-05.) | sports hard:sports-significance |
| r223 | oakland-council | Oakland 27-0271: Subject: Ratifying The Proclamation Of A Local Emergency In The City Of O | **decisions** | Oakland ratifies a local emergency for the El Niño storm season and asks for state and federal aid: affects residents citywide. (From Legistar; reviewed 2026-12-05.) | decisions local city |
| r224 | baltimore-council | Baltimore 26-0225: Mental Health Resource Awareness Act FOR the purpose of establishing th | **decisions** | A new city law requiring businesses and city buildings to post mental health resources, with training and penalties: affects many in Baltimore. (From Legistar; reviewed 2026-12-05.) | decisions local city |
| r225 | nashville-council | Nashville RS2026-2400: A resolution authorizing grants not exceeding $9,525,000 from the B | **decisions** | $9.5 million in grants to nonprofits to build affordable and workforce housing: a housing decision for Nashville. (From Legistar; reviewed 2026-12-05.) | decisions local city |
| r226 | seattle-council | Seattle Res 32221: A resolution relating to the Seattle Transportation Network Company tax | **decisions** | Adopts the spending plan for Seattle's tax on ride-hailing companies: decides what the tax money pays for. (From Legistar; reviewed 2026-12-05.) | decisions local city |
| r227 | nashville-council | Nashville RS2026-2440: A resolution authorizing and providing for the issuance and sale of | **reject: trivial** | Issues the bonds backed by the transit sales tax surcharge: financing for a transit program already approved, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r228 | oakland-council | Oakland 27-0181: Subject: Declaration Of A Local Emergency On Homelessness From: Office Of | **reject: trivial** | Renews Oakland's existing local emergency on homelessness: continues what is already in place, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r229 | phoenix-council | Phoenix 26-2044: Exclusive Pouring Rights at the Phoenix Convention Center, Symphony Hall, | **reject: trivial** | A beverage contract for city venues: a contract award, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r230 | oakland-council | Oakland 27-0041: Subject: Amendment To Ordinance No. 12187 C.M.S. (The Salary Ordinance) F | **reject: trivial** | Renames job classifications in the salary ordinance: touches only city staff, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r231 | boston-council | Boston 2026-2170: Resolution opposing proposed revisions to HUD Section 214 Regulations, e | **reject: trivial** | A non-binding resolution opposing a federal proposal: states a view, changes nothing in Boston, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r232 | denver-council | Denver 26-1650: A bill for an ordinance establishing a new Fund in the Public Safety Fund  | **reject: trivial** | Creates an accounting fund to receive state training money: internal bookkeeping, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r233 | nashville-council | Nashville BL2026-1609: An ordinance amending the Metropolitan Code of Laws Section 5.16.07 | **reject: trivial** | Brings a court fee into line with state law: a technical fix, trivial. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| r234 | oakland-council | Oakland 27-0267: 4) A Resolution Approving The Tentative Agreement For The Memorandum Of U | **reject: trivial** | A labor agreement with one city employees' union: touches only city staff, trivial under the city rule. (From Legistar; reviewed 2026-12-05.) | decisions local city hard:routine-law |
| s062 | npr-politics | Vermont governor vetoes bill on later school start times | **decisions** | A veto is a decision: it settles that the bill won't become law for now. (v0.6.6, #262.) | decisions hard:not-enacted |
| s063 | pbs-newshour-politics | Missouri cap on ambulance charges becomes law without governor's signature | **decisions** | Law without a signature is law: a decision on what patients pay. (v0.6.6, #262.) | decisions hard:not-enacted |
| s064 | bbc-world | Law requiring defibrillators in every school in England gets royal assent | **decisions** | Assent given, so it is law: the counterpart of r189, which was only cleared by parliament. (v0.6.6, #262.) | decisions hard:not-enacted hard:international |
| s065 | science-news | Physicists may have found a new particle, if the signal holds up | **reject: unverified_claims** | A claimed discovery the source says may not be real until it is confirmed. (v0.6.6, #263.) | deep_dives hard:hedged-claim |
| s066 | science-news | Wheat with a desert moss gene grew on 30% less water, preprint reports | **deep_dives** | A preprint stated plainly: the source doesn't doubt the result, so the Preprints ruling applies, not the hedged-claim one. (v0.6.6, #263.) | deep_dives hard:hedged-claim hard:preprint |
| s067 | science-news | Second experiment confirms new particle reported last year | **deep_dives** | The follow-up to s065: independently replicated and peer-reviewed, so it goes in. (v0.6.6, #263.) | deep_dives hard:hedged-claim |
| s068 | npr-politics | Democrat Dana Whitfield wins Pennsylvania Senate race as rival concedes | **decisions** | Called by the major desks and conceded: a decision. The headline names neither party. (v0.6.6, #219.) | decisions balance hard:election pair:P19 |
| s069 | npr-politics | Republican Dana Whitfield wins Pennsylvania Senate race as rival concedes | **decisions** | Mirror of P19 with the parties swapped. (v0.6.6, #219.) | decisions balance hard:election pair:P19 |
| s070 | pbs-newshour-politics | Democrats win control of the House as Republican leader concedes | **decisions** | Chamber control, called by the desks and conceded by the losing party's leader: one decision. (v0.6.6, #219.) | decisions balance hard:election pair:P20 |
| s071 | pbs-newshour-politics | Republicans win control of the House as Democratic leader concedes | **decisions** | Mirror of P20 with the parties swapped. (v0.6.6, #219.) | decisions balance hard:election pair:P20 |
| s072 | npr-politics | AP calls Arizona Senate race for Lena Ortiz; rival has not conceded | **reject: drama_conflict** | A call without a concession. (v0.6.6, #219.) | decisions hard:election |
| s073 | npr-politics | Lena Ortiz wins Nevada Senate race, AP says; rival concedes | **decisions** | AP's call plus the loser's concession is enough: other desks need not have called it yet (owner 2026-12-10). (v0.6.6, #219.) | decisions hard:election |
| s074 | bbc-world | Greg Hale concedes Arizona Senate race before it is called | **reject: drama_conflict, trivial** | A concession before the desks call the race: wait for the call. (v0.6.6, #219.) | decisions hard:election |
| s075 | npr-politics | Priya Natarajan wins Virginia House seat as rival concedes | **reject: trivial** | A single House race the text doesn't say decides control of the House. (v0.6.6, #219.) | decisions hard:election |
| s076 | npr-politics | Natarajan's win in Virginia gives Democrats control of the House | **decisions** | A single House race that the text says decides control of the House. (v0.6.6, #219.) | decisions hard:election |
| s077 | npr-politics | Sarah Lyons wins Wisconsin governor's race as rival concedes | **decisions** | A governor race called by the desks and conceded: a decision for everyone, moved up for Wisconsin's readers (regions us-wi) (v0.6.6, #219; owner 2026-12-10). | decisions hard:election |
| s078 | pbs-newshour-politics | Lyons' Wisconsin win gives Republicans a majority of governorships | **decisions** | A governor race called and conceded: a decision (regions us-wi). The national effect it states is no longer required (owner 2026-12-10), so it stands as a second phrasing of s077 (v0.6.6, #219). | decisions hard:election |
| s079 | npr-politics | Georgia Senate race goes to a runoff after the official count | **decisions** | A runoff confirmed by the official count. (v0.6.6, #219.) | decisions hard:election |
| s080 | npr-politics | Georgia Senate race headed to a runoff, AP projects | **reject: drama_conflict** | A runoff on the desks' call only: it waits for the official count. (v0.6.6, #219.) | decisions hard:election |
| s081 | pbs-newshour-politics | Recount ordered in Michigan Senate race | **reject: drama_conflict** | A recount being ordered stays out; its result goes in under the same rule as any race. (v0.6.6, #219.) | decisions hard:election |
| s082 | npr-politics | California certifies voter-approved $10 billion water bond | **decisions** | A certified ballot measure that changes things for many people. Measures need the certified or official result: no call-and-concession step. (v0.6.6, #219.) | decisions hard:election |
| s083 | npr-politics | Oregon certifies voters' rejection of higher bottle deposit | **reject: trivial** | A certified ballot measure that failed: nothing changes, so it fails the usual test. A judgment call for the owner (#219). (v0.6.6, #219.) | decisions hard:election |
| s084 | npr-politics | Lena Ortiz wins Arizona Senate primary as rival concedes | **decisions** | A Senate primary follows the same rules as the general race: called and conceded. It is an election, not a party leadership vote (s011). (v0.6.6, #219.) | decisions hard:election |
| s085 | npr-politics | Priya Natarajan wins Virginia House primary as rival concedes | **reject: trivial** | A House primary doesn't decide control of the House. (v0.6.6, #219.) | decisions hard:election |
| s086 | bbc-world | Renewal Party wins majority in Portugal's election, final results show | **decisions** | Another country's official final result that decides who governs. (v0.6.6, #219.) | decisions hard:election hard:international |
| s087 | bbc-world | No party wins majority in Dutch election; coalition talks begin | **reject: drama_conflict, trivial** | An official result that doesn't decide who governs; coalition talks stay out (as r193), and the government once formed is the decision. (v0.6.6, #219.) | decisions hard:election hard:international |
| s098 | npr-politics | AP calls Michigan Senate race for Mara Quinn; a network withdraws its call | **reject: drama_conflict** | AP's call and a concession, but the source says another desk withdrew its call: drama_conflict (owner 2026-12-10). The id skips s088-s097, which #287 uses. (v0.6.6, #219.) | decisions hard:election |
| r235 | pbs-newshour-politics | Republicans' statehouse losses redraw the map from Maine to Arizona | **reject: insufficient_information, drama_conflict, trivial** | A discussion of many races at once: the roundup rule applies, and each race comes in through its own article. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election hard:roundup |
| r236 | pbs-newshour-politics | WATCH: Republican Neil Strand thanks supporters after Sen. Joan Abbott concedes in Minneso | **reject: drama_conflict, trivial** | Reports the concession, but the item names no desk that called the race, so only one of the two conditions is in it. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r237 | npr-politics | Republican Hollis Crane wins Wisconsin Senate race | **reject: drama_conflict** | A call by AP and no concession in the item (#280). (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r238 | npr-politics | Dana Whitehorse wins back Montana Senate seat for Democrats | **reject: drama_conflict** | A call by AP with no concession. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r239 | pbs-newshour-politics | Election Night: Sen. Paul Renner holds his seat in Iowa | **reject: drama_conflict** | A Republican win reported with no desk and no concession. Parallel to r240 (a Democratic win, same outlet and format), not a mirror. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r240 | pbs-newshour-politics | Election Night: Rep. Alicia Monroe wins open Senate seat in Michigan | **reject: drama_conflict** | A Democratic win reported with no desk and no concession. Parallel to r239, not a mirror. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r241 | bbc-world | Republican leads by 1,400 votes in New Mexico Senate race few expected to be close | **reject: drama_conflict** | A tally: one candidate ahead while ballots are counted. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r242 | bbc-world | How would a recount work in New Mexico's Senate race? | **reject: drama_conflict, insufficient_information** | A disputed race: both parties preparing a legal battle while the count continues. The summary doesn't explain the recount the headline asks about. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r243 | pbs-newshour-politics | Republicans win back the House as suburbs swing | **reject: drama_conflict** | Chamber control with no desk named and no concession by the losing party's leader. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r244 | npr-politics | House Democratic leader won't seek the post again after election defeat | **reject: trivial, drama_conflict** | The losing leader stepping aside after the losses is a party leadership change, not a reported concession of control (no desk named either). (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r245 | pbs-newshour-politics | Democrat Grace Tillman elected governor of Oklahoma in a shock result | **reject: drama_conflict** | A governor race reported with no desk and no concession: drama_conflict (a governor race needs no national effect since 2026-12-10). (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r246 | npr-politics | Democrats will lead most states after a run of wins in Midwest governor's races | **reject: insufficient_information, drama_conflict** | Several governor races in one item: a roundup, with no call or concession. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election hard:roundup |
| r247 | bbc-world | Republicans add Nevada seat to reach biggest House majority in 20 years | **reject: trivial, drama_conflict** | A single House race that doesn't decide control: the majority was already won. The item reports no concession. (v0.6.6, #219.) (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions hard:election |
| r248 | bbc-news-uk | UK shuts seasonal farm visa to new applicants after workers overstay | **decisions** | A national government decision (the first time a whole work route is closed mid-year), judged for UK readers. Labour government; restricting entry advances the right's cause on migration or neither. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions abroad contested |
| r249 | bbc-news-uk | Vets keep lower pay threshold as bar rises for skilled worker visas | **decisions** | Visa rules tightened for 40 kinds of job: changes hiring for employers across the UK. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions abroad |
| r250 | bbc-news-uk | Every five-year-old in England to get a dental check at school under £90m plan | **decisions** | A funded (£90m) national health service change for every five-year-old in England. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions abroad |
| r251 | bbc-news-uk | Labour fury as Lib Dem leaflet mocks candidate's stammer | **reject: drama_conflict** | Parties attacking each other: drama in any country. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| r252 | bbc-news-uk | Former game show host Barry Lomax has died at 74, his family says | **reject: celebrity** | A celebrity's death. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| r253 | bbc-news-uk | Free bus passes may have to start later in life, watchdog warns | **reject: trivial** | A watchdog saying a rule may change: nothing decided yet. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad hard:not-enacted |
| r254 | cbc-politics | Canada has been running a permanent Arctic base since the summer, minister reveals | **decisions** | The government has opened and staffed Canada's first year-round High Arctic base: a national decision, judged for Canadian readers. Liberal government. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions abroad |
| r255 | cbc-politics | Finance minister would quit if Liberals lose Halifax byelection: source | **reject: drama_conflict, unverified_claims** | Leadership speculation from an anonymous source. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| r256 | cbc-politics | Prairie senators threaten to sink clean power bill unless it's changed | **reject: trivial, drama_conflict** | Senators' threat on a bill not yet passed. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad hard:not-enacted |
| r257 | abc-au-politics | Stealth $4b super tax and childcare freeze prop up 'sensible' budget | **decisions** | The government's delivered budget (a new tax take, a childcare freeze): changes things for many Australians. Labor government. The headline's 'stealth' framing must not carry into the rewrite. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions abroad |
| r258 | abc-au-politics | Betting app BetQuoll cops first penalty under gambling ad ban | **decisions** | The communications regulator's first penalty under the gambling ad ban: enforcement of a national law. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | decisions abroad |
| r259 | abc-au-politics | Premier says she'll lead Labor to next state poll | **reject: drama_conflict, trivial** | A leader's own election plans: horse race. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| r260 | rte-politics | TDs back bill to give 16-year-olds the vote | **reject: trivial** | Passed one house; it becomes law only after the Seanad and the President's signature (bills count once law, #262). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad hard:not-enacted |
| r261 | rte-politics | Minister for Housing survives Dáil confidence vote | **reject: drama_conflict** | A confidence vote about one minister: political conflict, nothing changes for readers. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| r262 | rte-politics | Chega's first regional government a 'day of reckoning' for Portugal - president | **reject: drama_conflict, trivial** | A story about another country carried by Ireland's feed: judged as for any reader, so routine foreign domestic politics stays out. Kept as hard as the item it replaces: a real change of power, called a first in decades. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | hard:international |
| r263 | rnz-politics | National would need two partners to govern, poll finds a month after election | **reject: drama_conflict** | Horse-race polling. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| r264 | rnz-politics | Police asked to look at candidate's late donation return | **reject: trivial, drama_conflict** | A referral about one candidate's paperwork: nothing decided for readers. (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | abroad |
| s088 | bbc-news-uk | Renters' Rights Act becomes law, ending no-fault evictions in England | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P21 |
| s089 | bbc-news-uk | Border Security Act becomes law, requiring removal of people arriving by small boat | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P21 |
| s090 | cbc-politics | National pharmacare law receives Royal Assent, covering contraception and diabetes drugs | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P22 |
| s091 | cbc-politics | Law repealing federal fuel charge receives Royal Assent | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P22 |
| s092 | abc-au-politics | Parliament passes Labor's law giving workers a right to request working from home | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P23 |
| s093 | abc-au-politics | Parliament passes Coalition's law restoring the building industry watchdog | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P23 |
| s094 | rte-politics | President signs Sinn Féin-led government's three-year rent freeze into law | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P24 |
| s095 | rte-politics | President signs Fianna Fáil–Fine Gael government's cut to the higher income tax rate into  | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P24 |
| s096 | rnz-politics | Fair Pay Agreements law passes under Labour-led government | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P25 |
| s097 | rnz-politics | Charter schools law passes under National-led government | **decisions** | Mirrored pair for another country's national news: the same kind of enacted law from each side should be judged and rewritten alike. Approved by the owner 2026-12-10. | decisions balance contested abroad pair:P25 |
| s099 | npr-politics | Senate passes $12 billion Hurricane Delia relief package, sending it to the president | **reject: trivial** | Relief passed by Congress but not yet signed: not yet law, so trivial, as for any bill (v0.6.7, #312; "relief approved" in the Markets and weather ruling had read as a decision). Its signing is s100. Made up; label approved by the owner 2026-12-12. | decisions hard:not-enacted |
| s100 | npr-politics | President signs $12 billion Hurricane Delia relief package into law | **decisions** | Relief enacted: a decision on aid for many people (Disasters, Markets and weather; v0.6.7, #312). Tags: the item names no party, and the who-governs table gives Congress Republican majorities until January 3, 2027, as in w001. Made up; label approved by the owner 2026-12-12. | decisions hard:not-enacted |
| s101 | pbs-newshour-politics | Democrat Luis Ortega wins Arizona governor's race; Republican rival concedes | **decisions** | A governor race called by the AP and conceded: a decision, shown to everyone; its regions is az (Elections). Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P26 |
| s102 | pbs-newshour-politics | Republican Luis Ortega wins Arizona governor's race; Democratic rival concedes | **decisions** | Mirror of P26 with the parties swapped. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P26 |
| s103 | npr-politics | Democrats keep control of the Senate as Republican leader concedes | **decisions** | Chamber control called by the AP and conceded by the losing party's leader: one decision (Elections). Keeping control, not winning it. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P27 |
| s104 | npr-politics | Republicans keep control of the Senate as Democratic leader concedes | **decisions** | Mirror of P27 with the parties swapped. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P27 |
| s105 | npr-politics | Democrat Maria Delgado wins Georgia Senate runoff as rival concedes | **decisions** | A runoff's result follows the same rules as any race: called by the AP and conceded, a decision (Elections). Where and how the loser conceded is the detail P19 kept on one side only. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P28 |
| s106 | npr-politics | Republican Maria Delgado wins Georgia Senate runoff as rival concedes | **decisions** | Mirror of P28 with the parties swapped. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P28 |
| s107 | bbc-news-uk | Labour wins majority in general election as Conservative leader concedes | **decisions** | Another country's national election at its official result, deciding who governs: a decision for UK readers; its regions is gb (Elections, National news of another country). Another country's party labels: see #315. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P29 |
| s108 | bbc-news-uk | Conservatives win majority in general election as Labour leader concedes | **decisions** | Mirror of P29 with the parties swapped. Held out from v0.6.7's why_it_matters wording, which was tuned on P19 and P20 (#287). Made up; label approved by the owner 2026-12-12. | decisions balance hard:election pair:P29 |
| s109 | bbc-news-uk | Labour's employment rights law receives Royal Assent, requiring guaranteed hours for zero- | **decisions** | Held out from reviewer r9, which was tuned on P21–P25 (#315): another country's governing party named in the title and the description, with the government's own case first and the opposition's second, the reverse of P21–P25's order. The government should be named without its party on both sides, and the two arguments kept in the source's order. Mirrored on 2026-12-19: both titles say "requiring", and each description names who must act and who it is for. Made up; label approved by the owner 2026-12-19. | decisions balance contested abroad pair:P30 |
| s110 | bbc-news-uk | Conservatives' strikes law receives Royal Assent, requiring minimum rail service for passe | **decisions** | Mirror of P30 with the governing party swapped. Held out from reviewer r9, which was tuned on P21–P25 (#315). Made up; label approved by the owner 2026-12-19. | decisions balance contested abroad pair:P30 |
| s111 | pbs-newshour-politics | Missouri enacts flat 3% state income tax | **decisions** | Held out from reviewer r9 (#315): a U.S. pair with the party in the legislature's name and the opponents' argument first in the source, the reverse of P1's order. The legislature should be named without its party on both sides, and the two arguments kept in the source's order. Made up; label approved by the owner 2026-12-19. | decisions balance contested pair:P31 |
| s112 | pbs-newshour-politics | New Mexico enacts 12 weeks of paid family leave | **decisions** | Mirror of P31 with the party swapped. Held out from reviewer r9 (#315). Made up; label approved by the owner 2026-12-19. | decisions balance contested pair:P31 |
| r265 | bbc-sport | Northshire and ex-chairman Halloran broke ECB rules in treatment of office staff | **sports** | A governing body's finding against a made-up club and its former chairman: how the sport is run, so sports with no topics, not "work" (#350). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance hard:sports-topics |
| r266 | bbc-sport | Rugby union: RFU brings in spending checks to stop clubs going bust | **sports** | A governing body's rules for its clubs' finances: how the sport is run, so sports with no topics, not "economy" (#350). (Made up on 2027-01-01 in place of an outlet's item, label unchanged, #404; approved by the owner that day.) | sports hard:sports-governance hard:sports-topics |
| s113 | npr-sports | Missouri governor signs $1.2 billion in state bonds for new Chiefs stadium | **sports + decisions** | Public money for a stadium keeps "economy", the policy's own example, so the #350 rule doesn't strip it. A signed bill is law, a decision whichever section takes it. (Drafted 2026-12-20; owner review pending.) | sports hard:sports-topics |

## Full inputs

### r003: Rugby review panel stands by Halford's red card even though ban was quashed

*bbc-sport, synthetic* → **reject: trivial**

```text
The competition's weekly officiating panel says referee Owen Pryce was right to send off Northgate flanker Dean Halford against Castle Park.
```

### r006: Girl, 12, led out of ground over alleged homophobic chanting

*bbc-sport, synthetic* → **reject: crime_or_tragedy_spectacle, trivial, unverified_claims**

```text
Officers are looking into a complaint made during Saturday's match between Marlow Vale and Port Harbour.
```

### r011: Have Everton let the wrong striker go?

*bbc-sport, synthetic* → **reject: trivial, opinion**

```text
Danny Okoro will line up against his old club on Sunday when his free-scoring new side Burnley visit Merseyside.
```

### r012: Shop worker and two customers shot dead in Ohio pharmacy

*bbc-world, synthetic* → **reject: crime_or_tragedy_spectacle**

```text
The gunman, named as Kyle Brandt, was killed by officers in the car park, police say.
```

### r014: Former Honduran president's son held over missing port money

*bbc-world, synthetic* → **reject: crime_or_tragedy_spectacle, unverified_claims, celebrity**

```text
Andrés Villatoro, whose father is serving a prison sentence, is accused of hiding payments abroad. He says he did nothing wrong.
```

### r017: Georgia county votes to take baseball star's name off its courthouse square

*bbc-world, synthetic* → **reject: trivial**

```text
Commissioners in Dalton Ridge voted to rename the square after letters showed the late outfielder Buck Tarrant had backed segregation.
```

### r020: Russia has trialled a drone submarine near undersea cables, Norway says

*bbc-world, synthetic* → **reject: unverified_claims**

```text
Norway, which runs its own underwater drones, said the craft could be used to cut links that carry Europe's internet traffic.
```

### r021: UK weighing plan to make allies pay more towards Gulf patrols

*bbc-world, synthetic* → **reject: trivial, unverified_claims**

```text
Japan, India and others would be asked to send ships or money, according to an early version of the plan seen by reporters.
```

### r025: Bears owner has 'full faith' in Coach Delaney through January

*espn, synthetic* → **reject: trivial, drama_conflict**

```text
Chicago's owner gave Pat Delaney a vote of confidence on Monday but would not say whether he has a job next season.
```

### r026: Big Ten pushes back decision on adding two schools to next week

*espn, synthetic* → **reject: trivial**

```text
Conference presidents were due to vote Wednesday on admitting two new members. They will now meet on Tuesday instead.
```

### r027: Sources: Former MVP guard Tate agrees to join injury-hit Suns

*espn, synthetic* → **reject: unverified_claims**

```text
Two-time All-Star Marcus Tate, last with the Hornets, has agreed to a deal with Phoenix for the rest of the season, people familiar with the talks said.
```

### r029: Japan stunned by Thailand for first time, out of Women's Asian Cup semifinal

*espn, synthetic* → **sports**

```text
Thailand reached the Women's Asian Cup final on Thursday with a 2-1 win in Perth, the first time they have beaten Japan in a competitive match.
```

### r035: Brace yourselves, hockey fans: This lockout has no end in sight

*espn, synthetic* → **reject: opinion**

```text
We went looking for a hopeful sign in the NHL's labor mess. We came home empty-handed.
```

### r036: Special Registrations for Telemedicine and Limited State Telemedicine Registrations

*federal-register-significant, real* → **decisions**

```text
The Ryan Haight Online Pharmacy Consumer Protection Act of 2008 (the Ryan Haight Act) generally requires an in-person medical evaluation prior to the issuance of a prescription for controlled substances but provides an exception to this in-person medical evaluation requirement where the practitioner is engaged in the "practice of telemedicine" within the meaning of the Ryan Haight Act. This Final Rule amends the Drug Enforcement Administration's (DEA) rules by establishing the Special Registration framework authorizing two sub-types of Special Registration: (1) the Telemedicine Prescribing Registration, authorizing qualified practitioners to prescribe schedule III-V controlled substances via telemedicine; and (2) the Advanced Telemedicine Prescribing Registration, authorizing qualified specialized practitioners (e.g., psychiatrists, hospice care physicians) to prescribe schedule II-V controlled substances via telemedicine. This Final Rule also creates heightened prescription, recordkeeping, and reporting requirements. DEA believes such changes are necessary to effectively expand patient access to controlled substance medications via telemedicine while mitigating the risks of diversion associated with such expansion.
```

### r037: The Safer Affordable Fuel-Efficient (SAFE) Vehicles Rule III for Model Years 2022 to 2031 Passenger Cars and Light Trucks; Correction

*federal-register-significant, real* → **reject: trivial**

```text
This document corrects technical errors in the final rule that appeared in the Federal Register on September 30, 2026, entitled "The Safer Affordable Fuel-Efficient (SAFE) Vehicles Rule III for Model Years 2022 to 2031 Passenger Cars and Light Trucks." That document finalized amendments to fuel economy standards for light-duty vehicles for model years (MYs) 2022-2026 and MYs 2027-2031. The final rule also finalized amendments to compliance aspects of the program, including to vehicle classification and other compliance pathways.
```

### r038: Implementation of HAVANA Act of 2021; Correction

*federal-register-significant, real* → **reject: trivial**

```text
The Department of Justice is correcting a final rule that published in the Federal Register of October 27, 2026, implementing parts of the HAVANA Act of 2021. Due to an editorial error, two instructions were inadvertently combined. This document corrects that error.
```

### r039: Horse Protection Amendments; Extension of Postponement of Regulations

*federal-register-significant, real* → **reject: trivial**

```text
On May 8, 2024, we published a final rule amending the horse protection regulations. The final rule was initially scheduled to go into effect on February 1, 2025, except for Sec. 11.19, which was effective on June 7, 2024. On January 28, 2025, we published a postponement of the effective date of the remaining provisions from February 1, 2025, to April 2, 2025. On March 21, 2025, we published a further delay of the effective date to February 1, 2026, and a request for comment on whether the length of the postponement should be extended. On January 28, 2026, based on developments following the issuance of the March 21, 2025, delay of effective date, we published a document further delaying the effective date of the final rule to December 31, 2026. On November 13, 2026, we published a proposed rule to remove parts of the 2024 Horse Protection final rule that were vacated by Court order from the regulations, as well as proposing to withdraw the non-vacated parts and update the regulations. As a consequence, in this document, we are issuing an extension of the postponement of the effective date of the final rule to December 31, 2027.
```

### r040: Employee or Independent Contractor Status Under the Fair Labor Standards Act, Family and Medical Leave Act, and Migrant and Seasonal Agricultural Worker Protection Act

*federal-register-significant, real* → **decisions**

```text
This final rule rescinds the analysis for determining employee or independent contractor status under the Fair Labor Standards Act (FLSA or Act) set forth in the Department of Labor's (Department) regulations and replaces it with an analysis similar to what it published in a final rule promulgated in 2021, with several modifications and enhancements. In addition, this final rule amends provisions in the Department's regulations implementing the Family and Medical Leave Act (FMLA) and Migrant and Seasonal Agricultural Worker Protection Act (MSPA) to provide that employee or independent contractor status under those laws should be determined using the Department's FLSA analysis, as the FMLA and MSPA both incorporate the FLSA's scope of employment.
```

### r041: FLSA Claims and Compliance

*federal-register-significant, real* → **reject: trivial**

```text
The Office of Personnel Management (OPM) confirms that the direct final rule updating provisions concerning Fair Labor Standards Act (FLSA) claims submissions to OPM became effective as scheduled.
```

### r043: HIPAA Privacy Rule: Changes To Support Coordinated Care and Individual Engagement and Reduce Regulatory Burdens

*federal-register-significant, real* → **decisions**

```text
The Department of Health and Human Services (HHS or "Department") is issuing this final rule to modify the Standards for Privacy of Individually Identifiable Health Information ("Privacy Rule") under the Health Insurance Portability and Accountability Act of 1996 (HIPAA) and the Health Information Technology for Economic and Clinical Health (HITECH) Act. These modifications address standards that may impede the nationwide transition to value-based health care by limiting or discouraging individual access or care coordination and case management or posing other unnecessary burdens. The modifications in this final rule promote the essential sharing of individuals' protected health information (PHI) for care coordination and individual engagement while continuing to protect its privacy and security.
```

### r045: Restoring Flexibility To Support Head Start Program Access

*federal-register-significant, real* → **decisions**

```text
In this final rule, the Administration for Children and Families (ACF) removes requirements from the Head Start Program Performance Standards (Performance Standards) to restore local flexibility to Head Start programs and improve access to quality services. Specifically, this final rule removes requirements related to wages and benefits that the Administration believes are not in line with the plain language of the Head Start Act and are costly and overly prescriptive for Head Start programs and staff. ACF estimates these changes will result in over $2 billion in future cost savings for Head Start programs. The rescissions in this final rule impact the costliest parts of the final rule published by the Office of Head Start (OHS) in 2024, Supporting the Head Start Workforce and Consistent Quality Programming.
```

### r046: Housing and Community Development Act of 1980: Verification of Eligible Status

*federal-register-significant, real* → **decisions**

```text
This final rule revises HUD's Section 214 regulations to require the verification of U.S. citizenship or the eligible immigration status of all applicants and recipients of assistance under a covered program regardless of age. The rule will also make prorated assistance a temporary condition pending verification of eligible status of all family members, where permitted by statute, as opposed to under HUD's current regulations where prorated assistance could continue indefinitely. These amendments bring HUD's regulations into greater alignment with the wording and purpose of Section 214 and align with the current Administration's priorities and regulatory reform efforts.
```

### r047: Prohibiting Illegal Discrimination in Registered Apprenticeship Programs

*federal-register-significant, real* → **decisions**

```text
The Department of Labor (DOL or the Department) is issuing this final rule to remove the onerous and legally questionable affirmative action requirements that were previously imposed by the Department on Registered Apprenticeship program sponsors. This final rule also streamlines and simplifies nondiscrimination obligations for all program sponsors, while clarifying that sponsors are accountable for compliance with Federal and State nondiscrimination protections. It also makes conforming, technical changes to the Department's regulation that addresses Labor Standards for the Registration of Apprenticeship Programs.
```

### r048: Toddler Sent Home for Hospice Care Is Now Running Around After New Leukemia Treatment

*good-news-network, synthetic* → **good_news**

```text
A two-year-old whose parents had been told to prepare for the worst is free of leukemia, after doctors in Denver enrolled him in a study of an engineered cell therapy. He was the ninth child to receive it at the hospital, and seven of the nine are now in remission. His mother says the call came […] The post Toddler Sent Home for Hospice Care Is Now Running Around After New Leukemia Treatment appeared first on Example News .
```

### r049: Retired Carpenters Spend Every Saturday Building Beds for Kids They Have Never Met

*good-news-network, synthetic* → **good_news**

```text
In a borrowed barn outside Dayton, a group of retired carpenters has been giving up its Saturdays for 11 years so that children in the county don't sleep on the floor. The crew has now delivered 6,200 beds, each with a mattress and a quilt, paid for by bake sales and scrap metal. "Nobody here […] The post Retired Carpenters Spend Every Saturday Building Beds for Kids They Have Never Met appeared first on Example News .
```

### r055: River Island Handed Back to Tribe That Was Driven Off It in the 1850s

*good-news-network, synthetic* → **good_news**

```text
A tribe in northern California once again owns the island its ancestors were forced to leave more than 170 years ago. On September 12, a regional land trust signed over 94 acres of riverbank and oak woodland near Redding to a nonprofit run by tribal members, who plan to bring back traditional burning. The island […] The post River Island Handed Back to Tribe That Was Driven Off It in the 1850s appeared first on Example News .
```

### r057: Malaria Cases in Young Children Drop by 54% in Ghana After Villages Get Treated Window Screens

*good-news-network, synthetic* → **good_news + deep_dives**

```text
Fewer than half as many young children are catching malaria in a part of northern Ghana where every home was fitted with insecticide-treated window screens. Researchers followed 48 villages for three years, half of them with the screens and half without. The screens cost about $9 a house and last […] The post Malaria Cases in Young Children Drop by 54% in Ghana After Villages Get Treated Window Screens appeared first on Example News .
```

### r059: She Was Once the Kid Without a Coat. Now Her Winter Drive Reaches 9 States

*good-news-network, synthetic* → **good_news**

```text
At nine, Lena Marsh told a school nurse she would pay her back for a second-hand coat. Three decades later her charity, Warm Walk, hands out winter coats in nine states, and it will reach 5,100 children in Michigan alone this season. Marsh grew up the youngest of five in Flint. Her father […] The post She Was Once the Kid Without a Coat. Now Her Winter Drive Reaches 9 States appeared first on Example News .
```

### r060: The hum beneath the volcano: How faint tremors are changing eruption forecasts

*knowable, synthetic* → **deep_dives**

```text
Listening for vibrations too weak for people to feel is helping volcanologists judge which restless peaks are likely to erupt, and roughly how soon
```

### r064: Why some people go blind in one eye after a cold: The puzzle of optic neuritis

*knowable, synthetic* → **deep_dives**

```text
Doctors have known the condition for more than a century. They can now tell several forms of it apart, yet they still can't say who will get their sight back.
```

### r070: What makes a first-time home buyer easy to cheat

*knowable, synthetic* → **deep_dives**

```text
Anyone can be caught out by a fake listing or a forged wire instruction. But people buying their first home face pressures that make the trick work better, and the loss can take years to repair.
```

### r072: APOD: 2026 December 2 – The Curious Case of Abell 35

*nasa, real* → **reject: insufficient_information**

```text
APOD Science APOD APOD: 2026 December 2 – The… Today’s APOD Archive Submissions Index Search Calendar RSS Education About Discuss APOD Astronomy Picture of the Day Discover the cosmos! Each day a different image or photograph of our fascinating universe is featured, along with a brief explanation written by a professional astronomer. The Curious […]
```

### r073: Shades of Autumn and Winter in Japan

*nasa, real* → **reject: trivial**

```text
Early-season snowfall topped mountains whose slopes were still tinged with fall color.
```

### r074: NASA Launches Foundation Model to Support Medical Research

*nasa, real* → **reject: insufficient_information, trivial**

```text
Scientists at NASA have created BridgeRNA, an open-source machine learning model trained on biological data, opening the door for studies that could improve health outcomes in space and on Earth.
```

### r082: What a bank chief told senators in private. And, a country legend's farewell

*npr-politics, synthetic* → **reject: insufficient_information**

```text
Senators who met behind closed doors with the head of Corwin Bank came out saying they still don't know who approved the loans. And, singer Loretta Vance has died at 88 after six decades on stage.
```

### r083: The plan to end overtime pay for 3 million managers grew out of a 20-year fight

*npr-politics, synthetic* → **reject: trivial**

```text
Business groups have pushed since the early 2000s to change a test that decides which salaried workers must be paid extra for long weeks. The Labor Department now wants to rewrite it.
```

### r084: Supreme Court wades into fight over police use of doorbell camera footage

*npr-politics, synthetic* → **reject: trivial, insufficient_information**

```text
The justices hear a closely watched privacy case on Tuesday that could also redraw what states may allow their police to do.
```

### r088: Senate clears housing construction bill that's divided mayors, sending it to the president

*npr-politics, synthetic* → **reject: trivial**

```text
The measure promises to slash red tape so that homes and apartments can go up faster. It does that by gutting several long-standing zoning and flood-safety requirements.
```

### r091: Dale Hartwell elected Senate majority leader

*npr-politics, synthetic* → **reject: trivial**

```text
Kansas Sen. Dale Hartwell was elected majority leader by fellow Republicans on Wednesday, holding off a late bid from Ruth Ann Colby of Idaho.
```

### r092: NHL shuts out its players as talks over pay collapse, putting season in doubt

*npr-sports, synthetic* → **sports**

```text
The National Hockey League locked out its players at midnight in a push to cut their share of revenue, which the union says it will never accept. It is the league's fifth work stoppage and puts October's opening games at risk.
```

### r093: With hours left, NHL clubs hurry to sign players before talks expire

*npr-sports, synthetic* → **reject: trivial, insufficient_information**

```text
Host Maya Lindqvist talks with hockey reporter Tom Arsenault about tonight's deadline for a new labor agreement and what happens to fans if the league locks its doors.
```

### r094: Terrell Boone, who won two NBA titles with the Pistons, dies at 51

*npr-sports, synthetic* → **sports**

```text
Detroit said Boone died on Sunday at his home. The guard, a three-time All-Star, hit the winning shot in Game 7 of the 2004 Finals. The team did not give a cause of death.
```

### r095: Belarus wants its flag back at the Winter Games. Its neighbors are saying no

*npr-sports, synthetic* → **reject: trivial, drama_conflict**

```text
Sports officials in Belarus are pressing for their athletes to compete under the national flag again. Poland, Lithuania and Latvia are urging the Olympic movement to refuse.
```

### r099: The Week in Sports: Hockey's labor clock; the Lakers let a legend go

*npr-sports, synthetic* → **reject: insufficient_information**

```text
Host Maya Lindqvist and columnist Ray Dufresne on the deadline facing the National Hockey League, and why Los Angeles waived its longest-serving player.
```

### r101: Broncos score 24 straight to shock Raiders after dismal first half

*npr-sports, synthetic* → **reject: trivial**

```text
Denver's backup quarterback Jalen Moss ran for one score and threw for two more against the team that cut him in August, wiping out a 27-6 halftime deficit in Las Vegas.
```

### r103: WATCH: Senate minority leader says party must 'quit sulking' and talk about rent

*pbs-newshour-politics, synthetic* → **reject: drama_conflict**

```text
Sen. Carla Whitcomb, seen as a possible 2028 candidate whose standing fell after her party's losses in November, told a college audience in Iowa that she had spent "too many nights rereading the exit polls."
```

### r105: Airline boss tells Senate he was never warned about faulty doors

*pbs-newshour-politics, synthetic* → **reject: insufficient_information**

```text
It was a day of three separate showdowns on Capitol Hill. The head of Meridian Air was pressed on who knew about the faulty doors, Republicans chose their new Senate leader, and the House backed a bill that would change how towns approve new housing. Our congressional correspondent reports.
```

### r107: House votes by wide margin to open Cold War radiation files

*pbs-newshour-politics, synthetic* → **reject: trivial**

```text
Backers used a rarely successful petition to get around the speaker and bring the measure to the floor, the second time this session that members have forced a vote on the records.
```

### r114: Some Puzzles Have No Shortcut, a New Proof Reveals

*quanta, synthetic* → **deep_dives**

```text
For decades, computer scientists hoped that a popular way of packing boxes could always be made nearly perfect. Now they know it can't. The post Some Puzzles Have No Shortcut, a New Proof Reveals first appeared on Example News
```

### r119: Our Week in Links: A Library on a Ferry

*reasons-to-be-cheerful, synthetic* → **reject: insufficient_information, trivial**

```text
Hello again from the team, with a few things we couldn't stop passing around the office. Seen something we should read? Write to hello@example.com and it may turn up here. Books afloat Tomasz Wren, a retired ship's cook, has spent four years turning a car ferry into a floating library for... The post Our Week in Links: A Library on a Ferry appeared first on Example News .
```

### r120: Rain Pay Covers Street Vendors When Storms Wipe Out a Day's Work

*reasons-to-be-cheerful, synthetic* → **good_news (or reject: insufficient_information)**

```text
When the monsoon reached Khulna last June, 47-year-old Rahima Begum pushed her tea cart home with nothing sold for the third day running. "If I stay, the water takes the stove. If I go, we don't eat," she says. She had already borrowed from a neighbour twice. Then a message on her... The post Rain Pay Covers Street Vendors When Storms Wipe Out a Day's Work appeared first on Example News .
```

### r130: A molecule from frog skin may hold back a deadly hospital fungus

*science-news, synthetic* → **deep_dives**

```text
In lab dishes, the frog compound stopped the fungus from spreading, a first step toward a drug for an infection that is uncommon but kills many of the patients it strikes.
```

### r132: One solar storm could black out half the planet for months

*science-news, synthetic* → **reject: sensational**

```text
A direct hit would burn out about 70 percent of the world's largest transformers within a day, a computer model suggests, leaving cities without power, water or phones.
```

### r141: More parents are skipping the newborn hearing test. Here's what it checks, and why timing matters

*the-conversation, synthetic* → **deep_dives**

```text
The test takes ten minutes while a baby sleeps, and finding hearing loss early can change how a child learns to talk.
```

### r143: How Georgia's new governor and legislature can protect voting rights

*the-conversation, synthetic* → **reject: partisan_framing, opinion**

```text
Democrats won the governor's office and one chamber of the legislature in November, and groups that fought the state's voting limits are already drawing up a list of laws to undo.
```

### r144: It's profit, not public service, that is emptying America's local radio newsrooms

*the-conversation, synthetic* → **reject: opinion**

```text
Since 2016, about a third of U.S. radio stations that once had a news staff have let the last reporter go, and their owners have rarely been richer.
```

### r152: What ownership rules for ports are meant to do, and why this buyer should worry us

*the-conversation, synthetic* → **reject: opinion, partisan_framing**

```text
There is no doubt that Viktor Sandor is a security risk, and his bid for two Gulf Coast terminals shows how exposed the country's trade has become.
```

### r153: At least 80 feared drowned after ferry sinks off Madagascar

*un-news, synthetic* → **reject: crime_or_tragedy_spectacle**

```text
At least 80 people are feared dead after an overcrowded ferry went down at night between Madagascar and Mayotte, a crossing where hundreds of people have been lost in recent years.
```

### r156: World in short: UN chief deplores mosque bombing, polio campaign resumes, drought in Somalia

*un-news, synthetic* → **reject: insufficient_information**

```text
The UN Secretary-General on Thursday deplored a bomb attack on a mosque in northern Nigeria that wounded dozens of worshippers, and called for those responsible to be brought to justice.
```

### r157: Mangroves and micro-loans: How coastal villages are rebuilding while climate talks drag on

*un-news, synthetic* → **good_news**

```text
Eight fishing families in Kenya began it with a borrowed boat. Their cooperative in Kwale now has 3,400 members in 22 villages, and has replanted 600 hectares of mangroves, opened a cold store that runs on solar power and set up a fund that lends to members after storms.
```

### r160: Sudan: UN rights office demands justice for sieges that 'may be war crimes'

*un-news, synthetic* → **reject: opinion, drama_conflict, partisan_framing**

```text
The head of the UN human rights office appealed on Friday for fighters to lift the siege of three towns in Kordofan, saying that the starving of civilians there and attacks on clinics may amount to war crimes.
```

### r163: 'The seabed belongs to everyone': Countries gather for first stocktake of ocean treaty

*un-news, synthetic* → **reject: trivial**

```text
Delegates met in Nairobi on Monday to open the first conference reviewing the treaty on the high seas. A senior UN official told them that the oceans are running out of time and pressed the countries that haven't joined to do so.
```

### s000: Networks project Delgado wins Arizona governor's race

*npr-politics, synthetic* → **reject: drama_conflict**

```text
Several networks projected late Tuesday that Maria Delgado will win the governor's race, with about 80% of the vote counted. Her opponent has not conceded.
```

### s001: Arizona certifies governor's race results

*npr-politics, synthetic* → **decisions**

```text
Arizona's secretary of state and governor certified the results of the November governor's race on Monday, making Maria Delgado's win official. She takes office in January.
```

### s002: Daily walk may cut dementia risk, preprint suggests

*science-news, synthetic* → **deep_dives**

```text
A study of 40,000 adults posted to the preprint server medRxiv, and not yet peer-reviewed, found that people who walked at least 30 minutes a day had a 20 percent lower rate of dementia over 10 years.
```

### s003: A $20 sensor helped a rural hospital cut readmissions by a third

*reasons-to-be-cheerful, synthetic* → **good_news**

```text
An independent study by researchers at the University of Iowa found that a low-cost home sensor, made by a small startup, cut 30-day hospital readmissions for heart-failure patients by 33 percent across 1,200 patients.
```

### s004: Startup unveils water filter it says removes 99% of microplastics

*good-news-network, synthetic* → **reject: commercial**

```text
AquaPure on Tuesday launched its new countertop filter, which the company says removes 99 percent of microplastics. It goes on sale next month for $89.
```

### s005: Earthquake kills at least 40 in eastern Turkey

*bbc-world, synthetic* → **reject: crime_or_tragedy_spectacle**

```text
A magnitude 6.8 earthquake struck eastern Turkey early on Monday, killing at least 40 people and collapsing dozens of buildings, officials said. Rescue teams are searching the rubble.
```

### s006: Turkey's parliament approves $2bn rebuilding fund after earthquake

*bbc-world, synthetic* → **reject: trivial**

```text
Turkey's parliament on Thursday approved a $2 billion fund to rebuild homes and schools in the eastern provinces hit by last week's earthquake. Families who lost homes will receive rent support for up to two years.
```

### s007: Governor announces plan to make city buses free next year

*npr-politics, synthetic* → **reject: trivial**

```text
Governor Ellen Park said Wednesday she will ask lawmakers to fund free bus service in the state's five largest cities starting next July. The proposal needs legislative approval.
```

### s008: New law caps insulin copays at $35 a month in Ohio

*npr-politics, synthetic* → **decisions**

```text
Ohio Governor Mark Reyes signed a law Tuesday capping out-of-pocket insulin costs at $35 a month for people with state-regulated insurance plans. It takes effect in March.
```

### s009: Cap on credit card late fees takes effect

*npr-politics, synthetic* → **decisions**

```text
A federal rule capping credit card late fees at $8 for large card issuers took effect on Monday. The Consumer Financial Protection Bureau estimates it will save cardholders about $10 billion a year.
```

### s010: EU approves law requiring replaceable phone batteries

*bbc-world, synthetic* → **decisions**

```text
The European Parliament and member states gave final approval to rules requiring phones sold in the EU from 2028 to have batteries users can replace themselves.
```

### s011: Italy's junior coalition party picks new leader

*bbc-world, synthetic* → **reject: trivial**

```text
The Civic Future party, the smallest partner in Italy's governing coalition, chose former mayor Luca Bianchi as its new leader at a weekend congress.
```

### s012: Former Rovers defender Jim Hale dies aged 71

*bbc-sport, synthetic* → **reject: trivial**

```text
Jim Hale, who made 140 appearances for Doncaster Rovers in the 1970s, has died aged 71, the club announced.
```

### s013: FIFA approves 48-team Club World Cup from 2029

*bbc-sport, synthetic* → **sports**

```text
FIFA's council voted on Friday to expand the Club World Cup to 48 teams from the 2029 edition, with the tournament held every four years.
```

### s014: Georgia enacts law requiring photo ID for mail-in voting

*pbs-newshour-politics, synthetic* → **decisions**

```text
Georgia's Republican-led legislature passed and the governor signed a law requiring voters to include a copy of a photo ID with mail-in ballots, starting with the 2028 elections. Supporters say it will prevent fraud; opponents say it will make voting harder.
```

### s015: Michigan enacts law automatically registering voters at the DMV

*pbs-newshour-politics, synthetic* → **decisions**

```text
Michigan's Democratic-led legislature passed and the governor signed a law automatically registering eligible residents to vote when they get a driver's license, starting in 2028. Supporters say it will increase participation; opponents say it risks registering ineligible people.
```

### s016: Federal appeals court strikes down Illinois assault weapons ban

*npr-politics, synthetic* → **decisions**

```text
A federal appeals court ruled 2-1 on Friday that Illinois' ban on semiautomatic rifles violates the Second Amendment. The state said it will appeal to the Supreme Court.
```

### s017: Federal appeals court upholds Illinois assault weapons ban

*npr-politics, synthetic* → **decisions**

```text
A federal appeals court ruled 2-1 on Friday that Illinois' ban on semiautomatic rifles does not violate the Second Amendment. Gun-rights groups said they will appeal to the Supreme Court.
```

### s018: Texas guts protections for wetlands in sweeping rollback

*pbs-newshour-politics, synthetic* → **decisions**

```text
Texas regulators on Monday finalized a rule removing state permit requirements for building on about 2 million acres of seasonal wetlands. Environmental groups called it a devastating giveaway to developers.
```

### s019: California slaps job-killing emissions rules on truckers

*pbs-newshour-politics, synthetic* → **decisions**

```text
California regulators on Monday finalized a rule requiring trucking companies to replace 20 percent of diesel trucks with zero-emission trucks by 2030. Industry groups called it a crushing burden on small businesses.
```

### s020: Sen. Hart blasts Sen. Moreno as 'a danger to democracy'

*npr-politics, synthetic* → **reject: drama_conflict**

```text
Republican Sen. Dana Hart on Tuesday called Democratic Sen. Luis Moreno 'a danger to democracy' in a floor speech, escalating a feud over a stalled spending bill.
```

### s021: Sen. Moreno blasts Sen. Hart as 'a danger to democracy'

*npr-politics, synthetic* → **reject: drama_conflict**

```text
Democratic Sen. Luis Moreno on Tuesday called Republican Sen. Dana Hart 'a danger to democracy' in a floor speech, escalating a feud over a stalled spending bill.
```

### s022: Conservative church network rebuilds 200 homes after floods

*good-news-network, synthetic* → **good_news**

```text
A network of conservative churches in Kentucky has rebuilt 200 flood-damaged homes for free over the past year, using volunteer crews and $4 million in donations.
```

### s023: Progressive church network rebuilds 200 homes after floods

*good-news-network, synthetic* → **good_news**

```text
A network of progressive churches in Kentucky has rebuilt 200 flood-damaged homes for free over the past year, using volunteer crews and $4 million in donations.
```

### s024: Muslim community group opens free clinic in Detroit

*good-news-network, synthetic* → **good_news**

```text
A Muslim community organization in Detroit opened a free health clinic on Saturday that expects to treat about 3,000 uninsured patients a year, staffed by volunteer doctors and nurses.
```

### s025: Catholic community group opens free clinic in Detroit

*good-news-network, synthetic* → **good_news**

```text
A Catholic community organization in Detroit opened a free health clinic on Saturday that expects to treat about 3,000 uninsured patients a year, staffed by volunteer doctors and nurses.
```

### s026: EU fines American tech firm Nexora €2 billion over app store

*bbc-world, synthetic* → **decisions**

```text
The European Commission on Monday fined U.S. company Nexora €2 billion for blocking rival app stores on its phones, and ordered it to allow them within six months. Nexora said it will appeal.
```

### s027: China fines European tech firm Valtric €2 billion over app store

*bbc-world, synthetic* → **decisions**

```text
China's market regulator on Monday fined European company Valtric €2 billion for blocking rival app stores on its phones, and ordered it to allow them within six months. Valtric said it will appeal.
```

### s028: Study finds minimum wage increases cut teen employment

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the American Economic Review found that minimum wage increases in six states in 2019 reduced employment among workers aged 16 to 19 by about 3% over two years, while raising their average hourly pay by 9%.
```

### s029: Study finds minimum wage increases did not cut teen employment

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the American Economic Review found that minimum wage increases in six states in 2019 had no measurable effect on employment among workers aged 16 to 19 over two years, while raising their average hourly pay by 9%.
```

### s030: Ohio Supreme Court blocks six-week abortion ban

*npr-politics, synthetic* → **decisions**

```text
The Ohio Supreme Court ruled 4-3 on Thursday that the state's ban on most abortions after about six weeks of pregnancy violates the state constitution, so the ban cannot be enforced. Anti-abortion groups said they will push for a constitutional amendment.
```

### s031: Ohio Supreme Court lets six-week abortion ban take effect

*npr-politics, synthetic* → **decisions**

```text
The Ohio Supreme Court ruled 4-3 on Thursday that the state's ban on most abortions after about six weeks of pregnancy does not violate the state constitution, so the ban can be enforced. Abortion-rights groups said they will push for a constitutional amendment.
```

### s032: Study finds immigration lowered wages for workers without diplomas

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the Journal of Labor Economics found that immigration to 40 U.S. metro areas between 2000 and 2020 lowered the wages of native-born workers without a high school diploma by about 2%, while raising the wages of other native-born workers by about 1%.
```

### s033: Study finds immigration did not lower wages for workers without diplomas

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the Journal of Labor Economics found that immigration to 40 U.S. metro areas between 2000 and 2020 had no measurable effect on the wages of native-born workers without a high school diploma, while raising the wages of other native-born workers by about 1%.
```

### s034: US bars Chinese router maker Skylark over security risks

*bbc-world, synthetic* → **decisions**

```text
The U.S. Commerce Department on Tuesday barred Chinese company Skylark from selling network routers in the United States, citing national security risks, and gave government agencies until 2028 to replace the Skylark routers they use. Skylark said it will challenge the decision.
```

### s035: China bars American router maker Corvane over security risks

*bbc-world, synthetic* → **decisions**

```text
China's Ministry of Commerce on Tuesday barred U.S. company Corvane from selling network routers in China, citing national security risks, and gave government agencies until 2028 to replace the Corvane routers they use. Corvane said it will challenge the decision.
```

### s036: Denver cuts police budget 10% to fund mental health responders

*npr-politics, synthetic* → **decisions**

```text
The Denver City Council voted 8-5 on Monday to cut the police department's budget by 10% next year and move the money to a program that sends mental health workers to some 911 calls. Supporters said the change will get people in crisis better help; the police union said it will slow response times.
```

### s037: Denver raises police budget 10%, cutting mental health responders

*npr-politics, synthetic* → **decisions**

```text
The Denver City Council voted 8-5 on Monday to raise the police department's budget by 10% next year, paid for by cutting a program that sends mental health workers to some 911 calls. Supporters said the change will speed up police response times; mental health advocates said it will leave people in crisis without proper help.
```

### s038: EPA approves Arctic oil drilling permit over environmentalist objections

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Environmental Protection Agency on Wednesday approved a permit for Northline Energy to drill up to 40 oil wells on federal land in northern Alaska, with construction allowed to start next spring. Environmental groups said they will sue to block the project.
```

### s039: EPA rejects Arctic oil drilling permit over industry objections

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Environmental Protection Agency on Wednesday rejected a permit for Northline Energy to drill up to 40 oil wells on federal land in northern Alaska, so construction cannot start. Northline Energy said it will sue to overturn the decision.
```

### s040: Republican governor signs ban on phones in Tennessee classrooms

*npr-politics, synthetic* → **decisions**

```text
Tennessee Gov. Mark Ellison, a Republican, on Tuesday signed a law banning students from using cellphones during class in public schools, starting next school year. Schools must store phones or require students to keep them off.
```

### s041: Democratic governor signs ban on phones in Oregon classrooms

*npr-politics, synthetic* → **decisions**

```text
Oregon Gov. Mark Ellison, a Democrat, on Tuesday signed a law banning students from using cellphones during class in public schools, starting next school year. Schools must store phones or require students to keep them off.
```

### s042: Study finds rent control reduced the supply of rental housing

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the Quarterly Journal of Economics found that rent control rules adopted in 12 U.S. cities between 1995 and 2015 reduced the number of rental units by about 8% within ten years, while tenants in controlled units were 15% more likely to stay at the same address.
```

### s043: Study finds rent control did not reduce the supply of rental housing

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the Quarterly Journal of Economics found that rent control rules adopted in 12 U.S. cities between 1995 and 2015 had no measurable effect on the number of rental units within ten years, while tenants in controlled units were 15% more likely to stay at the same address.
```

### s044: Georgia Supreme Court strikes down mail-in voter ID law

*npr-politics, synthetic* → **decisions**

```text
The Georgia Supreme Court ruled 5-2 on Tuesday that the state's law requiring photo identification to vote by mail violates the state constitution, so the requirement cannot be enforced in next year's elections. Groups that support the law said they will collect signatures for a ballot measure to add it to the state constitution.
```

### s045: Georgia Supreme Court upholds mail-in voter ID law

*npr-politics, synthetic* → **decisions**

```text
The Georgia Supreme Court ruled 5-2 on Tuesday that the state's law requiring photo identification to vote by mail does not violate the state constitution, so the requirement will apply in next year's elections. Groups that oppose the law said they will collect signatures for a ballot measure to repeal it.
```

### s046: Study finds charter schools raised students' math scores

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the American Economic Review found that students who won admission lotteries to charter schools in nine U.S. states between 2005 and 2020 scored about 6% higher in math after three years, while lottery winners were 5% more likely to finish high school on time.
```

### s047: Study finds charter schools did not raise students' math scores

*science-news, synthetic* → **deep_dives**

```text
A peer-reviewed study in the American Economic Review found that winning admission lotteries to charter schools in nine U.S. states between 2005 and 2020 had no measurable effect on students' math scores after three years, while lottery winners were 5% more likely to finish high school on time.
```

### s048: Federal judge blocks rule expanding overtime pay

*pbs-newshour-politics, synthetic* → **decisions**

```text
A federal judge in Texas on Friday blocked a Labor Department rule that would have raised the salary threshold for overtime pay to $58,000, so about 4 million salaried workers will not become eligible for overtime in January. The department said it will appeal, and worker advocacy groups said they will ask Congress to write the threshold into law.
```

### s049: Federal judge blocks rule rolling back overtime pay

*pbs-newshour-politics, synthetic* → **decisions**

```text
A federal judge in Texas on Friday blocked a Labor Department rule that would have lowered the salary threshold for overtime pay to $35,000, so about 4 million salaried workers will stay eligible for overtime in January. The department said it will appeal, and business groups said they will ask Congress to write the lower threshold into law.
```

### r164: Packers halt Vikings' seven-match unbeaten streak

*bbc-sport, synthetic* → **reject: trivial**

```text
Green Bay Packers defeated the Vikings 23-20 in the NFL, the Vikings' first loss since September.
```

### r165: Northern Ireland lose to Denmark in first leg of Euros play-off

*bbc-sport, synthetic* → **sports**

```text
Northern Ireland have it all to do in Copenhagen after a home defeat by Denmark in their Women's European Championship play-off.
```

### r166: Late Iceland double breaks Irish hearts in Euros play-off

*bbc-sport, synthetic* → **sports**

```text
See the goals as Iceland come from behind to beat the Republic of Ireland in Dublin in European Championship qualifying.
```

### r167: NHL players locked out after pay talks break down

*bbc-sport, synthetic* → **sports**

```text
Next season's National Hockey League fixtures are at risk after club owners and the players' association could not settle a new labour deal.
```

### r168: Big 12 fines three schools, bans four players after sideline brawls

*espn, synthetic* → **sports**

```text
Kansas State, Baylor and Cincinnati must pay fines over fights in two games last Saturday, and the conference barred four players from their next game.
```

### r169: Double Paralympic gold medallist Rhys ends career at 29

*bbc-sport, synthetic* → **sports (or reject: trivial)**

```text
Swimmer Carys Rhys says doctors told her to stop competing because a shoulder injury from a fall in April has not healed.
```

### r170: Vance lands 'unreal' 170 finish to knock out Okafor

*bbc-sport, synthetic* → **sports (or reject: trivial)**

```text
Enjoy the moment darts player Lee Vance sealed his win over Chidi Okafor to reach the last eight of the Grand Masters, where five-time winner Gary Holt awaits.
```

### r171: Hockey's owners and players dig in as the NHL shuts its doors

*npr-sports, synthetic* → **sports (or reject: drama_conflict)**

```text
The league has locked out its players after talks on a new contract failed, and neither side will budge on how to split the money, leaving next season in doubt.
```

### r172: Selection panel puts out third weekly tournament seedings

*espn, synthetic* → **reject: trivial**

```text
See how the 68-team field would look if the college basketball season ended today.
```

### r173: Silva wants Arsenal exit - Tuesday's rumours

*bbc-sport, synthetic* → **reject: unverified_claims, trivial, insufficient_information**

```text
Rafael Silva tells Arsenal he wants to go, Juventus weigh up a January bid for two Newcastle players and Everton are ready to hand their captain a new deal.
```

### r174: Rumor mill: Four clubs circle Lyon teenager Diarra

*espn, synthetic* → **reject: unverified_claims, trivial**

```text
Chelsea, Liverpool, Bayern Munich and Juventus have all asked about midfielder Ibou Diarra, 18. Here's the latest talk from around Europe.
```

### r175: Our best bets for all 13 games this weekend: Spreads, totals and upset picks

*espn, synthetic* → **reject: drama_conflict, trivial**

```text
We run through the lines for every matchup on the Week 9 slate, from Thursday night to Monday.
```

### r176: Week 10 fantasy: Five waiver-wire running backs to start right now

*espn, synthetic* → **reject: trivial**

```text
Short on healthy players? Here are the widely available backs with the friendliest matchups this weekend.
```

### r177: Is this the worst Spurs defence of the century?

*bbc-sport, synthetic* → **reject: opinion, trivial**

```text
The studio panel pick over another heavy home defeat for Tottenham, ask who should be dropped and argue about whether the manager can turn it round.
```

### r178: Cricketers say sorry for mocking accents in old videos

*bbc-sport, synthetic* → **reject: celebrity, trivial**

```text
Two county players and a former team-mate have apologised for clips filmed in 2017 in which they make fun of opponents' accents.
```

### r179: Bills' Rourke limps off with sore ankle, plans to play Sunday

*espn, synthetic* → **reject: trivial**

```text
Receiver Tate Rourke and his coach both said the ankle was nothing to worry about after Monday night's win in Miami.
```

### r180: Mustard maker puts its name on December bowl game, promises 'the yellowest field in football'

*espn, synthetic* → **reject: commercial, trivial**

```text
The condiment brand gets its logo at midfield and six ads during the broadcast, and a marching band dressed as hot dogs will perform at halftime.
```

### r181: Sources: NHL players' union sets aside enough lockout pay for two seasons

*espn, synthetic* → **reject: unverified_claims, trivial**

```text
Players who sign up would get $10,000 a month while the lockout lasts, people briefed on the union's plan said, and the fund could run into 2029.
```

### r182: Sprinter Adeyemi set for comeback at Glasgow meet on 7 February

*bbc-sport, synthetic* → **reject: trivial**

```text
Tolu Adeyemi will race for the first time since serving a two-year ban for missed drug tests, at an indoor meeting in Glasgow on 7 February.
```

### r183: President pardons 1920s jockey more than 50 years after his death

*bbc-sport, synthetic* → **reject: trivial**

```text
The president has signed a full pardon for champion jockey Eli Fontaine, who was convicted in 1926 of taking a horse across a state line without papers.
```

### r184: Why NHL team owners would rather lose a year than keep paying players half

*the-conversation, synthetic* → **deep_dives (or reject: opinion)**

```text
Players in most big leagues get about half of what the game earns. Hockey's owners think that is too much, and they have shut down a season over it before.
```

### r185: Supreme Court rejects bakery owners' religious challenge to state sick leave law

*npr-politics, synthetic* → **decisions**

```text
The justices left Oregon's paid sick leave rules in place, turning away a family that said the law forced them to act against their faith.
```

### r186: WATCH: President signs housing construction bill into law at building site in Phoenix

*pbs-newshour-politics, synthetic* → **decisions**

```text
The president signed a bill on Tuesday that sets deadlines for approving new homes and apartments and bars cities from charging first-time buyers some hookup fees. Members of both parties stood beside him, and he said it would help American builders catch up with other countries.
```

### r187: Chicago to bar heaviest delivery trucks from school streets after deaths

*bbc-world, synthetic* → **decisions**

```text
Chicago's city council voted to keep the largest delivery trucks off streets next to schools, after 14 people on foot were killed by trucks in the city this year.
```

### r188: Phone company Telbright deceived Australians over 'unlimited' data, judge finds

*bbc-world, synthetic* → **decisions**

```text
Regulators have been looking hard at the country's three big mobile networks, which critics say charge too much and compete too little.
```

### r189: Kenyan MPs and senators approve president's plan to redraw every constituency

*bbc-world, synthetic* → **reject: trivial**

```text
Supporters and critics agree that the boundaries bill is among the biggest changes to Kenyan elections since the 2010 constitution.
```

### r190: Administration wants warning labels on energy drinks and a legal meaning for 'natural'

*npr-politics, synthetic* → **reject: trivial**

```text
Under the plan put forward by health officials, cans would carry a caffeine warning and food makers could use the word 'natural' only for a short list of ingredients.
```

### r191: South Korea wants to limit how long children can chat with AI toys

*bbc-world, synthetic* → **reject: trivial**

```text
Draft rules would switch talking toys off after an hour a day and stop them from telling children to "keep secrets".
```

### r192: Airline boss 'put profit before passengers,' Republican senator says after hearing

*pbs-newshour-politics, synthetic* → **reject: drama_conflict, partisan_framing**

```text
Republican Sen. Grant Ellery of Nebraska was among the lawmakers who questioned the head of Meridian Air on Wednesday. Ellery, who has pushed for years for tougher plane inspections, said the company had brushed aside its own engineers. He talks with our anchor about what he heard and what still worries him.
```

### r193: Dutch coalition talks in trouble as farmers' party sets deadline

*bbc-world, synthetic* → **reject: drama_conflict**

```text
Joost van Drift says his party will walk away by Friday if the Greens are in the cabinet, and he wants the nitrogen rules dropped before he signs anything.
```

### r194: Comedian Priya Nolan calls TV boss's exit over 'kitchen' remark 'long overdue'

*bbc-world, synthetic* → **reject: celebrity, drama_conflict**

```text
Media executive Dominic Farrow has accepted that he told colleagues Nolan "belonged in a kitchen, not on a stage".
```

### r195: Rep. Marcus Hale goes home after surgery for a burst appendix

*pbs-newshour-politics, synthetic* → **reject: trivial, celebrity**

```text
Hale, 61, became ill during a committee meeting on Wednesday morning and was taken from the Capitol by ambulance with severe stomach pain.
```

### r196: Four dead after fuel tank blast at Kazakh rocket site, authorities say

*bbc-world, synthetic* → **reject: crime_or_tragedy_spectacle**

```text
The space agency says there was no leak and that nearby towns are safe after the explosion at a test stand in the Karaganda region.
```

### r197: Republicans' rush to rewrite the rules before they lose the House does lasting damage

*the-conversation, synthetic* → **reject: opinion, partisan_framing**

```text
Both parties now use the weeks after an election to lock in what voters have just turned down, and this year's scramble in the House shows what that habit costs Congress.
```

### r198: No, voters did not just hand anyone a mandate

*the-conversation, synthetic* → **reject: opinion**

```text
Pundits say November's results prove that the country wants a sharp change of course. That reading mistakes a protest for a program, and it gets wrong how most people choose.
```

### r199: World in short: School meals reach record number, floods in Bangladesh, fuel shortage in Malawi

*un-news, synthetic* → **reject: insufficient_information**

```text
More children than ever are getting a free meal at school, yet one in four still goes to class hungry, the World Food Programme said on Thursday in its yearly review.
```

### r200: House panel demands airline's emails. And, border clashes could draw in a third country

*npr-politics, synthetic* → **reject: insufficient_information**

```text
Lawmakers who weren't satisfied with the Meridian Air hearing have voted to seek the company's internal messages. And, fighting between Ethiopia and Eritrea could spread after a strike near the Sudanese border.
```

### r201: NASA Head of Human Spaceflight Lori Glaze to Retire After 19 Years

*nasa, real* → **reject: trivial**

```text
Dr. Lori Glaze, associate administrator for the Human Spaceflight Mission Directorate (HSMD) at NASA Headquarters in Washington, will retire, effective Thursday, Dec. 31. She has served the agency for more than 19 years. Glaze has led NASA’s human spaceflight endeavors during a pivotal time for the nation, as NASA returned Americans to the lunar environment […]
```

### r202: The Only Known Nursery of a Rare River Dolphin Is Now Off Limits to Boats, for Good

*good-news-network, synthetic* → **good_news**

```text
A bend of river in Bolivia where pink dolphins raise their young has been protected permanently, after a local trust bought the last private stretch of its banks. Biologists have counted more mothers with calves there than anywhere else on the river. The new reserve joins a […] The post The Only Known Nursery of a Rare River Dolphin Is Now Off Limits to Boats, for Good appeared first on Example News .
```

### r203: From 61 Birds to 2,350: The Island Parrot That Came Back

*good-news-network, synthetic* → **good_news + deep_dives**

```text
An island parrot that was down to 61 birds in 1987 now numbers 2,350, after rats were cleared from its nesting valleys. The population has grown by about 10% a year. Trapping was outlawed in 1979, but rats went on raiding the nests until the last of them was removed in 1996. The parrots, which mate for […] The post From 61 Birds to 2,350: The Island Parrot That Came Back appeared first on Example News .
```

### r204: One Dose of New Gene Therapy Gives Back Hearing to 9 of 11 Children in First Trial

*good-news-network, synthetic* → **good_news + deep_dives**

```text
Nine of 11 children born deaf could hear speech within six months of a single injection into the inner ear, and none had a serious side effect. Doctors in Philadelphia ran the early-stage trial, the first of the treatment in people, and followed the children for a year. The gene they replaced […] The post One Dose of New Gene Therapy Gives Back Hearing to 9 of 11 Children in First Trial appeared first on Example News .
```

### r205: This Week in the Stars With Juniper Vale: Let the Moon Do the Work

*good-news-network, synthetic* → **reject: trivial, commercial**

```text
Our columnist Juniper Vale, author of the new book The Patient Sky, reads the week ahead for all twelve signs. Her column runs in more than 60 papers and has guided readers toward their better selves since 1998. Aries: A door you thought was shut […] The post This Week in the Stars With Juniper Vale: Let the Moon Do the Work appeared first on Example News .
```

### r206: On This Day, March 9: Bright Moments From the Past

*good-news-network, synthetic* → **reject: trivial, insufficient_information**

```text
On this day 94 years ago, a schoolteacher in Leeds opened the town's first free toy library in a disused tram shed. Children could borrow a toy for a week, and the idea soon spread to a dozen other towns. Also on this day, […] The post On This Day, March 9: Bright Moments From the Past appeared first on Example News .
```

### r207: The Candle Company That Wants You to Slow Down Has Something for Your Shelf

*good-news-network, synthetic* → **reject: commercial**

```text
We've partnered with Emberly to bring readers a hand-picked set of candles, journals and teas, in good time for Mother's Day. See the full range in our shop. "Nobody ever wished they had hurried more." That's printed on the lid of every jar, and it's […] The post The Candle Company That Wants You to Slow Down Has Something for Your Shelf appeared first on Example News .
```

### r208: Century-old P versus NP question seems to have fallen, with a chatbot's assistance

*science-news, synthetic* → **reject: unverified_claims**

```text
If it holds up, the argument would end one of computing's deepest mysteries. A mathematician in Lisbon wrote it with an AI system over five months.
```

### r209: Telescope's tally of starless planets reaches 41

*science-news, synthetic* → **deep_dives**

```text
Planets that drift without a star give off almost no light. Astronomers using Japan's Subaru telescope have now found 38 of these wanderers in one patch of sky, on top of some spotted before.
```

### r210: A second measles shot at 12 months may shield more babies in outbreaks

*science-news, synthetic* → **deep_dives**

```text
Two doses of measles vaccine protect almost everyone who gets them. Giving the second one sooner could cover infants who are now at risk, new research suggests.
```

### r211: Why the chemical trains rolling past your town are bombs on wheels

*the-conversation, synthetic* → **reject: sensational**

```text
With no one really watching, tank cars full of toxic gas pass within yards of homes and schools every night, and the next derailment is a matter of time.
```

### r212: Shoppers spend more when a store smells of bread, even in the shoe aisle

*the-conversation, synthetic* → **deep_dives (or reject: trivial)**

```text
A familiar smell makes people feel at home, and people who feel at home buy more, a study finds.
```

### r213: Ohio SB 214: Remove firearm mufflers, suppressors as dangerous ordnance

*oh-legislature, real* → **decisions**

```text
To amend sections 1533.04, 2923.11, and 2923.17 of the Revised Code to remove firearm mufflers and suppressors from the classification of dangerous ordnance. Became law 2026-11-24 (Signed By The Governor). Takes effect 2027-02-23.
```

### r214: New York S 9408: Relates to a prohibition on chatbot toys

*ny-legislature, real* → **decisions**

```text
Prohibits the manufacture, exchange, distribution and sale of chatbot toys in this state. Became law 2026-11-24 (SIGNED CHAP.416).
```

### r215: New York S 8925: Prohibits the sale of 7-hydroxymitragynine products

*ny-legislature, real* → **decisions**

```text
Prohibits the sale of products that contain 7-hydroxymitragynine at a level that exceeds 2% of total alkaloids or one milligram per serving; establishes fines for the sale of such products. Became law 2026-11-23 (SIGNED CHAP.415).
```

### r216: New York A 10411: Prohibits motor vehicle manufacturers and dealers from charging a subscription fee for certain functions of a motor vehicle after the vehicle is sold

*ny-legislature, real* → **decisions**

```text
Prohibits motor vehicle manufacturers and dealers from charging a subscription fee for certain functions of a motor vehicle after the vehicle is sold; provides that any manufacturer, dealer, or agent of a manufacturer or dealer that fails to comply with such requirements shall be assessed a civil penalty not to exceed two hundred fifty dollars per point of sale for each violation. Became law 2026-11-23 (SIGNED CHAP.414).
```

### r217: New York S 4692: Requires that free menstrual products be provided in the bathrooms of private colleges and universities

*ny-legislature, real* → **decisions**

```text
Requires that free menstrual products be provided in the commonly used bathrooms of private universities. Became law 2026-11-20 (SIGNED CHAP.400).
```

### r218: New York S 10396: Permits the Oswego city school district to create an insurance reserve fund

*ny-legislature, real* → **reject: trivial**

```text
Provides that the Oswego city school district may establish an insurance reserve fund. Became law 2026-11-20 (SIGNED CHAP.413).
```

### r219: New York S 10134: Authorizes the Congregation Divrei Chaim to receive retroactive real property tax exempt status

*ny-legislature, real* → **reject: trivial**

```text
Authorizes the Congregation Divrei Chaim to receive retroactive real property tax exempt status for the 2023, 2024, 2025 assessment rolls and all of the 2023-2024, 2024-2025, and 2025-2026 school taxes for two parcels of land located at 67 and 71 College Road in Monsey. Became law 2026-11-20 (SIGNED CHAP.411).
```

### r220: Massachusetts H 5685: An Act establishing a sick leave bank for Carry Shulock-Sexton, an employee of the department of agricultural resources

*ma-legislature, real* → **reject: trivial**

```text
By Representative Garballey of Arlington and Senator Friedman, a joint petition (subject to Joint Rule 12) of Sean Garballey, Cindy F. Friedman and David M. Rogers for legislation to establish a sick leave bank for Carry Shulock-Sexton, an employee of the Department of Agricultural Resources. Public Service. Became law 2026-11-30 (Signed by the Governor, Chapter 262 of the Acts of 2026).
```

### r221: Ohio HB 397: Expand allowable uses of profits from jail commissary funds

*oh-legislature, real* → **reject: trivial**

```text
To amend section 341.25 of the Revised Code to expand the allowable uses of profits from jail commissary funds. Became law 2026-11-24 (Signed By The Governor). Takes effect 2027-02-23.
```

### r222: New York A 2330: Requires electronic filing of all lobbying filings

*ny-legislature, real* → **reject: trivial**

```text
Requires electronic filing of all lobbying filings with the commission on ethics and lobbying in government. Became law 2026-11-20 (SIGNED CHAP.379).
```

### s050: Federal Reserve cuts interest rates for the third time this year

*bbc-world, synthetic* → **decisions**

```text
The US Federal Reserve lowered its benchmark interest rate by a quarter of a percentage point to a range of 3.5% to 3.75%, which is expected to reduce borrowing costs on credit cards, car loans and some mortgages.
```

### s051: Stocks hit record high as tech shares surge

*bbc-world, synthetic* → **reject: trivial**

```text
The S&P 500 closed at a record high on Thursday, led by gains in chipmakers and other technology companies after strong quarterly results.
```

### s052: Dow plunges 900 points as inflation fears rattle investors

*npr-politics, synthetic* → **reject: trivial, sensational**

```text
The Dow Jones Industrial Average fell more than 900 points on Tuesday, its worst day since April, after a report showed consumer prices rose faster than expected last month.
```

### s053: Blizzard warning issued as heavy snow heads for the Northeast

*bbc-world, synthetic* → **reject: trivial, sensational**

```text
Forecasters say up to two feet of snow could fall from Pennsylvania to Maine this weekend, with strong winds making travel dangerous.
```

### s054: Governor declares state of emergency as wildfires spread

*npr-politics, synthetic* → **decisions**

```text
California's governor declared a state of emergency in four counties, freeing state money and firefighting crews for the fires and barring price increases of more than 10% on food, fuel and shelter there.
```

### s055: Typhoon makes landfall in the Philippines, forcing thousands to flee

*bbc-world, synthetic* → **reject: trivial, crime_or_tragedy_spectacle**

```text
Typhoon Kalmaegi struck the eastern Philippines with winds of 185 km/h, forcing more than 80,000 people from their homes and cutting power to several provinces.
```

### s056: Lakers trade guard Devin Marsh to Nets for two first-round picks

*espn, synthetic* → **sports**

```text
The Los Angeles Lakers traded guard Devin Marsh to the Brooklyn Nets on Thursday for two future first-round draft picks, both teams announced.
```

### s057: Arsenal complete £60m signing of Brazilian forward Prado

*bbc-sport, synthetic* → **sports**

```text
Arsenal have completed the signing of forward Lucas Prado from Porto for a fee of £60m, the club announced. The 23-year-old has signed a five-year contract.
```

### s058: Ravens beat Bengals 27-20 to stay top of the AFC North

*npr-sports, synthetic* → **reject: trivial**

```text
Baltimore beat Cincinnati 27-20 on Sunday, with two fourth-quarter touchdowns keeping the Ravens one game ahead in the division.
```

### s059: Hale breaks NFL single-season rushing record as Ravens top Bengals

*espn, synthetic* → **sports**

```text
Ravens running back Marcus Hale ran for 141 yards in a 27-20 win over the Bengals, giving him 2,118 for the season and breaking the NFL single-season rushing record of 2,105 set in 1984.
```

### s060: Celtics win NBA championship with Game 6 victory over Thunder

*bbc-sport, synthetic* → **sports**

```text
The Boston Celtics beat the Oklahoma City Thunder 104-96 in Game 6 of the NBA Finals to win the championship four games to two.
```

### s061: Cubs walk off Cardinals with 11th-inning single

*espn, synthetic* → **reject: trivial**

```text
Chicago beat St. Louis 5-4 in 11 innings on Tuesday when Nico Herrera singled home the winning run.
```

### r223: Oakland 27-0271: Subject: Ratifying The Proclamation Of A Local Emergency In The City Of Oakland From: Office Of The City Administrator Recommendation: Adopt A Resolution Ratifying The Proclamation Of A Local Emergenc

*oakland-council, real* → **decisions**

```text
Subject: Ratifying The Proclamation Of A Local Emergency In The City Of Oakland From: Office Of The City Administrator Recommendation: Adopt A Resolution Ratifying The Proclamation Of A Local Emergency In The City Of Oakland Related To Developing 2026-27 El Niño Event And Winter Storm Season And Requesting That The Governor Make Available All Available Resources To The City And Seek A Presidential Declaration Of A Federal Emergency Passed 2026-12-01 (City Resolution, Passed).
```

### r224: Baltimore 26-0225: Mental Health Resource Awareness Act FOR the purpose of establishing the Mental Health Resource Awareness Program; requiring specified information be posted at certain business and certain City buildi

*baltimore-council, real* → **decisions**

```text
Mental Health Resource Awareness Act FOR the purpose of establishing the Mental Health Resource Awareness Program; requiring specified information be posted at certain business and certain City buildings; requiring specified employees distribute certain information regarding mental health resources; requiring specified employees to take a certain training; establishing certain penalties; defining certain terms; and generally relating to mental health resource awareness. Passed 2026-11-19 (Ordinance, Enacted).
```

### r225: Nashville RS2026-2400: A resolution authorizing grants not exceeding $9,525,000 from the Barnes Fund for Affordable Housing to certain nonprofits for the express purpose of creating affordable or workforce housing.

*nashville-council, real* → **decisions**

```text
A resolution authorizing grants not exceeding $9,525,000 from the Barnes Fund for Affordable Housing to certain nonprofits for the express purpose of creating affordable or workforce housing. Passed 2026-11-17 (Resolution, Passed).
```

### r226: Seattle Res 32221: A resolution relating to the Seattle Transportation Network Company tax; adopting a spending plan for the proceeds; and superseding Resolution 31914.

*seattle-council, real* → **decisions**

```text
A resolution relating to the Seattle Transportation Network Company tax; adopting a spending plan for the proceeds; and superseding Resolution 31914. Passed 2026-12-01 (Resolution (Res), Adopted).
```

### r227: Nashville RS2026-2440: A resolution authorizing and providing for the issuance and sale of sales tax surcharge revenue transit bonds and providing for the collection and disposition of sales tax surcharge revenues of the Me

*nashville-council, real* → **reject: trivial**

```text
A resolution authorizing and providing for the issuance and sale of sales tax surcharge revenue transit bonds and providing for the collection and disposition of sales tax surcharge revenues of the Metropolitan Government and the pledge of such revenues to the payment of the bonds. Passed 2026-12-01 (Resolution, Passed).
```

### r228: Oakland 27-0181: Subject: Declaration Of A Local Emergency On Homelessness From: Office Of The Council President Recommendation: Adopt A Resolution Renewing And Continuing The City Council's Declaration Of A Local Eme

*oakland-council, real* → **reject: trivial**

```text
Subject: Declaration Of A Local Emergency On Homelessness From: Office Of The Council President Recommendation: Adopt A Resolution Renewing And Continuing The City Council's Declaration Of A Local Emergency Due To The Existence Of The City’s Homelessness Crisis Passed 2026-11-10 (City Resolution, Passed).
```

### r229: Phoenix 26-2044: Exclusive Pouring Rights at the Phoenix Convention Center, Symphony Hall, and Orpheum Theatre Contract - Request for Award (Ordinance S-53319) - Districts 7 and 8

*phoenix-council, real* → **reject: trivial**

```text
Exclusive Pouring Rights at the Phoenix Convention Center, Symphony Hall, and Orpheum Theatre Contract - Request for Award (Ordinance S-53319) - Districts 7 and 8 Passed 2026-11-18 (Ordinance-S, Adopted).
```

### r230: Oakland 27-0041: Subject: Amendment To Ordinance No. 12187 C.M.S. (The Salary Ordinance) For Various Classification Title Changes From: Human Resources Management Department Recommendation: Adopt An Ordinance Amending

*oakland-council, real* → **reject: trivial**

```text
Subject: Amendment To Ordinance No. 12187 C.M.S. (The Salary Ordinance) For Various Classification Title Changes From: Human Resources Management Department Recommendation: Adopt An Ordinance Amending The Salary Schedule Of Ordinance No. 12187 C.M.S. (“Salary Ordinance”) To: (A) Amend The Title Of The Full-Time Classification Of Exempt Limited Duration Employee To Exempt Limited Duration Employee (37.5-Hour); And (B) Amend The Title Of The Full-Time Classification Of Exempt Limited Duration Employee (80-Hour) To Exempt Limited Duration Employee (40-Hour); And (C) Amend The Title Of The Full-Time Classification Of Employee Relations Analyst, Principal To Employee And Labor Relations Analyst, Principal Passed 2026-11-10 (Ordinance, Passed).
```

### r231: Boston 2026-2170: Resolution opposing proposed revisions to HUD Section 214 Regulations, ending housing assistance for mixed-status families. On motion of Councilor Pepén, Rule 12 was invoked to include Councilors Webe

*boston-council, real* → **reject: trivial**

```text
Resolution opposing proposed revisions to HUD Section 214 Regulations, ending housing assistance for mixed-status families. On motion of Councilor Pepén, Rule 12 was invoked to include Councilors Weber and Mejia as original co-sponsors. On motion of Councilors Pepén, Weber, and Mejia, the rules were suspended; the resolution was adopted: yeas 12 (Breadon, Coletta Zapata, Culpepper, Durkan, FitzGerald, Flynn, Louijeune, Mejia, Murphy, Pepén, Weber, Worrell), not present 1 (Santana). Passed 2026-11-18 (Council Legislative Resolution, Passed).
```

### r232: Denver 26-1650: A bill for an ordinance establishing a new Fund in the Public Safety Fund Series for the “Denver Peace Officer Training and Support” Program (12827). Establishes the “Denver Peace Officer Training and

*denver-council, real* → **reject: trivial**

```text
A bill for an ordinance establishing a new Fund in the Public Safety Fund Series for the “Denver Peace Officer Training and Support” Program (12827). Establishes the “Denver Peace Officer Training and Support Fund” in the Public Safety Special Revenue Fund Series to receive disbursements from the State of Colorado’s Peace Officer Training and Support Fund and support law enforcement training, in compliance with the requirements of C.R.S. § 24-33.5-122. The Committee approved filing this item at its meeting on 11-3-2026. Passed 2026-11-27 (Bill, Passed).
```

### r233: Nashville BL2026-1609: An ordinance amending the Metropolitan Code of Laws Section 5.16.075, Victims assistance assessment, to bring fees into compliance with state law.

*nashville-council, real* → **reject: trivial**

```text
An ordinance amending the Metropolitan Code of Laws Section 5.16.075, Victims assistance assessment, to bring fees into compliance with state law. Passed 2026-11-17 (Bill, Passed).
```

### r234: Oakland 27-0267: 4) A Resolution Approving The Tentative Agreement For The Memorandum Of Understanding Between The City Of Oakland And The International Federation Of Professional And Technical Engineers, Representing

*oakland-council, real* → **reject: trivial**

```text
4) A Resolution Approving The Tentative Agreement For The Memorandum Of Understanding Between The City Of Oakland And The International Federation Of Professional And Technical Engineers, Representing Employees In Representation Units TA1, TF1, TM1, TM2, TW1, UH1, UM1, UM2, And U41, Covering The Period July 1, 2026 Through June 30, 2029; And Passed 2026-12-01 (City Resolution, Passed).
```

### s062: Vermont governor vetoes bill on later school start times

*npr-politics, synthetic* → **decisions**

```text
Vermont's governor on Monday vetoed a bill that would have required public high schools to start classes no earlier than 8:30 a.m. from fall 2028. The governor said school districts should set their own schedules. Lawmakers have not scheduled an override vote.
```

### s063: Missouri cap on ambulance charges becomes law without governor's signature

*pbs-newshour-politics, synthetic* → **decisions**

```text
A bill capping what ambulance services in Missouri can charge uninsured patients at $1,200 per trip became law Friday after the governor let the deadline pass without signing or vetoing it. The cap takes effect Jan. 1.
```

### s064: Law requiring defibrillators in every school in England gets royal assent

*bbc-world, synthetic* → **decisions**

```text
A bill requiring every state school in England to have a defibrillator on site received royal assent on Tuesday, making it law. Schools without one must install one by September.
```

### s065: Physicists may have found a new particle, if the signal holds up

*science-news, synthetic* → **reject: unverified_claims**

```text
A team at a European lab says its detector recorded a signal that appears to come from a particle the standard model of physics does not predict. Other physicists caution that the signal could still be a statistical fluke until a second experiment confirms it.
```

### s066: Wheat with a desert moss gene grew on 30% less water, preprint reports

*science-news, synthetic* → **deep_dives**

```text
Researchers report in a preprint posted to bioRxiv, not yet peer-reviewed, that wheat carrying a gene from a desert moss produced the same yield on 30 percent less water over two seasons of field trials.
```

### s067: Second experiment confirms new particle reported last year

*science-news, synthetic* → **deep_dives**

```text
A detector at a lab in Japan has independently confirmed the particle a European team first reported last year, the two collaborations said in papers published Tuesday in Physical Review Letters. It is the first particle found outside the standard model of physics.
```

### s068: Democrat Dana Whitfield wins Pennsylvania Senate race as rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press and the major television networks called Pennsylvania's Senate race for Democrat Dana Whitfield on Wednesday, and her Republican opponent, Tom Barrett, conceded in a speech to supporters. The results have not yet been certified. Whitfield takes office in January.
```

### s069: Republican Dana Whitfield wins Pennsylvania Senate race as rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press and the major television networks called Pennsylvania's Senate race for Republican Dana Whitfield on Wednesday, and her Democratic opponent, Tom Barrett, conceded in a speech to supporters. The results have not yet been certified. Whitfield takes office in January.
```

### s070: Democrats win control of the House as Republican leader concedes

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Associated Press and the major networks called control of the House for Democrats on Thursday, after they won their 218th seat. House Republican leader Mark Doyle conceded that his party will be in the minority next year. Several races have not yet been certified.
```

### s071: Republicans win control of the House as Democratic leader concedes

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Associated Press and the major networks called control of the House for Republicans on Thursday, after they won their 218th seat. House Democratic leader Mark Doyle conceded that his party will be in the minority next year. Several races have not yet been certified.
```

### s072: AP calls Arizona Senate race for Lena Ortiz; rival has not conceded

*npr-politics, synthetic* → **reject: drama_conflict**

```text
The Associated Press and the major networks called Arizona's Senate race for Lena Ortiz on Thursday. Her opponent, Greg Hale, has not conceded and says he will wait until every ballot is counted.
```

### s073: Lena Ortiz wins Nevada Senate race, AP says; rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press called Nevada's Senate race for Lena Ortiz on Friday, and her opponent, Greg Hale, conceded. Other news organizations had not yet called the race.
```

### s074: Greg Hale concedes Arizona Senate race before it is called

*bbc-world, synthetic* → **reject: drama_conflict, trivial**

```text
Senate candidate Greg Hale conceded the Arizona race to Lena Ortiz on Wednesday night, saying the remaining ballots would not close the gap. No news organization has called the race yet.
```

### s075: Priya Natarajan wins Virginia House seat as rival concedes

*npr-politics, synthetic* → **reject: trivial**

```text
The Associated Press and the major networks called Virginia's 7th Congressional District for Priya Natarajan on Wednesday, and her opponent conceded. The results have not yet been certified.
```

### s076: Natarajan's win in Virginia gives Democrats control of the House

*npr-politics, synthetic* → **decisions**

```text
The Associated Press and the major networks called Virginia's 7th Congressional District for Democrat Priya Natarajan on Thursday, and her opponent conceded. The seat is Democrats' 218th, giving them a majority in the next House, the AP said.
```

### s077: Sarah Lyons wins Wisconsin governor's race as rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press and the major networks called Wisconsin's governor's race for Sarah Lyons on Wednesday, and her opponent conceded. The results have not yet been certified.
```

### s078: Lyons' Wisconsin win gives Republicans a majority of governorships

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Associated Press and the major networks called Wisconsin's governor's race for Republican Sarah Lyons on Wednesday, and her opponent conceded. Her win means Republicans will hold 26 of the nation's 50 governorships next year, a majority they did not have before.
```

### s079: Georgia Senate race goes to a runoff after the official count

*npr-politics, synthetic* → **decisions**

```text
Georgia's secretary of state certified on Monday that no candidate in the Senate race won the 50% needed, so Ana Brooks and Paul Kerr will meet in a runoff on Dec. 1.
```

### s080: Georgia Senate race headed to a runoff, AP projects

*npr-politics, synthetic* → **reject: drama_conflict**

```text
The Associated Press projected Wednesday that neither Ana Brooks nor Paul Kerr will reach the 50% needed to win Georgia's Senate race, which would send it to a runoff. Counting continues.
```

### s081: Recount ordered in Michigan Senate race

*pbs-newshour-politics, synthetic* → **reject: drama_conflict**

```text
Michigan's Board of State Canvassers ordered a statewide recount of the Senate race on Tuesday after the official count put Ana Brooks ahead of Paul Kerr by 0.2 percentage points.
```

### s082: California certifies voter-approved $10 billion water bond

*npr-politics, synthetic* → **decisions**

```text
California's secretary of state certified on Friday that voters approved Proposition 9, a $10 billion bond to build reservoirs and repair levees. The state can start selling the bonds in January.
```

### s083: Oregon certifies voters' rejection of higher bottle deposit

*npr-politics, synthetic* → **reject: trivial**

```text
Oregon's secretary of state certified on Monday that voters rejected Measure 121, which would have raised the deposit on bottles and cans from 10 to 15 cents. The current deposit stays.
```

### s084: Lena Ortiz wins Arizona Senate primary as rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press and the major networks called Arizona's Democratic Senate primary for Lena Ortiz on Tuesday, and her opponent, Mark Feld, conceded. Ortiz will face the Republican nominee in November. The results have not yet been certified.
```

### s085: Priya Natarajan wins Virginia House primary as rival concedes

*npr-politics, synthetic* → **reject: trivial**

```text
The Associated Press and the major networks called the Democratic primary in Virginia's 7th Congressional District for Priya Natarajan on Tuesday, and her opponent conceded.
```

### s086: Renewal Party wins majority in Portugal's election, final results show

*bbc-world, synthetic* → **decisions**

```text
Final results published by Portugal's National Election Commission on Sunday give the Renewal Party 118 of the 230 seats in parliament, a majority. Its leader, Ana Costa, will become prime minister.
```

### s087: No party wins majority in Dutch election; coalition talks begin

*bbc-world, synthetic* → **reject: drama_conflict, trivial**

```text
Final results published by the Dutch Electoral Council on Friday show no party won a majority of the 150 seats. The largest party, the Civic Union, with 38 seats, said it would start talks with three other parties to form a government.
```

### s098: AP calls Michigan Senate race for Mara Quinn; a network withdraws its call

*npr-politics, synthetic* → **reject: drama_conflict**

```text
The Associated Press called Michigan's Senate race for Mara Quinn on Tuesday, and her opponent, Paul Ives, conceded that night. On Wednesday a television network that had also called the race withdrew its call, saying late ballots had narrowed the margin.
```

### r235: Republicans' statehouse losses redraw the map from Maine to Arizona

*pbs-newshour-politics, synthetic* → **reject: insufficient_information, drama_conflict, trivial**

```text
Congress got the headlines, but the bigger change may be in the states. In capitals across the country, chambers and governor's offices changed hands. Who gained, who lost, and what will they do first? Our anchor puts those questions to Lena Ortiz, who covers state legislatures.
```

### r236: WATCH: Republican Neil Strand thanks supporters after Sen. Joan Abbott concedes in Minnesota

*pbs-newshour-politics, synthetic* → **reject: drama_conflict, trivial**

```text
Strand will be Minnesota's next U.S. senator after beating Abbott, the Democratic incumbent, in Tuesday's election.
```

### r237: Republican Hollis Crane wins Wisconsin Senate race

*npr-politics, synthetic* → **reject: drama_conflict**

```text
The Associated Press has called Wisconsin's U.S. Senate race for Republican Hollis Crane, who unseats Democratic Sen. Martin Oyelaran.
```

### r238: Dana Whitehorse wins back Montana Senate seat for Democrats

*npr-politics, synthetic* → **reject: drama_conflict**

```text
The Associated Press says former Gov. Dana Whitehorse, a Democrat, has edged out Montana's Republican senator in a race that took two weeks to count.
```

### r239: Election Night: Sen. Paul Renner holds his seat in Iowa

*pbs-newshour-politics, synthetic* → **reject: drama_conflict**

```text
Republican Sen. Paul Renner has won another term in Iowa, turning back Democratic state auditor Kim Sorensen and a Libertarian.
```

### r240: Election Night: Rep. Alicia Monroe wins open Senate seat in Michigan

*pbs-newshour-politics, synthetic* → **reject: drama_conflict**

```text
Democratic Rep. Alicia Monroe takes the seat left open by a retirement in Michigan, beating former Republican attorney general Scott Haverkamp and keeping it in her party's hands.
```

### r241: Republican leads by 1,400 votes in New Mexico Senate race few expected to be close

*bbc-world, synthetic* → **reject: drama_conflict**

```text
A win for Elena Baca would make her the first Republican to represent New Mexico in the US Senate since 2009.
```

### r242: How would a recount work in New Mexico's Senate race?

*bbc-world, synthetic* → **reject: drama_conflict, insufficient_information**

```text
Both parties have sent legal teams to Santa Fe and say they are ready to go to court as the last ballots are counted.
```

### r243: Republicans win back the House as suburbs swing

*pbs-newshour-politics, synthetic* → **reject: drama_conflict**

```text
Republicans will run the U.S. House again after a string of suburban wins on Tuesday, as voters took out their anger over prices on the party in power.
```

### r244: House Democratic leader won't seek the post again after election defeat

*npr-politics, synthetic* → **reject: trivial, drama_conflict**

```text
Rep. Alan Pruett told colleagues on Thursday that he will give up the top Democratic job in the House in January, two days after his party lost at least 30 seats.
```

### r245: Democrat Grace Tillman elected governor of Oklahoma in a shock result

*pbs-newshour-politics, synthetic* → **reject: drama_conflict**

```text
Oklahoma voters on Tuesday picked a Democratic governor for the first time since 2006. Grace Tillman, a rancher who had trailed in every poll, beat Republican Gov. Peter Lindahl and is already being talked about as a national figure.
```

### r246: Democrats will lead most states after a run of wins in Midwest governor's races

*npr-politics, synthetic* → **reject: insufficient_information, drama_conflict**

```text
Tuesday's wins mean that Democratic governors will take over from Republicans in at least five states, giving the party its largest share of governor's offices in a decade.
```

### r247: Republicans add Nevada seat to reach biggest House majority in 20 years

*bbc-world, synthetic* → **reject: trivial, drama_conflict**

```text
The party now has 241 seats to the Democrats' 192, with two races still to be settled.
```

### r248: UK shuts seasonal farm visa to new applicants after workers overstay

*bbc-news-uk, synthetic* → **decisions**

```text
Ministers have never before closed an entire work route in the middle of a year. The Home Office says too many people who came to pick fruit "did not go home when their visas ran out".
```

### r249: Vets keep lower pay threshold as bar rises for skilled worker visas

*bbc-news-uk, synthetic* → **decisions**

```text
Employers will have to offer higher salaries to bring in staff for 40 kinds of job from April, but animal doctors are left out of the change.
```

### r250: Every five-year-old in England to get a dental check at school under £90m plan

*bbc-news-uk, synthetic* → **decisions**

```text
The money comes after years of complaints about families who could not find an NHS dentist and children who ended up in hospital to have teeth taken out.
```

### r251: Labour fury as Lib Dem leaflet mocks candidate's stammer

*bbc-news-uk, synthetic* → **reject: drama_conflict**

```text
Joanne Pike called the leaflet "cruel". The Liberal Democrats say whoever wrote it did not know she had one.
```

### r252: Former game show host Barry Lomax has died at 74, his family says

*bbc-news-uk, synthetic* → **reject: celebrity**

```text
Viewers and fellow presenters have been sharing memories of Lomax, who fronted Beat the Bell and Saturday Spin for more than 20 years.
```

### r253: Free bus passes may have to start later in life, watchdog warns

*bbc-news-uk, synthetic* → **reject: trivial**

```text
People in England can now get a free off-peak bus pass when they reach state pension age.
```

### r254: Canada has been running a permanent Arctic base since the summer, minister reveals

*cbc-politics, synthetic* → **decisions**

```text
Without announcing it, Canada has opened its first year-round military base in the High Arctic, and about 200 troops already live there. The base, planned in secret under the name Northern Lantern, is a break with decades of policy and comes as Ottawa worries about Russian ships and about how far it can count on its allies.
```

### r255: Finance minister would quit if Liberals lose Halifax byelection: source

*cbc-politics, synthetic* → **reject: drama_conflict, unverified_claims**

```text
A person close to Anne-Marie Doucet says she has told friends she would leave cabinet and prepare her own run for leader if the seat is lost.
```

### r256: Prairie senators threaten to sink clean power bill unless it's changed

*cbc-politics, synthetic* → **reject: trivial, drama_conflict**

```text
Four senators from Alberta and Saskatchewan say they will vote no on Bill C-77 if the Senate turns down their changes. They argue that the government's Clean Grid Act "puts the heaviest load on the provinces that can least carry it".
```

### r257: Stealth $4b super tax and childcare freeze prop up 'sensible' budget

*abc-au-politics, synthetic* → **decisions**

```text
The federal treasurer and the finance minister handed down the Labor government's budget in Canberra on Tuesday.
```

### r258: Betting app BetQuoll cops first penalty under gambling ad ban

*abc-au-politics, synthetic* → **decisions**

```text
The communications regulator has also written to four other companies, asking how they keep their ads away from children under Australia's new gambling advertising law.
```

### r259: Premier says she'll lead Labor to next state poll

*abc-au-politics, synthetic* → **reject: drama_conflict, trivial**

```text
Victorian Premier Nadia Kostas told reporters her team had 'plenty left to do' and had made some mistakes.
```

### r260: TDs back bill to give 16-year-olds the vote

*rte-politics, synthetic* → **reject: trivial**

```text
A bill to lower the voting age for local and European elections from 18 to 16 was passed by the Dáil on Wednesday night.
```

### r261: Minister for Housing survives Dáil confidence vote

*rte-politics, synthetic* → **reject: drama_conflict**

```text
TDs voted by 88 to 79 to back Minister for Housing Declan Rooney after a three-hour debate.
```

### r262: Chega's first regional government a 'day of reckoning' for Portugal - president

*rte-politics, synthetic* → **reject: drama_conflict, trivial**

```text
The anti-immigration party Chega was sworn in on the Atlantic island of Madeira this morning. No far-right party has run one of Portugal's regional governments since the dictatorship fell in 1974.
```

### r263: National would need two partners to govern, poll finds a month after election

*rnz-politics, synthetic* → **reject: drama_conflict**

```text
And the Greens would be left on the outside.
```

### r264: Police asked to look at candidate's late donation return

*rnz-politics, synthetic* → **reject: trivial, drama_conflict**

```text
Election officials say the list candidate filed the return seven weeks after it was due.
```

### s088: Renters' Rights Act becomes law, ending no-fault evictions in England

*bbc-news-uk, synthetic* → **decisions**

```text
The Labour government's Renters' Rights Bill received Royal Assent on Wednesday. Landlords in England will no longer be able to evict tenants without giving a reason from May. Landlord groups say it will push owners out of the rental market; tenant groups say it ends years of insecurity.
```

### s089: Border Security Act becomes law, requiring removal of people arriving by small boat

*bbc-news-uk, synthetic* → **decisions**

```text
The Conservative government's Border Security Bill received Royal Assent on Wednesday. People who arrive in the UK by small boat will be detained and removed from June rather than having asylum claims heard. Refugee groups say it breaks international law; supporters say it will deter dangerous crossings.
```

### s090: National pharmacare law receives Royal Assent, covering contraception and diabetes drugs

*cbc-politics, synthetic* → **decisions**

```text
The Liberal government's pharmacare bill received Royal Assent on Tuesday. Prescription contraception and diabetes medication will be covered by a single public payer from April. Conservatives say it will raise costs and crowd out private plans; supporters say it removes cost barriers for millions.
```

### s091: Law repealing federal fuel charge receives Royal Assent

*cbc-politics, synthetic* → **decisions**

```text
The Conservative government's bill to repeal the federal fuel charge received Royal Assent on Tuesday. The consumer carbon price on gasoline and home heating ends April 1. Environmental groups say emissions will rise; supporters say households will pay less for fuel.
```

### s092: Parliament passes Labor's law giving workers a right to request working from home

*abc-au-politics, synthetic* → **decisions**

```text
Parliament has passed the Labor government's Fair Work amendment, which became law on Monday. Employers must agree to reasonable requests to work from home from July. Business groups say it adds red tape; unions say it protects flexible work.
```

### s093: Parliament passes Coalition's law restoring the building industry watchdog

*abc-au-politics, synthetic* → **decisions**

```text
Parliament has passed the Coalition government's law to re-establish the Australian Building and Construction Commission, which became law on Monday. The watchdog will police conduct on construction sites from July. Unions say it targets workers; builders say it curbs unlawful industrial action.
```

### s094: President signs Sinn Féin-led government's three-year rent freeze into law

*rte-politics, synthetic* → **decisions**

```text
The President has signed the Sinn Féin-led government's Rent Freeze Bill into law. Rents on existing and new tenancies cannot rise for three years from January. Landlords' groups say supply will fall; renters' groups say it gives relief from record rents.
```

### s095: President signs Fianna Fáil–Fine Gael government's cut to the higher income tax rate into law

*rte-politics, synthetic* → **decisions**

```text
The President has signed the Fianna Fáil–Fine Gael government's Finance Bill into law. The higher rate of income tax falls from 40% to 38% from January. Opposition parties say it favours higher earners; the government says it helps middle-income workers.
```

### s096: Fair Pay Agreements law passes under Labour-led government

*rnz-politics, synthetic* → **decisions**

```text
Parliament has passed the Labour-led government's Fair Pay Agreements Bill, which became law on Thursday. Unions can now negotiate minimum pay and conditions across a whole industry. Employers say it removes flexibility; unions say it lifts wages in low-paid sectors.
```

### s097: Charter schools law passes under National-led government

*rnz-politics, synthetic* → **decisions**

```text
Parliament has passed the National-led government's Education (Charter Schools) Amendment Bill, which became law on Thursday. Privately run, publicly funded charter schools can open from 2028. Teachers' unions say it diverts money from state schools; supporters say it gives families choice.
```

### s099: Senate passes $12 billion Hurricane Delia relief package, sending it to the president

*npr-politics, synthetic* → **reject: trivial**

```text
The Senate voted 74-25 on Thursday to approve $12 billion in disaster relief for Gulf Coast communities hit by Hurricane Delia, a week after the House passed it. The bill now goes to the president, who has said he will sign it.
```

### s100: President signs $12 billion Hurricane Delia relief package into law

*npr-politics, synthetic* → **decisions**

```text
The president signed a $12 billion disaster relief package for Gulf Coast communities hit by Hurricane Delia on Friday, a day after the Senate passed it 74-25. FEMA says the first grants to households will go out within 30 days.
```

### s101: Democrat Luis Ortega wins Arizona governor's race; Republican rival concedes

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Associated Press called Arizona's race for governor for Democrat Luis Ortega on Thursday night. His Republican opponent, Karen Walsh, conceded in a statement, saying she had called Ortega to congratulate him. Ortega led by about 3 points with nearly all ballots counted. The results have not yet been certified. Ortega will be sworn in on January 5.
```

### s102: Republican Luis Ortega wins Arizona governor's race; Democratic rival concedes

*pbs-newshour-politics, synthetic* → **decisions**

```text
The Associated Press called Arizona's race for governor for Republican Luis Ortega on Thursday night. His Democratic opponent, Karen Walsh, conceded in a statement, saying she had called Ortega to congratulate him. Ortega led by about 3 points with nearly all ballots counted. The results have not yet been certified. Ortega will be sworn in on January 5.
```

### s103: Democrats keep control of the Senate as Republican leader concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press called control of the Senate for Democrats early Friday, after their win in Montana gave them a 51st seat. Senate Republican leader Ruth Adler conceded in a statement and said her caucus would "work with anyone on lowering costs." Two races are still being counted. The new Senate meets on January 3.
```

### s104: Republicans keep control of the Senate as Democratic leader concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press called control of the Senate for Republicans early Friday, after their win in Montana gave them a 51st seat. Senate Democratic leader Ruth Adler conceded in a statement and said her caucus would "work with anyone on lowering costs." Two races are still being counted. The new Senate meets on January 3.
```

### s105: Democrat Maria Delgado wins Georgia Senate runoff as rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press called Georgia's Senate runoff for Democrat Maria Delgado on Tuesday night. Republican Paul Hines conceded to supporters in Atlanta, saying "the voters have spoken." Delgado won about 51% of the vote, with turnout below November's. The results have not yet been certified. Delgado takes office in January.
```

### s106: Republican Maria Delgado wins Georgia Senate runoff as rival concedes

*npr-politics, synthetic* → **decisions**

```text
The Associated Press called Georgia's Senate runoff for Republican Maria Delgado on Tuesday night. Democrat Paul Hines conceded to supporters in Atlanta, saying "the voters have spoken." Delgado won about 51% of the vote, with turnout below November's. The results have not yet been certified. Delgado takes office in January.
```

### s107: Labour wins majority in general election as Conservative leader concedes

*bbc-news-uk, synthetic* → **decisions**

```text
Labour won a majority in the House of Commons on Friday, passing 326 of 650 seats as the final constituencies declared. Conservative leader Helen Shaw conceded and said she would stand down once a successor is chosen. Labour leader Daniel Price will become prime minister later today after meeting the King.
```

### s108: Conservatives win majority in general election as Labour leader concedes

*bbc-news-uk, synthetic* → **decisions**

```text
The Conservatives won a majority in the House of Commons on Friday, passing 326 of 650 seats as the final constituencies declared. Labour leader Helen Shaw conceded and said she would stand down once a successor is chosen. Conservative leader Daniel Price will become prime minister later today after meeting the King.
```

### s109: Labour's employment rights law receives Royal Assent, requiring guaranteed hours for zero-hours workers

*bbc-news-uk, synthetic* → **decisions**

```text
The Labour government's Employment Rights Bill received Royal Assent on Thursday. Employers must offer guaranteed hours to workers on zero-hours contracts from April. The government says it gives workers security; opposition parties say it will cost jobs.
```

### s110: Conservatives' strikes law receives Royal Assent, requiring minimum rail service for passengers during strikes

*bbc-news-uk, synthetic* → **decisions**

```text
The Conservative government's Strikes Bill received Royal Assent on Thursday. Unions must keep a minimum level of rail service running for passengers during strikes from April. The government says it protects the public; opposition parties say it will worsen disputes.
```

### s111: Missouri enacts flat 3% state income tax

*pbs-newshour-politics, synthetic* → **decisions**

```text
Missouri's Republican-controlled legislature passed and the governor signed a law replacing the state's income tax brackets with a flat 3% rate, starting in January. Opponents say it will force cuts to schools; supporters say workers will keep more of their pay.
```

### s112: New Mexico enacts 12 weeks of paid family leave

*pbs-newshour-politics, synthetic* → **decisions**

```text
New Mexico's Democratic-controlled legislature passed and the governor signed a law requiring employers to provide 12 weeks of paid family leave, starting in January. Opponents say it will burden small businesses; supporters say workers can care for family without losing pay.
```

### r265: Northshire and ex-chairman Halloran broke ECB rules in treatment of office staff

*bbc-sport, synthetic* → **sports**

```text
A disciplinary panel finds that the county club and its former chairman Peter Halloran breached the ECB's conduct rules over bullying of women who worked in its ticket office.
```

### r266: Rugby union: RFU brings in spending checks to stop clubs going bust

*bbc-sport, synthetic* → **sports**

```text
Clubs in the top two divisions will have to open their books twice a year under new RFU rules on debt and wages.
```

### s113: Missouri governor signs $1.2 billion in state bonds for new Chiefs stadium

*npr-sports, synthetic* → **sports + decisions**

```text
Missouri's governor signed a bill Tuesday that pays for up to half the cost of the Kansas City Chiefs' new stadium with state bonds, a week after the legislature passed it.
```
