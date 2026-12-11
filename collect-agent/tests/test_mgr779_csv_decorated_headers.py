"""מנהל 779 (מבקר 517 · QQQQQQQQQQ): שם עמודה מעוטר ב-CSV («יתרה לתשלום (₪)», «יתרה לתשלום:», רווח קשיח) לא
זוהה ⇒ «סה"כ» (ברוטו) נקלט כחוב בשקט. עכשיו:
  · שמות העמודות מנורמלים לפני ההתאמה (רווחים, נקודתיים / כוכבית בקצה, סיומת מטבע שקלי).
  · סיומת מטבע **אחר** לא מוסרת — «סכום ($)» לא הופך לסכום בשקלים.
  · עמודה דמוית-יתרה שעדיין לא זוהתה, כשהסכום מעמודת ברוטו ⇒ הקובץ נדחה בהודעה שמסבירה מה לשנות.
"""
from __future__ import annotations

import pytest

from app.csv_import import _hnorm, parse

BASE = "מספר מסמך,שם לקוח,טלפון,"
ROW = "1001,דנה כהן,0501234567,"


def _amounts(header_tail: str, row_tail: str) -> dict:
    raw = (BASE + header_tail + "\n" + ROW + row_tail + "\n").encode()
    return {i.number: i.amount_agorot for i in parse(raw).invoices}


@pytest.mark.parametrize("h", ["יתרה לתשלום (₪)", "יתרה לתשלום ₪", "יתרה לתשלום₪", "יתרה לתשלום:", "* יתרה לתשלום *",
                               "יתרה\u00a0לתשלום", "יתרה  לתשלום", '\u200fיתרה לתשלום (ש"ח)', "יתרה לתשלום בש״ח",
                               "Balance (ILS)", "Amount Due [NIS]:", "יתרה לתשלום (₪):"])
def test_decorated_balance_header_wins_over_gross(h):
    assert _amounts('סה"כ,"' + h.replace('"', '""') + '"', "1000,200") == {"1001": 20000}


def test_other_required_columns_are_normalized_too():
    raw = ("מספר מסמך:,שם\u00a0לקוח,טלפון ,סכום (₪)\n1001,דנה כהן,0501234567,350\n").encode()
    assert {i.number: i.amount_agorot for i in parse(raw).invoices} == {"1001": 35000}


@pytest.mark.parametrize("h", ["סכום ($)", "סכום $", "amount (usd)", "סכום (€)"])
def test_foreign_currency_suffix_is_not_stripped(h):
    """«סכום ($)» לא מזוהה כמו קודם (חסרה עמודת חובה) — לא נקלט כסכום בשקלים."""
    with pytest.raises(ValueError, match="חסרות עמודות חובה"):
        parse((BASE + h + "\n" + ROW + "500\n").encode())


@pytest.mark.parametrize("h", ["יתרה פתוחה", "יתרת חוב", "Outstanding", "Open Balance", "יתרה לתשלום כולל מעמ"])
def test_unrecognized_balance_like_column_refuses_the_file(h):
    with pytest.raises(ValueError) as e:
        parse((BASE + 'סה"כ,' + h + "\n" + ROW + "1000,200\n").encode())
    assert h in str(e.value) and "יתרה לתשלום" in str(e.value) and 'סה"כ' in str(e.value)


def test_guard_is_quiet_when_amount_is_already_a_balance_or_no_such_column():
    # היתרה זוהתה ⇒ עמודה דמוית-יתרה נוספת לא חוסמת
    assert _amounts("יתרה לתשלום,יתרה פתוחה", "200,999") == {"1001": 20000}
    # עמודות רגילות שאינן יתרה (כולל מילה שמתחילה ב«יתר» אחרת) ⇒ בלי חסימה
    assert _amounts('סה"כ,הערות,יתרון', "1000,x,y") == {"1001": 100000}


def test_hnorm_keeps_plain_names_and_never_empties():
    for name in ('סה"כ', "מס' מסמך", "e-mail", "דוא\"ל", "invoice number", "details", "tennis"):
        assert _hnorm(name) == name
    assert _hnorm("₪") == "₪" and _hnorm(":") == ":" and _hnorm("  ") == ""


def test_decorated_balance_next_to_paid_column_is_net_not_gross():
    """היתרה המעוטרת מזוהה כיתרה גם לעניין עמודת «שולם»: 200 ₪ נטו נקלטים, בלי «רשום תשלום… סכום המסמך»."""
    res = parse((BASE + "יתרה לתשלום (₪),שולם\n" + ROW + "200,800\n").encode())
    assert {i.number: i.amount_agorot for i in res.invoices} == {"1001": 20000} and not res.errors
