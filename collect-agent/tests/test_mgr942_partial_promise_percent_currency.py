"""מנהל 942 · מבקר 764 (EEEEEEEEEEEEEEEEEEEE 🟠): הבטחה חלקית — אחוז ומטבע זר לא נקראים כסכום במטבע החוב.

לפני: «אשלם 50 אחוז היום» על 1,200 ₪ ⇒ כרטיס «התחייב/ה לשלם 50 ₪ … היתרה 1,150 ₪» (50% = 600 ₪);
«אשלם 500 דולר היום» ⇒ «500 ₪ … היתרה 700 ₪». בעל העסק קיבל מספר שהלקוח לא אמר.
אחרי: אחוז / מטבע שאינו מטבע החוב ⇒ בלי סכום ובלי תג partial_promise (כמו «50%» ו-«$500» שכבר התנהגו כך);
ההבטחה, התאריך וההשהיה לא משתנים, וההודעה המצוטטת נשארת בכרטיס. לא מחשבים אחוז ולא ממירים מטבע.
"""
import dataclasses

import pytest

from app.conversation import Intent, OpenInvoice, _promised_amount_760, respond
from evals.harness import build_ctx


def _d(text, currency="ILS"):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    if currency != "ILS":
        ctx = dataclasses.replace(ctx, invoices=tuple(dataclasses.replace(i, currency=currency) for i in ctx.invoices))
    return respond(text, ctx)


NOT_AN_AMOUNT = [
    "אשלם 500 דולר היום", "אשלם 500 דולרים היום", "אשלם 500$ היום", "אשלם $500 היום",
    "I'll pay 500 dollars today", "I'll pay 500 bucks today", "I'll pay 500 usd today", "I'll pay $500 today",
    "אשלם 500 יורו מחר", "אשלם 500 אירו מחר", "I'll pay 500 euros tomorrow", "I'll pay €500 tomorrow",
    "אשלם 500 פאונד מחר", "I'll pay 500 pounds tomorrow", "I'll pay £500 tomorrow",
]


@pytest.mark.parametrize("text", NOT_AN_AMOUNT)
def test_percent_or_foreign_currency_gives_no_amount(text):
    d = _d(text)
    assert d.promised_agorot is None, (d.promised_agorot, d.owner_summary)
    assert "partial_promise" not in d.tags
    assert "היתרה" not in d.owner_summary, d.owner_summary
    # ההודעה עצמה נשארת בכרטיס — בעל העסק רואה מה נאמר
    assert text in d.owner_summary


# מנהל 1026 (מבקר 839): אחוז צמוד לפועל ההבטחה מחושב עכשיו מהיתרה (כמו «חצי» ב-1017) — עדיין לעולם לא נקרא כשקלים.
PERCENT = [("אשלם 50 אחוז היום", 60000), ("אשלם 50 אחוזים היום", 60000), ("אשלם 50% היום", 60000),
           ("אשלם 50 % היום", 60000), ("I'll pay 50 percent today", 60000), ("I'll pay 50 per cent today", 60000),
           ("I'll pay 50 pct today", 60000), ("I can only pay 30 percent", 36000)]


@pytest.mark.parametrize("text,amt", PERCENT)
def test_percent_is_share_of_debt_never_shekels(text, amt):
    d = _d(text)
    assert d.promised_agorot == amt and "partial_promise" in d.tags, (d.promised_agorot, d.owner_summary)
    assert "התחייב/ה לשלם 50 ₪" not in d.owner_summary and "1,150" not in d.owner_summary
    assert text in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם 50 אחוז היום", "I'll pay 50 percent today", "אשלם 500 דולר היום"])
def test_promise_itself_unchanged(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date is not None and d.pause_until is not None


SHEKEL = ["אשלם 500 היום", "אשלם 500 שקל היום", "אשלם 500 שקלים היום", 'אשלם 500 ש"ח היום', "אשלם 500 ₪ היום",
          "I'll pay 500 nis today", "I'll pay 500 shekels today", "I'll pay ₪500 today"]


@pytest.mark.parametrize("text", SHEKEL)
def test_shekel_partial_still_read(text):
    d = _d(text)
    assert d.promised_agorot == 50000 and "partial_promise" in d.tags, (d.promised_agorot, d.owner_summary)


USD_OWN = ["אשלם 500 דולר היום", "I'll pay 500 dollars today", "I'll pay 500 usd today", "אשלם 500 היום"]
USD_OTHER = ["אשלם 500 שקל היום", "I'll pay 500 nis today", "אשלם 500 יורו היום", "I'll pay ₪500 today"]


@pytest.mark.parametrize("text", USD_OWN)
def test_dollar_debt_reads_dollars(text):
    """חוב בדולרים: «500 דולר» הוא מטבע החוב ⇒ נקרא, ומוצג בדולרים."""
    d = _d(text, "USD")
    assert d.promised_agorot == 50000 and "$500" in d.owner_summary, d.owner_summary


@pytest.mark.parametrize("text", USD_OTHER)
def test_dollar_debt_ignores_other_currency(text):
    d = _d(text, "USD")
    assert d.promised_agorot is None and "partial_promise" not in d.tags, d.owner_summary


@pytest.mark.parametrize("text,cur,want", [
    ("אשלמ 500 היומ", "ILS", 50000),
    ("אשלמ 500 אחוז", "ILS", None),
    ("אשלמ 500 שחורימ", "ILS", 50000),   # «שח» רק כמילה שלמה
    ("אשלמ 500 דולר", "EUR", None),
    ("אשלמ 500 יורו", "EUR", 50000),
    ("", "ILS", None),
])
def test_unit_helper(text, cur, want):
    assert _promised_amount_760(text, cur) == want


def test_open_invoice_has_currency():
    """הבדיקות למעלה נשענות על שדה המטבע של החשבונית."""
    assert "currency" in {f.name for f in dataclasses.fields(OpenInvoice)}
