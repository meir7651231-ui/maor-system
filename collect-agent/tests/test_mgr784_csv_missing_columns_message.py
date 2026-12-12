"""מנהל 784 — ההודעה «חסרות עמודות חובה» בעברית, עם השמות שגבי מחפש ועם העמודות שנמצאו בקובץ.

עד היום: «חסרות עמודות חובה: amount — שורת שמות העמודות צריכה להיות…». בעל העסק ראה מפתח פנימי באנגלית
(amount / number / client), בלי לדעת איזה שם עמודה לתת ובלי לראות מה גבי קרא מהקובץ שלו.
"""
import pytest

from app.csv_import import FOUND_MAX, FOUND_NAME_MAX, parse


def _err(text: str) -> str:
    with pytest.raises(ValueError) as e:
        parse(text.encode())
    return str(e.value)


def test_missing_amount_is_named_in_hebrew_with_accepted_names():
    m = _err('מספר חשבונית,שם לקוח,סכום לפני מע"מ\n1001,דנה כהן,1000\n')
    assert m.startswith("חסרות עמודות חובה: «סכום» (או «יתרה לתשלום», «סה\"כ», «סה\"כ לתשלום») — ")
    assert "amount" not in m


def test_all_three_missing_are_named_in_hebrew_in_fixed_order():
    m = _err("א,ב,ג\n1,2,3\n")
    assert m.index("«מספר חשבונית»") < m.index("«שם לקוח»") < m.index("«סכום»")
    for key in ("number", "client", "amount"):
        assert key not in m


@pytest.mark.parametrize("head,missing,present", [
    ("שם לקוח,סכום", "«מספר חשבונית»", ("«שם לקוח» (או", "«סכום» (או")),
    ("מספר חשבונית,סכום", "«שם לקוח» (או", ("«מספר חשבונית» (או", "«סכום» (או")),
])
def test_only_the_missing_column_is_listed_as_missing(head, missing, present):
    m = _err(head + "\nx,100\n")
    assert missing in m
    for p in present:
        assert p not in m


def test_found_columns_are_quoted_from_the_file():
    m = _err('מספר חשבונית,שם לקוח,Subtotal, הערות \n1001,דנה כהן,1000,\n')
    assert m.endswith("העמודות שנמצאו בקובץ: «מספר חשבונית», «שם לקוח», «Subtotal», «הערות»")


def test_header_scan_sentence_is_kept():
    assert "5 השורות הראשונות בקובץ. העמודות שנמצאו" in _err("א,ב\n1,2\n")


def test_long_name_is_cut_and_many_names_are_counted():
    long = "ע" * (FOUND_NAME_MAX + 10)
    heads = [long] + [f"עמודה {chr(0x5d0 + i)}" for i in range(FOUND_MAX + 2)]
    m = _err(",".join(heads) + "\n" + ",".join("x" for _ in heads) + "\n")
    assert f"«{'ע' * FOUND_NAME_MAX}…»" in m and long not in m
    assert m.endswith(" ועוד 3")
    assert m.count("«עמודה ") == FOUND_MAX - 1


def test_headerless_file_does_not_echo_phone_or_email():
    m = _err("1001,דנה כהן,0501234567,dana@example.com,1180\n1002,יוסי לוי,0527654321,y@example.com,300\n")
    assert "0501234567" not in m and "dana@example.com" not in m
    # מבקר 522 / מנהל 786: גם מספר המסמך, שם הלקוחה והסכום לא מוצגים — ההודעה אומרת שאין שורת שמות
    assert "דנה כהן" not in m and "1001" not in m and "1180" not in m and "העמודות שנמצאו" not in m


def test_empty_header_row_adds_no_found_sentence():
    m = _err(",,\n1,2,3\n")
    assert "העמודות שנמצאו" not in m and m.startswith("חסרות עמודות חובה: ")


def test_direction_marks_and_extra_spaces_are_cleaned_in_quoted_names():
    m = _err("\u200fמספר  חשבונית\u200e,שם לקוח\n1001,דנה\n")
    assert "«מספר חשבונית», «שם לקוח»" in m


def test_debit_credit_hint_still_follows():
    m = _err("מספר חשבונית,שם לקוח,חובה,זכות\n1001,דנה כהן,100,0\n")
    assert "«חובה», «זכות» — בקובץ יש עמודות חובה/זכות" in m


def test_valid_file_is_unaffected():
    r = parse("מספר חשבונית,שם לקוח,טלפון,סכום\n1001,דנה כהן,0501234567,1180\n".encode())
    assert [(i.number, i.amount_agorot) for i in r.invoices] == [("1001", 118000)]
