"""`nonews regulation-titles`: a sample of Australia's regulation titles (#289).

The register's answers here are made up: its API couldn't be reached from where this was
written. They follow the shape of its real answer for Acts
(fixtures/national_laws/legislation_gov_au_acts.json) and the kinds of title #223's source
check reported. Paging with $skip and $count is OData's standard, not seen working here."""

import json
import sys
from datetime import date
from pathlib import Path

import httpx
import pytest

from nonews import cli, regulation_titles
from nonews.fetch import USER_AGENT
from nonews.national_laws import UnexpectedAnswerError
from nonews.regulation_titles import CANDIDATES, PAGE, format_sample, read, rules_matching

FIXTURE = Path(__file__).parent / "fixtures" / "national_laws"
MADE_UP = json.loads((FIXTURE / "legislation_gov_au_instruments_made_up.json").read_text())
SINCE, TODAY = date(2026, 12, 1), date(2026, 12, 10)


def register(pages, status=200):
    """A client whose register answers one of `pages` per request, by its $skip, and the
    requests it got."""
    requests = []

    def handler(request):
        requests.append(request)
        page = int(request.url.params["$skip"]) // PAGE
        body = pages[page] if page < len(pages) else {"value": []}
        if isinstance(body, str):
            return httpx.Response(status, text=body)
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler)), requests


def instruments(n, start=0):
    """n made-up instruments, a full page's worth when n == PAGE."""
    return [
        {
            "id": f"F2026L{start + i:05}",
            "name": f"Made-up Rules 2026 (No. {start + i})",
            "collection": "LegislativeInstrument",
            "asMadeRegisteredAt": "2026-12-05T10:00:00.0000000",
        }
        for i in range(n)
    ]


def test_reads_the_instruments_registered_since_a_day():
    http, requests = register([MADE_UP])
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


def test_each_candidate_rule_matches_its_kind_of_title_and_leaves_the_rest():
    sample = read(SINCE, TODAY, register([MADE_UP])[0])
    assert {rule: len(sample.matching(rule)) for rule in CANDIDATES} == {
        "reporting standard determinations": 1,
        "prudential standard determinations": 1,
        "Financial Framework (Supplementary Powers)": 1,
        "charges, levies and fees": 3,
        "Defence Determinations": 1,
        "repeals": 1,
        "sunsetting": 1,
        "notices under a section": 1,
    }
    assert [i.name for i in sample.unmatched] == [
        "Migration Amendment (Bridging Visa Reform) Regulations 2026",
        "Children's Online Privacy Code 2026",
        "Aged Care (Funding) Amendment Rules 2026",
        "Fair Work Amendment (Casual Employment) Regulations 2026",
    ]


@pytest.mark.parametrize(
    ("name", "rules"),
    [
        ("Levy Repeal Instrument 2026", ["charges, levies and fees", "repeals"]),
        ("Defence Determinations Review Rules 2026", []),  # the plural isn't the series
        ("Levying of Rates Rules 2026", []),
        ("Notice under section 12", ["notices under a section"]),
        ("Amendment of a Notice under section 12", []),
    ],
)
def test_rules_matching(name, rules):
    assert rules_matching(name) == rules


def test_reads_page_after_page_until_a_short_one():
    pages = [
        {"@odata.count": 230, "value": instruments(PAGE)},
        {"@odata.count": 230, "value": instruments(PAGE, PAGE)},
        {"@odata.count": 230, "value": instruments(30, 2 * PAGE)},
    ]
    http, requests = register(pages)
    sample = read(SINCE, TODAY, http)
    assert [r.url.params["$skip"] for r in requests] == ["0", "100", "200"]
    assert (len(sample.instruments), sample.complete, sample.counted) == (230, True, 230)


def test_a_register_that_ignores_skip_gives_an_incomplete_sample():
    same = {"@odata.count": 230, "value": instruments(PAGE)}
    http, requests = register([same, same, same])
    sample = read(SINCE, TODAY, http)
    assert len(requests) == 2  # the second page brought nothing new
    assert (len(sample.instruments), sample.complete) == (PAGE, False)
    text = format_sample(sample)
    assert "! Not the whole window: the register gave only these 100 of the 230 it counts." in text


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
    sample = read(SINCE, TODAY, register([{"value": odd}])[0])
    assert (sample.instruments, sample.complete, sample.counted) == ([], True, None)
    assert format_sample(sample).startswith(
        "No legislative instruments registered since 2026-12-01"
    )


@pytest.mark.parametrize("body", [["a list"], {"value": "text"}, "<html>maintenance</html>"])
def test_an_answer_of_the_wrong_shape_is_an_error(body):
    with pytest.raises(UnexpectedAnswerError):
        read(SINCE, TODAY, register([body])[0])


def test_a_failing_register_is_an_error():
    with pytest.raises(httpx.HTTPStatusError):
        read(SINCE, TODAY, register([{"value": []}], status=503)[0])


def test_the_report_counts_each_rule_and_lists_what_is_left():
    text = format_sample(read(SINCE, TODAY, register([MADE_UP])[0]))
    assert text.splitlines()[0] == (
        "Australia's legislative instruments registered since 2026-12-01 (9 days): 14, "
        "about 1.6 a day"
    )
    assert "  charges, levies and fees                        3" in text
    assert "  any of them                                    10  (71%)" in text
    assert "  none: left for the classifier                   4  (about 0.4 a day)" in text
    assert "Matched by no rule (4), newest first:" in text
    assert "  2026-12-08  Children's Online Privacy Code 2026  [F2026L01526]" in text
    assert "Therapeutic Goods (Charges)" not in text
    assert "Not the whole window" not in text


def test_the_report_can_list_what_each_rule_matches_instead():
    text = format_sample(read(SINCE, TODAY, register([MADE_UP])[0]), matched=True)
    assert "Matched by charges, levies and fees (3):" in text
    assert "  2026-12-08  Therapeutic Goods (Charges) Amendment Regulations 2026" in text
    assert "Matched by no rule" not in text
    assert "Children's Online Privacy Code" not in text


def test_the_command_reads_the_register_and_no_database(tmp_path, monkeypatch, capsys):
    http, requests = register([MADE_UP])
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
    http, _ = register(["<html>maintenance</html>"])
    monkeypatch.setattr(regulation_titles, "http_client", lambda _timeout: http)
    monkeypatch.setattr(
        sys, "argv", ["nonews", "--db", str(tmp_path / "x.db"), "regulation-titles"]
    )
    with pytest.raises(SystemExit):
        cli.main()
    assert "the Federal Register of Legislation couldn't be read" in capsys.readouterr().err
