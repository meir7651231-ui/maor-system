"""מנהל 787 — ה«לידיעה» של 786: שורת כותרת-דוח ואחריה נתונים בלי שורת שמות עמודות.

עד היום: «העמודות שנמצאו בקובץ: «דוח חשבוניות פתוחות»» — כותרת הדוח הוצגה כעמודה, וההודעה לא אמרה שחסרה
שורת שמות. וכששורת שמות חלקית («לקוח», «0-30») הייתה מתחת לכותרת הדוח, הוצגה כותרת הדוח ולא השמות שנמצאו,
ו«שם לקוח» דווח כחסר אף שהיה בקובץ.
עכשיו: ההודעה מתארת את השורה שהכי דומה לשורת שמות מבין 5 הראשונות; אין כזו, ומתחת לכותרת הדוח באים מיד
נתונים ⇒ אומרים שאין שורת שמות, בלי אף ערך מהקובץ.
"""
import pytest

from app.csv_import import NO_HEADER_AFTER_TITLE, NO_HEADER_ROW, parse

ALL3 = "חסרות עמודות חובה: «מספר חשבונית» (או «מספר מסמך»), «שם לקוח»"


def _err(text: str) -> str:
    with pytest.raises(ValueError) as e:
        parse(text.encode())
    return str(e.value)


@pytest.mark.parametrize("head", [
    "דוח חשבוניות פתוחות\n",
    "דוח חשבוניות פתוחות,,,\n",
    "דוח חשבוניות פתוחות\n\n",
    "דוח חשבוניות פתוחות\r\n,,,\r\n",
    "\nדוח חשבוניות פתוחות\n".lstrip("\n"),
    "Open invoices report\n",
])
@pytest.mark.parametrize("row", ["1001,דנה כהן,050-1234567,1200", "1001;דנה כהן;1200", "דנה כהן,dana@example.com"])
def test_title_row_then_data_says_no_header_row(head, row):
    m = _err(head + row + "\n" + row.replace("דנה כהן", "משה לוי") + "\n")
    assert m.startswith(ALL3) and m.endswith(NO_HEADER_AFTER_TITLE)
    for leak in ("דנה", "1001", "1200", "dana", "050", "העמודות שנמצאו", "דוח חשבוניות", "Open invoices"):
        assert leak not in m, (leak, m)


def test_partial_header_under_title_is_the_row_described():
    m = _err("דוח גיול חובות\n\nלקוח,0-30,31-60\nדנה כהן,100,200\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «לקוח», «0-30», «31-60»")
    assert "«שם לקוח»" not in m and "«מספר חשבונית»" in m and "«סכום»" in m   # הלקוח נמצא ⇒ לא מדווח כחסר
    assert "דוח גיול" not in m and "דנה" not in m


def test_debit_credit_hint_follows_the_partial_header_row():
    m = _err("כרטסת לקוחות\nמספר חשבונית,לקוח,חובה,זכות\n1001,דנה כהן,1200,0\n")
    assert "«חובה»" in m and "«זכות»" in m and "«כרטסת לקוחות»" not in m and "דנה" not in m
    assert m.startswith("חסרות עמודות חובה: «סכום»")


def test_unknown_text_headers_under_title_are_listed_not_the_title():
    m = _err("דוח לקוחות\nשם,עיר,הערה\nדנה כהן,תל אביב,1200\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «שם», «עיר», «הערה»")
    assert "דוח לקוחות" not in m and "דנה" not in m


def test_unknown_text_headers_in_first_row_unchanged_from_784():
    m = _err("שם,עיר,הערה\nדנה כהן,תל אביב,1200\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «שם», «עיר», «הערה»") and "דנה" not in m


def test_title_only_file_still_lists_the_title():
    m = _err("דוח חשבוניות פתוחות\nנכון לסוף החודש\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «דוח חשבוניות פתוחות»")


def test_data_beyond_scan_window_is_not_guessed():
    m = _err("דוח חשבוניות פתוחות\n\n\n\n\n1001,דנה כהן,1200\n")
    assert m.endswith("העמודות שנמצאו בקובץ: «דוח חשבוניות פתוחות»") and "דנה" not in m


def test_first_row_data_keeps_786_wording():
    m = _err("1001,דנה כהן,1200\n1002,משה לוי,300\n")
    assert m.endswith(NO_HEADER_ROW) and NO_HEADER_AFTER_TITLE not in m


def test_title_then_valid_header_still_imports():
    r = parse("דוח חשבוניות פתוחות\nמספר חשבונית,שם לקוח,סכום,טלפון\n1001,דנה כהן,1200,050-1234567\n".encode())
    assert len(r.invoices) == 1 and not r.errors


def test_single_cell_first_row_that_looks_like_data_keeps_786_wording():
    """שורה ראשונה של תא אחד דמוי-נתון («1001», תאריך) אינה בהכרח כותרת-דוח ⇒ נשאר הנוסח של 786."""
    m = _err("1001\n1002,משה לוי,300\n")
    assert m.endswith(NO_HEADER_ROW) and "1001" not in m and "משה" not in m
