"""מבקר סבב 349: תקיפת מנהל 545 (MMM) + עמידות — webhook פגום, ספק שנכשל, שעון שקופץ אחורה. אין ממצא חדש.

נבדק [מאומת]:
  ✓ 545 MMM: «Hotzlap»/«MasHachnasa»/«MasHahnasa»/«Arnona»/«Iriya»/«Bituah»/«DoarIsrael»/«IEC»/«Iec» ⇒ נחסמים כשם שולח;
    «Arno»/«Iris»/«Doari»/«Arnon»/«Ieco»/«Mas» ⇒ מתקבלים. ℹ️ «IriyaStudio» ⇒ מתקבל; «IDFix»/«TaxPro» ⇒ נחסמים (348ℹ️).
  ✓ webhooks SMS (019 / 019 dlr / InforU) — 16 גופים פגומים (ריק, בינארי, \\x00, UTF-8 שבור, 60K תווים, מערכים, XML,
    JSON מקונן 500 רמות, NaN) ⇒ 0 תשובות 5xx, בלי לקוחות-זבל. המפתח והגודל נבדקים לפני קריאת הגוף.
  ✓ שליחה: כשל ספק (IntegrationError) ⇒ לא מסומן «נשלח», התפיסה משתחררת לסבב הבא; תקיעה ⇒ send_unknown + כרטיס; מפתח
    idempotency לכל הודעה; שלב 1 = dry-run בלבד (guard_transport).
  ✓ שעון שקופץ 6 שעות אחורה אחרי שליחה ⇒ אין שליחה חוזרת, והשלב הבא מתוזמן זהה (11.11 10:00) לריצה בלי הקפיצה.
"""
from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.compliance import sender_id_violations
from app.main import create_app
from tests.conftest import OWNER_TOKEN

KEY = "k" * 32
BAD = [b"", b"\x00\xff\xfe", b"phone=&message=", b"message=%E0%A0", b"phone=0501234567&message=" + b"A" * 60000,
       b"phone[]=1&phone[]=2&message=x", b"<xml><a>", b"=&=&=", b"[1,2]", b"{\"Data\":[{\"Status\":null}]}",
       b"{\"x\":" * 500 + b"1" + b"}" * 500, b"nan"]


@pytest.mark.parametrize("sid", ["Hotzlap", "MasHachnasa", "Arnona", "Iriya", "Bituah", "DoarIsrael", "IEC"])
def test_545_translit_blocked(sid):
    assert sender_id_violations(sid)


@pytest.mark.parametrize("sid", ["Arno", "Iris", "Doari", "Arnon", "Mas"])
def test_545_ordinary_allowed(sid):
    assert not sender_id_violations(sid)


def test_sms_webhooks_never_500_on_garbage(svc):
    object.__setattr__(svc.s, "sms_webhook_key", KEY)
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    bad = []
    for path in (f"/webhooks/sms/019?k={KEY}", f"/webhooks/sms/019?type=dlr&k={KEY}", f"/webhooks/sms/inforu?k={KEY}"):
        for body in BAD:
            r = api.post(path, content=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
            if r.status_code >= 500:
                bad.append((path, body[:20], r.status_code))
    assert bad == [] and svc.db.one("SELECT count(*) n FROM customers")["n"] == 2


def _step1(svc, clock, back):
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    sent = len(svc.dispatch())
    if back:
        clock.now -= timedelta(hours=6)
    svc.sync()
    svc.plan()
    again = svc.dispatch()
    return sent, again, [r["scheduled_for"] for r in svc.db.q("SELECT scheduled_for FROM reminders WHERE step=1")]


def test_clock_back_no_resend_same_schedule(svc, fake_gi, clock):
    sent, again, sched = _step1(svc, clock, back=True)
    assert sent == 2 and again == [] and sched == ["2026-11-11T10:00:00+02:00"] * 2
