"""מנהל 781 (ה«לידיעה» של 780): שתי עמודות «סכום מסמך» באותו קובץ. הסכום נלקח מהראשונה לפי סדר COLUMNS
(«סכום» לפני «סה"כ», «סה"כ» לפני «סה"כ לתשלום» שלא זוהתה בכלל) ⇒ כשהיא הסכום לפני מע"מ, חשבונית של 1,180 ₪
נקלטה כחוב של 1,000 ₪, בלי שגיאה. עכשיו:
  · עמודת סכום-מסמך נוספת, שלא שויכה לשדה, עם ערך שונה בשורה כלשהי ⇒ הקובץ נדחה, עם שתי העמודות והשורה.
  · ערכים זהים בכל השורות ⇒ אין עמימות, נקלט כמו קודם.
  · עמודה שמסומנת «לפני / ללא מע"מ», «מע"מ», או שאינה סכום-מסמך ⇒ לא נבדקת.
  · עמודת הסכום היא יתרה מזוהה ⇒ הבדיקה לא פועלת (סכום המסמך לצד היתרה הוא המצב הרגיל).
"""
from __future__ import annotations

import pytest

from app.csv_import import _total_like, parse

BASE = "מספר מסמך,שם לקוח,טלפון,"


def _q(h: str) -> str:
    return '"' + h.replace('"', '""') + '"'


def _parse(headers: list[str], *row_tails: str):
    rows = "".join(f"{1001 + n},דנה כהן,0501234567,{t}\n" for n, t in enumerate(row_tails))
    return parse((BASE + ",".join(_q(h) for h in headers) + "\n" + rows).encode())


def _amounts(headers: list[str], *row_tails: str) -> dict:
    return {i.number: i.amount_agorot for i in _parse(headers, *row_tails).invoices}


PAIRS = [("סכום", 'סה"כ'), ('סה"כ', 'סה"כ לתשלום'), ("סכום", 'סה"כ לתשלום'), ("סכום", 'סה"כ כולל מע"מ'),
         ("סכום", 'סכום כולל מע"מ'), ('סה"כ', 'סה"כ (כולל מע"מ)'), ('סה"כ', "סה״כ לתשלום"), ("סכום", "סך הכל"),
         ("סכום", "סך הכול לתשלום"), ("סכום", "סכום סופי"), ("סכום", "סכום לתשלום"), ("סכום", "לתשלום"),
         ('סה"כ', 'סה"כ לתשלום (₪)'), ('סה"כ', 'סה"כ לתשלום כולל מע"מ'), ("סכום", "סכום המסמך"),
         ("Amount", "Total"), ("Total", "Grand Total"), ("Amount", "Total incl. VAT"), ("Amount", "Amount Payable"),
         ("Total", "Total to Pay"), ("Amount", "Invoice Total"), ("Total", "Total Amount"),
         ("Amount", "Total (inc VAT)"), ("סכום", "Total")]


@pytest.mark.parametrize("a,b", PAIRS)
def test_two_total_columns_with_different_values_refuse_the_file(a, b):
    with pytest.raises(ValueError) as e:
        _parse([a, b], "1000,1180")
    m = str(e.value)
    assert f"«{a}»" in m and f"«{b}»" in m and "שורה 2" in m and "1000 מול 1180" in m and "יתרה לתשלום" in m


def test_column_order_in_the_file_does_not_matter():
    with pytest.raises(ValueError, match="שתי עמודות סכום"):
        _parse(['סה"כ לתשלום', 'סה"כ'], "1180,1000")


def test_one_differing_row_is_enough_and_its_file_row_is_named():
    with pytest.raises(ValueError, match="שורה 4: 700 מול 826"):
        _parse(["סכום", 'סה"כ'], "1000,1000", "500,500", "700,826")


def test_second_column_lower_than_first_is_refused_too():
    # העמודה השנייה היא היתרה אחרי תשלום חלקי — אותה עמימות, בכיוון ההפוך
    with pytest.raises(ValueError, match="שתי עמודות סכום"):
        _parse(['סה"כ', 'סה"כ לתשלום'], "1000,200")


@pytest.mark.parametrize("a,b", PAIRS)
def test_equal_values_in_every_row_import_as_before(a, b):
    assert _amounts([a, b], "1000,1000", '"1,200.50",1200.5') == {"1001": 100000, "1002": 120050}


@pytest.mark.parametrize("cells", ['1000,"1,000"', "1000,₪1000", "1000,1000.00", '1000,"1000 ש""ח"'])
def test_same_amount_in_a_different_cell_shape_is_not_a_difference(cells):
    assert _amounts(["סכום", 'סה"כ'], cells) == {"1001": 100000}


@pytest.mark.parametrize("cells", ["1000,", "1000,לא ידוע", "1000,-", "1000,כן"])
def test_blank_or_non_amount_cell_in_the_second_column_does_not_block(cells):
    assert _amounts(["סכום", 'סה"כ לתשלום'], cells) == {"1001": 100000}


NOT_TOTAL = ['סה"כ לפני מע"מ', 'סכום לפני מע"מ', 'סכום ללא מע"מ', 'מע"מ', 'סכום מע"מ', 'סה"כ מע"מ', "הנחה",
             "סכום הנחה", "כמות", "סה\"כ פריטים", "מחיר יחידה", "עמלה", "Subtotal", "VAT", "Tax", "Discount",
             "Total excl. VAT", "Amount before VAT", "Quantity", "Total items", "הערות", "סכומים", "Totals"]


@pytest.mark.parametrize("h", NOT_TOTAL)
def test_columns_that_are_not_a_document_total_do_not_block(h):
    assert not _total_like(h)
    assert _amounts(['סה"כ', h], "1180,1000") == {"1001": 118000}


def test_guard_is_quiet_when_the_amount_column_is_a_recognized_balance():
    assert _amounts(["יתרה לתשלום", 'סה"כ'], "200,1000") == {"1001": 20000}
    assert _amounts(["Balance", "Total", "Amount"], "200,1000,900") == {"1001": 20000}
    assert _amounts(["יתרה לתשלום (₪)", 'סה"כ לתשלום'], "200,1000") == {"1001": 20000}


def test_columns_already_assigned_to_another_field_are_not_compared():
    # «שולם» = עמודת התשלומים, «לתשלום עד» = המועד — משויכות, לא עמודת סכום שנייה
    r = _parse(['סה"כ', "שולם", "לתשלום עד"], "1000,0,01/01/2027")
    assert [i.amount_agorot for i in r.invoices] == [100000]


def test_three_columns_the_unassigned_total_is_still_caught():
    with pytest.raises(ValueError) as e:
        _parse(["סכום", 'מע"מ', 'סה"כ'], "1000,180,1180")
    assert "«סכום»" in str(e.value) and '«סה"כ»' in str(e.value)


def test_file_with_a_report_title_line_names_the_real_file_row():
    raw = ("דוח חשבוניות פתוחות\n" + BASE + 'סכום,"סה""כ"\n' + "1001,דנה כהן,0501234567,1000,1180\n").encode()
    with pytest.raises(ValueError, match="שורה 3"):
        parse(raw)


def test_long_header_and_cell_are_truncated_in_the_message():
    with pytest.raises(ValueError) as e:
        _parse(["סכום", 'סה"כ'], "1000," + " " * 30 + "9" * 7 + ".5")
    assert len(str(e.value)) < 420


def test_single_total_column_file_is_unchanged():
    assert _amounts(['סה"כ'], "1180") == {"1001": 118000}
    assert _amounts(["סכום"], "1000") == {"1001": 100000}


def test_dot_decimal_file_is_compared_with_the_file_wide_decimal_rule():
    # קובץ שהוכח בו שהנקודה עשרונית («12345.123») ⇒ «1.500» מול «2.500» הם 1.5 מול 2.5, ולא תאים שאי אפשר לקרוא
    with pytest.raises(ValueError, match="שורה 3: 1.500 מול 2.500"):
        _parse(["סכום", 'סה"כ'], "12345.123,12345.123", "1.500,2.500")
