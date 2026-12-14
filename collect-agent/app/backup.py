"""גיבוי DB מוצפן (שער בטא 5: «גיבוי מוצפן»).

תצלום עקבי של ה-DB (sqlite backup API ⇒ serialize) מוצפן ב-SecretBox (AES-256-GCM,
הקשר קשור ל-``backup:db``) ונכתב בהרשאות 0600. המפתח מחוץ ל-DB (COLLECT_MASTER_KEYS).
שחזור: פענוח ⇒ בדיקת תקינות (integrity_check) ⇒ כתיבה לנתיב חדש בלבד (לעולם לא דורס).

SQLCipher (``DB_ENCRYPTION=sqlcipher``, ``app/dbcrypt.py``): הגיבוי נפתח מה-DB המוצפן במפתח הנגזר,
ותוכנו (תמונת SQLite) נבנה **בזיכרון בלבד** ונעטף באותו GBK1 — אותו פורמט, אין קובץ גלוי בדרך.
שחזור כשהדגל דלוק כותב יעד **מוצפן** (ומאמת שהכותרת אינה SQLite גלוי). גיבוי ישן משחזר גם אחרי
rekey של ה-DB: הוא קשור ל-SecretBox (``backup:db``), לא למפתח ה-DB.

שימוש:  python -m app.backup create <db> <out>   |   python -m app.backup restore <in> <db_new>
         python -m app.backup snapshot <db> <dir> [keep=14]   (cron; מסבב ישנים)
         python -m app.backup check <dir> [max_hours=48]      (ניטור: 0 = טרי, 1 = ישן/חסר)
         python -m app.backup rekey <dir>   (אחרי מפתח ראשי חדש: הצפנה מחדש של הגיבויים — מבקר 296)
"""
from __future__ import annotations

import base64
import os
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

from . import dbcrypt, restore_guard
from .secretbox import SecretBox, SecretError

CONTEXT = "backup:db"
MAGIC = "GBK1\n"


def _snapshot(conn) -> bytes:
    mem = sqlite3.connect(":memory:")
    try:
        if isinstance(conn, sqlite3.Connection):
            conn.backup(mem)
        else:   # sqlcipher3: אין backup API מול stdlib ⇒ העתקה לוגית לזיכרון (לא לדיסק)
            dbcrypt.copy_database(conn, mem)
        return mem.serialize()
    finally:
        mem.close()


def _decrypt_image(src: str | Path, box: SecretBox) -> sqlite3.Connection:
    """GBK1 ⇒ DB בזיכרון אחרי integrity_check. נכשל סגור."""
    text = Path(src).read_text(encoding="ascii")
    if not text.startswith(MAGIC):
        raise SecretError("קובץ גיבוי לא מוכר")
    raw = base64.b64decode(box.decrypt(text[len(MAGIC):].strip(), context=CONTEXT).reveal())
    mem = sqlite3.connect(":memory:")
    try:
        mem.deserialize(raw)
        if mem.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SecretError("הגיבוי פגום (integrity_check)")
    except BaseException:
        mem.close()
        raise
    return mem


def verify_backup(src: str | Path, box: SecretBox) -> dict[str, int]:
    """פענוח + integrity_check בזיכרון (בלי לכתוב קובץ). מחזיר ספירת שורות לכל טבלה."""
    mem = _decrypt_image(src, box)
    try:
        return dbcrypt.table_counts(mem)
    finally:
        mem.close()


def create_backup(conn: sqlite3.Connection, out: str | Path, box: SecretBox) -> Path:
    # critic סבב 9: O_TRUNC דרס כל קובץ קיים. `create <db> <db>` או החלפת ארגומנטים
    # (`create new.gbk collect.sqlite3`) **השמידו את ה-DB החי** (שוחזר). עכשיו: לעולם לא דורסים
    # (O_EXCL) ולא הולכים אחרי symlink.
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise SecretError(f"יעד הגיבוי קיים — לא דורסים: {out}")
    blob = base64.b64encode(_snapshot(conn)).decode("ascii")
    token = box.encrypt(blob, context=CONTEXT)
    fd = os.open(out, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(MAGIC + token + "\n")
    os.chmod(out, 0o600)
    return out


def restore_backup(src: str | Path, dest: str | Path, box: SecretBox, *, env=None,
                   ledger: str | Path | None = None, report: dict | None = None) -> Path:
    """שחזור לנתיב חדש. ``DB_ENCRYPTION=sqlcipher`` ⇒ היעד נכתב מוצפן ומאומת.

    critic 175: יומן ההסרות (``ledger`` או ``OPTOUT_LEDGER``) מוחל מחדש על היעד, והיעד מסומן ``restore_hold``
    ⇒ שליחה ללקוחות עצורה עד שבעל העסק מאשר שהחיל מחדש הסרות/מחיקות מאז הגיבוי. ``report`` מתמלא בסיכום."""
    dest = Path(dest)
    e = os.environ if env is None else env
    ledger = ledger if ledger is not None else (e.get("OPTOUT_LEDGER", "").strip() or None)
    if dest.exists():
        raise SecretError("יעד השחזור קיים — לא דורסים (מחקו ידנית אחרי בדיקה)")
    enc = dbcrypt.mode(env) == dbcrypt.SQLCIPHER
    if enc:
        dbcrypt.load_module()   # נכשל סגור לפני שנוצר קובץ
    mem = _decrypt_image(src, box)
    created = False
    try:
        fd = os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        created = True
        out = dbcrypt.open_db(str(dest), env=env).conn
        try:
            if isinstance(out, sqlite3.Connection):
                mem.backup(out)
            else:
                dbcrypt.copy_database(mem, out)
                if out.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or \
                        dbcrypt.table_counts(out) != dbcrypt.table_counts(mem):
                    raise SecretError("שחזור מוצפן לא תואם לגיבוי")
            # מנהל 594 (מבקר 383 · AAAAA): סשנים מהגיבוי לא חוזרים לתוקף — אחרי בדיקת ההתאמה למוצפן
            n_sess = restore_guard.sessions_clear(out)
            rows = restore_guard.ledger_read(ledger) if ledger else []
            applied = restore_guard.ledger_apply(out, rows)
            # מבקר 288א: השבתות/הורדות הרשאה מאז הגיבוי חוזרות מיומן השלילות (מחוץ ל-DB)
            # מבקר 289: + השהיות מגנות (קטין/פטירה/מחלוקת/עצירה משפטית) מאז הגיבוי — מאותו יומן
            # מנהל 748 (מבקר 492 · BBBBBBBBBB): נתיב מוגדר שאין בו קובץ ⇒ כמו «אין יומן» (אזהרה), לא אפסים שקטים
            rev_missing = restore_guard.revocation_missing(e)
            if restore_guard.revocation_path(e) and not rev_missing:
                rev_rows = restore_guard.revocations_read(e)
                rev = {**restore_guard.revocations_apply(out, rev_rows), **restore_guard.holds_apply(out, rev_rows),
                       **restore_guard.paid_marks_apply(out, rev_rows),   # מנהל 579 (מבקר 372 NNNN)
                       **restore_guard.wn_lifts_apply(out, rev_rows, rows)}   # מבקר 554
            else:
                rev = None
            # מנהל 750: יומן שנוצר (בעליית השירות) אחרי הפעילות האחרונה שבגיבוי ⇒ לא מכסה את מה שביניהם
            rev_young = restore_guard.revocation_young(out, e) if rev is not None else None
            restore_guard.mark_restored(out, at=datetime.now(UTC).isoformat(timespec="seconds"), source=str(src),
                                        ledger_rows=len(rows), applied=applied, revocations=rev,
                                        revocation_missing=rev_missing, revocation_young=rev_young)
            if report is not None:
                report.update(ledger=bool(ledger), ledger_rows=len(rows), reapplied=applied,
                              revocations=rev, sessions_cleared=n_sess, revocation_missing=rev_missing,
                              revocation_young=rev_young)
        finally:
            out.close()
        if enc:
            dbcrypt.assert_encrypted_file(dest)
    except BaseException:
        if created:
            dest.unlink(missing_ok=True)   # לא משאירים יעד חלקי/לא-מאומת
        raise
    finally:
        mem.close()
    os.chmod(dest, 0o600)
    return dest


def reencrypt_backups(directory: str | Path, box: SecretBox,
                      failures: list[tuple[str, str]] | None = None) -> dict[str, int]:
    """מבקר 296: אחרי הוספת מפתח ראשון חדש ב-COLLECT_MASTER_KEYS — כל קובץ GBK1 בתיקייה שמוצפן במפתח שאינו
    הפעיל מפוענח, נבדק (integrity_check) ומוצפן מחדש למפתח הפעיל, באותו שם (חותמת הזמן נשמרת ⇒ סבב 30 היום
    לא משתנה) ובהחלפה אטומית (קובץ זמני 0600 ⇒ אימות ⇒ ``os.replace``). אחרת הוצאת המפתח שדלף משאירה את כל
    הגיבויים בלתי-ניתנים לשחזור. אידמפוטנטי; קובץ שלא מפוענח או שלא נקרא (מבקר 491) לא נוגעים בו ונספר
    ב-``failed``; קובץ שאינו GBK1 מדולג. מחזיר {"rotated": n, "current": n, "failed": n}.

    מנהל 760: ``failures`` (רשימה של הקורא, אופציונלי) מתמלאת ב-(שם הקובץ, סיבה) לכל קובץ שנספר ב-``failed`` —
    כדי שהמפעיל יידע **אילו** גיבויים נשארו במפתח הישן ולא רק כמה. הסיבה היא קטגוריה קבועה (:data:`REKEY_REASONS`),
    לא טקסט החריגה. המילון המוחזר לא השתנה."""
    out = {"rotated": 0, "current": 0, "failed": 0}

    def fail(p: Path, reason: str) -> None:
        out["failed"] += 1
        if failures is not None:
            failures.append((p.name, reason))

    d = Path(directory)
    if not d.is_dir():
        raise SecretError(f"תיקיית הגיבויים לא קיימת: {d}")
    # מבקר 491 (AAAAAAAAAA): תיקייה שלא ניתנת לקריאה ⇒ glob מחזיר רשימה ריקה בשקט ⇒ «אפס כשלים». נכשלים בקול.
    try:
        names = os.listdir(d)
    except OSError as e:
        raise SecretError(f"תיקיית הגיבויים לא ניתנת לקריאה: {d} ({e.strerror or e})") from e
    for p in sorted(d / n for n in names if n.endswith(SUFFIX)):
        if p.is_symlink():
            continue
        try:
            if not p.is_file():
                continue
            text = p.read_text(encoding="ascii")
        except OSError:
            # מבקר 491 (AAAAAAAAAA): גיבוי שלא נקרא (הרשאות / דיסק) נשאר במפתח הישן ⇒ נספר failed, כדי
            # שה-CLI יזהיר «אל תוציאו את המפתח הישן». קודם: continue שקט ⇒ המפעיל הוציא את המפתח ואיבד גיבויים.
            fail(p, "unreadable")
            continue
        except UnicodeDecodeError:
            # בייטים שאינם ASCII: קובץ שמתחיל ב-GBK1 הוא גיבוי פגום ⇒ failed; כל קובץ אחר אינו גיבוי ⇒ מדולג.
            try:
                with open(p, "rb") as f:
                    is_gbk = f.read(len(MAGIC)) == MAGIC.encode("ascii")
            except OSError:
                is_gbk = True
            if is_gbk:
                fail(p, "corrupt")
            continue
        if not text.startswith(MAGIC):
            continue
        token = text[len(MAGIC):].strip()
        try:
            stale = box.needs_rotation(token)
        except SecretError:
            fail(p, "undecryptable")
            continue
        if not stale:
            out["current"] += 1
            continue
        tmp = p.with_name(f".{p.name}.rekey")
        try:
            new = box.rotate(token, context=CONTEXT)
        except (SecretError, ValueError):
            fail(p, "undecryptable")   # מפתח שלא ברשימה / טוקן פגום — הקובץ לא נגעו בו, אין קובץ זמני
            continue
        try:
            tmp.unlink(missing_ok=True)
            fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as f:
                f.write(MAGIC + new + "\n")
            verify_backup(tmp, box)   # integrity_check לפני שמחליפים את המקור
            st = p.stat()
            os.chmod(tmp, 0o600)
            os.replace(tmp, p)
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
        except (SecretError, OSError, ValueError) as e:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            fail(p, "write_failed" if isinstance(e, OSError) else "verify_failed")
            continue
        out["rotated"] += 1
    return out



# מנהל 760: הסיבות ש-reencrypt_backups מדווח ב-``failures``, והנוסח שה-CLI מדפיס לכל אחת.
REKEY_REASONS = {
    "unreadable": "לא נקרא (הרשאות / דיסק)",
    "corrupt": "גיבוי פגום (בייטים שאינם ASCII)",
    "undecryptable": "לא מפוענח באף מפתח שברשימה",
    "verify_failed": "פוענח, אבל בדיקת השלמות של ההעתק החדש נכשלה",
    "write_failed": "הכתיבה למפתח החדש נכשלה (הרשאות / דיסק)",
}
REKEY_LIST_MAX = 50   # יותר מזה ⇒ «ועוד N» — פלט של אלפי שורות מסתיר את האזהרה עצמה


def rekey_failure_lines(failures: list[tuple[str, str]]) -> list[str]:
    """שורות לפלט ה-CLI: קובץ לשורה, עם הסיבה. שם הקובץ עובר ``repr``-ניקוי — תו בקרה בשם קובץ (שורה חדשה,
    ESC) לא נכתב לטרמינל / ליומן כמו שהוא."""
    lines = []
    for name, reason in failures[:REKEY_LIST_MAX]:
        safe = "".join(c if c.isprintable() else "?" for c in name)
        lines.append(f"  - {safe}: {REKEY_REASONS.get(reason, reason)}")
    if len(failures) > REKEY_LIST_MAX:
        lines.append(f"  … ועוד {len(failures) - REKEY_LIST_MAX} קבצים")
    return lines

PREFIX = "gabi-"
SUFFIX = ".gbk"


MAX_AGE_DAYS = 30  # PRIVACY §10 / DPA §4.3: גיבויים נשמרים עד 30 יום
# מבקר 484 (TTTTTTTTT): חותמת שם שמקדימה את השעון ביותר מזה = «מהעתיד» (שעון שקפץ / NTP שגוי), לא סטייה רגילה.
FUTURE_SKEW_HOURS = 1


def _stamp_dt(p: Path):
    from datetime import datetime
    try:
        return datetime.strptime(p.name[len(PREFIX):-len(SUFFIX)], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def rotate_backups(directory: str | Path, keep: int, max_age_days: int | None = MAX_AGE_DAYS,
                   now=None) -> list[Path]:
    """משאיר את ``keep`` הגיבויים החדשים (לפי שם = חותמת זמן) ומוחק את הישנים. בנוסף נמחק כל גיבוי
    בן יותר מ-``max_age_days`` (מדיניות 30 יום) — מלבד החדש ביותר (לא נשארים בלי גיבוי). מחזיר את שנמחקו."""
    from datetime import datetime, timedelta
    if keep < 1:
        raise ValueError("keep חייב להיות ≥1 (לא מוחקים את כל הגיבויים)")
    # רק גיבויים מתוזמנים (חותמת תקינה בשם), ממוינים לפי החותמת. היה: מיון לפי שם של כל gabi-*.gbk,
    # כך שקובץ ידני כמו gabi-manual.gbk נחשב «החדש ביותר»: תפס מקום ב-keep, והגיבוי המתוזמן האחרון
    # נמחק לפי גיל ⇒ אפשר היה להישאר בלי אף גיבוי אמיתי. קבצים בשם אחר לא נוגעים בהם כאן
    # (מחיקתם: `app.wipe --backups`, לפי כותרת GBK1).
    # מבקר 484 (TTTTTTTTT): גיבוי שחותמתו בעתיד (שעון שקפץ פעם אחת) נחשב «החדש ביותר» לנצח: תפס מקום ב-keep
    # והיה הקובץ המוגן ממחיקת-הגיל, כך שהגיבוי האמיתי האחרון נמחק לפי גיל. עכשיו הוא מחוץ לסבב: לא נספר
    # ולא נמחק כאן (אולי דווקא השעון הנוכחי שגוי והוא הגיבוי האמיתי) — `check_fresh` מתריע עליו עד טיפול ידני.
    ref = now or datetime.now(UTC)
    horizon = ref + timedelta(hours=FUTURE_SKEW_HOURS)
    stamped = [(t, p) for p in Path(directory).glob(f"{PREFIX}*{SUFFIX}")
               if p.is_file() and (t := _stamp_dt(p)) is not None and t <= horizon]
    files = [p for _, p in sorted(stamped)]
    old = files[:-keep]
    if max_age_days is not None and files:
        cutoff = ref - timedelta(days=max_age_days)
        for p in files[:-1]:
            t = _stamp_dt(p)
            if t is not None and t < cutoff and p not in old:
                old.append(p)
    for p in old:
        p.unlink()
    return old


def snapshot_backup(conn: sqlite3.Connection, directory: str | Path, box: SecretBox,
                    keep: int = 14, now: str | None = None) -> Path:
    """גיבוי מתוזמן (cron): קובץ ``gabi-<UTC>.gbk`` בתיקייה 0700 + סבב שמירה."""
    from datetime import datetime
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    stamp = now or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = create_backup(conn, d / f"{PREFIX}{stamp}{SUFFIX}", box)
    # מנהל 583: גיל הגיבויים נמדד מול אותו שעון שקבע את החותמת. היה: rotate_backups(d, keep) ⇒ שעון אמיתי
    # גם כשהחותמת הוזרקה ⇒ פצצת-זמן בבדיקה (3.12.2026: גיבוי «3.11» בן 30 יום נמחק) ושעון לא עקבי בקוד.
    rotate_backups(d, keep, now=_stamp_dt(out) if now else None)
    return out


def check_fresh(directory: str | Path, max_hours: float = 48, now=None) -> tuple[bool, str]:
    """critic סבב 11.2: rotate_backups משאיר תמיד את הגיבוי החדש ביותר, גם בן יותר מ-30 יום. אם ה-cron
    נעצר, אף אחד לא שם לב: אין גיבויים חדשים, והישן עם ה-PII נשאר לתמיד. בדיקה לניטור או ל-cron:
    האם הגיבוי האחרון (לפי חותמת השם) בן פחות מ-``max_hours``."""
    from datetime import datetime, timedelta
    stamped = [(t, p) for p in Path(directory).glob(f"{PREFIX}*{SUFFIX}") if p.is_file()
               and (t := _stamp_dt(p)) is not None] if Path(directory).is_dir() else []
    if not stamped:
        return False, "אין גיבויים בתיקייה"
    ref = now or datetime.now(UTC)
    horizon = ref + timedelta(hours=FUTURE_SKEW_HOURS)
    # מבקר 484 (TTTTTTTTT): חותמת עתידית נתנה גיל שלילי ⇒ «טרי» לנצח, גם כשה-cron נעצר. הטריות נמדדת
    # מהגיבוי האחרון שאינו בעתיד, וקובץ עתידי הוא התרעה בפני עצמה (הסבב לא מוחק אותו — נדרש טיפול ידני).
    future = sorted(p.name for t, p in stamped if t > horizon)
    past = [t for t, _ in stamped if t <= horizon]
    if future:
        last = (f"הגיבוי האחרון שאינו בעתיד בן {(ref - max(past)).total_seconds() / 3600:.0f} שעות" if past
                else "אין אף גיבוי שאינו בעתיד")
        return False, (f"גיבוי בחותמת עתידית ({future[-1]}{f' ועוד {len(future) - 1}' if len(future) > 1 else ''}) — "
                       f"שעון המערכת קפץ? {last}. לבדוק את השעון ולהסיר / לשנות שם ידנית")
    age = ref - max(past)
    if age > timedelta(hours=max_hours):
        return False, f"הגיבוי האחרון בן {age.total_seconds() / 3600:.0f} שעות (מעל {max_hours:g}) — ה-cron נעצר?"
    return True, f"הגיבוי האחרון בן {max(age.total_seconds(), 0) / 3600:.1f} שעות"


def _open_source_db(path: str):
    """המקור חייב להיות DB קיים. sqlite3.connect יוצר DB ריק בשקט, וכך החלפת ארגומנטים הפכה
    את שם קובץ הגיבוי ל"מקור" ריק ואת ה-DB החי ל"יעד" שנדרס. פתיחה לקריאה בלבד.
    SQLite גלוי ⇒ stdlib; אחרת רק עם DB_ENCRYPTION=sqlcipher ומפתח שפותח אותו."""
    p = Path(path)
    if not p.is_file():
        raise SecretError(f"מקור הגיבוי לא קיים: {p} (הסדר: create <db> <out>)")
    if dbcrypt.is_plaintext_sqlite(p):
        return sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    if dbcrypt.mode() != dbcrypt.SQLCIPHER:
        raise SecretError(f"המקור אינו DB של SQLite: {p} (הסדר: create <db> <out>; "
                          f"DB מוצפן ⇒ {dbcrypt.FLAG}=sqlcipher)")
    try:
        return dbcrypt.open_db(str(p), readonly=True).conn
    except dbcrypt.DBEncryptionError as e:
        raise SecretError(str(e)) from None


def main(argv: list[str]) -> int:
    if argv[1:2] == ["check"] and len(argv) in (3, 4):
        ok, msg = check_fresh(argv[2], float(argv[3]) if len(argv) == 4 else 48)
        print(("ok: " if ok else "ALERT: ") + msg, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    if argv[1:2] == ["rekey"] and len(argv) == 3:
        failures: list[tuple[str, str]] = []
        res = reencrypt_backups(argv[2], SecretBox.from_env(), failures)
        print(res)
        if res["failed"]:
            print("ALERT: חלק מהגיבויים לא פוענחו או לא נקראו — אל תוציאו את המפתח הישן עד שזה מטופל", file=sys.stderr)
            # מנהל 760: אילו קבצים — בלי זה המפעיל יודע רק «כמה» וצריך לנחש אילו גיבויים נשארו במפתח הישן.
            for line in rekey_failure_lines(failures):
                print(line, file=sys.stderr)
            return 1
        return 0
    if argv[1:2] == ["snapshot"] and len(argv) in (4, 5):
        box = SecretBox.from_env()
        conn = _open_source_db(argv[2])
        try:
            snapshot_backup(conn, argv[3], box, int(argv[4]) if len(argv) == 5 else 14)
        finally:
            conn.close()
        print("ok")
        return 0
    if len(argv) != 4 or argv[1] not in ("create", "restore"):
        print(__doc__)
        return 2
    box = SecretBox.from_env()
    if argv[1] == "create":
        conn = _open_source_db(argv[2])
        try:
            create_backup(conn, argv[3], box)
        finally:
            conn.close()
    else:
        rep: dict = {}
        restore_backup(argv[2], argv[3], box, report=rep)
        # critic 175: לא «ok» סתמי — השחזור עוצר שליחה עד אישור, ואומר אם הסרות שאחרי הגיבוי הוחזרו
        print("ok: שוחזר. השליחה ללקוחות עצורה עד אישור בעל העסק (/app/).")
        print(f"  {rep.get('sessions_cleared', 0)} סשנים פתוחים נסגרו — כל הצוות ייכנס מחדש (סיסמה+קוד).")   # מנהל 594
        print(f"  יומן הסרות: {rep['ledger_rows']} שורות, {rep['reapplied']} הסרות הוחזרו." if rep.get("ledger") else
              "  ⚠️ אין OPTOUT_LEDGER — הסרות שהתבקשו אחרי הגיבוי לא הוחזרו. יש להחיל אותן ידנית לפני החידוש.",
              file=sys.stdout if rep.get("ledger") else sys.stderr)
        rv = rep.get("revocations")   # מבקר 288א
        print(f"  יומן שלילות: {rv['users_off']} השבתות ו-{rv['users_demoted']} הורדות מבעלים הוחזרו, "
              f"{rv.get('holds', 0)} השהיות מגנות"   # מבקר 289
              + (f" (+{rv['hold_pending']} ממתינות לסנכרון — לקוחות שנוצרו אחרי הגיבוי)"   # מנהל 663
                 if rv.get("hold_pending") else "")
              + f", {rv.get('legal', 0)} עצירות משפטיות"
              f" ו-{rv.get('paid_marks', 0) + rv.get('paid_unmarks', 0)} סימוני «שולם» ידניים"   # מנהל 579
              + (f" (+{rv['paid_pending']} ממתינים לסנכרון — חשבוניות שנוצרו אחרי הגיבוי)"   # מנהל 580
                 if rv.get("paid_pending") else "")
              + (f", {rv['skipped']} לא הוחלו (בעל העסק האחרון)." if rv["skipped"] else ".") if rv is not None else
              ("  ⚠️ יומן השלילות (REVOCATION_LEDGER) מוגדר אבל הקובץ לא נמצא: " + str(rep.get("revocation_missing"))
               + " (תקין רק אם עוד לא נרשמה בו שלילה) — העתיקו אותו לשרת ושחזרו שוב; אחרת: עובדות"
               if rep.get("revocation_missing") else   # מנהל 748
               "  ⚠️ אין REVOCATION_LEDGER — עובדות")
              + " שהושבתו, סודות-מסירה שהוחלפו, השהיות קטין/פטירה/מחלוקת/משפטיות "
              "וסימוני «שולם» ידניים מאז הגיבוי חזרו לקודם. בדקו ידנית.",
              file=sys.stdout if rv is not None else sys.stderr)
        if rep.get("revocation_young"):   # מנהל 750
            print(f"  ⚠️ יומן השלילות נוצר ב-{rep['revocation_young']}, אחרי הפעילות האחרונה שבגיבוי — שלילות שנרשמו "
                  "בין הגיבוי ליצירת היומן לא הוחזרו (תקין רק אם לא נרשמה אף שלילה עד אז). אם זה שרת חדש, העתיקו "
                  "אליו את היומן מהשרת הקודם ושחזרו שוב; אחרת בדקו ידנית.", file=sys.stderr)
        return 0
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
