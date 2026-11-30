"""מבקר סבב 339: תקיפת 2db15c84 (QQ — דולר) ומנהל 531 (RR — CSV «1.200», OO — «אלפי»).

נבדק [מאומת]:
  ✓ QQ: חוב שקלי — «750 דולר»/«2 אלף דולר»/«2 thousand dollars»/«$750»/«750$» ⇒ לא מחולץ.
  ✓ OO: «2 אלפי שקלים» ⇒ 2,000 ₪, «3 אלפי ש"ח» ⇒ 3,000 ₪.
  ✓ RR: CSV «1.200»/«12.500»/«10.000»/«₪1.200»/«(1.200)» ⇒ שגיאה גלויה בשורה;
    «1.20»/«1.2»/«0.500» ⇒ אגורות; «1200.000» ⇒ 1,200.
  🟠 SS (רגרסיה מ-2db15c84) · app/conversation.py → extract_paid_amount: חוב **דולרי** (OpenInvoice currency=USD) —
    «שילמתי 750 דולר» ⇒ אין סכום ⇒ «טוען/ת ששילם/ה $1,200» (מלוא החוב).
    לפני התיקון (fc7dce3b): «חלק ($750) מתוך $1,200».
    הדולר נחסם בלי לבדוק את מטבע החוב. (באנגלית «I paid 750 dollars»/«$750» על חוב דולרי — כבר לפני כן ⇒ מלוא החוב.)
  🟡 TT · אותה פונקציה: מטבע מפורש שסותר את מטבע החוב לא נבדק — «שילמתי 750 ₪» על חוב דולרי ⇒ «חלק ($750)»,
    על חוב באירו ⇒ «חלק (€750)». (לא ממירים — אבל גם לא מציגים שקלים כדולרים.)
  🟡 UU · אותה פונקציה: אירו על חוב שקלי — «שילמתי 750 יורו»/«750 אירו»/«750 €»/«I paid 750 euros» ⇒ 750 ₪
    (תיקון QQ כיסה דולר בלבד).
  🟡 VV (רגרסיה מ-531) · app/csv_import.py → _DOT_THOUSANDS: קובץ שמיוצא עם 3 ספרות עשרוניות (כמה מערכות ERP) —
    «1200.000» נקלט, אבל באותו קובץ «850.500»/«12.000»/«3.500» ⇒ «סכום לא חד-משמעי» (לפני 531: 850.50/12/3.50).
    הקובץ עצמו מוכיח שהנקודה עשרונית (שורה עם 4+ ספרות לפני «.000») — ההכרעה צריכה להיות ברמת הקובץ.
  ℹ️ API: parse_amount_agorot("1.200") ⇒ 1.20 ₪ — ב-JSON זה פורמט עשרוני תקין (לא תקלה).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, respond
from evals.harness import build_ctx


def _ctx(cur="ILS", total=120000):
    return replace(build_ctx({}), invoices=(OpenInvoice("1001", total, cur),))


def _paid(text, cur="ILS"):
    return respond(text, _ctx(cur)).paid_agorot


@pytest.mark.parametrize("text", ["שילמתי 750 דולר", "שילמתי 2 אלף דולר", "I paid 2 thousand dollars", "שילמתי $750"])
def test_qq_ils_debt_dollars_not_extracted(text):
    assert _paid(text) is None


def test_oo_construct_thousands_fixed():
    assert _paid("שילמתי 2 אלפי שקלים") == 200000 and _paid("שילמתי 3 אלפי ש\"ח") == 300000


def test_usd_debt_plain_number_control():
    assert _paid("שילמתי 750", "USD") == 75000


@pytest.mark.xfail(strict=True, reason="SS: חוב דולרי — «750 דולר» ⇒ מלוא החוב (רגרסיה מ-QQ)")
@pytest.mark.parametrize("text", ["שילמתי 750 דולר", "שילמתי $750", "I paid 750 dollars", "I paid $750"])
def test_usd_debt_dollar_partial(text):
    r = respond(text, _ctx("USD"))
    assert r.paid_agorot == 75000 and "$750" in r.owner_summary


@pytest.mark.xfail(strict=True, reason="TT: «750 ₪» על חוב דולרי/אירו נרשם כ-$750/€750")
@pytest.mark.parametrize("cur", ["USD", "EUR"])
def test_shekel_claim_on_foreign_debt(cur):
    assert _paid("שילמתי 750 ₪", cur) is None


@pytest.mark.xfail(strict=True, reason="UU: אירו על חוב שקלי נקרא כשקלים")
@pytest.mark.parametrize("text", ["שילמתי 750 יורו", "שילמתי 750 אירו", "שילמתי 750 €", "I paid 750 euros"])
def test_euro_on_ils_debt(text):
    assert _paid(text) is None


# ── CSV ──
CSV_HEAD = "מספר מסמך,שם לקוח,טלפון,יתרה לתשלום,תאריך לתשלום\n"


def _csv(rows):
    from app.csv_import import parse
    body = "".join(f"{n},לקוח {n},050-12345{n[-2:]},{a},01/10/2026\n" for n, a in rows)
    r = parse((CSV_HEAD + body).encode())
    return {i.number: i.amount_agorot for i in r.invoices}, r.errors


def test_rr_dot_thousands_visible_error():
    got, errs = _csv([("5001", "1.200"), ("5002", "1.20"), ("5003", "1200.000")])
    assert got == {"5002": 120, "5003": 120000} and len(errs) == 1


@pytest.mark.xfail(strict=True, reason="VV: קובץ 3-עשרוני — שורות מתחת ל-1,000 נדחות (רגרסיה מ-531)")
def test_three_decimal_export_file():
    got, errs = _csv([("5001", "1200.000"), ("5002", "850.500"), ("5003", "12.000"), ("5004", "3.500")])
    assert got == {"5001": 120000, "5002": 85050, "5003": 1200, "5004": 350} and not errs
