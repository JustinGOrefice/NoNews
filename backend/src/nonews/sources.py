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
from typing import Literal

SourceKind = Literal[
    "primary", "public_broadcaster", "science", "solutions_journalism", "sports_media"
]


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    feed_url: str
    homepage: str
    kind: SourceKind
    # Hint only; the classifier makes the final category decision.
    leaning_category: Literal["decisions", "good_news", "deep_dives", "sports"]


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
        id="npr-politics",
        name="NPR Politics",
        feed_url="https://feeds.npr.org/1014/rss.xml",
        homepage="https://www.npr.org/sections/politics/",
        kind="public_broadcaster",
        leaning_category="decisions",
    ),
    Source(
        id="bbc-world",
        name="BBC News - World",
        feed_url="https://feeds.bbci.co.uk/news/world/rss.xml",
        homepage="https://www.bbc.com/news/world",
        kind="public_broadcaster",
        leaning_category="decisions",
    ),
    Source(
        id="pbs-newshour-politics",
        name="PBS NewsHour - Politics",
        feed_url="https://www.pbs.org/newshour/feeds/rss/politics",
        homepage="https://www.pbs.org/newshour/politics",
        kind="public_broadcaster",
        leaning_category="decisions",
    ),
    # --- Solutions journalism: people and places making progress ---
    Source(
        id="reasons-to-be-cheerful",
        name="Reasons to be Cheerful",
        feed_url="https://reasonstobecheerful.world/feed/",
        homepage="https://reasonstobecheerful.world",
        kind="solutions_journalism",
        leaning_category="good_news",
    ),
    Source(
        id="good-news-network",
        name="Good News Network",
        feed_url="https://www.goodnewsnetwork.org/feed/",
        homepage="https://www.goodnewsnetwork.org",
        kind="solutions_journalism",
        leaning_category="good_news",
    ),
    # --- Science and long-form explainers ---
    Source(
        id="quanta",
        name="Quanta Magazine",
        feed_url="https://api.quantamagazine.org/feed/",
        homepage="https://www.quantamagazine.org",
        kind="science",
        leaning_category="deep_dives",
    ),
    Source(
        id="knowable",
        name="Knowable Magazine",
        feed_url="https://knowablemagazine.org/rss",
        homepage="https://knowablemagazine.org",
        kind="science",
        leaning_category="deep_dives",
    ),
    Source(
        id="the-conversation",
        name="The Conversation",
        feed_url="https://theconversation.com/us/articles.atom",
        homepage="https://theconversation.com/us",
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
        id="nasa",
        name="NASA News Releases",
        feed_url="https://www.nasa.gov/news-release/feed/",
        homepage="https://www.nasa.gov/news/",
        kind="primary",
        leaning_category="deep_dives",
    ),
    # --- Sports: results, achievements, and decisions by governing bodies ---
    Source(
        id="bbc-sport",
        name="BBC Sport",
        feed_url="https://feeds.bbci.co.uk/sport/rss.xml",
        homepage="https://www.bbc.com/sport",
        kind="public_broadcaster",
        leaning_category="sports",
    ),
    Source(
        id="npr-sports",
        name="NPR Sports",
        feed_url="https://feeds.npr.org/1055/rss.xml",
        homepage="https://www.npr.org/sections/sports/",
        kind="public_broadcaster",
        leaning_category="sports",
    ),
    Source(
        id="espn",
        name="ESPN",
        feed_url="https://www.espn.com/espn/rss/news",
        homepage="https://www.espn.com",
        kind="sports_media",
        leaning_category="sports",
    ),
)

SOURCES_BY_ID: dict[str, Source] = {s.id: s for s in SOURCES}
