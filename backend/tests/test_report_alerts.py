"""The editor's email about new problem reports (#427): when it goes, what it says, and its
settings. Mail is never sent: a fake takes each email."""

import smtplib
import ssl
import sys
from datetime import UTC, datetime, timedelta
from typing import ClassVar

import pytest

from nonews import alerts, cli
from nonews.alerts import MailSettings, ReportAlert, SourceAlert, compose
from nonews.ops import Worker
from tests.test_merge import add
from tests.test_ops import Clock, make_worker

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)
SETTINGS = MailSettings(
    host="smtp.example.com",
    port=2525,
    user="apikey",
    password="secret",  # noqa: S106 - a fake
    sender="alerts@example.com",
    to="editor@example.com",
)
MAIL_ENV = (
    "NONEWS_SMTP_HOST",
    "NONEWS_SMTP_PORT",
    "NONEWS_SMTP_USER",
    "NONEWS_SMTP_PASSWORD",
    "NONEWS_ALERT_FROM",
    "NONEWS_ALERT_TO",
    "NONEWS_EDITOR_EMAIL",
)


class Outbox:
    """Takes each email instead of a mail service, or fails like one that is down."""

    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def __call__(self, settings, message):
        if self.fail:
            raise smtplib.SMTPServerDisconnected("connection unexpectedly closed")
        self.sent.append(message)


@pytest.fixture
def reported(store):
    add(store, "a1", "example-news", "Council adopts water budget")
    add(store, "a2", "example-news", "Court rules on zoning appeal")
    return store


@pytest.fixture
def mail_env(monkeypatch):
    for name in MAIL_ENV:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def body(message):
    return message.get_content()


def test_new_reports_are_one_email_and_notes_stay_on_the_server(reported):
    reported.add_report("a1", "slanted", "my name is Pat, call me on 555-0100", NOW)
    reported.add_report("a2", "broken_link", "", NOW)
    outbox = Outbox()
    assert ReportAlert(reported, SETTINGS, outbox).check(NOW)
    [mail] = outbox.sent
    assert mail["Subject"] == "NoNews: 2 new problem reports"
    assert (mail["From"], mail["To"]) == ("alerts@example.com", "editor@example.com")
    text = body(mail)
    assert "slanted, with a note" in text
    assert "a1 (example-news): Council adopts water budget" in text
    assert "broken link\n" in text
    assert "Pat" not in text
    assert "555" not in text
    assert "nonews reports" in text


def test_reports_already_emailed_arent_sent_again(reported):
    reported.add_report("a1", "slanted", "", NOW)
    outbox = Outbox()
    alert = ReportAlert(reported, SETTINGS, outbox)
    assert alert.check(NOW)
    assert not alert.check(NOW + timedelta(hours=2))
    reported.add_report("a2", "other", "", NOW + timedelta(hours=2))
    assert alert.check(NOW + timedelta(hours=2))
    assert len(outbox.sent) == 2
    assert "#2 " in body(outbox.sent[1])
    assert "#1 " not in body(outbox.sent[1])


def test_at_most_one_email_an_hour(reported):
    outbox = Outbox()
    alert = ReportAlert(reported, SETTINGS, outbox)
    reported.add_report("a1", "slanted", "", NOW)
    assert alert.check(NOW)
    reported.add_report("a2", "other", "", NOW + timedelta(minutes=10))
    assert not alert.check(NOW + timedelta(minutes=30))  # waits for the hour
    reported.add_report("a1", "other", "", NOW + timedelta(minutes=40))
    assert alert.check(NOW + timedelta(hours=1))
    assert len(outbox.sent) == 2
    assert outbox.sent[1]["Subject"] == "NoNews: 2 new problem reports"


def test_no_email_without_new_reports(reported):
    outbox = Outbox()
    assert not ReportAlert(reported, SETTINGS, outbox).check(NOW)
    assert outbox.sent == []


def test_resolved_and_deleted_reports_arent_emailed(reported):
    first = reported.add_report("a1", "slanted", "", NOW)
    second = reported.add_report("a2", "other", "", NOW)
    reported.resolve_report(first, "fixed the headline", NOW)
    reported.delete_report(second)
    outbox = Outbox()
    assert not ReportAlert(reported, SETTINGS, outbox).check(NOW)
    assert outbox.sent == []


def test_a_report_after_the_newest_was_deleted_is_still_emailed(reported):
    first = reported.add_report("a1", "slanted", "", NOW)
    outbox = Outbox()
    alert = ReportAlert(reported, SETTINGS, outbox)
    assert alert.check(NOW)
    reported.delete_report(first)  # its writer asked for it to go (wiki: Privacy)
    later = reported.add_report("a2", "other", "", NOW + timedelta(hours=1))
    assert later > first  # SQLite alone would hand out the deleted row's id again
    assert alert.check(NOW + timedelta(hours=1))
    assert f"#{later} " in body(outbox.sent[1])


def test_a_failed_send_is_tried_again_and_nothing_is_marked_sent(reported, caplog):
    reported.add_report("a1", "slanted", "", NOW)
    down = Outbox(fail=True)
    assert not ReportAlert(reported, SETTINGS, down).check(NOW)
    assert "couldn't email the editor about 1 new reports" in caplog.text
    up = Outbox()
    assert ReportAlert(reported, SETTINGS, up).check(NOW + timedelta(minutes=30))
    assert len(up.sent) == 1


def test_a_burst_lists_twenty_and_counts_the_rest(reported):
    for i in range(25):
        reported.add_report("a1", "other", "", NOW + timedelta(seconds=i))
    outbox = Outbox()
    ReportAlert(reported, SETTINGS, outbox).check(NOW + timedelta(minutes=1))
    text = body(outbox.sent[0])
    assert outbox.sent[0]["Subject"] == "NoNews: 25 new problem reports"
    assert text.count("\n#") == 20
    assert "... and 5 more." in text


def test_a_report_on_a_story_no_longer_stored(reported):
    reported.add_report("gone", "other", "", NOW)
    text = body(compose(SETTINGS, reported.reports_to_alert()[0], NOW))
    assert "gone (unknown source): (story no longer stored)" in text
    assert "1 new problem report on NoNews" in text


def test_a_headline_cant_add_lines_to_the_email(reported):
    add(reported, "a3", "example-news", "Budget\r\nBcc: someone@example.org\u202e")
    reported.add_report("a3", "other", "", NOW)
    mail = compose(SETTINGS, reported.reports_to_alert()[0], NOW)
    assert "\nBcc:" not in body(mail)
    assert "\u202e" not in body(mail)
    assert mail["Bcc"] is None


# --- settings ------------------------------------------------------------------------------


def test_off_without_a_mail_server(mail_env):
    mail_env.setenv("NONEWS_ALERT_TO", "editor@example.com")
    assert MailSettings.from_env() is None


def test_settings_from_the_environment(mail_env):
    for name, value in {
        "NONEWS_SMTP_HOST": " smtp.example.com ",
        "NONEWS_SMTP_PORT": "2525",
        "NONEWS_SMTP_USER": "apikey",
        "NONEWS_SMTP_PASSWORD": "secret",
        "NONEWS_ALERT_FROM": "alerts@example.com",
        "NONEWS_EDITOR_EMAIL": "editor@example.com",
    }.items():
        mail_env.setenv(name, value)
    assert MailSettings.from_env() == SETTINGS
    mail_env.setenv("NONEWS_ALERT_TO", "me@example.net")
    assert MailSettings.from_env().to == "me@example.net"
    mail_env.delenv("NONEWS_SMTP_PORT")
    assert MailSettings.from_env().port == 587


def test_the_password_isnt_in_the_settings_text():
    assert "secret" not in repr(SETTINGS)
    assert "port=2525" in repr(SETTINGS)


def test_a_missing_setting_stops_the_worker_at_start(mail_env):
    mail_env.setenv("NONEWS_SMTP_HOST", "smtp.example.com")
    mail_env.setenv("NONEWS_SMTP_USER", "apikey")
    with pytest.raises(ValueError, match="NONEWS_SMTP_PASSWORD, NONEWS_ALERT_FROM"):
        MailSettings.from_env()


@pytest.mark.parametrize("port", ["25x", "0", "70000", "-1"])
def test_a_mistyped_port_stops_the_worker_at_start(mail_env, port):
    mail_env.setenv("NONEWS_SMTP_HOST", "smtp.example.com")
    mail_env.setenv("NONEWS_SMTP_PORT", port)
    with pytest.raises(ValueError, match="NONEWS_SMTP_PORT"):
        MailSettings.from_env()


# --- sending -------------------------------------------------------------------------------


class FakeSMTP:
    """Stands in for smtplib's connections and records what was done, sending nothing."""

    calls: ClassVar[list[tuple]] = []

    def __init__(self, host, port, timeout, context=None):
        self.calls.append(("connect", type(self).__name__, host, port, context is not None))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context):
        self.calls.append(("starttls", isinstance(context, ssl.SSLContext)))

    def login(self, user, password):
        self.calls.append(("login", user))

    def send_message(self, message):
        self.calls.append(("send", message["To"]))


class FakeSMTPSSL(FakeSMTP):
    pass


@pytest.fixture
def fake_smtp(monkeypatch):
    FakeSMTP.calls = []
    monkeypatch.setattr(alerts.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(alerts.smtplib, "SMTP_SSL", FakeSMTPSSL)
    return FakeSMTP.calls


def test_sending_starts_tls_before_signing_in(fake_smtp):
    alerts.send_smtp(SETTINGS, compose(SETTINGS, [], NOW))
    assert fake_smtp == [
        ("connect", "FakeSMTP", "smtp.example.com", 2525, False),
        ("starttls", True),
        ("login", "apikey"),
        ("send", "editor@example.com"),
    ]


def test_port_465_is_tls_from_the_start(fake_smtp):
    settings = MailSettings(**{**SETTINGS.__dict__, "port": 465})
    alerts.send_smtp(settings, compose(settings, [], NOW))
    assert fake_smtp[0] == ("connect", "FakeSMTPSSL", "smtp.example.com", 465, True)
    assert ("starttls", True) not in fake_smtp


# --- the worker ----------------------------------------------------------------------------


def test_the_worker_emails_about_new_reports_each_round(reported, tmp_path):
    clock = Clock(datetime(2026, 12, 25, 10, 0, tzinfo=UTC))
    worker, _ = make_worker(reported, tmp_path, clock)
    outbox = Outbox()
    worker.alerts = [ReportAlert(reported, SETTINGS, outbox)]
    worker.run(rounds=1)
    assert outbox.sent == []
    reported.add_report("a1", "slanted", "", clock())
    worker.run(rounds=1)
    assert len(outbox.sent) == 1


def test_a_failed_check_doesnt_stop_the_worker(reported, tmp_path, caplog):
    clock = Clock(datetime(2026, 12, 25, 10, 0, tzinfo=UTC))
    worker, calls = make_worker(reported, tmp_path, clock)

    class Broken:
        def check(self, now):
            raise RuntimeError("database is locked")

    reported.add_report("a1", "slanted", "", clock())
    for at in (clock() - timedelta(days=3), clock()):
        reported.fetch_failed("nyc-council", "403", at)
    outbox = Outbox()
    worker.alerts = [
        Broken(),
        ReportAlert(reported, SETTINGS, outbox),
        SourceAlert(reported, SETTINGS, outbox),
    ]
    worker.run(rounds=1)
    assert "couldn't check whether to email the editor" in caplog.text
    assert len(outbox.sent) == 2  # nor does it stop the other emails, in the same round
    worker.run(rounds=1)
    assert len(calls) == 2


def test_worker_command_turns_the_email_on_with_the_settings(reported, mail_env):
    seen = {}

    def run(self, rounds=None):
        seen["alerts"] = self.alerts

    mail_env.setattr(Worker, "run", run)
    mail_env.setattr(sys, "argv", ["nonews", "--db", reported.path, "worker"])
    cli.main()
    assert seen["alerts"] == []
    for name, value in {
        "NONEWS_SMTP_HOST": "smtp.example.com",
        "NONEWS_SMTP_USER": "apikey",
        "NONEWS_SMTP_PASSWORD": "secret",
        "NONEWS_ALERT_FROM": "alerts@example.com",
        "NONEWS_ALERT_TO": "editor@example.com",
    }.items():
        mail_env.setenv(name, value)
    cli.main()
    assert [type(a) for a in seen["alerts"]] == [ReportAlert, SourceAlert]
    assert {a.settings.host for a in seen["alerts"]} == {"smtp.example.com"}


# --- the test email (nonews alert-test, #456) ----------------------------------------------

FULL_ENV = {
    "NONEWS_SMTP_HOST": "smtp.example.com",
    "NONEWS_SMTP_PORT": "2525",
    "NONEWS_SMTP_USER": "apikey",
    "NONEWS_SMTP_PASSWORD": "secret",
    "NONEWS_ALERT_FROM": "alerts@example.com",
    "NONEWS_EDITOR_EMAIL": "editor@example.com",
}


def set_mail(mail_env, **changes):
    for name, value in {**FULL_ENV, **changes}.items():
        if value is None:
            mail_env.delenv(name, raising=False)
        else:
            mail_env.setenv(name, value)


def test_the_test_email_goes_with_the_workers_settings(mail_env):
    set_mail(mail_env)
    outbox = Outbox()
    sent, text = alerts.send_test(NOW, outbox)
    assert sent
    assert text.startswith("Sent: smtp.example.com:2525 took the test email")
    assert "from alerts@example.com to editor@example.com" in text
    assert "secret" not in text
    (message,) = outbox.sent
    assert message["To"] == "editor@example.com"
    assert message["From"] == "alerts@example.com"
    assert message["Subject"] == "NoNews: test email"
    assert "problem reports and failing sources" in message.get_content()
    assert "marked as emailed" in message.get_content()


def test_the_test_email_prefers_the_alert_address(mail_env):
    set_mail(mail_env, NONEWS_ALERT_TO="me@example.net")
    outbox = Outbox()
    assert alerts.send_test(NOW, outbox)[0]
    assert outbox.sent[0]["To"] == "me@example.net"


def test_the_test_email_says_when_alerts_are_off(mail_env):
    outbox = Outbox()
    sent, text = alerts.send_test(NOW, outbox)
    assert not sent
    assert "off: NONEWS_SMTP_HOST isn't set" in text
    assert outbox.sent == []


def test_the_test_email_names_a_missing_setting(mail_env):
    set_mail(mail_env, NONEWS_SMTP_PASSWORD=None)
    outbox = Outbox()
    sent, text = alerts.send_test(NOW, outbox)
    assert not sent
    assert "set NONEWS_SMTP_PASSWORD too" in text
    assert outbox.sent == []


def test_the_test_email_says_when_the_mail_service_refuses(mail_env):
    set_mail(mail_env)

    def refuse(settings, message):
        raise smtplib.SMTPAuthenticationError(535, b"Authentication failed")

    sent, text = alerts.send_test(NOW, refuse)
    assert not sent
    assert text.startswith("The test email wasn't sent through smtp.example.com:2525:")
    assert "Authentication failed" in text
    assert "secret" not in text


def test_alert_test_command_sends_without_the_database(mail_env, fake_smtp, tmp_path, capsys):
    set_mail(mail_env)
    db = tmp_path / "nonews.db"
    mail_env.setattr(sys, "argv", ["nonews", "--db", str(db), "alert-test"])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == 0
    assert ("send", "editor@example.com") in fake_smtp
    assert "Sent:" in capsys.readouterr().out
    assert not db.exists()  # the database wasn't opened, so no report was marked


def test_alert_test_command_fails_when_alerts_are_off(mail_env, fake_smtp, tmp_path, capsys):
    mail_env.setattr(sys, "argv", ["nonews", "--db", str(tmp_path / "nonews.db"), "alert-test"])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == 1
    assert fake_smtp == []
    assert "NONEWS_SMTP_HOST isn't set" in capsys.readouterr().out
