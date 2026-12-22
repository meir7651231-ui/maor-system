"""מנהל 847 (מבקר 633 · DDDDDDDDDDDDDDD 🟡): תשלום חלקי + הבטחה ליתרה עם מועד — המועד כבר לא נבלע.
חוב 1,200 ₪, היום 8.11.2026. בתוך max_defer_days: promise_date נרשם, ההשהיה לא נגמרת לפני המועד, הכרטיס והתשובה
ללקוח מזכירים אותו. מעבר לכך: רק כרטיס. תאריך של התשלום שכבר בוצע / תנאי / בלי מועד ⇒ כמו קודם.
"""
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _card(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


KEPT = [
    ("שילמתי 600 ואשלם 600 מחר", date(2026, 11, 9), "9.11"),
    ("שילמתי 600, את היתרה אשלם מחר", date(2026, 11, 9), "9.11"),
    ("שילמתי 600 ואת השאר אשלם ב-20.11", date(2026, 11, 20), "20.11"),
    ("I paid 600 and will pay the rest tomorrow", date(2026, 11, 9), "9.11"),
    ("I paid 600 today, I'll pay the rest on Friday", date(2026, 11, 13), "13.11"),
    ("שילמתי 600 היום ואת השאר אשלם בשבוע הבא", date(2026, 11, 19), "19.11"),
    ("שילמתי 600. את ה-600 הנוספים אשלם ב-15.11", date(2026, 11, 15), "15.11"),
    ("שילמתי חלק, את השאר אשלם מחר", date(2026, 11, 9), "9.11"),
]


@pytest.mark.parametrize("text,dd,short", KEPT)
def test_rest_date_recorded_and_on_card(text, dd, short):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags and "rest_promised" in d.tags
    assert d.promise_date == dd
    assert short in _card(d) and "התחייב/ה לשלם את היתרה עד" in _card(d)
    assert any(short in a for a in d.owner_actions)
    # הבדיקה של התשלום שנטען נשארת הפעולה הראשונה
    assert d.owner_actions[0].startswith("לבדוק בבנק/בסליקה")


def test_pause_never_ends_before_promised_date():
    assert _d("שילמתי 600 ואת השאר אשלם ב-20.11").pause_until == date(2026, 11, 21)
    # מועד קרוב ⇒ ההשהיה הרגילה של תשלום שנטען (שבוע) לא מתקצרת
    assert _d("שילמתי 600 ואשלם 600 מחר").pause_until == date(2026, 11, 15)


def test_customer_reply_mentions_date():
    r = _d("שילמתי 600 ואשלם 600 מחר").reply
    assert "חלק מהסכום (600 ₪), ושהיתרה צפויה עד" in r and "9.11" in r and "נבדוק מול הרישומים" in r


def test_over_limit_is_card_only():
    d = _d("שילמתי 600 ואשלם את השאר ב-1.3")
    assert d.promise_date is None and d.pause_until == date(2026, 11, 15)
    assert "rest_promise_over_limit" in d.tags and "rest_promised" not in d.tags
    assert "1.3" in _card(d) and "לא אישרתי את המועד" in _card(d)
    assert "ונחזור אליכם לגבי היתרה" in d.reply   # התשובה ללקוח לא מאשרת מועד


UNCHANGED = [
    "שילמתי 600 אתמול ואשלם את השאר",            # אין מועד ליתרה
    "שילמתי 600 ב-1.11, את השאר אשלם",           # התאריך שייך לתשלום שבוצע
    "שילמתי 600 ב-20.11 ואשלם את השאר בהמשך",
    "אשלם את השאר מחר, שילמתי 600 ב-20.11",      # משפט ההבטחה מכיל גם תשלום עבר ⇒ לא מנחשים
    "שילמתי 600 מחר אשלם עוד 600",               # בלי מפריד: «מחר» לפני הפועל לא נקרא
    "שילמתי 600 ואשלם את השאר אם תורידו 100 עד מחר",   # תנאי הנחה (593)
    "שילמתי 600 ואשלם את השאר מחר אם אקבל משכורת",     # תנאי
    "I paid 600 and I'll pay the rest tomorrow if you waive the fee",
    "שילמתי 600",
]


@pytest.mark.parametrize("text", UNCHANGED)
def test_no_date_invented(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags
    assert d.promise_date is None and d.pause_until == date(2026, 11, 15)
    assert "rest_promised" not in d.tags and "rest_promise_over_limit" not in d.tags
    assert "היתרה עד" not in _card(d)


def test_full_payment_with_promise_word_untouched():
    d = _d("שילמתי 1200 ואשלם עוד מחר")
    assert "partial" not in d.tags and d.promise_date is None and "rest_promised" not in d.tags


def test_plain_promise_untouched():
    d = _d("אשלם 600 מחר")
    assert d.intent == Intent.PROMISE and d.promise_date == date(2026, 11, 9) and "rest_promised" not in d.tags


def test_end_to_end_pause_and_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ואת השאר אשלם ב-20.11")
    row = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")
    assert "20.11" in row["owner_summary"].split("ההודעה:")[0]
