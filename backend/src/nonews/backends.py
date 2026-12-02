"""Choose the classifier backend: Claude (default) or a local Ollama model."""

from __future__ import annotations

import os
from typing import Literal, get_args

from .classify import Classifier, VerdictClassifier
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
