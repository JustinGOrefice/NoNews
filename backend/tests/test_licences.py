"""Sources under an open licence that asks for a credit (#404): every story from one carries it,
with a link to the licence, and the source list names the licence."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from nonews.api import create_app
from nonews.fetch import RawArticle
from nonews.sources import SOURCES_BY_ID
from tests.conftest import NOW
from tests.test_merge import add

UK = "Contains public sector information licensed under the Open Government Licence v3.0."
IE = "Contains information from the Houses of the Oireachtas, © Houses of the Oireachtas."
AU = (
    "Based on content from the Federal Register of Legislation at 2 December 2026. For the latest "
    "information on Australian Government legislation please go to https://www.legislation.gov.au."
)
CREDITS = {
    "gb-legislation": UK,
    "ie-oireachtas": IE,
    "au-legislation": AU,
    "au-instruments": AU,
    "global-voices": "This story by Lina Ma originally appeared on Global Voices.",
    "scidev-net": "This story by Lina Ma originally appeared on SciDev.Net.",
    "eu-commission": "Source: European Commission, © European Union.",
    "eu-court": "Source: Court of Justice of the European Union.",
    "ecdc": "Source: European Centre for Disease Prevention and Control, © ECDC.",
    "doc-nz": "Source: Department of Conservation (NZ).",
    "mesa-council": "This story is based on the Mesa City Council's minutes, by the City of Mesa, "
    "and is shared under the same licence.",
}
WRITER = "Lina Ma"
NAMES_WRITER = {"global-voices", "scidev-net"}  # their licences ask for the writer's name


def article(source_id, author=None):
    made = NOW - timedelta(days=2)
    url = "https://example.org/law"
    title = "Tenancy deposits are capped"
    return RawArticle("law", source_id, url, title, "", made, author=author)


@pytest.fixture
def api(store):
    return TestClient(create_app(store))


def test_a_share_alike_licence_is_passed_on():
    """A summary may count as a "condensation" under Mesa's licence, which has to go out under the
    same one, so the credit says it does (#404). The same goes for any share-alike licence."""
    licences = {s.id: s.licence for s in SOURCES_BY_ID.values() if s.licence}
    alike = {i: licence for i, licence in licences.items() if "-sa/" in licence.url}
    assert "mesa-council" in alike
    for licence in alike.values():
        assert "shared under the same licence" in licence.credit


def test_these_sources_ask_for_a_credit():
    assert {s.id for s in SOURCES_BY_ID.values() if s.licence} == set(CREDITS)


@pytest.mark.parametrize("source_id", CREDITS)
def test_a_story_carries_its_credit_in_the_feed_and_on_its_page(store, api, source_id):
    law = article(source_id, WRITER if source_id in NAMES_WRITER else None)
    store.add_raw([law], NOW)
    add(store, "law", source_id, law.title)  # its verdict: the credit says the day NoNews got it
    source = SOURCES_BY_ID[source_id]
    here = {"region": source.scope} if source.scope else {}
    [item] = api.get("/v1/feed/decisions", params=here).json()["items"]
    page = api.get("/v1/articles/law").json()
    for story in (item, page):
        assert story["credit"] == CREDITS[source_id]
        assert story["source"]["licence"] == {
            "name": source.licence.name,
            "url": source.licence.url,
        }
        assert not {"fetched_at", "author"} & set(story)


def test_only_a_licence_that_asks_for_the_writer_gets_one():
    named = {s.id for s in SOURCES_BY_ID.values() if s.licence and s.licence.names_writer}
    assert named == NAMES_WRITER


def test_the_credit_follows_the_feeds_byline(store, api):
    """No name when the feed gives none, and a name taken off the story comes off the credit."""
    store.add_raw([article("global-voices", WRITER)], NOW)
    add(store, "law", "global-voices", "Tenancy deposits are capped")
    assert store.apply_source_updates([article("global-voices")], NOW) == 0  # not a revision
    story = api.get("/v1/articles/law").json()
    assert story["credit"] == "This story originally appeared on Global Voices."
    assert story["corrections"] == []


def test_a_story_from_any_other_source_has_none(store, api):
    add(store, "n1", "example-news", "Senate passes farm bill")
    story = api.get("/v1/articles/n1").json()
    assert (story["credit"], story["source"]["licence"]) == (None, None)


def test_the_source_list_names_each_licence(api):
    listed = {s["id"]: s["licence"] for s in api.get("/v1/sources").json()}
    assert {i for i, licence in listed.items() if licence} == set(CREDITS)
    assert listed["gb-legislation"]["name"] == "Open Government Licence v3.0"
    assert listed["mesa-council"] == {
        "name": "Creative Commons Attribution-NonCommercial-ShareAlike 3.0 United States",
        "url": "https://creativecommons.org/licenses/by-nc-sa/3.0/us/",
    }
