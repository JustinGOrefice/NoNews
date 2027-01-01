"""The editor's email about sources that keep failing (#467): when it goes and what it says. Mail is
never sent: a fake takes each email."""

import logging
from datetime import UTC, datetime, timedelta
from email.message import Message
from urllib.error import HTTPError

import httpcore
import httpx
import pytest

from nonews import pipeline
from nonews.alerts import SOURCE_FAILING_FOR, SourceAlert
from nonews.pipeline import IngestReport
from nonews.sources import SOURCES_BY_ID
from nonews.states import OpenStates
from tests.test_city_vetoes import SEATTLE, Vetoes, answered, publish
from tests.test_ops import Clock, make_worker
from tests.test_report_alerts import SETTINGS, Outbox, body

START = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
HOUR, DAY = timedelta(hours=1), timedelta(days=1)
REFUSED = "LegistarError: Legistar nyc answered 403"


def fail(store, source_id, since, until, error=REFUSED):
    """Every poll of a source fails, 6 hours apart, from `since` to `until`."""
    at = since
    while at <= until:
        store.fetch_failed(source_id, error, at)
        at += 6 * HOUR


@pytest.fixture
def outbox():
    return Outbox()


@pytest.fixture
def alert(store, outbox):
    return SourceAlert(store, SETTINGS, outbox)


def test_a_source_failing_for_three_days_is_one_email(store, alert, outbox):
    store.fetch_ok("nyc-council", START - 6 * HOUR)
    fail(store, "nyc-council", START, START + 3 * DAY)
    assert not alert.check(START + 3 * DAY - HOUR)
    assert outbox.sent == []
    assert alert.check(START + 3 * DAY)
    (message,) = outbox.sent
    assert message["To"] == "editor@example.com"
    assert message["Subject"] == "NoNews: 1 source has been failing for 3 days or more"
    assert body(message).startswith(
        "1 source has been failing for 3 days or more:\n"
        "\n"
        "New York City Council (nyc-council): since 2026-12-20, last worked 2026-12-20\n"
        "    LegistarError: Legistar nyc answered 403\n"
        "\n"
        "You won't be emailed about this again unless it works and then fails for as long.\n"
        "\n"
        "A 401 or 403 means"
    )
    assert "docker compose exec api nonews sources" in body(message)


def test_the_same_failure_is_emailed_once(store, alert, outbox):
    fail(store, "nyc-council", START, START + 20 * DAY)
    assert alert.check(START + 20 * DAY)
    assert not alert.check(START + 20 * DAY + HOUR)
    fail(store, "nyc-council", START + 21 * DAY, START + 40 * DAY)
    assert not alert.check(START + 40 * DAY)
    assert len(outbox.sent) == 1


def test_a_source_that_works_again_and_fails_again_is_a_new_email(store, alert, outbox):
    fail(store, "nyc-council", START, START + 3 * DAY)
    assert alert.check(START + 3 * DAY)
    store.fetch_ok("nyc-council", START + 4 * DAY)
    assert not alert.check(START + 4 * DAY)
    again = START + 5 * DAY
    fail(store, "nyc-council", again, again + 4 * DAY)
    fail(store, "boston-council", again + HOUR, again + 4 * DAY)
    assert not alert.check(again + 2 * DAY)
    assert alert.check(again + 3 * DAY)
    assert "since 2026-12-25, last worked 2026-12-24" in body(outbox.sent[1])
    # The second email counts towards the one a day, and its failure isn't emailed again either.
    assert not alert.check(again + 3 * DAY + HOUR)
    assert alert.check(again + 4 * DAY)
    assert "boston-council" in body(outbox.sent[2])
    assert "nyc-council" not in body(outbox.sent[2])


def test_a_source_that_recovers_in_time_is_never_emailed(store, alert, outbox):
    for start in (START, START + 3 * DAY, START + 6 * DAY):
        fail(store, "nyc-council", start, start + 2 * DAY)
        assert not alert.check(start + 2 * DAY)
        store.fetch_ok("nyc-council", start + 2 * DAY + HOUR)
        assert not alert.check(start + 2 * DAY + HOUR)
    assert outbox.sent == []


def test_a_service_that_goes_down_is_at_most_an_email_a_day(store, alert, outbox):
    """Its cities reach three days hours apart: the late ones share the next day's email."""
    late = {"denver-council": 1, "boston-council": 5, "sanjose-council": 20}
    end = START + 5 * DAY
    fail(store, "seattle-council", START, end)
    for source_id, hours in late.items():
        fail(store, source_id, START + hours * HOUR, end)
    fail(store, "nih", START + 26 * HOUR, end)  # due 2 hours after the second email: the day after
    at, sent = START + 3 * DAY, []
    while at <= end:
        if alert.check(at):
            sent.append(at)
        at += HOUR / 2
    assert sent == [START + 3 * DAY, START + 4 * DAY, START + 5 * DAY]
    first, second, third = (body(m) for m in outbox.sent)
    assert "seattle-council" in first
    assert not any(source_id in first for source_id in late)
    assert outbox.sent[1]["Subject"] == "NoNews: 3 sources have been failing for 3 days or more"
    assert all(source_id in second for source_id in late)
    assert "seattle-council" not in second
    assert "unless one works and then" in second
    assert "(nih)" in third


def test_a_failed_send_is_tried_again_and_nothing_is_marked_sent(store, alert, outbox, caplog):
    fail(store, "nyc-council", START, START + 3 * DAY)
    outbox.fail = True
    assert not alert.check(START + 3 * DAY)
    assert "couldn't email the editor about failing sources: nyc-council: " in caplog.text
    assert store.sources_alerted() == ({}, None)
    outbox.fail = False
    with caplog.at_level(logging.INFO):
        assert alert.check(START + 3 * DAY + HOUR / 2)
    assert "emailed the editor about failing sources: nyc-council" in caplog.text


def test_paused_and_unasked_sources_arent_emailed(store, alert, outbox):
    fail(store, "bbc-world", START, START + 9 * DAY)  # paused since (#389)
    fail(store, "espn", START, START + 9 * DAY)  # retired
    fail(store, "nyc-council", START, START + 6 * DAY)  # its token was then removed
    assert not alert.check(START + 9 * DAY)
    assert outbox.sent == []


def test_an_apis_rate_limit_isnt_a_failing_source(store, alert):
    """NoNews used up its own quota: the source isn't broken (pipeline.failed)."""
    request = httpx.Request("GET", "https://example.org")
    for hours in range(0, 96, 6):
        limited = httpx.HTTPStatusError(
            "429", request=request, response=httpx.Response(429, request=request)
        )
        now = START + hours * HOUR
        pipeline.failed(store, IngestReport(), "ny-legislature", limited, now)
    assert not alert.check(START + 4 * DAY)


def test_a_city_rate_limited_for_days_is_a_failing_source(store, alert, outbox):
    """#489: its service publishes no quota, so like a feed it's turning NoNews away. So is one
    that does it to a city's veto check alone."""
    request = httpx.Request("GET", "https://example.org")
    limited = httpx.HTTPStatusError(
        "Legistar boston answered 429", request=request, response=httpx.Response(429)
    )
    for hours in range(0, 78, 6):
        now = START + hours * HOUR
        pipeline.failed(store, IngestReport(), "boston-council", limited, now)
        pipeline.failed(
            store, IngestReport(), "denver-council", limited, now, check="veto:denver-council"
        )
    assert alert.check(START + 3 * DAY)
    assert "Legistar boston answered 429" in body(outbox.sent[0])
    assert "denver-council veto check" in body(outbox.sent[0])


def test_a_feed_that_answers_429_is_a_failing_source(store, alert, outbox):
    """NoNews has no quota at a feed, so the site is turning it away."""
    for hours in range(0, 78, 6):
        limited = HTTPError("https://example.org/feed", 429, "Too Many Requests", Message(), None)
        pipeline.failed(store, IngestReport(), "nih", limited, START + hours * HOUR)
    assert alert.check(START + 3 * DAY)
    assert "HTTP Error 429: Too Many Requests" in body(outbox.sent[0])


def test_a_refused_open_states_key_says_no_state_is_read(store, alert, outbox):
    """The run stops at the first refusal, so only that state is known to fail (#182)."""

    def refuse(request):
        return httpx.Response(401, json={"detail": "Invalid API key"})

    states = OpenStates("key", httpx.Client(transport=httpx.MockTransport(refuse)), gap_s=0)
    for hours in range(0, 78, 6):
        pipeline.fetch_state_laws(store, states, IngestReport(), START + hours * HOUR)
    assert alert.check(START + 3 * DAY)
    text = body(outbox.sent[0])
    assert outbox.sent[0]["Subject"] == "NoNews: 1 source has been failing for 3 days or more"
    assert "no state's laws are being read" in text


def test_a_key_with_a_stray_space_isnt_emailed(store, alert, outbox):
    """httpx's error quotes the header it won't send, key and all."""
    transport = httpx.HTTPTransport()  # the real one, over a connection that goes nowhere
    transport._pool = httpcore.ConnectionPool(network_backend=httpcore.MockBackend([]))
    states = OpenStates("SECRET ", httpx.Client(transport=transport), gap_s=0)
    with pytest.raises(httpx.LocalProtocolError, match="SECRET"):
        states.enacted(SOURCES_BY_ID["al-legislature"], START)
    report = IngestReport()
    for hours in range(0, 78, 6):
        pipeline.fetch_state_laws(store, states, report, START + hours * HOUR)
    assert alert.check(START + 3 * DAY)
    assert "SECRET" not in body(outbox.sent[0])
    assert "check its API key in .env" in body(outbox.sent[0])
    assert "SECRET" not in str(report.source_errors)


def test_a_source_that_never_worked_and_an_error_over_several_lines(store, alert, outbox):
    fail(store, "nih", START, START + 3 * DAY, "HTTPError: 403\nBcc: x@example.net\r\n\u202eevil")
    assert alert.check(START + 3 * DAY)
    text = body(outbox.sent[0])
    assert "(nih): since 2026-12-20, no success recorded\n    HTTPError: 403 Bcc: x@exam" in text
    assert "\u202e" not in text
    assert outbox.sent[0]["Bcc"] is None


class City(Vetoes):
    """Seattle's council, whose decisions can fail to be read as well as its vetoes."""

    def __init__(self, *, down=None, error=None):
        super().__init__(error=error or down)
        self.down = down

    def passed(self, source, since, today):
        if self.down:
            raise self.down
        return super().passed(source, since, today)


def poll(store, cities, since, until, alert=None):
    """Ingest every 30 minutes, as the worker does, with a look for an email due after each."""
    at = since
    while at <= until:
        pipeline.fetch_city_decisions(store, cities, IngestReport(), at)
        if alert:
            alert.check(at)
        at += HOUR / 2


@pytest.mark.parametrize("error", [answered(403), answered(500), KeyError("MatterStatusName")])
def test_a_veto_check_that_keeps_failing_is_emailed(store, alert, outbox, error):
    """The city's decisions are read all the while, which used to start the 3 days again."""
    poll(store, Vetoes(error=error), START, START + 3 * DAY - HOUR / 2, alert)
    assert outbox.sent == []
    poll(store, Vetoes(error=error), START + 3 * DAY, START + 6 * DAY, alert)
    assert store.last_ok(SEATTLE.id) == START + 6 * DAY
    (message,) = outbox.sent  # once a failure
    assert message["Subject"] == "NoNews: 1 city check has been failing for 3 days or more"
    text = body(message)
    assert "\nSeattle City Council (seattle-council veto check): since 2026-12-20\n    " in text
    assert "works, a vetoed one can stay up as passed" in text


def test_a_veto_check_by_history_that_keeps_failing_is_emailed(store, alert, outbox):
    """The first half of the check, by status, works every day."""
    publish(store, "a", START - 5 * DAY)
    poll(store, Vetoes(history_error=answered(500)), START, START + 3 * DAY)
    assert alert.check(START + 3 * DAY)
    assert "(seattle-council veto check): since 2026-12-20" in body(outbox.sent[0])


def test_a_veto_check_that_works_again_ends_the_failure(store, alert, outbox):
    poll(store, Vetoes(error=answered(403)), START, START + 2 * DAY)
    poll(store, Vetoes(), START + 3 * DAY, START + 3 * DAY)
    assert store.failing_sources() == []
    assert not alert.check(START + 3 * DAY)
    assert outbox.sent == []


@pytest.mark.parametrize("error", [answered(403), answered(500), KeyError("MatterId")])
def test_a_city_that_is_down_is_emailed_for_the_city_only(store, alert, outbox, error):
    """A city that says no waits 6 hours, and is asked for its vetoes meanwhile: they fail too."""
    poll(store, City(), START - DAY, START - HOUR / 2, alert)
    cities = City(down=error)
    poll(store, cities, START, START + 5 * DAY, alert)
    (message,) = outbox.sent
    assert message["Subject"] == "NoNews: 1 source has been failing for 3 days or more"
    assert "(seattle-council): since 2026-12-20, last worked 2026-12-20" in body(message)
    assert "check" not in body(message)
    # Back again, its check has no old failure to be emailed about.
    poll(store, City(), START + 5 * DAY + HOUR / 2, START + 7 * DAY, alert)
    assert store.failing_sources() == []
    assert len(outbox.sent) == 1


def test_a_check_that_fails_on_after_its_city_is_back_counts_from_then(store, alert, outbox):
    poll(store, City(down=answered(403)), START, START + 5 * DAY, alert)
    assert len(outbox.sent) == 1
    back = START + 5 * DAY + 6 * HOUR
    poll(store, City(error=answered(403)), back, back + 3 * DAY - HOUR, alert)
    assert len(outbox.sent) == 1
    poll(store, City(error=answered(403)), back + 3 * DAY, back + 5 * DAY, alert)
    assert len(outbox.sent) == 2
    assert "(seattle-council veto check): since 2026-12-2" in body(outbox.sent[1])


def test_a_checks_failure_from_the_start_of_an_outage_isnt_dated_back(store, alert, outbox):
    """The outage reached the daily check before the next poll of the decisions, so the check's
    first refusal was kept. One more, once the city is back, isn't 6 days of failing."""
    store.mark_polled(f"legistar:{SEATTLE.id}", START - 3 * HOUR)
    store.fetch_ok(SEATTLE.id, START - 3 * HOUR)
    poll(store, City(down=answered(403)), START, START + 5 * DAY, alert)
    assert [f["source_id"] for f in store.failing_sources()] == [f"veto:{SEATTLE.id}", SEATTLE.id]
    assert "(seattle-council): since" in body(outbox.sent[0])
    back = START + 6 * DAY  # when the check is next asked, a day after its last refusal
    poll(store, City(error=answered(403)), START + 5 * DAY + HOUR / 2, back + 3 * DAY - HOUR, alert)
    assert len(outbox.sent) == 1
    poll(store, City(error=answered(403)), back + 3 * DAY - HOUR / 2, back + 4 * DAY, alert)
    assert len(outbox.sent) == 2
    assert "(seattle-council veto check): since 2026-12-26\n" in body(outbox.sent[1])


@pytest.mark.parametrize("day", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("missed", [1, 2, 3])
def test_a_refused_poll_at_the_checks_hour_doesnt_hide_its_failure(
    store, alert, outbox, day, missed
):
    """The city refuses one poll a day, just as its check falls due, for one to three days. The
    check's own refusal then isn't kept, but it never worked: one email, dated from the start."""
    at, refused = START, {START + (day + n) * DAY for n in range(missed)}
    while at <= START + 14 * DAY:
        cities = City(down=answered(403)) if at in refused else City(error=answered(403))
        poll(store, cities, at, at, alert)
        at += HOUR / 2
    (message,) = outbox.sent
    assert "(seattle-council veto check): since 2026-12-20\n" in body(message)


def test_a_check_of_a_city_not_asked_for_days_counts_from_when_it_is(store, alert, outbox):
    """Its token was removed, then set again: nothing failed, and nothing was read."""
    poll(store, City(error=answered(403)), START, START + DAY, alert)
    back = START + 9 * DAY
    poll(store, City(error=answered(403)), back, back + 3 * DAY - HOUR, alert)
    assert outbox.sent == []
    poll(store, City(error=answered(403)), back + 3 * DAY - HOUR / 2, back + 4 * DAY, alert)
    assert "(seattle-council veto check): since 2026-12-29\n" in body(outbox.sent[0])


def test_a_dropped_poll_of_the_city_doesnt_start_its_checks_days_again(store, alert, outbox):
    poll(store, City(error=answered(403)), START, START + DAY, alert)
    poll(store, City(down=answered(500)), START + 1.25 * DAY, START + 1.25 * DAY, alert)
    assert store.failing_since(SEATTLE.id) is not None
    poll(store, City(error=answered(403)), START + 1.25 * DAY + HOUR, START + 3 * DAY, alert)
    assert "(seattle-council veto check): since 2026-12-20\n" in body(outbox.sent[0])


def test_a_check_that_works_isnt_a_source_fetched(store):
    """/health reads the newest successful fetch of a source."""
    poll(store, City(), START, START)
    for check in ("veto", "override"):
        store.mark_polled(f"{check}:{SEATTLE.id}", START - DAY)
    poll(store, City(), START + HOUR, START + HOUR)  # the decisions aren't due
    assert store.last_polled(f"veto:{SEATTLE.id}") == START + HOUR
    assert store.last_fetch() == START


def test_a_failing_checks_city_that_goes_down_is_named_instead(store, alert, outbox):
    """The check failed first, and would reach 3 days just after its city went down."""
    poll(store, City(error=answered(403)), START, START + 3 * DAY - HOUR, alert)
    poll(store, City(down=answered(403)), START + 3 * DAY, START + 7 * DAY, alert)
    (message,) = outbox.sent
    assert "(seattle-council): since 2026-12-2" in body(message)
    assert "check)" not in body(message)


def test_a_city_that_is_down_isnt_said_to_be_read_beside_anothers_check(store, alert, outbox):
    fail(store, "boston-council", START, START + 3 * DAY)
    fail(store, "veto:denver-council", START, START + 3 * DAY)
    assert alert.check(START + 3 * DAY)
    assert "Where only\na check is named above, the city's decisions are still read." in body(
        outbox.sent[0]
    )


def test_sources_and_checks_share_an_email(store, alert, outbox):
    fail(store, "nih", START, START + 3 * DAY)
    fail(store, "veto:denver-council", START, START + 3 * DAY)
    fail(store, "override:denver-council", START, START + 3 * DAY)
    assert alert.check(START + 3 * DAY)
    subject = "3 sources or city checks have been failing for 3 days or more"
    assert outbox.sent[0]["Subject"] == f"NoNews: {subject}"
    text = body(outbox.sent[0])
    assert "Denver City Council (denver-council veto check): since 2026-12-20\n" in text
    assert "Denver City Council (denver-council override check): since 2026-12-20\n" in text
    assert not alert.check(START + 3 * DAY + HOUR)


def test_the_worker_emails_about_a_failing_source(store, outbox, tmp_path):
    clock = Clock(START + SOURCE_FAILING_FOR)
    fail(store, "nyc-council", START, clock())
    worker, _ = make_worker(store, tmp_path, clock)
    worker.alerts = [SourceAlert(store, SETTINGS, outbox)]
    worker.run(rounds=3)
    assert len(outbox.sent) == 1
