"""מנהל 700 (מבקר 453 · NNNNNNNN + MMMMMMMM) — שני הקצוות של שער האנגלית (משפט 8.12 §3ב, §5 תנאי 3).

NNNNNNNN (נכנס, `conversation.customer_writes_english`): חתימת מכשיר / תוכנת דואר **אנגלית** מתחת להודעה עברית קצרה
(«איך משלמים?\\nSent from Yahoo Mail on Android») נספרה כמילים לטיניות ⇒ «אנגלית» ⇒ בלי מענה אוטומטי, ובעל העסק קיבל
כרטיס 🌐 «לתרגם» ללקוחה שכתבה בעברית. עכשיו שורת חתימה מוכרת («Sent from / via / using…», «Get Outlook for…») יורדת
לפני הספירה, כמו החתימה העברית של 699.

MMMMMMMM (יוצא, `inbox._english_reply`): בעל העסק תרגם לאנגלית וחתם בשם העסק / פנה ללקוח בשמו העברי ⇒ «מעורב» ⇒ שורת
ההסרה יצאה בעברית ללקוח שכתב באנגלית. עכשיו שם העסק (בכל מקום) ומילים שלמות משם הלקוח אינם עדות לשפה. כל מילה עברית
אחרת ⇒ עברית, כמו קודם (`test_mixed_edit_is_hebrew` של 698 נשאר)."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import EN_FREE_TEXT_TAG, Context, customer_writes_english
from tests.test_mgr698_english_reply_footer import EN_A, HE_A, _card, _send

C = Context(today=date(2026, 12, 8), business="סטודיו נוגה", customer_name="דנה לוי")


# ───────── NNNNNNNN: חתימת מכשיר אנגלית ─────────
@pytest.mark.parametrize("text", [
    "איך משלמים?\nSent from Yahoo Mail on Android",
    "שילמתי, תודה\nSent from my Samsung Galaxy smartphone.",
    "איך משלמים?\n\nGet Outlook for iOS",
    "איך משלמים?\nSent via BlackBerry Hub+ Inbox for Android",
    "שילמתי\nSent using the mobile mail app",
    "תודה\n-- \nSent from my iPhone",
    "כן\n*Sent from my Huawei Mobile*",
    "איך משלמים?\r\nSent from Mail for Windows\r\n",
])
def test_hebrew_with_english_device_sig_is_hebrew(text):
    assert not customer_writes_english(text, C)


@pytest.mark.parametrize("text", [
    "how can I pay?\nSent from my iPhone",                       # אנגלית + חתימה אנגלית
    "how can I pay? - דנה\nSent from my Samsung Galaxy smartphone.",   # 699 עומד: חתימת שם עברית
    "I sent the payment yesterday, please check and confirm - תודה",   # «sent» באמצע משפט לא חתימה
    "תודה, money was sent from my bank",                           # «sent from» באמצע שורה לא חתימה (6 מול 1)
    "Please confirm you got it.\nSent from my bank account on Monday already, check with them please - תודה",
])
def test_english_stays_english(text):
    assert customer_writes_english(text, C)


def test_hebrew_with_english_sig_gets_hebrew_reply_no_translate_card(svc, fake_gi):
    """מקצה לקצה: הלקוחה כתבה בעברית מתוכנת דואר עם חתימה אנגלית ⇒ בלי תג 🌐 «לתרגם»."""
    _, d = _card(svc, fake_gi, "איך אפשר לשלם את החשבונית?\nSent from Yahoo Mail on Android")
    assert EN_FREE_TEXT_TAG not in d["tags"]
    assert "\nלהפסקה: " in d["body"]


def test_english_with_english_sig_still_translate_card(svc, fake_gi):
    _, d = _card(svc, fake_gi, "How can I pay this invoice?\nSent from my iPhone")
    assert EN_FREE_TEXT_TAG in d["tags"]


# ───────── MMMMMMMM: חתימת שם העסק / שם הלקוח בתשובה אנגלית ─────────
def _cust_name(svc):
    return svc.db.one("SELECT name FROM customers LIMIT 1")["name"]


@pytest.mark.parametrize("body", [
    EN_A + " סטודיו מאיר",
    EN_A + "\n- סטודיו מאיר",
    EN_A + "\nBest, סטודיו מאיר",
    "סטודיו מאיר: " + EN_A + "\nסטודיו מאיר",
])
def test_business_signoff_keeps_english_optout(svc, fake_gi, body):
    r, _ = _card(svc, fake_gi)
    sent = _send(svc, r["draft_id"], body)
    assert "\nTo opt out: https://gabi.example/u/" in sent and "להפסקה" not in sent
    assert sent.startswith("סטודיו מאיר: ")


def test_customer_hebrew_name_keeps_english_optout(svc, fake_gi):
    r, _ = _card(svc, fake_gi)
    first = _cust_name(svc).split()[0]
    sent = _send(svc, r["draft_id"], f"Hi {first}, you can pay with the link we sent you. Thanks!")
    assert "\nTo opt out: " in sent and "להפסקה" not in sent


def test_signoff_and_left_hebrew_footer_replaced(svc, fake_gi):
    """בעל העסק תרגם, חתם בשם העסק והשאיר את שורת ההסרה העברית שבמסך ⇒ מוחלפת, אותו קישור פעם אחת."""
    r, d = _card(svc, fake_gi)
    footer = d["body"][d["body"].index("\nלהפסקה: "):]
    sent = _send(svc, r["draft_id"], EN_A + "\n- סטודיו מאיר" + footer)
    assert "להפסקה" not in sent and sent.count("/u/") == 1 and "\nTo opt out: " in sent


def test_customer_name_and_left_hebrew_footer_replaced(svc, fake_gi):
    r, d = _card(svc, fake_gi)
    footer = d["body"][d["body"].index("\nלהפסקה: "):]
    first = _cust_name(svc).split()[0]
    sent = _send(svc, r["draft_id"], f"Hi {first}, you can pay with the link we sent you." + footer)
    assert "להפסקה" not in sent and sent.count("/u/") == 1 and "\nTo opt out: " in sent


def test_two_way_channel_reply_stop(svc, fake_gi, monkeypatch):
    """בלי קישור (ערוץ דו-כיווני) ⇒ «Reply STOP to opt out», לא «השיבו הסר»."""
    r, _ = _card(svc, fake_gi)
    monkeypatch.setattr(svc.inbox, "_footer_url", lambda *a, **k: None)
    monkeypatch.setattr(svc.inbox, "_existing_unsub_url", lambda *a, **k: None)
    sent = _send(svc, r["draft_id"], EN_A + " סטודיו מאיר")
    assert sent.endswith("Reply STOP to opt out") and "הסר" not in sent


@pytest.mark.parametrize("body", [
    HE_A,
    "שלום Dana, you can pay with the link we sent.",             # מילה עברית שאינה שם ⇒ מעורב ⇒ עברית
    EN_A + " תודה, סטודיו מאיר",                                  # «תודה» עברית אמיתית
    "You can pay with the link. בברכה",
])
def test_real_hebrew_word_stays_hebrew(svc, fake_gi, body):
    r, _ = _card(svc, fake_gi)
    sent = _send(svc, r["draft_id"], body)
    assert "\nלהפסקה: " in sent and "opt out" not in sent


def test_name_prefix_is_not_the_name(svc, fake_gi):
    """«לדנה» / שם בתוך מילה אחרת אינו שם הלקוח ⇒ נשאר עברית (מילים שלמות בלבד)."""
    r, _ = _card(svc, fake_gi)
    first = _cust_name(svc).split()[0]
    sent = _send(svc, r["draft_id"], f"ל{first}: you can pay with the link we sent you.")
    assert "\nלהפסקה: " in sent
