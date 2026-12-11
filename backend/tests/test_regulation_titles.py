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
from nonews.regulation_titles import CANDIDATES, PAGE, format_sample, read, rules_matching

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


def test_each_candidate_rule_matches_its_kind_of_title_and_leaves_the_rest():
    sample = read(SINCE, TODAY, register(MADE_UP["value"])[0])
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
    assert "  charges, levies and fees                        3" in text
    assert "  any of them                                    10  (71%)" in text
    assert "  none: left for the classifier                   4  (about 0.4 a day)" in text
    assert "Matched by no rule (4), newest first:" in text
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
