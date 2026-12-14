"""מבקר סבב 586 · IIIIIIIIIIIII 🟡 (גבי מנוע) — מצוקה חריפה בעברית + שאלת-יתרה ⇒ HOW_TO_PAY נקי, בלי כרטיס ובלי השהיה.

«בעלי מכה אותי ואני במקלט לנשים», «טיל פגע לי בבית», «קיבלתי צו פינוי מהדירה», «נפתח לי תיק בהוצאה לפועל» —
לבדן ⇒ unknown + needs_owner=1 (כרטיס כללי לבעל העסק). עם «כמה אני חייבת?» ⇒ intent=how_to_pay, needs_owner=0,
stop=none. מקצה לקצה ב-SMS (אומת): טיוטת קישור-תשלום נוצרת (draft_id, לא נשלחה אוטומטית), paused_reason=None,
ותקציר הבעלים «שאל/ה איך משלמים — נשלח קישור תשלום» מסתיר את המצוקה ⇒ התזכורות ממשיכות לנפגעת אלימות במקלט /
למי שביתה נפגע מטיל. (זה אותו דפוס שנסגר כבר ל«פשיטת רגל», «כינוס נכסים», «נהרג», «שבעה», «נפטר» — שם cant_pay +
השהיה גם עם שאלת-יתרה; ובאנגלית — 583/584.)
ביקורת: «אני בהליך פשיטת רגל. כמה אני חייבת?» ⇒ cant_pay + pause; ההודעות לבדן ⇒ needs_owner=1.
רכיב: app/conversation.py → `_RULES[CANT_PAY]` (חסרים: אלימות במשפחה/מקלט לנשים, נזקי מלחמה/טיל/פגיעה בבית, צו פינוי,
פתיחת תיק הוצל"פ) — לפחות: מצוקה שזוהתה בהודעה ⇒ לא מסווגים how_to_pay נקי (סף unknown נשמר ⇒ כרטיס).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

_DISTRESS = ["בעלי מכה אותי ואני במקלט לנשים", "טיל פגע לי בבית", "קיבלתי צו פינוי מהדירה",
             "נפתח לי תיק בהוצאה לפועל"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_control_known_hebrew_distress_protective():
    d = _d("אני בהליך פשיטת רגל. כמה אני חייבת?")
    assert d.intent == Intent.CANT_PAY and d.stop != Stop.NONE


@pytest.mark.parametrize("text", _DISTRESS)
def test_control_distress_alone_goes_to_owner(text):
    assert _d(text).intent != Intent.HOW_TO_PAY


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIII: מצוקה חריפה בעברית + שאלת-יתרה ⇒ HOW_TO_PAY נקי")
@pytest.mark.parametrize("text", _DISTRESS)
def test_distress_with_balance_question_not_plain_how_to_pay(text):
    d = _d(text + ". כמה אני חייבת?")
    assert d.intent != Intent.HOW_TO_PAY, (d.intent, d.stop)


def test_control_inbound_bankruptcy_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני בהליך פשיטת רגל. כמה אני חייבת?")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")["paused_reason"]


def test_control_inbound_violence_alone_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "בעלי מכה אותי ואני במקלט לנשים")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIII: נפגעת אלימות + שאלת-יתרה ⇒ בלי כרטיס, תקציר «שאל/ה איך משלמים»")
def test_inbound_violence_with_balance_question_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "בעלי מכה אותי ואני במקלט לנשים. כמה אני חייבת?")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "how_to_pay", (dict(row), out["intent"])
