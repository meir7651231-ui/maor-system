"""מנהל 501 — שארית 🟡 N (מבקר 308 / מנהל 492): אחרי מעבר API ⇒ CSV, חשבונית שה-API **סגר** (נעלמה מסנכרון מלא —
שולמה / בוטלה במקור הקודם) ומופיעה בקובץ כ**פתוחה** באותו מספר — דולגה בשקט (`_merge_csv_twin`: «מספר שכבר
מגיע מה-API ⇒ השורה מדולגת»): «יובאו 0», בלי כרטיס, החוב לא נראה בשום מקום.
עכשיו (כשהקובץ הוא המקור): אותה שורה מאומצת לבעלות הקובץ ונפתחת מחדש, עם כרטיס `csv_reopened` שאומר שהיא נסגרה
**במקור הקודם** — וכמו כל פתיחה מחדש, תזכורת עליה לא יוצאת בלי אישור. «שולם» שסימן בעל העסק ⇒ לא נפתח (כמו היום).
בעוד ה-API הוא המקור ⇒ ללא שינוי (ה-API מקור האמת)."""
from __future__ import annotations

CSV_HDR = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n"
ROW = CSV_HDR + "1001,דנה כהן,050-1234567,1200,2026-10-01\n"


def _closed_then_switched(svc, fake_gi, owner_paid=False):
    svc.sync()
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    if owner_paid:
        svc.db.x("UPDATE invoices SET status='closed', owner_paid_at='2026-11-07T10:00:00+02:00' WHERE id=?",
                 (iid,))
    else:
        fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]   # שולמה במקור ⇒ נעלמה מסנכרון מלא
        svc.sync()
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    assert svc.s.source_system == "csv"
    return iid


def test_open_csv_row_reopens_api_closed_invoice_same_row(svc, fake_gi):
    iid = _closed_then_switched(svc, fake_gi)
    r = svc.import_csv(ROW.encode())
    assert r["imported"] == 1
    rows = svc.db.q("SELECT id, status, source, external_id, adopted_from FROM invoices WHERE number='1001'")
    assert len(rows) == 1                                  # לא שרשור שני
    row = rows[0]
    assert row["id"] == iid and row["status"] == "open"
    assert row["source"] == "csv" and row["external_id"] == "csv:1001" and row["adopted_from"] is None


def test_reopen_card_names_previous_source(svc, fake_gi):
    _closed_then_switched(svc, fake_gi)
    svc.import_csv(ROW.encode())
    cards = svc.db.q("SELECT body, needs_owner FROM messages WHERE intent='csv_reopened'")
    assert len(cards) == 1 and cards[0]["needs_owner"] == 1
    assert "1001" in cards[0]["body"] and "המקור הקודם" in cards[0]["body"]
    assert "קובץ קודם" not in cards[0]["body"]             # לא נסגרה לפי קובץ — הנוסח לא מטעה
    assert svc.db.one("SELECT 1 FROM audit WHERE action='api_invoice_adopted_reopened_by_csv'")
    svc.import_csv(ROW.encode())                           # אותו קובץ שוב באותו יום ⇒ כרטיס אחד
    assert len(svc.db.q("SELECT 1 FROM messages WHERE intent='csv_reopened'")) == 1


def test_reopened_reminder_needs_approval(svc, fake_gi):
    _closed_then_switched(svc, fake_gi)
    svc.import_csv(ROW.encode())
    svc.plan()
    assert svc.dispatch() == []                            # שום דבר לא יוצא בלי אישור


def test_owner_paid_stays_closed(svc, fake_gi):
    iid = _closed_then_switched(svc, fake_gi, owner_paid=True)
    svc.import_csv(ROW.encode())
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"
    assert not svc.db.q("SELECT 1 FROM messages WHERE intent='csv_reopened'")


def test_control_api_source_still_skips_csv_row(svc, fake_gi):
    """בקרה: כשה-API הוא המקור, שורת CSV במספר שמגיע מה-API מדולגת כמו קודם."""
    svc.sync()
    assert svc._merge_csv_twin(
        type("I", (), {"number": "1001", "doc_type": 305})(), "csv") is False
