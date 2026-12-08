"""מבקר סבב 455 · MMMMMMMM / NNNNNNNN ✓ (מנהל 700) — תקיפת תיקון NNNNNNNN (`_DEVICE_SIG_EN`):
PPPPPPPP — הודעה אנגלית **בשורה אחת** שמתחילה ב-«Sent from/via/with…» ונגמרת בחתימה עברית — «Sent from abroad: how can I
pay? - דנה», «Sent via WhatsApp: how can I pay? - דנה», «Sent from my phone - how can I pay? דנה» — נמחקת כולה כ«חתימת
מכשיר» (שורה ≤70 תווים שמתחילה בנוסח חתימה) ⇒ לא נשארת אף מילה לטינית ⇒ «עברית» ⇒ ב-safe_auto הטיוטה העברית יוצאת לבד
ללקוח שכתב באנגלית. לפני 700 (699) הודעה כזו זוהתה כאנגלית (כמו «how can I pay? - דנה»).
בעלים: גבי מנוע · `app/conversation.py` → `_DEVICE_SIG_EN` / `customer_writes_english`.
הצעה: חתימת מכשיר רק כשורה **אחרונה** שאינה השורה היחידה (יש תוכן לפניה), בלי «?» / תוכן אחרי נוסח המכשיר.
בקרות: «איך משלמים?\\nSent from Yahoo Mail on Android» ⇒ עברית (700 עומד); «how can I pay? - דנה» ⇒ אנגלית.
"""
from datetime import date

import pytest

from app.conversation import EN_FREE_TEXT_TAG, Context, OwnerPolicy, customer_writes_english, respond

AUTO = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
               payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))
CASES = ["Sent from abroad: how can I pay? - דנה", "Sent via WhatsApp: how can I pay? - דנה",
         "Sent from my phone - how can I pay? דנה"]


@pytest.mark.xfail(strict=True, reason="PPPPPPPP: שורה יחידה «Sent from…» נמחקת כחתימה ⇒ עברית")
@pytest.mark.parametrize("text", CASES)
def test_single_sent_line_is_english(text):
    assert customer_writes_english(text, AUTO)


@pytest.mark.xfail(strict=True, reason="PPPPPPPP: הטיוטה העברית יוצאת לבד")
@pytest.mark.parametrize("text", CASES)
def test_single_sent_line_held(text):
    d = respond(text, AUTO)
    assert d.auto_send is False and EN_FREE_TEXT_TAG in d.tags


@pytest.mark.parametrize("text", ["איך משלמים?\nSent from Yahoo Mail on Android",
                                  "שילמתי, תודה\nSent from my Samsung Galaxy smartphone."])
def test_control_device_sig_hebrew(text):
    assert not customer_writes_english(text, AUTO)


def test_control_english_with_name():
    assert customer_writes_english("how can I pay? - דנה", AUTO)
