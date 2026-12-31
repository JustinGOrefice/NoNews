"""Team names in stories, made the same as in the final scores (#171).

Readers follow a team from a story, under the name the classifier wrote, and the app adds that
team's final scores only when the name is exactly the scores' (BALLDONTLIE's). So a story's team
is written as BALLDONTLIE names it whenever it is one of these teams: "Los Angeles Clippers" in a
story becomes "LA Clippers". A team not here (another league) is kept as written. The Premier
League's clubs (CLUBS, #74) are written one way in both its scores and stories: "Man Utd" and
football-data.org's "Manchester United FC" are both "Manchester United".

TEAMS: official name, place, nickname. From BALLDONTLIE's /teams for each results league
(current franchises; fetched 2026-12-08). The official name is `full_name`, or `display_name` for
MLB, as in results.py.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

TEAMS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "nba": (
        ("Atlanta Hawks", "Atlanta", "Hawks"),
        ("Boston Celtics", "Boston", "Celtics"),
        ("Brooklyn Nets", "Brooklyn", "Nets"),
        ("Charlotte Hornets", "Charlotte", "Hornets"),
        ("Chicago Bulls", "Chicago", "Bulls"),
        ("Cleveland Cavaliers", "Cleveland", "Cavaliers"),
        ("Dallas Mavericks", "Dallas", "Mavericks"),
        ("Denver Nuggets", "Denver", "Nuggets"),
        ("Detroit Pistons", "Detroit", "Pistons"),
        ("Golden State Warriors", "Golden State", "Warriors"),
        ("Houston Rockets", "Houston", "Rockets"),
        ("Indiana Pacers", "Indiana", "Pacers"),
        ("LA Clippers", "LA", "Clippers"),
        ("Los Angeles Lakers", "Los Angeles", "Lakers"),
        ("Memphis Grizzlies", "Memphis", "Grizzlies"),
        ("Miami Heat", "Miami", "Heat"),
        ("Milwaukee Bucks", "Milwaukee", "Bucks"),
        ("Minnesota Timberwolves", "Minnesota", "Timberwolves"),
        ("New Orleans Pelicans", "New Orleans", "Pelicans"),
        ("New York Knicks", "New York", "Knicks"),
        ("Oklahoma City Thunder", "Oklahoma City", "Thunder"),
        ("Orlando Magic", "Orlando", "Magic"),
        ("Philadelphia 76ers", "Philadelphia", "76ers"),
        ("Phoenix Suns", "Phoenix", "Suns"),
        ("Portland Trail Blazers", "Portland", "Trail Blazers"),
        ("Sacramento Kings", "Sacramento", "Kings"),
        ("San Antonio Spurs", "San Antonio", "Spurs"),
        ("Toronto Raptors", "Toronto", "Raptors"),
        ("Utah Jazz", "Utah", "Jazz"),
        ("Washington Wizards", "Washington", "Wizards"),
    ),
    "nfl": (
        ("Arizona Cardinals", "Arizona", "Cardinals"),
        ("Atlanta Falcons", "Atlanta", "Falcons"),
        ("Baltimore Ravens", "Baltimore", "Ravens"),
        ("Buffalo Bills", "Buffalo", "Bills"),
        ("Carolina Panthers", "Carolina", "Panthers"),
        ("Chicago Bears", "Chicago", "Bears"),
        ("Cincinnati Bengals", "Cincinnati", "Bengals"),
        ("Cleveland Browns", "Cleveland", "Browns"),
        ("Dallas Cowboys", "Dallas", "Cowboys"),
        ("Denver Broncos", "Denver", "Broncos"),
        ("Detroit Lions", "Detroit", "Lions"),
        ("Green Bay Packers", "Green Bay", "Packers"),
        ("Houston Texans", "Houston", "Texans"),
        ("Indianapolis Colts", "Indianapolis", "Colts"),
        ("Jacksonville Jaguars", "Jacksonville", "Jaguars"),
        ("Kansas City Chiefs", "Kansas City", "Chiefs"),
        ("Las Vegas Raiders", "Las Vegas", "Raiders"),
        ("Los Angeles Chargers", "Los Angeles", "Chargers"),
        ("Los Angeles Rams", "Los Angeles", "Rams"),
        ("Miami Dolphins", "Miami", "Dolphins"),
        ("Minnesota Vikings", "Minnesota", "Vikings"),
        ("New England Patriots", "New England", "Patriots"),
        ("New Orleans Saints", "New Orleans", "Saints"),
        ("New York Giants", "New York", "Giants"),
        ("New York Jets", "New York", "Jets"),
        ("Philadelphia Eagles", "Philadelphia", "Eagles"),
        ("Pittsburgh Steelers", "Pittsburgh", "Steelers"),
        ("San Francisco 49ers", "San Francisco", "49ers"),
        ("Seattle Seahawks", "Seattle", "Seahawks"),
        ("Tampa Bay Buccaneers", "Tampa Bay", "Buccaneers"),
        ("Tennessee Titans", "Tennessee", "Titans"),
        ("Washington Commanders", "Washington", "Commanders"),
    ),
    "wnba": (
        ("Atlanta Dream", "Atlanta", "Dream"),
        ("Chicago Sky", "Chicago", "Sky"),
        ("Connecticut Sun", "Connecticut", "Sun"),
        ("Dallas Wings", "Dallas", "Wings"),
        ("Golden State Valkyries", "Golden State", "Valkyries"),
        ("Houston Comets", "Houston", "Comets"),
        ("Indiana Fever", "Indiana", "Fever"),
        ("Las Vegas Aces", "Las Vegas", "Aces"),
        ("Los Angeles Sparks", "Los Angeles", "Sparks"),
        ("Minnesota Lynx", "Minnesota", "Lynx"),
        ("New York Liberty", "New York", "Liberty"),
        ("Phoenix Mercury", "Phoenix", "Mercury"),
        ("Sacramento Monarchs", "Sacramento", "Monarchs"),
        ("Seattle Storm", "Seattle", "Storm"),
        ("Washington Mystics", "Washington", "Mystics"),
    ),
    "mlb": (
        ("Arizona Diamondbacks", "Arizona", "Diamondbacks"),
        ("Atlanta Braves", "Atlanta", "Braves"),
        ("Baltimore Orioles", "Baltimore", "Orioles"),
        ("Boston Red Sox", "Boston", "Red Sox"),
        ("Chicago Cubs", "Chicago", "Cubs"),
        ("Chicago White Sox", "Chicago", "White Sox"),
        ("Cincinnati Reds", "Cincinnati", "Reds"),
        ("Cleveland Guardians", "Cleveland", "Guardians"),
        ("Colorado Rockies", "Colorado", "Rockies"),
        ("Detroit Tigers", "Detroit", "Tigers"),
        ("Houston Astros", "Houston", "Astros"),
        ("Kansas City Royals", "Kansas City", "Royals"),
        ("Los Angeles Angels", "Los Angeles", "Angels"),
        ("Los Angeles Dodgers", "Los Angeles", "Dodgers"),
        ("Miami Marlins", "Miami", "Marlins"),
        ("Milwaukee Brewers", "Milwaukee", "Brewers"),
        ("Minnesota Twins", "Minnesota", "Twins"),
        ("New York Mets", "New York", "Mets"),
        ("New York Yankees", "New York", "Yankees"),
        ("Oakland Athletics", "Oakland", "Athletics"),
        ("Philadelphia Phillies", "Philadelphia", "Phillies"),
        ("Pittsburgh Pirates", "Pittsburgh", "Pirates"),
        ("San Diego Padres", "San Diego", "Padres"),
        ("San Francisco Giants", "San Francisco", "Giants"),
        ("Seattle Mariners", "Seattle", "Mariners"),
        ("St. Louis Cardinals", "St. Louis", "Cardinals"),
        ("Tampa Bay Rays", "Tampa Bay", "Rays"),
        ("Texas Rangers", "Texas", "Rangers"),
        ("Toronto Blue Jays", "Toronto", "Blue Jays"),
        ("Washington Nationals", "Washington", "Nationals"),
    ),
}

# The Premier League's clubs (#74): each by the name the final scores give it
# (football_data.py) and the classifier is asked for ("Manchester City"), with the other names
# stories use. The 20 clubs of 2026-27, then the three relegated in 2025-26, which may be back
# (Wikipedia, read 2026-12-21). A club in neither list keeps its name, less "FC" or "AFC".
CLUBS: dict[str, tuple[str, ...]] = {
    "Arsenal": (),
    "Aston Villa": ("Villa",),
    "Bournemouth": ("AFC Bournemouth",),
    "Brentford": (),
    "Brighton & Hove Albion": ("Brighton", "Brighton and Hove Albion"),
    "Chelsea": (),
    "Coventry City": ("Coventry",),
    "Crystal Palace": ("Palace",),
    "Everton": (),
    "Fulham": (),
    "Hull City": ("Hull",),
    "Ipswich Town": ("Ipswich",),
    "Leeds United": ("Leeds",),
    "Liverpool": (),
    "Manchester City": ("Man City",),
    "Manchester United": ("Man United", "Man Utd"),
    "Newcastle United": ("Newcastle",),
    "Nottingham Forest": ("Forest", "Nott'm Forest", "Nottm Forest"),
    "Sunderland": (),
    "Tottenham Hotspur": ("Tottenham", "Spurs"),
    "West Ham United": ("West Ham",),
    "Burnley": (),
    "Wolverhampton Wanderers": ("Wolves", "Wolverhampton"),
}
# Other clubs often in the Champions League (#404), by the name English-language stories use, with
# their full names and the other names stories and scores give them. One not here keeps the name
# it has, like a club not in CLUBS.
EUROPEAN_CLUBS: dict[str, tuple[str, ...]] = {
    "AC Milan": ("Milan",),
    "AEK Athens": ("PAE AEK",),
    "Atalanta": ("Atalanta BC",),
    "Athletic Club": ("Athletic Bilbao",),
    "Atlético Madrid": (
        "Atletico Madrid",
        "Club Atlético de Madrid",
        "Atlético de Madrid",
        "Atleti",
    ),
    "Barcelona": ("FC Barcelona", "Barça", "Barca"),
    "Bayer Leverkusen": ("Bayer 04 Leverkusen", "Leverkusen"),
    "Bayern Munich": ("FC Bayern München", "Bayern München", "FC Bayern Munich", "Bayern"),
    "Benfica": ("Sport Lisboa e Benfica", "SL Benfica"),
    "Bodø/Glimt": ("FK Bodø/Glimt", "Bodø Glimt", "Bodo/Glimt", "Bodo Glimt"),
    "Borussia Dortmund": ("BV Borussia 09 Dortmund", "Dortmund"),
    "Club Brugge": ("Club Brugge KV",),
    "Como": ("Como 1907",),
    "Eintracht Frankfurt": ("Frankfurt",),
    "Fenerbahçe": ("Fenerbahçe SK", "Fenerbahce"),
    "Feyenoord": ("Feyenoord Rotterdam",),
    "Galatasaray": ("Galatasaray SK",),
    "Inter Milan": ("FC Internazionale Milano", "Internazionale", "Inter"),
    "Juventus": (),
    "LASK": ("LASK Linz",),
    "Lens": ("Racing Club de Lens", "RC Lens"),
    "Lille": ("Lille OSC", "LOSC Lille", "LOSC"),
    "Marseille": ("Olympique de Marseille",),
    "Monaco": ("AS Monaco",),
    "Napoli": ("SSC Napoli",),
    "PSV Eindhoven": ("PSV",),
    "Paris Saint-Germain": ("PSG", "Paris Saint Germain", "Paris St-Germain"),
    "Porto": ("FC Porto",),
    "RB Leipzig": ("RasenBallsport Leipzig", "Leipzig"),
    "Real Betis": ("Real Betis Balompié", "Betis"),
    "Real Madrid": ("Real Madrid CF",),
    "Roma": ("AS Roma",),
    "Sabah": ("Sabah FK",),
    "Shakhtar Donetsk": ("FK Shakhtar Donetsk", "Shakhtar"),
    "Slavia Prague": ("SK Slavia Praha", "Slavia Praha"),
    "Slovan Bratislava": ("ŠK Slovan Bratislava",),
    "Sporting CP": ("Sporting Clube de Portugal", "Sporting Lisbon"),
    "Union Saint-Gilloise": ("Royale Union Saint-Gilloise", "Union St-Gilloise"),
    "VfB Stuttgart": ("Stuttgart",),
    "Viking": ("Viking FK",),
    "Villarreal": ("Villarreal CF",),
}
# The leagues whose stories may name one of CLUBS: its own, and other club competitions
# (the Champions League, the FA Cup), where a follow should match the club's league scores.
CLUB_LEAGUES = frozenset({"premier-league", "club-soccer"})
_CLUB_AFFIX = re.compile(r"^A\.?F\.?C\.?\s+|\s+A?\.?F\.?C\.?$", re.IGNORECASE)

# The same place, written another way: "LA Clippers" and "Los Angeles Clippers" are one team.
PLACES = {"la": "los angeles", "ny": "new york", "saint": "st"}


def _key(name: str) -> str:
    """A name with case, punctuation and spacing set aside, and places written one way."""
    words = re.sub(r"[^\w\s]", "", name.casefold()).split()
    return " ".join(PLACES.get(w, w) for w in words)


def official_club(name: str) -> str:
    """A football club's name as the final scores write it: one of CLUBS or EUROPEAN_CLUBS, by
    any of its names, or else the name with "FC" or "AFC" taken off."""
    plain = _CLUB_AFFIX.sub("", name.strip()) or name.strip()
    return _CLUBS.get(_key(plain), plain)


def official_teams(names: list[str], leagues: Sequence[str]) -> list[str]:
    """Each name as the final scores write it, when it is one of TEAMS. A full name or place and
    nickname always matches. A nickname alone ("Clippers") matches only when every league on the
    story is one of TEAMS (all four if it names no league) and no other team there has it:
    "Giants" is two teams, and on an NHL story "Kings" is the LA Kings, not Sacramento's."""
    pool = [team for league in leagues if league in TEAMS for team in TEAMS[league]]
    if not pool:
        pool = [team for teams in TEAMS.values() for team in teams]
    by_nickname = all(league in TEAMS for league in leagues)
    official: dict[str, str] = {}
    nicknames: dict[str, list[str]] = {}
    for full, place, nickname in pool:
        official[_key(full)] = full
        official[_key(f"{place} {nickname}")] = full
        nicknames.setdefault(_key(nickname), []).append(full)
    for nickname, teams in nicknames.items():
        if by_nickname and len(set(teams)) == 1:
            official.setdefault(nickname, teams[0])
    clubs = any(league in CLUB_LEAGUES for league in leagues)
    out: list[str] = []
    for name in names:
        found = official.get(_key(name), name)
        if clubs and found == name:
            found = official_club(name)
        if found not in out:
            out.append(found)
    return out


_CLUBS = {
    _key(n): club
    for clubs in (CLUBS, EUROPEAN_CLUBS)
    for club, names in clubs.items()
    for n in (club, *names)
}
