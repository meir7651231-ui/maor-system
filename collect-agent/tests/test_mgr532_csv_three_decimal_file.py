"""מנהל 532 — מבקר 339 · VV (רגרסיה מ-531): קובץ ERP שמיוצא אחיד עם 3 ספרות עשרוניות.

531 (RR) דחה «1.200» כ«לא חד-משמעי» — נכון לקובץ Excel עברי. אבל בקובץ שבו «1200.000» לצד «850.500»/«12.000»
השורות מתחת ל-1,000 נדחו (לפני 531: 850.50/12/3.50). עכשיו ההכרעה ברמת הקובץ: תא שהנקודה בו חייבת להיות עשרונית
(4+ ספרות / אלפים-בפסיק לפני «.ddd») ואין אף תא עם 1–2 ספרות עשרוניות ⇒ נקודה = עשרונית לכל הקובץ.
"""
from __future__ import annotations

from app.csv_import import _file_dot_decimal, parse

HEAD = "מספר מסמך,שם לקוח,טלפון,יתרה לתשלום,תאריך לתשלום\n"


def _csv(rows, head=HEAD, extra=lambda n: ""):
    body = "".join(f"{n},לקוח {n},050-12345{n[-2:]},{a}{extra(n)},01/10/2026\n" for n, a in rows)
    r = parse((head + body).encode())
    return {i.number: i.amount_agorot for i in r.invoices}, r.errors


def test_uniform_three_decimal_file_reads_dot_as_decimal():
    got, errs = _csv([("5001", "1200.000"), ("5002", "850.500"), ("5003", "12.000"), ("5004", "3.500")])
    assert got == {"5001": 120000, "5002": 85050, "5003": 1200, "5004": 350} and not errs


def test_comma_thousands_proof():
    got, errs = _csv([("5001", '"1,200.000"'), ("5002", "850.500")])
    assert got == {"5001": 120000, "5002": 85050} and not errs


def test_currency_marked_proof():
    got, errs = _csv([("5001", "₪1200.000"), ("5002", "₪1.200")])
    assert got == {"5001": 120000, "5002": 120} and not errs


def test_no_proof_keeps_rr_error():
    got, errs = _csv([("5001", "1.200"), ("5002", "12.500"), ("5003", "850")])
    assert got == {"5003": 85000} and len(errs) == 2


def test_mixed_precision_file_keeps_rr_error():
    # «1.20» (2 ספרות) לצד «1200.000» ⇒ הקובץ לא אחיד ⇒ «1.200» נשאר שגיאה גלויה (בדיקת המבקר RR)
    got, errs = _csv([("5001", "1.200"), ("5002", "1.20"), ("5003", "1200.000")])
    assert got == {"5002": 120, "5003": 120000} and len(errs) == 1


def test_proof_helper_edges():
    assert _file_dot_decimal(["1200.000"]) and _file_dot_decimal(["1,200.500", "3.500"])
    assert not _file_dot_decimal(["1.200", "12.500"])           # אין הוכחה
    assert not _file_dot_decimal(["1200.000", "12.50"])        # לא אחיד
    assert not _file_dot_decimal(["1.200.000"])                 # נקודה כפולה ⇒ אלפים, לא הוכחה
    assert not _file_dot_decimal(["12000"])
