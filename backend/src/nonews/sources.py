"""Curated source list.

Misinformation control starts here: NoNews only ingests from an allowlist of
primary sources (governments, international bodies, research journals) and
outlets with a track record of factual, corrected-when-wrong reporting. Nothing
is scraped from social media or aggregators.

Each source has a `kind` that the app shows to readers so they always know
whether they are reading a primary document or someone's reporting about it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

SourceKind = Literal[
    "primary",
    "public_broadcaster",
    "science",
    "solutions_journalism",
    "nonprofit_media",
    "sports_media",
    "results",
]


@dataclass(frozen=True)
class Licence:
    """The open licence a source's text is reused under. It asks for a credit and a link, and to
    say the text was changed: the app shows all three on each story (#404)."""

    name: str
    url: str
    # In the source's own words where it gives them. "{date}": the day NoNews got the text.
    # "{by}": " by" and the writer's name, or nothing when the feed names none.
    credit: str

    @property
    def names_writer(self) -> bool:
        """Whether the licence asks to name the writer too: only then is the name kept."""
        return "{by}" in self.credit


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    feed_url: str
    homepage: str
    kind: SourceKind
    # Hint only; the classifier makes the final category decision.
    leaning_category: Literal["decisions", "good_news", "deep_dives", "sports"]
    # Scoped sources only: the region whose readers see these stories: a U.S. state ("us-oh")
    # or city ("us-wa-seattle"), or another country ("gb"). Sources with None are shown to
    # everyone.
    scope: str | None = None
    # Results sources only: the league of these final scores. Regular-season scores go only to
    # readers who follow one of the teams, through /v1/feed/sports/results, never the main feed.
    league: str | None = None
    # Results sources only: this source's games are the league's postseason, shown to everyone
    # in the main feed like any other sports story (#404).
    postseason: bool = False
    # The outlet, as readers know it, when more than one source here is its. Two articles from
    # one outlet aren't two outlets reporting the story (#382).
    outlet: str | None = None
    licence: Licence | None = None
    # Feed entries that aren't taken in, as a regular expression tried on each one's link, title
    # and full text. Only for what the licence doesn't cover and what the publisher itself marks
    # as no story: the classifier judges the rest.
    leave_out: str | None = None


# Licences of the sources on trial (#404). Global Voices gives these words for its credit, and
# SciDev.Net, which gives none, asks for the same: the site and, where possible, the reporter.
GLOBAL_VOICES_LICENCE = Licence(
    name="Creative Commons Attribution 3.0",
    url="https://creativecommons.org/licenses/by/3.0/",
    credit="This story{by} originally appeared on Global Voices.",
)
SCIDEV_LICENCE = Licence(
    name="Creative Commons Attribution 2.0",
    url="https://creativecommons.org/licenses/by/2.0/",
    credit="This story{by} originally appeared on SciDev.Net.",
)
EU_COMMISSION_LICENCE = Licence(
    name="Creative Commons Attribution 4.0",
    url="https://creativecommons.org/licenses/by/4.0/",
    credit="Source: European Commission, © European Union.",
)
# Not a Creative Commons licence: the Court's own conditions. They ask for its name, in these
# words, and to say what was changed.
EU_COURT_LICENCE = Licence(
    name="Court of Justice of the European Union: copyright",
    url="https://curia.europa.eu/site/jcms/d2_5167/en/copyright",
    credit="Source: Court of Justice of the European Union.",
)
ECDC_LICENCE = Licence(
    name="Creative Commons Attribution 4.0",
    url="https://creativecommons.org/licenses/by/4.0/",
    credit="Source: European Centre for Disease Prevention and Control, © ECDC.",
)
DOC_NZ_LICENCE = Licence(
    name="Creative Commons Attribution 4.0",
    url="https://creativecommons.org/licenses/by/4.0/",
    credit="Source: Department of Conservation (NZ).",  # its words for use outside New Zealand
)

SOURCES: tuple[Source, ...] = (
    # --- Primary sources: the decision itself, not commentary on it ---
    Source(
        id="federal-register-significant",
        name="U.S. Federal Register (significant rules)",
        feed_url="https://www.federalregister.gov/api/v1/documents.rss"
        "?conditions%5Bsignificant%5D=1&conditions%5Btype%5D%5B%5D=RULE",
        homepage="https://www.federalregister.gov",
        kind="primary",
        leaning_category="decisions",
    ),
    Source(
        id="un-news",
        name="UN News",
        feed_url="https://news.un.org/feed/subscribe/en/news/all/rss.xml",
        homepage="https://news.un.org",
        kind="primary",
        leaning_category="decisions",
    ),
    # --- Public broadcasters with published editorial-standards policies ---
    Source(
        id="pbs-newshour-politics",
        name="PBS NewsHour - Politics",
        feed_url="https://www.pbs.org/newshour/feeds/rss/politics",
        homepage="https://www.pbs.org/newshour/politics",
        kind="public_broadcaster",
        leaning_category="decisions",
    ),
    # --- Science and long-form explainers ---
    Source(
        id="the-conversation",
        name="The Conversation",
        feed_url="https://theconversation.com/us/articles.atom",
        homepage="https://theconversation.com/us",
        kind="science",
        leaning_category="deep_dives",
    ),
    Source(
        id="nasa",
        name="NASA News Releases",
        feed_url="https://www.nasa.gov/news-release/feed/",
        homepage="https://www.nasa.gov/news/",
        kind="primary",
        leaning_category="deep_dives",
    ),
    # On trial from 2026-12-17 for two weeks (#340).
    Source(
        id="nih",
        name="NIH News Releases",
        feed_url="https://www.nih.gov/news-releases/feed.xml",
        homepage="https://www.nih.gov/news-events/news-releases",
        kind="primary",
        leaning_category="deep_dives",
    ),
    # --- On trial from 2026-12-23 for two weeks (#404): sources whose terms allow what NoNews
    # does. The Federal Reserve's and the FDA's text is in the public domain. ---
    Source(
        id="global-voices",
        name="Global Voices",
        feed_url="https://globalvoices.org/feed/",
        homepage="https://globalvoices.org",
        kind="nonprofit_media",
        leaning_category="deep_dives",
        licence=GLOBAL_VOICES_LICENCE,
        # Other outlets' articles, which it carries by agreement: "republished on Global Voices
        # as part of a content partnership agreement". Its licence covers only its own.
        leave_out=r"\brepublished\b.{0,80}\b(?:agreement|partnership|permission)\b",
    ),
    Source(
        id="scidev-net",
        name="SciDev.Net",
        feed_url="https://www.scidev.net/global/global_rss.xml",
        homepage="https://www.scidev.net/global/",
        kind="science",
        leaning_category="deep_dives",
        licence=SCIDEV_LICENCE,
        # What its own reporting led to, and pieces a funder paid for.
        leave_out=r"/(?:story-of-impact|supported-content)/",
    ),
    Source(
        id="eu-commission",
        name="European Commission",
        # Ten items unless asked for more: it posted 17 on one day, 2026-12-17.
        feed_url="https://ec.europa.eu/commission/presscorner/api/rss?language=en&pagesize=50",
        homepage="https://ec.europa.eu/commission/presscorner/home/en",
        kind="primary",
        leaning_category="decisions",
        licence=EU_COMMISSION_LICENCE,
        # The day's roundup of its other items, and factsheets, whose entries hold only a title.
        leave_out=r"/(?:mex|fs)_\d",
    ),
    Source(
        id="eu-court",
        name="Court of Justice of the European Union",
        feed_url="https://curia.europa.eu/site/rss.jsp?lang=en&secondLang=en",
        homepage="https://curia.europa.eu",
        kind="primary",
        leaning_category="decisions",
        licence=EU_COURT_LICENCE,
        # Advice to the Court before it rules, which it needn't follow. Titles start with a number
        # and a date.
        leave_out=r"- Opinion of the Advocate General\b",
    ),
    Source(
        id="ecdc",
        name="ECDC (EU disease agency)",
        feed_url="https://www.ecdc.europa.eu/en/taxonomy/term/1307/feed",
        homepage="https://www.ecdc.europa.eu/en/news-events",
        kind="primary",
        leaning_category="deep_dives",
        licence=ECDC_LICENCE,
    ),
    Source(
        id="federal-reserve",
        name="Federal Reserve Board",
        feed_url="https://www.federalreserve.gov/feeds/press_all.xml",
        homepage="https://www.federalreserve.gov/newsevents/pressreleases.htm",
        kind="primary",
        leaning_category="decisions",
    ),
    Source(
        id="fda",
        name="U.S. Food and Drug Administration",
        feed_url="https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/"
        "press-releases/rss.xml",
        homepage="https://www.fda.gov/news-events/fda-newsroom/press-announcements",
        kind="primary",
        leaning_category="decisions",
    ),
    # --- On trial for two weeks from the day it goes live (#404): wildlife and pest-control
    # results, for Good News. For everyone, not only readers in New Zealand. ---
    Source(
        id="doc-nz",
        name="Department of Conservation (New Zealand)",
        feed_url="https://www.doc.govt.nz/news/rss-feed-to-govtnz/",
        homepage="https://www.doc.govt.nz/news/media-releases/",
        kind="primary",
        leaning_category="good_news",
        licence=DOC_NZ_LICENCE,
    ),
)

# Not fetched for now, and their stories hidden, those already published included: while a source
# is here no reader gets them (store.VISIBLE) and nothing of theirs is sent to Claude. The stories
# stay in the database, so moving a source back to SOURCES shows them again. What was waiting for
# the classifier is rejected as source_removed.
PAUSED_SOURCES: tuple[Source, ...] = (
    # Paused 2026-12-23 (#389): the BBC's terms of use, section 15, let a person add its News feed
    # to a website unchanged, and ask for permission for anything more. NoNews picks items out and
    # rewrites them.
    Source(
        id="bbc-world",
        name="BBC News - World",
        feed_url="https://feeds.bbci.co.uk/news/world/rss.xml",
        homepage="https://www.bbc.com/news/world",
        kind="public_broadcaster",
        leaning_category="decisions",
        outlet="BBC",
    ),
    Source(
        id="bbc-news-uk",
        name="BBC News UK",
        feed_url="https://feeds.bbci.co.uk/news/uk/rss.xml",
        homepage="https://www.bbc.co.uk/news/uk",
        kind="public_broadcaster",
        leaning_category="decisions",
        scope="gb",
        outlet="BBC",
    ),
    Source(
        id="bbc-sport",
        name="BBC Sport",
        feed_url="https://feeds.bbci.co.uk/sport/rss.xml",
        homepage="https://www.bbc.com/sport",
        kind="public_broadcaster",
        leaning_category="sports",
        outlet="BBC",
    ),
    # Paused 2026-12-23 (#389): NPR's terms let a person "display, excerpt from, and link to" its
    # feeds on a personal site or app. NoNews rewrites the items.
    Source(
        id="npr-politics",
        name="NPR Politics",
        feed_url="https://feeds.npr.org/1014/rss.xml",
        homepage="https://www.npr.org/sections/politics/",
        kind="public_broadcaster",
        leaning_category="decisions",
        outlet="NPR",
    ),
    Source(
        id="npr-health",
        name="NPR Health",
        feed_url="https://feeds.npr.org/1128/rss.xml",
        homepage="https://www.npr.org/sections/health/",
        kind="public_broadcaster",
        leaning_category="deep_dives",
        outlet="NPR",
    ),
    Source(
        id="npr-sports",
        name="NPR Sports",
        feed_url="https://feeds.npr.org/1055/rss.xml",
        homepage="https://www.npr.org/sections/sports/",
        kind="public_broadcaster",
        leaning_category="sports",
        outlet="NPR",
    ),
    # Paused 2026-12-23 (#404): each one's terms, read that day, keep its feed or site to personal
    # use, or bar summaries or adaptations without permission. Their words are in the wiki
    # (Editorial Policy Review).
    Source(
        id="rnz-politics",
        name="RNZ: Politics",
        feed_url="https://www.rnz.co.nz/rss/political.xml",
        homepage="https://www.rnz.co.nz/news/political",
        kind="public_broadcaster",
        leaning_category="decisions",
        scope="nz",
    ),
    Source(
        id="rte-politics",
        name="RTÉ News: Politics",
        feed_url="https://www.rte.ie/feeds/rss/?index=/news/politics/",
        homepage="https://www.rte.ie/news/politics/",
        kind="public_broadcaster",
        leaning_category="decisions",
        scope="ie",
    ),
    Source(
        id="quanta",
        name="Quanta Magazine",
        feed_url="https://api.quantamagazine.org/feed/",
        homepage="https://www.quantamagazine.org",
        kind="science",
        leaning_category="deep_dives",
    ),
    Source(
        id="science-news",
        name="Science News",
        feed_url="https://www.sciencenews.org/feed",
        homepage="https://www.sciencenews.org",
        kind="science",
        leaning_category="deep_dives",
    ),
    Source(
        id="good-news-network",
        name="Good News Network",
        feed_url="https://www.goodnewsnetwork.org/feed/",
        homepage="https://www.goodnewsnetwork.org",
        kind="solutions_journalism",
        leaning_category="good_news",
    ),
    # Paused 2026-12-24 (#404): ABC Australia's terms keep its content to "personal,
    # non-commercial use", with no derivative works without its written permission. Knowable's
    # republishing rules ask for its approval before a headline is changed, and allow no
    # "automatic or wholesale" republishing. CBC's terms (section 2b, read 2027-01-01) say any
    # use of its feeds "other than for private purposes" needs an agreement with it. Their words
    # are in the wiki (Editorial Policy Review). With these, every country's public broadcaster is
    # paused.
    Source(
        id="cbc-politics",
        name="CBC News: Politics",
        feed_url="https://www.cbc.ca/webfeed/rss/rss-politics",
        homepage="https://www.cbc.ca/news/politics",
        kind="public_broadcaster",
        leaning_category="decisions",
        scope="ca",
    ),
    Source(
        id="abc-au-politics",
        name="ABC News (Australia): Politics",
        feed_url="https://www.abc.net.au/news/feed/1534/rss.xml",
        homepage="https://www.abc.net.au/news/politics",
        kind="public_broadcaster",
        leaning_category="decisions",
        scope="au",
    ),
    Source(
        id="knowable",
        name="Knowable Magazine",
        feed_url="https://knowablemagazine.org/rss",
        homepage="https://knowablemagazine.org",
        kind="science",
        leaning_category="deep_dives",
    ),
    # Paused 2026-12-26 (#404), before asking it for permission: its AI policy of April 2026 says it
    # won't let AI "scrape or datamine" its content, and NoNews sends the feed's text to Claude.
    # The words come from a page-reading tool, and a second check didn't find them.
    Source(
        id="reasons-to-be-cheerful",
        name="Reasons to be Cheerful",
        feed_url="https://reasonstobecheerful.world/feed/",
        homepage="https://reasonstobecheerful.world",
        kind="solutions_journalism",
        leaning_category="good_news",
    ),
)

# No longer fetched. Kept only so the classifier eval cases taken from their feeds still name
# the outlet they came from, and stories already published from them still name it
# (ALL_SOURCES_BY_ID). Articles of theirs not yet judged are rejected as source_removed, like
# those of any source taken off the allowlist.
RETIRED_SOURCES: tuple[Source, ...] = (
    # Removed 2026-12-07 (#75): its feed answers servers with a bot check instead of the feed,
    # and most of what it carried was punditry, rumor and betting.
    Source(
        id="espn",
        name="ESPN",
        feed_url="https://www.espn.com/espn/rss/news",
        homepage="https://www.espn.com",
        kind="sports_media",
        leaning_category="sports",
    ),
)

# --- Local: laws enacted by U.S. state legislatures, from Open States (states.py) ---
US_STATES: dict[str, str] = {
    "al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California",
    "co": "Colorado", "ct": "Connecticut", "de": "Delaware", "dc": "District of Columbia",
    "fl": "Florida", "ga": "Georgia", "hi": "Hawaii", "id": "Idaho", "il": "Illinois",
    "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana",
    "me": "Maine", "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota",
    "ms": "Mississippi", "mo": "Missouri", "mt": "Montana", "ne": "Nebraska", "nv": "Nevada",
    "nh": "New Hampshire", "nj": "New Jersey", "nm": "New Mexico", "ny": "New York",
    "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma",
    "or": "Oregon", "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina",
    "sd": "South Dakota", "tn": "Tennessee", "tx": "Texas", "ut": "Utah", "vt": "Vermont",
    "va": "Virginia", "wa": "Washington", "wv": "West Virginia", "wi": "Wisconsin",
    "wy": "Wyoming",
}  # fmt: skip

STATE_SOURCES: tuple[Source, ...] = tuple(
    Source(
        id=f"{code}-legislature",
        name="Council of the District of Columbia" if code == "dc" else f"{name} Legislature",
        feed_url="",  # fetched through the Open States API, not a feed
        homepage=f"https://openstates.org/{code}/",
        kind="primary",
        leaning_category="decisions",
        scope=f"us-{code}",
    )
    for code, name in US_STATES.items()
)


# --- Local: decisions by U.S. city councils, from the Legistar Web API or a city's own
# system (cities.py) ---
@dataclass(frozen=True)
class City:
    slug: str  # the last part of the region code: "us-wa-seattle"
    name: str  # "Seattle"
    state: str  # postal code, a key of US_STATES
    council: str  # the source name readers see
    client: str  # Legistar's name for the city: webapi.legistar.com/v1/<client>
    # Item types that are council decisions, exactly as the city names them. Each city names
    # its own ("Ordinance (Ord)", "City Resolution", "Bill"); minutes, appointments,
    # proclamations, reports and appeals are left out.
    types: frozenset[str]
    site: str = ""  # the public Legistar site, when it isn't <client>.legistar.com
    # Link through Legistar's gateway, which takes the API's item ID. New York's public site
    # numbers items differently from its API, so LegislationDetail links fail there.
    gateway: bool = False
    # A field with a plain-language summary of the item, for cities that fill one in.
    summary_field: str | None = None
    # The environment variable with the city's API token, for the few cities that require one.
    # A city without its token is skipped.
    key_env: str | None = None
    # Where the city's records come from: Legistar, Chicago's own eLMS (the City Clerk's
    # system since 2023), or minutes: Houston's (the City Secretary's PDFs), Mesa's (the City
    # Clerk's PDFs), and Sacramento's and San José's (PDFs attached in their Legistar).
    system: Literal["legistar", "elms", "houston", "mesa", "sacramento", "sanjose"] = "legistar"
    # eLMS only: categories of routine items to leave out, matched at the start of the item's
    # category. Chicago's types are broad ("Ordinance" covers a disabled parking permit and a
    # citywide rule), so its routine bulk is left out by category instead.
    skip_categories: tuple[str, ...] = ()
    # How far back each poll looks before the city's last answer, and how often the city is
    # asked, when they differ from every city's (pipeline.CITY_LOOKBACK, CITY_EVERY). Minutes
    # come weeks late.
    lookback: timedelta | None = None
    every: timedelta | None = None
    # The mayor's veto (#273). `veto_days` is how long the mayor has to sign or veto what the
    # council passed; None means the mayor has no veto. A decision the mayor can veto is still
    # published at the council's vote, and carries a "waiting for the mayor" note until that
    # time has passed (cities.mayor_until). `veto_types` are the item types that go to the
    # mayor, when not all of the city's do (Seattle's resolutions don't). `veto_title` is text
    # an item's title carries when the mayor can veto it, in a city that marks them (Fresno).
    veto_days: int | None = None
    veto_types: frozenset[str] | None = None
    veto_title: str | None = None
    # The item's status doesn't show a veto, only its history does (#285), so the history of each
    # story NoNews published there is read too (pipeline.withdraw_vetoed). Seen in Seattle, whose
    # status stays "Passed" or becomes "Did Not Pass". Columbus and Kansas City have no status for
    # a veto. Milwaukee last used its "Vetoed" in 1998, and no Nashville item has it.
    veto_in_history: bool = False
    # The open licence the city's records are reused under, for a city that gives one (#439).
    licence: Licence | None = None

    @property
    def scope(self) -> str:
        return f"us-{self.state}-{self.slug}"

    @property
    def homepage(self) -> str:
        return self.site or f"https://{self.client}.legistar.com"

    @property
    def service(self) -> str:
        """The service NoNews asks for the city's records. Sacramento's and San José's minutes
        are attached in their Legistar, so they're asked of Legistar's Web API too."""
        return "legistar" if self.system in {"legistar", "sacramento", "sanjose"} else self.system


def _types(*names: str) -> frozenset[str]:
    return frozenset(names)


# Chicago's routine items, by eLMS category: about 85% of what its council passes (4,976 of
# 5,877 decisions in 2026 to December 5), none of which changes things for many residents.
# Everything else (zoning, code amendments, property sales, agreements, settlements, budgets)
# goes to the screen like any city's items.
CHICAGO_ROUTINE = (
    "PARKING",  # disabled and residential permit parking, meters, loading zones: one block each
    "Various - PARKING",
    "TRAFFIC",  # one stop sign or one-way street
    "Various - TRAFFIC",
    "SIGNS/SIGNBOARDS",  # permits for one business's sign
    "COMMENDATIONS & DECLARATIONS",
    "TRIBUTES",
    "STREETS | Honorary Designations",
    "ALLEY | Ingress/Egress",  # one business's driveway
    "CLAIMS",
    "JOURNAL CORRECTIONS",
    "CITY COUNCIL | REGULAR MEETINGS",  # setting the next meeting's time
    "PROPERTY | Plats",
    "HISTORICAL LANDMARKS | Permit Fee Waivers",
)

# Mesa's Policies & Disclaimer page (mesaaz.gov/Government/Policies-Disclaimer, read 2026-12-24):
# "Content on City of Mesa websites and social media pages is governed by a Creative Commons
# Attribution-Noncommercial-Share Alike 3.0 United States licensing." It gives no words for the
# credit, so these follow the licence's: the author, the work and that NoNews's story is based on
# it (section 4(d)), and that the story is under the same licence (4(b), share-alike), which the
# owner chose on 2026-12-28 (#404). It's noncommercial too: a paid feed can't carry these stories.
MESA_LICENCE = Licence(
    name="Creative Commons Attribution-NonCommercial-ShareAlike 3.0 United States",
    url="https://creativecommons.org/licenses/by-nc-sa/3.0/us/",
    credit="This story is based on the Mesa City Council's minutes, by the City of Mesa, and is "
    "shared under the same licence.",
)

# Large cities whose records say what passed. Mesa's, Sacramento's and San José's Legistar have
# agendas only, so their decisions come from minutes (#102, #103, #104). Not here: Los Angeles,
# which has no usable source yet (#100). The lists of types were checked against each city's
# November 2026 records (New York's, Chicago's, Houston's, Mesa's, Sacramento's and San José's
# in December); Philadelphia's are unchecked until its token arrives (#81).
#
# Each mayor's veto (veto_days, veto_types) comes from the research on #273: charters and state
# law where they could be read, news reports where they couldn't. Unverified there: Kansas
# City's days (4 to 7), Louisville's (no number in the statute; 10 by the mayor's office),
# Saint Paul's (5 business days) and Fresno's (10). Three windows are counted in council
# meetings, so their days are a round figure: Baltimore (three meetings), Chicago (the next
# meeting) and Nashville (the next meeting ten or more days on). Milwaukee's budget isn't among
# its veto_types: the mayor vetoes lines of it most years, and its history says "VETOED" for each
# line, but the budget itself passes. No mayoral veto: Houston,
# Mesa, Phoenix, Sacramento and San José, and Oakland until Measure EE (2026) takes effect.
CITIES: tuple[City, ...] = (
    City("baltimore", "Baltimore", "md", "Baltimore City Council", "baltimore",
         _types("Ordinance", "City Council Resolution", "Mayor and City Council Res."),
         veto_days=42),
    City("boston", "Boston", "ma", "Boston City Council", "boston",
         _types("Mayor Order", "Council Order", "Council Home Rule Petition",
                "Council Legislative Resolution"), veto_days=15),
    City("chicago", "Chicago", "il", "Chicago City Council", "chicago",
         _types("Ordinance", "Resolution", "Order"), site="https://chicityclerkelms.chicago.gov",
         system="elms", skip_categories=CHICAGO_ROUTINE, veto_days=30),
    City("columbus", "Columbus", "oh", "Columbus City Council", "columbus",
         _types("Ordinance", "Resolution"), veto_days=10, veto_in_history=True),
    City("denver", "Denver", "co", "Denver City Council", "denver", _types("Bill", "Resolution"),
         veto_days=5, veto_types=_types("Bill")),
    City("fresno", "Fresno", "ca", "Fresno City Council", "fresno", _types("Action Item"),
         veto_days=10, veto_title="subject to mayor"),
    City("houston", "Houston", "tx", "Houston City Council", "houston",
         _types("Ordinance", "Resolution"), site="https://www.houstontx.gov/citysec",
         system="houston", lookback=timedelta(days=45), every=timedelta(days=1)),
    City("kansascity", "Kansas City", "mo", "Kansas City Council", "kansascity",
         _types("Ordinance", "Resolution"), veto_days=7, veto_in_history=True),
    City("louisville", "Louisville", "ky", "Louisville Metro Council", "louisville",
         _types("Ordinance", "Resolution"), veto_days=10),
    City("madison", "Madison", "wi", "Madison Common Council", "madison",
         _types("Ordinance", "Resolution"), veto_days=5),
    City("mesa", "Mesa", "az", "Mesa City Council", "mesa", _types("Ordinance", "Resolution"),
         site="https://apps.mesaaz.gov/meetingarchive", system="mesa",
         lookback=timedelta(days=45), every=timedelta(days=1), licence=MESA_LICENCE),
    City("milwaukee", "Milwaukee", "wi", "Milwaukee Common Council", "milwaukee",
         _types("Ordinance", "Charter Ordinance", "Resolution", "Resolution-Immediate Adoption",
                "Budget"), veto_days=5, veto_in_history=True,
         veto_types=_types("Ordinance", "Charter Ordinance", "Resolution",
                           "Resolution-Immediate Adoption")),
    City("nashville", "Nashville", "tn", "Metro Nashville Council", "nashville",
         _types("Bill", "Resolution"), veto_days=24, veto_in_history=True),
    City("newark", "Newark", "nj", "Newark Municipal Council", "newark",
         _types("Ordinance", "Resolution"), veto_days=10, veto_types=_types("Ordinance")),
    City("nyc", "New York City", "ny", "New York City Council", "nyc",
         _types("Introduction", "Resolution"), site="https://legistar.council.nyc.gov",
         gateway=True, summary_field="MatterEXText5", key_env="LEGISTAR_TOKEN_NYC",
         veto_days=30, veto_types=_types("Introduction")),
    City("oakland", "Oakland", "ca", "Oakland City Council", "oakland",
         _types("City Resolution", "Ordinance")),
    City("philadelphia", "Philadelphia", "pa", "Philadelphia City Council", "phila",
         _types("Bill", "Resolution"), key_env="LEGISTAR_TOKEN_PHILA",
         veto_days=10, veto_types=_types("Bill")),
    City("phoenix", "Phoenix", "az", "Phoenix City Council", "phoenix",
         _types("Ordinance-S", "Ordinance-G", "Resolution")),
    City("pittsburgh", "Pittsburgh", "pa", "Pittsburgh City Council", "pittsburgh",
         _types("Ordinance", "Resolution"), veto_days=10),
    City("richmond", "Richmond", "va", "Richmond City Council", "richmondva",
         _types("Ordinance", "Resolution"), veto_days=14, veto_types=_types("Ordinance")),
    City("sacramento", "Sacramento", "ca", "Sacramento City Council", "sacramento",
         _types("Ordinance", "Resolution"), system="sacramento", lookback=timedelta(days=90),
         every=timedelta(days=1)),
    City("sanjose", "San José", "ca", "San José City Council", "sanjose",
         _types("Ordinance", "Resolution"), system="sanjose", lookback=timedelta(days=45),
         every=timedelta(days=1)),
    City("seattle", "Seattle", "wa", "Seattle City Council", "seattle",
         _types("Ordinance (Ord)", "Resolution (Res)"),
         veto_days=10, veto_types=_types("Ordinance (Ord)"), veto_in_history=True),
    City("stpaul", "Saint Paul", "mn", "Saint Paul City Council", "stpaul",
         _types("Ordinance", "Resolution", "Resolution-Public Hearing"), veto_days=7),
)  # fmt: skip
CITIES_BY_SLUG: dict[str, City] = {c.slug: c for c in CITIES}

CITY_SOURCES: tuple[Source, ...] = tuple(
    Source(
        id=f"{c.slug}-council",
        name=c.council,
        feed_url="",  # fetched through the Legistar Web API, eLMS or minutes, not a feed
        homepage=c.homepage,
        kind="primary",
        leaning_category="decisions",
        scope=c.scope,
        licence=c.licence,
    )
    for c in CITIES
)

# Cities that get no decisions for now, so readers aren't offered them (#283, #81). Their
# councils stay in /v1/sources but are marked `offered: false`, so the app's city picker doesn't
# offer them (About still lists them, since their stories still reach readers). Nothing else
# changes: the worker still asks every city it has a token for, so `nonews sources` shows
# when one answers again, and a reader who picked one before keeps it. To offer them again,
# take the service or the city out of its set below.
#
# Services that refuse NoNews, by City.service. None now. "legistar" was here while its Web API
# answered 403 to every request, from about 2026-12-08 until NoNews asked it under its bare name on
# 2026-12-26 (fetch.LEGISTAR_USER_AGENT, #283). Holding it holds Sacramento and San José too.
SERVICES_ON_HOLD: frozenset[str] = frozenset()
# Cities whose token the server hasn't got, or that is refused. Philadelphia has none, so it's never
# asked (#81). New York was here until 2026-12-26, when the server got an answer with its token
# (#283). The API isn't given the tokens (deploy/compose.yaml), so it can't tell by itself.
TOKENS_NOT_SET: frozenset[str] = frozenset({"philadelphia"})


def on_hold(city: City) -> bool:
    """Whether readers aren't offered the city for now (SERVICES_ON_HOLD, TOKENS_NOT_SET)."""
    return city.service in SERVICES_ON_HOLD or city.slug in TOKENS_NOT_SET


# The councils of the cities on hold: marked not offered in /v1/sources.
HELD_SOURCE_IDS: frozenset[str] = frozenset(f"{c.slug}-council" for c in CITIES if on_hold(c))

# legislation.gov.au/terms-of-use gives these words for content that was changed.
AU_REGISTER_LICENCE = Licence(
    name="Creative Commons Attribution 4.0",
    url="https://creativecommons.org/licenses/by/4.0/",
    credit="Based on content from the Federal Register of Legislation at {date}. For the latest "
    "information on Australian Government legislation please go to https://www.legislation.gov.au.",
)
# The licence gives no words: it asks to name the Houses, keep their copyright notice and refer
# to the licence, which builds on Creative Commons Attribution 4.0.
IE_OIREACHTAS_LICENCE = Licence(
    name="Oireachtas (Open Data) PSI Licence",
    url="https://www.oireachtas.ie/en/open-data/license/",
    credit="Contains information from the Houses of the Oireachtas, © Houses of the Oireachtas.",
)
# The licence's own words, for a provider that gives none.
UK_LICENCE = Licence(
    name="Open Government Licence v3.0",
    url="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
    credit="Contains public sector information licensed under the Open Government Licence v3.0.",
)

# --- Other countries: Acts newly enacted by their national parliaments (national_laws.py),
# shown only to readers in that country (#222, #223, #224, #218). Each name says the country: the
# classifier sees a source's name and kind, not its scope. ---
NATIONAL_LAW_SOURCES: tuple[Source, ...] = (
    Source(
        id="ca-parliament",
        name="Parliament of Canada",
        feed_url="",  # fetched through LEGISinfo's JSON list of bills, not a feed
        homepage="https://www.parl.ca/legisinfo/en/bills",
        kind="primary",
        leaning_category="decisions",
        scope="ca",
    ),
    Source(
        id="au-legislation",
        name="Federal Register of Legislation (Australia)",
        feed_url="",  # fetched through the register's API, not a feed
        homepage="https://www.legislation.gov.au",
        kind="primary",
        leaning_category="decisions",
        scope="au",
        outlet="Federal Register of Legislation",
        licence=AU_REGISTER_LICENCE,
    ),
    Source(
        id="ie-oireachtas",
        name="Houses of the Oireachtas (Ireland)",
        feed_url="",  # fetched through the Oireachtas API, not a feed
        homepage="https://www.oireachtas.ie/en/bills/",
        kind="primary",
        leaning_category="decisions",
        scope="ie",
        licence=IE_OIREACHTAS_LICENCE,
    ),
    Source(
        id="gb-legislation",
        name="legislation.gov.uk (United Kingdom)",
        feed_url="",  # its Atom feed of UK Public General Acts is read by national_laws.py
        homepage="https://www.legislation.gov.uk/ukpga",
        kind="primary",
        leaning_category="decisions",
        scope="gb",
        licence=UK_LICENCE,
    ),
)

# --- Other countries: new regulations (regulations.py), shown only to readers in that country,
# like its Acts (#289). Routine titles are rejected by the owner's rules without a classifier
# call. Each name says the country and that these are regulations. ---
REGULATION_SOURCES: tuple[Source, ...] = (
    Source(
        id="ca-gazette",
        name="Canada Gazette, Part II (Canada's regulations)",
        feed_url="",  # its feed lists issues, not regulations: read by canada_gazette.py
        homepage="https://gazette.gc.ca/rp-pr/p2/index-eng.html",
        kind="primary",
        leaning_category="decisions",
        scope="ca",
    ),
    Source(
        id="au-instruments",
        name="Federal Register of Legislation (Australia's regulations and other instruments)",
        feed_url="",  # fetched through the register's API, not a feed
        homepage="https://www.legislation.gov.au",
        kind="primary",
        leaning_category="decisions",
        scope="au",
        outlet="Federal Register of Legislation",
        licence=AU_REGISTER_LICENCE,
    ),
)

# Regular-season final scores from BALLDONTLIE (results.py), for followers of the teams.
# These four leagues are on its free tier; others need a paid plan per league. The Premier
# League's come from football-data.org's free tier (football_data.py, #74).
RESULTS_LEAGUES = {
    "nba": "NBA",
    "nfl": "NFL",
    "mlb": "MLB",
    "wnba": "WNBA",
    "premier-league": "Premier League",
}
RESULTS_HOMEPAGES = {
    "premier-league": "https://www.football-data.org/",
    "champions-league": "https://www.football-data.org/",
    "college-football": "https://collegefootballdata.com/",
    "college-basketball": "https://collegebasketballdata.com/",
}

RESULTS_SOURCES: tuple[Source, ...] = tuple(
    Source(
        id=f"results-{league}",
        name=f"{label} results",
        feed_url="",  # fetched through a scores API, not a feed
        homepage=RESULTS_HOMEPAGES.get(league, "https://www.balldontlie.io/"),
        kind="results",
        leaning_category="sports",
        league=league,
    )
    for league, label in RESULTS_LEAGUES.items()
)
# Playoff games, for everyone: the editorial policy counts a postseason game as significant, and
# with BBC Sport and NPR Sports paused (#389) no feed carries them (#404). BALLDONTLIE's leagues,
# from football-data.org the Champions League's knockout rounds (the policy counts international
# competitions too), from College Football Data the College Football Playoff (college_football.py,
# #461), and from College Basketball Data the men's NCAA tournament, from the Sweet 16 on
# (college_basketball.py, #464). The Premier League has no playoffs.
POSTSEASON_LEAGUES = {
    "nba": "NBA playoffs",
    "nfl": "NFL playoffs",
    "mlb": "MLB playoffs",
    "wnba": "WNBA playoffs",
    "champions-league": "Champions League knockout rounds",
    "college-football": "College Football Playoff",
    "college-basketball": "NCAA men's basketball tournament",
}
POSTSEASON_SOURCES: tuple[Source, ...] = tuple(
    Source(
        id=f"playoffs-{league}",
        name=name,
        feed_url="",  # fetched through a scores API, not a feed
        homepage=RESULTS_HOMEPAGES.get(league, "https://www.balldontlie.io/"),
        kind="results",
        leaning_category="sports",
        league=league,
        postseason=True,
    )
    for league, name in POSTSEASON_LEAGUES.items()
)


def us_local(scope: str | None) -> bool:
    """Whether a scope is a U.S. state or city ("us-oh"), not another country ("gb")."""
    return scope is not None and scope.startswith("us-")


SOURCES_BY_ID: dict[str, Source] = {
    s.id: s
    for s in (
        *SOURCES,
        *STATE_SOURCES,
        *CITY_SOURCES,
        *NATIONAL_LAW_SOURCES,
        *REGULATION_SOURCES,
        *RESULTS_SOURCES,
        *POSTSEASON_SOURCES,
    )
}

# Every source on the list, paused or retired from it: for articles already stored, and eval
# cases, that came from one. Fetching and classifying use SOURCES_BY_ID.
ALL_SOURCES_BY_ID: dict[str, Source] = {
    **SOURCES_BY_ID,
    **{s.id: s for s in (*PAUSED_SOURCES, *RETIRED_SOURCES)},
}
