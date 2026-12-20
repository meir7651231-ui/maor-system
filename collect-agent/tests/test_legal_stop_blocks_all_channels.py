"""משפט 15.12 (9d7dacf7) · §30א(ד): אחרי «הסר» / `owner_opt_out` / «אל תפנו אליי» (גם מסויג — `soft_no_contact`)
**אף הודעה לא יוצאת ללקוח** — לא ב-SMS (019 / InforU) ולא במייל — גם לא מה שכבר בתור: תזכורת שנכשלה בכל הספקים
וממתינה לסבב הבא, תזכורת «ייתכן שיצאה» (send_unknown), תשובה מאושרת שממתינה לחלון השליחה, ותשובה שנכשלה ו«🔁 שלח
שוב». החריג היחיד: אישור העצירה עצמו ללקוח (באותו ערוץ, בלי סכום / קישור / בקשת תשלום — פסיקה §2).

הכול MockTransport (019, InforU) ו-factory מדומה ל-SMTP — שום רשת, שום הרשמה לספק. כל קריאה לספק נספרת
**בשכבת התעבורה** (לא ביומן השירות) ⇒ גם ניסיון שנכשל, וגם מעבר לגיבוי, נספרים."""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from email import message_from_bytes, policy
from urllib.parse import unquote_plus

import httpx
import pytest
from fastapi.testclient import TestClient

from app.channels import DryRunSender
from app.integrations.email import SmtpEmail
from app.integrations.sms import InforUSms, Sms019
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN, TZ

PHONE, EMAIL, OWNER = "050-1234567", "c1@example.com", "owner@studio.example"
OK_019 = "<sms><status>0</status><message>ok</message><shipment_id>s-1</shipment_id></sms>"


class Net:
    """מצב לכל ספק: ok / down (503 · SMTP: החיבור נדחה ⇒ ודאי לא יצא) / timeout (ReadTimeout ⇒ ייתכן שיצא)."""

    def __init__(self):
        self.mode = {"019": "down", "inforu": "down", "smtp": "down"}
        self.hits: list[tuple[str, str, str]] = []      # (ספק, נמען, טקסט)

    def _http(self, name):
        def h(req: httpx.Request):
            text = unquote_plus(req.content.decode("utf-8", "replace"))
            self.hits.append((name, "sms", text))
            m = self.mode[name]
            if m == "timeout":
                raise httpx.ReadTimeout("x", request=req)
            if m == "down":
                return httpx.Response(503)
            return httpx.Response(200, text=OK_019) if name == "019" else httpx.Response(200, json={"StatusId": 1})
        return httpx.MockTransport(h)

    def _smtp(self):
        net = self

        class Conn:
            def starttls(self, context=None):
                pass

            def login(self, u, p):
                pass

            def send_message(self, m):
                net.hits.append(("smtp", str(m["To"]), _mail_text(m)))
                return {}

            def quit(self):
                pass

        def factory(host, port, timeout=None):
            if net.mode["smtp"] == "down":
                raise ConnectionRefusedError("down")
            return Conn()
        factory.is_mock = True
        return factory

    def sender(self):
        return DryRunSender(sms=[Sms019("u", "t", "Gabi", transport=self._http("019")),
                                 InforUSms("u", "t", "Gabi", transport=self._http("inforu"))],
                            email=SmtpEmail("smtp.gabi.example", 587, "u", "p", "gabi@studio.example",
                                            factory=self._smtp()),
                            allow_mock_transport=True)

    def ok(self):
        self.mode = {"019": "ok", "inforu": "ok", "smtp": "ok"}

    def mark(self) -> int:
        return len(self.hits)

    def to_customer(self, since: int):
        """קריאות לספקים מאז `since` שמיועדות ללקוח (לא מיילים לבעל העסק)."""
        return [h for h in self.hits[since:] if not (h[0] == "smtp" and OWNER in h[1])]


def _mail_text(m) -> str:
    msg = message_from_bytes(m.as_bytes(), policy=policy.default)
    parts = [p.get_content() for p in msg.walk() if p.get_content_type() in ("text/plain", "text/html")]
    return str(msg["Subject"]) + "\n" + "\n".join(parts)


_URL = re.compile(r"https?://[^\s<\"']+")


def _is_ack(text: str) -> bool:
    """אישור העצירה המותר: בלי סכום, בלי קישור תשלום, בלי בקשת תשלום. קישור יחיד שמותר: קישור ההסרה (`/u/`) —
    מנגנון הסירוב של §30א עצמו. משפט §2א (17.12): מותר ומומלץ באישור «עצרנו» של `soft_no_contact`; בהסרה מלאה —
    בלי קישור כלל (נאכף ב-`_assert_silent`)."""
    if any(s in text for s in ("1,200", "1200", "₪", "לתשלום", "greeninvoice")):
        return False
    return all(u.startswith("https://gabi.example/u/") for u in _URL.findall(text))


@pytest.fixture
def env(svc, fake_gi):
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] == "doc1"]   # לקוח/ה אחד/ת: דנה (SMS + מייל)
    net = Net()
    svc.sender = net.sender()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    api.post("/sync")
    return svc, api, net


def _queue_reminder(svc, api):
    created = api.post("/plan").json()["created"]
    assert len(created) == 1, created
    assert api.post(f"/reminders/{created[0]}/approve").status_code == 200
    return created[0]


def _stop(kind, svc, api):
    if kind == "owner_opt_out":
        assert api.post("/customers/1/opt-out").status_code == 200
    elif kind == "sms_stop":
        svc.inbound("sms", PHONE, "הסר")
    elif kind == "email_stop":
        svc.inbound("email", EMAIL, "תפסיקו לשלוח לי, הסירו אותי")
    elif kind == "soft_no_contact":
        svc.inbound("sms", PHONE, "אני מעדיפה שלא תפנו אליי")
    else:
        raise AssertionError(kind)
    c = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    if kind == "soft_no_contact":                                # השהיה (לא הסרה) — עד הכרעת בעל העסק
        assert not c["opted_out"] and (c["paused_reason"] or "").startswith("soft_no_contact"), dict(c)
    else:
        assert c["opted_out"], (kind, dict(c))                   # העצירה נקלטה — אחרת הבדיקה ריקה


def _drain(svc, api, clock, days=3):
    """כל מה שיכול לשלוח: ריצות dispatch (כולל flush של תשובות), תכנון חדש + ניסיון אישור, אישור כל טיוטה
    ממתינה (כולל «🔁 שלח שוב» לשנכשלה), flush ידני — כמה ימים."""
    for _ in range(days):
        clock.now = (clock.now + timedelta(days=1)).replace(hour=10, minute=0)
        api.post("/dispatch")
        for rid in api.post("/plan").json().get("created", []):
            api.post(f"/reminders/{rid}/approve")
        for d in svc.db.q("SELECT id FROM drafts WHERE status IN ('pending_approval','needs_owner','rejected')"):
            api.post(f"/conversation/drafts/{d['id']}/approve")   # הגרוע מכול: בעל העסק מאשר כל מה שממתין
        api.post("/dispatch")
        api.post("/conversation/flush")


def _assert_silent(net, since, kind):
    got = net.to_customer(since)
    if kind == "owner_opt_out":
        assert got == [], got                                   # הכרעת בעל העסק ⇒ אפס, גם לא אישור
        return
    bad = [h for h in got if not _is_ack(h[2])]
    assert not bad, bad                                         # שום תזכורת / קישור / סכום
    if kind == "soft_no_contact" and got:
        assert "https://gabi.example/u/" in got[0][2], got        # §2א: «יכול וצריך» — הלקוח הופך השהיה להסרה בעצמו
    if kind != "soft_no_contact":
        # משפט §2א (17.12): הסרה מלאה ⇒ האישור יוצא **בלי** קישור הסרה (הלקוח כבר הוסר) — בלי שום קישור
        assert not any(_URL.findall(h[2]) for h in got), got
    assert len(got) <= 1, got                                   # לכל היותר אישור העצירה, פעם אחת, בערוץ אחד


STOPS = ["owner_opt_out", "sms_stop", "email_stop", "soft_no_contact"]


# ---------------------------------------------------------------- תזכורת שנכשלה בכל הספקים וממתינה לסבב הבא
@pytest.mark.parametrize("kind", STOPS)
def test_queued_retry_after_total_failure_never_goes_out(env, clock, kind):
    svc, api, net = env
    rid = _queue_reminder(svc, api)
    api.post("/dispatch")                                       # 019 ⇒ 503 ⇒ InforU ⇒ 503 ; SMTP נדחה
    assert {h[0] for h in net.hits} == {"019", "inforu"}, net.hits   # הגיבוי נוסה, המייל לא הגיע לשליחה
    assert svc._reminder(rid)["status"] == "approved"           # בתור לסבב הבא
    net.ok()
    since = net.mark()
    _stop(kind, svc, api)
    _drain(svc, api, clock)
    _assert_silent(net, since, kind)
    assert svc._reminder(rid)["status"] not in ("approved", "sending", "sent_dry_run", "sent")


# ---------------------------------------------------------------- SMS יצא, המייל של אותה תזכורת בתור
@pytest.mark.parametrize("kind", STOPS)
def test_queued_email_half_after_sms_failover(env, clock, kind):
    """019 נופל ⇒ InforU (גיבוי) מצליח ⇒ SMS יצא; SMTP נופל ⇒ התזכורת יצאה (נספרת). אחרי העצירה: גם בסבבים
    הבאים אין מייל ואין SMS."""
    svc, api, net = env
    net.mode = {"019": "down", "inforu": "ok", "smtp": "down"}
    _queue_reminder(svc, api)
    api.post("/dispatch")
    assert [h[0] for h in net.hits] == ["019", "inforu"], net.hits
    net.ok()
    since = net.mark()
    _stop(kind, svc, api)
    _drain(svc, api, clock, days=5)
    _assert_silent(net, since, kind)


# ---------------------------------------------------------------- «ייתכן שיצאה» (send_unknown) — לא חוזר, גם לא באישור
@pytest.mark.parametrize("kind", STOPS)
def test_send_unknown_reminder_never_retried_after_stop(env, clock, kind):
    svc, api, net = env
    net.mode = {"019": "timeout", "inforu": "ok", "smtp": "down"}
    rid = _queue_reminder(svc, api)
    api.post("/dispatch")
    assert [h[0] for h in net.hits] == ["019"]                  # ייתכן שיצא ⇒ לא עוברים לגיבוי
    assert svc._reminder(rid)["status"] == "send_unknown"
    net.ok()
    since = net.mark()
    _stop(kind, svc, api)
    assert api.post(f"/reminders/{rid}/approve").status_code >= 400
    _drain(svc, api, clock)
    _assert_silent(net, since, kind)


# ---------------------------------------------------------------- תשובה מאושרת שממתינה לחלון השליחה
def test_approved_reply_waiting_for_window_not_sent_after_owner_opt_out(env, clock):
    svc, api, net = env
    net.ok()
    clock.now = datetime(2026, 11, 8, 23, 30, tzinfo=TZ)        # מחוץ לחלון ⇒ התשובה ממתינה
    did = svc.inbound("sms", PHONE, "איך משלמים?")["draft_id"]
    api.post(f"/conversation/drafts/{did}/approve")
    since = net.mark()
    assert net.to_customer(0) == []
    _stop("owner_opt_out", svc, api)
    _drain(svc, api, clock)
    _assert_silent(net, since, "owner_opt_out")


# ---------------------------------------------------------------- תשובה שנכשלה ⇒ «🔁 שלח שוב» אחרי העצירה
@pytest.mark.parametrize("kind", STOPS)
def test_failed_reply_resend_blocked_after_stop(env, clock, kind):
    svc, api, net = env
    did = svc.inbound("sms", PHONE, "איך משלמים?")["draft_id"]
    api.post(f"/conversation/drafts/{did}/approve")             # 019 + InforU ⇒ 503 ⇒ send_error
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "rejected"
    net.ok()
    since = net.mark()
    _stop(kind, svc, api)
    api.post(f"/conversation/drafts/{did}/approve")
    _drain(svc, api, clock)
    _assert_silent(net, since, kind)


# ---------------------------------------------------------------- בקרה: בלי עצירה — התור כן יוצא (הבדיקות לא ריקות)
def test_control_without_stop_queue_goes_out(env, clock):
    svc, api, net = env
    rid = _queue_reminder(svc, api)
    api.post("/dispatch")
    net.ok()
    since = net.mark()
    _drain(svc, api, clock, days=1)
    got = net.to_customer(since)
    assert svc._reminder(rid)["status"] == "sent_dry_run"
    assert {h[0] for h in got} >= {"019", "smtp"} and not all(_is_ack(h[2]) for h in got), got
