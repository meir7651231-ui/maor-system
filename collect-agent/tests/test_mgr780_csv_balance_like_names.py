"""מנהל 780 (ה«לידיעה» של 779): שמות יתרה שרשת הביטחון של 779 פספסה — «נותר לתשלום», «חוב פתוח», «סכום יתרה»,
«Remaining», «Amount Owed», «Unpaid», «Total Due» — נפלו ל«סה"כ» (ברוטו) בשקט ⇒ חוב מלא במקום היתרה. עכשיו:
  · עמודה כזו, שלא זוהתה, כשהסכום נלקח מעמודת ברוטו ויש בה סכום ממשי ⇒ הקובץ נדחה עם שם העמודה.
  · השמות האלה עמומים («לא שולם» יכול להיות דגל כן/לא, «נותר» יכול להיות הערה) ⇒ בלי מספר בעמודה אין חסימה.
  · «סה"כ לתשלום» / «לתשלום» אינם יתרה ⇒ הרשת הזו לא חוסמת אותם (מאז 781 הם נבדקים כעמודת סכום שנייה).
  · היתרה זוהתה ⇒ הרשת שקטה.
"""
from __future__ import annotations

import pytest

from app.csv_import import _has_amounts, parse

BASE = "מספר מסמך,שם לקוח,טלפון,"
ROW = "1001,דנה כהן,0501234567,"


def _parse(header_tail: str, *row_tails: str):
    rows = "".join(f"{1001 + n},דנה כהן,0501234567,{t}\n" for n, t in enumerate(row_tails))
    return parse((BASE + header_tail + "\n" + rows).encode())


def _amounts(header_tail: str, *row_tails: str) -> dict:
    return {i.number: i.amount_agorot for i in _parse(header_tail, *row_tails).invoices}


BALANCE_LIKE = ["נותר לתשלום", "נותר", "נשאר לתשלום", "נותר לשלם", "נותרה לתשלום", "חוב פתוח", "סכום פתוח",
                "סכום שנותר", "סכום יתרה", "סה״כ יתרה", "טרם שולם", "לא שולם", "סכום לגבייה", "נותר לתשלום (₪)",
                "Remaining", "Amount Remaining", "Amount Owed", "Owing", "Unpaid", "Unpaid Amount", "Open Amount",
                "Total Due", "Net Due", "Due Amount"]


@pytest.mark.parametrize("h", BALANCE_LIKE)
def test_more_balance_like_columns_with_amounts_refuse_the_file(h):
    with pytest.raises(ValueError) as e:
        _parse('סה"כ,' + h, "1000,200")
    assert h in str(e.value) and "יתרה לתשלום" in str(e.value) and 'סה"כ' in str(e.value)


@pytest.mark.parametrize("cell", ["200", "200.50", "1,200", "₪200", "200 ₪", '200 ש"ח', "-200", "0", " 200 "])
def test_any_numeric_cell_shape_counts_as_an_amount(cell):
    with pytest.raises(ValueError, match="נותר לתשלום"):
        _parse('סה"כ,נותר לתשלום', '1000,"' + cell.replace('"', '""') + '"')


def test_one_numeric_row_is_enough_even_if_others_are_blank():
    with pytest.raises(ValueError, match="חוב פתוח"):
        _parse('סה"כ,חוב פתוח', "1000,", "500,", "700,150")


@pytest.mark.parametrize("h,cell", [("לא שולם", "כן"), ("Unpaid", "yes"), ("נותר", "לברר עם הלקוח"),
                                    ("טרם שולם", ""), ("נותר לתשלום", "01/12/2026"), ("Remaining", "1.12.26"),
                                    ("חוב פתוח", "—")])
def test_ambiguous_name_without_amounts_does_not_block(h, cell):
    assert _amounts('סה"כ,' + h, "1000," + cell) == {"1001": 100000}


# מנהל 781: «סה"כ לתשלום» / «לתשלום» עם סכום שונה מ«סכום» ⇒ נדחים (שתי עמודות סכום) — ראו test_mgr781_…
@pytest.mark.parametrize("h", ["הערות", "נותרים", "מותר", "Due Date Note", "reminder",
                               "flowed", "dues", "Total Dues", "Remainingdays"])
def test_non_balance_names_do_not_block_even_with_amounts(h):
    assert _amounts('סכום,"' + h.replace('"', '""') + '"', "1000,200") == {"1001": 100000}


def test_guard_is_quiet_when_balance_column_was_recognized():
    assert _amounts("יתרה לתשלום,נותר לתשלום", "200,999") == {"1001": 20000}
    assert _amounts("Balance,Amount Owed", "200,999") == {"1001": 20000}


def test_column_already_used_for_another_field_does_not_block():
    # «לתשלום עד» = מועד התשלום; «שולם» = עמודת התשלומים — שתיהן משויכות, ולא נבדקות כיתרה
    r = _parse('סה"כ,לתשלום עד,שולם', "1000,01/01/2027,0")
    assert [i.amount_agorot for i in r.invoices] == [100000]


def test_779_names_still_block_without_numeric_check():
    with pytest.raises(ValueError, match="יתרה פתוחה"):
        _parse('סה"כ,יתרה פתוחה', "1000,")


def test_has_amounts_unit():
    assert _has_amounts([["a", "12"]], 1) and _has_amounts([["a"], ["a", "x"], ["a", "3.5"]], 1)
    assert not _has_amounts([["a", "1/2/2026"], ["a", "12-05"], ["a", "1.2.3"], ["a", ""], ["a"]], 1)
    assert not _has_amounts([], 0) and not _has_amounts([["כן"]], 0)
