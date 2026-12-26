"""Story team names, written as the final scores name them (#171)."""

import pytest

from nonews.classify import Verdict, _normalize
from nonews.results import LEAGUES
from nonews.teams import CLUBS, EUROPEAN_CLUBS, TEAMS, _key, official_club, official_teams


def test_a_team_is_written_as_the_scores_write_it():
    # BALLDONTLIE says "LA Clippers"; a story says it in full, or by nickname.
    for name in ("Los Angeles Clippers", "LA Clippers", "la clippers", "Clippers"):
        assert official_teams([name], ["nba"]) == ["LA Clippers"]
    assert official_teams(["St Louis Cardinals", "Saint Louis Cardinals"], ["mlb"]) == [
        "St. Louis Cardinals"
    ]
    assert official_teams(["LA Sparks"], ["wnba"]) == ["Los Angeles Sparks"]


def test_a_nickname_two_teams_share_needs_the_story_s_league():
    assert official_teams(["Giants"], ["mlb"]) == ["San Francisco Giants"]
    assert official_teams(["Giants"], ["nfl"]) == ["New York Giants"]
    assert official_teams(["Giants"], []) == ["Giants"]  # which one? left as written
    assert official_teams(["Cardinals"], ["nfl", "mlb"]) == ["Cardinals"]


def test_a_nickname_on_a_story_from_another_league_is_left_as_written():
    # #238 review: the LA Kings are an NHL team; "Tigers" on a college story is LSU.
    nicknames = ["Kings", "Rangers", "Panthers", "Jets"]
    assert official_teams(nicknames, ["nhl"]) == nicknames
    assert official_teams(["Tigers"], ["college-football"]) == ["Tigers"]
    assert official_teams(["Kings"], ["nba", "nhl"]) == ["Kings"]
    # A full name still matches: it can only be the one team.
    assert official_teams(["LA Clippers", "Texas Rangers"], ["nba", "nhl"]) == [
        "LA Clippers",
        "Texas Rangers",
    ]
    assert official_teams(["Los Angeles Kings"], ["nhl"]) == ["Los Angeles Kings"]


def test_other_teams_are_kept_and_duplicates_dropped():
    assert official_teams(["Manchester United", "Boston Celtics"], ["nba"]) == [
        "Manchester United",
        "Boston Celtics",
    ]
    assert official_teams(["Clippers", "Los Angeles Clippers"], ["nba"]) == ["LA Clippers"]


def test_the_table_covers_every_results_league():
    assert set(TEAMS) == set(LEAGUES)
    assert {league: len(teams) >= 15 for league, teams in TEAMS.items()} == dict.fromkeys(
        TEAMS, True
    )


def test_the_classifier_s_teams_come_out_official():
    verdict = Verdict(
        include=True,
        category="sports",
        reject_reason="none",
        neutral_headline="Clippers beat Lakers",
        summary="s",
        why_it_matters="w",
        substance=3,
        sensationalism=1,
        topics=[],
        leagues=["nba"],
        teams=["Los Angeles Clippers", "Los Angeles Lakers"],
        regions=[],
    )
    assert _normalize(verdict).teams == ["LA Clippers", "Los Angeles Lakers"]


@pytest.mark.parametrize(
    ("name", "club"),
    [
        ("AFC Bournemouth", "Bournemouth"),
        ("Sunderland AFC", "Sunderland"),
        ("Brighton & Hove Albion FC", "Brighton & Hove Albion"),
        ("Brighton and Hove Albion", "Brighton & Hove Albion"),
        ("Man Utd", "Manchester United"),
        ("Nott'm Forest", "Nottingham Forest"),
        ("Wolves", "Wolverhampton Wanderers"),
        ("Celtic FC", "Celtic"),  # not one of CLUBS: its name, less "FC"
        ("Paris Saint-Germain FC", "Paris Saint-Germain"),
        ("FC Bayern München", "Bayern Munich"),
        ("FC Internazionale Milano", "Inter Milan"),
        ("Club Atlético de Madrid", "Atlético Madrid"),
        ("Sporting Clube de Portugal", "Sporting CP"),
    ],
)
def test_official_club(name, club):
    assert official_club(name) == club


def test_clubs_are_matched_only_on_club_soccer_stories():
    assert official_teams(["Spurs", "Leeds"], ["premier-league"]) == [
        "Tottenham Hotspur",
        "Leeds United",
    ]
    assert official_teams(["Spurs"], ["nba"]) == ["San Antonio Spurs"]
    assert official_teams(["Leeds"], ["rugby"]) == ["Leeds"]


def test_a_european_club_is_named_on_stories_as_the_scores_name_it():
    assert official_teams(["PSG", "Bayern", "FC Barcelona"], ["club-soccer"]) == [
        "Paris Saint-Germain",
        "Bayern Munich",
        "Barcelona",
    ]
    assert official_teams(["Paris St-Germain", "Barca"], ["club-soccer"]) == [
        "Paris Saint-Germain",
        "Barcelona",
    ]


def test_no_name_is_two_clubs():
    names = [
        name
        for clubs in (CLUBS, EUROPEAN_CLUBS)
        for club, others in clubs.items()
        for name in {_key(n) for n in (club, *others)}
    ]
    assert len(names) == len(set(names))


# The 2026-27 Champions League's clubs from outside England, as football-data.org names them (read
# with NoNews's key on 2026-12-26, #404), and as the scores write them.
CLUBS_2026 = {
    "Borussia Dortmund": "Borussia Dortmund",
    "FC Bayern München": "Bayern Munich",
    "VfB Stuttgart": "VfB Stuttgart",
    "Club Atlético de Madrid": "Atlético Madrid",
    "FC Barcelona": "Barcelona",
    "Real Madrid CF": "Real Madrid",
    "Real Betis Balompié": "Real Betis",
    "Villarreal CF": "Villarreal",
    "AS Roma": "Roma",
    "FC Internazionale Milano": "Inter Milan",
    "SSC Napoli": "Napoli",
    "Sporting Clube de Portugal": "Sporting CP",
    "FC Porto": "Porto",
    "Lille OSC": "Lille",
    "Paris Saint-Germain FC": "Paris Saint-Germain",
    "Racing Club de Lens": "Lens",
    "Galatasaray SK": "Galatasaray",
    "Fenerbahçe SK": "Fenerbahçe",
    "PSV": "PSV Eindhoven",
    "Feyenoord Rotterdam": "Feyenoord",
    "RB Leipzig": "RB Leipzig",
    "Club Brugge KV": "Club Brugge",
    "SK Slavia Praha": "Slavia Prague",
    "FK Shakhtar Donetsk": "Shakhtar Donetsk",
    "PAE AEK": "AEK Athens",
    "LASK Linz": "LASK",
    "Viking FK": "Viking",
    "FK Bodø/Glimt": "Bodø/Glimt",
    "Como 1907": "Como",
    "ŠK Slovan Bratislava": "Slovan Bratislava",
    "Sabah FK": "Sabah",
}


def test_this_season_s_champions_league_clubs_have_their_english_names():
    assert {name: official_club(name) for name in CLUBS_2026} == CLUBS_2026
    assert set(CLUBS_2026.values()) <= set(EUROPEAN_CLUBS)
