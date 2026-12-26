"""`nonews regulation-titles`: a sample of Australia's regulation titles (#289).

The register's answers here are made up: its API couldn't be reached from where this was
written. They follow the shape of its real answer for Acts
(fixtures/national_laws/legislation_gov_au_acts.json) and the kinds of title #223's source
check reported. Paging with $skip and $count is OData's standard, not seen working here,
so the reader is tested against a register that caps its pages and one that ignores $skip."""

import json
import sys
from datetime import date
from pathlib import Path

import httpx
import pytest

from nonews import cli, regulation_titles
from nonews.fetch import USER_AGENT
from nonews.national_laws import UnexpectedAnswerError
from nonews.regulation_titles import PAGE, ROUTINE, format_sample, read, rules_matching

FIXTURE = Path(__file__).parent / "fixtures" / "national_laws"
MADE_UP = json.loads((FIXTURE / "legislation_gov_au_instruments_made_up.json").read_text())
SINCE, TODAY = date(2026, 12, 1), date(2026, 12, 10)


def register(records=(), *, answer=None, count=True, cap=PAGE, ignores_skip=False):
    """A client whose register holds `records` and answers a page of them per request, and
    the requests it got. `cap` is the most it gives in a page, whatever $top asks; `count` is
    the count it reports, True for the real one and False for none. With `answer`, it sends
    that to every request instead."""
    requests = []

    def handler(request):
        requests.append(request)
        if isinstance(answer, str):
            return httpx.Response(200, text=answer)
        if answer is not None:
            return httpx.Response(200, json=answer)
        skip = 0 if ignores_skip else int(request.url.params["$skip"])
        top = min(int(request.url.params["$top"]), cap)
        body = {"value": list(records[skip : skip + top])}
        if count is not False:
            body["@odata.count"] = len(records) if count is True else count
        return httpx.Response(200, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler)), requests


def instruments(n):
    """n made-up instruments."""
    return [
        {
            "id": f"F2026L{i:05}",
            "name": f"Made-up Rules 2026 (No. {i})",
            "collection": "LegislativeInstrument",
            "asMadeRegisteredAt": "2026-12-05T10:00:00.0000000",
        }
        for i in range(n)
    ]


def test_reads_the_instruments_registered_since_a_day():
    http, requests = register(MADE_UP["value"])
    sample = read(SINCE, TODAY, http)
    [request] = requests
    assert str(request.url).startswith("https://api.prod.legislation.gov.au/v1/titles?")
    # No offset on the time: the register answers 400 to one.
    assert request.url.params["$filter"] == (
        "collection eq 'LegislativeInstrument' and asMadeRegisteredAt ge 2026-12-01T00:00:00"
    )
    assert request.url.params["$skip"] == "0"
    assert (len(sample.instruments), sample.complete, sample.counted) == (14, True, 14)
    first = sample.instruments[0]
    assert first.name == "Migration Amendment (Bridging Visa Reform) Regulations 2026"
    assert (first.id, first.registered) == ("F2026L01530", date(2026, 12, 9))


def test_names_nonews_to_the_register():
    assert regulation_titles.http_client(1).headers["User-Agent"] == USER_AGENT


def test_each_rule_matches_its_kind_of_title_and_leaves_the_rest():
    sample = read(SINCE, TODAY, register(MADE_UP["value"])[0])
    counts = {rule: len(sample.matching(rule)) for rule in ROUTINE}
    assert {rule: n for rule, n in counts.items() if n} == {
        "reporting standard determinations": 1,
        "prudential standard determinations": 1,
        "Financial Framework (Supplementary Powers)": 1,
        "charges, levies and fees": 3,
        "Defence Determinations": 1,
        "sunsetting": 1,
    }
    # Repeals and notices under a section were candidates, and aren't rules (#289).
    assert [i.name for i in sample.unmatched] == [
        "Migration Amendment (Bridging Visa Reform) Regulations 2026",
        "Children's Online Privacy Code 2026",
        "Aged Care (Funding) Amendment Rules 2026",
        "Spent and Redundant Instruments Repeal Instrument 2026",
        "Notice under section 45 of the Airports Act 1996",
        "Fair Work Amendment (Casual Employment) Regulations 2026",
    ]


# Real titles, from the instruments registered in the 90 days to 21 December 2026, except where
# made up (marked). Each rule has one it matches; a title a rule must leave to the classifier
# says why.
@pytest.mark.parametrize(
    ("name", "rules"),
    [
        ("Levy Repeal Instrument 2026", ["charges, levies and fees"]),  # made up
        ("Defence Determinations Review Rules 2026", []),  # made up: the plural isn't the series
        ("Levying of Rates Rules 2026", []),  # made up
        (
            "Life insurance (prudential standards) determination No. 4 of 2026",
            ["prudential standard determinations"],
        ),
        (
            "Primary Industries Levies and Charges Disbursement Amendment (Passionfruit) "
            "Rules 2026",
            ["charges, levies and fees"],
        ),
        ("ASIC Corporations (Horse Schemes) Instrument 2026/723", ["ASIC instruments"]),
        (
            "Australian Prudential Regulation Authority (confidentiality) determination "
            "No. 2 of 2026",
            ["APRA confidentiality determinations"],
        ),
        (
            "National Health (Minimum Stockholding) Amendment Determination (No. 12) 2026",
            ["PBS supply, prices and monthly program updates"],
        ),
        (
            "National Health (IVF Program) Special Arrangement Amendment (December Update) "
            "Instrument 2026",
            ["PBS supply, prices and monthly program updates"],
        ),
        # The month's new medicines on the PBS.
        (
            "National Health (Listing of Pharmaceutical Benefits) Amendment (December Update) "
            "Instrument 2026",
            [],
        ),
        (
            "Health Insurance (Provider Numbers) Instrument 2026",
            ["Medicare quality assurance, pathology and provider numbers"],
        ),
        ("Health Insurance (Extended Medicare Safety Net) Determination 2026", []),
        (
            "Private Health Insurance (Medical Devices and Human Tissue Products) Rules "
            "(No. 4) 2026",
            ["prostheses list"],
        ),
        (
            "Statement of Principles concerning scrub typhus (Balance of Probabilities) "
            "(No. 69 of 2026)",
            ["veterans' Statements of Principles"],
        ),
        (
            "Defence (RAAF Base Richmond Defence Aviation Area) Declaration 2026",
            ["service benefits, allowances and areas"],
        ),
        (
            "Veterans\u2019 Entitlements (Non-warlike Service) Amendment Determination "
            "(No. 4) 2026",
            ["service benefits, allowances and areas"],
        ),
        # Repeals aren't a rule: this one ends a long-running veterans' issue.
        (
            "Veterans\u2019 Entitlements Act 1986 (Determination of Hazardous Service Rifle "
            "Company Butterworth) Repeal Instrument 2026",
            [],
        ),
        (
            "Migration (LIN 20/158: Class of Persons for Student (Temporary) (Class TU) Visa "
            "Applications) Amendment Instrument 2026",
            ["visa application arrangements"],
        ),
        ("Migration Amendment (Student Visa Reform) Regulations 2026", []),
        (
            "Federal Financial Relations (General Purpose Financial Assistance—2026-27 Payment "
            "No. 4) Determination 2026",
            ["numbered payments to the states"],
        ),
        (
            "Federal Financial Relations Amendment (Temporary Energy Bill Relief Payments) "
            "Determination 2026",
            [],
        ),
        (
            "Public Governance, Performance and Accountability (Section 75 Transfers) Amendment "
            "Determination 2025-2026 (No. 7)",
            ["section 75 transfers"],
        ),
        (
            "Higher Education Support Amendment (Maximum Payments for Commonwealth Scholarships) "
            "Determination 2026",
            ["university payment caps and approval notices"],
        ),
        (
            "Higher Education Support Provider Approval (Canberra Institute of Technology) "
            "Revocation 2026",
            [],
        ),
        (
            "Southern Bluefin Tuna Fishery (Fishing Season) Determination 2026",
            ["fishery catch and season settings"],
        ),
        (
            "Torres Strait Fisheries (Quotas for Tropical Rock Lobster (Kaiar)) (Total Allowable "
            "Catch) Amendment (2026-27 season) Determination 2026",
            ["fishery catch and season settings"],
        ),
        (
            "List of Exempt Native Specimens Amendment (Australia\u2019s High Seas Permits) "
            "Instrument, October 2026",
            ["exempt native specimens"],
        ),
        (
            "Australia New Zealand Food Standards Code — Schedule 20 — Maximum residue limits "
            "Variation Instrument No. APVMA 6, 2026",
            ["food residue limits and processing aids"],
        ),
        (
            "Food Standards (Application A1341 \u2013 Cell-cultured duck (Anas platyrhynchos "
            "domesticus) biomass) Variation",
            [],
        ),
        (
            "AD/CESSNA 400/121 Wing spar lower cap inspection and modification",
            ["aviation technical instruments"],
        ),
        (
            "CASA ADCX 005/26 — Fatigue Life Limitation Airworthiness Directives Repeal "
            "Instrument 2026",
            ["aviation technical instruments"],
        ),
        (
            "Part 101 (Unmanned Aircraft and Rockets) Manual of Standards Amendment "
            "Instrument 2026",
            ["aviation technical instruments"],
        ),
        (
            "Greenhouse and Energy Minimum Standards (Deemed Compliance—Dishwashers) Declaration "
            "2026",
            ["appliance deemed-compliance declarations"],
        ),
        (
            "Accounting Standard AASB 20 Regulatory Assets and Regulatory Liabilities",
            ["accounting standards"],
        ),
        (
            "Currency (Australian Coins) Amendment (2026 Perth Mint No. 7) Determination 2026",
            ["Australian coins"],
        ),
        (
            "Woomera Prohibited Area (Exclusion Period for the Green Zone for 26 October 2026 to "
            "29 November 2026) Determination 2026",
            ["Woomera exclusion periods"],
        ),
    ],
)
def test_rules_matching(name, rules):
    assert rules_matching(name) == rules


def test_reads_page_after_page_until_it_has_the_registers_count():
    http, requests = register(instruments(230))
    sample = read(SINCE, TODAY, http)
    assert [r.url.params["$skip"] for r in requests] == ["0", "100", "200"]
    assert (len(sample.instruments), sample.complete, sample.counted) == (230, True, 230)


def test_a_register_that_caps_its_pages_is_still_read_whole():
    # A page shorter than $top isn't the end: OData services may cap a page.
    http, requests = register(instruments(230), cap=50)
    sample = read(SINCE, TODAY, http)
    assert [r.url.params["$skip"] for r in requests] == ["0", "50", "100", "150", "200"]
    assert (len(sample.instruments), sample.complete) == (230, True)
    assert "Not the whole window" not in format_sample(sample)


def test_without_a_count_it_reads_until_an_empty_page():
    http, requests = register(instruments(130), count=False, cap=50)
    sample = read(SINCE, TODAY, http)
    assert [r.url.params["$skip"] for r in requests] == ["0", "50", "100", "130"]
    assert (len(sample.instruments), sample.complete, sample.counted) == (130, True, None)


def test_a_register_that_ignores_skip_gives_an_incomplete_sample():
    http, requests = register(instruments(230), ignores_skip=True)
    sample = read(SINCE, TODAY, http)
    assert len(requests) == 2  # the second page brought nothing new
    assert (len(sample.instruments), sample.complete) == (PAGE, False)
    text = format_sample(sample)
    assert "! Not the whole window: the register gave only these 100 of the 230 it counts." in text


def test_a_capped_page_from_a_register_that_ignores_skip_is_not_the_whole_window():
    # The reviewer's case on #299: 50 titles come back, and the register counts 230.
    http, requests = register(instruments(230), cap=50, ignores_skip=True)
    sample = read(SINCE, TODAY, http)
    assert len(requests) == 2
    assert (len(sample.instruments), sample.complete, sample.counted) == (50, False, 230)
    assert "only these 50 of the 230 it counts" in format_sample(sample)


def test_a_register_that_runs_dry_before_its_count_gives_an_incomplete_sample():
    http, _ = register(instruments(120), count=230)
    sample = read(SINCE, TODAY, http)
    assert (len(sample.instruments), sample.complete, sample.counted) == (120, False, 230)


def test_it_stops_asking_after_max_pages(monkeypatch):
    monkeypatch.setattr(regulation_titles, "MAX_PAGES", 3)
    http, requests = register(instruments(1000))
    sample = read(SINCE, TODAY, http)
    assert len(requests) == 3
    assert (len(sample.instruments), sample.complete) == (300, False)


def test_records_it_cannot_read_are_left_out():
    odd = [
        {"id": "F1", "name": "", "collection": "LegislativeInstrument"},
        {"id": "F2", "name": "No date", "collection": "LegislativeInstrument"},
        {
            "id": "C1",
            "name": "An Act 2026",
            "collection": "Act",
            "asMadeRegisteredAt": "2026-12-05",
        },
        "not a record",
    ]
    http, requests = register(odd, count=False)
    sample = read(SINCE, TODAY, http)
    assert len(requests) == 2  # no count, so it reads on to an empty page
    assert (sample.instruments, sample.complete, sample.counted) == ([], True, None)
    assert format_sample(sample).startswith(
        "No legislative instruments registered since 2026-12-01"
    )


@pytest.mark.parametrize("body", [["a list"], {"value": "text"}, "<html>maintenance</html>"])
def test_an_answer_of_the_wrong_shape_is_an_error(body):
    with pytest.raises(UnexpectedAnswerError):
        read(SINCE, TODAY, register(answer=body)[0])


def test_a_failing_register_is_an_error():
    failing = httpx.Client(transport=httpx.MockTransport(lambda _request: httpx.Response(503)))
    with pytest.raises(httpx.HTTPStatusError):
        read(SINCE, TODAY, failing)


def test_the_report_counts_each_rule_and_lists_what_is_left():
    text = format_sample(read(SINCE, TODAY, register(MADE_UP["value"])[0]))
    assert text.splitlines()[0] == (
        "Australia's legislative instruments registered since 2026-12-01 (9 days): 14, "
        "about 1.6 a day"
    )
    assert "  charges, levies and fees                                        3" in text
    assert "  any of them                                                     8  (57%)" in text
    assert (
        "  none: left for the classifier                                   6  (about 0.7 a day)"
        in text
    )
    assert "Matched by no rule (6), newest first:" in text
    assert "  2026-12-08  Children's Online Privacy Code 2026  [F2026L01526]" in text
    assert "Therapeutic Goods (Charges)" not in text
    assert "Not the whole window" not in text


def test_the_report_can_list_what_each_rule_matches_instead():
    text = format_sample(read(SINCE, TODAY, register(MADE_UP["value"])[0]), matched=True)
    assert "Matched by charges, levies and fees (3):" in text
    assert "  2026-12-08  Therapeutic Goods (Charges) Amendment Regulations 2026" in text
    assert "Matched by no rule" not in text
    assert "Children's Online Privacy Code" not in text


def test_the_command_reads_the_register_and_no_database(tmp_path, monkeypatch, capsys):
    http, requests = register(MADE_UP["value"])
    monkeypatch.setattr(regulation_titles, "http_client", lambda _timeout: http)
    db = tmp_path / "none.db"
    monkeypatch.setattr(
        sys, "argv", ["nonews", "--db", str(db), "regulation-titles", "--days", "9"]
    )
    cli.main()
    out = capsys.readouterr().out
    assert out.startswith("Australia's legislative instruments registered since ")
    assert "(9 days): 14" in out
    assert len(requests) == 1
    assert not db.exists()


def test_the_command_says_when_the_register_cannot_be_read(tmp_path, monkeypatch, capsys):
    http, _ = register(answer="<html>maintenance</html>")
    monkeypatch.setattr(regulation_titles, "http_client", lambda _timeout: http)
    monkeypatch.setattr(
        sys, "argv", ["nonews", "--db", str(tmp_path / "x.db"), "regulation-titles"]
    )
    with pytest.raises(SystemExit):
        cli.main()
    assert "the Federal Register of Legislation couldn't be read" in capsys.readouterr().err


@pytest.mark.parametrize("days", ["0", "-5"])
def test_the_command_refuses_a_window_of_no_days(days, tmp_path, monkeypatch, capsys):
    http, requests = register(MADE_UP["value"])
    monkeypatch.setattr(regulation_titles, "http_client", lambda _timeout: http)
    argv = ["nonews", "--db", str(tmp_path / "x.db"), "regulation-titles", "--days", days]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        cli.main()
    assert "--days must be at least 1" in capsys.readouterr().err
    assert requests == []
