"""Private cost tracking: each Claude call's tokens and list-price dollars, and `nonews costs`."""

import json
import sys
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from nonews import cli, costs
from nonews.classify import Classifier
from nonews.costs import Meter, Usage, cost
from nonews.documents import DocumentFinder
from nonews.merge import ClaudeMatcher, Item
from tests.conftest import NOW
from tests.fakes import FakeBatchClient, FakeClient, fake_usage, review_json, verdict_json

MILLION = 1_000_000


def usage_rows(store):
    with store._conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM api_usage ORDER BY id")]


@pytest.mark.parametrize(
    ("usage", "dollars"),
    [
        (Usage(input=MILLION), 4.00),
        (Usage(output=MILLION), 20.00),
        (Usage(cache_read=MILLION), 0.20),
        (Usage(cache_write_5m=MILLION), 5.00),  # 1.25 x input
        (Usage(cache_write_1h=MILLION), 8.00),  # 2 x input
    ],
)
def test_opus_list_prices(usage, dollars):
    assert cost("claude-opus-5-5", usage) == pytest.approx(dollars)


def test_batches_cost_half_and_unknown_models_have_no_price():
    u = Usage(input=1000, cache_read=3800, output=200)
    single = cost("claude-opus-5-5", u)
    assert single == pytest.approx((1000 * 4 + 3800 * 0.2 + 200 * 20) / MILLION)
    assert cost("claude-opus-5-5", u, batch=True) == pytest.approx(single / 2)
    assert cost("claude-haiku-5-5", Usage(input=MILLION, output=MILLION)) == pytest.approx(0.60)
    assert cost("claude-opus-9", u) is None


def test_usage_is_read_from_the_sdk_block():
    message = SimpleNamespace(usage=fake_usage(input_tokens=7, cache_write=50, cache_read=9))
    message.usage.cache_creation.ephemeral_1h_input_tokens = 20
    message.usage.cache_creation.ephemeral_5m_input_tokens = 30
    assert Usage.of(message) == Usage(
        input=7, cache_write_5m=30, cache_write_1h=20, cache_read=9, output=200
    )
    assert Usage.of(SimpleNamespace()) is None


def test_classify_and_review_calls_are_recorded(store, raw_articles, source):
    client = FakeClient(texts=[verdict_json(), review_json()])
    Classifier(client, review=True, meter=Meter(store)).classify(raw_articles[0], source)
    rows = usage_rows(store)
    assert [(r["task"], r["model"], r["batch"]) for r in rows] == [
        ("classify", "claude-opus-5-5", 0),
        ("review", "claude-opus-5-5", 0),
    ]
    assert rows[0]["input_tokens"] == 100
    assert rows[0]["cache_read_tokens"] == 3800
    assert rows[0]["output_tokens"] == 200
    assert rows[0]["cost_usd"] == pytest.approx((100 * 4 + 3800 * 0.2 + 200 * 20) / MILLION)


def test_batch_calls_are_recorded_at_half_price(store, raw_articles, source):
    items = [(a, source) for a in raw_articles[:2]]
    classifier = Classifier(FakeBatchClient(), review=False, batch=True, meter=Meter(store))
    classifier.sleep = lambda _: None
    classifier.classify_batch(items)
    rows = usage_rows(store)
    assert [(r["task"], r["batch"]) for r in rows] == [("classify", 1), ("classify", 1)]
    full = cost("claude-opus-5-5", Usage(input=100, cache_read=3800, output=200))
    assert rows[0]["cost_usd"] == pytest.approx(full / 2)


def test_without_a_meter_nothing_is_recorded(store, raw_articles, source):
    Classifier(FakeClient()).classify(raw_articles[0], source)
    assert usage_rows(store) == []


class Answers:
    """messages.create for the matcher and the document finder, answered by a fallback model."""

    def __init__(self, text):
        self.messages = SimpleNamespace(create=lambda **_: self.reply(text))

    @staticmethod
    def reply(text):
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text=text)],
            model="claude-sonnet-5-5",
            usage=fake_usage(input_tokens=500, cache_read=0, output=20),
        )


def item(aid):
    title = "Council adopts budget"
    return Item(aid, "npr-politics", "decisions", NOW, title, "", title, "Summary", None)


def test_matcher_and_document_calls_are_recorded_with_the_model_that_answered(store):
    meter = Meter(store)
    matcher = ClaudeMatcher(Answers(json.dumps({"same_as": 1})), "claude-haiku-5-5", meter=meter)
    matcher.same_event(item("a2"), [item("a1")])
    finder = DocumentFinder([], Answers(json.dumps({"kind": "none"})), meter=meter)
    with pytest.raises(ValueError, match="invalid"):
        finder.identify(item("a1"))  # still billed, so still recorded
    rows = usage_rows(store)
    assert [(r["task"], r["model"]) for r in rows] == [
        ("match", "claude-sonnet-5-5"),
        ("document", "claude-sonnet-5-5"),
    ]
    assert rows[0]["cost_usd"] == pytest.approx((500 * 2 + 20 * 10) / MILLION)


def test_recording_never_breaks_a_call(store, raw_articles, source, monkeypatch, caplog):
    def broken(*_, **__):
        raise RuntimeError("disk full")

    monkeypatch.setattr(store, "add_usage", broken)
    verdict = Classifier(FakeClient(), meter=Meter(store)).classify(raw_articles[0], source)
    assert verdict is not None
    assert "couldn't record usage for a classify call" in caplog.text


def test_unpriced_models_are_recorded_and_flagged(store, caplog):
    message = SimpleNamespace(model="claude-opus-9", usage=fake_usage())
    Meter(store).record("classify", "claude-opus-9", message)
    assert usage_rows(store)[0]["cost_usd"] is None
    assert "no price for claude-opus-9" in caplog.text


def test_monthly_costs_and_the_command(store, monkeypatch, capsys):
    def at(when, task, model, usage, batch=False):
        store.add_usage(task, model, usage, cost(model, usage, batch=batch), when, batch=batch)

    nov, dec = datetime(2026, 11, 20, tzinfo=UTC), datetime(2026, 12, 3, tzinfo=UTC)
    for _ in range(4):
        at(dec, "classify", "claude-opus-5-5", Usage(input=MILLION // 4))  # $1 each
    at(dec, "match", "claude-haiku-5-5", Usage(input=MILLION))  # $0.10
    at(dec, "classify", "claude-opus-9", Usage(input=10))  # unpriced
    at(nov, "classify", "claude-opus-5-5", Usage(output=MILLION), batch=True)  # $10
    at(datetime(2026, 8, 1, tzinfo=UTC), "classify", "claude-opus-5-5", Usage(input=MILLION))

    rows = store.monthly_costs(2, datetime(2026, 12, 4, tzinfo=UTC))
    assert [(r["period"], r["task"], r["model"], r["batch"], r["calls"]) for r in rows] == [
        ("2026-12", "classify", "claude-opus-5-5", 0, 4),
        ("2026-12", "match", "claude-haiku-5-5", 0, 1),
        ("2026-12", "classify", "claude-opus-9", 0, 1),
        ("2026-11", "classify", "claude-opus-5-5", 1, 1),
    ]
    assert rows[0]["cost"] == pytest.approx(4.0)
    assert rows[2]["unpriced"] == 1

    cli.print_costs(rows)
    out = capsys.readouterr().out
    assert "2026-12: $4.10" in out
    assert "2026-11: $10.00" in out
    assert "(1 unpriced)" in out
    assert "per article classified (all tasks): $0.8200" in out  # $4.10 over 5 classify calls

    monkeypatch.setattr(sys, "argv", ["nonews", "--db", store.path, "costs", "--months", "1"])
    cli.main()
    assert "2026-08" not in capsys.readouterr().out


def test_costs_by_day_split_cache_writes_from_reads(store, monkeypatch, capsys):
    """#114: a batch that started cold writes the policy to the cache instead of reading it,
    and the day it happened stands out."""

    def at(day, usage, batch=True):
        when = datetime(2026, 12, day, 9, tzinfo=UTC)
        dollars = cost("claude-opus-5-5", usage, batch=batch)
        store.add_usage("classify", "claude-opus-5-5", usage, dollars, when, batch=batch)

    warm, cold = Usage(input=100, cache_read=6300), Usage(input=100, cache_write_1h=6300)
    for _ in range(3):
        at(6, warm)
    at(6, cold)
    at(6, warm, batch=False)
    at(5, warm)
    at(1, cold)  # before the window

    rows = store.daily_costs(2, datetime(2026, 12, 6, 23, tzinfo=UTC))
    assert [(r["period"], r["batch"], r["calls"]) for r in rows] == [
        ("2026-12-06", 1, 4),
        ("2026-12-06", 0, 1),
        ("2026-12-05", 1, 1),
    ]
    assert (rows[0]["cache_write"], rows[0]["cache_read"]) == (6300, 18900)

    cli.print_costs(rows)
    out = capsys.readouterr().out
    assert "2026-12-06: $" in out
    assert "batch       4 calls" in out
    assert "6,300 written" in out
    assert "18,900 read  75% hit" in out  # one request in four missed the cache
    assert "single      1 calls" in out
    assert "read 100% hit" in out

    argv = ["nonews", "--db", store.path, "costs", "--days", "3"]
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()
    out = capsys.readouterr().out
    assert "2026-12-01" not in out  # older than three days (today is the real today here)
    monkeypatch.setattr(sys, "argv", [*argv, "--months", "1"])
    with pytest.raises(SystemExit):  # by month or by day, not both
        cli.main()


def test_no_calls_yet(capsys):
    cli.print_costs([])
    assert capsys.readouterr().out == "No Claude calls recorded yet.\n"


def test_month_start_goes_back_across_years():
    from nonews.store import _month_start

    assert _month_start(datetime(2026, 12, 4, tzinfo=UTC), 0) == "2026-12-01"
    assert _month_start(datetime(2026, 2, 4, tzinfo=UTC), 3) == "2025-11-01"


def test_prices_cover_the_default_models():
    from nonews.classify import MODEL
    from nonews.documents import DOC_MODEL
    from nonews.merge import MATCH_MODEL

    assert {MODEL, DOC_MODEL, MATCH_MODEL} <= set(costs.PRICES)
