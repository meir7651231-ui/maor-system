"""critic סבב 175 (🔴): שחזור גיבוי החזיר את ה-DB **כולו** למצב רגע הגיבוי — כולל ``suppressions`` ו-``opted_out``.
לקוח שביקש הסרה אחרי הגיבוי חזר להיות «לא מוסר» וקיבל SMS ומייל; אותו דבר למחיקה לפי בקשה (DSR) ולהתממה.

שתי שכבות:
  1. **יומן הסרות מחוץ ל-DB** (``OPTOUT_LEDGER``, append-only, 0600, **גיבובים בלבד** — כמו ``suppressions``):
     כל ``suppress()`` נרשם גם בו, וכל שחזור מחיל אותו מחדש על ה-DB המשוחזר (וגם ``opted_out`` ללקוחות שהכתובת
     שלהם ביומן). היומן לא נכלל בגיבוי ולכן שורד אותו.
  2. **עצירת שליחה אחרי שחזור** (``restore_hold``): DB משוחזר עולה עם שליחה ללקוחות עצורה + התראה בולטת לבעל
     העסק, עד שהוא מאשר (בתיעוד) שהחיל מחדש הסרות/מחיקות מאז הגיבוי. היומן מכסה הסרות; מחיקות DSR והתממה
     אינן ביומן (הוא לא מחזיק PII) — ולכן העצירה נשארת גם כשהיומן הוחל.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

from .jsonsafe import loads as _jloads

HOLD_INTENT = "restore_hold"
NOTE_MIN = 5

_SCHEMA = ("CREATE TABLE IF NOT EXISTS restore_hold (id INTEGER PRIMARY KEY, restored_at TEXT NOT NULL, "
           "source TEXT, ledger_applied INTEGER NOT NULL DEFAULT 0, released_at TEXT, released_by TEXT, note TEXT)")


# ---------- יומן ההסרות ----------
def _append_line(path: str | Path, row: dict) -> None:
    """שורת JSON אחת. O_APPEND (לא דורס), 0600, בלי ללכת אחרי symlink."""
    line = json.dumps(row, ensure_ascii=False) + "\n"
    fd = os.open(path, os.O_CREAT | os.O_APPEND | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        os.write(fd, line.encode())
        os.fsync(fd)
    finally:
        os.close(fd)


def ledger_append(path: str | Path, h: str, channel: str, reason: str, at: str) -> None:
    """שורת JSON אחת לכל הסרה. גיבוב בלבד — אין כתובת גלויה."""
    _append_line(path, {"hash": h, "channel": channel, "reason": reason, "at": at})


def _txt(v) -> str:
    """מנהל 607: reason/at בשורת יומן — רק מחרוזת נכנסת ל-DB. dict/list ⇒ sqlite InterfaceError שהפיל את
    `ledger_apply` (וכל השחזור); מספר ⇒ נשמר כמספר בעמודת טקסט. אחר ⇒ ריק (ברירת המחדל של העמודה)."""
    return v if isinstance(v, str) else ""


def _iso_valid(v) -> bool:
    """`at` הוא מחרוזת ISO תקינה (עם או בלי היסט) — לתצוגת התאריך בלבד."""
    if not (isinstance(v, str) and v):
        return False
    try:
        datetime.fromisoformat(v)
        return True
    except ValueError:
        return False


def _iso_at(v) -> str:
    """מנהל 611 (KKKKK של מבקר 396): `at` של שורת `inv_paid` נכתב ל-closed_at/owner_paid_at. dict/list ⇒ sqlite
    ProgrammingError שהפיל את כל השחזור; מספר/בוליאני/טקסט שאינו תאריך ⇒ closed_at='5' ⇒ הדשבורד נפל
    (fromisoformat). רק מחרוזת ISO תקינה נשמרת; אחרת — עכשיו (כמו `at` חסר).

    מנהל 741 (WWWWWWWWW של מבקר 487): התוצאה **תמיד עם היסט**, כמו `service._iso`. היה: `at` חסר / פגום ⇒
    `datetime.now()` נאיבי, ו-ISO נאיבי נשמר כמו שהוא ⇒ `beta_metrics` השווה מול sent_at עם היסט ⇒ TypeError.
    ISO נאיבי מפורש כשעון ישראל; ISO עם היסט נשמר ביט-זהה."""
    from .policy import TZ
    if isinstance(v, str) and v:
        try:
            dt = datetime.fromisoformat(v)
            if dt.utcoffset() is not None:
                return v
            return dt.replace(tzinfo=TZ).isoformat(timespec="seconds")
        except (ValueError, OverflowError):
            pass
    return datetime.now(TZ).isoformat(timespec="seconds")


def ledger_read(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            row = _jloads(line)   # מנהל 607: מקונן-עמוק ⇒ ValueError (לא RecursionError שמפיל את השחזור)
        except ValueError:
            continue   # שורה חלקית (כתיבה שנקטעה) — מדלגים; שאר היומן תקף
        if isinstance(row, dict) and isinstance(row.get("hash"), str) and row.get("channel") in ("sms", "email"):
            out.append(row)
    return out


def ledger_apply(conn, rows: list[dict]) -> int:
    """מחיל את היומן על DB (משוחזר): suppressions + opted_out ללקוח שהכתובת שלו ביומן. מחזיר כמה הסרות חדשות."""
    from .service import CollectService  # מאוחר: service מייבא את המודול הזה
    if not rows:
        return 0
    before = conn.execute("SELECT COUNT(*) FROM suppressions").fetchone()[0]
    conn.executemany("INSERT OR IGNORE INTO suppressions(hash,channel,reason,created_at) VALUES(?,?,?,?)",
                     [(r["hash"], r["channel"], _txt(r.get("reason")) or "ledger", _txt(r.get("at"))) for r in rows])
    hashes = {(r["channel"], r["hash"]) for r in rows}
    for cid, phone, email in conn.execute("SELECT id, phone, email FROM customers WHERE opted_out=0").fetchall():
        if (phone and ("sms", CollectService.addr_hash("sms", phone)) in hashes) or \
                (email and ("email", CollectService.addr_hash("email", email)) in hashes):
            conn.execute("UPDATE customers SET opted_out=1 WHERE id=?", (cid,))
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM suppressions").fetchone()[0] - before


# ---------- יומן השלילות (מבקר 288) ----------
# שחזור מחזיר את ה-DB כולו לרגע הגיבוי — גם **שלילות הרשאה** שנעשו אחריו: עובדת שהושבתה נכנסת שוב, בעלים שהורד
# חוזר לבעלים, סוד-מסירה שהוחלף (רוטציה = דליפה) מתקבל שוב, וטוקן זכאות שנלכד לפני ביטול המנוי מחזיר אותו ל-active.
# לכן כל שלילה נרשמת גם ביומן append-only **מחוץ ל-DB** (כמו OPTOUT_LEDGER; לא נכלל בגיבוי ושורד אותו):
#   user_off / user_on        השבתה / הפעלה-מחדש של משתמש (מפתח = גיבוב המייל)
#   user_demote / user_promote הורדה מבעלים / מינוי לבעלים
#   handoff_secret            סוד-מסירה שבוטל (רוטציה/ניתוק; מפתח = גיבוב הסוד — לא הסוד)
#   ent_iat                   iat של זכאות שבה השתנה המצב (מונוטוניות מחוץ ל-DB)
#   cust_hold                 מבקר 289: השהיה מגנה ללקוח (קטין/פטירה/חדלות/מחלוקת/הבטחה/עצירה משפטית) או שחרורה
#                             (מפתח = גיבוב מזהה הלקוח; שדות pause/disputed/legal — בלי הערה ובלי PII)
#   user_creds                מבקר 382 ZZZZ: איפוס סיסמה+TOTP — מפתח = גיבוב המייל; fp = טביעת הפרטים החדשים
#                             (גיבוב של הגיבוב/הצופן — לא סיסמה ולא סוד). שחזור עם פרטים שאינם תואמים ⇒ נפסלים
#   inv_paid                  מנהל 579 (מבקר 372 NNNN): «שולם» ידני (paid=True) או ביטולו (paid=False) — מפתח = גיבוב
#                             מזהה החשבונית; בלי סכום/מספר/PII
# בשחזור — השבתות/הורדות מוחלות מחדש; סודות וזכאויות נבדקים מול היומן בזמן ריצה (verify / ingest).
REVOCATION_ENV = "REVOCATION_LEDGER"
#   cust_wn_lift              מבקר 554 (DDDDDDDDDDDD): בעל העסק חידש לקוחה שהוסרה מ«מספר שגוי» של זר
#                             (מפתח = customer_key); בשחזור, הסרות wrong_number שקדמו לחידוש לא מסירות אותה שוב
_REV_KINDS = ("user_off", "user_on", "user_demote", "user_promote", "handoff_secret", "ent_iat", "cust_hold",
              "inv_paid", "user_creds", "cust_wn_lift")
CREDS_STALE = "!reset-required"   # pw_hash שאף סיסמה לא תואמת (check_pw ⇒ False) — חובה `python -m app.users reset`


def revocation_path(env=None) -> str | None:
    """``REVOCATION_LEDGER``; בלעדיו — ליד ``OPTOUT_LEDGER`` (``<optout>.revocations``), כדי שפריסה שכבר מגדירה את
    יומן ההסרות (חובה בנתונים אמיתיים) מקבלת גם את יומן השלילות בלי הגדרה נוספת. בלי שניהם ⇒ None."""
    e = os.environ if env is None else env
    p = (e.get(REVOCATION_ENV) or "").strip()
    if p:
        return p
    o = (e.get("OPTOUT_LEDGER") or "").strip()
    return f"{o}.revocations" if o else None


def user_key(email: str) -> str:
    return hashlib.sha256(f"user:{(email or '').strip().lower()}".encode()).hexdigest()


def customer_key(external_id: str | None, cid: int) -> str:
    """מזהה יציב בין גיבוי לשחזור: external_id (ממערכת החשבוניות), ובלעדיו המזהה הפנימי. גיבוב בלבד."""
    base = f"ext:{external_id}" if external_id else f"id:{cid}"
    return hashlib.sha256(f"cust:{base}".encode()).hexdigest()


def invoice_key(external_id: str | None, iid: int) -> str:
    """כמו customer_key — external_id (מהמקור) יציב בין גיבוי לשחזור; בלעדיו המזהה הפנימי. גיבוב בלבד."""
    base = f"ext:{external_id}" if external_id else f"id:{iid}"
    return hashlib.sha256(f"inv:{base}".encode()).hexdigest()


def creds_fp(pw_hash: str, totp_stored: str) -> str:
    """טביעת פרטי-כניסה ליומן השלילות: גיבוב של הערכים **השמורים** (גיבוב scrypt + סוד מוצפן/דמו) — לא הסיסמה."""
    return hashlib.sha256(f"creds:{pw_hash}|{totp_stored}".encode()).hexdigest()


def secret_key(secret: str) -> str:
    return hashlib.sha256(f"handoff:{secret}".encode()).hexdigest()


def revoke(kind: str, key: str, *, at: str, env=None, **extra) -> str:
    """רושם שלילה. מחזיר ``ok`` / ``off`` (אין יומן מוגדר) / ``failed`` (כשל כתיבה — השלילה ב-DB כבר בוצעה;
    הקורא רושם audit). גיבובים בלבד."""
    if kind not in _REV_KINDS:
        raise ValueError(kind)
    path = revocation_path(env)
    if not path:
        return "off"
    try:
        _append_line(path, {"kind": kind, "key": key, "at": at, **extra})
    except OSError:
        return "failed"
    return "ok"


def revocation_missing(env=None) -> str | None:
    """מנהל 748 (מבקר 492 · BBBBBBBBBB): הנתיב של יומן שלילות שמוגדר אבל אין בו קובץ רגיל; אחרת ``None``.
    שחזור מול נתיב כזה לא יכול להחזיר שום שלילה — הכרטיס חייב לומר לבדוק ידנית, לא «0 הוחזרו»."""
    path = revocation_path(env)
    if path and not Path(path).is_file():
        return path
    return None


GENESIS = "genesis"   # מנהל 750: שורת הפתיחה שנכתבת כשהיומן נוצר בעליית השירות — לא שלילה (לא ב-_REV_KINDS)


def revocation_ensure(at: str, env=None) -> str:
    """מנהל 750 («הבא» של 748): יוצר את יומן השלילות בעליית השירות, כדי ש«הנתיב מוגדר והקובץ חסר» יהיה תמיד חריג
    (עד עכשיו הוא נוצר רק בשלילה הראשונה ⇒ עסק בלי שלילות קיבל בשחזור אזהרת-שווא). הקובץ נפתח בשורת ``genesis``
    עם מועד היצירה — כך שחזור של גיבוי **ישן מהיומן** (שרת חדש שהיומן הקודם לא הועתק אליו) עדיין מזהיר, ולא
    מדווח «0 הוחזרו» מול קובץ ריק שנוצר הרגע. ``off`` (אין נתיב) / ``exists`` / ``created`` / ``failed``.
    לא דורס ולא הולך אחרי symlink (O_EXCL | O_NOFOLLOW), 0600."""
    path = revocation_path(env)
    if not path:
        return "off"
    p = Path(path)
    if p.is_file():
        return "exists"
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except FileExistsError:
        return "exists" if p.is_file() else "failed"   # מרוץ מול תהליך אחר ⇒ קיים; תיקייה / symlink שבור ⇒ כשל
    except OSError:
        return "failed"
    try:
        os.write(fd, (json.dumps({"kind": GENESIS, "at": at}, ensure_ascii=False) + "\n").encode())
        os.fsync(fd)
    except OSError:
        return "failed"
    finally:
        os.close(fd)
    return "created"


def _aware(v) -> datetime | None:
    if not (isinstance(v, str) and v):
        return None
    try:
        d = datetime.fromisoformat(v)
    except ValueError:
        return None
    return d if d.tzinfo is not None else None


def revocation_genesis(env=None) -> str | None:
    """מועד היצירה משורת ה-``genesis`` (ISO עם אזור-זמן); יומן ישן שנוצר בשלילה הראשונה / שורה פגומה ⇒ ``None``."""
    path = revocation_path(env)
    if not path or not Path(path).is_file():
        return None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            row = _jloads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("kind") == GENESIS:
            at = row.get("at")
            return at if _aware(at) is not None else None
    return None


def revocation_young(conn, env=None) -> str | None:
    """מנהל 750: מועד יצירת היומן כשהוא **מאוחר** מהפעילות האחרונה שבגיבוי (השורה האחרונה ב-``audit``); אחרת
    ``None``. יצירת היומן נרשמת ב-audit באותו מועד ⇒ גיבוי שנלקח מאותו שרת אחרי היצירה לעולם לא «צעיר».
    גיבוי בלי audit / בלי שורות / עם מועד לא קריא ⇒ אי אפשר להוכיח שהיומן מכסה אותו ⇒ מזהירים."""
    g = revocation_genesis(env)
    gd = _aware(g)
    if gd is None:
        return None
    last = None
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit'").fetchone():
        row = conn.execute("SELECT at FROM audit ORDER BY id DESC LIMIT 1").fetchone()
        last = _aware(row[0]) if row else None
    return g if last is None or gd > last else None


def revocations_read(env=None) -> list[dict]:
    path = revocation_path(env)
    if not path or not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            row = _jloads(line)
        except ValueError:
            continue   # שורה חלקית — מדלגים
        if isinstance(row, dict) and row.get("kind") in _REV_KINDS and isinstance(row.get("key"), str):
            out.append(row)
    return out


def secret_revoked(secret: str, env=None) -> bool:
    k = secret_key(secret)
    return any(r["kind"] == "handoff_secret" and r["key"] == k for r in revocations_read(env))


def max_entitlement_iat(env=None) -> int | None:
    vals = [r.get("iat") for r in revocations_read(env) if r["kind"] == "ent_iat"]
    vals = [v for v in vals if isinstance(v, int) and not isinstance(v, bool)]
    return max(vals) if vals else None


def sessions_clear(conn) -> int:
    """מנהל 594 (מבקר 383 · AAAAA): הגיבוי מעתיק את טבלת ``sessions`` — סשן שנסגר ב-``logout`` אחרי הגיבוי
    (מחשב משותף / מכשיר שנגנב) היה חוזר לתוקף. בשחזור כל הסשנים נמחקים ⇒ כולם נכנסים מחדש עם סיסמה+TOTP.
    גיבוי ישן בלי הטבלה ⇒ 0."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sessions'").fetchone():
        return 0
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='session_fresh'").fetchone():
        conn.execute("DELETE FROM session_fresh")   # מנהל 706: חלון האישור-מחדש לא חוזר מגיבוי
    return conn.execute("DELETE FROM sessions").rowcount or 0


def revocations_apply(conn, rows: list[dict]) -> dict:
    """מחיל השבתות/הורדות על DB משוחזר — לפי **המצב האחרון** ביומן לכל משתמש (הפעלה-מחדש אחרי השבתה מבטלת אותה).
    לא משבית/מוריד את בעל העסק הפעיל האחרון (אף אחד לא ישחרר את העצירה) — נספר ב-``skipped``.
    מחזיר {users_off, users_demoted, skipped, secrets}."""
    res = {"users_off": 0, "users_demoted": 0, "skipped": 0, "creds_stale": 0,
           "secrets": sum(1 for r in rows if r["kind"] == "handoff_secret")}
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").fetchone():
        return res
    off: dict[str, bool] = {}
    demote: dict[str, bool] = {}
    creds: dict[str, str] = {}
    for r in rows:
        if r["kind"] == "user_creds" and isinstance(r.get("fp"), str):
            creds[r["key"]] = r["fp"]
        if r["kind"] in ("user_off", "user_on"):
            off[r["key"]] = r["kind"] == "user_off"
        elif r["kind"] in ("user_demote", "user_promote"):
            demote[r["key"]] = r["kind"] == "user_demote"
    if creds:
        # מבקר 382 ZZZZ: פרטי-כניסה שאופסו אחרי הגיבוי (טלפון שנגנב, סיסמה שדלפה) לא חוזרים לתוקף בשחזור —
        # טביעה שאינה תואמת לאיפוס האחרון ⇒ הסיסמה נפסלת (גם בעל העסק: השחזור עצמו דורש גישה לשרת, ומשם
        # `python -m app.users reset` מנפיק פרטים חדשים). טביעה תואמת (גיבוי שנלקח אחרי האיפוס) ⇒ לא נוגעים.
        for uid, email, pw, sec in conn.execute(
                "SELECT id, email, pw_hash, totp_secret FROM users ORDER BY id").fetchall():
            fp = creds.get(user_key(email))
            if fp is not None and pw != CREDS_STALE and creds_fp(pw, sec) != fp:
                conn.execute("UPDATE users SET pw_hash=? WHERE id=?", (CREDS_STALE, uid))
                conn.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
                res["creds_stale"] += 1
    if not any(off.values()) and not any(demote.values()):
        if res["creds_stale"]:
            _rev_audit(conn, res)
        return res

    def last_owner(uid: int) -> bool:
        return conn.execute("SELECT COUNT(*) FROM users WHERE role='owner' AND active=1 AND id<>?",
                            (uid,)).fetchone()[0] == 0

    for uid, email, role, act in conn.execute("SELECT id, email, role, active FROM users ORDER BY id").fetchall():
        k = user_key(email)
        if act and off.get(k):
            if role == "owner" and last_owner(uid):
                res["skipped"] += 1
                continue
            conn.execute("UPDATE users SET active=0 WHERE id=?", (uid,))
            conn.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
            res["users_off"] += 1
        elif act and role == "owner" and demote.get(k):
            if last_owner(uid):
                res["skipped"] += 1
                continue
            conn.execute("UPDATE users SET role='staff' WHERE id=?", (uid,))
            conn.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
            res["users_demoted"] += 1
    if res["users_off"] or res["users_demoted"] or res["skipped"] or res["creds_stale"]:
        _rev_audit(conn, res)
    conn.commit()
    return res


def _rev_audit(conn, res: dict) -> None:
    if _cols(conn, "audit"):
        conn.execute("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                     (datetime.now().isoformat(timespec="seconds"), "system", "restore_revocations",
                      json.dumps(res)))
    conn.commit()


# ---------- השהיות מגנות (מבקר 289) ----------
LEGAL_RESTORED = "עצירה משפטית שהוצבה אחרי הגיבוי — הוחזרה מיומן השלילות; הסיבה המקורית לא נשמרה ביומן"


_HOLD_SEL = {True: "SELECT id, external_id, paused_reason, disputed, legal_hold FROM customers",
             False: "SELECT id, external_id, paused_reason, disputed FROM customers"}


def wn_lifts_apply(conn, rows: list[dict], optout_rows: list[dict]) -> dict:
    """מבקר 554 (DDDDDDDDDDDD): `ledger_apply` מסיר שוב לקוחה שבעל העסק חידש אחרי «מספר שגוי» של זר (המייל שלה נכנס
    ליומן ההסרות יחד עם הטלפון הישן). חידוש שנרשם ביומן השלילות ⇒ אם **כל** שורות ההסרה שתואמות לכתובות הנוכחיות שלה
    הן wrong_number שקדמו לחידוש, ויש לה לפחות כתובת נוכחית אחת שלא ביומן — opted_out חוזר ל-0 (כמו
    `lift_wrong_number_optout`). הסרה של הלקוחה עצמה / הסרה מאוחרת יותר ⇒ נשארת מוסרת. מחזיר {wn_lifted}."""
    from .service import CollectService  # מאוחר: service מייבא את המודול הזה
    res = {"wn_lifted": 0}
    lifts: dict[str, str] = {}
    for r in rows:
        if r.get("kind") == "cust_wn_lift" and isinstance(r.get("at"), str):
            lifts[r["key"]] = max(lifts.get(r["key"], ""), r["at"])
    if not lifts:
        return res
    by_hash: dict[tuple[str, str], list[dict]] = {}
    for r in optout_rows:
        by_hash.setdefault((r["channel"], r["hash"]), []).append(r)
    for cid, ext, phone, email in conn.execute(
            "SELECT id, external_id, phone, email FROM customers WHERE opted_out=1").fetchall():
        at = lifts.get(customer_key(ext, cid))
        if not at:
            continue
        addrs = [(ch, CollectService.addr_hash(ch, a)) for ch, a in (("sms", phone), ("email", email)) if a]
        hits = [r for a in addrs for r in by_hash.get(a, [])]
        clean = [a for a in addrs if a not in by_hash]
        if not clean or any(_txt(r.get("reason")) != "wrong_number" or _txt(r.get("at")) > at for r in hits):
            continue
        conn.execute("UPDATE customers SET opted_out=0 WHERE id=?", (cid,))
        res["wn_lifted"] += 1
    conn.commit()
    return res


def holds_apply(conn, rows: list[dict]) -> dict:
    """מבקר 289🟠/🟡: השהיה מגנה שהוצבה אחרי הגיבוי (קטין/פטירה/מחלוקת/עצירה משפטית/הבטחה) נמחקה בשחזור ⇒ אחרי
    שחרור העצירה נבנתה תזכורת ללקוחה, והתממה של תיק משפטי לא נחסמה. מחיל מחדש לפי **המצב האחרון** ביומן לכל לקוח
    (שחרור/«חידוש» אחרי ההשהיה מבטל אותה). רק מחזק — לא מנקה השהיה שקיימת ב-DB המשוחזר; לא דורס השהיה קשה
    בהשהיה רכה. תזכורות פעילות של לקוח שהושהה מחדש מבוטלות. מחזיר {holds, legal}."""
    res = {"holds": 0, "legal": 0}
    if not rows or not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='customers'").fetchone():
        return res
    state: dict[str, dict] = {}
    for r in rows:
        if r["kind"] != "cust_hold":
            continue
        st = state.setdefault(r["key"], {})
        for f in ("pause", "disputed", "legal"):
            if f in r:
                st[f] = r[f]
                st["at"] = r.get("at")
    if not state:
        return res
    has_legal = "legal_hold" in _cols(conn, "customers")
    held: list[int] = []
    cards: list[tuple[int, str | None, object]] = []
    seen: set[str] = set()
    for row in conn.execute(_HOLD_SEL[has_legal]).fetchall():
        k = customer_key(row[1], row[0])
        seen.add(k)
        st = state.get(k)
        if not st:
            continue
        changed, card, legal = _apply_hold_state(conn, row[0], row[2], row[3], row[4] if has_legal else None,
                                                 st, has_legal)
        res["legal"] += legal
        if changed:
            held.append(row[0])
            cards.append(card)
    _cancel_held_reminders(conn, held)
    # מנהל 663 (מבקר 431 · QQQQQQQ 🟠): לקוחה שנוצרה **אחרי הגיבוי** וכתבה «אני במצוקה» — אין לה שורה ב-DB המשוחזר.
    # היה: ההשהיה ביומן לא נקראה שוב ⇒ הסנכרון יצר אותה מחדש בלי השהיה ובלי כרטיס, ו-plan() בנה לה תזכורת. עכשיו
    # המצב נשמר כממתין ומוחל כשהסנכרון יוצר אותה (pending_hold_apply — רק לפי external_id). גיבוב + קטגוריה בלבד.
    pend = [(k, json.dumps({f: st[f] for f in ("pause", "disputed", "legal", "at") if f in st}))
            for k, st in state.items() if k not in seen and _hold_worth_keeping(st)]
    if pend:
        conn.execute(_HOLD_PENDING_SCHEMA)
        conn.executemany("INSERT OR REPLACE INTO restore_hold_pending(key, state) VALUES(?,?)", pend)
        res["hold_pending"] = len(pend)
    res["holds"] = len(held)
    res["hold_cards"] = _hold_review_cards(conn, cards)
    if (res["holds"] or res["legal"] or res.get("hold_pending")) and _cols(conn, "audit"):
        conn.execute("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                     (datetime.now().isoformat(timespec="seconds"), "system", "restore_holds", json.dumps(res)))
    conn.commit()
    return res


def _apply_hold_state(conn, cid: int, cur_pause, cur_disp, cur_legal, st: dict,
                      has_legal: bool) -> tuple[bool, tuple[int, str | None, object], int]:
    """מחיל את המצב האחרון ביומן על לקוח אחד. רק מחזק — לא מנקה השהיה קיימת ולא דורס קשה ברכה.
    מחזיר (changed, card, legal)."""
    from .inbox import _keeps_old_pause
    cur_pause = cur_pause or ""
    changed = False
    legal = 0
    p = st.get("pause")
    # מנהל 662 (מבקר 423 GGGGGGG): היה כאן «מועד ההבטחה עבר לפי שעון-הקיר ⇒ לא מחילים». השעון של השחזור אינו
    # השעון של השירות (שעון מוזרק/סטייה/שחזור לתאריך אחר) ⇒ הבטחה שבתוקף נזרקה והתזכורת נבנתה לפני המועד.
    # עכשיו מחילים תמיד; release_expired_pauses (שעון השירות) משחרר הבטחה שפגה בסבב התכנון הבא — אותה תוצאה.
    if isinstance(p, str) and p and p != cur_pause and not _keeps_old_pause(cur_pause, p):
        conn.execute("UPDATE customers SET paused_reason=? WHERE id=?", (p, cid))
        changed = True
    if st.get("disputed") is True and not cur_disp:
        conn.execute("UPDATE customers SET disputed=1 WHERE id=?", (cid,))
        changed = True
    if has_legal and st.get("legal") is True and not cur_legal:
        conn.execute("UPDATE customers SET legal_hold=? WHERE id=?", (LEGAL_RESTORED, cid))
        legal = 1
    card = (cid, p if isinstance(p, str) and p and p != cur_pause else None, st.get("at"))
    return changed, card, legal


def _cancel_held_reminders(conn, held: list[int]) -> None:
    from .service import ACTIVE
    if held and _cols(conn, "reminders"):
        for cid in held:   # כמו _cancel_invoice: גם תזכורת מאוחדת שכוללת חשבונית של הלקוח
            conn.execute("UPDATE reminders SET status='cancelled', block_reason='restored_hold' WHERE status IN (?,?) "
                         "AND (invoice_id IN (SELECT id FROM invoices WHERE customer_id=?) OR id IN "
                         "(SELECT reminder_id FROM reminder_invoices WHERE invoice_id IN "
                         "(SELECT id FROM invoices WHERE customer_id=?)))", (*ACTIVE, cid, cid))


def _hold_worth_keeping(st: dict) -> bool:
    p = st.get("pause")
    return (isinstance(p, str) and bool(p)) or st.get("disputed") is True or st.get("legal") is True


_HOLD_PENDING_SCHEMA = "CREATE TABLE IF NOT EXISTS restore_hold_pending (key TEXT PRIMARY KEY, state TEXT NOT NULL)"


def pending_hold_apply(conn, external_id: str | None, cid: int) -> bool:
    """מנהל 663 (מבקר 431 QQQQQQQ): השהיה ממתינה (משחזור) ללקוח/ה שהסנכרון יצר/ה עכשיו ⇒ מוחלת כמו ב-holds_apply
    (השהיה/מחלוקת/עצירה משפטית + כרטיס «בדקו»), נצרכת פעם אחת. רק external_id — מזהה פנימי אחרי שחזור עלול
    להיות לקוח אחר. מחזיר True אם הוחל משהו."""
    if not external_id or not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='restore_hold_pending'").fetchone():
        return False
    k = customer_key(external_id, 0)
    row = conn.execute("SELECT state FROM restore_hold_pending WHERE key=?", (k,)).fetchone()
    if not row:
        return False
    conn.execute("DELETE FROM restore_hold_pending WHERE key=?", (k,))
    try:
        st = _jloads(row[0])
    except ValueError:
        return False
    if not isinstance(st, dict):
        return False
    has_legal = "legal_hold" in _cols(conn, "customers")
    cur = conn.execute(_HOLD_SEL[has_legal] + " WHERE id=?", (cid,)).fetchone()
    if cur is None:
        return False
    changed, card, legal = _apply_hold_state(conn, cid, cur[2], cur[3], cur[4] if has_legal else None,
                                             st, has_legal)
    if changed:
        _cancel_held_reminders(conn, [cid])
        _hold_review_cards(conn, [card])
    return bool(changed or legal)


# מנהל 661 (מבקר 423 · FFFFFFF 🟠): ההשהיה חוזרת מהיומן, אבל ההודעה הנכנסת והכרטיס שגרמו לה («אני במצוקה» /
# «אני בן 15» / «הוא נפטר») נכתבו אחרי הגיבוי ⇒ נמחקו בשחזור. היה: הלקוחה מושהית לתמיד ואף אחד לא יודע שיש פנייה
# רגישה לטפל בה. עכשיו: לכל לקוח שהשהיה/מחלוקת הוחזרה אצלו מהיומן — כרטיס needs_owner אחד «השהיה הוחזרה מהיומן,
# הפנייה המקורית אבדה — בדקו». **בלי ציטוט** (היומן מחזיק גיבובים וקטגוריה בלבד); השיוך דרך customer_id.
RESTORED_HOLD_CARD = "restored_hold_review"
_HOLD_LABEL = {"distress": "מצוקה", "minor": "קטין/ה", "deceased": "פטירה", "insolvency": "חדלות פירעון",
               "paid_claim": "טענת תשלום", "legal": "פנייה משפטית", "dispute": "מחלוקת", "promise": "הבטחת תשלום"}


def _hold_tail(pause: str | None) -> str:
    """מנהל 662: הבטחה משתחררת לבד במועדה (release_expired_pauses) — לא «עד שתשחררו»."""
    if isinstance(pause, str) and pause.startswith("promise") and ":until=" in pause:
        u = pause.split(":until=", 1)[1][:10]
        return f"התזכורות ללקוח/ה עצורות עד {u[8:10]}.{u[5:7]}.{u[:4]} (מועד ההבטחה) ואז חוזרות לבד."
    return "התזכורות ללקוח/ה עצורות עד שתשחררו את ההשהיה."


def _hold_review_cards(conn, cards: list[tuple[int, str | None, object]]) -> int:
    if not cards or not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages'").fetchone():
        return 0
    now = datetime.now().isoformat(timespec="seconds")
    n = 0
    for cid, pause, at in cards:
        kind = (pause or "dispute").split(":", 1)[0]
        label = _HOLD_LABEL.get(kind, "השהיה")
        when = at[:10] if _iso_valid(at) else ""
        body = (f"השהיה מגנה ({label}{', מ-' + when if when else ''}) הוחזרה ליומן אחרי שחזור מגיבוי — ההודעה "
                "והכרטיס שגרמו לה נכתבו אחרי הגיבוי ואבדו. ייתכן שיש פנייה רגישה שלא טופלה: צרו קשר עם הלקוח/ה "
                "או בדקו ביומן ההודעות של ספק ה-SMS/המייל. " + _hold_tail(pause))
        cur = conn.execute("INSERT OR IGNORE INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                           "message_id,created_at) VALUES(?,'system','owner',?,?,1,?,?)",
                           (cid, body, RESTORED_HOLD_CARD, f"{RESTORED_HOLD_CARD}:{cid}:{now}", now))
        n += cur.rowcount or 0
    return n


# ---------- «שולם» ידני (מנהל 579, מבקר 372 NNNN) ----------
def paid_marks_apply(conn, rows: list[dict]) -> dict:
    """מבקר 372🟡 NNNN: «שולם» ידני שבעל העסק סימן אחרי הגיבוי נעלם בשחזור ⇒ החשבונית חזרה «פתוחה» ואחרי שחרור
    העצירה plan() הכין תזכורת גבייה על חשבונית ששולמה (המקור עדיין מציג אותה פתוחה — לכן סומנה ידנית). מחיל לפי
    **המצב האחרון** ביומן לכל חשבונית: paid=True על חשבונית פתוחה ⇒ נסגרת כמו mark_paid_outside (owner_paid_at =
    רגע הסימון, תזכורות פעילות מבוטלות); paid=False על חשבונית שנסגרה ב«שולם» ידני (סימון לפני הגיבוי, ביטול אחריו)
    ⇒ נפתחת כמו reopen_invoice. חשבונית שהותממה / נסגרה במקור — לא נוגעים. מחזיר {paid_marks, paid_unmarks}."""
    res = {"paid_marks": 0, "paid_unmarks": 0, "paid_pending": 0}
    state: dict[str, dict] = {}
    for r in rows:
        if r["kind"] == "inv_paid" and isinstance(r.get("paid"), bool):
            state[r["key"]] = r
    if not state or not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='invoices'").fetchone():
        return res
    from .service import ACTIVE
    # כל חשבונית שקיימת (גם מותממת) = יש יעד ⇒ לא ממתין
    seen: set[str] = {invoice_key(e, i) for i, e in conn.execute("SELECT id, external_id FROM invoices")}
    for iid, ext, status, opa in conn.execute(
            "SELECT id, external_id, status, owner_paid_at FROM invoices WHERE purged_at IS NULL").fetchall():
        k = invoice_key(ext, iid)
        st = state.get(k)
        if not st:
            continue
        at = _iso_at(st.get("at"))
        if st["paid"] and status == "open":
            conn.execute("UPDATE invoices SET status='closed', open_reviewed_at=COALESCE(open_reviewed_at,?), "
                         "owner_paid_at=?, closed_at=? WHERE id=? AND status='open'", (at, at, at, iid))
            conn.execute("UPDATE reminders SET status='cancelled', block_reason='restored_paid_mark' WHERE status IN "
                         "(?,?) AND (invoice_id=? OR id IN (SELECT reminder_id FROM reminder_invoices "
                         "WHERE invoice_id=?))", (*ACTIVE, iid, iid))
            res["paid_marks"] += 1
        elif not st["paid"] and status == "closed" and opa:
            conn.execute("UPDATE invoices SET status='open', owner_paid_at=NULL, closed_at=NULL, close_reason=NULL "
                         "WHERE id=? AND status='closed' AND owner_paid_at IS NOT NULL", (iid,))
            res["paid_unmarks"] += 1
    # מנהל 580 (תקיפה עצמית של 579): «שולם» על חשבונית שבזמן הגיבוי עוד לא הייתה ב-DB — אין לה יעד כאן. היה: נבלע,
    # והסנכרון הבא יצר אותה «פתוחה» (המקור עדיין מציג אותה פתוחה — לכן סומנה ידנית) ⇒ תזכורת על חשבונית ששולמה.
    # עכשיו נשמר כממתין ומוחל כשהסנכרון יוצר אותה (pending_paid_take — רק לפי external_id). גיבוב בלבד.
    pend = [(k, _iso_at(st.get("at")))
            for k, st in state.items() if st["paid"] and k not in seen]
    if pend:
        conn.execute(_PENDING_SCHEMA)
        conn.executemany("INSERT OR REPLACE INTO restore_paid_pending(key, at) VALUES(?,?)", pend)
        res["paid_pending"] = len(pend)
    if (res["paid_marks"] or res["paid_unmarks"] or res["paid_pending"]) and _cols(conn, "audit"):
        conn.execute("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                     (datetime.now().isoformat(timespec="seconds"), "system", "restore_paid_marks", json.dumps(res)))
    conn.commit()
    return res


_PENDING_SCHEMA = "CREATE TABLE IF NOT EXISTS restore_paid_pending (key TEXT PRIMARY KEY, at TEXT NOT NULL)"


def pending_paid_take(conn, external_id: str | None) -> str | None:
    """מנהל 580: סימון «שולם» ממתין (משחזור) לחשבונית שהסנכרון יצר עכשיו ⇒ מחזיר את רגע הסימון ומוחק (נצרך פעם
    אחת — ביטול הסימון אחר כך לא ייסגר שוב בסנכרון הבא). רק external_id: מזהה פנימי אחרי שחזור עלול להיות
    חשבונית אחרת."""
    if not external_id or not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='restore_paid_pending'").fetchone():
        return None
    k = invoice_key(external_id, 0)
    row = conn.execute("SELECT at FROM restore_paid_pending WHERE key=?", (k,)).fetchone()
    if not row:
        return None
    conn.execute("DELETE FROM restore_paid_pending WHERE key=?", (k,))
    return row[0]


# ---------- עצירה אחרי שחזור ----------
def mark_restored(conn, *, at: str, source: str, ledger_rows: int, applied: int,
                  revocations: dict | None = None, revocation_missing: str | None = None,
                  revocation_young: str | None = None) -> None:
    conn.execute(_SCHEMA)
    conn.execute("INSERT INTO restore_hold(restored_at, source, ledger_applied) VALUES(?,?,?)",
                 (at, Path(source).name, applied))
    n_rem, n_dr = _reapprove_queued(conn, at)
    orbit = _unverify_orbit(conn, at)
    has_msgs = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages'").fetchone()
    if has_msgs:
        led = (f"יומן ההסרות הוחל: {applied} הסרות שנוספו אחרי הגיבוי הוחזרו. " if ledger_rows else
               "⚠️ אין יומן הסרות (OPTOUT_LEDGER) — הסרות שהתבקשו אחרי הגיבוי לא הוחזרו אוטומטית. ")
        # מנהל 773 (מבקר 287ℹ️): היה «בדקו ביומן היוצאים» — אבל יומן היוצאים של גבי שוחזר מאותו גיבוי, ואין בו
        # מה שיצא אחריו ⇒ בעל העסק בדק, לא מצא, אישר ⇒ שליחה כפולה ללקוח. ההפניה היא ליומן של הספק (כמו ב-661).
        req = (f"{n_rem} תזכורות ו-{n_dr} תשובות שאושרו לפני הגיבוי חזרו לאישור — ייתכן שחלקן כבר יצאו ללקוחות "
               "אחרי הגיבוי. היומן של גבי שוחזר יחד עם הגיבוי ולכן לא מציג אותן; בדקו ביומן ההודעות של ספק "
               "ה-SMS/המייל לפני שמאשרים שוב. " if n_rem or n_dr else "")
        orb = ("מצב המנוי לגבי באורביט יאומת מחדש — אחרי החידוש פתחו את גבי מתוך אורביט פעם אחת, אחרת התזכורות "
               "יישארו עצורות. " if orbit else "")
        if revocations is None:
            head = (f"⚠️ יומן השלילות (REVOCATION_LEDGER) מוגדר אבל הקובץ לא נמצא ({Path(revocation_missing).name}) — "
                    "זה תקין רק אם עד היום לא נרשמה בו אף שלילה. אם השחזור נעשה בשרת אחר, העתיקו אליו את היומן "
                    "ושחזרו שוב; אחרת: עובדות"
                    if revocation_missing else "⚠️ אין יומן שלילות (REVOCATION_LEDGER) — עובדות")
            rev = (head + " שהושבתו או הורדו מבעלים אחרי הגיבוי חזרו "
                   "להרשאה הקודמת, וסוד-מסירה של אורביט שהוחלף אחריו עובד שוב: בדקו במסך «צוות ותפקידים» "
                   "והנפיקו סוד-מסירה חדש. השהיות קטין/פטירה/מחלוקת ועצירות משפטיות שהוצבו אחרי הגיבוי נמחקו — "
                   "סמנו אותן מחדש לפני החידוש. סימוני «שולם» ידניים מאז הגיבוי בוטלו — "
                   "סמנו שוב חשבוניות ששולמו מחוץ למערכת. ")
        else:
            n_u = revocations.get("users_off", 0) + revocations.get("users_demoted", 0)
            gd = _aware(revocation_young)
            # מנהל 750: היומן נוצר אחרי הפעילות האחרונה שבגיבוי ⇒ שלילות שבין הגיבוי ליצירתו אינן בו
            young = (f"⚠️ יומן השלילות (REVOCATION_LEDGER) נוצר ב-{gd.strftime('%d.%m.%Y')}, אחרי הפעילות האחרונה "
                     "שבגיבוי — שלילות שנרשמו בין הגיבוי ליצירת היומן אינן בו ולא הוחזרו. זה תקין רק אם עד אותו "
                     "יום לא נרשמה אף שלילה. אם השחזור נעשה בשרת אחר, העתיקו אליו את היומן מהשרת הקודם ושחזרו שוב; "
                     "אחרת בדקו במסך «צוות ותפקידים» עובדות שהושבתו או הורדו מבעלים, הנפיקו סוד-מסירה חדש, וסמנו "
                     "מחדש השהיות קטין/פטירה/מחלוקת, עצירות משפטיות וחשבוניות שסומנו «שולם» ידנית. "
                     if gd is not None else "")
            rev = young + (f"יומן השלילות הוחל: {n_u} השבתות/הורדות הרשאה מאז הגיבוי הוחזרו. " if n_u else "")
            n_h, n_l = revocations.get("holds", 0), revocations.get("legal", 0)
            if n_h or n_l:
                rev += (f"השהיות מגנות מאז הגיבוי הוחזרו: {n_h} השהיות (קטין/פטירה/מחלוקת/הבטחה) ו-{n_l} עצירות "
                        "משפטיות. ")
            if revocations.get("hold_cards"):
                rev += (f"ההודעות שגרמו להשהיות לא נשמרו בגיבוי — נפתחו {revocations['hold_cards']} כרטיסי «בדקו» "
                        "(אחד לכל לקוח/ה). ")
            n_pm, n_pu = revocations.get("paid_marks", 0), revocations.get("paid_unmarks", 0)
            if n_pm or n_pu:
                rev += (f"סימוני «שולם» ידניים מאז הגיבוי הוחזרו: {n_pm} חשבוניות נסגרו שוב ו-{n_pu} ביטולי סימון "
                        "הוחלו. ")
            n_pp = revocations.get("paid_pending", 0)
            if n_pp:
                rev += (f"{n_pp} סימוני «שולם» על חשבוניות שנוצרו אחרי הגיבוי ימתינו לסנכרון הבא — הן ייסגרו כשולמו "
                        "כשיחזרו מהמקור. ")
            if revocations.get("skipped"):
                rev += (f"⚠️ {revocations['skipped']} לא הוחלו כי אחרת לא היה נשאר בעל עסק פעיל — "
                        "בדקו במסך «צוות ותפקידים». ")
        conn.execute("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                     "created_at) VALUES(NULL,'system','owner',?,?,1,?,?)",
                     ("🛑 המערכת שוחזרה מגיבוי — כל השליחה ללקוחות עצורה. " + led + req + orb + rev +
                      "לפני חידוש: החילו מחדש כל בקשת הסרה, מחיקה או התממה שהתקבלה מאז הגיבוי, ואז אשרו את החידוש "
                      "עם תיעוד של מה שבדקתם.", HOLD_INTENT, f"{HOLD_INTENT}:{at}", at))
    conn.commit()


_PRAGMA = {t: f"PRAGMA table_info({t})" for t in ("reminders", "drafts", "audit", "customers")}   # רשימה סגורה, בלי קלט


def _cols(conn, table: str) -> set[str]:
    sql = _PRAGMA[table]
    return {r[1] for r in conn.execute(sql).fetchall()}


def _reapprove_queued(conn, at: str) -> tuple[int, int]:
    """מבקר 286🟠: הגיבוי לא יודע מה יצא אחריו. תזכורת/תשובה שהייתה `approved`/`sending` ברגע הגיבוי ויצאה אחריו
    חוזרת בשחזור ל-`approved` (ו-`last_sent_at` ריק ⇒ גם מרווח 72 השעות לא עוצר) ⇒ אחרי שחרור העצירה נשלחה **שוב**.
    לכן בשחזור כל מה שבתור חוזר לאישור מחדש (כמו approval_expired) — בעל העסק מחליט, מול יומן היוצאים, מה לשלוח.
    מחזיר (תזכורות, טיוטות) שהוחזרו. בלי הטבלאות (DB ישן/ריק) ⇒ (0, 0)."""
    n_rem = n_dr = 0
    rc = _cols(conn, "reminders")
    if rc:
        n_rem = conn.execute("UPDATE reminders SET status='pending_approval', block_reason='restored_reapproval' "
                             "WHERE status IN ('approved','sending')").rowcount
        if {"approved_hash", "approved_version", "approved_by"} <= rc:   # DB לפני ר-12 ⇒ אין עמודות אישור
            conn.execute("UPDATE reminders SET approved_hash=NULL, approved_version=NULL, approved_by=NULL "
                         "WHERE block_reason='restored_reapproval' AND status='pending_approval'")
    if _cols(conn, "drafts"):
        n_dr = conn.execute("UPDATE drafts SET status='pending_approval' "
                            "WHERE status IN ('approved','sending')").rowcount
    if (n_rem or n_dr) and _cols(conn, "audit"):
        conn.execute("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                     (at, "system", "restore_reapproval",
                      json.dumps({"reminders": n_rem, "drafts": n_dr})))
    return n_rem, n_dr


def _unverify_orbit(conn, at: str) -> bool:
    """מבקר 287🟠: הזכאות מאורביט שוחזרה למצב רגע הגיבוי (מנוי שבוטל אחריו חוזר ל-active) ⇒ מסמנים «לא מאומתת
    מאז השחזור»; רק זכאות שנחתמה אחרי השחזור מחזירה שליחה. audit בלי PII."""
    from . import orbit_entitlement
    try:
        floor = int(datetime.fromisoformat(at).timestamp())
    except ValueError:
        floor = int(datetime.now().timestamp())
    if not orbit_entitlement.mark_restored(conn, floor):
        return False
    if _cols(conn, "audit"):
        conn.execute("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                     (at, "system", "restore_orbit_unverified", json.dumps({"floor": floor})))
    return True


def active(db) -> dict | None:
    """השחזור האחרון שלא שוחרר (או None). בלי הטבלה ⇒ מעולם לא שוחזר."""
    if not db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='restore_hold'"):
        return None
    r = db.one("SELECT * FROM restore_hold WHERE released_at IS NULL ORDER BY id DESC LIMIT 1")
    return dict(r) if r else None


def release(db, *, actor: str, note: str, at: str) -> dict:
    hold = active(db)
    if hold is None:
        raise KeyError("אין עצירת שחזור פעילה")
    if len((note or "").strip()) < NOTE_MIN:
        raise ValueError("נדרש תיעוד (לפחות 5 תווים) של ההסרות/המחיקות שהוחלו מחדש מאז הגיבוי")
    db.x("UPDATE restore_hold SET released_at=?, released_by=?, note=? WHERE released_at IS NULL",
         (at, actor, note.strip()[:500]))
    db.x("UPDATE messages SET needs_owner=0 WHERE intent=? AND needs_owner=1", (HOLD_INTENT,))
    return {**hold, "released_at": at, "released_by": actor}
