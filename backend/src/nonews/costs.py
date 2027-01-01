"""What NoNews's Claude calls cost, recorded for the editor only (`nonews costs`). Never published.

Each call's token counts come back with the response, so recording them costs nothing extra.
Dollars are worked out when the call is recorded, from the list prices below, and stored, so
past months keep the prices that applied then. Update PRICES when Anthropic's prices change:
https://platform.claude.com/docs/en/about-claude/pricing
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, Protocol

import anthropic
import httpx

log = logging.getLogger(__name__)


class OutOfCreditError(anthropic.BadRequestError):
    """The account has no credit left, or reached a spend limit set in the Console (#510)."""


# How the API's message starts then. It answers with the same 400 as for a request it can't use,
# and no error code, so only the message tells them apart. The SDK advises against matching on
# it, since the wording can change: then a refusal counts against the article again, as any other
# 400 does. Treating every 400 as the account's would be worse, as one article that is always
# refused would stop every run. Anthropic documents the two limits' wording
# (https://platform.claude.com/docs/en/api/rate-limits) but not the first, which is from the
# answers we got on 2026-12-26 (#510).
OUT_OF_CREDIT = (
    "Your credit balance is too low",
    "You have reached your specified API usage limits",
    "You have reached your specified workspace API usage limits",
)

# Errors about the account rather than the request: a bad or revoked key (401), billing or a
# linked organization's spend limit (402), a key without access (403), an organization on hold,
# no credit left or a spend limit set in the Console reached (400, by claude_call). Every call
# fails the same way until someone fixes it or the limit resets, so they stop the run and leave
# articles pending, never count as an article's failed attempt. (The spend cap of the account's
# tier is answered with 429, a RateLimitError. That stops the run too, unless it is a single
# review call that is refused: then the story is kept as classified.)
ACCOUNT_ERRORS: tuple[type[anthropic.APIStatusError], ...] = (
    anthropic.AuthenticationError,
    anthropic.PaymentRequiredError,
    anthropic.PermissionDeniedError,
    anthropic.OrganizationOnHoldError,
    OutOfCreditError,
)


def out_of_credit(message: str | None) -> bool:
    """Whether the API's error message says the account can't pay for the call."""
    return message is not None and message.startswith(OUT_OF_CREDIT)


@contextmanager
def claude_call() -> Iterator[None]:
    """Goes around each call to Claude, so that a refusal for lack of credit is raised as
    OutOfCreditError, one of ACCOUNT_ERRORS, and not as an ordinary BadRequestError."""
    try:
        yield
    except anthropic.BadRequestError as e:
        if not out_of_credit(e.api_message):
            raise
        raise OutOfCreditError(e.message, response=e.response, body=e.body) from None


def server_down(e: anthropic.APIError) -> bool:
    """Claude couldn't be reached or failed on its side (5xx, 529 overloaded included), after
    the SDK's own retries. It passes by itself, so it's no reason to give up on an article."""
    if isinstance(e, anthropic.APIConnectionError):
        return True
    return (
        isinstance(e, anthropic.APIStatusError)
        and e.status_code >= httpx.codes.INTERNAL_SERVER_ERROR
    )


def account_problem(e: anthropic.APIStatusError) -> str:
    """A log line for an account error, without the response body. For lack of credit, with the
    API's message: it says whether credit or a limit ran out, and when a limit resets."""
    problem = f"Claude API refused the account ({e.status_code} {type(e).__name__})"
    return f"{problem}: {e.api_message}" if isinstance(e, OutOfCreditError) else problem


def daily_budget() -> float | None:
    """NONEWS_DAILY_BUDGET: the most an ingest may have spent on Claude today (UTC), in US
    dollars, before it stops making calls. Unset or empty: no cap."""
    value = os.environ.get("NONEWS_DAILY_BUDGET", "").strip()
    if not value:
        return None
    try:
        budget = float(value)
    except ValueError:
        budget = -1.0
    if not budget >= 0:  # also rejects nan
        raise ValueError(f"NONEWS_DAILY_BUDGET must be a number of dollars >= 0, got {value!r}")
    return budget


DEFAULT_LOCAL_SHARE = 0.5


def local_share() -> float:
    """NONEWS_LOCAL_SHARE: the part of the daily budget that local scopes' new articles (states,
    cities, other countries, #116) may use, from 0 to 1. Readers' requests decide which local
    scopes are classified, so without a share anyone could use up the whole budget by asking
    for every region, and national stories would stop for the day (#424). Once today's spend
    reaches this part of the budget, local articles wait for the next UTC day and national ones
    carry on until the whole budget is used. Unset or empty: DEFAULT_LOCAL_SHARE. No effect
    without NONEWS_DAILY_BUDGET."""
    value = os.environ.get("NONEWS_LOCAL_SHARE", "").strip()
    if not value:
        return DEFAULT_LOCAL_SHARE
    try:
        share = float(value)
    except ValueError:
        share = -1.0
    if not 0 <= share <= 1:  # also rejects nan
        raise ValueError(f"NONEWS_LOCAL_SHARE must be a number from 0 to 1, got {value!r}")
    return share


Task = Literal["classify", "review", "match", "document", "screen", "tag", "format"]


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens."""

    input: float
    output: float
    cache_read: float


# First-party API list prices (checked 2026-12-04). Haiku 5.5's are for prompts up to 100K
# tokens; NoNews's prompts are a few thousand.
PRICES: dict[str, Price] = {
    "claude-opus-5-5": Price(input=4.00, output=20.00, cache_read=0.20),
    "claude-sonnet-5-5": Price(input=2.00, output=10.00, cache_read=0.10),
    "claude-haiku-5-5": Price(input=0.10, output=0.50, cache_read=0.01),
}
CACHE_WRITE_5M = 1.25  # times the input price
CACHE_WRITE_1H = 2.0
BATCH_DISCOUNT = 0.5  # the Message Batches API bills half
# What the daily budget charges for a call whose model has no price (NONEWS_MODEL set to an
# unlisted model, or a server-side fallback): the highest listed rate for each kind of token,
# with every cache write at the 1-hour rate. An unknown price errs toward stopping early.
CEILING = Price(
    input=max(p.input for p in PRICES.values()),
    output=max(p.output for p in PRICES.values()),
    cache_read=max(p.cache_read for p in PRICES.values()),
)


@dataclass(frozen=True)
class Usage:
    input: int = 0  # uncached input only
    cache_write_5m: int = 0
    cache_write_1h: int = 0
    cache_read: int = 0
    output: int = 0

    @property
    def cache_write(self) -> int:
        return self.cache_write_5m + self.cache_write_1h

    @classmethod
    def of(cls, message: Any) -> Usage | None:
        """The usage block of a Messages API response, or None if it has none."""
        u = getattr(message, "usage", None)
        if u is None:
            return None
        written = _int(u, "cache_creation_input_tokens")
        split = getattr(u, "cache_creation", None)
        one_hour = _int(split, "ephemeral_1h_input_tokens") if split is not None else 0
        return cls(
            input=_int(u, "input_tokens"),
            cache_write_5m=written - one_hour,
            cache_write_1h=one_hour,
            cache_read=_int(u, "cache_read_input_tokens"),
            output=_int(u, "output_tokens"),
        )


def _int(obj: Any, name: str) -> int:
    value = getattr(obj, name, 0)
    return value if isinstance(value, int) else 0


def cost(model: str, usage: Usage, *, batch: bool = False) -> float | None:
    """Dollars for one call at list prices, or None for a model without a price."""
    p = PRICES.get(model)
    if p is None:
        return None
    dollars = (
        usage.input * p.input
        + usage.cache_write_5m * p.input * CACHE_WRITE_5M
        + usage.cache_write_1h * p.input * CACHE_WRITE_1H
        + usage.cache_read * p.cache_read
        + usage.output * p.output
    ) / 1_000_000
    return dollars * BATCH_DISCOUNT if batch else dollars


class UsageStore(Protocol):
    """Where usage is saved: store.Store. A protocol, so this module imports nothing of
    NoNews's and the store can import Usage without an import cycle."""

    def add_usage(  # noqa: PLR0913
        self,
        task: str,
        model: str,
        usage: Usage,
        cost_usd: float | None,
        now: datetime,
        *,
        batch: bool = False,
    ) -> None:
        """Save one call's usage and its cost in dollars (None if the model has no price)."""

    def used_since(self, task: str, since: datetime) -> bool:
        """Whether a call of this task was recorded at or after `since`."""


class Meter:
    """Records each Claude call's usage and cost in the store. Recording never fails a call."""

    def __init__(self, store: UsageStore) -> None:
        self.store = store

    def record(self, task: Task, requested: str, message: Any, *, batch: bool = False) -> None:
        try:
            usage = Usage.of(message)
            if usage is None:
                return
            # The model that answered: with server-side fallbacks it can differ from the request.
            served = getattr(message, "model", None)
            model = served if isinstance(served, str) and served else requested
            dollars = cost(model, usage, batch=batch)
            if dollars is None:
                log.warning(
                    "no price for %s; add it to costs.PRICES (the daily budget counts it at the "
                    "highest listed price)",
                    model,
                )
            self.store.add_usage(task, model, usage, dollars, datetime.now(UTC), batch=batch)
        except Exception:  # cost tracking must never break ingest
            log.exception("couldn't record usage for a %s call", task)

    def used_since(self, task: Task, since: datetime) -> bool:
        """Whether a call of this task was recorded at or after `since`. True if the record
        can't be read: the caller then does what it would with a recent call."""
        try:
            return self.store.used_since(task, since)
        except Exception:
            log.exception("couldn't read when %s was last called", task)
            return True
