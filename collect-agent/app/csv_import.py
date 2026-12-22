"""ייבוא חשבוניות פתוחות מ-CSV — חלופה ל-API (הכרעת מאיר 6.11: «API תחילה ו-CSV חלופה»).

טהור (בלי DB). מקבל ייצוא של morning/Excel בעברית או באנגלית. כל שורה נבדקת לבד; שורה פסולה
לא מפילה את הקובץ אלא מוחזרת כשגיאה עם מספר השורה. חשבונית מ-CSV מסומנת source='csv'
⇒ ר-4: אין לה רענון API, ולכן היא תקפה לשליחה רק 24 שעות מהייבוא (service._refresh_before_send).
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from .contact import clean_email, is_il_mobile, normalize_il_phone
from .greeninvoice import DEFAULT_TERMS_DAYS, MAX_TERMS_DAYS, Invoice, as_of, issued_in_far_future
from .integrations.base import parse_amount_agorot, parse_currency
from .security import DOC_NUMBER_MAX, clean_doc_number

MAX_BYTES = 2_000_000
MAX_ROWS = 5_000

COLUMNS: dict[str, tuple[str, ...]] = {
    "number": ("מספר מסמך", "מספר חשבונית", "מס' מסמך", "number", "invoice", "invoice number"),
    "client": ("שם לקוח", "לקוח", "client", "customer", "name"),
    "phone": ("טלפון", "נייד", "phone", "mobile"),
    # מנהל 673: איש הקשר במסמך (לא שם הלקוח) — רק כשיש עמודה מפורשת; «contact» לבד עמום (טלפון?) ⇒ לא
    "contact": ("איש קשר", "שם איש קשר", "איש הקשר", "שם איש הקשר", "contact person", "contact name"),
    "email": ("מייל", "אימייל", "דוא\"ל", "email", "e-mail"),
    "amount": ("יתרה לתשלום", "יתרה", "amount due", "balance", "סכום", "סה\"כ", "amount", "total"),
    "issued": ("תאריך", "תאריך מסמך", "date", "issued"),
    # מנהל 681 (מבקר 437 · VVVVVVV): «תאריך פירעון» / «מועד פירעון» — השם המקובל בייצוא הנהלת חשבונות בישראל —
    # לא זוהה ⇒ ייבוא «מוצלח» בלי מועד ובלי תזכורות. גם בכתיב חסר («פרעון») ו«לתשלום עד». לא «תאריך תשלום»:
    # עמום (יכול להיות היום שבו שולם) ⇒ לא ברשימה הזו; מפורש כמועד רק לפי הנתונים (`_guess_due_column`), אחרת `no_due`.
    "due": ("תאריך לתשלום", "מועד תשלום", "due", "due date",
            "תאריך פירעון", "מועד פירעון", "תאריך פרעון", "מועד פרעון", "מועד לתשלום", "לתשלום עד",
            "תאריך אחרון לתשלום", "payment due", "payment due date", "pay by"),
    "currency": ("מטבע", "currency"),
    "status": ("סטטוס", "status"),
    # מנהל 379: סוג המסמך — קבלה / זיכוי / הצעת מחיר / תעודת משלוח אינם חוב (ראו `_doctype_block`)
    "doctype": ("סוג מסמך", "סוג המסמך", "סוג", "document type", "doc type", "doctype", "type"),
    # מנהל 370: סכום ששולם לצד סכום ברוטו (בלי עמודת יתרה) ⇒ לא דורשים את מה ששולם (ראו `_paid_conflict`)
    # מבקר 215: גם «שולם עד כה» / «התקבל» / «Amount Received» / «Payments» וכו׳; שמות אחרים ⇒ `_paid_like`
    "paid": ("סכום ששולם", "שולם", "תקבולים", "זכות", "paid", "amount paid", "paid amount",
             "שולם עד כה", "שולם עד היום", "התקבל", "נתקבל", "סכום שהתקבל", "סכום שנתקבל", "תקבול",
             "amount received", "received", "paid to date", "payments", "payments received", "total paid"),
}
# שמות עמודת סכום שהם כבר נטו (אחרי תשלומים) — עמודת «שולם» לצידם לא משנה דבר
BALANCE_NAMES = ("יתרה לתשלום", "יתרה", "amount due", "balance")
DEBIT_CREDIT_HINT = (" — בקובץ יש עמודות חובה/זכות: צריך עמודת «יתרה לתשלום» לכל חשבונית"
                     " (ייצוא «חשבוניות פתוחות», לא כרטסת)")
CLOSED_STATUSES = {"סגור", "שולם", "נסגר", "מבוטל", "closed", "paid", "cancelled", "canceled",
                   # מנהל 372: נקבה/מלא/void — היו נקלטים כחוב פתוח ⇒ תזכורת על חשבונית ששולמה
                   "סגורה", "נסגרה", "שולמה", "מבוטלת", "בוטל", "בוטלה", "שולם במלואו", "שולמה במלואה",
                   "שולם במלואה", "paid in full", "fully paid", "paid-in-full", "void", "voided", "settled"}
# מבקר 557 (GGGGGGGGGGGG): סטטוסי ביטול (תת-קבוצה של CLOSED_STATUSES) — לא נספרים «נגבה»
CANCELLED_STATUSES = {"מבוטל", "מבוטלת", "בוטל", "בוטלה", "cancelled", "canceled", "void", "voided"}
PARTIAL_MSG = ("החשבונית מסומנת «{}» ועמודת הסכום היא סכום המסמך, לא היתרה — לא נקלטה, כדי לא לדרוש"
               " סכום ששולם. ייצאו עם עמודת «יתרה לתשלום»")


@dataclass
class CsvResult:
    invoices: list[Invoice] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    credits: list[Invoice] = field(default_factory=list)   # critic סבב 35: יתרה שלילית = זיכוי ⇒ לבדיקה
    date_order: str = "dmy"                                # הפעלה 112: dmy / mdy / mixed (זוהה מהקובץ)
    # מנהל 374 (מבקר 217): מספרי מסמך שהקובץ מסמן סגורים («שולם»/«מבוטל») או ביתרה 0 ⇒ הייבוא סוגר את הקיימת
    closed: list[str] = field(default_factory=list)
    cancelled: list[str] = field(default_factory=list)   # מבקר 557: תת-קבוצה של closed — ביטול, לא תשלום
    # מנהל 681 → חיבורים (הכרעה 8.12): שם העמודה העמומה שפורשה כמועד («תאריך תשלום»), או "" ⇒ גלוי לבעל העסק
    due_guessed: str = ""
    # QA 21.12 §1א: מספר מסמך ⇒ כל המספרים התקינים בתא, כשיש יותר מאחד. הייבוא מעדיף מספר שכבר רשום ללקוח/ה
    # באותו שם (אחרת סדר שונה בתא יצר לקוח כפול והעביר אליו את החשבונית).
    phone_options: dict[str, list[str]] = field(default_factory=dict)


_DMY = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})$")
_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?$")
MIN_YEAR, MAX_YEAR = 2000, 2099      # הפעלה 112: "01/10/0226" (שגיאת הקלדה) היה חוב "באיחור" של 1,800 שנה


def _day_month(v: str) -> tuple[int, int] | None:
    """שני השדות הראשונים של תאריך עם לוכסן/נקודה/מקף (בלי לפרש מי יום ומי חודש)."""
    m = _DMY.match((v or "").strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def detect_date_order(values: list[str]) -> str:
    """הפעלה 112: קובץ מ-Excel באנגלית (MM/DD) נקרא בשקט כ-DD/MM ⇒ "03/05/2026" (5 במרץ)
    נקלט כ-3 במאי ⇒ תזכורת יוצאת חודשיים לפני/אחרי המועד. ההחלטה פר-קובץ, לפי ראיה חד-משמעית:
    שדה ראשון > 12 ⇒ DMY · שדה שני > 12 ⇒ MDY · שתיהן ⇒ "mixed" (תאריך דו-משמעי נדחה).
    בלי ראיה ⇒ DMY (ברירת המחדל הישראלית)."""
    dmy = mdy = False
    for v in values:
        dm = _day_month(v)
        if not dm:
            continue
        a, b = dm
        if a > 12 >= b:
            dmy = True
        elif b > 12 >= a:
            mdy = True
    if dmy and mdy:
        return "mixed"
    return "mdy" if mdy else "dmy"


def _parse_date(v: str, order: str = "dmy") -> date | None:
    v = (v or "").strip()
    if not v:
        return None
    try:
        m = _ISO.match(v)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            m = _DMY.match(v)
            if not m:
                raise ValueError
            a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if len(m.group(3)) == 2:
                y += 2000
            if order == "mixed" and a <= 12 and b <= 12 and a != b:
                raise ValueError(f"תאריך דו-משמעי: {v} (בקובץ יש גם DD/MM וגם MM/DD) — "
                                 "כתבו אותו כ-YYYY-MM-DD")
            d, mo = (b, a) if order == "mdy" else (a, b)
            if order == "mixed" and b > 12:
                d, mo = b, a
        if not MIN_YEAR <= y <= MAX_YEAR:
            raise ValueError(f"שנה לא סבירה בתאריך: {v}")
        return date(y, mo, d)
    except ValueError as e:
        if str(e).startswith(("תאריך דו-משמעי", "שנה לא סבירה")):
            raise
        raise ValueError(f"תאריך לא תקין: {v}") from None


def _agorot(v: str) -> int:
    # מבקר סבב 3: "Infinity"/"NaN" הפילו את הייבוא; סכום לא סביר (מעל 100 מיליון ₪) נדחה.
    # הפעלה 111: אותו מפענח כמו במקורות ה-API. קודם כל פסיק נמחק ⇒ "1200,50" יובא כ-120,050 ₪
    # ו-"1.200,50" כ-1.20 ₪. עכשיו פסיק מותר רק כמפריד אלפים, אחרת השורה נדחית עם הודעה.
    return _amount_cell(v)[0]


# הפעלה 369 (חיבורים): ייצוא חשבונאי (Excel «חשבונאות», חשבשבת, פריוריטי) כותב שלילי כ-«(500)» או «500-»,
# ולפעמים מטבע בתוך התא («1,200 ש"ח», «$500»). קודם: «(500)»/«500-»/«ש"ח» ⇒ «סכום לא תקין» ⇒ זיכוי נעלם
# מרשימת הבדיקה, וקובץ שכולו בפורמט הזה נדחה כולו. וגם: «₪500» בשורה שעמודת המטבע שלה USD נקלט בשקט
# כ-500 דולר. עכשיו: סוגריים / מינוס בסוף = שלילי ⇒ זיכוי (לבדיקה, אף פעם לא חוב); סימן כפול
# («(-500)», «-500-») ⇒ שגיאה; סימן מטבע בתא נבדק מול עמודת המטבע — סתירה ⇒ שגיאה גלויה, בלי ניחוש.
_CELL_INVISIBLE = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c", "\ufeff", "\u2066", "\u2067", "\u2068",
                   "\u2069", "\u061c")
# מנהל 370: Excel ב-Mac / Numbers / העתקה מ-Word כותבים מינוס כ-U+2212 או מקף לא-ASCII («−500», «500–»).
# קודם ⇒ «סכום לא תקין» ⇒ הזיכוי נעלם מרשימת הבדיקה (כמו 369). מקף ארוך «—» לא כלול: משמש כ«אין ערך».
_MINUS_LIKE = str.maketrans({"\u2212": "-", "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
                             "\ufe63": "-", "\uff0d": "-"})
_CUR_MARK = re.compile(r'^([+-]?)\s*(?:US\$|₪|\$|€|£|ש["״\'׳]?ח|NIS|ILS|USD|EUR|GBP)', re.I)
_CUR_MARK_END = re.compile(r'(?:US\$|₪|\$|€|£|ש["״\'׳]?ח|NIS|ILS|USD|EUR|GBP)$', re.I)


def _mark_currency(m: str) -> str:
    m = m.upper() if m.isascii() else m
    return parse_currency(m.replace("׳", "'"))


_DOT_THOUSANDS = re.compile(r"[+-]?[1-9]\d{0,2}\.\d{3}")
# מנהל 532 (מבקר 339 · VV, רגרסיה מ-531): קובץ ERP שמיוצא עם 3 ספרות עשרוניות — «1200.000» לצד «850.500»/«12.000».
# 531 דחה את השורות מתחת ל-1,000 כ«לא חד-משמעי». תא שהנקודה בו חייבת להיות עשרונית (4+ ספרות או אלפים-בפסיק לפני
# «.ddd») מוכיח שבקובץ הזה נקודה = עשרונית ⇒ ההכרעה ברמת הקובץ. קובץ בלי הוכחה כזו ⇒ RR כמו קודם (שגיאה גלויה).
_DOT_DECIMAL_PROOF = re.compile(r"(?<![\d.,])(?:\d{4,}|\d{1,3}(?:,\d{3})+)\.\d{3}(?![\d.,])")


_SHORT_DECIMAL = re.compile(r"\d\.\d{1,2}(?![\d.,])")


def _file_dot_decimal(cells: list[str]) -> bool:
    """קובץ 3-עשרוני אחיד: יש תא-הוכחה, ואין אף תא עם 1–2 ספרות אחרי נקודה («1.20» לצד «1.200» ⇒ לא אחיד ⇒ RR)."""
    return any(_DOT_DECIMAL_PROOF.search(c) for c in cells) and not any(_SHORT_DECIMAL.search(c) for c in cells)


def _amount_cell(v: str, dot_decimal: bool = False) -> tuple[int, str | None]:
    """תא סכום ⇒ (אגורות, מטבע שהופיע בתא או None)."""
    t = v or ""
    for ch in _CELL_INVISIBLE:
        t = t.replace(ch, "")
    t = t.translate(_MINUS_LIKE).replace("\u00a0", " ").replace("\u202f", " ").strip()
    if not t:
        raise ValueError(f"סכום לא תקין: {v}")   # תא ריק = שגיאה, לא 0
    marks: set[str] = set()
    neg = False

    def strip_marks(t: str) -> str:
        while True:
            m = _CUR_MARK.match(t) or _CUR_MARK_END.search(t)
            if not m:
                return t
            if m.re is _CUR_MARK:
                marks.add(_mark_currency(m.group(0)[len(m.group(1)):].strip()))
                t = m.group(1) + t[m.end():].strip()
            else:
                marks.add(_mark_currency(m.group(0)))
                t = t[:m.start()].strip()

    t = strip_marks(t)
    if t.startswith("(") and t.endswith(")"):
        neg = True
        t = strip_marks(t[1:-1].strip())
    # גבי חיבורים (xfail של גבי בדיקות 21.11): «500.-» / «1,200.- ש״ח» = כתיב ישראלי לסכום **שלם** (אין אגורות),
    # לא מינוס בסוף. מאז 369 נקרא כזיכוי ⇒ החשבונית נעלמה מהתזכורות. נקודה מיד לפני המקף, אחרי ספרה ⇒ שלם.
    if re.fullmatch(r"\d[\d,]*\.-", t):
        t = t[:-2]
    elif t.endswith("-") and len(t) > 1:
        if neg:
            raise ValueError(f"סכום לא תקין (סימן שלילי כפול): {v}")
        neg = True
        t = strip_marks(t[:-1].strip())
    if not t or not any(c.isdigit() for c in t):
        raise ValueError(f"סכום לא תקין: {v}")   # «()», «₪», «-» לבד ⇒ שגיאה, לא 0
    if neg and t[0] in "+-":
        raise ValueError(f"סכום לא תקין (סימן שלילי כפול): {v}")
    if "(" in t or ")" in t or t.endswith("-"):
        raise ValueError(f"סכום לא תקין: {v}")
    if len(marks) > 1:
        raise ValueError(f"שני מטבעות שונים בתא הסכום: {v}")
    # מבקר 338 · RR: Excel באזור עברי/אירופאי כותב נקודה כמפריד אלפים — «1.200» / «12.500» / «350.000».
    # קודם נקלט בשקט כ-1.20 / 12.50 / 350 ₪ ⇒ תזכורת על סכום שגוי. סכום בשקלים לא מגיע עם בדיוק 3 ספרות אחרי
    # נקודה יחידה כשלפניה קבוצת-אלפים (1–3 ספרות, בלי אפס מוביל) — זו צורה דו-משמעית ⇒ שגיאה גלויה בשורה,
    # לא ניחוש (הכלל «סכום שגוי בתזכורת גרוע מדילוג»). «2.350.000» כבר נדחה ב-parse_amount_agorot.
    if not dot_decimal and _DOT_THOUSANDS.fullmatch(t):
        raise ValueError(f"סכום לא חד-משמעי (נקודה כמפריד אלפים? כתבו 1200 או 1,200): {v}")
    out = parse_amount_agorot(t, max_agorot=10_000_000_000)
    return (-out if neg else out), (next(iter(marks)) if marks else None)


# הפעלה 114: Excel שומר טלפון כמספר ⇒ האפס המוביל נמחק ('0501234567' ⇒ 501234567, לפעמים '501234567.0').
# קודם המספר נדחה בשקט ⇒ החייב לא קיבל SMS. רק תא של ספרות בלבד, באורך ובקידומת של מספר ישראלי
# בלי האפס (נייד 5X/VoIP 7X = 9 ספרות, נייח 2/3/4/8/9 = 8 ספרות) — ובעמודת טלפון בלבד.
_EXCEL_NUM_PHONE = re.compile(r"(?:[57]\d{8}|[23489]\d{7}|972[2-9]\d{7,8})")


def _csv_phone_one(v: str) -> str:
    s = v.strip()
    m = re.fullmatch(r"(\d+)\.0+", s)
    if m:
        s = m.group(1)
    if _EXCEL_NUM_PHONE.fullmatch(s):
        return s if s.startswith("972") else "0" + s
    return v.strip()


_PHONE_SPLIT = re.compile(r"\s*[/,;|\n]\s*")
# QA 21.12 §1א (Grok): מפרידים נוספים — «050… או 052…», «03… - 050…» (מקף **עם רווחים**; «050-1234567» לא מתפצל),
# ותוויות «טל: 03… נייד: 050…». מוחלפים ב-/ לפני הפיצול. «050 - 1234567» מתפצל לחלקים לא תקינים ⇒ חוזר לתא כולו.
# QA 21.12 (621c423a): גם תווית **בלי נקודתיים** לפני מספר («נייד 050… בית 03…») ו-«or» באנגלית.
_PHONE_LABEL = re.compile(r"(?<![\w])(?:טלפון|טל|נייד|פלאפון|סלולרי|בית|עבודה|משרד|tel|phone|mobile|cell|home|work)"
                          r"(?:\s*[:：.]\s*|\s+(?=[+\d(]))", re.I)
_PHONE_ALT_SEP = re.compile(r"\s+או\s+|\s+or\s+|\s+-\s+|\s+–\s+", re.I)


def _phone_cell_norm(v: str) -> str:
    return _PHONE_ALT_SEP.sub(" / ", _PHONE_LABEL.sub(" / ", v)).strip().strip("/").strip()


def csv_phone_options(v: str) -> list[str]:
    """כל המספרים התקינים בתא (ניידים קודם, לפי הסדר בתא). תא של מספר אחד ⇒ רשימה ריקה (אין בחירה)."""
    s = _phone_cell_norm(v)
    if not _PHONE_SPLIT.search(s):
        return []
    parts = [_csv_phone_one(x) for x in _PHONE_SPLIT.split(s) if x.strip()]
    valid = [x for x in parts if normalize_il_phone(x)]
    return [x for x in valid if is_il_mobile(normalize_il_phone(x))] + \
        [x for x in valid if not is_il_mobile(normalize_il_phone(x))]


def _csv_phone(v: str) -> str:
    """גבי בדיקות 20.12 (דוח §3): תא עם כמה טלפונים («03-5555555 / 050-1234567») ⇒ השורה נדחתה כ«טלפון לא מזוהה»
    אף שיש בו נייד תקין, והלקוח נעלם מהרשימה. עכשיו: תא שאינו מספר אחד תקין מפוצל לפי / , ; | ⇒ הנייד התקין הראשון
    (SMS יוצא רק לנייד), אחרת המספר התקין הראשון (קווי ⇒ מייל), אחרת התא כמו שהוא (השגיאה הקיימת)."""
    one = _csv_phone_one(v)
    if not _PHONE_SPLIT.search(_phone_cell_norm(v)):
        return one
    # אף חלק לא תקין לבדו («050/1234567» — הקו בתוך המספר) ⇒ התא כולו, כמו קודם
    return (csv_phone_options(v) or [one])[0]


def decode(raw: bytes) -> tuple[str, str]:
    """גבי חיבורים (שוק: 30%–50% מהבטא ב-CSV): «שמירה בשם ← CSV» ב-Excel עברי שומר **Windows-1255**,
    ו«טקסט Unicode» שומר UTF-16 עם טאבים. קודם רק UTF-8 נקרא, וכל השאר נדחה עם שגיאת Python באנגלית
    ("'utf-8' codec can't decode byte 0xee"). סדר: BOM ⇒ UTF-8 קפדני ⇒ cp1255 (רק אם יש בו עברית;
    או ₪; אחרת ייתכן שזה קידוד אחר ⇒ שגיאה ברורה בעברית, בלי ניחוש)."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16"), "utf-16"
        except UnicodeDecodeError:
            pass
    else:
        try:
            return raw.decode("utf-8-sig"), "utf-8"
        except UnicodeDecodeError:
            try:
                txt = raw.decode("cp1255")
            except UnicodeDecodeError:
                txt = ""
            if re.search(r"[\u05d0-\u05ea\u20aa]", txt):   # עברית או ₪
                return txt, "cp1255"
    raise ValueError("קידוד הקובץ לא מזוהה. ב-Excel: «שמירה בשם» ← «CSV UTF-8 (מופרד בפסיקים)»")


HEADER_SCAN = 5   # מבקר 211: ייצוא «דוח חשבוניות פתוחות» מתחיל לעיתים בשורת כותרת-דוח / שורה ריקה
REQUIRED = ("number", "client", "amount")
# מנהל 784: ההודעה «חסרות עמודות חובה: amount» הציגה לבעל העסק את המפתח הפנימי באנגלית, בלי לומר איזה שם עמודה
# גבי מחפש ובלי להראות מה הוא קרא מהקובץ. עכשיו: שם עברי + דוגמאות לשמות שנקלטים + העמודות שנמצאו בקובץ.
REQUIRED_HE = {"number": "«מספר חשבונית» (או «מספר מסמך»)",
               "client": "«שם לקוח» (או «לקוח»)",
               "amount": "«סכום» (או «יתרה לתשלום», «סה\"כ», «סה\"כ לתשלום»)"}
FOUND_MAX, FOUND_NAME_MAX = 8, 30


NO_HEADER_ROW = (". נראה שאין בקובץ שורת שמות עמודות: השורה הראשונה נראית כמו נתונים. "
                 "הוסיפו מעליה שורה עם שמות העמודות")


# מנהל 787 (ה«לידיעה» של 786): קובץ שמתחיל בשורת כותרת-דוח («דוח חשבוניות פתוחות») ואחריה נתונים בלי שורת
# שמות ⇒ ההודעה הציגה את כותרת הדוח כ«עמודה שנמצאה» ולא אמרה שחסרה שורת שמות; וכששורת שמות חלקית
# («לקוח», «0-30») הייתה מתחת לכותרת הדוח, הוצגה כותרת הדוח ולא השמות שבאמת נמצאו.
NO_HEADER_AFTER_TITLE = (". נראה שאין בקובץ שורת שמות עמודות: אחרי שורת הכותרת מופיעים מיד הנתונים. "
                         "הוסיפו מעליהם שורה עם שמות העמודות")


def _best_header(text: str, first: list[str], idx: dict[str, int]) -> tuple[list[str], dict[str, int], bool]:
    """(תאי השורה שהכי דומה לשורת שמות, העמודות שזוהו בה, האם אחרי שורת כותרת-דוח באים מיד נתונים).
    סורק את HEADER_SCAN השורות הראשונות כמו `_find_header`; שוויון ⇒ השורה המוקדמת. שום שם לא זוהה באף
    שורה ⇒ השורה הראשונה, והדגל אומר אם אחת השורות שאחריה דמוית-נתון."""
    best, known, nxt = first, idx, None
    for i, line in enumerate(text.split("\n", HEADER_SCAN)[:HEADER_SCAN]):
        if i == 0:
            continue
        cells = next(csv.reader([line.rstrip("\r")], delimiter=_delim(line)), [])
        cols = _header_cols(cells)
        if len(cols) > len(known):
            best, known = cells, cols
        if nxt is None and any(c.strip() for c in cells):
            nxt = cells
    # שורת כותרת-דוח = לכל היותר תא אחד עם תוכן. שורה ראשונה עם כמה תאי טקסט היא שורת שמות לא מוכרים
    # («שם», «עיר», «הערה») ⇒ מוצגת כמו ב-784, גם כשמתחתיה נתונים.
    if known or nxt is None or sum(1 for c in first if c.strip()) > 1:
        return best, known, False
    if any(_data_like(re.sub(r"\s+", " ", _H_MARKS.sub("", c)).strip()) for c in nxt):
        return best, known, True
    # מתחת לכותרת הדוח שורת טקסט עם כמה תאים ⇒ זו שורת השמות (הלא מוכרים), והיא שמוצגת — לא כותרת הדוח
    return (nxt if sum(1 for c in nxt if c.strip()) > 1 else best), known, False


_AGING_RANGE = re.compile(r"^\d+\s*(?:[-\u2013\u2014]\s*\d+|\+)$")


def _header_cols(cells: list[str], cols: dict[str, int] | None = None) -> dict[str, int]:
    """העמודות שזוהו בשורה — לצורך הודעת «חסרות עמודות חובה» בלבד. מבקר 524 (UUUUUUUUUU): בקובץ בלי שורת
    שמות, תא הסטטוס «שולם» / «התקבל» הוא גם שם של עמודת «שולם» ⇒ השורה נחשבה שורת שמות, ונתוני הלקוחה
    הוצגו כ«עמודות שנמצאו». שורה שהשם היחיד שזוהה בה הוא «שולם», ויש בה תא דמוי-נתון שאינו טווח גיול
    («0-30», «90+»), היא שורת נתונים ⇒ שום עמודה לא זוהתה."""
    cols = _columns(cells) if cols is None else cols
    if set(cols) == {"paid"}:
        clean = (re.sub(r"\s+", " ", _H_MARKS.sub("", c)).strip() for c in cells)
        if any(_data_like(t) and not _AGING_RANGE.match(t) for t in clean):
            return {}
    return cols


def _data_like(cell: str) -> bool:
    """תא שנראה כמו נתון ולא כמו שם עמודה: מייל, או שיש בו ספרות לפחות כמספר האותיות
    («1001», «1,200 ₪», «INV-1001», «050-1234567», «1.12.2026»). «עמודה 1» / «טלפון 2» — שם."""
    digits = sum(ch.isdigit() for ch in cell)
    return "@" in cell or (digits > 0 and digits >= sum(ch.isalpha() for ch in cell))


def _found_columns(cells: list[str], recognized: bool = True) -> str:
    """«. העמודות שנמצאו בקובץ: «א», «ב»» — עד FOUND_MAX שמות, כל אחד עד FOUND_NAME_MAX תווים; אין שמות ⇒ ''.
    מבקר 522 (TTTTTTTTTT): בקובץ בלי שורת שמות השורה הראשונה היא חשבונית, והסינון הקודם (רק «@» ו-5+ ספרות)
    הציג «1001», «דנה כהן», «1200» כשמות עמודות. עכשיו: שום שם עמודה לא זוהה בשורה (`recognized=False`)
    ויש בה תא דמוי-נתון ⇒ אומרים שאין שורת שמות, ולא מציגים אף ערך ממנה. כשזוהה שם עמודה כלשהו השורה היא
    שורת שמות (דוח גיול: «לקוח», «0-30», «31-60») ⇒ מוצגת, בלי תאי מייל / 5+ ספרות כמו קודם."""
    names = [t for t in (re.sub(r"\s+", " ", _H_MARKS.sub("", c)).strip() for c in cells) if t]
    if not recognized and any(_data_like(t) for t in names):
        return NO_HEADER_ROW
    names = [t for t in names if "@" not in t and sum(ch.isdigit() for ch in t) < 5]
    if not names:
        return ""
    shown = ", ".join(f"«{n[:FOUND_NAME_MAX]}{'…' if len(n) > FOUND_NAME_MAX else ''}»"
                                         for n in names[:FOUND_MAX])
    more = f" ועוד {len(names) - FOUND_MAX}" if len(names) > FOUND_MAX else ""
    return f". העמודות שנמצאו בקובץ: {shown}{more}"


def _delim(line: str) -> str:
    """המפריד שמופיע בשורה הכי הרבה פעמים (מחוץ למירכאות); תיקו ⇒ פסיק."""
    line = line.rstrip("\r")
    counts = {d: len(next(csv.reader([line], delimiter=d), [])) - 1 for d in (",", ";", "\t")}
    return max(counts, key=lambda d: (counts[d], d == ","))


# מבקר 215🟠 (הפעלה 371): רשימה סגורה של שמות «שולם» פספסה ניסוחים נפוצים ⇒ סכום ברוטו נקלט כחוב מלא.
# שם עמודה שלא זוהה, שיש בו מילת תשלום-שהתקבל ⇒ עמודת «שולם». לא: שלילה («לא שולם», «unpaid» = יתרה),
# תאריך («תאריך תשלום», «date paid»), מספר/כמות («מספר תשלומים», «# payments»), ולא «תשלום» לבד (דו-משמעי).
_PAID_TOKENS = ("שולם", "התקבל", "נתקבל", "תקבול", "paid", "received", "payments")
_PAID_NOT = ("לא שולם", "טרם", "unpaid", "not paid", "un-paid", "תאריך", "date", "מספר", "כמות", "count",
             "number", "no.", "#", "אמצעי", "method", "via", "by")


def _paid_like(h: str) -> bool:
    t = re.sub(r"\s+", " ", h).replace("to date", "")      # «paid to date» = מצטבר, לא עמודת תאריך
    if not any(k in t for k in _PAID_TOKENS):
        return False
    return not any(re.search(rf"(?<![a-z\u05d0-\u05ea]){re.escape(k)}(?![a-z\u05d0-\u05ea])", t)
                   if k.isalpha() else k in t for k in _PAID_NOT)


# מבקר 517 (QQQQQQQQQQ): ייצוא Excel / הנהלת חשבונות מעטר שמות עמודות — «יתרה לתשלום (₪)», «יתרה לתשלום:»,
# רווח קשיח, רווח כפול. ההתאמה הייתה מדויקת ⇒ עמודת היתרה לא זוהתה, ו«סה"כ» (ברוטו) נקלט כחוב בשקט.
# מנרמלים לפני ההתאמה: רווחים (כולל NBSP וסימני כיוון) מכווצים; נקודתיים / כוכבית בקצה מוסרים; סיומת מטבע
# **שקלי בלבד** מוסרת (₪ / ש"ח / ILS / NIS). מטבע אחר («סכום ($)») נשאר לא מזוהה בכוונה — אחרת דולר היה נקלט כשקל.
_H_MARKS = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_H_TAIL = re.compile(r'(?:\s*[:\uff1a*]+|\s*\u20aa|(?:\s+|\s*[(\[])\s*(?:\u20aa|ב?ש["\u05f4\']?ח|ils|nis)\s*[)\]]?)$')


def _hnorm(h: str) -> str:
    t = re.sub(r"\s+", " ", _H_MARKS.sub("", h)).strip().lower().lstrip("* ")
    while True:
        cut = _H_TAIL.sub("", t).rstrip()
        if cut == t or not cut:
            return t
        t = cut


# עמודה שלא זוהתה ושמה נראה כמו יתרה — כשהסכום נלקח מעמודה שאינה יתרה, לא קולטים בשקט (ראו parse)
_BALANCE_LIKE = re.compile(r"^יתר[הת](?![\u05d0-\u05ea])|(?<![a-z])(?:balance|outstanding|amount due)(?![a-z])")
BALANCE_LIKE_MSG = ("בקובץ יש עמודה «{}» שנראית כמו יתרה לתשלום, אבל השם שלה לא מזוהה, והסכום היה נלקח מעמודת "
                    "«{}» (סכום המסמך המלא). כדי שלא נדרוש מלקוחות סכום שכבר שולם — שנו את שם העמודה ל«יתרה "
                    "לתשלום» (או מחקו אותה אם היא לא היתרה), וייבאו שוב")


# מנהל 780 (ה«לידיעה» של 779): שמות יתרה שהרשת פספסה — «נותר לתשלום», «חוב פתוח», «סכום יתרה», «Remaining»,
# «Amount Owed», «Unpaid», «Total Due» — נפלו ל«סה"כ» בשקט. השמות האלה עמומים יותר («לא שולם» יכול להיות דגל
# כן/לא) ⇒ חוסמים רק כשבעמודה יש סכום ממשי בלפחות שורה אחת (`_has_amounts`). לא: «סה"כ לתשלום» (סכום המסמך).
_BALANCE_LIKE_MORE = re.compile(
    r"(?<![\u05d0-\u05ea])(?:יתר[הת]|(?:נותר|נשאר|נותרה|נשארה)(?: (?:לתשלום|לשלם|לגבייה|לגביה))?|טרם שולם|לא שולם"
    r"|(?:חוב|סכום) (?:פתוח|נותר|שנותר|שנשאר)|סכום לגבייה|סכום לגביה)(?![\u05d0-\u05ea])"
    r"|(?<![a-z])(?:remaining|remainder|owed|owing|unpaid|open amount|amount open|(?:total|net|balance) due"
    r"|due amount)(?![a-z])")
_NUMERIC_CELL = re.compile(r"[+-]?\d+(?:\.\d+)?")


def _has_amounts(rows: list[list[str]], i: int) -> bool:
    """יש בעמודה לפחות תא אחד שהוא מספר (אחרי הסרת סימן מטבע, רווחים ומפרידי אלפים). תאריך / כן-לא / טקסט ⇒ לא."""
    for r in rows:
        if i < len(r):
            t = r[i].strip().translate(_MINUS_LIKE)
            for m in _CELL_INVISIBLE:
                t = t.replace(m, "")
            t = _CUR_MARK_END.sub("", _CUR_MARK.sub(r"\1", t).strip()).replace(",", "").replace(" ", "")
            if _NUMERIC_CELL.fullmatch(t.replace("\u00a0", "")):
                return True
    return False


# מנהל 781 (ה«לידיעה» של 780): שתי עמודות «סכום מסמך» באותו קובץ — «סכום» לצד «סה"כ», «סה"כ» לצד «סה"כ לתשלום» /
# «סה"כ כולל מע"מ», «Amount» לצד «Total». הסכום נלקח מהראשונה לפי סדר COLUMNS; כשהיא הסכום בלי המס, החוב נקלט
# נמוך מדי בשקט (וכשהשנייה היא היתרה — גבוה מדי). לא מנחשים: כשהערכים שונים בשורה כלשהי ⇒ הקובץ נדחה.
# ערכים זהים בכל השורות ⇒ אין עמימות, נקלט כמו קודם. עמודה שמסומנת במפורש «לפני / ללא מע"מ» או «מע"מ» אינה מועמדת.
_TOTAL_LIKE = re.compile(
    r'^(?:(?:סה["\u05f4\'\u05f3\u2019]?כ|סך ה?כו?ל|סכום)'
    r'(?: (?:כולל|סופי|לתשלום|לחיוב|לשלם|ה?מסמך|ה?חשבונית|(?:כולל|עם|אחרי) מע["\u05f4\'\u05f3]?מ))*|לתשלום'
    r'|(?:(?:grand |invoice |document )?total|(?:total |invoice )?amount|(?:amount|total) payable'
    r'|(?:amount|total) to pay)(?: (?:incl\.?|including|inc\.?|with) (?:vat|tax))?)$')
TWO_TOTALS_MSG = ("בקובץ יש שתי עמודות סכום — «{}» ו«{}» — והסכומים בהן שונים (שורה {}: {} מול {}). גבי לא יודע איזו "
                  "מהן היא הסכום שהלקוח צריך לשלם (למשל בלי מע״מ מול כולל מע״מ, או סכום המסמך מול היתרה), ולכן "
                  "הקובץ לא נקלט. השאירו רק את העמודה עם הסכום לתשלום — או שנו את שמה ל«יתרה לתשלום» — וייבאו שוב")


def _total_like(h: str) -> bool:
    return bool(_TOTAL_LIKE.fullmatch(re.sub(r"\s+", " ", re.sub(r"[()\[\]]", " ", _hnorm(h))).strip()))


def _two_totals(rows: list[list[str]], idx: dict[str, int], skip: int, dot_dec: bool) -> None:
    """עמודת סכום-מסמך נוספת, שלא שויכה לשום שדה, עם ערך שונה מעמודת הסכום שנבחרה בשורה כלשהי ⇒ ValueError."""
    a, used = idx["amount"], set(idx.values())
    for i, h in enumerate(rows[0]):
        if i in used or not _total_like(h):
            continue
        for n, r in enumerate(rows[1:], start=skip + 2):
            if a >= len(r) or i >= len(r) or not r[a].strip() or not r[i].strip():
                continue
            try:
                x, y = _amount_cell(r[a].strip(), dot_dec)[0], _amount_cell(r[i].strip(), dot_dec)[0]
            except ValueError:
                continue
            if x != y:
                raise ValueError(TWO_TOTALS_MSG.format(rows[0][a].strip()[:40], h.strip()[:40], n,
                                                       r[a].strip()[:20], r[i].strip()[:20]))


def _columns(cells: list[str]) -> dict[str, int]:
    head = [_hnorm(h) for h in cells]
    idx: dict[str, int] = {}
    for key, names in COLUMNS.items():
        # מבקר סבב 3: עדיפות לפי סדר השמות ב-COLUMNS (יתרה לפני סה"כ), לא לפי סדר העמודות בקובץ
        for name in names:
            if name.lower() in head:
                idx[key] = head.index(name.lower())
                break
    if "amount" not in idx:
        # מנהל 783: שם סכום-מסמך מורחב («סה"כ לתשלום», «סך הכל», «Grand Total») כשאין עמודה בשם מדויק —
        # הראשונה לפי סדר הקובץ. כמה כאלה עם ערכים שונים ⇒ `_two_totals` דוחה. נחשבת סכום המסמך, לא יתרה.
        used = set(idx.values())
        for i, h in enumerate(cells):
            if i not in used and _total_like(h):
                idx["amount"] = i
                break
    if "paid" not in idx:
        used = set(idx.values())
        for i, h in enumerate(head):
            if i not in used and _paid_like(h):
                idx["paid"] = i
                break
    return idx


def _find_header(text: str) -> tuple[int, str]:
    """(מספר השורה של שורת העמודות, המפריד). מחפש ב-HEADER_SCAN השורות הראשונות את השורה הראשונה
    שיש בה כל עמודות החובה; לא נמצאה ⇒ השורה הראשונה (וההודעה «חסרות עמודות חובה» כמו קודם)."""
    lines = text.split("\n", HEADER_SCAN)[:HEADER_SCAN]
    for i, line in enumerate(lines):
        d = _delim(line)
        cells = next(csv.reader([line.rstrip("\r")], delimiter=d), [])
        if all(k in _columns(cells) for k in REQUIRED):
            return i, d
    return 0, _delim(lines[0] if lines else "")


# הפעלה 368 (BACKLOG חיבורים): ייצוא Excel מסתיים לעיתים בשורת «סה״כ» / «סיכום». קודם נדחתה בהודעה מטעה
# («אין טלפון ואין מייל» / «חסר מספר מסמך») ⇒ בעל העסק חיפש חייב חסר. עכשיו: שגיאה גלויה וברורה.
# תווית בעמודת המספר ⇒ תמיד סיכום; בעמודת הלקוח ⇒ רק בלי מספר, טלפון ומייל (לקוח «סיכום בע״מ» לא נפגע).
_SUMMARY = re.compile(r'^(?:סה["\u05f4\'\u2019]?כ|סך\s*הכ[ו]?ל|סיכום|total|totals|grand\s+total|subtotal|sum)'
                      r'(?:\s+(?:לתשלום|כללי|כולל|חובות|יתרות|יתרה|פתוחות|amount|due|balance|open))?$',
                      re.IGNORECASE)
# מבקר 214🟠 (הפעלה 371): הרשימה המעוגנת ב-$ פספסה «סה"כ לגבייה», «*** סה"כ ***», «סכום כולל», «Sub-total»,
# «Total (ILS)» ⇒ חשבונית בשקט. בעמודת המספר: **תחילית** (אחרי עיטורים) מספיקה — שגיאה גלויה עדיפה על חוב מזויף.
# בעמודת הלקוח נשאר המעוגן (לקוח «Total Solutions» / «סיכום בע״מ»).
_DECOR = " \t*=#_~•·:.|>-–—«»\"'()[]"
_SUMMARY_PREFIX = re.compile(r'^(?:סה["\u05f4\'\u2019]?כ|סך\s*ה?כ[ו]?ל|סיכום|סכום\s+כולל|grand\s+total|'
                             r'sub[\s-]?totals?|totals?|sum|summary)(?![a-z\u05d0-\u05ea])', re.IGNORECASE)
SUMMARY_MSG = "שורת סיכום (סה״כ) — לא חשבונית, לא נקלטה"
NO_DIGIT_MSG = "מספר מסמך בלי ספרות ({!r}) — אולי שורת סיכום או הערה? לא נקלט"
MERGED_HINT = " (אם התא ממוזג עם השורה שמעל ב-Excel — בטלו את המיזוג ומלאו את הערך בכל שורה)"


_PAID_NO = {"לא", "no", "n", "false", "0", "-", "—"}
_PAID_YES = {"כן", "yes", "y", "true", "v", "✓", "✔", "שולם", "paid", "x"}


def _paid_conflict(v: str, dot_decimal: bool = False) -> None:
    """מנהל 370: עמודת «סכום/סה״כ» (ברוטו) + עמודת «שולם», בלי עמודת יתרה. קודם: «סכום 1,200 · שולם 800»
    נקלט כחוב של 1,200 ⇒ תזכורת דורשת 800 ₪ ששולמו. לא מחסרים (ניחוש — אולי «שולם» כבר בניכוי זיכוי,
    אולי במטבע אחר): שורה עם תשלום שאינו אפס ⇒ שגיאה גלויה; תשלום ריק/0 ⇒ הסכום הוא היתרה ⇒ נקלט."""
    t = v.strip().lower()
    if not t or t in _PAID_NO:
        return
    if t in _PAID_YES:
        raise ValueError("החשבונית מסומנת «שולם» — לא נקלטה (אם נשארה יתרה, ייצאו עם עמודת «יתרה לתשלום»)")
    try:
        paid, _ = _amount_cell(v, dot_decimal)
    except ValueError:
        raise ValueError(f"עמודת «שולם» לא קריאה ({v[:20]!r}) — לא נקלט, כי לא ברור כמה נשאר לתשלום") from None
    if paid != 0:
        raise ValueError(f"בשורה רשום תשלום ({v.strip()}) ועמודת הסכום היא סכום המסמך, לא היתרה"
                         " — לא נקלט, כדי לא לדרוש סכום ששולם. ייצאו עם עמודת «יתרה לתשלום»")


def _status_norm(v: str) -> str:
    return re.sub(r"\s+", " ", v.strip().strip(_DECOR).strip().lower())


# מנהל 372 (BACKLOG חיבורים): סטטוס «שולם חלקית» / «Partially Paid» ליד עמודת סכום ברוטו (בלי יתרה) ⇒
# נקלט חוב מלא ⇒ תזכורת דורשת סכום ששולם 🟠. לא מחסרים (אין לנו את היתרה) ⇒ שגיאה גלויה; לצד עמודת יתרה ⇒ תקין.
_PARTIAL = re.compile(r"חלקי|(?<![a-z])(?:partial(?:ly)?|part[\s-]?paid|partly)(?![a-z])")
_PARTIAL_NOT = re.compile(r"לא שולם|טרם|unpaid|not paid")


# מנהל 375: סטטוס שהוא קוד מספרי («1», «4», «1.0») — כל מערכת ממספרת אחרת (ב-morning 1=סגור, 4=מבוטל) ⇒
# לא מנחשים. שורה עם סכום חיובי ⇒ שגיאה גלויה (קודם: נקלט כחוב פתוח ⇒ תזכורת על חשבונית שאולי שולמה/בוטלה).
_STATUS_CODE = re.compile(r"^\d{1,3}(?:\.0+)?$")
STATUS_CODE_MSG = ("הסטטוס «{}» הוא קוד מספרי שגבי לא יודע לפרש — לא נקלט, כדי לא לשלוח תזכורת על חשבונית"
                   " שאולי שולמה או בוטלה. ייצאו עם סטטוס במילים (פתוח / שולם) או בלי עמודת סטטוס")


# מנהל 377 (חיבורים «הבא» מ-375/376): סטטוס «טיוטה» / «הצעת מחיר» / «Draft» / «Quote» / «Estimate» — מסמך שלא
# הופק כדרישת תשלום. קודם: נקלט כחוב פתוח ⇒ תזכורת «טרם שולמה» על הצעה שהלקוח מעולם לא אישר 🟠. ⇒ שגיאה גלויה,
# בכל סכום (גם 0 — טיוטה לא «סוגרת» חשבונית קיימת באותו מספר). «חשבון עסקה» / «Proforma» = דרישת תשלום ⇒ ללא שינוי.
_DRAFT = re.compile(r"טיוט[הא]|הצעת[\s-]*מחיר|הצ[\"״']מ|(?<![a-z])(?:draft(?:ed)?|quot(?:e|ation)|estimate)(?![a-z])")
DRAFT_MSG = ("המסמך מסומן «{}» — טיוטה או הצעת מחיר אינה חשבונית לתשלום, ולכן לא נקלט ולא תצא עליו תזכורת."
             " אם כבר הופקה עליו חשבונית — ייצאו אותה")


# מנהל 379 (חיבורים «הבא» מ-376/377/378): עמודת «סוג מסמך» לא נקראה בכלל ⇒ ייצוא «כל המסמכים» הכניס קבלות,
# חשבוניות מס-קבלה (= כבר שולמו), חשבוניות זיכוי בסכום חיובי, הצעות מחיר ותעודות משלוח **כחוב פתוח** ⇒ תזכורת
# «טרם שולמה» על כסף שכבר התקבל 🔴. עכשיו: שגיאה גלויה בכל סכום — גם 0, כי לכל סוג מסמך מספור נפרד (קבלה 1001
# ≠ חשבונית 1001) ⇒ אסור לה לסגור חשבונית קיימת באותו מספר. זיכוי בסכום **שלילי** ⇒ זרימת הזיכוי הקיימת (לבדיקה).
# חשבונית / חשבונית מס / חשבון עסקה / proforma / ערך לא מוכר (למשל «type» = סוג לקוח) ⇒ ללא שינוי.
_DOC_RECEIPT = re.compile(r"קבלה|(?<![a-z])(?:receipt|invoice[\s/-]*receipt)(?![a-z])")
_DOC_CREDIT = re.compile(r"זיכוי|(?<![a-z])(?:credit(?:[\s-]*note)?(?![\s-]*card)|refund)(?![a-z])")
_DOC_OTHER = re.compile(r"תעודת[\s-]*משלוח|ת[\.\s]*משלוח|(?<![a-z])(?:delivery[\s-]*note|packing[\s-]*slip)(?![a-z])"
                        r"|^הזמנה$|^הזמנת|(?<![a-z])(?:purchase\s+)?order(?![a-z])")
DOCTYPE_MSG = ("סוג המסמך «{}» — {} ולכן לא נקלט ולא תצא עליו תזכורת. ייצאו רק חשבוניות פתוחות"
               " (או סננו את העמודה לחשבוניות)")


def _doctype_block(v: str, amount_negative: bool) -> str | None:
    """הסבר לשגיאה אם סוג המסמך אינו דרישת תשלום; None ⇒ ממשיכים כרגיל."""
    t = _status_norm(v)
    if not t:
        return None
    if _DOC_RECEIPT.search(t):                # לפני «חשבונית» — «חשבונית מס קבלה» = כבר שולם
        return "קבלה מתעדת תשלום שכבר התקבל, היא לא חוב"
    if _DOC_CREDIT.search(t):
        return None if amount_negative else "חשבונית זיכוי מחזירה כסף ללקוח, היא לא חוב"
    if _DRAFT.search(t):
        return "טיוטה או הצעת מחיר אינה חשבונית לתשלום"
    if _DOC_OTHER.search(t):
        return "תעודת משלוח או הזמנה אינה חשבונית לתשלום"
    return None


# מנהל 381 (חיבורים «הבא» מ-379/380): סוג מסמך כ**קוד מספרי** («400», «320», «305», «330.0») — morning ממספר
# 305=חשבונית מס, 320=חשבונית מס-קבלה, 330=זיכוי, 400=קבלה; מערכות אחרות ממספרות אחרת. קודם: «לא מוכר» ⇒ נקלט
# ⇒ קבלה 400 בסכום חיובי = תזכורת «טרם שולמה» על כסף שכבר התקבל 🔴, וקבלה 400 בסכום 0 סגרה חשבונית **אחרת**
# באותו מספר. כמו סטטוס-קוד (375): לא מנחשים ⇒ שגיאה גלויה בכל סכום. רק כשהכותרת **מפורשת** «סוג מסמך» /
# «Document Type» — בכותרת סתמית «סוג»/«Type» מספר הוא לרוב סוג לקוח (1/2) ⇒ ללא שינוי (אין הכללת-יתר, 379).
_DOCTYPE_CODE = re.compile(r"^\d{1,4}(?:\.0+)?$")
DOCTYPE_GENERIC_HEADERS = ("סוג", "type")
DOCTYPE_CODE_MSG = ("סוג המסמך «{}» הוא קוד מספרי שגבי לא מכיר (מוכרים: 300/305 חשבונית · 320 מס-קבלה · 330 זיכוי"
                    " · 400 קבלה) — לא נקלט ולא תצא עליו תזכורת. ייצאו עם סוג המסמך במילים או רק חשבוניות פתוחות")


def _doctype_code(v: str) -> bool:
    return bool(_DOCTYPE_CODE.match(_status_norm(v)))


# גבי חיבורים (סט עיוור #24, גבי בדיקות): 381 דחה **כל** קוד בכותרת מפורשת ⇒ ייצוא morning עם «סוג מסמך» 305
# נקלט כאפס חשבוניות 🔴; ובכותרת סתמית «סוג» קבלה 400 עדיין נקלטה כחוב 🟠. עכשיו: הקודים של חשבונית ירוקה
# (morning; אותם קודים כמו ב-API — app/greeninvoice.py, gi_mock) ממופים. דרישת תשלום (300/305) ⇒ חוב.
# כבר שולם / לא דרישת תשלום ⇒ שגיאה גלויה עם ההסבר. 330 זיכוי בסכום שלילי ⇒ זרימת הזיכוי (כמו «זיכוי» במילים).
# קוד לא מוכר בכותרת מפורשת ⇒ שגיאה (DOCTYPE_CODE_MSG); בכותרת סתמית רק קודי הקבלה/זיכוי חוסמים (1/2 = סוג לקוח).
GI_DEBT_CODES = {300: "חשבון עסקה", 305: "חשבונית מס"}
GI_NOT_DEBT_CODES = {
    10: "הצעת מחיר אינה חשבונית לתשלום", 100: "הזמנה אינה חשבונית לתשלום",
    200: "תעודת משלוח אינה חשבונית לתשלום", 210: "תעודת החזרה אינה חשבונית לתשלום",
    320: "חשבונית מס-קבלה (320) מתעדת תשלום שכבר התקבל, היא לא חוב",
    330: "חשבונית זיכוי (330) מחזירה כסף ללקוח, היא לא חוב",
    400: "קבלה (400) מתעדת תשלום שכבר התקבל, היא לא חוב",
    405: "קבלה על תרומה (405) מתעדת תשלום שכבר התקבל, היא לא חוב",
}
GI_PAID_OR_CREDIT = (320, 330, 400, 405)   # בכותרת סתמית «סוג»: רק אלה חוסמים (אף פעם לא סוג-לקוח סביר)


def _doctype_code_block(v: str, explicit: bool, amount_negative: bool) -> str | None:
    """קוד מספרי בעמודת סוג המסמך ⇒ הסבר לשגיאה, או None (חוב / לא קוד / סתמי שאינו קבלה-זיכוי)."""
    if not _doctype_code(v):
        return None
    code = int(float(_status_norm(v)))
    if code == 330 and amount_negative:
        return None                                  # זיכוי בסכום שלילי ⇒ זרימת הזיכוי הקיימת (לבדיקה)
    if not explicit:
        return GI_NOT_DEBT_CODES[code] if code in GI_PAID_OR_CREDIT else None
    if code in GI_DEBT_CODES:
        return None
    if code in GI_NOT_DEBT_CODES:
        return GI_NOT_DEBT_CODES[code]
    return ""                                        # מפורש + לא מוכר ⇒ DOCTYPE_CODE_MSG


def _status_draft(v: str) -> bool:
    return bool(_DRAFT.search(_status_norm(v)))


def _status_code(v: str) -> bool:
    return bool(_STATUS_CODE.match(_status_norm(v)))


def _status_partial(v: str) -> bool:
    t = _status_norm(v)
    return bool(t) and bool(_PARTIAL.search(t)) and not _PARTIAL_NOT.search(t)


def _is_summary(label: str) -> bool:
    return bool(_SUMMARY.match(label.strip().rstrip(":").strip()))


# מבקר 216🟡 (מנהל 373): 214 הכליל-יתר — «SUM-1001», «Sum1001», «TOTAL-1001», «Total2024-5», «סהכ-1001»,
# «סיכום-1001» נדחו כ«שורת סיכום» (חשבונית אמיתית יוצאת עם הסבר שגוי). מספר מסמך = מילת הסיכום **צמודה**
# (או במקף/קו תחתון/לוכסן אחד) לרצף של ≥3 ספרות, בלי רווח, בלי גרש/מרכאות ובלי עיטור מקדים.
# «סה"כ-1200», «Total 1200», «Total: 1001», «*** TOTAL-1001», «Total-12» נשארים סיכום.
_SUMMARY_DOCNUM = re.compile(r'^(?:סה[כך]|סיכום|totals?|sum)[-_/]?\d{3,}[0-9a-z\u05d0-\u05ea\-_/.]*$', re.IGNORECASE)


def _is_summary_number(label: str) -> bool:
    """תווית בעמודת **מספר המסמך**: מספיק שמתחילה (אחרי עיטורים) בסה״כ/סך הכל/סיכום/סכום כולל/total/sum —
    חוץ ממספר מסמך שהתחילית שלו מילת סיכום צמודה לספרות (מבקר 216)."""
    if _SUMMARY_DOCNUM.match(label.strip()):
        return False
    return _is_summary(label) or bool(_SUMMARY_PREFIX.match(label.strip(_DECOR)))


# מנהל 681 → חיבורים (הכרעה 8.12): «תאריך תשלום» עמום — מועד, או היום שבו שולם? מכריעים מהנתונים, בשמרנות:
# מועד רק כשאין בקובץ עמודת מועד/סטטוס/שולם, כל ערך ≥ תאריך המסמך, ולפחות ערך אחד **בעתיד** (תשלום שכבר קרה
# לא יכול להיות מחר). אחרת — לא ממופה, כמו קודם (`no_due`). מפורש בתוצאה (`due_guessed`) כדי שבעל העסק יראה.
AMBIGUOUS_DUE = ("תאריך תשלום", "payment date")


def _guess_due_column(rows: list[list[str]], idx: dict[str, int], today: date | None) -> int | None:
    if today is None or {"due", "status", "paid"} & idx.keys():
        return None
    head = [h.strip().lower() for h in rows[0]]
    col = next((head.index(n) for n in AMBIGUOUS_DUE if n in head and head.index(n) not in idx.values()), None)
    if col is None:
        return None
    cells = [(r[col], r[idx["issued"]] if "issued" in idx and idx["issued"] < len(r) else "")
             for r in rows[1:] if col < len(r) and r[col].strip()]
    if not cells:
        return None
    order = detect_date_order([v for pair in cells for v in pair if v.strip()])
    future = False
    for v, iss in cells:
        try:
            d, i = _parse_date(v, order), _parse_date(iss, order)
        except ValueError:   # ערך שאינו תאריך ⇒ לא מנחשים (הייבוא עצמו ממשיך כרגיל, בלי מועד)
            return None
        if d is None:
            return None
        if i is not None and d < i:
            return None
        future = future or d > today
    return col if future else None


def parse(raw: bytes | str, today: date | None = None) -> CsvResult:
    if isinstance(raw, bytes):
        if len(raw) > MAX_BYTES:
            raise ValueError("הקובץ גדול מדי (מקס׳ 2MB)")
        raw, _ = decode(raw)
    text = raw.lstrip("\ufeff")
    skip, delim = _find_header(text)
    if skip:   # שורות כותרת-דוח / ריקות מעל שורת העמודות — מדלגים; מספרי השורות בשגיאות נשארים של הקובץ
        text = text.split("\n", skip)[skip]
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    if not rows:
        raise ValueError("קובץ ריק")
    idx = _columns(rows[0])
    guessed = _guess_due_column(rows, idx, today)
    if guessed is not None:
        idx["due"] = guessed
    missing = [k for k in REQUIRED if k not in idx]
    if missing:
        first_cols = _header_cols(rows[0], idx)
        cells, known, later_data = _best_header(text, rows[0], first_cols)
        if known is not first_cols:   # שורת השמות החלקית נמצאה מתחת לשורת כותרת-דוח ⇒ מה שחסר נמדד מולה
            missing = [k for k in REQUIRED if k not in known]
        head = {h.strip().lower() for h in cells}
        dc = "amount" in missing and ({"חובה", "debit"} & head)
        found = _found_columns(cells, bool(known))
        if later_data and found != NO_HEADER_ROW:
            found = NO_HEADER_AFTER_TITLE
        raise ValueError(f"חסרות עמודות חובה: {', '.join(REQUIRED_HE[k] for k in missing)} — "
                         f"שורת שמות העמודות צריכה להיות באחת מ-{HEADER_SCAN} השורות הראשונות בקובץ"
                         + found + (DEBIT_CREDIT_HINT if dc else ""))
    amount_is_balance = _hnorm(rows[0][idx["amount"]]) in BALANCE_NAMES
    if not amount_is_balance:
        # מבקר 517: עמודה דמוית-יתרה שלא זוהתה (ולא שויכה לשום שדה) + סכום מעמודת ברוטו ⇒ שגיאה גלויה, לא חוב מלא
        used = set(idx.values())
        for i, h in enumerate(rows[0]):
            hn = _hnorm(h)
            if i not in used and (_BALANCE_LIKE.search(hn)
                                  or (_BALANCE_LIKE_MORE.search(hn) and _has_amounts(rows[1:], i))):
                raise ValueError(BALANCE_LIKE_MSG.format(h.strip()[:40], rows[0][idx["amount"]].strip()[:40]))
    gross = "paid" in idx and not amount_is_balance
    doctype_explicit = ("doctype" in idx
                        and _hnorm(rows[0][idx["doctype"]]) not in DOCTYPE_GENERIC_HEADERS)
    # מבקר 267: התקרה סופרת שורות עם תוכן — שורות ריקות / «,,,,,,,» (שאריות עיצוב של Excel) מדולגות ממילא
    if sum(1 for r in rows[1:] if any(c.strip() for c in r)) > MAX_ROWS:
        raise ValueError(f"יותר מדי שורות (מקס׳ {MAX_ROWS})")
    out = CsvResult()
    if guessed is not None:
        out.due_guessed = rows[0][guessed].strip()
    seen: set[str] = set()
    date_cells = [r[idx[k]] for r in rows[1:] for k in ("issued", "due")
                  if k in idx and idx[k] < len(r)]
    order = detect_date_order(date_cells)
    out.date_order = order
    dot_dec = _file_dot_decimal([r[idx[k]] for r in rows[1:] for k in ("amount", "paid")
                                 if k in idx and idx[k] < len(r)])
    if not amount_is_balance:
        _two_totals(rows, idx, skip, dot_dec)
    prev: dict[str, str] = {}
    for n, row in enumerate(rows[1:], start=skip + 2):
        def cell(k: str, row=row) -> str:
            i = idx.get(k)
            return row[i].strip() if i is not None and i < len(row) else ""
        if not any(c.strip() for c in row):
            continue
        last, prev = prev, {k: cell(k) for k in ("number", "client", "phone", "email")}
        try:
            raw_num = cell("number")
            # «סה״כ» בעמודת המספר הוא אף פעם לא מספר מסמך (גם אם יש בשורה טלפון של העסק) ⇒ תמיד סיכום
            if _is_summary_number(raw_num) or (not raw_num and _is_summary(cell("client"))
                                        and not cell("phone") and not cell("email")):
                raise ValueError(SUMMARY_MSG)
            if not raw_num:
                raise ValueError("חסר מספר מסמך" + (MERGED_HINT if last.get("number") else ""))
            # הפעלה 116: אותו ניקוי כמו ב-Invoice (מפתח `csv:{מספר}` ואיחוד מול ה-API). "None"/קישור ⇒
            # שגיאה גלויה; "1234.0" מ-Excel ⇒ "1234"; RLM/רווחים כפולים לא מפצלים מסמך.
            num = clean_doc_number(raw_num)
            if not num:
                raise ValueError(f"מספר מסמך לא תקין: {raw_num[:30]!r}")
            if not any(ch.isdigit() for ch in num):     # מבקר 214: אין מספר מסמך בלי אף ספרה
                raise ValueError(NO_DIGIT_MSG.format(raw_num[:30]))
            if len(num) > DOC_NUMBER_MAX:
                raise ValueError(f"מספר מסמך ארוך מדי (מעל {DOC_NUMBER_MAX} תווים)")
            if num in seen:
                raise ValueError(f"מספר מסמך כפול: {num}")
            if _status_draft(cell("status")):              # מנהל 377: טיוטה/הצעה ⇒ לא חוב, לא סוגר
                raise ValueError(DRAFT_MSG.format(cell("status").strip()[:30]))
            if cell("doctype"):                            # מנהל 379: קבלה/זיכוי/הצעה ⇒ לא חוב, לא סוגר
                try:
                    neg = _amount_cell(cell("amount"), dot_dec)[0] < 0
                except ValueError:
                    neg = False
                why = _doctype_block(cell("doctype"), neg)
                if why:
                    raise ValueError(DOCTYPE_MSG.format(cell("doctype").strip()[:30], why))
                why = _doctype_code_block(cell("doctype"), doctype_explicit, neg)   # 381 + סט #24: קודי morning
                if why:
                    raise ValueError(DOCTYPE_MSG.format(_status_norm(cell("doctype"))[:10], why))
                if why == "":                              # קוד לא מוכר בכותרת מפורשת ⇒ לא מנחשים
                    raise ValueError(DOCTYPE_CODE_MSG.format(_status_norm(cell("doctype"))[:10]))
            if _status_norm(cell("status")) in CLOSED_STATUSES:
                out.closed.append(num)                     # מסמך סגור/מבוטל ⇒ לא חוב (וסוגר קיימת)
                if _status_norm(cell("status")) in CANCELLED_STATUSES:
                    out.cancelled.append(num)              # מבקר 557: ביטול ⇒ close_reason='cancelled' (לא «נגבה»)
                continue
            amount, cell_cur = _amount_cell(cell("amount"), dot_dec)
            currency = parse_currency(cell("currency")) if cell("currency").strip() else (cell_cur or "ILS")
            if cell_cur and cell_cur != currency:
                raise ValueError(f"המטבע בתא הסכום ({cell_cur}) שונה מעמודת המטבע ({currency})"
                                 " — לא נקלט, כדי לא לשלוח תזכורת בסכום שגוי")
            if gross and amount > 0:
                _paid_conflict(cell("paid"), dot_dec)
            if not amount_is_balance and amount > 0 and _status_partial(cell("status")):
                raise ValueError(PARTIAL_MSG.format(cell("status").strip()[:30]))
            if amount == 0:
                out.closed.append(num)                     # שולמה / אפס ⇒ לא חוב (וסוגר קיימת)
                continue
            if amount > 0 and _status_code(cell("status")):    # מנהל 375: קוד מספרי ⇒ לא מנחשים
                raise ValueError(STATUS_CODE_MSG.format(_status_norm(cell("status"))[:10]))
            issued = _parse_date(cell("issued"), order)
            due = _parse_date(cell("due"), order)
            # הפעלה 121: תאריך מסמך מעל שנה בעתיד = טעות בשנה ⇒ שגיאה גלויה (קודם: «אולי העמודות הפוכות?» מטעה,
            # או מועד 2062 מוערך ⇒ אין תזכורת לעולם, בשקט).
            if issued_in_far_future(issued, today):
                raise ValueError(f"תאריך המסמך ({issued:%d/%m/%Y}) רחוק בעתיד — אולי טעות בשנה?")
            # הפעלה 119: מועד לפני תאריך המסמך = עמודות הפוכות / הקלדה ⇒ שגיאה גלויה בייבוא
            # (קודם: החוב נראה באיחור כבר ביום ההנפקה ⇒ תזכורת «טרם שולמה» מיידית). יום זהה = תקין.
            if due is not None and issued is not None and due < issued:
                raise ValueError(f"מועד התשלום ({due:%d/%m/%Y}) לפני תאריך המסמך ({issued:%d/%m/%Y})"
                                 " — אולי העמודות הפוכות?")
            # הפעלה 120: מועד מעל שנתיים אחרי המסמך = טעות בשנה ⇒ החוב לא היה מקבל תזכורת לעולם, בשקט.
            if due is not None and issued is not None and (due - issued).days > MAX_TERMS_DAYS:
                raise ValueError(f"מועד התשלום ({due:%d/%m/%Y}) יותר משנתיים אחרי תאריך המסמך"
                                 f" ({issued:%d/%m/%Y}) — אולי טעות בשנה?")
            # מנהל 728 (מבקר 476 LLLLLLLLL): בלי תאריך מסמך אין למה להשוות ⇒ «01/12/2062» (היפוך של 2026) נקלט בשקט
            # ⇒ «עוד לא הגיע מועדה» ל-36 שנה ⇒ אף תזכורת. מועד מעל שנתיים מהיום = טעות בשנה ⇒ שגיאת שורה גלויה.
            if due is not None and (due - (today or as_of())).days > MAX_TERMS_DAYS:
                raise ValueError(f"מועד התשלום ({due:%d/%m/%Y}) רחוק בעתיד (יותר משנתיים מהיום) — אולי טעות בשנה?")
            est = due is None and issued is not None
            if due is None and issued is not None:
                due = issued + timedelta(days=DEFAULT_TERMS_DAYS)
            if not cell("phone") and not cell("email"):
                raise ValueError("אין טלפון ואין מייל"
                                 + (MERGED_HINT if (last.get("phone") or last.get("email"))
                                    and cell("client") in ("", last.get("client")) else ""))
            phone = _csv_phone(cell("phone"))
            # הפעלה 114: טלפון שלא מזוהה ובלי מייל תקין = חייב שאי אפשר להגיע אליו ⇒ שגיאה גלויה בייבוא
            # (קודם נקלט בשקט ואף תזכורת לא יצאה).
            if not normalize_il_phone(phone) and not clean_email(cell("email")):
                raise ValueError(f"טלפון לא מזוהה ואין מייל תקין: {cell('phone')[:30]!r}")
            seen.add(num)
            if len(opts := csv_phone_options(cell("phone"))) > 1:
                out.phone_options[num] = opts
            # critic סבב 35: יתרה שלילית = זיכוי ללקוח. היה `<= 0 ⇒ continue` (נבלע בשקט, כמו רווחית ב-21.1)
            # ⇒ תזכורת על הסכום המלא. עכשיו: לא חוב, אבל הלקוח עובר לבדיקת זיכוי (בלי ניחוש סכום).
            (out.credits if amount < 0 else out.invoices).append(Invoice(
                external_id=f"csv:{num}", number=num, doc_type=330 if amount < 0 else 305,
                amount_agorot=abs(amount),
                currency=currency, issued=issued, due=due,
                client_external_id="", client_name=cell("client"), client_phone=phone,
                client_email=cell("email"), due_estimated=est, contact_name=cell("contact")))
        except ValueError as e:
            out.errors.append({"row": n, "error": str(e)})
    return out
