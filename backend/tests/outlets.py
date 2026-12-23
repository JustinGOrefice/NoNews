"""Stand-in news outlets, for a test that only needs "a national outlet" or two. Real ones come
and go from the source list, and pausing one mustn't break tests that aren't about it (#389).
conftest.py lists them for every test; the recorded ingest and the app's tests use real ones."""

from nonews.sources import ALL_SOURCES_BY_ID, SOURCES_BY_ID, Source


def _outlet(name: str, host: str, outlet: str | None = None) -> Source:
    return Source(
        id=name.lower().replace(" ", "-"),
        name=name,
        feed_url=f"https://{host}.example.org/rss.xml",
        homepage=f"https://{host}.example.org",
        kind="public_broadcaster",
        leaning_category="decisions",
        outlet=outlet,
    )


STAND_INS = (
    _outlet("Example News", "news", "Example"),
    _outlet("Example Health", "health", "Example"),  # a second feed of the same outlet
    _outlet("Example Herald", "herald"),  # another outlet
    _outlet("Example Journal", "journal"),  # and a third
)


def register() -> None:
    for source in STAND_INS:
        SOURCES_BY_ID[source.id] = ALL_SOURCES_BY_ID[source.id] = source
