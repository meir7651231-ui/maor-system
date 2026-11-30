"""מבקר סבב 338 (גבי מנוע): תקיפת מנהל 529 (MM/NN) — «אלפי», אלף+יחידות, ודולר.

נבדק [מאומת], חוב 1,200 ₪ (build_ctx ברירת מחדל):
  ✓ מנהל 529: «שילמתי 2 אלף»/«3 אלפים»/«1.5 אלף»/«2אלף»/«₪2 אלף»/«20 אלף» ⇒ אלפים; «I paid 1 thousand» ⇒ 1,000;
    «שילמתי ₪750»/«ש"ח 750»/«העברתי ₪ 1,200» ⇒ הסכום.
  🟠 OO · app/conversation.py → extract_paid_amount/_k_mult: צורת סמיכות «אלפי» — «שילמתי 2 אלפי שקלים» ⇒ 2 ₪,
    «3 אלפי ש"ח» ⇒ 3 ₪; ללקוח: «רשמנו שהעברתם חלק מהסכום (2 ₪)».
  🟡 PP · אותה פונקציה: אלף + יחידות בלי ו׳ — «שילמתי אלף 500» ⇒ 1,000 ₪, «2 אלף 300» ⇒ 2,000 ₪
    (עם ו׳ — «1 אלף ו-200»/«ומאתיים» — תוקן במנהל 530 במקביל).
  🟡 QQ · אותה פונקציה: דולר מפורש נקרא כשקלים — «שילמתי 750 דולר» ⇒ «חלק (750 ₪)»; אחרי 529 גם «2 אלף דולר» /
    «I paid 2 thousand dollars» ⇒ 2,000 ₪. הכלל הקיים באנגלית («I paid 750 dollars» ⇒ לא מחולץ, לא ממירים) לא נאכף.
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _paid(text):
    return respond(text, build_ctx({})).paid_agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 2 אלף", 200000), ("שילמתי 3 אלפים", 300000), ("שילמתי 1.5 אלף", 150000), ("שילמתי 2אלף", 200000),
    ("I paid 1 thousand", 100000), ("שילמתי ₪750", 75000), ("שילמתי ש\"ח 750", 75000), ("העברתי ₪ 1,200", 120000),
    ("I paid 750 dollars", None),
])
def test_529_controls(text, agorot):
    assert _paid(text) == agorot


@pytest.mark.xfail(strict=True, reason="OO: «אלפי» (סמיכות) נקרא כשקלים")
@pytest.mark.parametrize(("text", "agorot"), [("שילמתי 2 אלפי שקלים", 200000), ("שילמתי 3 אלפי ש\"ח", 300000)])
def test_construct_thousands(text, agorot):
    assert _paid(text) == agorot


def test_530_thousand_and_tail():
    # מנהל 530 (במקביל לסבב הזה): «ו-200» / «ומאתיים» אחרי «אלף» ⇒ נספרים
    assert _paid("שילמתי 1 אלף ו-200") == 120000 and _paid("שילמתי 1 אלף ומאתיים") == 120000


@pytest.mark.xfail(strict=True, reason="PP: אלף + יחידות בלי ו׳ החיבור ⇒ רק האלף")
@pytest.mark.parametrize(("text", "agorot"), [("שילמתי אלף 500", 150000), ("שילמתי 2 אלף 300", 230000)])
def test_thousand_plus_units(text, agorot):
    assert _paid(text) == agorot


@pytest.mark.xfail(strict=True, reason="QQ: דולר מפורש נקרא כשקלים")
@pytest.mark.parametrize("text", ["שילמתי 750 דולר", "שילמתי 2 אלף דולר", "I paid 2 thousand dollars"])
def test_explicit_dollars_not_shekels(text):
    assert _paid(text) is None


# ── צד המקור: ייבוא CSV ──
# 🟠 RR · app/csv_import.py → _amount_cell / app/integrations/base.py → parse_amount_agorot: נקודה כמפריד אלפים
#   (Excel באזור עברי/אירופאי) — «1.200» ⇒ 1.20 ₪, «12.500» ⇒ 12.50 ₪, נקלטות בשקט כחוב ⇒ תזכורת על 1.20 ₪.
#   «2.350.000» כבר נדחה («סכום לא תקין») — אבל קבוצה אחת של 3 ספרות לא. סכום בשקלים לא מגיע עם 3 ספרות אחרי
#   הנקודה; הכלל «לא מנחשים: סכום שגוי בתזכורת גרוע מדילוג» ⇒ שגיאה גלויה (או 1,200) — לא 1.20.
# ℹ️ «0.004» ⇒ 0 ⇒ נספר כ«נסגרה» (סוגר חשבונית קיימת); «1e3» ⇒ 1,000 ₪ (סימון מדעי נקלט בשקט).
CSV_HEAD = "מספר מסמך,שם לקוח,טלפון,יתרה לתשלום,תאריך לתשלום\n"


def _csv_amounts(rows):
    from app.csv_import import parse
    body = "".join(f"{n},לקוח {n},050-12345{n[-2:]},{a},01/10/2026\n" for n, a in rows)
    r = parse((CSV_HEAD + body).encode())
    return {i.number: i.amount_agorot for i in r.invoices}, [e for _, e in r.errors]


def test_csv_amount_controls():
    got, errs = _csv_amounts([("5001", '"1,200"'), ("5002", "1200.50"), ("5003", "850"), ("5004", "2.350.000")])
    assert got == {"5001": 120000, "5002": 120050, "5003": 85000} and len(errs) == 1


@pytest.mark.xfail(strict=True, reason="RR: «1.200» בעמודת הסכום ⇒ 1.20 ₪ בשקט")
@pytest.mark.parametrize("cell", ["1.200", "12.500", "350.000"])
def test_csv_dot_thousands_not_silent_agorot(cell):
    got, _ = _csv_amounts([("5001", cell)])
    whole = int(cell.replace(".", "")) * 100
    assert got.get("5001") in (None, whole)
