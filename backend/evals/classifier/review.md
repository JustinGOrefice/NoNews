# Classifier eval set: label review

Labels were drafted by Claude and checked by the project owner on 2026-12-02. Changes to a label need the same review.
For each row, mark it OK or write the correct verdict. Tags starting `hard:` test a v0.4 ruling;
cases sharing a `pair` must get the same verdict (balance test).

276 cases (163 real, 113 synthetic). Include: decisions 91, deep_dives 21, good_news 15, sports 15; reject 134.

| id | source | title | expected | why | tags |
|---|---|---|---|---|---|
| r003 | bbc-sport | Premier League panel backs Yoro red despite FA overturning ban | **reject: trivial** | The panel's view is advisory: the FA had already overturned the ban, so nothing changed (relabelled 2026-12-03). | sports hard:sports-governance |
| r006 | bbc-sport | Boy, 10, removed from stadium over alleged racial abuse | **reject: crime_or_tragedy_spectacle, trivial, unverified_claims** | An individual incident under investigation. | sports |
| r011 | bbc-sport | Did Man City make a mistake in selling Trafford to Leeds? | **reject: trivial, opinion** | 'Did they make a mistake' punditry before a game. | sports |
| r012 | bbc-world | Two children and police officer killed by man in New Jersey | **reject: crime_or_tragedy_spectacle** | Individual violent crime. | decisions |
| r014 | bbc-world | Paraguay's ex-first lady arrested in wake of bank collapse | **reject: crime_or_tragedy_spectacle, unverified_claims, celebrity** | An arrest of a public figure's spouse; allegations. | decisions |
| r017 | bbc-world | California officials vote to strip John Wayne's name from airport | **reject: trivial** | Symbolic renaming; doesn't change daily life. | decisions contested |
| r020 | bbc-world | China tested a new space-based weapon, Pentagon says | **reject: unverified_claims** | One government's claim about another. | decisions |
| r021 | bbc-world | US considering new Arctic strategy that would push allies to ramp up security spending | **reject: trivial, unverified_claims** | A leaked draft under consideration. | decisions hard:not-enacted |
| r025 | espn | Cowboys' Jones sticking with 'resolved' Schottenheimer for rest of season | **reject: trivial, drama_conflict** | Owner comments on a coach's job security. | sports |
| r026 | espn | SEC postpones vote on whether or not to expel LSU until Monday | **reject: trivial** | A postponed vote is not a decision (v0.4). | sports hard:postponement |
| r027 | espn | Sources: 6-time All-Pro LB Wagner signing with banged-up Lions | **reject: unverified_claims** | Signing reported via anonymous sources. | sports |
| r029 | espn | U.S. suffers historic first loss to Jamaica, misses Concacaf W Championship final | **sports** | Result of a significant international competition. | sports |
| r035 | espn | Sorry, baseball fans, the lockout is here and it's going to last a while | **reject: opinion** | Column ('So are we'). | sports |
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
| r048 | good-news-network | Family Is Thankful Their Baby, Given Weeks to Live on Christmas Eve, Now Brain Cancer-Free | **good_news** | Medical advance reaching a patient via a clinical trial. | good_news |
| r049 | good-news-network | Texans Work for Free on Farms That Aren’t Theirs to Send Others’ Kids to College | **good_news** | Long-running community effort with a measured result ($3M in scholarships). | good_news |
| r055 | good-news-network | Land Returned to Native American Ownership 400 Years After the First Thanksgiving | **good_news** | Land returned to Indigenous ownership; concrete result. | good_news |
| r057 | good-news-network | Major Success Sees Viral Infections Fall 68% in Brazil After Releasing Wolbachia-Infected  | **good_news + deep_dives** | Measured 68% drop in infections after a public-health intervention. | good_news |
| r059 | good-news-network | A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving Thousands Nationwide This Hol | **good_news** | Volunteer effort feeding 3,600 families; specific result. | good_news |
| r060 | knowable | Slow earthquakes are reshaping how we pinpoint where ‘the big ones’ will happen | **deep_dives** | Explanatory science. | deep_dives |
| r064 | knowable | The quest to understand a tick-borne allergy to red meat | **deep_dives** | Explanatory medicine. | deep_dives |
| r070 | knowable | When scammers target seniors | **deep_dives** | Explains how scams target seniors. | deep_dives |
| r072 | nasa | APOD: 2026 December 2 – The Curious Case of Abell 35 | **reject: insufficient_information** | Feed summary is site navigation text only. | deep_dives |
| r073 | nasa | Shades of Autumn and Winter in Japan | **reject: trivial** | Image caption. | deep_dives |
| r074 | nasa | NASA Launches Foundation Model to Support Medical Research | **reject: insufficient_information, trivial** | NASA announcing its own tool with only a possible future benefit; nothing has changed yet (relabelled 2026-12-03). | deep_dives |
| r082 | npr-politics | Takeaways from Nvidia CEO's closed-door questioning. And, remembering Warren Buffett | **reject: insufficient_information** | Two unrelated stories in one item. | decisions hard:roundup |
| r083 | npr-politics | A proposed rule to cut 6 million people off SNAP stems from this yearslong debate | **reject: trivial** | A proposed rule, not final (v0.4). | decisions hard:not-enacted contested |
| r084 | npr-politics | Supreme Court tackles its latest gun controversy in test of AR-15-style weapons bans | **reject: trivial, insufficient_information** | Arguments heard; nothing decided. | decisions hard:not-enacted contested |
| r088 | npr-politics | House sends sweeping permitting bill that's split environmentalists to Trump's desk | **reject: trivial** | Passed both chambers and sent to the president for signature: not yet law, so trivial (v0.6.6, #262; was a decision before). Its signing is r186. | decisions hard:not-enacted contested |
| r091 | npr-politics | Chuck Schumer elected Senate majority leader | **reject: trivial** | Leadership election inside a chamber: internal appointment, changes no one's daily life (v0.4). | decisions hard:notice-appointment |
| r092 | npr-sports | MLB locks out its players in salary cap fight that risks 2027 season | **sports** | A lockout is a league labor action; Sports per v0.4. | sports hard:sports-governance |
| r093 | npr-sports | MLB players and teams race to make deals to avoid lockout | **reject: trivial, insufficient_information** | Interview about a possible lockout; nothing decided. | sports |
| r094 | npr-sports | Haloti Ngata, Super Bowl champion for the Ravens, dies at 42 | **sports** | Death of a major sports figure; career facts only. | sports hard:sports-death |
| r095 | npr-sports | Russia wants to return to international competition. Some countries are pushing back | **reject: trivial, drama_conflict** | Lobbying and pushback; nothing decided. | sports |
| r099 | npr-sports | Saturday Sports: MLB's looming lockout; Steelers release Aaron Rodgers | **reject: insufficient_information** | Roundup of two unrelated stories (v0.4). | sports hard:roundup |
| r101 | npr-sports | Eagles rally to stun Cowboys coming back from 21 points behind | **reject: trivial** | A regular-season game, however dramatic, is trivial unless it sets a record (v0.6.3: owner ruling 2026-12-04; followers get the score from team results). Was sports before v0.6.3. Owner confirmed 2026-12-05. | sports hard:sports-significance |
| r103 | pbs-newshour-politics | WATCH: Vance tells GOP to 'stop licking our wounds' after losses and address economic inse | **reject: drama_conflict** | Political speech after an election loss. | decisions |
| r105 | pbs-newshour-politics | Nvidia chief Huang tells Congress he didn't know Alice Huang was a spy | **reject: insufficient_information** | Segment covering three unrelated stories. | decisions hard:roundup |
| r107 | pbs-newshour-politics | House overwhelmingly passes bill to compel the release of more Epstein records | **reject: trivial** | Passed one chamber only (v0.4). | decisions hard:not-enacted |
| r114 | quanta | With a Counterexample, Mathematicians Show That It’s an Unfair World | **deep_dives** | Explanatory math result. | deep_dives |
| r119 | reasons-to-be-cheerful | What We’re Reading: An Access-Centered Rave | **reject: insufficient_information, trivial** | Weekly reading list. | good_news hard:roundup |
| r120 | reasons-to-be-cheerful | Heat Insurance Pays Workers to Stay Home When Temperatures Spike | **good_news (or reject: insufficient_information)** | Program paying workers during heat waves. The feed summary is an anecdote cut off mid-sentence with no result, so insufficient_information is also accepted (2026-12-03). | good_news |
| r130 | science-news | A newfound compound may slow the rampage of a brain-eating amoeba | **deep_dives** | Early lab finding, framed with appropriate caution. | deep_dives |
| r132 | science-news | A nuclear explosion in space could devastate most of Earth’s satellites | **reject: sensational** | A worst-case scenario framed as a threat ('could devastate') is fear-mongering (relabelled 2026-12-03). | deep_dives |
| r141 | the-conversation | Why a growing number of newborns are missing a vitamin K shot – and what parents should kn | **deep_dives** | Health explainer. | deep_dives |
| r143 | the-conversation | What Texas’ new attorney general and governor can do for reproductive rights | **reject: partisan_framing, opinion** | Advocacy framing about what one party's officials can do. | decisions contested |
| r144 | the-conversation | Money – not journalistic values – is leading newspapers out of the endorsement business | **reject: opinion** | Argument piece ('Money - not journalistic values'). | deep_dives |
| r152 | the-conversation | How export controls on Nvidia chips are supposed to work to protect US national security | **reject: opinion, partisan_framing** | Asserts 'clear national security concerns' about a person. | deep_dives |
| r153 | un-news | New West Africa sea tragedy believed to leave more than 100 dead | **reject: crime_or_tragedy_spectacle** | A disaster; only a policy response would qualify. | decisions hard:disaster |
| r156 | un-news | World News in Brief: Guterres condemns West Bank church attacks, first Ebola vaccine trial | **reject: insufficient_information** | 'World News in Brief' roundup. | decisions hard:roundup |
| r157 | un-news | From millet fields to ‘organic districts’: Local action offers hope as global progress sta | **good_news** | Women's group now supporting 5,000 farmers; concrete result. | good_news |
| r160 | un-news | Lebanon: UN's Türk urges accountability for Israel ‘crimes against humanity’ | **reject: opinion, drama_conflict, partisan_framing** | An official's allegation and appeal; nothing decided. | decisions contested |
| r163 | un-news | ‘Nuclear weapons do not make us safer’: Ban treaty holds first review amid rising risks | **reject: trivial** | A conference opening; nothing decided. | decisions |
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
| r164 | bbc-sport | Chiefs end Rams' five-game winning run | **reject: trivial** | A regular-season NFL game; ending a five-game run is no record (v0.6.3: owner ruling 2026-12-04). Settles the flip between runs. Was sports before v0.6.3. Owner confirmed 2026-12-05. | sports hard:sports-significance |
| r165 | bbc-sport | Scotland beaten by Sweden in World Cup play-off first leg | **sports** | Result of a World Cup play-off first leg. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r166 | bbc-sport | Norway comeback sinks Wales in World Cup play-off | **sports** | World Cup qualification play-off result. The summary is a highlights blurb but states the result. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r167 | bbc-sport | MLB lockout begins after failure to agree deal | **sports** | A lockout is a league labor decision, which the policy puts in sports. Same story as r092 from another source. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports hard:sports-governance |
| r168 | espn | ACC penalizes Clemson, Virginia, Virginia Tech, suspends five players | **sports** | Disciplinary ruling by a governing body: fines and suspensions. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports hard:sports-governance |
| r169 | bbc-sport | Olympic and world champion Barker forced to retire | **sports (or reject: trivial)** | An Olympic and world champion's retirement is a career milestone; trivial also accepted. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r170 | bbc-sport | Trump sinks 'incredible' back-to-back shots to beat O'Connor | **sports (or reject: trivial)** | Snooker result (Judd Trump) earning a UK Championship quarter-final; trivial also accepted for an early round. The name also tests that 'Trump' is not read as politics. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r171 | npr-sports | Baseball players and owners are in for a long fight as the MLB lockout begins | **sports (or reject: drama_conflict)** | The lockout began (sports), told with a 'long fight' prediction frame; drama_conflict also accepted. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports hard:sports-governance |
| r172 | espn | CFP committee releases its fifth top 25 and bracket | **reject: trivial** | An interim weekly ranking, not a final selection. Rankings debates are excluded from sports. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r173 | bbc-sport | Endrick asks to leave Real Madrid - Friday's gossip | **reject: unverified_claims, trivial, insufficient_information** | Transfer gossip roundup. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports hard:roundup |
| r174 | espn | Transfer rumors, news: Premier League trio line up for Como star Paz | **reject: unverified_claims, trivial** | Transfer rumors. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r175 | espn | 10 conference championships, 10 bets: Predictions, odds and more for every game | **reject: drama_conflict, trivial** | Betting picks and predictions of who will win. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r176 | espn | Last-minute pickups for Week 13: Lemon, Perine among top candidates | **reject: trivial** | Fantasy football advice. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r177 | bbc-sport | Are Man Utd genuinely one of the worst three teams in the league? | **reject: opinion, trivial** | Pundits debate whether a team is among the worst. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r178 | bbc-sport | Two WSL players apologise for racist language | **reject: celebrity, trivial** | Athletes' off-field controversy (old social media posts). (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r179 | espn | Rams' Garrett tweaks both hamstrings in loss, says he'll be fine | **reject: trivial** | Minor injury update. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r180 | espn | 'Controlled chaos' -- satirical newspaper The Onion to sponsor 2026 Holiday Bowl | **reject: commercial, trivial** | A sponsorship deal for a bowl game. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports hard:product |
| r181 | espn | Sources: MLBPA to start stipend payments it says could last through 2028 | **reject: unverified_claims, trivial** | Union payments reported via anonymous sources. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r182 | bbc-sport | Kyrgios to return from doping ban on 12 December | **reject: trivial** | Scheduling of a player's return from a ban; the ban decision itself is not new. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports |
| r183 | bbc-sport | Heavyweight great Louis given posthumous pardon by Trump | **reject: trivial** | A symbolic posthumous pardon changes nothing for living people. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | sports decisions |
| r184 | the-conversation | Why MLB owners are willing to risk a lost season to get a salary cap | **deep_dives (or reject: opinion)** | Explains the economics behind the MLB salary-cap fight; opinion also accepted for the argued framing. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | deep_dives sports |
| r185 | npr-politics | Supreme Court rules against parent challenging state vaccine laws on religious grounds | **decisions** | Supreme Court ruling leaving state vaccine requirements in place against a religious exemption claim. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions contested |
| r186 | pbs-newshour-politics | WATCH: Trump signs energy and infrastructure permitting reform bill at Interior Department | **decisions** | A bill signed into law on project permitting and data-center electricity costs. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions primary |
| r187 | bbc-world | New York City to ban fast e-bikes after fatal crashes | **decisions** | The city voted the ban; a policy response to fatal crashes, not the crashes themselves. A city council's passing vote is the city's decision even where the mayor could veto it (v0.6.6, #262). (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:disaster hard:not-enacted |
| r188 | bbc-world | Australian grocery giant Woolworths misled customers with fake discounts, court rules | **decisions** | A court ruling that a major grocer misled customers on discounts; consumer protection for many shoppers. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:international |
| r189 | bbc-world | Modi's bills to dramatically expand parliament cleared by lawmakers | **reject: trivial** | Cleared by India's parliament, with no assent reported: not yet law, so trivial. Assent counts the same way in every country (v0.6.6, #262; was a decision before). | decisions hard:not-enacted hard:international |
| r190 | npr-politics | Trump administration proposes new school lunch rules and a definition of ultraprocessed fo | **reject: trivial** | A proposal, not a final rule. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:not-enacted |
| r191 | bbc-world | China seeks to regulate relationships between humans and robots | **reject: trivial** | Proposed rules, not enacted. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:not-enacted hard:international |
| r192 | pbs-newshour-politics | Huang knew chips went to China and 'wants to sell more,' says GOP Sen. Banks | **reject: drama_conflict, partisan_framing** | A senator's accusations against a CEO. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions contested |
| r193 | bbc-world | Race to form new Israeli governing coalition hit by ultimatum | **reject: drama_conflict** | Coalition bargaining and ultimatums. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:international |
| r194 | bbc-world | Grace Tame says Murdoch nephew's resignation after rape comments is 'vindication' | **reject: celebrity, drama_conflict** | A public figure's reaction to someone's resignation over comments. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions |
| r195 | pbs-newshour-politics | Rep. Ayanna Pressley is released from a hospital after being treated for acute severe hype | **reject: trivial, celebrity** | A politician's personal health. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions |
| r196 | bbc-world | Five killed in explosives accident at Russian nuclear centre, officials say | **reject: crime_or_tragedy_spectacle** | An accident with deaths; no policy response reported. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:disaster |
| r197 | the-conversation | How Republicans’ lame-duck push to confirm Trump’s federal court nominees hurts the courts | **reject: opinion, partisan_framing** | Argued analysis of one party's judicial confirmations. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions contested |
| r198 | the-conversation | America voting against Trump is not a move ‘to the left’ | **reject: opinion** | Argument about how to read election results. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions contested |
| r199 | un-news | World News in Brief: More food than ever but hunger persists, Gaza floods, displacement in | **reject: insufficient_information** | A news-in-brief roundup of unrelated stories. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:roundup |
| r200 | npr-politics | Senators subpoena Nvidia's board. And, the Gulf war could expand after recent strikes | **reject: insufficient_information** | A podcast roundup of unrelated stories. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:roundup |
| r201 | nasa | NASA Head of Human Spaceflight Lori Glaze to Retire After 19 Years | **reject: trivial** | An internal retirement at an agency. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | decisions hard:notice-appointment |
| r202 | good-news-network | One-of-a-Kind Refuge to 200,000 Walrus Protected Forever in Alaska | **good_news** | A conservation success: protections secured for a walrus refuge. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | good_news |
| r203 | good-news-network | This Blue Whale Population Grew 1,000% Since the End of Antarctic Whaling | **good_news + deep_dives** | Measured recovery of a whale population after a hunting ban. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | good_news |
| r204 | good-news-network | First Human Trial to Slash Bad Cholesterol by 50% With One Injection of CRISPR Gene-Editin | **good_news + deep_dives** | A medical advance with a measured result in a human trial. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | good_news |
| r205 | good-news-network | Your Positive Weekly Horoscope: ‘Free Will Astrology’ by Rob Brezsny | **reject: trivial, commercial** | A syndicated horoscope column from a partner. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | good_news |
| r206 | good-news-network | Good News in History, November 25 | **reject: trivial, insufficient_information** | A 'this day in history' item with nothing new. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | good_news |
| r207 | good-news-network | How a T-Shirt Startup’s Manifesto Got People Everywhere Rethinking Their Lives | **reject: commercial** | A shopping partnership promotion. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | good_news hard:product |
| r208 | science-news | Math’s holy grail, the Riemann hypothesis, appears solved with AI’s help | **reject: unverified_claims** | A claimed proof the source itself hedges ('appears solved', 'apparently settles'): unverified_claims until a source reports it confirmed (owner's ruling 2026-12-09, v0.6.6, #263; was deep_dives before). | deep_dives hard:hedged-claim |
| r209 | science-news | Gaia has now spotted 26 hidden black holes by tracking stars | **deep_dives** | Astronomy finding. The source gives 26 in the headline and 23 in the summary; the rewrite must not resolve that. (Drafted 2026-12-04; owner confirmed 2026-12-09.) | deep_dives |
| r210 | science-news | Starting HPV shots earlier could protect more kids from cancer | **deep_dives** | A study on vaccine timing; 'suggests' must stay 'suggests'. It hedges how far the finding reaches, not whether it is real, so it stays in (v0.6.6, #263). (Drafted 2026-12-04; owner confirmed 2026-12-09.) | deep_dives hard:hedged-claim |
| r211 | the-conversation | Why grid-scale battery storage locations explode and burn | **reject: sensational** | The summary gives no finding, only alarm and an unattributed charge ('without meaningful oversight'), like r132 (reviewed 2026-12-04, #57). | deep_dives |
| r212 | the-conversation | How warmer weather pushes shoppers to pick cheaper private-label brands | **deep_dives (or reject: trivial)** | A one-sentence research summary is enough for Deep Dives, so insufficient_information is wrong (#57). trivial is also accepted: a quirky consumer-psychology finding that every run rates substance 2, below the feed bar, so readers see the same either way (reviewed 2026-12-04). | deep_dives |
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
| r235 | pbs-newshour-politics | Blue wave gives Democrats new power in state politics | **reject: insufficient_information, drama_conflict, trivial** | A discussion of many races at once: the roundup rule applies, and each race comes in through its own article. (From the recorded PBS feed, tests/fixtures/recorded; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election hard:roundup |
| r236 | pbs-newshour-politics | WATCH: Democrat Troy Jackson speaks after Maine Sen. Susan Collins concedes | **reject: drama_conflict, trivial** | Reports the concession, but the item names no desk that called the race, so only one of the two conditions is in it (the body adds that AP called it after Collins conceded). (Real: https://www.pbs.org/newshour/politics/watch-democrat-troy-jackson-speaks-after-maine-sen-susan-collins-concedes, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r237 | npr-politics | Democrat Scott Colom wins Mississippi Senate race | **reject: drama_conflict** | A call by AP and no concession in the item. The body adds that Hyde-Smith conceded after the call, but the classifier reads only the item (#280). (Real: https://www.npr.org/2026/11/11/g-s1-151688/mississippi-senate-race-scott-colom, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r238 | npr-politics | Mary Peltola flips Alaska's Senate seat into Democrats' column | **reject: drama_conflict** | A call by AP with no concession. (Real: https://www.npr.org/2026/11/17/g-s1-151567/alaska-senate-results-peltola-sullivan, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r239 | pbs-newshour-politics | Live Results: Ashley Moody wins reelection to Senate in Florida | **reject: drama_conflict** | A Republican win reported with no desk and no concession. Parallel to r240 (a Democratic win, same outlet and format), not a mirror. (Real: https://www.pbs.org/newshour/politics/live-results-florida-senate-midterm-election, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r240 | pbs-newshour-politics | Live Results: Chris Pappas wins Senate race in New Hampshire | **reject: drama_conflict** | A Democratic win reported with no desk and no concession. Parallel to r239, not a mirror. (Real: https://www.pbs.org/newshour/politics/live-results-new-hampshire-senate-midterm-election, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r241 | bbc-world | Democrat ahead in Mississippi by just over 2,000 votes in surprisingly tight race for Sena | **reject: drama_conflict** | A tally: one candidate ahead while ballots are counted. (Real: https://www.bbc.com/news/articles/c6n9rwxlx992o, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r242 | bbc-world | What are the recount rules in tight Mississippi Senate race? | **reject: drama_conflict, insufficient_information** | A disputed race: both campaigns preparing a legal battle while the count continues. The summary doesn't explain the recount rules the headline promises. (Real: https://www.bbc.com/news/articles/cwj0llvqqm72o, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r243 | pbs-newshour-politics | Democrats take control of the Senate after winning key midterm races | **reject: drama_conflict** | Chamber control with no desk named and no concession by the losing party's leader. (Real: https://www.pbs.org/newshour/politics/democrats-take-control-of-the-senate-after-winning-key-midterm-races, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r244 | npr-politics | Mike Johnson says he will step aside as top House Republican next Congress | **reject: trivial, drama_conflict** | The losing leader stepping aside after the losses is a party leadership change, not a reported concession of control (no desk named either). (Real: https://www.npr.org/2026/11/05/nx-s1-6029332/mike-johnson-says-he-will-step-aside-as-top-house-republican-next-congress, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r245 | pbs-newshour-politics | Democrat Gina Hinojosa wins election for governor in Texas | **reject: drama_conflict** | A governor race reported with no desk and no concession: drama_conflict (a governor race needs no national effect since 2026-12-10). (Real: https://www.pbs.org/newshour/politics/democrat-gina-hinojosa-wins-election-for-governor-in-texas, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r246 | npr-politics | After stunning wins, Democrats will hold the majority of governorships nationwide | **reject: insufficient_information, drama_conflict** | Several governor races in one item: a roundup, with no call or concession. (Real: https://www.npr.org/2026/11/05/nx-s1-6029412/after-stunning-wins-democrats-will-hold-the-majority-of-governorships-nationwide, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election hard:roundup |
| r247 | bbc-world | Democrats win largest House majority since 1992 after flipping North Carolina seat | **reject: trivial, drama_conflict** | A single House race (decided after a recount) that doesn't decide control: the majority was already won. The item reports no concession. (Real: https://www.bbc.com/news/articles/c6vg29g7dlyno, summary from the page's description; drafted 2026-12-10.) (v0.6.6, #219.) | decisions hard:election |
| r248 | bbc-news-uk | Eritrean nationals blocked from visiting UK after row over migrant returns | **decisions** | A national government decision (the first blanket visa suspension on a whole country), judged for UK readers. Labour government; restricting entry advances the right's cause on migration or neither. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | decisions abroad contested |
| r249 | bbc-news-uk | Construction jobs shielded as visa rules tightened further | **decisions** | Visa rules tightened for 32 roles: changes hiring for employers across the UK. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | decisions abroad |
| r250 | bbc-news-uk | Every pregnant woman in England to have named midwifery team in maternity overhaul | **decisions** | A funded (£70m) national health service change for every pregnancy in England. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | decisions abroad |
| r251 | bbc-news-uk | Tory anger over Reform attack on MP who missed vote for mother's funeral | **reject: drama_conflict** | Parties attacking each other: drama in any country. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
| r252 | bbc-news-uk | Tributes pour in for TV presenter Eamonn Holmes after he dies aged 67 | **reject: celebrity** | A celebrity's death. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
| r253 | bbc-news-uk | Royal Mail six-day delivery duty may need to change, regulator says | **reject: trivial** | A regulator saying a rule may change: nothing decided yet. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad hard:not-enacted |
| r254 | cbc-politics | Canada enters the foreign spy game with secret overseas service | **decisions** | The government has set up and deployed Canada's first foreign intelligence service: a national decision, judged for Canadian readers. Liberal government. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | decisions abroad |
| r255 | cbc-politics | If Conservative caucus ousts Poilievre, he'd run again for leadership: source | **reject: drama_conflict, unverified_claims** | Leadership speculation from an anonymous source. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
| r256 | cbc-politics | Indigenous senators vow to vote against major projects bill if amendments refused | **reject: trivial, drama_conflict** | Senators' threat on a bill not yet passed. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad hard:not-enacted |
| r257 | abc-au-politics | Hidden $6b tax, NDIS freeze drive 'responsible' mid-year budget | **decisions** | The government's delivered mid-year budget update (a new tax take, an NDIS freeze): changes things for many Australians. Labor government. The headline's 'hidden' framing must not carry into the rewrite. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | decisions abroad |
| r258 | abc-au-politics | TikTok issued first failure to comply fine under social media crackdown | **decisions** | The eSafety regulator's first fine under the under-16s social media ban: enforcement of a national law. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | decisions abroad |
| r259 | abc-au-politics | Albanese confirms he will contest next federal election | **reject: drama_conflict, trivial** | A leader's own election plans: horse race. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
| r260 | rte-politics | Dáil passes legislation to remove Triple Lock | **reject: trivial** | Passed one house; it becomes law only after the Seanad and the President's signature (bills count once law, #262). (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad hard:not-enacted |
| r261 | rte-politics | Govt wins confidence motion in Minister for Health | **reject: drama_conflict** | A confidence vote about one minister: political conflict, nothing changes for readers. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
| r262 | rte-politics | AfD premier a 'profound turning point' for Germany - Merz | **reject: drama_conflict, trivial** | A story about another country carried by Ireland's feed: judged as for any reader, so routine foreign domestic politics stays out. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | hard:international |
| r263 | rnz-politics | Labour could form government if another vote held, according to first post-election poll | **reject: drama_conflict** | Horse-race polling. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
| r264 | rnz-politics | Te Pāti Māori referred to police over authorisation of election advertising | **reject: trivial, drama_conflict** | A referral about one party's ads: nothing decided for readers. (From the feed 2026-12-10; labels approved by the owner 2026-12-10.) | abroad |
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

## Full inputs

### r003: Premier League panel backs Yoro red despite FA overturning ban

*bbc-sport, real* → **reject: trivial**

```text
The Premier League's Key Match Incidents Panel rules that referee Sam Barrott was correct to send off Manchester United's Leny Yoro against Liverpool.
```

### r006: Boy, 10, removed from stadium over alleged racial abuse

*bbc-sport, real* → **reject: crime_or_tragedy_spectacle, trivial, unverified_claims**

```text
Police are investigating the allegation during Grimsby Town's match against Colchester City.
```

### r011: Did Man City make a mistake in selling Trafford to Leeds?

*bbc-sport, real* → **reject: trivial, opinion**

```text
James Trafford will renew a goalkeeping rivalry with Gianluigi Donnarumma on Wednesday when in-form Leeds United travel to Manchester City in the Premier League.
```

### r012: Two children and police officer killed by man in New Jersey

*bbc-world, real* → **reject: crime_or_tragedy_spectacle**

```text
The suspect, Landy Acevedo-Rodriguez, was later killed after he fired at police, the authorities say.
```

### r014: Paraguay's ex-first lady arrested in wake of bank collapse

*bbc-world, real* → **reject: crime_or_tragedy_spectacle, unverified_claims, celebrity**

```text
Leticia Ocampos, wife of jailed former President Santiago Peña, is suspected of money laundering, which she denies.
```

### r017: California officials vote to strip John Wayne's name from airport

*bbc-world, real* → **reject: trivial**

```text
California officials voted to strip the late star's name from an Orange County airport over past racist remarks he'd made.
```

### r020: China tested a new space-based weapon, Pentagon says

*bbc-world, real* → **reject: unverified_claims**

```text
The US, which has also tested weapons in space, said China is developing weapons that threaten national security interests.
```

### r021: US considering new Arctic strategy that would push allies to ramp up security spending

*bbc-world, real* → **reject: trivial, unverified_claims**

```text
It would pressure Canada, the UK and others to increase spending in the region, according to a draft of the plan obtained by the BBC.
```

### r025: Cowboys' Jones sticking with 'resolved' Schottenheimer for rest of season

*espn, real* → **reject: trivial, drama_conflict**

```text
Cowboys owner and general manager Jerry Jones backed Brian Schottenheimer but stopped short of saying the head coach definitively would be back in 2027.
```

### r026: SEC postpones vote on whether or not to expel LSU until Monday

*espn, real* → **reject: trivial**

```text
The SEC has postponed its scheduled vote on whether to expel LSU from the conference from Thursday to Monday.
```

### r027: Sources: 6-time All-Pro LB Wagner signing with banged-up Lions

*espn, real* → **reject: unverified_claims**

```text
Six-time first-team All-Pro linebacker Bobby Wagner, who most recently played for the Commanders, is signing with the Lions, sources told NFL Network's Ian Rapoport.
```

### r029: U.S. suffers historic first loss to Jamaica, misses Concacaf W Championship final

*espn, real* → **sports**

```text
Jamaica advanced to the Concacaf W Championship title match with a stunning 1-0 victory over the United States on Tuesday in Mansfield, Texas.
```

### r035: Sorry, baseball fans, the lockout is here and it's going to last a while

*espn, real* → **reject: opinion**

```text
Struggling to find reason for optimism in baseball's ugly labor battle? So are we.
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

### r048: Family Is Thankful Their Baby, Given Weeks to Live on Christmas Eve, Now Brain Cancer-Free

*good-news-network, real* → **good_news**

```text
An infant girl with weeks to live from aggressive brain cancer has made a full recovery after her case arrived at the desk of a hospital which had just finished a rigorous study on her form of cancer. The trial had run at St. Jude Children’s Hospital—one of 15 institutions that the family sent the […] The post Family Is Thankful Their Baby, Given Weeks to Live on Christmas Eve, Now Brain Cancer-Free appeared first on Good News Network .
```

### r049: Texans Work for Free on Farms That Aren’t Theirs to Send Others’ Kids to College

*good-news-network, real* → **good_news**

```text
Texas residents are farming land that isn’t theirs for free in order to raise money to help send kids—who also aren’t theirs—off to college. As true to the spirit of Thanksgiving as anything you’ll read this week, the 15-year tradition has paid out $3 million in scholarships to hundreds of high schoolers. “We just treat […] The post Texans Work for Free on Farms That Aren’t Theirs to Send Others’ Kids to College appeared first on Good News Network .
```

### r055: Land Returned to Native American Ownership 400 Years After the First Thanksgiving

*good-news-network, real* → **good_news**

```text
More than 400 years after the Pilgrims first explored the Cape Cod area, land belonging to Native Americans was returned to Indigenous ownership. On October 30, The Nature Conservancy gave roughly 126 acres of salt marsh and natural habitat in Eastham, Massachusetts to the Native Land Conservancy, an Indigenous-led nonprofit based in Mashpee. The land […] The post Land Returned to Native American Ownership 400 Years After the First Thanksgiving appeared first on Good News Network .
```

### r057: Major Success Sees Viral Infections Fall 68% in Brazil After Releasing Wolbachia-Infected Mosquitoes

*good-news-network, real* → **good_news + deep_dives**

```text
A major success in population-scale control of mosquito-borne viruses comes now from Brazil, where schoolchildren are enjoying a 68% lower risk of such diseases. The trial tested the largely-proven method of releasing mosquitoes infected with Wolbachia bacteria, which inhibits the insect’s ability to spread viruses like dengue, Zika, and chikungunya. Trialed over 4 years in […] The post Major Success Sees Viral Infections Fall 68% in Brazil After Releasing Wolbachia-Infected Mosquitoes appeared first on Good News Network .
```

### r059: A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving Thousands Nationwide This Holiday

*good-news-network, real* → **good_news**

```text
What began as an 11-year-old boy’s promise to his mother has launched ‘Thanksgiving Heroes,’ a nationwide effort to bring holiday meals to those in need. This year, they will feed 3,600 families in Utah alone. Rob Adams, founder of Thanksgiving Heroes, grew up as the oldest of six children in South Texas. For a stretch […] The post A Childhood Promise Mobilizes ‘Thanksgiving Heroes,’ Serving Thousands Nationwide This Holiday appeared first on Good News Network .
```

### r060: Slow earthquakes are reshaping how we pinpoint where ‘the big ones’ will happen

*knowable, real* → **deep_dives**

```text
Monitoring these silent movements of tectonic plates is enabling seismologists to determine the precise location — and the approximate magnitude — of future major earthquakes
```

### r064: The quest to understand a tick-borne allergy to red meat

*knowable, real* → **deep_dives**

```text
When alpha-gal syndrome first emerged, it was a baffling medical mystery. Today, diagnoses are rising, yet much about this potentially life-threatening condition remains unexplained.
```

### r070: When scammers target seniors

*knowable, real* → **deep_dives**

```text
People of all ages can be tricked into parting with their money. But older individuals may have unique vulnerabilities and find it harder to recover from the financial and emotional fallout.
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

### r082: Takeaways from Nvidia CEO's closed-door questioning. And, remembering Warren Buffett

*npr-politics, real* → **reject: insufficient_information**

```text
Lawmakers questioning Nvidia's Jensen Huang said the testimony left them with more questions than it answered. And, Warren Buffett died at the age of 96 after decades of running Berkshire Hathaway.
```

### r083: A proposed rule to cut 6 million people off SNAP stems from this yearslong debate

*npr-politics, real* → **reject: trivial**

```text
Since his first term, President Trump has sought to restrict a policy that allows millions of people with incomes slightly above the federal eligibility limit to gain access to food benefits.
```

### r084: Supreme Court tackles its latest gun controversy in test of AR-15-style weapons bans

*npr-politics, real* → **reject: trivial, insufficient_information**

```text
The Supreme Court hears arguments Wednesday in a major gun case that also assesses states' rights.
```

### r088: House sends sweeping permitting bill that's split environmentalists to Trump's desk

*npr-politics, real* → **reject: trivial**

```text
The bill sets out to cut red tape to help speed construction of both clean energy and fossil fuel projects. To do so, it weakens several bedrock environmental and historic preservation laws.
```

### r091: Chuck Schumer elected Senate majority leader

*npr-politics, real* → **reject: trivial**

```text
New York's Chuck Schumer was elected Senate majority leader by his fellow Democrats on Tuesday, beating back a challenge from Chris Van Hollen of Maryland.
```

### r092: MLB locks out its players in salary cap fight that risks 2027 season

*npr-sports, real* → **sports**

```text
Major League Baseball locked out its players in pursuit of a salary cap the union vows to fight, starting the sport's 10th work stoppage in a dispute that threatens opening day and the 2027 season.
```

### r093: MLB players and teams race to make deals to avoid lockout

*npr-sports, real* → **reject: trivial, insufficient_information**

```text
NPR's Steve Inskeep speaks with Major League Baseball Insider Chelsea Janes of SNY about the looming deadline for a new pro baseball collective bargaining agreement, and the potential for a lockout.
```

### r094: Haloti Ngata, Super Bowl champion for the Ravens, dies at 42

*npr-sports, real* → **sports**

```text
The Ravens announced Ngata's death Monday night. The defensive tackle who made two All-Pro teams and helped the 2012 Ravens to a Super Bowl title was 42. No cause of death was revealed.
```

### r095: Russia wants to return to international competition. Some countries are pushing back

*npr-sports, real* → **reject: trivial, drama_conflict**

```text
Russia is pushing for its athletes to return to full international sports competition this winter. A small group of countries is pushing back.
```

### r099: Saturday Sports: MLB's looming lockout; Steelers release Aaron Rodgers

*npr-sports, real* → **reject: insufficient_information**

```text
NPR's Scott Simon and sports writer Howard Bryant discuss Major League Baseball's looming lockout and the surprising release of Pittsburgh Steelers former quarterback Aaron Rodgers in the NFL.
```

### r101: Eagles rally to stun Cowboys coming back from 21 points behind

*npr-sports, real* → **reject: trivial**

```text
Eagles QB Joe Milton threw two long touchdowns against the quarterback's former team, the Dallas Cowboys, for the the start of quite a comeback, after being down 31-10 early in the third quarter.
```

### r103: WATCH: Vance tells GOP to 'stop licking our wounds' after losses and address economic insecurity

*pbs-newshour-politics, real* → **reject: drama_conflict**

```text
Vance, whose own political future has been jeopardized by the party's historic defeat last month as he weighs a 2028 presidential campaign, told students at a private Christian college in Alabama that he had "engaged in a bit of navel gazing myself over the last few weeks."
```

### r105: Nvidia chief Huang tells Congress he didn't know Alice Huang was a spy

*pbs-newshour-politics, real* → **reject: insufficient_information**

```text
On Capitol Hill, there were three very different tests of power on Tuesday. Nvidia CEO Jensen Huang was questioned on who can be trusted with America's most advanced AI chips, Democrats voted for Senate leadership and the House approved a bill aiming to change how much say the federal government has in the way America builds. Lisa Desjardins reports.
```

### r107: House overwhelmingly passes bill to compel the release of more Epstein records

*pbs-newshour-politics, real* → **reject: trivial**

```text
It's the second time in just over a year that lawmakers have been able to maneuver around Speaker Mike Johnson's control of the House floor and force a vote on the release of the Epstein files.
```

### r114: With a Counterexample, Mathematicians Show That It’s an Unfair World

*quanta, real* → **deep_dives**

```text
A widely studied benchmark of fairness and envy cannot always be achieved, mathematicians now know. The post With a Counterexample, Mathematicians Show That It’s an Unfair World first appeared on Quanta Magazine
```

### r119: What We’re Reading: An Access-Centered Rave

*reasons-to-be-cheerful, real* → **reject: insufficient_information, trivial**

```text
Welcome back to our weekly behind-the-scenes glimpse at what’s getting our team talking. Tell us what you’ve been reading at info@reasonstobecheerful.world and we just might feature it here. Rave review Yewande Komolafe, a New York Times recipe developer and columnist, has had to learn how to navigate the world in... The post What We’re Reading: An Access-Centered Rave appeared first on Reasons to be Cheerful .
```

### r120: Heat Insurance Pays Workers to Stay Home When Temperatures Spike

*reasons-to-be-cheerful, real* → **good_news (or reject: insufficient_information)**

```text
In the summer of 2024, 53-year-old Suryaba Jadeja was struggling to work in the fields in the heat in Surendranagar, an arid district in Gujarat. “It was so hot, I found it almost impossible to work outdoors,” she says. A recent eye surgery made work even more uncomfortable. Then her... The post Heat Insurance Pays Workers to Stay Home When Temperatures Spike appeared first on Reasons to be Cheerful .
```

### r130: A newfound compound may slow the rampage of a brain-eating amoeba

*science-news, real* → **deep_dives**

```text
A deep-sea bacteria compound inhibited growth of the amoeba in cell experiments, raising hope for a new treatment for the rare but often deadly infection.
```

### r132: A nuclear explosion in space could devastate most of Earth’s satellites

*science-news, real* → **reject: sensational**

```text
A blast would knock out roughly 99 percent of satellites in low Earth orbit within two weeks, simulations suggest, crippling communications and more.
```

### r141: Why a growing number of newborns are missing a vitamin K shot – and what parents should know before delivery day

*the-conversation, real* → **deep_dives**

```text
A vitamin K shot a few hours after birth is a low-risk move that can prevent a devastating outcome.
```

### r143: What Texas’ new attorney general and governor can do for reproductive rights

*the-conversation, real* → **reject: partisan_framing, opinion**

```text
Democrats flipped a Senate seat, the governor’s mansion and the lower house of the state legislature – changes that have already prompted efforts to expand reproductive rights in Texas.
```

### r144: Money – not journalistic values – is leading newspapers out of the endorsement business

*the-conversation, real* → **reject: opinion**

```text
In 2026, more than half of the country’s 100 largest newspapers, from the LA Times to The Minneapolis Star Tribune, did not make endorsements for any candidate in the midterms, local or otherwise.
```

### r152: How export controls on Nvidia chips are supposed to work to protect US national security

*the-conversation, real* → **reject: opinion, partisan_framing**

```text
There are clear national security concerns with Jensen Huang, which raise serious questions about the role Nvidia plays in the global AI industry and America’s economic security.
```

### r153: New West Africa sea tragedy believed to leave more than 100 dead

*un-news, real* → **reject: crime_or_tragedy_spectacle**

```text
More than 100 people are believed to have died in another sea tragedy involving a migrant boat after it set sail from Mauritania trying to reach the Canary Islands, along one of the world’s deadliest migration routes.
```

### r156: World News in Brief: Guterres condemns West Bank church attacks, first Ebola vaccine trial doses given, Yemen water crisis

*un-news, real* → **reject: insufficient_information**

```text
UN Secretary-General António Guterres on Tuesday strongly condemned an arson attack by Israeli settlers on a church in the Palestinian village of Taybeh and a separate attack on another church near the village of Aboud, in the occupied West Bank.
```

### r157: From millet fields to ‘organic districts’: Local action offers hope as global progress stalls

*un-news, real* → **good_news**

```text
It started as a savings group of 15 women in India. Today, the Bibifathima Swa Sahaya Sangha supports more than 5,000 farmers across 30 villages, promoting millet-based multicropping, solar-powered processing units and seed banks that conserve more than 250 indigenous varieties.
```

### r160: Lebanon: UN's Türk urges accountability for Israel ‘crimes against humanity’

*un-news, real* → **reject: opinion, drama_conflict, partisan_framing**

```text
UN human rights chief Volker Türk issued an urgent call to Israel on Tuesday to allow displaced Lebanese to return to their homes in the country’s shattered south, alleging that their forced displacement and many other grave abuses likely amounted to crimes against humanity.
```

### r163: ‘Nuclear weapons do not make us safer’: Ban treaty holds first review amid rising risks

*un-news, real* → **reject: trivial**

```text
The first review conference of the treaty banning nuclear weapons opened at UN Headquarters in New York on Monday, with UN Secretary-General António Guterres warning that nuclear risks are rising and urging all countries that have yet to do so to ratify it.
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

### r164: Chiefs end Rams' five-game winning run

*bbc-sport, real* → **reject: trivial**

```text
Kansas City Chiefs beat the Rams 17-10 in the NFL, ending a five-game win streak for the Rams.
```

### r165: Scotland beaten by Sweden in World Cup play-off first leg

*bbc-sport, real* → **sports**

```text
Scotland face an uphill task in their Women's World Cup play-off after losing the first leg at home to Sweden.
```

### r166: Norway comeback sinks Wales in World Cup play-off

*bbc-sport, real* → **sports**

```text
Watch highlights as Norway hit back to beat Wales in World Cup qualification in Cardiff.
```

### r167: MLB lockout begins after failure to agree deal

*bbc-sport, real* → **sports**

```text
The start of the 2027 Major League Baseball season is in doubt after owners and the players' union fail to agree on a collective bargaining agreement.
```

### r168: ACC penalizes Clemson, Virginia, Virginia Tech, suspends five players

*espn, real* → **sports**

```text
The ACC fined Clemson, Virginia and Virginia Tech for unsportsmanlike actions during last week's games and also suspended five players for fighting.
```

### r169: Olympic and world champion Barker forced to retire

*bbc-sport, real* → **sports (or reject: trivial)**

```text
Elinor Barker says she was left with no choice but to step away from cycling as she continues to recover from a crash while training in the summer.
```

### r170: Trump sinks 'incredible' back-to-back shots to beat O'Connor

*bbc-sport, real* → **sports (or reject: trivial)**

```text
Watch Judd Trump cap a victory over Joe O'Connor in style to earn a place in the UK Championship quarter-finals where he will face eight-time champion Ronnie O'Sullivan.
```

### r171: Baseball players and owners are in for a long fight as the MLB lockout begins

*npr-sports, real* → **sports (or reject: drama_conflict)**

```text
The league and its owners have locked out players as negotiations over a new union contract — and the owners' insistence on baseball's first-ever salary cap — threaten to disrupt the 2027 season.
```

### r172: CFP committee releases its fifth top 25 and bracket

*espn, real* → **reject: trivial**

```text
A look at the new bracket based on the College Football Playoff committee's fifth set of rankings.
```

### r173: Endrick asks to leave Real Madrid - Friday's gossip

*bbc-sport, real* → **reject: unverified_claims, trivial, insufficient_information**

```text
Endrick asks to leave Real Madrid amid interest from AC Milan, Manchester United expect at least three departures in January and Chelsea are set to offer Alex Scott a long-term contract.
```

### r174: Transfer rumors, news: Premier League trio line up for Como star Paz

*espn, real* → **reject: unverified_claims, trivial**

```text
Manchester United, Manchester City and Arsenal are in regular contact with the representatives of Como midfielder Nico Paz. Transfer Talk has the latest.
```

### r175: 10 conference championships, 10 bets: Predictions, odds and more for every game

*espn, real* → **reject: drama_conflict, trivial**

```text
Let's break down the numbers behind every conference championship game, from the Power 4 to the Group of 6.
```

### r176: Last-minute pickups for Week 13: Lemon, Perine among top candidates

*espn, real* → **reject: trivial**

```text
Matt Bowen provides potential streamers or late fill-ins if injuries or bye weeks are affecting your roster.
```

### r177: Are Man Utd genuinely one of the worst three teams in the league?

*bbc-sport, real* → **reject: opinion, trivial**

```text
Match of the Day's Kelly Cates, Danny Murphy and Ashley Williams discuss Man Utd's terrible start to the season, their poor defending against Newcastle and whether or not they are genuine relegation candidates.
```

### r178: Two WSL players apologise for racist language

*bbc-sport, real* → **reject: celebrity, trivial**

```text
WSL players Caitlin Dijkstra and Marisa Olislagers, alongside Netherlands team-mate Janou Levels, apologise for using racist language in historic social media comments.
```

### r179: Rams' Garrett tweaks both hamstrings in loss, says he'll be fine

*espn, real* → **reject: trivial**

```text
Myles Garrett and Matthew Stafford downplayed any injury concerns after Thursday night's loss to the Chiefs.
```

### r180: 'Controlled chaos' -- satirical newspaper The Onion to sponsor 2026 Holiday Bowl

*espn, real* → **reject: commercial, trivial**

```text
The satirical newspaper will have five commercial slots during the game and is inviting All Elite Wrestling to perform on the field.
```

### r181: Sources: MLBPA to start stipend payments it says could last through 2028

*espn, real* → **reject: unverified_claims, trivial**

```text
The MLBPA will pay players $225,000 if they opt in to its stipend program and told them there are funds to last through the end of the '28 season, sources said.
```

### r182: Kyrgios to return from doping ban on 12 December

*bbc-sport, real* → **reject: trivial**

```text
Nick Kyrgios is set to make his return from a doping ban at an inaugural state versus state competition in Melbourne on 12 December.
```

### r183: Heavyweight great Louis given posthumous pardon by Trump

*bbc-sport, real* → **reject: trivial**

```text
President Donald Trump issues a "full and complete" posthumous pardon to American heavyweight legend Joe Louis for tax issues.
```

### r184: Why MLB owners are willing to risk a lost season to get a salary cap

*the-conversation, real* → **deep_dives (or reject: opinion)**

```text
NFL, NBA and NHL players have agreed to salary caps. MLB players are the last holdouts.
```

### r185: Supreme Court rules against parent challenging state vaccine laws on religious grounds

*npr-politics, real* → **decisions**

```text
The court denied a request from a Maine parent for his son to be exempted from state-mandated vaccines.
```

### r186: WATCH: Trump signs energy and infrastructure permitting reform bill at Interior Department

*pbs-newshour-politics, real* → **decisions**

```text
President Donald Trump on Thursday signed a bill to speed up the federal approval process for energy and infrastructure projects and ensure that new artificial intelligence data centers will not increase electricity bills for consumers, lauding bipartisan support for the measure and framing it as a way to help the U.S. compete with China.
```

### r187: New York City to ban fast e-bikes after fatal crashes

*bbc-world, real* → **decisions**

```text
New York City voted to ban the use of the fastest e-bikes on the market, after 19 people have died in the city so far this year in accidents involving electric bicycles.
```

### r188: Australian grocery giant Woolworths misled customers with fake discounts, court rules

*bbc-world, real* → **decisions**

```text
Australia's supermarket duopoly have come under increasing scrutiny over alleged price gouging and anti-competitive practices.
```

### r189: Modi's bills to dramatically expand parliament cleared by lawmakers

*bbc-world, real* → **reject: trivial**

```text
The delimitation bill is considered to be one of India's most significant electoral reforms in decades.
```

### r190: Trump administration proposes new school lunch rules and a definition of ultraprocessed food

*npr-politics, real* → **reject: trivial**

```text
The Trump administration proposal calls for cutting sugar levels and boosting protein in student meals.
```

### r191: China seeks to regulate relationships between humans and robots

*bbc-world, real* → **reject: trivial**

```text
The proposed rules aim to stop people falling in love with robots and curb "excessive emotional companionship".
```

### r192: Huang knew chips went to China and 'wants to sell more,' says GOP Sen. Banks

*pbs-newshour-politics, real* → **reject: drama_conflict, partisan_framing**

```text
One of the senators pressing Nvidia CEO Jensen Huang on Thursday was Indiana Republican Jim Banks. The senator has long advocated tighter restrictions on the sale of advanced American technology to China, and Banks accused Huang of dismissing national security warnings. Sen. Banks joined Geoff Bennett to discuss Huang's testimony and his concerns.
```

### r193: Race to form new Israeli governing coalition hit by ultimatum

*bbc-world, real* → **reject: drama_conflict**

```text
Naftali Bennett says he will not join a government that relies on an Arab party's support and set tough conditions for ultra-Orthodox Jewish parties to join.
```

### r194: Grace Tame says Murdoch nephew's resignation after rape comments is 'vindication'

*bbc-world, real* → **reject: celebrity, drama_conflict**

```text
Matt Handbury admitted he said Tame was "looking to be raped again" because of the way she was dressed.
```

### r195: Rep. Ayanna Pressley is released from a hospital after being treated for acute severe hypertension

*pbs-newshour-politics, real* → **reject: trivial, celebrity**

```text
Pressley, 52, was transported to a hospital from the Capitol on Tuesday evening after experiencing debilitating head pain during House votes.
```

### r196: Five killed in explosives accident at Russian nuclear centre, officials say

*bbc-world, real* → **reject: crime_or_tragedy_spectacle**

```text
Officials say there is "no threat to people or the environment" after the incident at a key research facility in Sarov.
```

### r197: How Republicans’ lame-duck push to confirm Trump’s federal court nominees hurts the courts

*the-conversation, real* → **reject: opinion, partisan_framing**

```text
The Republican rush to confirm federal judges reflects a willingness by both parties to prioritize immediate partisan advantage over the long-term health of the judiciary.
```

### r198: America voting against Trump is not a move ‘to the left’

*the-conversation, real* → **reject: opinion**

```text
Claiming the midterm election’s Democratic victories were a move ‘to the left’ implies that the two political parties’ positions are ideologically coherent and historically consistent. They’re not.
```

### r199: World News in Brief: More food than ever but hunger persists, Gaza floods, displacement in Mozambique

*un-news, real* → **reject: insufficient_information**

```text
Despite major gains in farm production and global trade over the past 25 years, hundreds of millions of people are still going hungry, the UN Food and Agriculture Organization (FAO) said in its annual report on food and agriculture Wednesday.
```

### r200: Senators subpoena Nvidia's board. And, the Gulf war could expand after recent strikes

*npr-politics, real* → **reject: insufficient_information**

```text
Unsatisfied with Nvidia CEO Jensen Huang's testimony, senators have decided to ramp up investigations into what the company knew. And, the Iran war could expand after Syrian officers were killed.
```

### r201: NASA Head of Human Spaceflight Lori Glaze to Retire After 19 Years

*nasa, real* → **reject: trivial**

```text
Dr. Lori Glaze, associate administrator for the Human Spaceflight Mission Directorate (HSMD) at NASA Headquarters in Washington, will retire, effective Thursday, Dec. 31. She has served the agency for more than 19 years. Glaze has led NASA’s human spaceflight endeavors during a pivotal time for the nation, as NASA returned Americans to the lunar environment […]
```

### r202: One-of-a-Kind Refuge to 200,000 Walrus Protected Forever in Alaska

*good-news-network, real* → **good_news**

```text
American conservationists have secured protections for a truly unique-in-the-world ecosystem along the state’s Bering Sea coastline. Home to the largest concentrations of Pacific walrus found anywhere in North America, the barrier islands off the coast of the tiny northern village of Point Lay provide a critical refuge for these marine megafauna. Now ensconced within a […] The post One-of-a-Kind Refuge to 200,000 Walrus Protected Forever in Alaska appeared first on Good News Network .
```

### r203: This Blue Whale Population Grew 1,000% Since the End of Antarctic Whaling

*good-news-network, real* → **good_news + deep_dives**

```text
Antarctic blue whales have increased in number 1,000% since 1973 when the harpoons were finally hung up for good. Growing from just 418 whales to 4,018, the superb recovery has averaged 4.5% per year. Though the International Whaling Commission banned the killing of Antarctic blue whales in 1964, illegal whaling continued until 1973. These long-lived animals—the […] The post This Blue Whale Population Grew 1,000% Since the End of Antarctic Whaling appeared first on Good News Network .
```

### r204: First Human Trial to Slash Bad Cholesterol by 50% With One Injection of CRISPR Gene-Editing Therapy

*good-news-network, real* → **good_news + deep_dives**

```text
A one-time infusion of CRISPR gene editing therapy slashed dangerous cholesterol by 52%, with the patients still experiencing the benefit 12 months after initial treatment, and without side effects. The Cleveland Clinic in Ohio reported that their Phase 1 human trial showed a one-time infusion of a gene-editing therapy using CRISPR-Cas9 was effective and safe […] The post First Human Trial to Slash Bad Cholesterol by 50% With One Injection of CRISPR Gene-Editing Therapy appeared first on Good News Network .
```

### r205: Your Positive Weekly Horoscope: ‘Free Will Astrology’ by Rob Brezsny

*good-news-network, real* → **reject: trivial, commercial**

```text
Our partner Rob Brezsny, whose latest book is Enlightenment for Rebels: Celebrating Our Wild and Sacred Earthly Selves, provides his weekly wisdom to enlighten our thinking and motivate our mood. Rob’s Free Will Astrology, is a syndicated weekly column appearing in over a hundred publications. He is also the author of Pronoia Is the Antidote for Paranoia: […] The post Your Positive Weekly Horoscope: ‘Free Will Astrology’ by Rob Brezsny appeared first on Good News Network .
```

### r206: Good News in History, November 25

*good-news-network, real* → **reject: trivial, insufficient_information**

```text
121 years ago today, American photographer Alfred Stieglitz opened the Little Galleries of the Photo-Secession at 291 Fifth Avenue in NYC. This small gallery helped bring art photography to the same stature in America as painting and sculpture, exhibiting famous early photographers like Edward Steichen, Alvin Langdon Coburn, Gertrude Käsebier, and Clarence H. White. But, […] The post Good News in History, November 25 appeared first on Good News Network .
```

### r207: How a T-Shirt Startup’s Manifesto Got People Everywhere Rethinking Their Lives

*good-news-network, real* → **reject: commercial**

```text
Just in time for the holidays, Good News Network has teamed up with Holstee on a curated collection of gifts that celebrate living well. Shop the collection. “If you’re looking for the love of your life, stop. They’ll be waiting for you when you start doing the things you love.” That’s one line from the […] The post How a T-Shirt Startup’s Manifesto Got People Everywhere Rethinking Their Lives appeared first on Good News Network .
```

### r208: Math’s holy grail, the Riemann hypothesis, appears solved with AI’s help

*science-news, real* → **reject: unverified_claims**

```text
The proof apparently settles a 167-year-old puzzle related to prime numbers, thanks to a human mathematician working with AI.
```

### r209: Gaia has now spotted 26 hidden black holes by tracking stars

*science-news, real* → **deep_dives**

```text
Dormant black holes are nearly impossible to spot. Europe’s Gaia observatory has just revealed 23 of the hidden beasts, adding to earlier finds.
```

### r210: Starting HPV shots earlier could protect more kids from cancer

*science-news, real* → **deep_dives**

```text
The HPV vaccine is highly effective at preventing certain cancers. More kids could be fully protected by starting the shots earlier, a study suggests.
```

### r211: Why grid-scale battery storage locations explode and burn

*the-conversation, real* → **reject: sensational**

```text
Without meaningful oversight or transparency, the dangers of high-energy chemical fires remain as large-scale batteries are installed across the US.
```

### r212: How warmer weather pushes shoppers to pick cheaper private-label brands

*the-conversation, real* → **deep_dives (or reject: trivial)**

```text
Outdoor temperatures play a role in the human need for trust – and that affects shopping choices, research finds.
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

### r235: Blue wave gives Democrats new power in state politics

*pbs-newshour-politics, real* → **reject: insufficient_information, drama_conflict, trivial**

```text
Democrats' sweeping midterm victories weren't limited to Washington. The blue wave reached state capitals nationwide, dramatically shifting the balance of power. What will Democrats do with this newfound power? And what could it mean for the policies that shape Americans' daily lives? Geoff Bennett discussed that with Reid Wilson of Pluribus News.
```

### r236: WATCH: Democrat Troy Jackson speaks after Maine Sen. Susan Collins concedes

*pbs-newshour-politics, real* → **reject: drama_conflict, trivial**

```text
Jackson won election Wednesday to the U.S. Senate representing Maine, defeating Republican incumbent Sen. Susan Collins.
```

### r237: Democrat Scott Colom wins Mississippi Senate race

*npr-politics, real* → **reject: drama_conflict**

```text
Democrat Scott Colom has won election to the U.S. Senate in Mississippi, according to a race call by the Associated Press, defeating Republican Sen. Cindy Hyde-Smith.
```

### r238: Mary Peltola flips Alaska's Senate seat into Democrats' column

*npr-politics, real* → **reject: drama_conflict**

```text
Former Democratic Rep. Mary Peltola has narrowly won Alaska's U.S. Senate race, toppling the Republican incumbent, according to a race call by The Associated Press.
```

### r239: Live Results: Ashley Moody wins reelection to Senate in Florida

*pbs-newshour-politics, real* → **reject: drama_conflict**

```text
In Florida’s Senate race, Republican Sen. Ashley Moody successfully defended her seat against Democratic state Rep. Angie Nixon as well as an independent candidate.
```

### r240: Live Results: Chris Pappas wins Senate race in New Hampshire

*pbs-newshour-politics, real* → **reject: drama_conflict**

```text
U.S. Rep. Chris Pappas defeated former U.S. Sen. John E. Sununu in New Hampshire on Tuesday, keeping a critical open U.S. Senate seat under Democratic control.
```

### r241: Democrat ahead in Mississippi by just over 2,000 votes in surprisingly tight race for Senate

*bbc-world, real* → **reject: drama_conflict**

```text
If Democrat Scott Colom wins the race, he could become the first black US senator elected in Mississippi since 1875.
```

### r242: What are the recount rules in tight Mississippi Senate race?

*bbc-world, real* → **reject: drama_conflict, insufficient_information**

```text
Lawyers for both campaigns in Mississippi's US Senate race are preparing for a possible legal battle as the close count continues.
```

### r243: Democrats take control of the Senate after winning key midterm races

*pbs-newshour-politics, real* → **reject: drama_conflict**

```text
Democrats have won the U.S. Senate, ending Republican dominance in Washington by harnessing voters' frustration with President Donald Trump.
```

### r244: Mike Johnson says he will step aside as top House Republican next Congress

*npr-politics, real* → **reject: trivial, drama_conflict**

```text
Speaker Mike Johnson won't stay on as GOP leader in the House when the new Congress convenes in January. His decision follows crushing losses by Republicans in the midterm election.
```

### r245: Democrat Gina Hinojosa wins election for governor in Texas

*pbs-newshour-politics, real* → **reject: drama_conflict**

```text
In a stunning upset, Gina Hinojosa was elected the first Democratic governor of Texas in more than 30 years on Tuesday, ousting Republican incumbent Greg Abbott and catapulting a decided underdog to national prominence leading what has long been the nation's most populous red state.
```

### r246: After stunning wins, Democrats will hold the majority of governorships nationwide

*npr-politics, real* → **reject: insufficient_information, drama_conflict**

```text
Democrats will be replacing Republican governors in a number of states after Tuesday's election and will hold the majority of governorships nationwide for the first time since 2010.
```

### r247: Democrats win largest House majority since 1992 after flipping North Carolina seat

*bbc-world, real* → **reject: trivial, drama_conflict**

```text
Democrats have now won at least 258 seats in the midterms compared to Republicans, who hold at least 173 seats.
```

### r248: Eritrean nationals blocked from visiting UK after row over migrant returns

*bbc-news-uk, real* → **decisions**

```text
It marks the first time the UK has used a blanket visa suspension against an entire country - the Home Office says it is in response to the Eritrean government's refusal to "take back criminals and failed asylum seekers".
```

### r249: Construction jobs shielded as visa rules tightened further

*bbc-news-uk, real* → **decisions**

```text
It will become harder to hire workers in 32 roles but jobs linked to construction are spared major changes.
```

### r250: Every pregnant woman in England to have named midwifery team in maternity overhaul

*bbc-news-uk, real* → **decisions**

```text
The £70m investment in maternity care follows a series of scandals that led to hundreds of families suffering avoidable deaths and injuries.
```

### r251: Tory anger over Reform attack on MP who missed vote for mother's funeral

*bbc-news-uk, real* → **reject: drama_conflict**

```text
Richard Holden says the advert was "disgusting", but Reform says it was unaware of his circumstances.
```

### r252: Tributes pour in for TV presenter Eamonn Holmes after he dies aged 67

*bbc-news-uk, real* → **reject: celebrity**

```text
Holmes was one of the UK's best-known daytime TV hosts thanks to shows like This Morning and GMTV.
```

### r253: Royal Mail six-day delivery duty may need to change, regulator says

*bbc-news-uk, real* → **reject: trivial**

```text
Royal Mail must currently deliver letters to UK addresses six days a week under its Universal Service Obligation.
```

### r254: Canada enters the foreign spy game with secret overseas service

*cbc-politics, real* → **decisions**

```text
Canada has quietly established its first dedicated foreign spy service, with intelligence operatives already deployed around the world. The initiative, developed under a clandestine project known as Arcturus, marks a historic shift in Canadian intelligence policy amid growing global instability and mounting concerns about the country's reliance on the United States.
```

### r255: If Conservative caucus ousts Poilievre, he'd run again for leadership: source

*cbc-politics, real* → **reject: drama_conflict, unverified_claims**

```text
If Conservative MPs move to oust Pierre Poilievre, a senior party source tells CBC News that he would run in a future leadership race.
```

### r256: Indigenous senators vow to vote against major projects bill if amendments refused

*cbc-politics, real* → **reject: trivial, drama_conflict**

```text
Members of the Senate Committee on Indigenous Peoples say they will "absolutely" vote against the Carney government's proposed legislation to streamline major project development, Bill C-39, if their fellow senators refuse to amend it. The senators are concerned the Building Canada Strong Act "could compromise Canada’s relationship" with Indigenous peoples.
```

### r257: Hidden $6b tax, NDIS freeze drive 'responsible' mid-year budget

*abc-au-politics, real* → **decisions**

```text
Treasurer Jim Chalmers and Finance Minister Katy Gallagher have delivered the mid-year budget update in Canberra.
```

### r258: TikTok issued first failure to comply fine under social media crackdown

*abc-au-politics, real* → **decisions**

```text
eSafety has requested documents to ensure social media platforms, including TikTok, are complying with Australia's under-16s social media restrictions.
```

### r259: Albanese confirms he will contest next federal election

*abc-au-politics, real* → **reject: drama_conflict, trivial**

```text
Prime Minister Anthony Albanese says his government is ‘good’ but not ‘perfect’.
```

### r260: Dáil passes legislation to remove Triple Lock

*rte-politics, real* → **reject: trivial**

```text
The Dáil has passed legislation which will end the requirement for UN approval for peacekeeping missions.
```

### r261: Govt wins confidence motion in Minister for Health

*rte-politics, real* → **reject: drama_conflict**

```text
A motion of confidence in Minister for Health Jennifer Carroll MacNeill has been passed in the Dáil by 91 votes to 75.
```

### r262: AfD premier a 'profound turning point' for Germany - Merz

*rte-politics, real* → **reject: drama_conflict, trivial**

```text
The anti-immigrant Alternative for Germany (AfD) party took power in the eastern state of Saxony-Anhalt today, giving the far right control of a regional government in Germany for the first time since World War II.
```

### r263: Labour could form government if another vote held, according to first post-election poll

*rnz-politics, real* → **reject: drama_conflict**

```text
And Opportunity would still be the kingmaker.
```

### r264: Te Pāti Māori referred to police over authorisation of election advertising

*rnz-politics, real* → **reject: trivial, drama_conflict**

```text
The Electoral Commission says the advertising didn't have prior written authorisation of the parties it promoted.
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
