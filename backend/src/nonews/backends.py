"""Choose the classifier backend: Claude (default) or a local Ollama model."""

from __future__ import annotations

import os
from typing import Literal, get_args

from .classify import Classifier, VerdictClassifier
from .documents import Congress, CourtListener, DocumentFinder, FederalRegister, Resolver
from .merge import ClaudeMatcher, Matcher
from .ollama import OllamaClassifier

Backend = Literal["anthropic", "ollama"]


def make_classifier() -> VerdictClassifier:
    """Build the classifier chosen by NONEWS_BACKEND (default: anthropic)."""
    backend = os.environ.get("NONEWS_BACKEND", "anthropic")
    if backend == "anthropic":
        return Classifier()
    if backend == "ollama":
        return OllamaClassifier()
    raise ValueError(f"NONEWS_BACKEND must be one of {get_args(Backend)}, got {backend!r}")


def make_matcher() -> Matcher | None:
    """The same-event check for merging stories. The local backend has none, so it merges
    only near-identical wording (see merge.STRICT_MIN)."""
    if os.environ.get("NONEWS_BACKEND", "anthropic") == "anthropic":
        return ClaudeMatcher()
    return None


def make_document_finder() -> DocumentFinder | None:
    """Primary-document links for Decisions stories (Claude backend only)."""
    if os.environ.get("NONEWS_BACKEND", "anthropic") != "anthropic":
        return None
    resolvers: list[Resolver] = [FederalRegister()]
    if key := os.environ.get("CONGRESS_API_KEY"):
        resolvers.append(Congress(key))
    if token := os.environ.get("COURTLISTENER_TOKEN"):
        resolvers.append(CourtListener(token))
    return DocumentFinder(resolvers)
