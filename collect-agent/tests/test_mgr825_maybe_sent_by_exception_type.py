"""מנהל 825 · VVVVVVVVVVVVV (מבקר 599) — «ייתכן שנשלח» נקבע לפי סוג החריגה / שלב השליחה, לא לפי המחרוזת "Timeout".

הבאג: `app/channels.py` קבע `err.maybe_sent` רק כש-"Timeout" הופיע בטקסט השגיאה. ניתוק אחרי שהבקשה נכתבה
(`httpx.RemoteProtocolError`, `httpx.ReadError`) עמום כמו ReadTimeout, אבל סומן «לא נשלחה» ⇒ «שלח שוב» / הסבב הבא
⇒ קריאה שנייה לספק ⇒ הלקוח מקבל את אותה הודעה פעמיים. ובכיוון ההפוך: ConnectTimeout (החיבור לא נוצר — ודאי לא יצאה)
סומן «ייתכן שיצאה» ולא עבר לספק הגיבוי.

התיקון: `SendResult.maybe_sent` נקבע ב-adapter (`base.transport_maybe_sent` ל-HTTP; שלב `send_message` ל-SMTP),
ו-`Notifier` / `DryRunSender` קוראים את הדגל.
"""
import smtplib
from pathlib import Path

import httpx
import pytest

from app.integrations.base import EmailMessageOut, SmsMessage, transport_maybe_sent
from app.integrations.email import ResendEmail, SmtpEmail
from app.integrations.notifier import Notifier
from app.integrations.sms import InforUSms, Sms019
from tests.test_critic_round572_sms_timeout_resent_next_dispatch import _setup as _reminder_setup
from tests.test_critic_round588_draft_timeout_marked_not_sent_resend import _setup as _draft_setup
from tests.test_critic_round588_draft_timeout_marked_not_sent_resend import _status
from tests.test_integrations_notifier import OK_INFORU, N, counting

AMBIGUOUS = [httpx.ReadTimeout, httpx.WriteTimeout, httpx.ReadError, httpx.WriteError,
             httpx.RemoteProtocolError, httpx.CloseError, httpx.LocalProtocolError]
NEVER_SENT = [httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout, httpx.ProxyError,
              httpx.UnsupportedProtocol]


# ---------------------------------------------------------------- יחידה: הסיווג
@pytest.mark.parametrize("exc", AMBIGUOUS)
def test_after_request_written_is_maybe_sent(exc):
    assert transport_maybe_sent(exc("x")) is True


@pytest.mark.parametrize("exc", NEVER_SENT)
def test_before_connection_is_never_sent(exc):
    assert transport_maybe_sent(exc("x")) is False


def test_unknown_error_type_defaults_to_maybe_sent():
    class NewKind(httpx.TransportError):
        pass
    assert transport_maybe_sent(NewKind("x")) is True
    assert transport_maybe_sent(RuntimeError("x")) is True


# ---------------------------------------------------------------- adapter
@pytest.mark.parametrize("adapter", [Sms019, InforUSms])
@pytest.mark.parametrize("exc", AMBIGUOUS)
def test_sms_adapter_marks_ambiguous(adapter, exc):
    t, calls = counting(exc=exc)
    r = adapter("u", "t", "Gabi", transport=t).send(SmsMessage("0501234567", "x", "k"))
    assert not r.ok and r.retryable and r.maybe_sent and len(calls) == 1


@pytest.mark.parametrize("adapter", [Sms019, InforUSms])
@pytest.mark.parametrize("exc", NEVER_SENT)
def test_sms_adapter_marks_never_sent(adapter, exc):
    t, _ = counting(exc=exc)
    r = adapter("u", "t", "Gabi", transport=t).send(SmsMessage("0501234567", "x", "k"))
    assert not r.ok and r.retryable and not r.maybe_sent


def test_refusal_and_success_are_not_maybe_sent():
    t, _ = counting(status=503)
    assert not InforUSms("u", "t", "S", transport=t).send(SmsMessage("0501234567", "x")).maybe_sent
    t, _ = counting(json=OK_INFORU)
    r = InforUSms("u", "t", "S", transport=t).send(SmsMessage("0501234567", "x"))
    assert r.ok and not r.maybe_sent


def test_resend_email_adapter_marks_ambiguous():
    t, _ = counting(exc=httpx.RemoteProtocolError)
    r = ResendEmail("re", "o@s.co", transport=t).send(EmailMessageOut(to="d@example.com", subject="s", text="t"))
    assert not r.ok and r.maybe_sent


# ---------------------------------------------------------------- Notifier: גיבוי
@pytest.mark.parametrize("exc", [httpx.RemoteProtocolError, httpx.ReadError, httpx.ReadTimeout])
def test_ambiguous_does_not_fail_over(exc):
    t1, c1 = counting(exc=exc)
    t2, c2 = counting(json=OK_INFORU)
    te, ce = counting(json={"id": "e1"})
    rep = Notifier([Sms019("u", "t", "S1", transport=t1), InforUSms("u", "t", "S2", transport=t2)],
                   ResendEmail("re", "o@s.co", transport=te)).send(N)
    assert not rep.delivered and len(c1) == 1 and len(c2) == 0 and len(ce) == 0
    assert rep.as_dict()["attempts"][0]["maybe_sent"] is True


@pytest.mark.parametrize("exc", [httpx.ConnectTimeout, httpx.ConnectError])
def test_never_sent_fails_over_to_backup_provider(exc):
    t1, _ = counting(exc=exc)
    t2, c2 = counting(json=OK_INFORU)
    rep = Notifier([Sms019("u", "t", "S1", transport=t1),
                    InforUSms("u", "t", "S2", transport=t2)]).send(N)
    assert rep.delivered and rep.final.provider == "inforu" and len(c2) == 1


def test_ambiguous_failover_still_opt_in():
    t1, _ = counting(exc=httpx.RemoteProtocolError)
    te, _ = counting(json={"id": "e1"})
    rep = Notifier([InforUSms("u", "t", "S1", transport=t1)],
                   ResendEmail("re", "o@s.co", transport=te), failover_on_timeout=True).send(N)
    assert rep.delivered


# ---------------------------------------------------------------- מקצה לקצה: תזכורת
@pytest.mark.parametrize("exc", [httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError])
def test_reminder_disconnect_is_not_resent_next_dispatch(svc, fake_gi, exc):
    calls, st = _reminder_setup(svc, fake_gi, exc)
    assert len(calls) == 1 and st == "send_unknown"


@pytest.mark.parametrize("exc", [httpx.ConnectTimeout, httpx.ConnectError])
def test_reminder_never_sent_retries_next_dispatch(svc, fake_gi, exc):
    calls, st = _reminder_setup(svc, fake_gi, exc)
    assert len(calls) == 2 and st == "sent_dry_run"


# ---------------------------------------------------------------- מקצה לקצה: תשובה מאושרת
def test_draft_connect_timeout_is_not_sent_and_resend_sends(svc, fake_gi):
    api, did, calls = _draft_setup(svc, fake_gi, httpx.ConnectTimeout)
    assert _status(svc, did) == ("rejected", "system:send_error")
    api.post(f"/conversation/drafts/{did}/approve")
    assert len(calls) == 2 and _status(svc, did)[0] == "sent_dry_run"


def test_draft_write_error_marked_maybe_sent_and_resend_blocked(svc, fake_gi):
    api, did, calls = _draft_setup(svc, fake_gi, httpx.WriteError)
    assert _status(svc, did)[0] == "send_unknown"
    api.post(f"/conversation/drafts/{did}/approve")
    assert len(calls) == 1


# ---------------------------------------------------------------- SMTP: שלב השליחה
class _Smtp:
    is_mock = True

    def __init__(self, fail_at=None, exc=None, refuse=False):
        self.fail_at, self.exc, self.refuse, self.sent = fail_at, exc, refuse, 0

    def _step(self, name):
        if self.fail_at == name:
            raise self.exc

    def starttls(self, context=None):
        self._step("starttls")

    def login(self, u, p):
        self._step("login")

    def send_message(self, m):
        self.sent += 1
        self._step("send")
        return {"x@y.z": (550, b"no")} if self.refuse else {}

    def quit(self):
        self._step("quit")


def _smtp(fail_at=None, exc=None, refuse=False):
    conn = _Smtp(fail_at, exc, refuse)

    def f(host, port, timeout=None):
        if fail_at == "connect":
            raise exc
        return conn
    f.is_mock = True
    return SmtpEmail("h", 587, "u", "p", "o@s.co", factory=f), conn


MAIL = EmailMessageOut(to="d@example.com", subject="s", text="t", idempotency_key="k1")


@pytest.mark.parametrize("exc", [smtplib.SMTPServerDisconnected("Connection unexpectedly closed"),
                                 TimeoutError("timed out"), ConnectionResetError("reset")])
def test_smtp_failure_during_send_is_maybe_sent(exc):
    s, conn = _smtp("send", exc)
    r = s.send(MAIL)
    assert not r.ok and r.maybe_sent and conn.sent == 1


@pytest.mark.parametrize("stage", ["connect", "starttls", "login"])
@pytest.mark.parametrize("exc", [TimeoutError("timed out"), smtplib.SMTPServerDisconnected("closed"),
                                 ConnectionRefusedError("refused")])
def test_smtp_failure_before_send_is_never_sent(stage, exc):
    s, conn = _smtp(stage, exc)
    r = s.send(MAIL)
    assert not r.ok and not r.maybe_sent and conn.sent == 0


@pytest.mark.parametrize("exc", [smtplib.SMTPDataError(554, b"rejected"), smtplib.SMTPDataError(451, b"try later"),
                                 smtplib.SMTPSenderRefused(550, b"no", "o@s.co")])
def test_smtp_explicit_refusal_during_send_is_not_maybe_sent(exc):
    s, _ = _smtp("send", exc)
    r = s.send(MAIL)
    assert not r.ok and not r.maybe_sent


def test_smtp_recipient_refused_is_not_maybe_sent():
    s, _ = _smtp(refuse=True)
    r = s.send(MAIL)
    assert not r.ok and not r.maybe_sent and "נדחה" in r.error


@pytest.mark.parametrize("exc", [smtplib.SMTPServerDisconnected("closed"), OSError("broken pipe")])
def test_smtp_quit_failure_after_accepted_message_is_success(exc):
    """השרת אישר את ההודעה; ניתוק ב-QUIT לא הופך אותה ל«לא נשלחה» (אחרת «שלח שוב» = מייל כפול)."""
    s, conn = _smtp("quit", exc)
    r = s.send(MAIL)
    assert r.ok and not r.maybe_sent and conn.sent == 1
    assert s.send(MAIL).duplicate and conn.sent == 1


def test_smtp_quit_failure_does_not_hide_original_error():
    class Both(_Smtp):
        def quit(self):
            raise smtplib.SMTPServerDisconnected("closed")
    conn = Both("login", smtplib.SMTPAuthenticationError(535, b"bad"))

    def f(host, port, timeout=None):
        return conn
    f.is_mock = True
    r = SmtpEmail("h", 587, "u", "p", "o@s.co", factory=f).send(MAIL)
    assert not r.ok and "SMTPAuthenticationError" in r.error and not r.maybe_sent


# ---------------------------------------------------------------- הגנות מקור
APP = Path(__file__).resolve().parents[1] / "app"


def test_source_maybe_sent_not_decided_by_error_string():
    ch = (APP / "channels.py").read_text(encoding="utf-8")
    line = next(ln for ln in ch.splitlines() if "err.maybe_sent =" in ln)
    assert '"Timeout"' not in line and "maybe_sent" in line.split("=", 1)[1]
    nt = (APP / "integrations" / "notifier.py").read_text(encoding="utf-8")
    assert '"Timeout" in' not in nt and "r.maybe_sent" in nt


def test_source_http_adapter_sets_flag_from_exception():
    src = (APP / "integrations" / "http.py").read_text(encoding="utf-8")
    assert "maybe_sent=transport_maybe_sent(e)" in src
