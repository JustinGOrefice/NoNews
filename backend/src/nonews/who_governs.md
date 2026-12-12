<!-- Who governs: a table the owner keeps (decided 2026-12-11), one row per country whose
     national news or laws NoNews carries. who_governs.py reads it and adds one line per row to
     the balance tagger's prompt (tagger.py), so a government's decision takes the right side
     even after the model's knowledge has gone stale. Readers never see it.

     To update: when a government, its leader or a legislature's majority changes, edit that
     row and set Checked to the day you checked. Side is "left", "right" or "none", by the
     placement in tagging_policy.md; a government is the side of its largest party. Put a date
     in the text when a change takes effect later (see the U.S. row): the tagger is told each
     story's publication date. No cell may hold a "|". The tests fail on a malformed row and on
     a country with a source but no row. A change here changes the tagger's prompt, not the
     editorial policy: no paid classifier eval, and the tagger's own eval (evals/tagger) is the
     check to rerun.

     Sources checked 2026-12-11: UK, Canada, Australia and New Zealand heads of government from
     Wikipedia's list of Commonwealth heads of government; Canada's majority from AP, April 14,
     2026; New Zealand's seats from ABC News (Australia), November 27, 2026, and its caretaker
     government from Te Ao Māori News, December 7, 2026; the next Congress from AP's calls as
     the NPR and PBS items in evals/classifier/cases.jsonl report them (r243, r247). -->
| Code | Country | Government | Side | Legislature | Checked |
|---|---|---|---|---|---|
| us | United States | President Donald Trump, a Republican | right | Republican majorities in both chambers of Congress ("right") until January 3, 2027, and Democratic majorities in both ("left") from that day | 2026-12-11 |
| gb | United Kingdom | Labour, under Prime Minister Andy Burnham | left | a Labour majority in the House of Commons ("left") | 2026-12-11 |
| ca | Canada | the Liberals, under Prime Minister Mark Carney | left | a Liberal majority in the House of Commons ("left") | 2026-12-11 |
| au | Australia | Labor, under Prime Minister Anthony Albanese | left | a Labor majority in the House of Representatives ("left") | 2026-12-11 |
| ie | Ireland | a coalition of Fianna Fáil and Fine Gael with independents, under Taoiseach Micheál Martin | right | the same coalition's majority in the Dáil ("right") | 2026-12-11 |
| nz | New Zealand | National, ACT and NZ First under Prime Minister Christopher Luxon, a caretaker government since the election of November 7, 2026 while the next one is negotiated | right | no majority yet in the Parliament elected on November 7, 2026 ("none") | 2026-12-11 |
