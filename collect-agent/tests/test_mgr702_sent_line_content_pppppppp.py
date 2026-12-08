"""מנהל 702 (מבקר 455 · PPPPPPPP, רגרסיה של 700) — `conversation._drop_device_sig_en`.

700 הוריד כל שורה קצרה שמתחילה ב-«Sent from / via…» כחתימת מכשיר. הודעה אנגלית בשורה אחת שמתחילה כך ונחתמת בעברית
(«Sent from abroad: how can I pay? - דנה») נמחקה כולה ⇒ «עברית» ⇒ ב-safe_auto הטיוטה העברית יצאה לבד ללקוח אנגלי.
עכשיו שורה היא חתימה רק אם היא **רק** חתימה: בלי אות עברית, בלי פיסוק של משפט, בלי מילת תוכן, ולא התוכן היחיד."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import (
    EN_FREE_TEXT_TAG,
    Context,
    OwnerPolicy,
    _drop_device_sig_en,
    _is_device_sig_en,
    customer_writes_english,
    respond,
)

C = Context(today=date(2026, 12, 8), business="סטודיו נוגה", customer_name="דנה לוי",
            payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

ENGLISH = [
    "Sent from abroad: how can I pay? - דנה",
    "Sent via WhatsApp: how can I pay? - דנה",
    "Sent from my phone - how can I pay? דנה",
    "Sent from my phone how can I pay\nדנה",                 # בלי פיסוק, השם בשורה נפרדת
    "Sent from abroad, where do I transfer the money\n- דנה לוי",
    "Sent with love from London! which account\nדנה",
    "Sent from my iPhone דנה - how to pay",                   # אות עברית בשורה ⇒ לא חתימה
    "Sent via bank transfer yesterday morning and nobody confirmed anything to me yet\nדנה",   # מעל 70 תווים (700)
    "דנה\nSent from the airport, will pay tomorrow",
]


@pytest.mark.parametrize("text", ENGLISH)
def test_sent_line_with_content_is_english(text):
    assert customer_writes_english(text, C)


@pytest.mark.parametrize("text", ENGLISH)
def test_sent_line_with_content_never_auto_sent(text):
    d = respond(text, C)
    assert d.auto_send is False
    if d.reply:
        assert EN_FREE_TEXT_TAG in d.tags


@pytest.mark.parametrize("text", [
    "איך משלמים?\nSent from Yahoo Mail on Android",
    "שילמתי, תודה\nSent from my Samsung Galaxy smartphone.",
    "איך משלמים?\n\nGet Outlook for iOS",
    "איך משלמים?\nGet Outlook for Android<https://aka.ms/AAb9ysg>",     # קישור בחתימה אינו «:» של משפט
    "איך משלמים?\nSent from my iPhone\n> On Mon, Dana wrote: please pay the invoice",
    "Sent from my iPhone\nאיך משלמים?",                                  # חתימה מעל התוכן
    "תודה\nSent from my iPhone\nGet Outlook for iOS",                    # שתי חתימות
])
def test_real_device_sig_still_hebrew(text):
    assert not customer_writes_english(text, C)


@pytest.mark.parametrize("line,expected", [
    ("Sent from my iPhone", True), ("*Sent from my Huawei Mobile*", True), ("Sent from Mail for Windows\r", True),
    ("Get Outlook for Android<https://aka.ms/AAb9ysg>", True),
    ("Sent from abroad: details below", False), ("Sent from my phone, sorry", False),
    ("Sent from my phone how can I pay", False), ("Sent from דנה", False), ("money was sent from my bank", False),
])
def test_is_device_sig(line, expected):
    assert _is_device_sig_en(line) is expected


def test_only_signature_is_content():
    # הודעה שכולה «חתימה» — לא מוחקים את התוכן היחיד
    assert _drop_device_sig_en("Sent from my iPhone") == "Sent from my iPhone"
    assert _drop_device_sig_en("-- \nSent from my iPhone\n") == "-- \nSent from my iPhone\n"
    assert _drop_device_sig_en("תודה\nSent from my iPhone") == "תודה\n "
