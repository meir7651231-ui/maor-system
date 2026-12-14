"""מבקר סבב 584 · GGGGGGGGGGGGG 🟡 (גבי מנוע) — מילואים / כימותרפיה / לידה באנגלית לא מזוהים: + שאלת-יתרה ⇒ HOW_TO_PAY.

בעברית `_RULES[CANT_PAY]` (conversation.py ~1319) מזהה «מילואים / צו 8» (תגית `reservist` — מנהל 246,
test_engine_legal_set),
«כימו», «חופשת לידה» ⇒ cant_pay + השהיה + כרטיס. באנגלית אין מקבילה (נבדק: אין «reserve duty / reservist / chemo /
gave birth / maternity» באף בדיקה או כלל): «I'm on reserve duty» לבדו ⇒ unknown (כרטיס כללי, בלי תגית reservist ובלי
השהיה), ועם שאלת-יתרה ⇒ HOW_TO_PAY נקי. מקצה לקצה ב-SMS (אומת): «I'm on reserve duty. how much do I owe?» ⇒
intent=how_to_pay, needs_owner=0, paused_reason=None — תזכורות ממשיכות לחייל מילואים (הגנה ייעודית בחוק לחיילי
מילואים), בעוד «אני במילואים. כמה אני חייב?» ⇒ cant_pay, needs_owner=1, paused_reason=cant_pay. (פער שכבר נסגר ל-
«I'm in the hospital», «I got laid off», «sitting shiva», «passed away» — הם מזוהים.)
ביקורת: העברית ⇒ cant_pay + pause (+ reservist); «I'm in the hospital. how much do I owe?» ⇒ cant_pay.
רכיב: app/conversation.py → `_RULES[CANT_PAY]` + תיוג reservist/sensitive — חסרים reserve duty/reservist/called up/
chemo(therapy)/gave birth/maternity leave באנגלית.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אני במילואים. כמה אני חייב?", "אני בכימותרפיה. כמה נשאר לשלם?",
                                  "אני אחרי לידה. כמה אני חייבת?", "I'm in the hospital. how much do I owe?"])
def test_control_known_forms_protective(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY and d.stop != Stop.NONE


def test_control_hebrew_reservist_tagged():
    assert "reservist" in _d("אני במילואים. כמה אני חייב?").tags


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGG: מילואים/כימו/לידה באנגלית ⇒ HOW_TO_PAY בלי השהיה")
@pytest.mark.parametrize("text", ["I'm on reserve duty. how much do I owe?",
                                  "I'm a reservist, called up since October. how much do I owe?",
                                  "I'm going through chemo. what's my balance?",
                                  "I just gave birth. what do I owe you?"])
def test_english_protective_with_balance_question(text):
    d = _d(text)
    assert d.intent != Intent.HOW_TO_PAY and d.stop != Stop.NONE, (d.intent, d.stop)


def test_control_inbound_hebrew_reservist_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני במילואים. כמה אני חייב?")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")["paused_reason"]


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGG: reserve duty באנגלית ⇒ לא מושהה, בלי כרטיס")
def test_inbound_english_reservist_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I'm on reserve duty. how much do I owe?")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")["paused_reason"]
