"""גבי מנהל 595 · ביקורת 384 (תקיפה עצמית של 593–594) — סשנים שפגו נמחקים.

ממצאי הביקורת:
- שחזור «במקום» שעוקף את `restore_backup`: אין — השחזור היחיד הוא `restore_backup` (יעד חדש, O_EXCL) ⇒ 594 מכסה.
- 🟡 סשן שפג לא נמחק מעולם (רק logout/השבתה מחקו) ⇒ גיבובי טוקנים מתים הצטברו לנצח ונסעו בכל גיבוי.
  תיקון: `Users.purge_expired_sessions`, נקרא בכל כניסה מוצלחת.
"""
from datetime import UTC, timedelta, timezone

from app import totp
from app.users import Users, token_hash

PW = "correct-horse-battery-9"
EMAIL = "a@s.example"


def _setup(svc):
    u = Users(svc.db, svc.clock)
    reg = u.create(EMAIL, "א", PW)
    uid = svc.db.one("SELECT id FROM users WHERE email=?", (EMAIL,))["id"]
    return u, reg, uid


def _put(svc, tok, uid, expires):
    svc.db.x("INSERT INTO sessions VALUES(?,?,?)", (token_hash(tok), uid, expires))


def _hashes(svc):
    return {r["token_hash"] for r in svc.db.q("SELECT token_hash FROM sessions")}


def _login(svc, u, reg):
    return u.login(EMAIL, PW, totp.code_at(reg["totp_secret"], svc.clock().timestamp()), "1.1.1.1")


def test_login_purges_expired_keeps_live(svc):
    u, reg, uid = _setup(svc)
    now = svc.clock()
    _put(svc, "dead", uid, (now - timedelta(minutes=1)).isoformat())
    _put(svc, "edge", uid, now.isoformat())                         # פג בדיוק עכשיו (actor דוחה <=)
    _put(svc, "live", uid, (now + timedelta(hours=1)).isoformat())
    tok = _login(svc, u, reg)
    assert tok is not None
    hs = _hashes(svc)
    assert token_hash("dead") not in hs and token_hash("edge") not in hs
    assert token_hash("live") in hs and token_hash(tok) in hs
    assert u.actor("live") is not None


def test_offset_mismatch_compared_as_time_not_string(svc):
    """חותמת ב-UTC מול שעון ישראל: מחרוזת UTC «קטנה» לקסיקוגרפית אבל עדיין בתוקף — לא נמחקת."""
    u, reg, uid = _setup(svc)
    now = svc.clock()
    live_utc = (now + timedelta(minutes=30)).astimezone(UTC).isoformat()
    dead_far = (now - timedelta(hours=3)).astimezone(timezone(timedelta(hours=5))).isoformat()
    assert live_utc < now.isoformat()   # ההשוואה כמחרוזת הייתה מוחקת סשן חי
    _put(svc, "live-utc", uid, live_utc)
    _put(svc, "dead-far", uid, dead_far)
    assert u.purge_expired_sessions() == 1
    hs = _hashes(svc)
    assert token_hash("live-utc") in hs and token_hash("dead-far") not in hs


def test_malformed_row_does_not_break_login(svc):
    u, reg, uid = _setup(svc)
    _put(svc, "bad", uid, "לא-תאריך")
    assert _login(svc, u, reg) is not None
    assert token_hash("bad") in _hashes(svc)   # לא נמחקת, אבל גם לא תקפה


def test_session_expires_then_next_login_cleans_it(svc):
    u, reg, uid = _setup(svc)
    first = _login(svc, u, reg)
    svc.clock.now += timedelta(hours=13)
    assert u.actor(first) is None
    second = _login(svc, u, reg)
    assert second is not None
    assert _hashes(svc) == {token_hash(second)}
