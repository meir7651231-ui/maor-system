"""מבקר סבב 551 (🟡, גבי מנוע): שאלת-יתרה בניסוח טבעי ⇒ UNKNOWN (כרטיס לבעלים) במקום תשובת סכום+קישור.

[מאומת] `_RULES[HOW_TO_PAY]` מזהה «כמה אני חייב?», «כמה נשאר לשלם?», «מה היתרה שלי?», «how much do I owe?»
(⇒ תשובה אוטומטית «אפשר לשלם (1,200 ₪) בקישור המאובטח»). אבל ניסוח כמעט-זהה נופל:
«כמה נשאר לי לשלם?» (מילה «לי» באמצע), «כמה עוד צריך לשלם?» / «כמה עוד אני צריכה לשלם?» («עוד»),
«מה יתרת החוב?» (סמיכות), ובאנגלית כל משפחת ה-balance: «what's my balance?», «what is my current balance?»,
«how much do I still owe?», «how much is left to pay?», «what's the remaining amount?»,
«what's my outstanding balance?», «how much do I have left to pay?», «what do I owe you?».
כולם ⇒ intent=unknown, reply=None, כרטיס «הודעה שלא זיהיתי» — הלקוח ששאל שאלה פשוטה לא מקבל תשובה עד שבעל
העסק פנוי, והבעלים מקבל כרטיס על שאלה שגבי עונה עליה בניסוח השכן.
מקצה לקצה ב-SMS: «what's my balance?» ⇒ needs_owner=1 ו-intent='unknown' (מול «how much do I owe?» ⇒ how_to_pay).
מצופה: אותה כוונה כמו «כמה אני חייב?» — HOW_TO_PAY עם הסכום הפתוח.
✓ נבדק בלי ממצא: תשלום חלקי שנרשם במקור יורד מ-`amount_agorot` (partial_paid_delta) ⇒ הסכום בתשובה הוא היתרה;
«שילמתי 500» (לא מאומת) ואחריו «כמה אני חייב?» ⇒ 1,200 בטיוטה הממתינה לאישור — צפוי (טענה לא מאומתת).
רכיב: app/conversation.py → `_RULES` (Intent.HOW_TO_PAY — דפוסי «כמה … חייב/נשאר/לשלם», «what … owe/balance»).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


@pytest.mark.parametrize("text", ["כמה אני חייב?", "כמה נשאר לשלם?", "מה היתרה שלי?", "how much do I owe?",
                                  "how much do i owe you"])
def test_control_balance_question_answered(text):
    d = respond(text, _ctx())
    assert d.intent == Intent.HOW_TO_PAY
    assert "1,200" in (d.reply or "")


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAA: ניסוח יתרה טבעי לא מזוהה ⇒ כרטיס לבעלים")
@pytest.mark.parametrize("text", ["כמה נשאר לי לשלם?", "כמה עוד צריך לשלם?", "כמה עוד אני צריכה לשלם?",
                                  "מה יתרת החוב?", "what's my balance?", "what is my current balance?",
                                  "how much do I still owe?", "how much is left to pay?",
                                  "what's the remaining amount?", "what's my outstanding balance?",
                                  "how much do I have left to pay?", "what do I owe you?"])
def test_balance_question_phrasing_answered(text):
    d = respond(text, _ctx())
    assert d.intent == Intent.HOW_TO_PAY
    assert "1,200" in (d.reply or "")


def test_control_inbound_how_much_owe(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "how much do I owe?")
    row = svc.db.one("SELECT intent, needs_owner FROM messages WHERE direction='in' ORDER BY id DESC")
    assert row["intent"] == "how_to_pay" and row["needs_owner"] == 0


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAA: «what's my balance?» ⇒ unknown + כרטיס")
def test_inbound_whats_my_balance_answered(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "what's my balance?")
    row = svc.db.one("SELECT intent, needs_owner FROM messages WHERE direction='in' ORDER BY id DESC")
    assert row["intent"] == "how_to_pay" and row["needs_owner"] == 0
