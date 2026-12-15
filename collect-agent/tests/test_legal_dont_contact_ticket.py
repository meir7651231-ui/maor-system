"""משפט 15.12 · «אל תפנו אליי» שהגיע לבעל העסק (טיקט/טלפון/ערוץ אחר) ⇒ הסרה מתזכורות אוטומטיות, בלי הודעה ללקוח.

פסיקה: `team/legal-rulings-2026-12-15.md` §1. המסלול הנכון לטיקט = `POST /customers/{cid}/opt-out`
(`owner_opt_out` ⇒ `_opt_out`), לא השהיה זמנית: (א) הלקוח מסומן מוסר, (ב) הטלפון והמייל בהסרה,
(ג) אף תזכורת לא מתוכננת/נשלחת אחר כך, (ד) **לא** יוצאת הודעת אישור ב-SMS/מייל — הפנייה עצמה היא פנייה
שהלקוח ביקש שלא תהיה; בעל העסק מאשר בעל פה / באותו ערוץ שבו פנו אליו."""
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_paid_never_reminded import _approve_all


def _out(svc):
    return svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out' AND customer_id=1")["n"]


def test_owner_ticket_opt_out_full_stop_and_silent(svc):
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    n0 = _out(svc)
    assert api.post("/customers/1/opt-out").status_code == 200
    assert _out(svc) == n0                                       # (ד) בלי הודעת אישור ללקוח
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 1   # (א)
    assert svc.db.one("SELECT COUNT(*) AS n FROM suppressions")["n"] >= 1               # (ב)
    _approve_all(svc, svc.plan())                               # גם אם בעל העסק מאשר הכול
    svc.dispatch()
    assert _out(svc) == n0                                       # (ג) אין תזכורות אחר כך
    assert svc.db.one("SELECT 1 FROM audit WHERE action='owner_opt_out'")                # תיעוד


def test_control_without_opt_out_reminders_do_go_out(svc):
    """בקרה: בלי ההסרה אותו מסלול כן שולח — אחרת הבדיקה למעלה ריקה."""
    svc.sync()
    n0 = _out(svc)
    _approve_all(svc, svc.plan())                               # גם אם בעל העסק מאשר הכול
    svc.dispatch()
    assert _out(svc) > n0
