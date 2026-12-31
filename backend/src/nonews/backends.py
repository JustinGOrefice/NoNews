"""Choose the classifier backend: Claude (default) or a local Ollama model."""

from __future__ import annotations

import os
from typing import Literal, get_args

from .cities import Councils, Legistar
from .classify import Classifier, VerdictClassifier
from .college_basketball import CollegeBasketball
from .college_football import CollegeFootball
from .costs import Meter
from .documents import (
    Congress,
    CourtListener,
    DocumentFinder,
    FederalRegister,
    LawStore,
    Resolver,
    StoredNationalActs,
    StoredStateLaws,
    SupremeCourt,
)
from .football_data import FootballData
from .local_screen import HaikuScreen, LocalScreen
from .merge import ClaudeMatcher, Matcher
from .national_laws import NationalLaws
from .ollama import OllamaClassifier
from .regulations import Regulations
from .results import BallDontLie, ResultsReader
from .sources import CITIES
from .states import OpenStates
from .tagger import Tagger

Backend = Literal["anthropic", "ollama"]


def make_classifier(meter: Meter | None = None) -> VerdictClassifier:
    """Build the classifier chosen by NONEWS_BACKEND (default: anthropic)."""
    backend = os.environ.get("NONEWS_BACKEND", "anthropic")
    if backend == "anthropic":
        return Classifier(meter=meter)
    if backend == "ollama":
        return OllamaClassifier()
    raise ValueError(f"NONEWS_BACKEND must be one of {get_args(Backend)}, got {backend!r}")


def make_matcher(meter: Meter | None = None) -> Matcher | None:
    """The same-event check for merging stories. The local backend has none, so it merges
    only near-identical wording (see merge.STRICT_MIN)."""
    if os.environ.get("NONEWS_BACKEND", "anthropic") == "anthropic":
        return ClaudeMatcher(meter=meter)
    return None


def make_document_finder(
    meter: Meter | None = None, store: LawStore | None = None
) -> DocumentFinder | None:
    """Primary-document links for Decisions stories (Claude backend only). With a store, state
    laws link to the ones the state legislature sources already stored, and other countries'
    Acts to the ones the national parliament sources stored."""
    if os.environ.get("NONEWS_BACKEND", "anthropic") != "anthropic":
        return None
    resolvers: list[Resolver] = [FederalRegister()]
    if store is not None:
        resolvers.append(StoredStateLaws(store))
        resolvers.append(StoredNationalActs(store))
    if key := os.environ.get("CONGRESS_API_KEY"):
        resolvers.append(Congress(key))
    token = os.environ.get("COURTLISTENER_TOKEN")
    courtlistener = CourtListener(token) if token else None
    # Before CourtListener: the Supreme Court's own lists take its rulings, with no key.
    resolvers.append(SupremeCourt(courtlistener))
    if courtlistener:
        resolvers.append(courtlistener)
    return DocumentFinder(resolvers, meter=meter)


def make_state_fetcher() -> OpenStates | None:
    """Laws enacted by state legislatures, when OPENSTATES_API_KEY is set."""
    key = os.environ.get("OPENSTATES_API_KEY")
    return OpenStates(key) if key else None


def make_city_fetcher() -> Councils:
    """City council decisions. Most cities need no key; New York and Philadelphia need their
    tokens (LEGISTAR_TOKEN_NYC, LEGISTAR_TOKEN_PHILA) and are skipped without them."""
    return Councils(
        Legistar(
            {
                c.slug: os.environ[c.key_env]
                for c in CITIES
                if c.key_env and os.environ.get(c.key_env)
            }
        )
    )


def make_national_law_fetcher() -> NationalLaws:
    """Acts newly enacted in Canada, Australia, Ireland and the UK. Their services need no key."""
    return NationalLaws()


def make_regulation_fetcher() -> Regulations:
    """New regulations in Canada and Australia (#289). Their services need no key."""
    return Regulations()


def make_results_fetchers() -> list[ResultsReader]:
    """Final scores, each service's when its key is set: BALLDONTLIE's leagues
    (BALLDONTLIE_API_KEY), the Premier League (#74) and the Champions League's knockout rounds
    (#404, FOOTBALL_DATA_API_KEY), and the College Football Playoff (#461) and the men's NCAA
    basketball tournament (#464), two services with one key (CFBD_API_KEY)."""
    readers: list[ResultsReader] = []
    if key := os.environ.get("BALLDONTLIE_API_KEY"):
        readers.append(BallDontLie(key))
    if key := os.environ.get("FOOTBALL_DATA_API_KEY"):
        readers.append(FootballData(key))
    if key := os.environ.get("CFBD_API_KEY"):
        readers += [CollegeFootball(key), CollegeBasketball(key)]
    return readers


def make_local_screen(meter: Meter | None = None) -> LocalScreen | None:
    """The Haiku check for local laws (Claude backend only). Without it, local laws that pass
    the title rules all go to the classifier."""
    if os.environ.get("NONEWS_BACKEND", "anthropic") == "anthropic":
        return HaikuScreen(meter=meter)
    return None


def make_tagger(meter: Meter | None = None) -> Tagger | None:
    """The hidden balance tagger (Claude backend only). Without it, `nonews balance` has
    nothing to count."""
    if os.environ.get("NONEWS_BACKEND", "anthropic") == "anthropic":
        return Tagger(meter=meter)
    return None
