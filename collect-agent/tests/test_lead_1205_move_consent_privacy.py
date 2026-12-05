"""הכרעות ראש צוות 5.12 (סט QA #27):
(1) הסרה לא עוברת בהעברת חשבונית — שייכת לנמען הקודם; הלקוח החדש כפוף רק להסכמה שלו (ולרשימת ההסרה לפי כתובת); בעל
    העסק רואה ביומן/בכרטיס שהחשבונית הועברה ומה מצב ההסכמה. עד שבעל העסק מאשר — השהיית-בדיקה (לא הסרה).
(2) פרטי הלקוח הקודם אחרי העברה — רק ביומן הביקורת, לא בתצוגות פעילות; נמחקים לפי מדיניות השמירה מההעברה."""
import json
from dataclasses import replace
from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

H = "מספר מסמך,שם לקוח,טלפון,מייל,סכום,סטטוס,תאריך,תאריך לתשלום\n"
DANA, MICHAL = "050-1234567", "054-3333333"


def _csv(svc, rows):
    svc.s = replace(svc.s, source_system="csv")
    svc.import_csv((H + "".join(f"{r},פתוח,01/10/26,15/10/26\n" for r in rows)).encode())


def _cust(svc, name):
    return svc.db.one("SELECT * FROM customers WHERE name=?", (name,))


def _move(svc, michal_phone=MICHAL, dana_opts_out=True):
    svc.db.x("DELETE FROM invoices")
    _csv(svc, [f"9001,דנה כהן,{DANA},,1200", f"9002,דנה כהן,{DANA},,800"])
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    if dana_opts_out:
        svc.inbound("sms", DANA, "הסר")
    _csv(svc, [f"9001,דנה כהן,{DANA},,1200", f"9002,מיכל לוי,{michal_phone},,800"])


# ── (1) ההסכמה ─────────────────────────────────────────────────────────────────────────────────────────
def test_optout_does_not_transfer_new_customer_held_for_owner_review(svc):
    _move(svc)
    m = _cust(svc, "מיכל לוי")
    assert m["opted_out"] == 0 and not svc.suppressed("sms", MICHAL)          # ההסרה לא עברה
    assert m["paused_reason"] == "inherited_optout"                             # השהיית-בדיקה, לא הסרה
    assert _cust(svc, "דנה כהן")["opted_out"] == 1 and svc.suppressed("sms", DANA)
    card = svc.db.one("SELECT body FROM messages WHERE intent='inherited_optout' AND customer_id=?", (m["id"],))
    assert card and "9002" in card["body"] and "לא ביקש הסרה" in card["body"] and "דנה" not in card["body"]
    a = json.loads(svc.db.one("SELECT detail FROM audit WHERE action='invoice_moved_consent'")["detail"])
    assert a["from_opted_out"] is True and a["to_opted_out"] is False and a["held"] is True


def test_owner_release_then_reminders_follow_new_customers_own_consent(svc, clock):
    _move(svc)
    m = _cust(svc, "מיכל לוי")
    svc.lift_inherited_optout(m["id"])
    assert _cust(svc, "מיכל לוי")["paused_reason"] is None
    clock.now += timedelta(days=1)
    planned = {svc.db.one("SELECT i.number FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE r.id=?",
                          (r,))["number"] for r in svc.plan()}
    assert "9002" in planned


def test_same_phone_still_blocked_by_address_optout(svc):
    """מיכל על הטלפון שדנה הסירה — ההסרה היא של הכתובת ⇒ אליה לא נשלח; הכרטיס אומר זאת."""
    _move(svc, michal_phone=DANA)
    m = _cust(svc, "מיכל לוי")
    assert m["opted_out"] == 0
    cust = svc.db.one("SELECT * FROM customers WHERE id=?", (m["id"],))
    assert svc.gate(cust, "sms", DANA) is not None
    card = svc.db.one("SELECT body FROM messages WHERE intent='inherited_optout' AND customer_id=?", (m["id"],))
    assert "ברשימת ההסרה" in card["body"]


def test_no_previous_optout_no_card_no_hold(svc):
    _move(svc, dana_opts_out=False)
    assert _cust(svc, "מיכל לוי")["paused_reason"] is None
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='inherited_optout'")


def test_staff_cannot_release_hold_via_generic_resume(svc, clock, monkeypatch):
    from app import totp
    from app.users import Users
    _move(svc)
    u = Users(svc.db, svc.clock)
    u.create("owner@s.example", "בעלים", "correct-horse-battery-9")          # הראשון = בעל העסק
    reg = u.create("staff@s.example", "עובד", "correct-horse-battery-9")
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    tok = api.post("/auth/login", json={"email": "staff@s.example", "password": "correct-horse-battery-9",
                                        "code": totp.code_at(reg["totp_secret"], clock().timestamp())}).json()["token"]
    r = api.post(f"/customers/{_cust(svc, 'מיכל לוי')['id']}/resume", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 403 and _cust(svc, "מיכל לוי")["paused_reason"] == "inherited_optout"


# ── (2) פרטי הלקוח הקודם ──────────────────────────────────────────────────────────────────────────────
def test_previous_customer_not_in_active_views_after_move(svc):
    svc.db.x("DELETE FROM invoices")
    _csv(svc, [f"9001,דנה כהן,{DANA},,1200"])
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    _csv(svc, [f"9001,מיכל לוי,{MICHAL},,1200"])
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    for path in ("/customers", "/reminders", "/reminders?view=list", "/dashboard", "/dashboard?view=list"):
        body = api.get(path).text
        assert "דנה" not in body and "050-1234567" not in body and "972501234567" not in body, path
    assert svc.db.one("SELECT 1 FROM audit WHERE action='csv_contact_changed'")              # היומן שומר את ההעברה
    assert any(r.get("previous_owner") for r in api.get("/reminders").json())               # הסימון מגיע מהשאילתה
    # רשומת audit פגומה (DB שנערך ידנית) לא מפילה את הרשימה ל-500 — json_extract מוגן ב-json_valid
    svc.db.x("INSERT INTO audit(at,actor,action,detail) VALUES('2026-01-01','system','csv_contact_changed','{x')")
    r = api.get("/reminders")
    assert r.status_code == 200 and any(x.get("previous_owner") for x in r.json())


def test_previous_customer_purged_by_retention_from_move_even_if_moved_debt_open(svc, clock):
    svc.db.x("DELETE FROM invoices")
    _csv(svc, [f"9001,דנה כהן,{DANA},,1200"])
    _csv(svc, [f"9001,מיכל לוי,{MICHAL},,1200"])
    clock.now += timedelta(days=30)
    svc.purge_closed()
    assert not svc.db.one("SELECT purged_at FROM customers WHERE id=?", (1,))["purged_at"]      # עדיין בתקופה
    clock.now += timedelta(days=95)
    svc.purge_closed()
    dana = svc.db.one("SELECT name, phone, purged_at FROM customers WHERE id=1")
    assert dana["purged_at"] and dana["name"] is None and dana["phone"] is None
    assert _cust(svc, "מיכל לוי")["purged_at"] is None                                       # החוב שלה פתוח ⇒ לא נוגעים
