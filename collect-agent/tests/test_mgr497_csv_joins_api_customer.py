"""מנהל 497 (מבקר 312🟡 U): אחרי מעבר API ⇒ CSV אותו אדם התפצל לשני לקוחות — ייצוא בקשת העיון (סעיף 13)
של לקוח החשבונית יצא בלי ההתכתבות. עכשיו שורת CSV (בלי מזהה לקוח) שאין לה עדיין לקוח במפתח הקשר מצטרפת
ללקוח ה-API **היחיד** באותו טלפון/מייל ובאותו שם. שם אחר / כמה מועמדים ⇒ פיצול בטוח כמו קודם (critic 26)."""
from __future__ import annotations

HDR = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n"


def _to_csv(svc, rows: str):
    svc.sync()
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    svc.import_csv((HDR + rows).encode())


def _cust_of(svc, number):
    return svc.db.one("SELECT c.id, c.external_id FROM invoices i JOIN customers c ON c.id=i.customer_id "
                      "WHERE i.number=?", (number,))


def test_same_phone_same_name_stays_api_customer(svc):
    _to_csv(svc, "1001,דנה כהן,050-1234567,1200,2026-10-01\n")
    assert _cust_of(svc, "1001")["external_id"] == "cl1"
    assert not svc.db.one("SELECT 1 FROM customers WHERE external_id LIKE 'phone:%'")
    assert svc.db.one("SELECT count(*) n FROM audit WHERE action='csv_joined_api_customer'")["n"] == 1


def test_new_invoice_same_person_joins_too(svc):
    _to_csv(svc, "1001,דנה כהן,050-1234567,1200,2026-10-01\n7777,דנה כהן,0501234567,300,2026-10-05\n")
    assert _cust_of(svc, "7777")["external_id"] == "cl1"
    assert _cust_of(svc, "1001")["id"] == _cust_of(svc, "7777")["id"]


def test_second_import_stable(svc):
    _to_csv(svc, "1001,דנה כהן,050-1234567,1200,2026-10-01\n")
    svc.import_csv((HDR + "1001,דנה כהן,050-1234567,1200,2026-10-01\n").encode())
    assert _cust_of(svc, "1001")["external_id"] == "cl1"
    assert svc.db.one("SELECT count(*) n FROM customers")["n"] == 2


def test_different_name_same_phone_not_merged(svc):
    _to_csv(svc, "8888,רונית אחרת,050-1234567,500,2026-10-01\n")
    assert _cust_of(svc, "8888")["external_id"] != "cl1"


def test_two_api_candidates_not_merged(svc):
    svc.sync()
    svc.db.x("INSERT INTO customers(external_id,name,phone,email) VALUES('cl9','דנה כהן','0501234567',NULL)")
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    svc.import_csv((HDR + "7777,דנה כהן,050-1234567,300,2026-10-05\n").encode())
    assert _cust_of(svc, "7777")["external_id"].startswith("phone:")


def test_blocked_phone_not_used_for_join(svc):
    svc.sync()
    svc.db.x("UPDATE customers SET blocked_phone=phone WHERE external_id='cl1'")
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    svc.import_csv((HDR + "7777,דנה כהן,050-1234567,300,2026-10-05\n").encode())
    assert _cust_of(svc, "7777")["external_id"].startswith("phone:")


def test_csv_only_business_unchanged(svc):
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    svc.import_csv((HDR + "1001,דנה כהן,050-1234567,1200,2026-10-01\n").encode())
    assert _cust_of(svc, "1001")["external_id"] == "phone:972501234567"
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='csv_joined_api_customer'")


def test_one_merged_reminder_not_two_to_same_phone(svc):
    """לפני: שני לקוחות באותו טלפון ⇒ שתי תזכורות נפרדות לאותו אדם. עכשיו: תזכורת אחת על שתי החשבוניות."""
    _to_csv(svc, "1001,דנה כהן,050-1234567,1200,2026-10-01\n7777,דנה כהן,0501234567,300,2026-10-05\n")
    svc.plan()
    cid = _cust_of(svc, "1001")["id"]
    ids = {i["id"] for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=?", (cid,))}
    rem = [r["id"] for r in svc.db.q("SELECT id, invoice_id FROM reminders WHERE status='pending_approval'")
           if (set(svc.reminder_invoice_ids(r["id"]) or [r["invoice_id"]]) & ids)]
    assert len(rem) == 1 and set(svc.reminder_invoice_ids(rem[0])) == ids
