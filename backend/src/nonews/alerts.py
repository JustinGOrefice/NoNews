"""The editor's email about new problem reports (#427, wiki: Hosting).

The privacy policy says the editor reads every report, so the worker tells the editor when new
ones come in. It looks once a round (every 30 minutes) and sends at most one email an hour,
listing every open report since the last email, so a burst of reports is one email. The email
names each report's story, reason and time, and whether it has a note, but not the note: the
note is the reader's own words, and it stays on the server, where `nonews reports` shows it.

Off unless deploy/.env has the mail settings. It sends through a mail service's SMTP server,
over TLS only. DigitalOcean blocks outbound ports 25, 465 and 587 on droplets, so a server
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

from .store import Store

log = logging.getLogger(__name__)

EVERY = timedelta(hours=1)  # the most often the editor is emailed
LISTED = 20  # reports named in one email; the rest are counted
TIMEOUT_S = 30.0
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


def compose_test(settings: MailSettings, now: datetime) -> EmailMessage:
    """The email `nonews alert-test` sends, to check the mail settings. It names no report."""
    lines = [
        "This is a test of the NoNews problem-report email, sent by `nonews alert-test`.",
        "",
        "It came through the same mail service and settings as the worker's emails about new",
        "problem reports, so those will reach this address too. No report was sent or marked",
        "as emailed.",
    ]
    return _message(settings, "NoNews: test email about problem reports", lines, now)


def _message(
    settings: MailSettings, subject: str, lines: list[str], now: datetime
) -> EmailMessage:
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
            "The problem-report email is off: NONEWS_SMTP_HOST isn't set. Add the mail "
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


class ReportAlert:
    """Emails the editor about open reports not yet emailed, at most once every EVERY. A failed
    send is logged and tried again the next round; nothing is marked sent until the mail
    service has taken the email."""

    def __init__(
        self,
        store: Store,
        settings: MailSettings,
        send: Callable[[MailSettings, EmailMessage], None] = send_smtp,
    ) -> None:
        self.store, self.settings, self.send = store, settings, send

    def check(self, now: datetime) -> bool:
        """Send the email if one is due. Returns whether one was sent."""
        reports, last_sent = self.store.reports_to_alert()
        if not reports or (last_sent is not None and now - last_sent < EVERY):
            return False
        try:
            self.send(self.settings, compose(self.settings, reports, now))
        except OSError as e:  # smtplib's and ssl's errors are OSErrors too
            log.warning("couldn't email the editor about %d new reports: %s", len(reports), e)
            return False
        self.store.mark_reports_alerted(max(r["id"] for r in reports), now)
        log.info("emailed the editor about %d new reports", len(reports))
        return True
