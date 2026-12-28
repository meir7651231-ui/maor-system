"""שער המעבר לשליחה אמיתית: מה עוד חסר כדי ש«גבי» ישלח SMS/מייל אמיתי. טהור, בלי רשת.

היום השער **סגור**, וכל תנאי שלא מתקיים מופיע ברשימה עם מה צריך לעשות. השער לא פותח שום דבר
בעצמו: גם כשהרשימה ריקה, המעבר לשליחה אמיתית הוא שינוי קוד מכוון (ALLOWED_SEND_MODES,
CONTRACT_VERIFIED_019) באישור מאיר. התפקיד שלו: שאף אחד לא ישכח תנאי ביום המעבר.

    python3 -m app.golive [--gi-report sandbox-report.json] [--sms-report 019-report.json]
קוד יציאה: 0 = אין חוסמים · 1 = יש חוסמים.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Mapping
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import codemark, config, legal, secretbox
from .integrations import sms


def _report_blocker(path: str | None, *, name: str, want_target: str, how: str,
                    required: tuple[str, ...] = (), max_age_days: int | None = None,
                    now: datetime | None = None, code_mark: str | None = None) -> str | None:
    if not path:
        return f"{name}: אין דוח. {how}"
    p = Path(path)
    if not p.is_file():
        return f"{name}: הקובץ {path} לא קיים. {how}"
    try:
        rep: Any = json.loads(p.read_text("utf-8"))
    except (OSError, ValueError) as e:
        return f"{name}: הדוח לא קריא ({e})"
    # מנהל 745 (מבקר 490 ZZZZZZZZZ): השער היה fail-open — חסם רק על «FAIL» מדויק, ולכן דוח ריק / SKIP בלבד /
    # «fail» קטן שחרר שליחה אמיתית בלי שאף בדיקת חוזה עברה. מעכשיו משחרר רק דוח-אובייקט עם PASS אחד לפחות,
    # אפס FAIL (בכל רישיות) ואפס סטטוס לא מוכר; כל מבנה אחר ⇒ חסם עם הסבר, לא קריסה.
    if not isinstance(rep, dict):
        return f"{name}: הדוח אינו במבנה הצפוי (אובייקט JSON עם target ו-checks). {how}"
    if want_target not in str(rep.get("target", "")):
        return f"{name}: הדוח רץ מול {rep.get('target')!r}, לא מול {want_target}. {how}"
    checks = rep.get("checks")
    if not isinstance(checks, list) or not checks:
        return f"{name}: אין בדוח אף בדיקה. {how}"
    fails: list[str] = []
    unknown: list[str] = []
    passed = 0
    by_id: dict[str, set[str]] = {}
    for i, c in enumerate(checks):
        cid = str(c.get("id", i)) if isinstance(c, dict) else str(i)
        raw = c.get("status") if isinstance(c, dict) else None
        status = raw.strip().upper() if isinstance(raw, str) else ""
        by_id.setdefault(cid, set()).add(status)
        if status == "FAIL":
            fails.append(cid)
        elif status == "PASS":
            passed += 1
        elif status not in _REPORT_NEUTRAL:
            unknown.append(cid)
    if fails:
        return f"{name}: יש FAIL בדוח: {', '.join(fails)}"
    if unknown:
        return f"{name}: בדיקות בדוח בלי סטטוס מוכר (PASS / GAP / FAIL / SKIP): {', '.join(unknown)}. {how}"
    if not passed:
        return f"{name}: אף בדיקה בדוח לא עברה בפועל (הכול דולג). {how}"
    # מנהל 746: PASS יחיד על בדיקה שולית שחרר את השער גם כשבדיקת הליבה דולגה / חסרה / GAP, ודוח בן חצי שנה
    # שחרר כמו דוח מהבוקר. מעכשיו: כל בדיקת-חובה חייבת להופיע בדוח וכל המופעים שלה PASS, ולדוח יש תוקף.
    not_passed = [r for r in required if by_id.get(r) != {"PASS"}]
    if not_passed:
        return (f"{name}: בדיקות חובה שלא עברו (חסרות בדוח / דולגו / GAP): {', '.join(not_passed)}. {how}")
    if max_age_days is not None:
        started = _parse_started(rep.get("started"))
        if started is None:
            return f"{name}: אין בדוח מועד ריצה קריא (started) ⇒ אי אפשר לדעת שהוא עדכני. {how}"
        age = (now or datetime.now()) - started
        if age < -_CLOCK_SLACK:
            return f"{name}: מועד הריצה בדוח ({started:%Y-%m-%d}) בעתיד ⇒ הדוח לא אמין. {how}"
        if age > timedelta(days=max_age_days):
            return (f"{name}: הדוח ישן מדי — רץ ב-{started:%Y-%m-%d}, לפני {age.days} ימים "
                    f"(התוקף {max_age_days} ימים). {how}")
    # מנהל 761 (ℹ️ של 746): הדוח לא היה קשור לקוד. דוח נקי שרץ לפני תיקון ב-client שחרר גם את הקוד המתוקן,
    # שאף אחד לא בדק מול הספק. מעכשיו הדוח נושא טביעה של קובצי החיבור (app/codemark.py) והיא חייבת להיות
    # זהה לקוד שעל הדיסק. None ⇒ לא נבדק (קוראים ישנים של הפונקציה).
    if code_mark is not None:
        got = rep.get("code")
        if not code_mark:
            return f"{name}: אי אפשר לחשב את טביעת הקוד המקומי (קובץ חיבור חסר או לא נקרא) ⇒ אין למה להשוות את הדוח"
        if not isinstance(got, str) or not got.strip():
            return f"{name}: אין בדוח טביעת קוד (code) ⇒ אי אפשר לדעת על איזה קוד הוא רץ. {how}"
        if got.strip().lower() != code_mark:
            return (f"{name}: קוד החיבור השתנה מאז שהדוח רץ{_commit_note(rep.get('commit'))} "
                    f"⇒ הדוח לא מוכיח את הקוד הנוכחי. {how}")
    return None


def _commit_note(raw: Any) -> str:
    """« (הדוח רץ על commit abc1234…)» אם בדוח יש commit תקין; אחרת ריק. ערך מהקובץ ⇒ רק hex מודפס."""
    if isinstance(raw, str) and re.fullmatch(r"[0-9a-fA-F]{7,64}", raw.strip()):
        return f" (הדוח רץ על commit {raw.strip()[:12].lower()})"
    return ""


def _parse_started(raw: Any) -> datetime | None:
    """מועד הריצה כפי שהסקריפטים כותבים (שעון מקומי, «YYYY-MM-DD HH:MM:SS»). כל דבר אחר ⇒ None."""
    if not isinstance(raw, str):
        return None
    try:
        return datetime.strptime(raw.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


# תוקף דוח חוזה: ספק שמשנה API בלי הודעה ⇒ דוח ישן לא מוכיח כלום על היום
REPORT_MAX_AGE_DAYS = 30
_CLOCK_SLACK = timedelta(days=1)          # הפרש שעונים / אזור זמן בין המכונה שהריצה למכונה שבודקת
# בדיקות שבלעדיהן הדוח לא מוכיח את נתיב הליבה. המזהים = scripts/*_contract_check.py (נעול בבדיקה).
REQUIRED_GI_CHECKS = ("token_ok", "search_shape", "doc_get", "map_all", "iter_open")
REQUIRED_019_CHECKS = ("real_test_ok", "real_bad_token")


# סטטוסים שאינם חוסמים ואינם נספרים כ«עבר» (scripts/*_contract_check.py: PASS | GAP | FAIL | SKIP)
_REPORT_NEUTRAL = frozenset({"GAP", "SKIP"})


SIGNOFF_PATH = Path(__file__).resolve().parents[1] / "legal" / "SIGNOFF.json"
# שאלות עו״ד שבלעדיהן אין בטא (legal/LAWYER-BRIEF.md). מספור לפי legal/LAWYER-QUESTIONS.md
REQUIRED_LAWYER_QUESTIONS = (32, 9, 11, 1, 2, 17, 20, 23)


def legal_signoff_blockers(signoff: Mapping[str, Any] | None = None) -> list[str]:
    """תנאים משפטיים שאינם בקוד: DPA חתום ותשובות עו״ד. נקרא מ-legal/SIGNOFF.json."""
    if signoff is None:
        try:
            signoff = json.loads(SIGNOFF_PATH.read_text("utf-8"))
        except (OSError, ValueError) as e:
            return [f"משפטי: legal/SIGNOFF.json חסר או לא קריא ({type(e).__name__})"]
    out: list[str] = []
    if not str(signoff.get("lawyer_name", "")).strip():
        out.append("משפטי: אין עו״ד שבדק (legal/SIGNOFF.json lawyer_name). התיק: legal/LAWYER-BRIEF.md")
    if signoff.get("dpa_signed") is not True:
        out.append("משפטי: הסכם עיבוד מידע לא חתום (legal/DPA.md, SIGNOFF.json dpa_signed)")
    got = {int(q) for q in signoff.get("answered_questions", []) if str(q).isdigit()}
    missing = [q for q in REQUIRED_LAWYER_QUESTIONS if q not in got]
    if missing:
        out.append("משפטי: שאלות עו״ד בלי תשובה: " + ", ".join(map(str, missing))
                   + " (legal/LAWYER-QUESTIONS.md)")
    return out


def real_send_blockers(settings: config.Settings, *, now: datetime | None = None,
                       gi_report: str | None = None,
                       sms_report: str | None = None,
                       operator: Mapping[str, str] | None = None,
                       signoff: Mapping[str, Any] | None = None,
                       verified_019: bool | None = None,
                       allowed_send_modes: set[str] | None = None,
                       master_keys: str | None = None,
                       sender_rejected: bool = False,
                       code_marks: Mapping[str, str] | None = None) -> list[str]:
    """רשימת החוסמים. ריקה ⇒ אפשר להתחיל את שינוי הקוד המכוון למעבר (באישור מאיר)."""
    out: list[str] = []
    modes = config.ALLOWED_SEND_MODES if allowed_send_modes is None else allowed_send_modes
    if modes <= {"dry_run"}:
        out.append("קוד: שליחה אמיתית חסומה (config.ALLOWED_SEND_MODES = dry_run בלבד). "
                   "פותחים רק בשינוי קוד מכוון, אחרי שכל השאר סגור")
    v019 = sms.CONTRACT_VERIFIED_019 if verified_019 is None else verified_019
    if not v019:
        out.append("019: החוזה לא מאומת (CONTRACT_VERIFIED_019=False). צריך מסמך API רשמי, "
                   "חשבון בדיקה, והרצה נקייה של scripts/sms019_contract_check.py --test-endpoint")
    # הכרעת Grok 5.12: שם השולח ב-SMS = העסק (הנושה). ריק / שם הפלטפורמה / התחזות ⇒ אין מעבר לשליחה אמיתית
    from . import compliance
    sid = (settings.sms_sender_id or "").strip()
    bad_sid = compliance.sender_id_violations(sid) if sid else ["empty"]
    if bad_sid:
        out.append(f"משפטי: שם השולח ב-SMS ({sid or 'ריק'}) אינו שם העסק/הנושה ({', '.join(bad_sid)}). "
                   "SMS_SENDER_ID = שם העסק באותיות לטיניות, לא «Gabi» ולא גוף אחר (team/legal-findings.md)")
    else:
        from . import settings_api
        if not settings_api.sender_verified(settings):
            # R5/H3: בלי אימות אצל הספק ה-SMS חסום בשער השליחה (מייל במקום) — לפני מעבר, לאמת את השם
            out.append(f"019: שם השולח ב-SMS ({sid}) לא אומת אצל הספק (SMS_SENDER_VERIFIED). עד האימות לא יוצא SMS")
        elif sender_rejected:
            # R5/H3 (הכרעת Grok 28.12): failed חוסם כמו pending — הספק דחה את השם בשליחה (sender_status=failed)
            out.append(f"019: ספק ה-SMS דחה את שם השולח ({sid}) בשליחה (sender_status=failed). "
                       "לבדוק את הרישום אצל הספק ולסמן אימות מחדש. עד אז לא יוצא SMS")
    op = legal.OPERATOR if operator is None else operator
    ph = [k for k, v in op.items() if "placeholder" in v.lower() or not v.strip()]
    if ph:
        out.append(f"משפטי: פרטי החברה המפעילה הם placeholder ({', '.join(ph)}). "
                   "צריך ישות מפעילה ואישור עו״ד (app/legal.py)")
    elif operator is None:   # פרטים אמיתיים בסביבה, אבל קבצים סטטיים עוד מראים placeholder
        left = legal.static_placeholder_files()
        if left:
            out.append(f"משפטי: פרטי המפעיל מוגדרים, אבל {len(left)} קבצים עדיין placeholder: "
                       + ", ".join(left) + " (legal/OPERATOR-PLACEHOLDERS.md)")
    out += legal_signoff_blockers(signoff)
    if ".example" in settings.public_base_url or not settings.public_base_url.startswith("https://"):
        out.append(f"דומיין: PUBLIC_BASE_URL={settings.public_base_url}. צריך דומיין אמיתי ב-https "
                   "(הקישור הקצר ב-SMS והסרה במייל עוברים דרכו)")
    # QA (גבי בדיקות): שלושה תנאים שהשער לא בדק
    keys = os.environ.get(secretbox.ENV_VAR, "") if master_keys is None else master_keys
    try:
        secretbox.SecretBox.from_spec(keys) if keys.strip() else None
        keys_ok = bool(keys.strip())
    except secretbox.SecretError:
        keys_ok = False
    if not keys_ok:
        out.append(f"הצפנה: {secretbox.ENV_VAR} חסר או לא תקין. בלעדיו אי אפשר לשמור את מפתחות "
                   "העסק (חשבונית ירוקה/019/SMTP) מוצפנים ב-app/business_secrets.py")
    if "email" in settings.channels:
        dom = settings.email_from.rpartition("@")[2].lower()
        if not dom or dom.endswith((".example", "example.com")):
            out.append(f"מייל: EMAIL_FROM={settings.email_from}. צריך כתובת על דומיין אמיתי "
                       "עם SPF/DKIM/DMARC (רשימת הבדיקה ב-team/qa.md)")
    missing = [n for n, v in (("SMS_WEBHOOK_KEY", settings.sms_webhook_key if "sms" in
                                settings.channels else "x"),
                               ("EMAIL_WEBHOOK_KEY", settings.email_webhook_key if "email" in
                                settings.channels else "x")) if not v]
    if missing:
        out.append(f"תשובות לקוחות: {', '.join(missing)} חסר ⇒ ה-webhook סגור, ו«הסר» שהלקוח "
                   "משיב לא מגיע למערכת (חובה לפי 30א)")
    host = settings.smtp_host
    if not host or host == "smtp.example" or host.endswith(".example"):
        out.append("מייל: אין שרת SMTP אמיתי (SMTP_HOST). המשתמש והסיסמה ייכנסו דרך secretbox, "
                   "לא כמשתני סביבה גלויים")
    marks = code_marks if code_marks is not None else {k: codemark.code_mark(k) for k in codemark.CONTRACT_CODE}
    b = _report_blocker(gi_report, name="חשבונית ירוקה", want_target="sandbox",
                        how="מריצים scripts/gi_contract_check.py --sandbox --json <קובץ>",
                        required=REQUIRED_GI_CHECKS, max_age_days=REPORT_MAX_AGE_DAYS, now=now,
                        code_mark=marks.get("gi", ""))
    if b:
        out.append(b)
    b = _report_blocker(sms_report, name="019", want_target="019 האמיתי",
                        how="מריצים scripts/sms019_contract_check.py --test-endpoint --json <קובץ>",
                        required=REQUIRED_019_CHECKS, max_age_days=REPORT_MAX_AGE_DAYS, now=now,
                        code_mark=marks.get("019", ""))
    if b:
        out.append(b)
    return out


# מי מזיז כל חוסם. היעד לפני השקה: כל חוסם שנשאר הוא של מאיר (הרשמה/תשלום/חתימה/הכרעה).
# קטגוריה חדשה שהצוות יכול לסגור לבד ⇒ "צוות", ו-tests/test_golive_owners.py ייכשל עד שנסגור אותה.
BLOCKER_OWNERS: dict[str, tuple[str, str]] = {
    "קוד": ("מאיר", "אישור מפורש לשינוי הקוד שפותח שליחה אמיתית"),
    "019": ("מאיר", "חשבון בדיקה ב-019 + מסמך API רשמי"),
    "משפטי": ("מאיר", "ישות מפעילה, עו״ד, חתימה על DPA"),
    "דומיין": ("מאיר", "רכישת דומיין"),
    "הצפנה": ("מאיר", "שרת פריסה (אחסון) שבו יוגדר מפתח האב — המפתח עצמו נוצר אוטומטית"),
    "מייל": ("מאיר", "דומיין + ספק SMTP (הרשמה)"),
    "תשובות לקוחות": ("מאיר", "כתובת ציבורית (דומיין + אחסון) שאליה 019 והמייל ישלחו תשובות"),
    "חשבונית ירוקה": ("מאיר", "הרשמה ל-sandbox של morning"),
}


def sender_rejected_in_db(s: config.Settings) -> bool:
    """R5/H3: דגל הדחייה (`sms_sender_rejected` ב-business_settings) לשם הנוכחי. אין DB / אין טבלה ⇒ False."""
    import json
    import os
    import sqlite3
    if not s.db_path or s.db_path == ":memory:" or not os.path.exists(s.db_path):
        return False
    try:
        with sqlite3.connect(f"file:{s.db_path}?mode=ro", uri=True) as c:
            row = c.execute("SELECT value FROM business_settings WHERE key='sms_sender_rejected'").fetchone()
        rej = json.loads(row[0]) if row else None
    except (sqlite3.Error, ValueError, TypeError):
        return False
    return isinstance(rej, dict) and str(rej.get("name") or "").strip() == (s.sms_sender_id or "").strip()


def blocker_owner(blocker: str) -> tuple[str, str]:
    """(מי, מה צריך ממנו). קטגוריה לא ידועה ⇒ ('לא מסווג', ...) — נתפס בבדיקה."""
    cat = blocker.split(":", 1)[0].strip()
    return BLOCKER_OWNERS.get(cat, ("לא מסווג", f"קטגוריה חדשה: {cat!r} — להוסיף ל-BLOCKER_OWNERS"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="שער המעבר לשליחה אמיתית — מה חסר")
    ap.add_argument("--gi-report", default="")
    ap.add_argument("--sms-report", default="")
    a = ap.parse_args(argv)
    s = config.load_settings()
    blockers = real_send_blockers(s, gi_report=a.gi_report or None, sms_report=a.sms_report or None,
                                  sender_rejected=sender_rejected_in_db(s))
    if not blockers:
        print("✅ אין חוסמים. המעבר עצמו = שינוי קוד מכוון באישור מאיר.")
        return 0
    print(f"🔒 השער סגור. {len(blockers)} חוסמים:")
    for i, b in enumerate(blockers, 1):
        who, what = blocker_owner(b)
        print(f"  {i}. [{who}: {what}] {b}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
