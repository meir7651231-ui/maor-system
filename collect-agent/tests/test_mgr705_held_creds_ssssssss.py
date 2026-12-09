"""מנהל 705 · מבקר 458 🔴 SSSSSSSS — «בובה רדומה»: הסיסמה «הזמנית» + סוד ה-TOTP מ«איפוס כניסה» נשארים בידי המאפס
לתמיד (אין החלפה כפויה ואין מסלול שהעובד/ת מחליף/ה לבד). A איפס עובדת (יום 0) ⇒ חיכה 7 ימים ⇒ קידם לבעלים (מותר)
⇒ חיכה עוד 7 ⇒ נכנס בשמה עם פרטי יום 0 וסגר את ההתראה הרגישה **החדשה** שלו; B לא ראה. החלון של 704 נמדד בזמן,
אבל הקשר «A מחזיק את פרטי הכניסה של X» לא פג בזמן.

התיקון: `users.creds_by` — מי הנפיק את פרטי הכניסה **הנוכחיים** (איפוס מהמסך). `team_made` סופר את הקשר הזה בלי
חלון, ולכן `_puppet_dismiss_blocked` חוסם כל עוד יש בעל עסק פעיל בלתי תלוי. מתנתק רק באיפוס דרך ה-CLI (התמיכה
מוסרת לעובד/ת עצמו/ה), או עובר למאפס הבא. DB קיים ⇒ מילוי מה-audit."""
import json
from datetime import timedelta

from app.db import DB
from app.users import OWNER_RESET_DAYS, Users, held_creds, team_made
from tests.test_design_382_team_reset_login import PW, _login, team  # noqa: F401

WAIT = timedelta(days=OWNER_RESET_DAYS, seconds=5)
REFUSED = (403, 409, 422)


def _open(svc):
    return [r["id"] for r in svc.db.q("SELECT id FROM messages WHERE intent='settings_changed' AND needs_owner=1")]


def _hdr(api, clock, email, secret, pw=PW):
    r = _login(api, secret, clock, email, pw=pw)
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def _by(svc, uid):
    return svc.db.one("SELECT creds_by FROM users WHERE id=?", (uid,))["creds_by"]


def _dormant(team, clock, promote=True):  # noqa: F811
    """A (owner@) מאפס את דנה ביום 0, מקדם אחרי שבוע, ועובר עוד שבוע. מחזיר (פרטי יום 0, כותרת טרייה של A)."""
    api, ho, hs, ids, u, stf = team
    own_sec = u._secret(u.db.one("SELECT * FROM users WHERE email='owner@biz.example'"))
    sid = ids["staff@biz.example"]
    rs = api.post(f"/team/{sid}/reset-login", headers=ho).json()["reset"]
    clock.now += WAIT
    ho = _hdr(api, clock, "owner@biz.example", own_sec)
    if promote:
        assert api.post(f"/team/{sid}/role", headers=ho, json={"role": "owner"}).status_code == 200
    clock.now += WAIT
    return rs, _hdr(api, clock, "owner@biz.example", own_sec)


def _new_alert(svc, ids):
    svc.notify_owner_sensitive("בדיקה: הגדרה רגישה שונתה", f"user:{ids['owner@biz.example']}")
    return _open(svc)[-1]


def test_dormant_puppet_blocked_real_owner_closes(team, svc, clock):  # noqa: F811
    api, _, _, ids, u, _ = team
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")
    rs, ho = _dormant(team, clock)
    mid = _new_alert(svc, ids)
    hp = _hdr(api, clock, "staff@biz.example", rs["totp_secret"], pw=rs["password"])   # פרטי יום 0 עדיין פותחים
    assert api.post(f"/owner/inbox/{mid}/done", headers=hp).status_code in REFUSED
    assert api.post(f"/owner/inbox/{mid}/done", headers=ho).status_code in REFUSED      # A עצמו — כמו קודם
    assert mid in _open(svc)
    h2 = _hdr(api, clock, "owner2@biz.example", o2["totp_secret"])
    assert api.post(f"/owner/inbox/{mid}/done", headers=h2).status_code == 200 and mid not in _open(svc)


def test_link_survives_a_year(team, svc, clock):  # noqa: F811
    api, _, _, ids, u, _ = team
    u.create("owner2@biz.example", "שותף", PW, role="owner")
    rs, _ = _dormant(team, clock)
    clock.now += timedelta(days=365)
    mid = _new_alert(svc, ids)
    hp = _hdr(api, clock, "staff@biz.example", rs["totp_secret"], pw=rs["password"])
    assert api.post(f"/owner/inbox/{mid}/done", headers=hp).status_code in REFUSED and mid in _open(svc)


def test_no_independent_owner_not_locked(team, svc, clock):  # noqa: F811
    """A + הבובה בלבד: אין עד בלתי תלוי ⇒ לא ננעלים לנצח (כמו 704)."""
    api, _, _, ids, u, _ = team
    rs, _ = _dormant(team, clock)
    mid = _new_alert(svc, ids)
    hp = _hdr(api, clock, "staff@biz.example", rs["totp_secret"], pw=rs["password"])
    assert api.post(f"/owner/inbox/{mid}/done", headers=hp).status_code == 200


def test_cli_reset_cuts_the_link(team, svc, clock):  # noqa: F811
    """התמיכה (CLI) מנפיקה פרטים חדשים לעובדת עצמה ⇒ A כבר לא מחזיק כלום ⇒ היא בעלים בלתי תלויה."""
    api, _, _, ids, u, _ = team
    u.create("owner2@biz.example", "שותף", PW, role="owner")
    _dormant(team, clock)
    sid = ids["staff@biz.example"]
    assert _by(svc, sid) == f"user:{ids['owner@biz.example']}"
    new = u.reset_credentials("staff@biz.example", PW + "-new")
    assert _by(svc, sid) is None and held_creds(svc.db) == []
    clock.now += WAIT                                   # גם האיפוס מה-CLI יוצא מחלון ה-audit של 704
    mid = _new_alert(svc, ids)
    hx = _hdr(api, clock, "staff@biz.example", new["totp_secret"], pw=PW + "-new")
    assert api.post(f"/owner/inbox/{mid}/done", headers=hx).status_code == 200


def test_reset_by_second_owner_moves_the_link(team, svc, clock):  # noqa: F811
    api, _, _, ids, u, _ = team
    o2 = u.create("owner2@biz.example", "שותף", PW, role="owner")
    o2id = next(r["id"] for r in u.listing() if r["email"] == "owner2@biz.example")
    _dormant(team, clock, promote=False)
    sid = ids["staff@biz.example"]
    h2 = _hdr(api, clock, "owner2@biz.example", o2["totp_secret"])
    assert api.post(f"/team/{sid}/reset-login", headers=h2).status_code == 200
    assert _by(svc, sid) == f"user:{o2id}"
    far = clock.now + timedelta(days=1)
    assert team_made(svc.db, o2id, far) == {sid} and team_made(svc.db, ids["owner@biz.example"], far) == set()


def test_chain_through_held_creds(team, svc, clock):  # noqa: F811
    """A מחזיק את X, X מחזיקה את Y (שניהם מזמן) ⇒ Y לא בלתי תלויה ב-A, ולהפך."""
    api, _, _, ids, u, _ = team
    aid, sid = ids["owner@biz.example"], ids["staff@biz.example"]
    u.create("y@biz.example", "יעל", PW)
    yid = next(r["id"] for r in u.listing() if r["email"] == "y@biz.example")
    u.reset_credentials("staff@biz.example", PW + "x", actor=f"user:{aid}")
    u.reset_credentials("y@biz.example", PW + "y", actor=f"user:{sid}")
    clock.now += timedelta(days=90)
    far = clock.now + timedelta(days=1)
    assert team_made(svc.db, aid, far) == {sid, yid}
    assert team_made(svc.db, sid, far) == {yid} and team_made(svc.db, yid, far) == set()
    u.create("owner2@biz.example", "שותף", PW, role="owner")
    u.set_role("y@biz.example", "owner")
    mid = _new_alert(svc, ids)
    try:
        svc.owner_message_done(mid, actor=f"user:{yid}")
        raise AssertionError("Y סגרה את ההתראה של A")
    except ValueError:
        pass
    # הכיוון ההפוך: התראה של Y — A (שמחזיק את השרשרת) לא סוגר
    svc.notify_owner_sensitive("בדיקה", f"user:{yid}")
    mid2 = _open(svc)[-1]
    try:
        svc.owner_message_done(mid2, actor=f"user:{aid}")
        raise AssertionError("A סגר את ההתראה של Y")
    except ValueError:
        pass
    assert {mid, mid2} <= set(_open(svc))


def test_holder_only_for_another_web_user(team, svc, clock):  # noqa: F811
    """הקמה / CLI / הטוקן המשותף / איפוס «של עצמי» ⇒ NULL; רק user:<אחר> נרשם. לא נחשף ברשימת הצוות."""
    api, _, _, ids, u, _ = team
    sid = ids["staff@biz.example"]
    assert _by(svc, sid) is None and _by(svc, ids["owner@biz.example"]) is None
    for actor in ("cli", "owner", "system", f"user:{sid}"):
        u.reset_credentials("staff@biz.example", PW + "z", actor=actor)
        assert _by(svc, sid) is None, actor
    u.reset_credentials("staff@biz.example", PW + "z", actor=f"user:{ids['owner@biz.example']}")
    assert _by(svc, sid) == f"user:{ids['owner@biz.example']}"
    assert all("creds_by" not in r for r in u.listing())


def test_refused_reset_does_not_write_holder(team, svc, clock):  # noqa: F811
    """only_role לא מתקיים (היעד כבר בעלים) ⇒ שום דבר לא נכתב, גם לא המחזיק."""
    api, ho, _, ids, u, _ = team
    u.create("owner2@biz.example", "שותף", PW, role="owner")
    o2id = next(r["id"] for r in u.listing() if r["email"] == "owner2@biz.example")
    assert api.post(f"/team/{o2id}/reset-login", headers=ho).status_code == 422
    assert _by(svc, o2id) is None


def _legacy_db(tmp_path, rows):
    """DB מלפני 705: users בלי creds_by + audit."""
    db = DB(str(tmp_path / "old.db"))
    db.conn.executescript(
        "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, "
        "pw_hash TEXT NOT NULL, totp_secret TEXT NOT NULL, totp_last INTEGER NOT NULL DEFAULT 0, "
        "active INTEGER NOT NULL DEFAULT 1, fails INTEGER NOT NULL DEFAULT 0, locked_until TEXT, "
        "created_at TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'staff');"
        "CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, at TEXT, actor TEXT, action TEXT, detail TEXT);")
    for i, role in ((1, "owner"), (2, "staff"), (3, "staff"), (4, "staff")):
        db.conn.execute("INSERT INTO users(id,email,name,pw_hash,totp_secret,created_at,role) VALUES(?,?,?,?,?,?,?)",
                        (i, f"u{i}@biz.example", f"u{i}", "x", "y", "2026-01-01T00:00:00+02:00", role))
    for actor, detail in rows:
        db.conn.execute("INSERT INTO audit(at,actor,action,detail) VALUES('2026-01-02T00:00:00+02:00',?,"
                        "'team_credentials_reset',?)", (actor, detail))
    db.conn.commit()
    return db


def test_migration_backfills_from_audit(tmp_path, clock):
    db = _legacy_db(tmp_path, [
        ("user:1", json.dumps({"user": 2})),                       # מהמסך ⇒ מוחזק
        ("user:1", json.dumps({"user": 3})), ("cli", json.dumps({"user": 3})),   # ה-CLI אחרון ⇒ מנותק
        ("cli", json.dumps({"user": 4})), ("user:2", json.dumps({"user": 4})),   # המסך אחרון ⇒ מוחזק
        ("user:1", "לא JSON"), ("user:1", json.dumps({"user": "2"})), ("user:1", "[]"),
    ])
    assert held_creds(db) == []                                    # לפני המיגרציה: אין עמודה ⇒ ריק, לא חריגה
    Users(db, clock)
    assert sorted(held_creds(db)) == [("user:1", 2), ("user:2", 4)]
    assert team_made(db, 1, clock() + timedelta(days=1)) == {2, 4}
    db.conn.execute("UPDATE users SET creds_by=NULL WHERE id=2")   # פעם אחת בלבד: עלייה שנייה לא ממלאת שוב
    db.conn.commit()
    Users(db, clock)
    assert sorted(held_creds(db)) == [("user:2", 4)]


def test_migration_without_audit_table(tmp_path, clock):
    db = _legacy_db(tmp_path, [])
    db.conn.execute("DROP TABLE audit")
    db.conn.commit()
    Users(db, clock)
    assert held_creds(db) == []
