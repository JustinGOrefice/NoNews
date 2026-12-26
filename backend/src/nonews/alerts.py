"""The worker's emails to the editor (wiki: Hosting). It looks once a round, every 30 minutes.

New problem reports (#427): the privacy policy says the editor reads every report, so the worker
tells the editor when new ones come in. At most one email an hour, listing every open report since
the last email, so a burst of reports is one email. The email names each report's story, reason
and time, and whether it has a note, but not the note: the note is the reader's own words, and it
stays on the server, where `nonews reports` shows it.

Sources that keep failing (#467): /health only notices when no source at all is fetched, so a feed
that has moved or a key that is refused would show only in `nonews sources`. The worker names each
source once it has failed for SOURCE_FAILING_FOR, once per failure, in at most one email a day. It
names a city's veto or override check that keeps failing too: the city's decisions are still read,
but one the mayor vetoed could stay up as passed, or one passed over the veto stay out.

Both are off unless deploy/.env has the mail settings. They go through a mail service's SMTP
server, over TLS only. DigitalOcean blocks outbound ports 25, 465 and 587 on droplets, so a server
there needs a service that also listens on another port, such as 2525.
"""

from __future__ import annotations

import logging
import os
import smtplib
import ssl
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from typing import Any

from .sources import SOURCES_BY_ID, STATE_SOURCES
from .store import Store
from .yields import Failing, failures

log = logging.getLogger(__name__)

EVERY = timedelta(hours=1)  # the most often the editor is emailed about reports
LISTED = 20  # reports named in one email; the rest are counted
# A feed that is down for a weekend mends itself. A city's decisions can still be made up in full
# for weeks after this (store.BACKLOG), so three days leaves time to get a new key.
SOURCE_FAILING_FOR = timedelta(days=3)
# The most often the editor is emailed about sources. A service that refuses NoNews takes its
# sources down hours apart, because each is asked on its own schedule: they share an email.
SOURCES_EVERY = timedelta(days=1)
TIMEOUT_S = 30.0
STATE_IDS = frozenset(s.id for s in STATE_SOURCES)
IMPLICIT_TLS_PORT = 465  # TLS from the start; any other port must offer STARTTLS
DEFAULT_PORT = 587
REASONS = {
    "factual_error": "factual error",
    "slanted": "slanted",
    "does_not_belong": "doesn't belong",
    "broken_link": "broken link",
    "other": "other",
}


@dataclass(frozen=True)
class MailSettings:
    host: str
    port: int
    user: str
    password: str = field(repr=False)  # never in a log or a traceback's locals
    sender: str
    to: str

    @classmethod
    def from_env(cls) -> MailSettings | None:
        """The settings in the environment, or None when NONEWS_SMTP_HOST isn't set (off).
        With it set, a missing or mistyped setting is an error, so the worker stops at start
        rather than run without telling the editor."""
        host = _env("NONEWS_SMTP_HOST")
        if not host:
            return None
        port_text = _env("NONEWS_SMTP_PORT") or str(DEFAULT_PORT)
        if not port_text.isdigit() or not 0 < int(port_text) < 65536:  # noqa: PLR2004
            raise ValueError(f"NONEWS_SMTP_PORT must be a port number, got {port_text!r}")
        to = _env("NONEWS_ALERT_TO") or _env("NONEWS_EDITOR_EMAIL")
        needed = {
            "NONEWS_SMTP_USER": _env("NONEWS_SMTP_USER"),
            "NONEWS_SMTP_PASSWORD": os.environ.get("NONEWS_SMTP_PASSWORD", ""),
            "NONEWS_ALERT_FROM": _env("NONEWS_ALERT_FROM"),
            "NONEWS_ALERT_TO (or NONEWS_EDITOR_EMAIL)": to,
        }
        missing = [name for name, value in needed.items() if not value]
        if missing:
            raise ValueError(f"NONEWS_SMTP_HOST is set, so set {', '.join(missing)} too")
        return cls(
            host=host,
            port=int(port_text),
            user=needed["NONEWS_SMTP_USER"],
            password=needed["NONEWS_SMTP_PASSWORD"],
            sender=needed["NONEWS_ALERT_FROM"],
            to=to,
        )


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def send_smtp(settings: MailSettings, message: EmailMessage) -> None:
    """Send one email through the mail service, over TLS, checking its certificate."""
    context = ssl.create_default_context()
    if settings.port == IMPLICIT_TLS_PORT:
        with smtplib.SMTP_SSL(
            settings.host, settings.port, timeout=TIMEOUT_S, context=context
        ) as smtp:
            smtp.login(settings.user, settings.password)
            smtp.send_message(message)
        return
    with smtplib.SMTP(settings.host, settings.port, timeout=TIMEOUT_S) as smtp:
        smtp.starttls(context=context)  # raises if the server doesn't offer it: no plain text
        smtp.login(settings.user, settings.password)
        smtp.send_message(message)


def one_line(text: str) -> str:
    """Text from the database on one line, with no control or direction-changing character."""
    return "".join(
        " " if unicodedata.category(c) in {"Cc", "Cf", "Zl", "Zp"} else c for c in text
    ).strip()


def compose(settings: MailSettings, reports: list[dict[str, Any]], now: datetime) -> EmailMessage:
    """The email about `reports`, which is at least one."""
    count = len(reports)
    lines = [
        f"{count} new problem {'report' if count == 1 else 'reports'} on NoNews:",
        "",
    ]
    for r in reports[:LISTED]:
        headline = one_line(r["headline"] or "(story no longer stored)")
        note = ", with a note" if r["has_note"] else ""
        lines.append(
            f"#{r['id']} {r['at'][:16]} UTC: {REASONS.get(r['reason'], r['reason'])}{note}"
        )
        lines.append(f"    {r['article_id']} ({r['source_id'] or 'unknown source'}): {headline}")
    if count > LISTED:
        lines.append(f"... and {count - LISTED} more.")
    lines += [
        "",
        "Notes stay on the server. To read the reports, on the server in ~/NoNews/deploy run:",
        "    docker compose exec api nonews reports",
        'and close each with `nonews resolve <id> --note "<what was done>"` (wiki: Hosting).',
    ]
    subject = f"NoNews: {count} new problem {'report' if count == 1 else 'reports'}"
    return _message(settings, subject, lines, now)


def compose_failing(settings: MailSettings, failing: list[Failing], now: datetime) -> EmailMessage:
    """The email about sources and cities' checks that keep failing, which is at least one. It
    lists them all, since none is named again: at most the allowlist's hundred or so."""
    one = len(failing) == 1
    checks = any(f.check for f in failing)
    kinds = ["source"] if any(not f.check for f in failing) else []
    kinds += ["city check"] if checks else []
    things = " or ".join(kind if one else f"{kind}s" for kind in kinds)
    subject = f"{len(failing)} {things} {'has' if one else 'have'} been failing for "
    subject += f"{SOURCE_FAILING_FOR.days} days or more"
    lines = [f"{subject}:", ""]
    for f in failing:
        name = SOURCES_BY_ID[f.source_id].name
        lines.append(f"{name} ({f.label}): since {f.since:%Y-%m-%d}{f.worked}")
        lines.append(f"    {one_line(f.error)}")
    lines += [
        "",
        f"You won't be emailed about this again unless {'it' if one else 'one'} works and then "
        "fails for as long.",
    ]
    if any(f.source_id in STATE_IDS for f in failing):  # pipeline.fetch_state_laws stops there
        lines += [
            "",
            "One Open States key reads every state legislature. If a state above got a 401 or 403,",
            "the key is refused and no state's laws are being read.",
        ]
    if checks:
        lines += [
            "",
            "Once a day, a city's veto check asks which decisions the mayor vetoed after the vote,",
            "and its override check asks which of those the council then passed anyway. Where only",
            "a check is named above, the city's decisions are still read. But until the veto check",
            "works, a vetoed one can stay up as passed, and until the override check works, one",
            "passed anyway stays out.",
        ]
    lines += [
        "",
        "A 401 or 403 means the source refuses NoNews, or its key if it needs one (wiki: Backend",
        "Setup). To see every source failing now, on the server in ~/NoNews/deploy run:",
        "    docker compose exec api nonews sources",
    ]
    return _message(settings, f"NoNews: {subject}", lines, now)


def compose_test(settings: MailSettings, now: datetime) -> EmailMessage:
    """The email `nonews alert-test` sends, to check the mail settings. It names no report and
    no source."""
    lines = [
        "This is a test of NoNews's emails to the editor, sent by `nonews alert-test`.",
        "",
        "It came through the same mail service and settings as the worker's emails about new",
        "problem reports and failing sources, so those will reach this address too. Nothing was",
        "marked as emailed.",
    ]
    return _message(settings, "NoNews: test email", lines, now)


def _message(settings: MailSettings, subject: str, lines: list[str], now: datetime) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.sender
    message["To"] = settings.to
    message["Date"] = formatdate(now.timestamp(), localtime=False, usegmt=True)
    message["Message-ID"] = make_msgid(domain=settings.sender.rpartition("@")[2] or None)
    message.set_content("\n".join(lines) + "\n")
    return message


def send_test(
    now: datetime, send: Callable[[MailSettings, EmailMessage], None] = send_smtp
) -> tuple[bool, str]:
    """Send the test email with the settings in the environment, for `nonews alert-test`.
    Returns whether the mail service took it, and what to tell the editor. It doesn't touch
    the database, and the password is never in what it returns."""
    try:
        settings = MailSettings.from_env()
    except ValueError as e:
        return False, f"The test email wasn't sent: {e} (wiki: Hosting)."
    if settings is None:
        return False, (
            "The emails to the editor are off: NONEWS_SMTP_HOST isn't set. Add the mail "
            "settings to deploy/.env and restart the worker (wiki: Hosting)."
        )
    where = f"{settings.host}:{settings.port}"
    try:
        send(settings, compose_test(settings, now))
    except OSError as e:  # smtplib's and ssl's errors are OSErrors too
        return False, f"The test email wasn't sent through {where}: {e}"
    return True, (
        f"Sent: {where} took the test email from {settings.sender} to {settings.to}. "
        "If it isn't in that inbox in a few minutes, look in spam and in the mail service's "
        "log."
    )


class _Alert:
    """An email to the editor that the worker sends when it's due. A failed send is logged and
    tried again the next round; nothing is marked sent until the mail service has taken it."""

    def __init__(
        self,
        store: Store,
        settings: MailSettings,
        send: Callable[[MailSettings, EmailMessage], None] = send_smtp,
    ) -> None:
        self.store, self.settings, self.send = store, settings, send

    def _sent(self, message: EmailMessage, about: str) -> bool:
        """Send it. Returns whether the mail service took it."""
        try:
            self.send(self.settings, message)
        except OSError as e:  # smtplib's and ssl's errors are OSErrors too
            log.warning("couldn't email the editor about %s: %s", about, e)
            return False
        log.info("emailed the editor about %s", about)
        return True


class ReportAlert(_Alert):
    """Emails the editor about open reports not yet emailed, at most once every EVERY."""

    def check(self, now: datetime) -> bool:
        """Send the email if one is due. Returns whether one was sent."""
        reports, last_sent = self.store.reports_to_alert()
        if not reports or (last_sent is not None and now - last_sent < EVERY):
            return False
        if not self._sent(compose(self.settings, reports, now), f"{len(reports)} new reports"):
            return False
        self.store.mark_reports_alerted(max(r["id"] for r in reports), now)
        return True


class SourceAlert(_Alert):
    """Emails the editor about sources and cities' checks that have failed for
    SOURCE_FAILING_FOR, once per failure and at most once every SOURCES_EVERY."""

    def check(self, now: datetime) -> bool:
        """Send the email if one is due. Returns whether one was sent."""
        told, last_sent = self.store.sources_alerted()
        due = [
            f
            for f in failures(self.store, now)[0]
            if now - f.since >= SOURCE_FAILING_FOR and told.get(f.key) != f.since
        ]
        if not due or (last_sent is not None and now - last_sent < SOURCES_EVERY):
            return False
        about = f"failing sources: {', '.join(f.label for f in due)}"
        if not self._sent(compose_failing(self.settings, due, now), about):
            return False
        self.store.mark_sources_alerted({f.key: f.since for f in due}, now)
        return True
