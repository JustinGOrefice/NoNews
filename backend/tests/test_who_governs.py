"""The owner's table of who governs (who_governs.md) and what the tagger is told from it."""

from datetime import UTC, date, datetime

import pytest

from nonews.sources import SOURCES
from nonews.tagger import TAG_PROMPT
from nonews.who_governs import GOVERNMENTS, INTRO, Government, parse, prompt_lines

HEAD = "| Code | Country | Government | Side | Legislature | Checked |\n|---|---|---|---|---|---|\n"
ROW = "| xx | Freedonia | the Example Party | left | an Example majority | 2026-12-11 |\n"


def test_a_row_becomes_one_line_of_the_taggers_prompt():
    (government,) = parse("<!-- a note\n| not | a | row | -->\n" + HEAD + ROW)
    assert government == Government(
        code="xx",
        country="Freedonia",
        government="the Example Party",
        side="left",
        legislature="an Example majority",
        checked=date(2026, 12, 11),
    )
    assert prompt_lines((government,)) == (
        f"{INTRO}\n"
        '- Freedonia: the government is the Example Party ("left"). '
        "Legislature: an Example majority."
    )


def test_the_tagger_is_told_every_row_after_its_policy():
    assert TAG_PROMPT.endswith(prompt_lines(GOVERNMENTS) + "\n")
    assert TAG_PROMPT.count("Who governs now:") == 1
    for government in GOVERNMENTS:
        assert f"- {government.country}: the government is " in TAG_PROMPT
    # The day a row was checked is for the owner, not the model: it would change the prompt,
    # and so empty the prompt cache, without changing a tag.
    assert "2026-12-11" not in prompt_lines(GOVERNMENTS)


def test_every_country_with_its_own_sources_has_a_row():
    """A source shown to one country's readers (scope "ca") brings that country's decisions
    into the balance counts, so its government must be in the table. States and cities
    ("us-ca", "us-ca-los-angeles") are tagged from the model's knowledge."""
    countries = {s.scope for s in SOURCES if s.scope and "-" not in s.scope}
    rows = {g.code for g in GOVERNMENTS}
    assert countries <= rows, f"add a row to who_governs.md for: {sorted(countries - rows)}"
    assert "us" in rows


def test_a_row_is_dated_no_later_than_today():
    # The later of this machine's day and UTC's: a row dated by one calendar isn't in the
    # future because the other is still on the day before (an evening in the Americas).
    today = max(date.today(), datetime.now(UTC).date())  # noqa: DTZ011 - a calendar day
    assert all(g.checked <= today for g in GOVERNMENTS)


@pytest.mark.parametrize(
    ("table", "problem"),
    [
        (ROW, "must start with the columns"),
        (HEAD, "must start with the columns"),  # no rows
        (HEAD + "| xx | Freedonia | the Example Party | left | 2026-12-11 |\n", "6 filled cells"),
        (HEAD + "| xx | Freedonia |  | left | an Example majority | 2026-12-11 |\n", "6 filled"),
        (HEAD + ROW.replace("| left |", "| centre |"), "not left/right/none"),
        (HEAD + ROW.replace("| left |", "| both |"), "not left/right/none"),
        (HEAD + ROW + ROW, "more than one row"),
        (HEAD + ROW.replace("2026-12-11", "December 11"), "Invalid isoformat"),
    ],
)
def test_a_slip_in_the_table_stops_the_tests(table, problem):
    with pytest.raises(ValueError, match=problem):
        parse(table)
