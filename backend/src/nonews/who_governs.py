"""Who governs: the owner's table of national governments, for the balance tagger.

The tagger counts a government's decision as the governing party's side (Philosophy 2.1). Left
to the model's own knowledge, that goes stale without anyone noticing: a prime minister
changes, a chamber changes hands in January, a coalition is still being negotiated. So the
owner keeps one row per country in who_governs.md, and the tagger's prompt ends with one line
per row. The table's comment says how to update it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal, cast, get_args

GoverningSide = Literal["left", "right", "none"]
TABLE = Path(__file__).parent / "who_governs.md"
COLUMNS = ("Code", "Country", "Government", "Side", "Legislature", "Checked")

INTRO = (
    "Who governs now: NoNews's editor keeps this list of national governments and "
    "legislatures. For these countries go by the list, not by what you remember, unless the "
    "article itself says a different party decided. Where a line gives a date, pick by the "
    'article\'s "published" date. For states, provinces, cities and countries not on the list, '
    "use what you know, as above."
)


@dataclass(frozen=True)
class Government:
    code: str  # the country's scope in sources.py: "us", "gb", ...
    country: str
    government: str
    side: GoverningSide
    legislature: str
    checked: date

    def line(self) -> str:
        return (
            f'- {self.country}: the government is {self.government} ("{self.side}"). '
            f"Legislature: {self.legislature}."
        )


def parse(text: str) -> tuple[Government, ...]:
    """The table's rows. A malformed table raises ValueError: it is edited by hand, and a slip
    must stop the tests, not quietly drop a country from the tagger's prompt."""
    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL).splitlines()
        if line.strip()
    ]
    head, rule, *body = rows if len(rows) > 1 else ([], [])
    if tuple(head) != COLUMNS or set("".join(rule)) - set("-: ") or not body:
        raise ValueError(f"who_governs.md must start with the columns {', '.join(COLUMNS)}")
    governments: list[Government] = []
    for cells in body:
        if len(cells) != len(COLUMNS) or not all(cells):
            raise ValueError(f"who_governs.md: a row needs {len(COLUMNS)} filled cells: {cells}")
        code, country, government, side, legislature, checked = cells
        if side not in get_args(GoverningSide):
            raise ValueError(f"who_governs.md: {country}'s side is {side!r}, not left/right/none")
        governments.append(
            Government(
                code=code,
                country=country,
                government=government,
                side=cast("GoverningSide", side),
                legislature=legislature,
                checked=date.fromisoformat(checked),
            )
        )
    codes = [g.code for g in governments]
    if len(set(codes)) != len(codes):
        raise ValueError("who_governs.md: a country has more than one row")
    return tuple(governments)


def prompt_lines(governments: tuple[Government, ...]) -> str:
    """What the tagger is told: the rule for using the list, then one line per country."""
    return "\n".join([INTRO, *(g.line() for g in governments)])


GOVERNMENTS = parse(TABLE.read_text())
