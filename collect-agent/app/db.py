"""אחסון SQLite (stdlib).

שלב 1 = עסק יחיד; בשלב 2 מוסיפים business_id לכל טבלה (ראו MVP-SPEC §3).
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
import threading
import urllib.parse
from collections.abc import Iterator, Mapping
from contextlib import contextmanager

from . import dbcrypt

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
  id INTEGER PRIMARY KEY,
  external_id TEXT UNIQUE,
  name TEXT, phone TEXT, email TEXT,
  opted_out INTEGER NOT NULL DEFAULT 0,
  disputed INTEGER NOT NULL DEFAULT 0,
  approved_first INTEGER NOT NULL DEFAULT 0,
  last_sent_at TEXT,
  unsub_token TEXT UNIQUE,
  paused_reason TEXT
);
CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY,
  external_id TEXT UNIQUE,
  number TEXT, doc_type INTEGER,
  amount_agorot INTEGER NOT NULL,
  currency TEXT NOT NULL DEFAULT 'ILS',
  issued TEXT, due TEXT,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  status TEXT NOT NULL DEFAULT 'open',
  payment_url TEXT,
  synced_at TEXT
);
CREATE TABLE IF NOT EXISTS reminders (
  id INTEGER PRIMARY KEY,
  invoice_id INTEGER NOT NULL REFERENCES invoices(id),
  step INTEGER NOT NULL,
  template_key TEXT NOT NULL,
  scheduled_for TEXT NOT NULL,
  status TEXT NOT NULL,
  requires_approval INTEGER NOT NULL,
  body TEXT NOT NULL,
  payload TEXT NOT NULL,           -- JSON: רשימת Message (sms/email)
  decided_at TEXT, sent_at TEXT, message_id TEXT, block_reason TEXT,
  UNIQUE(invoice_id, step)
);
CREATE TABLE IF NOT EXISTS plans (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  invoice_id INTEGER NOT NULL REFERENCES invoices(id),
  installments TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'proposed',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER,
  direction TEXT NOT NULL,
  channel TEXT,
  body TEXT NOT NULL,
  intent TEXT,
  needs_owner INTEGER NOT NULL DEFAULT 0,
  message_id TEXT,
  payload TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY,
  at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT
);
-- ר-3: רשימת הסרה מגובבת (sha256 של טלפון מנורמל / מייל קטן) — חוסמת גם לקוח אחר עם אותו מספר
CREATE TABLE IF NOT EXISTS suppressions (
  hash TEXT PRIMARY KEY, channel TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL
);
-- critic 188: bounce קבוע (5.x.x) ⇒ הכתובת מסומנת «מייל לא תקין» (גיבוב, כמו suppressions). לא הסרה משפטית:
-- כתובת חדשה במקור = גיבוב אחר ⇒ ממשיכים; מייל נכנס מהכתובת ⇒ הסימון נמחק. SMS לא מושפע
CREATE TABLE IF NOT EXISTS email_bounces (
  hash TEXT PRIMARY KEY, created_at TEXT NOT NULL
);
-- הכרעת מקשר (q22-04): DSN שלא אומת (בלי Message-ID שלנו) אבל Final-Recipient תואם לקוח ⇒ השהיית מייל בלבד
-- עד שבעל העסק מאשר (⇒ email_bounces) או דוחה. גיבוב כמו email_bounces; שום שינוי קבוע בלי אישור
-- הכרעת מקשר (q22-10): 5.7.x = דחיית מדיניות/אבטחה, לא כתובת מתה ⇒ לא חוסמים. אבל 3 ברצף לאותה כתובת ⇒ כרטיס
-- לבעל העסק (לרוב בעיה אצלנו: מוניטין/SPF/DMARC או תוכן). מתאפס בכל תוצאה אחרת לכתובת. גיבוב, בלי כתובת
CREATE TABLE IF NOT EXISTS email_policy_streak (
  hash TEXT PRIMARY KEY, count INTEGER NOT NULL, carded INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS email_bounce_review (
  hash TEXT PRIMARY KEY, customer_id INTEGER, code TEXT, created_at TEXT NOT NULL
);
-- הגדרות עסק (API מאומת). סודות לא נשמרים כאן — רק בסביבה/בכספת
CREATE TABLE IF NOT EXISTS business_settings (
  key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL
);
-- תקנות אבטחת מידע: תיעוד גישה (צפייה) למידע אישי. הוספה בלבד, בלי תוכן — רק מי, מתי, איזה מסך
CREATE TABLE IF NOT EXISTS access_log (
  id INTEGER PRIMARY KEY,
  at TEXT NOT NULL, actor TEXT NOT NULL, method TEXT NOT NULL, route TEXT NOT NULL,
  path TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS access_log_no_update BEFORE UPDATE ON access_log
  BEGIN SELECT RAISE(ABORT, 'access_log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS access_log_no_delete BEFORE DELETE ON access_log
  BEGIN SELECT RAISE(ABORT, 'access_log is append-only'); END;
-- מרשם בקשות עיון/תיקון/מחיקה (app/dsr.py, חוק הגנת הפרטיות §13–14). wipe מוחק אותו
CREATE TABLE IF NOT EXISTS dsr (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER, kind TEXT NOT NULL, channel TEXT NOT NULL,
  received_at TEXT NOT NULL, due_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open', done_at TEXT, note TEXT,
  warned TEXT NOT NULL DEFAULT ''
);
-- יומן ביקורת = ראיה (מחלוקת/עו"ד) ⇒ הוספה בלבד, אין עדכון ואין מחיקה
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
  BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
  BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
"""


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()



def _disk_path(path: str) -> str | None:
    """נתיב הקובץ בדיסק ש-SQLite יפתח, או None ל-DB בזיכרון. `file:` URI (uri=True) ⇒ הנתיב שבתוכו
    (מבקר 578: קודם URI נחשב «לא בדיסק» ⇒ נוצר לפי umask 0644 ובלי אימות-הצפנה)."""
    if path == ":memory:" or path == "":
        return None
    if not path.startswith("file:"):
        return path
    parsed = urllib.parse.urlsplit(path)
    if "memory" in urllib.parse.parse_qs(parsed.query).get("mode", []):
        return None
    p = urllib.parse.unquote(parsed.path)
    if parsed.netloc not in ("", "localhost"):
        p = urllib.parse.unquote(path[len("file:"):].split("?", 1)[0].split("#", 1)[0])
    if p in ("", ":memory:"):
        return None
    return p

class DB:
    def __init__(self, path: str = ":memory:", *, env: Mapping[str, str] | None = None) -> None:
        # שער 5 (ADR שלב 2): DB_ENCRYPTION=sqlcipher ⇒ SQLCipher עם מפתח נגזר מ-COLLECT_MASTER_KEYS.
        # נכשל סגור לפני כל נגיעה בקובץ: דגל לא מוכר / מודול חסר ⇒ שגיאה, לא plaintext.
        enc = dbcrypt.mode(env) == dbcrypt.SQLCIPHER
        # מבקר 578 · AAAAAAAAAAAAA: גם URI (`file:…`) פותח קובץ אמיתי ⇒ אותו 0600 + אימות-הצפנה על הנתיב שבו
        disk_path = _disk_path(path)
        on_disk = disk_path is not None
        if enc:
            dbcrypt.load_module()
            if on_disk:
                dbcrypt.candidate_keys(env)   # COLLECT_MASTER_KEYS חסר ⇒ שגיאה לפני יצירת קובץ
        if on_disk:
            # ה-DB מכיל PII (שמות/טלפונים/סכומים) ⇒ קריאה/כתיבה לבעלים בלבד (0600)
            os.close(os.open(disk_path, os.O_CREAT | os.O_RDWR, 0o600))
            os.chmod(disk_path, 0o600)
        opened = dbcrypt.open_db(path, env=env, check_same_thread=False)
        self.conn = opened.conn
        self.key_id = opened.kid          # None = לא מוצפן
        self.encrypted = opened.kid is not None
        self.needs_rekey = opened.kid is not None and opened.kid != opened.active_kid
        # חריגי המנוע בפועל (sqlcipher3 לא יורש מ-sqlite3): ``except db.OperationalError``
        self.OperationalError = opened.module.OperationalError
        self.IntegrityError = opened.module.IntegrityError
        self.conn.row_factory = opened.module.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        # critic סבב 24 (ר-10): מחיקת 90 הימים (`purge_closed`) עשתה UPDATE ל-NULL/'' — אבל התוכן
        # הישן (שם, טלפון, מייל, טקסט של שולח לא מוכר) נשאר בבתים של הקובץ, בדפים/תאים ששוחררו.
        # secure_delete ⇒ SQLite דורס באפסים כל תוכן שנמחק או הוחלף.
        self.conn.execute("PRAGMA secure_delete = ON")
        self.conn.executescript(SCHEMA)
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(customers)")}
        if "paused_reason" not in cols:  # DB קיים מלפני העמודה
            self.conn.execute("ALTER TABLE customers ADD COLUMN paused_reason TEXT")
            self.conn.commit()
        # ר-3: מספר/כתובת שגויים לא חוזרים בסנכרון. SQL קבוע (בלי f-string — שער האבטחה)
        for col, ddl in (("blocked_phone", "ALTER TABLE customers ADD COLUMN blocked_phone TEXT"),
                         ("blocked_email", "ALTER TABLE customers ADD COLUMN blocked_email TEXT")):
            if col not in cols:
                self.conn.execute(ddl)
        self.conn.commit()
        icols = {r[1] for r in self.conn.execute("PRAGMA table_info(invoices)")}
        if "closed_at" not in icols:  # מתי החשבונית נסגרה (שולמה) — לגרף הגבייה בדשבורד
            self.conn.execute("ALTER TABLE invoices ADD COLUMN closed_at TEXT")
        if "short_code" not in icols:  # קישור קצר ל-SMS (≤2 חלקים)
            self.conn.execute("ALTER TABLE invoices ADD COLUMN short_code TEXT")
            self.conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_inv_short ON invoices(short_code)")
            self.conn.commit()
        if "source" not in icols:  # api | csv — ר-4: CSV לא ניתן לרענון ⇒ תוקף 24 שעות מהייבוא
            self.conn.execute("ALTER TABLE invoices ADD COLUMN source TEXT NOT NULL DEFAULT 'api'")
            self.conn.commit()
        if "open_reviewed_at" not in icols:  # שער «אישור רשימת הפתוחות» — מתי בעל העסק אישר שהחוב פתוח
            self.conn.execute("ALTER TABLE invoices ADD COLUMN open_reviewed_at TEXT")
            self.conn.commit()
        if "owner_paid_at" not in icols:  # בעל העסק סימן «שולם מחוץ למערכת» ⇒ סנכרון לא פותח מחדש
            self.conn.execute("ALTER TABLE invoices ADD COLUMN owner_paid_at TEXT")
            self.conn.commit()
        if "credit_agorot" not in icols:  # ממצא 2.16: זיכוי שקוזז (amount_agorot = נטו) — לרענון
            self.conn.execute("ALTER TABLE invoices ADD COLUMN credit_agorot INTEGER NOT NULL DEFAULT 0")
            self.conn.commit()
        # הכרעת רכז (due_estimated): מועד מוערך (אין dueDate במקור ⇒ הנפקה+30) גלוי לבעל העסק, וניתן לתיקון
        # ברשימת הפתוחות. due_owner_at = בעל העסק קבע את המועד ⇒ סנכרון לא דורס אותו. SQL קבוע (שער האבטחה)
        for col, ddl in (
                ("due_estimated", "ALTER TABLE invoices ADD COLUMN due_estimated INTEGER NOT NULL DEFAULT 0"),
                ("due_owner_at", "ALTER TABLE invoices ADD COLUMN due_owner_at TEXT"),
                # מנהל 492 (מבקר 308🟡 N): חשבונית API שעברה לבעלות הקובץ במעבר ל-CSV ⇒ שם המקור הקודם, עד
                # שקובץ CSV מאשר אותה (NULL = מאומתת במקור הנוכחי)
                ("adopted_from", "ALTER TABLE invoices ADD COLUMN adopted_from TEXT"),
                # מנהל 494 (מבקר 310🟡 Q): סכום שכבר שולם בתשלומים חלקיים בזמן שהחשבונית פתוחה (היתרה ירדה
                # במקור, לא בזיכוי). «נגבה» = היתרה בסגירה + זה — אחרת פריסת תשלומים נספרת רק בתשלום האחרון
                ("paid_before_agorot",
                 "ALTER TABLE invoices ADD COLUMN paid_before_agorot INTEGER NOT NULL DEFAULT 0"),
                # מנהל 496 (מבקר 310🟡 R): סיבת סגירה. 'cancelled' = המסמך בוטל במקור (GI status 3/4, iCount
                # is_cancelled) ⇒ לא «נגבה». NULL = שולם / לא ידוע ⇒ נספר כמו קודם (DB קיים ביט-זהה)
                ("close_reason", "ALTER TABLE invoices ADD COLUMN close_reason TEXT"),
                # מנהל 673 (גבי חיבורים): איש הקשר במסמך (GI contactPerson / עמודת CSV) — להקשר של המנוע
                # («מי זה דני?»). פרט אישי: מתרוקן בהתממת החשבונית (90 יום). NULL = אין במקור
                ("contact_name", "ALTER TABLE invoices ADD COLUMN contact_name TEXT")):
            if col not in icols:
                self.conn.execute(ddl)
        self.conn.commit()
        pcols = {r[1] for r in self.conn.execute("PRAGMA table_info(plans)")}
        if "invoice_ids" not in pcols:  # מבקר §4.6: ההסדר על **כל** החוב — אילו חשבוניות נכללו
            self.conn.execute("ALTER TABLE plans ADD COLUMN invoice_ids TEXT")
            self.conn.commit()
        if "claimed_at" not in pcols:   # critic סבב 76: מתי נתפס לאישור (התאוששות מקריסה באמצע)
            self.conn.execute("ALTER TABLE plans ADD COLUMN claimed_at TEXT")
            self.conn.commit()
        if "raised_agorot" not in pcols:   # מבקר 203: עלייה בסכום חשבוניות ההסדר מאז האישור
            self.conn.execute("ALTER TABLE plans ADD COLUMN raised_agorot INTEGER NOT NULL DEFAULT 0")
            self.conn.commit()
        # ר-10: legal hold מתועד + חותמות מחיקה/התממה. SQL קבוע (שער האבטחה)
        for have, col, ddl in (
                (cols, "legal_hold", "ALTER TABLE customers ADD COLUMN legal_hold TEXT"),
                (cols, "purged_at", "ALTER TABLE customers ADD COLUMN purged_at TEXT"),
                (icols, "purged_at", "ALTER TABLE invoices ADD COLUMN purged_at TEXT")):
            if col not in have:
                self.conn.execute(ddl)
        self.conn.commit()
        # ר-12: גרסת הנוסח וגיבוב הגוף שאושרו. כל שינוי ⇒ האישור בטל
        rcols = {r[1] for r in self.conn.execute("PRAGMA table_info(reminders)")}
        for col, ddl in (
                ("template_version", "ALTER TABLE reminders ADD COLUMN template_version TEXT"),
                ("body_hash", "ALTER TABLE reminders ADD COLUMN body_hash TEXT"),
                ("approved_hash", "ALTER TABLE reminders ADD COLUMN approved_hash TEXT"),
                ("approved_version", "ALTER TABLE reminders ADD COLUMN approved_version TEXT"),
                ("approved_by", "ALTER TABLE reminders ADD COLUMN approved_by TEXT"),
                # ר-4 (מבקר סבב 3): הסכום שבהודעה עצמה — הרענון משווה אליו, לא ל-invoices
                ("amount_agorot", "ALTER TABLE reminders ADD COLUMN amount_agorot INTEGER")):
            if col not in rcols:
                self.conn.execute(ddl)
        self.conn.commit()
        # DLR (דוחות מסירה): לאיזה ספק יצאה ההודעה, מזהה ההודעה אצלו, ומה עלה בגורלה
        mcols = {r[1] for r in self.conn.execute("PRAGMA table_info(messages)")}
        for col, ddl in (
                ("provider", "ALTER TABLE messages ADD COLUMN provider TEXT"),
                ("provider_id", "ALTER TABLE messages ADD COLUMN provider_id TEXT"),
                ("delivery_status", "ALTER TABLE messages ADD COLUMN delivery_status TEXT"),
                ("delivery_at", "ALTER TABLE messages ADD COLUMN delivery_at TEXT"),
                # מנהל 766 (מבקר 507): סוג הכשל שנרשם — 'transient' = כשל זמני, דוח כשל סופי אחריו עוד מתקבל
                ("delivery_category", "ALTER TABLE messages ADD COLUMN delivery_category TEXT")):
            if col not in mcols:
                self.conn.execute(ddl)
        # critic סבב 42: dedupe אטומי ל-webhooks נכנסים (PRIMARY KEY ⇒ רק בקשה אחת «תופסת» מפתח)
        self.conn.execute("CREATE TABLE IF NOT EXISTS webhook_dedupe (key TEXT PRIMARY KEY, at TEXT NOT NULL)")
        # מנהל 522 (מבקר 330ℹ️): DLR שהגיע לפני שרשומת השליחה נכתבה (הספק מהיר מה-INSERT שאחרי send) ⇒ נשמר
        # כאן וממומש כשהרשומה נכתבת (`_log_out`). זמני: נמחק אחרי מימוש או אחרי DLR_PENDING_HOURS
        self.conn.execute("CREATE TABLE IF NOT EXISTS dlr_pending (provider TEXT NOT NULL, provider_id TEXT NOT NULL, "
                          "status TEXT NOT NULL, category TEXT, blacklist INTEGER NOT NULL DEFAULT 0, "
                          "at TEXT NOT NULL, PRIMARY KEY(provider, provider_id))")
        # critic סבב 39: מתי נתפסה תזכורת לשליחה (approved ⇒ sending) — לזיהוי שליחה שנתקעה באמצע
        if "claimed_at" not in {r[1] for r in self.conn.execute("PRAGMA table_info(reminders)")}:
            self.conn.execute("ALTER TABLE reminders ADD COLUMN claimed_at TEXT")
        # מנהל 323: מאז מתי תזכורת מאושרת תקועה על כשל רענון, ומתי בעל העסק קיבל על כך התראה (48 שעות)
        rc2 = {r[1] for r in self.conn.execute("PRAGMA table_info(reminders)")}
        for col, ddl in (
                ("refresh_failed_since", "ALTER TABLE reminders ADD COLUMN refresh_failed_since TEXT"),
                ("refresh_alerted_at", "ALTER TABLE reminders ADD COLUMN refresh_alerted_at TEXT")):
            if col not in rc2:
                self.conn.execute(ddl)
        self.conn.commit()
        # critic 15.1/2.12 (הכרעת מאיר 7.11): תזכורת מאוחדת ללקוח — אילו חשבוניות כל תזכורת כוללת.
        # reminders.invoice_id נשאר «עוגן» (החשבונית הוותיקה); תזכורות ישנות = החשבונית שלהן בלבד.
        self.conn.executescript(
            "CREATE TABLE IF NOT EXISTS reminder_invoices (reminder_id INTEGER NOT NULL "
            "REFERENCES reminders(id), invoice_id INTEGER NOT NULL REFERENCES invoices(id), "
            "PRIMARY KEY(reminder_id, invoice_id));"
            "CREATE INDEX IF NOT EXISTS ix_ri_inv ON reminder_invoices(invoice_id);"
            "INSERT OR IGNORE INTO reminder_invoices(reminder_id, invoice_id) "
            "SELECT r.id, r.invoice_id FROM reminders r WHERE NOT EXISTS "
            "(SELECT 1 FROM reminder_invoices x WHERE x.reminder_id=r.id);")
        # critic סבב 36: plan() על 5,000 לקוחות = 7–8 שנ׳, כי כל שאילתה פר-לקוח סרקה את כל הטבלה.
        # אינדקסים (IF NOT EXISTS ⇒ בטוח גם ל-DB קיים; אחרי כל ה-ALTER, כך שהעמודות קיימות).
        self.conn.executescript(
            "CREATE INDEX IF NOT EXISTS ix_inv_cust ON invoices(customer_id, status);"
            "CREATE INDEX IF NOT EXISTS ix_inv_number ON invoices(number, doc_type);"   # מבקר 267: חיפוש התאום ב-CSV
            "CREATE INDEX IF NOT EXISTS ix_msg_mid ON messages(message_id);"
            "CREATE INDEX IF NOT EXISTS ix_msg_cust ON messages(customer_id);"
            # הפעלה 161: _customer_block רץ לכל חשבונית ב-/dashboard ולכל לקוח ב-plan(), וסרק את כל plans
            "CREATE INDEX IF NOT EXISTS ix_plan_cust ON plans(customer_id, status);"
            # הפעלה 178: /dashboard על היסטוריית הודעות (200,000 שורות) — 736ms, מתוכם 524ms בשתי שאילתות
            # `SELECT DISTINCT customer_id … WHERE direction=?` (סריקה מלאה), ועוד 17ms בספירת needs_owner=1
            # (גם /owner/inbox). ה-SQL עצמו לא השתנה. customer_id **ראשון**: אינדקס שמתחיל ב-direction נבחר
            # (בלי ANALYZE) גם לשאילתות לפי message_id ⇒ ערוצי היוצאים ב-/dashboard קפצו 6 ⇒ 134ms.
            "CREATE INDEX IF NOT EXISTS ix_msg_cust_dir ON messages(customer_id, direction);"
            "CREATE INDEX IF NOT EXISTS ix_msg_owner ON messages(id) WHERE needs_owner=1;"
            # דוח מסירה (DLR) מחפש את ההודעה לפי provider+provider_id — סריקה מלאה לכל דיווח
            "CREATE INDEX IF NOT EXISTS ix_msg_provider ON messages(provider_id, provider) "
            "WHERE provider_id IS NOT NULL;")
        if "episode_since" not in cols:   # תחילת «אפיזודת החוב» הנוכחית של הלקוח (סולם 3 התזכורות)
            self.conn.execute("ALTER TABLE customers ADD COLUMN episode_since TEXT")
        self.conn.commit()
        # טוקני הסרה: נשמר רק sha256 (דליפת DB ⇒ אין קישורי הסרה פעילים בידי תוקף)
        self.conn.executescript(
            "CREATE TABLE IF NOT EXISTS link_tokens (token_hash TEXT PRIMARY KEY, "
            "customer_id INTEGER NOT NULL REFERENCES customers(id), kind TEXT NOT NULL, "
            "created_at TEXT NOT NULL);")
        # מיגרציה: טוקנים ישנים (plaintext ב-customers.unsub_token) ⇒ hash, והעמודה מתרוקנת
        for cid, tok in self.conn.execute(
                "SELECT id, unsub_token FROM customers WHERE unsub_token IS NOT NULL").fetchall():
            self.conn.execute("INSERT OR IGNORE INTO link_tokens(token_hash,customer_id,kind,created_at) "
                              "VALUES(?,?, 'unsub', '')", (token_hash(tok), cid))
        self.conn.execute("UPDATE customers SET unsub_token=NULL WHERE unsub_token IS NOT NULL")
        # מנהל 457 (מבקר 281🟠): לאן נשלח הקישור — גיבובי הכתובות (addr_hash, בלי PII גלוי) של הלקוח ברגע יצירת
        # הטוקן. NULL (טוקן ישן) ⇒ ההתנהגות הקודמת.
        if "sent_to" not in {r[1] for r in self.conn.execute("PRAGMA table_info(link_tokens)")}:
            self.conn.execute("ALTER TABLE link_tokens ADD COLUMN sent_to TEXT")
        self.conn.commit()
        if enc and on_disk:   # אימות אמיתי: הקובץ שנכתב אינו SQLite גלוי
            dbcrypt.assert_encrypted_file(disk_path)
        self.lock = threading.RLock()
        self._batch_depth = 0

    def q(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, args).fetchall()

    def one(self, sql: str, args: tuple = ()) -> sqlite3.Row | None:
        rows = self.q(sql, args)
        return rows[0] if rows else None

    def scrub(self) -> None:
        """VACUUM: בונה את הקובץ מחדש ⇒ דורס גם דפים פנויים וגם שטח פנוי בתוך דפים חיים
        (שם נשארו השאריות — `freelist_count` היה 0)."""
        with self.lock:
            self.conn.commit()
            self.conn.execute("VACUUM")

    def ensure_table(self, ddl: str) -> None:
        """מנהל 434 (מבקר 263ב🟠): DDL של מודול («CREATE TABLE IF NOT EXISTS …», משפט אחד) בלי לגעת בטרנזקציה
        של thread אחר. `executescript` מבצע COMMIT לטרנזקציה הפתוחה על החיבור המשותף ⇒ `GET /dsr` במקביל
        ל-`batch()` של סנכרון/ייבוא התחייב בחצי-טרנזקציה. כאן: תחת ה-lock, `execute` (לא commit מרומז),
        ו-commit רק כשאיננו בתוך batch (בתוך batch — ה-DDL חלק מהטרנזקציה ונופל/נשמר איתה)."""
        with self.lock:
            self.conn.execute(ddl)
            if not self._batch_depth:
                self.conn.commit()

    @property
    def in_batch(self) -> bool:
        """האם יש כרגע `batch()` פתוח (בכל thread — החיבור משותף, ה-lock RLock)."""
        return self._batch_depth > 0

    @contextmanager
    def batch(self) -> Iterator[None]:
        """critic סבב 37: טרנזקציה אחת לכמה כתיבות (`x` לא עושה commit בפנים). כשל ⇒ rollback של הכול.
        purge_closed עשה commit לכל כתיבה: 2,500 חובות = 4.7 שנ׳, ונפילה באמצע השאירה לקוח חצי-מותמם."""
        with self.lock:
            outer = self._batch_depth == 0
            if outer:
                self.conn.commit()          # לא בולעים כתיבות קודמות לתוך ה-rollback
            self._batch_depth += 1
            try:
                yield
            except BaseException:
                self._batch_depth -= 1
                if outer:
                    self.conn.rollback()
                raise
            self._batch_depth -= 1
            if outer:
                self.conn.commit()

    def update(self, sql: str, args: tuple = ()) -> int:
        """כמו x, אבל מחזיר כמה שורות השתנו (לתפיסה אטומית: «עדכן אם עדיין X»)."""
        with self.lock:
            cur = self.conn.execute(sql, args)
            if not self._batch_depth:
                self.conn.commit()
            return cur.rowcount

    def x(self, sql: str, args: tuple = ()) -> int:
        with self.lock:
            cur = self.conn.execute(sql, args)
            if not self._batch_depth:
                self.conn.commit()
            return cur.lastrowid or 0
