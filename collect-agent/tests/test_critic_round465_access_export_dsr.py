"""מבקר סבב 465 · ZZZZZZZZ עדיין פתוח (מילת הסרה תקנית כפסוקית לפני הבטחה). עיצוב 36fd3599 (שמות ספקי SMS מחוץ לממשק
— ui.html, web/src, כרטיסים ישנים במאגר) נבדק: ה-SmsProvider נשאר רק כמזהה טכני בקבצי הטיפוס; עומד.
תחום חדש — שלמות קובץ העיון (סעיף 13):
AAAAAAAAA — `customer_data_export` לא כולל את **בקשות הפרטיות של הלקוח עצמו** (טבלת `dsr`: סוג, מתי התקבלה, מועד
אחרון, סטטוס, מתי טופלה). זה מידע עליו/ה (העסק רושם ומתזמן את בקשותיו/ה), והקובץ גם לא מזכיר שהוא הושמט
(ההערה מונה רק מפתחות גישה / כרטיסים משותפים / צד שלישי). לקוחה ששואלת «מה עשיתם עם הבקשה שלי» לא רואה אותה בעיון.
בעלים: גבייה סוכן · `app/service.py` → `customer_data_export` (+ `app/dsr.py`).
הצעה: מפתח `privacy_requests` (kind / received_at / due_at / status / done_at — בלי `note` הפנימית, כמו legal_hold).
בקרה: הייצוא עצמו עובד ומחזיר את הלקוחה.
"""
from app import dsr


def _seed(svc):
    svc.db.x("INSERT INTO customers(name, phone) VALUES('דנה כהן', '050-1234567')")
    cid = svc.db.one("SELECT id FROM customers")["id"]
    dsr.open_request(svc, cid, "deletion", "owner", "התקשרה לעובדת", actor="owner")
    return cid


def test_access_export_lists_own_privacy_requests(svc):
    cid = _seed(svc)
    out = svc.customer_data_export(cid)
    reqs = out.get("privacy_requests") or out.get("dsr") or []
    assert [r["kind"] for r in reqs] == ["deletion"]
    assert all("note" not in r for r in reqs)


def test_control_export_works_and_request_exists(svc):
    cid = _seed(svc)
    assert svc.customer_data_export(cid)["customer"]["name"] == "דנה כהן"
    assert svc.db.one("SELECT COUNT(*) c FROM dsr WHERE customer_id=?", (cid,))["c"] == 1


# ── מנהל 714: סגירת AAAAAAAAA ────────────────────────────────────────────────────────────────────────────
def test_export_request_fields_and_no_internal_columns(svc):
    cid = _seed(svc)
    out = svc.customer_data_export(cid)
    (r,) = out["privacy_requests"]
    assert set(r) == {"id", "kind", "received_at", "due_at", "status", "done_at"}
    assert r["status"] == "open" and r["done_at"] is None
    assert "התקשרה לעובדת" not in str(out)          # ה-note הפנימית לא דולפת בשום מקום בקובץ
    assert out["privacy_requests_withheld"] == 0
    assert "privacy_requests" in out["note"]


def test_export_shows_closed_request_without_closing_note(svc):
    cid = _seed(svc)
    rid = svc.db.one("SELECT id FROM dsr")["id"]
    dsr.close_request(svc, rid, "נמחק לפי בקשתה, אחותה אישרה", actor="owner")
    out = svc.customer_data_export(cid)
    (r,) = out["privacy_requests"]
    assert r["status"] != "open" and r["done_at"]
    assert "אחותה" not in str(out)


def test_export_without_requests_is_empty_list(svc):
    svc.db.x("INSERT INTO customers(name, phone) VALUES('רון לוי', '050-7654321')")
    cid = svc.db.one("SELECT id FROM customers")["id"]
    out = svc.customer_data_export(cid)
    assert out["privacy_requests"] == [] and out["privacy_requests_withheld"] == 0


def test_other_customers_requests_not_included(svc):
    cid = _seed(svc)
    svc.db.x("INSERT INTO customers(name, phone) VALUES('רון לוי', '050-7654321')")
    other = svc.db.one("SELECT id FROM customers WHERE name='רון לוי'")["id"]
    dsr.open_request(svc, other, "access", "owner", "", actor="owner")
    assert [r["kind"] for r in svc.customer_data_export(cid)["privacy_requests"]] == ["deletion"]
    assert [r["kind"] for r in svc.customer_data_export(other)["privacy_requests"]] == ["access"]


def test_strangers_inbound_request_withheld_owner_recorded_kept(svc, clock):
    """זר במספר של הלקוחה: «מחקו את המידע שלי» ואז «מספר שגוי» ⇒ הבקשה שלו, לא שלה — לא נמסרת, אבל נספרת.
    בקשה שבעל העסק רשם בעצמו (ערוץ owner) נשארת גם אם נרשמה אחרי הסימון."""
    from datetime import timedelta
    cid = _seed(svc)                                  # deletion, owner
    clock.now += timedelta(days=1)
    svc.inbound("sms", "050-1234567", "אני מבקש לעיין במידע שיש לכם עליי")
    clock.now += timedelta(hours=1)
    svc.inbound("sms", "050-1234567", "זה מספר שגוי")
    assert svc.db.one("SELECT COUNT(*) c FROM dsr WHERE customer_id=? AND channel!='owner'", (cid,))["c"] == 1
    clock.now += timedelta(days=1)
    dsr.open_request(svc, cid, "correction", "owner", "", actor="owner")
    out = svc.customer_data_export(cid)
    assert [r["kind"] for r in out["privacy_requests"]] == ["deletion", "correction"]
    assert out["privacy_requests_withheld"] == 1


def test_customers_own_inbound_request_kept(svc):
    cid = _seed(svc)
    svc.inbound("sms", "050-1234567", "אני מבקשת לעיין במידע שיש לכם עליי")
    out = svc.customer_data_export(cid)
    assert [r["kind"] for r in out["privacy_requests"]] == ["deletion", "access"]
    assert out["privacy_requests_withheld"] == 0
