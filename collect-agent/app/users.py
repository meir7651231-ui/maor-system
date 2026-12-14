"""משתמש לכל עובד + 2FA + סשנים (שער 6). אין טוקן משותף לעובדים.

סיסמה: scrypt עם מלח. סוד ה-TOTP מוצפן ב-SecretBox כשיש מפתח (אחרת נשמר כמו שהוא — דמו).
סשן: טוקן אקראי, נשמר רק sha256, תוקף קצר. נעילה אחרי 5 כשלונות ל-15 דקות."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta

from . import restore_guard, totp
from .db import DB, token_hash
from .policy import TZ
from .secretbox import ENV_VAR, VERSION, SecretBox

SESSION_HOURS = 12
MAX_FAILS = 5            # לכל (חשבון, IP)
MAX_FAILS_GLOBAL = 50    # לחשבון מכל המקורות יחד (התקפה מבוזרת)
LOCK_MIN = 15
MIN_PW = 10
ROLES = ("owner", "staff")
# מנהל 706 (שורש QQQQQQQQ + RRRRRRRR + SSSSSSSS — סשן גנוב): פעולות צוות רגישות דורשות הוכחה **טרייה** של
# סיסמה + קוד אימות. כניסה / אישור-מחדש (POST /auth/reauth) פותחים חלון קצר לסשן הזה בלבד; אחריו — 403.
REAUTH_MIN = 5

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
  pw_hash TEXT NOT NULL, totp_secret TEXT NOT NULL, totp_last INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1, fails INTEGER NOT NULL DEFAULT 0,
  locked_until TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS login_locks (
  email TEXT NOT NULL, ip TEXT NOT NULL, fails INTEGER NOT NULL DEFAULT 0, locked_until TEXT,
  PRIMARY KEY (email, ip));
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
  expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS session_fresh (
  token_hash TEXT PRIMARY KEY, until REAL NOT NULL);
"""


_INACTIVE_OWNER = "עובד מושבת לא יכול להיות בעל העסק — קודם הפעילו אותו מחדש"
# מנהל 703 (מבקר 456 QQQQQQQQ): מהמסך מאפסים רק עובד/ת — לא בעל עסק, ולא מי שהיה בעל עסק בימים האחרונים
OWNER_RESET_DAYS = 7
_OWNER_RESET = ("לא מאפסים מכאן כניסה של בעל עסק (גם לא של מי שהיה בעל עסק בשבוע האחרון) — "
                "רק דרך התמיכה הטכנית")


# מנהל 704 (מבקר 457 🔴 RRRRRRRR): הכיוון ההפוך של 703 — איפוס עובד/ת ⇒ קידום לבעלים = «בעלים-בובה» שהמאפס
# מחזיק את הסיסמה + ה-TOTP שלו. מהמסך לא מקדמים לבעלים מי שהכניסה שלו/ה אופסה ב-OWNER_RESET_DAYS הימים האחרונים.
_RESET_PROMOTE = ("הכניסה של העובד/ת אופסה בשבוע האחרון — קידום לבעל עסק רק אחרי שבוע מהאיפוס, "
                  "או דרך התמיכה הטכנית")


def _audit_rows(db: DB, actions: tuple[str, ...], since: datetime) -> list[tuple[str, str, dict]]:
    """שורות audit של פעולות צוות מאז `since`, מהישנה לחדשה: (actor, action, detail). שורה פגומה (תאריך / JSON /
    בלי `user` מספרי) מדולגת — רק השרת כותב ל-audit, ושורה כזו לא מזהה אף עובד/ת."""
    if db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'") is None:
        return []
    out = []
    for r in db.conn.execute("SELECT at, actor, action, detail FROM audit WHERE action IN "
                             "('team_credentials_reset','team_role_changed') ORDER BY id").fetchall():
        if r["action"] not in actions:
            continue
        try:
            at = datetime.fromisoformat(r["at"])
            d = json.loads(r["detail"] or "{}")
        except (TypeError, ValueError):
            continue
        if at < since or not isinstance(d, dict) or not isinstance(d.get("user"), int):
            continue
        out.append((r["actor"] or "", r["action"], d))
    return out


def team_made(db: DB, uid: int, since: datetime) -> set[int]:
    """מנהל 704 (RRRRRRRR): מי «נעשה» בידי uid מאז `since` — uid איפס לו/ה את הכניסה (מחזיק סיסמה + TOTP) או
    קידם אותו/ה לבעלים — **וכל מי שהם עשו בתורם** (שרשרת: A מאפס+מקדם את X, X מאפס+מקדם את Y). לפי ה-audit.
    נקודת שבת, לא מעבר יחיד: סדר השורות לא מציל שרשרת (הטעות לכיוון הבטוח — יותר «תלויים», לא פחות)."""
    rows = [(a, d["user"]) for a, act, d in _audit_rows(db, ("team_credentials_reset", "team_role_changed"), since)
            if act == "team_credentials_reset" or d.get("to") == "owner"]
    # מנהל 705 (מבקר 458 🔴 SSSSSSSS): הסיסמה «הזמנית» + ה-TOTP מאיפוס מהמסך נשארים בידי המאפס כל עוד לא הונפקו
    # פרטים חדשים — הקשר «מחזיק/ה את פרטי הכניסה» (users.creds_by) **לא מתיישן** עם `since`.
    rows += held_creds(db)
    made: set[int] = set()
    frontier = {uid}
    while frontier:
        nxt = {t for a, t in rows if t != uid and t not in made
               and any(a == f"user:{f}" for f in frontier)}
        made |= nxt
        frontier = nxt
    return made


def held_creds(db: DB) -> list[tuple[str, int]]:
    """מנהל 705 (SSSSSSSS): (מי הנפיק, למי) לכל עובד/ת שפרטי הכניסה **הנוכחיים** שלו/ה הונפקו בידי אדם אחר
    (איפוס מהמסך). אין מסלול שבו העובד/ת מחליף/ה אותם בלי שהמנפיק יכול היה לעשות זאת בשמו/ה, ולכן הקשר נשאר עד
    איפוס דרך התמיכה (CLI) — או עובר למאפס הבא. DB בלי הטבלה / העמודה ⇒ ריק."""
    if "creds_by" not in {r[1] for r in db.conn.execute("PRAGMA table_info(users)")}:
        return []
    return [(r["creds_by"], r["id"]) for r in
            db.conn.execute("SELECT id, creds_by FROM users WHERE creds_by IS NOT NULL").fetchall()]


def hash_pw(pw: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"s1${salt.hex()}${h.hex()}"


def check_pw(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got.hex(), h)
    except ValueError:
        return False


def _lock_key(email: str) -> str:
    """מפתח טבלת הנעילות: גיבוב של המייל, לא המייל עצמו — הטבלה נספרת גם למיילים שאינם קיימים
    (כדי שהנעילה לא תגלה קיום חשבון), ולכן לא שומרים בה מיילים שהוקלדו בטעות או ע״י תוקף."""
    return "h:" + hashlib.sha256(email.strip().lower().encode()).hexdigest()[:32]


def _totp_ctx(email: str) -> str:
    return f"user:{email}:totp"


_PW_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"   # בלי l/1/o/0/i — מוקרא בטלפון או מועתק מהמסך


def temp_password() -> str:
    """סיסמה זמנית לאיפוס כניסה: 15 תווים בשלוש קבוצות (≈73 ביט), קריאה בלי בלבול אותיות."""
    return "-".join("".join(secrets.choice(_PW_ALPHABET) for _ in range(5)) for _ in range(3))


class Users:
    def __init__(self, db: DB, clock, box: SecretBox | None = None):
        self.db, self.clock = db, clock
        # critic סבב 7: ההערה הבטיחה «מוצפן ב-SecretBox כשיש מפתח», אבל הסוד נשמר גלוי תמיד.
        # דליפת DB = הגורם השני של כל העובדים. עכשיו: יש מפתח ⇒ AES-GCM עם הקשר פר-משתמש.
        self.box = box if box is not None else (
            SecretBox.from_env() if os.environ.get(ENV_VAR) else None)
        with db.lock:
            db.conn.executescript(SCHEMA)
            # critic סבב 179: תפקיד בעלים לעובד מחובר. בבטא (REQUIRE_USER_LOGIN=1) הטוקן המשותף סגור, ולכן
            # פעולות «בעל העסק בלבד» (שחרור עצירת שחזור) חייבות תפקיד ולא את המחרוזת "owner".
            cols = {r[1] for r in db.conn.execute("PRAGMA table_info(users)")}
            migrated = "role" not in cols
            if migrated:
                db.conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'staff'")
            # מנהל 705 (מבקר 458 🔴 SSSSSSSS): מי מחזיק את פרטי הכניסה הנוכחיים — השחקן של האיפוס האחרון
            # מהמסך (NULL = העובד/ת עצמו/ה: הקמה או איפוס דרך ה-CLI). DB קיים ⇒ מילוי מה-audit (האיפוס האחרון).
            if "creds_by" not in cols:
                db.conn.execute("ALTER TABLE users ADD COLUMN creds_by TEXT")
                self._backfill_creds_by()
            db.conn.commit()
        # critic סבב 180: הבוטסטרפ רץ בכל עלייה ⇒ השבתת הבעלים ⇒ העובד הוותיק קודם לבעלים **בשקט** בעלייה הבאה.
        # עכשיו רק במיגרציה עצמה (העמודה נוספה עכשיו), ומתועד ביומן.
        if migrated:
            self._bootstrap_owner()

    def _backfill_creds_by(self) -> None:
        """מיגרציה (705): האיפוס האחרון של כל עובד/ת לפי ה-audit — אם נעשה מהמסך, המאפס עדיין מחזיק את הפרטים.
        בתוך הנעילה של __init__, בלי commit (הקורא עושה)."""
        c = self.db.conn
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone() is None:
            return
        last: dict[int, str] = {}
        for r in c.execute("SELECT actor, detail FROM audit WHERE action='team_credentials_reset' "
                           "ORDER BY id").fetchall():
            try:
                d = json.loads(r["detail"] or "{}")
            except (TypeError, ValueError):
                continue
            if isinstance(d, dict) and isinstance(d.get("user"), int):
                last[d["user"]] = r["actor"] or ""
        for uid, actor in last.items():
            if actor.startswith("user:"):
                c.execute("UPDATE users SET creds_by=? WHERE id=?", (actor, uid))

    def _bootstrap_owner(self) -> None:
        """DB קיים בלי בעלים פעיל (נוצר לפני 179) ⇒ העובד הוותיק הפעיל (id נמוך) הוא בעל העסק — אותו כלל
        כמו ב-create: מי שהקים את המערכת ראשון. שינוי: `python -m app.users role <email> owner|staff`."""
        if self.db.one("SELECT 1 FROM users WHERE role='owner' AND active=1") is None:
            first = self.db.one("SELECT id FROM users WHERE active=1 ORDER BY id LIMIT 1")
            if first is not None:
                self.db.x("UPDATE users SET role='owner' WHERE id=?", (first["id"],))
                self._audit("system", "owner_bootstrap", {"user": first["id"]})

    def _audit(self, actor: str, action: str, detail: dict) -> None:
        """יומן ה-audit של השירות (אותו DB). פסאודונים בלבד — user:<id>, לא מייל (critic סבב 10).
        DB בלי טבלת audit (כלי CLI על קובץ ריק) ⇒ מדלגים, לא נכשלים."""
        if self.db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'") is None:
            return
        self.db.x("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                  (self._now().astimezone(TZ).isoformat(timespec="seconds"), actor, action,
                   json.dumps(detail, ensure_ascii=False)))

    def _now(self) -> datetime:
        return self.clock()

    def _revoke(self, kind: str, email: str, actor: str, uid: int) -> None:
        """מבקר 288א: שלילת הרשאה נרשמת גם ביומן השלילות מחוץ ל-DB — שחזור גיבוי לא מחזיר אותה. כשל כתיבה לא
        מבטל את השלילה ב-DB (כבר בוצעה) — רק audit."""
        st = restore_guard.revoke(kind, restore_guard.user_key(email),
                                  at=self._now().astimezone(TZ).isoformat(timespec="seconds"))
        if st == "failed":
            self._audit(actor, "revocation_ledger_failed", {"user": uid, "kind": kind})

    def count(self) -> int:
        return self.db.one("SELECT COUNT(*) c FROM users")["c"]

    def create(self, email: str, name: str, password: str, role: str | None = None) -> dict:
        """מחזיר את סוד ה-TOTP וה-URI פעם אחת (להקמה באפליקציית אימות).
        role: 'owner'/'staff'; None ⇒ המשתמש הראשון (כשאין בעלים פעיל) הוא בעל העסק, כל השאר עובדים."""
        email = email.strip().lower()
        if role is not None and role not in ROLES:
            raise ValueError(f"תפקיד: {' / '.join(ROLES)}")
        if "@" not in email or len(password) < MIN_PW:
            raise ValueError(f"מייל תקין וסיסמה של {MIN_PW}+ תווים")
        if self.box is None and os.environ.get("REQUIRE_USER_LOGIN") == "1":
            raise ValueError(f"בטא אמיתית: אין יצירת משתמש בלי מפתח הצפנה ({ENV_VAR})")
        sec = totp.new_secret()
        stored = self.box.encrypt(sec, context=_totp_ctx(email)) if self.box else sec
        if role is None:
            role = "staff" if self.db.one("SELECT 1 FROM users WHERE role='owner' AND active=1") else "owner"
        try:
            self.db.x("INSERT INTO users(email,name,pw_hash,totp_secret,created_at,role) VALUES(?,?,?,?,?,?)",
                      (email, name.strip()[:80], hash_pw(password), stored, self._now().isoformat(), role))
        except Exception as e:  # UNIQUE
            raise ValueError("משתמש כבר קיים") from e
        return {"email": email, "role": role, "totp_secret": sec, "otpauth": totp.otpauth_uri(sec, email)}

    def set_role(self, email: str, role: str, actor: str = "cli") -> None:
        if role not in ROLES:
            raise ValueError(f"תפקיד: {' / '.join(ROLES)}")
        email = email.strip().lower()
        u = self.db.one("SELECT id, role, active FROM users WHERE email=?", (email,))
        if u is None:
            raise KeyError(email)
        if role == "owner" and not u["active"]:
            # מנהל 588 (תקיפה עצמית של 587): גם ב-CLI, לא רק ב-set_role_id — בעלים מושבת לא משחרר כלום
            raise ValueError(_INACTIVE_OWNER)
        if role == "staff" and u["role"] == "owner" and self.db.one(
                "SELECT COUNT(*) c FROM users WHERE role='owner' AND active=1 AND id<>?", (u["id"],))["c"] == 0:
            # בלי בעלים פעיל אף אחד לא משחרר עצירת שחזור (critic 179) — לא מורידים את האחרון
            raise ValueError("זה בעל העסק הפעיל היחיד — קודם מנו בעלים אחר")
        # מנהל 587 (מבקר 378 🟠 WWWW): הבדיקה למעלה היא מסלול מהיר בלבד. שתי הורדות-בעלים מקבילות עברו שתיהן את
        # ה-COUNT ⇒ אפס בעלים פעילים. התנאי עצמו בתוך ה-UPDATE (אטומי ב-SQLite) ⇒ השנייה לא נכתבת.
        # מנהל 588: והמרוץ ההפוך — קידום לבעלים כשבמקביל אותו/ה עובד/ת מושבת/ת (הבדיקה ב-set_role_id קראה
        # «פעיל/ה») ⇒ «בעלים מושבת/ת» ברשימה, בניגוד לחוזה. התנאי active=1 בתוך אותו UPDATE.
        if not self.db.update("UPDATE users SET role=? WHERE id=? AND NOT (? = 'owner' AND active<>1) "
                              "AND NOT (? = 'staff' AND role='owner' AND "
                              "NOT EXISTS (SELECT 1 FROM users o WHERE o.role='owner' AND o.active=1 "
                              "AND o.id<>users.id))", (role, u["id"], role, role)):
            if role == "owner":
                raise ValueError(_INACTIVE_OWNER)
            raise ValueError("זה בעל העסק הפעיל היחיד — קודם מנו בעלים אחר")
        if u["role"] != role:   # critic 180: audit לכל שינוי תפקיד, גם מ-CLI
            self._audit(actor, "team_role_changed", {"user": u["id"], "from": u["role"], "to": role})
            self._revoke("user_demote" if u["role"] == "owner" else "user_promote", email, actor, u["id"])

    # ---------- מסך «צוות ותפקידים» (מנהל 328): בעל העסק מנהל תפקידים בלי CLI ----------
    def listing(self) -> list[dict]:
        """כל העובדים למסך הצוות (בעל העסק בלבד — נאכף ב-/team). בלי סיסמה/TOTP/נעילות."""
        rows = self.db.conn.execute(
            "SELECT id, name, email, role, active, created_at FROM users "
            "ORDER BY active DESC, role='owner' DESC, id").fetchall()
        return [{"id": r["id"], "name": r["name"], "email": r["email"], "role": r["role"],
                 "active": bool(r["active"]), "created_at": r["created_at"]} for r in rows]

    def _by_id(self, uid: int):
        u = self.db.one("SELECT id, email, name, role, active FROM users WHERE id=?", (uid,))
        if u is None:
            raise KeyError(uid)
        return u

    def _last_active_owner(self, u) -> bool:
        return u["role"] == "owner" and bool(u["active"]) and self.db.one(
            "SELECT COUNT(*) c FROM users WHERE role='owner' AND active=1 AND id<>?", (u["id"],))["c"] == 0

    def set_role_id(self, uid: int, role: str, actor: str = "cli") -> dict:
        """מחזיר {name, from, to}. עובד מושבת לא מקודם (בעלים מושבת לא משחרר כלום)."""
        u = self._by_id(uid)
        if role == "owner" and not u["active"]:
            raise ValueError(_INACTIVE_OWNER)
        # מנהל 704 (מבקר 457 🔴 RRRRRRRR): איפוס עובד/ת ⇒ קידום לבעלים ⇒ כניסה בשמו/ה = בעלים-בובה. מהמסך (כל שחקן
        # שאינו ה-CLI על השרת) לא מקדמים מי שאופס/ה לאחרונה. ה-CLI (set_role) לא שונה — מסלול התמיכה.
        if role == "owner" and u["role"] != "owner" and actor != "cli" and self._creds_reset_recently(u["id"]):
            raise ValueError(_RESET_PROMOTE)
        self.set_role(u["email"], role, actor=actor)
        return {"name": u["name"], "from": u["role"], "to": role}

    def _creds_reset_recently(self, uid: int) -> bool:
        """איפוס כניסה (מהמסך או מה-CLI) ב-OWNER_RESET_DAYS הימים האחרונים — לפי ה-audit."""
        since = self._now() - timedelta(days=OWNER_RESET_DAYS)
        return any(d["user"] == uid for _, _, d in _audit_rows(self.db, ("team_credentials_reset",), since))

    def deactivate_id(self, uid: int, actor: str | None = None) -> dict:
        """השבתה מהמסך: לא את עצמכם (נעילה עצמית), ולא את בעל העסק הפעיל האחרון (אף אחד לא ישחרר עצירה)."""
        u = self._by_id(uid)
        if actor == f"user:{u['id']}":
            raise ValueError("לא משביתים את עצמכם — בקשו מבעלים אחר")
        self.deactivate(u["email"], actor=actor or "cli")
        return {"name": u["name"], "was_active": bool(u["active"])}

    def reactivate_id(self, uid: int, actor: str = "cli") -> dict:
        """מנהל 329 (פתוח מ-328): הפעלה-מחדש של עובד מושבת מהמסך, לא רק CLI. חוזר **תמיד כעובד** — גם מי שהיה
        בעל העסק לפני ההשבתה (קידום = פעולה נפרדת ומתועדת, לא תופעת-לוואי). נעילות-כניסה **לא** מתאפסות
        (אמצעי-אבטחה נפרד); הסיסמה וה-TOTP נשמרים (אותו אדם). audit בפסאודונים."""
        u = self._by_id(uid)
        if u["active"]:
            return {"name": u["name"], "was_active": True}
        # מנהל 589 (מבקר 379 🟡 XXXX): הקריאה «מושבת/ת» למעלה ישנה — בינתיים (לשונית שנייה / בקשה איטית)
        # אותו/ה אדם הופעל/ה, קודם/ה לבעלים והבעלים הקודם ירד ⇒ כתיבה לא-מותנית החזירה ל-staff ⇒ 0 בעלים.
        # התנאי active=0 בתוך אותו UPDATE (אטומי): אם כבר פעיל/ה — לא נוגעים בתפקיד, בלי audit/ביטול כפול.
        if not self.db.update("UPDATE users SET active=1, role='staff' WHERE id=? AND active=0", (u["id"],)):
            return {"name": u["name"], "was_active": True}
        self._audit(actor, "team_reactivated", {"user": u["id"], "role": "staff"})
        if u["role"] == "owner":
            # מבקר 555 EEEEEEEEEEEE 🔴: בעלים לשעבר חוזר/ת **כעובד/ת** — זו הורדה בפועל. בלי `user_demote` ביומן,
            # שחזור גיבוי מלפני ההשבתה החזיר את B כבעלים פעיל/ה (יכול/ה לשחרר עצירת שחזור), בלי שום סימן.
            self._revoke("user_demote", u["email"], actor, u["id"])
        self._revoke("user_on", u["email"], actor, u["id"])
        return {"name": u["name"], "was_active": False}

    def reset_credentials(self, email: str, password: str, actor: str = "cli",
                          only_role: str | None = None) -> dict:
        """מבקר 382 · ZZZZ: מסלול שחזור — עובד/ת (כולל בעל העסק היחיד) ששכח/ה סיסמה או איבד/ה את הטלפון עם
        אפליקציית האימות היה/ייתה נעול/ה לתמיד (רק create/role/reactivate/deactivate; create על מייל קיים נכשל).
        כאן, מה-CLI על השרת בלבד (מי שיש לו גישה לשרת כבר שולט ב-DB — לא נפתח ערוץ חדש מהרשת): סיסמה חדשה +
        סוד TOTP חדש (הישן — אולי בטלפון שנגנב — מת), totp_last=0, מחיקת כל הסשנים, ניקוי נעילות-הכניסה
        (החשבון והמייל מכל IP), audit בפסאודונים, ויומן השלילות (שחזור גיבוי ישן לא מחייה את הפרטים הישנים).
        לא משנה תפקיד ולא מפעיל-מחדש עובד/ת מושבת/ת (פעולות נפרדות ומתועדות). מחזיר את הסוד החדש פעם אחת."""
        email = email.strip().lower()
        if len(password) < MIN_PW:
            raise ValueError(f"סיסמה של {MIN_PW}+ תווים")
        if self.box is None and os.environ.get("REQUIRE_USER_LOGIN") == "1":
            raise ValueError(f"בטא אמיתית: אין הנפקת סוד בלי מפתח הצפנה ({ENV_VAR})")
        u = self.db.one("SELECT id, role, active FROM users WHERE email=?", (email,))
        if u is None:
            raise KeyError(email)
        sec = totp.new_secret()
        stored = self.box.encrypt(sec, context=_totp_ctx(email)) if self.box else sec
        pw = hash_pw(password)
        # מנהל 705 (SSSSSSSS): מי שאיפס מהמסך רואה את הסיסמה + הסוד ⇒ נרשם כמחזיק (באותו UPDATE). ה-CLI על
        # השרת (התמיכה מוסרת לעובד/ת עצמו/ה) ⇒ NULL — זה המסלול שמנתק את הקשר.
        holder = actor if actor.startswith("user:") and actor != f"user:{u['id']}" else None
        with self.db.batch():
            # מנהל 703 (QQQQQQQQ): only_role — התנאי בתוך ה-UPDATE (אטומי): קידום לבעלים בין הבדיקה ב-
            # reset_credentials_id לכתיבה לא מאפס בעל עסק מהרשת.
            if not self.db.update(
                    "UPDATE users SET pw_hash=?, totp_secret=?, totp_last=0, fails=0, locked_until=NULL, "
                    "creds_by=? WHERE id=? AND (? IS NULL OR role=?)",
                    (pw, stored, holder, u["id"], only_role, only_role)):
                raise ValueError(_OWNER_RESET)
            self.db.x("DELETE FROM sessions WHERE user_id=?", (u["id"],))
            self.db.x("DELETE FROM login_locks WHERE email=?", (_lock_key(email),))
        self._audit(actor, "team_credentials_reset", {"user": u["id"]})
        st = restore_guard.revoke("user_creds", restore_guard.user_key(email),
                                  at=self._now().astimezone(TZ).isoformat(timespec="seconds"),
                                  fp=restore_guard.creds_fp(pw, stored))
        if st == "failed":
            self._audit(actor, "revocation_ledger_failed", {"user": u["id"], "kind": "user_creds"})
        return {"email": email, "role": u["role"], "active": bool(u["active"]), "totp_secret": sec,
                "otpauth": totp.otpauth_uri(sec, email)}

    def reset_credentials_id(self, uid: int, actor: str) -> dict:
        """גבי עיצוב (Grok 8.12, המשך מבקר 382): «איפוס כניסה» ממסך הצוות — בעל העסק לעובד/ת **אחר/ת** פעיל/ה.
        סיסמה זמנית אקראית (לא הקלדה של בעל העסק — שלא תהיה «123456789a» משותפת) + סוד TOTP חדש, דרך
        reset_credentials (אותם סשנים/נעילות/audit/יומן שלילות). לא את עצמכם (מי שמחובר לא צריך שחזור — וסשן גנוב
        של בעלים לא «מאפס» אותו לעצמו בלי עד), ולא מושבת/ת (קודם הפעלה מחדש — פעולה נפרדת ומתועדת)."""
        u = self._by_id(uid)
        if actor == f"user:{u['id']}":
            raise ValueError("לא מאפסים את עצמכם מכאן — בקשו מבעלים אחר, או דרך התמיכה הטכנית")
        if not u["active"]:
            raise ValueError("העובד מושבת — קודם הפעלה מחדש, ואז איפוס כניסה")
        # מנהל 703 (מבקר 456 🔴 QQQQQQQQ): בעלים ⇒ בעלים מהרשת = השתלטות. סשן גנוב של בעלים איפס את **העד**
        # (הבעלים השני), קיבל את הסיסמה + ה-TOTP שלו, נעל אותו בחוץ וסגר בשמו את ההתראה הרגישה. מהמסך מאפסים
        # רק עובד/ת; בעל עסק — דרך ה-CLI על השרת (reset_credentials), כמו לפני «איפוס כניסה». והעקיפה: הורדה
        # לעובד (או השבתה + הפעלה מחדש, שמחזירה כעובד) ⇒ איפוס ⇒ קידום חזרה — מי שהיה בעלים ב-OWNER_RESET_DAYS
        # הימים האחרונים חסום גם הוא (עד אז הבעלים האמיתיים כבר ראו את ההתראה על ההורדה, שהמוריד לא סוגר).
        if u["role"] == "owner" or self._was_owner_recently(u["id"]):
            raise ValueError(_OWNER_RESET)
        pw = temp_password()
        out = self.reset_credentials(u["email"], pw, actor=actor, only_role="staff")
        return {**out, "name": u["name"], "password": pw}

    def _was_owner_recently(self, uid: int) -> bool:
        """הורדה מבעלים, או השבתה של בעלים (חוזר כעובד), ב-OWNER_RESET_DAYS הימים האחרונים — לפי ה-audit.
        שורת השבתה ישנה בלי תפקיד ⇒ נחשבת בעלים (הטעות לכיוון הבטוח: איפוס דרך ה-CLI)."""
        if self.db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'") is None:
            return False
        since = self._now() - timedelta(days=OWNER_RESET_DAYS)
        rows = self.db.conn.execute(
            "SELECT at, action, detail FROM audit WHERE action IN ('team_role_changed','team_deactivated') "
            "ORDER BY id DESC").fetchall()
        for r in rows:
            try:
                at = datetime.fromisoformat(r["at"])
                d = json.loads(r["detail"] or "{}")
            except (TypeError, ValueError):
                continue
            if at < since:
                break
            if not isinstance(d, dict) or d.get("user") != uid:
                continue
            if r["action"] == "team_role_changed" and d.get("from") == "owner":
                return True
            if r["action"] == "team_deactivated" and d.get("role", "owner") == "owner":
                return True
        return False

    def is_owner(self, token: str) -> bool:
        """סשן תקף של עובד פעיל בתפקיד בעלים."""
        if self.actor(token) is None:
            return False
        r = self.db.one("SELECT u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?",
                        (token_hash(token),))
        return r is not None and r["role"] == "owner"

    def login(self, email: str, password: str, code: str, ip: str = "") -> str | None:
        """טוקן סשן, או None. הודעת כשל אחת לכל סיבה (בלי חשיפת קיום משתמש).
        critic סבב 16 (פתוח מסבב 7): הנעילה הייתה לכל החשבון, ולכן 5 ניסיונות של תוקף מכל מקום
        נעלו את העובדת (DoS). עכשיו: נעילה לפי (חשבון, IP) אחרי 5, ולחשבון כולו רק אחרי 50."""
        email = email.strip().lower()
        u = self.db.one("SELECT * FROM users WHERE email=?", (email,))
        now = self._now()
        # שער 6 (מסך התחברות): הנעילה לפי (מייל, IP) נבדקת ונספרת **לפני** בדיקת קיום המשתמש, גם
        # למייל שאינו קיים. כך הממשק יכול לומר «ננעל זמנית» (429) בלי שהנעילה תגלה אם החשבון קיים.
        lk = _lock_key(email)
        ll = self.db.one("SELECT * FROM login_locks WHERE email=? AND ip=?", (lk, ip))
        if ll and ll["locked_until"] and datetime.fromisoformat(ll["locked_until"]) > now:
            return None
        if u is None:
            hash_pw(password)  # תזמון דומה
            self._fail_ip(lk, ip, ll, now)
            return None
        if u["locked_until"] and datetime.fromisoformat(u["locked_until"]) > now:
            return None
        ok = u["active"] and check_pw(password, u["pw_hash"])
        counter = totp.verify(self._secret(u), code, now.timestamp(),
                              last_counter=u["totp_last"]) if ok else None
        if counter is None:
            until = (now + timedelta(minutes=LOCK_MIN)).isoformat()
            # מנהל 591 (מבקר 381 YYYY): כשלון לא מנקה נעילה (ELSE locked_until) — ניסיון שעבר את בדיקת הנעילה
            # לפני שניסיון מקביל נעל מחק אותה (fails אופס ל-0 ⇒ ELSE NULL). נעילה שפגה נשארת כחותמת עבר (נבדק > now).
            # מנהל 590: מונה הכשלונות עולה בתוך ה-UPDATE (fails+1), לא מערך שנקרא קודם — שני ניסיונות
            # מקבילים שקראו fails=N כתבו שניהם N+1 ⇒ ניחוש מבוזר נספר חלקית והנעילה הגלובלית התעכבה.
            self.db.x("UPDATE users SET "
                      "fails=CASE WHEN fails+1>=? THEN 0 ELSE fails+1 END, "
                      "locked_until=CASE WHEN fails+1>=? THEN ? ELSE locked_until END WHERE id=?",
                      (MAX_FAILS_GLOBAL, MAX_FAILS_GLOBAL, until, u["id"]))
            self._fail_ip(lk, ip, ll, now)
            return None
        # מנהל 590: קוד TOTP חד-פעמי גם במקביל. שתי התחברויות עם אותו קוד קראו שתיהן totp_last ישן,
        # עברו verify ושתיהן קיבלו סשן (שימוש חוזר בקוד). ה-UPDATE מותנה `totp_last < counter` —
        # רק הראשונה כותבת; השנייה (0 שורות) נכשלת כמו קוד שכבר נוצל.
        if not self.db.update("UPDATE users SET fails=0, locked_until=NULL, totp_last=? "
                              "WHERE id=? AND totp_last<? AND active=1", (counter, u["id"], counter)):
            self._fail_ip(lk, ip, ll, now)
            return None
        tok = secrets.token_urlsafe(32)
        self.db.x("DELETE FROM login_locks WHERE email=? AND ip=?", (lk, ip))
        self.db.x("INSERT INTO sessions VALUES(?,?,?)",
                  (token_hash(tok), u["id"], (now + timedelta(hours=SESSION_HOURS)).isoformat()))
        self.purge_expired_sessions()
        self._mark_fresh(tok, now)   # מנהל 706: כניסה = הוכחה טרייה של סיסמה + קוד
        return tok

    # ---------- מנהל 706: אישור-מחדש (סיסמה + קוד) לפעולות צוות רגישות ----------
    def _mark_fresh(self, token: str, now: datetime) -> None:
        """חלון REAUTH_MIN לסשן הזה. `until` כשניות epoch ⇒ השוואה ב-SQL בלי תלות באזור זמן. שורות שפגו / של סשן
        שכבר לא קיים (logout, השבתה, איפוס, שחזור) נמחקות כאן — הטבלה לא צוברת גיבובי טוקנים."""
        ts = now.timestamp()
        with self.db.batch():
            self.db.x("DELETE FROM session_fresh WHERE until<=? OR token_hash NOT IN "
                      "(SELECT token_hash FROM sessions)", (ts,))
            self.db.x("INSERT OR REPLACE INTO session_fresh(token_hash, until) VALUES(?,?)",
                      (token_hash(token), ts + REAUTH_MIN * 60))

    def fresh(self, token: str) -> bool:
        """הסשן תקף (עובד פעיל, לא פג) **וגם** הוכיח סיסמה + קוד ב-REAUTH_MIN הדקות האחרונות."""
        if self.actor(token) is None:
            return False
        r = self.db.one("SELECT until FROM session_fresh WHERE token_hash=?", (token_hash(token),))
        try:
            return r is not None and float(r["until"]) > self._now().timestamp()
        except (TypeError, ValueError):   # ערך פגום (DB שנערך ידנית) ⇒ לא טרי
            return False

    def reauth(self, token: str, password: str, code: str, ip: str = "") -> bool:
        """סיסמה + קוד אימות של **בעל/ת הסשן** ⇒ חלון טרי חדש. אותם מונים ונעילות כמו login (כשל כאן נספר לנעילת
        (חשבון, IP) ולנעילה הגלובלית; נעילה פעילה ⇒ False גם עם פרטים נכונים), וקוד TOTP חד-פעמי (totp_last).
        לא יוצר סשן ולא מאריך את תוקף הקיים. סשן לא תקף ⇒ False."""
        if self.actor(token) is None:
            return False
        u = self.db.one("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?",
                        (token_hash(token),))
        if u is None:
            return False
        now = self._now()
        lk = _lock_key(u["email"])
        ll = self.db.one("SELECT * FROM login_locks WHERE email=? AND ip=?", (lk, ip))
        if ll and ll["locked_until"] and datetime.fromisoformat(ll["locked_until"]) > now:
            return False
        if u["locked_until"] and datetime.fromisoformat(u["locked_until"]) > now:
            return False
        ok = u["active"] and check_pw(password, u["pw_hash"])
        counter = totp.verify(self._secret(u), code, now.timestamp(),
                              last_counter=u["totp_last"]) if ok else None
        if counter is None:
            until = (now + timedelta(minutes=LOCK_MIN)).isoformat()
            self.db.x("UPDATE users SET "
                      "fails=CASE WHEN fails+1>=? THEN 0 ELSE fails+1 END, "
                      "locked_until=CASE WHEN fails+1>=? THEN ? ELSE locked_until END WHERE id=?",
                      (MAX_FAILS_GLOBAL, MAX_FAILS_GLOBAL, until, u["id"]))
            self._fail_ip(lk, ip, ll, now)
            return False
        if not self.db.update("UPDATE users SET fails=0, locked_until=NULL, totp_last=? "
                              "WHERE id=? AND totp_last<? AND active=1", (counter, u["id"], counter)):
            self._fail_ip(lk, ip, ll, now)
            return False
        self.db.x("DELETE FROM login_locks WHERE email=? AND ip=?", (lk, ip))
        if self.actor(token) is None:   # הסשן נמחק בינתיים (השבתה / איפוס במקביל) ⇒ אין מה לרענן
            return False
        self._mark_fresh(token, now)
        return True

    def purge_expired_sessions(self) -> int:
        """מנהל 595 (ביקורת 384): סשן שפג לא נמחק מעולם — רק logout/השבתה מחקו. השורות (גיבוב הטוקן) הצטברו
        לנצח ונסעו בכל גיבוי. כאן: כל כניסה מוחקת את מה שפג. ההשוואה ב-Python (fromisoformat) ולא כמחרוזת
        ב-SQL — חותמות עם היסטי אזור-זמן שונים (שעון קיץ/חורף) לא ממוינות נכון לקסיקוגרפית. שורה פגומה ⇒
        נשארת (actor() ממילא דוחה אותה)."""
        now = self._now()
        dead = []
        for r in self.db.q("SELECT token_hash, expires_at FROM sessions"):
            try:
                if datetime.fromisoformat(r["expires_at"]) <= now:
                    dead.append(r["token_hash"])
            except (TypeError, ValueError):
                continue
        if dead:
            with self.db.batch():
                for h in dead:
                    self.db.x("DELETE FROM sessions WHERE token_hash=?", (h,))
        return len(dead)

    def _fail_ip(self, lk: str, ip: str, ll, now: datetime) -> None:
        # מנהל 590: ההגדלה בתוך ה-UPSERT (login_locks.fails+1), לא מ-`ll` שנקרא בתחילת login —
        # כשלונות מקבילים מאותו IP נספרים כולם. (`ll` נשאר בחתימה לתאימות; לא נקרא).
        until = (now + timedelta(minutes=LOCK_MIN)).isoformat()
        first_lock = until if MAX_FAILS <= 1 else None
        self.db.x("INSERT INTO login_locks(email,ip,fails,locked_until) VALUES(?,?,?,?) "
                  "ON CONFLICT(email,ip) DO UPDATE SET "
                  "fails=CASE WHEN login_locks.fails+1>=? THEN 0 ELSE login_locks.fails+1 END, "
                  "locked_until=CASE WHEN login_locks.fails+1>=? THEN ? ELSE login_locks.locked_until END",
                  (lk, ip, 0 if first_lock else 1, first_lock, MAX_FAILS, MAX_FAILS, until))

    def ip_locked_for(self, email: str, ip: str) -> int:
        """שניות עד שחרור נעילת (מייל, IP), או 0. לא מגלה קיום חשבון: נספר גם למייל שאינו קיים.
        הנעילה הגלובלית (MAX_FAILS_GLOBAL, רק לחשבון קיים) לא נחשפת כאן — היא נשארת 401 כללי."""
        ll = self.db.one("SELECT locked_until FROM login_locks WHERE email=? AND ip=?",
                         (_lock_key(email), ip))
        if not ll or not ll["locked_until"]:
            return 0
        left = (datetime.fromisoformat(ll["locked_until"]) - self._now()).total_seconds()
        return max(0, int(left) + 1) if left > 0 else 0

    def reauth_locked_for(self, token: str, ip: str) -> int:
        """שניות עד שחרור נעילת (חשבון, IP) של בעל/ת הסשן, או 0 — ל-429 של POST /auth/reauth."""
        r = self.db.one("SELECT u.email FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?",
                        (token_hash(token),))
        return self.ip_locked_for(r["email"], ip) if r else 0

    def whoami(self, token: str) -> dict | None:
        """לממשק בלבד (לא ליומנים): השחקן + שם התצוגה של העובד המחובר."""
        actor = self.actor(token)
        if actor is None:
            return None
        r = self.db.one("SELECT u.name, u.role FROM sessions s JOIN users u ON u.id=s.user_id "
                        "WHERE s.token_hash=?", (token_hash(token),))
        return {"actor": actor, "kind": "user", "name": r["name"] if r else "",
                "owner": bool(r and r["role"] == "owner")}

    def _secret(self, u) -> str:
        stored = u["totp_secret"]
        if stored.startswith(VERSION + "."):
            if self.box is None:
                raise ValueError("סוד TOTP מוצפן אבל אין מפתח — נכשל סגור")
            return self.box.decrypt(stored, context=_totp_ctx(u["email"])).reveal()
        return stored   # דמו/מורשת בלי מפתח

    def actor(self, token: str) -> str | None:
        """שם השחקן ביומנים: «user:<id>» ולא המייל. critic סבב 10: audit ו-access_log הם הוספה-בלבד,
        ולכן מייל של עובד שנכתב בהם נשאר לנצח, גם אחרי מחיקת העסק (app.wipe). המיפוי id ⇒ מייל
        קיים רק בטבלת users, שנמחקת. אחרי מחיקה היומן נשאר ראיה, אבל בלי זהות."""
        r = self.db.one("SELECT u.id, u.email, u.active, s.expires_at FROM sessions s "
                        "JOIN users u ON u.id=s.user_id WHERE s.token_hash=?", (token_hash(token),))
        if r is None or not r["active"]:
            return None
        try:   # מנהל 599: expires_at פגום (DB שנערך ידנית) ⇒ לא מחובר, לא ValueError ⇒ 500 בכל בקשה
            if datetime.fromisoformat(r["expires_at"]) <= self._now():
                return None
        except (ValueError, TypeError):
            return None
        return f"user:{r['id']}"

    def logout(self, token: str) -> None:
        self.db.x("DELETE FROM session_fresh WHERE token_hash=?", (token_hash(token),))
        self.db.x("DELETE FROM sessions WHERE token_hash=?", (token_hash(token),))

    def deactivate(self, email: str, actor: str = "cli") -> None:
        """critic סבב 180: לא משביתים את בעל העסק הפעיל האחרון (כמו set_role) — אחרת אף אחד לא משחרר עצירת שחזור."""
        u = self.db.one("SELECT id, role, active FROM users WHERE email=?", (email.strip().lower(),))
        if u is not None and self._last_active_owner(u):
            raise ValueError("זה בעל העסק הפעיל היחיד — קודם מנו בעלים אחר")
        # מנהל 587 (WWWW): אותו מרוץ — שתי השבתות-בעלים מקבילות. התנאי בתוך ה-UPDATE ⇒ האחרון לא מושבת.
        if u is not None and not self.db.update(
                "UPDATE users SET active=0 WHERE id=? AND NOT (role='owner' AND active=1 AND NOT EXISTS "
                "(SELECT 1 FROM users o WHERE o.role='owner' AND o.active=1 AND o.id<>users.id))", (u["id"],)):
            raise ValueError("זה בעל העסק הפעיל היחיד — קודם מנו בעלים אחר")
        if u is not None and u["active"]:
            self._audit(actor, "team_deactivated", {"user": u["id"], "role": u["role"]})
        self.db.x("DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE email=?)",
                  (email.strip().lower(),))
        if u is not None:
            self._revoke("user_off", email, actor, u["id"])


if __name__ == "__main__":
    # python -m app.users <email> <name> [owner|staff]  (סיסמה מ-USER_PASSWORD) ⇒ מדפיס סוד TOTP פעם אחת
    # python -m app.users role <email> owner|staff       ⇒ שינוי תפקיד (critic 179)
    # python -m app.users reactivate <email>             ⇒ הפעלה-מחדש כעובד (מנהל 329)
    # python -m app.users reset <email>                  ⇒ סיסמה חדשה (USER_PASSWORD) + TOTP חדש (מבקר 382 ZZZZ)
    import sys
    from datetime import datetime

    from .config import load_settings
    from .policy import TZ

    _s = load_settings()
    _u = Users(DB(_s.db_path), lambda: datetime.now(TZ))
    if sys.argv[1] == "role":
        _u.set_role(sys.argv[2], sys.argv[3])
        print({"email": sys.argv[2].strip().lower(), "role": sys.argv[3]})
    elif sys.argv[1] == "reset":
        # מבקר 382 · ZZZZ: סיסמה חדשה (USER_PASSWORD) + סוד TOTP חדש — מודפס פעם אחת
        try:
            print(_u.reset_credentials(sys.argv[2], os.environ["USER_PASSWORD"]))
        except KeyError:
            raise SystemExit("אין משתמש כזה") from None
    elif sys.argv[1] == "reactivate":
        _row = _u.db.one("SELECT id FROM users WHERE email=?", (sys.argv[2].strip().lower(),))
        if _row is None:
            raise SystemExit("אין משתמש כזה")
        print(_u.reactivate_id(_row["id"]))
    else:
        print(_u.create(sys.argv[1], sys.argv[2], os.environ["USER_PASSWORD"],
                        sys.argv[3] if len(sys.argv) > 3 else None))
