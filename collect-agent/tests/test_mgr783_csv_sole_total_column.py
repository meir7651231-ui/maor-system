"""מנהל 783 (ה«הבא» של 781): שם סכום-מסמך מורחב כעמודת הסכום **היחידה** בקובץ — «סה"כ לתשלום», «סך הכל»,
«סכום סופי», «Grand Total», «Invoice Total». עד היום: «חסרות עמודות חובה: amount», אף שהשם מזוהה כסכום-מסמך
(`_total_like`) כשהוא עומד ליד «סכום» / «סה"כ». עכשיו:
  · אין עמודה בשם מדויק ⇒ העמודה הראשונה בקובץ ששמה סכום-מסמך היא עמודת הסכום.
  · שם מדויק («סכום», «סה"כ», «יתרה לתשלום») קודם לה תמיד, כמו עד היום.
  · היא סכום המסמך ולא יתרה: «שולם» לצידה מופחת / נדחה, ועמודה דמוית-יתרה לא מזוהה לצידה עדיין דוחה את הקובץ.
  · שתי עמודות כאלה עם ערכים שונים ⇒ הקובץ נדחה (781). מטבע זר בשם העמודה ⇒ עדיין לא מזוהה.
"""
from __future__ import annotations

import pytest

from app.csv_import import parse

BASE = "מספר מסמך,שם לקוח,טלפון,"


def _q(h: str) -> str:
    return '"' + h.replace('"', '""') + '"'


def _parse(headers: list[str], *row_tails: str, top: str = ""):
    rows = "".join(f"{1001 + n},דנה כהן,0501234567,{t}\n" for n, t in enumerate(row_tails))
    return parse((top + BASE + ",".join(_q(h) for h in headers) + "\n" + rows).encode())


def _amounts(headers: list[str], *row_tails: str, top: str = "") -> dict:
    return {i.number: i.amount_agorot for i in _parse(headers, *row_tails, top=top).invoices}


SOLE = ['סה"כ לתשלום', 'סה"כ כולל מע"מ', 'סה"כ (כולל מע"מ)', "סה״כ לתשלום", "סך הכל", "סך הכול לתשלום",
        "סכום סופי", "סכום לתשלום", "לתשלום", 'סה"כ לתשלום (₪)', 'סה"כ לתשלום:', 'סכום כולל מע"מ', "סכום המסמך",
        'סה"כ לתשלום כולל מע"מ', "Grand Total", "Total incl. VAT", "Amount Payable", "Total to Pay",
        "Invoice Total", "Total Amount", "Total (inc VAT)", "Invoice Amount"]


@pytest.mark.parametrize("h", SOLE)
def test_extended_total_name_as_the_only_amount_column_is_imported(h):
    assert _amounts([h], "1180", "250.50") == {"1001": 118000, "1002": 25050}


@pytest.mark.parametrize("h", ['סה"כ ($)', "Total (USD)", 'סה"כ ללא מע"מ', 'סכום לפני מע"מ', "Subtotal", 'מע"מ',
                               "הנחה", "סכום ששולם", "הערות לתשלום", "אמצעי תשלום"])
def test_names_that_are_not_a_document_total_are_still_not_an_amount_column(h):
    with pytest.raises(ValueError, match="חסרות עמודות חובה: amount"):
        _parse([h], "1180")


@pytest.mark.parametrize("exact", ["סכום", 'סה"כ', "Amount", "Total", "יתרה לתשלום"])
def test_exact_name_wins_even_when_the_extended_name_comes_first_in_the_file(exact):
    assert _amounts(['סה"כ לתשלום', exact], "700,700") == {"1001": 70000}
    if exact == "יתרה לתשלום":     # יתרה מזוהה לצד סכום המסמך — המצב הרגיל, היתרה היא החוב
        assert _amounts(['סה"כ לתשלום', exact], "1180,400") == {"1001": 40000}


def test_two_extended_names_with_different_values_refuse_the_file():
    with pytest.raises(ValueError) as e:
        _parse(["סכום סופי", 'סה"כ לתשלום'], "1000,1180")
    m = str(e.value)
    assert "«סכום סופי»" in m and "«סה\"כ לתשלום»" in m and "שורה 2" in m and "1000 מול 1180" in m


def test_two_extended_names_with_equal_values_take_the_first_in_file_order():
    assert _amounts(['סה"כ לתשלום', "סכום סופי"], "1180,1180") == {"1001": 118000}


def test_it_is_a_document_total_not_a_balance_so_a_paid_row_is_refused_like_with_the_exact_name():
    r = _parse(['סה"כ לתשלום', "שולם"], "1180,180", "500,0")
    assert {i.number: i.amount_agorot for i in r.invoices} == {"1002": 50000}
    assert [e["row"] for e in r.errors] == [2] and "סכום המסמך, לא היתרה" in r.errors[0]["error"]


def test_unrecognised_balance_like_column_next_to_it_still_refuses_the_file():
    with pytest.raises(ValueError, match="נראית כמו יתרה לתשלום"):
        _parse(['סה"כ לתשלום', "נותר לתשלום"], "1180,400")


def test_header_row_is_found_under_report_title_lines():
    assert _amounts(['סה"כ לתשלום'], "1180", top="דוח חשבוניות פתוחות\n\n") == {"1001": 118000}


@pytest.mark.parametrize("tails", [("1180,180", "500,0"), ("$100", "300"), ("1,180.50", "-200"), ("0", "abc")])
def test_rows_behave_exactly_as_under_the_exact_name(tails):
    extra = ["שולם"] if "," in tails[0] and tails[0].count(",") == 1 and tails[0].startswith("1180") else []
    tails = tuple(_q(t) if not extra else t for t in tails)
    new, old = _parse(['סה"כ לתשלום'] + extra, *tails), _parse(['סה"כ'] + extra, *tails)
    key = lambda r: ([(i.number, i.amount_agorot, i.currency) for i in r.invoices],                 # noqa: E731
                     [(i.number, i.amount_agorot) for i in r.credits], r.errors)
    assert key(new) == key(old)
