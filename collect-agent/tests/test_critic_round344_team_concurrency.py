"""מבקר סבב 344: ריבוי משתמשים — אישור כפול, עובד/ת שהושבת/ה באמצע סשן, הבעלים היחיד. אין ממצא חדש.

נבדק [מאומת] (REQUIRE_USER_LOGIN=1 + TOTP):
  ✓ 538: «אוכל לשלם 300.50 לחודש» / «300,50» / «300.50 a month» ⇒ בקשת פריסה (לא ₪50). ℹ️ «300,5 לחודש» ⇒ לא זוהה;
    «0.5 אלף לחודש» ⇒ הצעת ברירת מחדל (1,000 ₪ לחודש — יותר ממה שהלקוח הציע; 337ℹ️).
  ✓ עובד/ת שהושבת/ה ⇒ הטוקן הקיים נדחה מיד (401 ב-/dashboard וב-/sync).
  ✓ הבעלים היחיד: הורדה לתפקיד עובד ⇒ 422 «זה בעל העסק הפעיל היחיד»; השבתה עצמית ⇒ 422 «לא משביתים את עצמכם».
  ✓ שני עובדים מאשרים אותה תזכורת ⇒ 200 / 409 «התזכורת כבר אושרה — על ידי עובד ב-8.11 10:00»; audit אחד (user:N).
  ℹ️ עובד/ת שני/ה יכול/ה לדחות תזכורת שעובד/ת אחר/ת אישר/ה (לפני שליחה) — מחמיר, בטוח.
  ℹ️ ייבוא CSV פתוח לעובדים (כולל סגירת חשבוניות ביתרה 0) — עקבי עם «שולם» ידני, שגם הוא פתוח לעובדים.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app import totp
from app.main import create_app
from app.secretbox import generate_key
from app.users import Users
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"


def _api(svc, clock, monkeypatch, extra=()):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    u = Users(svc.db, svc.clock)
    regs = {"owner": u.create("owner@s.example", "בעלים", PW), "staff": u.create("staff@s.example", "עובד", PW)}
    for e in extra:
        regs[e] = u.create(f"{e}@s.example", e, PW, role="staff")
    svc.sync()
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    def hdr(who):
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        return {"Authorization": f"Bearer {tok.json()['token']}"}
    return api, hdr


def _uid(api, o, email):
    return [m for m in api.get("/team", headers=o).json()["users"] if m["email"] == email][0]["id"]


def test_deactivated_staff_token_rejected(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    o, s = hdr("owner"), hdr("staff")
    assert api.get("/dashboard", headers=s).status_code == 200
    assert api.post(f"/team/{_uid(api, o, 'staff@s.example')}/deactivate", headers=o).status_code == 200
    assert api.get("/dashboard", headers=s).status_code == 401
    assert api.post("/sync", headers=s).status_code == 401


def test_sole_owner_cannot_lock_out(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch)
    o = hdr("owner")
    oid = _uid(api, o, "owner@s.example")
    assert api.post(f"/team/{oid}/role", json={"role": "staff"}, headers=o).status_code == 422
    assert api.post(f"/team/{oid}/deactivate", headers=o).status_code == 422
    assert api.get("/team", headers=o).status_code == 200


def test_double_approve_by_two_staff(svc, clock, monkeypatch):
    api, hdr = _api(svc, clock, monkeypatch, extra=("s2",))
    svc.plan()
    rid = svc.db.q("SELECT id FROM reminders ORDER BY id")[0]["id"]
    a, b = hdr("staff"), hdr("s2")
    assert api.post(f"/reminders/{rid}/approve", headers=a).status_code == 200
    r2 = api.post(f"/reminders/{rid}/approve", headers=b)
    assert r2.status_code == 409 and "כבר אושרה" in r2.json()["detail"]
    rows = svc.db.q("SELECT actor FROM audit WHERE action='approve'")
    assert len(rows) == 1 and rows[0]["actor"].startswith("user:")
