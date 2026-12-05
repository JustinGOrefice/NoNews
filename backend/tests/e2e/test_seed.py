"""The end-to-end tests' database holds what they expect (app/e2e/stories.ts)."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from nonews.api import create_app
from tests.e2e.seed import CORRECTED, CORRECTION_NOTE, seed


def test_the_seed_gives_the_app_tests_their_stories(tmp_path):
    api = TestClient(create_app(seed(tmp_path / "e2e.db")))

    def ids(category, **params):
        return [i["id"] for i in api.get(f"/v1/feed/{category}", params=params).json()["items"]]

    assert ids("decisions") == ["farm-bill", "court-ruling", "water-bill"]
    assert ids("decisions", region="us-oh") == [
        "farm-bill",
        "ohio-insulin",
        "court-ruling",
        "water-bill",
    ]
    assert ids("decisions", region="us-oh-columbus") == [
        "farm-bill",
        "ohio-insulin",
        "columbus-fees",
        "court-ruling",
        "water-bill",
    ]
    assert ids("deep_dives") == ["sleep-study", "mars-rock"]
    assert ids("good_news") == ["reef-recovery"]
    assert ids("sports") == ["marathon-record"]
    [correction] = api.get("/v1/corrections").json()
    assert (correction["article_id"], correction["note"]) == (CORRECTED, CORRECTION_NOTE)


def test_seeding_again_starts_over(tmp_path):
    path = tmp_path / "e2e.db"
    seed(path).add_report("farm-bill", "other", "", datetime.now(UTC))
    assert seed(path).reports() == []
