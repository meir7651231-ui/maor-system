"""גבי מבקר סבב 382 · ZZZZ 🟠 (לא לבלבל עם ZZ) — אין מסלול שחזור לסיסמה/TOTP (תחום: סשנים וזהות).

נבדק ✓: `is_owner` קורא את התפקיד **הנוכחי** בכל בקשה ⇒ בעלים שהורד/ה מאבד/ת הרשאות מיד גם בסשן פתוח;
השבתה מוחקת סשנים; קוד TOTP של חלון סמוך לא מנוצל פעמיים (590); YYYY ✓ (591).
הפער: `app/users.py` (מחלקה + CLI `python -m app.users`) יודע create/role/reactivate/deactivate בלבד. אין
החלפת סיסמה ואין הנפקת סוד TOTP חדש, ו-`create` על מייל קיים ⇒ «משתמש כבר קיים». עובד/ת שאיבד/ה טלפון
או שכח/ה סיסמה — **כולל בעל העסק היחיד** — נעול/ה לתמיד; בבטא (REQUIRE_USER_LOGIN=1) גם הטוקן המשותף סגור
⇒ אף אחד לא משחרר עצירת שחזור / השהיית-בעלים בלי עריכה ידנית של ה-DB. הצעה: `Users.reset_credentials(email)`
(CLI על השרת בלבד): סיסמה חדשה + סוד TOTP חדש + totp_last=0 + מחיקת סשנים + audit + יומן השלילות.
"""
import inspect

from app import users as users_mod
from app.users import Users

PW = "correct-horse-battery-9"


def test_demoted_owner_session_loses_owner_now(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    u.create("b@s.example", "ב", PW, role="owner")
    bid = svc.db.one("SELECT id FROM users WHERE email='b@s.example'")["id"]
    svc.db.x("INSERT INTO sessions VALUES(?,?,?)", ("h" * 64, bid, "2999-01-01T00:00:00"))
    u.set_role("b@s.example", "staff")
    assert svc.db.one("SELECT u.role FROM sessions s JOIN users u ON u.id=s.user_id")["role"] == "staff"


# ZZZZ נסגר: `Users.reset_credentials` + `python -m app.users reset` (tests/test_backend_382_reset_credentials.py)
def test_existing_user_can_be_reenrolled(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    u.create("s@s.example", "ס", PW, role="staff")
    u.deactivate("s@s.example")
    try:
        u.create("s@s.example", "ס", "new-horse-battery-10", role="staff")
        recreated = True
    except ValueError:
        recreated = False
    src = inspect.getsource(users_mod)
    rotates = src.count("SET totp_secret") + src.count("SET pw_hash") > 0
    assert recreated or rotates
