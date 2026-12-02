import pytest

from nonews.prefilter import prefilter_reason


@pytest.mark.parametrize(
    ("title", "reason"),
    [
        ("Pop star walks red carpet", "celebrity"),
        ("Senator slams colleague over remarks", "drama_conflict"),
        ("You won't believe what this city did", "sensational"),
    ],
)
def test_rejects_obvious_noise(title, reason):
    assert prefilter_reason(title) == reason


@pytest.mark.parametrize(
    "title",
    [
        "Supreme Court rules on water rights case",
        "Researchers map the shadow of a black hole",
        "Volunteers restore 40 acres of wetland",
        "Parliament passes landslide prevention bill",  # 'slides' must not match 'slams'
        "Swiatek wins fourth Grand Slam title in Paris",
        "Rookie completes first slam dunk contest sweep",
    ],
)
def test_lets_substantive_headlines_through(title):
    assert prefilter_reason(title) is None
