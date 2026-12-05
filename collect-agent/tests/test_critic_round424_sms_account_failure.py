"""מבקר סבב 424 · בסיס `648b3516`.

✓ אימות: BBBBBBB ✓ (מנוע 3f0b4450) · CCCCCCC ✓ (מנהל 653, `_open_urgent_orphans`) · DDDDDDD ✓ (חיבורים 2902654a,
`check_sms_outage`). EEEEEEE / FFFFFFF / GGGGGGG — עדיין פתוחים.
⚠️ תיאום: DDDDDDD מומש פעמיים (מנהל + חיבורים, אחד הוסר ב-653) — תיוג הבעלים מסבב 422 נועד בדיוק לזה.
✓ תקיפת DDDDDDD: 503 בשני הספקים 30 שעות ⇒ כרטיס `sms_outage` אחד + התראה אחת (בקרה).

HHHHHHH 🟠 [בעלים: אינטגרציות] · `app/channels.py` → `DryRunSender.send` (`err.sms_provider_outage` = רק כשכל
הניסיונות `retryable`/Timeout): תקלה **ברמת החשבון** — 019 מחזיר HTTP 401 / «status=3 not enough credit» /
«status=5 bad sender» (סיסמה שפגה, יתרה שנגמרה, שם שולח שבוטל) ⇒ לא retryable ⇒ לא נספר כהשבתה ⇒ 30 שעות,
162 `send_failed`, **אפס** כרטיס/מייל — בדיוק התרחיש הנפוץ של «ה-SMS לא יוצאים יום שלם», והוא פחות מזוהה מ-503.
וגם: על שגיאה קבועה של 019 הגיבוי InforU לא נוסה. הצעה: שגיאה שאינה תלוית-נמען (401/403/יתרה/שם שולח) ⇒
`sms_provider_outage` (או כרטיס ייעודי «חשבון ה-SMS חסום — בדקו יתרה/הרשאה») כבר בכשל הראשון.

IIIIIII 🟠 [בעלים: מנוע AI] · `app/conversation.py`/`app/service.py` → תיקון BBBBBBB («של <שם>, לא שלי» ⇒
wrong_person): זיהוי-יתר — «הסכום בחשבונית של דנה, לא שלי, אלא של החברה שלי — אני דנה» (הלקוחה מזדהה בעצמה,
מחלוקת על החיוב) ⇒ `phone=NULL`, `opted_out=1` — הערוץ של הלקוחה נמחק והמחלוקת נבלעת. השוו 649: «אני דנה, …» ⇒
dispute. הצעה: «אני <שם הלקוח>» בהודעה גובר על «של <שם>, לא שלי».
"""
from __future__ import annotations

from datetime import timedelta

import httpx
import pytest

from app.demo import build_demo_service
from tests.test_critic_round422_sms_outage import _send
from tests.test_send_path import _sender

_R = {
    "503": lambda r: httpx.Response(503),
    "401": lambda r: httpx.Response(401, text="unauthorized"),
    "no_credit": lambda r: httpx.Response(
        200, text="<sms><status>3</status><message>not enough credit</message></sms>"),
    "bad_sender": lambda r: httpx.Response(200, text="<sms><status>5</status><message>bad sender</message></sms>"),
}


def _day_down(kind):
    svc, _, clock = build_demo_service()
    svc.sync()
    svc.plan()
    backup = _R["503"] if kind == "503" else _R["401"]
    svc.sender = _sender(httpx.MockTransport(_R[kind]), httpx.MockTransport(backup))
    svc.sender.email = None
    for r in svc.db.q("SELECT id FROM reminders WHERE status='pending_approval'"):
        try:
            svc.approve(r["id"])
        except ValueError:
            pass   # לקוח דמו בלי ערוץ / סכום לאישור — לא רלוונטי
    for _ in range(30):
        svc.dispatch()
        clock.now += timedelta(hours=1)
    return svc


def _outage_cards(svc):
    return svc.db.one("SELECT count(*) FROM messages WHERE intent='sms_outage'")[0]


def test_transient_outage_one_card_control():
    svc = _day_down("503")
    assert _outage_cards(svc) == 1
    assert svc.db.one("SELECT count(*) FROM audit WHERE action='sms_outage_alert'")[0] == 1


@pytest.mark.parametrize("kind", ["401", "no_credit", "bad_sender"])
@pytest.mark.xfail(strict=True, reason="HHHHHHH — תקלת חשבון SMS (401/יתרה/שם שולח) לא מזוהה כהשבתה")
def test_account_level_failure_alerts_owner(kind):
    svc = _day_down(kind)
    assert svc.db.one("SELECT count(*) FROM audit WHERE action='send_failed'")[0] >= 10
    assert _outage_cards(svc) >= 1 or svc.db.q("SELECT 1 FROM messages WHERE needs_owner=1 AND customer_id IS NULL")


def test_bbbbbbb_question_with_promise_control(svc, fake_gi):
    r = _send(svc, "זו החשבונית של דנה? לא שלי הטעות, אשלם מחר")
    assert r["phone"] and not r["opted_out"]


@pytest.mark.xfail(strict=True, reason="IIIIIII — «אני דנה» + «של דנה, לא שלי» ⇒ wrong_person (זיהוי-יתר)")
def test_self_identified_customer_not_wrong_person(svc, fake_gi):
    r = _send(svc, "הסכום בחשבונית של דנה, לא שלי, אלא של החברה שלי — אני דנה")
    assert r["phone"] and not r["opted_out"]
