"""מנהל 1015 (מבקר 830 · TTTTTTTTTTTTTTTTTTTTTT): הבטחה לסכום גבוה מהיתרה ⇒ ⚠️ + promise_over_balance.

היה: «אשלם 2000 מחר» על חוב של 1,200 ₪ ⇒ «התחייב/ה לשלם עד 9.11» — בלי מילה על כך שהסכום לא תואם.
עכשיו: הכרטיס נפתח ב-⚠️, נוקב את הסכום ואת היתרה, ונוספת פעולה לברר. לא קובעים סכום:
promised_agorot נשאר None, אין partial_promise. הסיווג, המועד, ההשהיה והטיוטה ללקוח לא משתנים.
"""
from dataclasses import replace

import pytest

from app.conversation import Intent, OpenInvoice, respond
from evals.harness import build_ctx

TAG = "promise_over_balance"


def _d(text, total=120000, **kw):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,shown", [
    ("אשלם 2000 מחר", "2,000 ₪"),
    ("אשלם 2000 שקל מחר", "2,000 ₪"),
    ("אשלם 1,250 מחר", "1,250 ₪"),
    ("אשלם 1500 ביום שישי", "1,500 ₪"),
    ("אעביר לך מחר 5000", "5,000 ₪"),
    ("אשלם 12000 מחר", "12,000 ₪"),
    ("אשלם 2000 מחר על שתי החשבוניות", "2,000 ₪"),
    ("אשלם 2000", "2,000 ₪"),                      # בלי מועד
    ("I'll pay 2000 tomorrow", "2,000 ₪"),
])
def test_flagged(text, shown):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert TAG in d.tags and "partial_promise" not in d.tags
    assert d.promised_agorot is None            # לא קובעים סכום
    assert d.owner_summary.startswith("⚠️ ") and shown in d.owner_summary
    assert "יותר מיתרת החוב (1,200 ₪)" in d.owner_summary
    assert any("גבוה מיתרת החוב" in a for a in d.owner_actions)
    assert "לברר מתי תשולם היתרה" not in d.owner_actions


def test_date_pause_and_reply_unchanged():
    a, b = _d("אשלם 2000 מחר"), _d("אשלם מחר")
    assert (a.promise_date, a.pause_until, a.stop, a.reply) == (b.promise_date, b.pause_until, b.stop, b.reply)


@pytest.mark.parametrize("text", [
    "אשלם 1200 מחר",                    # בדיוק היתרה
    "אשלם 300 מחר",                     # חלקי רגיל
    "אשלם מחר",
    "אשלם מחר עד 2000",                 # תקרה, לא סכום
    "אשלם מחר בשעה 1700",               # שעה
    "אשלם מחר, חשבונית 2000",           # מספר חשבונית
    "אשלם את חשבונית 2000 מחר",
    "I'll pay invoice 2000 tomorrow",
    "אשלם 150% הנחה מחר",               # מנהל 1029 (מבקר 842): «אשלם 150% מחר» עצמו ⇒ ⚠️ (אחוז מהחוב, לא 150 ₪)
    "אשלם ב-2027",
    "I will pay 2026-11-25",            # שנה בתחילת תאריך ISO, לא סכום (נתפס בהרצה המלאה — test_critic_round723)
    "אשלם ב-2026-11-20",
    "אשלם 2026/11/20",
    "אשלם 2000 דולר מחר",               # מטבע אחר — התג של 1014
    "אשלם 2000 בחודש",                  # פריסה
    "לא אשלם 2000",                     # מחלוקת
    "שילמתי 2000",                      # טענת תשלום — overpaid_claim
])
def test_not_flagged(text):
    assert TAG not in _d(text).tags


def test_partial_still_partial():
    d = _d("אשלם 300 מחר")
    assert "partial_promise" in d.tags and d.promised_agorot == 30000


def _with_invoices(*invoices):
    return replace(build_ctx({"name": "דנה כהן"}), invoices=invoices)


def test_usd_debt():
    d = respond("I'll pay 2000 tomorrow", _with_invoices(OpenInvoice("1001", 120000, "USD")))
    assert TAG in d.tags and "$2,000" in d.owner_summary and "$1,200" in d.owner_summary


def test_mixed_currency_debt_not_flagged():
    ctx = _with_invoices(OpenInvoice("1001", 100000), OpenInvoice("1002", 20000, "USD"))
    assert TAG not in respond("אשלם 2000 מחר", ctx).tags
