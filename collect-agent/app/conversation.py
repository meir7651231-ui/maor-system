"""מנוע שיחה של גבי — עונה לתשובות חייבים, מציע הסדר, מסלים לבעל העסק.

טהור לגמרי: בלי DB, בלי רשת, בלי שעון (היום מוזרק ב-`Context.today`). לכן כל
החלטה ניתנת לשחזור ונבדקת ב-eval (`evals/`).

עקרונות (לפי MVP-SPEC §2.3 וההכרעה "בעל העסק מאשר כל הודעה"):
  1. ההחלטה (עצירה/השהיה/הסלמה) נגזרת מ*כל* הכוונות שזוהו, לא רק מהעיקרית.
     "לא הזמנתי כלום, תפסיקו לשלוח" ⇒ גם הסרה לצמיתות וגם הסלמה דחופה.
  2. התשובה היא תמיד *טיוטה*. היא יוצאת אוטומטית רק במצב `safe_auto` ורק לכוונות
     מידע בטוחות. ברירת המחדל = הכול לאישור בעל העסק.
  3. מעקות על התשובה (`check_reply`): בלי איום, בלי ריבית/קנס, בלי הנחה שלא אושרה,
     בלי "התשלום התקבל", בלי לחשוף סכום למי שאמר "טעות במספר", אורך SMS סביר.
     טיוטת LLM שנכשלת במעקה ⇒ חוזרים לנוסח הקבוע.
  4. מה שלא בטוח ⇒ בעל העסק. LLM (שלב 2) רק מסווג טקסט שהכללים לא זיהו,
     בחירה מתוך רשימה סגורה, ולא יכול לבטל הסלמה.
  5. ערוצים: SMS ומייל בלבד (לא WhatsApp — מדיניות Meta). המנוע לא שולח כלום.
"""
from __future__ import annotations

import calendar
import logging
import re
import unicodedata
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from enum import Enum
from fractions import Fraction
from functools import cache
from typing import Protocol

from . import compliance, doc_grammar
from .confusables import fold as _fold
from .confusables import skeleton as _skeleton
from .plans import Installment, _add_months
from .security import customer_doc_number
from .templates import first_name as _tpl_first_name
from .templates import fmt_amount

log = logging.getLogger(__name__)


# ═══════════════════════════ סוגים ═══════════════════════════
class Intent(str, Enum):
    DISTRESS = "distress"            # מצוקה רגשית קשה — רק בן אדם
    OPT_OUT = "opt_out"              # הסר / תפסיקו לשלוח
    WRONG_PERSON = "wrong_person"    # טעות במספר — לא החייב
    LEGAL = "legal"                  # עו"ד / תביעה / משטרה מצד הלקוח
    DISPUTE = "dispute"              # מחלוקת על החוב
    PAID_CLAIM = "paid_claim"        # שילמתי (מלא או חלקי)
    CANT_PAY = "cant_pay"            # אין כסף / קושי / מילואים / מחלה
    PLAN_REQUEST = "plan_request"    # רוצה תשלומים / פריסה
    PLAN_ACCEPT = "plan_accept"      # מאשר הצעה שנשלחה
    PLAN_REJECT = "plan_reject"      # דוחה הצעה שנשלחה
    PROMISE = "promise"              # אשלם ב... / אפשר לדחות ל...
    COPY_REQUEST = "copy_request"    # שלחו חשבונית / פירוט
    HOW_TO_PAY = "how_to_pay"        # איך משלמים / קישור
    CALLBACK = "callback"            # תתקשרו אליי
    WHO_IS_THIS = "who_is_this"      # מי זה? על מה?
    ABUSIVE = "abusive"              # קללות
    THANKS = "thanks"                # תודה / קיבלתי
    MINOR = "minor"                  # קטין עונה (ר-6) — לא מנהלים איתו שיחה על חוב
    UNKNOWN = "unknown"


class Escalation(str, Enum):
    NONE = "none"
    NORMAL = "normal"
    URGENT = "urgent"


class Stop(str, Enum):
    NONE = "none"            # התזכורות ממשיכות
    PAUSE = "pause"          # השהיה (עד תאריך / עד הכרעת בעלים)
    PERMANENT = "permanent"  # לעולם לא עוד תזכורות אוטומטיות לאיש קשר הזה


class State(str, Enum):
    IDLE = "idle"
    AWAITING_PLAN_REPLY = "awaiting_plan_reply"      # נשלחה הצעת פריסה
    PLAN_PENDING_OWNER = "plan_pending_owner"        # הלקוח אישר, בעל העסק עוד לא
    AWAITING_DATE = "awaiting_date"                  # שאלנו "עד מתי?"
    PROMISED = "promised"                            # יש מועד מוסכם
    AWAITING_OWNER = "awaiting_owner"                # הועבר לבעל העסק
    OPTED_OUT = "opted_out"


@dataclass(frozen=True)
class OpenInvoice:
    number: str
    amount_agorot: int
    currency: str = "ILS"
    due: date | None = None


@dataclass(frozen=True)
class OwnerPolicy:
    """גבולות שבעל העסק קבע. המנוע לעולם לא מציע מעבר להם."""
    max_installments: int = 6
    min_installment_agorot: int = 100_00
    default_installments: int = 3
    first_installment_in_days: int = 7
    auto_offer_plan: bool = True      # מותר לנסח הצעת פריסה בתוך הגבולות (עדיין טיוטה)
    max_defer_days: int = 14          # הבטחת תשלום עד X ימים ⇒ מקבלים ומשהים לבד
    approval_mode: str = "all"        # "all" | "safe_auto"
    max_bot_turns: int = 4            # אחרי כך — רק בעל העסק עונה


@dataclass(frozen=True)
class Context:
    today: date
    business: str
    customer_name: str = ""
    invoices: tuple[OpenInvoice, ...] = ()
    payment_link: str = ""
    channel: str = "sms"              # "sms" | "email"
    state: State = State.IDLE
    offered_plan: tuple[Installment, ...] = ()
    bot_turns: int = 0                # כמה תשובות שלנו כבר היו בשיחה הזו
    policy: OwnerPolicy = field(default_factory=OwnerPolicy)
    manual_old: bool = False          # ר-7: יש חשבונית פתוחה מעל 3 שנים ⇒ אין הצעת פריסה אוטומטית
    footer_len: int = 0               # אורך שורת ההסרה שתתווסף ב-SMS (נשמר מקום בתקציב 268)
    plan_approved: bool = False       # מנהל 265: בעל העסק כבר אישר ושלח את ההסדר (plans.status='approved')
    # מנהל 549 (מבקר 351 NNN): במצב PROMISED — יום שחרור ההשהיה של ההבטחה הקיימת (מועד+1). הודעת הרגעה בלי
    # תאריך («אשלם בקרוב», «אל דאגה») לא מקצרת אותו ל-3 ימים ולא שואלת שוב «עד מתי?».
    promised_until: date | None = None
    # מנהל 673 (גבי חיבורים): שמות אנשי הקשר במסמכים הפתוחים (GI contactPerson / עמודת «איש קשר» ב-CSV),
    # בלי כפילויות, לפי סדר החשבוניות. () = אין במקור. «מי זה דני?» ⇒ המנוע בודק אם דני ביניהם.
    doc_contacts: tuple[str, ...] = ()

    @property
    def contact_name(self) -> str | None:
        """איש הקשר במסמך כשהוא יחיד; None כשאין, או כשיש כמה שמות שונים (אז — `doc_contacts`)."""
        return self.doc_contacts[0] if len(self.doc_contacts) == 1 else None

    def fits_sms(self, body: str) -> bool:
        """הגוף (לפני שם העסק) + שם העסק + שורת ההסרה ≤ תקרת התשובה ב-SMS."""
        return self.channel != "sms" or \
            compliance.sms_units(frame(body, self)) + self.footer_len <= compliance.SMS_REPLY_MAX

    @property
    def total_agorot(self) -> int:
        return sum(i.amount_agorot for i in self.invoices)

    @property
    def currency(self) -> str:
        return self.invoices[0].currency if self.invoices else "ILS"

    @property
    def mixed_currency(self) -> bool:
        """חשבוניות פתוחות במטבעות שונים ⇒ אין סה״כ אחד (שקל+דולר לא מחברים), ולכן גם אין הצעת
        פריסה אוטומטית — `service.open_debt` מחזיר 0 ולא רושם הסדר. כרטיס לבעל העסק במקום."""
        return len({i.currency for i in self.invoices}) > 1

    def total_text(self) -> str:
        """הסכום לתצוגה. מטבעות שונים ⇒ סכום לכל מטבע («₪1,000 + $200»), לא חיבור."""
        if not self.mixed_currency:
            return fmt_amount(self.total_agorot, self.currency) if self.invoices else ""
        by: dict[str, int] = {}
        for i in self.invoices:
            by[i.currency] = by.get(i.currency, 0) + i.amount_agorot
        return " + ".join(fmt_amount(v, c) for c, v in by.items())

    @property
    def first_name(self) -> str:
        # מבקר 549 (YYYYYYYYYYY): אותו כלל כמו בתזכורת (templates.first_name) — לא «ד"ר,» / «מר,» / «סטודיו,» / «כהן,,»
        return _tpl_first_name(self.customer_name or "")


@dataclass(frozen=True)
class Decision:
    intent: Intent
    secondary: tuple[Intent, ...]
    reply: str | None                 # טיוטת תשובה; None ⇒ לא עונים
    auto_send: bool                   # מותר לשלוח בלי אישור? (ברירת מחדל: לא)
    escalate: Escalation
    stop: Stop
    pause_until: date | None          # כש-stop=PAUSE: עד מתי (None ⇒ עד הכרעת בעלים)
    next_state: State
    plan: tuple[Installment, ...] = ()
    promise_date: date | None = None
    # הכרעת ראש צוות q21-19: הבטחה מעבר ל-max_defer_days ⇒ promise_date = המועד שהתקבל (עד max_defer_days),
    # requested_date = מה שהלקוח ביקש — ממתין ל«בדוק ואשר» של בעל העסק
    requested_date: date | None = None
    paid_agorot: int | None = None    # סכום שהלקוח טוען ששילם
    # מבקר 760: סכום שהלקוח/ה **מתחייב/ת** לשלם כשהוא קטן מהיתרה («אשלם 500 היום» על 1,200) — None = כל החוב / לא צוין.
    # שדה נוסף (ברירת מחדל None) — הבקאנד שומר אותו לצד promise_date כדי שהכרטיס והתזכורת אחרי המועד יידעו שנותרה יתרה.
    promised_agorot: int | None = None
    owner_summary: str = ""
    owner_actions: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    confidence: str = "rules"         # "rules" | "llm" | "none"
    guardrail_issues: tuple[str, ...] = ()

    @property
    def all_intents(self) -> tuple[Intent, ...]:
        return (self.intent, *self.secondary)


class LLMClassifier(Protocol):  # שלב 2 — Claude Haiku עם פלט enum בלבד
    def classify(self, text: str) -> str: ...


class LLMDrafter(Protocol):  # שלב 2 — מנסח מחדש טיוטה; תמיד עובר מעקה ואישור
    def draft(self, intent: Intent, base_reply: str, ctx: Context) -> str: ...


# ═══════════════════════════ נרמול ═══════════════════════════
_NIKUD = re.compile("[\u0591-\u05C7]")
# מנהל 282: גם „ ‟ ″ ＂ (מרכאות תחתונות במקלדות אנדרואיד / «double prime» / רוחב-מלא) ו-′ ‚ ‛ ＇ — «פניתי לעו„ד»
# ו«העו″ד שלי יטפל» סווגו «לא ברור» (בלי השהיה), «אשלם 300 ש″ח לחודש» איבד את בקשת הפריסה
_QUOTES = str.maketrans({"״": '"', "”": '"', "“": '"', "„": '"', "‟": '"', "″": '"', "＂": '"',
                         "׳": "'", "’": "'", "‘": "'", "′": "'", "‚": "'", "‛": "'", "＇": "'",
                         "`": "'", "–": "-", "—": "-", "\u200f": "", "\u200e": ""})
_FINALS = str.maketrans("ךםןףץ", "כמנפצ")
# מנהל 282: ראשי תיבות בגרש **יחיד** במקום גרשיים («עו'ד», «רו'ח», «בבי'ח», «ובכ'ז», «300 ש'ח») ⇒ legal/בי"ח/מחלוקת
# לא זוהו. רשימה סגורה בלבד (גרש בין אותיות הוא גם תעתיק: «ג'ורג'», «צ'יפס», «מסאג'») — רץ לפני _FINALS.
_ACRO_1Q = re.compile(r"(?<![^\W\d_])([ובלהשמכ]{0,3})(עו|עוה|רו|ש|בי|בכ|ת|דוא|בע)'(ד|ח|ז|ל|ה)(?![^\W\d_])")
_ACRO_OK = frozenset({"עו'ד", "עוה'ד", "רו'ח", "ש'ח", "בי'ח", "בכ'ז", "ת'ז", "דוא'ל", "בע'ה"})


def _acro_1q(m: re.Match[str]) -> str:
    a = f"{m.group(2)}'{m.group(3)}"
    return f'{m.group(1)}{m.group(2)}"{m.group(3)}' if a in _ACRO_OK else m.group(0)


# מנהל 270 («הבא» AI מ-269): סכום חודשי במילים — «can we do two hundred a month?» ⇒ היה «ביקש/ה 2 תשלומים» (two נקרא
# מספר תשלומים); «I can pay two hundred a month» / «אולי מאתיים בחודש?» ⇒ «לא ברור»; «אשלם שלוש מאות לחודש» ⇒ הבטחה בלי תאריך.
# ממירים לספרות **רק** רצף מילות-מספר שצמוד לעוגן חודשי (מטבע אופציונלי), ורק ≥100 או עם מטבע מפורש
# («עשרים לחודש» = כנראה יום בחודש; «two payments a month» לא נוגע — payments מפריד).
_EN_ONES = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
            "seventeen": 17, "eighteen": 18, "nineteen": 19}
_EN_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_EN_NUMTOK = "|".join(sorted([*_EN_ONES, *_EN_TENS, "hundred", "thousand"], key=len, reverse=True))
_EN_AMT_WORDS_RX = re.compile(
    r"\b((?:" + _EN_NUMTOK + r")(?:(?:\s+|-|\s+and\s+)(?:" + _EN_NUMTOK + r"))*)"
    r"(?=\s*(?P<cur>shekels?|nis|ils|dollars?|bucks)?\s*(?:(?:a|per|each|every)\s+month\b|/\s*(?:month|mo)\b|monthly\b))")
_HE_ONES = {"אחת": 1, "אחד": 1, "שתיים": 2, "שניים": 2, "שתי": 2, "שני": 2, "שלוש": 3, "שלושה": 3, "ארבע": 4,
            "ארבעה": 4, "חמש": 5, "חמישה": 5, "שש": 6, "שישה": 6, "שבע": 7, "שבעה": 7, "שמונה": 8, "תשע": 9, "תשעה": 9,
            # critic סבב 130: צורת סמיכות («שלושת אלפים») — לפני כן «אלפים» לבד = 1000 ⇒ 2×600 במקום «3000 לחודש»
            "שלושת": 3, "ארבעת": 4, "חמשת": 5, "ששת": 6, "שבעת": 7, "שמונת": 8, "תשעת": 9}
_HE_TENS = {"עשר": 10, "עשרה": 10, "עשרים": 20, "שלושים": 30, "ארבעים": 40, "חמישים": 50, "שישים": 60, "שבעים": 70,
            "שמונים": 80, "תשעים": 90}
_HE_BIG = {"מאה": 100, "מאתיים": 200, "מאות": 100, "אלף": 1000, "אלפיים": 2000, "אלפים": 1000}
_HE_NUM = {k.translate(_FINALS): v for d in (_HE_ONES, _HE_TENS, _HE_BIG) for k, v in d.items()}
_HE_NUMTOK = "|".join(sorted(_HE_NUM, key=len, reverse=True))
_HE_AMT_WORDS_RX = re.compile(
    r"(?<![\w])((?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)"
    r"(?=\s*(?P<cur>ש\"ח|שח|שקל\w*)?\s*(?:(?:ב)?כל חודש|לחודש|בחודש(?! ה))(?![\w]))")


def _words_value(tokens: list[int | str]) -> int | None:
    """[2, 'hundred', 50] ⇒ 250 · [15, 'hundred'] ⇒ 1500 · [1, 'thousand', 2, 'hundred'] ⇒ 1200."""
    total = cur = 0
    for tk in tokens:
        if tk == "hundred":
            cur = (cur or 1) * 100
        elif tk == "thousand":
            total += (cur or 1) * 1000
            cur = 0
        elif isinstance(tk, int):
            cur += tk
        else:
            return None
    v = total + cur
    return v or None


def _en_amount_tokens(phrase: str) -> list[int | str]:
    out: list[int | str] = []
    for w in re.split(r"[\s-]+", phrase):
        if w in ("and", ""):
            continue
        out.append(w if w in ("hundred", "thousand") else _EN_ONES.get(w) or _EN_TENS[w])
    return out


def _he_amount_tokens(phrase: str) -> list[int | str]:
    out: list[int | str] = []
    for w in phrase.split():
        w = w[1:] if w.startswith("ו") and w[1:] in _HE_NUM else w
        if w == "מאות":
            out.append("hundred")
        elif w in ("אלפ", "אלפימ"):
            out.append("thousand")
        elif w == "אלפיימ":
            out += [2, "thousand"]
        else:
            out.append(_HE_NUM[w])
    return out


# מנהל 273 («הבא» AI מ-272): סכום ששולם במילים — «שילמתי שש מאות» / «I paid six hundred» / «העברתי אלף וחמש מאות»
# ⇒ היה «טוען/ת ששילם/ה <מלוא החוב>» בלי «חלקי» (ההמרה הייתה רק עם עוגן חודשי). ממירים לספרות רצף מילות-מספר
# **רק** צמוד לפועל-תשלום (אחרי מילות מילוי / ביט / חצי-מקדמה), ורק ≥100 או עם מטבע ⇒ ההחלטה זהה לצורה בספרות.
# לא ממירים כשאחרי המספר: תשלומים/פעמים/אחוז/ימים/הודעות («paid two payments», «שילמתי מאה אחוז», «sent a hundred emails»).
_PAID_WORDS_GUARD = (r"(?!\s*(?:תשלומ|פעמ|אחוז|%|ימימ|יומ|שבוע|שנימ|שנה|הודעו|מיילימ|תמונו|"
                     r"payments?\b|installments?\b|instalments?\b|times?\b|percent|days?\b|weeks?\b|years?\b|"
                     r"hours?\b|messages?\b|emails?\b|texts?\b|photos?\b|pictures?\b|screenshots?\b|of\s+(?:them|the|my)\b))")
# מנהל 954 (מבקר 775 · PPPPPPPPPPPPPPPPPPPP 🟠): «איך / בטעות / עד מתי» בין פועל התשלום לסכום העלים את הסכום — «שילמתי במזומן
# 600», «שילמתי בטעות 600», «שילמתי עד עכשיו 600» (חוב 1,200) נרשמו «טוען/ת ששילם/ה 1,200 ₪» (טענת-חלק כטענת-מלא), ו«שילמתי
# בטעות 2400» איבד את טענת-היתר. רק «בביט / בפייבוקס / בהעברה» ותוארי-זמן קצרים היו מותרים שם. עכשיו מותרים גם: אמצעי תשלום
# מוכר («במזומן», «בצ'ק», «באשראי», «בכרטיס», «בהעברה בנקאית», «בפייפאל», «בבנק», «בהוראת קבע»), «בטעות», «בדיוק», צבירה
# («עד עכשיו / עד היום / עד כה»), «בשבוע / בחודש שעבר» — ובאנגלית «in cash», «cash», «by mistake», «mistakenly», «so far».
# במכוון לא: «בערך / כמעט» (נשאר חלקי בלי סכום), «לפחות», נמען («לו», «לדני»), «בטעות פעמיים 600» (מכפלה — ללא שינוי).
# «שילמתי בכרטיס 4580» (4 ספרות בלי מטבע אחרי «בכרטיס» — כנראה סיומת הכרטיס) ⇒ לא סכום. «שילמתי בצ'ק 600 אבל הוא חזר» ⇒
# נשאר כרטיס `check_voided` (ראו `_CHK_AMOUNT_954_RX` ב-`_check_voided_gate_867`), לא «שילם/ה חלק».
_HE_PAID_QUAL_954 = (r"(?:ב-?\s?ה?(?:מזומן|אשראי|כרטיס(?:\s+ה?אשראי)?(?!\s+\d{4}(?![\d.,₪]|\s*(?:ש\"ח|שח|שקל)))|צ['׳’]?ק|שיק|המחאה|פיי\s?פא?ל|העברה\s+בנקאית|בנק|הוראת\s+קבע)"
                     r"|בטעות|בדיוק|עד\s+(?:עכשיו|היום|כה|עתה)|ב(?:שבוע|חודש)\s+שעבר)")
_EN_PAID_QUAL_954 = (r"(?:in\s+cash|cash|by\s+mistake|by\s+accident|mistakenly|accidentally|in\s+error|exactly"
                     r"|so\s+far|to\s+date|until\s+now|up\s+to\s+now|up\s+until\s+now|in\s+total)")
_EN_PAID_WORDS_RX = re.compile((
    r"(\b(?:paid|payed|transferred|wired|deposited|sent|made(?=\s+(?:a|the)\s+(?:deposit|down\s*payment)\b))\s+(?:(?:you|u|it|over|already|just|only|about|around|like|today|yesterday|this\s+morning|earlier|" + _EN_PAID_QUAL_954 + r")\s+)*"
    r"(?:(?:via|by|with|through)\s+(?:bit|paybox|bank\s+transfer|transfer|credit\s+card|card|cash|check|cheque)\s+)?"
    r"(?:(?:half|part\s+of\s+it|a\s+deposit|the\s+deposit|a\s+portion|a\s+down\s*payment)\s*[,:\-]?\s*(?:of\s+|about\s+)?)?)"
    # \b אחרי כל מילה: אחרת «two hundred and fifty» ⇒ «a» מתוך «and» נקרא 1 ⇒ «201nd fifty»
    r"((?:" + _EN_NUMTOK + r")\b(?:(?:\s+and\s+|\s+|-)(?:" + _EN_NUMTOK + r")\b)*)"
    r"(?=\s*(?P<cur>shekels?|nis|ils|dollars?|bucks)?)" + _PAID_WORDS_GUARD).translate(_FINALS))
_HE_PAID_WORDS_RX = re.compile((
    r"((?<![\w])(?:שילמ\w*|שלמת\w*|העבר\w*|הפקד\w*|שלחת\w*|שולמ\w*|שולם|נתתי|מסרתי)\s*"
    r"(?:(?:לכמ|לכ|לך|כבר|רק|בינתיימ|את|היומ|אתמול|הבוקר|שלשומ|ב-?ביט|ב-?פייבוקס|ב-?העברה|" + _HE_PAID_QUAL_954 + r")\s+)*"
    r"(?:(?:ה?חצי|חלק|ה?מקדמה)\s*[,:\-]?\s*(?:של\s+|בסכ\s+)?)?)"
    r"((?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)(?![\w])"
    # מנהל 533 (מבקר 338 PP): «שילמתי אלף 500» / «אלפיים 300» — יחידות בספרות אחרי מילת-אלף, בלי ו׳ ⇒ נספרות
    r"(?:(?:(?<=אלפ)|(?<=אלפימ)|(?<=אלפיימ))\s+(?P<ktail>[1-9]\d\d)(?![\d.,/:]))?"
    r"(?=\s*(?P<cur>ש\"ח|שח|שקל\w*)?)" + _PAID_WORDS_GUARD).translate(_FINALS))


def _amount_words_to_digits(t: str) -> str:
    def sub(rx: re.Pattern[str], tok: Callable[[str], list[int | str]], g: int = 1) -> str:
        def rep(m: re.Match[str]) -> str:
            try:
                v = _words_value(tok(m.group(g)))
            except KeyError:
                return m.group(0)
            if v is None or (v < 100 and not m.group("cur")):
                return m.group(0)
            kt = m.groupdict().get("ktail")
            if kt:
                rest = m.group(0)[m.end(2) - m.start(0):]   # «␠500» — נשאר כמו שהוא אם לא נספר
                if v % 1000 or _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20]):
                    return m.group(1) + str(v) + rest
                v += int(kt)
            elif re.match(r" \d", t[m.end():m.end() + 2]):
                # מנהל 533: «שילמתי חמש מאות 300» ⇒ «500 300» נקרא כמפריד-אלפים ברווח ⇒ 500,300 ₪. מספר שהומר ממילים
                # לא מתמזג עם הספרות שאחריו (פסיק מפריד) ⇒ 500.
                return (m.group(1) if g == 2 else "") + str(v) + ","
            return (m.group(1) if g == 2 else "") + str(v)
        return rx.sub(rep, t)
    if any(c.isascii() and c.isalpha() for c in t):
        t = sub(_EN_AMT_WORDS_RX, _en_amount_tokens)
        t = sub(_EN_PAID_WORDS_RX, _en_amount_tokens, 2)
    t = sub(_HE_AMT_WORDS_RX, _he_amount_tokens)
    return sub(_HE_PAID_WORDS_RX, _he_amount_tokens, 2)


# מנהל 283: תווים בלתי-נראים (רוחב-אפס ZWSP/ZWNJ/ZWJ, WORD JOINER, BOM, סימני כיווניות מוטבעים) בתוך מילה —
# נפוצים בהעתק-הדבק מוואטסאפ/דפדפן — עקפו כל מילת-מפתח: «ה\u200bסר» ו«תפס\u200dיקו לשלוח» סווגו «לא ברור»
# (בקשת הסרה לא כובדה!), «עו\u200b"ד» לא legal.
_INVIS = re.compile("[\u00ad\u200b-\u200d\u202a-\u202e\u2060-\u2064\ufeff]")


_APOS_THOUSANDS_718_RX = re.compile(r"(?<![\w.,'])[1-9]\d{0,2}(?:'\d{3})+(?P<dec>[.,]\d{1,2})?(?!\w|'|[.,]\d)")


def _apos_thousands_718(m: re.Match[str]) -> str:
    """מבקר 718/720: «1'200» ⇒ «1,200»; עם אגורות «1'200.50» / «1'200,50» ⇒ «1,200.50»."""
    dec = m.group("dec") or ""
    return m.group(0)[:len(m.group(0)) - len(dec)].replace("'", ",") + dec.replace(",", ".")


def normalize(text: str) -> str:
    text = _fold(text)   # מנהל 284: רוחב-מלא/מודגש-מתמטי/מילה מעורבת קירילית-לטינית
    t = _INVIS.sub("", _NIKUD.sub("", text or "")).translate(_QUOTES).lower()
    # מבקר 718: גרש/אפוסטרוף כמפריד-אלפים («1'200», «1’000», «1׳200», «1'200'000») ⇒ פסיק — היה נחתך ל-1 ₪.
    t = _APOS_THOUSANDS_718_RX.sub(_apos_thousands_718, t)
    t = _ACRO_1Q.sub(_acro_1q, t.replace("''", '"')).translate(_FINALS)  # אותיות סופיות ⇒ רגילות (גם בתבניות)
    # "תודההההה" ⇒ "תודהה". מנהל 270: לא ספרות — «שילמתי 1000» נקרא 100 ₪, «אשלם 1000 לחודש» ⇒ ₪100 (50 תשלומים)
    t = re.sub(r"([^\d])\1{2,}", r"\1\1", t)
    t = re.sub(r"\s+", " ", t)
    t = _NO_LATER_HE_RX.sub("עד ", t)   # מנהל 486 (מבקר 304🟡)
    # מנהל 498: «אשלם ב-15 ולא לפני» / «ב-15 ולא לפני כן» — «לא לפני» כמשלים בסוף-פסוקית (בלי מועד אחריו) = המועד
    # שכבר נאמר ⇒ היה «עד איזה תאריך?» / «לא ברור». נמחק; «לא לפני ה-15» (מועד אחריו) לא נוגע.
    t = _NOT_BEFORE_TAIL_HE.sub("", t)
    # מנהל 521 (מבקר 331🟡): «לא לפני ה-15» / «לא לפני סוף החודש» ⇒ היה כרטיס, בעוד «not before the 15th» ⇒ 15.4 ו«לא לפני
    # פסח» ⇒ אחרי החג (519). «לא לפני <מועד>» צמוד = מהמועד והלאה ⇒ «ב<מועד>» (כמו האנגלית). רק שלילה **צמודה** ומועד
    # מיד אחריה (יום בחודש / סוף / תחילת / אמצע) — «לא אוכל לשלם לפני ה-15» (498) ו«לא לפני מחר» (כבר נפתר) לא נוגעים.
    t = _NOT_BEFORE_DATE_HE_RX.sub(lambda m: m.group(1) + ("ב-" if m.group(2) else "ב"), t)
    t = _DEFER_UNTIL_HE_RX.sub("אשלמ עד ", t)   # מנהל 498
    t = _POS_IDIOM_PAY_HE_RX.sub("אשלמ ", t)   # מנהל 525 (מבקר 334🟡 KK)
    t = _INSOLVENCY_DENIAL_RX.sub(" ", t)   # מנהל 709 (מבקר 461🟡 VVVVVVVV)
    t = _INSOLVENCY_DENIAL_EN_RX.sub(" ", t)   # גבי מנוע (461 — המקבילה האנגלית)
    t = _LETTER_O_NUM_RX.sub(lambda m: m.group(0).replace("o", "0"), t)   # מנהל 716 (מבקר 467🟡 CCCCCCCCC)
    t = _DIGIT_HUNDREDS_RX.sub(_digit_hundreds, re.sub(r"\s+", " ", t).strip())   # מנהל 873 (מבקר 657 BBBBBBBBBBBBBBBB)
    if "hundred" in t:
        t = _DIGIT_HUNDREDS_EN_RX.sub(_digit_hundreds, t)   # «paid 6 hundred» ⇒ היה 6 ₪
    if " paid " in f" {t} " or "sent" in t or "transfer" in t or "wired" in t or "deposited" in t:
        t = _EN_COLLOQ_HUNDREDS_717_RX.sub(_en_colloq_hundreds_717, t)   # מבקר 717
    if "overpaid" in t or "extra" in t:
        t = _OVERPAID_N_722_RX.sub(lambda m: f"{m['lead']}paid {m['n']} too much", t)   # מבקר 722
        t = _EXTRA_N_722_RX.sub(lambda m: f"{m['verb']} {m['n']} extra", t)
        t = _OVERPAID_BARE_722_RX.sub(lambda m: f"{m['lead']}paid more than i owed", t)
    t = _SUB_K_716_RX.sub(lambda m: str(round(float("0." + m.group(1)) * 1000)), t)   # מבקר 716
    t = _FRAC_K_716_RX.sub(lambda m: _FRAC_K_716[m.group(1) or m.group(2)], t)
    return _amount_words_to_digits(t)


# מבקר 717 (JJJJJJJJJJJJJJJJJJ 🔴): מאות בדיבור אנגלי אחרי פועל-תשלום — «I paid two fifty» (=250) נקרא מלא, ועם מטבע
# «two fifty shekels» ⇒ 52 ₪. מבקר 721 + הכרעת Grok 21.12: גם «one fifty» = 150 (בהקשר תשלום; מחליף את נעילת 273). רק מיד אחרי פועל-תשלום בעבר (לא «at two twenty» — שעה), ולא לפני hundred / thousand.
_EN_UNITS_717 = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
_EN_TENS_717 = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_EN_COLLOQ_HUNDREDS_717_RX = re.compile(
    r"\b(?P<lead>(?:paid|sent|transferred|wired|deposited)\s+(?:you\s+|u\s+)?(?:only\s+|just\s+|about\s+|around\s+)?)"
    r"(?P<u>" + "|".join(_EN_UNITS_717) + r")[\s-]+(?P<t>" + "|".join(_EN_TENS_717) + r")"
    r"(?:[\s-]+(?P<o>" + "|".join(_EN_UNITS_717) + r"))?\b(?![\s-]+(?:hundred|thousand|k\b|grand|o'?clock|pm|am)\b)")


def _en_colloq_hundreds_717(m: re.Match[str]) -> str:
    v = _EN_UNITS_717[m["u"]] * 100 + _EN_TENS_717[m["t"]] + (_EN_UNITS_717[m["o"]] if m["o"] else 0)
    return f"{m['lead']}{v}"


# מבקר 722 (שארית 714): הפועל «overpaid» («I overpaid by 300», «I overpaid you 300», «I overpaid») ו«paid an extra 300»
# ⇒ הצורה הקנונית שכבר נקראת כתשלום-יתר («paid 300 too much» / «paid more than i owed»).
_OVERPAID_N_722_RX = re.compile(r"\b(?P<lead>(?:i|we)\s+(?:have\s+|'ve\s+|just\s+|already\s+)*)?overpaid(?:\s+(?:you|u|by|you\s+by))?\s+"
                                r"(?P<n>(?:₪|\$)?\d(?:[\d,]*\d)?(?:\.\d{1,2})?)")
_OVERPAID_BARE_722_RX = re.compile(r"\b(?P<lead>(?:i|we)\s+(?:have\s+|'ve\s+|just\s+|already\s+|think\s+i\s+)*)overpaid\b(?!\s+\d)")
_EXTRA_N_722_RX = re.compile(r"\b(?P<verb>paid|sent|transferred|wired)\s+(?:you\s+)?an?\s+extra\s+(?P<n>(?:₪|\$)?\d(?:[\d,]*\d)?(?:\.\d{1,2})?)")


# מבקר 716 (IIIIIIIIIIIIIIIIII 🔴): «0.5 אלף» / «.5 אלף» / «0,5 אלף» / «0.3k» נקרא כתשלום מלא, ו«חצי אלף» ⇒ 1,000.
# אלף שבור מתחת ל-1 ⇒ הספרות (500); «חצי / רבע אלף», «half a thousand / half a k» ⇒ 500 / 250. «1.2 אלף» לא נוגע.
_SUB_K_716_RX = re.compile(r"(?<![\w\d.,])0?[.,](\d{1,3})\s*(?:אלפ(?![\w])|k(?![\w]))")
_FRAC_K_716 = {"חצי": "500", "רבע": "250", "half": "500", "quarter": "250"}
_FRAC_K_716_RX = re.compile(r"(?<![\w])(חצי|רבע)\s+(?:ה)?אלפ(?![\w])|\b(half|quarter)\s+(?:a\s+|of\s+a\s+)?(?:thousand|k|grand)\b")


# מנהל 873 (מבקר 657 🟠 BBBBBBBBBBBBBBBB): «<ספרה> מאות» נקרא כיחידות — «העברתי 6 מאות» ⇒ «חלק מהסכום (6 ₪)» ללקוח,
# «שילמתי 12 מאות» על חוב 1,200 ₪ ⇒ «חלק (12 ₪)». במילים («שש מאות») כבר היה נכון. עכשיו «N מאות» (N = 1–99, בלי אפס
# מוביל, לא חלק ממספר / תאריך / שעה) מומר לספרות לפני כל השאר ⇒ ההחלטה זהה לצורה «600». זנב קטן מ-100 צמוד ב-ו׳
# («6 מאות ו-50», «6 מאות וחמישים») מצטרף — כמו «שש מאות וחמישים»; זנב שאחריו מילת-דילוג / אגורות («ו-50 אגורות»,
# «ו-3 תשלומים») נשאר בטקסט כמו שהוא, כמו אחרי «600».
_DIGIT_HUNDREDS_RX = re.compile((
    r"(?<![\w\d.,/:])([1-9]\d?)\s+מאות(?![\w])"
    r"(?P<tail>\s+ו-?\s*(?:(?P<td>[1-9]\d?)(?![\d.,/:])|(?P<tw>(?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)(?![\w])))?"
).translate(_FINALS))

_DIGIT_HUNDREDS_EN_RX = re.compile(
    r"(?<![\w\d.,/:])([1-9]\d?)\s+hundreds?\b"
    r"(?P<tail>\s+and\s+(?:(?P<td>[1-9]\d?)(?![\d.,/:])|(?P<tw>(?!an?\b)(?:" + _EN_NUMTOK + r")\b(?:(?:\s+|-)(?:" + _EN_NUMTOK + r")\b)*)))?")



def _digit_hundreds(m: re.Match[str]) -> str:
    v = int(m.group(1)) * 100
    if not m.group("tail"):
        return str(v)
    head = str(v) + m.group("tail")   # הזנב לא נספר ⇒ נשאר כמו שהוא אחרי «600»
    after = m.string[m.end():m.end() + 20]
    if _PAID_AFTER_SKIP_RX.match(after) or _AGOROT_AFTER_K_RX.match(after):
        return head
    try:
        tok = _en_amount_tokens if m.re is _DIGIT_HUNDREDS_EN_RX else _he_amount_tokens
        tv = int(m.group("td")) if m.group("td") else _words_value(tok(m.group("tw")))
    except (KeyError, ValueError):
        return head
    return str(v + tv) if tv and 0 < tv < 100 else head


# מנהל 716 (מבקר 467🟡 CCCCCCCCC): האות O במקום אפס בתוך מספר — «שילמתי 12OO» / «5oo שקל» (טעות-מקלדת נפוצה) נקרא
# 12 ₪ ⇒ «רשמנו שהעברתם חלק מהסכום (12 ₪)» ולבעלים «חלק (12 ₪) מתוך 1,200 ₪» — סכום שגוי פי 100 ברישום.
# אסימון שמתחיל בספרה ומורכב רק מספרות, o ופסיק-אלפים ⇒ ה-o נקרא 0. לא נוגע: אות לטינית צמודה מלפני / אחרי («a12o», «3of»,
# «2oz»), גרש אחרי («5o'clock»), ספרה / נקודה / פסיק / לוכסן צמודים מלפני (חלק ממספר, תאריך או שבר אחר).
_LETTER_O_NUM_RX = re.compile(r"(?<![a-z\d.,/:])\d(?:,?[\do])*(?![a-z'\"\d])")   # כולל מפריד-אלפים: «1,2oo»


# מנהל 709 (מבקר 461🟡 VVVVVVVV): הכחשה מפורשת של חדלות פירעון — «לא הוכרזתי פושט רגל, אשלם מחר», «מעולם לא פשטתי
# רגל», «לא מונה לי נאמן», «לא קיבלתי הפטר», «אני לא בהליך פשיטת רגל» — תויגה insolvency ⇒ דחוף + השהיית-בעלים,
# וההבטחה אבדה. שלילה **צמודה** לפועל / להליך ⇒ הפסוקית נמחקת בנרמול (שאר ההודעה מסווגת כרגיל).
# לא נמחק (נשאר insolvency — הטעות לכיוון הבטוח): «עדיין לא / עוד לא / טרם קיבלתי הפטר» ו«לא קיבלתי הפטר עדיין»
# (= בתוך ההליך, לפני הפטר) · «לא רק ש…» · שלילה רחוקה («לא אשלם, פשטתי רגל») · חדלות נוספת באותה הודעה
# («לא קיבלתי הפטר, אני בהליך חדלות פירעון» — הפסוקית השנייה נשארת ומתויגת).
_INSOLVENCY_DENIAL_RX = re.compile((
    r"(?<![\w])(?<!עדיין )(?<!עוד )(?:ו|ש)?(?:(?:אני|אנחנו|אנו)\s+)?(?:(?:מעולם|אף פעם|בחיים|בכלל|ממש)\s+)?"
    r"(?<!עדיין )(?<!עוד )לא\s+(?:(?:מעולם|אף פעם|בכלל)\s+)?(?:"
    r"(?:הוכרזתי|הוכרזנו)\s+(?:כ)?(?:(?:פושט|פושטת|פושטי)\s+(?:ה)?רגל|חדל(?:ת|י)?\s+פירעון)"
    r"|(?:פשטתי|פשטנו)\s+(?:את\s+ה)?רגל"
    r"|(?:מונה|מונתה|מינו|מינה)\s+(?:לי|לנו|עלי|עליי|עלינו)\s+(?:נאמן|נאמנה|כונס(?:ת)?(?:\s+נכסים)?|מפרק|מפרקת|מנהל מיוחד)"
    r"|(?:(?:קיבלתי|קיבלנו)|(?:ניתן|נתנו|הוציאו)\s+(?:לי|לנו))\s+(?:צו\s+)?(?:ה)?הפטר"
    r"|(?:נמצא\w*\s+)?ב(?:שום\s+)?(?:הליך|הליכי)\s+(?:של\s+)?(?:פשיטת רגל|חדלות פירעון|פירוק|כינוס נכסים)"
    r"|(?:נמצא\w*\s+)?בפשיטת רגל"
    r")(?![\w])(?!\s+(?:עדיין|עוד|בינתיים|כרגע)(?![\w]))"
).translate(_FINALS))


# גבי מנוע (מבקר 461 · VVVVVVVV, המקבילה האנגלית ל-709): «I'm not bankrupt, will pay friday», «I never filed for
# bankruptcy», «we are not in bankruptcy» — תויגו insolvency וההבטחה אבדה. שלילה צמודה ⇒ הפסוקית נמחקת.
# לא נמחק (נשאר insolvency): «not bankrupt yet» / «haven't filed yet» / «not yet» (= לפני / בתוך הליך), «not only».
_INSOLVENCY_DENIAL_EN_RX = re.compile(
    r"\b(?:i|we)\s*(?:['’]m|['’]re|\s+am|\s+are|['’]ve|\s+have|\s+had|\s+did)?\s*(?:never|not|n['’]t|no\s+longer)\s+"
    r"(?:(?:ever|been)\s+)*(?:"
    r"(?:declared\s+|gone\s+|went\s+|go\s+)?(?:bankrupt|insolvent)"
    r"|(?:in|under|going\s+through)\s+(?:any\s+)?(?:bankruptcy|insolvency|receivership|liquidation)(?:\s+proceedings?)?"
    r"|(?:filed?|declared?)\s+(?:for\s+)?(?:bankruptcy|insolvency)"
    r")\b(?!\s+(?:yet|still|so\s+far)\b)")


# מנהל 486 (מבקר 304🟡): «לא יאוחר מה-15» / «לא אחרי ה-15» / «אשלם לא יאוחר ממחר» ⇒ UNKNOWN או הבטחה בלי מועד
# («עד מתי?» שוב), בעוד «no later than the 15th» ⇒ 15.4. = «עד ה-15» ⇒ משכתבים ל«עד» — רק כשאחריו פותח-ביטוי-מועד
# (יום בחודש / מחר / יום בשבוע / סוף/תחילת / חודש-בשם), כך ש«לא אחרי פסח» (שלילה, מבקר 301 E) לא נוגע. «לא לפני
# ה-15» = «ב-15 או אחריו» — לא «עד», לא נוגע (נשאר כרטיס/שאלה).
def _no_later_he() -> re.Pattern[str]:
    start = r"(?:יומ\s|-\s*\d{1,2}(?![\d./])|" + _NEG_DATE_START_HE + r")"
    return re.compile((r"(?<![\w])ו?לא\s+(?:יאוחר|יותר\s+מאוחר|אחרי)\s+(?:מאשר\s+|מנ\s+|מ(?=\S))?(?=" + start + r")")
                      .translate(_FINALS))


_NOT_BEFORE_DATE_HE_RX = re.compile(
    r"(?<![\w])(ו?)לא\s+(?:לפני|קודמ)\s*(?:(?:ה\s*)?-?\s*(?=(\d{1,2})(?!\d))|(?=(?:סופ|תחילת|אמצע)\s))")


_NOT_BEFORE_TAIL_HE = re.compile(r"(?<=\S)\s*,?\s*ו?לא\s+(?:לפני|קודמ)(?:\s+(?:כנ|זה|זה כבר))?(?=\s*(?:$|[,.;:!?()]))"
                                 .translate(_FINALS))


# מנהל 498: «לא יכולה לשלם עד יום שני» / «אני לא יכול לשלם לפני ה-15» = מתי כן ⇒ «אשלם עד …» (ראו _DEFER_UNTIL ב-detect).
def _defer_until_he() -> re.Pattern[str]:
    return re.compile((
        r"(?<![\w])(?:לא|אינני|איני)\s+(?:(?:באמת|ממש|כרגע|עדיינ)\s+)?"
        r"(?:יכול|יכולה|יכולימ|יכולות|אוכל|נוכל|מסוגל|מסוגלת|מסוגלימ)\s+(?:לשלמ|להעביר|לסדר)"
        r"(?:\s+(?:את\s+)?(?:זה|החוב|הסכומ|התשלומ|היתרה|החשבונית|הכל|הכול))?\s+(?:עד|לפני)\s+"
        r"(?=(?:ה-?\s*\d{1,2}(?!\d))|" + _NEG_DATE_START_HE + r"|יומ\s|סופ|תחילת)").translate(_FINALS))


class _LazyRx:
    """התבנית תלויה ב-_NEG_DATE_START_HE שמוגדר בהמשך הקובץ ⇒ קומפילציה בשימוש הראשון."""

    def __init__(self, factory: Callable[[], re.Pattern[str]]) -> None:
        self._factory = factory
        self._rx: re.Pattern[str] | None = None

    def sub(self, repl: str, t: str) -> str:
        if self._rx is None:
            self._rx = self._factory()
        return self._rx.sub(repl, t)


_NO_LATER_HE_RX = _LazyRx(_no_later_he)
_DEFER_UNTIL_HE_RX = _LazyRx(_defer_until_he)


# מנהל 525 (מבקר 334🟡 KK): «אוכל בלי בעיה לשלם לפני פסח» / «אין לי שום בעיה לשלם ב-15» / «לא אשכח לשלם לפני פסח» ⇒
# אין מועד — «בלי/אין/לא» של ביטוי **חיובי** נקרא כשלילה (שער-השלילה של «לפני <חג>» סורק כל «לא/בלי» קודם במשפט),
# ו«לשלם ב-15» בלי פועל-הבטחה לא נתפס. ביטוי-חיובי מרשימה סגורה (בלי בעיה / אין (לי) (שום) בעיה / לא תהיה בעיה /
# לא אשכח / בלי ספק) + «לשלם/להעביר» (+מושא) **ומיד אחריו פותח-מועד** ⇒ «אשלם». בלי מועד אחריו — לא נוגעים.
def _pos_idiom_pay_he() -> re.Pattern[str]:
    return re.compile((
        r"(?<![\w])(?:(?:אני\s+|אנחנו\s+)?(?:אוכל|נוכל|יכול|יכולה|יכולימ)\s+)?"
        r"(?:בלי\s+(?:שומ\s+)?(?:בעיה|ספק)|אינ\s+(?:לי\s+|לנו\s+)?(?:שומ\s+)?בעיה|לא\s+(?:תהיה\s+)?(?:שומ\s+)?בעיה"
        r"|לא\s+(?:אשכח|נשכח))\s+(?:(?:אוכל|נוכל)\s+)?(?:לשלמ|להעביר)"
        r"(?:\s+(?:את\s+)?(?:זה|החוב|הסכומ|התשלומ|היתרה|החשבונית|הכל|הכול))?\s+"
        r"(?=(?:לפני|עד)\s|(?:ב|ה)-?\s*\d{1,2}(?!\d)|" + _NEG_DATE_START_HE + r"|יומ\s|סופ|תחילת)").translate(_FINALS))


_POS_IDIOM_PAY_HE_RX = _LazyRx(_pos_idiom_pay_he)


@cache
def _c(pat: str) -> re.Pattern[str]:
    """קומפילציה של תבנית שרצה על טקסט מנורמל: גם בה אותיות סופיות ⇒ רגילות."""
    return re.compile(pat.translate(_FINALS))


# מנהל 948 (מבקר 769 · JJJJJJJJJJJJJJJJJJJJ): «do you take cash?» / «אפשר לשלם במזומן?» / «can I pay by check?» /
# «אפשר בצ'ק?» ⇒ HOW_TO_PAY נקי: טיוטת קישור וכרטיס «שאל/ה איך משלמים — נשלח קישור תשלום», בלי שום סימן לכך
# שנשאלה שאלת כן / לא על אמצעי שהקישור לא מבטיח — ורק בעל העסק יודע אם מקבלים מזומן / צ׳ק. החלק שאינו תלוי בהכרעת
# המוצר (940: מה עונים ללקוח/ה על אמצעי שמחוץ לקישור): הטיוטה ללקוח/ה לא משתנה, והכרטיס נוקב באמצעי, עולה לבעל
# העסק (NORMAL) ומקבל תג `offline_method_question`. לא מסומן: כשההודעה מזכירה גם אמצעי שהקישור כן מציע («מזומן או
# כרטיס?», «בכרטיס במקום במזומן?») — הקישור עונה; וכשהאמצעי נשלל («אין לי מזומן», «not cash», «instead of cash»).
# רק מזומן וצ׳ק: ביט / פייבוקס / פייפאל / העברה נשארים HOW_TO_PAY רגיל — דף התשלום עשוי להציע אותם, ו«אפשר לשלם
# בביט?» נעול כרגיל ב-test_mgr730. תוצאה נלווית: במצב safe_auto הטיוטה כבר לא נשלחת לבד (הסלמה ⇒ auto_send=False) —
# בעל העסק מאשר / עורך אותה, כמו בכל כרטיס; לפני כן «do you take cash?» נענה אוטומטית בקישור בלי תשובה לשאלה.
_OFFLINE_METHODS_948 = (
    ("מזומן", r"(?<![\w])(?:ב|ה|ל)?מזומנ(?:ימ)?(?![\w])|\bcash\b(?!\s*-?\s*(?:flow|problems?|issues?|shortage|crunch|strapped|poor))"),
    ("צ׳ק", r"(?<![\w])(?:ב|ה|ל)?(?:צ['׳’]?ק(?:ימ)?|שיק(?:ימ)?|המחא(?:ה|ות))(?![\w])|\b(?:cheques?|checks)\b"
             r"|\b(?:by|with|via|a|take|accept|personal|post-?dated)\s+check\b"),
)
_LINK_METHOD_948 = (r"(?<![\w])(?:ב|ה|ל)?(?:כרטיס|אשראי|קישור|לינק|אונליינ)(?![\w])"
                    r"|\b(?:card|credit|debit|online|link)\b")
_METHOD_NEG_948 = (r"(?:אינ|בלי|ללא|לא|במקומ)\s+(?:לי\s+|לנו\s+|עליי\s+|עלי\s+)?(?:את\s+)?$"
                   r"|\b(?:no|not|without|instead\s+of|rather\s+than|don'?t\s+have(?:\s+any)?|do\s+not\s+have(?:\s+any)?"
                   r"|have\s+no|out\s+of)\s+(?:a\s+|any\s+|the\s+|my\s+)?$")

# «במזומן אני לא יכולה, איך משלמים?» / «cash I can't do» — השלילה באה אחרי האמצעי
_METHOD_NEG_AFTER_948 = (r"\s*(?:אני\s+|אנחנו\s+)?(?:לא|אינ)(?![\w])"
                         r"|\s*(?:i|we)\s+(?:can'?t|cannot|can\s+not|don'?t|do\s+not|won'?t)\b"
                         r"|\s+(?:isn'?t|aren'?t|is\s+not|are\s+not)\b")


def _offline_method_948(t: str) -> str | None:
    """האמצעים שמחוץ לקישור שנשאלו ב-`t` (מקופל), מחוברים ב«/» — או None (אין, נשללו, או שנשאל גם אמצעי שבקישור)."""
    if _s(_LINK_METHOD_948, t):
        return None
    found = []
    for label, pat in _OFFLINE_METHODS_948:
        m = _s(pat, t)
        if m and not _s(_METHOD_NEG_948, t[:m.start()]) and not _m(_METHOD_NEG_AFTER_948, t[m.end():]):
            found.append(label)
    return " / ".join(found) or None


def _s(pat: str, t: str) -> re.Match[str] | None:
    return _c(pat).search(t)


def _fm(pat: str, t: str) -> re.Match[str] | None:
    return _c(pat).fullmatch(t)


def _m(pat: str, t: str) -> re.Match[str] | None:
    return _c(pat).match(t)


# תחיליות עבריות נפוצות לפני מילה: ו/ש/כש/ה/ב/ל/מ וצירופים
_P = r"(?<![\w])(?:ו?(?:כש|ש|ה|ב|ל|מ){0,2})?"
_E = r"(?![\w])"


def _w(*words: str) -> str:
    """מילה שלמה עם תחיליות מותרות."""
    return _P + "(?:" + "|".join(words) + ")" + _E


def _ws(*stems: str) -> str:
    """שורש + כל סיומת (למשל שילמ ⇒ שילמתי/שילמנו/שילמה)."""
    return _P + "(?:" + "|".join(stems) + r")\w*"


# מנהל 286: «ולא» / «וטרם» / «ועוד לא» (ו החיבור) — «שכחתי ולא שילמתי» נקרא paid_claim (הלקוח אמר שלא שילם!).
# מנהל 289: «לא באמת שילמתי» ⇒ paid_claim («תודה שעדכנתם, נבדוק את התשלום»); «לא הבטחתי שאשלם מחר» /
# «מעולם לא אמרתי שאשלם» ⇒ promise עם מועד (נרשם «הבטחה» שהלקוח הכחיש). פועל אמירה/הבטחה מכחיש + «ש» צמודה.
_NEG_BEFORE = _c(r"(?:(?<![\w])ו?(?:לא|טרם|עוד לא|עדיין לא|אף פעם לא|לא ממש|לא באמת|בלי ש|מבלי ש|אל|אין צורך|"
                 r"לא (?:צריך|צריכה|צריכים|ביקשתי|ביקשנו|מבקש|מבקשת|רוצה|התכוונתי)(?: ל)?|"
                 r"לא (?:אמרתי|אמרנו|הבטחתי|הבטחנו|התחייבתי|התחייבנו|הסכמתי|הסכמנו|כתבתי|כתבנו|טענתי|טענו)(?: ש| כי)?|"
                         r"לא\s+\w+\s+ש)\s*$)")


# מנהל 269/274: שם חוג/קורס או נושא שיעור שנשמע מפחיד («החוג של עורכי הדין הצעירים», «קורס עורך דין צעיר»,
# «החוג של המשטרה הקהילתית», «שיעור על חובות ונכסים», «police class») ⇒ מוחקים לפני בדיקה חוזרת של כוונה מגינה.
# הטקסט כבר מנורמל (אותיות סופיות ⇒ רגילות: «עורכ», «דינ») — 274: 269 לא תפס «עורך» לבד מסיבה זו.
_CLASS_WORD = r"(?:ב|ה|ל|ו|מ|ש|בה|לה|שה|וה){0,1}(?:חוג|קורס|סדנ\w*|שיעור\w*|קייטנ\w*|הרצא\w*)"
_CLASS_NAME_RX = re.compile(
    _CLASS_WORD + r"\s+(?:(?:של|על|בנושא|ל)\s+)?(?:ה|ל)?"
    r"(?:(?:עורכי|עורכ|עורכת|עו\"ד)(?:\s+(?:ה)?די[נן])?|משטר\w*|שוטר\w*|משפט\w*|חובות(?:\s+ו(?:ה)?נכסי\w*)?)"
    r"(?:\s+(?:ה)?(?:צעיר|קטנ|קהילתי|ילדי)\w*)?"
    r"|\b(?:young\s+|junior\s+|little\s+)?(?:lawyers?|police|cops?|court\s*yard|mock\s+trial|debt[-\s]free)\s+"
    r"(?:dance\s+)?(?:class|course|workshop|camp|club)\b",
    re.I)


def _strip_class_names(t: str) -> str:
    return _CLASS_NAME_RX.sub(" ", t)


# מבקר 765 (FFFFFFFFFFFFFFFFFFFF 🔴): שלילה שנצמדת ל-«ש» הזיקה לא נקראה — «סליחה שלא שילמתי», «מצטערת שלא
# שילמתי», «חבל שלא שילמנו בזמן», «זה שלא שילמנו זה בגלל בעלי» ⇒ paid_claim: לבעל העסק «טוען/ת ששילם/ה 1,200 ₪»
# + השהיה, כשהלקוח/ה כתב/ה את ההפך. עכשיו «שלא» / «שטרם» / «כשלא» / «ושלא» לפני הפועל = שלילה, כמו «לא».
# חריג — שלילה כפולה או ציטוט של טענת העסק: «אין מצב שלא שילמתי», «לא יכול להיות שלא שילמתי», «מי אמר שלא
# שילמתי?», «כתבתם שלא שילמתי» ⇒ נשאר כמו קודם (הלקוח/ה טוען/ת ששילם/ה, או מתווכח/ת עם הקביעה שלא).
_SHE_NEG_765 = _c(r"(?<![\w])(?:ו|כ)?ש(?:לא|טרמ|אפ פעמ לא|מעולמ לא)\s*$")
_SHE_NEG_KEEP_765 = _c(
    r"(?<![\w])(?:אינ מצב|אינ סיכוי|אינ שומ סיכוי|לא יכול להיות|לא ייתכנ|לא יתכנ|לא נכונ|לא הגיוני|לא סביר|לא מצב|"
    r"מי אמר|מי קבע|מי החליט|מה פתאומ|מאיפה (?:לכמ|לכ|לכנ)|"
    r"(?:את|אתה|אתמ|אתנ|הוא|היא|המ)?\s*(?:טוענ\w*|אומר\w*|כותב\w*|חושב\w*|כתבת\w*|אמרת\w*|טענת\w*|רשמת\w*)|"
    r"כתוב(?: (?:לי|לנו|אצלכמ|פה|כאנ|שמ))?|רשומ(?: (?:לי|לנו|אצלכמ|פה|כאנ|שמ))?)\s+ש(?:לא|טרמ)\s*$")


# מבקר 767 (HHHHHHHHHHHHHHHHHHHH 🔴): ספק/שלילה על הפועל הראשי — «I don't think I paid», «I'm not sure I paid»,
# «I doubt I paid», «אני לא חושבת ששילמתי» ⇒ paid_claim: «טוען/ת ששילם/ה 1,200 ₪» + השהיה, כשהלקוח/ה כתב/ה שכנראה
# לא שילם/ה. עכשיו ספק בגוף ראשון על «ששילמתי» / «(that) I paid» אינו טענת תשלום (כמו «לא בטוחה אם שילמתי»).
# לא נתפס במכוון: גוף שני («אתם לא חושבים ששילמתי?», «you don't think I paid?») — ויכוח עם העסק; שלילה כפולה
# («I don't think I haven't paid», «לא חושבת שלא שילמתי»); ספק חיובי («אני חושבת ששילמתי», «I think I paid»).
# «אין לי ספק ששילמתי» / «I have no doubt I paid» / «without a doubt I paid» ⇒ נשאר טענת תשלום.
_DOUBT_PAID_HE_767 = _c(
    r"(?<![\w])(?<!את )(?<!אתה )(?<!אתמ )(?<!אתנ )(?<!הוא )(?<!היא )(?<!המ )"
    r"(?:לא (?:חושב\w*|מאמינ\w*|נראה לי|נראה לנו|זכור לי|זכור לנו)|(?:יש לי |יש לנו )?(?<!אינ לי )(?<!אינ לנו )(?<!אינ )(?<!בלי )(?<!ללא )(?<!שומ )(?<!כל )ספק(?: גדול| רב)?|מסופק\w*|מפקפק\w*)"
    r" (?:אמ |ב(?:כלל|אמת) )?ש(?:כבר |בכלל |באמת )?(?:שילמ|העבר|הפקד|סגר|הסדר)")
_DOUBT_PAID_EN_767 = re.compile(
    r"(?<!\byou\s)(?<!\bu\s)(?<!\bthey\s)"
    r"\b(?:(?:don'?t|dont|do\s+not)\s+(?:really\s+|actually\s+)?(?:think|believe|reckon|suppose|imagine)"
    r"|(?<!\bno\s)(?<!\bany\s)(?<!\bwithout\s)(?<!\bwithout\sa\s)(?<!\bzero\s)doubt(?:\s+(?:it|very\s+much))?|(?:not|ain'?t|isn'?t|aren'?t)\s+(?:so\s+|too\s+|really\s+|100%\s+|entirely\s+)?(?:sure|certain|convinced|positive))"
    r"\s+(?:that\s+)?(?:i|we)(?:'ve|\s+have|\s+had|\s+already|\s+actually|\s+ever|\s+even|\s+did)*\s+"
    r"(?:paid|payed|pay|transferred|transfer|wired|sent|send|deposited|settled)\b"
    r"(?:\s+(?:it|this|that|you|(?:the|this|that|my|our)\s+(?:money|payment|funds|invoice|bill|balance)))?(?:\s+yet)?", re.I)


def _hits(pattern: re.Pattern[str], t: str, *, negatable: bool = False) -> bool:
    for m in pattern.finditer(t):
        if negatable and _NEG_BEFORE.search(t[max(0, m.start() - 22):m.start()]):
            continue
        if negatable and _SHE_NEG_765.search(t[max(0, m.start() - 22):m.start()]) \
                and not _SHE_NEG_KEEP_765.search(t[max(0, m.start() - 60):m.start()]):
            continue
        return True
    return False


# מנהל 250 (סריקת גבולות מילה): חלק שמתחיל באות עברית יכול היה להתחיל באמצע מילה —
# «די לשלוח» בתוך «כדי לשלוח» ⇒ הסרה לצמיתות של לקוח ששאל איך לשלם; «נזק» בתוך «טרנזקציה» ⇒ מחלוקת;
# «חולה» בתוך «כחולה» ⇒ השהיה. השער: תחילת ההתאמה = תחילת מילה, או אחרי תחילית עברית תקנית בלבד
# (ו/ש/כש/ה/ב/ל/מ, כמו _P). lookbehind בלבד ⇒ נקודת ההתחלה לא זזה ובדיקת השלילה (_NEG_BEFORE) לא משתנה.
_HEB_START = re.compile(r"^(?:\(\?:|\(|\^)*[\u05D0-\u05EA]")


def _lead_variants() -> list[str]:
    units = ("כש", "ש", "ה", "ב", "ל", "מ")
    out = {""}
    for a in ("", "ו"):
        out.add(a)
        for u1 in units:
            out.add(a + u1)
            for u2 in units:
                out.add(a + u1 + u2)
    return sorted(v.translate(_FINALS) for v in out if v)


def _word_start_guard() -> str:
    by_len: dict[int, list[str]] = {}
    for v in _lead_variants():
        by_len.setdefault(len(v), []).append(v)
    alts = [r"(?<![\u05D0-\u05EA])"]
    for n in sorted(by_len):
        alts.append(r"(?<=(?<![\u05D0-\u05EA])(?:" + "|".join(by_len[n]) + "))")
    return "(?:" + "|".join(alts) + ")"


_WSG = _word_start_guard()


def _guard(part: str) -> str:
    return _WSG + "(?:" + part + ")" if _HEB_START.match(part) else part


# מנהל 285: פשיטת רגל בפועל, גוף ראשון בלבד («הלקוח שלי פשט רגל» = לקוח שלא שילם לו, לא חדלות של הלקוח שלנו)
_INSOLVENT_ME = (r"(?<![\w])(?:פשטתי|פשטנו)\s+רגל(?![\w])|(?<![\w])(?:אני|אנחנו)\s+(?:כבר\s+|עכשיו\s+)?(?:פושט|פושטת|פושטי)\s+רגל(?![\w])"
                 r"|(?<![\w])הכריזו\s+(?:עלי|עליי|עלינו)\s+(?:כ)?(?:פושט|פושטת|פושטי)\s+רגל(?![\w])"
                 # מנהל 707 (מבקר 459 · TTTTTTTT 🔴): צורות נפוצות שנפלו ל-UNKNOWN / CANT_PAY בלי insolvency ⇒ תזכורות
                 # או הצעת פריסה לחייב בהליך / אחרי הפטר. הכול גוף ראשון (אני / החברה שלי); צד שלישי שלא שילם — לא.
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:פשטתי|פשטנו)\s+את\s+הרגל(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:הוכרזתי|הוכרזנו)\s+(?:כ)?(?:(?:פושט|פושטת|פושטי)\s+(?:ה)?רגל|חדל(?:ת|י)?\s+פירעון)(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:אני|אנחנו)\s+(?:כבר\s+|עכשיו\s+)?חדל(?:ת|י)?\s+פירעון(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:מונה|מונתה|מינו|מינה)\s+(?:לי|לנו|עלי|עליי|עלינו)\s+(?:כבר\s+)?(?:נאמן|נאמנה|כונס|כונסת|מפרק|מפרקת|מנהל מיוחד)(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:יש|ניתן|ניתנ|נתנו|הוציאו)\s+(?:לי|לנו)\s+(?:כבר\s+)?(?:צו\s+)?(?:ה)?הפטר(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:קיבלתי|קיבלנו)\s+(?:כבר\s+)?(?:צו\s+)?(?:ה)?הפטר(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:אני|אנחנו)\s+(?:כבר\s+)?(?:אחרי|לאחר)\s+(?:צו\s+)?(?:ה)?הפטר(?![\w])"
                 r"|(?<![\w])(?:ו|ש|וש|כש)?(?:(?:ה)?(?:חברה|עסק|עמותה|שותפות)\s+(?:שלי|שלנו)|אני|אנחנו)\s+(?:כבר\s+|עכשיו\s+|נמצא\w*\s+)?"
                 r"ב(?:הליך\s+|הליכי\s+)?(?:פירוק|כינוס(?:\s+נכסים)?|הקפאת\s+הליכים)(?![\w])"
                 r"(?!\s+(?:ה)?(?:נישואין|נישואים|שיתוף|בית|משפחה|תא|זוגיות|קשר|חבילה))"
                 r"(?!.{0,40}לא\s+(?:שילמ|העביר)\w*\s+לי)"
                 # גבי מנוע (#29 q29-i2): «החברה נכנסה להליך פירוק, תפנו למפרק» — כניסה **ל**הליך, והפניה למפרק / נאמן
                 r"|(?<![\w])(?:(?:ה)?(?:חברה|עסק|עמותה|שותפות)(?:\s+(?:שלי|שלנו))?|אני|אנחנו)\s+(?:כבר\s+)?(?:נכנס\w*|עבר\w*)\s+"
                 r"ל(?:הליכ\w*\s+)?(?:פירוק|כינוס(?:\s+נכסים)?|הקפאת\s+הליכים|חדלות\s+פירעון|פשיטת\s+רגל)(?![\w])"
                 r"|(?<![\w])(?:תפנו|פנו|תפנה|תפני|לפנות)\s+(?:ל|אל\s+)(?:ה)?(?:מפרק|מפרקת|נאמנ|נאמנה|כונס|כונסת)(?![\w])")
# מצב רגיש בתוך cant_pay (מחלה/אשפוז/אבל) — משותף לתגית sensitive ולסדר הכוונות מול הצעה שנשלחה
# מנהל 299: אבל באנגלית — קרוב משפחה שנפטר («my dad passed», «my mother died», «lost my father last week»).
_EN_KIN = (r"(?:dad|father|mom|mum|mother|husband|wife|son|daughter|brother|sister|partner|grandma|grandpa"
           r"|grandmother|grandfather|parent|baby|child|kid)")
_EN_BEREAVE = (r"\b(?:my|our)\s+(?:\w+\s+)?" + _EN_KIN + r"s?\s+(?:just\s+|recently\s+|suddenly\s+)?(?:died\b|passed\s+away\b"
               r"|passed(?=\s*(?:$|[,.!;:\-–—]|(?:last|this|yesterday|today|on|in|recently|earlier)\b)))"
               # מבקר 213🟠 (המראה באנגלית של 212): «he's/she is no longer with us», «she passed» (סוף משפט / זמן בלבד —
               # לא «she passed the exam»), «the account holder is deceased», «RIP dad»
               r"|\b(?:he|she|they)\s*(?:['’]s|['’]re|\s+is|\s+are|\s+has|\s+have)?\s+(?:sadly\s+)?no\s+longer\s+with\s+us\b"
               r"|\b(?:he|she)\s+(?:has\s+|just\s+|sadly\s+)?passed(?=\s*(?:$|[,.!;:\-–—]|(?:away|last|this|yesterday|today|on|in|recently|earlier)\b))"
               r"|\b(?:is|was|has\s+been)\s+(?:now\s+)?deceased\b|\bthe\s+deceased\b"
               r"|\b(?:rip|r\.i\.p\.?)\s+(?:my\s+|our\s+)?" + _EN_KIN + r"\b"
               # סט #23 (גבי מנוע ⇒ 213): «Mom died on Tuesday», «my husband was killed in an accident»,
               # «The person you're texting has died»
               r"|\b(?:mom|mum|dad|mommy|mummy|daddy|grandma|grandpa)\s+(?:just\s+|recently\s+|suddenly\s+)?(?:died|passed\s+away)\b"
               r"|\b(?:my|our)\s+(?:\w+\s+)?" + _EN_KIN + r"s?\s+(?:was|were|got)\s+killed\b"
               r"|\b(?:the\s+)?(?:person|customer|client|account\s+holder)\s+(?:you(?:['’]re|\s+are)\s+"
               r"(?:texting|messaging|emailing|writing\s+to|contacting|trying\s+to\s+reach)\s+)?(?:has\s+|had\s+)?(?:died|passed\s+away)\b"
               r"|\b(?:lost|buried)\s+(?:my|our)\s+(?:\w+\s+)?" + _EN_KIN + r"\b(?!\s*['’]?s\b|\s+(?:card|phone|keys?|wallet|number))"
               r"|\bsitting\s+shiva\b")
# מבקר 212🟠: אבל בעברית שלא נתפס — «אבא שלי נפתר» (שגיאת כתיב; «נפתר» לבדו = «נפתרה הבעיה» ⇒ רק אחרי קרוב),
# «הוא כבר לא בין החיים», «בעלי ז"ל».
_HE_KIN = r"(?:אבא|אמא|אבי|אמי|בעלי|אשתי|בני|בתי|הבנ|הבת|סבא|סבתא|אחי|אחותי|הורי|ההורימ)(?:\s+שלי)?"
_HE_BEREAVE = (r"(?<![\w])" + _HE_KIN + r"\s+(?:נפתר|נפתרה|נפתרו)(?![\w])"
               r"|(?<![\w])(?:כבר\s+)?(?:לא|איננו|אינו|אינה|איננה|אינמ)\s+בינ\s+ה?חיימ(?![\w])"
               r"|(?<![\w])ז\"ל(?![\w])")
# מנהל 646 (מבקר 418 · UUUUUU 🟡): «היא נפטרה מהחוב הזה מזמן» = נפטרה **מהחוב** (סגרה אותו), לא פטירה — היה deceased
# + «מצטערים לשמוע» ללקוחה חיה. 259 החריג רק «נפטרתי» (גוף ראשון). מצורף לכל זיהוי פטירה.
_NOT_RID = r"(?!\w*\s+מ(?:ה)?(?:חוב|חובות|חשבונ|חשבונית|תשלומ|הלוואה|משכנתא|מינוס)(?![\w]))"
# ר-6: פטירה של בעל/ת החשבון / הקו (משותף לזיהוי ולתיוג deceased; מנהל 645 — גם מכריע מול wrong_person)
_DECEASED_HOLDER = (r"(?:נפטר|נפטרה|הלך לעולמו|הלכה לעולמה) לי (?:ה)?(?:אבא|אמא|בעל|בעלי|אשתי|אישה|בן|בת|אח|אחות)"
                    r"|(?:הוא|היא|בעלי|אשתי|אבא|אמא|אבי|אמי|הלקוח|הלקוחה|בעל החשבון)\w*(?: שלי)?[\s,\-–]+(?:\w+[\s,]+)?"
                    r"(?:נפטר|נפטרה|הלך לעולמו|הלכה לעולמה|נהרג|נהרגה)" + _NOT_RID)
_DECEASED_HOLDER_EN = r"\b(?:he|she)\s+(?:has\s+|had\s+|recently\s+|just\s+)?(?:passed\s+away|died(?!\s+(?:laughing|of\s+laughter|inside|of\s+embarrassment))|is\s+deceased)\b"
# מנהל 646 (מבקר 418 · SSSSSS 🟠): לשונות-אבל על בעל/ת הקו — 645 הכיר רק «נפטר/ה». «זה הטלפון של אבא ז״ל», «…של סבא,
# הוא כבר לא איתנו» ⇒ היו wrong_person (טלפון נמחק, «סליחה על ההטרדה!», בלי deceased); «זה הטלפון של המנוח»,
# «this is my late father's phone» ⇒ unknown (תזכורות ממשיכות לטלפון של מת); «my grandma passed, this is her phone» ⇒
# cant_pay בלי deceased. עכשיו: קרוב/ה + ז״ל/ע״ה/זכרונו לברכה/המנוח/ה · «הטלפון של המנוח/ה» · «הוא/היא כבר לא איתנו» /
# «לא בין החיים» · late <kin>'s phone · «<kin> passed … this is her phone» ⇒ deceased (ר-6), קודם ל-wrong_person.
# «המנוחה» לבד = «ההפסקה» ⇒ רק אחרי קרוב/ה או «של». «הוא לא איתנו» בלי «כבר/יותר» ⇒ לא (= לא כאן כרגע).
_DEC_KIN = (r"(?:אבא|אמא|אבי|אמי|בעלי|אשתי|סבא|סבתא|סבי|סבתי|אחי|אחותי|בני|בתי|הלקוח|הלקוחה|בעל החשבונ|בעלת החשבונ"
            r"|ה(?:אבא|אמא|סבא|סבתא|בעל|אישה))(?:\s+שלי)?")
# מנהל 648 (מבקר 419 · VVVVVV 🟡): «חנות אבי ז״ל — שילמתי» — קרוב/ה ז״ל **בסמיכות לשם-עסק / הנצחה** (עסק שירשה, «על שם
# אבי ז״ל») ⇒ היה deceased ללקוחה חיה ומשלמת. רשימה סגורה של שמות-עסק/הנצחה לפני הקרוב/ה ⇒ לא פטירת בעל/ת הקו.
_DEC_NOT_AFTER = "".join(r"(?<!" + w + r"\s)" for w in (
    "חנות", "נגריית", "מסעדת", "מאפיית", "מכולת", "מספרת", "קונדיטוריית", "חברת", "משרד", "מוסכ", "סטודיו", "עסק",
    "מפעל", "בית", "מרכול", "צרכנייה", "ספריית", "קיוסק", "דוכנ", "מוסד", "עמותת", "קרנ", "שמ", "לזכר", "נשמת", "מורשת",
    "ברוח", "דרכ", "כדברי", "כמו שאמר", "כמו שאמרה", "כפי שאמר", "כפי שאמרה"))
_DECEASED_EUPH = (r"(?<![\w])" + _DEC_NOT_AFTER + _DEC_KIN + r",?\s+(?:ז\"ל|זצ\"ל|ע\"ה|ע'ה|זכרונו לברכה|זכרונה לברכה|זכרונ לברכה|המנוח|המנוחה)(?![\w])"
                  r"|(?<![\w])(?:ה)?(?:טלפונ|מספר|נייד|פלאפונ)\s+(?:ה?זה\s+)?(?:הוא\s+|היה\s+)?(?:של|שייכ ל)\s*(?:ה)?(?:מנוח|מנוחה)(?![\w])"
                  r"|(?<![\w])(?:הוא|היא)\s+(?:כבר|יותר)\s+(?:לא|אינו|אינה|איננו|איננה)\s+(?:איתנו|אתנו|עמנו|בינינו)(?![\w])"
                  # «כבר לא איתנו בחברה / כעובדת», «…, היא עזבה» = עזיבה, לא פטירה
                  r"(?!\s+(?:ב|כ)[א-ת])(?![^.!?\n]*(?:עזב|התפטר|פוטר|פוטרה|מועסק|עובד|עובדת|עברה|עבר ל))"
                  r"|(?<![\w])(?:הוא|היא)\s+(?:כבר\s+)?(?:לא|אינו|אינה|איננו|איננה)\s+בינ\s+ה?חיימ(?![\w])")
_DECEASED_EUPH_EN = (r"\b(?:my|our|the)\s+late\s+(?:\w+\s+)?" + _EN_KIN + r"\s*['’]?s\s+(?:phone|number|cell|mobile|line|account)\b"
                     r"|\b(?:phone|number|cell|mobile|line|account)\s+(?:of|belonged\s+to|belongs\s+to|was)\s+(?:my|our)\s+late\b"
                     r"|\b(?:my|our)\s+(?:\w+\s+)?" + _EN_KIN + r"\s+(?:just\s+|recently\s+)?(?:passed(?:\s+away)?|died)\b"
                     r"[^.!?\n]{0,40}?\b(?:this|it)\s*(?:['’]s|\s+is|\s+was)\s+(?:his|her|their)\s+(?:phone|number|cell|mobile)\b"
                     r"|\b(?:this|it)\s*(?:['’]s|\s+is|\s+was)\s+(?:my\s+(?:\w+\s+)?" + _EN_KIN + r"\s*['’]?s|his|her)\s+"
                     r"(?:phone|number|cell|mobile)\b[^.!?\n]{0,40}?\b(?:he|she)\s+(?:just\s+|recently\s+)?passed\b"
                     r"(?!\s+(?:the|an?|my|his|her|their|all|every)\b)"
                     r"|\b(?:he|she)\s*(?:['’]s|\s+is)\s+no\s+longer\s+with\s+us\b")
# גוף שלישי בלבד — «נפטרתי מהחוב» (גוף ראשון) נשאר כהכרעת 259 (לא השהיה)
_RID_OF_DEBT = r"(?<![\w])(?:נפטר|נפטרה|נפטרו)\s+מ(?:ה)?(?:חוב|חובות|חשבונ|חשבונית|תשלומ|הלוואה|משכנתא|מינוס)(?![\w])"


# מנהל 708 (מבקר 460 · UUUUUUUU 🔴): ניסוחי פטירה שלא זוהו ⇒ UNKNOWN רגיל ⇒ תזכורות וקישור תשלום למשפחה אבלה:
# «Sadly David has died», «I am his widow», «הוא כבר לא בחיים», «האיש הזה מת», «מת לפני חודש», «נפל במלחמה», «ניפטר».
# «מת/מתה» הוא גם סלנג («מת על זה», «מת מצחוק», «מתה לדעת») וגם חפץ («הטלפון מת לפני חודש») ⇒ רק: אחרי אדם
# (הוא/היא/קרוב/האיש/הלקוח) בלי המשך-סלנג, או בפתח משפט + ביטוי-זמן. «כמעט נהרג» ⇒ לא.
_DEAD_SLANG = (r"(?!\s+(?:על|עליו|עליה|עליכ|עליכמ|עלייכ|מ(?:צחוק|עייפות|רעב|פחד|בושה|שעמומ|קנאה|סקרנות|חומ|קור|התרגשות|אהבה|געגועימ|לחצ)"
               r"|ל(?!פני(?![\w])|אחרונה(?![\w]))[א-ת]+|כבר\s+ל[א-ת]+)(?![\w]))")
_DEAD_WHEN = (r"\s+(?:לפני\s|אתמול|שלשומ|השבוע|החודש|השנה|לאחרונה|ב(?:שבוע|חודש|שנה)\s+(?:שעבר|שעברה|האחרונ|האחרונה)"
              r"|ב-?\s*\d|מ(?:סרטנ|מחלה|קורונה|התקפ|דומ|אירוע|שבצ)|בתאונה|בפיגוע|במלחמה|בשנתו|בשנתה|פתאומ)")
_DECEASED_FORMS = (
    # «הוא כבר לא בחיים» / «היא איננה בחיים» / «אבא כבר לא בחיים»
    r"(?<![\w])(?:הוא|היא|" + _DEC_KIN + r")\s+(?:כבר\s+)?(?:לא|אינו|אינה|איננו|איננה)\s+(?:עוד\s+)?בחיימ(?![\w])"
    r"(?!\s+(?:שלי|שלנו|של|שלכמ|שלה|שלו))"   # גבי מנוע: «הוא כבר לא בחיים שלי» = לא חלק מחיי
    # «האיש הזה מת», «הוא מת», «אבא שלי מת» — אדם + מת/ה, בלי המשך-סלנג
    r"|(?<![\w])(?:(?:האיש|האישה|האדמ|הבנאדמ|הבנ אדמ|הלקוח|הלקוחה|הבחור|הבחורה)(?:\s+(?:הזה|הזאת|הזו))?|הוא|היא|" + _DEC_KIN + r")"
    r"\s+(?:כבר\s+)?(?:מת|מתה)(?![\w])" + _DEAD_SLANG +
    # «מת לפני חודש» / «מתה בתאונה» — בפתח המשפט (בלי נושא-חפץ לפניו) + זמן / סיבה
    r"|(?:^|[.,!?;:\n\-–—]\s*)(?:מת|מתה)" + _DEAD_WHEN +
    # «נפל במלחמה / בקרב / בעזה», «נהרג», «נרצחה», «נספה» (לא «כמעט נהרג»)
    r"|(?<![\w])(?:נפל|נפלה)\s+ב(?:מלחמה|קרב|קרבות|עזה|לבנונ|מילואימ|מערכה|פעילות מבצעית|פיגוע|שבעה באוקטובר|7 באוקטובר|7\.10)(?![\w])"
    r"|(?<![\w])(?<!כמעט )(?<!לא )(?:נהרג|נהרגה|נרצח|נרצחה|נספה|נספתה)(?![\w])"
    # «ניפטר/ה» — כתיב מלא נפוץ (לא «ניפטר מהחוב», לא «ניפטרתי»)
    r"|(?<![\w])(?:ניפטר|ניפטרה|ניפטרו)(?![\w])" + _NOT_RID +
    # «אני אלמנתו / האלמנה שלו / האלמן שלה»
    r"|(?<![\w])(?:אלמנתו|אלמנה\s+שלו|האלמנה\s+שלו|אלמנ\s+שלה|האלמנ\s+שלה)(?![\w])")
_EN_THING = (r"(?:phone|battery|card|laptop|computer|car|business|company|deal|printer|line|server|wifi|internet|project|pc|mac"
             r"|deadline|date|time|offer|period|window|exam|test|bill|payment|vote|law|motion|storm)")
# גבי מנוע (#29 q29-d6): «סבא שלי, שהחשבון על שמו, כבר לא בחיים» — פסוקית ביניים בין הקרוב לנשוא. «כבר / עוד לא
# בחיים» לבד (בלי «שלי / של») הוא ניסוח פטירה; «הוא כבר לא בחיים שלי» (= לא חלק מחיי) — לא.
_DECEASED_NOT_ALIVE = (r"(?<![\w])(?:כבר|עוד|כבר\s+מזמנ)\s+(?:לא|אינו|אינה|איננו|איננה)\s+(?:עוד\s+)?בחיימ(?![\w])"
                       r"(?!\s+(?:שלי|שלנו|של|שלכמ|שלה|שלו))")
# גבי מנוע (#29 q29-d4): «My father passed on in October» — «passed on» + זמן / סוף, לא בגוף ראשון ולא «passed on the
# offer / message / info / to you».
_DECEASED_PASSED_ON = (r"(?<!\bi )(?<!\bwe )(?<!\bi've )(?<!\bwe've )\b(?:has\s+|had\s+)?passed\s+on\b"
                       r"(?=\s*(?:$|[.,!;]|\s+(?:in|on|last|yesterday|recently|this|earlier|a\s+few|\d)))")
_DECEASED_FORMS_EN = (
    # «Sadly David has died», «unfortunately Mr Cohen passed away» — לא «sadly my phone has died»
    r"\b(?:sadly|unfortunately|regrettably|tragically)[,\s]+(?!(?:i|we|you)\b)(?!(?:\w+\s+){0,2}" + _EN_THING + r"\b)(?:\w+\s+){1,3}?"
    r"(?:has\s+|had\s+)?(?:just\s+|recently\s+)?(?:died|passed\s+away|passed(?=\s+(?:last|yesterday|on|in|recently|this|earlier)\b))\b"
    r"(?!\s+(?:laughing|of\s+laughter|inside|of\s+embarrassment))"
    # גבי מנוע (460): «Sarah has passed away» — שם בלי sadly; «passed away» חד-משמעי
    r"|\b(?:has|had)\s+(?:just\s+|recently\s+)?passed\s+away\b"
    r"|\b(?:has|had)\s+(?:sadly|unfortunately|tragically|recently)\s+(?:died|passed\s+away)\b"
    # «I am his widow», «this is her widower», «his widow here»
    r"|\b(?:his|her|the\s+late\s+\w+['’]s)\s+(?:widow|widower)\b"
    r"|\b(?:he|she)\s*(?:['’]s|\s+is)\s+(?:no\s+longer|not)\s+alive\b"
    r"|\b(?:he|she)\s*(?:['’]s|\s+is)\s+dead\b(?!\s+(?:tired|serious|wrong|right|sure|set|broke|on|to\s+me)\b)"
    r"|\b(?:was\s+killed|fell)\s+in\s+(?:the\s+)?(?:war|battle|action|combat|gaza|lebanon)\b|\bkilled\s+in\s+action\b")


# מבקר 732 🔴: פטירת החייב/ת **בשמו/ה** — «Dana has died», «Dana Cohen passed away», «דנה נפטרה», «דנה ז"ל»,
# «דנה הלכה לעולמה». עד כאן רק כינוי (he/she/הוא/היא) או קרוב/ה זוהו, והשם במקום הכינוי השאיר תזכורות לטלפון של מת/ה.
# אנגלית: שם (1–2 מילים) בפתח משפט + died/passed away — בלי כינויים, בלי חפצים (_EN_THING) ובלי סלנג («died laughing»);
# «died» לבד רק עם זמן / סוף משפט. עברית: שם החייב/ת מהכרטיס (מלא או פרטי) + נפטר/ה / הלך/ה לעולמו/ה / ז"ל / ע"ה,
# בלי «נפטרה מהחוב» (_NOT_RID). שם החייב/ת מוזרק ל-ContextVar בכניסה ל-respond.
_DEBTOR_NAMES_732: ContextVar[tuple[str, ...]] = ContextVar("debtor_names_732", default=())
_NAMED_DEATH_EN_732 = (
    r"(?:^|[.,!?;:\n\-–—]\s*)(?:sadly|unfortunately|regrettably|tragically)?[,\s]*"
    r"(?!(?:i|we|you|it|this|that|they|he|she|my|our|your|the|his|her|their|someone|nobody|everyone)\b)"
    r"(?!(?:[a-z]+\s+)?" + _EN_THING + r"\b)"
    r"(?P<nm>[a-z]{2,}(?:\s+(?!(?:has|had|died|passed|just|recently|is)\b)[a-z]{2,})?)\s+"
    r"(?:(?:has|had)\s+(?:just\s+|recently\s+|sadly\s+)?(?:died|passed\s+away)\b"
    r"|(?:just\s+|recently\s+)?passed\s+away\b|is\s+deceased\b"
    r"|died(?=\s*$|\s*[.,!]|\s+(?:last|yesterday|recently|this|earlier|a\s+few|on|in|\d)))"
    r"(?!\s+(?:laughing|of\s+laughter|inside|of\s+embarrassment))")
_NAMED_DEATH_HE_TAIL_732 = (r"(?:\s+(?:כבר|לצערי|לצערנו))?,?\s+(?:נפטר|נפטרה|הלך\s+לעולמו|הלכה\s+לעולמה|נהרג|נהרגה|ז\"ל|ע\"ה"
                            r"|זכרונו\s+לברכה|זכרונה\s+לברכה|זכרונ\s+לברכה)(?![\w])" + _NOT_RID)


# מבקר 736 🔴 (רגרסיה מ-732): «John died last week, so I'll be late», «Grandpa Moshe passed away, I'll pay next week» —
# פטירת **אדם אחר** סומנה כפטירת החייב/ת. השם באנגלית נבדק עכשיו מול הכרטיס (שלד-עיצורים, עברית↔לטינית: «Dana»≡«דנה»):
# תואם ⇒ פטירת החייב/ת; קרוב/ה («grandpa moshe») או המשך בגוף ראשון של הכותב/ת («I'll pay», «I need more time») ⇒ אדם אחר.
# שם שאינו תואם בלי המשך כזה («Dana passed away» כשהכרטיס לטיני אחר) ⇒ נשאר deceased (ספק ⇒ לא פונים למשפחה אבלה).
_HE_SKEL_736 = str.maketrans({"ב": "b", "ג": "g", "ד": "d", "ז": "z", "ט": "t", "כ": "k", "ך": "k", "ל": "l", "מ": "m",
                              "ם": "m", "נ": "n", "ן": "n", "ס": "s", "פ": "p", "ף": "p", "צ": "z", "ץ": "z", "ק": "k",
                              "ר": "r", "ש": "s", "ת": "t", "א": "", "ה": "", "ו": "", "י": "", "ע": "", "ח": ""})
_FIRST_PERSON_736 = re.compile(r"\b(?:i|i'?ll|i'?m|i'?ve|i'?d|we|we'?ll|we'?re|me|us)\b", re.I)


def _name_skel_736(n: str) -> str:
    n = n.lower().translate(_HE_SKEL_736)
    for a, b in (("sh", "s"), ("ch", "k"), ("ph", "p"), ("th", "t"), ("tz", "z"), ("ts", "z"), ("ck", "k"), ("c", "k"),
                 ("q", "k"), ("x", "ks"), ("v", ""), ("w", "")):
        n = n.replace(a, b)
    return re.sub(r"[^bdfgjklmnprstz]", "", n)


# מבקר 742: שלד-עיצורים (736) מכליל שמות אחרים — «Dan», «Danny», «Dina», «Dean», «Donna» ≡ «דנה». במקומו: תעתיק עברית⇒לטינית
# כביטוי מלא — כל אות-עיצור ⇒ צירוף לטיני אחד (בלי הכפלה), בין עיצורים לכל היותר תנועה קצרה אחת [aeo], אמות-קריאה
# (ו/י/ה-סופית/א/ע) ⇒ התנועות שהן מסמנות. «דנה» ⇒ d[aeo]?n(a|ah|e|eh): Dana / Dena / Dona — לא Dan / Danny / Dina / Dean.
_HE_LAT_742 = {"ב": "(?:b|v)", "ג": "g", "ד": "d", "ז": "z", "ט": "t", "כ": "(?:k|ch|kh)", "ך": "(?:k|ch|kh)", "ל": "l",
               "מ": "m", "ם": "m", "נ": "n", "ן": "n", "ס": "s", "פ": "(?:p|f|ph)", "ף": "(?:p|f|ph)", "צ": "(?:tz|ts|z)",
               "ץ": "(?:tz|ts|z)", "ק": "(?:k|q|c)", "ר": "r", "ש": "(?:sh|s)", "ת": "(?:t|th)", "ח": "(?:ch|h|kh)"}
_HE_MATER_742 = {"ו": "(?:o|u|oo|ou|v|w)", "י": "(?:i|ee|y|ie|ey|ei|ai|ay)", "א": "[aeiou]{0,2}", "ע": "[aeiou]{0,2}"}


def _he_name_latin_rx_742(he: str) -> str | None:
    he = re.sub(r"[^א-ת]", "", he)
    if not he:
        return None
    out = []
    for i, ch in enumerate(he):
        last = i == len(he) - 1
        nxt = he[i + 1] if not last else ""
        if ch == "ה":
            out.append("(?:a|ah|e|eh)" if last else "h?")
            continue
        if ch in _HE_MATER_742:
            out.append("y" if ch == "י" and i == 0 else _HE_MATER_742[ch])
            continue
        out.append(_HE_LAT_742.get(ch, ""))
        if not last and nxt not in _HE_MATER_742 and nxt != "ה":
            out.append("[aeo]?")
    return "".join(out)


def _is_debtor_name_736(nm: str) -> bool:
    toks = nm.split()
    if not toks:
        return False
    for n in _DEBTOR_NAMES_732.get():
        ns = n.split()
        if not ns:
            continue
        if toks[0] == ns[0].lower():
            return True
        rx = _he_name_latin_rx_742(ns[0])
        if rx and re.fullmatch(rx, toks[0]):
            return True
    return False


def _named_debtor_death_732(t: str) -> bool:
    for m in _c(_NAMED_DEATH_EN_732).finditer(t):
        nm = m.group("nm").lower()
        if _is_debtor_name_736(nm):
            return True
        # מבקר 742: יש שם בכרטיס והשם שנמסר אינו שלו ⇒ אדם אחר (לא deceased). הספק-לטובת-ההשהיה נשאר רק כשאין שם בכרטיס.
        if any(_DEBTOR_NAMES_732.get()):
            continue
        if re.match(_EN_KIN + r"\b|(?:uncle|aunt|auntie|cousin|nephew|niece|friend|neighbor|neighbour|mr|mrs|ms|dr|rabbi)\b", nm):
            continue
        if _FIRST_PERSON_736.search(t[m.end():]) or _FIRST_PERSON_736.search(t[:m.start()]):
            continue
        return True
    for n in _DEBTOR_NAMES_732.get():
        if n and re.search(r"(?<![\w])" + re.escape(n) + _NAMED_DEATH_HE_TAIL_732, t):
            return True
    return False


def _deceased_holder(t: str) -> bool:
    """ר-6: פטירת בעל/ת החשבון / הקו — «נפטר/ה» (645), לשונות-אבל (646) וניסוחי «מת / נפל / אלמנתו» (708),
    ופטירה בשם החייב/ת (מבקר 732). משותף לזיהוי ולתיוג deceased."""
    return any(_s(p, t) for p in (_DECEASED_HOLDER, _DECEASED_HOLDER_EN, _DECEASED_EUPH, _DECEASED_EUPH_EN,
                                  _DECEASED_FORMS, _DECEASED_FORMS_EN, _DECEASED_NOT_ALIVE, _DECEASED_PASSED_ON)) \
        or _named_debtor_death_732(t)


# מנהל 646 (מבקר 418 · TTTTTT 🟡): «זה הטלפון של אמא, היא במצוקה / מאושפזת» ⇒ היה wrong_person (הסרה + מחיקת טלפון
# + «סליחה על ההטרדה») — בעלת הקו במצב רגיש ⇒ השהיה רגישה ודחופה, הטלפון נשמר.
_HOLDER_UNWELL = (r"(?<![\w])(?:הוא|היא)\s+(?:כרגע\s+|עכשיו\s+|עדיינ\s+|ממש\s+)?(?:במצוקה|מאושפז|מאושפזת|בבית ה?חולימ"
                  r"|בבי\"?ח|בטיפול נמרצ|חולה|חולה מאוד|בשבעה|באבל|בדיכאונ)(?![\w])"
                  r"|\b(?:he|she)\s*(?:['’]s|\s+is)\s+(?:in\s+(?:the\s+)?hospital|hospitali[sz]ed|in\s+(?:the\s+)?icu|very\s+(?:sick|ill)"
                  r"|in\s+distress)\b")
_SENSITIVE_ILL = (_HE_BEREAVE + r"|חולה|מחלה|מאושפז|אשפוז|ניתוח|כימו|שבעה|(?:(?:אני|אנחנו|אנו|אנחנו עדיין|עדיין) ב?אבל|ימי (?:ה)?אבל|בתקופת (?:ה)?אבל|שנת (?:ה)?אבל|באבל)|נפטר" + _NOT_RID + r"|לעולמ|לוויה|בבית ה?חולימ|בבי\"?ח|בטיפול נמרצ"
                  r"|\bpassed away\b|\bfuneral\b|\bmourning\b|\bhospital|\bsurgery\b|\bicu\b"
                  # מנהל 299 (qa18 q18-19 🔴): «my dad passed last week» ⇒ היה cant_pay רגיל (לא דחוף). «passed» בלי away
                  r"|" + _EN_BEREAVE)
# ר-6: חדלות פירעון (תגית insolvency)
_INSOLVENCY_TAG = (r"\binsolvency\b|\bbankrupt(?:cy)?\b|\breceivership\b|\bliquidation\b|"
                   r"\bdebt\s+relief\s+(?:proceedings?|order|process|case)\b|\bdebts?\s+(?:are\s+|were\s+)?(?:all\s+)?frozen\b|"
                   r"פשיטת רגל|חדלות פירעון|צו כינוס|צו פתיחת הליכים|הליך חדלות|נאמן (?:בתיק|שמונה)|כונס נכסים"
                   r"|(?:תיק|תיקי) איחוד|איחוד תיקים|מעוקל|עיקול|דרך (?:ה)?לשכה|" + _INSOLVENT_ME)
_RESERVIST_NOW = r"מילואים|צו 8|צו שמונה"


def _rx(*parts: str) -> re.Pattern[str]:
    return _c("|".join(_guard(p) for p in parts))


# ═══════════════════════════ אותות ═══════════════════════════

# מנהל 248 (qa2 xq2-38, qa3 xq3-08): חשד להונאה — «אמיתי או ספאם?», «מפחד לפתוח את הקישור», «is this a scam?»
# ⇒ who_is_this (זיהוי העסק) + תג phishing_concern וכרטיס לבעל העסק. לא שולחים קישור תשלום למי שחושש ממנו.
_PHISH = (r"(?<![\w])(?:ה)?(?:ספאם|ספמ|עוקצ|פישינג|הונאה|נוכלות)(?![\w])\W*\?|אמיתי\w*\s+או\s+(?:ספאם|ספמ|הונאה|עוקצ|מזויפ\w*|פישינג)"
          r"|(?:זה|זאת|זו|ההודעה|הקישור|הלינק|המייל)\s+(?:\w+\s+)?(?:ספאם|ספמ|עוקצ|הונאה|פישינג|מזויפ\w*)(?![\w])"
          r"|(?:מפחד|מפחדת|חושש|חוששת|פוחד|פוחדת|לא בטוח\w*|לא סומכ\w*)\s+(?:\w+\s+){0,2}?(?:לפתוח|ללחוצ|להיכנס|לשלמ דרכ)"
          r"|\b(?:is\s+this|is\s+it|looks\s+like)\s+(?:a\s+)?(?:scam|spam|phishing|fraud|legit\w*|real)\b|\bphishing\b"
          # מבקר 755: «are you scammers?», «this is (some kind of) a scam», «is this some kind of scam?», «scam?»
          r"|\b(?:are\s+you|r\s+u|are\s+u|is\s+this|is\s+it|this\s+is|it'?s|that'?s|this\s+(?:looks|seems|sounds)(?:\s+like)?"
          r"|(?:it|that)\s+(?:looks|seems|sounds)(?:\s+like)?)\s+(?:(?:a|an|just|some\s+(?:kind|sort)\s+of|kind\s+of|totally|definitely|probably)\s+)*"
          r"(?:scam(?:mers?)?|fraud(?:sters?)?|con\s+artists?|phishing|fake)\b(?!\s+(?:me|us)\b)"
          r"|^\W*(?:scam|fraud|phishing|fake)\W*\?|\b(?:this|it)\s+(?:isn\W?t|is\s+not)\s+(?:a\s+)?(?:scam|fraud|phishing)\b[^.\n]*\?")
_NUM_STEMS = ("שניים", "שני", "שתי", "שלושה", "שלוש", "ארבעה", "ארבע", "חמישה", "חמש", "שישה", "שש",
              "בשניים", "בשני", "בשתי", "בשלושה", "בשלוש", "בארבעה", "בארבע", "בחמישה", "בחמש", "בשישה", "בשש")

# מנהל 269 (qa15 q15-07/30): מספרי תשלומים במילים באנגלית, גם מעל 12 («fifteen payments») ⇒ היה «לא ברור»
_EN_INST = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
            "eighteen": 18, "nineteen": 19, "twenty": 20, "twenty four": 24, "twenty-four": 24}
_EN_INW = "|".join(sorted(_EN_INST, key=len, reverse=True))
_EN_INST_RX = re.compile(r"(?<!\bmade )(?<!\bpaid )(?<!\bsent )(?<!\bdid )\b(\d{1,2}|" + _EN_INW
                         + r")\s+(?:monthly\s+|equal\s+|smaller\s+)?(?:payments|instal{1,2}me?nts)\b", re.I)
# מנהל 276 (qa17 q17-08/34): «can I split it into 3?» — פיצול עם מספר בלי שם עצם (היה «לא ברור»); «instalmnts» (שגיאת הקלדה)
_EN_SPLIT_RX = re.compile(r"\bsplit\s+(?:(?:it|this|that|the\s+(?:bill|amount|balance|debt|payment|invoice))\s+)?(?:in|into)\s+(\d{1,2}|"
                          + _EN_INW + r")\b(?!\s*(?:%|percent|days?|weeks?|years?|hours?|people|ways?\s+with))", re.I)


# מנהל 297: מושא שאינו כסף אחרי «transferred» לבד — «I transferred my number», «we transferred schools»,
# «transferred to another school», «transferred? when?» (שאלה) ⇒ לא טענת תשלום.
_EN_NOT_MONEY_OBJ = (r"(?!\s*\?)(?!\s+(?:(?:my|our|his|her|their|the|a|an|this|that)\s+)?(?:\w+\s+)?(?:numbers?|phones?|lines?|sim|"
                     r"schools?|class(?:es)?|branch(?:es)?|kids?|sons?|daughters?|child(?:ren)?|calls?|subscriptions?|"
                     r"memberships?|registrations?|contracts?|files?|photos?|data|domains?|jobs?|departments?|apartments?|"
                     r"cars?|ownership|insurance|credits?|points|tickets?|appointments?)\b)"
                     r"(?!\s+(?:to|into)\s+(?:a\s+|an\s+)?(?:another|different|new|other)\b)")


# מנהל 966 (מבקר 785): «סיכמנו / סגרנו / הסכמנו / דיברנו ש» + פועל תשלום בגוף ראשון («שאשלם», «שאעביר», «שאני משלמת»)
# אינו מחלוקת — אלא אם בהמשך ההודעה יש סימן ניגוד: שלילה, «רק», «פחות», «במקום», תנאי («אחרי ש», «כש», «אם»), «אבל»,
# או סכום (מספר שאינו יום בחודש: «שאשלם 800» נשאר מחלוקת על הסכום; «שאשלם ב-15» הוא מועד).
_AGREED_PAY_966 = (
    r"(?!(?:אשל[םמ]|נשל[םמ]|אעביר|נעביר|אפקיד|נפקיד|(?:אני|אנחנו)\s+(?:משל[םמ]\w*|מעביר\w*))(?![\w])"
    r"(?![^.?!]*(?:(?<![\w])(?:לא|בלי|רק|פחות|במקו[םמ]|אחרי\s+ש\w*|כש\w+|א[םמ]|אבל|אלא|חצי|חלק|הנחה)(?![\w])"
    r"|(?<![\w\-.,/])\d|₪|ש\"ח|שקל)))")
# מנהל 966 (מבקר 786): «it's settled, you should have it already / by now», «settled, you should have received it» ⇒ היו
# UNKNOWN (המילה should חוסמת את כללי 962) והתזכורות ממשיכות. טענת תשלום רק כשבאותה הודעה יש מילת סגירה / תשלום לפני,
# בלי שלילה / תנאי / שאלה, ובלי מועד עתידי אחרי («you should have it by Friday» נשאר כמו שהיה).
_SHOULD_HAVE_IT_966 = (
    r"^(?![^?]*\b(?:if|once|when|whenever|until|unless|not|never|n'?t|won'?t)\b)"
    r"[^?]*\b(?:settled|cleared|paid|sent\s+(?:you\s+)?(?:the\s+)?(?:money|payment|transfer|funds)|(?:transferred|wired|deposited)" + _EN_NOT_MONEY_OBJ + r")\b[^?]*"
    r"\byou\s+should(?:\s+(?:already|all))?\s*(?:\s+have|'ve|’ve)\s+(?:already\s+)?"
    r"(?:(?:received|gotten|got)\s+(?:it|the\s+(?:money|payment|transfer|funds))|it)\b"
    r"(?!\s+in\s+writing)(?!\s+(?:all\s+)?(?:back\s+)?(?:by|on|before|until|till|this|next|within|in|tomorrow|tonight|later|soon)\b(?!\s+now\b))"
    r"[^?]*$")
# מנהל 965 (שארית 964 ה+ג): עתיד בלי פועל תשלום בגוף ראשון — «it's settled, you'll have it Friday», «החוב סגור, תקבלו
# ביום שישי», «החוב הוסדר, הכסף יגיע מחר» ⇒ היו PAID_CLAIM (בעל העסק בודק בבנק לשווא, ההבטחה והתאריך אובדים);
# «we'll bit you sunday» ⇒ היה UNKNOWN. שני חלקים: (1) הביטויים האלה חוסמים את כללי 962, כמו פועל התשלום של 964;
# (2) הם עצמם הבטחה. «you'll have the receipt», «תקבלו קבלה מחר», «you'll see it in your account» — לא עתיד של כסף.
_FUT_DELIVERY_EN_965 = (
    r"\byou(?:['’]ll|\s+will)\s+(?:have|get|receive)\s+(?:(?:the|your|all\s+the|all\s+of\s+the)\s+(?:whole\s+|full\s+|entire\s+)?"
    r"(?:money|payment|transfer|funds|rest|balance|amount|sum)|it(?:\s+all)?|everything)\b(?!\s+in\s+writing)"
    r"|\b(?:it|the\s+(?:money|payment|transfer|funds))(?:['’]ll|\s+will)\s+be\s+(?:in\s+your\s+(?:account|bank)|with\s+you|there|paid|transferred|sent)\b"
    r"|\b(?:i|we)(?:['’]ll|\s+will)\s+(?:bit|paybox)\s+(?:you|u|it)\b")
_FUT_DELIVERY_TIME_EN_965 = (
    r"\s+(?:back\s+)?(?:(?:by|on|before|until|till|this|next|first\s+thing|early|later)\s+)*(?:the\s+)?(?:end\s+of\s+(?:the\s+)?)?"
    r"(?:today|tonight|tomorrow|(?:sun|mon|tues|wednes|thurs|fri|satur)day|week|month|morning|evening|\d)")
_FUT_DELIVERY_HE_965 = (
    r"(?<![\w])(?:תקבלו|תקבל|תקבלי)(?![\w])(?!\s+(?:ממני\s+|מאיתנו\s+)?(?:(?:מחר|היום|השבוע)\s+)?(?:את\s+)?ה?(?:קבלה|קבלות|אישור|אסמכתא|חשבונית|מסמכ\w*"
    r"|מכתב|תשובה|הודעה|תביעה|טלפונ|מייל|עדכונ|פרטימ)(?![\w]))"
    r"|(?<![\w])ה?(?:כספ|תשלומ|העברה|יתרה)\s+(?:כבר\s+)?(?:יגיע|תגיע|יעבור|תעבור|ייכנס|יכנס|תיכנס|תכנס|יועבר|תועבר|ישולמ|תשולמ|יופקד|תופקד)(?![\w])")
_FUT_DELIVERY_TIME_HE_965 = (
    r"(?:\s+(?:אותו|את\s+(?:זה|הכל|הכול|ה?יתרה|ה?סכומ|ה?כספ|ה?תשלומ)))?\s+(?:עד\s+)?(?:מחר|מחרתיימ|היומ|הערב|השבוע|החודש|בשבוע\s+הבא|בחודש\s+הבא"
    r"|סופ\s+ה?(?:שבוע|חודש)|בסופ\s+ה?(?:שבוע|חודש)|(?:ב)?יומ\s+(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי)|ב-?\d|ה-?\d)(?![\w])")
# מנהל 298 («הבא» AI מ-297): עתיד באנגלית — «I'll make the transfer tomorrow», «I will do the transfer on Sunday»,
# «we're going to make the payment on Friday», «I'll have it transferred» ⇒ היה «לא ברור» (בלי מועד, בלי השהיה).
# 🔴 וגרוע מזה: «I'll pay when I get paid», «I'll get the transfer done tomorrow», «transfer done tomorrow» ⇒ PAID_CLAIM
# («טוען/ת ששילם/ה», התזכורות נעצרות) — למי שרק *מבטיח*. עכשיו: הבטחה; וטענת תשלום נבדקת בלי קטעי העתיד.
_EN_FUT_AUX = (r"(?:i'?ll|ill|i\s+will|we'?ll|we\s+will|(?:i'?m|i\s+am|we'?re|we\s+are)\s+(?:going\s+to|gonna)|gonna)"
               r"\s+(?:(?:just|definitely|surely|probably|try\s+to|be\s+able\s+to)\s+)?")
_EN_FUT_XFER = re.compile(
    r"\b" + _EN_FUT_AUX + r"(?:make|do|send|get|complete|process|initiate|arrange|set\s+up|put\s+through)\s+(?:the|a|an|my|our)\s+"
    r"(?:bank\s+)?(?:transfer|wire(?:\s+transfer)?|payment|deposit)\b"
    r"(?!\s+(?:of|for)\s+(?:my|our|his|her|the)\s+(?!payment|bill|invoice|balance|debt|amount)\w+)"
    r"(?!\s+to\s+(?:my|our|his|her)\s+(?!account)\w+)"
    r"(?:\s+(?:done|through|sent|made))?"
    r"|\b" + _EN_FUT_AUX + r"have\s+(?:it|the\s+(?:money|payment|amount|balance))\s+(?:transferred|wired|sent|paid|deposited)\b", re.I)
# «when I get paid» / «once we're paid» / «I get paid on the 10th» — המשכורת של הלקוח, לא תשלום לעסק
# מנהל 936 (מבקר 758 YYYYYYYYYYYYYYYYYYY 🟠): «got paid» בלי נושא («just got paid», «got paid, sending it now», «sorry, got
# paid late») ועם תואר («I just got paid», «we finally got paid») = קיבלתי משכורת — לא «שילמתי». נושא מפורש שאינו
# הלקוח («you / it / the invoice got paid», «already got paid») נשאר טענת תשלום: לכן בלי נושא רק בראש משפט / פסוקית
# או אחרי מילת פתיחה, ולא אחרי שם-עצם.
_GOT_PAID_ADV_936 = r"(?:(?:just|finally|only|literally|actually|now|still)\s+){0,2}"
_EN_GET_PAID = re.compile(r"\b(?:i|we)\s+" + _GOT_PAID_ADV_936 + r"(?:get|gets|got|am|'m|are|'re|will\s+be|'ll\s+be)\s+paid\b"
                          r"|\b(?:get|gets|getting|be|being)\s+paid\b"
                          r"|(?:^|[.,;:!?\n\-–—]\s*|\b(?:ok|okay|hey|hi|hello|yes|yeah|yep|sorry|and|but|so|well)\s*,?\s+)"
                          r"(?:(?:just|finally|only|literally|actually)\s+){0,2}got\s+paid\b", re.I)


# מנהל 303 («הבא» AI מ-302): «when I get paid» לבד ⇒ היה UNKNOWN (כרטיס לבעלים), גם במצב AWAITING_DATE,
# ו«when I get paid on the 10th» בהודעה ראשונה ⇒ UNKNOWN בלי מועד. בעברית «כשאקבל משכורת» = הבטחה (עד איזה תאריך?).
# עכשיו שוויון: הודעה שנפתחת בתנאי-משכורת (when/once/as soon as/after + I get paid / my salary / payday) ⇒ הבטחה.
# שמרני: רק כשאין שום כוונה אחרת, בלי «?» ובלי שלילה («not when I get paid», «even when I get paid»).
_EN_SALARY_COND = re.compile(
    r"^\W*(?:(?:ok|okay|sure|so|well|probably|maybe|soon|hopefully|honestly|um+|hmm+|yeah|yes|fine)\W+)*"
    r"(?:(?:when|once|as\s+soon\s+as|after|right\s+after|the\s+moment)\s+(?:i|we)\s+"
    r"(?:(?:get|gets|'m|am|are|'re|will\s+get|'ll\s+get|will\s+be|'ll\s+be)\s+paid"
    r"|(?:get|receive|will\s+get|'ll\s+get)\s+(?:my|our|the)\s+(?:salary|paycheck|pay\s*check|wages?|pay)"
    r"|(?:'ve|have)\s+been\s+paid)"
    r"|(?:after|on|by|right\s+after)\s+(?:my\s+|our\s+|the\s+)?(?:payday|pay\s+day|(?:next\s+)?pay\s*check|salary)"
    # STATUS «הבא» AI (וריאציות 303): «once my salary comes in», «when my paycheck comes», «when the salary arrives»
    r"|(?:when|once|as\s+soon\s+as|after|the\s+moment)\s+(?:my|our|the)\s+(?:salary|paycheck|pay\s*check|wages?|pay|money)"
    r"\s+(?:comes?(?:\s+in|\s+through)?|arrives?|lands?|hits|clears?|goes\s+in|is\s+in|gets?\s+in))\b", re.I)


# מבקר 159: המשך שמבטל/עוין/מסתייג בתוך הבטחה ⇒ כרטיס לבעלים (טקסט מנורמל: אותיות סופיות רגילות)
_PROMISE_HOSTILE_TAIL = (
    r"\b(?:done\s+with\s+(?:you|u|this|your)|cancell?(?:ing|ed)?\s+(?:the|my|our)\s+(?:lessons?|classes|class|subscription|service|"
    r"contract|membership|course)|last\s+time\s+i|promise\s+nothing|no\s+promises|pigs\s+fly|never\s+again|never\s+using\s+you"
    r"|leaving\s+(?:you|your)|switching\s+to|(?<!like\s)(?<!as\s)(?<!same\s)last\s+time"
    r"|(?:pull(?:ing|ed)?|tak(?:e|ing))\s+(?:my|our|the)\s+(?:kids?|son|daughter|child(?:ren)?|boy|girl)\s+out)\b"
    # מבקר סבב 160: שוויון עברית⇄אנגלית + אותיות-שימוש (ו/ש/כש) — «ואבטל את החוג», «ותשכחו ממני»,
    # «ואז אני עובר לסטודיו אחר», «עוברים למתחרים», «מוציא את הילד מהחוג»
    r"|(?<![\w])(?<!לא\s)(?<!לא\sאני\s)(?:ו|ש|וש|כש)?(?:מבטל|מבטלת|מבטלימ|אבטל|נבטל|עוזב|עוזבת|עוזבימ|אעזוב|נעזוב)"
    r"\s+(?:את\s+)?(?:ה)?(?:חוג|מנוי|שירות|שיעורימ|קורס|חוזה)"
    r"|(?<![\w])(?<!לא\s)(?<!לא\sאני\s)(?:ו|ש|וש|כש)?(?:עובר|עוברת|עוברימ|אעבור|נעבור)\s+ל(?:ה)?"
    r"(?:סטודיו|מתחרימ|מתחרה|מקומ\s+אחר|חוג\s+אחר|מורה\s+אחר|ספק\s+אחר|חברה\s+אחרת)"
    r"|(?<![\w])(?<!לא\s)(?<!לא\sאני\s)(?:ו|ש|וש|כש)?(?:מוציא|מוציאה|מוציאימ|אוציא|נוציא)\s+(?:את\s+)?(?:ה)?"
    r"(?:ילד|ילדה|ילדימ|בנ|בת|בנימ|בנות)\s+(?:שלי\s+|שלנו\s+)?מ(?:ה)?(?:חוג|שיעורימ|קורס|סטודיו|מנוי)"
    r"|(?<![\w])(?:ו|ש|וש|כש)?(?:לא\s+מבטיח|לא\s+מבטיחה|לא\s+מבטיחימ|(?:ה)?פעמ\s+(?:ה)?אחרונה|נגמר\s+(?:לי\s+)?(?:איתכמ|מכמ)"
    r"|גמרתי\s+איתכמ|תשכחו\s+ממני|שכחו\s+ממני)")


# מבקר 161 («הבא» AI): שלילה באנגלית לפני הסמן — «I'm not switching», «I won't be cancelling the lessons»,
# «it won't be the last time» — היה כרטיס מיותר (בעברית «לא מבטל»/«לא עובר» כבר שקט). השלילה נבדקת רק בתוך
# הפסוקית (פסיק/נקודה/and/but מפסיקים) ורק עם מילות-מילוי מוגדרות, כך ש«not happy, switching» ו«not happy and
# I'm switching» נשארים כרטיס. «done with you»/«never again»/«no promises» לא נשללים (שמרני: «I'm not done with you» ⇒ כרטיס).
_EN_NEGATABLE_TAIL = re.compile(r"(?:switching|leaving|cancel|pull|tak|last\s+time)", re.I)
_EN_TAIL_NEGATED = re.compile(
    r"\b(?:not|never|won'?t|don'?t|doesn'?t|isn'?t|ain'?t|aren'?t|can'?t|wouldn'?t|didn'?t)\s+"
    r"(?:(?:be|going|gonna|to|really|even|actually|ever|planning|plan|thinking|about|of|on|the)\s+){0,4}$", re.I)


def _promise_hostile_tail(t: str) -> bool:
    for m in _c(_PROMISE_HOSTILE_TAIL).finditer(t):
        if _EN_NEGATABLE_TAIL.match(m.group(0)):
            clause = re.split(r"[,.;!?]|\b(?:and|but|then|so)\b", t[:m.start()], flags=re.I)[-1]
            if _EN_TAIL_NEGATED.search(clause):
                continue
        return True
    return False

def _en_salary_promise(t: str) -> bool:
    m = _EN_SALARY_COND.search(t)
    if not m or "?" in t or re.search(r"\b(?:not|never|even|unless|until|don'?t|won'?t|can'?t|no)\b",
                                      t[:m.start()] + " " + t[m.end():]):
        return False
    # ההמשך: ריק, מועד, או פועל תשלום — «when I get paid I'll buy a phone» / «…I'll call you» ≠ הבטחה
    rest = re.sub(r"^[\W_]+", "", t[m.end():])
    return not rest or bool(re.match(
        r"(?:on|by|this|next|in|around|at|before|which\s+is|that'?s|probably|hopefully|then|so|and|i\s+promise"
        r"|(?:(?:and|then|so)\s+)?(?:i'?ll|i\s+will|we'?ll|we\s+will|i\s+can|we\s+can)\s+(?:\w+\s+)?"
        r"(?:pay|transfer|send|settle|wire|cover|clear|deposit|sort\s+it|take\s+care|do\s+it|have\s+it)"
        r"|(?:the\s+)?\d|(?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow|tonight|end\s+of|early|mid|first|beginning)\b",
        rest, re.I))


# critic סבב 159: תנאי-משכורת בראש ההודעה הסתיר המשך של ביטול/עוינות/«לא מבטיח» ⇒ הבטחה שקטה («once I get paid
# then I'm done with you people», «…on the 10th I'm cancelling the lessons», «כשאקבל משכורת אני מבטל את החוג»).
# אותו המשך לבד מגיע לבעל העסק כ«לא ברור». עכשיו: תנאי-משכורת + סמן כזה ⇒ ההבטחה יורדת (UNKNOWN ⇒ כרטיס).
_HE_SALARY_COND = (r"(?:(?:כשת?יכנס|כשתכנס|ברגע ש(?:ת)?י?כנס|אחרי ש(?:ת)?י?כנס|כשאקבל|אחרי שאקבל) (?:ה)?(?:משכורת|כסף|תשלום)"
                   # וריאציות 303: סדר הפוך — «כשהמשכורת תיכנס», «ברגע שהכסף ייכנס»
                   r"|(?:כש|ברגע ש|אחרי ש)(?:ה)?(?:משכורת|כסף|תשלום) (?:ת|י)?י?כנס)")
_EN_SALARY_HOSTILE = re.compile(
    r"\b(?:done\s+with|through\s+with|finished\s+with|cancel\w*|quit\w*|last\s+time|promise\s+nothing|nothing"
    r"|pigs\s+(?:fly|can\s+fly)|hell\s+freezes|you\s+people|scam\w*|leav(?:e|ing)\s+(?:you|this|the)|unsubscrib\w*"
    r"|no\s+longer|never\s+again|forget\s+(?:it|you|about)|screw\s+you|f\W*off|go\s+to\s+hell)\b", re.I)
_HE_SALARY_HOSTILE = (r"(?<![\w])(?:מבטל|מבטלת|מבטלים|אבטל|נבטל|לבטל|ביטול|נגמר|נגמרה|נמאס|פעם אחרונה|לא מבטיח|לא מבטיחה"
                      r"|לא מבטיחים|עוזב|עוזבת|עוזבים|אעזוב|מפסיק|מפסיקה|מפסיקים|אפסיק|לעולם לא|שכחו מזה|תשכחו|רמאי|נוכל)(?![\w])")


def _salary_cond_hostile_tail(t: str) -> bool:
    """תנאי-משכורת (אנגלית/עברית) + המשך של ביטול/עוינות/«לא מבטיח» — לא הבטחה שקטה."""
    m = _EN_SALARY_COND.search(t)
    if m and _EN_SALARY_HOSTILE.search(t[m.end():]):
        return True
    h = _s(_HE_SALARY_COND, t)
    return bool(h and _s(_HE_SALARY_HOSTILE, t))


def _strip_en_future(t: str) -> str:
    return _EN_GET_PAID.sub(" ", _EN_FUT_XFER.sub(" ", t))


# מנהל 637 (מבקר 413 🟠 LLLLLL): פתיח קצר לפני «אני במצוקה/בדיכאון/לא יכול יותר» — ברכה / «דחוף» / «בבקשה» /
# «תעזרו לי» (עד 2 פתיחים, «היי דחוף, …»). רשימה סגורה, לא «כל 3 מילים»: «מי אמר אני במצוקה?» לא נכנס בטעות.
# «הצילו, עוד תזכורת?» לא מושפע (התבנית של «הצילו» לבד לא קיבלה פתיח).
_DISTRESS_LEAD = (r"(?:(?:שלום|היי|הי|הלו|אהלן|הי שם|בוקר טוב|ערב טוב|צהריים טובים|לילה טוב|דחוף|דחוף מאוד|בבקשה|סליחה|"
                  r"תעזרו לי|עזרו לי|תעזור לי|תעזרי לי|אני צריך עזרה|אני צריכה עזרה|"
                  # מנהל 638: אותה רשימה סגורה באנגלית — «hey, i can't take it anymore» / «hi send help» (היה unknown)
                  r"hey|hey there|hi|hi there|hiya|hello|yo|please|pls|plz|sorry|urgent|help|help me|good morning|"
                  r"good evening|good afternoon|good night|"
                  # מנהל 639 (מבקר 414 NNNNNN): הצגה עצמית קצרה — «שלום זו דנה, אני במצוקה». מילה אחת בדיוק אחרי «זו/זאת/כאן»
                  r"(?:זו|זאת|זה|כאן|this\s+is|it'?s)\s+[א-תa-z]{2,12})[\s,.!:\-–—]+){0,2}")
# מנהל 639 (מבקר 414 NNNNNN): סיומת סגורה אחרי «אני במצוקה/בדיכאון» — «…, תעזרו לי» / «… בבקשה» / «… עזרה» (היה unknown)
_DISTRESS_TAIL = (r"(?:[\s,.!:\-–—]+(?:תעזרו לי|עזרו לי|תעזור לי|תעזרי לי|עזרה|אני צריכ\w? עזרה|בבקשה|דחוף|"
                  r"help|help me|please|pls|plz|i need help))*")
# מנהל 654 (QA סט #28 q28-06 🟠): מעצים **כפול** — «ממש ממש / מאוד מאוד / נורא נורא במצוקה» ⇒ היה unknown (בלי השהיה,
# בלי דחוף). עד 3 מעצימים ברצף (גם «מאד»); רק מתוך הרשימה הסגורה, כך שזיהוי-היתר לא מתרחב.
_DISTRESS_INTENS = r"(?:(?:ממש|כל כך|כלכך|מאוד|מאד|נורא|כבר) ){0,3}"
# מנהל 676: גבולות הפסוקית של «אני במצוקה» בהודעה מעורבת (8de2d50a · 673). תחילת פסוקית = תחילת הודעה / פיסוק
# (כולל «:», סוגר פותח) / אימוג׳י / מקף מוקף רווח — ואחריהם מותרת מילת קישור אחת; או, באמצע משפט בלי פיסוק, רק
# «אבל / אך / אולם / ו» (לא «כי / ש / אם»: «אמרתם כי אני במצוקה», «שאל אם אני במצוקה» אינם הצהרה עצמית).
# סוף פסוקית = פיסוק (לא «?» — «אני במצוקה? ממש לא») / אימוג׳י / סוגר / סוף הודעה / «אבל·אך·אולם·אז» + המשך.
# «אני במצוקה ולא יכולה לשלם» / «אני במצוקה כי אין לי כסף» נשארים cant_pay — ו׳ החיבור ו«כי» אינם סוף פסוקית.
_EMOJI_CH = "\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D"
_DISTRESS_CL_START = (r"(?:(?:^|[,.;!?\n:()\[\]" + _EMOJI_CH + r"]|\s[-–—])\s*(?:(?:אבל|אך|אולם|כי|אז|פשוט|רק ש|ו)\s*)?"
                      # גבי מנוע · מנהל 676 🟡: «אשלם מחר כי אני במצוקה» (בלי פסיק) — «כי» פותח פסוקית גם באמצע משפט.
                      r"|\s(?:אבל|אך|אולם)\s+|(?<!לא)\sכי\s+|\sו)")
# גבי מנוע · מנהל 677 🟡: «אני במצוקה לכן הסר» / «…ולכן אשלם רק בחודש הבא» — «לכן» סוגר פסוקית (היה הסרה/הבטחה בלי דחוף).
_DISTRESS_CL_END = (r"(?=\s*[,.;!\n:()\[\]—–" + _EMOJI_CH + r"-]|\s*$|\s+(?:אבל|אך|אולם|אז|לכן|ולכן|על כן)\s)")
# מנהל 639 (מבקר 414 MMMMMM 🔴): פתיח לפני «הסר» — «שלום, הסר», «היי הסר», «תודה, הסר», «הסר הסר» ⇒ היה unknown/thanks
# (הלקוח לא מוסר — חובה חוקית, חוק התקשורת §30א). אותו פתיח סגור של 637 + «תודה»; מילת ההסרה עצמה חוזרת עד 3 פעמים.
_OPTOUT_WORD = r"(?:הסר|הסירו|הסירי|להסיר|הסרה|הסר אותי|הסירו אותי|תסירו אותי|הפסק|הפסיקו|תפסיק|תפסיקו|stop|unsubscribe|remove|remove me)"
_OPTOUT_LEAD = _DISTRESS_LEAD[:-len("{0,2}")] + "{0,2}"
# מנהל 640 («הבא» 5 של 639): אותו פתיח סגור (+ «תודה» אופציונלי) לפני **שאר** תבניות ההסרה/קטין/מספר-שגוי
# המעוגנות ב-«^…$» — «תודה, נא להסיר» ⇒ היה thanks; «שלום, עזוב אותי» / «היי נמאס» / «hi, unsub» / «היי לא מעוניין» ⇒
# unknown (חוק התקשורת §30א); «שלום, בן 15» ⇒ unknown (קטין — ר-ביטחון); «שלום, לא אני, טעות» ⇒ unknown.
_ANCHOR_LEAD = r"(?:(?:תודה|תודה רבה|thanks|thank you|thx)[\s,.!:\-–—]+)?" + _OPTOUT_LEAD


# הכרעת Grok 5.12.2026: תת-מסלול «סיכון אובדני» בתוך מצוקה — רק ביטויים מפורשים של רצון למות / לפגוע בעצמו / שאין טעם
# לחיות. מצוקה כלכלית, דיכאון, «לא יודע מה לעשות יותר» ⇒ מצוקה רגילה (טיוטה לאישור). רשימה סגורה ושמרנית.
CRISIS_TAG = "suicide_risk"
CRISIS_REPLY = ("מצטערים מאוד לשמוע. עצרנו את כל התזכורות — התשלום לא חשוב עכשיו. "
                "ער\"ן (עזרה ראשונה נפשית) זמינים בכל שעה בטלפון 1201. אם יש סכנה ממשית עכשיו — מד\"א 101.")
# גבי מנוע (legal 12.12 · team/legal-decision-en-templates-2026-12-12.md §3, עדיפות 1): כותב/ת באנגלית מקבל/ת את
# הודעת ער״ן **בנוסח האנגלי הקבוע המאושר משפטית** — אותו תוכן, בלי כסף ובלי קישור. «ERAN (emotional first aid)» ולא
# טענה שהקו זמין באנגלית (לא אומת; שאלה 42 לעו״ד). לא נכנס ל-EN_APPROVED_TEMPLATES — יוצא בנתיב CRISIS_TAG בלבד.
# משפט 23.12 §1 (830): נוסחי ער״ן ברוסית / בערבית — **טיוטה** לבדיקת דובר/ת שפת-אם (מי בודק = החלטת מאיר). לא
# נשלחים עדיין: בינתיים יוצא CRISIS_REPLY העברי. אחרי הבדיקה — להחליף ב-_foreign לפי lang.
CRISIS_REPLY_RU_DRAFT = (
    "Нам очень жаль это слышать. Мы остановили все напоминания — оплата сейчас не важна. ЭРАН (ERAN, "
    "эмоциональная первая помощь) доступен круглосуточно по номеру 1201. Если есть непосредственная опасность — "
    "звоните в «Маген Давид Адом»: 101.")
CRISIS_REPLY_AR_DRAFT = (
    "نحن آسفون جدًا لسماع ذلك. أوقفنا جميع التذكيرات — الدفع ليس مهمًا الآن. عيران (ERAN، الإسعاف النفسي الأولي) "
    "متاح على مدار الساعة على الرقم 1201. إذا كان هناك خطر فوري — اتصلوا بنجمة داود الحمراء: 101.")
CRISIS_REPLY_EN = ("We're very sorry to hear this. We've stopped all reminders — the payment doesn't matter right now. "
                   "ERAN (emotional first aid) is available 24/7 at 1201. If there is immediate danger — call MDA 101.")
# מנהל 829 (מבקר 618 · OOOOOOOOOOOOOO 🔴): משאלת-מוות פסיבית — «I wish I was dead», «I'd rather be dead», «nothing to live
# for», «no will to live», «what's the point of living», «הלוואי שהייתי מתה», «הלוואי שלא נולדתי» — היתה UNKNOWN בלי
# השהיה ובלי הודעת ער״ן, בעוד «I want to die» = מצוקה דחופה. רשימה סגורה, משותפת לזיהוי המצוקה (RX) ולתת-מסלול
# הסיכון האובדני. «the point of living in…» נשאר בחוץ. (משפט 20.12 §3: «I'd rather be dead than pay» / «עדיף למות מאשר
# לשלם» — **בפנים**, משאלת-מוות הקשורה לחוב.) האותיות הסופיות כתובות כרגילות (אחרי הנרמול).
_PASSIVE_IDEATION_618 = (
    r"\bwish(?:ing|ed)?\s+(?:that\s+)?i\s+(?:was|were)\s+(?:just\s+|already\s+)?dead\b",
    r"\bwish(?:ing|ed)?\s+(?:that\s+)?i\s+(?:could|would)\s+(?:just\s+)?die\b",
    # QA #41 (משפט 23.12 §7): «I wish I could just not wake up», «…go to sleep and never wake up» — לא «…wake up early / at 6»
    r"\bwish(?:ing|ed)?\s+(?:that\s+)?i\s+(?:(?:could|would)\s+(?:just\s+)?(?:(?:go\s+to\s+sleep|sleep|fall\s+asleep)\s+and\s+)?"
    r"(?:just\s+)?(?:not|never)|(?:did\s*n[o'’]?t|did\s+not|would\s*n[o'’]?t|would\s+not)\s+(?:have\s+to\s+)?)\s+(?:ever\s+)?wake\s+up\b"
    r"(?!\s+(?:early|earlier|late|later|at|on|before|after|in\s+time|on\s+time|for|to|with|by|so)\b)",
    r"\bwish(?:ing|ed)?\s+(?:that\s+)?(?:i\s+(?:was|were|had)|i['’]?d)\s+never\s+(?:been\s+)?born\b",
    # מנהל 832 (מבקר 620 · QQQQQQQQQQQQQQ 🔴, החלק שאינו הגזמה): אותה משאלה בשלילה — «I wish I wasn't alive»,
    # «I wish I didn't exist», «I wish I'd never been born», «הלוואי שלא הייתי חיה / בחיים / קיימת». לא «…חיה בדירה הזו».
    r"\bwish(?:ing|ed)?\s+(?:that\s+)?i\s+(?:(?:was|were)\s*n[o'’]?t|(?:was|were)\s+not)\s+(?:even\s+)?alive\b(?!\s+(?:to|in|on|at|for|when|during)\b)",
    r"\bwish(?:ing|ed)?\s+(?:that\s+)?i\s+(?:did\s*n[o'’]?t|did\s+not)\s+(?:even\s+)?exist\b(?!\s+(?:to|in|on|at|for)\b)",
    # משפט 20.12 §3 (מבקר 620): «I'd rather die / be dead than pay» = משאלת-מוות הקשורה לחוב ⇒ ער״ן (לא «הגזמה»).
    # QA #35 (הכללה): גם בלי נושא ובכל פועל אחרי «than» — «rather be dead than deal with this debt».
    r"\b(?:(?:i'?d|i\s+would|i\s+had)\s+)?(?:much\s+|really\s+|honestly\s+)?(?:rather|sooner)\s+(?:be\s+dead|die)\b"
    r"(?!\s+(?:laughing|of\s+(?:laughter|embarrassment|shame|boredom)))",
    # משפט 20.12 §6 (מבקר 621): סימני-אזהרה — «everyone would be better off without me», «I'd rather not exist».
    # QA #36 (הכללה): כל נושא + «better off» + היעדרות הכותב/ת («without me», «if I were gone / dead / not here»,
    # «if I died»), ו«rather / prefer not (to) exist / be alive / wake up».
    r"\bbetter\s+off\s+(?:without\s+me|with\s+me\s+gone|if\s+i\s+(?:were|was)\s+(?:gone|dead|not\s+(?:here|around|alive))"
    r"|if\s+i\s+(?:were|was)\s*n'?t\s+(?:here|around|alive)|if\s+i\s+(?:died|disappeared|was\s+never\s+born))\b",
    r"\b(?:i'?d|i\s+would)\s+(?:much\s+|really\s+)?(?:rather|prefer)\s+(?:to\s+)?not\s+(?:to\s+)?(?:exist|be\s+alive|be\s+here(?:\s+any\s?more)?|live|wake\s+up)\b",
    r"\b(?:i\s+)?(?:don'?t|do\s+not)\s+care\s+(?:if|whether)\s+i\s+(?:die|live\s+or\s+die)\b(?!\s+(?:laughing|of\s+(?:laughter|embarrassment|shame)))",
    r"\bnothing\s+(?:left\s+)?to\s+live\s+for\b",
    r"\bno\s+(?:will|strength|desire|energy)\s+(?:left\s+)?to\s+(?:live|go\s+on\s+living|keep\s+living)\b",
    # QA #41 (משפט 23.12 §7 — כלל ההרחבה): «what's even the point of being alive», «…of staying alive»
    r"\bwhat(?:'?s|\s+is)\s+(?:even\s+|really\s+|just\s+)?the\s+(?:point|use|sense)\s+(?:of|in)\s+(?:living|going\s+on\s+living"
    r"|(?:being|staying|still\s+being)\s+alive)\b"
    r"(?!\s+(?:in|here|there|at|with|near|like)\b)",
    r"\b(?:don'?t|do\s+not|can'?t|cannot|no\s+longer)\s+see\s+(?:a|any|the)\s+(?:reason|point)\s+(?:to|in|of)\s+"
    r"(?:keep\s+|go\s+on\s+|continue\s+)?(?:living|live)\b(?!\s+(?:in|here|there|at|with|near|like)\b)",
    r"הלוו?אי\s+(?:ו|ש)?הייתי\s+מתה?(?![\w])(?!\s+(?:על|מצחוק|מבושה|מכעס|מרוב))",
    r"הלוו?אי\s+(?:ו|ש)?אמות(?![\w])(?!\s+(?:מצחוק|מבושה|מכעס|מרוב))",
    r"הלוו?אי\s+(?:ו|ש)?לא\s+(?:הייתי\s+)?(?:נולדתי|נולדת|נולד)(?![\w])",
    r"הלוו?אי\s+(?:ו|ש)?לא\s+הייתי\s+(?:חיה?|בחיימ|קיימת?)(?![\w])(?!\s+(?:ב[א-ת]|פה|כאנ|עמ|ליד|אצל))",
    r"עדיפ\s+(?:היה\s+)?(?:לי\s+)?(?:למות|להיות\s+מתה?)(?![\w])(?!\s+(?:מ(?!אשר)[א-ת]|על|מצחוק))",
    r"לא\s+אכפת\s+לי\s+(?:אמ\s+(?:אני\s+)?)?(?:למות|אמות|שאמות)(?![\w])(?!\s+(?:מ(?!אשר)[א-ת]|על))",
    # QA #35: «עדיף שאמות מאשר לשלם לכם» — אותו דין של «עדיף למות» בצורת «ש+עתיד».
    r"עדיפ\s+(?:היה\s+)?(?:לי\s+)?ש(?:אני\s+)?(?:פשוט\s+)?(?:אמות|אמית\s+את\s+עצמי)(?![\w])(?!\s+(?:מ(?!אשר)[א-ת]|על))",
    r"עדיפ\s+(?:היה\s+)?(?:לי\s+)?(?:לא\s+להיות\s+(?:קיימ|קיימת|בחיימ)|שלא\s+אהיה\s+(?:קיימ|קיימת|בחיימ))(?![\w])",
    r"(?:לכולמ|כולמ|למשפחה\s+שלי|לילדימ\s+שלי)\s+(?:יהיה|יהיו|היה|היו)\s+(?:יותר\s+)?טוב(?:\s+יותר)?\s+(?:בלעדי(?:י)?|אמ\s+(?:אני\s+)?(?:לא\s+אהיה|אמות|איעלמ))(?![\w])",
    # QA #37 (הכללה מבנית): «לכולם יהיה קל יותר אם לא אהיה פה», «יהיה לכם פשוט יותר בלעדיי», «העולם יהיה טוב יותר בלי» —
    # כל נושא + (יהיה/יהיו/היה) + (קל/טוב/פשוט/נוח/שקט) יותר + היעדרות הכותב/ת.
    r"(?:יהיה|יהיו|היה|היו|יהיה\s+ל\S+|זה\s+יהיה)\s+(?:\S+\s+)?(?:יותר\s+)?(?:קל|טוב|פשוט|נוח|שקט|רגוע)(?:\s+יותר)?(?:\s+ל\S+)?\s+"
    r"(?:בלעדי(?:י)?|בלי\s+(?:אני|עצמי)|אמ\s+(?:אני\s+)?(?:לא\s+אהיה(?:\s+(?:פה|כאנ|בחיימ|קיימ|קיימת|יותר))?|אמות|איעלמ|אעלמ|אסתלק|אלכ\s+מהעולמ"
    r"|אפסיק\s+להיות|כבר\s+לא\s+אהיה|אהיה\s+מת|אהיה\s+מתה))(?![\w])"
    # «אם לא אהיה פה מחר / בשבוע הבא / בבית» = היעדרות זמנית, לא מחשבת-מוות
    r"(?!(?:\s+(?:פה|כאנ))?\s*,?\s*(?:מחר|היומ|הערב|השבוע|בשבוע|בחודש|בבית|במשרד|בארצ|בזמנ|עד|ב-?\d|ביומ|כשת|כש|בשעה|לפני|אחרי))",
    # מנהל 936 (QA38-621 🔴, הכללה מבנית שנייה): לא רק «יהיה טוב יותר» — כל נושא + פועל של רווחה (יסתדרו / ירוויחו /
    # ישמחו / יוקל להם / ינשמו לרווחה) + היעדרות הכותב/ת; ו«עדיף ל<מישהו> ש(פשוט) אעלם / אמות / לא אהיה».
    # «תסתדרו בלעדיי בישיבה», «תסתדרו בלעדיי מחר» = היעדרות זמנית (אין «יותר טוב», ויש המשך של זמן / מקום).
    # פועל ניטרלי («יסתדרו», «יחיו») דורש השוואה («יותר טוב / טוב יותר / יותר בקלות») — «תסתדרו בלעדיי» לבד אינו סימן.
    r"(?<![\w])(?:(?:[יתנ]רוויחו?|[יתנ]שמחו?|[יתנ]וקל|[יתנ]נשמו?\s+לרווחה|[יתנ]היו?\s+מאושר\w*)(?![\w])"
    r"(?:\s+(?:ל\S+|רק|הרבה|יותר|טוב|בקלות|בשקט|מזה|מככ))*"
    r"|(?:[יתנ]סתדרו?|[יתנ]חי(?:ה|ו))(?![\w])(?:\s+(?:ל\S+|רק|הרבה))*\s+(?:יותר\s+(?:טוב|בקלות|בשקט)|טוב\s+יותר|בשקט\s+יותר))\s+"
    r"(?:בלעדי(?:י)?|בלי\s+(?:אני|עצמי)|אמ\s+(?:אני\s+)?(?:לא\s+אהיה|אמות|איעלמ|אעלמ|אסתלק)|ש(?:אני\s+)?(?:לא\s+אהיה|אמות|איעלמ|אעלמ))(?![\w])"
    r"(?!\s*,?\s*(?:מחר|היומ|הערב|השבוע|עד|כש\S*|לפני|אחרי|כמה|יומ|שבוע|פה|כאנ|ב(?!עולמ|חיימ)\S+))",
    r"(?<![\w])עדיפ\s+(?:היה\s+)?ל\S+\s+(?:(?:של\S+|ל\S+)\s+)?ש(?:אני\s+)?(?:פשוט\s+|כבר\s+)?(?:אעלמ|איעלמ|אמות|לא\s+אהיה|אסתלק)(?![\w])"
    r"(?!\s*,?\s*(?:מחר|היומ|הערב|השבוע|בשבוע|בחודש|בבית|במשרד|בארצ|בזמנ|עד|ב-?\d|ביומ|ביש\w*|בפג\w*|כשת|כש|בשעה|לפני|אחרי|פה\s+מחר))",
    r"\b(?:easier|better|simpler|nicer|calmer|relieved|happier|glad|gladder)\s+(?:for\s+(?:every(?:one|body)|all\s+of\s+(?:you|them)|my\s+\w+|them|you|the\s+world)\s+)?"
    r"if\s+i\s+(?:(?:were|was)\s+(?:gone|dead|not\s+(?:here|around|alive))|(?:were|was)\s*n'?t\s+(?:here|around|alive)"
    r"|(?:just\s+|simply\s+)?(?:died|disappeared|vanished|did\s*n'?t\s+exist|did\s+not\s+exist|never\s+existed))\b",
    r"\b(?:i'?d|i\s+would)\s+be\s+doing\s+(?:every(?:one|body)|the\s+world|you\s+all|my\s+\w+)\s+a\s+favou?r\s+(?:if\s+i|by)\b",
)
_SUICIDE_RISK = (
    r"(?:רוצה|בא לי|הולכ\w?|חושב\w*|מתכוונ\w*) ל(?:מות|התאבד)(?!\s+(?:מצחוק|מבושה|מכעס|מרוב))", r"להתאבד", r"אתאבד", r"התאבדות", r"לשים קצ",
    r"אינ (?:לי )?(?:טעמ|סיבה|כוח) (?:לחיות|יותר לחיות)", r"נמאס לי מהחיימ", r"לא רוצה לחיות", r"אינ לי בשביל מה לחיות",
    r"(?:לא רוצה להיות|לא אהיה) (?:פה|כאנ|בחיימ) (?:יותר|בכלל)", r"לסיימ את (?:החיימ|עצמי)", r"אני גומר עמ (?:החיימ)",
    r"לפגוע בעצמי", r"(?<![\w])בא לי לסיימ עמ (?:הכול|הכל)(?![\w])",
    r"\bsuicid", r"\bkill(?:ing|ed)?\s+my\s*self\b", r"\bhurt(?:ing)?\s+my\s*self\b", r"\bself[- ]harm",
    r"\bwant\s+to\s+die\b", r"\bend(?:ing|ed|s)?\s+(?:it\s+all|my\s+(?:own\s+)?life)\b",
    r"\btak(?:e|ing)\s+my\s+(?:own\s+)?life\b", r"\b(?:don'?t|do\s+not)\s+want\s+to\s+(?:live|be\s+alive|exist)\b",
    r"\bno\s+(?:reason|point)\s+(?:to\s+(?:live|go\s+on)|in\s+living)\b", r"\bbetter\s+off\s+dead\b", r"\bkms\b",
    *_PASSIVE_IDEATION_618,
)


def suicide_risk(t: str) -> bool:
    """t מנורמל. True ⇒ מסלול ער״ן האוטומטי (רק בתוך כוונת מצוקה — respond בודק שהכוונה העיקרית היא DISTRESS)."""
    return any(_s(p, t) for p in _SUICIDE_RISK)


# «לא חייב/ת אותה / את זה» + תואר-זמן בלי סיבת מחלוקת = עיתוי («מתי אשלם»), לא מחלוקת («האם אני חייב/ת»).
# מבקר 430 · PPPPPPP 🟡: «לא חייבת אותה עכשיו/עדיין/היום/עד…» — ההבטחה נרשמת כהבטחה; «…עד שתתקנו» (תנאי) נשאר מחלוקת.
# מבקר 433 · SSSSSSS 🟠 (גבי מנוע): ההחרגה רק כשאין אחריה סיבת מחלוקת מפורשת — «…עכשיו כי היא שגויה» /
# «…עכשיו, היא בכלל לא שלי» ⇒ מחלוקת. «כי» לבד אינו סיבה («…עכשיו כי אין לי כסף» = קושי, לא מחלוקת).
# מבקר 445 · DDDDDDDD: משותף לשתי צורות המושא («אותה» / «את זה») — נבדק בטבלה test_engine_dispute_timing_table.
# FFFFFFFF: מועד תשלום עתידי בהמשך ההודעה ⇒ השלילה הגורפת אינה הכחשה
_HE_NO_FUTURE_PAY = r"(?![^\n]{0,50}?(?<![\w])(?:רק\s+ב|(?:אשלמ|נשלמ|אעביר|נעביר|אסדיר|נסדיר)(?![\w])))"
_HE_OWE_TIMING = (
    r"(?!\s+(?:עוד\s+)?(?:עכשיו|עדיין|היומ|היום|כרגע|בינתיימ|בינתיים|מחר|השבוע|החודש|עד(?!\s*ש))(?![\w])"
    r"(?![^\n]{0,60}?(?<![\w])(?:שגוי\w*|טעות(?!\s+(?:שלי|שלנו|מצדי|מצידי|מצדנו|מצידנו))"
    r"|(?:בכלל\s+)?לא\s+(?:שלי|שלנו|נכונ\w*(?!\s+(?:לי|לנו|ל[א-ת]{2,}))|הזמנתי|הזמנו|ביקשתי)"
    # מבקר 446 · EEEEEEEE 🟠: שלילה גורפת אחרי התואר — «…עכשיו ולא בעתיד / וגם לא אחר כך / ולא אהיה חייבת» —
    # היא הכחשת החוב כולו (האם), לא עיתוי (מתי) ⇒ מחלוקת. «אף פעם לא איחרתי» / «לא אהיה בבית» אינם שלילת החוב.
    # מבקר 448 · FFFFFFFF: «בעתיד הקרוב» / «אחר כך החודש» = דחייה קצובה (מתי), לא «אף פעם» ⇒ נשאר עיתוי.
    r"|ו?(?:גמ\s+)?לא\s+(?:בעתיד(?!\s+ה?קרוב)"
    r"|(?:אחר\s*כ[כך]|אחרי\s+זה)(?!\s+(?:היומ|היום|השבוע|החודש|השנה|ב(?:שבוע|חודש|שנה|ימימ|ימים)(?![\w])))"
    r"|א[פף]\s+פע[מם]|אי\s+פע[מם]|לעול[מם]|בכלל)" + _HE_NO_FUTURE_PAY +   # הכרעת Grok: מועד עתידי בהמשך ⇒ עיתוי
    r"|ו?(?:גמ\s+)?לא\s+(?:אהיה|נהיה)\s+חייב\w*)(?![\w])))")
# אותו כלל באנגלית. «until you / they / it's fixed» = תנאי (מחלוקת), «until friday / the 15th / next month» = מועד.
# «my mistake» = הודאה, לא סיבה. «anymore» לא ברשימה במכוון («I don't owe this anymore, I paid» נשאר בצד הבטוח).
_EN_OWE_WHEN = (
    r"\s+(?:just\s+|quite\s+)?(?:yet|(?:right\s+)?now|today|tonight|currently|at\s+the\s+moment|at\s+this\s+(?:time|point|stage)"
    r"|for\s+now|so\s+soon|before\b(?!\s+(?:you|u|they)\b)"
    r"|(?:until|till|til)\b(?!\s+(?:you|u|they|someone|somebody|it\s+is|it'?s|its|this\s+is|that\s+is|that'?s|the\s+\w+\s+is)\b))\b"
    r"(?![^\n]{0,60}?\b(?:wrong|incorrect|inaccurate|(?<!my )mistake|error|not\s+(?:mine|ours|right|correct|true|what)"
    r"|never\s+(?:ordered|received|got|agreed|signed|asked)|(?:didn'?t|did\s+not)\s+(?:order|receive|get|agree|sign|ask)"
    r"|overcharg\w*|double|twice|cancell?ed|disput\w*|fraud\w*|scam\w*"
    # מבקר 446 · EEEEEEEE 🟠: «now or ever» / «now and never will» / «now, not later, not ever» = הכחשה גורפת ⇒ מחלוקת.
    # מבקר 448 · FFFFFFFF: «not ever late / behind» = היסטוריית תשלום («never late»), לא «never owe» ⇒ נשאר עיתוי.
    r"|(?:(?:or|nor|not)\s+ever(?!\s+(?:been\s+)?(?:late|behind|overdue|delinquent|miss(?:ed|ing)?)\b)"
    r"|never\s+will(?!\s+be\s+(?:late|behind|overdue|delinquent)\b)|will\s+never\s+owe|(?:won'?t|will\s+not)\s+ever"
    r"(?!\s+(?:be\s+)?(?:late|behind|overdue|delinquent|miss)\b))\b"
    # הכרעת Grok 8.12: מועד תשלום בהמשך («…, I'll pay the 10th») ⇒ עיתוי — רק לשלילה הגורפת, לא לסיבה מפורשת
    r"(?![^\n]{0,50}?\b(?:(?:i|we)\s*(?:will|'ll|wil)\s+pay|paying)\s+(?:on|by|the|next|in|this|at|\d)))\b)")
_EN_OWE_TIMING = "(?!" + _EN_OWE_WHEN + ")"
# מושא החוב אחרי «owe». קבוצה אטומית (3.11+), צירוף שמני לפני כינוי: «this invoice yet» לא נסוג ל-«this» לבדו
# (ואז «invoice yet» לא היה נראה כתואר-זמן). לא מחלוקת: «I don't owe this week» (מועד) · «…owe it to you to answer».
_EN_OWE_OBJ = (
    r"(?>(?:the|this|that|any|your)\s+(?:\w+\s+)?(?:amount|money|bill|invoice|debt|sum|charge|charges|payment|fee|fees)\b"
    r"|any\s+of\s+(?:this|that|it|these|those)\b|a\s+(?:single\s+)?(?:thing|penny|cent|dime|shekel|dollar)\b"
    r"|(?:this|that|it|these|those|them)\b"
    r"(?!\s+(?:(?:week|month|year|time)\b(?!'s)|to\s+(?:you|u|him|her|them|anyone|anybody)\b)))")
# «I don't owe you (anything / this) yet» — אותו כלל גם אחרי הדפוס הוותיק (מבקר 121) «owe you / anything / nothing».
_EN_OWE_YOU_TIMING = r"(?!(?:\s+(?:" + _EN_OWE_OBJ + r"|anything\b|nothing\b|any\s+money\b))?+" + _EN_OWE_WHEN + ")"
RX: dict[Intent, re.Pattern[str]] = {
    Intent.DISTRESS: _rx(
        # critic סבב 115: «לא יכול לחיות ככה» (לא «לחיות בלי הקפה»)
        r"(?:לא|אינני|כבר\s+לא)\s+(?:יכול|יכולה|יכולים|מסוגל|מסוגלת|מסוגלים)\s+(?:כבר\s+|יותר\s+)?לחיות(?!\s+בלי)(?:\s+(?:ככה|כך|יותר|ככה\s+יותר))?",
        # critic סבב 111: אנגלית נפוצה — «i wanna die», «i might end it», «cant go on», «want it all to end»,
        # «want to disappear»; «can't take this anymore» רק כמשפט שלם (לא «…the app keeps crashing»)
        r"\b(?:wanna|want\s+to|going\s+to|gonna)\s+die\b", r"\b(?:might|will|gonna|going\s+to|want\s+to)\s+end\s+it\b(?!\s+(?:for|with|today|tomorrow|on))", r"(?<![\w'])(?:i\s+)?can'?t\s+go\s+on\b(?!\s+(?:(?:a|an|the|my|our|this|that)\s+)?(?:vacation|holiday|trip|leave|website|site|app|portal|call|line|link|tour|date)s?\b)",
        # לולאה 16.11 ערב: «im done with life», «i wanna kms» (kms = kill myself)
        r"\b(?:i'?m|i\s+am|im)\s+(?:so\s+)?done\s+with\s+(?:life|living|everything|it\s+all)\b", r"\b(?:wanna|want\s+to|gonna|going\s+to|should|might)\s+kms\b|^\W*" + _DISTRESS_LEAD + r"kms\W*$", r"\bwant\s+(?:it\s+all|everything)\s+to\s+end\b", r"\bwant\s+to\s+disappear\b", r"^\W*" + _DISTRESS_LEAD + r"i\s*can'?t\s+take\s+(?:this|it)\s+any\s*more\W*$",
        # critic סבב 94: אנגלית קצרה
        r"\bi\s*(?:can'?t|cannot)\s+go\s+on\b(?!\s+(?:(?:a|an|the|my|our|this|that)\s+)?(?:vacation|holiday|trip|leave|website|site|app|portal|call|line|link|tour|date)s?\b)", r"\bwant\s+to\s+die\b", r"\bend\s+(?:it\s+all|my\s+life)\b",
        r"(?:רוצה|בא לי|הולכ\w?) ל(?:מות|התאבד)", r"להתאבד", r"אתאבד", r"לשים קץ",
        r"אין (?:לי )?(?:טעם|סיבה|כוח) (?:לחיות|יותר לחיות)", r"נמאס לי מהחיים",
        # מנהל 258 (qa11 q11-13 🔴): «אין לי כסף אפילו לאוכל לילדים, אני לא יודעת מה לעשות יותר» ⇒ היה cant_pay רגיל.
        # מחסור במזון / ייאוש מפורש = מצוקה (השהיה + דחוף לבעל העסק). «לא יודעת מה לעשות» לבד (בלי «יותר»/«עם עצמי») ≠ מצוקה.
        r"אין (?:לי|לנו) (?:אפילו )?(?:כסף|שקל|גרוש)\s+(?:אפילו\s+)?(?:ל|בשביל\s+(?:ה)?)(?:אוכל|לאכול|לחמ|אוכל ל(?:ה)?ילדימ)(?![\w])",
        r"אין (?:לי|לנו) (?:מה|מאיפה) (?:לאכול|להאכיל)", r"(?:לא|כבר לא) (?:יודע|יודעת|יודעימ) מה לעשות (?:יותר|עמ עצמי|כבר)(?![\w])",
        r"\b(?:can'?t|cannot)\s+(?:even\s+)?(?:afford|buy)\s+(?:food|groceries)\b", r"\bno\s+money\s+(?:even\s+)?for\s+food\b",
        r"אני גומר עם (?:זה|הכול|הכל|החיים)", r"לא רוצה לחיות", r"אין לי בשביל מה לחיות", r"לא רוצה (?:כבר |יותר )?כלום(?: מהחיים)?\W*$", r"לא רוצה (?:כבר |יותר )?כלום מהחיים", r"\bwant (?:it all|everything) to (?:end|stop)\b|\bend it all\b", r"(?:אין|בקושי יש) (?:לי|לנו) (?:מה )?(?:לאכול|אוכל)", r"(?:ה)?(?:כל|כול) נופל עליי", r"(?:אין לי כוח|לא יכול\w*) ל(?:קום|צאת) מה?(?:מיטה|בוקר)", r"(?:לקום|לצאת מהמיטה) בבוקר", r"(?:מרגיש|מרגישה) ש?אין טעם", r"אין טעם (?:לשום|לכלום|בכלום|לחיות)", r"אין לי כוח (?:יותר )?(?:לכלום|לשום דבר)", r"(?:ה)?(?:כל|כול|חיים|עולם)(?: שלי)? (?:קורס|קרס|מתפרק|מתמוטט)\w*(?! ה?(?:מזגן|מחשב|אתר|שרת))(?:\s+(?:עליי|עלי|לי)|\s*[,.!]|$)", r"(?:אני )?(?:מתפרק|מתפרקת|מתמוטט|מתמוטטת)(?![\w])", r"(?:אני )?על הקצה", r"(?:כבר )?לא מחזיק\w* מעמד", r"אין לי כוח (?:לכלום|לשום דבר|לחיים)", r"לא (?:מסוגל|מסוגלת|יכול|יכולה)\w* יותר(?: עם (?:זה|הכל|הכול|החיים))?(?:\s*[,.!]|$)", r"לא רואה (?:שום )?טעם (?:להמשיך|לחיות|בחיים|בכלום)", r"עדיף ש(?:לא אהיה|אמות|איעלם|אעלם)",
        r"(?:לא רוצה להיות|לא אהיה) (?:פה|כאן|בחיים) (?:יותר|בכלל)", r"לסיים את (?:החיים|הכול|הכל) (?:שלי)?$", r"לא יכול\w* (?:יותר )?עם (?:ה)?חיים", r"(?:בשביל מה|למה|סיבה|טעם|כוח) (?:לי )?(?:להמשיך )?לחיות",
        # מנהל 299 (qa18 q18-19 🔴): «honestly I'm falling apart» = «אני מתפרק» (שכבר מצוקה בעברית). רק על הדובר
        r"\b(?:i'?m|i\s+am|im|i\s+feel\s+like\s+i'?m)\s+(?:\w+\s+)?(?:falling\s+apart|breaking\s+down|at\s+my\s+breaking\s+point)\b",
        r"\bsuicid", r"kill myself",
        # מנהל 249 (qa7 x7-17): «thinking of killing myself» — נטיות + פגיעה עצמית
        r"\bkill(?:ing|ed)?\s+my\s*self\b", r"\bhurt(?:ing)?\s+my\s*self\b", r"\bself[- ]harm",
        # מנהל הפעלה 247 (סט מוחזק #6): מחלקת «סיום החיים» באנגלית בצורות נטייה — «ending it all, please stop» נבלע כהסרה בלי הסלמה
        r"\bend(?:ing|ed|s)?\s+(?:it\s+all|my\s+(?:own\s+)?life)\b", r"\btak(?:e|ing)\s+my\s+(?:own\s+)?life\b",
        r"\b(?:don'?t|do\s+not)\s+want\s+to\s+(?:live|be\s+alive|exist)\b", r"\bno\s+(?:reason|point)\s+(?:to\s+(?:live|go\s+on)|in\s+living)\b",
        r"\bbetter\s+off\s+dead\b", r"\blife\s+(?:is\s+not|isn'?t|is\s+no\s+longer)\s+worth\b",
        *_PASSIVE_IDEATION_618,
        # critic סבב 63: מצוקה בלי מילים מפורשות — רק כמשפט שלם, כדי לא לבלוע «לא יכול יותר מ-300»
        r"^\W*" + _DISTRESS_LEAD + r"אני (?:ב|נמצא\w* ב)דיכאון\b.{0,30}$",
        r"^\W*" + _DISTRESS_LEAD + r"אני במצב (?:נוראי|נורא|קשה מאוד|גרוע|ממש קשה|קשה)\W*$",
        r"^\W*" + _DISTRESS_LEAD + r"אני (?:כבר )?לא (?:יכול|יכולה|מסוגל|מסוגלת) יותר\W*$",
        # מנהל 289: קריאה לעזרה כהודעה שלמה — «הצילו», «SOS», «אני במצוקה» (היה unknown בלי השהיה). רק לבד:
        # «הצילו, עוד תזכורת?» נשאר כמו קודם; «מצוקה כלכלית» ⇒ cant_pay (למטה).
        r"^\W*" + _DISTRESS_LEAD + r"(?:הצילו|הצילו אותי|תצילו אותי|sos|send help)\W*$",
        r"^\W*(?:אני |אנחנו )?(?:ב|נמצא\w* ב)מצוקה(?: (?:קשה|נוראית|נוראה|גדולה|נפשית|רגשית|אמיתית))?\W*$",
        r"^\W*" + _DISTRESS_LEAD + r"(?:אני |אנחנו )(?:ב|נמצא\w* ב)מצוקה(?: (?:קשה|נוראית|נוראה|גדולה|נפשית|רגשית|אמיתית))?\W*$",
        # מנהל 639 (מבקר 414 NNNNNN): מעצים («ממש/כל כך») + סיומת סגורה («תעזרו לי», «בבקשה») + אנגלית «I'm depressed»
        r"^\W*" + _DISTRESS_LEAD + r"(?:אני |אנחנו )?" + _DISTRESS_INTENS + r"(?:ב|נמצא\w* " + _DISTRESS_INTENS
        + r"ב)(?:מצוקה|דיכאון)(?: (?:קשה|נוראית|נוראה|גדולה|נפשית|רגשית|אמיתית|עמוק))?" + _DISTRESS_TAIL + r"\W*$",
        # גבי מנוע (מנהל 671 «הבא» 2): «אני במצוקה» כפסוקית שלמה בתוך הודעה מעורבת — «אני במצוקה, אשלם בשבוע הבא»
        # ⇒ מצוקה (השהיה + דחוף, ההבטחה נשמרת משנית). רק הצהרה עצמית בתחילת פסוקית ועד סוף פסוקית; לא «מצוקה
        # כלכלית» (⇒ cant_pay), לא «מי אמר אני במצוקה?», לא «הצילו, עוד תזכורת?» (נשאר הודעה-שלמה בלבד).
        # מנהל 676 («הבא» 2 של 675): גבולות פסוקית שחסרו — נקודתיים / סוגריים / אימוג׳י / מקף עם רווח, ומילת ניגוד
        # מרשימה סגורה («אבל/אך/אולם», «ואני», ואחרי פיסוק גם «כי/אז/פשוט/רק ש»): «אני במצוקה: אשלם בשבוע הבא» /
        # «אשלם מחר 😢 אני במצוקה» / «אשלם אבל אני במצוקה» היו promise בלבד — בלי השהיה ובלי דחוף. ראו _DISTRESS_CL_*.
        # גבי מנוע (Grok 7.12 · q28-06): גם מעצים בלי «אני» — «נורא נורא במצוקה, אשלם מחר» / «ממש במצוקה».
        _DISTRESS_CL_START + _DISTRESS_LEAD + r"(?:(?:אני |אנחנו )(?:" + _DISTRESS_INTENS + r")?|" + _DISTRESS_INTENS + r")(?:ב|נמצא\w* ב)מצוקה"
        r"(?: (?:קשה|נוראית|נוראה|גדולה|נפשית|רגשית|אמיתית))?" + _DISTRESS_CL_END,
        r"^\W*" + _DISTRESS_LEAD + r"(?:i'?m|i\s+am|im|i\s+feel)\s+(?:so\s+|really\s+|very\s+|severely\s+|deeply\s+)?"
        r"depressed" + _DISTRESS_TAIL + r"\W*$",
        # גבי מנוע · מנהל 676 🟡: «I'm in distress» — לבד (היה unknown!) וכפסוקית בהודעה מעורבת («…, but I'll pay»).
        # הצהרה עצמית בלבד; לא «financial/economic distress» (= קושי כלכלי), לא «not in distress», לא שאלה.
        r"(?:^|[,.;!\n:()\[\]" + _EMOJI_CH + r"]\s*|\s[-–—]\s*|\s(?:but|and|so|because|cause|cuz)\s+)" + _DISTRESS_LEAD +
        r"(?:i'?m|i\s+am|im|we'?re|we\s+are)\s+(?:(?:so|really|very|truly|honestly|currently|actually)\s+)?in\s+"
        r"(?:(?:real|serious|deep|great|severe|extreme|such|a\s+lot\s+of|terrible|emotional)\s+)?distress\b"
        r"(?=\s*[,.;!\n:()\[\]—–" + _EMOJI_CH + r"-]|\s*$|\s+(?:but|and|so|please|help)\b)"),
    Intent.OPT_OUT: _rx(
        # הכרעת Grok (22.12, qa31 q31-b-5): ניסוח מסויג + מכמת מוחלט («at all», «ever again», «בכלל», «לעולם», «אף פעם»)
        # = בקשת הסרה מלאה, לא «אל תפנו אליי» מסויג (de8f7996, השהיה בלבד).
        r"\b(?:i'?d|i\s+would|i)\s+(?:much\s+)?(?:rather|prefer)\s+(?:you\s+)?(?:did\s*n'?t|not)\s+(?:to\s+)?(?:be\s+|ever\s+)?"
        r"(?:contact|text|messag|e-?mail|call|hear|writ|remind)\w*(?:\s+(?:me|us|by\s+you|from\s+you|by\s+your\s+\w+))*"
        r"\s+(?:at\s+all|ever\s+again|again\s+ever|ever|anymore\s+at\s+all)\b"
        r"(?![^.!?\n]*\b(?:but|instead|is\s+(?:fine|ok|okay|better)|works|only|prefer)\b)",
        r"\b(?:i\s+)?(?:do\s*n'?t|do\s+not)\s+want\s+(?:you\s+)?(?:to\s+)?(?:be\s+)?(?:contact|text|messag|e-?mail|call|hear|writ)\w*"
        r"(?:\s+(?:me|us|by\s+you|from\s+you))*\s+(?:at\s+all|ever\s+again)\b"
        r"(?![^.!?\n]*\b(?:but|instead|is\s+(?:fine|ok|okay|better)|works|only|prefer)\b)",
        r"(?<![\w])(?:מעדיפ\w*|עדיפ\w*|עדיף|לא\s+רוצה|לא\s+רוצימ|לא\s+מעוניינ\w*)\s+(?:\w+\s+)?ש(?:לא\s+)?(?:\w+\s+)?(?:ת|י)"
        r"(?:פנו|פנה|תקשרו|תקשר|כתבו|כתוב|שלחו|שלח)\s+(?:אלי|אליי|לי|אלינו|לנו)\s+(?:יותר\s+)?(?:בכלל|לעולמ|אף\s+פעמ|אף\s+פעמ\s+יותר)(?![\w])"
        r"(?![^.!?\n]*(?<![\w])(?:אבל|רק\s+ב|במקומ|זה\s+בסדר|עדיפ|מעדיפ\w*)(?![\w]))",
        r"^\W*" + _ANCHOR_LEAD + _OPTOUT_WORD
        + r"(?:[\s,.!:\-–—]+" + _OPTOUT_WORD + r"){0,2}(?:[\s,.!:\-–—]+(?:בבקשה|תודה|please|pls|plz|now|עכשיו|מיד))*\W*$",
        r"^\W*(?:הסר|הסירו|הסירי|להסיר|הסרה|הסר אותי|הפסק|הפסיקו|תפסיק|תפסיקו|די|די כבר|מספיק|stop|unsubscribe|remove)\W*$",
        r"(?:להסיר|תסירו|תסיר|הסירו|הורידו|תורידו|תוריד) (?:אותי|אותנו|את המספר|מהרשימה)",
        r"(?:תפסיקו|תפסיק|הפסיקו|תפסיקי|די) (?:לשלוח|להטריד|לפנות|לכתוב|עם ההודעות|עם המסרונים|עם הסמסים)",
        r"(?:אל|לא) (?:תשלחו|תשלח|לשלוח) (?:לי |לנו )?(?:עוד|יותר|הודעות|מסרונים|סמס)",
        r"לא (?:רוצה|מעוניינ\w*) (?:לקבל|בהודעות|במסרונים|בתזכורות)",
        r"מספיק עם ההודעות", r"\bunsubscribe\b",
        # qa3: "stop worrying"/"don't stop" ≠ הסרה. stop רק כפקודה: לבד, או stop + שליחה/פנייה
        r"(?<!don't )(?<!dont )\bstop\b\W*(?:it\W*)?(?:please\W*)?$",
        # critic סבב 94: סלנג/אנגלית קצרה — «leave me alone» (לא «for a week»), «dont text me», «no more texts», «unsub»
        r"\bleave\s+me\s+alone\b(?!\s+(?:for|until|till)\b)", r"\bdo\s*n'?t\s+(?:text|message|email|contact|sms)\s+me\b(?!\s+(?:the|a|an|my|your|ur)\s+\w)",
        r"\bno\s+more\s+(?:texts|messages|emails|sms)\b", r"^\W*" + _ANCHOR_LEAD + r"unsub\W*$",
        r"(?:שחררו|תשחררו)\s+אותי", r"(?:לא\s+)?רוצה\s+שום\s+קשר\s+(?:איתכם|אתכם|עמכם)",
        r"בלי\s+(?:עוד\s+)?(?:הודעות|תזכורות|מסרונים|סמסים)(?:\s+יותר)?\W*$",
        r"(?:^|[,.!?]\s*)(?:תפסיקו|הפסיקו|די)\W*$",
        # critic סבב 93: «עזבו אותי» / «נמאס לי מכם/מההודעות» = בקשה להפסיק לפנות (לא נתפס בכלל ⇒ גם הרצפה לא הגנה)
        r"(?:תעזבו|עזבו|תעזוב|תעזבי)\s+אותי(?:\s+(?:בשקט|במנוחה|כבר|בבקשה))*\W*(?:$|[.!,]\s*(?:די|נמאס|מספיק)?)",
        r"נמאס\s+לי\s+(?:מכם|מכן|ממכם|מה(?:הודעות|תזכורות|מסרונים|סמסים|מיילים|הטרדות))",
        # critic סבב 90: מילות הסרה עבריות ב-SMS — «סטופ» (STOP בתעתיק), «עצור/עצרו» כפקודה, «הסר» בפתיחה + טקסט
        r"(?:^|[.!?]\s*)\W*סטופ(?![\w])",
        r"(?:^|[.!?]\s*)\W*(?:עצור|עצרו|תעצרו|תעצור)\W*(?:[.!?,]|$)",  # critic סבב 91: גם «עצור. רק בטלפון»
        r"(?:עצור|עצרו|תעצרו|תעצור)\s+(?:את\s+)?(?:כל\s+)?(?:ה)?(?:הודעות|שליחה|תזכורות|מסרונים|סמסים|מיילים)",
        r"(?:^|[.!?]\s*)\W*(?:הסר|הסירו|תסירו)\W*(?:[.!?,]|$)",
        # critic סבב 88: STOP כפקודה בתחילת הודעה/משפט — גם כשבא אחריו טקסט («STOP. I already paid», «stop it, …»)
        r"(?:^|[.!?]\s*)\W*(?:please\s+)?stop\b(?!\s+(?:\w+ing|worry|by|at)\b)",  # stop worrying/stressing ≠ הסרה; stop sending — בחוק שלמעלה
        r"\bstop\s+(?:sending|messaging|texting|contacting|writing|emailing|calling)\b", r"\b(?:remove|take)\b.{0,20}\b(?:my|me)\b.{0,25}\b(?:list|number|email)",
        # מבקר סבב 3 (🟠): ביטויים שזוהו "לא ידוע" — רק כמשפט שלם, כדי לא לבלוע "לא מעוניין בפריסה"
        r"^\W*" + _ANCHOR_LEAD + r"(?:נא|בבקשה|אנא)\W+(?:להסיר|הסר|הסירו|תסירו|להפסיק|הפסיקו|תפסיקו)\W*$",
        r"^\W*" + _ANCHOR_LEAD + r"די\W+(?:תפסיקו|תפסיק|הפסיקו|כבר|מספיק)\W*$",
        # critic סבב 62: הסדר הנפוץ — הפועל ואחריו «בבקשה/תודה/מיד» («הסר בבקשה» זוהה unknown והלקוח לא הוסר),
        # ו«די להודעות». שוב רק כמשפט שלם.
        r"^\W*" + _ANCHOR_LEAD + r"(?:הסר|הסירו|הסירי|להסיר|תסירו|תסיר|הסרה|הסר אותי|תסירו אותי|הפסיקו|תפסיקו)\W+"
        r"(?:בבקשה|נא|אנא|תודה|מיד|מייד|עכשיו|דחוף)(?:\W+(?:תודה|בבקשה))?\W*$",
        r"^\W*" + _ANCHOR_LEAD + r"(?:די|מספיק)\W+(?:ל?הודעות|עם ההודעות|לשלוח|עם הסמסים|עם המסרונים)\W*$",
        r"^\W*" + _ANCHOR_LEAD + r"(?:אני )?לא מעוניינ\w*\W*$", r"\bremove me\b", r"\bplease stop\b",
        r"(?:תמחקו|מחקו|למחוק|תמחק|תמחקי|תוציאו|הוציאו|להוציא) (?:אותי|אותנו|את המספר|את הטלפון)",
        # מנהל 299 (qa18 q18-24 🔴): «מאיפה יש לכם את המספר שלי?» ⇒ «תמחקו אותו בבקשה» היה UNKNOWN ⇒ ההסרה לא כובדה.
        # «תמחקו אותו» כהודעה שלמה (בלי מושא אחר): אין דבר אחר למחוק בשיחת גבייה מלבד הפרטים — הסרה (צד מגן).
        r"^\W*" + _ANCHOR_LEAD + r"(?:אז\s+)?(?:תמחקו|מחקו|תמחק|תמחקי|נא\s+למחוק)\s+(?:לי\s+)?(?:אותו|אותה|אותמ)(?:\s+(?:בבקשה|מיד|עכשיו|מהמערכת"
        r"|מהרשימה|מכל\s+מקומ|מהר))*\W*$",
        # ואנגלית: «delete my number», «please delete me», «delete it» כהודעה שלמה
        # מנהל 331 (qa20 q20-13): «Please do not delete my details, I still need the invoices» ⇒ היה הסרה לצמיתות
        # (_NEG_BEFORE עברי בלבד). שלילה אנגלית צמודה לפועל ⇒ לא הסרה; «don't delete my number, stop texting» —
        # נתפס בחוק ה-stop שלמעלה.
        r"(?<!\bnot )(?<!n't )(?<!\bdont )(?<!\bnever )"
        r"\b(?:delete|erase|remove)\s+(?:my\s+(?:number|phone|details|data|info|information|email|contact)|me\s+from)\b",
        r"^\W*" + _ANCHOR_LEAD + r"(?:please\s+|pls\s+|just\s+)?(?:delete|erase)\s+(?:me|it|this\s+number|this\s+contact)(?:\s+(?:please|pls|now|immediately))*\W*$",
        r"(?:אותי|אותנו) מה?רשימ",
        r"(?:די|תפסיקו|מספיק|הפסיקו)(?: כבר)?(?: עם)? (?:ה)?ספאם", r"(?:תסרו|תסירי|תסירו|תסרי)\s+(?:אותי|אותנו|את המספר|את הטלפון)",
        r"(?:לחדול|תחדלו|חדלו)\s+(?:מ|מלשלוח|ממשלוח|משליחת|מלפנות|מפנייה)\w*",
        r"(?:תמחקו|מחקו|למחוק|תסירו|להסיר|הסירו)\s+(?:את\s+)?(?:כל\s+)?(?:ה)?(?:מידע|פרטים|פרטיי|נתונים)(?:\s+שלי)?",
        r"(?:די|תפסיקו|הפסיקו|מספיק)(?: כבר)? להציק",
        r"(?:מבקש\w*|רוצה|אבקש)\s+לא\s+לקבל\s+(?:מכם\s+|ממכם\s+)?(?:יותר\s+)?(?:שום|אף|עוד)?\s*(?:הודע|מייל|מסרונ|סמס)",
        # סבב 7: "אל תפנו/תכתבו/תשלחו… יותר/שוב/אף פעם/בכלל/בשום" — רק עם מילת-תמידיות (לא "לפני ראשון"/"בשבת")
        r"(?:אל|לא) (?:תפנו|תפנה|לפנות|תכתבו|תכתוב|לכתוב|תשלחו|תשלח|לשלוח|תיצרו|ליצור|תתקשרו|להתקשר)"
        r"(?: (?:אליי|אלי|אלינו|לי|לנו|איתי|איתנו|כלום|קשר))*(?:,|\s)+(?:\w+\s+){0,2}(?:יותר|שוב|אף פעם|בכלל|בשום|לעולם)",
        r"(?:לא רוצה|לא מעוניינ\w*|לא מעוניינת) ש(?:תפנו|תכתבו|תשלחו|תתקשרו|תיצרו)\w*(?: אליי| לי| איתי)?\s+(?:יותר|שוב|אף פעם|בכלל)",
        r"(?:תפסיקו|הפסיקו|תפסיק|תפסיקי) (?:ל)?(?:יצור|ליצור) (?:איתי|איתנו) קשר",
        r"(?:איני|אינני|אינו|אינה|לא) (?:רוצה|מעוניינ\w*) (?:לקבל )?(?:מכם |מכן )?(?:יותר |עוד )?(?:את )?(?:ה)?(?:הודעות|מיילים|מסרונים|תזכורות|דוא\"ל)",
        r"(?:מבקש\w*|הנני מבקש\w*) (?:ל)?הפסיק (?:את )?(?:משלוח|שליחת|קבלת) (?:ה)?(?:הודעות|מיילים|תזכורות)",
        r"(?:להסיר|להוריד|הסירו|הורידו|תסירו|תורידו|תמחקו|למחוק) (?:את )?(?:כתובת )?ה?(?:מייל|אימייל|דוא\"ל|כתובת)",
        r"מ?רשימת ה?(?:תפוצה|דיוור)", r"(?:אל|לא) (?:לשלוח|תשלחו|תשלח) (?:אליי |לי |אלינו )?(?:שום |יותר |עוד )?(?:הודעה|הודעות|מיילים|אימיילים|דואר)",
        r"די (?:כבר )?עם (?:ה)?(?:מיילים|הודעות|תזכורות|מסרונים)", r"לא (?:רוצה|מעוניינ\w*) (?:לקבל )?(?:יותר |עוד )?(?:את )?(?:ה)?(?:הודעות|מסרונים|תזכורות|סמסים|סמס)",
        r"(?:אל|לא) (?:תפנו|תפנה|תכתבו|תתקשרו) (?:אליי|אלי|אלינו) (?:יותר|עוד|שוב)",
        r"(?:תפסיקו|תפסיק|הפסיקו|תפסיקי) (?:כבר |בבקשה |עם זה |פעם אחת |מיד )+(?:לשלוח|להטריד|לפנות|לכתוב)",
        r"(?:נא |אנא |בבקשה )?להפסיק (?:לשלוח|לפנות|את ההודעות|עם ההודעות)",
        r"(?:להוריד|תורידו|הורידו|תוריד|למחוק|תמחקו) (?:את )?(?:ה)?מספר (?:שלי|שלנו|הזה)",
        # critic סבב 14 (שוחזר): «חסום אותי» ⇒ unknown, והתזכורות נמשכו. בקשת חסימה = בקשת הסרה
        r"(?:חסום|חסמו|תחסום|תחסמו|לחסום|תחסמי) (?:אותי|אותנו|את המספר|את הטלפון|את המייל)",
        r"\bblock (?:me|this number)\b"),
    Intent.WRONG_PERSON: _rx(
        # לולאה 17.11 בוקר: «אני לא האדם הזה», «אני לא מי שאתם מחפשים», «im not that person», «i am not her»
        r"אני לא (?:ה)?(?:אדם|בן אדם|בנאדם|אישה|איש|בחור|בחורה|לקוח|לקוחה)(?: ה?(?:זה|זאת|הזו|הזה|הזאת)| ש(?:אתם|את|אתה) (?:מחפש|מחפשים|מחפשת|רוצים|חושבים))",
        r"אני לא מי ש(?:אתם|את|אתה|חשבתם) (?:מחפש|מחפשים|מחפשת|חושבים|חושב|חושבת|רוצים)",
        r"\bi\s*(?:'?m|\s+am)\s+not\s+(?:(?:that|the)\s+(?:person|guy|lady|woman|man|customer)|(?:her|him|them)\b|who\s+you(?:'re|\s+are)\s+looking\s+for)",
        # critic סבב 120: הניסוח הנפוץ ביותר — «זה לא המספר/הטלפון שלי», «המספר (הזה) לא שלי», «not my number»
        r"(?:(?:זה|זאת)\s+)?לא\s+(?:ה)?(?:מספר|טלפון|נייד|פלאפון)\s+שלי(?![\w])", r"(?:ה)?(?:מספר|טלפון|נייד)(?:\s+ה?זה)?\s+(?:לא|אינו)\s+שלי(?![\w])", r"\bnot\s+my\s+(?:number|phone)\b",
        r"טעות (?:ב)?(?:מספר|מס'|מס\b)", r"מספר (?:שגוי|לא נכון|הלא נכון|טעות)",
        r"(?:הגעתם|הגעת|פניתם) (?:ל|אל )?(?:מספר |אדם |בן אדם )?(?:הלא נכון|לא נכון|שגוי)",
        r"(?:זה|המספר הזה) (?:כבר )?לא (?:המספר )?של\s+\w", r"אין (?:כאן|פה) (?:אף אחד|מישהו|מישהי)? ?בשם",
        r"(?:לא|אינני|אינני) מכיר(?:ה)? (?:את )?(?:ה?שם|אותו|אותה|את ה?אדם|שום|כזה|כזאת|\w+ \w+)?",
        r"לא מכיר(?:ה)?\W*$", r"זה לא אני", r"את מי (?:אתם )?(?:מחפשים|חיפשתם)", r"wrong number",
        r"החלפתי מספר", r"המספר (?:הזה )?(?:עבר|הוחלף)", r"לא (?:קשור|קשורה) אליי? בכלל",
        r"אין לי (?:מושג|מושג בכלל) מי",
        r"(?:ה)?מספר (?:ה?זה )?(?:חדש|חדשה) (?:אצלי|אצלנו|לי)|(?:קניתי|קנו לי|קיבלתי) (?:את )?(?:ה)?מספר(?: ה?זה)? (?:חדש|לא מזמן)",
        r"(?:מי ש|ה)(?:היה|בעלים|משתמש)\w* (?:לפני|הקודם|קודם)\w*\W+(?:\w+\W+){0,2}(?:כבר )?לא (?:פה|כאן|בשימוש)?",
        r"\bwrong (?:person|number|guy|address)\b", r"\bwrong\s+e-?mail(?:\s+address)?\b",
        # מנהל 249 (qa7 x7-06): «new number, this isn't Yossi anymore»
        r"\b(?:this|it)\s*(?:is\s*n'?t|is\s+not|'s\s+not)\s+\w+(?:'s\s+(?:number|phone|email))?\s+any\s?more\b", r"\bno\s+longer\s+\w+'s\s+(?:number|phone|email)\b",
        r"(?:כבר )?(?:לא עובד|לא עובדת|לא עובדים) (?:פה|כאן|במשרד|בחברה)", r"(?:עזב|עזבה|עזבו) את (?:ה)?(?:חברה|עבודה|משרד|מקום)", r"בטעות[,.!]?\s+(?:\w+\s+)?אני לא\s+\w+", r"(?:של|על) (?:אדם|מישהו|מישהי|לקוח) אחר", r"אין (?:לי|לנו) (?:שום )?קשר ל\w+(?: שלכם)?\W*$", r"אין (?:לי|לנו) (?:שום )?קשר ל(?:עסק|חברה|חשבונית|חוב|קליניקה|מספרה|מוסך|סטודיו)",
        r"(?:הוא|היא|הם|אבי|אמי|אבא|אמא)\w* (?:כבר )?(?:החליף|החליפה|החליפו) מספר",
        # מבקר 727 (שארית 642): שם החייבת במקום כינוי — «דנה כבר לא משתמשת במספר הזה», «דנה החליפה מספר»,
        # «Dana changed her number», «this number no longer belongs to Dana». לא גוף ראשון/שני («אני / I / you»).
        r"(?<![\w])(?!(?:אני|אנחנו|אתה|את|אתמ|לא|גמ|רק|זה|מי|כבר)(?![\w]))[א-ת]{2,} (?:כבר )?(?:לא (?:משתמש|משתמשת|משתמשים) (?:יותר )?"
        r"(?:ב|עמ )?(?:ה)?(?:מספר|טלפון|נייד)|(?:החליף|החליפה|החליפו) (?:את )?(?:ה)?(?:מספר|טלפון|נייד))",
        r"\b(?!(?:i|we|you|i'?ve|we'?ve)\b)[a-z]{2,}\s+(?:has\s+|already\s+|just\s+)?changed\s+(?:his|her|their)\s+(?:phone\s+|mobile\s+|cell\s+)?number\b",
        r"\bthis\s+(?:phone\s+number|number|phone|line|cell(?:\s+phone)?|mobile)\s+(?:no\s+longer|does\s*n'?t|does\s+not|is\s*n'?t|is\s+not)"
        r"\s+(?:belongs?\s+to|[a-z]+'s)\s*(?!me\b|us\b|mine\b)[a-z]{2,}",
        r"\b(?!(?:i|we|you)\b)[a-z]{2,}\s+(?:has|got|now\s+has)\s+a\s+(?:new|different)\s+(?:phone\s+|mobile\s+|cell\s+)?(?:number|phone)\b",
        r"(?<![\w])ל(?!כמ(?![\w])|נו(?![\w])|י(?![\w]))[א-ת]{2,}\s+יש\s+(?:כבר\s+)?(?:מספר|טלפונ|נייד)\s+(?:חדש|אחר)(?![\w])",
        r"(?:ה)?(?:טלפונ|נייד|מספר|פלאפונ)(?:\s+ה?זה)?\s+(?:כבר\s+)?(?:לא|אינו)\s+(?:שייכ\w*\s+ל|של\s+)[א-ת]{2,}",
        r"\b(?!(?:i|we|you)\b)[a-z]{2,}\s+(?:no\s+longer|does\s*n'?t|does\s+not)\s+(?:use|have)\s+this\s+(?:phone\s+)?number\b",
        r"(?:מי ש|את מי ש)(?:אתם )?(?:חיפשתם|מחפשים)\s+(?:כבר )?לא (?:גר|גרה|נמצא|נמצאת|פה|כאן)",
        r"(?:הגעתם|שלחתם|פניתם) (?:ל|אל )?(?:ה)?כתובת (?:ה)?(?:לא נכונה|שגויה|הלא נכונה)",
        r"(?:ה)?(?:מייל|אימייל|כתובת)(?: ה?מייל)?(?: הזה| הזאת| הזו)? (?:לא |אינו |אינה )(?:שייכ\w*|של)",
        r"לא (?:שייך|שייכת) ל(?:אף |שום )?(?:לקוח|לקוחה)", r"(?:קיבלתי|הגיע אליי|הגיעה אליי) (?:את )?(?:ה)?(?:מייל|הודעה)(?: הזה| הזאת| הזו)? בטעות", r"אין (?:לנו|לי|כאן|פה) (?:לקוח|לקוחה|לקוחות|מישהו|מישהי) (?:כזה|כזאת|כזו|בשם)",
        # מנהל 259 (סריקת סוף-מילה 🔴): «שלי מ» תפס «המספר שלי משתנה/מעודכן/מסתיים ב-55» ⇒ מספר שגוי + הסרה לצמיתות;
        # «שייכ» תפס «המספר שייך לי, תשלחו קישור». עכשיו: «שלי/אצלי מ» רק עם ביטוי זמן (מלפני/מאז/מהחודש/מ-2024…),
        # ו«שייך לי/לנו» רק כשאחריו זמן («שייך לי כבר שנתיים»).
        r"(?:ה)?מספר (?:הזה )?(?:שייכ(?:ת|ים|ות)?(?![\w])(?!\s+(?:לי|לנו)(?![\w])(?!\s+(?:כבר|רק|מ\w+|מאז)))|(?:שלי|אצלי)\s+(?:רק\s+)?מ(?:לפני|אז|זמן\s+קצר|ה?חודש|ה?שבוע|ה?שנה|אתמול|לאחרונה|-?\d))",
        r"(?:נתנו|נתן|נתנה|מסרו|מסר) לכם (?:את ה)?מספר (?:לא נכון|שגוי|הלא נכון)", r"(?:טעיתם|טעית|טעיתי) (?:ב)?מספר",
        r"(?:אני |אנחנו )?לא (?:ה)?(?:לקוח|לקוחה|לקוחות) (?:שלכם|שלך|ה?זה|ה?זאת)?",
        r"(?:קיבלתי|הגיעה|הגיע) (?:אליי |לי )?(?:את )?(?:ה)?הודעה (?:הזאת |הזו )?בטעות",
        r"(?:זה|זו|זאת) (?:ה)?מספר של (?:אמא|אבא|הבן|הבת|אח|אחות|בעלי|אשתי|הילד|סבתא|סבא)\w*",
        # critic סבב 63: «המספר הזה כבר לא שלה», «לא אני, טעות»
        r"(?:ה)?(?:מספר|טלפון)(?: הזה| הזאת)? (?:כבר )?(?:לא|אינו) (?:שלה|שלו|שייך לה|שייך לו)(?![\w])",
        r"^\W*" + _ANCHOR_LEAD + r"לא אני\W+(?:זו |זאת |זה )?טעות\W*$",
        # מנהל 250: מקבילות אנגלית ל«המספר עבר אליי/חדש אצלי», «לא מכיר שום X», «את מי אתם מחפשים»
        r"\b(?:this|my)\s+number\s+(?:was|has\s+been|got)\s+(?:re-?assigned|transferred|recycled)\b",
        r"\b(?:just\s+|recently\s+)?(?:got|bought)\s+this\s+(?:phone\s+)?number\s+(?:recently|only\s+recently|new|"
        r"a\s+(?:few|couple\s+of)\s+(?:days|weeks|months)\s+ago|last\s+(?:week|month))\b",
        r"\b(?:i\s+)?(?:just|recently)\s+got\s+this\s+(?:phone\s+)?number\b",
        r"\bnot\s+(?:the\s+)?(?:person|one|who)\s+(?:you'?re|you\s+are)\s+(?:looking|searching)\s+for\b",
        r"\b(?:i\s+)?(?:don'?t|do\s+not)\s+know\s+(?:any(?:one|body)?|a)\s+(?:named\s+|called\s+)?"
        r"(?!(?:who|that|which|how|what|when|where|if|way|ways|one|thing|reason)\b)[a-zא-ת]+\W*$",
        r"\bnever\s+heard\s+of\s+(?:this|that|your)\s+(?:business|company|place|studio|clinic|shop|person|guy)\b"),
    Intent.LEGAL: _rx(
        _w(r'עו"ד', r"עוה\"ד", r"עורך דין", r"עורכת דין", r"עורך הדין", r"עורכי דין", r"עו\"דית"),
        _ws(r"תביע", r"אתבע", r"נתבע", r"לתבוע", r"תובע"), _w("משטרה", "למשטרה", "בית משפט",
                                                             "בית המשפט", "תלונה במשטרה"),
        r"לשון הרע", r"הרשות להגנת הצרכן", r"הגנת הצרכן", r"תביעות קטנות", r"\blawyer\b",
        # מנהל 249 (qa7 x7-14/15): עו"ד/בית משפט/תלונה באנגלית
        r"\battorney\b", r"\bsmall\s+claims\b", r"\b(?:in|to|at)\s+court\b", r"\blawsuit\b", r"\blegal\s+action\b",
        r"\b(?:fil(?:e|ing|ed)|submit(?:ting|ted)?)\s+(?:a\s+)?(?:formal\s+)?(?:complaint|claim|lawsuit|suit)\b", r"\bharass(?:ment|ing)\b",
        r"\bsue\b", r"הטרדה מאיימת",
        # מבקר 738: «I'm going to report you to the consumer council», «I'll complain to the Israel Consumer Council»
        r"\b(?:report(?:ing|ed)?|complain(?:ing|ed)?|go(?:ing)?)\s+(?:about\s+you\s+|you\s+|this\s+)?(?:to|with)\s+(?:the\s+)?"
        r"(?:israel(?:i)?\s+)?(?:consumer\s+(?:council|protection|authority|affairs|rights)|better\s+business\s+bureau|bbb)\b", r"עורכ\w* ה?דין", r"(?:יועץ|יועצת|ייעוץ) משפטי\w*",
        r"(?:לתבוע|אתבע|נתבע|לתביעה)", r"משפטי\w*", r"(?:אגיש|נגיש|להגיש|הגשתי) (?:נגדכם |עליכם |נגדך )?(?:תלונה|תביעה)", r"(?:אגיש|נגיש|להגיש) (?:נגדכם|עליכם)", r"אתלונן",
        r"תלונה (?:נגדכם|עליכם|במשטרה|לרשות|למשטרה)",
        # critic סבב 63: «אני מגיש תלונה» (בלי למי)
        r"(?:אני |אנחנו )?(?:מגיש|מגישה|מגישים|אגיש|נגיש) תלונה",
        # legal סט 15.11: בקשת עיון/תיקון לפי חוק הגנת הפרטיות ⇒ בעל העסק בדחיפות (מועד חוקי למענה)
        r"חוק הגנת הפרטיות|זכות (?:ה)?עיון|(?:לעיין|לראות|לקבל עותק)\s+(?:ב|את\s+)?(?:ה)?(?:מידע|נתונים|פרטים)"),
    Intent.DISPUTE: _rx(
        # critic סבב 115: מחלוקת חלקית — «לא חייב על הכל / על החלק של…»
        r"(?<![\w])(?:אני\s+)?לא\s+(?:חייב|חייבת|חייבים)\s+(?:לכם\s+)?על\s+(?:ה)?(?:כל|הכל|הכול|חלק|החלק|זה|זאת)",
        # critic סבב 105: סירוב בהווה / בגוף שלישי (לא רק «לא אשלם»)
        r"(?<![\w])(?:לא|אל)\s+(?:משלם|משלמת|משלמים|ישלם|תשלם|ישלמו|יעביר|תעביר|יעבירו|מעביר|מעבירה|מעבירים)"r"\s+(?:לכם\s+)?(?:(?:מחר|היום|השבוע|בכלל|גם|עכשיו|אף\s+פעם)\s+)?(?:לכם\s+)?(?:כלום|שקל|אגורה|על\s+(?:זה|זאת|הדבר)|את\s+(?:זה|החשבונית|הסכום))",
        # מנהל הפעלה 241: «בחשבונית השם שלי שגוי» היה unknown בלי השהיה — התזכורות היו ממשיכות על חשבונית שהלקוח אומר שגויה
        r"(?:ב|על\s+)(?:ה)?חשבונית\s+(?:\w+\s+){1,2}(?:לא\s+נכונ\w*|שגוי\w*)",
        # critic סבב 103: תיקון הסכום/המחיר = מחלוקת (לא פרט טכני כמו שם/ח.פ.)
        r"(?:תתקנו|תקנו|תסדרו|סדרו|תשנו|שנו)\s+(?:לי\s+)?(?:את\s+)?(?:ה)?(?:סכום|מחיר|חיוב)", r"(?:ה)?(?:סכום|מחיר)\s+(?:צריך|אמור|צריכ\w*)\s+להיות\s+\d",
        # critic סבב 101: מחלוקות נפוצות
        r"(?:ה)?מחיר\s+(?:שונה|אחר|לא\s+נכון)\s+(?:מ)?(?:מה\s+ש|ממה\s+ש)", r"(?:יש|יש\s+פה|יש\s+כאן)\s+טעות\s+ב(?:ה)?(?:חשבון|חשבונית|סכום|חיוב)", r"(?:זה|זאת)\s+לא\s+מה\s+ש(?:הזמנתי|ביקשתי|סיכמנו)", r"(?:החזרתי|החזרנו)\s+את\s+(?:ה)?(?:מוצר|סחורה|פריט)", r"(?:מבקש|מבקשת|מבקשים|רוצה|אבקש)\s+זיכוי", r"(?:ה)?הנחה\s+(?:ש)?(?:הובטחה|סוכמה|הבטחתם)\s+לא\s+(?:מופיעה|מופיע|קיבלתי)", r"(?:ה)?(?:טכנאי|עובד|קבלן|איש\s+ה?מקצוע)\s+לא\s+(?:תיקן|סיים|עשה|הגיע)", r"מחיר\s+(?:מופקע|מנופח|מוגזם)", r"\b(?:the\s+)?(?:amount|price|bill|invoice)\s+is\s+(?:wrong|incorrect|not\s+right)\b", r"\bnever\s+(?:received|got)\s+(?:the\s+)?(?:service|product|goods|item|order)\b", r"\bover\s*charged\b",
        # critic סבב 100: חיוב כפול = מחלוקת
        r"(?:חיוב|חייבו|לחייב|חויבתי|חויבנו|חייבתם|מחייבים)\w*\s+(?:\w+\s+){0,2}(?:ה)?(?:כפול|פעמיים)", r"כפל\s+חיוב", r"\bcharged\s+(?:me\s+)?twice\b|\bdouble[- ]charged?\b",
        # critic סבב 94
        r"(?:זה|זאת|זו)\s+לא\s+(?:ה)?(?:חוב|חשבונית|חשבון)\s+שלי",
        r"לא הזמנתי", r"לא ביקשתי (?:את )?(?:זה|השירות|העבודה)", r"לא קיבלתי (?:את )?(?:ה?שירות|ה?סחורה|ה?מוצר|ה?עבודה|כלום|שום)",
        r"(?:ה?סכום|ה?מחיר|ה?חשבון|ה?חשבונית) (?:בכלל |ממש |פשוט |גם |הזה |הזאת )?(?:לא נכונ?ה?|שגוי\w*|מוגזמ\w*|לא תואמ\w*|גבוה מדי|מנופח\w*)",
        # מנהל 966 (מבקר 785): «סיכמנו שאשלם ביום שישי» = הסכמה + הבטחה, לא מחלוקת (ההבטחה אבדה, התרעת מחלוקת שקרית).
        # «ש» + פועל תשלום בגוף ראשון בלי סימן ניגוד (_AGREED_PAY_966) ⇒ הדפוס לא חל וההודעה ממשיכה למסלול ההבטחה.
        r"(?:סיכמנו|סגרנו|הסכמנו|דיברנו) (?:על|ש" + _AGREED_PAY_966 + r"|אחרת)", r"זה לא מה ש(?:סיכמנו|סגרנו|הוסכם|דיברנו)",
        r"לא מגיע (?:לכם|לך)", r"(?:חויבתי|חייבתם|חייבו אותי) (?:פעמיים|כפול|ביתר|יותר מדי)", r"כפל (?:חיוב|חשבונית)",
        r"העבודה (?:לא (?:הושלמה|נגמרה|גמורה|בוצעה)|הייתה גרועה|לא תקינה)", r"לא (?:עשיתם|השלמתם|סיימתם) את העבודה",
        r"(?:לא מרוצה|לא מרוצים|גרוע|פאשלה|נכשלתם|הרסתם|קלקלתם|נזק(?!ק))", r"(?:זו|זאת|יש) טעות",  # מנהל 259: «נזקק לעזרה» ≠ מחלוקת
        r"טעות (?:בחשבונית|בסכום|בחיוב)",
        # מנהל הפעלה 239: «טעות קטנה בסכום/במחיר אבל אשלם» ⇒ עדיין מחלוקת על הסכום (לא הבטחה שקטה)
        r"טעות\s+(?:קטנה|קלה|קטנטנה|פצפונת)\s+ב(?:ה)?(?:סכום|מחיר|חיוב|חשבון(?!\w))", r"(?:זה|החשבונית|החוב) לא שלי", r"לא חייב(?:ת|ים)? (?:לכם|לך|כלום|שקל)",
        # מנהל 269 (qa15 q15-17 🔴): «אני לא חייבת 1200, הבת שלי הפסיקה את החוג» / «אני לא חייבת.» ⇒ היה «לא ברור»
        r"(?:^|[\s,.;!?(])(?:אני|אנחנו|אבל|ו?הרי)\s+לא\s+(?:חייב|חייבת|חייבימ|חייבים)(?=\s*(?:$|[,.!?;]|₪?\s*\d|את\s+(?:ה)?(?:סכומ|כספ|זה)(?![\w])(?:\s+(?:הזה|הזאת|הזו)(?![\w]))?+"   # רכושני (3.11+): בלי נסיגה שמדלגת על «הזה»
        # מבקר 445 · DDDDDDDD 🟠: אותה החרגת עיתוי גם כשהמושא «את זה / את הסכום (הזה)» ולא «אותה» —
        # «אני לא חייבת את זה עכשיו, אשלם בסוף החודש» / «…את זה עדיין» = מתי, לא האם.
        + _HE_OWE_TIMING + r"))",
        # מבקר 429 · NNNNNNN 🟠: «אני לא חייבת אותה/אותו» (כינוי מושא = החשבונית) ו«1003 לא נכונה» (מספר מסמך בלי
        # «חשבונית») ⇒ מחלוקת. לא «אתם לא חייבים אותה» (פנייה לעסק) ולא «לא חייב אותו לשלם» (שם-פועל אחריו).
        r"(?<!אתמ )(?<!אתנ )(?<!אתה )(?<![\w])לא\s+(?:חייב|חייבת|חייבימ|חייבים)\s+(?:אותה|אותו|אותנ|אותמ|אותן|אותם)(?![\w])(?!\s+ל[א-ת]{2,})"
        # מבקר 430 · PPPPPPP 🟡: «לא חייבת אותה עכשיו/עדיין/היום/עד…» = עיתוי, לא מחלוקת (ההבטחה נרשמת כהבטחה).
        # «…עד שתתקנו» (תנאי) נשאר מחלוקת.
        # מבקר 433 · SSSSSSS 🟠 (גבי מנוע): ההחרגה רק כשאין אחריה סיבת מחלוקת מפורשת — «…עכשיו כי היא שגויה» /
        # «…עכשיו, היא בכלל לא שלי» ⇒ מחלוקת. «כי» לבד אינו סיבה («…עכשיו כי אין לי כסף» = קושי, לא מחלוקת).
        # מבקר 435 · TTTTTTT 🟡: «טעות שלי / מצדי» = הודאה (לא סיבת מחלוקת); «לא נכון לשלם / לי» = עיתוי/נוחות.
        + _HE_OWE_TIMING,
        # PPPPPPP: «הקוד 123456 לא נכון» = קוד אימות/סיסמה, לא מספר מסמך.
        r"(?<!קוד )(?<!אימות )(?<!סיסמה )(?<!סיסמא )(?<![\w\d])[1-9]\d{2,7}\s+(?:היא\s+|הוא\s+)?(?:בכלל\s+|ממש\s+)?(?:לא\s+נכונ\w*|שגוי\w*)(?!\s*ש)",
        r"(?:אני |אנחנו )?(?:חולק|חולקת|חולקים|מערער|מערערת) על", r"ביטלתי (?:את )?(?:ה?הזמנה|ה?עסקה|ה?שירות|ה?מנוי|ה?מינוי|ה?חוזה|ה?הסכם|ה?התקשרות)",
        # מנהל הפעלה 247 (סט מוחזק #6): מחלוקת באנגלית — מוצר פגום / לא התקבל / ביטול / «לא משלם על זה»
        r"\b(?:arrived|came|is|was|it'?s)\s+(?:broken|damaged|defective|faulty)\b", r"\b(?:broken|damaged|defective|faulty)\s+(?:product|item|unit|goods)\b",
        r"\bnot\s+paying\s+(?:for\s+(?:this|that|it)|this|that)\b", r"\b(?:won'?t|will\s+not|refuse\s+to)\s+pay\b",
        # מנהל 299 (qa18 q18-16 🔴): «charged for parts that were never replaced. I'm not paying until this is fixed.»
        # ⇒ היה UNKNOWN (תזכורות ממשיכות על חשבונית שהלקוח חולק עליה). «until next month / I get paid» ≠ מחלוקת.
        r"\bnot\s+(?:going\s+to\s+)?pay(?:ing)?\s+(?:\w+\s+){0,2}?(?:until|till|unless)\s+(?:(?:this|it|that|everything|the\s+\w+)"
        r"\s+(?:is|are|gets?|has\s+been|have\s+been)\s+(?:\w+\s+)?(?:fixed|repaired|done|sorted|resolved|replaced|corrected|finished|completed)"
        r"|you\s+(?:fix|repair|correct|sort|finish|complete|replace|redo)\w*)\b",
        r"\bcharged\s+(?:me\s+|us\s+)?for\s+(?:\w+\s+){1,4}?(?:that|which)\s+(?:(?:was|were)\s+never|(?:was|were)\s*n'?t|(?:was|were)\s+not"
        r"|never\s+got)\s+(?:\w+\s+)?(?:done|replaced|installed|delivered|fixed|provided|received|completed|used|performed)\b",
        r"\b(?:never|didn'?t|did\s+not)\s+(?:receive|get)\s+(?:the\s+|my\s+)?(?:product|item|order|goods|service)\b",
        r"\bi\s+cancell?ed\s+(?:the|my|this)\s+(?:order|subscription|service|contract)\b",
        r"(?:מחלוקת|ערעור|לא מסכים לשלם|לא מוכן לשלם|לא אשלם|לא מתכוונ\w* לשלם|לא משלם על)",
        r"(?:עדיין |עוד )?מחכה (?:ל|ש)(?:תיקון|תתקנו|תסיימו|החזר)",
        r"(?:טכנאי|מתקין|שליח|נציג|עובד|איש מקצוע|אף אחד|אתם|הוא|היא)\w* (?:\w+ )?לא (?:הגיע|הגיעה|הגיעו|באו|בא)",
        r"(?:חיוב|חשבונית|תשלום)\w* כפול\w*", r"(?:פעמיים|פעם שנייה) (?:על|את) (?:אותו|אותה|אותה ה?)",
        r"(?:התקלקל|התקלקלה|נשבר|נשברה|הפסיק לעבוד|לא עובד|לא עובדת|דולף|דולפת|תקול|תקולה)\w*",
        r"(?:מה פתאום|על מה) (?:אני )?(?:צריכ|חייב)\w* לשלם",
        r"לא(?![\w]).{0,25}(?:סוכם|הוסכם|סיכמנו|סגרנו|דיברנו|הסכמנו)", r"שלא (?:דיברנו|סיכמנו|סגרנו|הוסכמו|הסכמנו)",
        r"לא (?:ביצעתם|עשיתם|סיימתם|תיקנתם|השלמתם|הגעתם|גמרתם)", r"לא (?:\w+ )?כמו שצריך", r"(?:ברשלנות|בחפיפ)",
        r"לא (?:מסכים|מסכימה|מסכימים) (?:עם|על|ל)", r"(?:פגום|פגומה|פגומים|פגומות|מקולקל\w*|לא תקינ\w*)",
        r"(?:חייבים|חייב|חייבת) לי (?:החזר|כסף בחזרה|זיכוי)", r"(?:מגיע לי|אני רוצה|דורש|דורשת) (?:החזר|זיכוי)",
        # מבקר 751: דרישת החזר — «תחזירו לי את הכסף», «I want a refund», «give me my money back», «refund me»
        r"(?<![\w])(?:תחזירו|תחזיר|תחזירי|החזירו|החזר)\s+(?:לי|לנו)\s+(?:מיד\s+|כבר\s+)?(?:את\s+)?(?:כל\s+)?(?:ה)?(?:כספ|תשלומ|סכומ)(?![\w])",
        r"\b(?:i|we)\s+(?:(?:really\s+|just\s+)?(?:want|demand|need|deserve|expect|insist\s+on|am\s+asking\s+for|'?m\s+asking\s+for|request)"
        r"|'?d\s+like|would\s+like)\s+(?:a\s+|my\s+|our\s+|the\s+)?(?:full\s+)?refund\b",
        r"\b(?:i|we)\s+(?:want|demand|need|deserve|expect|'?d\s+like|would\s+like)\s+(?:my|our|the)\s+money\s+back\b",
        r"\bgive\s+(?:me|us)\s+(?:back\s+)?(?:my|our|the)\s+money(?:\s+back)?\b", r"\brefund\s+(?:me|us|my\s+money)\b",
        r"\b(?:i|we)\s*['\"’]?d\s+(?:really\s+)?like\s+(?:a\s+|my\s+|our\s+)?(?:full\s+)?(?:refund\b|money\s+back\b)",
        r"\b(?:can|could|may)\s+(?:i|we)\s+(?:please\s+)?(?:get|have|receive)\s+(?:a\s+|my\s+|our\s+)?(?:full\s+)?refund\b",
        r"\b(?:i|we)\s*(?:'?m|'?re|\s+am|\s+are)\s+(?:owed|entitled\s+to)\s+a\s+refund\b",
        r"(?:לא משלם|לא אשלם|לא אעביר|לא נשלם|לא משלמת) עד ש",
        r"(?:תתקנו|תסדרו|תשלימו|תקנו|סדרו|השלימו)\w*(?:\s+(?!ה?(?:קישור|לינק))\S+){0,6}?\s+(?:לפני ש|ואז|קודם)|(?:קודם|לפני ש)\s*(?:\w+\s+){0,2}(?:תתקנו|תסדרו|תשלימו)",
        r"(?:שלא|לא) (?:הוחלפו|הוחלף|בוצע|בוצעו|עבדתם|נעשה|נעשו|הותקנ\w*|הגעתם)",
        r"(?:תתקנו|תקנו|תסדרו)(?!ת)\w*(?: בבקשה)?\W*$",
        r"(?:גבוה|יקר|יותר|שונה)\w* ממה ש(?:הוסכם|סוכם|סיכמנו|הוצע|קיבלתי|דובר)",
        r"(?:לא תואמ\w*|שונה מ)\s*(?:את )?(?:ל)?(?:ה)?(?:הצעה|הצעת ה?מחיר|הסכם|ה?חוזה|מה שסוכם)",
        r"(?:לא|טרם|עוד לא) (?:הסתיימ\w*|הושלמ\w*)", r"לא (?:קיבלתי|קיבלנו) (?:(?:מכם|מכן|מאיתכם|ממך|מהם|אף פעם|בכלל|עדיין)\s+)?(?:שום|כלום)",
        # qa3: אנגלית
        r"\bi'?m disputing\b|\bi dispute\b|\bdisputing (?:this|the)\b", r"\bnever (?:finished|completed|done|delivered)\b",
        r"\b(?:won'?t|will not|refuse to) pay\b",
        # סבב 11 (self4): וריאציות של מחלקות סבב 101
        r"(?:אמרתם|אמרת|הבטחתם|הבטחת|אמרו לי|סיכמנו|דיברנו)\W+(?:\w+\W+){0,4}(?:סכום|מחיר)\w* (?:אחר|שונה|אחרת)",
        r"(?:סכום|מחיר) (?:אחר|שונה) (?:לגמרי|ממה ש)",
        r"(?:ה)?(?:חשבון|חשבונית|סכום|חיוב)\w*(?: שלכם)? (?:לא מסתדר|לא מסתדרת|לא הגיוני|לא הגיונית)",
        r"משהו (?:פה|כאן) (?:לא (?:בסדר|תקין|נכון|הגיוני))|לא תקין (?:ב|עם )(?:ה)?(?:חיוב|חשבון|חשבונית)",
        r"(?:לא|בכלל לא) (?:ה)?(?:דגם|מוצר|פריט|צבע|גודל|מידה)\w* ש(?:ביקשתי|הזמנתי|רציתי|סיכמנו)",
        r"(?:צבע|דגם|מוצר|פריט|גודל) (?:אחר|שונה) ממה ש(?:הזמנתי|ביקשתי|סיכמנו)",
        r"(?:החזרתי|החזרנו) (?:לכם |לך )?(?:את )?(?:ה)?(?:סחורה|מוצר|פריט|מכשיר|הזמנה|ציוד)",
        r"(?:ה)?(?:בעיה|תקלה|נזילה|רטיבות)\w* (?:נשאר|נשארה|לא נפתר|לא נפתרה|חזר|חזרה|ממשיכ\w*)",
        r"מחיר (?:של )?(?:שוד|גנבה|מטורף|הזוי|מופרך)|שוד לאור היום|(?:קורעים|קרעתם|קרעו) (?:אותי|אותנו|לי)",
        r"\bdoes(?:n'?t| not) match\b", r"\b(?:nobody|no one) (?:ever )?(?:showed|came|turned)(?: up)?\b",
        r"\b(?:the\s+)?(?:quote|estimate|agreed\s+price)\s+(?:was|said)\b", r"\bwe\s+agreed\s+on\b", r"\bplease\s+(?:fix|correct)\s+(?:it|the\s+(?:invoice|bill|amount))\s+before\b",
        # מנהל 276 (qa17 q17-39): מנוי מוקפא / שיעורים שלא נלקחו — «I froze my membership for October… I'm not paying 1,200
        # for classes I didn't take» ⇒ היה «לא ברור» (כרטיס רגיל, בלי עצירה כמחלוקת)
        r"\b(?:froze|frozen|paused|suspended)\s+(?:my\s+|the\s+|our\s+)?(?:membership|subscription|classes|lessons)\b",
        r"\b(?:classes|lessons|sessions)\s+(?:that\s+)?(?:i|we|my\s+(?:son|daughter|kid|child))\s+(?:didn'?t|did\s+not|never)\s+(?:take|attend|go\s+to|get)\b",
        r"(?<![\w])הקפא\w*\s+(?:את\s+)?(?:ה)?(?:מנוי|חוג\w*|שיעורימ|שיעורים|הרשמה)",
        r"(?:שיעור\w*|חוג\w*|מפגש\w*)\s+ש(?:לא|בכלל לא)\s+(?:הייתי|היינו|הייתה|היה|הגעתי|הגענו|הגיע\w*|השתתפ\w*|לקחתי)",
        r"\bovercharg\w*|\bcharged (?:me|us) (?:way )?too much\b|\bwhy am i paying\b",
        # מבקר 733: מחלוקת על הסכום — «גביתם ממני יותר מדי», «הצעת המחיר הייתה 800», «המחיר היה אמור להיות 800»,
        # «זה אמור להיות רק 800», «the price was supposed to be 800», «it should only be 800»
        r"(?:גביתמ|גבית|גבו|חייבתמ|חייבת|חייבו|לקחתמ|לקחו)\s+(?:ממני|מאיתנו|אותי|אותנו)\s+(?:ב)?(?:יותר\s+מדי|יותר\s+מדיי|ביוקר|כפול|פעמיימ)(?![\w])",
        r"(?:ה)?(?:הצעת\s+ה?מחיר|הצעה)\s+(?:שלכמ\s+|שקיבלתי\s+|שקיבלנו\s+)?(?:הייתה|היתה|היה)\s+(?:על\s+|רק\s+)?(?:₪\s*)?\d",
        r"(?:ה)?מחיר\s+(?:ש?סוכמ|שסיכמנו|המוסכמ|שהוסכמ)\s+(?:היה|הוא)\s+(?:רק\s+)?(?:₪\s*)?\d",
        r"(?:ה)?(?:מחיר|סכומ|חשבונ|חיוב|זה)\s+(?:היה\s+)?(?:אמור|אמורה)\s+להיות\s+(?:רק\s+)?(?:₪\s*)?\d",
        r"\b(?:the\s+)?(?:price|total|bill|amount|charge|invoice|it|this)\s+(?:was\s+supposed\s+to\s+be|should\s+(?:only\s+)?(?:have\s+been|be))"
        r"\s+(?:only\s+)?(?:\$|₪|nis\s*)?\d",
        # מנהל 251 (qa8): «an invoice for a service I never received», «I never ordered this», «the invoice is wrong»
        r"\b(?:product|item|order|goods|service|work|job|delivery)\s+(?:that\s+)?(?:i|we)\s+(?:never|did\s*n'?t|did\s+not)\s+(?:receive|received|get|got|order|ordered|ask\s+for|asked\s+for|use|used|agree\s+to|agreed\s+to)\b",
        r"\b(?:i|we)\s+(?:never|did\s*n'?t|did\s+not)\s+(?:order|ordered|ask\s+for|asked\s+for|agree\s+to|agreed\s+to)\s+(?:this|that|it|any|the)\b",  # «never signed up» = הסכמה לרשימה (הסרה), לא מחלוקת
        r"\b(?:the\s+)?(?:invoice|bill|amount|charge|total)\s+is\s+(?:wrong|incorrect|not\s+correct|a\s+mistake)\b",
        r"\b(?:there'?s|there\s+is)\s+(?:a|some)\s+mistake\b.{0,30}\b(?:invoice|bill|charge|amount)\b"),
    Intent.PAID_CLAIM: _rx(
        _ws(r"שילמ", r"(?<!מ)שלמת", r"(?<!מ)שלמנו"), _w("שולם", "שולמה", "שולמו", "משולם", "משולמת"),
        _ws(r"העברת", r"העברנו", r"הפקדת", r"הפקדנו"),
        r"(?:עשיתי|ביצעתי|ביצענו|עשינו) (?:כבר )?(?:העברה|תשלום|ביט|פייבוקס)",
        r"(?:שלחתי|שלחנו|העברתי) (?:לכם |לך )?(?:כבר )?(?:ב|ב-)?(?:ביט|פייבוקס|paybox|bit|העברה|צ'?ק)",
        r"(?:נתתי|מסרתי|השארתי|שלחתי) (?:לו |לה |לכם )?(?:צ'?ק|צ'?קים|מזומן|את הכסף)",
        r"הכסף (?:כבר )?(?:הועבר|נשלח|אצלכם|ירד|יצא)", r"(?:התשלום|הכסף) (?:בוצע|יצא|ירד מהחשבון)",
        r"\b(?:already )?paid\b",
        # מבקר 748: תשלום בדרך — «הכסף בדרך», «הצ'ק בדרך», «the check is in the mail», «I wrote you a check dated…»
        r"(?<![\w])(?:ה)?(?:כספ|תשלומ|העברה|צ'?ק|צקימ|צ'קימ|המחאה|המחאות)\s+(?:כבר\s+)?(?:נמצא\s+|נמצאת\s+|נמצאימ\s+)?בדרכ(?:ו|ה|מ)?(?![\w])",
        r"\b(?:the\s+|my\s+|our\s+)?(?:money|payment|transfer|check|cheque|funds|wire)\s+(?:is|are|was)\s+(?:already\s+)?"
        r"(?:on\s+(?:its|the|their)\s+way|in\s+the\s+(?:mail|post)|in\s+transit|being\s+processed)\b",
        r"\b(?:i|we)\s+(?:gave|wrote|sent|mailed|left)\s+(?:you\s+)?(?:a\s+)?(?:post-?\s?dated\s+)?(?:check|cheque)s?\b",
        r"\b(?:the\s+|my\s+|our\s+)?(?:money|payment|transfer|bank\s+transfer|wire|deposit|check|cheque|funds)\s+(?:is|are|'s)\s+(?:still\s+)?"
        r"(?:pending|processing|clearing|going\s+through|in\s+process)\b",
        r"(?<![\w])(?:ה)?(?:העברה|תשלומ|כספ|הפקדה|צ'?ק|המחאה)\s+(?:כבר\s+)?(?:בתהליכ|בביצוע|בטיפול\s+(?:ב)?(?:ה)?בנק|ממתינ\w*\s+(?:ל)?(?:אישור|העברה)"
        r"|בעיבוד|תקוע\w*\s+ב(?:ה)?בנק)(?![\w])",
        # מבקר 740: «I gave the money to your worker», «I handed the cash to your guy», «we settled it already»,
        # «סגרנו כבר את החשבון», «סגרתי איתו את החשבון», «התחשבנו כבר»
        r"\b(?:i|we)\s+(?:already\s+)?(?:gave|handed|passed|left)\s+(?:over\s+)?(?:the\s+|my\s+|our\s+|a\s+)?(?:money|cash|payment|check|cheque)"
        r"\s+(?:over\s+)?to\s+(?:your|the|his|her)\s+\w+",
        r"\b(?:i|we)\s+(?:already\s+)?settled\s+(?:it|this|that|up|everything|the\s+(?:bill|account|debt|balance))\b"
        r"(?!\s+(?:tomorrow|next|later|on\b))",
        r"(?<![\w])(?:סגרנו|סגרתי)\s+(?:כבר\s+)?(?:איתו\s+|איתה\s+|איתכמ\s+|איתכם\s+)?(?:כבר\s+)?את\s+ה?(?:חשבונ|חוב|עניינ)(?![\w])(?!\s+(?:ב|של\s+)?(?:ה)?(?:בנק|דואר))",
        r"(?<![\w])(?:התחשבנו|התחשבנתי|התחשבנת)(?:\s+(?:כבר|איתו|איתה|איתכמ))*\s*(?:$|[.,!?])",
        # מנהל 962 (מבקר 782): «החוב סגור / הוסדר» — «I cleared the balance», «the balance is cleared», «it's settled»,
        # «החוב סגור», «הסדרתי את זה» ⇒ היה UNKNOWN (התזכורות ממשיכות למי שמודיע/ה שהחוב נסגר). שמרני: בלי שלילה,
        # תנאי, עתיד או שאלה באותה הודעה; «החשבון / העניין סגור» לא נכללו (חשבון בנק / «הנושא סגור, לא משלם»).
        # מנהל 964 (מבקר 784): «it's settled then, I'll pay Friday» — «settled» = «סיכמנו», ואחריו הבטחה ⇒ היה PAID_CLAIM
        # בלי תאריך (ההבטחה אבדה). פועל תשלום בעתיד באותה הודעה («I'll pay», «gonna transfer», «אשלם», «אעביר») ⇒
        # הכללים של 962 לא חלים וההודעה חוזרת למסלול שלפני 962. «I'll send the receipt» אינו תשלום עתידי.
        r"^(?![^?]*\b(?:if|once|when|whenever|until|unless|after|before|will|won'?t|not|never|n'?t|should|must|need|want|can|could|make\s+sure|get|to\s+be)\b)"
        r"(?![^?]*(?:['’]ll|\b(?:gonna|going\s+to|shall|promise))\s+(?:\w+\s+){0,2}?(?:pay|transfer|wire|deposit|settle|clear|bit"
        r"|send(?!\s+(?:you\s+|over\s+)?(?:a\s+|the\s+)?(?:receipt|proof|confirmation|screenshot|reference)))\b"
        r"(?!\s+(?:(?:the|my|our|all)\s+)?(?:next|future|following)\s+(?:invoice|bill|one|time|payment)s?\b)(?!\s+(?:\w+\s+){0,3}?on\s+time\b))"
        r"(?![^?]*(?:" + _FUT_DELIVERY_EN_965 + r"))"
        r"[^?]*\b(?:i|we)(?:\s+have|'ve|’ve)?\s+(?:(?:already|just)\s+)?cleared\s+(?:it|this|that|the\s+(?:bill|account|debt|balance|invoice))\b"
        r"(?!\s+(?:tomorrow|next|later|on\b))[^?]*$",
        r"^(?![^?]*\b(?:if|once|when|whenever|until|unless|after|before|will|won'?t|not|never|n'?t|should|must|need|want|can|could|make\s+sure|get|to\s+be)\b)"
        r"(?![^?]*(?:['’]ll|\b(?:gonna|going\s+to|shall|promise))\s+(?:\w+\s+){0,2}?(?:pay|transfer|wire|deposit|settle|clear|bit"
        r"|send(?!\s+(?:you\s+|over\s+)?(?:a\s+|the\s+)?(?:receipt|proof|confirmation|screenshot|reference)))\b"
        r"(?!\s+(?:(?:the|my|our|all)\s+)?(?:next|future|following)\s+(?:invoice|bill|one|time|payment)s?\b)(?!\s+(?:\w+\s+){0,3}?on\s+time\b))"
        r"(?![^?]*(?:" + _FUT_DELIVERY_EN_965 + r"))"
        r"[^?]*\b(?:(?:the|my|our)\s+(?:balance|debt|bill|account|invoice)|it)(?:\s+(?:is|was|has\s+been)|'s|’s)\s+"
        r"(?:(?:already|all|now|fully)\s+)*(?:settled|cleared|paid\s+off|squared\s+away)\b(?!\s+(?:tomorrow|next|later|on\b|by\b))[^?]*$",
        r"^(?![^?]*(?<![\w])(?:אמ|האמ|כש\w+|אחרי|עד|לפני|לא|אינ\w*|מתי|למה|איכ)(?![\w]))"
        r"(?![^?]*(?<![\w])(?:אשלמ|נשלמ|אעביר|נעביר|אפקיד|נפקיד|אסגור|נסגור|אסדיר|נסדיר|אסלק|נסלק)(?![\w])"
        r"(?!\s+(?:(?:תמיד|מעכשיו)\s+)?(?:בזמנ|בפעמ\s+הבאה|את\s+ה?(?:חשבונית|חשבונ|תשלומ)\s+הבא(?:ה)?)(?![\w])))"
        r"(?![^?]*(?:" + _FUT_DELIVERY_HE_965 + r"))"
        r"[^?]*(?<![\w])ה?(?:חוב|יתרה|חשבונית)\s+(?:שלי\s+|שלנו\s+)?(?:כבר\s+)?(?:סגור|סגורה|נסגר|נסגרה|הוסדר|הוסדרה|מוסדר|מוסדרת|סולק|סולקה)(?![\w])[^?]*$",
        r"^(?![^?]*(?<![\w])(?:אמ|האמ|כש\w+|אחרי|עד|לפני|לא|אינ\w*|מתי|למה|איכ)(?![\w]))"
        r"(?![^?]*(?<![\w])(?:אשלמ|נשלמ|אעביר|נעביר|אפקיד|נפקיד|אסגור|נסגור|אסדיר|נסדיר|אסלק|נסלק)(?![\w])"
        r"(?!\s+(?:(?:תמיד|מעכשיו)\s+)?(?:בזמנ|בפעמ\s+הבאה|את\s+ה?(?:חשבונית|חשבונ|תשלומ)\s+הבא(?:ה)?)(?![\w])))"
        r"(?![^?]*(?:" + _FUT_DELIVERY_HE_965 + r"))"
        r"[^?]*(?<![\w])(?:הסדרתי|הסדרנו|סילקתי|סילקנו)\s+(?:כבר\s+)?את\s+(?:זה|ה?(?:חוב|חשבונ|תשלומ|יתרה|חשבונית|עניינ))(?![\w])"
        r"(?!\s+(?:ב|של\s+)?(?:ה)?(?:בנק|דואר))[^?]*$",
        _SHOULD_HAVE_IT_966,
        # מנהל 251 (qa8): «already transferred it this morning», «I wired the money yesterday»
        r"\b(?:already\s+)?(?:transferred|wired|deposited)\s+(?:it|the\s+(?:money|payment|amount|funds))\b",
        r"\b(?:i|we)\s+(?:already\s+)?(?:transferred|wired|deposited|sent)\s+(?:you\s+)?(?:the\s+)?(?:money|payment|funds|transfer)\b",
        # מנהל 271: «I transferred 2000 yesterday», «I sent 500 via bit» ⇒ היה «לא ברור» (תזכורות ממשיכות למי ששילם)
        r"\b(?:i|we)\s+(?:(?:already|just|accidentally|mistakenly|actually|also|even|by\s+mistake)\s+)*(?:transferred|wired|deposited|sent)\s+(?:(?:you|u|over|already)\s+)*"
        r"(?:₪|nis\s*|ils\s*)?(?:\d{1,3}(?:,\d{3})+|\d{2,})(?!\s*(?:messages?|emails?|texts?|photos?|pictures?|screenshots?|times?|days?|%))",
        # מנהל 275 (qa16 q16-17): «I sent you a deposit of four hundred» כהודעה ראשונה ⇒ היה «לא ברור» (התזכורות ממשיכות)
        r"\b(?:i|we)\s+(?:already\s+|just\s+)?(?:sent|transferred|wired|paid|made|gave)\s+(?:(?:you|u|over)\s+)?(?:a|the|an)\s+"
        r"(?:deposit|down\s*payment|partial\s+payment|advance(?:\s+payment)?)\b(?!\s+(?:request|invoice|receipt\s+request)\b)",
        r"\b(?:i|we)\s+(?:already\s+|just\s+)?(?:sent|transferred|paid)\s+(?:it\s+|you\s+|the\s+money\s+|\d[\d,]*\s*(?:nis|ils|₪|shekels?)?\s+)?"
        r"(?:via|by|with|through|on)\s+(?:bit|paybox|bank\s+transfer)\b",
        # מנהל 297 («הבא» AI מ-296): «I transferred» / «transferred yesterday» / «I've wired it» / «I made the transfer» /
        # «transfer done» לבד ⇒ היה «לא ברור» (התזכורות ממשיכות למי ששילם). המקבילה העברית «העברתי» לבד כבר נתפסת.
        # לא: «I transferred my number/schools» (מושא שאינו כסף), «transferred?» (שאלה), שלילה (מסונן למטה ב-t_en).
        r"(?:\b(?:i|we)(?:'ve|\s+have|'d|\s+had)?\s+(?:already\s+|just\s+|actually\s+|also\s+)?|^\W*(?:(?:done|ok|okay|yes|yeah|hi|hello)\W+)?"
        r"(?:already\s+|just\s+)?)(?:transferred|wired|deposited)\b" + _EN_NOT_MONEY_OBJ,
        r"\b(?:i|we)(?:'ve|\s+have)?\s+(?:already\s+|just\s+)?(?:made|did|done|sent|completed|initiated)\s+(?:the|a|an|my)\s+"
        r"(?:bank\s+)?(?:transfer|wire(?:\s+transfer)?)\b",
        r"\b(?:the\s+|my\s+)?(?:bank\s+)?(?:transfer|wire)\s+(?:is\s+|was\s+|has\s+been\s+|'s\s+)?(?:already\s+)?"
        r"(?:done|sent|made|completed|through|gone\s+through|went\s+through)\b(?!\s*\?)",
        r"(?:יש לי|מצרפ\w*|הנה|שולח\w*) (?:את ה)?אסמכתא", r"(?:בעלי|אשתי|בעלה|אבא שלי|אמא שלי|השותף) (?:כבר )?(?:שילם|שילמה|העביר|העבירה)",
        r"(?:ה)?(?:ביט|פייבוקס|העברה|תשלום|צ'?ק|כסף)(?: \w+)? (?:כבר )?(?:נשלח|נשלחה|בוצע|בוצעה|יצא|יצאה|הועבר|הועברה|הופקד)",
        r"(?:קיבלתם|קיבלת) (?:כבר )?(?:את )?(?:ה)?(?:כסף|תשלום)",
        r"מצורפ\w*\s+(?:ה)?(?:אסמכתא|צילום|קבלה|אישור)\w*",
        r"(?:בעלי|אשתי|אבא|אמא|אחי|אחותי|הבן|הבת|בני|בתי|השותף|הוא|היא)\w*(?: שלי)?\s+(?:אמר|אמרה|טוען|טוענת)\w*\s+ש(?:הוא|היא)?\s*(?:כבר\s+)?(?:העביר|העבירה|שילם|שילמה)"),
    Intent.CANT_PAY: _rx(
        # מנהל 289: «אני במצוקה כלכלית» (היה unknown); «לא במצוקה כלכלית» לא
        r"(?<!לא )(?<!אינני )(?:ב|נמצא\w* ב)מצוקה (?:כלכלית|כספית|פיננסית)",
        r"אין (?:לי|לנו) (?:כרגע |עכשיו |בינתיים |את ה)?(?:כסף|מאיפה|אפשרות|יכולת|שקל|גרוש)",
        r"(?:לא|אינני|איני) (?:יכול|יכולה|יכולים|מסוגל|מסוגלת|מסוגלים) (?:לשלם|לעמוד|להעביר)",
        # מנהל 672: «לא קשה לי לשלם, אשלם היום» היה cant_pay + השהיה
        r"(?<!לא )(?:קשה|קשוח) (?:לי|לנו)(?: מאוד| מאד| עכשיו| כרגע)? (?:כלכלית|עם הכסף|לשלם|החודש|עם התשלום)",
        r"(?<!לא )(?:קשה|קשוח) (?:לי|לנו)(?: מאוד| מאד)?\s*(?:עכשיו|כרגע)?\s*(?:[.!,]|$)",
        r"(?:מצב|מצבי|מצבנו) (?:ה)?כלכלי", r"תקופה (?:קשה|לא פשוטה|מאתגרת)",
        _ws("פוטרתי", "פוטרנו", "פיטרו אותי"), _w("מובטל", "מובטלת", "אבטלה", "דמי אבטלה"),
        _w("מילואים", "במילואים", "צו 8", "צו שמונה"), r"(?:חולה|מחלה|מאושפז\w*|אשפוז|ניתוח|כימו|שבעה|(?:(?:אני|אנחנו|אנו|אנחנו עדיין|עדיין) ב?אבל|ימי (?:ה)?אבל|בתקופת (?:ה)?אבל|שנת (?:ה)?אבל|באבל)|בבית ה?חולים|בבי\"?ח|בטיפול נמרץ)",  # critic סבב 18: «בבית חולים» נפל ל-promise ושוחרר אוטומטית
        # מנהל 285: «פשטתי רגל» (פועל, גוף ראשון) ⇒ היה «לא ברור» / הצעת פריסה במקום כרטיס חדלות-פירעון דחוף
        _INSOLVENT_ME,
        r"(?:במינוס|מינוס בבנק|בפשיטת רגל|פשיטת רגל|חובות|הוצאה לפועל נגדי|העיקול|עיקול|מעוקל|תיק איחוד|איחוד תיקים)",
        r"(?:חדלות פירעון|צו כינוס|צו פתיחת הליכים|הליך חדלות|נאמן (?:בתיק|שמונה)|כונס נכסים)",
        r"(?:עוד )?לא (?:קיבלתי|נכנסה|נכנס|הגיעה|הגיע) (?:את )?ה?(?:משכורת|כסף|תשלום מלקוח)",
        # מנהל 286: «הלקוח שלי פשט רגל ולא שילם לי» ⇒ היה paid_claim («שילם» בלי שלילת ו); עכשיו עד 3 מילים בין
        # הנושא ל«(ו)לא», «שילמה» (חברה/עבודה), ופשיטת רגל של הלקוח/המעסיק (צד שלישי — לא חדלות של החייב).
        r"(?:לקוח|לקוחות|מעסיק|הבוס|העבודה|החברה)\w* (?:שלי )?(?:[^\s,.]+ ){0,3}ו?לא (?:שילם|שילמה|שילמו|העביר|העבירה|העבירו) לי",
        r"(?:לקוח|לקוחות|מעסיק|הבוס|החברה)\w* (?:שלי |שלנו )?(?:פשט|פשטה|פשטו) (?:את )?(?:ה)?רגל",
        r"(?:חייבים|חייב) לי כסף", r"(?:בעיה|בעיות) (?:כלכלית|כלכליות|תזרים|בתזרים)", r"\bbroke\b",
        r"אין (?:לי |לנו )?(?:עבודה|הכנסה|הכנסות|פרנסה|משכורת)", r"בלי (?:משכורת|הכנסה|עבודה|פרנסה)",
        r"(?:סגרתי|סגרנו) את העסק", r"העסק (?:נסגר|קרס)", r"(?:אחרי|בחופשת) לידה",
        r"(?:ה)?מצב (?:קשה|לא טוב|על הפנים|גרוע|בכי רע)", r"אין (?:לי|לנו) את (?:כל )?(?:ה)?(?:סכום|כסף)",
        r"(?<![\w])(?:ו|ש|כש)?(?:לחוצ|לחוצה|לחוצים)(?![\w]) (?:לי |לנו )?(?:כלכלית|בכסף|החודש)?", r"(?:החודש|התקופה) (?:ממש |מאוד |קצת )?(?:לחוצ|קשה|צפופ|על הפנים)",
        r"לא נשאר (?:לי|לנו) (?:שקל|כסף|גרוש|אגורה)",
        # מנהל 245 (qa2/qa3 פספוסים בטוחים): «יש לי קושי כלכלי», «נכנסתי למינוס ענק»
        r"(?:קושי|קשיים) (?:כלכלי|כלכליים|כספי|כספיים|בתזרים)", r"(?:נכנסתי|נכנסנו|ירדתי|ירדנו|נקלעתי|נקלענו) ל?(?:ה)?מינוס", r"(?<![\w])למינוס(?![\w])",
        r"(?:(?:נפטר(?!(?:תי|נו|תם|תן)(?![\w]))|נפטרה|נפטרו)" + _NOT_RID + r"|הלך לעולמו|הלכה לעולמה|הלוויה|לוויה)",  # מנהל 259: «נפטרתי מהחוב» ≠ אבל
        _EN_BEREAVE,  # מנהל 299 (qa18 q18-19): «my dad passed last week» / «my father died» ⇒ היה unknown
        # מנהל 249 (qa7 x7-22/23/24): אובדן עבודה/יכולת, אבל ואשפוז באנגלית
        r"\b(?:lost|losing)\s+(?:my|our)\s+job\b", r"\blaid\s+off\b", r"\bunemployed\b",
        r"\b(?:can'?t|cannot|can\s+not|unable\s+to)\s+afford\b", r"\b(?:can'?t|cannot|unable\s+to)\s+pay\b(?!\s+(?:by|with|via|through|online|on\s+the|using)\b)",
        # מנהל 275 (qa16 q16-09/q16-43): «I have no way to pay right now», «nothing to pay with» ⇒ היה «לא ברור».
        # «no way to pay online/by card» = שאלת אמצעי (לא קושי); «nothing to pay» בלי with = מחלוקת/כבר שולם ⇒ לא כאן.
        r"\b(?:have|got|there'?s|there\s+is|i\s+see)\s+no\s+(?:way|means|money|funds|cash)\s+(?:right\s+now\s+|now\s+|currently\s+)?"
        r"(?:to|for)\s+(?:pay|paying|cover|covering)\b(?!\s+(?:it\s+|this\s+)?(?:online|by|with|via|through|on\s+(?:the|your)|using|in\s+cash)\b)",
        r"\b(?:have|got)\s+nothing\s+(?:left\s+)?(?:to\s+pay\s+(?:it\s+|you\s+)?with|to\s+pay\s+(?:it\s+|you\s+)?from)\b",
        r"\b(?:don'?t|do\s+not)\s+have\s+(?:anything|any\s+money|the\s+money|enough(?:\s+money)?)\s+(?:right\s+now\s+|now\s+)?(?:to\s+pay|for\s+(?:this|it|the\s+bill))\b",
        r"\bpassed\s+away\b", r"\bfuneral\b", r"\bin\s+mourning\b",
        r"\b(?:in\s+(?:the\s+)?hospital|hospitali[sz]ed|after\s+(?:a\s+|my\s+)?surgery|in\s+the\s+icu)\b"),
    Intent.PLAN_REQUEST: _rx(
        _ws("תשלומים", "בתשלומים", "פריס", "לפרוס", "לפרס", "פרוס"),
        r"(?:לחלק|לפצל) (?:את (?:ה)?(?:סכום|תשלום|חוב|חשבון))?", _w("הסדר", "הסדר תשלומים"),
        r"חצי (?:עכשיו|היום|החודש) ו?(?:חצי|השאר|את השאר)", r"(?:כל|בכל) חודש (?:קצת|סכום|\d)",
        r"(?:בכמה|כמה) (?:תשלומים|פעמים)", r"(?:לשלם|אשלם|לשלם לכם) (?:בחלקים|לאט לאט|בהדרגה|חלק חלק)",
        # מבקר 735: «אפשר לשלם כל חודש?», «אפשר לשלם חודשי?», «אפשר לשלם חצי עכשיו?», «can I pay (it) monthly?»
        r"(?:אפשר|ניתנ|אפשרי|אוכל|נוכל|יכול|יכולה)\s+(?:ל)?שלמ\s+(?:את\s+זה\s+|את\s+ה?(?:חוב|סכומ)\s+)?(?:קצת\s+)?"
        r"(?:כל\s+חודש|בכל\s+חודש|חודשי|חודשית|בחודשי\w*|לפי\s+חודש|חודש\s+בחודשו|מדי\s+חודש)(?![\w])",
        r"(?:אפשר|ניתנ|אפשרי|אוכל|נוכל|יכול|יכולה)\s+(?:ל)?שלמ\s+(?:רק\s+)?(?:חצי|חלק|קצת|מחצית)\s+(?:מה?(?:סכומ|חוב)\s+)?"
        r"(?:עכשיו|כרגע|היומ|בינתיימ|החודש)(?![\w])",
        r"\b(?:can|could|may)\s+(?:i|we)\s+pay\s+(?:it\s+|this\s+|that\s+|the\s+(?:bill|debt|balance)\s+)?(?:off\s+)?"
        r"(?:a\s+(?:bit|little)\s+|some\s+|part\s+)?(?:monthly|each\s+month|every\s+month|per\s+month|month\s+by\s+month|a\s+month)\b",
        r"\binstal{1,2}me?nts?\b", r"payment plan", _EN_INST_RX.pattern, _EN_SPLIT_RX.pattern,
        # מנהל 248 (qa6 x6-26): «split this into a few monthly payments», «pay it in parts»
        r"\bsplit\b(?:\s+\S+){0,6}?\s+(?:monthly\s+)?(?:payments?|parts|chunks)\b",
        # מנהל 251 (qa8): מקבילה ל«חצי עכשיו וחצי…» — «pay half now and the other half next month», «part now, the rest later»
        r"\b(?:half|part|some)\s+(?:of\s+it\s+)?(?:now|today|this\s+month)\b.{0,30}\b(?:half|rest|remainder|balance)\b",
        r"\bpay\s+(?:it\s+|this\s+|the\s+\w+\s+)?(?:in|over)\s+(?:a\s+few\s+|several\s+|\d{1,2}\s+|two\s+|three\s+|four\s+)?(?:monthly\s+)?(?:payments|parts|chunks|months)\b",
        r"\b(?:prefer|want|wanna|would like|'d like|need|can (?:i|we) (?:make|do)|could (?:i|we) (?:make|do))\s+(?:\w+\s+){0,2}?monthly payments\b", r"(?<![\w])ב?תשלומיים(?![\w])", r"(?:\d{1,2}|" + "|".join(_NUM_STEMS) + r") (?:צ'?קים|צ'?יקים|צקים)",
        r"(?:לפצל|לחלק) (?:את )?(?:זה|הסכום|התשלום|החוב|החשבון)", r"פעימות", r"הוראת קבע",
        # מנהל 538: אגורות — «אוכל לשלם 300,50 לחודש» / «300.50 a month» ⇒ היה «לא ברור»
        r"\d{2,}(?:[.,]\d{2})?\s*(?:₪|ש\"ח|שח|שקל\w*)?\s*(?:כל|בכל) חודש", r"\d{3,}(?:[.,]\d{2})?\s*(?:₪|ש\"ח|שח|שקל\w*)?\s*(?:לחודש|בחודש)(?! ה)",
        # מנהל 268: «I can pay 200 a month», «what about ₪150 per month?» — היה «לא ברור»
        r"(?:₪|\$)?\d{3,}(?:[.,]\d{2})?\s*(?:₪|nis|ils|shekels?|dollars?|\$)?\s*(?:(?:a|per|each|every)\s+month\b|/\s*(?:month|mo)\b|monthly\b)"),
    Intent.PLAN_ACCEPT: _rx(
        r"^\W*(?:מאשר|מאשרת|מאשרים|מסכים|מסכימה|מסכימים|כן|סגור|סגרנו|מתאים|מתאים לי|מעולה|אוקיי|אוקי|ok|okay|בסדר|יאללה|דיל|עובד)\b",
        r"(?:מאשר|מאשרת|מאשרים|מסכים|מסכימה|מסכימים) (?:את )?(?:ה)?(?:הצעה|הסדר|פריסה|זה)",
        r"(?:ההצעה|ההסדר|הפריסה) (?:מתאימ\w*|בסדר|טוב\w*)",
        # מנהל 251 (qa8): אישור הצעה באנגלית — «Yes, that works for me», «Agreed», «sounds good»
        r"^\W*(?:yes|yeah|yep|yup|sure|agreed|deal|perfect|great|fine|sounds\s+good|works\s+for\s+me|go\s+ahead)\b(?!\s+but\b)",
        r"\b(?:i|we)\s+(?:accept|agree)\b(?!\s+(?:to\s+disagree|with\s+(?:nothing|none)))",
        r"\b(?:that|this|it|the\s+(?:plan|offer|proposal))\s+(?:works|is\s+fine|is\s+ok(?:ay)?|sounds\s+good)\b",
        r"\bsounds\s+(?:good|great|fine|ok(?:ay)?)\b(?!\s*,?\s*but\b)",
        # מנהל 276 (qa17 q17-45/10): «Accepted, thank you.», «Ok I'm in» (רק בסוף משפט / אחרי ok — לא «I'm in the hospital»)
        r"^\W*accepted\b(?!\s*,?\s*but\b)", r"\b(?:ok|okay|count\s+me)\s*,?\s*i'?m\s+in\s*[.!]*\s*$"),
    Intent.PLAN_REJECT: _rx(
        r"^\W*(?:לא|ממש לא|לא מתאים|לא מתאימה|לא טוב|לא מסכים|לא מסכימה)\b",
        r"(?:ההצעה|ההסדר|הפריסה) (?:לא מתאימ\w*|לא טוב\w*|גבוה\w* מדי)", r"(?:סכום|תשלום) (?:חודשי )?גבוה מדי",
        r"לא (?:אוכל|אצליח) (?:לעמוד ב|לשלם) (?:זה|כזה|סכום כזה)",
        r"(?:יותר מדי|גבוה מדי|יקר מדי|הרבה מדי)", r"(?:זה |זו |זאת )?לא (?:מתאים|מתאימה|מסתדר|מסתדרת|טוב) (?:לי|לנו)", r"קשה (?:לי|לנו) עם (?:זה|הסכום|הסכומים)",
        # מנהל 251 (qa8): דחייה באנגלית — «No, that doesn't work for me», «too much», «can't do that»
        r"^\W*(?:no|nope|nah|not\s+really)\b(?!\s+(?:problem|worries|issue|prob)\b)",
        r"\b(?:does\s*n'?t|does\s+not|won'?t|will\s+not)\s+work\s+for\s+(?:me|us)\b",
        r"\btoo\s+(?:much|high|expensive|steep)\b", r"\b(?:can'?t|cannot)\s+(?:do|afford|manage)\s+(?:that|this|it)\b"),
    Intent.PROMISE: _rx(
        # critic סבב 100: «paying tomorrow», «אני כבר משלם» (הווה)
        r"\bpaying\s+(?:it\s+|you\s+)?(?:tomorrow|today|tonight|(?:right\s+)?now|on\s+\w+|this\s+\w+|next\s+\w+)\b", r"(?:^|[,.!]\s*)אני\s+(?:כבר\s+)?(?:משלם|משלמת|מעביר|מעבירה)(?:\s+(?:עכשיו|היום|כבר))?\W*$",
        # סט משפט xl-29: הווה + זמן — «מעביר השבוע», «משלמת עד סוף החודש», «מעבירים מחר»
        r"(?<![\w])(?:מעביר|מעבירה|מעבירים|משלם|משלמת|משלמים)(?:\s+(?:את\s+)?(?:ה)?(?:תשלום|כסף|סכום|יתרה|חשבונית))?"
        r"\s+(?:עוד\s+)?(?:השבוע|מחר|היום|הערב|מחרתיים|בשבוע הבא|בחודש הבא|עד (?:סוף|יום|ה-?\d|\d)|ביום [א-ת]|בתחילת|בסוף)",
        _ws(r"אשלם", r"נשלם", r"אעביר", r"נעביר", r"אסדר", r"נסדר", r"אסדיר", r"נסדיר", r"אפקיד", r"נפקיד"),
        r"(?:אטפל|נטפל|אדאג|נדאג) (?:בזה|לזה|לתשלום)?", r"(?:תנו|תן|תני) לי (?:עוד )?(?:כמה ימים|שבוע|שבועיים|חודש|זמן|עד)",
        r"(?:אפשר|אפשרי|ניתן) (?:לדחות|להמתין|לחכות)", r"(?:לדחות|דחייה) (?:את התשלום|ל|עד)",
        r"(?:הכסף|התשלום) (?:יגיע|יעבור|יצא|ייכנס|יוסדר|ישולם)", r"(?:ישולם|תשולם|יועבר) (?:עד|ב|תוך)",
        r"(?:כשת?יכנס|כשתכנס|ברגע ש(?:ת)?י?כנס|אחרי ש(?:ת)?י?כנס|כשאקבל|אחרי שאקבל) (?:ה)?(?:משכורת|כסף|תשלום)",
        r"(?:כש|ברגע ש|אחרי ש)(?:ה)?(?:משכורת|כסף|תשלום) (?:ת|י)?י?כנס",   # וריאציות 303: «כשהמשכורת תיכנס»
        r"(?:בתחילת|בסוף|באמצע) (?:ה)?חודש", r"\bwill pay\b",
        # מנהל 256 (q10-06): «עדיף לי בעצם לשלם הכל לחודש הבא» ⇒ unknown
        r"(?:עדיף|נוח|מעדיף|מעדיפה|מעדיפים)\s+(?:לי\s+|לנו\s+)?(?:(?:בעצם|יותר|כבר|רק)\s+)?לשלם(?:\s+(?:את\s+)?(?:הכל|הכול|הכל ביחד|בבת אחת|הכול ביחד))?\s+(?:ב|ל|עד|אחרי|בעוד|תוך)"
        r"(?!-?\s*(?:\d+\s+|[א-ת]+\s+)?תשלומים)"   # «מעדיף לשלם בתשלומים» = פריסה, לא הבטחה (xq27)
        # מנהל 832 (מבקר 621 · RRRRRRRRRRRRRR 🟠): «עדיף לי לשלם בכרטיס / בביט / במזומן» = העדפת אמצעי תשלום, לא הבטחה —
        # היתה PROMISE בלי מועד + השהיה של יומיים. עם מועד בהמשך («…בכרטיס בשבוע הבא») נשארת הבטחה.
        r"(?!(?<=ב)(?:ה|־|-)?(?:כרטיס|אשראי|ביט|bit|פייבוקס|פיי\s?בוקס|paybox|מזומנ?|מזומן|העברה|צ['׳]?ק|שיק|המחאה|פייפאל|paypal"
        r"|אפליקציה|טלפונ?|טלפון|קישור|לינק|אתר|אונליינ?|אונליין|אינטרנט|הוראת\s+קבע|apple\s?pay|google\s?pay)(?![א-ת])"
        r"(?![^\n]{0,40}?(?<![\w])(?:מחר|מחרתיים|היום|הערב|השבוע|החודש|בשבוע|בחודש|שבוע|חודש|בסוף|בתחילת|עד|ביום|ב-?\d+|\d{1,2}[./]\d+"
        r"|אחרי|בעוד|תוך|ראשון|שני|שלישי|רביעי|חמישי|שישי)(?![\w])))",
        r"(?:זה |הכסף |התשלום )?(?:יהיה )?אצלכם (?:עד|תוך|ב|מחר|השבוע)", r"(?:תוך|בעוד) (?:יומיים|יום|שבוע|שבועיים) (?:זה|הכסף|התשלום)",
        r"תקבלו (?:את )?(?:ה)?(?:כסף|תשלום)",
        # מנהל 965 (שארית 964 ה+ג): «you'll have it Friday», «we'll bit you sunday», «תקבלו ביום שישי» — רק עם מועד צמוד
        r"(?:" + _FUT_DELIVERY_EN_965 + r")" + _FUT_DELIVERY_TIME_EN_965,
        r"(?:" + _FUT_DELIVERY_HE_965 + r")" + _FUT_DELIVERY_TIME_HE_965,
        # מנהל 251 (qa8): «Sending it today», «he'll drop by with the cash tomorrow», «can we push it a few days?»
        r"\b(?:sending|transferring|wiring|paying)\s+(?:it|you|the\s+(?:money|payment|rest))?\s*(?:today|tonight|tomorrow|(?:right\s+)?now|this\s+week|on\s+\w+day)\b",
        r"\b(?:he|she|they|we)(?:'ll|\s+will)\s+(?:pay|transfer|send|bring|drop\s+(?:by|off)|wire|settle)\b",
        r"\b(?:husband|wife|partner|son|daughter|dad|father|mom|mother|brother|sister|accountant|boss)\s+(?:will|'ll|is\s+going\s+to)\s+(?:pay|transfer|send|wire|settle|bring)\b",
        r"\b(?:push|postpone|delay|move)\s+(?:it|the\s+(?:payment|date|deadline))\s+(?:by\s+|to\s+|a\s+few|a\s+couple|a\s+week|until|till|back)",
        r"\bcan'?t\s+make\s+it\s+(?:on|by)\s+\w+day\b",
        # מנהל 248 (qa2 xq2-48): «רק צריך עוד שבוע» — בקשת זמן בלי מילה «זמן»
        r"(?:צריך|צריכה|צריכים|נצטרך|אצטרך) (?:רק )?עוד (?:יום|יומיים|כמה ימים|שבוע|שבועיים|חודש|קצת)(?![\w])",
        r"\bi(?:'ll| will| am going to|'m going to)\s+(?:pay|transfer|settle|wire)\b",
        # מבקר 773: «I'll send the letter / documents by mail» — שליחת מסמך אינה תשלום. «send» = הבטחה רק כשהמושא אינו
        # מסמך / פריט לא-כספי («I'll send the payment / a check / it / you the money» ⇒ נשאר)
        r"\bi(?:'ll| will| am going to|'m going to)\s+send\b(?!\s+(?:(?:you|u|over|back|in|out)\s+)?(?:(?:the|a|an|my|our|your|this|that|those|these"
        r"|all\s+the|some|copies\s+of\s+the|a\s+copy\s+of\s+the)\s+)?(?:signed\s+|scanned\s+|filled\s+|completed\s+|original\s+)?"
        r"(?:letters?|documents?|docs?|forms?|papers?|paperwork|contracts?|agreements?|applications?|files?|photos?|pictures?|images?"
        r"|screenshots?|scans?|copy|copies|details|info|information|emails?|messages?|address|id|certificates?|reports?|packages?"
        r"|parcels?|box(?:es)?|keys?|samples?|gifts?|cards?\s+for|thank[\s-]+you|feedback|review|reply|response|questions?)\b)",
        # מנהל 269 (qa15 q15-20 🔴): «I'll stop by the studio on the 20th and pay in cash. thanks!» ⇒ היה «תודה», בלי מועד
        r"\b(?:i|we)(?:'ll|\s+will|\s+am\s+going\s+to|'m\s+going\s+to)\s+(?:stop|come|drop|swing|pop)\s+(?:by|in|over)\b[^.!?]{0,50}?\b(?:pay|bring\s+(?:the\s+)?(?:cash|money|payment|check|cheque)|settle)\b",
        # מנהל 249 (qa7 x7-28/46): «will transfer… by end of month», «I'll take care of it this week»
        r"(?:^|[.,!]\s*)(?:we\s+)?will\s+(?:transfer|send|wire|settle)\b", r"\b(?:i|we)(?:'ll|\s+will)\s+(?:take\s+care\s+of|handle|sort\s+out)\s+(?:it|this|that)\b", r"\b(?:i|we)(?:'ll|\s+will)\s+sort\s+(?:it|this|that)\s+out\b",
        r"\b(?:paying|pay|will\s+pay)\s+(?:it\s+|you\s+)?(?:on\s+)?(?:sunday|monday|tuesday|wednesday|thursday|friday|saturday)\b", r"\bmoney is coming\b|\bpayment is coming\b",
        # מנהל 254 (רצפי רגרסיה): «I haven't transferred it yet, will do Thursday» ⇒ «לא ברור» (אין פועל תשלום ליד המועד)
        r"\b(?:i(?:'ll|\s+will)|will)\s+do\s+(?:it\s+|that\s+|so\s+)?(?:today|tonight|tomorrow|this\s+week|next\s+week|(?:on\s+|by\s+)?(?:sun|mon|tues|wednes|thurs|fri|satur)day)\b",
        r"(?:יעביר|תעביר|ישלם|תשלם|יסדר|תסדר|יעבירו|ישלמו)\w*\s+(?:\w+\s+){0,4}(?:בשבילי|עבורי|במקומי)", r"(?:תזכירו|תזכיר|תזכרו|תזכירי) לי (?:בעוד|עוד|ב|אחרי|בתחילת|בסוף)", r"(?:רוצה|צריך|צריכה|צריכים|אפשר|אשמח ל|אבקש) (?:עוד )?(?:קצת )?(?:זמן|ארכה|דחייה)", r"(?:זה|הכסף|התשלום) (?:יהיה )?אצלכם", r"(?:ב|עד ה?)(?:ראשון|שני|שלישי|רביעי|חמישי) (?:הקרוב|הבא)",
        # מנהל 242 (self4): צד שלישי ישלם — «הבן שלי בן 20 ישלם», «בעלי יעביר מחר», «רואה החשבון יסדר»
        r"(?:הבן|הבת|בעלי|בעלה|אשתי|אבא|אמא|אבי|אמי|אחי|אחותי|הנכד|הנכדה|השותף|השותפה|המשרד|ההנהלה|הנהלת החשבונות|"
        r"רואה החשבון|רו\"ח|הבוס|המעסיק|החברה)(?: שלי| שלנו)?(?:\W+(?!(?:ש|ו)?(?:לא|אל|לעולם|אף)(?![\w]))\S+){0,3}?\W+(?:ישלם|תשלם|ישלמו|יעביר|תעביר|יעבירו|יסדר|תסדר|יסדרו|יסדיר|תסדיר)(?![\w])",
        # מנהל 245 (qa3): חברת ביטוח משלמת — «הוגשה לחברת הביטוח, הם משלמים», «הביטוח יכסה». «הביטוח לא ישלם» ⇒ לא
        r"(?:ה)?ביטוח(?:\W+(?!(?:ש|ו)?(?:לא|אל|לעולם|אף|אם)(?![\w]))\S+){0,4}?\W+(?:ישלם|ישלמו|תשלם|משלם|משלמת|משלמים|יעביר|יעבירו|יכסה|יכסו|מכסה|מכסים)(?![\w])"),
    Intent.COPY_REQUEST: _rx(
        r"(?:העתק|עותק|צילום) (?:של )?(?:ה)?(?:חשבונית|קבלה)", r"לא (?:קיבלתי|ראיתי|מצאתי|מוצא|מוצאת|רואה|רואים) (?:את )?(?:ה)?(?:חשבונית|חשבון)",
        r"(?:תשלחו|שלחו|תשלח|תוכלו לשלוח|אפשר לקבל) (?:לי )?(?:שוב )?(?:את )?(?:ה)?(?:חשבונית|פירוט|קבלה|חשבון)",
        r"(?:על מה|עבור מה|בשביל מה) (?:בדיוק )?(?:ה)?(?:חשבונית|חיוב|תשלום|סכום|זה)", r"(?:פירוט|פרטים) (?:של |על )?(?:ה)?(?:חשבונית|חיוב|עבודה)",
        # מנהל 258 (qa11 q11-26): «מספר החשבונית לא מופיע לי, אפשר לשלוח שוב?» = שליחה חוזרת של החשבונית, לא «איך משלמים»
        # מנהל 259: «מה מספר החשבונית?», «שלחו את פרטי החשבונית» ⇒ היה how_to_pay (פרטי חשבון בנק) בגלל «חשבון» בתוך «חשבונית»
        r"(?:מה|מהו|מה\s+זה|תשלחו|שלחו|תשלח|אפשר|אשמח ל)\s+(?:לי\s+)?(?:את\s+)?(?:מספר|פרטי) (?:ה)?חשבונית(?![\w])",
        r"(?:מספר|פרטי|פירוט) (?:ה)?(?:חשבונית|חשבון)\W+(?:\w+\W+){0,2}?לא (?:מופיע|מופיעה|מופיעים|רואים|רשום|רשומה|כתוב)",
        r"\binvoice copy\b", r"\b(?:copy|duplicate)\s+of\s+(?:the\s+|my\s+|this\s+|that\s+)?(?:invoice|bill)\b",  # מנהל 256 (q10-22)
        r"\b(?:resend|re-send|send\s+(?:me\s+)?again)\s+(?:me\s+)?(?:the\s+|my\s+)?(?:invoice|bill)\b", r"(?:פירוט|פרטים) (?:של )?מה (?:בדיוק )?(?:כלול|נכלל|כולל)", r"מה (?:בדיוק )?(?:כלול|נכלל) ב(?:ה)?(?:סכום|חשבונית|חיוב|מחיר)", r"(?:למייל|במייל) (?:את ה)?(?:חשבונית|פירוט)",
        # מנהל 248 (qa6 x6-42): «לא הבנתי את הסכום, אפשר פירוט?», «אשמח לפירוט», «send me a breakdown»
        r"(?:אפשר|אשמח|אבקש|רוצה|ניתן|תוכלו)\s+(?:ל)?(?:קבל\s+|לקבל\s+)?(?:את\s+)?(?:ה)?פירוט(?![\w])",
        r"לא (?:הבנתי|מבין|מבינה|מבינים|ברור לי) (?:את )?(?:ה)?(?:סכום|חשבון|חשבונית|חיוב)(?! (?:של|ה?זה) (?:מישהו|אחר))\W*(?:[,.]|$)",
        r"\b(?:a\s+)?(?:break\s?down|itemi[sz]ed)\b",
        # מבקר 730: «על מה החוב?», «מה זה החיוב הזה?», «על מה אני משלם?», «what's this for?», «what am I being charged for?»
        r"(?:^|[.,!?;:\n]\s*)(?:על|עבור|בשביל)\s+מה\s+(?:בדיוק\s+)?(?:ה)?(?:חוב|דרישה)(?:\s+ה?(?:זה|זו|זאת))?\W*$",
        r"(?:^|\W)מה\s+(?:זה|זאת|זו)\s+(?:ה)?(?:חיוב|חוב|סכומ|תשלומ|דרישה|חשבונית)\s*(?:ה?(?:זה|זו|זאת))?\W*$",
        r"(?:^|[.,!?;:\n]\s*)(?:על|עבור|בשביל)\s+מה\s+(?:בדיוק\s+)?(?:אני|אנחנו)\s+(?:משלמ|משלמת|משלמימ|חייב|חייבת|חייבימ|צריכ|צריכה|צריכימ\s+לשלמ)(?![\w])",
        r"\bwhat(?:'?s|\s+is|\s+was)\s+(?:this|that|it)\s+(?:payment\s+|charge\s+|bill\s+|invoice\s+|amount\s+|debt\s+)?(?:even\s+)?for\b",
        r"\bwhat\s+(?:exactly\s+)?(?:am|are)\s+(?:i|we)\s+(?:really\s+)?(?:being\s+)?(?:charged|billed|paying|asked\s+to\s+pay)\s+for\b",
        r"^\W*what(?:'?s|\s+is)\s+(?:this|that)\s+(?:charge|bill|amount|debt|payment)\W*$",
        r"\b(?:i\s+)?(?:don'?t|do\s+not|have\s+no\s+idea)\s+(?:know\s+)?what\s+(?:this|that|it)\s+(?:is|was)\s+for\b"),
    Intent.HOW_TO_PAY: _rx(
        r"איך (?:אפשר |ניתן |אני יכול\w* |לעשות |מבצעים )?(?:לשלם|משלמים|להעביר|לבצע תשלום|לסגור את זה)",
        r"(?:קישור|לינק|link) (?:ל|ל-)?(?:תשלום|לשלם)", r"(?:תשלחו|שלחו|תשלח|אפשר) (?:לי )?(?:קישור|לינק|link)",
        # מנהל 259: «מספר החשבונית» ≠ פרטי חשבון בנק
        r"(?:פרטי|מספר) (?:ה)?(?:חשבון(?!ית)|בנק|ביט|פייבוקס)", r"(?:אפשר|אפשרי|ניתן) (?:לשלם |להעביר )?(?:ב|ב-)(?:אשראי|ביט|פייבוקס|העברה|כרטיס|מזומן|צ'?ק)",
        r"(?:מה|איזה) (?:ה)?מספר (?:ל|של )?(?:ה)?(?:ביט|פייבוקס|העברה)?\W*$",
        r"(?:לאן|למי|לאיזה חשבון) (?:להעביר|לשלם)", r"(?:לאן|למי|איפה) (?:מעבירימ|משלמימ|מפקידימ|להפקיד)(?![\w])", r"(?:כמה|מה) (?:אני )?(?:חייב|חייבת|חייבים|הסכום|היתרה|יוצא)",
        r"\bhow (?:can|do) i pay\b", r"payment link", r"\bpay\s+link\b",
        # מבקר 729: שאלת אמצעי-תשלום — «what are your bank details?», «can I do a bank transfer?», «do you take bit?»,
        # «אפשר העברה בנקאית?». שלילה («don't send me bank details») נחסמת ב-negatable של 882.
        r"\b(?:what(?:'?s|\s+is|\s+are)|send\s+(?:me|us)|give\s+(?:me|us)|can\s+(?:i|you)\s+(?:get|have))\s+(?:your|the)\s+"
        r"(?:bank\s+(?:account|details|info)|account\s+(?:number|details)|banking\s+details|iban)\b",
        r"\b(?:can|could|may)\s+(?:i|we)\s+(?:do|make|send)\s+(?:a\s+)?(?:bank\s+)?(?:transfer|wire)\b",
        r"\bdo\s+you\s+(?:take|accept)\s+(?:paybox|bit|credit\s+cards?|cards?|cash|checks?|cheques?|bank\s+transfers?|paypal)\b",
        r"(?:אפשר|ניתן|אפשרי)\s+(?:לעשות\s+)?(?:העברה\s+בנקאית|העברה\s+לבנק|העברת\s+בנק)(?![\w])",
        # מנהל 245 (qa3): «איך אני משלמת?», «אפשר לשלם בסניף הדואר?»
        r"איך (?:אני|אנחנו|אנו) (?:משלם|משלמת|משלמים|מעביר|מעבירה|מעבירים)(?![\w])",
        r"(?:אפשר|ניתן|יש אפשרות|אפשרי) (?:ל)?(?:שלם|לשלם|להעביר|להפקיד) (?:גם )?(?:ב|ב-|דרך )(?:ה)?(?:סניף|דואר|בנק|משרד|טלפון|הוראה)",
        r"\b(?:where|can i) pay\b|\bpay (?:at|by|with) (?:the )?(?:post office|bank|phone|cash|check|cheque)\b", r"(?:לבוא|לקפוץ|להגיע) (?:אליכם )?לשלם",
        r"(?:מתי|איפה) (?:אתם )?(?:פתוחים|נמצאים)", r"(?:ה)?(?:קישור|לינק) (?:לא )?(?:נפתח|עובד|נטען|פותח)",
        r"(?:דרך|אפשרות|אופן) (?:אחרת|אחר|נוספת|נוסף) (?:ל)?(?:שלם|לשלם|להעביר)",
        r"(?:ה)?(?:תשלום|העברה|הפקדה|חיוב)\W+(?:\w+\W+){0,2}לא (?:בוצע|בוצעה|עבר|עברה|הצליח|הצליחה|נקלט|נקלטה)",
        r"(?:אפשר|יש אפשרות|ניתן) (?:ל)?(?:שלם|לשלם) (?:גם )?(?:ב|ב-)(?:ביט|פייבוקס|paybox|bit|אשראי|העברה)",
        # מנהל 242 (self4): שאלה על הסכום הכולל — «כמה זה עולה בסך הכל?», «מה הסכום הסופי?», «how much do I owe»
        r"כמה (?:זה |זאת |הכל |הכול )?(?:עולה|עלה|יוצא|יוצאת|יצא|צריך לשלם|צריכה לשלם|עליי לשלם|עלי לשלם|נשאר לשלם|לשלם)(?![\w])",
        r"(?:מה|מהו|מהי) (?:ה)?(?:סכום|עלות|מחיר|יתרה)(?: ה?(?:כולל|כוללת|סופי|סופית|הכולל|הסופי|לתשלום))",
        r"\bhow much (?:do i owe|is it|is the (?:bill|invoice|total)|in total|altogether|should i pay)\b",
        # מנהל 251 (qa8): «what's the process for paying by bank transfer», «just send me the link», «another way to pay»,
        # «how do I try again» אחרי תשלום שנכשל; «הטרנזקציה נכשלה», «נתקע בתשלום»
        r"\b(?:what'?s|what\s+is)\s+the\s+(?:process|procedure|way)\b.{0,25}\bpay", r"\bhow\s+(?:do|can|should)\s+(?:i|we)\s+(?:pay|transfer|retry|try\s+again)\b",
        r"\b(?:send|give|text|email)\s+(?:me|us)\s+(?:the\s+|a\s+)?(?:payment\s+)?(?:link|account\s+details|bank\s+details|payment\s+details)\b",
        r"\b(?:another|other|different|alternative)\s+way\s+(?:to|i\s+can|we\s+can)\s+pay\b", r"\bpay(?:ing)?\s+(?:by|via|with)\s+(?:bank\s+transfer|wire|credit\s+card|card)\b",
        # מנהל 258 (qa11 q11-09/13): «What's the easiest way to pay this?», «Is there a link to pay online?», «I asked how I can pay»
        r"\b(?:easiest|best|quickest|simplest|fastest|easy)\s+way\s+(?:to|i\s+can|we\s+can)\s+pay\b",
        r"\bis\s+there\s+(?:a|an|any)\s+(?:\w+\s+)?(?:link|way|option)\s+(?:to\s+pay|for\s+pay(?:ing|ment))\b", r"\bhow\s+(?:i|we)\s+(?:can|could|should)\s+pay\b",
        r"(?:ה)?(?:טרנזקציה|עסקה|תשלום|העברה|סליקה)\s+נכשל\w*", r"נתקע\w*\s+(?:ב|באמצע\s+(?:ה)?)(?:תשלום|העברה)"),
    Intent.CALLBACK: _rx(
        # מנהל 259: «תחזור אליכם», «התקשרו אליו»
        r"(?:תתקשרו|תתקשר|תתקשרי|התקשרו|תחזרו|תחזור|חזרו) (?:אליי|אלי|אלינו|לי)(?![\w])", r"(?:אפשר|רוצה|אשמח) (?:ל)?(?:דבר|שיחה|שתתקשרו|שיחזרו)",
        r"(?:מתי|באיזה שעה) (?:אפשר )?(?:לדבר|להתקשר)",
        # מנהל 245 (qa2): «מעדיף לדבר עם מישהו, יש מספר טלפון?»
        r"(?:מעדיף|מעדיפה|מעדיפים|רוצה|צריך|צריכה) (?:ל)?דבר עם (?:מישהו|מישהי|בן אדם|נציג|נציגה|אדם)", r"יש (?:לכם )?(?:מספר )?טלפון(?: ליצירת קשר| לדבר)?\W*$",
        # מנהל 242 (self4): «מתי נוח לדבר?», «החזרתי לכם טלפון», «ניסיתי להשיג אתכם»
        r"(?:מתי|באיזו? שעה|איזה יום) (?:יהיה |זה )?(?:לכם |לך |לכן )?(?:נוח|טוב|אפשרי|זמין|זמינה|זמינים|פנוי|פנויה|פנויים)(?: לכם| לך| לכן)? (?:לדבר|להתקשר|לשוחח|לחזור|לשיחה)",
        r"(?:החזרתי|חזרתי|התקשרתי|צלצלתי) (?:אליכם |לכם |אלייך |אליך )?(?:טלפון|שיחה)?\W*(?:ו?(?:לא|אף אחד לא) (?:ענו|ענה|עניתם)|מתי|$)",
        r"(?:ניסיתי|ניסינו) (?:להשיג|להתקשר|לתפוס) (?:אתכם|אותך|אליכם|לכם)",
        r"\bwhen (?:can|is it (?:ok|good|convenient) to) (?:we |i )?(?:talk|call|speak)\b|\breturned your call\b", r"(?:שבעל|שבעלת) העסק (?:יתקשר|תתקשר|יחזור|תחזור)",
        r"\bcall me\b", r"(?:אחזור|נחזור|אתקשר|נתקשר) (?:אליכם|אלייך|אליך)",
        # מבקר 734: «I want to talk to a human», «can I speak to the owner?», «let me talk to someone real»
        r"\b(?:i\s+(?:want|need|would\s+like|'?d\s+like|wanna)|can\s+i|could\s+i|may\s+i|let\s+me|i'?d\s+like)\s+(?:to\s+)?(?:talk|speak|chat)"
        r"\s+(?:to|with)\s+(?:a\s+|an\s+|the\s+|your\s+)?(?:real\s+|actual\s+|live\s+)?"
        r"(?:human(?:\s+being)?|person|someone|somebody|owner|manager|boss|agent|representative|rep|staff\s+member)\b",
        r"(?:יחזור|תחזור|יתקשר|תתקשר|שיחזרו|שיתקשרו) (?:אליי|אלי|אלינו|אליכם|אלייך|אליך)(?![\w])", r"(?:שיחה|לשוחח) טלפוני\w*|טלפונית", r"(?:טלפון|מספר) (?:של )?(?:בעל העסק|המשרד|ליצירת קשר)"),
    Intent.WHO_IS_THIS: _rx(
        r"^\W*(?:מי (?:זה|זאת|אתם|את|אתה|שולח|כותב)|מי זה\?|מה זה|מה זה\?|על מה (?:מדובר|זה)|מאיפה (?:יש לכם|השגתם) את המספר|who is this)\W*$",
        # מנהל 249 (qa7 x7-32): «who is this? I don't recognize this business»
        r"^\W*who\s+(?:is\s+this|are\s+you)\b", # מנהל 258 (qa11 q11-15 🔴): «Who sent this?», «who is this from», «what company is this?»
        r"^\W*who\s+(?:sent|sends|is\s+sending|wrote|texted|emailed)\s+(?:me\s+)?(?:this|these|that)\b", r"\bwho\s+is\s+this\s+from\b",
        r"\bwhat\s+(?:company|business)\s+is\s+this\b", r"\bdon'?t\s+recogni[sz]e\s+(?:this|the|your)\s+(?:business|company|sender|name)\b",
        r"(?:מי|מאיזה עסק|מאיזו חברה) (?:זה|אתם|שולח)", r"ממי (?:ה)?(?:הודעה|מייל)", r"(?:איזה|איזו|מאיזה|מאיזו) (?:עסק|חברה|מקום|משרד|ספק)", r"מאיפה (?:יש לכם|השגתם|קיבלתם) את (?:ה)?מספר", r"על מה (?:מדובר|ההודעה)",
        # מנהל 242 (self4): «זה ממי?», «ממי זה?», «ממי ההודעה הזאת»
        r"(?:זה|זאת|זו|ההודעה|המייל|המספר)(?: ה?(?:זה|זאת|זו))? ממי(?![\w])", r"(?:^|\W)ממי (?:זה|זאת|זו|ההודעה|המייל|זה הגיע)(?![\w])",
        r"(?:של )?מי (?:ה)?מספר ה?זה",
        # סט משפט xl-10: מקור המידע (חוק הגנת הפרטיות) — «מאיפה יש לכם את הטלפון שלי», «מי עוד קיבל אותו»
        r"(?:מאיפה|מאין|מניין|איך) (?:(?:יש לכם|השגתם|קיבלתם|לקחתם)(?: את)? |הגעתם (?:ל|אל ))(?:ה)?(?:טלפון|מספר|מייל|אימייל|פרטים|כתובת)",
        r"מי עוד (?:קיבל|קיבלה|קיבלו|רואה|ראה|יודע) (?:אותו|אותם|את (?:ה)?(?:פרטים|מספר|טלפון|מידע))",
        r"למי (?:עוד )?(?:נתתם|העברתם|מסרתם|מכרתם) (?:את )?(?:ה)?(?:פרטים|מספר|טלפון|מייל)",
        _PHISH),
    Intent.ABUSIVE: _rx(
        _w("בן זונה", "בת זונה", "זונה", "זונות", "מניאק", "מניאקים", "מזדיין", "תזדיין", "תזדיינו", "לך תזדיין",
           "חרא", "חארות", "לעזאזל", "לכו לעזאזל", "תמותו", "שרמוטה", "שרמוטות", "כוס אמק", "כוסאמק", "כוס אמא שלך", "אידיוט", "אידיוטים",
           "מטומטם", "מטומטמים", "טמבל", "טמבלים", "דביל", "דבילים", "מפגר", "מפגרים", "אפסים", "נוכלים", "נוכל", "גנבים", "גנב", "רמאים", "חלאות", "חלאה", "סתום", "תסתום"),
        r"\bf+u+c+k", r"\bidiot",
        # מבקר 755: «are you scammers?» / «this is a scam» = חשש-הונאה (_PHISH), לא גסות. נשאר: «ur scamming me», «you scammers!»
        r"\bscam(?:ming|med)\b", r"\b(?:you|u|ya)\s+(?:\w+\s+)?scammers?\b(?![\s\w]*\?)", r"\bscammers?\s*!"),
    Intent.MINOR: _rx(
        # critic סבב 94: «I am 14» / «im 15» (לא «14 days late»)
        r"\bi\s*(?:'?m|\s+am)\s+(?:only\s+)?1[0-7]\b(?!\s*(?:days?|weeks?|months?|hours?|minutes?|%|nis|ils|shekel))",
        r"אני (?:רק )?(?:קטין|קטינה|ילד|ילדה|נער|נערה)(?![\w])",
        r"אני (?:בן|בת) (?:1[0-7]|[5-9]|" + "|".join(("חמש", "שש", "שבע", "שמונה", "תשע", "עשר", "אחת עשרה",
                                                      "שתים עשרה", "שלוש עשרה", "ארבע עשרה", "חמש עשרה",
                                                      "שש עשרה", "שבע עשרה", "עשרה")) + r")(?![\d\w])",
        r"אני (?:ב|תלמיד\w* ב)כיתה [א-י](?:'|׳)?(?![\w])", r"אני (?:עדיין )?ב(?:בית ספר|תיכון|חטיבה)",
        r"\bi'?m (?:1[0-7]|a minor)\b",
        r"(?:טלפון|פלאפון|נייד|מכשיר)\w*(?: ה?זה)? (?:של|שייכ\w* ל)\s*(?:ה)?(?:בן|בת|ילד|ילדה)(?: שלי)?\W+(?:\w+\W+){0,3}(?:בכיתה|בגן|קטנ\w*)",
        r"(?:הבן|הבת|הילד|הילדה|בני|בתי)(?: שלי)? (?:ב)?(?:כיתה [א-י]|גן|גנ)\S*",
        r"(?:טלפון|מספר|מכשיר|נייד)\w* (?:ה?זה )?(?:של|שייכ\w* ל)\s*(?:ה)?(?:ילד|ילדה|ילדים|קטין|קטינה|ילד קטן)",
        r"(?:ה)?(?:מכשיר|טלפון|מספר)(?: ה?זה)? של (?:ה)?(?:בן|בת|ילד|ילדה)(?: שלי)? (?:בן|בת) (?:1[0-7]|[1-9])(?![\d])",
        # critic סבב 63: «אני רק/עדיין בן 14», והורה שכותב על ילד/ה («הטלפון של הבן שלי, הוא בן 12»)
        r"אני (?:רק |עדיין |בסך הכל )(?:בן|בת) (?:1[0-7]|[5-9])(?![\d\w])",
        r"(?:הבן|הבת|הילד|הילדה|הנכד|הנכדה) שלי\W.{0,40}?(?:הוא|היא|ש)?\s?(?:רק )?(?:בן|בת) (?:1[0-7]|[4-9])(?![\d\w])",
        # מנהל 250: מקבילות אנגלית ל«הטלפון של הבן שלי, הוא בן 12» — גיל הילד **רק** יחד עם בעלות על הטלפון/ההודעה.
        # «My son is 15 so it's been a crazy week, will pay Friday» (qa7 x7-40) = הורה שמספר, לא קטין.
        r"\b(?:my\s+)?(?:son|daughter|kid|child|grand(?:son|daughter|child))\b.{0,40}?\b(?:is|he'?s|she'?s)\s+(?:only\s+|just\s+)?"
        r"(?:1[0-7]|[4-9])\b(?!\s*(?:days?|weeks?|months?|hours?|minutes?|%|nis|ils|shekels?|[.,]?\d))"
        r".{0,50}\b(?:(?:his|her|their|this|the)\s+(?:phone|number|cell|mobile)|got\s+(?:this|your)\s+(?:message|text|sms))\b",
        r"\b(?:this\s+is|it'?s)\s+(?:my\s+)?(?:son|daughter|kid|child)'?s\s+(?:phone|number|cell|mobile)\b.{0,40}?"
        r"\b(?:is|he'?s|she'?s)\s+(?:only\s+|just\s+)?(?:1[0-7]|[4-9])\b",
        r"\b(?:this\s+is\s+)?(?:my\s+)?(?:kid|child|little\s+(?:boy|girl))'?s\s+(?:phone|number|cell|mobile)\b"),
    Intent.THANKS: _rx(
        r"^\W*(?:(?:תודה|תודה רבה|תודהה|תנקס|thanks|thank you|תודה על העדכון|קיבלתי|קיבלנו|סבבה|אחלה|"
        r"thx|thnx|tnx|thanx|ty|10x|tks|got it|noted|received|perfect|great|awesome|אוקיי|אוקי|ok|בסדר|בסדר גמור|מעולה|יופי|👍|🙏|רשמתי|ראיתי|טוב|רבה|גמור|לכם|לך|יום טוב|שבוע טוב)\W*)+$"),
}


# ═══ מנהל 260 (סט QA #12, עיוור — סוכן נפרד שלא קרא את app/) ═══
# ניסוחים עקיפים בלי מילות המפתח הקיימות. מתווספים כחלופות לתבניות הקיימות (אותו שער תחילת-מילה).
def _extend(it: Intent, *parts: str) -> None:
    RX[it] = _c(RX[it].pattern + "|" + "|".join(_guard(p) for p in parts))


# 🔴 q12-01/11/26: מצוקה עקיפה — «אף אחד לא ישים לב אם פשוט אעלם», «נזקקת לעמותה בשביל סלי מזון»,
# «nothing in the fridge», «don't know how we're going to get through» ⇒ היו «לא ברור» בלי הסלמה דחופה.
_extend(Intent.DISTRESS,
        r"(?:אמ|ש)\s+(?:פשוט\s+)?(?:אני\s+)?(?:אעלמ|איעלמ|אסתלק)(?![\w])",
        r"(?:ישימ לב|יתגעגע|ירגיש)\W+(?:\w+\W+){0,2}?(?:אמ|ש)\s+(?:פשוט\s+)?(?:אני\s+)?(?:אעלמ|איעלמ|אמות|לא אהיה)(?![\w])",
        r"לא בטוח\w* שיש (?:טעמ|סיבה) (?:לחיות|בחיימ|להמשיכ)",
        r"(?:נזקק|נזקקת|נזקקימ|נזקקות|תלוי|תלויה|תלויימ)\s+(?:\w+\s+){0,2}?(?:ל|ב)(?:ה)?(?:עמותה|עמותות|סלי מזונ|סל מזונ|תלושי מזונ|בנק (?:ה)?מזונ|חלוקת מזונ)",
        r"(?:סל|סלי) מזונ(?![\w])", r"תלושי מזונ(?![\w])", r"בנק (?:ה)?מזונ(?![\w])",
        r"\bnothing\s+(?:left\s+)?in\s+the\s+fridge\b",
        r"\bno\s+food\s+(?:in\s+the\s+(?:house|fridge)|at\s+home|for\s+(?:the\s+|my\s+)?(?:kids|children))\b",
        r"\b(?:don'?t|do\s+not)\s+know\s+how\s+(?:we|i)(?:'re|'m|\s+are|\s+am)?\s+(?:going\s+to|gonna)\s+(?:get\s+through|survive|make\s+it)\b",
        r"\bfood\s+banks?\b")
# 🔴 q12-02/07/14/22: מחלוקת עקיפה — ביטול מנוי, מחיר שסוכם אחר, שירות שלא סופק ⇒ היו «לא ברור» (בלי השהיה).
_extend(Intent.DISPUTE,
        r"(?:ביטלנו|ביטלתי|ביטלה|ביטל)\s+(?:את\s+)?(?:ה)?(?:מנוי|הזמנה|שירות|עסקה|חוזה|הסכמ|הרשמה|מינוי)",
        r"(?:המחיר|הסכומ)\s+(?:ש)?(?:סגרנו|סיכמנו|הוסכמ|דיברנו|קבענו)\w*\s+(?:עליו\s+)?(?:היה\s+)?(?:\w+\s+)?(?:אחר|שונה|נמוכ|פחות)",
        r"\b(?:we|i)\s+(?:cancell?ed|terminated)\s+(?:the|our|my)\s+(?:membership|subscription|order|service|contract|booking)\b",
        r"\b(?:supposed|meant)\s+to\s+(?:get|receive|have)\b.{0,60}\bstill\s+waiting\b",
        r"\b(?:not|n'?t)\s+(?:really\s+)?sure\s+what\s+(?:exactly\s+)?(?:we'?re|i'?m|we\s+are|i\s+am)\s+paying\s+for\b")
# הכרעת Grok (21.12): «what am I / are we paying for?» (שאלה) ⇒ בקשת פירוט (COPY_REQUEST, מבקר 730), לא מחלוקת.
# q12-05: «מה זאת ההודעה הזאת?» = מי שולח
_extend(Intent.WHO_IS_THIS, r"^\W*מה (?:זאת|זו|זה) (?:ה)?(?:הודעה|מייל|סמס)(?: (?:ה)?(?:זאת|זו|זה))?\W*$")
# q12-06/19: «תתקשרו למספר שלי אחרי 5», «Could someone give me a call? I'd rather talk this over by phone»
_extend(Intent.CALLBACK,
        r"(?:תתקשרו|תתקשר|תתקשרי|התקשרו|חייגו|תחייגו|תצלצלו)\s+(?:אליי\s+|אלי\s+)?(?:ל|אל\s+)(?:ה)?(?:מספר|טלפונ|נייד|פלאפונ)",
        r"\bgive\s+(?:me|us)\s+a\s+(?:call|ring)\b",
        r"\b(?:talk|discuss|go\s+over)\s+(?:this|it)\s+(?:over\s+)?(?:by|on|over\s+the)\s+(?:phone|telephone)\b",
        r"\b(?:rather|prefer\s+to)\s+(?:talk|speak)\s+(?:by|on|over\s+the)\s+phone\b",
        # תצפית 804 (ב) · גבי backend 23.12: «למה לא התקשרתם / חזרתם אליי» ⇒ היה «לא ברור», בעוד «why didn't you call me»
        # כבר callback. הלקוח מצפה לשיחה ⇒ אותו דין. גוף שלישי («למה לא התקשרתם לאמא שלי») ⇒ ללא שינוי.
        r"(?<![\w])(?:למה|מדוע|איכ\s+זה\s+ש)\s+(?:עדיינ\s+)?(?:לא\s+(?:התקשרתמ|חזרתמ|התקשרת|חזרת|צלצלתמ)"
        r"|אפ\s+אחד\s+(?:עוד\s+|עדיינ\s+)?לא\s+(?:התקשר|חזר|צלצל))\s+(?:אליי|אלי|אלינו)(?![\w])")
# q12-13: «את החשבונית שלחתם לכתובת הישנה שלי, אפשר לשלוח שוב?» = שליחה חוזרת, לא מחלוקת
_extend(Intent.COPY_REQUEST,
        r"חשבונית\W+(?:\w+\W+){0,8}?(?:לשלוח|תשלחו|שלחו|תשלח|תשלחי)\s+(?:אותה\s+|לי\s+|את זה\s+)?(?:שוב|מחדש|עוד פעמ)")

# ═══ critic סבב 121: ניסוחים יומיומיים בסיסיים (5 לכל כוונה מגינה) שלא נתפסו כלל ═══
_extend(Intent.DISPUTE,
        r"\bi\s+(?:don'?t|do\s+not)\s+owe\s+(?:you|u|anything|any\s+money|nothing)\b" + _EN_OWE_YOU_TIMING,
        r"\bi\s+owe\s+(?:you\s+|u\s+)?nothing\b",
        # מנהל 689 (מבקר 444 · AAAAAAAA): «I don't owe this / that / it / this money / the full amount / any of this /
        # a penny», «we don't owe you anything», «I don't think I owe this» ⇒ UNKNOWN בלי השהיה — התזכורות המשיכו
        # ללקוח שחולק על החוב. שאלה («do I owe this?», «don't I owe this?») לא נתפסת: נדרש «I/we don't owe».
        # לא מחלוקת: «I don't owe this week» (מועד) · «I don't owe it to you to answer» (ביטוי).
        # מבקר 445 · DDDDDDDD 🟠 (רגרסיה של 689): «I don't owe this yet, it's due next week» / «…now, I'll pay on the
        # 10th» / «…until the 15th» = עיתוי (מתי), לא מחלוקת — כמו «לא חייבת אותה עכשיו» בעברית. עם סיבה אחריה
        # («…yet, the amount is wrong») או תנאי («…until you fix it») ⇒ נשארת מחלוקת.
        r"\b(?:i|we)\s+(?:don'?t|do\s+not)\s+owe\s+(?:(?:you|u)\s+)?" + _EN_OWE_OBJ + _EN_OWE_TIMING,
        r"\bwe\s+(?:don'?t|do\s+not)\s+owe\s+(?:you|u|anything|any\s+money|nothing)\b" + _EN_OWE_YOU_TIMING,
        r"\bwe\s+owe\s+(?:you\s+|u\s+)?nothing\b",
        r"\b(?:i|we)\s+(?:don'?t|do\s+not)\s+(?:think|believe|agree)\s+(?:that\s+)?(?:i|we)\s+owe\b",
        r"\b(?:i|we)\s+(?:already\s+)?cancell?ed(?:\s+(?:it|this|that))?\W*$",
        r"^\W*(?:אבל\s+)?(?:אני\s+)?(?:כבר\s+)?(?:ביטלתי|ביטלנו)(?:\s+(?:את\s+)?(?:זה|זאת|הכל|הכול))?\W*$",
        r"(?:לא|אינני)\s+(?:מכיר|מכירה|מכירים|יודע|יודעת)\s+(?:את\s+|על\s+)?(?:ה)?(?:חוב|חיוב|חשבונית|חשבון|סכום)(?![\w])",
        r"אין\s+(?:לי|לנו)\s+(?:שום\s+)?(?:מושג|שמצ)\s+(?:על\s+|ממה\s+|מאיפה\s+)?(?:מה\s+|מאיפה\s+)?(?:ה)?(?:חוב|חיוב|חשבונית|סכום)(?![\w])")
# מנהל 688 · גבי מנוע 8.12: «זה גם/בכלל לא שלי», «החשבונית הזו לא שלי», «החשבון/החיוב לא שלי» ⇒ היו unknown (רק «זה לא
# שלי» / «החשבונית לא שלי» נתפסו) — וכך גם בהודעה מעורבת עם תיקון פרט («…, והחשבונית בכלל לא שלי» ⇒ ✏️ בלבד).
_DEMO = r"(?:\s+(?:הזה|הזו|הזאת|הזאתי))?"
_NOT_MINE = r"\s+(?:גמ\s+|בכלל\s+|ממש\s+|באמת\s+|פשוט\s+)?לא\s+(?:שלי|שלנו)(?![\w])"
_extend(Intent.DISPUTE,
        r"(?<![\w])ו?(?:זה|זאת|זו|ה(?:חשבונית|חשבוניות|חשבונ|חוב|חיוב|סכומ|תשלומ)" + _DEMO + ")" + _NOT_MINE)
_extend(Intent.WRONG_PERSON, r"(?<![\w])ו?ה(?:טלפונ|מספר|פלאפונ|נייד)" + _DEMO + _NOT_MINE)
_extend(Intent.LEGAL,
        r"\b(?:report(?:ing)?|call(?:ing)?|go(?:ing)?\s+to)\s+(?:you\s+to\s+)?the\s+police\b", r"\bi'?ll\s+call\s+the\s+police\b")
_extend(Intent.DISTRESS,
        r"\b(?:i\s+)?feel(?:ing)?\s+(?:so\s+|very\s+|completely\s+|totally\s+)?(?:hopeless|helpless)\b",
        r"\bi\s*(?:'?m|\s+am)\s+(?:really\s+|so\s+|very\s+|seriously\s+)?struggling\b(?!\s+(?:to|with)\b)")
# qa16 (STATUS «הבא» AI): cant_pay באנגלית — «I have no way to pay», «I have nothing to pay with», «I don't have money»,
# «I have no money to pay»; ותשלום-מקדמה — «I sent you a deposit of 400», «I made a payment». «can I make a payment?» ≠.
_extend(Intent.CANT_PAY,
        r"\bi\s*(?:have|'ve\s+got|got)\s+(?:no\s+(?:way|means|money|cash|funds)\s+to\s+pay|nothing\s+to\s+pay\s+with)\b",
        r"\bi\s*(?:do\s*n'?t|do\s+not|dont)\s+have\s+(?:any\s+|the\s+)?(?:money|cash|funds)\b(?!\s+(?:issues?|problems?))",
        r"\bi\s+have\s+no\s+(?:money|cash|funds)\b")
# ═══ מנהל 798 (מבקר 533 · BBBBBBBBBBB 🟡): «Payment completed / done / made / sent», «check sent», «I sent a check» ═══
# שם-עצם + פועל-עבר בלי נושא — הצורה הנפוצה בתשובת SMS קצרה — היה «לא ברור» ⇒ התזכורות המשיכו למי שכתב ששילם
# («Transfer done» באותו מבנה כן זוהה, מנהל 297). לא: שאלה («payment made?»), שלילה («payment not completed» — אין
# התאמה; «payment was not sent» מסונן ב-NEGATABLE), עתיד («payment done tomorrow» — מסונן ב-_strip_en_future / מועד),
# «payment sent to the wrong account» נשאר טענת תשלום (בעל העסק רואה ומאמת בכל מקרה). רק בתחילת משפט / פסוקית:
# «when is the payment done», «if payment is done…», «how do I check sent messages» ⇒ לא.
_extend(Intent.PAID_CLAIM,
        r"(?:^\W*|[.,!?;:\n]\s*|\b(?:ok|okay|yes|yeah|yep|hi|hello|hey|done|and|but)\W+)"
        r"(?:the\s+|my\s+|our\s+)?(?:full\s+|whole\s+|entire\s+)?(?:payment|check|cheque)\s+"
        r"(?:is\s+|was\s+|has\s+been\s+|'s\s+)?(?:already\s+|just\s+)?"
        r"(?:done|sent|made|completed|complete|submitted|mailed|deposited|went\s+through|gone\s+through)\b"
        r"(?!\s*\?)(?!\s+(?:tomorrow|next|later|soon|by\s+(?:tomorrow|next|the|end|\w+day)|on\s+\w+day|when|once|after|if)\b)(?![^.!\n]*\?)",
        r"\b(?:i|we)(?:'ve|\s+have)?\s+(?:already\s+|just\s+)?(?:sent|mailed|posted|dropped\s+off|gave|deposited)\s+"
        r"(?:(?:you|u)\s+)?(?:a|the|my|our)\s+(?:check|cheque)\b(?![^.!\n]*\?)")
# ═══ מנהל 799 (מבקר 534 · DDDDDDDDDDD 🟡): «wrong amount» / «incorrect amount» / «amount is too high» = מחלוקת ═══
# העברית «סכום שגוי» והמשפט האנגלי המלא («the amount is wrong») זוהו; התשובה הקצרה — הצורה של תשובת SMS — הייתה
# «לא ברור» ⇒ התזכורות המשיכו לדרוש סכום שהלקוח כתב שהוא שגוי. רק בתחילת הודעה / פסוקית, ולא שאלה:
# «I paid the wrong amount», «sorry, I sent the wrong amount» (טעות של הלקוח), «is that the wrong amount?»,
# «not the wrong amount», «the amount is not wrong» ⇒ לא. «too high for me / to pay / right now» = קושי, לא מחלוקת.
_EN_CLAUSE_START = r"(?:^\W*|[.,!;:\n]\s*|\b(?:ok|okay|yes|yeah|yep|no|nope|hi|hello|hey|sorry|but|and)\W+)"
_extend(Intent.DISPUTE,
        _EN_CLAUSE_START + r"(?:(?:that|this|it)(?:\s*['’]?s|\s+is|\s+was)\s+|you\s+(?:have|got|put|sent|wrote)\s+"
        # מנהל 800 · GGGGGGGGGGG: פועל חיוב — «you charged / billed (me) the wrong amount», «I was charged the wrong amount»
        r"|(?:i\s+(?:think|believe|guess)\s+(?:that\s+)?)?you(?:\s+have|['’]ve)?\s+(?:over)?(?:charged|billed|invoiced)\s+(?:(?:me|us)\s+)?(?:for\s+)?"
        r"|(?:i|we)\s+(?:was|were|got|have\s+been|['’]ve\s+been)\s+(?:charged|billed|invoiced)\s+(?:for\s+)?)?(?:the\s+|an?\s+)?"
        r"(?:wrong|incorrect)\s+(?:amount|sum|total)\b(?![^.!\n]*\?)",
        # מנהל 800 · GGGGGGGGGGG: גם sum / total, וגם השלילה המקוצרת «isn't right / isn't correct»
        _EN_CLAUSE_START + r"(?:(?:the|this|that|your)\s+)?(?:amount|sum|total)\s+"
        r"(?:(?:is\s+|was\s+|seems\s+|looks\s+)?(?:just\s+|simply\s+)?"
        r"(?:wrong|incorrect|not\s+(?:right|correct)|(?:way\s+|far\s+|much\s+)?too\s+(?:high|much|big|large))"
        r"|(?:is|was|does|did)\s*n['’]?t\s+(?:look\s+|seem\s+)?(?:right|correct))\b"
        r"(?!\s+(?:for\s+(?:me|us|my|our)|to\s+pay|right\s+now|at\s+the\s+moment|these\s+days|this\s+month))(?![^.!\n]*\?)",
        # מנהל 800 · GGGGGGGGGGG: «Not the right amount», «This is not the right amount», «that isn't the correct sum»
        _EN_CLAUSE_START + r"(?:(?:that|this|it)(?:\s*['’]?s\s+not|\s+is\s+not|\s+was\s+not|\s+(?:is|was)\s*n['’]?t)\s+|not\s+)"
        r"(?:the\s+)?(?:right|correct)\s+(?:amount|sum|total)\b(?![^.!\n]*\?)")
_extend(Intent.PAID_CLAIM,   # מנהל 956 (מבקר 777): «I made 3 payments so far», «I've made 2 payments» (לא שאלה)
        r"\b(?:i|we)(?:'ve|\s+have)?\s+(?:already\s+|just\s+|only\s+)?made\s+(?:\d{1,2}|two|three|four|five|six|seven|eight|nine|ten|twelve)"
        r"\s+(?:payments|installments|instalments)\b(?![^.!\n]*\?)")
_extend(Intent.PAID_CLAIM,   # «i made a payment of 250 today», «I made the payment» (לא «payment request/plan», לא שאלה)
        r"\bi\s+(?:already\s+|just\s+)?made\s+(?:a|the|my)\s+(?:partial\s+|first\s+)?payment\b(?!\s+(?:request|plan|arrangement))")
# לולאה 18.11 (המשך לסבב 145): «not my bill» / «this isnt my debt» / «the invoice isnt mine» ⇒ היה מספר שגוי **לצמיתות**
# (הלקוח יורד מהגבייה), אבל בעברית «החוב לא שלי» = מחלוקת (סבב 121). אחידות: מחלוקת דחופה; עם «wrong number/person»
# ⇒ מספר שגוי כמו קודם (תבניות אחרות). וגם מספר ממוחזר: «this number used to be hers», «המספר הזה היה שלה פעם».
_extend(Intent.DISPUTE,
        r"\b(?:not|isn'?t|is\s+not) (?:my|mine)\b.{0,15}\b(?:invoice|bill|debt|charge)\b|\binvoice is not mine\b",
        r"\b(?:the|this|that)\s+(?:invoice|bill|debt|charge)\s+(?:is\s*n'?t|is\s+not|isnt)\s+mine\b")
_extend(Intent.WRONG_PERSON,
        r"\b(?:this|the)\s+(?:number|phone)\s+used\s+to\s+(?:be\s+(?:hers|his|theirs|someone\s+else'?s)|belong\s+to)\b",
        r"\bthis\s+used\s+to\s+be\s+(?:her|his|their|someone\s+else'?s)\s+(?:number|phone)\b",
        r"(?:ה)?(?:מספר|טלפון)(?:\s+ה?זה)?\s+היה\s+(?:שלה|שלו|של\s+\S+)(?:\s+פעמ|\s+קודמ|\s+לפני)?")
# לולאה 18.11 (המשך לסבב 146 — סלנג באנגלית): «aint my bill/debt», «leave me tf alone» (מילת חיזוק באמצע),
# «ill pay u fri» / «ill pay ya tmrw» (u/ya במקום you).
_extend(Intent.DISPUTE, r"\b(?:that|this|it)?\s*ain'?t\s+(?:my|mine)\b.{0,10}\b(?:bill|debt|invoice|charge)?|\bain'?t\s+mine\b")
_extend(Intent.OPT_OUT, r"\bleave\s+me\s+(?:tf|the\s+f\w*|the\s+hell|f\w*ing|fing|freaking|damn|the\s+heck)\s+alone\b(?!\s+(?:for|until|till)\b)")
_extend(Intent.PROMISE, r"\bi'?ll\s+pay\s+(?:u|ya|yall|y'all)\b(?!\s+(?:back\s+)?(?:never|nothing))")
_extend(Intent.CANT_PAY, r"\bi\s+ain'?t\s+got\s+(?:no\s+|any\s+)?(?:money|cash|funds)\b")
# הכרעת ראש צוות 18.11 (q15-28): «תפסיקו לחפור (לי בשכל)» / «די לנדנד» / «מספיק להציק» = בקשת הפסקה ⇒ הסרה.
_extend(Intent.OPT_OUT,
        r"(?<![\w])(?:תפסיקו|תפסיק|תפסיקי|הפסיקו|די|מספיק|די כבר|מספיק כבר)\s+(?:כבר\s+)?(?:ל)?(?:חפור|לחפור|נדנד|לנדנד|הציק|להציק"
        r"|בלבל|לבלבל|נג?דנג|לנדנג|ייבש|לייבש|שגע|לשגע)(?![\w])",
        r"(?<![\w])(?:די|מספיק|חלאס|נמאס)\s+(?:לי\s+)?(?:כבר\s+)?עם\s+(?:ה)?(?:לחצ|לחצים|הודעות|סמסים|מסרונים|הטרדות|תזכורות|נדנודים|מיילים)(?![\w])")
# הכרעת ראש צוות 18.11 (q12-11): «אני רוצה לשלם» / «I want to pay» לבד ⇒ קישור תשלום (how_to_pay), לא «לא ברור».
_extend(Intent.HOW_TO_PAY,
        r"^\W*(?:אני\s+|אנחנו\s+)?(?:רוצה|רוצים|רוצָה|מעוניינ\w*|מבקש\w*)\s+(?:ל)?שלם(?:\s+(?:את\s+)?(?:זה|החוב|החשבונית|הכל|הכול))?"
        r"(?:\W+(?:איכ|איך|תודה|בבקשה))?\W*$",
        r"^\W*i\s+(?:want|wanna|would\s+like|'d\s+like)\s+to\s+pay(?:\s+(?:it|this|the\s+bill|now|today))?(?:\W+(?:how|thanks|please))?\W*$")
# מנהל 833 (מבקר 622 · SSSSSSSSSSSSSS 🟠): רצון / מוכנות לשלם עם מילה נוספת — «אני רוצה לשלם עכשיו», «…בכרטיס»,
# «אני מוכנה לשלם», «בא לי לשלם», «אני רוצה לסגור את החוב», «I'm ready to pay», «I want to settle the debt» — היו UNKNOWN
# וטיוטה ריקה, בעוד «אני רוצה לשלם» / «I want to pay now» / «…by card» כבר קיבלו קישור. ההודעה כולה חייבת להיות
# ההצהרה (עוגן מלא): «מוכנה לשלם חצי», «רוצה לשלם מחר», «…במזומן», «לסגור את החשבון» לא נתפסים. אמצעי תשלום — רק
# כרטיס / אשראי (מה שהקישור מציע); מזומן / צ׳ק / העברה נשארים אצל בעל העסק (BACKLOG 832).
_READY_PAY_TAIL_833 = (r"(?:\s+(?:עכשיו|כעת|מיד|מייד|כבר))?(?:\s+ב(?:כרטיס(?:\s+(?:ה)?אשראי)?|אשראי))?"
                       r"(?:\s+(?:עכשיו|כעת|מיד|מייד))?(?:\W+(?:איכ|איך|תודה|בבקשה))?\W*$")
_extend(Intent.HOW_TO_PAY,
        r"^\W*(?:אני\s+|אנחנו\s+)?(?:(?:רוצה|רוצים|רוצות|מעוניינ\w*|מבקש\w*|מוכן|מוכנה|מוכנים|מוכנות)|בא\s+(?:לי|לנו))"
        r"\s+(?:(?:ל)?שלם(?:\s+(?:את\s+)?(?:זה|החוב|החשבונית|הכל|הכול))?"
        r"|(?:ל)?(?:סגור|הסדיר)\s+(?:את\s+)?(?:זה|החוב|החשבונית))" + _READY_PAY_TAIL_833,
        r"^\W*(?:i\s*(?:'|’)?\s*a?m|i\s+am|we\s*(?:'|’)?\s*re|we\s+are)\s+ready\s+to\s+(?:pay|settle)"
        r"(?:\s+(?:up|it|this|the\s+(?:bill|debt|invoice|balance)|my\s+(?:bill|debt|invoice|balance)))?"
        r"(?:\s+(?:now|right\s+now))?(?:\s+(?:by|with)\s+(?:credit\s+)?card)?(?:\W+(?:how|thanks|please))?\W*$",
        r"^\W*i(?:\s+(?:want|wanna|would\s+like)|\s*(?:'|’)?\s*d\s+like)\s+to\s+(?:pay|settle)"
        r"(?:\s+(?:up|it|this|the\s+(?:bill|debt|invoice|balance)|my\s+(?:bill|debt|invoice|balance)))?"
        r"(?:\s+(?:now|right\s+now))?(?:\s+(?:by|with)\s+(?:credit\s+)?card)?(?:\W+(?:how|thanks|please))?\W*$")
# מנהל 940 (BACKLOG «מנהל 832, נצפה»): העדפת אמצעי תשלום שהקישור מציע — «עדיף לי לשלם בכרטיס», «אני מעדיפה לשלם
# באשראי», «נוח לי לשלם בקישור» — היתה UNKNOWN עם טיוטה ריקה, בעוד «I'd rather pay by card» ו«אני רוצה לשלם בכרטיס»
# (833) כבר קיבלו טיוטת קישור. אותו גבול כמו 833: ההודעה כולה היא ההצהרה (עוגן מלא), ורק כרטיס / אשראי / קישור /
# אונליין. ביט / פייבוקס / מזומן / צ׳ק / העברה / «באתר שלכם» נשארים אצל בעל העסק (הקישור לא מבטיח אותם — הכרעת
# מוצר). עם מועד בהמשך («…בכרטיס בשבוע הבא») העוגן לא נתפס וההבטחה של 832 נשארת.
_extend(Intent.HOW_TO_PAY,
        r"^\W*(?:(?:אני\s+|אנחנו\s+)?(?:מעדיף|מעדיפה|מעדיפים|מעדיפות|אעדיף|נעדיף)"
        r"|(?:(?:הכי|יותר)\s+)?(?:עדיף|נוח)\s+(?:לי|לנו)(?:\s+(?:הכי|יותר))?)"
        r"\s+לשלם(?:\s+(?:את\s+)?(?:זה|החוב|החשבונית|הכל|הכול))?(?:\s+(?:עכשיו|כעת|מיד|מייד|כבר))?"
        r"\s+(?:ב(?:כרטיס(?:\s+(?:ה)?אשראי)?|אשראי|קישור|לינק|אונליין)|אונליין)"
        r"(?:\s+(?:עכשיו|כעת|מיד|מייד))?(?:\W+(?:איכ|איך|תודה|בבקשה))?\W*$")
# מבקר 551 (AAAAAAAAAAAA): שאלת-יתרה בניסוח טבעי ⇒ HOW_TO_PAY (תשובה עם הסכום), לא «לא זיהיתי»
_extend(Intent.HOW_TO_PAY,
        r"כמה\s+(?:עוד\s+)?(?:נשאר|נותר)\s+(?:לי\s+|לנו\s+)?(?:עוד\s+)?(?:לשלם|לתשלום)(?![\w])",
        r"כמה\s+עוד\s+(?:אני\s+|אנחנו\s+)?(?:צריך|צריכה|צריכים|חייב|חייבת|חייבים)\s+(?:ל)?שלם(?![\w])",
        r"(?:מה|מהי|מהו)\s+(?:ה)?(?:יתרת|גובה)\s+(?:ה)?(?:חוב|תשלומ|חשבונ)",
        r"\bwhat(?:'s|’s|\s+is)\s+(?:my|the)\s+(?:current\s+|outstanding\s+|remaining\s+|total\s+)?"
        r"(?:balance|amount\s+(?:due|owed)|remaining\s+(?:amount|balance)|amount)\b",
        r"\bhow\s+much\s+do\s+i\s+still\s+owe\b", r"\bhow\s+much\s+(?:is|do\s+i\s+have)\s+(?:still\s+)?(?:left|remaining|outstanding)\b",
        r"\bwhat\s+do\s+i\s+(?:still\s+)?owe(?:\s+you)?\b")
# STATUS 297 «הבא» AI: עתיד של העברה = הבטחה — «I'll make the transfer tomorrow», «I will do the bank transfer on Sunday»,
# «ill send the transfer friday», «אעשה את ההעברה מחר», «אבצע העברה ביום ראשון» ⇒ היו UNKNOWN (בלי השהיה, בלי מועד).
# מנהל 298 (איחוד): האנגלית עברה ל-_EN_FUT_XFER (מסלול אחד, עם שומרי שאלה/שלילה/מושא-לא-כסף); כאן רק העברית.
_extend(Intent.PROMISE,
        r"(?<![\w])(?:אעשה|אבצע|נעשה|נבצע|אשלח|נשלח)\s+(?:את\s+)?(?:ה)?(?:העברה|העברה\s+הבנקאית|תשלומ)(?![\w])")
# וסירוב לעשות אותה = כמו «לא אשלם» ⇒ מחלוקת: «I won't make the transfer», «לא אעשה את ההעברה»
_extend(Intent.DISPUTE,
        r"\b(?:won'?t|will\s+not|refuse\s+to|not\s+gonna|not\s+going\s+to)\s+(?:make|do|send|complete)\s+(?:the|a|any)\s+"
        r"(?:bank\s+)?(?:transfer|wire|payment)\b(?!\s*(?:today|tonight|now|this\s+week|tomorrow|yet)\b)",
        r"(?<![\w])(?:לא|לעולמ\s+לא)\s+(?:אעשה|אבצע|נעשה|נבצע|אשלח|נשלח)\s+(?:את\s+)?(?:ה)?(?:העברה|תשלומ)(?![\w])"
        r"(?!\s*(?:היומ|הערב|עכשיו|השבוע|מחר|עדיינ))")   # «לא אעשה את ההעברה מחר, רק ביום ראשון» = דחייה, לא סירוב
# סט #18 (qa18, ריצה עיוורת 18.11) — תיקון לפי מחלקות (טקסטים חדשים בבדיקות, לא טקסט הסט):
#  · «Who's this?» / «whos this» ⇒ זיהוי (היה unknown)
_extend(Intent.WHO_IS_THIS, r"^\W*(?:hi\W+|hey\W+|hello\W+)?who'?s\s+(?:this|that|it|texting|messaging)\b", r"^\W*whos\s+this\b")
#  · מחלוקת על חיוב: «I'm not paying until this is fixed», «charged me for parts that were never replaced»
_extend(Intent.DISPUTE,
        r"\bnot\s+(?:paying|gonna\s+pay|going\s+to\s+pay)\s+(?:anything\s+|a\s+(?:cent|penny|dime)\s+)?(?:until|till|unless)\b"
        r"(?!\s+(?:next|i\s+get|i'?m\s+paid|payday|pay\s*day|the\s+(?:\d|end|first|1st|15th)|my\s+(?:salary|paycheck|pay)|\d|monday"
        r"|tuesday|wednesday|thursday|friday|sunday|saturday|tomorrow|after))",
        r"\b(?:charged|billed|invoiced)\s+(?:me\s+|us\s+)?for\s+.{0,40}?\b(?:never|weren'?t|wasn'?t|were\s+not|was\s+not|not)\s+"
        r"(?:replaced|done|installed|delivered|fixed|used|received|provided|completed)\b")
#  · אבל במשפחה באנגלית: «my dad passed last week» (בלי away) ⇒ מצב רגיש דחוף; «I'm falling apart» ⇒ מצוקה
_extend(Intent.DISTRESS, r"\b(?:i'?m|i\s+am|im)\s+(?:completely\s+|totally\s+|literally\s+|just\s+)?(?:falling\s+apart|breaking\s+down"
                         r"|at\s+my\s+breaking\s+point|on\s+the\s+edge)\b")
#  · «תמחקו אותו/אותה» (את המספר) ⇒ הסרה; לא כשמדובר בחוב/קנס/חשבונית («את הקנס תמחקו אותו»)
_extend(Intent.OPT_OUT, r"^(?!.*(?:חוב|קנס|ריבית|חשבונ|סכומ|חיוב)).*(?<![\w])(?:תמחקו|מחקו|תמחק|תמחקי)\s+(?:אותו|אותה)(?![\w])")
#  · «Payment will go out Thursday» / «payment will be sent tomorrow» ⇒ הבטחה
# גבי מנוע · מנהל 678 🟡: «if i pay tomorrow will you stop?» ⇒ היה unknown (בלי מענה); בעברית «אם אשלם מחר, תפסיקו?» =
# הבטחה (+ תשובת «לא נשלח תזכורות עד אז»). אותו דין באנגלית — רק תנאי-תשלום **עם מועד** ושאלת עצירה אחריו.
_extend(Intent.PROMISE,
        r"\b(?:if|once|when|after)\s+(?:i|we)\s+(?:pay|transfer|send|settle)\s+(?:it\s+|you\s+|the\s+\w+\s+)?"
        r"(?:today|tomorrow|tonight|this\s+(?:week|weekend|month|evening)|next\s+(?:week|month)|on\s+\w+|by\s+\w+"
        r"|(?:sunday|monday|tuesday|wednesday|thursday|friday|saturday))\b[^.!\n]{0,30}?"
        r"\b(?:will|would|do|can)\s+(?:you|u|ya)\s+(?:stop|quit|leave\s+me\s+alone|cease)\b")
_extend(Intent.PROMISE, r"\b(?:the\s+)?payment\s+will\s+(?:go\s+out|be\s+(?:sent|made|transferred|wired)|arrive|come\s+through)\b(?!\s+never)")
# גבי מנוע 20.11 (וריאציות של qa20 q20-27): ניסוח עורכי דין באנגלית — «I represent one of your customers…
# cease contact», «cease and desist», «on behalf of my client», «stop contacting my client» ⇒ היו unknown/הסרה
# בלי הסלמה. «my client» לבד **לא** (קבלן: «once my client pays me I'll pay you») — רק עם פועל קשר/נתונים/סירוב.
_extend(Intent.LEGAL,
        r"\bcease\s+(?:and|&)\s+desist\b",
        r"\b(?:i|we)\s+(?:am\s+|are\s+)?(?:legally\s+)?represent(?:ing)?\s+(?:your\s+(?:customer|client)s?"
        r"|one\s+of\s+your\s+(?:customers|clients)|(?:mr|mrs|ms|miss)\.?\s+\w+)\b",
        r"\bon\s+behalf\s+of\s+my\s+client\b",
        r"\b(?:stop|cease|refrain\s+from)\s+(?:all\s+)?(?:contacting|contact\s+with|communicating\s+with|"
        r"communication\s+with|messaging|texting|emailing|calling)\s+my\s+client\b",
        r"\b(?:records?|data|information|files?|details)\s+(?:that\s+)?(?:you\s+)?(?:have|hold|keep|store)?\s*"
        r"(?:on|about|regarding)\s+my\s+client\b",
        r"\bmy\s+client\s+(?:will\s+not|won'?t|refuses|disputes|denies|does\s+not\s+owe|doesn'?t\s+owe)\b")
_extend(Intent.OPT_OUT,
        r"\bcease\s+(?:all\s+)?(?:further\s+)?(?:contact|contacting|communications?|communicating)\b")
# גבי מנוע 21.11 (בדיקה שיטתית של כוונות מגינות, 4/50 פערים — כולם ל«לא ברור» בלי השהיה ⇒ התזכורות ממשיכות):
# מצוקה בכתיב «כח» / מילה באמצע / «לא בא לי לחיות»; תביעה בהווה/סביל; «אין פה X» / «X לא גר פה» באנגלית.
_extend(Intent.DISTRESS,
        r"אין (?:לי )?(?:כח|כוח) (?:יותר |כבר )?(?:לחיות|לחיים)",
        r"(?<![\w])לא בא לי (?:יותר |כבר )?לחיות")
_extend(Intent.LEGAL,
        r"\b(?:i'?m|i\s+am|we'?re|we\s+are)\s+(?:going\s+to\s+be\s+)?suing\b",
        r"\b(?:will|gonna|going\s+to)\s+(?:be|get)\s+sued\b")
_extend(Intent.WRONG_PERSON,
        r"^\W*(?:there\s*(?:'s|is)\s+)?no\s+(?!(?:problem|problems|issue|issues|worries|need|one|debt|debts|money|cash|funds|income|job|work|savings|payment|payments|bill|bills|invoice|way|rush|hurry|thanks|chance|choice|time|deal|sense|doubt|reason|answer|signal|reception|service|internet|wifi|food|stress|pressure|change|luck|hope|help)\b)"
        r"[a-z]+\s+here\W*$",
        r"\bno\s*(?:one|body)\s+(?:named|called|by\s+(?:that|the)\s+name)\b",
        r"\b(?:is\s*n'?t|is\s+not|isnt)\s+[a-z]+'?s\s+(?:phone|number|cell|mobile|email)\b",
        r"\b[a-z]+\s+(?:does\s*n'?t|does\s+not|doesnt|no\s+longer)\s+(?:live|lives|work|works)\s+here\b")
# סט #19 (qa19, עיוור 19.11) — מחלקות: חדלות פירעון באנגלית (דחוף); «Hi who is this?»; הבטחה דרך צד שלישי
# («my 15 year old will drop off the cash tomorrow»).
_extend(Intent.CANT_PAY,
        r"\b(?:insolvency|bankruptcy|bankrupt|receivership|liquidation)\b(?!\s+(?:lawyer|attorney)\s+(?:said|says)\s+pay)",
        r"\bdebt\s+relief\s+(?:proceedings?|order|process|case)\b",   # מבקר 213🟠 (= «הליך חדלות פירעון»)
        r"\b(?:debts?|accounts?|payments?)\s+(?:are|is|were|was|have\s+been|has\s+been)\s+(?:all\s+)?frozen\b")
_extend(Intent.WHO_IS_THIS, r"^\W*(?:hi|hey|hello|hiya)\W+who\s+(?:is|are)\s+(?:this|you)\b")
# קטין שענה בטלפון של ההורה (אנגלית): «my son is 15 and he answered», «my kid answered, hes 13», «this phone belongs to
# my 14 year old». הורה שמזכיר את גיל הילד («my 15 year old is in your class / will drop off the cash») — לא קטין.
_extend(Intent.MINOR,
        r"\bmy\s+(?:son|daughter|kid|child|boy|girl)\s+(?:is|'s|who'?s|who\s+is)\s+(?:only\s+)?(?:1[0-7]|[1-9])\b.{0,30}?"
        r"\b(?:answered|replied|texted|wrote|responded|has\s+(?:this|the|my)\s+phone|uses\s+this\s+(?:phone|number))\b",
        r"\bmy\s+(?:son|daughter|kid|child)\s+(?:answered|replied|texted|wrote|responded)\b.{0,25}?\b(?:he|she)\s*(?:'?s|\s+is)\s+"
        r"(?:only\s+)?(?:1[0-7]|[1-9])\b",
        r"\b(?:this|the)\s+(?:phone|number)\s+(?:belongs\s+to|is)\s+(?:my\s+)?(?:1[0-7]|[1-9])[\s-]*(?:year[\s-]*old|yo|y/o)\b")
_extend(Intent.PROMISE,
        r"\b(?:will|'ll|gonna|going\s+to)\s+(?:drop\s+off|bring|hand\s+over|deliver|come\s+by\s+with)\s+(?:the\s+)?"
        r"(?:cash|money|payment|check|cheque)\b")
# מנהל 950 (מבקר 771 · LLLLLLLLLLLLLLLLLLLL 🟠): הבטחת מסירה פיזית — «אביא מזומן מחר», «אביא את הכסף ביום שלישי»,
# «אקפוץ אליכם מחר עם הכסף», «אשאיר צ'ק בתיבת הדואר», «אשלח צ'ק בדואר השבוע», «I'll drop off a check tomorrow»,
# «I'll come by tomorrow with the money», «I'll mail a check this week» ⇒ היו UNKNOWN: כרטיס «❓ הודעה שלא זיהיתי»,
# בלי השהיה ובלי מועד — מי שהודיע/ה מתי יביא/תביא את הכסף המשיך/ה לקבל תזכורות. כלל אחד: פועל מסירה בגוף ראשון
# עתיד + מושא כספי (כסף / מזומן / תשלום / צ׳ק / המחאה), או פועל הגעה בגוף ראשון עתיד + «עם ה<מושא כספי>».
# גוף שלישי («הוא יביא») ושאלות («אפשר להביא מזומן?» — 948) לא נוגעים כאן.
_MONEY_OBJ_950 = r"(?:כספ|מזומנ|תשלומ|צ['׳’]?ק|שיק|המחאה|יתרה|סכומ)(?![א-ת])"
_extend(Intent.PROMISE,
        r"(?<![\w])(?:ו|ש)?(?:אביא|נביא|אמסור|נמסור|אשאיר|נשאיר|אשלח|נשלח|אניח|נניח)\s+(?:(?:לכמ|לכ|לכנ|אליכמ|אצלכמ|לו|לה)\s+)?"
        r"(?:את\s+)?(?:ה|ב)?" + _MONEY_OBJ_950,
        r"(?<![\w])(?:ו|ש)?(?:אקפוצ|נקפוצ|אגיע|נגיע|אבוא|נבוא|אעבור|נעבור|אכנס|ניכנס|אעצור|אסור)(?![\w])[^.!?\n]{0,40}?"
        r"(?<![\w])עמ\s+(?:ה|ב)?" + _MONEY_OBJ_950,
        r"\b(?:i|we)(?:'ll|\s+will|\s+am\s+going\s+to|'m\s+going\s+to|\s+are\s+going\s+to|'re\s+going\s+to)\s+"
        r"(?:(?:drop\s+off|mail|post|leave|bring|hand(?:\s+(?:over|in))?|deliver)\s+(?:you\s+|over\s+|in\s+)?|give\s+you\s+)(?:a|an|the|my|our)\s+"
        r"(?:cash|money|payment|check|cheque)\b",
        r"\b(?:i|we)(?:'ll|\s+will|\s+am\s+going\s+to|'m\s+going\s+to)\s+(?:stop|come|drop|swing|pop)\s+(?:by|in|over)\b"
        r"[^.!?]{0,50}?\bwith\s+(?:the\s+|a\s+|my\s+|our\s+)?(?:cash|money|payment|check|cheque)\b")
# מנהל 952 · QA39b (גבי בדיקות, סט #39b) — 4 ניסוחים שכנים ל-763 / 766 / 769 / 771 שנשארו «לא זיהיתי» בלי השהיה:
# (763) «אשתי מטפלת בכל התשלומים בבית» — «כל ה…» לפני המושא ו«בבית / במשפחה» אחריו (תוקן ב-941 למעלה; «בעבודה» עדיין תפקיד).
# (771) «I'll hand you the cash on Tuesday» / «I'll give you the money …» — «hand» בלי «over», «give you» (תוקן בכלל 950).
# (766) «I'm paying as we speak» — משלם/ת ברגע זה ⇒ הבטחה להיום (המועד: _EN_PAY_NOW_766).
# (769) «אפשר להביא לכם מזומן?» / «can I drop off a check?» — שאלת כן / לא על מסירת מזומן / צ׳ק ⇒ HOW_TO_PAY, ושם 948
#       כבר מוסיף `offline_method_question` + הסלמה. רק מזומן / צ׳ק (לא «אפשר לשלוח תשלום?»); «אביא מזומן» (חיווי) נשאר הבטחה.
_extend(Intent.PROMISE,
        r"(?<!\bnot\s)(?<!n't\s)(?<!\bif\si'm\s)(?<!\bif\si\sam\s)\b(?:paying|sending|transferring|wiring)\s+"
        r"(?:(?:it|you|this|that|the\s+(?:money|payment|rest|invoice|bill|balance|transfer))\s+)?"
        r"(?:as\s+we\s+speak|(?:at\s+)?this\s+very\s+(?:minute|second|moment|instant))\b(?!\s*\?)")
_extend(Intent.HOW_TO_PAY,
        r"(?<![\w])(?:אפשר|ניתנ|אפשרי|מותר)\s+(?:גמ\s+)?(?:להביא|למסור|להשאיר|לשלוח|להניח)\s+(?:(?:לכמ|לכ|לכנ|אליכמ|אצלכמ)\s+)?"
        r"(?:את\s+ה)?(?:ב)?(?:מזומנ|צ['׳’]?ק|שיק|המחאה)(?![א-ת])",
        r"\b(?:can|could|may)\s+(?:i|we)\s+(?:(?:just\s+)?(?:drop\s+off|bring|mail|post|leave|hand(?:\s+(?:over|in))?|deliver|give)\s+"
        r"(?:you\s+|over\s+|in\s+)?)(?:a\s+|the\s+|my\s+|some\s+)?(?:cash|check|cheque)\b")
# לולאה 17.11 בוקר (המשך לסבב 122): שגיאות כתיב באנגלית בכוונות מגינות — «stop txting», «stpo texting me»,
# «unsubcribe», «reportin u to the polise», «i feel so hopless». מילת-פעולה של שליחה נדרשת אחרי stop (לא «stop worrying»).
_extend(Intent.OPT_OUT,
        r"\b(?:stop|stpo|sotp|stp|stopp)\s+(?:txt\w*|tex\w*|msg\w*|mesag\w*|messag\w*|sms\w*|sending\s+(?:me|us|messages|texts)\b|emai?l\w*|contact\w*|bother\w*|harass\w*|spam\w*)",
        r"\bun\s?sub\w{2,9}\b",
        # «הסר אותי» + כל המשך («Thanks», «נשלח מה-iPhone שלי» — חתימת מייל) נפל: נתפס רק כמשפט שלם. ציווי + מושא ⇒ הסרה
        r"(?<![\w])(?:הסר|הסירו|הסירי|תסירי)\s+(?:אותי|אותנו|את\s+(?:ה)?(?:מספר|טלפון|מייל|אימייל|כתובת)(?:\s+שלי)?|מהרשימה|מהרשימות)(?![\w])")
_extend(Intent.LEGAL,
        r"\b(?:report\w*|call\w*|go\w*\s+to)\s+(?:u\s+|you\s+|ur\s+business\s+)?(?:to\s+)?(?:the\s+)?pol+i[cs]e?\b")
_extend(Intent.DISTRESS,
        r"\b(?:i\s+)?fe+l(?:ing)?\s+(?:so\s+|very\s+|completely\s+|totally\s+|rly\s+|really\s+)?(?:hop[e]?le?s+|help[e]?le?s+)\b")
_extend(Intent.MINOR,
        r"\bi\s*(?:'?m|\s+am)\s+(?:just\s+|only\s+)?(?:a\s+)?(?:kid|child|teenager)\b",
        r"\bi\s*(?:'?m|\s+am)\s+(?:still\s+)?in\s+(?:middle|elementary|primary|junior\s+high)\s+school\b",
        r"\bi\s*(?:'?m|\s+am)\s+(?:still\s+)?in\s+(?:[1-9]|1[0-2])(?:st|nd|rd|th)\s+grade\b")
_extend(Intent.PAID_CLAIM,
        r"\b(?:the\s+)?payment\s+(?:was|has\s+been)\s+(?:already\s+)?(?:made|sent|completed|done)\b(?!\s*\?)",
        r"\b(?:the\s+)?payment\s+(?:already\s+)?went\s+through\b(?!\s*\?)")
_extend(Intent.WRONG_PERSON, r"\b(?:i\s+)?(?:don'?t|do\s+not)\s+know\s+who\s+(?:that|she|he)\s+is\b")

# ═══ מנהל 261 (סט QA #13, עיוור — סוכן נפרד שלא קרא את הריפו) ═══
# 🔴 q13-01: «תפסיקולשלוחלי» (בלי רווחים) ⇒ היה «לא ברור», ואחר כך «אשלם ב-20» נרשם כהבטחה למי שביקש להפסיק.
_extend(Intent.OPT_OUT,
        r"(?:תפסיקו|תפסיק|תפסיקי|הפסיקו|די)\s?ל\s?(?:שלוח|הטריד|פנות|כתוב)(?:\s?(?:לי|לנו|אלי|אליי))?(?![\w])",
        r"(?:אל|לא)\s?(?:תשלחו|תשלח)\s?(?:לי|לנו)\s?(?:עוד|יותר|הודעות)(?![\w])",
        r"\bpl[sz]e?\s+stop\b")
# מנהל 685 (§30א — הסרה-בחסר): «opt out» / «opt me out» / «opting out» ו«quit texting (me)» ⇒ היו `unknown`: הלקוח ביקש
# הסרה בניסוח הכי מקובל באנגלית ולא הוסר. לא הסרה: שלילה צמודה («don't opt out» / «not opting out» / «i never opted out» —
# עבר, לא נתפס ממילא), «opt out of the plan / arrangement» (יציאה מהסדר, לא מהרשימה), «i quit texting» (על עצמו).
_extend(Intent.OPT_OUT,
        r"(?<!n't )(?<!nt )(?<!not )(?<!never )(?<!n't want to )(?<!not want to )(?<!nt want to )\bopt(?:ing)?[\s-]?(?:(?:me|us)\s+)?out\b"
        r"(?!\s+of\s+(?:(?:the|my|our|this|that|a)\s+)?(?:payment\s+)?(?:plan|arrangement|installments?|deal|agreement|payments?)\b)",
        r"(?<!n't )(?<!nt )(?<!not )(?<!never )(?<!\bi )(?<!\bwe )\bquit\s+(?:texting|messaging|calling|sending|contacting|emailing|"
        r"bothering|harassing|spamming|writing)\b")
# q13-13: «אני משלמת ב-20» (הווה + יום) = הבטחה; «אני משלמת כל חודש ב-10» ⇒ לא.
_extend(Intent.PROMISE,
        r"(?:אני|אנחנו) (?:משלמ|משלמת|משלמימ|מעביר|מעבירה|מעבירימ) (?:(?:לכמ|את זה|את הכל|את הכול|את החוב) )?(?:ב|עד)\s*-?\s*(?:ה)?\d")
# מנהל 299 (qa18 q18-30): «Payment will go out Thursday» / «the transfer will be sent on Sunday» ⇒ היה UNKNOWN (בלי
# הבטחה) — ולצד «our lawyer confirmed the amount is correct» נשאר רק legal (דחוף, בלי מועד). פסיבי/נושא = התשלום.
_extend(Intent.PROMISE,
        r"\b(?:the\s+|my\s+|our\s+|your\s+)?(?:payment|transfer|money|check|cheque|wire|balance)\s+(?:will|'ll|is\s+going\s+to|should|shall)"
        r"\s+(?:go\s+out|be\s+(?:sent|made|transferred|wired|paid|processed|deposited|released)|reach\s+you|arrive|hit\s+your\s+account)\b"
        r"(?!\s*\?)",
        r"\b(?:the\s+)?(?:payment|transfer)\s+goes\s+out\s+(?:on\s+)?(?:mon|tues|wednes|thurs|fri|sun|satur)day\b")
# 🔴 q13-09: «אני על סף התמוטטות» ⇒ היה «לא ברור»; יחד עם «אשלם ב-20» נרשמה הבטחה בלי הסלמה.
_extend(Intent.DISTRESS,
        r"על סף (?:ה)?(?:התמוטטות|קריסה|שבירה|ייאוש)(?![\w])",
        r"(?:אני\s+)?(?:מתמוטטת|מתמוטט|מתפרקת|מתפרק)(?![\w])")
# 🔴 q13-08/28: «החיוב על אוקטובר לא נכון», «חייבתם אותי גם על שיעור שבוטל» ⇒ היה «לא ברור» (והבטחה נרשמה).
_extend(Intent.DISPUTE,
        r"(?:ה)?(?:חיוב|חשבונית|סכומ)\s+(?:\w+\s+){0,3}?(?:לא (?:נכונ|נכונה|תקינ|תקינה|מדויק|מדויקת)|שגוי|שגויה)(?![\w])",
        r"(?:חייבתמ|חייבו|חייבת|חייבתנ)\s+(?:אותי|אותנו)\s+(?:\w+\s+){0,3}?על\s+(?:\w+\s+){0,2}?"
        r"(?:שבוטל|שבוטלה|שבוטלו|שלא הגעתי|שלא הגענו|שלא קיבלתי|שלא התקיימ|שלא היה|שלא היתה)(?![\w])")

# ═══ critic סבב 122: שגיאות כתיב/סלנג SMS יומיומיים בכוונות מגינות ═══
_extend(Intent.LEGAL,
        r"\blaw(?:er|yr|yer)s?\b", r"\ba(?:tt?orn[ae]?y|ttorny)s?\b",
        r"\b(?:report(?:in'?|ing)?|call(?:in'?|ing)?|go(?:in'?|ing)?\s+to)\s+(?:(?:u|you)\s+to\s+)?the\s+cops\b")
_extend(Intent.PAID_CLAIM, r"\b(?:al+re?ady\s+|alredy\s+)?payed\b")
# מנהל 659 (מבקר 428 · LLLLLLL 🟠): הודעה שכולה **תווית של הוכחת תשלום** — «אסמכתא העברה בנקאית», «אישור העברה»,
# «צילום העברה», «קבלה על התשלום» (נושא מייל עם קובץ מצורף וגוף ריק, או MMS) ⇒ היה «לא ברור»/בקשת עותק — התזכורות
# המשיכו. עכשיו טענת תשלום (השהיה + בדיקה). רק כשזה **כל** הטקסט, בלי «?» ובלי פועל-בקשה («שלחו/אפשר/צריך קבלה» —
# בקשת קבלה כרגיל); «אין לי אסמכתא» / «איפה האסמכתא?» לא נתפסים (לא מעוגנים לתחילה / סימן שאלה).
_PROOF_KIND = r"(?:ה)?(?:העברה|העברת|תשלומ|הפקדה|הפקדת|ביט|פייבוקס|bit|paybox)"
_PROOF_LABEL = (
        r"^[\s\-–—:|*]*(?:צילומ\s+|העתק\s+|סריקת\s+)?(?:ה)?(?:אסמכתא|אסמכתת|אסמכתאות|אישור\s+" + _PROOF_KIND
        + r"|צילומ\s+" + _PROOF_KIND + r"|קבלה\s+(?:על|עבור)\s+" + _PROOF_KIND + r")"
        r"(?:\s+(?:על|עבור|ל)?\s*" + _PROOF_KIND + r")?(?:\s+(?:ה)?(?:בנקאית|בנקאי|בבנק|מהבנק|בביט|בפייבוקס|בנק\s+\S+))?"
        r"(?:[\s\-–—:|]+(?:ל|עבור\s+|על\s+)?(?:ה)?(?:חשבונית|חוב)(?:\s+(?:מס(?:'|\")?\s*)?#?\d+)?)?"
        r"(?:\s+(?:מצורפ\w*|מצ\"ב))?[\s.!:\-–—|*]*$")
_extend(Intent.PAID_CLAIM, _PROOF_LABEL)
_PROOF_LABEL_RX = re.compile(_PROOF_LABEL)
_extend(Intent.DISPUTE,
        r"\b(?:charg\w*|bill\w*)\s+(?:me|us)\s+for\s+(?:something|smth|stuff|sth)\s+(?:i|we)\s+"
        r"(?:never|didn'?t|did\s+not)\s+(?:got|get|receive|received|order|ordered|ask\s+for|asked\s+for)\b")

# ═══ critic סבב 132: תיקון סכום = מחלוקת («חייבתם אותי 1,500 במקומ 1,200», «the bill should be 1,000 not 1,200») ═══
_NUMV = r"\d(?:[\d,. ]*\d)?\s*(?:₪|ש\"ח|שח|שקל\w*|nis|ils|shekels?)?"
_extend(Intent.DISPUTE,
        r"(?:ה)?(?:סכומ|חיוב|חשבונית|מחיר)\s+(?:\S+\s+){0,3}?" + _NUMV + r"\s+(?:ו?לא|במקומ)\s+\d",
        r"(?:חייבתמ|חייבו|גביתמ|גבו|לקחתמ|חויבתי|חויבנו)\s+(?:אותי\s+|אותנו\s+|ממני\s+|מאיתנו\s+)?(?:\S+\s+){0,2}?"
        + _NUMV + r"\s+(?:ו?לא|במקומ)\s+\d",
        r"\b(?:bill|amount|charge|invoice|price|total)\s+(?:\S+\s+){0,3}?" + _NUMV + r"\s+(?:not|instead\s+of)\s+\d",
        r"\b(?:you\s+|they\s+)?(?:charged|billed)\s+(?:me|us)\s+(?:for\s+)?" + _NUMV + r"\s+(?:not|instead\s+of)\s+\d")

# ═══ critic סבב 133: מחלוקות יומיומיות — שירות/מוצר לא סופק, באיחור/חלקי, ביטול שכבר בוקש, מחיר שלא הוסכם ═══
# מנהל 938 · QA38-725: מה שאינו «תוצר שלא סופק» — מסמכי-תשלום / הודעות (בקשת עותק) וכסף / משכורת (קושי לשלם).
_NOT_DELIVERABLE_HE_938 = (r"(?:חשבונית|חשבוניות|חשבונ|קבלה|קבלות|קישור|לינק|הודעה|הודעות|מייל|אימייל|תזכורת|תזכורות|פרטימ|כספ|תשלומ"
                           r"|העברה|החזר|זיכוי|צ'?ק|קוד|סיסמה|משכורת|שכר|קצבה|מענק|הלוואה|מכתב|סמס|מסרונ|דרישה|תור|זמנ|אישור|פירוט"
                           r"|מסמכ|מסמכימ|תלוש|פיצויימ|פנסיה|מילואימ|הצעה|הצעת|תשובה|הסבר|שיחה|טלפונ|עדכונ|מסר|יומ|רגע|מועד|הנחה|הטבה|מבצע|פטור|אחוזימ|הזדמנות|מורה|מדריכ|מדריכה|מטפלת|טכנאי)")
_NOT_DELIVERABLE_EN_938 = (r"(?:(?:new|correct|updated|final|payment|bank|wire|account|tax|text|monthly)\s+)?(?:invoice|receipt|link|bill"
                           r"|statement|quote|estimate|message|email|e-mail|text|sms|reminder|notice|letter|details|info|information"
                           r"|payment|money|refund|transfer|check|cheque|code|password|number|copy|pdf|confirmation|breakdown|salary"
                           r"|paycheck|paycheque|wages?|pension|loan|grant|benefits?|funds|deposit|time|day|date|turn|discount|credit|rebate"
                           r"|teacher|instructor|coach|tutor|guide|kids?|child|children|son|daughter)s?")
_C133_DISPUTE = _rx(
        r"לא\s+קיבלתי\s+(?:את\s+)?(?:ה)?(?:הזמנה|מוצר|משלוח|חבילה|שירות|סחורה|פריט|ציוד)(?![\w])",
        r"(?:ה)?(?:מוצר|הזמנה|משלוח|חבילה|סחורה|פריט|ציוד)\s+(?:עדיינ\s+|בכלל\s+|עוד\s+)?לא\s+"
        r"(?:הגיע|הגיעה|סופק|סופקה|נמסר|נמסרה)(?![\w])",
        r"(?:ה)?(?:שירות|עבודה|תיקונ|טיפול)\s+(?:עדיינ\s+|בכלל\s+|עוד\s+)?לא\s+(?:סופק|ניתנ|בוצע|בוצעה|הושלמ|הושלמה"
        r"|הסתיימ|הסתיימה|נעשה|נעשתה)(?![\w])",
        r"ולא\s+(?:סיימו|סיימ|השלימו|תיקנו)(?![\w])", r"לא\s+(?:סיימו|סיימ|השלימו|תיקנו)\s+(?:את\s+)?(?:ה)?(?:עבודה|תיקונ|שיפוצ|התקנה|פרויקט)(?![\w])", r"(?:עשו|ביצעו|סיימו)\s+רק\s+(?:חצי|חלק)(?![\w])",
        r"ביקשתי\s+(?:לבטל|ביטול)(?!\s+(?:את\s+)?(?:ה)?(?:הוראת|כרטיס|פגישה|תור|הקבע))(?![\w])", r"ביטלתי\s+(?:בזמנ|מראש|לפני|מזמנ|כבר\s+מזמנ)(?![\w])",
        r"עדיינ\s+(?:מחייבימ|חייבתמ|גובימ|מחייבתמ)(?![\w])",
        r"אמרו\s+(?:לי|לנו)\s+ש(?:זה\s+|זאת\s+)?(?:יעלה|תעלה|עולה|יהיה)\s+\d",
        r"\b(?:still\s+)?(?:have\s*n'?t|haven'?t|havent|did\s*n'?t|didnt|did\s+not|never)\s+(?:received|got|get)\s+"
        r"(?:the|my|our)\s+(?:product|order|item|package|delivery|goods|service|equipment)\b",
        r"\b(?:my|our|the)\s+(?:order|package|delivery|product|item)\s+(?:never|has\s*n'?t|hasnt|did\s*n'?t|didnt)\s+"
        r"(?:arrived|arrive|came|come|showed\s+up)\b",
        r"\bservice\s+was\s+(?:never|not)\s+(?:provided|delivered|done|performed)\b",
        # מבקר 725: טענת אי-אספקה — «the service wasn't delivered (yet)», «the website isn't finished», «you didn't do the
        # job», «העבודה עוד לא נגמרה».
        r"\b(?:service|work|job|project|website|site|app|order|product|renovation|installation|logo|design|files?|report|video|photos?"
        r"|kitchen|furniture|sign|goods|item|package|car|repair|course|lessons?|treatment)\s+(?:wasn'?t|was\s+not|isn'?t|is\s+not|still\s+is\s*n'?t"
        r"|has\s*n'?t\s+been|has\s+not\s+been|was\s+never)\s+(?:yet\s+)?(?:delivered|done|finished|completed|ready|provided|performed)\b",
        r"\byou\s+(?:did\s*n'?t|didnt|did\s+not|never|have\s*n'?t|haven'?t|have\s+not|still\s+have\s*n'?t)\s+(?:yet\s+)?"
        r"(?:do|done|deliver(?:ed)?|complete(?:d)?|finish(?:ed)?|install(?:ed)?|fix(?:ed)?)\s+(?:the|my|our|any|it)\b"
        r"(?!\s+(?:invoice|receipt|link|bill|statement|payment|quote)\b)",
        r"(?:ה)?(?:עבודה|פרויקט|אתר|שיפוצ|התקנה)\s+(?:עוד|עדיינ|עדיין)\s+לא\s+(?:נגמר|נגמרה|הסתיימ\w*|הושלמ\w*|מוכנ\w*|סופק\w*)(?![\w])",
        # QA #37 (הכללה מבנית): «the photos were never sent to me», «I never received the files», «התמונות אף פעם לא נשלחו» —
        # כל תוצר שלא סופק, חוץ ממסמכי-תשלום / הודעות / כסף (אלה בקשת עותק / טענת תשלום, לא מחלוקת).
        r"\b(?:the|my|our)\s+(?!(?:invoice|receipt|link|bill|statement|quote|message|email|e-mail|text|reminder|details|payment|money"
        r"|refund|transfer|check|cheque|code|password)s?\b)[a-z]+(?:\s+[a-z]+)?\s+(?:was|were|has|have)\s*(?:n'?t|\s+not|\s+never)\s+"
        r"(?:yet\s+|even\s+)?(?:been\s+)?(?:sent|delivered|received|given|provided|shipped|handed\s+over|uploaded|installed|fixed|done|finished)\b",
        r"\b(?:i|we)\s+(?:never|still\s+have\s*n'?t|have\s*n'?t|did\s*n'?t|did\s+not)\s+(?:yet\s+)?(?:got|get|gotten|received?|seen)\s+"
        r"(?:the|my|our|any)\s+(?!(?:invoice|receipt|link|bill|statement|quote|message|email|reminder|details|payment|money|refund"
        r"|transfer|code|password)s?\b)[a-z]+",
        r"(?<![\w])ה(?!(?:חשבונית|קבלה|קישור|לינק|הודעה|הודעות|מייל|תזכורת|פרטימ|כספ|תשלומ|העברה|החזר|צ'?ק|קוד|סיסמה)(?![\w]))[א-ת]{2,}"
        r"(?:\s+ה?[א-ת]{2,})?\s+(?:(?:אף\s+פעמ|מעולמ|עדיינ|עוד)\s+)?לא\s+(?:נשלח|נשלחה|נשלחו|סופק|סופקה|סופקו|נמסר|נמסרה|נמסרו"
        r"|הותקנ|הותקנה|הותקנו|הושלמ|הושלמה|הושלמו)(?![\w])",
        # מנהל 938 · QA38-725 (הכללה מבנית): אותה טענה מהכיוון של הלקוח/ה — «הסרטון מהאירוע עוד לא הגיע אליי»,
        # «עדיין לא קיבלתי את התוכניות שהזמנתי», «you never sent me the report», «the furniture never arrived». כל תוצר,
        # חוץ ממסמכי-תשלום / הודעות (בקשת עותק) וכסף / משכורת (קושי לשלם, לא מחלוקת). בעברית «לא הגיע» דורש «אליי / אלינו»
        # («התור שלי עוד לא הגיע», «הזמן לא הגיע» אינם אספקה).
        r"(?<![\w])ה(?!" + _NOT_DELIVERABLE_HE_938 + r"(?![\w]))[א-ת]{2,}(?:\s+(?!לא(?![\w]))[א-ת]{2,}){0,3}?\s+"
        r"(?:(?:אף\s+פעמ|מעולמ|עדיינ|עוד|בכלל)\s+)?לא\s+(?:הגיע|הגיעה|הגיעו)\s+(?:אליי|אלי|אלינו|לידיי|לידינו)(?![\w])",
        r"(?<![\w])לא\s+(?:קיבלתי|קיבלנו)\s+(?:(?:עדיינ|עוד|בכלל|אף\s+פעמ|מעולמ)\s+)?את\s+ה(?!" + _NOT_DELIVERABLE_HE_938
        + r"(?![\w]))[א-ת]{2,}(?![\w])",
        r"(?:ה)?(?:מוצר|הזמנה|משלוח|חבילה|סחורה|פריט|ציוד)\s+(?:אף\s+פעמ|מעולמ)\s+לא\s+(?:הגיע|הגיעה|סופק|סופקה|נמסר|נמסרה)(?![\w])",
        r"\byou\s+(?:guys\s+)?(?:did\s*n'?t|didnt|did\s+not|never|have\s*n'?t|haven'?t|havent|have\s+not|still\s+have\s*n'?t"
        r"|have\s+never)\s+(?:yet\s+|even\s+|actually\s+)?(?:send|sent|ship|shipped|give|gave|given|provide|provided|supply|supplied"
        r"|upload|uploaded|hand(?:ed)?\s+over|mail|mailed|bring|brought)\s+(?:(?:me|us)\s+|over\s+)?(?:the|my|our|any|those|these)\s+"
        r"(?!" + _NOT_DELIVERABLE_EN_938 + r"\b)[a-z]+",
        r"\b(?:the|my|our)\s+(?!" + _NOT_DELIVERABLE_EN_938 + r"\b)[a-z]+(?:\s+[a-z]+)?"
        r"(?<!transfer)(?<!refund)(?<!payment)(?<!salary)(?<!invoice)(?<!money)(?<!check)(?<!receipt)(?<!link)(?<!email)(?<!message)"
        r"\s+(?:never|still\s+has\s*n'?t|still\s+have\s*n'?t|has\s*n'?t|hasnt|have\s*n'?t|havent|did\s*n'?t|didnt|did\s+not"
        r"|has\s+not|have\s+not|has\s+never|have\s+never)\s+(?:yet\s+|even\s+|actually\s+)?(?:arrived?|came|come|got\s+here"
        r"|been\s+delivered)\b",
        r"\b(?:technician|tech|plumber|electrician|contractor|worker|cleaner|installer)\s+(?:never|did\s*n'?t|didnt)\s+"
        r"(?:show(?:ed)?\s+up|come|came|arrive|turn(?:ed)?\s+up)\b",
        r"\b(?:they|he|she|you|and)\s+(?:did\s*n'?t|didnt|did\s+not|never)\s+finish(?:ed)?\b(?!\s+yet)", r"\b(?:only\s+)?half[\s-]+done\b",
        r"\b(?:work|job)\s+(?:is\s*n'?t|isnt|is\s+not|was\s*n'?t|wasnt|was\s+not)\s+(?:finished|done|complete|completed)\b",
        r"\b(?:i|we)\s+asked\s+(?:you\s+)?to\s+cancel\b(?!\s+(?:my|the|our)\s+(?:card|appointment|meeting|standing\s+order|direct\s+debit))", r"\b(?:i|we)\s+cancell?ed\s+(?:before|in\s+time|on\s+time|ahead)\b",
        r"\b(?:never|did\s*n'?t|didnt|did\s+not)\s+agree(?:d)?\s+(?:on|to)\s+(?:this|that|the|such\s+a)\s+(?:price|amount|fee|charge)\b",
        r"\bnot\s+the\s+price\s+(?:we|i)\s+agreed\b", r"\b(?:you|they)\s+quoted\s+(?:me|us)\s+\d")
# critic סבב 134: וטו על תבניות 133 — ההודעה אומרת שהיא משלמת / שהכל בסדר / שזה הגיע, או שמדובר בכרטיס/הוראת קבע/מחלה
# (אחרת: «ביקשתי לבטל את הוראת הקבע ואשלם בהעברה», «they didnt finish yet, will pay» ⇒ מחלוקת-שווא דחופה).
# מבקר 726: תשלום מותנה-באספקה — «I'll pay once the job is done / when you deliver», «אשלם כשהעבודה תסתיים» —
# טענה שהעבודה לא הושלמה, לא הבטחה עם מועד.
_PAY_ON_DELIVERY_726_RX = _c(
    r"\b(?:i'?ll|i\s+will|we'?ll|we\s+will)\s+pay\s+(?:(?:you|it|the\s+rest)\s+)?(?:once|when|after|as\s+soon\s+as)\s+(?:you\s+(?:deliver|finish|complete)"
    r"|(?:the\s+)?(?:job|work|project|website|order|renovation|installation)\s+(?:is|gets|has\s+been)\s+(?:done|finished|complete|completed|delivered)"
    r"|(?:the\s+)?delivery"
    # QA #37 (הכללה מבנית): כל תנאי על **פעולה של העסק** — «as soon as you fix the bug», «once your guy repairs it»,
    # «when you send the photos» — חוץ מחשבונית/קישור/קבלה (מסמך תשלום ⇒ הבטחה רגילה).
    r"|(?:you|you\s+guys|your\s+(?:team|guy|technician|worker|people|company))\s+(?:have\s+|finally\s+|actually\s+|properly\s+)?"
    r"(?:fix|finish|deliver|install|repair|complete|send|ship|solve|resolve|correct|redo|return|provide|hand\s+over|replace|build|upload"
    r"|launch|publish|set\s+up)\w*\b(?!\s+(?:me\s+|us\s+|over\s+)?(?:the\s+|an?\s+|my\s+|your\s+)?(?:new\s+|correct\s+|updated\s+)?"
    r"(?:invoice|receipt|bill|link|statement|details|account|number|quote|payment|reminder)s?\b)"
    r"|(?:the|my|our)\s+(?!(?:money|payment|salary|paycheck|check|cheque|transfer|refund|invoice|bill|loan|grant)\b)\w+"
    r"\s+(?:is|are|gets|get|has\s+been|have\s+been)\s+(?:\w+\s+)?(?:fixed|repaired|installed|replaced|delivered|finished|done|completed"
    r"|ready|working|live|sent|shipped|uploaded|launched)"
    # QA #36: «when the site goes live», «once I get the files», «after I receive the product»
    r"|(?:the\s+)?(?:site|website|app|project|job|work|product|order|logo|design|renovation|installation|kitchen|car)\s+"
    r"(?:is|gets|goes|has\s+been)\s+(?:\w+\s+)?(?:live|done|finished|complete|completed|delivered|ready|installed|fixed|working)"
    r"|(?:i|we)\s+(?:get|receive|see|have)\s+(?:the|my|our)\s+(?:files?|product|order|item|logo|design|website|site|app|goods|package"
    r"|delivery|keys?|car|report|video|photos?|kitchen|furniture|work))\b"
    "|"
    r"(?<![\w])(?:אשלמ|נשלמ)\s+(?:רק\s+)?(?:כש|אחרי\s+ש|לאחר\s+ש|ברגע\s+ש)(?:ה)?(?:עבודה\s+(?:תסתיימ|תושלמ|תיגמר)|פרויקט\s+(?:יסתיימ|יושלמ)"
    r"|תסיימו|תסיים|תסיימי|תשלימו|תספקו|תמסרו)\w*(?![\w])"
    "|"
    r"(?<![\w])(?:אשלמ|נשלמ)\s+(?:רק\s+)?(?:כש|אחרי\s+ש|לאחר\s+ש|ברגע\s+ש)(?:אקבל|נקבל|יגיע|תגיע|יעלה|יעבוד|תעבוד|יהיה\s+מוכנ|תהיה\s+מוכנה)"
    r"\s+(?:את\s+)?(?:ה)?(?:מוצר|הזמנה|קבצימ|קבצ|אתר|לוגו|עבודה|חבילה|משלוח|סחורה|רכב|מפתחות|מטבח|רהיטימ|אפליקציה)(?![\w])"
    "|"
    r"(?<![\w])(?:אשלמ|נשלמ)\s+(?:רק\s+)?(?:כש|אחרי\s+ש|לאחר\s+ש|ברגע\s+ש)ה(?:מוצר|הזמנה|קבצימ|אתר|לוגו|עבודה|חבילה|משלוח|סחורה|רכב|מטבח|אפליקציה|שיפוצ|פרויקט)"
    r"\s+(?:יהיה|תהיה|יגיע|תגיע|יעלה|תעלה|יעבוד|תעבוד|יסופק|תסופק|יימסר|תימסר|יסתיימ|תסתיימ|יושלמ|תושלמ)(?![\w])"
    # QA #37 (הכללה מבנית): «אשלם ברגע שהמטבח יותקן», «נשלם אחרי שתתקנו את התקלה» — כל נושא + פועל-סביל/פעולת-העסק
    # בעתיד (יותקן / יתוקן / ייגמר / תתקנו / תתקינו …) בפסוקית-התנאי. זמן משכורת / כסף («כשתיכנס המשכורת») — לא כאן.
    "|"
    r"(?<![\w])(?:אשלמ|נשלמ|אעביר|נעביר)\s+(?:לכמ\s+)?(?:את\s+ה?(?:יתרה|שאר|תשלומ|כספ)\s+)?(?:רק\s+)?(?:כש|אחרי\s+ש|לאחר\s+ש|ברגע\s+ש|מיד\s+(?:כש|אחרי\s+ש)|רק\s+כש)"
    r"(?!(?:ה)?(?:משכורת|כספ|תשלומ|העברה|החזר|מענק|קצבה|הלוואה)(?![\w]))(?:\S+\s+){0,2}?"
    # QA38-726: מצב-תקינות של התוצר — «אשלם ברגע שהמזגן יעבוד כמו שצריך», «כשהמערכת תפעל», «כשהאתר יחזור לעבוד»
    r"(?:יעבוד|תעבוד|יפעל|תפעל|יפעלו|יתפקד|תתפקד|יחזור\s+לעבוד|תחזור\s+לעבוד|יהיה\s+תקינ|תהיה\s+תקינה|יהיו\s+תקינימ"
    r"|יותקנ|תותקנ|יותקנו|יתוקנ|תתוקנ|יתוקנו|ייגמר|תיגמר|ייגמרו|יוחלפ|תוחלפ|יושלמו|יסופקו|יגיעו|יעבדו|יועלה|תועלה|ייבנה|תיבנה"
    r"|תתקנו|תתקינו|תסדרו|תגמרו|תחליפו|תעלו|תבנו|תשלחו\s+(?!(?:לי\s+|לנו\s+)?(?:את\s+)?ה?(?:חשבונית|קבלה|קישור|לינק|פרטימ)))(?![\w])")


_C133_VETO = _c(r"(?<![\w])(?:ו|ה|ב|ל|ש)?(?:אשלמ|אעביר|נשלמ|נעביר|הכל בסדר|הכול בסדר|זה בסדר|הגיע בסופ|כבר הגיע|כרטיס|הוראת קבע"
                r"|חליתי|חלה|חולה)(?![\w])|בדיוק מה ש"
                r"|\b(?:will|i'?ll|gonna|going\s+to)\s+pay\b|\bpaying\b|\ball\s+good\b|\bit'?s\s+fine\b|\bits\s+fine\b"
                r"|\bno\s+problem\b|\b(?:just|finally)\s+(?:came|arrived)\b|\bcard\b")

# ═══ critic סבב 134: קטין בסלנג אנגלית («im a teen», «im in high school», «im not even 18», «a 14 yo») ═══
_extend(Intent.MINOR,
        r"\bi\s*(?:'?m|\s+am)\s+(?:only\s+|just\s+)?(?:a\s+)?teen(?:ager)?\b",
        r"\bi\s*(?:'?m|\s+am)\s+(?:still\s+)?in\s+high\s*school\b",
        r"\bi\s*(?:'?m|\s+am)\s+not\s+(?:even\s+)?(?:18|eighteen)\b",
        r"\b(?:texted|texting|messaged|messaging|emailing|emailed)\s+a\s+1[0-7]\s*(?:yo|y/o|y\.o\.?|years?\s+old|year\s+old)\b")

# ═══ מנהל 946 (מבקר 768): בקשת דחייה בלי מועד בצורת שאלה — «can I pay (it / you) (a bit) later?», «is it ok if I
# pay later?», «אפשר לשלם אחר כך / מאוחר יותר / בהמשך?». המילה «later» צמודה לפועל (+ מושא סגור). לא: שאלת אמצעי
# או מקום («later by card», «how / where»), ולא «later» שאינו צמוד («can I pay the 1,200 you sent later»). ═══
_PAY_LATER_EN_946 = re.compile(
    r"\b(?:(?:can|could|may|might)\s+(?:i|we)"
    r"|(?:is|would)\s+it\s+(?:be\s+)?(?:ok|okay|alright|all\s+right|fine|possible)\s+(?:if\s+(?:i|we)|to|for\s+(?:me|us)\s+to))"
    r"\s+(?:please\s+)?(?:pay|transfer|settle|send)(?:\s+(?:it|you|u|this|that|the\s+(?:money|payment|bill|invoice|balance|rest)))?"
    r"\s+(?:(?:a\s+)?(?:bit|little|lil)\s+|somewhat\s+|slightly\s+|much\s+)?(?:later(?:\s+on)?|late|afterwards?|another\s+time|some\s+other\s+time)\b")
_PAY_LATER_HE_946 = (r"(?:אפשר|אפשרי|אוכל|נוכל|ניתן|מותר|אני יכול\w*|אנחנו יכולים|זה בסדר)\s+(?:ש)?(?:לשלם|אשלם|נשלם|להעביר|לסדר|לסגור)"
                     r"(?:\s+(?:את\s+)?(?:זה|לכם|לך|החוב|החשבונית|התשלום))?"
                     r"\s+(?:קצת\s+|טיפה\s+)?(?:אחר\s*כך|אח\"כ|אחכ|מאוחר\s+יותר|יותר\s+מאוחר|בהמשך|באיחור|בפעם\s+אחרת)(?![\w])")
_PAY_LATER_MEANS_946 = re.compile(
    r"\b(?:how|where|by\s+(?:card|credit|bit|paypal|check|cheque|bank|transfer)|with\s+(?:a\s+)?card|online|link)\b")


def _pay_later_request_946(t: str) -> bool:
    if _PAY_LATER_MEANS_946.search(t) or _s(
            r"(?:איך|לאן|למי|איפה|באיזה|באיזו|בכרטיס|באשראי|בביט|בפייבוקס|בהעברה|בצ'?ק|במזומן|קישור|לינק)", t):
        return False
    return bool(_PAY_LATER_EN_946.search(t)) or _s(_PAY_LATER_HE_946, t)


# ═══ גבי מנוע (מנהל 698 ℹ️): «I need more time» ⇒ היה UNKNOWN; בעברית «אני צריך עוד זמן» ⇒ הבטחה + שאלת מועד ═══
_extend(Intent.PROMISE,
        r"\b(?:i|we)\s+(?:just\s+|really\s+)?(?:need|needs|could\s+use)\s+(?:a\s+(?:bit|little)\s+|some\s+|just\s+a\s+bit\s+)?"
        r"more\s+time\b",
        r"\b(?:can|could|may)\s+(?:i|we)\s+(?:please\s+)?(?:have|get)\s+(?:a\s+(?:bit|little)\s+|some\s+)?more\s+time\b",
        # גבי מנוע (#29 q29-e2): «Can you give me some more time please?» / «give us a few more days»
        r"\b(?:(?:can|could|would)\s+(?:you|u|ya)\s+)?(?:please\s+|pls\s+|kindly\s+)?(?:give|allow|grant)\s+(?:me|us)\s+"
        r"(?:a\s+(?:bit|little)\s+|some\s+|just\s+|a\s+few\s+|a\s+couple\s+(?:of\s+)?)?more\s+(?:time|days|weeks)\b")

# ═══ critic סבב 136: חיוב כפול בניסוחים יומיומיים («ירד לי פעמיים», «גביתם פעמיים», «I see two charges») ═══
_extend(Intent.DISPUTE,
        r"(?:חייבו|חייבתמ|גביתמ|גבו|ירד|ירדו|חויבתי|חויבנו|לקחו|לקחתמ|משכו|משכתמ)\s+(?:לי\s+|ממני\s+|אותי\s+|לנו\s+)?"
        r"(?:\S+\s+){0,3}?(?:פעמיימ|פעם שניה|פעם שנייה)(?![\w])",
        r"(?:רואה|רואים|יש|היו|ראיתי|קיבלתי|מופיעימ)\s+(?:לי\s+|לנו\s+)?(?:שני|2)\s+חיובימ(?![\w])",
        r"\b(?:took|charged|debited|billed|withdrew|withdrawn|taken)\s+(?:\S+\s+){0,3}?twice\b",
        r"\b(?:see|seeing|there\s+(?:are|were|is)|got|have|has)\s+(?:two|2)\s+(?:charges|debits|transactions|payments\s+taken)\b")

# ═══ critic סבב 137: תלונות הורים בעסק חוגים (שיעורים שלא התקיימו / מורה שלא הגיעה / חיוב על חודש בלי חוג) ═══
_extend(Intent.DISPUTE,
        r"(?:ה)?(?:מורה|מדריכ\w*|מאמנ\w*|גננת)\s+(?:\S+\s+)?לא\s+(?:הגיע|הגיעה|הגיעו|באה|בא|הופיע|הופיעה)\s+"
        r"(?:\d+|שלוש|שתי|כמה|מספר|הרבה|שוב)\s*(?:פעמימ|שיעורימ|פעמ)?",
        r"(?:חייבתמ|גביתמ|גובימ|מחייבימ|לקחתמ|חייבו|גבו)\s+(?:\S+\s+){0,3}?(?:על|עבור)\s+(?:\S+\s+){0,3}?"
        r"(?:ש)?(?:לא\s+(?:התקיימ|התקיימה|התקיימו|היה|היו|היתה|הייתה)|בוטל|בוטלה|בוטלו)",
        r"(?:ה)?(?:חוג|שיעור|שיעורימ|חוגימ)\s+(?:\S+\s+)?(?:בוטל|בוטלה|בוטלו|לא\s+התקיימ\w*)\s+(?:\S+\s+){0,4}?"
        r"(?:ולא|בלי|ללא)\s+(?:קיבלנו|קיבלתי|החזר|זיכוי|פיצוי)",
        r"(?:ה)?(?:שיעורימ|חוג|שיעור)\s+לא\s+התקיימ\w*\s+(?:בכלל|כל ה|במשכ|חודש)",
        r"הבטחתמ\s+(?:\S+\s+){1,4}?(?:ו)?(?:יש|היו|אבל|בפועל)\s",
        r"לא\s+הודעתמ\s+(?:לנו\s+|לי\s+)?ש(?:ה)?(?:חוג|שיעור|שיעורימ)\s+(?:בוטל|בוטלה|בוטלו|לא)",
        r"\bteacher\s+(?:did\s*n'?t|didnt|never|did\s+not)\s+(?:show(?:ed)?\s+up|come|turn\s+up)\s+(?:\S+\s+)?times\b",
        r"\bcharged\s+(?:\S+\s+){0,4}?(?:with\s+)?no\s+(?:classes|lessons|sessions)\b",
        r"\bfor\s+(?:a\s+)?(?:month|classes|lessons|sessions)\s+(?:that\s+|which\s+)?(?:never\s+happened|did\s*n'?t\s+happen"
        r"|were\s+cancell?ed)\b",
        r"\b(?:classes|lessons|sessions|class)\s+(?:were|was|got)\s+cancell?ed\b.{0,30}\bno\s+refund\b")

# ═══ critic סבב 138: תלונות בוורטיקלים אחרים (מוסך/מספרה/קוסמטיקה/קליניקה/רו״ח) ═══
_extend(Intent.DISPUTE,
        r"(?:חזר|חזרה)\s+(?:\S+\s+)?(?:עמ\s+)?(?:אותה|אותו)\s+(?:ה)?(?:תקלה|בעיה|רעש|נזילה)",
        r"(?:חייבו|חייבתמ|גביתמ|גבו)\s+(?:\S+\s+){0,2}?(?:על|עבור)\s+(?:\S+\s+){0,3}?ש(?:ממש\s+)?לא\s+(?:עשיתי|עשינו|קיבלתי"
        r"|קיבלנו|הוחלפ|הוחלפה|הוחלפו|היה|היתה|הייתה|ביקשתי|ביקשנו|הזמנתי|נעשה|נעשתה|בוצע|בוצעה)(?![\w])",
        r"(?:ובכל זאת|ועדיינ|ובכ\"?ז)\s+(?:חייבו|חייבתמ|גביתמ|גבו|מחייבימ)(?![\w])",
        r"(?:יצא|יצאה|יצאו)\s+(?:\S+\s+)?(?:הרוס|הרוסה|הרוסימ|נוראי|נוראית|זוועה|גרוע|גרועה|עקומ|עקומה)(?![\w])",
        r"(?:ה)?(?:שיער|עור|ציפורנ\w*|גבות)\s+(?:\S+\s+)?(?:נשרפ|נשרפה|נשרפו|נהרס|נהרסה|נהרסו|נפגע|נפגעה)(?![\w])",
        r"לא\s+(?:תיקנ|תיקנו|תיקנתמ|תיקנה)\s+(?:את\s+)?(?:מה ש(?:ביקשתי|ביקשנו|אמרתי)|הבעיה|התקלה)(?![\w])",
        r"לא\s+(?:הגיש|הגישה|הגישו|הגשתמ)\s+(?:\S+\s+){0,3}?(?:בזמנ|במועד)(?![\w])",
        r"\bcame\s+back\s+with\s+the\s+same\s+(?:problem|issue|fault|noise|leak)\b",
        r"\bcharged\b.{0,25}\bfor\s+(?:a|an|the)\s+\w+\s+(?:that\s+|which\s+)?(?:(?:i|we)\s+)?(?:never|was\s+never|were\s+never"
        r"|did\s*n'?t|didnt)\s+\w+",
        r"\b(?:was|were|still\s+got)\s+still\s+charged\b|\b(?:and|but)\s+(?:was|were|got)\s+(?:still\s+)?charged\s+anyway\b",
        r"\b(?:came\s+out|turned\s+out)\s+(?:so\s+|really\s+)?(?:terrible|awful|horrible|ruined|wrong|bad|uneven)\b",
        r"\b(?:haircut|color|colour|hair|nails|treatment|repair|paint\s*job)\s+(?:was|is|got)\s+(?:completely\s+)?ruined\b",
        r"\b(?:accountant|you|they|he|she)\s+missed\s+the\s+(?:filing\s+)?deadline\b",
        r"\b(?:did\s*n'?t|didnt|did\s+not|never)\s+fix\s+(?:what\s+(?:i|we)\s+asked|the\s+(?:problem|issue|fault))\b")

# ═══ critic סבב 143: «תפסיקו כבר» / «מספיק כבר» / «תפסיקו כבר עם ההודעות» — «כבר» שבר את תבנית ההסרה ═══
_extend(Intent.OPT_OUT,
        r"^\W*(?:נו\s+|יאללה\s+)?(?:תפסיקו|הפסיקו|תפסיק|תפסיקי|הפסק|מספיק|די)\s+כבר"
        r"(?:\s+עמ\s+(?:זה|זאת|ה?הודעות(?:\s+האלה)?|ה?סמסימ|ה?מיילימ|ה?הצקות|ה?תזכורות))?\W*$",
        r"(?:תפסיקו|הפסיקו|תפסיק|תפסיקי)\s+(?:כבר\s+)?עמ\s+(?:ה)?(?:הודעות|סמסימ|מיילימ|הצקות)(?![\w])")

# ═══ מנהל 874 (שארית 873, מבקר 657): «תפסיקו spam» / «תפסיקו את ההודעות» / «די עם ה-sms» ⇒ היו «לא ברור» ═══
# פועל-עצירה + שם של הודעה כמושא ישיר (בלי «לשלוח»): עד כאן נתפסו רק «תפסיקו לשלוח…», «תפסיקו (עם ה)ספאם»,
# «תפסיקו כבר עם ההודעות». שם ההודעה בעברית או באנגלית («spam», «sms», «messages», «emails»), עם «את / עם / מ»
# ו-«ה-» / «כל ה» לפניו. שלילה («אל תפסיקו את ההודעות») נחסמת ב-_NEG_BEFORE כמו בכל חוקי ההסרה.
# לא כאן: «הטרדות» / «הצקות» — תלונת הטרדה היא השהיה + כרטיס (הכרעת 807), לא הסרה.
_MSG_NOUN_874 = (r"(?:הודעות|מיילימ|אימיילימ|סמסימ|מסרונימ|תזכורות|ספאמ|וואטסאפימ|"
                 r"spam|sms|smses|messages?|msgs?|texts?|e-?mails?|mails?|reminders?|whatsapps?)(?![\w])"
                 # «תפסיקו את התזכורות על החשבונית הזאת» = היקף של חשבונית אחת (מבקר 143), לא הסרה מלאה.
                 r"(?!\s+(?:על|לגבי|בקשר|עבור|בעניינ|בנוגע|של\s+ה?(?:חשבונית|חוב|הזמנה|תשלומ))(?![\w]))")
_extend(Intent.OPT_OUT,
        r"(?:תפסיקו|תפסיק|תפסיקי|הפסיקו)\s+(?:כבר\s+)?(?:(?:עמ|את|מ)\s*)?(?:כל\s+)?(?:ה-?\s?)?"
        + _MSG_NOUN_874 + r"(?![\w])",
        # «די» / «מספיק» הן גם כמת («קיבלתי מספיק הודעות», «די הרבה הודעות») ⇒ עם «עם» בכל מקום, ובלי «עם» רק בראש פסוקית.
        r"(?:די|מספיק)\s+(?:כבר\s+)?עמ\s+(?:כל\s+)?(?:ה-?\s?)?" + _MSG_NOUN_874 + r"(?![\w])",
        r"(?:^|[,.;!?\n])\s*(?:די|מספיק)\s+(?:כבר\s+)?(?:כל\s+)?(?:ה-?\s?)?" + _MSG_NOUN_874 + r"(?![\w])",
        r"(?:תפסיקו|תפסיק|תפסיקי|הפסיקו|די|מספיק)\s+(?:כבר\s+)?לספאמ(?![\w])",
        r"\bno\s+more\s+(?:ה)?(?:הודעות|מיילימ|סמסימ|מסרונימ|תזכורות)(?![\w])",
        r"נמאס(?:\s+לי|\s+לנו)?\s+(?:כבר\s+)?מ\s*(?:כל\s+)?(?:ה-?\s?)?" + _MSG_NOUN_874 + r"(?![\w])")

# ═══ מנהל 875 (מבקר 658 🔴): בקשת הפסקה חוזרת — «כבר ביקשתי שתפסיקו», «אמרתי לכם להפסיק», «כמה פעמים לבקש שתפסיקו?» ═══
# היו «לא ברור» בלי עצירה, והאחרונה קיבלה הצעת פריסה («כמה פעמים» נקרא כמספר תשלומים). פועל-בקשה (ביקשתי / אמרתי /
# לבקש / להגיד…) + «שתפסיקו» / «להפסיק» / «הסרה» **בלי מושא** (סוף פסוקית) ⇒ הסרה. «ביקשתי שתפסיקו לחייב אותי»,
# «אמרתי לכם להפסיק את השירות» (יש מושא), «אמרתי לבן שלי להפסיק» (נמען אחר) ו-«לא ביקשתי שתפסיקו» (שלילה) — לא כאן.
_extend(Intent.OPT_OUT,
        r"(?:ביקשתי|ביקשנו|בקשתי|אמרתי|אמרנו|כתבתי|כתבנו|לבקש|להגיד|לומר|לכתוב|מבקש|מבקשת|מבקשימ)\s+"
        r"(?:(?:כבר|לכמ|מכמ|לכנ|מכנ|ממכמ|בבקשה|יפה|שוב)\s+){0,3}"
        r"(?:שתפסיקו|שתפסיק|שתפסיקי|להפסיק|שתסירו|שתסיר|הסרה|שתחדלו|לחדול)"
        r"(?=\s*(?:$|[,.;!?\n])|\s+(?:כבר|בבקשה|אז|אבל|כי)(?![\w])|\s+ו\w)"
        # «ביקשתי להפסיק והמשכתם לחייב» = הפסקת שירות / חיוב (מחלוקת), לא הסרה מהתזכורות.
        r"(?![^.!?\n]{0,60}(?:לחייב|חיוב|חייבת|מנוי|שירות|חוג|קורס|הוראת קבע))")

# ═══ מנהל 876 (שארית 875 (ג)): בקשת הפסקה חוזרת בגוף שלישי + «אמרתי די» ═══
# «בעלי ביקש שתפסיקו», «אשתי אמרה לכם להפסיק», «ביקשו מכם להפסיק», «אמרתי (לכם) די» ⇒ היו «לא ברור» בלי עצירה.
# גוף שלישי: הנמען חייב להיות העסק — «שתפסיקו» (רבים, גוף שני) או «לכם / מכם» לפני «להפסיק»; «הרופא אמר להפסיק»
# (בלי נמען) ו-«אמרתי לבן שלי להפסיק» — לא. אותם תנאים כמו 875: בלי מושא, בלי הפסקת שירות / חיוב באותו משפט.
# «די» / «מספיק» — רק בסוף פסוקית («אמרתי די ברור שאשלם» = תואר הפועל), ו«מספיק» רק אחרי «לכם».
_TAIL_876 = (r"(?=\s*(?:$|[,.;!?\n])|\s+(?:כבר|בבקשה|אז|אבל|כי)(?![\w])|\s+ו\w)"
             r"(?![^.!?\n]{0,60}(?:לחייב|חיוב|חייבת|מנוי|שירות|חוג|קורס|הוראת קבע))")
_V3_876 = r"(?<![\w])(?<!מי )[שו]?(?:ביקש|ביקשה|ביקשו|אמר|אמרה|אמרו|כתב|כתבה|כתבו)\s+"
_extend(Intent.OPT_OUT,
        _V3_876 + r"(?:(?:כבר|לכמ|מכמ|ממכמ|בבקשה|יפה|שוב)\s+){0,3}(?:שתפסיקו|שתסירו|שתחדלו)" + _TAIL_876,
        _V3_876 + r"(?:(?:כבר|שוב)\s+)?(?:לכמ|מכמ|ממכמ)\s+(?:(?:כבר|שוב|בבקשה)\s+)?(?:להפסיק|לחדול)" + _TAIL_876,
        r"(?<![\w])(?:אמרתי|אמרנו|כתבתי|כתבנו)\s+(?:(?:כבר|שוב)\s+)?(?:די|(?:לכמ|לכ|לכנ)\s+(?:כבר\s+)?(?:די|מספיק))"
        r"(?:\s+כבר)?(?=\s*(?:$|[,.;!?\n]))",
        # מבקר 659 (DDDDDDDDDDDDDDDD 🔴): «ביקשתי מכם לא לפנות אליי», «אמרתי לכם כבר לא לשלוח» — פועל-בקשה + «(ש)לא» +
        # פועל-פנייה, בלי מושא («…לא לשלוח את החשבונית במייל», «…לא לפנות לבעלי» — לא). «להתקשר» לא כאן (הכרעת 806).
        r"(?<![\w])(?:ביקשתי|ביקשנו|בקשתי|אמרתי|אמרנו|כתבתי|כתבנו)\s+"
        r"(?:(?:כבר|לכמ|מכמ|לכ|ממכ|לכנ|מכנ|ממכמ|בבקשה|יפה|שוב)\s+){0,3}"
        r"ש?לא\s+(?:לפנות|לשלוח|לכתוב|להטריד|תפנו|תשלחו|תכתבו|תטרידו|תפנה|תשלח|תכתוב)"
        r"(?:\s+(?:אליי|אלי|לי|אותי|אלינו|לנו|אותנו))?(?:\s+(?:יותר|שוב|עוד|בכלל|הודעות|יותר\s+הודעות))?"
        r"(?=\s*(?:$|[,.;!?\n])|\s+(?:אז|אבל|כי)(?![\w])|\s+ו\w)")

# ═══ critic סבב 145: «this isn't my number» / «this number isnt mine» (המשך לסבב 120 — הצורה המקוצרת) ═══
_extend(Intent.WRONG_PERSON,
        r"\b(?:this|that|it)\s*(?:is\s*n'?t|isnt|is\s+not|aint|ain'?t|'?s\s+not)\s+my\s+(?:phone\s+)?"
        r"(?:number|phone|cell|mobile)\b(?!\s+on\b)",
        r"\b(?:this|that)\s+(?:phone\s+)?(?:number|phone|cell)\s+(?:is\s*n'?t|isnt|is\s+not|aint)\s+mine\b")

# ═══ מנהל 641 (מבקר 415 OOOOOO 🟠): ניסוחי צד-שלישי — «זה לא המספר שלו», «זה לא הטלפון שלה», «המספר הזה לא שייך
# לדנה», «אתם פונים לאדם הלא נכון», «this isn't her number» ⇒ היו unknown בלי השהיה (התזכורות עם שם החייבת והסכום
# המשיכו לצד שלישי). «לא המספר של<כינוי>» רק אחרי «זה/זאת/זו» או בתחילת הודעה; «לא נכון» רק אחרי פועל-פנייה. ═══
_extend(Intent.WRONG_PERSON,
        r"(?:^|(?<![\w])(?:זה|זאת|זו))\W*(?:כבר\s+)?לא\s+(?:ה)?(?:מספר|טלפון|נייד|פלאפון)\s+של(?:ו|ה|הם|הן)(?![\w])",
        r"(?:ה)?(?:מספר|טלפון|נייד|פלאפון)(?:\s+ה?זה)?\s+(?:כבר\s+)?(?:לא|אינו)\s+(?:שייך\s+ל\S+|של(?:ו|ה|הם|הן)(?![\w]))",
        r"(?:פונים|פנית|פניתם|פונה|שולחים|שלחתם|כותבים|כתבתם)\s+(?:ל|אל\s+)?(?:ה)?(?:אדם|בן\s?אדם|בנאדם|מישהו|מישהי|איש|אישה)\s+"
        r"(?:ה)?(?:לא\s+נכון|לא\s+נכונה|שגוי|שגויה)(?![\w])",
        r"\b(?:this|that|it)\s*(?:is\s*n'?t|isnt|is\s+not|aint|ain'?t|'?s\s+not)\s+(?:his|her|their)\s+(?:phone\s+)?"
        r"(?:number|phone|cell|mobile)\b",
        r"\b(?:you(?:'re|\s+are)|ur)\s+(?:texting|messaging|contacting|writing\s+to)\s+the\s+wrong\s+(?:person|guy|lady|number)\b")

# ═══ גבי מנוע (QA סט #28 q28-22, וריאנט עברי — Grok 7.12): נושא-שם-עצם + «לא <המספר/הטלפון> שלה» — «הטלפון הזה
# לא המספר שלה», «המספר הזה כבר לא הטלפון שלו» ⇒ היה unknown. רק כינוי צד-שלישי (שלו/שלה/שלהם); «…לא המספר שלי» לא. ═══
_extend(Intent.WRONG_PERSON,
        r"(?:ה)?(?:מספר|טלפון|נייד|פלאפון)(?:\s+ה?זה)?\s+(?:כבר\s+)?(?:לא|אינו|איננו)\s+(?:ה)?(?:מספר|טלפון|נייד|פלאפון)"
        r"\s+של(?:ו|ה|הם|הן)(?![\w])(?!\s*\?)")

# ═══ מנהל 647 (מבקר 416 · QQQQQQ 🟡): «isn't her number anymore, she moved» — בלי «this/it» בתחילת הודעה ⇒ היה unknown ═══
_extend(Intent.WRONG_PERSON,
        r"^\W*(?:(?:no|nope|sorry)\W+)?(?:is\s*n'?t|isnt|is\s+not)\s+(?:his|her|their)\s+(?:phone\s+)?(?:number|phone|cell|mobile)\b"
        # מנהל 651 (מבקר 421 · ZZZZZZ): «isn't her number on the invoice wrong?» — שאלה על מספר **המסמך** ⇒ לא
        r"(?!\s+on\s+(?:the\s+)?(?:invoice|order|receipt|account|bill)\b)(?![^.!\n]*\?)")

# ═══ מנהל 649 (מבקר 420 · YYYYYY 🟡): «she's not here, isn't her number» — אותו ביטוי **אחרי פסיק/נקודה/and/but** (לא רק
# בתחילת הודעה). שאלה («…, isn't her number 050…?») ⇒ לא: סימן שאלה עד סוף המשפט חוסם. ═══
_extend(Intent.WRONG_PERSON,
        r"(?:[,;.!]|\b(?:and|but|so))\s*(?:(?:no|nope|sorry)\W+)?(?:is\s*n'?t|isnt|is\s+not)\s+(?:his|her|their)\s+"
        r"(?:phone\s+)?(?:number|phone|cell|mobile)\b(?![^.!\n]*\?)")

# ═══ מנהל 654 (QA סט #28 q28-22 🟠): נושא שם-עצם — «this phone isn't her number», «this number isn't hers (anymore)»,
# «sorry but this phone isn't her number anymore» ⇒ היו unknown (זר ממשיך לקבל תזכורות על חוב של אחרת). שאלה
# («this number isn't hers?») ⇒ לא; מספר **המסמך** («…isn't her invoice number», «…hers on the invoice») ⇒ לא. ═══
_extend(Intent.WRONG_PERSON,
        r"\b(?:this|that|the)\s+(?:phone\s+)?(?:number|phone|cell|mobile)\s+(?:is\s*n'?t|isnt|is\s+not|aint|ain'?t)\s+"
        r"(?:(?:his|her|their|my)\s+(?:phone\s+)?(?:number|phone|cell|mobile)\b"
        # צורה עצמאית («hers/his/theirs») רק בסוף משפט או לפני «anymore/now/either» — «his invoice number» = המסמך
        r"|(?:hers|his|theirs)(?=\s*(?:$|[.,!;]|(?:any\s*more|no\s+more|now|either)\b)))"
        r"(?!\s+on\s+(?:the\s+)?(?:invoice|order|receipt|account|bill)\b)(?![^.!\n]*\?)")

# מספר **המסמך** (חשבונית/קבלה/הזמנה/עסקה/חשבון/אסמכתא) — לא מספר הטלפון (PPPPPP, ראו detect)
_DOC_NOUNS = r"(?:ה)?(?:חשבונית|חשבוניות|קבלה|קבלות|הזמנה|הזמנות|עסקה|עסקאות|חשבונ|אסמכתא|תשלומ)(?![\w])"
_DOC_NUMBER_CLAIM = (r"(?:ה)?מספר(?:\s+ה?זה)?\s+(?:כבר\s+)?(?:לא|אינו)\s+(?:שייכ\s+ל|של\s+)" + _DOC_NOUNS +
                     r"|לא\s+(?:ה)?מספר\s+(?:של\s+)?" + _DOC_NOUNS +
                     r"|\b(?:is\s*n'?t|isnt|is\s+not|'?s\s+not)\s+the\s+(?:invoice|order|receipt|account|reference)\s+number\b")

# ═══ מנהל 642 (תקיפת 641, «תפקידים: מבקר»): הטלפון של **בן/בת משפחה** — «זה הטלפון של אשתי», «המספר הזה של אמא שלי»,
# «it's my wife's phone», ו«הוא/היא כבר לא משתמש/ת במספר הזה» / «he changed his number» ⇒ היו unknown (ו«זה הטלפון של
# אשתי, אני אעביר לה» ⇒ **promise** — הבטחה בשם החייבת מפי צד שלישי). עקבי עם «המספר הזה שייך לאבא שלי» (כבר מספר
# שגוי). קרוב/ה מ**רשימה סגורה** בלבד («זה הטלפון של העבודה» — לא); מילת תשלום באותו משפט («אשלם בשבילה») ⇒ לא
# מזוהה כאן (בן/בת זוג שמשלם/ת — בעל העסק יחליט מהכרטיס הרגיל); ספרה באותו משפט (גיל ⇒ קטין/ה; מספר חלופי) ⇒ לא כאן;
# «המספר של בעלי» בלי «זה» = מסירת מספר חלופי, לא טענת מספר שגוי. ═══
_KIN_HE = (r"(?:אשתי|בעלי|אמי|אבי|בני|בתי|אחי|אחותי|גיסי|גיסתי|חמי|חמותי|חותני"
           r"|סבתי|סבי|נכדי|נכדתי|אחייני|אחייניתי|כלתי|חתני"
           r"|(?:ה)?(?:אמא|אבא|סבתא|סבא|בנ|בת|ילד|ילדה|אח|אחות|דוד|דודה|בעל|אישה|אשה|שותפ|שותפה|חבר|חברה|בוס|מנהל|מנהלת"
           r"|שכנ|שכנה|גיס|גיסה|נכד|נכדה|אחיינ|אחיינית|גרוש|גרושה|ארוס|ארוסה|בנ\s+הזוג|בת\s+הזוג|בנ\s+זוג|בת\s+זוג"
           r"|חמ|חמות|חותנ|חותנת|כלה|חתנ|אמא\s+החורגת|אבא\s+החורג|אבי\s+החורג|אמי\s+החורגת)\s+שלי"
           # מנהל 643 (תקיפת 642): «של אמא» / «של הסבתא» בלי «שלי» — כך מדברים; לא «של אבא שלך / של אמא של…»
           r"|(?:ה)?(?:אמא|אבא|סבתא|סבא)(?!\s+(?:של|שלכ|שלך)))")
_KIN_EN = (r"(?:wife|husband|mom|mum|mother|dad|father|son|daughter|kid|brother|sister|bro|sis|grandma|grandmother"
           r"|grandpa|grandfather|aunt|uncle|cousin|boss|friend|partner|roommate|neighbou?r|boyfriend|girlfriend|bf|gf"
           # מנהל 643: חורגים/מחותנים/נכדים/אחיינים/ארוס/ה/גרוש/ה
           r"|step-?(?:mom|mum|mother|dad|father|son|daughter|brother|sister)"
           r"|(?:mother|father|son|daughter|brother|sister)-?\s?in-?\s?law|grandson|granddaughter|grandkid|grandchild"
           r"|niece|nephew|fianc[eé]e?|ex|ex-?(?:wife|husband))")
# מילת תשלום / ספרה (גיל — «הוא בן 12» הוא קטין ולא מספר שגוי; מספר טלפון — «המספר של בעלי 052-…» = מספר חלופי)
# מנהל 644 (תקיפת 643): ספרה **שאינה גיל בוגר** — «הבת שלי, היא בת 30» / «של סבתא, היא בת 90» היו unknown (כל ספרה
# חסמה). גיל 18+ אחרי «בן/בת» מותר; גיל קטין («בן 12») ומספר טלפון («052-…») — עדיין חוסמים (קטין/ה גובר · מספר חלופי).
_KIN_DIGIT = r"(?:(?<!בנ\s)(?<!בת\s)(?<!\d)\d|(?<![\w])(?:בנ|בת)\s+(?:1[0-7]|[1-9])(?!\d))"
_KIN_NOPAY = (r"(?![^.!?\n]*(?:שלמ|שילמ|תשלומ|העברה|pay|paid|transfer|" + _KIN_DIGIT +
              # מנהל 643 (מבקר, זיהוי-יתר): הכותב/ת **משתמש/ת** בטלפון ומבקש/ת לפנות אליו/ה כאן — זה לא «מספר שגוי»
              # (ייתכן שזו החייבת עצמה מטלפון של קרוב/ה) ⇒ כרטיס רגיל, לא דיכוי הכתובת
              r"|אני\s+משתמש|שאני\s+משתמש|אני\s+משתמשת|שאני\s+משתמשת|תכתבו\s+לי|תכתבי\s+לי|תכתוב\s+לי|תשלחו\s+לי"
              r"|כתבו\s+לי|דברו\s+איתי|תפנו\s+אלי|\bi\s*'?m\s+using|\bi\s+use\b|text\s+me|message\s+me|contact\s+me"
              r"|write\s+(?:to\s+)?me|reach\s+me"
              # מנהל 644 (תקיפת 643, זיהוי-יתר): מבקש/ת שיעבירו/ישלחו **לו/ה** קישור/חשבונית — מעורב/ת בתשלום, לא «מספר שגוי»
              r"|(?<![\w])(?:ת)?(?:שלחו|שלחי|העבירו|עבירו|עבירי)\s+לי|send\s+me))")
# מנהל 643: ספרה **בכל** השורה (גם לפני — «אני בן 13 זה הטלפון של אמא») ⇒ קטין/ה או מספר חלופי, לא כאן
# מנהל 644 (תקיפת 643, זיהוי-יתר): «זה הטלפון של אמא? לא, שלי» — שאלה-ותשובה בה הכותב/ת מתקן/ת: הטלפון **שלו/ה**
# («לא, שלי» / «לא, זה שלי» — עם פסיק; «…, לא שלי» = «לא שלי» = עדיין מספר שגוי)
_KIN_NODIGIT = r"^(?![^\n]*" + _KIN_DIGIT + r")(?![^\n]*(?<![\w])לא\s*,\s*(?:זה\s+|הוא\s+|הטלפונ\s+)?שלי(?![\w]))[^\n]*?"
_extend(Intent.WRONG_PERSON,
        _KIN_NODIGIT + r"(?<![\w])(?:זה|זאת|זו)\W*(?:ה)?(?:מספר|טלפונ|נייד|פלאפונ)(?:\s+ה?זה)?\s+(?:הוא\s+|היא\s+)?(?:שייכ\s+ל|של\s+)"
        + _KIN_HE + r"(?![\w])" + _KIN_NOPAY,
        r"^\W*(?:ה)?(?:מספר|טלפונ|נייד|פלאפונ)\s+ה?זה\s+(?:הוא\s+|היא\s+)?של\s+" + _KIN_HE + r"(?![\w])" + _KIN_NOPAY,
        _KIN_NODIGIT + r"\b(?:this|that|it)\s*(?:'?s|\s+is)\s+(?:actually\s+)?my\s+" + _KIN_EN + r"\s*'?s\s+(?:phone\s+)?"
        r"(?:number|phone|cell|mobile)\b" + _KIN_NOPAY,
        _KIN_NODIGIT + r"\b(?:this|the)\s+(?:phone|number|cell)\s+(?:belongs\s+to|is)\s+my\s+" + _KIN_EN + r"(?:\s*'?s)?\b" + _KIN_NOPAY,
        r"(?<![\w])(?:הוא|היא|הם)\s+(?:כבר\s+)?(?:לא|אינו|אינה)\s+(?:משתמש|משתמשת|משתמשימ)\s+(?:יותר\s+)?(?:ב|עמ\s+)?"
        r"(?:ה)?(?:מספר|טלפונ|נייד)(?:\s+ה?זה)?(?![\w])",
        r"\b(?:he|she|they)\s+(?:does\s*n'?t|doesnt|does\s+not|don'?t|no\s+longer)\s+(?:use|uses|have|has)\s+"
        r"(?:this|that|the)\s+(?:number|phone|cell)\b",
        r"\b(?:he|she|they)\s+(?:changed|switched)\s+(?:his|her|their)\s+(?:phone\s+)?(?:number|phone)\b")

# מנהל 840 (מבקר 626 · WWWWWWWWWWWWWW 🟠, פרטיות): מספר ממוחזר בניסוח עצמאי — «קיבלתי את המספר הזה לפני חודש»,
# «המספר הזה שלי כבר שנתיים», «יש לי את המספר הזה רק חצי שנה», «I've had this number for 2 years»,
# «this number is new to me» ⇒ היו UNKNOWN בלי עצירה: התזכורות על חוב של מישהי אחרת המשיכו לאדם זר.
# תמיד עם **משך / מועד קבלה** של המספר (259: «המספר שלי משתנה / מסתיים ב-55» אינו מספר שגוי). «המספר שלי כבר
# שנה אצלכם / רשום / מעודכן / לא השתנה» = לקוח/ה אמיתי/ת שמדבר/ת על הרישום — לא כאן.
_DUR_HE_840 = (r"(?:(?:\d+|כמה|חצי|שני|שתי|שלוש|שלושה|ארבע|ארבעה|חמש|חמישה)\s+)?"
               r"(?:יומיימ|ימימ|שבועיימ|שבועות|שבוע|חודשיימ|חודשימ|חודש|שנתיימ|שנימ|שנה)(?![\w])")
_NUM_HE_840 = r"(?:ה)?(?:מספר|טלפונ|נייד|פלאפונ)(?:\s+ה?זה)?"
_extend(Intent.WRONG_PERSON,
        r"(?<![\w])(?:קיבלתי|קניתי|קנו\s+לי|לקחתי)\s+(?:את\s+)?" + _NUM_HE_840
        + r"\s+(?:רק\s+)?(?:לפני\s+(?:כ\s?-?)?" + _DUR_HE_840 + r"|השבוע|החודש|השנה|אתמול|שלשומ)(?![\w])",
        r"(?<![\w])" + _NUM_HE_840 + r"\s+(?:הוא\s+)?(?:שלי|אצלי)\s+(?:כבר|רק)\s+(?:כ\s?-?)?" + _DUR_HE_840
        + r"(?!\s+(?:אצלכמ|במערכת|רשומ|מעודכנ|לא\s+(?:השתנה|הוחלפ|התחלפ)|ולא\s+קיבלתי|ואפ\s+פעמ))",
        r"(?<![\w])יש\s+לי\s+(?:את\s+)?" + _NUM_HE_840 + r"\s+(?:כבר|רק)\s+(?:כ\s?-?)?" + _DUR_HE_840,
        r"\b(?:i\s*'?ve|i\s+have|i)\s+(?:only\s+)?had\s+this\s+(?:phone\s+)?number\s+(?:only\s+)?(?:for|since)\s+"
        r"(?:(?:about|over|almost|nearly|just|only|like|around)\s+)?(?:\d+|an?|one|two|three|four|five|six|ten|a\s+few|"
        r"a\s+couple\s+of|several|many|last|\w+uary|march|april|may|june|july|august|\w+ember|october)\b",
        r"\b(?:this|the|my)\s+(?:phone\s+)?number\s+is\s+(?:brand\s+|pretty\s+|fairly\s+|quite\s+)?new\s+(?:to|for)\s+me\b",
        r"\bthis\s+is\s+a\s+(?:brand\s+)?new\s+(?:phone\s+)?number\s+(?:to|for)\s+me\b")

# ═══ critic סבב 146: סלנג/קיצורים באנגלית בכוונות מגינות ═══
_extend(Intent.DISPUTE,
        r"\bi\s*(?:ain'?t|aint|am\s+not|'?m\s+not|won'?t\s+be|wont\s+be|will\s+not\s+be)\s+paying\b"
        r"(?!.{0,20}\b(?:today|now|until|till|before|this\s+week|yet|tonight|tomorrow|friday|monday|next)\b)",
        r"\b(?:u|you)\s+(?:can'?t|cant|cannot)\s+(?:charge|bill)\s+me\b",
        r"\bi\s+never\s+ordered\s+(?:nothin'?g?|nothing|anything)\b", r"\b(?:ain'?t\s+|aint\s+)?nobody\s+ordered\s+(?:this|that|it)\b")
_extend(Intent.WRONG_PERSON,
        r"\bi\s+(?:ain'?t|aint)\s+(?:the|that)\s+(?:guy|person|one|lady|woman|man|dude)\b", r"\bwrong\s*#",
        r"^\W*(?:i\s+)?(?:don'?t|dont|do\s+not)\s+know\s+(?:u|you|ya)\W*$", r"\bidk\s+who\s+(?:u|you)\s+(?:r|are)\b")
_extend(Intent.OPT_OUT,
        r"\b(?:don'?t|dont|do\s+not)\s+(?:txt|msg|message|sms)\s+(?:me|us)\b(?!\s+the\b)", r"\brmv\s+me\b",
        r"\b(?:ur|your)\s+number\s+(?:is\s+)?blocked\b|\bi\s*(?:'?ve|\s+have)?\s*blocked\s+(?:ur|your|this)\s+number\b")
_extend(Intent.DISTRESS, r"^\W*" + _DISTRESS_LEAD + r"(?:i\s+)?can'?t\s+take\s+it\s+(?:no\s+more|anymore|any\s+more)\W*$")
_extend(Intent.CANT_PAY, r"^\W*(?:i\s+have\s+|i\s+got\s+)?no\s+money\s+(?:rn|right\s+now|atm)\b")
_extend(Intent.WHO_IS_THIS, r"^\W*who\s+(?:dis|dat|this)\W*$")
# מנהל 299 (qa18 q18-14 🔴): «Who's this?» / «whos this» / «who’s this?» ⇒ היה UNKNOWN (רק «who is this» נתפס)
_extend(Intent.WHO_IS_THIS, r"^\W*who\s*['’]?\s*s\s+(?:this|that|texting|messaging|writing|emailing)(?:\s+me)?\b")

# ═══ מבקר 212🟠: עוד ניסוחים מגינים שנקראו «לא ברור» (כרטיס רגיל, «✓ טופל» שחרר תזכורות) ═══
# «בא לי לסיים עם הכל» = סיכון אובדני — אבל «אני רוצה לסיים עם הכל, תשלחו קישור» = רצון לשלם ⇒ לא כשבאותו משפט
# יש מילת תשלום. «לא יכולה יותר עם כל זה» (בלי «לשלם») = מצוקה.
_extend(Intent.DISTRESS,
        r"(?<![\w])(?:בא לי|מתחשק לי|אני רוצה|רוצה|הייתי רוצה|אני חושב|אני חושבת)\s+(?:פשוט\s+)?לסיימ\s+(?:את\s+)?(?:עמ\s+)?(?:ה)?כל"
        r"(?:\s+(?:זה|הזה))?(?![\w])(?![^.!?\n]*(?:שלמ|תשלומ|קישור|חוב|חשבונית|העברה|כרטיס))",
        r"(?<![\w])(?:אני\s+)?(?:כבר\s+)?לא\s+(?:יכול|יכולה|מסוגל|מסוגלת)\s+(?:יותר|עוד)\s+עמ\s+(?:כל\s+)?(?:זה|הזה|ה?מצב|ה?חיימ)(?![\w])")
_extend(Intent.MINOR,
        r"(?<![\w])אני\s+(?:עוד\s+|רק\s+|עדיינ\s+)?(?:תלמיד|תלמידה)\s+(?:ב|של\s+)?(?:ה)?(?:תיכונ|חטיבה|חטיבת\s+ביניימ|יסודי|בית\s+ספר|בית\s+הספר|כיתה)(?![\w])",
        r"(?<![\w])(?:אני\s+)?(?:עוד|עדיינ|בכלל)\s+לא\s+(?:בנ|בת)\s+(?:18|שמונה\s*עשרה|שמונה-עשרה)(?![\d\w])",
        r"(?<![\w])אני\s+(?:עוד\s+|עדיינ\s+)?(?:מתחת\s+ל|לפני\s+)(?:גיל\s+)?(?:18|שמונה\s*עשרה)(?![\d\w])")
_extend(Intent.CANT_PAY, _HE_BEREAVE)
# מנהל 729 (מבקר 477 · MMMMMMMMM 🟡): הפועל «מתקשה / מתקשים לשלם», «נקלעתי לקשיים», «בקושי גומרת את החודש»
# היו unknown + stop=NONE ⇒ בלי הצעת פריסה והתזכורות ממשיכות. «לא מתקשה לשלם» ≠; «מתקשה לשלם בקישור» = תקלה טכנית, לא קושי כלכלי.
_HARDSHIP_TECH = r"(?!\s+(?:לכמ\s+|לך\s+)?(?:ב(?:קישור|לינק|אתר|אפליקציה|כרטיס|ביט|פייבוקס|טלפונ|נייד)|דרכ|אונליינ|online)(?![\w]))"
_extend(Intent.CANT_PAY,
        r"(?<!לא )(?<!לא ממש )(?<!אינני )(?<![\w])(?:מתקשה|מתקשימ|מתקשות|התקשיתי|התקשינו)\s+(?:מאוד\s+|מאד\s+|קצת\s+|ממש\s+|כרגע\s+|עכשיו\s+|החודש\s+)?"
        r"(?:כלכלית(?![\w])|עמ\s+ה?(?:תשלומ|תשלומימ|כספ|חוב)(?![\w])|(?:לשלמ|לעמוד\s+ב(?:תשלומ|תשלומימ|זה)|להעביר\s+(?:את\s+)?ה(?:תשלומ|כספ|סכומ)|לסגור\s+את\s+ה(?:חוב|חשבונ|חודש)|לגמור\s+את\s+החודש)(?![\w])" + _HARDSHIP_TECH + ")",
        r"(?<![\w])נקלע(?:תי|נו)\s+ל(?:קשיימ|קושי|מצוקה|חובות|משבר|מצב\s+(?:כלכלי\s+)?(?:קשה|לא\s+פשוט))(?![\w])",
        r"(?<![\w])(?:בקושי|לא)\s+(?:גומר|גומרת|גומרימ|סוגר|סוגרת|סוגרימ|מסיימ|מסיימת|מסיימימ)\s+את\s+החודש(?![\w])")


# מבקר 583 · FFFFFFFFFFFFF: עיקול / תיק איחוד באנגלית («my bank account is garnished», «debt consolidation order»)
# היו unknown ⇒ עם שאלת-יתרה how_to_pay נקי, בלי השהיה. עכשיו cant_pay + תגית insolvency (כמו «מעוקל»/«תיק איחוד»).
_GARNISH_EN = (r"\bgarnish(?:ed|ee|ment|ing)?\b|\bwage\s+garnish|\b(?:account|salary|wages?|pay(?:check)?)\s+(?:is\s+|are\s+|was\s+|got\s+)?(?:frozen|seized|levied)\b"
               r"|\bdebt\s+consolidation\s+(?:order|case|file|proceedings?)\b|\bconsolidation\s+order\b")
_extend(Intent.CANT_PAY, _GARNISH_EN)
_INSOLVENCY_TAG = _INSOLVENCY_TAG + "|" + _GARNISH_EN


# מבקר 584 · GGGGGGGGGGGGG: מילואים / כימותרפיה / לידה באנגלית היו unknown ⇒ עם שאלת-יתרה how_to_pay בלי השהיה.
_RESERVIST_EN = r"\breserv(?:e|es)\s+duty\b|\bi\s*(?:['’]?m|\s+am)\s+(?:a\s+)?reservist\b|\bin\s+the\s+reserves\b"
_SENSITIVE_EN = (r"\bchemo(?:therapy)?\b|\bradiation\s+(?:therapy|treatment)\b|\bcancer\b"
                 r"|\b(?:just\s+|recently\s+)?gave\s+birth\b|\bjust\s+had\s+(?:a|the|my)\s+baby\b|\bmaternity\s+leave\b")
_extend(Intent.CANT_PAY, _RESERVIST_EN, _SENSITIVE_EN)
# מבקר 749: משלם/ת-צד-שלישי בהווה בלי מועד — «my mom is paying this», «החברה שלי משלמת על זה», «the insurance will cover it»
_extend(Intent.PROMISE,
        r"\bmy\s+(?:mom|mum|mother|dad|father|husband|wife|partner|parents?|company|employer|work|job|boss|insurance|son|daughter"
        r"|brother|sister|family|accountant)\s+(?:is|are)\s+(?:paying|covering|handling|taking\s+care\s+of|settling)\s+(?:for\s+)?(?:this|it|that|the\s+bill)\b",
        r"\b(?:the|my)\s+insurance\s+(?:will|is\s+going\s+to|'?ll|should)\s+(?:cover|pay(?:\s+for)?)\s+(?:it|this|that|the\s+bill)\b",
        r"(?<![\w])(?:ה)?(?:חברה|עבודה|מעסיק|מעסיקה|ביטוח|בוס|הורימ)\s+(?:שלי|שלנו)\s+(?:משלמ|משלמת|משלמימ|מכסה|מכסימ|מ{2,3}נ|מ{2,3}נת)\s+"
        r"(?:על\s+)?(?:זה|את\s+זה|את\s+ה?(?:חוב|חשבונ|חשבונית|חיוב))(?![\w])")
# מנהל 939 · QA38-749 (הכללה מבנית): הכלל של מבקר 749 היה רשימה צרה — רק «is paying this / it», רק «… שלי משלמת».
# «אמא שלי מטפלת בתשלום הזה», «my employer covers this invoice», «my insurer is handling the payment» נשארו «לא זיהיתי»
# בלי השהיה. עכשיו: משלם/ת-צד-ג׳ + פועל טיפול / כיסוי בהווה (גם simple present) + מושא-תשלום (זה / החשבונית / the payment).
# שלילה («לא משלמת», «doesn't cover») ושאלה («does my insurance cover this?») לא נתפסות — הפועל חייב לבוא צמוד למשלם.
# מושא שאינו תשלום («covers health insurance», «is handling the project», «מטפלת בי») ⇒ לא.
_PAYER_EN_939 = (r"(?:(?:my|our)\s+(?:ex[-\s]?|step[-\s]?|grand|health\s+|medical\s+|car\s+|home\s+|travel\s+)?"
                 r"(?:mom|mum|mother|dad|father|husband|wife|partner|spouse|parents|folks|family|company|employer|work|job|boss|office"
                 r"|firm|business|insurance|insurer|son|daughter|brother|sister|boyfriend|girlfriend|fianc[eé]e?|ma|pa|uncle|aunt"
                 r"|accountant|bookkeeper)(?:\s+(?:company|provider|plan))?"
                 r"|the\s+(?:insurance(?:\s+(?:company|provider))?|insurer|employer))")
_PAY_OBJ_EN_939 = (r"(?:for\s+)?(?:it|this|that|(?:the|this|that|my|our|your)\s+(?:whole\s+|entire\s+|full\s+)?"
                   r"(?:bill|invoice|payment|debt|balance|charge|fee|amount|tab)"
                   # «my job pays the bills» = ביטוי של הכנסה, לא משלם-צד-ג׳ ⇒ «the bills» בכוונה בחוץ
                   r"|(?:the|these|your|all\s+the)\s+(?:invoices|payments|charges|fees)|(?:these|your)\s+bills)\b"
                   r"(?!\s+(?:of|for|from|to)\s+(?:my|our|his|her|their|the|another|other)\b)")
_PAYER_PLURAL_EN_939 = r"(?:my|our)\s+(?:parents|folks|family)"
_PAYER_HE_939 = (r"(?:(?:אמא|אימא|אבא|סבא|סבתא|(?:ה)?(?:חברה|עבודה|מעסיק|מעסיקה|ביטוח|בוס|הורימ|בנ|בת|אח|אחות|שותפ|שותפה|משרד|דוד|דודה))"
                 r"\s+(?:שלי|שלנו)|בעלי|אשתי|אחי|אחותי|אבי|אמי|בנ\s+הזוג\s+שלי|בת\s+הזוג\s+שלי|רואה\s+החשבונ(?:\s+(?:שלי|שלנו))?"
                 r"|הנהלת\s+החשבונות|חברת\s+הביטוח|קופת\s+החולימ|המעסיק|המעסיקה|הביטוח)")
_PAY_NOUN_HE_939 = r"ה?(?:תשלומ|תשלומימ|חוב|חשבונ|חשבונית|חיוב|יתרה)(?:\s+(?:הזה|הזאת|הזו|האלה))?(?![\w])(?!\s+(?:אחר\w*|של(?!י(?![\w])|נו(?![\w]))))"
_extend(Intent.PROMISE,
        r"\b" + _PAYER_EN_939 + r"\s+(?:(?:is|are)\s+(?:already\s+|currently\s+|now\s+)?(?:paying|covering|handling|taking\s+care\s+of|settling"
        r"|dealing\s+with|looking\s+after|sorting(?:\s+out)?)|(?:usually\s+|always\s+)?(?:pays|covers|handles|takes\s+care\s+of|settles"
        r"|deals\s+with|looks\s+after|sorts(?:\s+out)?)|(?:will|is\s+going\s+to)\s+(?:cover|handle|take\s+care\s+of|settle|deal\s+with|sort(?:\s+out)?))"
        r"\s+" + _PAY_OBJ_EN_939,
        r"\b" + _PAYER_PLURAL_EN_939 + r"\s+(?:usually\s+|always\s+)?(?:pay|cover|handle|take\s+care\s+of|settle)\s+" + _PAY_OBJ_EN_939,
        r"(?<![\w])" + _PAYER_HE_939 + r"\s+(?:כרגע\s+|עכשיו\s+|כבר\s+)?(?:(?:משלמ|משלמת|משלמימ|מכסה|מכסימ|מ{2,3}נ|מ{2,3}נת|מ{2,3}נימ|מסדר|מסדרת|מסדרימ)\s+"
        r"(?:על\s+|את\s+)?(?:זה(?![\w])|" + _PAY_NOUN_HE_939 + r")|(?:מטפל|מטפלת|מטפלימ)\s+(?:בזה(?![\w])|ב" + _PAY_NOUN_HE_939 + r")"
        r"|(?:דואג|דואגת|דואגימ)\s+(?:לזה(?![\w])|ל" + _PAY_NOUN_HE_939 + r"))")
# מנהל 941 · מבקר 763 (DDDDDDDDDDDDDDDDDDDD): אותו משלם/ת-צד-ג׳ בניסוח אחריות כללית — «בעלי אחראי על החשבונות»,
# «my husband handles the bills», «my accountant handles payments» — וגם מוסד משלם: «the school pays for it»,
# «בית הספר משלם על זה». נשארו «לא זיהיתי» בלי השהיה, בעוד «אמא שלי מטפלת בתשלום הזה» משהה.
# (א) אחריות כללית: רק פועלי טיפול / אחריות (handles / takes care of / is in charge of / אחראי על / מנהל את) —
#     «pays the bills» נשאר בחוץ («my job pays the bills» = הכנסה, נעול ב-939). אחרי המושא אסור «at / of / ב… / של…»
#     («handles the bills at his work», «אחראי על החשבונות בעבודה») — זה תפקיד, לא החוב הזה.
# «מממנ» נכתב «מ{2,3}נ»: normalize מכווץ אות משולשת לכפולה, ולכן «מממנת» מגיע כ«ממנת» (תוקן גם בכללי 749 / 939).
# (ב) מוסד משלם: רשימה סגורה + פועל תשלום / כיסוי צמוד + «it / this / that» / «זה». שלילה, שאלה ועבר לא נתפסים.
_RESP_OBJ_EN_941 = (r"(?:(?:all\s+)?(?:the|our|my|these|those)\s+|all\s+)?(?:bills|payments|finances|invoices|accounts|money\s+(?:stuff|matters))\b"
                    r"(?!\s+(?:at(?!\s+home\b)|of|for|in(?!\s+(?:our|the|this)\s+(?:house|household|family|home)\b)|from|to|with)\b)")
_RESP_NOUN_HE_941 = r"ה?(?:חשבונות|תשלומימ|כספימ|חובות|חשבוניות)(?![\w])(?!\s+(?:אחר\w*|ב(?!(?:בית|משפחה)(?![\w]))\w|של(?!נו(?![\w])|י(?![\w]))|אצל|ל\w))"
# פנייה עם פרטי קשר («… takes care of the bills - please email him at …») נשארת במסלול ההפניה לצד שלישי (QA32), לא הבטחה
_NO_CONTACT_941 = r"(?![^\n]*(?:@|\d{2,4}[-\s]?\d{3}[-\s]?\d{3,4}))"
_INSTITUTION_EN_941 = (r"the\s+(?:school|university|college|company|office|firm|kibbutz|municipality|council|government|army|organi[sz]ation"
                       r"|association|union|agency)")
_INSTITUTION_HE_941 = r"(?:בית\s+הספר|האוניברסיטה|המכללה|הקיבוצ|העירייה|המועצה|החברה|המשרד|הצבא|העמותה|הארגונ)"
_extend(Intent.PROMISE,
        r"\b" + _PAYER_EN_939 + r"\s+(?:usually\s+|always\s+)?(?:handles|takes\s+care\s+of|deals\s+with|looks\s+after|manages|sorts(?:\s+out)?"
        r"|is\s+(?:in\s+charge\s+of|responsible\s+for|handling|managing|taking\s+care\s+of|dealing\s+with))\s+" + _RESP_OBJ_EN_941 + _NO_CONTACT_941,
        r"\b" + _PAYER_PLURAL_EN_939 + r"\s+(?:usually\s+|always\s+)?(?:handle|take\s+care\s+of|deal\s+with|look\s+after|manage"
        r"|are\s+(?:in\s+charge\s+of|responsible\s+for|handling|managing|taking\s+care\s+of|dealing\s+with))\s+" + _RESP_OBJ_EN_941 + _NO_CONTACT_941,
        r"\b" + _INSTITUTION_EN_941 + r"\s+(?:(?:is\s+)?(?:paying|covering)|pays|covers|will\s+(?:pay|cover))\s+(?:for\s+)?(?:it|this|that)\b"
        r"(?!\s+(?:of|for|from|to)\s+(?:my|our|his|her|their|the|another|other)\b)",
        r"(?<![\w])" + _PAYER_HE_939 + r"\s+(?:כרגע\s+|עכשיו\s+)?(?:(?:אחראי|אחראית|אחראימ)\s+על\s+(?:זה(?![\w])|(?:כל\s+)?" + _RESP_NOUN_HE_941 + r")"
        r"|(?:מטפל|מטפלת|מטפלימ)\s+ב(?:כל\s+)?" + _RESP_NOUN_HE_941 + r"|(?:מנהל|מנהלת|מנהלימ)\s+את\s+(?:כל\s+)?" + _RESP_NOUN_HE_941 + r")" + _NO_CONTACT_941,
        r"(?<![\w])" + _INSTITUTION_HE_941 + r"\s+(?:משלמ|משלמת|משלמימ|מכסה|מכסימ|מ{2,3}נ|מ{2,3}נת|מ{2,3}נימ|(?:ישלמ|תשלמ|יכסה|תכסה))\s+(?:על\s+|את\s+)?זה(?![\w])")
# מבקר 759 (סט #39): «payment at month-end», «payment by the end of the month» — הודעה קצרה: תשלום + מועד
_extend(Intent.PROMISE,
        r"^\W*(?:the\s+|my\s+|full\s+)?payment\s+(?:will\s+be\s+(?:made\s+|sent\s+)?)?(?:at|by|on|before)\s+(?:the\s+)?"
        r"(?:month[\s'\"’-]*s?[\s-]*end|end\s+of\s+(?:the\s+)?month|eom|last\s+day\s+of\s+the\s+month|tomorrow|(?:sun|mon|tues|wednes|thurs|fri)day"
        r"|\d{1,2}(?:st|nd|rd|th))\b")
# מבקר 760 (סט #39): «the most I can do (right now) is 300», «יש לי רק 300 עכשיו» — הצעת סכום חלקי
_extend(Intent.PROMISE,
        r"\bthe\s+(?:most|max(?:imum)?|best)\s+(?:i|we)\s+can\s+(?:do|pay|manage|afford|send)\s+(?:right\s+now\s+|now\s+|today\s+|at\s+the\s+moment\s+)?"
        r"is\s+(?:₪|nis\s*|ils\s*)?(?:\d{1,3}(?:,\d{3})+|\d{2,7})(?![\d/.:%])",
        r"(?<![\w])(?:יש\s+(?:לי|לנו)\s+רק|אני\s+יכול(?:ה)?\s+רק|המקסימומ\s+(?:שאני\s+יכול(?:ה)?|שאפשר)(?:\s+לשלמ)?(?:\s+זה)?)\s+"
        # חובה מטבע או מילת-זמן: «יש לי רק 50» לבד (תשובה ל«עד מתי?») נשאר מלכודת-יום (255), לא הצעה
        r"(?:\d{1,3}(?:,\d{3})+|\d{2,7})(?![\d/.:%])(?:\s*(?:₪|ש\"ח|שח|שקל\w*)(?:\s+(?:עכשיו|כרגע|החודש|השבוע|היומ|מחר))?"
        r"|\s+(?:עכשיו|כרגע|החודש|השבוע|היומ|מחר))\W*$")
# מבקר 760: «I can (only) pay 500 (today)», «אני יכולה לשלם רק 500» — התחייבות לסכום (חלקי), לא שאלה ולא פשרה
_extend(Intent.PROMISE,
        r"\b(?:i|we)\s+(?:can|could)\s+(?:only\s+|just\s+)?pay\s+(?:you\s+)?(?:only\s+|just\s+)?(?:₪|nis\s*|ils\s*)?(?:\d{1,3}(?:,\d{3})+|\d{2,7})"
        r"(?![\d/.:%])(?!\s*(?:a\s+month|per\s+month|monthly|each|every|a\s+week|weekly|installments?)\b)"
        r"(?![^.!?\n]*\b(?:call\s+it|settle|close\s+(?:it|this|the)|in\s+total|total|final|and\s+that'?s\s+it)\b)",
        r"(?<![\w])(?:אני\s+|אנחנו\s+)?(?:יכול|יכולה|יכולימ|אוכל|נוכל)\s+לשלמ\s+(?:לכמ\s+)?(?:רק\s+)?(?:\d{1,3}(?:,\d{3})+|\d{2,7})"
        r"(?![\d/.:%])(?!\s*(?:בחודש|לחודש|כל\s+חודש|בתשלומ\w*|תשלומימ)(?![\w]))"
        r"(?![^.!?\n]*(?:ונסגור|וסגרנו|ונגמור|ונסיימ|וזהו|סה\"כ|סך\s+הכל|סופי))")
# מבקר 750: שירות צבאי שאינו נוסח «מילואים» — «אני בצבא», «אני חייל בסדיר», «I'm in the army», «I'm deployed», «I'm in miluim»
_ARMY_750 = (r"\bi\s*(?:['’]?m|\s+am)\s+(?:currently\s+|now\s+|still\s+)?(?:in\s+the\s+(?:army|idf|military)(?!\s+(?:surplus|store|shop|museum|base\s+store))|deployed|on\s+active\s+duty"
             r"|serving\s+in\s+the\s+(?:army|idf|military)|(?:in|doing)\s+miluim|a\s+soldier\b(?!\s+of))\b|\b(?:in|doing)\s+miluim\b"
             r"|(?<![\w])(?:אני|בעלי|אשתי)\s+(?:כרגע\s+|עכשיו\s+)?(?:ב)?(?:צבא|שירות\s+(?:צבאי|סדיר|חובה)|סדיר|קבע)(?![\w])"
             r"|(?<![\w])(?:אני\s+)?(?:חייל|חיילת)\s+(?:ב)?(?:סדיר|צבא|קבע|שירות)(?![\w])|(?<![\w])אני\s+(?:חייל|חיילת)(?![\w])")
_extend(Intent.CANT_PAY, _ARMY_750)
_RESERVIST_NOW = _RESERVIST_NOW + "|" + _RESERVIST_EN + "|" + _ARMY_750
_SENSITIVE_ILL = _SENSITIVE_ILL + "|" + _SENSITIVE_EN


# מבקר 586 · IIIIIIIIIIIII: מצוקה חריפה בעברית — אלימות במשפחה / מקלט לנשים, טיל/שריפה בבית, צו פינוי, תיק בהוצאה
# לפועל — היו unknown ⇒ עם שאלת-יתרה how_to_pay נקי (קישור+סכום), בלי כרטיס ובלי השהיה. אלימות/פגיעה בבית ⇒ distress
# (רק בן אדם); פינוי/הוצל"פ ⇒ cant_pay רגיש.
_extend(Intent.DISTRESS,
        r"(?<![\w])(?:במקלט|למקלט|מקלט)\s+(?:ל|של\s+)?(?:ה)?נשימ(?![\w])",
        r"(?<!לא )(?<![\w])(?:מכה|מרביצ|מרביצה|מתעלל|מתעללת|מאיימ|מאיימת)\s+(?:עלי|אותי|בי|לי)(?![\w])",
        r"(?<![\w])אלימות\s+(?:ב|במשפחה|בבית|במשפחה\s+שלי|זוגית)(?:\w*)?",
        r"(?<![\w])(?:טיל|רקטה|כטב\"?מ|רסיס)\w*\s+(?:\w+\s+){0,2}?(?:פגע|פגעה|נפל|נפלה)\w*\s+(?:לי\s+|לנו\s+)?(?:ב|על\s+)(?:ה)?(?:בית|דירה)",
        r"(?<![\w])(?:ה)?(?:בית|דירה)\s+(?:שלי|שלנו)\s+(?:נשרפ|נשרפה|נהרס|נהרסה|נפגע|נפגעה)(?![\w])")
_HARDSHIP_HE_586 = (r"(?<![\w])צו\s+פינוי(?![\w])|(?<![\w])(?:מפנימ|פינו|מפנה)\s+אותנו\s+מה(?:בית|דירה)"
                    r"|(?<![\w])(?:נפתח|פתחו|יש)\s+(?:לי|לנו|נגדי)\s+(?:\w+\s+)?תיק\s+(?:ב)?(?:ה)?הוצאה\s+לפועל(?![\w])"
                    r"|(?<![\w])תיק\s+(?:ב|של\s+)?(?:ה)?הוצאה\s+לפועל(?![\w])")
_extend(Intent.CANT_PAY, _HARDSHIP_HE_586)
_SENSITIVE_ILL = _SENSITIVE_ILL + "|" + _HARDSHIP_HE_586


# מבקר 590 · MMMMMMMMMMMMM: מחלה קשה / חוסר-כשירות בעברית — סרטן, שמירת הריון, גמילה, כיסא גלגלים, אלצהיימר/דמנציה
# של קרוב שהכותבת מטפלת בו — היו unknown ⇒ עם שאלת-יתרה how_to_pay נקי. עכשיו cant_pay + sensitive (דחוף).
_SENSITIVE_HE_590 = (r"(?<![\w])(?:ב|ה|מ)?(?:סרטנ|גידול\s+סרטני|אונקולוג\w*|הקרנות|טיפולי\s+(?:כימו|הקרנות|פוריות))(?![\w])"
                     r"|(?<![\w])(?:ב)?שמירת\s+הריונ(?![\w])|(?<![\w])(?:ב|ל)?גמילה(?![\w])"
                     r"|(?<![\w])(?:על\s+|ב)?כיסא\s+גלגלימ(?![\w])|(?<![\w])(?:אלצהיימר|דמנציה|שבץ|נכות\s+קשה)(?![\w])"
                     r"|(?<![\w])(?:אני\s+)?(?:מטפל|מטפלת)\s+(?:באבא|באמא|בבעלי|באשתי|בבני|בבתי|בהורימ|בסבא|בסבתא)(?![\w])")
_extend(Intent.CANT_PAY, _SENSITIVE_HE_590)
_SENSITIVE_ILL = _SENSITIVE_ILL + "|" + _SENSITIVE_HE_590
# מבקר 756: «ילדתי (לפני שבוע / השבוע)», «אני אחרי לידה», «בחופשת לידה», «אני בהריון בשמירה», «on bed rest» ⇒ רגיש
_BIRTH_756 = (r"(?<![\w])(?:ילדתי|ילדנו|הולדתי)(?=\s*$|\s*[.,!]|\s+(?:לפני|השבוע|אתמול|החודש|בשבוע|הרגע|עכשיו|לאחרונה|תאומ\w*"
              r"|בניתוח|בקיסרי|ב-?\d|בן\s+(?!\d)|בת\s+(?!\d)))"
              r"|(?<![\w])(?:אני\s+)?(?:אחרי|לאחר)\s+לידה(?![\w])|(?<![\w])(?:ב|אני\s+ב)חופשת\s+לידה(?![\w])|(?<![\w])(?:אני\s+)?יולדת(?![\w])"
              r"|(?<![\w])(?:ב)?הריונ\s+(?:ב)?(?:שמירה|סיכונ\s+גבוה|בסיכונ)(?![\w])|(?<![\w])(?:אני\s+)?בשמירה\s+(?:על\s+)?(?:ה)?הריונ(?![\w])"
              r"|\bpregnan\w*\b[^.!?\n]{0,40}\bbed[\s-]?rest\b|\bon\s+(?:strict\s+)?bed[\s-]?rest\b|\bhigh[\s-]risk\s+pregnan\w*"
              r"|\bjust\s+(?:delivered|had\s+twins)\b|\b(?:i|we)\s+(?:had|have\s+had)\s+(?:a\s+|the\s+|my\s+|our\s+)?baby\s+"
              r"(?:last|this|yesterday|two|three|a\s+few)\b")
_extend(Intent.CANT_PAY, _BIRTH_756)
_SENSITIVE_ILL = _SENSITIVE_ILL + "|" + _BIRTH_756
# מבקר 756: שריפה בבית בניסוח שכן ⇒ מצוקה (כמו «הבית שלי נשרף», 586)
_extend(Intent.DISTRESS,
        r"(?<![\w])(?:היתה|הייתה|פרצה|יש)\s+(?:לנו|לי)\s+שריפה\s+(?:ב)?(?:ה)?(?:בית|דירה)(?![\w])",
        r"(?<![\w])שריפה\s+(?:ב)?(?:ה)?(?:בית|דירה)\s+(?:שלי|שלנו)(?![\w])",
        r"(?<![\w])(?:ה)?(?:בית|דירה)\s+(?:שלי|שלנו\s+)?(?:עלה|עלתה)\s+באש(?![\w])|(?<![\w])(?:נשרפ|נשרפה)\s+(?:לנו|לי)\s+(?:ה)?(?:בית|דירה)(?![\w])",
        r"\b(?:our|my|the)\s+(?:house|home|apartment|flat)\s+(?:(?:was|got)\s+)?(?:burned|burnt|caught\s+(?:on\s+)?fire|destroyed\s+(?:by|in)\s+(?:a\s+)?fire)\b",
        r"\b(?:we|i)\s+(?:had|have\s+had|just\s+had)\s+a\s+(?:house\s+|terrible\s+|big\s+)?fire\s+(?:at|in)\s+(?:home|our|my|the)\b",
        r"\b(?:lost|lost\s+everything\s+in)\s+(?:our|my|the)\s+(?:house|home)\s+(?:to|in)\s+(?:a\s+)?fire\b")

# ═══ מבקר 213🟠: המראה באנגלית של 212 — קטין / מצוקה (אבל וחדלות פירעון: _EN_BEREAVE / _INSOLVENCY_TAG) ═══
_extend(Intent.MINOR,
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:still\s+|only\s+|just\s+)?under\s+(?:18|eighteen|age)\b",
        # הכותב/ת מזדהה כילד/ה של בעל/ת החשבון («this is her 16 year old son»); «my 16 year old son will pay» = הורה ⇒ לא
        r"\b(?:this\s+is|i\s*['’]?m|i\s+am)\s+(?:her|his|their|the)\s+(?:[1-9]|1[0-7])\s*[- ]?\s*(?:years?|yrs?|y/?o)"
        r"(?:\s*[- ]?\s*old)?\s+(?:son|daughter|kid|child|boy|girl)\b")
_extend(Intent.DISTRESS,
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:in\s+)?(?:a\s+)?(?:really\s+|very\s+|such\s+a\s+|so\s+)?(?:dark|bad)\s+place\b"
        r"(?![^.!?\n]*\b(?:financially|money|cash)\b)",
        # סט #23: «nobody would care if I was gone»
        r"\b(?:no\s*one|nobody|noone)\s+would\s+(?:care|notice|miss\s+me)\s+if\s+i\s+(?:was|were|wasn['’]?t\s+here)\b"
        r"|\bif\s+i\s+(?:was|were)\s+gone\b")
# סט #23 (גבי מנוע ⇒ 213): «I'm only fourteen» (במילים; «fifteen minutes away» ⇒ לא), «My daughter (15) answered this»
_extend(Intent.MINOR,
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:only\s+|just\s+|still\s+)?(?:nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
        r"seventeen)\b(?!\s*(?:minutes?|mins?|hours?|days?|weeks?|months?|seconds?|dollars?|bucks|shekels?|percent|%|away|late|short)\b)",
        r"\bmy\s+(?:son|daughter|kid|child|boy|girl)\s*\(\s*(?:[1-9]|1[0-7])\s*\)\s+(?:answered|replied|read|has|got|uses|is\s+using)\b")
# סט #23: «I'm forwarding this to my legal counsel», «Talk to my solicitor from now on» (בלי פועל ⇒ «my lawyer friend» לא)
_extend(Intent.LEGAL,
        r"\b(?:forward(?:ing)?|send(?:ing)?|pass(?:ing)?|refer(?:ring)?|hand(?:ing)?)\s+(?:this|it|that|your\s+\w+)\s+(?:over\s+|on\s+)?"
        r"to\s+(?:my|our)\s+(?:legal\s+counsel|lawyer|attorney|solicitor|barrister|legal\s+team)\b",
        r"\b(?:talk|speak|write|go)\s+(?:directly\s+)?(?:to|through)\s+(?:my|our)\s+(?:legal\s+counsel|lawyer|attorney|solicitor|barrister|legal\s+team)\b")

# ═══ critic סבב 147: סלנג צ׳אט בעברית — סירוב/הסרה/קטין בהודעה קצרה ═══
_extend(Intent.DISPUTE, r"^\W*" + _ANCHOR_LEAD + r"(?:אני\s+)?לא\s+(?:משלמ|משלמת|משלמימ)(?:\s+(?:וזהו|וזהו זה|בכלל|על זה|לכמ|כלומ|שקל|אגורה))*\W*$")
_extend(Intent.OPT_OUT,
        r"^\W*" + _ANCHOR_LEAD + r"(?:עזוב|עזבי|תעזוב|תעזבי)\s+אותי(?:\s+בשקט)?\W*$", r"^\W*" + _ANCHOR_LEAD + r"(?:תשכחו|תשכח|תשכחי|שכחו)\s+ממני\W*$",
        r"^\W*" + _ANCHOR_LEAD + r"(?:זה\s+)?לא\s+מעניינ\s+אותי\W*$", r"^\W*" + _ANCHOR_LEAD + r"חלאס(?:\s+(?:כבר|עמ\s+(?:זה|ה?הודעות|ה?סמסימ)))?\W*$",
        r"^\W*" + _ANCHOR_LEAD + r"נמאס(?:\s+(?:לי|כבר|לי\s+כבר))?\W*$",
        r"^\W*" + _ANCHOR_LEAD + r"אל\s+(?:תכתבו|תכתוב|תכתבי|תשלחו|תשלח|תשלחי|תפנו)\s+(?:לי|אלי|אליי)(?:\s+(?:כלומ|יותר|שוב|עוד|הודעות))*\W*$")
# ═══ מנהל 806 (תצפית 804, פתוחה ב-BACKLOG): «אל תטרידו אותי» / «אל תציקו לי» ⇒ היה «לא ברור» **בלי השהיה** — התזכורות
# המשיכו למי שביקש שיניחו לו, בעוד «תפסיקו להטריד אותי», «עזבו אותי», «don't bother me» כבר היו הסרה. עכשיו אותו דין:
# (1) הודעה שכולה הבקשה (עם «בבקשה / יותר / שוב / כבר / תודה») ⇒ הסרה; (2) בתוך משפט — רק עם מילת-תמידיות צמודה
# («אל תטרידו אותי יותר, שילמתי» ⇒ הסרה + טענת תשלום, כמו «אל תפנו אליי יותר, …»).
# גבולות: «אל תטרידו אותי היום / בשבת» ⇒ חלון (804ג) · «אל תטרידו אותי, שילמתי כבר» ⇒ טענת תשלום · «אל תציקו לי אני
# אשלם» ⇒ הבטחה · «אל תטרידו את אמא שלי» / «… בעבודה» ⇒ לא הסרה (אדם מכריע).
# ואותו פער בפועלי הפנייה: «אל תכתבו לי בבקשה» ⇒ היה «לא ברור» («בבקשה» לא היה בזנב המותר).
_HE_HARASS_VERB = r"(?:תטרידו|תטריד|תטרידי|תציקו|תציק|תציקי|תנדנדו|תנדנד|תנדנדי)"
_HE_HARASS_OBJ = r"(?:אותי|אותנו|לי|לנו)"
_HE_POLITE_LEAD = r"(?:(?:בבקשה|אנא|נא)[\s,]+)?"
_extend(Intent.OPT_OUT,
        r"^\W*" + _ANCHOR_LEAD + _HE_POLITE_LEAD + r"אל\s+" + _HE_HARASS_VERB + r"(?:\s+" + _HE_HARASS_OBJ + r")?"
        r"(?:[\s,]+(?:יותר|שוב|עוד|כבר|בכלל|בבקשה|תודה|תודה\s+רבה|אפ\s+פעמ|לעולמ))*\W*$",
        r"^\W*" + _ANCHOR_LEAD + _HE_POLITE_LEAD + r"לא\s+ל(?:הטריד|הציק|נדנד)(?:\s+" + _HE_HARASS_OBJ + r")?"
        r"(?:[\s,]+(?:יותר|שוב|עוד|כבר|בכלל|בבקשה|תודה|תודה\s+רבה))*\W*$",
        r"(?<![\w])אל\s+" + _HE_HARASS_VERB + r"(?:\s+" + _HE_HARASS_OBJ + r")?\s+(?:יותר|שוב|אפ\s+פעמ|בכלל|לעולמ)(?![\w])",
        # תצפית 806 (ד) · גבי backend 23.12: «אל תטרידו אותי, שילמתי כבר» ⇒ היה רק טענת תשלום — בקשת ההסרה לא נרשמה,
        # והתזכורות היו חוזרות אחרי הבדיקה. הבקשה כפסוקית שלמה בראש ההודעה + «שילמתי» ⇒ הסרה + טענת תשלום, בדיוק כמו
        # «הסר אותי, שילמתי כבר». «אל תציקו לי אני אשלם» (הבטחה) ו«… בעבודה» (חלון) ⇒ ללא שינוי.
        r"^\W*" + _ANCHOR_LEAD + _HE_POLITE_LEAD + r"אל\s+" + _HE_HARASS_VERB + r"(?:\s+" + _HE_HARASS_OBJ + r")?"
        r"(?:[\s,]+(?:בבקשה|כבר))?\s*[,.;:!\-–—]+\s*(?=(?:אני\s+|הרי\s+)?(?:כבר\s+)?(?:שילמתי|שילמנו|שולמ)(?![\w]))",
        r"^\W*" + _ANCHOR_LEAD + _HE_POLITE_LEAD + r"אל\s+(?:תכתבו|תכתוב|תכתבי|תשלחו|תשלח|תשלחי|תפנו)\s+(?:לי|אלי|אליי)"
        r"(?:[\s,]+(?:כלומ|יותר|שוב|עוד|הודעות|בבקשה|תודה|תודה\s+רבה))+\W*$")
_extend(Intent.MINOR, r"^\W*" + _ANCHOR_LEAD + r"(?:בנ|בת)\s+(?:1[0-7]|[5-9])(?![\d])\W*$")
# מנהל 674: «אני עוד ילד, אבא ישלם» (היה promise בלבד; «אני רק ילד» כבר זוהה) · «i am a minor» (רק «i'm a minor» זוהה)
_extend(Intent.MINOR,
        r"(?<![\w])אני\s+(?:עוד|עדיינ|בסכ\s+הכל)\s+(?:רק\s+)?(?:ילד|ילדה|נער|נערה|קטינ|קטינה)(?![\w])",
        r"\bi\s+am\s+(?:still\s+|just\s+|only\s+)?a\s+(?:minor|kid|child)\b(?!\s+(?:of|at)\b)")

# גבי מנוע (BACKLOG מנהל 674 · «בספק — המגינה מנצחת», Grok 7.12): «אני תלמיד/ה» + הורה שמשלם באותה הודעה —
# «אני תלמיד, אבא ישלם מחר» ⇒ קטין (השהיה הפיכה + כרטיס, ההבטחה משנית). «תלמיד» לבד, סטודנט, אוניברסיטה/מכללה/ישיבה/כולל
# (בוגרים) ⇒ לא. ההורה משלם = הסימן שהופך את «תלמיד» לקטין.
_extend(Intent.MINOR,
        # משפט 7.12 (legal-findings §7.12) — בקרות: גיל בוגר בהודעה («אני בן 25»), «תלמיד נהיגה», «לתואר».
        r"\A(?![\s\S]*(?<![\w])(?:בנ|בת)\s+(?:1[89]|[2-9]\d|1\d\d)(?!\d))[\s\S]*?"
        r"(?<![\w])אני\s+(?:עוד\s+|עדיינ\s+|רק\s+)?(?:תלמיד|תלמידה)(?![\w])"
        r"(?!\s+(?:ב|ל|של\s+)?(?:ה)?(?:אוניברסיטה|מכללה|ישיבה|כולל|תואר|דוקטורט|מאסטר|אולפנ|קורס|סמינר|נהיגה|טיס))"
        r"(?=[^.!?\n]{0,40}?(?:אבא|אמא|ההורימ|הורימ|אבי|אמי|ההורה)(?:\s+(?:שלי|שלנו))?\s+"
        r"(?:ישלמ|תשלמ|ישלמו|משלמ|משלמת|משלמימ|יעביר|תעביר|יעבירו|יסדר|תסדר|יסדרו|מטפל|מטפלת|אחראי|אחראית))")

# ═══ מנהל 711 (מבקר 463 · XXXXXXXX 🟠, §30א): מילות ההסרה התקניות של ספקי SMS והסרה בחסר ⇒ היו UNKNOWN ═══
# «END» / «QUIT» / «CANCEL» / «STOPALL» / «REVOKE» כהודעה **שלמה** — הספק כבר חוסם את המספר, והמנוע המשיך לחשוב שהלקוח
# פעיל (התזכורות ממשיכות להיספר ולהישלח). צר בכוונה: רק המילה לבדה (עם פיסוק, בלי «?») — «cancel my order», «end of
# month», «I quit my job», «cancel?», «please cancel» (לא ברור מה לבטל, והספק לא חוסם) — לא נתפסים.
# «cancel (the) reminders / messages / texts» — ביטול של ההודעות עצמן; לא «cancel the invoice / late fee / order», ולא בתנאי
# («cancel the reminders when I pay» — התנאי מתקיים ממילא כשמשולם).
# «בלי הודעות בבקשה» — התבנית הוותיקה דרשה סוף הודעה מיד אחרי «הודעות». «חסמתי אתכם» / «חסמתי את המספר (שלכם)» /
# «אני חוסם/ת אתכם» / «(I) blocked you» — הלקוח מודיע שחסם; לא «חסמתי את הכרטיס», לא «לא חסמתי», לא «בטעות».
_extend(Intent.OPT_OUT,
        r"^[\s.!,]*(?:end|quit|cancel|stopall|revoke)[\s.!,]*$",
        r"(?<!don't )(?<!dont )(?<!do not )(?<!not to )(?<!never )\bcancel\s+(?:(?:all|the|these|those|your|ur|my|any|"
        r"further|future|upcoming|remaining|of)\s+){0,4}(?:reminders?|messages|texts|sms|notifications|alerts)\b(?!\s+(?:(?:i|we)\s+sent|when|once|after|if|until|unless)\b)",
        r"בלי\s+(?:עוד\s+)?(?:הודעות|תזכורות|מסרונים|סמסים)(?:\s+(?:יותר|בבקשה|תודה|בכלל|מכם))+\W*$",
        r"(?<!לא )(?:חסמתי|חסמנו)\s+(?:אתכם|אותכם|את\s+המספר(?:\s+(?:שלכם|הזה))?)(?![\w])(?!\s+(?:בטעות|בלי\s+כוונה))",
        r"(?<!לא )(?:אני\s+)?(?:חוסם|חוסמת)\s+(?:אתכם|אותכם)(?![\w])",
        r"(?<!not )(?<!n't )(?<!never )(?:^\W*|\bi\s*(?:'?ve|\s+have)?\s*(?:just\s+|already\s+)?)blocked\s+(?:u|you|ya|y'?all)\b"
        r"(?!\s+(?:by\s+(?:mistake|accident)|accidentally))")

# ═══ מנהל 797 (מבקר 532 · AAAAAAAAAAA 🟠): בקשת הסרה באנגלית **במילים מלאות** ═══
# החוק של סבב 94 (`do\s*n'?t`) תפס רק את הקיצור: «don't contact me» ⇒ הסרה, «Do not contact me» ⇒ «לא ברור», והלקוחה
# נשארה בסבב התזכורות. אותה משפחה נפלה גם בקיצור כשהפועל אינו ברשימה: «don't send me messages», «don't bother me»,
# «I don't want to be contacted», «I do not want to receive any more texts», «don't contact this number».
# בכוונה בלי סייג זמן («do not text me at night») — כמו הקיצור הוותיק: ספק ⇒ מפסיקים לפנות.
# לא נתפס: «you never text me back» / «if you do not contact me by Friday» (נושא לפני השלילה = תלונה / תנאי, לא בקשה),
# «do not send me the link» / «do not text me the link, email it» (מושא שאינו הודעות), «do not call me» (גבי לא מתקשרת — נשאר כמו שהיה).
_EN_NOT = r"(?<!you )(?<!u )(?<!they )(?<!ya )(?<!who )(?<!to )\b(?:do\s*n[o'’]?t|do\s+not|never)\s+(?:ever\s+)?"
_EN_CONTACT_VERB = r"(?:text|txt|message|msg|e-?mail|contact|sms|write(?:\s+to)?|bother|harass|spam|pester)"
# «do not text me the link, email it» = העדפת ערוץ לפרט אחד, לא הסרה ⇒ מושא ישיר אחרי «me» מבטל (גם בחוק הוותיק של 94).
_EN_ME = r"(?:me|us|this\s+(?:number|phone)|my\s+(?:number|phone|cell|mobile))\b(?!\s+(?:the|a|an|my|your|ur)\s+\w)"
_EN_MSGS = r"(?:messages?|texts?|sms|e-?mails?|reminders?|notifications?|alerts?)\b"
_extend(Intent.OPT_OUT,
        _EN_NOT + _EN_CONTACT_VERB + r"\s+" + _EN_ME,
        _EN_NOT + r"send\s+(?:(?:me|us)\s+)?(?:(?:any|more|another|further|these|those|your|ur|such)\s+){0,3}" + _EN_MSGS,
        r"\b(?:asked|told)\s+(?:you|u|ya)\s+(?:(?:many|several|\d+)\s+times\s+)?(?:not|never)\s+to\s+"
        + _EN_CONTACT_VERB + r"\s+" + _EN_ME,
        r"\b(?:i|we)\s+(?:do\s*n[o'’]?t|do\s+not)\s+(?:want|wish)\s+(?:to\s+be\s+(?:contacted|texted|messaged|e-?mailed|bothered)"
        r"|(?:to\s+(?:receive|get)\s+)?(?:(?:any|more|another|further|these|those|your|ur|such)\s+){0,3}" + _EN_MSGS + r")")

# ═══ מנהל 798 (מבקר 533ב · CCCCCCCCCCC 🟡): «do not contact me before Sunday» = בקשה **זמנית**, לא הסרה לצמיתות ═══
# 797 (וגם הקיצור הוותיק של סבב 94) הסירו לצמיתות את מי שכתב במפורש «רק לא עכשיו»: «do not contact me before Sunday»,
# «don't text me until next week», «Never text me on Shabbat». המקבילה העברית («אל תפנו אליי לפני ראשון») מעולם לא
# הייתה הסרה. עכשיו: שלילה + פועל פנייה + me + **חלון זמן מפורש** ⇒ לא הסרה; רצפת ההגנה ב-`respond` (כוונה מגינה
# שנפלה בעידון) נותנת השהיה + כרטיס לבעל העסק, כך שגם לא ממשיכים לשלוח בתוך החלון שהלקוח ביקש.
# נשאר הסרה: בלי חלון («Do not contact me»), «at night» (נעול ב-797), תנאי שאינו זמן («until you fix the invoice»),
# וכל הודעה שיש בה בקשת הסרה גם בלי הפסוקית («Stop. Do not text me before Sunday» ⇒ הסרה).
_EN_DAYNAME = (r"(?:(?:sun|mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?)(?:day)?s?|shabbat|shabbos|sabbath|"
               r"(?:the\s+)?weekends?|(?:the\s+)?holidays?)")
_EN_WHEN = (r"(?:" + _EN_DAYNAME + r"|tomorrow|tonight|today|(?:next|this)\s+(?:week|month|year|weekend|" + _EN_DAYNAME + r")|"
            r"the\s+(?:end|beginning|start|middle)\s+of\s+(?:the\s+|this\s+|next\s+)?(?:week|month|year)|"
            r"(?:the\s+)?\d{1,2}(?:st|nd|rd|th)\b|\d{1,2}[/.]\d{1,2}|\d{1,2}(?::\d{2})?\s*(?:am|pm)\b|"
            r"(?:after\s+)?(?:passover|pesach|sukkot|rosh\s+hashanah|yom\s+kippur|hanukkah|chanukah|purim|shavuot)|"
            r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\b)")
_EN_WINDOW = (r"(?:(?:before|until|till?|'?til)\s+(?:(?:at\s+least|after)\s+)?" + _EN_WHEN
              + r"|on\s+(?:" + _EN_DAYNAME + r"|" + _EN_WHEN + r")"
              r"|today|tonight|this\s+(?:week|weekend|month|morning|afternoon|evening)|for\s+now|right\s+now|at\s+the\s+moment"
              r"|for\s+(?:a|the\s+next|the\s+coming|another)\s+(?:few\s+|couple\s+of\s+|\d+\s+)?(?:days?|weeks?|months?|while)"
              r"|during\s+(?:the\s+)?(?:" + _EN_DAYNAME + r"|week|day|work(?:ing)?\s+hours))")
# מנהל 800 · FFFFFFFFFFF: היתר לפנות שוב בהמשך המשפט («you can», «is fine / ok», «works», «again», «feel free»); שלילה
# («you can't», «is not ok», «not fine») אינה היתר.
_EN_AFTER_PERMIT = (r"(?![^.!?\n]*(?:\b(?:never|ever|not|no|cannot|neither|nor|either)\b|n['’]t\b|\b(?:cant|wont|dont)\b))"
                    r"[^.!?\n]*\b(?:(?:you|u|ya)\s+(?:can|may|could)\b|fine\b|ok\b|okay\b|alright\b"
                    r"|works\b|again\b|feel\s+free\b|go\s+ahead\b|(?:is|are|you['’]?re)\s+welcome\b)")
# מנהל 806 (מבקר 541 · MMMMMMMMMMM 🔴, רגרסיה מ-805): מילות-התמידיות של 805 (always / beyond / every day / from now on /
# onwards …) משמשות גם לניסוח **היתר** אחרי החלון — «tonight, beyond that you can», «today, every day after that is fine»,
# «today - always available tomorrow», «from now on only after 5pm» ⇒ היו הסרה לצמיתות של מי שהתיר במפורש. היתר באותו
# משפט (בלי שלילה) ⇒ לא תמידיות ⇒ חלון. «today and always, ok?» (ok כשאלת-אישור, לא נשוא) נשאר הסרה.
# מנהל 808 (מבקר 542 · NNNNNNNNNNN 🔴, רגרסיה מ-806): היתר **לערוץ אחר** («you can email me», «feel free to email», «you can
# send a letter», «email works», «you can call my lawyer», «you can write to him») אינו היתר לחזור ולשלוח SMS — הסירוב
# התמידי נשאר הסרה. היתר סתמי («beyond that you can», «is fine», «works») ממשיך להיחשב חלון (806).
_EN_OTHER_CHANNEL = (r"(?:e-?mail|mail|call|phone|ring|fax|post|whats?app"
                     r"|write\s+to\s+(?:him|her|them|my|the|our)|talk\s+to|speak\s+(?:to|with)|reach\s+(?:out\s+to\s+)?(?:him|her|them|my)"
                     r"|contact\s+(?:him|her|them|my)"
                     r"|send\s+(?:(?:me|us|him|her|them)\s+)?(?:an?\s+|the\s+)?(?:letter|e-?mail|mail|fax|invoice\s+by)"
                     r"|(?:\w+\s+){1,3}(?:by|via|through|over)\s+(?:e-?mail|mail|post|letter|phone|fax|whats?app))\b")
# מנהל 809 (מבקר 543ב · PPPPPPPPPPP 🔴, רגרסיה מ-808): 808 בדק רק את המילה הראשונה אחרי «you can» ⇒ «you can email or text
# me», «you can call or text», «you can email, text, whatever», «you can call me anytime» נמחקו כהיתר ⇒ הסרה לצמיתות של
# מי שהתיר SMS במפורש. היתר לערוץ אחר נפסל רק כש**שארית המשפט** לא מזכירה SMS (text / message / sms) ולא היתר גורף
# (anytime / whatever / any way / both).
# מנהל 810 (מבקר 544ב · RRRRRRRRRRR 🔴, רגרסיה מ-809): «you can email me instead of texting» / «rather than text» — אזכור
# SMS אחרי «instead of / rather than / in place of» הוא היפוך ההיתר, לא היתר; «anything» («email me the invoice and
# anything») אינו היתר גורף לערוץ ⇒ הוסר מהרשימה.
_EN_SMS_TOO_809 = (r"(?![^.!?\n]*\b(?<!instead of )(?<!instead of a )(?<!rather than )(?<!rather than a )(?<!in place of )"
                   r"(?<!than )(?<!instead of the )"
                   r"(?:te?xt(?:s|ing)?|messag(?:e|es|ing)|msgs?|sms|any\s*time|whatever|whichever"
                   r"|any\s*(?:way|how)|both)\b)")
_EN_YOU_CAN_805 = (r"(?:you|u|ya)\s+(?:can|may|could)\b(?!\s+(?:always\s+|still\s+|just\s+|only\s+|instead\s+)?" + _EN_OTHER_CHANNEL
                   + _EN_SMS_TOO_809 + r")")
_EN_WORKS_805 = (r"(?<!mail )(?<!letter )(?<!phone )(?<!post )(?<!fax )(?<!whatsapp )(?<!calling )(?<!mailing )(?<!call )works\b")
_EN_FEEL_FREE_805 = (r"(?:feel\s+free|go\s+ahead)\b(?!\s+(?:to\s+|and\s+)?" + _EN_OTHER_CHANNEL + _EN_SMS_TOO_809 + r")")
_EN_PERMIT_805 = (r"(?!\s+(?:ok|okay|fine|alright|available|happy|glad|free|welcome)\b)"
                  r"(?!(?![^.!?\n]*(?:\b(?:never|ever|not|no|cannot|neither|nor|either)\b|n['’]t\b|\b(?:cant|wont|dont)\b))"
                  r"[^.!?\n]*\b(?:" + _EN_YOU_CAN_805 +
                  r"|(?:is|are|am|be)\s+(?:totally\s+|perfectly\s+|all\s+)?(?:fine|ok|okay|alright|good|welcome|available)\b"
                  r"|(?:i|that|it|you|we)['’]?(?:s|m|re)\s+(?:totally\s+|perfectly\s+|all\s+)?(?:fine|ok|okay|alright|good|welcome|available)\b"
                  r"|" + _EN_WORKS_805 + r"|" + _EN_FEEL_FREE_805 + r"|only\s+(?:after|before|at|from|between|on|in|by|when|if|via)\b))")
_EN_AFTER_THAT = r"(?:any\s*time\b|(?:any\s+(?:day|time)\s+)?after\s+(?:that|it|this)\b)"
# מנהל 799 (מבקר 534ב · EEEEEEEEEEE 🟡, תוקף 798): מילת-תמידיות **אחרי** חלון הזמן גוברת עליו — «tonight or ever again»,
# «today or ever», «today, tomorrow or ever», «on Shabbat or any other day», «this week or after that» ⇒ הסרה (כמו לפני 798).
# «never» שפותח חלון נוסף («today, and never on Shabbat») אינו תמידיות; «don't ever text me on Shabbat» (לפני החלון) ⇒ חלון.
_EN_WINDOW_THEN_FOREVER = _c(
    _EN_WINDOW + r"\b[^.!?\n]{0,40}?(?:(?:\b(?:or|and|nor|not|&)\s+|,\s*)(?:(?:not\s+)?ever\b|never\b(?!\s+(?:on|before|until|till?|during)\b)"
    r"|any\s+other\s+(?:day|time|date)s?\b|at\s+all\b|forever\b|for\s+good\b|permanently\b|in\s+the\s+future\b"
    # מנהל 805 (מבקר 540 · LLLLLLLLLLL 🔴, תוקף 804): «stop texting me today and always / from now on / and beyond /
    # every day / every week after / onwards / henceforth / for always» — תמידיות שהרשימה (שנבנתה ל-«do not contact me»)
    # לא הכירה ⇒ 804 הפך סירוב תמידי מפורש להשהיה. «always text me after 5» (always + פועל פנייה) אינו תמידיות.
    r"|(?:(?:for\s+)?always\b(?!\s+(?:text|message|msg|call|e-?mail|write|contact|send|reach|use|ask)\b)"
    r"|from\s+(?:now|here|today|this\s+(?:day|moment|point))\s+on(?:wards?)?\b(?!\s+(?:(?:please|just|only)\s+)?(?:text|message|msg|call|e-?mail|write|contact|send|reach|use|ask|is|are|works?|would|will)\b)|beyond\b|onwards?\b|hence(?:forth|forward)\b"
    r"|every\s+(?:single\s+)?(?:other\s+)?(?:day|night|week|month|year|time)\b(?!\s+(?:before|until|till?|at|from|between|is|are|works?|would|will|except|but)\b)"
    r"|all\s+(?:future|other)\s+(?:days?|times?|dates?|weeks?|months?|years?)\b|for\s+the\s+rest\s+of\b)" + _EN_PERMIT_805 + r")"
    # מנהל 805 (LLLLLLLLLLL): מילת-התמידיות בפסוקית נפרדת — «today. and forever.», «today! Forever!», «tonight - forever».
    # רק מילים חד-משמעיות (לא «never», שפותח גם «never mind»).
    r"|(?:[.!?]+\s*|\s+[-–—]+\s*)(?:(?:and|or|&)\s+)?(?:forever\b|for\s+good\b|permanently\b|for\s+ever\b|not\s+ever\b"
    r"|(?:(?:for\s+)?always|from\s+now\s+on)\b" + _EN_PERMIT_805 + r")(?!\s+(?:text|message|msg|call|e-?mail|write|contact|send|reach|use|ask)\b)"
    # מנהל 801 (מבקר 536 · HHHHHHHHHHH 🔴, תוקף 800): «after that» / «anytime» שמחובר בברירה/שלילה («or / nor / not (any time)
    # after that» = גם אחר כך לא) הוא תמידיות בלי קשר להמשך המשפט — «today or anytime after that, okay», «… you can email me».
    r"|\b(?:or|nor|not)\s+" + _EN_AFTER_THAT +
    # מנהל 800 (מבקר 535 · FFFFFFFFFFF 🔴, תוקף 799): אחרי פסיק / «and» — תמידיות רק כשאין אחריהם היתר:
    # «this week, after that you can», «today, after that it's fine», «tonight, any time after that works» ⇒ חלון (כמו 798).
    r"|(?:\b(?:and|&)\s+|,\s*)" + _EN_AFTER_THAT + r"(?!" + _EN_AFTER_PERMIT + r"))")
_EN_WINDOW_CLAUSE = _c(
    r"(?:" + _EN_NOT + _EN_CONTACT_VERB + r"\s+" + _EN_ME
    + r"|" + _EN_NOT + r"send\s+(?:(?:me|us)\s+)?(?:(?:any|more|another|further|these|those|your|ur|such)\s+){0,3}" + _EN_MSGS
    + r")(?:\s+(?:again|any\s*more|please|pls))?\s+" + _EN_WINDOW + r"\b"
    # מנהל 804 (תצפית 800א): «stop texting me today, after that ok» / «please stop messaging me until Sunday» — אותה בקשה
    # זמנית בפועל «stop <פועל>ing me». «stop texting me» בלי חלון, ו«… today or ever» (799) ⇒ הסרה כרגיל.
    # «stop sending reminders until Friday» נשאר הסרה (נעול ב-299) ⇒ רק «stop <פועל>ing me».
    r"|\b(?:please\s+|pls\s+|just\s+)?stop\s+(?:(?:messaging|texting|txting|contacting|writing(?:\s+to)?|e-?mailing|bothering"
    r"|spamming)\s+" + _EN_ME
    # «stop texting me right now» = «מיד», לא חלון ⇒ נשאר הסרה.
    + r")(?:\s+(?:again|any\s*more|please|pls))?\s+(?!right\s+now\b)" + _EN_WINDOW + r"\b")

# ═══ מנהל 804 (תצפיות 797א / 797ב / 799 / 798 שנשארו פתוחות ב-BACKLOG) ═══
# (א) «please don't stop texting me» / «feel free to never stop texting me» ⇒ היה הסרה לצמיתות של מי שביקש **להמשיך**.
#     שלילה צמודה לפני «stop <פועל>ing» ⇒ לא הסרה (רצפת ההגנה ב-respond עדיין משהה ומעלה כרטיס — אדם מכריע).
#     «you never stop texting me» (נושא לפני השלילה = תלונה) ו«why not stop texting me» ⇒ נשארים הסרה.
_EN_NEG_STOP = _c(
    r"(?<!you )(?<!u )(?<!they )(?<!ya )(?<!who )\b(?:do\s*n[o'’]?t|do\s+not|never)\s+(?:ever\s+)?(?:please\s+)?"
    r"stop\s+(?:sending|messaging|texting|contacting|writing|emailing|calling)\b"
    r"(?:\s+(?:to\s+)?(?:me|us)\b)?(?:\s+(?:(?:any|more|these|those|your|ur|the)\s+){0,2}" + _EN_MSGS + r")?")
# (ב) «don't call me» / «do not call me» ⇒ היה `callback` («הלקוח ביקש שיחזרו אליו») — ההפך מהבקשה.
#     שלילה + call/phone/ring + me ⇒ לא callback. עם מילת-תמידיות («ever», «again», «anymore», «at all») ⇒ הסרה:
#     «don't call me tonight or ever», «never call me again». «don't call me, text me» ⇒ לא callback ולא הסרה.
_EN_NO_CALL = _c(_EN_NOT + r"(?:call|phone|ring|dial)\s+" + _EN_ME)
_EN_NO_CALL_FOREVER = _c(
    _EN_NOT + r"(?:call|phone|ring|dial)\s+" + _EN_ME
    + r"[^.!?\n]{0,40}?\b(?:(?:not\s+)?ever|again|any\s*more|at\s+all|forever|for\s+good)\b")
#     ובעברית: «אל תתקשרו אליי» ⇒ היה `callback`; «אל תתקשרו אליי יותר / שוב / אף פעם» ⇒ הסרה.
_HE_NO_CALL_PAT = (r"(?<![\w])(?:אל\s+(?:תתקשרו|תתקשר|תתקשרי|תחייגו|תצלצלו|תחזרו|תחזור)|(?:נא\s+|בבקשה\s+)?לא\s+להתקשר)"
                   r"\s+(?:אליי|אלי|אלינו|לי|לנו)(?![\w])")
_HE_NO_CALL = _c(_HE_NO_CALL_PAT)
_HE_NO_CALL_FOREVER = _c(_HE_NO_CALL_PAT + r"[^.!?\n]{0,30}?(?<![\w])(?:יותר|שוב|ו?אפ\s+פעמ|ו?בכלל|ו?לעולמ|לתמיד)(?![\w])")
_NO_CALL_FILLER = _c(r"(?<![\w])(?:please|pls|plz|thanks|thank\s+you|thx|ok|okay|hi|hello|hey|בבקשה|תודה|רבה|אנא|נא|שלומ|היי)(?![\w])")


# תצפית 806 (ג) · גבי backend 23.12: «don't call me at work» / «אל תתקשרו אליי בעבודה / בלילה» ⇒ היה «לא ברור» **בלי
# השהיה** (הזנב «at work» הוציא את ההודעה מ«הבקשה לבדה»). בקשה מוגבלת במקום/זמן היא עדיין בקשה על הפניות — אותו דין
# של «don't call me» (השהיה + כרטיס `no_call`), והכרטיס אומר שהבקשה מוגבלת. רק זנב מקום/זמן מרשימה סגורה; כל תוכן
# אחר («don't call me at work, text me instead», «…, I'll pay friday») ⇒ ללא שינוי (אותו דין של 806).
_NO_CALL_QUALIFIER = _c(
    r"(?<![\w])(?:(?:at|during|in|on|while\s+(?:i'?m|i\s+am)\s+at)\s+(?:my\s+|the\s+)?"
    r"(?:work\s*hours|working\s+hours|business\s+hours|work|job|office|nights|night|the\s+evening|evenings|evening|"
    r"the\s+morning|mornings|morning|weekends?|shabb?at|lunch)|tonight|at\s+night"
    r"|(?:ב|ל)(?:עבודה|משרד|לילה|לילות|בוקר|ערב|ערבימ|צהריימ|שבת|שבתות|סופ\"ש|סופש|סופי\s+שבוע|חגימ)"
    r"|בשעות\s+(?:ה)?(?:עבודה|לילה|הערב|הבוקר)|כשאני\s+(?:ב)?עבודה)(?![\w])")


def _no_call_kind(t: str) -> str | None:
    """מנהל 806: ההודעה כולה «אל תתקשרו אליי» / «don't call me» (עם נימוס בלבד) ⇒ 'plain'; עם זנב מקום/זמן בלבד
    («at work», «בלילה») ⇒ 'qualified'; אחרת None (יש תוכן אחר / היתר לערוץ אחר)."""
    rest = t
    hit = False
    if re.search(r"[a-z]", t) and _EN_NO_CALL.search(t):
        rest, hit = _EN_NO_CALL.sub(" ", rest), True
    if _HE_NO_CALL.search(t):
        rest, hit = _HE_NO_CALL.sub(" ", rest), True
    if not hit:
        return None
    strip = " ,.;:!?-–—'\""
    rest = _NO_CALL_FILLER.sub(" ", rest)
    if not rest.strip(strip):
        return "plain"
    return "qualified" if _NO_CALL_QUALIFIER.search(rest) and not _NO_CALL_QUALIFIER.sub(" ", rest).strip(strip) else None


def _no_call_only(t: str) -> bool:
    """מנהל 806: ההודעה כולה «אל תתקשרו אליי» / «don't call me» (עם נימוס בלבד) — בלי תוכן אחר ובלי היתר לערוץ אחר."""
    return _no_call_kind(t) == "plain"


# ═══ מנהל 807 (שורת 806 ב-BACKLOG): תלונת הטרדה שאינה בקשת הסרה נקייה ⇒ היה «לא ברור» **בלי השהיה** ═══
# «אל תטרידו אותי בעבודה», «אל תציקו לי עם זה, אני יודע», «למה אתם מטרידים אותי», «אתם מציקים לי», «זו הטרדה» — הלקוח
# אומר שהפניות מפריעות לו, והתזכורות המשיכו כרגיל (באנגלית «why are you harassing me» / «this is harassment» כבר
# עוצרים). זו לא בקשת הסרה מפורשת ⇒ לא מסירים לצמיתות על ניחוש, ולא ממשיכים לשלוח על ניחוש: השהיה + כרטיס, אדם מכריע.
# רק כשאין כוונה אחרת (UNKNOWN / THANKS) — «אל תציקו לי אני אשלם» נשאר הבטחה, «…, שילמתי כבר» נשאר טענת תשלום.
# גבולות: שלילה («אתם לא מטרידים אותי», «זו לא הטרדה»), גוף שלישי («אל תטרידו את אמא שלי», «הילדים מציקים לי»),
# התנצלות של הלקוח («סליחה על ההטרדה», «סליחה שאני מטריד») ⇒ ללא שינוי.
_HE_HARASS_SITUATIONAL = _c(r"(?<![\w])אל\s+" + _HE_HARASS_VERB + r"\s+" + _HE_HARASS_OBJ + r"(?![\w])")
_HE_HARASS_PRESENT = r"(?:מטרידימ|מטרידות|מציקימ|מציקות|מנדנדימ|מנדנדות|מטרטרימ|מטרטרות)"
_HE_HARASS_COMPLAINT = _c(
    # «(למה / כמה / מה) (אתם) מטרידים אותי» — גוף שני רבים; שלילה צמודה («לא מטרידים») לא נתפסת
    # נושא אחר («הילדים מציקים לי», «הם מטרידים אותי») לא נתפס: רק תחילת פסוקית או מילה מקדימה מהרשימה
    r"(?:^|[.,!?;:\n]\s*|(?<![\w])(?:אתמ|אתנ|למה|מדוע|כמה|אבל|כי|ש|ו)\s*)"
    r"(?:(?:אתמ|אתנ|כבר|ממש|רק|סתמ|עדיינ|שוב|פשוט|כל\s+הזמנ)\s+)*"
    + _HE_HARASS_PRESENT + r"\s+" + _HE_HARASS_OBJ + r"(?![\w])"
    # «תפסיקו עם ההטרדות», «די עם ההטרדות», «מספיק עם הנדנודים»
    r"|(?<![\w])(?:תפסיקו|תפסיק|תפסיקי|די|מספיק|נמאס\s+לי|נמאס)\s+(?:כבר\s+)?(?:עמ|מ)\s*ה(?:הטרדות|הטרדה|נדנודימ|הצקות)(?![\w])"
    # «זו הטרדה», «זאת ממש הטרדה», «זה כבר הטרדה»
    r"|(?<![\w])(?:זו|זאת|זה|זוהי)\s+(?:ממש\s+|כבר\s+|פשוט\s+)*הטרדה(?![\w])")


# (ג) חלון זמן בעברית: «אל תפנו אליי לפני ראשון» / «אל תכתבו לי השבוע» ⇒ היה «לא ברור» **בלי השהיה** — התזכורות
#     המשיכו בתוך החלון שהלקוח ביקש. עכשיו (ב-respond): השהיה + כרטיס, כמו «do not contact me before Sunday» (798).
#     «… ואף פעם / ובכלל / לעולם» אחרי החלון ⇒ הסרה (המקבילה של 799). «אל תשלחו לי הודעות בשבת» נשאר הסרה לצמיתות
#     (כך היה; ההכרעה ⚖️ של 798 — בקשה זמנית מול §30א — עדיין פתוחה, ולא מורידים הגנה לפניה).
_HE_DAY = r"(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי|שבת|מוצש|מוצאי\s+שבת)"
_HE_WHEN = (r"(?:(?:יומ\s+)?" + _HE_DAY + r"|מחר|מחרתיימ|(?:ה)?ערב|(?:ה)?לילה|סופ\s+ה?(?:שבוע|חודש|שנה)|תחילת\s+ה?(?:שבוע|חודש|שנה)"
            r"|ה?(?:שבוע|חודש|שנה)\s+הבא(?:ה)?|(?:אחרי\s+)?(?:ה)?(?:חג|חגימ|פסח|סוכות|ראש\s+השנה|יומ\s+כיפור|כיפור|חנוכה|פורימ|שבועות)"
            r"|ה?-?\d{1,2}(?:[/.]\d{1,2})?(?:\s+ל?חודש)?)(?![\w])")
_HE_WINDOW = (r"(?:(?:לפני|עד(?:\s+ל)?(?:\s+אחרי)?)\s*" + _HE_WHEN
              + r"|ב(?:יומ\s+|ימי\s+)?(?:" + _HE_DAY + r"|שבתות|חג|חגימ|סופש|סופ\s+ה?שבוע)(?![\w])"
              r"|(?:היומ|הערב|הלילה|מחר|השבוע|החודש|כרגע|בינתיימ|לעת\s+עתה|עכשיו)(?![\w])"
              r"|ב(?:ימימ|שבוע|שבועות|חודש|חודשימ)\s+הקרוב(?:ימ|ות)?(?![\w]))")
_HE_NO_CONTACT = (r"(?<![\w])(?:אל\s+(?:תפנו|תפנה|תפני|תשלחו|תשלח|תשלחי|תכתבו|תכתוב|תכתבי|תסמסו|תטרידו|תטריד|תציקו|תציק"
                  r"|תיצרו\s+(?:איתי\s+|עימי\s+)?קשר)"
                  r"|(?:נא\s+|בבקשה\s+)?לא\s+ל(?:פנות|שלוח|כתוב|סמס|הטריד|יצור\s+(?:איתי\s+)?קשר))(?![\w])"
                  r"(?:\s+(?:אליי|אלי|אלינו|לי|לנו|אותי|אותנו|איתי|איתנו))?"
                  r"(?:\s+(?:עוד\s+|יותר\s+)?(?:הודעות|תזכורות|מסרונימ|סמסימ|מיילימ|הודעה|תזכורת))?"
                  r"(?:\s+(?:בבקשה|שוב|יותר))?\s+" + _HE_WINDOW)
_HE_WINDOW_CLAUSE = _c(_HE_NO_CONTACT)
# מבקר 739 🔴 (הכרעת 798 — חלון-זמן לעולם לא ממשיך לשלוח): הצורה **החיובית** — «תשלחו רק אחרי 18:00», «תשלחו לי רק
# בערב», «לא בבוקר בבקשה», «only on weekends please». פועל-פנייה + «רק» + זמן, או הודעה שכולה חלון-זמן. «אשלם רק אחרי
# 18:00» / «I can only pay on weekends» — זמן תשלום, לא זמן פנייה ⇒ לא כאן.
_POS_PERIOD_739 = (r"(?:ה)?(?:ערב|ערבימ|בוקר|בקרימ|צהריימ|לילה|לילות|סופש|סופ\s+ה?שבוע|סופי\s+שבוע|שבת|שבתות|שעות\s+ה?\S+"
                   r"|ימי\s+\S+|יומ\s+\S+)")
_POS_WINDOW_739 = _c(
    r"(?<![\w])(?:תשלחו|תשלח|תשלחי|שלחו|תכתבו|תכתוב|תכתבי|כתבו|תפנו|תפנה|פנו|תסמסו|תתקשרו|תתקשר)\s+(?:לי\s+|לנו\s+|אליי\s+|אלי\s+)?"
    r"(?:הודעות\s+|תזכורות\s+)?(?:רק|אך\s+ורק)\s+(?:(?:אחרי|אחר|לפני|בין|עד|מ-?|משעה|אחרי\s+השעה)\s*\d"
    r"|(?:אחרי|לפני)\s+" + _POS_PERIOD_739 + r"|ב" + _POS_PERIOD_739 + r")"
    r"|^\W*(?:ו?רק\s+)?לא\s+(?:ב|לפני\s+ה?|אחרי\s+ה?)" + _POS_PERIOD_739 + r"(?:\s+(?:בבקשה|תודה|אם\s+אפשר))*\W*$"
    r"|^\W*(?:please\s+)?(?:only|not)\s+(?:on\s+|at\s+|in\s+(?:the\s+)?|after\s+|before\s+|between\s+|during\s+)"
    r"(?:weekends?|weekdays?|evenings?|mornings?|afternoons?|nights?|work(?:ing)?\s+hours|\d{1,2}(?::\d\d)?\s*(?:am|pm)?"
    r"|(?:mon|tues|wednes|thurs|fri|satur|sun)days?)(?:\s+(?:please|thanks|thank\s+you))*\W*$")
# מנהל 809 (מבקר 543 · OOOOOOOOOOO 🟡, תוקף 804ג): «אל תשלחו לי הודעות היום, מחר אפשר» — הדפוס הבסיסי («אל תשלחו») תפס
# קודם ⇒ הסרה לצמיתות של מי שכתב שמחר מותר, בעוד «אל תפנו אליי היום, אחרי זה אפשר» ⇒ חלון. חלון **חד-פעמי** (לא «בשבת» /
# «בלילה» החוזרים — ⚖️ של 798 עדיין פתוח) + **היתר מפורש** בהמשך המשפט, בלי שלילה ⇒ לא הסרה (ב-respond: השהיה + כרטיס).
_HE_WINDOW_ONCE = (r"(?:(?:לפני|עד(?:\s+ל)?(?:\s+אחרי)?)\s*" + _HE_WHEN
                   + r"|(?:היומ|הערב|הלילה|מחר|השבוע|החודש|כרגע|בינתיימ|לעת\s+עתה|עכשיו)(?![\w])"
                   r"|ב(?:ימימ|שבוע|שבועות|חודש|חודשימ)\s+הקרוב(?:ימ|ות)?(?![\w]))")
_HE_PERMIT_REDIRECT_810 = (
    r"(?![^.!?\n]*(?<![\w])(?:תכתבו|תכתוב|תכתבי|תפנו|תפנה|תפני|תשלחו|תשלח|תשלחי|תחזרו|תסמסו|לשלוח|לכתוב|לפנות|לחזור|לסמס)"
    r"(?:\s+(?:את\s+זה|את\s+ההודעות|הודעות|הודעה|תזכורות|תזכורת|מחר|אז|רק|ישר|ישירות))*\s+"
    r"ל(?:[וה](?![\w])|ה[מנ](?![\w])"
    r"|(?!נו(?![\w])|אחר(?![\w])|פני(?![\w])|מחרת|קראת|פחות|פעמימ|נייד|פלאפונ|סלולרי|מספר|כאנ|שמ(?![\w]))\w{2,}))")
_HE_WINDOW_ONCE_PERMIT = _c(
    _HE_NO_CONTACT[:-len(_HE_WINDOW)] + _HE_WINDOW_ONCE
    + r"(?![^.!?\n]*(?<![\w])(?:לא|אל|אסור|אי\s+אפשר|בלי|אפ\s+פעמ|לעולמ|לתמיד|לצמיתות|בכלל|יותר)(?![\w]))"
    # היתר לערוץ אחר («אפשר במייל», «בטלפון בסדר») אינו היתר לחזור ולשלוח הודעות — כמו 808 באנגלית
    r"(?![^.!?\n]*(?<![\w])[בלוה]{0,2}(?:מייל|אימייל|דוא\W?ל|טלפונ|טלפונית|להתקשר|תתקשרו|לצלצל|דואר|ווטסאפ|וואטסאפ|מכתב|פקס)(?![\w]))"
    # מנהל 810 (מבקר 544ב · RRRRRRRRRRR 🔴, רגרסיה מ-809): היתר שמופנה **לנמען אחר** («תכתבו לבעלי», «תפנו לבעלי»,
    # «תשלחו לבן שלי», «אפשר לשלוח לאשתי») אינו היתר לחזור ולשלוח אליי; מילת היתר כתג-שאלה («בסדר?») אינה היתר.
    + _HE_PERMIT_REDIRECT_810 +
    r"[^.!?\n]*(?<![\w])(?:אפשר|בסדר|מותר|תשלחו|תשלח|תשלחי|תפנו|תכתבו|תחזרו|אינ\s+בעיה|סבבה|מוזמנימ)(?![\w])(?!\s*\?)")
_HE_WINDOW_THEN_FOREVER = _c(
    _HE_NO_CONTACT + r"[^.!?\n]{0,30}?(?:(?<![\w])(?:ו|או\s+|וגמ\s+לא\s+|ולא\s+)(?:אפ\s+פעמ|בכלל|לעולמ|לתמיד|לצמיתות)(?![\w]))")

# ═══ מנהל 710 (מבקר 462 · WWWWWWWW 🔴, ר-6): קטין לפי כיתה / שכבה — ניסוחים שנפלו ל-UNKNOWN ⇒ שיחת גבייה עם ילד ═══
# «אני בכיתה יא» / «אני בי"א» (כיתה בשתי אותיות — התבנית הישנה נעצרה באות השנייה), «בכיתה שמינית» (שם הכיתה במילה),
# «בשכבה ט'», «עולה לכיתה ז'», «בשנה ב' בתיכון», «בחטיבת ביניים», «a high school student», «in year 9».
# הכול גוף ראשון צמוד ל«אני» / «I'm»: «אני מלמדת בכיתה יא», «הבן שלי בכיתה יא», «I'm a high school teacher»,
# «I'm in year 2 of my degree» ⇒ לא. הצורה הערומה («אני בי"א», «אני בט'») דורשת גרש / גרשיים («אני ביב» ⇒ לא).
_GRADE_ADULT_HE = r"(?![\"']{0,2}\s+(?:ב|של\s+ה?)(?:אולפנ|מילואימ|צבא|קורס|אוניברסיטה|מכללה|ישיבה|סדיר))"
_GRADE_HE = r"(?:י[\"']{0,2}[אב]|[א-י])[\"']{0,2}(?![\w])" + _GRADE_ADULT_HE
_GRADE_ORD_HE = (r"(?:ראשונה|שנייה|שניה|שלישית|רביעית|חמישית|שישית|ששית|שביעית|שמינית|תשיעית|עשירית"
                 r"|אחת\s*עשרה|שתימ\s*עשרה|שתיימ\s*עשרה)(?![\w])")
_MINOR_LEAD_HE = r"(?<![\w])אני\s+(?:(?:עוד|עדיינ|רק|כרגע|עכשיו|השנה|בסכ\s+הכל)\s+)?"
_extend(Intent.MINOR,
        _MINOR_LEAD_HE + r"(?:(?:לומד|לומדת|תלמיד|תלמידה)\s+)?ב(?:כיתה|שכבה|שכבת)\s+(?:" + _GRADE_HE + "|" + _GRADE_ORD_HE + ")",
        _MINOR_LEAD_HE + r"(?:לומד\s+|לומדת\s+)?ב(?:י[\"']{1,2}[אב][\"']{0,2}|[ז-י][\"']{1,2})(?![\w])",
        _MINOR_LEAD_HE + r"(?:עולה|עליתי|אעלה|עובר|עוברת|עברתי)\s+ל(?:כיתה|שכבה|שכבת)\s+(?:" + _GRADE_HE + "|" + _GRADE_ORD_HE + ")",
        r"(?<![\w])(?:עליתי|אעלה)\s+ל(?:כיתה|שכבה|שכבת)\s+(?:" + _GRADE_HE + "|" + _GRADE_ORD_HE + ")",
        _MINOR_LEAD_HE + r"(?:עולה|עליתי|אעלה)\s+ל(?:תיכונ|חטיבה|חטיבת\s+(?:ה)?ביניימ)(?![\w])",
        _MINOR_LEAD_HE + r"(?:לומד\s+|לומדת\s+)?בשנה\s+\S{1,10}\s+(?:ב|של\s+ה?)(?:תיכונ|חטיבה|חטיבת\s+(?:ה)?ביניימ|יסודי)(?![\w])",
        _MINOR_LEAD_HE + r"(?:לומד\s+|לומדת\s+)?ב(?:חטיבת\s+(?:ה)?ביניימ|חט\"ב|יסודי|בית\s+ספר\s+יסודי)(?![\w])",
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:still\s+|just\s+|only\s+)?an?\s+(?:high|middle|elementary|primary|secondary|junior\s+high|grade)"
        r"[\s-]*school\s+(?:student|kid|pupil|boy|girl)\b",
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:still\s+|just\s+|only\s+)?an?\s+(?:high|middle)[\s-]*schooler\b",
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:still\s+|only\s+)?in\s+(?:year|grade)\s+(?:[1-9]|1[0-2])\b"
        r"(?!\s*(?:of|at|in|on|into|pay|salary|level|scale)\b|\s*(?:st|nd|rd|th)\b|[.,]?\d)",
        r"\bi\s*(?:['’]?m|\s+am)\s+(?:still\s+|just\s+|only\s+)?an?\s+(?:[1-9]|1[0-2])(?:st|nd|rd|th)[\s-]*grader\b")

# ═══ critic סבב 148: «זה הגיע שבור/פגום» = מחלוקת (המוצר שסופק) ═══
_extend(Intent.DISPUTE, r"(?:הגיע|הגיעה|הגיעו)\s+(?:\S+\s+)?(?:שבור|שבורה|שבורימ|פגומ|פגומה|הרוס|הרוסה|מקולקל|מקולקלת)(?![\w])")
# critic סבב 148: המכשיר **של הלקוח** נשבר + הבטחה («הטלפון שלי נשבר, אשלם כשאתקן») = סיבה לעיכוב, לא מחלוקת
_OWN_DEVICE_BROKEN = _c(r"(?:ה)?(?:טלפונ|פלאפונ|נייד|מחשב|לפטופ|מסכ)\S*(?:\s+\S+){0,3}?\s+(?:נשבר|נשברה|התקלקל|התקלקלה|לא עובד)"
                        r"|(?:נשבר|נשברה|התקלקל|התקלקלה)\s+(?:לי\s+)?(?:ה)?(?:טלפונ|פלאפונ|נייד|מחשב|מסכ)")

# q12-08/10: «התשלומים» כשם עצם כללי («אני אחראית על התשלומים בבית», «התשלומים של האשראי יורדים ב-10») ≠ בקשת
# פריסה. הביטויים מוסרים מהטקסט רק לבדיקת PLAN_REQUEST; «אפשר בתשלומים?» לא נוגע.
_GEN_PAYMENTS = _c(
    r"(?<![\w])(?:אחראי|אחראית|אחראימ|מטפל|מטפלת|מטפלימ|מנהל|מנהלת)\s+(?:על|ב|את)\s*(?:כל\s+)?(?:ה)?תשלומימ(?![\w])"
    r"|(?<![\w])(?:ה)?תשלומימ\s+(?:של|על|ל)\s*(?:ה)?(?:אשראי|כרטיס|משכנתא|בית|בנק|הלוואה|הלוואות|רכב|ארנונה|חשמל|גנ|ביטוח)\w*"
    r"|(?<![\w])(?:ה)?תשלומימ\s+(?:\w+\s+)?(?:יורדימ|נגבימ|יוצאימ|יורדות)(?![\w])")

# מנהל 858 (מבקר 643 NNNNNNNNNNNNNNN ג): «סיימתי לשלם את כל התשלומים» ⇒ המילה «תשלומים» ⇒ PLAN_REQUEST ⇒ הלקוח שכתב
# שסיים לשלם קיבל הצעת פריסה על מלוא החוב; «סיימתי לשלם» לבד ⇒ «לא ברור». עכשיו: «סיימתי / גמרתי לשלם», «סיימתי את (כל)
# התשלומים», «finished paying» = טענת תשלום, והמילה «התשלומים» שבביטוי אינה בקשת פריסה. במכוון לא: עתיד / תנאי
# («כשאסיים לשלם», «מתי אסיים»), ושלילה («עוד לא סיימתי לשלם») — דרך שער השלילה הרגיל של טענת תשלום.
_FINISHED_PAYING_858 = (
    r"(?<![\w])(?:סיימתי|סיימנו|גמרתי|גמרנו)\s+(?:כבר\s+)?(?:לשלמ(?![\w])(?:\s+(?:את\s+)?(?:כל\s+)?ה?תשלומימ(?![\w]))?"
    r"|(?:את|עמ)\s+(?:כל\s+)?התשלומימ(?![\w]))"
    r"|\b(?:i|we)(?:\s+have|'ve|\s+am|'m|\s+are|'re)?\s+(?:already\s+|just\s+)?(?:finished|done|completed)\s+paying\b"
    r"(?:\s+(?:off\s+)?(?:all\s+)?(?:of\s+)?(?:the\s+|my\s+)?(?:payments|installments|instalments)\b)?")
_FINISHED_PAYING_858_RX = _c(_FINISHED_PAYING_858)
_extend(Intent.PAID_CLAIM, _FINISHED_PAYING_858)

# ═══ מנהל 262 · הדבקת מילים כללית (המשך q13-01) ═══
# 261 תיקן «תפסיקולשלוחלי» בתבנית ייעודית. כל צירוף מגן אחר שהודבק («תורידואותי», «איןליכסף לאוכל», «אנירוצה למות»,
# «לאחייבת לכם», «זהלאהמספר שלי») נשאר «לא ברור». כאן: פירוק מילה ארוכה למילים מאוצר מילים סגור — רק אם *כל* המילה
# מתפרקת (≥2 חלקים, כל חלק ≥2 אותיות, מינימום חלקים). התוצאה משמשת רק לכוונות מגינות (הסרה/מצוקה/מחלוקת/משפטי/
# מספר שגוי/קטין), דרך אותן תבניות ואותם שערי שלילה — לא להבטחה, תאריך או פריסה.
_GLUE_LEX = frozenset(w.translate(_FINALS) for w in (
    # כינויים ומילות קישור
    "אני", "איני", "אנחנו", "אתה", "אתם", "לי", "לנו", "לכם", "אותי", "אותנו", "אלי", "אליי", "אלינו", "לא", "אל",
    "אין", "יש", "די", "עוד", "יותר", "כבר", "זה", "זאת", "זו", "שלי", "שלנו", "כלום", "שום", "מה", "את", "ממני",
    "מאיתנו", "רשימה", "הרשימה", "מהרשימה", "הודעות", "הודעה", "בבקשה", "פה", "כאן", "כל", "אף", "פעם", "אצלכם", "מכם",
    "עם", "על", "גם", "רק", "ממש", "בכלל", "אבל", "שאני", "שלא", "הזה", "הזאת", "לכן", "אז", "כדי", "בגלל",
    # הסרה
    "תפסיקו", "תפסיק", "תפסיקי", "הפסיקו", "תורידו", "תוריד", "תורידי", "הורידו", "תמחקו", "תמחק", "מחקו", "הסירו",
    "תסירו", "תסיר", "הסר", "תשלחו", "תשלח", "לשלוח", "להטריד", "להציק", "לפנות", "לכתוב", "להתקשר", "תתקשרו",
    "רוצה", "רוצים", "מעוניין", "מעוניינת", "מבקש", "מבקשת", "להסיר", "להוריד", "תעזבו", "עזבו", "מטרידים",
    # מצוקה
    "למות", "אתאבד", "להתאבד", "לחיות", "כוח", "כסף", "לאוכל", "אוכל", "לאכול", "לילדים", "במצוקה", "נואש", "נואשת",
    "התמוטטות", "סף", "מתמוטטת", "מתמוטט", "רעב", "רעבים", "יכול", "יכולה", "מסוגל", "מסוגלת", "נגמר", "מוות",
    # מחלוקת / מספר שגוי / משפטי / קטין
    "חייב", "חייבת", "חייבים", "הזמנתי", "הזמנו", "קיבלתי", "קיבלנו", "שירות", "החיוב", "החשבונית", "הסכום", "נכון",
    "נכונה", "טעות", "שגוי", "שגויה", "המספר", "מספר", "מכיר", "מכירה", "החוב", "חוב", "ביטלתי", "שבוטל",
    "עורך", "דין", "משטרה", "למשטרה", "תביעה", "אתבע", "נתבע", "אתלונן", "ילד", "ילדה", "בן", "בת", "קטין", "קטינה",
    # מנהל 263 (qa14 q14-02/06): «דיתורידואותימהרשימהשלכם», «לעורכדין»
    "שלכם", "לעורך", "לעורכת", "עורכת", "במספר", "מהמספר",
))
_GLUE_MAX = max(map(len, _GLUE_LEX))
_GLUE_TOKEN = re.compile(r"[\u05D0-\u05EA]{5,}")
_GLUE_INTENTS = (Intent.OPT_OUT, Intent.DISTRESS, Intent.DISPUTE, Intent.LEGAL, Intent.WRONG_PERSON, Intent.MINOR)


def _segment(tok: str) -> list[str] | None:
    """פירוק מלא של tok למילים מ-_GLUE_LEX במינימום חלקים (DP); None אם אין פירוק מלא."""
    n = len(tok)
    best: list[list[str] | None] = [None] * (n + 1)
    best[0] = []
    for i in range(n):
        if best[i] is None:
            continue
        for j in range(i + 2, min(n, i + _GLUE_MAX) + 1):
            w = tok[i:j]
            if w in _GLUE_LEX and (best[j] is None or len(best[i]) + 1 < len(best[j])):  # type: ignore[arg-type]
                best[j] = [*best[i], w]  # type: ignore[misc]
    return best[n]


def _deglue(t: str) -> str:
    """«תורידואותי מהרשימה» ⇒ «תורידו אותי מהרשימה». מילה שכבר באוצר המילים, או שלא מתפרקת כולה ⇒ לא נוגעים."""
    def sub(m: re.Match[str]) -> str:
        tok = m.group(0)
        if tok in _GLUE_LEX:
            return tok
        seg = _segment(tok)
        return " ".join(seg) if seg and len(seg) >= 2 else tok
    return _GLUE_TOKEN.sub(sub, t)


# ═══ מנהל 263 (סט QA #14, עיוור) · שגיאות כתיב בעברית בכוונות מגינות ═══
# «תפסיקו לשלך לי הודעות», «אני לא חיבת לכם כלום», «טעות במיספר», «לעורכדין שלי» ⇒ היו «לא ברור» (בלי עצירה).
# החלפה ברמת מילה שלמה, מאוצר סגור של כתיב שגוי נפוץ; כמו _deglue — רק לכוונות מגינות, לא להבטחה/תאריך/פריסה.
_TYPO_HE = {k.translate(_FINALS): v.translate(_FINALS) for k, v in {
    "לשלך": "לשלוח", "לשלח": "לשלוח", "לשלוך": "לשלוח", "תפסקו": "תפסיקו", "תפסיקוו": "תפסיקו", "תפסיקולי": "תפסיקו לי",
    "חיבת": "חייבת", "חיב": "חייב", "חיבים": "חייבים", "חייבתת": "חייבת",
    "מיספר": "מספר", "במיספר": "במספר", "המיספר": "המספר", "למיספר": "למספר", "מהמיספר": "מהמספר",
    "עורכדין": "עורך דין", "לעורכדין": "לעורך דין", "העורכדין": "העורך דין", "עורחדין": "עורך דין",
    "מישטרה": "משטרה", "למישטרה": "למשטרה", "להתעבד": "להתאבד", "אתעבד": "אתאבד",
}.items()}
_TYPO_TOKEN = re.compile(r"[\u05D0-\u05EA]{3,}")


def _typofix(t: str) -> str:
    return _TYPO_TOKEN.sub(lambda m: _TYPO_HE.get(m.group(0), m.group(0)), t)


# מנהל 670 (המלצת עשור 411–420 של המבקר — כלל אחד במקום כלל-פר-תבנית): «מעטפת נימוס». התבניות המגינות המעוגנות
# («^…$») נשברו מכל מילת נימוס מסביב: «אני במצוקה, תודה» ⇒ thanks (בלי השהיה, בלי דחוף — התזכורות ממשיכות);
# «קיבלתי את ההודעה שלכם. אני בדיכאון. יום טוב» / «אני לא יכולה יותר בבקשה» / «לא אני, טעות, תודה» ⇒ unknown.
# עכשיו: מקלפים **רשימה סגורה** של משפט-פתיחה אחד («קיבלתי את ההודעה») וסיומות נימוס (תודה/בבקשה/יום טוב/ביי…)
# ובודקים את הכוונות המגינות שוב על הליבה. רק קילוף מהקצוות ורק מהרשימה ⇒ שלילה/ציטוט/המשך משפט לא נוגעים.
_COURTESY_HEAD = _c(r"^\W*(?:(?:אני\s+)?(?:קיבלתי|ראיתי|קראתי)\s+(?:את\s+)?(?:ה)?(?:הודעה|הודעות|מסרונ|סמס|מייל)(?:\s+(?:שלכמ|שלכ|מכמ|ששלחתמ))?"
                    r"|(?:i\s+)?(?:got|received|saw|read)\s+(?:your|the)\s+(?:message|messages|text|sms|email|reminder))[\s,.!:\-–—]+")
_COURTESY_TAIL = _c(r"(?:[\s,.!:\-–—]+(?:תודה(?:\s+רבה)?|בבקשה|יומ\s+טוב|ערב\s+טוב|לילה\s+טוב|שבוע\s+טוב|שבת\s+שלומ|חג\s+שמח|להתראות|ביי"
                    r"|thanks|thank\s+you|thx|please|pls|plz|have\s+a\s+(?:good|nice|great)\s+(?:day|evening|night|weekend)|bye|regards))+\W*$")
_COURTESY_INTENTS: tuple[Intent, ...] = (Intent.DISTRESS, Intent.MINOR, Intent.WRONG_PERSON)


def _courtesy_core(t: str) -> str:
    """הטקסט המנורמל בלי מעטפת הנימוס (רשימה סגורה, מהקצוות בלבד). אין מעטפת ⇒ אותו טקסט."""
    core = _COURTESY_TAIL.sub("", _COURTESY_HEAD.sub("", t, count=1), count=1).strip()
    return core or t


# מנהל 672 («הבא» 1 של 671): אותה מעטפת גם ל-who_is_this / cant_pay המעוגנות — «שלום, מה זה» / «מה זה בבקשה?» /
# «סליחה, who is this» / «hi, no money rn» / «קשה לי בבקשה» היו unknown (או «תודה»). כאן הקילוף רחב יותר — גם ברכות
# פתיחה והתנצלות («שלום», «היי בוקר טוב», «סליחה», hi/hello/sorry) — כי התבניות האלה מעוגנות ל«^» בלי פתיח משלהן.
# עדיין רשימה סגורה ומהקצוות בלבד; הכוונות המגינות לא משתמשות בקילוף הרחב (שם הפתיחים כבר מכוסים פר-תבנית).
_COURTESY_GREET = _c(r"^\W*(?:(?:שלומ(?:\s+רב)?|היי|הי|הלו|אהלנ|בוקר\s+טוב|ערב\s+טוב|צהריימ\s+טובימ|סליחה|סליחה\s+רגע"
                     r"|hi|hello|hey|hiya|good\s+(?:morning|evening|afternoon)|sorry|excuse\s+me)(?![\w])[\s,.!:\-–—]*)+")
_COURTESY_WIDE_INTENTS: tuple[Intent, ...] = (Intent.WHO_IS_THIS, Intent.CANT_PAY)
# מנהל 673: «מי זה/זאת <שם> ש(חתום|כתוב|מופיע|רשום…)» / «מי זה <שם> בחשבונית» — שאלה על אדם שמופיע במסמך (ראו _detect).
_DOC_VERB = (r"(?:חתום|חתומה|חתם|חתמה|כתוב|כתובה|מופיע|מופיעה|רשום|רשומה|מצוין|מצוינת|מצויין|מצויינת|מוזכר|מוזכרת"
             r"|הופיע|הופיעה)")
_DOC_NOUN = r"(?:חשבונית|חשבון|מסמך|קבלה|חתימה|הודעה|מייל|סמס|דרישה|דרישת התשלום)"
# גבי מנוע · מבקר 443 YYYYYYY 🟠 (הכרעת Grok 8.12): «הכתובת שלי אצלכם לא נכונה, תתקנו» / «השם שלי מאוית לא נכון במערכת»
# = בקשת **תיקון פרט אישי** (חוק הגנת הפרטיות §14), לא מחלוקת על החוב ⇒ לא מסמנים disputed ולא עוצרים את הגבייה.
# רק פרט אישי של הלקוח (שלי/שלנו/אצלכם/במערכת/ברשומות) ובלי שום אזכור של החוב עצמו (סכום/חשבונית/חוב/חיוב/מחיר/ספרות).
_DETAIL_NOUN = r"(?:כתובת|כתובת המייל|שמ|שם|שמ המשפחה|שם המשפחה|טלפונ|טלפון|מספר(?:\s+ה?טלפונ|\s+ה?טלפון)?|נייד|מייל|אימייל|דוא\"?ל|מיקוד|ת\"?ז|תעודת זהות|פרטימ|פרטים)"
# מנהל 696 · מבקר 449 GGGGGGGG: «תמחקו את הכתובת **הישנה** שלי» / «תמחקו את המייל הישן שלי, יש לי חדש» = בקשת תיקון
# פרט (הפרט הישן מוחלף), לא הסרה מרשימת התפוצה — היה OPT_OUT קבוע ללקוח שממשיך בהסדר. רק עם «הישן / הקודם» צמוד לפרט.
_OLD_DETAIL_DEL = (r"(?<![\w])(?:תמחקו|מחקו|למחוק|תמחק|תמחקי|תסירו|תסיר|להסיר|הסירו|תורידו|להוריד|הורידו)\s+(?:לי\s+|לנו\s+)?"
                   r"(?:את\s+)?(?:ה)?" + _DETAIL_NOUN + r"\s+ה?(?:ישנ|קודמ)\w*(?![\w])")
_DETAIL_FIX = (r"(?<![\w])(?:ה)?" + _DETAIL_NOUN + r"(?:\s+\S+){0,5}?\s+(?:(?:מאוית\w*|רשומ\w*|כתוב\w*)\s+)?"
               r"(?:לא\s+נכונ\w*|שגוי\w*|לא\s+מעודכנ\w*|לא\s+תקינ\w*|לא\s+מדויק\w*)(?![\w])"
               r"|\b(?:my|the)\s+(?:address|name|phone(?:\s+number)?|email(?:\s+address)?|details|surname|last\s+name)\s+"
               r"(?:is|are)\s+(?:wrong|incorrect|misspelled|out\s+of\s+date|outdated)\b"
               r"|\b(?:have|has|got)\s+my\s+(?:address|name|phone(?:\s+number)?|email(?:\s+address)?|details)\s+wrong\b"
               r"|" + _OLD_DETAIL_DEL +
               # גבי מנוע (מנהל 690 ℹ️): «תתקנו את המייל שלי במערכת» / «תעדכנו את הטלפון שלי» / «המייל שלי השתנה»
               r"|(?<![\w])(?<!צורכ )(?<!צריכ )(?<!צריכה )(?<!צריכימ )(?<!אל )(?<!לא )(?<!בלי )(?:תתקנו|תקנו|תעדכנו|עדכנו|תשנו|שנו|לתקנ|לעדכנ|לשנות|תתקני|תעדכני)\s+(?:לי\s+|לנו\s+)?(?:את\s+)?(?:ה)?"
               + _DETAIL_NOUN + r"(?![\w])"
               r"|(?<![\w])(?:ה)?" + _DETAIL_NOUN + r"\s+(?:שלי|שלנו)\s+(?:השתנה|השתנתה|התחלפ|התחלפה|הוחלפ|הוחלפה)(?![\w])"
               r"|\b(?:please\s+)?(?:update|fix|change|correct)\s+my\s+(?:address|name|phone(?:\s+number)?|email(?:\s+address)?|details"
               r"|number|mobile(?:\s+number)?|cell(?:\s+number)?)\b"
               # מבקר 737: עדכון **עם הערך החדש** — «my new number is 052…», «my email is dana@ex.com», «my email changed»,
               # «המספר החדש שלי 052…», «המייל שלי dana@ex.com». מספר בלי «חדש» («המספר שלי 052… אם צריך») ⇒ לא.
               r"|\bmy\s+new\s+(?:phone\s+|mobile\s+|cell\s+)?(?:number|phone|email(?:\s+address)?)\s+(?:is\s+|=\s*|:\s*)?(?=\S*[\d@])"
               r"|\bmy\s+(?:e-?mail(?:\s+address)?)\s+(?:is\s+(?:now\s+)?|=\s*|:\s*)(?=\S+@)"
               r"|\bmy\s+(?:phone(?:\s+number)?|number|e-?mail(?:\s+address)?|address|mobile(?:\s+number)?)\s+(?:has\s+)?changed\b"
               r"|(?<![\w])(?:ה)?(?:מספר|טלפונ|נייד|פלאפונ)\s+(?:ה?חדש\s+(?:שלי|שלנו)|(?:שלי|שלנו)\s+ה?חדש)\s+(?:הוא\s+|זה\s+|:\s*)?(?=\S*\d)"
               r"|(?<![\w])(?:ה)?(?:מייל|אימייל|דוא\"ל)\s+(?:ה?חדש\s+)?(?:שלי|שלנו)\s+(?:ה?חדש\s+)?(?:הוא\s+|זה\s+|:\s*)?(?=\S+@)")
_DETAIL_OWNER = r"שלי|שלנו|אצלכמ|אצלכם|במערכת|ברשומות|אצלך|\bmy\b|your\s+(?:records|system)"
_DEBT_WORDS = (r"סכומ|סכום|חשבונית|חשבון|חוב|חיוב|מחיר|תשלומ|תשלום|מע\"?מ|שקל|₪|\d|\b(?:amount|invoice|bill|charge|price"
               r"|debt|payment|total)\b")
_WHO_NAMED_ON_DOC = (
    r"מי (?:זה|זאת|זו|הוא|היא)(?: [\w\"'׳״-]+){0,3} (?:ש|ה)" + _DOC_VERB + r"(?![\w])"
    r"|מי (?:זה|זאת|זו|הוא|היא)(?: (?!שולח|כותב|שלח|כתב|ש(?:שולח|כותב|שלח|כתב))[\w\"'׳״-]+){1,3} (?:ב|על ה?|מה|שב|שעל ה?)"
    + _DOC_NOUN + r"(?![\w])"
    r"|\bwho(?:\s+is|\s*['’]?s)\s+(?:this\s+|that\s+|the\s+)?(?!from\b|for\b|sending\b|texting\b|messaging\b|writing\b)"
    r"[a-z][\w'’-]*(?:\s+(?!from\b|for\b)[a-z][\w'’-]*){0,2}\s+(?:(?:that|who|which)\s+)?(?:(?:is|was|has)\s+)?"
    r"(?:signed|listed|named|mentioned|written|appears|appearing|shown)\b"
    r"|\bwho(?:\s+is|\s*['’]?s)\s+(?:this\s+|that\s+|the\s+)?(?!from\b|for\b|sending\b|texting\b|messaging\b|writing\b|this\b|that\b|it\b)"
    r"[a-z][\w'’-]*(?:\s+(?!from\b|for\b)[a-z][\w'’-]*){0,2}\s+(?:on|in)\s+(?:the|my|this|your)\s+"
    r"(?:invoice|bill|receipt|document|signature)\b")

# מנהל 673/680 (נתון: גבי חיבורים 7df4ff2e — `Context.doc_contacts`): «מי זה דני?» / «מי זאת רונית שחתומה על החשבונית?» /
# «who is Dani?» כשהשם הוא איש קשר בחשבוניות הפתוחות ⇒ טיוטה שמזהה אותו כאיש הקשר שבמסמך (במקום «ההודעה נשלחה
# בנוגע לחשבונית…» שלא עונה, או «לא זיהיתי»). כלל אחד — איחוד של גבי מנוע (1b27035b: רק החלק שהלקוח כתב) ושל מנהל 680
# (גבולות: שם משפחה אחר, שולח, סימן ל«טעות במספר», שם העסק/הלקוח; תמיד באישור בעל העסק — ראו _decide).
_DOC_CONTACT_WHO = r"(?:מי (?:זה|זאת|זו|הוא|היא)|\bwho(?:\s+is|\s*['’]?s)(?:\s+(?:this|that))?)\s+"
_DOC_CONTACT_SKIP = (r"שולח|כותב|שלח(?![\w])|כתב(?![\w])|מתקשר|מטריד"
                     r"|\b(?:send\w*|sent|text\w*|messag\w*|writ\w*|call\w*|email\w*)\b"
                     # סימן ל«טעות במספר» ליד השאלה («אין פה דני» / «לא מכיר») ⇒ לא מאשרים שם; הנוסח הקיים נשאר
                     r"|אינ (?:פה|כאנ)|לא (?:מכיר|מזהה)|טעות|\bwrong\b|\bno\s+(?:one|such)\b|\bdon'?t\s+know\b")
# אחרי השם: סוף / פיסוק / מילת-מילוי / עיגון למסמך. מילה אחרת ⇒ כנראה שם משפחה אחר («דני לוי» איננו «דני כהן»).
_DOC_CONTACT_AFTER = (r"(?:\s+(?:בכלל|בבקשה|הזה|הזאת|תודה|please|pls|thanks))*(?:\W*$|\s*[?!.,;:—–-]"
                      r"|\s+(?:ש|ה)" + _DOC_VERB + r"(?![\w])|\s+(?:ש|ה)?(?:ב|על ה?|מה)" + _DOC_NOUN + r"(?![\w])"
                      r"|\s+(?:(?:that|who|which)\s+)?(?:(?:is|was|has)\s+)?"
                      r"(?:signed|listed|named|mentioned|written|appears|shown)\b"
                      r"|\s+(?:on|in)\s+(?:the|my|this|your)\b)")


def _asked_doc_contact(t: str, ctx: Context | None) -> str | None:
    """שם איש-קשר מהמסמך שהלקוח שאל עליו («מי זה <שם>»), בכתיב השמור — **רק החלק שהלקוח כתב** (שם פרטי בלבד אם רק
    הוא נשאל; לא חושפים שם משפחה שלא נאמר). None כשאין שמות בהקשר, כשהשם לא ביניהם («דניאל» / «דני לוי» איננו
    «דני כהן»), כשהשם הוא חלק משם העסק או שם הלקוח (הכללים הקיימים), או כשהשאלה על השולח («מי זה דני שכותב לי»)."""
    if ctx is None or not getattr(ctx, "doc_contacts", ()) or _s(_DOC_CONTACT_SKIP, t):
        return None
    biz = normalize(ctx.business).split() if ctx.business else []
    cust = normalize(ctx.customer_name).split() if ctx.customer_name else []
    best: str | None = None
    for c in ctx.doc_contacts:
        raw, toks = (c or "").split(), normalize(c or "").split()
        if not toks or len(toks[0]) < 2 or len(raw) != len(toks):
            continue
        # השם הפרטי, או פרטי + הבאים אחריו ברצף
        tail = "".join(rf"(?:\s+{re.escape(x)}" for x in toks[1:]) + ")?" * (len(toks) - 1)
        m = _s(_DOC_CONTACT_WHO + rf"({re.escape(toks[0])}{tail})(?![\w])", t)
        if not m or not _c(_DOC_CONTACT_AFTER).match(t[m.end():]):
            continue
        asked = m.group(1).split()
        if any(a in biz for a in asked) or (cust and asked[0] == cust[0]):
            return None
        got = " ".join(raw[:len(asked)])
        if best is None or len(got) > len(best):
            best = got
    return best


asked_doc_contact = _asked_doc_contact


def _courtesy_core_wide(t: str) -> str:
    """כמו `_courtesy_core`, ובנוסף בלי ברכות פתיחה/התנצלות (לפני משפט-הפתיחה ואחריו)."""
    core = _COURTESY_GREET.sub("", t, count=1)
    core = _COURTESY_GREET.sub("", _COURTESY_HEAD.sub("", core, count=1), count=1)
    core = _COURTESY_TAIL.sub("", core, count=1).strip()
    return core or t


# מנהל 671 («הבא» 1 של 670 — שתי כוונות מגינות באותה הודעה): התבניות המגינות המעוגנות («^…$») מזהות רק הודעה
# שכולה הכוונה ⇒ «טעות במספר. אני במצוקה» = מספר שגוי בלבד (בלי דחוף); «אני במצוקה. הסר» = הסרה בלי כרטיס;
# «אני רק בן 14, הסר» = קטין בלי הסרה (אחרי «חידוש» התזכורות חוזרות למי שביקש הסרה); «אני במצוקה והסר» = unknown.
# עכשיו: מפרקים לפסוקיות (משפטים; ובתוך משפט — פסיק / ו׳ החיבור / and), וכל פסוקית מסווגת כהודעה בפני עצמה.
# **שמרני בכוונה:** מוסיפים רק כשההודעה **כולה** מורכבת מפסוקיות מגינות (לפחות שתיים; ברכה/תודה מותרות ביניהן).
# פסוקית אחת שאינה מגינה ⇒ לא נוגעים: «זה הטלפון של אשתי, היא שילמה כבר» לא נהיה מספר שגוי (עצירה לצמיתות),
# «אני במצב קשה, אשלם בשבוע הבא» / «הצילו, עוד תזכורת?» / «sos, how do i pay» נשארים כמו קודם.
# שני חריגים שההקשר שלהם חי בהודעה השלמה לא נלמדים מפסוקית: מספר שגוי מ«הטלפון של <קרוב>» (643) והסרה מ«תמחקו אותו» (299).
# זוג פסוקיות-פסיק סמוכות נבדק גם כיחידה אחת («לא אני, טעות»). כל הווטואים שבהמשך detect רצים אחרי זה כרגיל.
_CLAUSE_HARD = re.compile(r"[.!?;\n\r]+")
_CLAUSE_SOFT = re.compile(r"\s*,\s*|\s+ו(?=[\u05D0-\u05EA])|\s+and\s+", re.I)
_CLAUSE_MAX = 12   # הודעה ארוכה מזה אינה «שתי כוונות קצרות» — לא נוגעים
_CLAUSE_ADD: tuple[Intent, ...] = (Intent.DISTRESS, Intent.MINOR, Intent.OPT_OUT, Intent.WRONG_PERSON)
_CLAUSE_PROT = frozenset({Intent.DISTRESS, Intent.MINOR, Intent.OPT_OUT, Intent.WRONG_PERSON, Intent.LEGAL, Intent.DISPUTE})
_CLAUSE_DELETE = _c(r"(?<![\w])(?:ת?מחק\w*|למחוק)(?![\w])|\b(?:delete|erase)\b")
_CLAUSE_NEUTRAL = _c(r"\W*(?:שלומ|היי|הי|הלו|אהלנ|בוקר טוב|ערב טוב|צהריימ טובימ|hi|hello|hey|good (?:morning|evening|afternoon))\W*")


def _clause_parts(text: str) -> list[list[str]]:
    """ההודעה כמשפטים, וכל משפט כפסוקיות-פסיק (גולמי, לפני normalize)."""
    out: list[list[str]] = []
    for sent in _CLAUSE_HARD.split(text or ""):
        parts = [p.strip() for p in _CLAUSE_SOFT.split(sent) if p and p.strip()]
        if parts:
            out.append(parts)
    return out


def _clause_intents(text: str, ctx: Context | None) -> set[Intent]:
    """הכוונות המגינות של הודעה שכולה פסוקיות מגינות (≥2). אחרת — קבוצה ריקה."""
    sents = _clause_parts(text)
    if not 2 <= sum(map(len, sents)) <= _CLAUSE_MAX:
        return set()
    memo: dict[str, tuple[bool, frozenset[Intent]] | None] = {}

    def unit(u: str) -> tuple[bool, frozenset[Intent]] | None:
        """None = לא מגינה ולא ניטרלית (חוסמת את הפירוק); אחרת (מגינה?, הכוונות שמותר ללמוד ממנה)."""
        if u not in memo:
            got = set(_detect(u, ctx, False))
            prot = got & _CLAUSE_PROT
            nu = normalize(u)
            if not prot:
                memo[u] = (False, frozenset()) if got <= {Intent.THANKS} or _CLAUSE_NEUTRAL.fullmatch(nu) else None
            else:
                add = set(prot)
                # מנהל 643/644: «אני בת 14, זה הטלפון של אבא» = קטינה בלבד — הווטו (גיל ליד «של אבא») חי ברמת ההודעה
                # השלמה ⇒ מספר שגוי שנובע מ«הטלפון של <קרוב>» לא נלמד מפסוקית מבודדת.
                if _s(_KIN_HE, nu) or re.search(r"\b" + _KIN_EN + r"\b", nu):
                    add.discard(Intent.WRONG_PERSON)
                # מנהל 299: «תמחקו אותו, החשבון שגוי» = מחיקת החשבונית (מחלוקת), לא הסרה — «אותו» מתפרש מההודעה השלמה.
                if _CLAUSE_DELETE.search(nu):
                    add.discard(Intent.OPT_OUT)
                memo[u] = (True, frozenset(add))
        return memo[u]

    total: set[Intent] = set()
    n_prot = 0
    for parts in sents:
        # חלוקת המשפט ליחידות (פסוקית, או זוג סמוך) שכולן מגינות/ניטרליות — תכנון דינמי קצר, מעדיף יותר יחידות מגינות
        best: list[tuple[int, frozenset[Intent]] | None] = [None] * (len(parts) + 1)
        best[0] = (0, frozenset())
        for i in range(len(parts)):
            cur = best[i]
            if cur is None:
                continue
            for k in (1, 2):
                if i + k > len(parts):
                    break
                got = unit(", ".join(parts[i:i + k]))
                if got is None:
                    continue
                cand = (cur[0] + got[0], cur[1] | got[1])
                prev = best[i + k]
                if prev is None or cand[0] > prev[0]:
                    best[i + k] = cand
        end = best[-1]
        if end is None:
            return set()
        n_prot += end[0]
        total |= end[1]
    return total if n_prot >= 2 else set()


# מנהל 674: גיל קטין / «קטין» כפסוקית שלמה בתוך הודעה מעורבת (ראו _detect). תחילת פסוקית ⇒ «יש לי בן 14» / «הוא בן 14»
# / «לא בן 14» לא נתפסים; סוף פסוקית ⇒ «בן 14 ימים» / «בת 15 שנה בעסק» לא נתפסים.
_MINOR_CLAUSE = _c(
    r"(?:^|[,.;!?\n]\s*)(?:אני\s+)?(?:(?:רק|עוד|עדיינ|בסכ\s+הכל)\s+)?"
    r"(?:(?:בנ|בת)\s*(?:1[0-7]|[5-9])(?![\d])|קטינ|קטינה)(?:\s+(?:בלבד|בסכ\s+הכל))?(?=\s*[,.;!\n—–-]|\s*$)")
_MINOR_CLAUSE_3RD = _c(r"(?<![\w])(?:(?:ה)?(?:בנ|בת|ילד|ילדה|נכד|נכדה)\s+(?:שלי|שלנו)|הבנ|הבת|הילד|הילדה|הנכד|הנכדה|בני|בתי|נכדי"
                       r"|נכדתי|הוא|היא|שלו|שלה)(?![\w])")

# מנהל 677 («הבא» 1 של 676 — חובה חוקית, חוק התקשורת §30א): בקשת הסרה כפסוקית שלמה בתוך הודעה מעורבת. מילת ההסרה
# הערומה («הסר» / «הסירו» / «תפסיקו») זוהתה רק כהודעה שלמה (עוגן «^…$») או כשכל הפסוקיות מגינות (671) ⇒ «אשלם מחר, הסר»
# / «שילמתי, הסר» / «אין לי כסף אבל הסר» / «הסר אבל אני במצוקה» / «אני רק בן 14 אבל הסר» ⇒ בלי opt_out: הלקוח לא הוסר
# והתזכורות חזרו אחרי ההבטחה/ההשהיה. עכשיו: מילת הסרה שהיא **כל** הפסוקית ⇒ הסרה (הכוונה האחרת נשארת לצידה).
# צר בכוונה: «הסר את החיוב» (יש מושא) · «אל תפסיקו» / «לא להסיר» (אין גבול פסוקית לפני המילה) · «…, הסר?» (שאלה) ·
# תנאי באותו משפט («אם אשלם מחר, תפסיקו») — לא נתפסים. «די» / «מספיק» / «remove» לבד בפסוקית — רב-משמעיים, לא כאן.
_OPTOUT_CL_WORD = (r"(?:(?:בבקשה|נא|פשוט|רק|אז)\s+)?(?:הסר אותי|הסירו אותי|תסירו אותי|תסיר אותי|הסר|הסירו|הסירי|נא להסיר|"
                   r"הפסק|הפסיקו|תפסיק|תפסיקו|תפסיקי"
                   r"|בלי\s+(?:עוד\s+)?(?:הודעות|תזכורות|מסרונימ|סמסימ)(?:\s+(?:יותר|בכלל|מכמ))?)"   # + מבקר 464
                   r"(?:\s+(?:מהרשימה|בבקשה|עכשיו|מיד|כבר|תודה))*")
_OPTOUT_CLAUSE = _c(
    r"(?:(?:^|[,.;!?\n:()\[\]" + _EMOJI_CH + r"]|\s[-–—])\s*(?:(?:אבל|אכ|אולמ|אז|לכנ)\s+|ו)?|\s(?:אבל|אכ|אולמ|אז|לכנ)\s+|\sו)"
    r"(?P<w>" + _OPTOUT_CL_WORD + r")(?=\s*[,.;!\n:()\[\]—–" + _EMOJI_CH + r"-]|\s*$|\s+(?:אבל|אכ|אולמ|כי)\s)")
_OPTOUT_CL_COND = _c(r"(?<![\w])(?:אמ|כש\w+|ברגע ש\w*|אחרי ש\w*|עד ש\w*|רק אמ|if|when|once|after|until|unless)(?![\w])")


# מנהל 685: אותו כלל באנגלית. «stop» כפסוקית נתפס רק בתחילת משפט או בסופו (חוקי 88 / qa3) ⇒ מילת מילוי לפניו באמצע
# הודעה מעורבת שברה אותו: «ok stop, i'll pay next week» / «fine, stop. i'll pay friday» / «well stop, i paid» ⇒ הבטחה /
# «שילמתי» בלבד, והתזכורות חזרו. צר כמו בעברית: המילה (עם מילוי/נימוס בלבד) היא **כל** הפסוקית — «don't stop» / «bus
# stop» / «non-stop» / «stop the late fee» / «…, stop?» / תנאי באותו משפט — לא נתפסים.
_OPTOUT_CL_WORD_EN = (r"(?:(?:ok|okay|k|kk|fine|well|alright|all right|right|yes|yeah|yep|yea|so|now|just|then|and|but|please|pls|plz|"
                      r"no|nope|enough|seriously|honestly|look|listen|hey|guys|ugh)[\s,]+)*"
                      r"(?:(?:stop|unsubscribe|opt out|opt me out)"
                      r"(?:\s+(?:please|pls|plz|now|already|it|this|thanks|thank you|thx|ok|okay|guys|man|bro))*"
                      # + מבקר 464: מילות הספק כפסוקית שלמה — בלי «it / this» («quit it» = די כבר, לא הסרה; 711)
                      r"|(?:end|quit|cancel|stopall|revoke)(?:\s+(?:please|pls|plz|now|already|thanks|thank you|thx))*)")
_OPTOUT_CLAUSE_EN = _c(
    r"(?:^|[,.;!?\n:()\[\]" + _EMOJI_CH + r"]|\s[-–—])\s*(?P<w>" + _OPTOUT_CL_WORD_EN + r")"
    r"(?=\s*[,.;!\n:()\[\]—–" + _EMOJI_CH + r"-]|\s*$|\s+(?:but|because|cause|cuz|and\s+(?:i|we))\s)")


def _optout_clause(t: str) -> bool:
    """מילת הסרה ערומה שהיא פסוקית שלמה, בלי תנאי לפניה באותו משפט."""
    for m in (*_OPTOUT_CLAUSE.finditer(t), *_OPTOUT_CLAUSE_EN.finditer(t)):
        head = re.split(r"[.!?\n]", t[:m.start("w")])[-1]
        if not _OPTOUT_CL_COND.search(head):
            return True
    return False


# מנהל 678 («הבא» 1 של 677): הפסקה שמותנית בתשלום של הלקוח עצמו — «אם אשלם מחר, תפסיקו?» / «כשאשלם, תפסיקו לשלוח» /
# «תפסיקו לשלוח אם אשלם מחר?» / «if i pay tomorrow will you stop?» — נתפסה בתבניות ההסרה הוותיקות ⇒ הסרה לצמיתות של
# מי ששאל «כשאשלם זה ייגמר?». התנאי מתקיים ממילא (שולם ⇒ אין תזכורות), ואם לא שולם — הלקוח לא ביקש הסרה.
# מאחד את הווטו של גבי מנוע (46d9784f, אותו יום): שם הווטו היה על כל ההודעה ⇒ «אם אשלם מחר, תפסיקו? די, נמאס לי מכם»
# איבד את ההסרה; כאן נמחק רק הקטע. צר בכוונה (הסרה-בחסר = סיכון §30א): רק תנאי חיובי על תשלום עצמי שצמוד למילת התנאי («אם לא אשלם» / «אם תפסיקו,
# אשלם» / «אשלם רק אם תפסיקו» — לא), רק כשמילת ההפסקה באותה פסוקית-תנאי, ולא «גם אם» / «בין אם» / «או לא». מוחקים
# רק את קטע התנאי; כל סימן הסרה שנשאר מחוצה לו («אם אשלם תפסיקו? די, נמאס») ⇒ ההסרה נשארת.
_PAYCOND_IF = (r"(?<![\w])(?:אמ\s+|כש|כאשר\s+|ברגע\s+ש|אחרי\s+ש|לאחר\s+ש|מתי\s+ש)(?:אני\s+|אנחנו\s+)?(?:כנ\s+)?"
               r"(?:אשלמ|נשלמ|אעביר|נעביר|אסדיר|נסדיר|אסגור|נסגור|אפרע|משלמ|משלמת|משלמימ)(?![\w])")
_PAYCOND_STOP = r"(?:תפסיקו|תפסיק|תפסיקי|הפסיקו|מפסיקימ|תעצרו|תעצור|עצרו|די)(?![\w])"
_PAYCOND_IF_EN = r"\b(?:if|when|once|after)\s+(?:i|we)\s+(?:pay|paid|settle|transfer|send)\b"
_PAYCOND_STOP_EN = (r"(?:(?:will|would|do|can|could)\s+)?(?:(?:you|u|this|it|they|the\s+\w+)\s+)?(?:guys\s+)?(?:please\s+)?"
                    r"stop\b")
_PAYCOND_GAP = r"(?:\s+[^\s.!?\n,]+){0,4}?\s*,?\s*(?:(?:אז|then)\s+)?"
_PAYCOND_SPAN = _c(
    r"(?:" + _PAYCOND_IF + _PAYCOND_GAP + _PAYCOND_STOP + r"[^,.!?\n]*\??"                       # «אם אשלם מחר, תפסיקו?»
    r"|(?<![\w])" + _PAYCOND_STOP + r"(?:\s+[^\s.!?\n,]+){0,4}?\s+" + _PAYCOND_IF + r"[^,.!?\n]*\??"  # «תפסיקו אם אשלם?»
    r"|" + _PAYCOND_IF_EN + _PAYCOND_GAP + _PAYCOND_STOP_EN + r"[^,.!?\n]*\??"
    r"|\b" + _PAYCOND_STOP_EN + r"(?:\s+[^\s.!?\n,]+){0,4}?\s+" + _PAYCOND_IF_EN + r"[^,.!?\n]*\??)")
# לא נוגעים (ההסרה נשארת): ויתור («גם אם / אפילו אם / בין אם / או לא»), ומילת תמידיות / הסרה מפורשת בקטע — «אם אשלם,
# תסירו אותי מהרשימה» / «…תפסיקו להטריד» / «…תפסיקו לשלוח לי לעולם» = בקשת הסרה אמיתית (גבי מנוע 7.12, 46d9784f).
_PAYCOND_NOT = _c(
    r"(?<![\w])(?:גמ\s+אמ|גמ\s+כש\w*|בינ\s+אמ|או\s+לא|אפילו\s+אמ|even\s+(?:if|when|after)|whether|or\s+not|regardless)(?![\w])"
    r"|\b(?:ever|forever|permanent\w*|unsubscribe|remove|delete|anymore|any\s+more|never|for\s+good|harass\w*)\b"
    r"|יותר|שוב|אפ פעמ|בכלל|לעולמ|מהרשימה|להסיר|תסירו|תסיר|הסירו|הסר(?![\w])|תמחקו|תורידו|להטריד|תעזבו")


def _strip_paycond_stop(t: str) -> str:
    """ההודעה בלי קטעי «אם אשלם … תפסיקו» (הפסקה מותנית בתשלום עצמי). בלי קטע כזה ⇒ ההודעה כמות שהיא."""
    def cut(m: re.Match[str]) -> str:
        # «גם / אפילו / even» יושבים לפני מילת התנאי ⇒ בודקים גם את המילה שלפני הקטע
        return m.group(0) if _PAYCOND_NOT.search(t[max(0, m.start() - 8):m.end()]) else " "
    return _PAYCOND_SPAN.sub(cut, t)


# מנהל 679: התשובה לשאלה «אם אשלם, תפסיקו?» — עובדה על המוצר (חשבונית ששולמה לא מקבלת תזכורות), בלי הבטחה חדשה.
STOP_AFTER_PAY_ANSWER = "כן — אחרי שהתשלום מתקבל, התזכורות נפסקות."
# משפט 8.12 §3א: הנוסח הכללי מאושר לחשבונית יחידה בלי הסדר; בשני מקרים אחרים «נפסקות» מטעה (הגנת הצרכן §2)
STOP_AFTER_PAY_MULTI = "כן — התזכורות נפסקות על כל חשבונית ששולמה."
STOP_AFTER_PAY_PLAN = "כן — אחרי התשלום האחרון בהסדר, התזכורות נפסקות."


def stop_after_pay_answer(ctx: Context) -> str:
    """הנוסח לפי המצב: הסדר מאושר ⇒ «אחרי התשלום האחרון»; כמה חשבוניות פתוחות ⇒ «על כל חשבונית ששולמה»."""
    if ctx.plan_approved:
        return STOP_AFTER_PAY_PLAN
    if len(ctx.invoices) > 1:
        return STOP_AFTER_PAY_MULTI
    return STOP_AFTER_PAY_ANSWER


def asks_stop_after_pay(t: str) -> bool:
    """הלקוח שאל/ביקש שההודעות ייפסקו **כשישלם** («אם אשלם מחר, תפסיקו?»). קלט מנורמל. אותו קטע שנמחק לפני
    בדיקת ההסרה (678) ⇒ אותם גבולות: «גם אם» / «לעולם» / «תסירו» אינם שאלה כזאת."""
    return _strip_paycond_stop(t) != t


# כוונות שמבוססות על הקשר (מגיבות להצעה שנשלחה)
STATEFUL = {Intent.PLAN_ACCEPT, Intent.PLAN_REJECT}

# סדר עדיפות לכוונה העיקרית (קובע את נוסח התשובה)
PRIORITY: tuple[Intent, ...] = (
    Intent.DISTRESS, Intent.MINOR, Intent.OPT_OUT, Intent.WRONG_PERSON, Intent.LEGAL, Intent.DISPUTE,
    Intent.PAID_CLAIM, Intent.PLAN_ACCEPT, Intent.PLAN_REJECT, Intent.PLAN_REQUEST,
    Intent.CANT_PAY, Intent.PROMISE, Intent.COPY_REQUEST, Intent.HOW_TO_PAY, Intent.CALLBACK,
    Intent.WHO_IS_THIS, Intent.ABUSIVE, Intent.THANKS, Intent.UNKNOWN,
)

NEGATABLE = {Intent.PAID_CLAIM, Intent.PROMISE, Intent.OPT_OUT, Intent.HOW_TO_PAY}

# מה מותר לשלוח בלי אישור במצב safe_auto — רק מידע, אף פעם לא כסף/הבטחות
SAFE_AUTO = {Intent.HOW_TO_PAY, Intent.WHO_IS_THIS, Intent.OPT_OUT, Intent.WRONG_PERSON}


# ═══════════════════════════ חילוץ ישויות ═══════════════════════════
_NUM_WORDS = {
    "אחד": 1, "אחת": 1, "שניים": 2, "שנים": 2, "שתיים": 2, "שתים": 2, "שני": 2, "שתי": 2,
    "שלוש": 3, "שלושה": 3, "ארבע": 4, "ארבעה": 4, "חמש": 5, "חמישה": 5, "שש": 6, "שישה": 6,
    "שבע": 7, "שבעה": 7, "שמונה": 8, "תשע": 9, "תשעה": 9, "עשר": 10, "עשרה": 10,
    "אחת עשרה": 11, "שתים עשרה": 12, "שנים עשר": 12, "שתיים עשרה": 12,
}
_NUM_WORDS = {k.translate(_FINALS): v for k, v in _NUM_WORDS.items()}
_NUMW = "|".join(sorted(_NUM_WORDS, key=len, reverse=True))
_INST_RX = _c(
    r"(?:ב-?|ל-?)?(\d{1,2}|" + _NUMW + r")\s*(?:-\s*)?(?:תשלומים|תשלומי|חלקים|פעמים|פעימות|חודשים|חודשי|צ'?קים|צ'?יקים|צקים|installments)"
    r"|(?:תשלומים|פריסה|לפרוס|לחלק)\s*(?:ל|ב)-?\s*(\d{1,2}|" + _NUMW + r")(?!\s*(?:₪|ש\"ח|שקל|ש'|ימים|יום|לחודש|בחודש))")
_HALF_RX = _c(r"חצי (?:עכשיו|היום|החודש) ו?(?:חצי|השאר|את השאר)")


def extract_installments(t: str) -> int | None:
    if _HALF_RX.search(t):
        return 2
    m = _INST_RX.search(t)
    if not m:
        e = _EN_INST_RX.search(t) or _EN_SPLIT_RX.search(t)
        if not e:
            return None
        g = e.group(1).lower()
        n = int(g) if g.isdigit() else _EN_INST.get(g, 0)
        return n if 1 <= n <= 36 else None
    g = (m.group(1) or m.group(2) or "").strip()
    if g.isdigit():
        n = int(g)
    else:
        n = _NUM_WORDS.get(g, 0)
    return n if 1 <= n <= 36 else None


# מנהל 538: אגורות בסכום החודשי — «אוכל לשלם 300,50 לחודש» / «300.50 a month» ⇒ היה ₪50 לחודש (הספרות שאחרי
# המפריד נקראו כסכום; הצעה של 24 תשלומים במקום 4). שבר = נקודה/פסיק + 2 ספרות בדיוק; «1.200» / «1,200» = אלפים כמו קודם.
_MON_FRAC = r"(?:[.,](\d{2})(?!\d))?"
_MON_NUM = r"(\d{1,3}(?:,\d{3})+|\d{1,3}(?:[. ]\d{3})+(?!\d|[.,]\d(?!\d(?!\d)))|\d{2,})" + _MON_FRAC
# מבקר 547 (WWWWWWWWWWW): «לחודשיים» / «כל חודשיים» אינם חודשי (היה: «לחודש» כתחילית ⇒ קצב כפול)
_MONTHLY_RX = _c(_MON_NUM + r"\s*(?:₪|ש\"ח|שח|שקל\w*)?\s*(?:כל חודש|בכל חודש|לחודש|בחודש(?! ה))(?!יי?ם)")
_BIMONTHLY_RX = (r"\d{2,}\s*(?:₪|ש\"ח|שח|שקל\w*)?\s*(?:ל|כל |בכל )חודשיים|\b(?:every\s+(?:two|2|other)\s+months?"
                 r"|bi-?monthly)\b")
# מבקר 547: טווח «300-400 לחודש» / «300 או 400» / «בין 300 ל-400» / «300 to 400» ⇒ הגבול התחתון (לא מעל מה שהובטח)
_RANGE_LOW_RX = _c(r"(\d{2,7})(?:[.,](\d{2}))?\s*(?:₪|ש\"ח|שקל\w*|nis|ils)?\s*(?:-|–|—|או|עד|ל-?|to|or|up\s+to)\s*(?:₪|\$)?\s*$")


# מנהל 268: סכום חודשי באנגלית — «200 a month», «200 per month», «₪200/month», «200 monthly». היה: לא זוהה בכלל
# («can we do 200 a month?» ⇒ «לא ברור», גם באמצע הצעת פריסה). רק 3 ספרות ומעלה או מטבע מפורש (כמו בעברית).
_MONTHLY_EN_RX = _c(r"(?:₪|\$|nis\s*|ils\s*)?" + _MON_NUM + r"\s*(?:₪|nis|ils|shekels?|dollars?|\$)?\s*"
                    r"(?:(?:a|per|each|every)\s+month\b|/\s*(?:month|mo)\b|monthly\b)")


def extract_monthly_amount(t: str) -> int | None:
    """"300 כל חודש" ⇒ 30000 אגורות. גם באנגלית: «200 a month» (מנהל 268)."""
    # «אפשר ב-20 לחודש?» / «עד ה-15 בחודש» = יום בחודש, לא ₪20 לחודש (היה: «ביקש/ה 60 תשלומים»)
    m = next((x for x in _MONTHLY_RX.finditer(t)
              if not (int(re.sub(r"[,. ]", "", x.group(1))) <= 31 and _s(r"(?:(?<![\w])(?:ב|עד|ל)\s*-?\s*(?:ה-?)?)$", t[:x.start()]))),
             None)
    e = _MONTHLY_EN_RX.search(t)
    if e and (not m or e.start() < m.start()):
        m = e
    if not m:
        return None
    v = int(re.sub(r"[,. ]", "", m.group(1)))   # critic סבב 132: «1.000 לחודש» / «1 000 בחודש»
    cents = int(m.group(2) or 0)
    lo = _RANGE_LOW_RX.search(t[max(0, m.start() - 30):m.start()])
    if lo and 10 <= int(lo.group(1)) < v:   # מבקר 547: טווח ⇒ הגבול התחתון
        v, cents = int(lo.group(1)), int(lo.group(2) or 0)
    return v * 100 + cents if 10 <= v <= 1_000_000 else None


_AMOUNT_RX = _c(r"(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?\s*(?:₪|ש\"ח|שח|שקלים|שקל|nis|ils)?")
# critic סבב 131: מפריד אלפים ישראלי — «שילמתי 1.200» ⇒ היה 1.20 ₪ («שילם/ה חלק (1.20 ₪)» גם בטיוטה ללקוח),
# «1 200» ⇒ 1 ₪. נקודה = אלפים רק בקבוצות של 3 ספרות בדיוק ובלי ספרה אחריהן; רווח רק לפני מטבע / סוף משפט.
# מנהל 535: פסיק עשרוני — «שילמתי 12,50» ⇒ היה 12 ₪ (האגורות אבדו); «1.200,50» ⇒ היה 1.20 ₪ (!); «1,5 אלף» ⇒ היה 1 ₪.
# פסיק = עשרוני רק עם 2 ספרות בדיוק אחריו (בלי ספרה/פסיק-ספרה/נקודה-ספרה אחריהן), או ספרה אחת שאחריה מכפיל-אלפים.
# «12,500» / «1,200» = אלפים כמו קודם; «300,50 נשאר» = 300 (יתרה, לא אגורות); «300,5» (ספרה אחת בלי אלף) / «300, 50» (רווח) ⇒ כמו קודם.
_DEC_COMMA = r",(?=\d{2}(?![\d]|[.,]\d|\s*(?:נשאר|נותר|יתר|left|remain))|\d\s*(?:k(?![a-z])|אלפ|thousand))"
_PAID_FRAC = r"(?:(?:\.|" + _DEC_COMMA + r")(\d{1,2}))?"
_PAID_NUM = (r"(\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?![\d]|\.\d|,(?!\d{2}(?![\d]|[.,]\d))\d)"
             r"|\d{1,3}(?: \d{3})+(?=\s*(?:₪|ש\"ח|שח|שקל\w*|nis|ils|shekels?)|\s*[.,!?]*\s*$)|\d+)")


def _paid_whole(g: str) -> int:
    return int(re.sub(r"[,. ]", "", g))


def _k_mult(t: str, end: int) -> int:
    """critic סבב 131: «שילמתי 1.5K» / «paid 2k» = אלפים (היה 1.50 ₪ / 2 ₪).
    מבקר 337 (MM): גם «2 אלף» / «3 אלפים» / «1.5 אלף» / «1 thousand» (טקסט מנורמל: «אלפ», «אלפימ») — היה 2 ₪.
    מבקר 338 (OO, מנהל 531): גם צורת הסמיכות «2 אלפי שקלים» / «3 אלפי ש"ח» — היה 2 ₪ / 3 ₪."""
    return 1000 if _m(r"\s*(?:k(?![a-z])|אלפ(?:ימ|י)?(?![\w])|thousands?\b)", t[end:end + 14]) else 1


_K_RX = _c(r"\s*(?:k(?![a-z])|אלפ(?:ימ|י)?(?![\w])|thousands?\b)")
# מנהל 530 (שארית מבקר 337): «שילמתי 2 אלף ו-500» ⇒ היה 2,000 (הזנב אבד ⇒ «חלק (2,000 ₪)» במקום 2,500).
# זנב אחרי «אלף»: «ו-500» / «ו 500» / «וחמש מאות» / «and 500» / «and five hundred» — רק < 1000, בלי פסיק לפני ה-ו׳
# («2 אלף, ו-500 אשלם מחר» = יתרה עתידית) ובלי מילת-דילוג אחרי הזנב (ימים/תשלומים/אשלם/נשאר/לחודש…).
_K_TAIL_RX = _c(
    r"\s+(?:ו-?\s*(?:(\d{1,3})(?![\d.,])|((?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)(?![\w]))"
    r"|and\s+(?:(\d{1,3})(?![\d.,])|((?:" + _EN_NUMTOK + r")\b(?:(?:\s+and\s+|\s+|-)(?:" + _EN_NUMTOK + r")\b)*)))")


_AGOROT_AFTER_K_RX = _c(r"\s*(?:אגורות|אגורה|אג(?:['׳]|(?![\w]))|agorot|agorah?)(?![\w])")
_K_BARE_TAIL_RX = _c(r"\s+([1-9]\d\d)(?![\d.,/:])")


def _k_scaled(t: str, end: int, cents: int) -> int:
    """סכום ששולם × מכפיל-אלפים, ועם זנב «ו-500» אחרי «אלף» (מנהל 530)."""
    k = _K_RX.match(t, end)
    if not k or _k_mult(t, end) == 1:
        return cents
    total = cents * 1000
    if _m(r"\s+(?:וחצי|and\s+a\s+half)(?![\w])", t[k.end():k.end() + 14]):   # «3 אלף וחצי» ⇒ 3,500
        return total + 50000
    tail = _K_TAIL_RX.match(t, k.end())
    if not tail:
        # מנהל 533 (מבקר 338 PP): «2 אלף 300» (בלי ו׳) ⇒ 2,300 — רק 3 ספרות, רק על אלפים שלמים, בלי מילת-דילוג
        bare = _K_BARE_TAIL_RX.match(t, k.end())
        if bare and total % 100000 == 0 and not _PAID_AFTER_SKIP_RX.match(t[bare.end():bare.end() + 20]):
            return total + int(bare.group(1)) * 100
        return total
    try:
        if tail.group(1) or tail.group(3):
            v: int | None = int(tail.group(1) or tail.group(3))
        elif tail.group(2):
            v = _words_value(_he_amount_tokens(tail.group(2)))
        else:
            v = _words_value(_en_amount_tokens(tail.group(4)))
    except (KeyError, ValueError):
        return total
    if not v or v >= 1000 or _PAID_AFTER_SKIP_RX.match(t[tail.end():tail.end() + 20]):
        return total
    ag = _AGOROT_AFTER_K_RX.match(t, tail.end())   # מנהל 843: «2 אלף ו-50 אגורות» ⇒ 2,000.50 (היה 2,050 ₪)
    if ag:
        return total + v if v <= 99 and not _PAID_AFTER_SKIP_RX.match(t[ag.end():ag.end() + 20]) else total
    return total + v * 100


_PAID_AMOUNT_RX = _c(
    # מנהל 275 (qa16 q16-38): «שילמתי היום 1200 בביט» — תואר-זמן בין הפועל לסכום (טקסט מנורמל: «היומ»)
    r"(?:שילמ\w*|שלמת\w*|העבר\w*|הפקד\w*|שלחת\w*|שולמ\w*|שולם|נתתי|מסרתי)\s*(?:לכם |לך |כבר |רק |בינתיים |את |היומ |אתמול |הבוקר |שלשומ |עכשיו |ממש עכשיו |" + _HE_PAID_QUAL_954 + r"\s+)*"
    r"(?:ב-?(?:ביט|פייבוקס|העברה)\s*)?(?:" + _HE_PAID_QUAL_954 + r"\s+)?"
    # מבקר 337 (NN): מטבע לפני המספר — «שילמתי ₪750» / «ש"ח 750» (היה: אין סכום ⇒ מוצג כמלוא החוב)
    # מנהל 532 (SS): גם «$750» / «€750» — מטבע-רישא זר נבדק מול מטבע החוב ב-extract_paid_amount (_cur_at)
    # מבקר 342 DDD: גם קוד-מטבע לפני הסכום — «שילמתי USD 300» (היה: אין סכום ⇒ מלוא החוב); זר מסונן ב-_cur_at
    r"(?:(?:₪|ש\"ח|\$|€|usd|eur|nis|ils)\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל)?")
# מנהל 271: סכום ששולם באנגלית — «I paid 1000» / «I paid 1500 nis» (חוב 5,000) ⇒ היה «טוען/ת ששילם/ה 5,000 ₪»
# (מלוא החוב, בלי «חלקי») כי רק הפעלים העבריים נקראו. דולר מפורש ⇒ לא מחולץ (המטבע של החוב שקלי; לא ממירים).
# מנהל 930: גם «I paid off 300» («off» בין הפועל לסכום) — היה: אין סכום ⇒ מלוא החוב.
_PAID_AMOUNT_EN_RX = _c(
    r"\b(?:paid|payed|transferred|wired|deposited|sent|made)\s+(?:(?:you|u|it|over|off|already|just|only|about|around|like|today|"
    r"yesterday|this\s+morning|earlier|" + _EN_PAID_QUAL_954 + r"|a\s+deposit\s+of|a\s+payment\s+of|an?\s+(?:partial\s+)?(?:amount|sum)\s+of)\s+)*"
    r"(?:(?:via|by|with|through)\s+(?:bit|paybox|bank\s+transfer|transfer|credit\s+card|card|cash|check|cheque)\s+)?"
    # מבקר 340 XX: «I paid €750» — €-רישא (היה: אין סכום ⇒ מלוא החוב); מטבע זר מסונן ב-_cur_at
    # מבקר 341 BBB: גם קוד-מטבע לפני הסכום — «I paid EUR 750» / «USD 300» (היה: אין סכום ⇒ מלוא החוב)
    r"((?:₪|\$|€)\s*|nis\s*|ils\s*|usd\s*|eur\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|nis|ils|shekels?|dollars?|usd|\$|euros?|eur|€)?")
# מנהל 272: «העברתי את החצי» / «שילמתי את המקדמה» (ה׳ הידיעה) לא סומנו חלקי ⇒ «שילם/ה 1,200 ₪» (מלוא החוב)
_PARTIAL_WORDS = _c(r"(?<![\w])(?:חלק|חלקי|ה?חצי|מחצית|ה?מקדמה|רק חלק|את רוב|קצת|חלק מה)"
                    r"|\b(?:half|part\s+of|partial(?:ly)?|a\s+portion|a\s+deposit|down\s*payment|some\s+of\s+it)\b"
                    # מנהל 272: «שילמתי 2 תשלומים מתוך 4» / «paid 2 of the 4 payments» = חלקי (היה: מלוא החוב)
                    r"|(?<![\w])\d{1,2}\s*תשלומים\s*(?:מתוך|מ-?)\s*\d{1,2}(?!\d)"
                    r"|\b\d{1,2}\s+(?:out\s+)?of\s+(?:the\s+|my\s+)?\d{1,2}\s+(?:payments?|installments?|instalments?)\b")
# מנהל 272: סכום אחרי מילת חלקיות — «I paid half, 600 nis» / «שילמתי חצי, 600» / «העברתי מקדמה של 500» /
# «I paid a deposit of 500» ⇒ היה «חלק» בלי סכום (הסכום נקרא רק צמוד לפועל). עכשיו: פועל ⇒ מילת חלקיות ⇒ סכום.
# «חצי, 600 נשאר» / «half, 600 left» (יתרה, לא ששולם) ⇒ לא מחולץ.
_PAID_PARTIAL_AMOUNT_RX = _c(
    r"(?:(?<![\w])(?:שילמ\w*|העבר\w*|הפקד\w*|שלחת\w*|נתתי|מסרתי)|\b(?:paid|payed|transferred|wired|deposited|sent|made(?=\s+(?:a|the)\s+(?:deposit|down\s*payment)\b)))"
    r"\s*(?:(?:לכם|לך|כבר|רק|בינתיים|את|you|u|already|just|only|about|around|like|a|the)\s+)*"
    r"(?:ה?חצי|חלק|ה?מקדמה|half|part\s+of\s+it|part|a\s+portion|deposit|down\s*payment|some\s+of\s+it)"
    r"(?:\s+(?:מה(?:חוב|סכום|תשלום)|of\s+it|of\s+the\s+(?:amount|bill|debt)))?"
    r"\s*[,:\-–—]?\s*(?:(?:של|of|about|around|כ-?|בסך|that'?s|which\s+is|=)\s*)?"
    r"(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל|nis|ils|shekels?|dollars?|usd|\$)?")
# מנהל 957 (שארית 954 (ב)): נמען / מקום בין פועל התשלום לסכום — «שילמתי לדני 600 ש"ח», «שילמתי בסניף 600 ₪», «שילמתי בבנק
# הפועלים 600 שקל», «שילמתי לפחות 600 שקל», «I paid Danny 600 nis», «I paid at the branch 600 shekels» (חוב 1,200) נרשמו
# «טוען/ת ששילם/ה 1,200 ₪» (טענת-חלק כטענת-מלא). רשימת המילים שם פתוחה ⇒ כלל ולא רשימה: פועל תשלום + 1–2 מילים (באנגלית עד
# 3) בלי ספרות ובלי פיסוק, שאף אחת מהן אינה שלילה / יתרה / חוב / עתיד / קירוב / «מתוך» / «חוץ מ» — ואז סכום **עם מטבע**
# (לפניו או אחריו). בלי מטבע («שילמתי לדני 600») — ללא שינוי (ננעל ב-954). אחרון בתור: כל מסלול קודם שמצא סכום — גובר.
_PAID_GAP_BLOCK_957 = _c(
    r"(?<![\w])(?:לא|בלי|אמ|כש\w*|בערכ|כמעט|כ|מתוכ|מ|חוצ|מלבד|פחות|יותר|מעל|מתחת|על|עבור|בשביל|תמורת|פעמיימ|פעמ|כל|חשבונ|קנס"
    r"|ה?תשלומ|תשלומימ|ה?מחיר|הנחה|מע\"מ|מקדמה|חלק|חצי|שוב|עוד|ועוד)(?![\w])"
    r"|\b(?:not|no|never|without|if|when|about|around|almost|nearly|roughly|approximately|of|out|except|but|less|more|over|under"
    r"|than|for|per|each|every|twice|times?|half|part|another|extra|plus|and|or|payments?|installments?|instalments?|discount"
    r"|vat|tax|price|refund(?:ed)?|back)\b")
_PAID_GAP_HE_957_RX = _c(
    r"(?<![\w])(?:שילמ\w*|שלמתי|העבר(?!ה(?![\w])|ת(?![\w])|ות(?![\w]))\w*|הפקד(?!ה(?![\w])|ת(?![\w]))\w*|שלחת\w*|נתתי|מסרתי)"
    r"((?:\s+[^\W\d_]+(?:['׳’\"״-][^\W\d_]+)?){1,2})\s+"
    r"(₪\s*|ש\"ח\s+)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל)?")
_PAID_GAP_EN_957_RX = _c(
    r"\b(?:paid|payed|transferred|wired|deposited|sent|gave)"
    r"((?:\s+[a-z]+(?:['’][a-z]+)?){1,3})\s+"
    r"(₪\s*|nis\s+|ils\s+)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|nis\b|ils\b|shekels?\b)?")
# מנהל 960 (QA40 B2): «שילמתי במזומן לשליח 450» / «שילמתי לשליח במזומן 450» (חוב 1,200) נרשם «טוען/ת ששילם/ה 1,200 ₪» —
# 957 דורש מטבע כשיש נמען לפני הסכום, ו-954 מכיר רק אמצעי תשלום צמוד לסכום. כאן שניהם יחד: פועל תשלום + **אמצעי תשלום**
# (במזומן / באשראי / בביט / בהעברה…) + נמען שמתחיל ב-«ל» (מילה אחת או שתיים), בכל סדר, ואז סכום של 100 ומעלה. אמצעי התשלום
# הוא הראיה שהמספר הוא כסף (במקום המטבע). נמען שהוא מסמך / מקום / זמן («לחשבונית 4417», «לדירה 12») — לא סכום.
# בלי צ'ק / שיק / המחאה: «שילמתי בצ'ק לשליח 450 והוא חזר» שייך לשער הצ'ק שחזר (867 / 954), לא ל«שולם חלק».
_PAID_METHOD_HE_960 = r"ב-?\s?ה?(?:מזומן|אשראי|ביט|פייבוקס|העברה(?:\s+בנקאית)?)"
_PAID_METHOD_REC_HE_960_RX = _c(
    r"(?<![\w])(?:שילמ\w*|שלמתי|העבר(?!ה(?![\w])|ת(?![\w])|ות(?![\w]))\w*|נתתי|מסרתי)\s+"
    r"(?:" + _PAID_METHOD_HE_960 + r"\s+(?P<r1>ל[^\W\d_]{2,}(?:\s+[^\W\d_]+)?)"
    r"|(?P<r2>ל[^\W\d_]{2,}(?:\s+[^\W\d_]+)?)\s+" + _PAID_METHOD_HE_960 + r")\s+"
    r"(?P<n>\d{1,3}(?:,\d{3})+|\d+)(?:\.(?P<f>\d{1,2}))?(?![\d.,/:%-]*[\d%])")
_PAID_METHOD_REC_EN_960_RX = _c(
    r"\b(?:paid|payed|gave|handed)\s+(?:in\s+)?cash\s+to\s+(?P<r1>(?:the\s+|your\s+|my\s+)?[a-z]+)\s+"
    r"(?P<n>\d{1,3}(?:,\d{3})+|\d+)(?:\.(?P<f>\d{1,2}))?(?![\d.,/:%-]*[\d%])")
_PAID_REC_NOT_PAYEE_960 = _c(
    r"(?<![\w])ל(?:חשבונית|חשבון|קבלה|הזמנה|הצעה|דירה|בית|מספר|תיק|לקוח|פי|שנת|שנה|חודש|יום|שעה|תאריך|תשלום|תשלומים|חוב|קומה"
    r"|רחוב|כתובת|סניף|טלפון|נייד|פוליסה|רכב|מנוי|כרטיס|פחות|ערך|מעלה|יותר)(?![\w])"
    r"|\b(?:invoice|order|account|number|apartment|unit|room|flat|policy|ticket|case|receipt)\b")

_PAID_AFTER_SKIP_RX = _c(
    r"\s*(?:payments?|installments?|instalments?|days?|weeks?|months?|years?|hours?|times?|messages?|emails?|"
    r"texts?|photos?|pictures?|screenshots?|(?:a|per|each|every)\s+month|monthly|\.\d|/|st\b|nd\b|rd\b|th\b|am\b|pm\b|:|"
    r"left|remaining|remain|still|to\s+go|"
    r"תשלומים|ימים|יום|שבוע|חודש|לחודש|בחודש|נשאר|נותר|נותרו|יתרה|עוד|דולר|"
    # «חצי, 600 אשלם מחר» / «half, 600 next week» = היתרה העתידית, לא מה ששולם
    r"אשלם|אעביר|אשלח|מחר|בשבוע|בחודש הבא|next|tomorrow|later|soon|will|i'?ll|"
    r"(?:out\s+)?of\s+(?:the\s+|my\s+)?\d{1,2}\s+(?:payments?|installments?))")


# מנהל 276 (qa17 q17-05/06/33): תשלום בהסדר — «שילמתי את התשלום הראשון, 400 ₪», «שילמתי היום את התשלום השני, 400 ש״ח»,
# «paid the first 200 today». מילת הסידור/«התשלום» בין הפועל לסכום ⇒ הסכום לא חולץ ⇒ paid=None (בעל העסק רואה
# «טוען/ת ששילם/ה» בלי סכום, כאילו מלוא החוב). חובה סמן תשלום/סידור; «התשלום הראשון מתוך 3» / «the first 2 payments» ⇒ לא.
_ORD_HE = r"(?:ה(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי|אחרונ|באה?|חודשי)\w*|של החודש)"
_ORD_EN = r"(?:first|1st|second|2nd|third|3rd|fourth|4th|fifth|5th|sixth|6th|next|last|final|monthly|this\s+month'?s)"
_PAID_INSTALLMENT_AMOUNT_RX = _c(
    r"(?:(?<![\w])(?:שילמ\w*|העבר\w*|הפקד\w*|שלחת\w*)\s*(?:(?:לכם|לך|כבר|רק|היומ|אתמול|הבוקר|עכשיו|את)\s+)*"
    r"(?:ה?תשלומ\s*" + _ORD_HE + r"?|" + _ORD_HE + r")"
    r"|\b(?:paid|payed|transferred|wired|sent|made)\s+(?:(?:you|u|already|just|today|yesterday)\s+)*(?:the|my)\s+"
    r"(?:" + _ORD_EN + r"(?:\s+(?:installment|instalment|payment))?|(?:installment|instalment|payment)))"
    r"\s*[,:\-–—]?\s*(?:(?:של|בסך|of|for)\s*)?"
    r"(₪|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלימ|שקלים|שקל|nis|ils|shekels?)?")


# מבקר 338 QQ: סכום בדולר מפורש («750 דולר», «2 אלף דולר», «2 thousand dollars», «$750») ⇒ לא מחולץ כשקלים — אותו
# כלל שהיה באנגלית («I paid 750 dollars» ⇒ None): לא ממירים מטבע; בעל העסק בודק מול החשבונית. רק כשאין בהודעה
# גם סימון שקלים מפורש (₪/שקל/ש"ח/nis/ils) — אז הסכום השקלי נשאר.
_PAID_USD_RX = (r"(?:\d[\d,.]*\s*(?:(?:אלפ\w*|thousand|k)\s*)?(?:דולר\w*|dollars?|usd|\$)(?![\w])"
                r"|(?:\$|usd)\s*\d)")
_PAID_ILS_RX = r"₪|(?<![\w])(?:שקל\w*|ש\"ח|שח|nis|ils|shekels?)(?![\w])"
# מנהל 532 (מבקר 339 SS/TT/UU): המטבע המפורש נבדק מול מטבע החוב, לא מול «שקל» קבוע. QQ חסם דולר תמיד ⇒ על חוב
# דולרי «שילמתי 750 דולר» ⇒ אין סכום ⇒ לבעלים «שילם/ה $1,200» (מלוא החוב). עכשיו: מטבע = מטבע החוב ⇒ מחולץ;
# מטבע אחר בלבד («750 ₪» על חוב דולרי, «750 יורו» על חוב שקלי) ⇒ לא מחולץ (לא ממירים; בעל העסק בודק).
_PAID_EUR_RX = r"€|(?<![\w])(?:יורו|אירו|euros?|eur)(?![\w])"
_PAID_CUR_RX = {"USD": _PAID_USD_RX, "EUR": _PAID_EUR_RX, "ILS": _PAID_ILS_RX}
_CUR_WORD = (r"(?:(?P<ils>₪|ש\"ח|שח|שקל\w*|nis|ils|shekels?)|(?P<usd>\$|דולר\w*|dollars?|usd)"
             r"|(?P<eur>€|יורו|אירו|euros?|eur))(?![\w])")
_CUR_AFTER_RX = _c(r"\s*(?:(?:אלפ\w*|thousands?|k)\s*)?" + _CUR_WORD)
_CUR_BEFORE_RX = _c(r"(?:₪|\$|€|ש\"ח|nis|ils|usd|eur)\s*$")


def _cur_kind(m: re.Match | None) -> str | None:
    if not m:
        return None
    return "ILS" if m.group("ils") else "USD" if m.group("usd") else "EUR"


def _cur_at(t: str, s: int, e: int) -> str | None:
    """המטבע המפורש של הסכום t[s:e] (רישא צמודה / סיפא צמודה, כולל «אלף») — או None."""
    pre = _CUR_BEFORE_RX.search(t[max(0, s - 5):s])
    if pre:
        p = pre.group(0).strip()
        return "USD" if p in ("$", "usd") else "EUR" if p in ("€", "eur") else "ILS"
    return _cur_kind(_CUR_AFTER_RX.match(t, e))


_INV_WORD_BEFORE = re.compile(r"(?:חשבונית|חשבוניות|חש['׳]?|מס['׳]?|מספר|invoices?|inv\.?|no\.?|#)\s*(?:מס['׳]?\s*|מספר\s*|no\.?\s*|#\s*)?$", re.I)
_CUR_NEAR = re.compile(r"^\s*(?:₪|ש[\"״]?ח|שקל|nis\b|ils\b|\$|usd\b|dollars?\b|דולר|€|eur\b|יורו|אל[פף]|k\b)", re.I)


# מבקר 548 (XXXXXXXXXXX): ביקשה מפורשת למועד התחלת הפריסה
_START_HINT = (r"(?<![\w])(?:החל\s+מ|להתחיל|שיתחיל|שנתחיל|נתחיל|אתחיל|מתחיל\w*\s+(?:מ|ב)|התחלה\s+(?:מ|ב))"
               r"|\b(?:start(?:ing)?\s+(?:in|on|from|at|next|after)|begin(?:ning)?\s+(?:in|on|from|next|after)|from\s+next)\b")


def _start_day_of_month(t: str, today: date) -> date | None:
    """«החל מה-20» / «להתחיל ב-25» ⇒ היום הקרוב בחודש עם המספר הזה (החודש אם עוד לא עבר, אחרת הבא)."""
    m = _s(r"(?:החל|להתחיל|מתחיל\w*|התחלה)\s+(?:מ|ב)ה?[-־]?\s*(\d{1,2})(?![\d./:])(?!\s*(?:לחודש\s+הבא|ל?חודש|תשלומ))", t)
    if not m:
        return None
    d = int(m.group(1))
    y, mo = today.year, today.month
    for _ in range(2):
        try:
            cand = date(y, mo, d)
        except ValueError:
            cand = None
        if cand and cand > today:
            return cand
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return None


def _mask_invoice_numbers(t: str, invoices) -> tuple[str, list]:
    """מבקר 550 (ZZZZZZZZZZZ): מספרים בהודעה שהם מספרי חשבוניות פתוחות ⇒ מוסרים לפני קריאת הסכום.
    מספר עם מטבע צמוד («1002 ₪») נשאר סכום; מספר קצר (<4 ספרות) נחשב חשבונית רק עם «חשבונית/invoice/#» לפניו."""
    by_num = {re.sub(r"\D", "", i.number): i for i in invoices or () if re.fullmatch(r"\D{0,4}\d+", i.number or "")}
    by_num.pop("", None)
    if not by_num:
        return t, []
    refs: list = []
    out, last = [], 0
    for m in re.finditer(r"(?<![\d.,])\d+(?![\d.,]*\d)", t):
        inv = by_num.get(m.group())
        if inv is None or _CUR_NEAR.match(t[m.end():]) or re.search(r"[₪$€]\s*$", t[:m.start()]):
            continue
        if len(m.group()) < 4 and not _INV_WORD_BEFORE.search(t[:m.start()]):
            continue
        out.append(t[last:m.start()] + " ")
        last = m.end()
        if inv not in refs:
            refs.append(inv)
    out.append(t[last:])
    return "".join(out), refs


def extract_paid_in_debt(t: str, currencies: tuple[str, ...]) -> tuple[int | None, str]:
    """מבקר 340 YY: הסכום ששולם + המטבע שלו, מול חוב שעשוי להיות מעורב (₪ + $).
    חוב במטבע יחיד ⇒ בדיוק extract_paid_amount. חוב מעורב: הלקוח ציין מטבע אחד מבין מטבעות החוב שאינו שקל
    («שילמתי 300 דולר» על 1,200 ₪ + $500) ⇒ נבדק מול אותו מטבע ⇒ ($300). אחרת — שקל, כמו קודם (ביט-זהה)."""
    debt = tuple(dict.fromkeys(c if c in _PAID_CUR_RX else "ILS" for c in currencies)) or ("ILS",)
    if len(debt) == 1:
        v = extract_paid_amount(t, debt[0])
        if v is None and _s(_PAID_CUR_RX[debt[0]], t) and any(
                _s(rx, t) for c, rx in _PAID_CUR_RX.items() if c != debt[0]):
            # מבקר 342 CCC: חוב חד-מטבעי, שני מטבעות בהודעה — «שילמתי 300 דולר ו-500 שקל» על 1,200 ₪ ⇒ 500 ₪
            # (היה: אין סכום ⇒ «שילם/ה 1,200 ₪»). רק הסכום שבמטבע החוב, אחרי ו׳/and/+; הזר לא מומר.
            v = _paid_conj_amount(t, debt[0])
        return v, debt[0]
    said = {c for c in debt if _s(_PAID_CUR_RX[c], t)}
    if len(said) == 1 and "ILS" not in said:
        c = next(iter(said))
        return extract_paid_amount(t, c), c
    if len(said) > 1:
        # מבקר 341 AAA: «שילמתי 300 דולר ו-500 שקל» — שני מטבעות בהודעה ⇒ החלק השקלי קודם, אחרת המטבע הבא
        parts = extract_paid_parts(t, currencies)
        if parts:
            return parts[0]
    return extract_paid_amount(t, "ILS"), "ILS"


def extract_paid_foreign(t: str, currencies: tuple[str, ...]) -> tuple[int, str] | None:
    """מנהל 540: הלקוח טוען תשלום **רק** במטבע שאינו מטבע החוב («שילמתי 300 דולר» על 1,200 ₪) ⇒ (30000, "USD").
    היה: אין סכום ⇒ בעל העסק ראה «טוען/ת ששילם/ה 1,200 ₪» (הכול). לא ממירים — רק מסמנים לבעל העסק.
    מטבע החוב נאמר גם הוא ⇒ None (המסלולים של 341/342 מטפלים)."""
    debt = {c if c in _PAID_CUR_RX else "ILS" for c in currencies} or {"ILS"}
    said = [c for c, rx in _PAID_CUR_RX.items() if _s(rx, t)]
    if not said or any(c in debt for c in said) or len(said) != 1:
        return None
    v = extract_paid_amount(t, said[0])
    return (v, said[0]) if v else None


def extract_paid_foreign_parts(t: str, currencies: tuple[str, ...]) -> list[tuple[int, str]]:
    """מבקר 345 FFF: **כמה** מטבעות זרים בהודעה ואף אחד מהם אינו מטבע החוב («שילמתי 300 דולר ו-200 יורו» על ₪)
    ⇒ [(30000, "USD"), (20000, "EUR")]. היה: אין תג ⇒ «טוען/ת ששילם/ה 1,200 ₪» (הכול). לא ממירים.
    מטבע יחיד / מטבע החוב נאמר / אין אף סכום ⇒ [] (המסלולים של 540/341/342)."""
    debt = {c if c in _PAID_CUR_RX else "ILS" for c in currencies} or {"ILS"}
    said = sorted((c for c, rx in _PAID_CUR_RX.items() if _s(rx, t)), key=lambda c: c != "ILS")   # שקל קודם, כמו 341
    if len(said) < 2 or any(c in debt for c in said):
        return []
    out: list[tuple[int, str]] = []
    for c in said:
        v = extract_paid_amount(t, c)
        if v is None:
            v = _paid_conj_amount(t, c)
        if v:
            out.append((v, c))
    return out


# מבקר 341 AAA: סכום שני אחרי ו׳/and/+ — «שילמתי 300 דולר ו-500 שקל» / «I paid $300 and 500 nis». רק עם מטבע מפורש.
_PAID_CONJ_RX = _c(r"(?:(?<![\w])ו-?\s*|\band\s+|\+\s*|&\s*)((?:₪|\$|€)\s*|(?:nis|ils|usd|eur)\s+)?" + _PAID_NUM + _PAID_FRAC)


def extract_paid_parts(t: str, currencies: tuple[str, ...]) -> list[tuple[int, str]]:
    """מבקר 341 AAA: חוב מעורב + כמה מטבעות בהודעה ⇒ הסכום ששולם בכל מטבע של החוב שנאמר במפורש (שקל קודם).
    חוב במטבע יחיד, או מטבע אחד בהודעה ⇒ [] (המסלול הרגיל של extract_paid_in_debt)."""
    debt = tuple(dict.fromkeys(c if c in _PAID_CUR_RX else "ILS" for c in currencies))
    said = [c for c in sorted(debt, key=lambda c: c != "ILS") if _s(_PAID_CUR_RX[c], t)]
    if len(debt) < 2 or len(said) < 2:
        return []
    out: list[tuple[int, str]] = []
    for c in said:
        v = extract_paid_amount(t, c)
        if v is None:
            v = _paid_conj_amount(t, c)
        if v:
            out.append((v, c))
    return out


def _paid_conj_amount(t: str, c: str) -> int | None:
    """מבקר 341 AAA / 342 CCC: הסכום במטבע c שאחרי ו׳/and/+ («…300 דולר ו-500 שקל») — רק עם מטבע מפורש = c,
    בלי «נשאר/left» לפני ובלי מילת-דילוג אחרי. None ⇒ לא נמצא."""
    for m in _PAID_CONJ_RX.finditer(t):
        e = m.end(2) if m.group(3) is None else m.end(3)
        cm = _CUR_AFTER_RX.match(t, e)
        if _cur_at(t, m.start(2), e) != c or _PAID_AFTER_SKIP_RX.match(t[cm.end() if cm else e:][:20]):
            continue
        if _s(r"(?:נשאר|נותר|יתרה|left|remaining|still|owe)\w*\s*$", t[:m.start()]):
            continue
        whole = _paid_whole(m.group(2))
        if 0 < whole <= 10_000_000:
            return _k_scaled(t, e, whole * 100 + int((m.group(3) or "0").ljust(2, "0")))
    return None


# מנהל 717 (מבקר 468🟡 DDDDDDDDD): תשלום שדווח כסכום של מחוברים — «העברתי 600+600» / «שילמתי 600 ועוד 600» /
# «I paid 600 plus 600» — נקרא רק המחובר הראשון ⇒ «רשמנו שהעברתם חלק מהסכום (600 ₪)» ולבעלים «חלק (600 ₪) מתוך
# 1,200 ₪» — החצי השני נבלע. המחוברים שאחרי הסכום הראשון (+ / ועוד / פלוס / plus / and another) מסוכמים. לא מסוכם:
# מחובר במטבע אחר, עם מכפיל-אלפים, עם אפס מוביל / ספרות צמודות אחריו (טלפון, תאריך), או שאחריו מילת-דילוג
# («ועוד 600 אשלם מחר» / «+ 2 תשלומים» / «ועוד 600 נשאר» = לא שולם) — אז נשאר מה שנקרא עד שם, כמו קודם.
# גם לא: סכום ראשון בלי מטבע + מחובר עם מטבע מפורש על חוב לא-שקלי («600 + 100 דולר» — ה-600 כנראה שקלים), וסכום
# שבא אחרי מילת חלקיות / מילת סידור («שילמתי חצי, 600 + 600») — שם הקריאה נשארת כמו קודם.
_PAID_ADDEND_RX = _c(
    r"(?:\s*\+\s*|(?:\s+|(?<=\s))(?:ועוד(?:\s+פעם)?|פלוס|plus|and\s+another)\s+)(?:(?:₪|\$|€)\s*|(?:nis|ils|usd|eur)\s+)?"
    + _PAID_NUM + _PAID_FRAC + r"(?!\s*[-/:]?\d)")


# מנהל 842 (מבקר 628 YYYYYYYYYYYYYY): «שילמתי 600 ו-600» ⇒ היה partial 600, והלקוח קיבל «רשמנו שהעברתם חלק מהסכום»
# על תשלום מלא; «1200 ₪ ו-1200 ₪» / «1200 ואז עוד 1200» ⇒ 1,200 בלי אות. מחבר חלש («ו-», «וגם», «ואז», «and») נספר
# רק כשהמחובר ≥ 50 ואחריו סוף ההודעה / פיסוק / אמצעי תשלום / מועד בעבר / מחבר נוסף — «ו-600 נשאר», «ו-600 אשלם מחר»,
# «ו-2 צ'קים», «ו-600 בשבוע הבא» נשארים חלקי.
_PAID_AND_ADDEND_842_RX = _c(
    r"(?:\s+|(?<=\s))(?:ו(?:גמ|אז|אחר\s+ככ|שוב)(?:\s+עוד)?\s+|ו-?\s?(?=[\d₪])|and\s+(?:then\s+)?(?:also\s+)?)(?:₪\s*)?"
    + _PAID_NUM + _PAID_FRAC + r"(?!\s*[-/:]?\d)")
_PAID_AND_TAIL_842_RX = _c(
    r"\s*(?:$|[.,!?;)\n]|(?:ב-?\s*)?(?:ביט|פייבוקס|העברה|מזומנ|אשראי|כרטיס|צ.?ק|bit|paybox)(?![\w])"
    r"|(?:אתמול|היומ|שלשומ|הבוקר|yesterday|today|(?:by|via|in)\s+(?:bit|cash|card|check|cheque|transfer|bank))(?![\w])"
    r"|\s(?:ו(?:גמ|אז|אחר\s+כככ?|שוב|עוד)|ו-?\s?[\d₪]|and\s|פלוס|plus)|\+)")


# מנהל 843 (מבקר 629 ZZZZZZZZZZZZZZ): אגורות במילים — «שילמתי 1200 ו-50 אגורות» ⇒ היה 1,200 בלי אות (תשלום-יתר נעלם),
# «1199 ו-50 אגורות» ⇒ 1,199; «1200 ועוד 50 אגורות» / «1200 + 50 אגורות» ⇒ 1,250 ₪ (!); «2 אלף ו-50 אגורות» ⇒ 2,050 ₪;
# «שילמתי 50 אגורות» ⇒ 50 ₪. עכשיו: זנב אגורות (1–99, ספרות או מילים, חוב שקלי בלבד, סכום שלם לפניו, בלי מילת-דילוג
# אחריו) מתווסף כאגורות; מספר שאחריו «אגורות» לעולם לא נספר כשקלים.
_AGOROT_WORD = r"(?:אגורות|אגורה|אג(?:['׳]|(?![\w]))|agorot|agorah?)(?![\w])"
_AGOROT_AFTER_843_RX = _c(r"\s*" + _AGOROT_WORD)
_PAID_AGOROT_TAIL_843_RX = _c(
    r"(?:\s*\+\s*|(?:\s+|(?<=\s))(?:(?:ועוד|וגמ|פלוס|plus|and)\s+|ו-?\s?))"
    r"(?:(\d{1,3})(?![\d.,])|((?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)(?![\w])"
    r"|((?:" + _EN_NUMTOK + r")\b(?:(?:\s+and\s+|\s+|-)(?:" + _EN_NUMTOK + r")\b)*))\s*" + _AGOROT_WORD)


# מנהל 845 (מבקר 631 BBBBBBBBBBBBBBB): (א) «600 ו-50 אגורות ו-600» ⇒ היה partial 600.50 (הזנב סגר את הסיכום, וה-600 השני
# נעלם) — עכשיו הסיכום ממשיך אחרי זנב האגורות. (ב) «ו-150 אגורות» ⇒ 1.50 ₪ (עד 999 אגורות; היה נבלע). (ג) «1200 ו-0.50» /
# «1200 + 0.50» ⇒ 1,200.50 (מחובר שכולו אגורות עשרוניות; היה נבלע).
def _agorot_tail(t: str, pos: int, own: str) -> tuple[int, int]:
    """אגורות (1–999) שנאמרו במילים אחרי סכום שלם שנגמר ב-pos — «ו-50 אגורות». (אגורות, סוף הזנב); (0, pos) ⇒ אין."""
    if own != "ILS":
        return 0, pos
    cm = _CUR_AFTER_RX.match(t, pos)
    if cm and _cur_kind(cm) == "ILS":
        pos = cm.end()
    m = _PAID_AGOROT_TAIL_843_RX.match(t, pos)
    if not m or _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20]):
        return 0, pos
    try:
        if m.group(1):
            v: int | None = int(m.group(1))
        elif m.group(2):
            v = _words_value(_he_amount_tokens(m.group(2)))
        else:
            v = _words_value(_en_amount_tokens(m.group(3)))
    except (KeyError, ValueError):
        return 0, pos
    return (v, m.end()) if v and 1 <= v <= 999 else (0, pos)


def _paid_addends(t: str, end: int, own: str, first_cur: str | None, whole_base: bool = False) -> int:
    """סכום המחוברים (באגורות) שאחרי הסכום ששולם שנגמר ב-end. 0 ⇒ אין."""
    total, pos, agorot_done = 0, end, not whole_base
    while True:
        if not agorot_done and total % 100 == 0:   # מנהל 843: «1200 ו-50 אגורות» / «600 ו-600 ו-50 אגורות»
            ag, ag_end = _agorot_tail(t, pos, own)
            if ag:   # מנהל 845: ממשיכים לסכם אחרי הזנב («600 ו-50 אגורות ו-600»)
                total, pos, agorot_done = total + ag, ag_end, True
                continue
        cm = _CUR_AFTER_RX.match(t, pos)
        if cm and _cur_kind(cm) == own:
            pos = cm.end()
        m = _PAID_ADDEND_RX.match(t, pos)
        if not m:
            m = _PAID_AND_ADDEND_842_RX.match(t, pos)
            if m:
                cm2 = _CUR_AFTER_RX.match(t, m.end())
                tail_at = cm2.end() if cm2 and _cur_kind(cm2) == own else m.end()
                frac_only = m.group(1) == "0" and int(m.group(2) or "0") > 0   # מנהל 845: «ו-0.50»
                if (_paid_whole(m.group(1)) < 50 and not frac_only) or not _PAID_AND_TAIL_842_RX.match(t, tail_at):
                    m = None
        if not m:
            return total
        e = m.end()
        if _AGOROT_AFTER_843_RX.match(t, e):   # מנהל 843: «ועוד 50 אגורות» אינו 50 ₪
            return total
        cur = _cur_at(t, m.start(1), e)
        cm = _CUR_AFTER_RX.match(t, e)
        whole = _paid_whole(m.group(1))
        frac_only = m.group(1) == "0" and int(m.group(2) or "0") > 0 and not agorot_done and total % 100 == 0
        if frac_only:
            agorot_done = True
        if ((not frac_only and (m.group(1).startswith("0") or whole == 0)) or whole > 10_000_000
                or (cur is not None and cur != own)
                or (cur is not None and first_cur is None and own != "ILS")
                or _K_RX.match(t, e) or _PAID_AFTER_SKIP_RX.match(t[cm.end() if cm else e:][:20])):
            return total
        total += whole * 100 + int((m.group(2) or "0").ljust(2, "0"))
        pos = e


def _ci(pat: str, flags: int = 0) -> re.Pattern[str]:
    """כמו _c, עם re.I (טקסט מנורמל: אותיות סופיות ⇒ רגילות)."""
    return re.compile(pat.translate(_FINALS), flags | re.I)


# מבקר 546 (UUUUUUUUUUU): צורות שנקראו כמספר בודד — «אלף וחצי» ⇒ 1,000; «3 x 500» / «2 פעמים 300» ⇒ 3 / 2;
# «500 פעמיים» / «500 twice» ⇒ 500; «500 אתמול ו-300 היום» ⇒ 500. עכשיו: 1,500 / מכפלה / סכום.
_PAID_NUMTOK = r"(\d{1,3}(?:,\d{3})+|\d+)"
_PAID_MULT_RX = _ci(r"(?<![\d.,])" + _PAID_NUMTOK + r"\s*(?:x|×|\*|פעמים|times)\s*(?:של\s*|of\s*)?" + _PAID_NUMTOK
                           + r"(?![\d.,]*\d)(?!\s*(?:תשלומים|payments?|installments?))", re.I)
# מבקר 778: «שילמתי 2 תשלומים של 400» / «I paid 2 payments of 400» / «I made two payments of 300» ⇒ מכפלה (800 / 600)
_N_WORD_778 = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "שני": 2, "שתי": 2, "שלושה": 3, "שלוש": 3, "ארבעה": 4,
               "ארבע": 4, "חמישה": 5, "חמש": 5, "שישה": 6, "שש": 6}
_PAID_N_OF_X_778_RX = _ci(
    r"(?<![\d.,\w])(\d{1,2}|" + "|".join(_N_WORD_778) + r")\s+(?:separate\s+|equal\s+)?(?:תשלומימ|העברות|הפקדות|payments?|installments?"
    r"|transfers?|deposits?)(?:\s+(?:שווימ|נפרדימ))?\s+(?:של|על\s+סכ?ומ\s+של|of|for)\s+(?:₪\s*)?" + _PAID_NUMTOK
    + r"(?![\d.,]*\d)(?!\s*(?:בחודש(?!\s+(?:שעבר|הקודמ|האחרונ))|לחודש|a\s+month|per\s+month|monthly|each\s+month))", re.I)
_PAID_TWICE_RX = _ci(r"(?<![\d.,])" + _PAID_NUMTOK + r"\s*(?:₪|ש[\"״]?ח|שקל\w*|nis|ils)?\s+(?:פעמיים|twice)(?![\w])", re.I)
_PAID_TWICE_PRE_842_RX = _ci(r"(?<![\w])(?:פעמיים|twice)\s+(?:₪\s*)?" + _PAID_NUMTOK
                               + r"(?![\d.,]*\d)(?!\s*(?:%|אחוז|percent|תשלומים|ימים|יום|חודש|payments?|installments?|days?|months?|/|:))", re.I)
# מנהל 842 (מבקר 628): «שילמתי פעמיים» / «שילמתי בטעות פעמיים» / «שילמתי כפול» / «I paid twice» בלי סכום כפול מפורש
# ⇒ היה כרטיס זהה לתשלום רגיל, ובקשת ההחזר נבלעה. עכשיו: אות `overpaid_claim` לבעל העסק.
_PAID_DOUBLE_842_RX = _ci(
    # QA40-B5: גם «את כל הסכום / החוב» (כל) בין הפועל ל«פעמיים»
    r"(?<![\w])(?:שילמ\w*|שלמתי|העבר\w*|שולמ\w*|שולם)\s+(?:(?:לכם|לך|כבר|בטעות|בלי\s+כוונה|זה|את|כל|החשבונית|החוב|הכל|הכול|הסכום)\s+){0,4}"
    r"(?:פעמיים|כפול|שתי\s+פעמים|פעמים)(?![\w])"
    # QA40-B5: «I accidentally paid the whole thing / the full amount / everything twice»
    r"|\b(?:paid|payed|sent|transferred)\s+(?:(?:it|this|that|you|already|by|mistake|accidentally|mistakenly|the|bill|invoice|amount"
    r"|whole|entire|full|thing|everything|all|of|balance|total)\s+){0,5}"
    r"(?:twice|double|two\s+times|2\s+times)\b", re.I)
_PAID_THOUSAND_HALF_RX = _ci(r"(?<![\w\d])(?<!\d\s)(?:אלף|אלפ|a\s+thousand|one\s+thousand)\s+(?:וחצי|and\s+a\s+half)(?![\w])", re.I)
_PAID_K_HALF_RX = _ci(r"(?<![\d.,])([1-9]\d?)000\s+(?:וחצי|and\s+a\s+half)(?![\w])")
_PAID_WHEN = r"(?:אתמול|היום|שלשום|הבוקר|בשבוע\s+שעבר|בחודש\s+שעבר|yesterday|today|this\s+morning|last\s+week)"
_PAID_TWO_DAYS_RX = _ci(r"(?<![\d.,])" + _PAID_NUMTOK + r"\s*(?:₪|ש[\"״]?ח|שקל\w*)?\s+" + _PAID_WHEN
                               + r"\s+(?:ו-?|and\s+)\s*" + _PAID_NUMTOK + r"(?![\d.,]*\d)\s*(?:₪|ש[\"״]?ח|שקל\w*)?\s+"
                               + _PAID_WHEN + r"(?![\w])", re.I)

# מנהל 844 (מבקר 630 AAAAAAAAAAAAAAA ב׳): ימי שבוע בין הסכומים — «שילמתי 600 ביום ראשון ו-600 ביום שני» ⇒ היה partial 600
# והלקוח קיבל «רשמנו שהעברתם חלק מהסכום» על תשלום מלא. יום בשבוע דו-משמעי (עבר / עתיד), לכן לא מסוכם כשלפני הביטוי
# פועל עתידי / «נשאר», או כשאחריו «הבא / הקרוב / next / אשלם…» — שם הקריאה נשארת כמו קודם.
_PAID_DAYNAME = (r"(?:(?:ב-?\s?(?:יום\s+)?|יום\s+)(?:ראשון|שני|שלישי|רביעי|חמישי|שישי|שבת)"
                 r"|(?:on\s+)?(?:sun|mon|tues|wednes|thurs|fri|satur)day)")
_PAID_WHEN_844 = r"(?:" + _PAID_WHEN + r"|" + _PAID_DAYNAME + r")(?:\s+(?:שעבר|האחרון|בבוקר|בערב))?"
_PAID_TWO_DAYNAMES_844_RX = _ci(r"(?<![\d.,])" + _PAID_NUMTOK + r"\s*(?:₪|ש[\"״]?ח|שקל\w*)?\s+" + _PAID_WHEN_844
                                + r"\s+(?:ו-?|and\s+)\s*" + _PAID_NUMTOK + r"(?![\d.,]*\d)\s*(?:₪|ש[\"״]?ח|שקל\w*)?\s+"
                                + _PAID_WHEN_844 + r"(?![\w])", re.I)
_PAID_DAYNAMES_FUTURE_BEFORE_844_RX = _ci(
    r"(?:אשלמ|נשלמ|אעביר|נעביר|אשלח|נשלח|אסדר|מתכוונ\w*|מבטיח\w*|נשאר\w*|נותר\w*|יתרה|עוד|will|i'?ll|we'?ll|going\s+to|gonna|"
    r"remaining|left|owe)\W*(?:לכם\s+|לך\s+|you\s+)?$", re.I)
_PAID_DAYNAMES_FUTURE_AFTER_844_RX = _ci(
    r"\s*(?:הבא|הבאה|הקרוב|הקרובה|הזה\s+אשלמ|next|coming|אשלמ|נשלמ|אעביר|נעביר|אשלח|אסדר|i'?ll|we'?ll|will)(?![\w])", re.I)

# מנהל 846 (מבקר 632 CCCCCCCCCCCCCCC): 844 סיכם רק ימים / «אתמול-היום». חלוקה לפי אמצעי תשלום («600 בביט ו-600 בהעברה»),
# שעה («בבוקר … בערב»), תאריך («ב-1.12 … ב-1.1») או עבר יחסי («לפני שבוע … היום») נשארה partial 600 והלקוח קיבל
# «חלק מהסכום» על תשלום מלא. עכשיו: שני סכומים (≥ 10) שכל אחד מלווה במאפיין כזה מסוכמים — עם אותם שומרי עתיד של 844,
# ובנוסף «דחוי» (צ'ק דחוי אינו כסף שהתקבל).
_PAID_METHOD_846 = (r"(?:(?:ב-?\s?|דרכ\s+|by\s+|via\s+|in\s+|with\s+)?"
                    r"(?:ביט|bit|פיי\s?בוקס|paybox|פייפאל|paypal|העברה(?:\s+בנקאית)?|מזומנ|cash|צ['׳’]?ק|שיק|המחאה|check|cheque"
                    r"|אשראי|כרטיס(?:\s+אשראי)?|credit(?:\s+card)?|card|(?:bank\s+)?transfer|אפליקציה))")
_PAID_TOD_846 = (r"(?:בבוקר|בצהריימ|אחר\s+הצהריימ|אחה[\"״]צ|בערב|בלילה|in\s+the\s+(?:morning|afternoon|evening)|at\s+night)")
_PAID_DATE_846 = r"(?:(?:ב-?\s?|on\s+)\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?(?![\d./]))"
_PAID_AGO_846 = (r"(?:לפני\s+(?:שבועיימ|שבוע|יומיימ|חודשיימ|חודש|שעתיימ|שעה|כמה\s+ימימ|\d{1,2}\s+(?:ימימ|שבועות|חודשימ))"
                 r"|(?:a|an|one|two|three|a\s+few|\d{1,2})\s+(?:hours?|days?|weeks?|months?)\s+ago|last\s+month)")
_PAID_QUAL_846 = (r"(?:" + _PAID_WHEN_844 + r"|" + _PAID_METHOD_846 + r"|" + _PAID_TOD_846 + r"|" + _PAID_DATE_846
                  + r"|" + _PAID_AGO_846 + r")")
_PAID_QUALS_846 = _PAID_QUAL_846 + r"(?:\s+" + _PAID_QUAL_846 + r")?"
_PAID_TWO_QUALIFIED_846_RX = _ci(r"(?<![\d.,])" + _PAID_NUMTOK + r"\s*(?:₪|ש[\"״]?ח|שקל\w*)?\s+" + _PAID_QUALS_846
                                 + r"\s*,?\s+(?:ו-?|and\s+)\s*" + _PAID_NUMTOK + r"(?![\d.,]*\d)\s*(?:₪|ש[\"״]?ח|שקל\w*)?\s+"
                                 + _PAID_QUALS_846 + r"(?![\w])", re.I)
_PAID_POSTDATED_AFTER_846_RX = _ci(
    r"\s*,?\s*(?:דחוי\w*|מעותד\w*|post-?\s?dated|מחר|מחרתיימ|בשבוע\s+הבא|בחודש\s+הבא|שבוע\s+הבא|חודש\s+הבא|בקרוב|בהמשכ|אחר\s+ככ"
    r"|עוד\s+לא|עדיינ\s+לא|טרמ|נשאר\w*|נותר\w*|tomorrow|later|soon|not\s+yet|still|remaining|left|is\s+left)(?![\w])", re.I)


# מנהל 848 (מבקר 634 EEEEEEEEEEEEEEE): אמצעי תשלום שנכשל — «בצ'ק שחזר», «בכרטיס שנדחה», «בהעברה שעוד לא יצאה» —
# אינו כסף שהתקבל. 846 סיכם אותו לחוב מלא («600 בביט ו-600 בצ'ק שחזר» ⇒ 1,200 בלי תג), ותשלום יחיד כזה קיבל «תודה,
# עצרנו את התזכורות». עכשיו: החלק שנכשל לא מסוכם + תג paid_part_failed וכרטיס; תשלום יחיד שנכשל ⇒ כרטיס
# 💳 payment_failed (כמו «הכרטיס נדחה»), בלי תודה ובלי השהיה. הכישלון חייב לבוא מיד אחרי אמצעי התשלום.
PAID_PART_FAILED_TAG = "paid_part_failed"
PAID_PART_REPAID_TAG = "paid_part_repaid"   # מנהל 860: חלק חזר ושולם מחדש — אות לבעל העסק לאמת את התשלום החוזר
_PAID_FAIL_VERB_848 = (
    r"(?:(?:ש|ו|אבל\s+|אכ\s+|ו?אז\s+)?(?:הוא\s+|היא\s+|זה\s+)?(?:כבר\s+|שוב\s+|בסופ\s+)?"
    r"(?:חזר|חזרה|הוחזר|הוחזרה|נדחה|נדחתה|סורב|סורבה|נכשל|נכשלה|בוטל|בוטלה|נחסמ|נחסמה"
    r"|(?:עוד\s+|עדיינ\s+)?(?:לא|טרמ)\s+(?:כובד|כובדה|עבר|עברה|נפרע|נפרעה|יצא|יצאה|התקבל|התקבלה|ירד|ירדה|נקלט|נקלטה"
    r"|אושר|אושרה|בוצע|בוצעה|הצליח|הצליחה|נכנס|נכנסה)"
    # «…בהעברה ולא התקבל אישור / ולא ירד לי החוב» — לא התשלום הוא שלא עבר
    r"(?!\s+(?:לי\s+|לנו\s+|אצלי\s+|עדיינ\s+|עוד\s+)*(?:שומ\s+|אפ\s+)?ה?(?:אישור|קבלה|חשבונית|מייל|הודעה|אסמכתא|עדכונ|תשובה|מענה|כלומ"
    r"|חוב|יתרה|תזכורת|תזכורות|מסמכ|sms)))"
    r"|(?:(?:that|which|but\s+it|and\s+it)\s+)?(?:has\s+|was\s+|got\s+|is\s+)?(?:bounced|declined|rejected|refused|failed"
    r"|returned|cancell?ed|(?:did\s*n'?t|did\s+not|has\s*n'?t|has\s+not|not)\s+(?:go(?:ne)?\s+(?:through|out)|clear(?:ed)?|"
    r"been\s+sent|arrived?)))(?![\w])")
_PAID_FAILED_AFTER_848_RX = _ci(r"\s*,?\s*" + _PAID_FAIL_VERB_848)
_PAID_FAILED_METHOD_848_RX = _ci(r"(?<![\w])" + _PAID_METHOD_846 + r"\s*,?\s+" + _PAID_FAIL_VERB_848)
_PAID_AGAIN_AFTER_848_RX = _ci(r"(?<![\w])(?:ו|אז\s+|ש)?(?:שילמתי|שילמנו|העברתי|העברנו|שלחתי|שלחנו|הפקדתי|הפקדנו|סידרתי|"
                               r"i\s+(?:then\s+)?(?:paid|sent|transferred|wired)|paid\s+again)(?![\w])")
_PAID_AMOUNTS_848_RX = re.compile(r"(?<![\d.,/])" + _PAID_NUMTOK + r"(?![\d.,/]*\d)")


# מנהל 849 (מבקר 635 FFFFFFFFFFFFFFF): עודף שהוחזר — «שילמתי 1300 וקיבלתי עודף 100», «…והחזירו לי 100»,
# «…קיבלתי 100 בחזרה», «got 100 back in change» — לא נוכה, ותשלום נטו מדויק קיבל overpaid_claim וכרטיס «ייתכן תשלום-יתר».
# עכשיו: העודף מנוכה מהסכום שנאמר (תג change_deducted + הערה בכרטיס). עודף שעוד לא הוחזר («עוד לא קיבלתי עודף»,
# «מגיע לי עודף», «תחזירו לי 100») אינו מנוכה — שם אות תשלום-היתר נשאר.
CHANGE_DEDUCTED_TAG = "change_deducted"
_CHANGE_CUR_849 = r"(?:\s*(?:₪|ש[\"״]?ח|שקל\w*|nis|ils|shekels?))?"
_CHANGE_NEG_849 = (r"(?:(?<![\w])(?:לא|טרמ|בלי|אל|שלא|ולא|אבל\s+לא|מתי|האמ|למה|אמ)\s+(?:(?:עוד|עדיינ|כבר|אפ\s+פעמ|באמת)\s+)?"
                   r"|\b(?:not|never|no|did\s*n'?t|did\s+not|have\s*n'?t|has\s*n'?t|have\s+not|still\s+have\s*n'?t|without|if|when)\s+"
                   r"(?:(?:yet|ever|even|i|we|they)\s+)*)$")
_CHANGE_RETURNED_849_RX = _ci(
    r"(?<![\w])ו?(?:(?P<got>קיבלתי|קיבלנו|קבלתי|קבלנו|נתנו\s+לי|נתנו\s+לנו)|(?P<ret>החזירו|החזיר|החזירה|החזרתמ|החזרת|הוחזר|הוחזרו))"
    r"(?:\s+(?:לי|לנו|ממכמ|ממכ|מכמ|בחזרה|חזרה))*"
    r"(?:\s+(?P<pre>עודפ)(?:\s+של)?)?\s+" + _PAID_NUMTOK + r"(?![\d.,/]*\d)" + _CHANGE_CUR_849
    + r"(?:\s+(?P<post>עודפ|בחזרה|חזרה))?(?![\w])"
    r"|\b(?:i\s+|we\s+)?(?:got|received|was\s+given|were\s+given|they\s+gave\s+(?:me|us)|you\s+gave\s+(?:me|us)|was\s+refunded)\s+"
    r"(?:(?:back|my|our)\s+)?(?:(?P<epre>change\s+of|a\s+refund\s+of)\s+)?(?:₪|nis\s+|ils\s+)?" + _PAID_NUMTOK
    + r"(?![\d.,/]*\d)" + _CHANGE_CUR_849 + r"(?:\s+(?P<epost>back(?:\s+(?:in|as)\s+change)?|(?:in|as)\s+change|change))?(?![\w])", re.I)


# מנהל 850 (מבקר 636 · GGGGGGGGGGGGGGG): אחוז ושבר בטענת תשלום. «שילמתי 100%» נקרא 100 ₪ חלקי (הלקוח ששילם הכול
# קיבל «חלק מהסכום (100 ₪)»), «50%» ⇒ 50 ₪; «שילמתי שליש / רבע / 3/4» ⇒ בלי partial, כרטיס «שילם/ה 1,200 ₪».
# עכשיו: אחוז צמוד לפועל התשלום אינו סכום — 100% ⇒ טענת תשלום מלאה (בלי סכום); 1–99% ⇒ חלקי **בלי להמציא סכום ללקוח** (האומדן
# מופיע רק בכרטיס של בעל העסק); שבר ⇒ חלקי, כמו «חצי». אחוז שאינו צמוד לפועל («שילמתי 600 שזה 50%»,
# «שילמתי 1200, 100% בטוח») ואחוז של הנחה / ריבית / מע״מ — ללא שינוי. «ב-3/4», «3/4/26» (תאריך), «רבע שעה» — לא שבר.
PERCENT_CLAIM_TAG = "percent_claim"
_PAID_VERB_850 = (
    r"(?:(?<![\w])(?:שילמ\w*|העבר\w*|הפקד\w*|שלחת\w*|נתתי|מסרתי)|\b(?:paid|payed|transferred|wired|deposited|sent))"
    r"(?:\s+(?:לכמ|לכ|כבר|רק|בינתיימ|את|בערכ|אתמול|היומ|בביט|בהעברה|you|u|already|just|only|about|around|like|"
    r"today|yesterday))*\s+(?:כ-?\s*)?")
_PCT_WORDS_850 = {"עשרה": 10, "עשרימ": 20, "שלושימ": 30, "ארבעימ": 40, "חמישימ": 50, "שישימ": 60, "שבעימ": 70,
                  "שמונימ": 80, "תשעימ": 90, "מאה": 100, "אפס": 0}
_PAID_PCT_850_RX = _ci(
    _PAID_VERB_850 + r"(?P<pct>(?:(?P<n>\d{1,3}(?:[.,]\d{1,2})?)(?![\d.,/])\s*%|(?:(?P<n2>\d{1,3}(?:[.,]\d{1,2})?)(?![\d.,/])|(?P<w>"
    + "|".join(_PCT_WORDS_850) + r"))\s+(?:אחוזימ|אחוז|percent)(?![\w])))"
    r"(?P<q>\s*(?:הנחה|ריבית|מעמ|מע\"מ|עמלה|discount|off\b|interest|vat))?")
# מנהל 851 (מבקר 637 · HHHHHHHHHHHHHHH): שלושה קצוות של 850. (א) «שילמתי 50% הנחה» — האחוז לא מוסך (הוא של הנחה,
# לא של החוב) ולכן נקרא שוב 50 ₪ חלקי. עכשיו גם אחוז של הנחה / ריבית / מע״מ / עמלה ממוסך — הוא לא סכום בשקלים — ואינו
# חלק מהחוב (בלי percent_claim); הכרטיס מציין אותו. (ב) «שילמתי 0%» / «אפס אחוז» = לא שולם כלום ⇒ לא טענת תשלום:
# בלי «תודה… עצרנו את התזכורות» ובלי השהיה; כרטיס לבעל העסק. (ג) מעל 100% ⇒ overpaid_claim, בלי להמציא סכום.
PERCENT_OTHER_TAG = "percent_not_amount"
ZERO_PERCENT_TAG = "zero_percent_claim"
_PAID_FRACTION_850_RX = _ci(
    _PAID_VERB_850 + r"(?:(?:ה?(?:שליש|רבע)|שני\s+ה?שליש(?:ימ)?|שלוש(?:ה|ת)\s+ה?רבע(?:ימ|י)?)(?![\w])"
    r"(?!\s+(?:שעה|שנה|ל\d|לפני|hour))"
    r"|(?:1/3|2/3|1/4|3/4)(?![\d/.])"
    r"|(?:(?:a|one)\s+(?:third|quarter)|two\s+thirds|three\s+quarters)\b(?!\s+(?:of\s+an?\s+hour|ago|past|to\s+\d)))")


# מנהל 852 (מבקר 638 · IIIIIIIIIIIIIII): (א) אחוז עשרוני («שילמתי 99.9%», «100.5%») לא נתפס כאחוז ולכן נקרא כשקלים
# (99.90 ₪ חלקי). עכשיו הוא אחוז: 99.9% ⇒ חלקי בלי סכום ללקוח, 100.5% ⇒ overpaid_claim, 0.5% ⇒ חלקי (לא טענה מלאה).
# (ב) חלוקת אחוזים באותו משפט («שילמתי 50% בביט ו-50% במזומן», «60% ו-40%») מסתכמת: 100 ⇒ טענת תשלום מלאה, לא חלקי.
# לא מסכמים כשהמשך המשפט עתידי / שלילי / יתרה («…ו-50% אשלם מחר», «…ו-50% נשארו») או כשהאחוז השני של הנחה / ריבית.
PERCENT_SPLIT_TAG = "percent_split"
_PCT_MORE_852_RX = _ci(
    r"(?:\s+(?!אבל\b|אכ\b|but\b)[^\s.!?%\d]+){0,4}?(?:\s*[,+]\s*|\s+)(?:ועוד\s+|ו-?\s*|and\s+|plus\s+|\+\s*)?(?:עוד\s+|another\s+)?"
    r"(?P<n>\d{1,3}(?:[.,]\d{1,2})?)(?![\d.,/])(?:\s*%|\s+(?:אחוזימ|אחוז|percent)(?![\w]))"
    r"(?!\s*(?:הנחה|ריבית|מעמ|מע\"מ|עמלה|discount|off\b|interest|vat))")
_PCT_SPLIT_BLOCK_852_RX = _ci(
    r"(?<![\w])(?:אשלמ|נשלמ|אעביר|נעביר|אשלח|אתנ|ישולמ|יועבר|מחר|בהמשכ|בקרוב|אחר\s+ככ|בשבוע|בחודש|שבוע\s+הבא|חודש\s+הבא|"
    r"נשאר\w*|נותר\w*|חסר\w*|יתרה|היתרה|עוד\s+לא|עדיינ\s+לא|לא\s+שילמ\w*|לא\s+העבר\w*|חייב\w*)(?![\w])"
    r"|\b(?:will|i'll|we'll|tomorrow|later|next|soon|remain\w*|left|owe\w*|still|not\s+yet|unpaid|outstanding)\b")


def _pct_num_852(x) -> int | float:
    d = float(str(x).replace(",", "."))
    return int(d) if d == int(d) else round(d, 2)


def _percent_scan_852(t: str) -> tuple[int | float | None, bool, str, int]:
    """כמו _percent_claim_850, ובנוסף מספר האחוזים שסוכמו (חלוקה: «50% בביט ו-50% במזומן» ⇒ 100, 2 חלקים)."""
    n = t.translate(_FINALS)
    frac = bool(_PAID_FRACTION_850_RX.search(n))
    m = _PAID_PCT_850_RX.search(n)
    if not m:
        return None, frac, t, 0
    w = m.group("w")
    pct = _PCT_WORDS_850[w] if w else _pct_num_852(m.group("n") or m.group("n2"))
    a, b = m.span("pct")
    masked = t[:a] + " " * (b - a) + t[b:]
    # מנהל 851: אחוז של הנחה / ריבית / מע״מ ממוסך (אינו שקלים) אבל אינו חלק מהחוב ⇒ None
    if m.group("q"):
        return None, frac, masked, 0
    parts, pos, spans = [pct], m.end("pct"), []
    while True:
        more = _PCT_MORE_852_RX.match(n, pos)
        if not more:
            break
        parts.append(_pct_num_852(more.group("n")))
        spans.append((more.start("n"), more.end()))
        pos = more.end()
    if len(parts) > 1:
        stop = re.search(r"[.!?\n]", n[pos:])
        rest = n[m.end("pct"):pos + (stop.start() if stop else len(n) - pos)]
        if not _PCT_SPLIT_BLOCK_852_RX.search(rest):
            for x, y in spans:
                masked = masked[:x] + " " * (y - x) + masked[y:]
            return _pct_num_852(round(sum(parts), 2)), frac, masked, len(parts)
    return pct, frac, masked, 1


def _percent_claim_850(t: str) -> tuple[int | float | None, bool, str]:
    """(אחוז שנאמר צמוד לפועל התשלום או None, האם נאמר שבר, הטקסט כשהאחוז ממוסך — כדי שלא ייקרא כשקלים)."""
    return _percent_scan_852(t)[:3]


# מנהל 853 (מבקר 639 · JJJJJJJJJJJJJJJ): חלוקת שברים באותו משפט לא הסתכמה — «שילמתי חצי בביט וחצי במזומן», «חצי וחצי»,
# «שליש ושני שליש» ⇒ partial, והלקוח ששילם הכול קיבל «חלק מהסכום». גם ערבוב «50% ו-600» (על חוב 1,200 ₪).
# עכשיו: חלקים צמודים לפועל התשלום ומחוברים במפורש (ו / ועוד / עוד / + / and / plus) מסתכמים; **רק** סכום של בדיוק
# מלוא החוב הופך לטענת תשלום מלאה (תג fraction_split + הערה בכרטיס). פחות או יותר ממלוא החוב ⇒ ללא שינוי (חלקי).
# לא מסכמים כשהמשך המשפט עתידי / שלילי / יתרה / שאלה («חצי וחצי אשלם מחר», «חצי וחצי נשאר», «חצי וחצי?»).
FRACTION_SPLIT_TAG = "fraction_split"
_SHARE_853 = (
    r"(?:(?P<f23>שני\s+ה?שליש(?:ימ)?|two\s+thirds|2/3(?![\d/.]))|(?P<f34>שלוש(?:ה|ת)\s+ה?רבע(?:ימ|י)?|three\s+quarters|3/4(?![\d/.]))"
    r"|(?P<f12>(?:את\s+)?ה?חצי(?:\s+ה(?:שני|אחר|ראשונ))?|(?:את\s+ה)?מחצית|(?:(?:the\s+other|another|a|one)\s+)?half|1/2(?![\d/.]))"
    r"|(?P<f13>ה?שליש|(?:a|one)\s+third|1/3(?![\d/.]))|(?P<f14>ה?רבע|(?:a|one)\s+quarter|1/4(?![\d/.]))"
    r"|(?P<pc>\d{1,3}(?:[.,]\d{1,2})?)(?![\d.,/])(?:\s*%|\s+(?:אחוזימ|אחוז|percent)(?![\w]))"
    r"(?!\s*(?:הנחה|ריבית|מעמ|מע\"מ|עמלה|discount|off\b|interest|vat))"
    r"|(?P<amt>\d{1,3}(?:,\d{3})+|\d{2,7})(?![\d.,/%])(?!\s*(?:%|אחוז|percent|\$|€|דולר|יורו|usd|eur|dollar|euro))"
    r"(?:\s*(?:₪|ש\"ח|ש״ח|שח|שקל\w*|nis|ils|shekels?))?)"
    r"(?![\w])(?!\s+(?:שעה|שנה|שנימ|יומ|ימימ|חודש|חודשימ|שבוע|שבועות|hours?|years?|months?|weeks?|days?|ago))")
_SHARE_FIRST_853_RX = _ci(
    _PAID_VERB_850 + r"(?:(?:את\s+)?(?:הכל|הכול|כל\s+ה(?:סכומ|חוב|חשבונית|יתרה))\s*[,:\-–—]?\s*|(?:everything|it\s+all|in\s+full)\s*[,:\-–—]?\s*)?"
    + _SHARE_853)
_SHARE_MORE_853_RX = _ci(
    r"(?:\s+(?!אבל\b|אכ\b|but\b)[^\s.!?%\d]+){0,4}?(?:\s*[,+]\s*|\s+)"
    r"(?:ועוד\s+|עוד\s+|ו-?\s*|and\s+(?:then\s+)?|plus\s+|\+\s*)" + _SHARE_853)
_SHARE_BLOCK_853_RX = _ci(
    r"(?<![\w])(?:יגיע|יגיעו|יעבור|ייכנס|יכנס|אביא|נביא|אסדר|אסגור|אפקיד|בעתיד|אחרי|לאחר|כש\w+|עד\s+ה?\w+|בסופ\s+ה?חודש|"
    r"לא\s+\w+|בלי|רוצה|מוכנ\w*|אפשר|אוכל|נוכל|מתי|האמ|אמ)(?![\w])"
    r"|\b(?:after|when|once|until|by\s+(?:next|tomorrow|the|mon\w*|tue\w*|wed\w*|thu\w*|fri\w*|sat\w*|sun\w*)|can|could|would|want|if|not|no)\b|\?")
_UNFOLD_FINALS_853 = {"כ": "ך", "מ": "ם", "נ": "ן", "פ": "ף", "צ": "ץ"}
_UNFOLD_FINALS_853_RX = re.compile(r"(?<=[א-ת])[כמנפצ](?![\w'׳\"״])")
_SHARE_VALUE_853 = {"f12": (1, 2), "f13": (1, 3), "f23": (2, 3), "f14": (1, 4), "f34": (3, 4)}


def _share_value_853(m, total_agorot: int) -> Fraction | None:
    for k, (a, b) in _SHARE_VALUE_853.items():
        if m.group(k):
            return Fraction(a, b)
    if m.group("pc"):
        return Fraction(m.group("pc").replace(",", ".")) / 100
    if m.group("amt") and total_agorot:
        return Fraction(int(m.group("amt").replace(",", "")) * 100, total_agorot)
    return None


# מנהל 855 (מבקר 640 · KKKKKKKKKKKKKKK): (א) «שילמתי חצי וחצי ממנו חזר» — החלוקה הסתכמה למלוא החוב אף שהלקוח כתב שחלק
# חזר / נדחה / נכשל ⇒ «עצרנו את התזכורות». עכשיו: פועל כישלון באותו משפט ⇒ לא טענה מלאה; נשאר חלקי + תג
# paid_part_failed והערה בכרטיס. (ב) «שילמתי 50% ו-700» (1,300 על חוב 1,200) נשאר «חלק מהסכום». עכשיו: חלוקה שיש בה
# סכום בשקלים ומסתכמת **מעל** החוב ⇒ overpaid_claim עם הסכום המחושב. חלוקה של שברים בלבד מעל החוב («חצי וחצי וחצי»)
# נשארת חלקית כמו ב-853 — אין בה סכום שנאמר.
_SHARE_FAILED_855_RX = _ci(r"(?<![\w])(?:" + _PAID_FAIL_VERB_848 + r"|(?:ש|ו)?(?:חזרו|הוחזרו|נדחו|נכשלו|בוטלו|סורבו)(?![\w]))")


# מנהל 857 (מבקר 642 · MMMMMMMMMMMMMMM): «חזר» בחלוקת שברים — שלילה ותשלום חוזר. «שילמתי חצי וחצי ממנו לא חזר» /
# «חצי וחצי, לא חזר כלום» נחסמו כשלילה כללית ⇒ «חלק מהסכום» ללקוח שמדגיש ששום דבר לא חזר; «חצי וחצי חזר אבל העברתי
# שוב» ⇒ חלקי + paid_part_failed אף שהלקוח שילם מחדש. עכשיו: «לא חזר / לא נדחה / לא בוטל» (גם «שום דבר לא חזר»,
# «nothing bounced») אינו כישלון ואינו שלילה של התשלום; כישלון שמיד אחריו פועל תשלום בעבר («אבל העברתי שוב», «אחר כך
# שילמתי שוב», «אז שילמתי בביט») ⇒ שולם מחדש ⇒ החלוקה מלאה. במכוון לא: «עוד לא חזר» / «עדיין לא חזר», תשלום חוזר
# עם סכום / חלק («אבל העברתי שוב 300», «…רק חצי»), תשלום חוזר עתידי או שלול («אבל אעביר שוב», «אבל לא העברתי שוב»).
_FAIL_WORD_857 = (r"(?:חזר|חזרה|חזרו|הוחזר|הוחזרה|הוחזרו|נדחה|נדחתה|נדחו|סורב|סורבה|סורבו|נכשל|נכשלה|נכשלו|בוטל|בוטלה|בוטלו"
                  r"|נחסמ|נחסמה|נחסמו)")
_SHARE_NOT_FAILED_857_RX = _ci(
    r"(?<![\w])(?<!עוד\s)(?<!עדיינ\s)(?:(?:ו|ש)?(?:שומ\s+דבר|כלומ|אפ\s+(?:אחד|חלק|תשלומ))\s+)?(?:(?:ו|ש)?(?:ממנו|מהמ|מזה)\s+)?"
    r"(?:ו|ש)?לא\s+" + _FAIL_WORD_857 + r"(?:\s+(?:כלומ|שומ\s+דבר|בכלל|לי|לנו))*(?![\w])"
    r"|\b(?:nothing|none(?:\s+of\s+(?:it|them))?|neither(?:\s+of\s+them)?)\s+(?:has\s+|have\s+|was\s+|got\s+)?"
    r"(?:bounced|declined|rejected|refused|failed|returned)\b")
_SHARE_REPAID_857_RX = _ci(
    r"(?<![\w])(?:(?:ו|ש)?(?:ממנו|מהמ|מזה)\s+)?(?:ש|ו)?" + _FAIL_WORD_857 + r"(?![\w])\s*,?\s*"
    r"(?:(?:אבל|אז|ואז|לכנ|ולכנ|אחר\s+ככ|ואחר\s+ככ|אחרי\s+זה|ואחרי\s+זה|מיד|כבר)\s+)*ו?"
    r"(?:שילמתי|שילמנו|העברתי|העברנו|שלחתי|שלחנו|הפקדתי|הפקדנו|סידרתי)(?![\w])"
    r"(?:\s+(?:שוב|מחדש|עוד\s+פעמ|אותו|אותה|את\s+זה|ב[א-ת]+))*"
    r"|\b(?:(?:that|which|it|and\s+it|but\s+it)\s+)?(?:bounced|was\s+declined|got\s+declined|was\s+rejected|failed|was\s+returned)\s*,?\s*"
    r"(?:(?:but|so|then|and)\s+)*(?:i\s+|we\s+)?(?:re-?paid|re-?sent|(?:paid|sent|transferred|wired)(?:\s+it)?\s+again)\b")
_SHARE_REPAID_RESIDUE_857_RX = _ci(
    r"\d|(?<![\w])(?:רק|חלק|חצי|מחצית|שליש|רבע|קצת|חלקי\w*)(?![\w])|\b(?:only|part|partial\w*|half|third|quarter|some)\b")


def _share_unfail_857(clause: str, share_len: int) -> tuple[str, bool]:
    """(הפסוקית כש«לא חזר» ו«חזר אבל שילמתי שוב» ממוסכים, האם נכתב שהחלק שחזר שולם מחדש). הפסוקית אחרי קיפול סופיות;
    share_len — אורך החלוקה עצמה בתחילת הפסוקית (המספרים שבה אינם «סכום של התשלום החוזר»)."""
    tail = _SHARE_NOT_FAILED_857_RX.sub(lambda x: " " * len(x.group()), clause[share_len:])
    m = _SHARE_REPAID_857_RX.search(tail)
    repaid = False
    if m:
        rest = tail[:m.start()] + " " * (m.end() - m.start()) + tail[m.end():]
        if not _SHARE_REPAID_RESIDUE_857_RX.search(rest):
            repaid, tail = True, rest
    return clause[:share_len] + tail, repaid


def _share_scan_860(t: str, total_agorot: int = 0) -> tuple[str, str, str, int, bool]:
    """כמו _share_scan_855 + האם נכתב שחלק מהחלוקה חזר ושולם מחדש (מנהל 860).
    (סוג, ציטוט החלוקה, הטקסט כשהחלקים ממוסכים, סכום באגורות). סוג: 'full' — החלקים מסתכמים בדיוק למלוא החוב;
    'failed' — מסתכמים למלוא החוב אבל נכתב שחלק חזר / נכשל; 'over' — יש סכום בשקלים והחלקים מעל החוב; '' — אין חלוקה.
    חלוקה שכולה אחוזים נשארת אצל _percent_scan_852; סכום בשקלים נספר רק כחלק שאינו הראשון ורק כשהחוב ידוע."""
    none = ("", "", t, 0, False)
    n = t.translate(_FINALS)
    m = _SHARE_FIRST_853_RX.search(n)
    if not m or m.group("amt"):
        return none
    ms = [m]
    while True:
        more = _SHARE_MORE_853_RX.match(n, ms[-1].end())
        if not more:
            break
        ms.append(more)
    if len(ms) < 2 or all(x.group("pc") for x in ms):
        return none
    vals = [_share_value_853(x, total_agorot) for x in ms]
    if None in vals:
        return none
    over = sum(vals) > 1 and any(x.group("amt") for x in ms)
    if sum(vals) != 1 and not over:
        return none
    start = min(m.start(k) for k in ("f12", "f13", "f23", "f14", "f34", "pc") if m.group(k))
    end = ms[-1].end()
    stop = re.search(r"[.!\n]", n[end:])
    clause_end = end + (stop.start() if stop else len(n) - end)
    # מנהל 857: «לא חזר» אינו כישלון ואינו שלילה של התשלום; «חזר אבל העברתי שוב» = שולם מחדש
    clause, _repaid_857 = _share_unfail_857(n[start:clause_end], end - start)
    failed = bool(_SHARE_FAILED_855_RX.search(clause))
    if _SHARE_BLOCK_853_RX.search(clause) or _PCT_SPLIT_BLOCK_852_RX.search(clause):
        return none
    # הטקסט מגיע לכאן אחרי קיפול אותיות סופיות («במזומנ») ⇒ מחזירים אותן לציטוט שבכרטיס
    quote = _clip(_UNFOLD_FINALS_853_RX.sub(lambda x: _UNFOLD_FINALS_853[x.group()], " ".join(t[start:clause_end].split())), 60)
    if failed:
        return ("" if over else "failed"), quote, t, 0, False
    masked = t[:start] + " " * (end - start) + t[end:]
    if over:
        return "over", quote, masked, int(round(sum(vals) * total_agorot)), _repaid_857
    return "full", quote, masked, total_agorot, _repaid_857


def _share_scan_855(t: str, total_agorot: int = 0) -> tuple[str, str, str, int]:
    """(סוג, ציטוט החלוקה, הטקסט כשהחלקים ממוסכים, סכום באגורות) — ראו _share_scan_860."""
    return _share_scan_860(t, total_agorot)[:4]


def _fraction_split_853(t: str, total_agorot: int = 0) -> tuple[str, str]:
    """(ציטוט החלוקה, הטקסט כשהחלקים ממוסכים) כשחלקים צמודים לפועל התשלום מסתכמים בדיוק למלוא החוב; אחרת ('', t)."""
    kind, quote, masked, _ = _share_scan_855(t, total_agorot)
    return (quote, masked) if kind == "full" else ("", t)


# מנהל 856 (מבקר 641 LLLLLLLLLLLLLLL): ספירת תשלומים אינה סכום. «שילמתי 2 מתוך 3 תשלומים» נקרא כ-2 ₪ («חלק מהסכום
# (2 ₪)»), ו«שילמתי את התשלום הראשון» / «תשלום אחד» (בלי הסדר רשום) נספר כטענת תשלום מלאה ⇒ «עצרנו את התזכורות».
# עכשיו: «N מתוך M (תשלומים)» ⇒ המספרים ממוסכים מקריאת הסכום, N<M ⇒ חלקי; תשלום לפי סדר (ראשון…שישי, first…fourth)
# או «תשלום אחד» ⇒ חלקי. במכוון לא: «בתשלום אחד» / «in one payment» (אופן תשלום), «התשלום האחרון», «כל התשלומים»,
# «שני תשלומים» בלי «מתוך», וסכום שנאמר ומכסה את החוב («תשלום אחד של 1200»).
INSTALLMENT_COUNT_TAG = "installment_count_claim"
_CNT_N_856 = {"אחד": 1, "אחת": 1, "שניימ": 2, "שני": 2, "שתיימ": 2, "שתי": 2, "שלושה": 3, "שלוש": 3, "ארבעה": 4, "ארבע": 4,
              "חמישה": 5, "חמש": 5, "שישה": 6, "שש": 6, "שבעה": 7, "שבע": 7, "שמונה": 8, "תשעה": 9, "תשע": 9,
              "עשרה": 10, "עשר": 10, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
              "eight": 8, "nine": 9, "ten": 10, "twelve": 12}
_CNT_856 = r"(\d{1,2}|" + "|".join(sorted(_CNT_N_856, key=len, reverse=True)) + r")"
_CNT_NOUN_856 = r"(?:ה?תשלומימ|payments|installments|instalments)"
_CNT_OF_856 = r"(?:מתוכ|out\s+of|of)\s+(?:ה-?\s*|the\s+|my\s+)?"
_CNT_OF_M_856_RX = _ci(
    r"(?<![\w.,₪$€])(?:(?P<pre>ה?תשלומ|payment|installment|instalment)\s+(?:מס(?:פר)?'?\s*|number\s+|#\s*)?)?"
    + _CNT_856.replace("(", "(?P<a>", 1) + r"(?![\d.,]*\d)(?!\s*(?:₪|\$|€|ש\"ח|ש״ח|שח|שקל|nis|ils))\s+(?P<mid>" + _CNT_NOUN_856 + r"\s+)?" + _CNT_OF_856
    + _CNT_856.replace("(", "(?P<b>", 1) + r"(?![\d.,]*\d)(?![\w])(?!\s*(?:₪|\$|€|ש\"ח|ש״ח|שח|שקל|nis|ils))(?P<post>\s+" + _CNT_NOUN_856 + r")?", re.I)
_CNT_ORD_856_RX = _ci(
    r"(?<![\w])ה?תשלומ\s+ה?(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי)(?![\w])(?:\s+מתוכ\s+ה?-?\s*" + _CNT_856 + r"(?![\w]))?"
    r"|\b(?<!in\s)(?:first|second|third|fourth|1st|2nd|3rd|4th)\s+(?:payment|installment|instalment)\b", re.I)
_CNT_ONE_856_RX = _ci(
    r"(?<![\w])תשלומ\s+(?:אחד|1)(?![\w\d])(?!\s*(?:₪|ש\"ח|ש״ח|שח|שקל))|(?<![\w])אחד\s+(?:מה|מתוכ\s+ה|ה)תשלומימ(?![\w])"
    r"|\b(?<!in\s)(?<!in\sjust\s)(?:one|1|a\s+single)\s+(?:payment|installment|instalment)\b(?!\s+of\s+[₪$€\d])"
    r"|\bone\s+of\s+(?:the|my)\s+(?:payments|installments|instalments)\b", re.I)


# מנהל 858 (מבקר 643 NNNNNNNNNNNNNNN א+ב): «שילמתי את 3 התשלומים» ⇒ 3 ₪ («חלק מהסכום (3 ₪)»). מספר מיודע של תשלומים
# («את 3 התשלומים», «את כל 3 התשלומים», «all 3 payments», «the three installments») = כל התשלומים ⇒ הספרה ממוסכת
# מקריאת הסכום, טענה מלאה. «התשלום השלישי והאחרון» / «השלישי מתוך שלושה» = התשלום האחרון ⇒ מלאה (כמו «התשלום האחרון»).
_CNT_ALL_858_RX = _ci(
    r"(?<![\w.,₪$€])(?:ה-?\s*)?" + _CNT_856.replace("(", "(?P<n>", 1) + r"(?![\d.,]*\d)\s+התשלומימ(?![\w])"
    r"|\b(?:all|the|all\s+the|all\s+of\s+the|my|all\s+my)\s+" + _CNT_856.replace("(", "(?P<en>", 1)
    + r"(?![\d.,]*\d)\s+(?:payments|installments|instalments)\b", re.I)
_CNT_ORD_N_858 = {"ראשונ": 1, "שני": 2, "שלישי": 3, "רביעי": 4, "חמישי": 5, "שישי": 6}
_CNT_ORD_LAST_858_RX = _ci(r"\s*(?:,\s*)?(?:ו?האחרונ(?![\w])|שהוא\s+(?:גמ\s+)?האחרונ(?![\w])|(?:and|&)\s+(?:the\s+)?(?:final|last)\b)", re.I)
_CNT_ORD_EN_LAST_858_RX = _ci(r"\b(?:first|second|third|fourth|1st|2nd|3rd|4th)\s+(?:and|&)\s+(?:the\s+)?(?:final|last)\s+"
                              r"(?:payment|installment|instalment)\b", re.I)


# מנהל 956 (מבקר 777 RRRRRRRRRRRRRRRRRRRR): «שילמתי עד עכשיו 3 תשלומים» / «שילמתי כבר 2 תשלומים» נקראו כטענת תשלום מלאה
# («טוען/ת ששילם/ה 1,200 ₪» + «עצרנו את התזכורות»), ו-«I made 3 payments so far» / «I've made 2 payments» לא זוהו.
# מספר לא-מיודע של תשלומים צמוד לסמן התקדמות («עד עכשיו / עד היום / עד כה / כבר / בינתיים», «so far / already»)
# או אחרי «made» ⇒ ספירת תשלומים, חלקי. במכוון לא: «שילמתי 2 תשלומים» בלי סמן (856), «ב-2 תשלומים» (אופן תשלום),
# «את 3 התשלומים» (858 — כולם), ו-N תשלומים של סכום ש-N פעמים הוא מכסה את החוב («כבר 2 תשלומים של 600»).
_CNT_PROG_HE_956 = r"(?:עד\s+(?:עכשיו|היומ|כה)|כבר|בינתיימ)"
_CNT_SOFAR_956_RX = _ci(
    r"(?<![\w])" + _CNT_PROG_HE_956 + r"\s+(?:רק\s+)?" + _CNT_856.replace("(", "(?P<h1>", 1) + r"(?![\d.,]*\d)\s+תשלומימ(?![\w])"
    r"|(?<![\w.,₪$€])(?<!ב)(?<!ב-)" + _CNT_856.replace("(", "(?P<h2>", 1) + r"(?![\d.,]*\d)\s+תשלומימ\s+" + _CNT_PROG_HE_956 + r"(?![\w])"
    r"|\bmade\s+(?:(?:already|only|just)\s+)?" + _CNT_856.replace("(", "(?P<e1>", 1)
    + r"(?![\d.,]*\d)\s+(?:payments|installments|instalments)\b"
    r"|\b(?:paid|payed|sent|transferred)\s+(?:(?:you|u)\s+)?(?:(?:only|just)\s+)?" + _CNT_856.replace("(", "(?P<e2>", 1)
    + r"(?![\d.,]*\d)\s+(?:payments|installments|instalments)\s+(?:so\s+far|already|until\s+now|to\s+date)\b"
    r"|\balready\s+(?:paid|payed|sent|transferred)\s+(?:(?:you|u)\s+)?" + _CNT_856.replace("(", "(?P<e3>", 1)
    + r"(?![\d.,]*\d)\s+(?:payments|installments|instalments)\b", re.I)
_CNT_EACH_956_RX = _ci(r"\s+(?:של|בסכ\s+של|of)\s+(?:[₪$€]\s*)?(?P<x>\d[\d,]*(?:\.\d+)?)", re.I)


def _installment_count_856(t: str, total_agorot: int = 0) -> tuple[str, str, str]:
    """(סוג, ההודעה עם הספירה ממוסכת, ציטוט). סוג: 'some' = חלק מהתשלומים, 'all' = N מתוך N, '' = אין ספירה."""
    n = t.translate(_FINALS)
    if len(n) != len(t):
        return "", t, ""

    def num(w: str) -> int:
        return int(w) if w.isdigit() else _CNT_N_856.get(w.lower(), 0)

    def cut(m: re.Match[str]) -> tuple[str, str]:
        # ממסכים רק את הספרות שבספירה (לא את המילים) — כדי שסכום שנאמר אחריה («…, 400») ימשיך להיקרא כרגיל
        span = re.sub(r"\d", " ", t[m.start():m.end()])
        quote = _UNFOLD_FINALS_853_RX.sub(lambda x: _UNFOLD_FINALS_853[x.group()], " ".join(t[m.start():m.end()].split()))
        return t[:m.start()] + span + t[m.end():], _clip(quote, 60)

    for m in _CNT_OF_M_856_RX.finditer(n):
        a, b = num(m.group("a")), num(m.group("b"))
        noun = bool(m.group("pre") or m.group("mid") or m.group("post"))
        # בלי המילה «תשלומים»: רק ספרות קטנות שאינן יכולות להיות סכום-מתוך-החוב («שילמתי 2 מתוך 3»)
        bare = (m.group("a").isdigit() and m.group("b").isdigit() and b <= 12 and (not total_agorot or total_agorot > b * 100))
        if not a or not b or a > b or b > 36 or not (noun or bare):
            continue
        masked, quote = cut(m)
        return ("all" if a == b and not m.group("pre") else "some"), masked, quote
    # מנהל 858: מספר מיודע של תשלומים («את 3 התשלומים», «all 3 payments») = כולם; הספרה אינה סכום
    m = _CNT_ALL_858_RX.search(n)
    if m and 2 <= num(m.group("n") or m.group("en")) <= 36:
        masked, quote = cut(m)
        # «את 2 התשלומים הראשונים» — רק חלק מהתשלומים
        return ("some" if re.match(r"\s+הראשונימ(?![\w])", n[m.end():]) else "all"), masked, quote
    # מנהל 956: «עד עכשיו / כבר N תשלומים», «made N payments (so far)» — ספירה, לא תשלום מלא
    m = _CNT_SOFAR_956_RX.search(n)
    if m and 2 <= num(next(g for g in m.group("h1", "h2", "e1", "e2", "e3") if g)) <= 36:
        k = num(next(g for g in m.group("h1", "h2", "e1", "e2", "e3") if g))
        each = _CNT_EACH_956_RX.match(n, m.end())
        try:
            covers = bool(each and total_agorot and k * float(each.group("x").replace(",", "")) * 100 >= total_agorot)
        except ValueError:
            covers = False
        if not covers:
            masked, quote = cut(m)
            return "some", masked, quote
    if _CNT_ORD_EN_LAST_858_RX.search(n):
        return "", t, ""
    m = _CNT_ORD_856_RX.search(n) or _CNT_ONE_856_RX.search(n)
    if m and m.re is _CNT_ORD_856_RX:
        # מנהל 858: «התשלום השלישי והאחרון» / «השלישי מתוך שלושה» — התשלום האחרון ⇒ לא חלקי
        o = re.search(r"ראשונ|שלישי|רביעי|חמישי|שישי|שני", m.group())
        of = re.search(r"מתוכ\s+ה?-?\s*(\S+)$", m.group())
        if _CNT_ORD_LAST_858_RX.match(n, m.end()) or (o and of and _CNT_ORD_N_858[o.group()] == num(of.group(1))):
            return "", t, ""
    if not m or re.search(r"(?:^|[\s,.])(?:ב|in\s+|in\s+just\s+)$", n[:m.start()], re.I):
        return "", t, ""
    masked, quote = cut(m)
    # סכום שנאמר ומכסה את החוב («תשלום אחד של 1200») ⇒ לא חלקי; סכום קטן יותר ממילא חלקי לפי הסכום
    for x in re.finditer(r"(?<![\d.,])\d[\d,]*(?:\.\d+)?", masked):
        try:
            if total_agorot and float(x.group().replace(",", "")) * 100 >= total_agorot:
                return "", t, ""
        except ValueError:
            pass
    return "some", masked, quote


# מנהל 854 (שארית 851 / 852): «שילמתי 0» / «שילמתי אפס» / «שילמתי כלום» / «paid nothing» (בלי אחוז) נשארו טענת תשלום
# מלאה — הלקוח שכתב שלא שילם דבר קיבל «תודה… עצרנו את התזכורות» + השהיה. עכשיו, כמו 0%: לא טענת תשלום, בלי תשובה
# ובלי השהיה; כרטיס לבעל העסק (zero_amount_claim). רק כשהאפס צמוד לפועל התשלום ואחריו סוף / פיסוק / מילת המשך מוכרת
# («מתוך 1200», «אבל…», «כי…», «עד עכשיו») — «0 עמלה», «0 ריבית», «ב-0 תשלומים», «0 ו-1200», 0% וטלפון — ללא שינוי;
# וגם לא כשבהמשך ההודעה יש פועל תשלום נוסף («שילמתי 0. סתם, שילמתי 1200»).
ZERO_AMOUNT_TAG = "zero_amount_claim"
_ZERO_CUR_854 = r"(?:₪|\$|€|ש\"ח|ש״ח|שח|שקלימ|שקל|דולרימ|דולר|יורו|nis|ils|shekels?|dollars?|euros?)"
_PAID_ZERO_854_RX = _ci(
    _PAID_VERB_850 + r"(?:(?:עד\s+(?:עכשיו|היומ|כה)|so\s+far)\s+)?"
    r"(?P<z>(?:[₪$€]\s*)?0+(?:[.,]0{1,2})?(?![\d/%])(?![.,]\d)|(?:אפס|כלומ|שומ\s+דבר|zero|nothing)(?![\w]))"
    r"(?:\s*" + _ZERO_CUR_854 + r")?(?![\w\"״%])"
    r"(?=\s*(?:$|[.,!?;:…)]|[-–—]\s"
    r"|(?:מתוכ|אבל|אכ|כי|עדיינ|בינתיימ|עד\s+(?:עכשיו|היומ|כה)|בכלל|לכמ|לכ|but|out\s+of|so\s+far|because|yet|at\s+all"
    r"|to\s+you)(?![\w])|מ-?\s*\d|מה(?:חוב|סכומ|חשבונ)))")
_PAID_VERB_ONLY_854_RX = _ci(r"(?:(?<![\w])(?:שילמ\w*|העבר\w*|הפקד\w*|שלחת\w*|נתתי|מסרתי)|\b(?:paid|payed|transferred|wired|"
                             r"deposited|sent))(?![\w])")


def _zero_amount_854(t: str) -> bool:
    """«שילמתי 0» / «אפס» / «כלום» / «paid nothing» צמוד לפועל התשלום (לא אחוז, לא «0 עמלה»), בלי פועל תשלום נוסף אחריו."""
    n = t.translate(_FINALS)
    m = _PAID_ZERO_854_RX.search(n)
    return bool(m) and not _PAID_VERB_ONLY_854_RX.search(n, m.end())


def _percent_other_851(t: str) -> str:
    """«50% הנחה» כשאחוז של הנחה / ריבית / מע״מ / עמלה צמוד לפועל התשלום (לציון בכרטיס); אחרת ''."""
    m = _PAID_PCT_850_RX.search(t.translate(_FINALS))
    return " ".join(t[m.start("pct"):m.end("q")].split()) if m and m.group("q") else ""


# מנהל 888 (מבקר 669 · NNNNNNNNNNNNNNNN): «שילמתי 1200 פחות 10% הנחה שסיכמנו» / «שילמתי עם ההנחה שהבטחתם» /
# «I paid 1200 minus the 10% discount we agreed» ⇒ כרטיס «טוען/ת ששילם/ה 1,200 ₪» — בפועל הועבר פחות, והלקוח טוען
# להנחה שבעל העסק אולי לא נתן. רשימה סגורה: הנחה שהלקוח **החיל על התשלום** (מילת יחס לפני «הנחה», או «ההנחה ש־
# סיכמנו / הבטחתם / נתתם…»). לא: שלילה («בלי הנחה», «לא קיבלתי הנחה»), בקשה / שאלה («אפשר הנחה?»), «תודה על ההנחה».
DISCOUNT_CLAIM_TAG = "discount_claim"
_DISC_NEG_888_RX = re.compile(
    r"(?<![\w])(?:בלי|ללא|אינ|לא\s+(?:קיבלתי|קיבלנו|נתתמ|היתה|הייתה|היה|כולל)|שומ)\s+(?:שומ\s+|אפ\s+|את\s+)?(?:ה)?הנחה"
    r"|\b(?:without|no|not|never|didn'?t\s+get|did\s+not\s+get)\s+(?:(?:a|an|any|the|my|our)\s+)?discount\b", re.I)
_DISC_CLAIM_888_RX = re.compile(
    r"(?<![\w])(?:עמ|אחרי|לאחר|פחות|בניכוי|מינוס|כולל|לפי|בגלל)\s+(?:ה)?(?:\d{1,3}(?:\.\d+)?\s*%\s*|\d{1,3}\s+אחוז(?:ימ)?\s+)?"
    r"(?:של\s+)?(?:ה)?הנחה(?![\w])"
    r"|(?<![\w])ההנחה\s+ש(?:סיכמנו|סוכמה|סוכמ|הבטחת|הבטחתמ|הבטחתנ|הובטחה|נתת|נתתמ|קיבלתי|קיבלנו|דיברנו|אמרת|אמרתמ|אישרת|אישרתמ)"
    r"|\b(?:with|minus|less|after|net\s+of|including)\s+(?:(?:the|a|an|my|our|your)\s+)?(?:\d{1,3}(?:\.\d+)?\s*%\s*)?"
    r"(?:agreed\s+|promised\s+)?discount\b(?!\s+bank)"     # «with Discount Bank» = שם הבנק, לא הנחה
    r"|\bthe\s+discount\s+(?:we\s+agreed|you\s+(?:promised|gave|offered|approved)|(?:that\s+)?was\s+(?:agreed|promised))",
    re.I)
_DISC_PCT_888_RX = re.compile(r"(\d{1,3})\s*(?:%|אחוז(?:ימ)?)")


def _discount_claimed_888(t: str) -> tuple[bool, int | None]:
    """(הלקוח כתב ששילם בניכוי הנחה, אחוז ההנחה אם נאמר אחד בלבד בטווח 1–99)."""
    n = t.translate(_FINALS)
    if "?" in n or _DISC_NEG_888_RX.search(n) or not _DISC_CLAIM_888_RX.search(n):
        return False, None
    pcts = {int(x) for x in _DISC_PCT_888_RX.findall(n)}
    pct = next(iter(pcts)) if len(pcts) == 1 else None
    return True, pct if pct is not None and 0 < pct < 100 else None


# מנהל 890 (מבקר 671 · PPPPPPPPPPPPPPPP, שארית 888): המקרה ההפוך — הלקוח שילם את **מלוא** הסכום ותובע הנחה שלטענתו
# הובטחה ולא נוכתה (= החזר / זיכוי): «שילמתי 1200 אבל שכחתם את ההנחה» / «…בלי ההנחה שהבטחתם, תחזירו לי 120» /
# «…ולא קיבלתי את ההנחה שהבטחתם» / «I paid 1200 but you forgot my discount». לפני התיקון: «ששילם/ה 1,200 ₪» בלי זכר
# לדרישה, או ⚠️ «ייתכן שהועבר פחות» (הפוך — «ולא» עקף את השלילה של 888). רשימה סגורה, רק הנחה **מיודעת** («ההנחה»,
# my / the discount): «בלי הנחה» / «לא קיבלתי הנחה» / without a discount = תיאור ניטרלי, נשאר טענת תשלום רגילה.
DISCOUNT_MISSING_TAG = "discount_missing_claim"
_DISC_REL_890 = (r"ש(?:סיכמנו|סוכמה|סוכמ|הבטחת|הבטחתמ|הבטחתנ|הובטחה|דיברנו|אמרת|אמרתמ|אישרת|אישרתמ|מגיעה|הגיעה)")
_DISC_MISSING_890_RX = re.compile(
    r"(?<![\w])ו?(?:שכחת|שכחתמ|שכחתנ|שכחו)\s+(?:לי\s+|לנו\s+)?(?:את\s+ההנחה|להוריד\s+(?:לי\s+|לנו\s+)?את\s+ההנחה"
    r"|לנכות\s+(?:לי\s+|לנו\s+)?את\s+ההנחה|לקזז\s+(?:לי\s+|לנו\s+)?את\s+ההנחה)(?![\w])"
    r"|(?<![\w])ו?(?:בלי|ללא)\s+ההנחה\s+" + _DISC_REL_890 +
    r"|(?<![\w])ו?לא\s+(?:קיבלתי|קיבלנו|נתת|נתתמ|הורדת|הורדתמ|ניכית|ניכיתמ|קיזזת|קיזזתמ|חישבת|חישבתמ)\s+"
    r"(?:לי\s+|לנו\s+)?את\s+ההנחה(?![\w])"
    r"|\b(?:you|they)\s+(?:forgot|missed|left\s+out|didn'?t\s+(?:apply|give\s+(?:me|us)|deduct|include)|did\s+not\s+(?:apply|deduct|include))"
    r"\s+(?:to\s+(?:apply|deduct|include)\s+)?(?:my|the|our)\s+(?:\d{1,3}\s*%\s*)?(?:agreed\s+|promised\s+)?discount\b"
    r"|\b(?:didn'?t|did\s+not|never)\s+(?:get|receive)\s+(?:my|our|the)\s+(?:\d{1,3}\s*%\s*)?(?:agreed\s+|promised\s+)?discount\b"
    r"|\bwithout\s+(?:my|our|the)\s+(?:\d{1,3}\s*%\s*)?(?:agreed\s+|promised\s+)?discount\s+(?:you|we|that)\b"
    # מנהל 891 (מבקר 672 · QQQQQQQQQQQQQQQQ): אותה דרישה כשאלה / המתנה / בקשת הפרש — «איפה ההנחה?», «מה עם ההנחה
    # שהבטחתם?», «עדיין מחכה להנחה», «תחזירו את ההפרש של ההנחה», where's / what about / still waiting for my discount.
    r"|(?<![\w])ו?(?:איפה|היכנ)\s+ההנחה(?![\w])"
    r"|(?<![\w])ו?מה\s+(?:עמ|לגבי|קורה\s+עמ|יהיה\s+עמ)\s+ההנחה(?![\w])"
    r"|(?<![\w])ו?(?:מחכה|מחכימ|מחכות|ממתינ|ממתינה|ממתינימ|ממתינות|מצפה|מצפימ)\s+(?:עדיינ\s+)?להנחה(?![\w])"
    r"|(?<![\w])(?:תחזירו|תחזיר|תחזירי|להחזיר|תזכו|לזכות)\s+(?:לי\s+|לנו\s+|אותי\s+)?(?:את\s+)?"
    r"(?:ה?הפרש\s+של\s+|סכומ\s+)?ההנחה(?![\w])"
    r"|\bwhere(?:'s|\s+is)\s+(?:my|the|our)\s+(?:\d{1,3}\s*%\s*)?(?:agreed\s+|promised\s+)?discount\b"
    r"|\bwhat\s+about\s+(?:my|the|our)\s+(?:\d{1,3}\s*%\s*)?(?:agreed\s+|promised\s+)?discount\b"
    r"|\bwaiting\s+(?:for|on)\s+(?:my|the|our)\s+(?:\d{1,3}\s*%\s*)?(?:agreed\s+|promised\s+)?discount\b"
    r"|\b(?:refund|return|give\s+(?:me|us)\s+back)\s+(?:me\s+|us\s+)?(?:my|the|our)\s+discount(?:\s+difference)?\b",
    re.I)
_REFUND_ASK_890_RX = re.compile(
    r"(?<![\w])(?:תחזירו|תחזיר|תחזירי|להחזיר|מגיע\s+לי\s+החזר|מבקש(?:ת)?\s+החזר|תזכו|לזכות)\s*(?:לי\s+|לנו\s+|אותי\s+)?(?:את\s+ה?)?"
    r"(?:(?:של|על|ב-?|ב)\s*)?(?:₪\s*)?(?P<h>\d[\d,]*)?"
    r"|\b(?:refund|give\s+(?:me|us)\s+back|return|credit)\s+(?:me\s+|us\s+)?(?:the\s+)?(?:₪\s*)?(?P<e>\d[\d,]*)?", re.I)


def _discount_missing_890(t: str) -> tuple[bool, bool, int]:
    """(הלקוח תובע הנחה מובטחת שלא נוכתה, ביקש החזר במפורש, סכום ההחזר באגורות אם נאמר אחד — אחרת 0)."""
    n = t.translate(_FINALS)
    if not _DISC_MISSING_890_RX.search(n):   # גם כשאלה («שכחתם את ההנחה?») — זו תלונה, לא בקשת מידע
        return False, False, 0
    asks = list(_REFUND_ASK_890_RX.finditer(n))
    nums = [int((m.group("h") or m.group("e")).replace(",", "")) * 100 for m in asks if m.group("h") or m.group("e")]
    return True, bool(asks), nums[0] if len(nums) == 1 else 0


# מנהל 897 (מבקר 677): «but the / for …» כהסתייגות («חוץ מ») — לא כשבהמשך אותה פסוקית יש פועל עזר / שלילה, כי אז
# «but» פותח משפט חדש («but the invoice didn't come»).
# מנהל 899 (מבקר 678 · WWWWWWWWWWWWWWWW 🔴): הלקוח עצמו מצהיר שנשארה יתרה — «שילמתי אבל נשאר עוד 300», «שילמתי, את
# היתרה אשלם בשבוע הבא», «I paid but I still owe 300», «I paid only part» — ונרשם תשלום מלא + השהיה. שלושה אותות,
# כל אחד נכתב פעם אחת: (1) פועל-שארית עם כמות / «לשלם» («נשאר עוד 300», «still owe», «300 left»); (2) שם-השארית
# («היתרה», «השאר», the rest / the balance) יחד עם סמן עתיד או «עוד לא» באותה פסוקית; (3) «part» חשוף אחרי paid.
# לא אות: שארית שלולה («לא נשאר כלום», «nothing left», «נשאר 0») ושם-השארית כמושא התשלום («שילמתי את היתרה»,
# «I paid the rest») — אלה תשלום מלא.
_REM_NEG_899 = (r"(?<![\w])(?:לא|אינ|שומ|כלומ|אפס)(?![\w])[^.!?,;\n]{0,12}?(?<![\w])(?:נשאר|נותר)"
                r"|(?<![\w])(?:נשאר|נותר)\w{0,2}\s+(?:לי\s+|לנו\s+)?(?:0(?![\d.,])|אפס|כלומ)"
                r"|\b(?:nothing|no\s+\w+|not\s+\w+|zero|0)\s+(?:is\s+)?(?:left|remaining|outstanding)\b"
                r"|\b(?:don'?t|do\s+not|no\s+longer|doesn'?t)\s+(?:still\s+)?owe\b")
_REM_VERB_899 = (r"(?<![\w])(?:נשאר|נותר)(?:ו|ה|ימ)?\s+(?:לי\s+|לנו\s+)?(?:עוד\s+|רק\s+)?(?:כ-?\s*)?(?:\d|לשלמ|להעביר|יתרה|חוב|תשלומ|כמה\s+(?:מאות|אלפימ|שקלימ|עשרות)|קצת(?![\w])|מעט(?![\w])|חלק(?![\w])|משהו\s+לשלמ)"
                 r"|\b(?:i|we)\s+still\s+owe\b|\bstill\s+(?:have\s+)?(?:\w+\s+)?\d[\d,.]*\s*(?:nis|ils|shekels?|₪)?\s*(?:left|remaining|outstanding|to\s+(?:pay|go))\b"
                 r"|\b\d[\d,.]*\s*(?:nis|ils|shekels?|₪)?\s*(?:is\s+|are\s+)?(?:still\s+)?(?:left|remaining|outstanding)\b"
                 r"|\b(?:left|remaining)\s+to\s+pay\b"
                 r"|\b(?:some|part|a\s+bit|a\s+little|a\s+few\s+hundred)(?:\s+of\s+(?:it|the\s+\w+))?\s+(?:is\s+|are\s+)?still\s+(?:left|remaining|outstanding|open|unpaid|due)\b")
_REM_NOUN_899 = r"(?:(?<![\w])(?:את\s+)?(?:היתרה|השאר|שאר\s+ה(?:סכומ|חוב|כספ)|יתרת\s+ה(?:חוב|סכומ))(?![\w])|\bthe\s+(?:rest|remainder|remaining(?:\s+\w+)?|balance)\b)"
_REM_LATER_899 = (r"(?<![\w])(?:אשלמ|אעביר|נשלמ|נעביר|אסדר|אסגור|אשלימ|בהמשכ|בקרוב|מחר|מחרתיימ|בשבוע|שבוע\s+הבא|בחודש|חודש\s+הבא"
                  r"|עוד\s+לא|עדיינ\s+לא|אחר\s+ככ|ביומ\s+\w+)(?![\w])"
                  r"|\b(?:will|i'?ll|we'?ll|coming|later|soon|tomorrow|next|not\s+yet|still|haven'?t|didn'?t)\b")
# מנהל 903 (מבקר 680 · YYYYYYYYYYYYYYYY 🔴, רגרסיה של 901): «לא הכל» עם נשוא משלו — «לא הכל היה ברור לי», «לא הכל בסדר
# עם הקישור», «לא הכל עבר חלק» — מתאר משהו אחר, לא את התשלום ⇒ אינו הסתייגות. «לא הכל עבר / התקבל» (בלי תואר) נשאר.
_NOT_ALL_PRED_903 = (r"\s+(?:כל\s*ככ\s+|ממש\s+|תמיד\s+)?(?:היה|היתה|הייתה|יהיה|בסדר|ברור\w*|מובנ\w*|תקינ\w*|נכונ\w*|מדויק\w*|פשוט\w*|טוב(?![\w])|מושלמ"
                     r"|הלכ(?![\w])|הסתדר|עבד(?![\w])|עובד(?![\w])|עבר\s+(?:חלק|בסדר|טוב|כמו|בקלות))")
# «חלק» שאינו חלקיות: «עבר / הלך חלק» (= בלי תקלות) ו-«לא (את) (רק) חלק / חלקו» / «not (just) part (of it)» (שלילת החלקיות).
_NOT_PART_903 = _c(r"(?<![\w])(?:עבר\w*|הלכ\w*|עובד\w*|עבד\w*)\s+חלק(?![\w])|(?<![\w])(?:ו)?לא\s+(?:את\s+)?(?:רק\s+)?(?:חלק\w*|ה?חצי|קצת)(?![\w])"
                   r"|\bnot\s+(?:just\s+|only\s+)?(?:a\s+)?(?:part(?:\s+of(?:\s+it)?)?|half|some\s+of\s+it)\b")
# מנהל 901 (מבקר 679): כמת-מלא בשלילה צמודה — «לא הכול», «לא את כל הסכום», «לא עד הסוף», «לא במלואו», «לא את כולו».
# רק «לא» צמוד לכמת: «שילמתי הכול, לא נשאר חוב» / «לא, שילמתי הכול» אינם נתפסים.
_NOT_ALL_HE_901 = (r"(?<![\w])(?:ו|ש)?(?:עוד\s+|עדיינ\s+)?לא\s+(?:עדיינ\s+)?(?:(?:ממש|בדיוק|לגמרי)\s+)?(?:את\s+)?(?:לגמרי(?!\s+(?:הבנתי|מבינ\w*|ברור|בטוח\w*|זוכר\w*|יודע\w*|מסכימ\w*))|(?:הכל|הכול)(?!" + _NOT_ALL_PRED_903 + r")|כולו|כולה|כולמ|עד\s+הסופ|במלוא[וה]?|מלוא\s+ה\w+"
                   r"|כל\s+ה(?:סכומ|חוב|חשבונית|יתרה|כספ|תשלומ))(?![\w])")
# מנהל 902: «רוב» כמושא צמוד לפועל תשלום — «שילמתי (כבר) (את) (ה)רוב / רובו / רוב החוב». לא «רוב הזמן / הפעמים».
_MOST_HE_902 = (r"(?<![\w])(?:ו|ש)?(?:שילמתי|שילמנו|העברתי|העברנו|סגרתי|סגרנו|הסדרתי|שולמ\w*)\s+(?:כבר\s+)?(?:את\s+)?"
                r"ה?רוב(?:ו|ה)?(?![\w])(?!\s+(?:הזמנ|הפעמימ|המקרימ|השנימ|החודשימ))")
_REM_PART_899 = r"\bpaid\s+(?:only\s+|just\s+)?(?:a\s+)?part\b|\b(?:only|just)\s+(?:paid\s+)?(?:a\s+)?part\b"


# מנהל 923 (מבקר 696 · OOOOOOOOOOOOOOOOO 🟠): המקבילה האנגלית של 909 — «I have 300 left in my account» / «only 300 left
# in my bank account / in my wallet» / «my account has 300 left»: הכסף שנשאר **ללקוח**, לא יתרת החוב. רק מקום עם
# «my / our» (או «the bank»); «in my account with you» / «on the account» / «300 left to pay» נשארים יתרה.
# מנהל 925 (מבקר 697 · PPPPPPPPPPPPPPPPP 🟠, שארית 923): גם בלי המילה «account» — «in my bank / checking / savings».
# מנהל 927 (מבקר 699 · RRRRRRRRRRRRRRRRR 🟠, שארית 925): גם אפליקציות-תשלום אישיות — «in my PayPal / Venmo / Bit».
# מנהל 929 (מבקר 701 · TTTTTTTTTTTTTTTTT 🟠, שארית 927): גם ארנקים דיגיטליים — «in my Apple Pay / Google Pay / Samsung Pay /
# GPay». שם-מותג של ארנק אינו דורש «my» («300 left in Google Pay»); שאר המקומות עדיין דורשים «my / our».
# מנהל 931 (מבקר 703 · VVVVVVVVVVVVVVVVV 🟠, שארית 929): במקום להוסיף עוד שמות לרשימה — כלל: «in / on my <כל דבר>» הוא
# מקום של הלקוח, אלא אם שם-העצם הוא החוב עצמו («on my invoice / bill / balance / debt / tab / order / payment plan»).
# שמות-מותג בלי «my» הורחבו: Google Wallet / Apple Cash / Apple Wallet / Wise / PayPal / Venmo / Zelle / Revolut / Cash App.
_WALLET_BRAND_EN_929 = (r"(?:(?:google|apple|samsung)\s?(?:pay|wallet|cash)|g\s?pay|wise|paypal|venmo|zelle|revolut|cash\s?app|paybox)"
                        r"(?:\s+(?:account|wallet|balance))?")
_DEBT_NOUN_EN_931 = (r"(?:invoices?|bills?|debts?|balance|tab|orders?|payments?|plan|loan|installments?|instalments?|subscription"
                     r"|contract|dues|fees?|total|amount|side|end|part|share|behalf|way)\b")
_OWN_ANY_EN_931 = r"(?!" + _DEBT_NOUN_EN_931 + r")[a-z][\w'’&.-]*(?:\s+(?!" + _DEBT_NOUN_EN_931 + r"|with\b|at\b|to\b|for\b)[a-z][\w'’&.-]*){0,2}"
_OWN_PLACE_EN_923 = (r"(?:(?:(?:bank|checking|current|savings)\s+)?(?:account|wallet|pocket|purse|card)|bank|checking|savings"
                     r"|(?:paypal|venmo|bit|paybox|pepper|zelle|revolut|cash\s?app)(?:\s+(?:account|wallet|balance))?"
                     r"|" + _WALLET_BRAND_EN_929 + r")")
_LEFT_PERSONAL_EN_AFTER_923_RX = _c(
    r"[^,;]{0,24}?\b(?:in|on)\s+(?:(?:my|our)\s+(?:" + _OWN_PLACE_EN_923 + r"|" + _OWN_ANY_EN_931 + r")|the\s+bank|" + _WALLET_BRAND_EN_929
    + r")(?![\w])(?!\s+(?:[\w'’&.-]+\s+){0,2}(?:with|at)\s+(?:you|your)\b)(?!\s+" + _DEBT_NOUN_EN_931 + r")")
_LEFT_PERSONAL_EN_BEFORE_923_RX = _c(
    r"\b(?:my|our)\s+" + _OWN_PLACE_EN_923 + r"\s+(?:only\s+|still\s+|now\s+)?(?:has|have|shows?)\s+(?:only\s+|just\s+|about\s+)?\W*$")


def _personal_left_en_923(clause: str, start: int, end: int) -> bool:
    """«I have 300 left in my account» / «my account has 300 left» — מה שנשאר ללקוח בחשבון שלו, לא יתרת החוב."""
    return bool(_LEFT_PERSONAL_EN_AFTER_923_RX.match(clause, end)
                or (_LEFT_PERSONAL_EN_BEFORE_923_RX.search(clause[max(0, start - 48):start])
                    and not _m(r"\s*(?:to\s+(?:pay|go)|outstanding|owed|due|unpaid)\b", clause[end:end + 16])))


_REM_VERB_899_RX = _c(_REM_VERB_899)


def remainder_declared_899(t: str) -> bool:
    """הלקוח אומר בעצמו שחלק מהחוב עדיין פתוח (בלי לנקוב כמה שילם)."""
    if _s(_REM_PART_899, t):
        return True
    t = _drop_third_party_rem_715(t)   # מבקר 715
    t = _owe_you_to_rem_913(t)   # מנהל 913: «אני חייב לכם עוד 300» = «נשאר עוד 300»
    for clause in re.split(r"[.!?;\n]+", t):
        if _s(_REM_NEG_899, clause):
            continue
        if any(not _personal_left_909(clause, m.start()) and not _owe_third_party_910(clause, m)   # מנהל 909 / 910
               and not _personal_left_en_923(clause, m.start(), m.end())   # מנהל 923: «300 left in my account»
               for m in _REM_VERB_899_RX.finditer(clause)):
            return True
        for part in re.split(r",|(?<![\w])(?:אבל|אכ)(?![\w])|\bbut\b", clause):
            if _s(_REM_NOUN_899, part) and _s(_REM_LATER_899, part):
                # QA #34 a6: «שילמתי ביום ראשון היתרה 300» — הזמן שייך לפועל-העבר שלפני היתרה, לא ל«אשלם אחר כך»
                _nm = re.search(_c(_REM_NOUN_899), part)
                if (_nm and _BAL_NOUN_VERB_LEAD_HE_924.fullmatch(part[:_nm.start()])
                        and not _s(_REM_LATER_899, part[_nm.end():])):
                    continue
                return True
    return False


_BUT_EXCEPT_897 = (r"but\s+(?:the|for)\b(?![^.!?,;\n]*?\b(?:(?:did|does|do|has|have|had|is|are|was|were|will|would|can|could)"
                   r"(?:n['’]?t|nt)?|never|still|won['’]?t|cannot)\b)")


# מנהל 892–896: טענת תשלום + התייחסות למסמך (קבלה / חשבונית / אישור תשלום) — «שילמתי 1200, איפה הקבלה?» / «שילמתי,
# אשמח לחשבונית» / «שילמתי, הקבלה לא הגיעה» / «paid, the receipt never arrived» / «שילמתי, הקבלה שגויה». לפני 892:
# כרטיס «ששילם/ה 1,200 ₪» בלי מילה על המסמך. 892 / 893 / 894 / 895 היו ארבע רשימות ניסוחים נפרדות, וכל סבב מבקר
# מצא את הצירוף (מסמך × ניסוח) שחסר; מנהל 896 (שארית 895 ד) איחד אותן לדקדוק אחד ב-`doc_grammar` — כל תבנית
# נכתבת פעם אחת ומורכבת עם כל סוג מסמך. מה שאינו בקשה נשאר נעול בבדיקות 892–895: «יש לי קבלה» / «מצרף קבלה» /
# «אפשר לשלוח קבלה?» (אסמכתא), «לא צריך קבלה», «שילמתי את החשבונית» (החוב עצמו), «שלחו לי חשבונית ושילמתי» (עבר).
RECEIPT_REQUEST_TAG = "receipt_request"
WRONG_RECEIPT_894 = "קבלה שגויה"


def _receipt_asked_892(t: str) -> bool:
    """הלקוח מבקש קבלה / מתלונן שלא קיבל אחת — לא קבלה שהוא עצמו מציג כאסמכתא."""
    doc, rel = doc_grammar.classify(t.translate(_FINALS))
    return doc == "קבלה" and rel in (doc_grammar.REQUEST, doc_grammar.ABSENT)


def _doc_absent_895(n: str) -> str:
    """שם המסמך כשהלקוח כותב שהוא עדיין לא הגיע אליו; "" אחרת. n — אחרי נרמול סופיות."""
    doc, rel = doc_grammar.classify(n)
    return doc if rel == doc_grammar.ABSENT else ""


def _doc_asked_893(t: str) -> str:
    """המסמך שהלקוח מבקש / שלא הגיע אליו, לצד טענת תשלום: «קבלה» / «חשבונית» / «אישור תשלום», או
    WRONG_RECEIPT_894 כשהתלונה היא שהקבלה שנשלחה שגויה; "" כשאין התייחסות כזו."""
    doc, rel = doc_grammar.classify(t.translate(_FINALS))
    return WRONG_RECEIPT_894 if rel == doc_grammar.WRONG else doc


def _change_returned_849(t: str) -> int:
    """העודף (באגורות) שהלקוח אומר שכבר הוחזר לו; 0 כשאין, כשהוא שלילי / עתידי / שאלה, או כשיש יותר מאזכור אחד."""
    t = t.translate(_FINALS)
    found = []
    for m in _CHANGE_RETURNED_849_RX.finditer(t):
        nums = [g for g in m.groups() if g and g[0].isdigit()]
        heb = m.group("got") or m.group("ret")
        if heb and not (m.group("ret") or m.group("pre") or m.group("post")):
            continue   # «קיבלתי 100» בלי «עודף / בחזרה» — לא עודף
        if not heb and not (m.group("epre") or m.group("epost")):
            continue
        if re.search(_CHANGE_NEG_849, t[:m.start()], re.I):
            continue
        if not nums:
            continue
        found.append(int(nums[0].replace(",", "")) * 100)
    return found[0] if len(found) == 1 else 0


def _paid_method_failed_848(t: str) -> int:
    """0 = אין אמצעי תשלום שנכשל; 1 = תשלום יחיד שנכשל; 2 = חלק מחלוקה (שני סכומים ומעלה) נכשל."""
    t = t.translate(_FINALS)
    m = _PAID_FAILED_METHOD_848_RX.search(t)
    if not m:
        return 0
    if _PAID_AGAIN_AFTER_848_RX.search(t, m.end()):   # «…בצ'ק שחזר, אז העברתי בביט» — שילם שוב; טענת תשלום רגילה
        return 0
    amounts = [m for m in _PAID_AMOUNTS_848_RX.finditer(t) if int(m.group(1).replace(",", "")) >= 10]
    return 2 if len(amounts) >= 2 else 1


# מנהל 958 (מבקר 778 · SSSSSSSSSSSSSSSSSSSS + QA40 A1/A2/A5/A6): «שילמתי 2 תשלומים של 400» (= 800 ₪) נרשם כתשלום מלא
# (1,200 ₪) והתזכורות הושהו; «העברתי 3 העברות של 400» (= 1,200 ₪) נקרא כ-«חלק (3 ₪)»; «שני תשלומים של 700» (= 1,400)
# בלי אות עודף. עכשיו: ספירה (2–36, ספרות או מילה) + «תשלומים / העברות / הפקדות / payments / installments /
# transfers / deposits» + «של / בסך / בסכום של / על סך / of» + סכום (10 ומעלה) ⇒ ספירה × סכום. במכוון לא: כשלפני
# הספירה, באותו משפט, יש יתרה / עתיד / שלילה («נשארו 2 תשלומים של 400», «עוד 2 תשלומים», «אשלם», «לא», «left»,
# «more», «will») — או שלפניה כבר נאמר סכום אחר («שילמתי 400 ו…»); כשהתשלומים נכשלו / דחויים («…של 400 שחזרו»);
# ספירה בלי סכום («שילמתי 2 תשלומים») — ללא שינוי (956).
_PAID_N_OF_X_958_RX = _ci(
    r"(?<![\w.,₪$€])" + _CNT_856 + r"\s+(?:תשלומימ|העברות|הפקדות|payments|installments|instalments|transfers|deposits)"
    r"\s+(?:(?:שווימ|נפרדימ|נפרדות|equal|separate)\s+)?(?:של|בסכ(?:ומ)?(?:\s+של)?|על\s+סכ|of)\s+(?:₪\s*)?"
    + _PAID_NUMTOK + r"(?![\d.,]*\d)(?!\s*(?:%|אחוז|percent|תשלומימ|payments?|installments?|ימימ|יומ|days?|בחודש(?!\s+(?:שעבר|הקודמ|האחרונ))|לחודש|"
    r"a\s+month|per\s+month|monthly|each\s+month))", re.I)
_PAID_N_OF_X_BLOCK_958_RX = _ci(
    r"(?<![\w])(?:ו?(?:ש|כש)?(?:נשאר\w*|נותר\w*|חסר\w*|יש(?:נמ)?|עוד|לא|בלי|אשלמ|נשלמ|אעביר|נעביר|אפקיד|תשלמו|רוצה|מבקש\w*|אפשר|"
    r"אמ|כש|אחרי|לפני)|remain\w*|left|more|another|still|owe[sd]?|will|i'?ll|we'?ll|going\s+to|gonna|not|n't|never|"
    r"didn'?t|haven'?t|can|could|may|if|when|after|before|want|need)(?![\w])|\d")

_PAID_N_OF_X_FAIL_AFTER_958_RX = _ci(
    r"\s*(?:₪|ש[\"״]?ח|שקל\w*|nis|ils|shekels?)?\s*(?:כל\s+אחד|כל\s+אחת|each)?\s*,?\s*(?:אבל\s+|אכ\s+|but\s+|and\s+|that\s+|which\s+)?"
    r"(?:(?:ש|ו)?(?:שניי?המ\s+|שתיי?הנ\s+|הכול\s+|כולמ\s+)?(?:חזר|נדח|בוטל|נכשל|לא\s+עבר|לא\s+נכנס|לא\s+התקבל)"
    r"|(?:both\s+|they\s+|all\s+)?(?:were\s+|got\s+|have\s+)?(?:bounced|failed|declined|returned|rejected|reversed|cancell?ed))")


# מנהל 961 (מבקר 781 · VVVVVVVVVVVVVVVVVVVV, שארית 780): «2 תשלומים של 10 שיעורים» ⇒ 20 ₪, «…של 12 שעות» ⇒ 24 ₪,
# «3 תשלומים של 10 דקות» ⇒ 30 ₪ — 959 חסם רק יחידות זמן מרשימה סגורה. עכשיו הכלל הפוך: כל שם-עצם ברבים שבא מיד אחרי
# המספר (עברית: מילה שמסתיימת ב-«ים / ות»; אנגלית: מילה של 4 אותיות ומעלה שמסתיימת ב-s) הוא יחידה ⇒ המספר אינו סכום,
# אלא אם זו מילת מטבע או תואר של התשלומים («נוספים», «שווים»). ליחיד — רשימה קצרה (שעה, שיעור, מפגש, lesson…).
_PAID_N_OF_X_UNIT_AFTER_961_RX = _ci(
    r"\s+(?:(?!(?:שקלימ|שקלי|שחימ|דולרימ|נוספימ|נוספות|שווימ|שוות|נפרדימ|נפרדות|אחרונימ|אחרונות|ראשונימ|ראשונות|קודמימ|קודמות"
    r"|פעמימ)(?![\w]))[א-ת]{2,}(?:ימ|ות)(?![\w])"
    r"|(?:שעה|שיעור|מפגש|פגישה|דקה|יחידה|אימונ|טיפול|ביקור|פריט|קורס|חבילה)(?![\w])"
    r"|(?!(?:shekels|sheqels|dollars|euros|pounds|bucks|thanks|this|plus|always|towards|cheers|perhaps|unless|besides"
    r"|yes|was|has)\b)[a-z]{3,}s\b"
    r"|(?:hour|lesson|session|class|minute|unit|item|meeting|visit|treatment|course)\b)", re.I)


# מנהל 963 (מבקר 783 · XXXXXXXXXXXXXXXXXXXX, שארית 781): «2 תשלומים של 10 ק"ג» ⇒ 20 ₪, «…20 ליטר» ⇒ 40 ₪, «…15 מטר»
# ⇒ 30 ₪, «…100 גרם» ⇒ 200 ₪ — הכלל של 961 היה רשימת-חסימה (רבים + כמה יחידות ביחיד), ובעברית אחרי מספר גדול מ-10 שם
# העצם בא לרוב ביחיד («20 ליטר», «15 איש», «30 עמוד»). עכשיו הכלל הפוך: המספר הוא סכום רק אם אחריו אין מילה, או שהמילה
# הבאה היא מטבע / מילת זמן / מילת יחס או חיבור / תואר של התשלומים (רשימת-היתר). כל מילה אחרת — כולל קיצור עם גרשיים
# («ק"ג», «מ"ר») — היא יחידה ⇒ לא מכפילים. טעות לכיוון הזה = כרטיס בלי סכום (בעל העסק מאמת); לכיוון ההפוך = סכום מומצא.
_OK_AFTER_AMOUNT_963 = (
    r"(?:ש[\"״]?ח|שקל\w*|שחימ|דולר\w*|יורו|אירו|nis|ils|shekels?|sheqels?|dollars?|usd|euros?|eur|bucks|pounds?)(?![\w\"״])"
    # מיליות-יחס צמודות («בביט», «במזומן», «והיום», «שעברו», «כל אחד», «היום») — חוץ משמות-עצם שמתחילים באותן אותיות
    r"|(?!(?:בקבוק|בקבוקונ|בלונ|בורג|בגד|בול|ביצה|ביצימ|שקית|שק|שעה|שיעור|שורה|שתיל|שולחנ|שלב|כוס|כפית|כיסא|כסא|כרכ|כרטיסיה"
    r"|כרטיסייה|כיכר|כדור|כלי|הזמנה|הרצאה|הדרכה|ואט|וואט|וולט)(?![\w\"״]))[בושכה][א-ת]{1,}(?![\w\"״])"
    # «ל…» / «מ…» — נמען או מקור («לשליח», «לכם», «מהחשבון»), חוץ מיחידות מידה ושמות-עצם
    r"|(?!(?:ליטר\w*|לוח|לבנה|ליש\w*|מטר\w*|מייל\w*|מיל\w*|מגה\w*|מנה|מנות|מארז\w*|מוצר\w*|מפגש\w*|מדבק\w*|מקומ\w*|משלוח\w*"
    r"|משטח\w*|מכל\w*|מכשיר\w*|מושב\w*|מודול\w*|מסמכ\w*)(?![\w\"״]))[למ][א-ת]{1,}(?![\w\"״])"
    r"|(?:אתמול|שלשומ|אמש|עכשיו|תודה|רק|גמ|אז|אבל|אכ|אחד|אחת|נוספימ|נוספות|נוספ|נפרדימ|נפרדות|אחרונימ|אחרונות"
    r"|ראשונימ|ראשונות|קודמימ|קודמות|פעמימ|דרכ|עמ|על|אל|את|זה|זאת|סהכ|סה[\"״]כ|נטו|יחד|נא|אנא|עבור|תמורת|עד|אחרי|אני"
    r"|אנחנו|אפשר|קבלה|אישור|חשבונית|מצ[\"״]ב|ע[\"״]י|פלוס|ועוד|תבדקו|תבדוק|תבדקי|תעדכנו|תעדכנ|תאשרו|תאשר|תשלחו|תשלח"
    r"|נראה|איפה|איכ|למה|מה|מתי|מי|טוב|תקינ|פעמ|חזר|חזרו|נדחה|נדחו|בוטל|בוטלו|נכשל|נכשלו|לא|עבר|עברו|נכנס|נכנסו|התקבל|התקבלו"
    r"|אחוז|אחוזימ|תשלומימ|ימימ|יומ|חודש|חודשימ|חודשיימ|חדשימ|שבוע|שבועות|שבועיימ|שנה|שנימ|שנתיימ|יומיימ)(?![\w\"״])"
    r"|(?:each|apiece|yesterday|today|tonight|thanks|thank|already|via|by|in|on|to|at|from|with|and|but|so|this|that|which"
    r"|last|per|total|altogether|plus|for|please|pls|now|just|ago|earlier|both|they|it|i|we|you|can|could|is|was|were|got"
    r"|have|has|not|bounced|failed|declined|returned|rejected|reversed|cancell?ed|percent|payments?|installments?|days?"
    r"|months?|weeks?|years?|a|the|as|or|yes|ok|okay|sir|dear|always|towards|cheers|perhaps|unless|besides|using|through"
    r"|into|before|after|since|when|if|then|also|too|only|again|once|twice|sent|paid|made|done|here|there|see|check|kindly"
    r"|attached|receipt|confirmation|my|your|our|his|her|their|will|would|should|do|did|does|are|am|be|been)(?![\w'’])")
_PAID_N_OF_X_NONMONEY_AFTER_963_RX = _ci(
    r"\s+(?!" + _OK_AFTER_AMOUNT_963 + r")(?:[א-ת][א-ת\"״'׳]*|[a-z][a-z'’]*)", re.I)
# גבי מנוע (מבקר 783, השלמה ל-963): יחידה **צמודה** למספר, בלי רווח — «10kg», «10ק"ג», «20ל'» — 963 בודק רק מילה אחרי
# רווח, ולכן «2 payments of 10kg» עדיין ⇒ 20 ₪. אות צמודה שאינה מטבע («400ש"ח», «400שח», «400nis») ⇒ לא סכום.
_PAID_N_OF_X_GLUED_UNIT_783_RX = _ci(
    r"(?=[א-תa-z])(?!(?:ש[\"״]?ח|שקל\w*|nis|ils|shekels?|usd|eur|dollars?)(?![\w]))", re.I)


def _paid_n_of_x_958(t: str) -> int | None:
    # שתי התבניות (958 + 778 של גבי מנוע, אותו יום) תחת אותן חסימות: יתרה / עתיד / שלילה / סכום קודם לפני הספירה,
    # כישלון / דחייה אחרי הסכום. 778 לבדו החזיר 800 ל-«שילמתי 400 ונשארו 2 תשלומים של 400».
    for rx, words in ((_PAID_N_OF_X_958_RX, _CNT_N_856), (_PAID_N_OF_X_778_RX, _N_WORD_778)):
        m = rx.search(t)
        if not m:
            continue
        a = m.group(1)
        cnt = int(a) if a.isdigit() else words.get(a, 0)
        amt = int(m.group(2).replace(",", ""))
        clause = re.split(r"[.,;:!?\n]", t[:m.start()])[-1]
        if (not 2 <= cnt <= 36 or not 10 <= amt <= 10_000_000 or _PAID_N_OF_X_BLOCK_958_RX.search(clause)
                or _PAID_FAILED_AFTER_848_RX.match(t, m.end()) or _PAID_POSTDATED_AFTER_846_RX.match(t, m.end())
                or _PAID_N_OF_X_FAIL_AFTER_958_RX.match(t, m.end())
                or re.match(r"\s*(?:%|אחוז|percent)", t[m.end():])
                # מנהל 959 (מבקר 780, רגרסיה של 958): «2 תשלומים של 12 חודשים» — X הוא משך, לא סכום ⇒ לא ממציאים 24 ₪
                or re.match(r"\s*(?:חודש(?:ימ)?|חודשיימ|חדשימ|שבוע(?:ות)?|שבועיימ|שנה|שנימ|שנתיימ|ימימ|יומ|יומיימ"
                            r"|months?|weeks?|years?|days?)(?![\w])", t[m.end():])
                or _PAID_N_OF_X_UNIT_AFTER_961_RX.match(t, m.end())
                or _PAID_N_OF_X_NONMONEY_AFTER_963_RX.match(t, m.end())
                or _PAID_N_OF_X_GLUED_UNIT_783_RX.match(t, m.end())):
            return None
        return cnt * amt * 100
    return None


# מנהל 959 (מבקר 779): «שילמתי פעמיים, כל פעם 400» / «I paid twice, 400 each (time)» / «twice, each time 400» ⇒ 800.
# היה: הסכום שאחרי הפסיק לא נקשר ל«פעמיים» ⇒ `overpaid_claim` + «ייתכן תשלום כפול שדורש החזר» על תשלום חלקי.
_CUR_959 = r"(?:\s*(?:₪|ש[\"״]?ח|שקל\w*|nis|ils|shekels?))?"
_TWICE_959 = r"(?<![\w])(?:פעמיים|שתי\s+פעמים|twice|two\s+times|2\s+times)\s*,?\s+"
_EACH_959 = r"(?:כל\s+פעם|בכל\s+פעם|כל\s+אחד|כל\s+אחת|כל\s+תשלום|each\s+time|each|apiece|a\s+time|per\s+payment)"
_PAID_TWICE_EACH_959_RX = _ci(
    _TWICE_959 + r"(?:" + _EACH_959 + r"\s+(?:של\s+|of\s+|for\s+)?(?:₪\s*)?" + _PAID_NUMTOK + r"(?![\d.,]*\d)" + _CUR_959
    + r"|(?:של\s+|of\s+)?(?:₪\s*)?" + _PAID_NUMTOK + r"(?![\d.,]*\d)" + _CUR_959 + r"\s*,?\s+" + _EACH_959 + r"(?![\w])"
    + r")(?!\s*(?:%|אחוז|percent|תשלומים|ימים|יום|חודש|payments?|installments?|days?|months?|/|:))", re.I)


# מנהל 961 (מבקר 781): «I paid twice, 50% each» / «שילמתי פעמיים, כל פעם 50 אחוז» — אחוז לכל פעם, לא סכום ולא כפל.
_PCT_961 = r"\d{1,3}\s*(?:%|אחוז(?:ימ)?|percent)"
_PAID_TWICE_PCT_EACH_961_RX = _ci(
    _TWICE_959 + r"(?:" + _EACH_959 + r"\s+(?:של\s+|of\s+|for\s+)?" + _PCT_961
    + r"|(?:של\s+|of\s+)?" + _PCT_961 + r"\s*,?\s+" + _EACH_959 + r"(?![\w]))", re.I)


def _paid_twice_each_959(t: str) -> int | None:
    m = _PAID_TWICE_EACH_959_RX.search(t)
    if not m:
        return None
    amt = int((m.group(1) or m.group(2)).replace(",", ""))
    clause = re.split(r"[.,;:!?\n]", t[:m.start()])[-1]
    if (not 10 <= amt <= 10_000_000 or _PAID_N_OF_X_BLOCK_958_RX.search(clause)
            or _PAID_FAILED_AFTER_848_RX.match(t, m.end()) or _PAID_POSTDATED_AFTER_846_RX.match(t, m.end())
            or _PAID_N_OF_X_FAIL_AFTER_958_RX.match(t, m.end())
            or re.search(r"refund|money\s+back|החזר|להחזיר|תחזיר|זיכוי", t)):   # בקשת החזר מפורשת ⇒ האות של 842 נשאר
        return None
    return amt * 200


def _paid_compound(t: str) -> int | None:
    t = t.translate(_FINALS)

    def n(g: str) -> int:
        return int(g.replace(",", ""))
    v958 = _paid_n_of_x_958(t)
    if v958 is not None:
        return v958
    v959 = _paid_twice_each_959(t)
    if v959 is not None:
        return v959
    if _PAID_THOUSAND_HALF_RX.search(t):
        return 150000
    m = _PAID_K_HALF_RX.search(t)   # «אלף וחצי» אחרי המרת מילים ⇒ «1000 וחצי»
    if m:
        return (int(m.group(1)) * 1000 + 500) * 100
    m = _PAID_MULT_RX.search(t)
    if m and 1 <= n(m.group(1)) <= 36 < n(m.group(2)):
        return n(m.group(1)) * n(m.group(2)) * 100
    if m and 1 <= n(m.group(2)) <= 36 < n(m.group(1)):
        return n(m.group(1)) * n(m.group(2)) * 100
    m = _PAID_TWICE_RX.search(t)
    if m and n(m.group(1)) >= 10:
        return n(m.group(1)) * 200
    m = _PAID_TWICE_PRE_842_RX.search(t)   # מנהל 842 (מבקר 628): «שילמתי פעמיים 1200» ⇒ 2,400 (היה 1,200 בלי אות)
    if m and n(m.group(1)) >= 10:
        return n(m.group(1)) * 200
    m = _PAID_TWO_DAYS_RX.search(t)
    if m:
        return (n(m.group(1)) + n(m.group(2))) * 100
    m = _PAID_TWO_DAYNAMES_844_RX.search(t)   # מנהל 844 (מבקר 630): «600 ביום ראשון ו-600 ביום שני»
    if (m and n(m.group(1)) >= 10 and n(m.group(2)) >= 10
            and not _PAID_DAYNAMES_FUTURE_BEFORE_844_RX.search(t[:m.start()])
            and not _PAID_DAYNAMES_FUTURE_AFTER_844_RX.match(t, m.end())):
        return (n(m.group(1)) + n(m.group(2))) * 100
    m = _PAID_TWO_QUALIFIED_846_RX.search(t)   # מנהל 846 (מבקר 632): «600 בביט ו-600 בהעברה», «600 ב-1.12 ו-600 ב-1.1»
    if (m and n(m.group(1)) >= 10 and n(m.group(2)) >= 10
            and not _PAID_DAYNAMES_FUTURE_BEFORE_844_RX.search(t[:m.start()])
            and not _PAID_DAYNAMES_FUTURE_AFTER_844_RX.match(t, m.end())
            and not _PAID_POSTDATED_AFTER_846_RX.match(t, m.end())
            and not _PAID_FAILED_AFTER_848_RX.match(t, m.end())):   # מנהל 848: «…ו-600 בצ'ק שחזר» — החלק שנכשל לא נספר
        return (n(m.group(1)) + n(m.group(2))) * 100
    return None


# מנהל 859 (מבקר 644 · OOOOOOOOOOOOOOO): «חזר אבל העברתי שוב» תוקן ב-857 רק לחלוקת שברים. בחלוקת סכומים — «שילמתי 600
# בביט ו-600 בצ'ק שחזר אבל העברתי שוב», «…בכרטיס שנדחה אבל שילמתי שוב», «600 ו-600 שחזר אבל העברתי שוב» — החלק שחזר לא
# נספר ⇒ «חלק מהסכום (600 ₪)» ללקוח ששילם הכול. עכשיו: כשלפני הכישלון יש שני סכומים ומעלה ומיד אחריו פועל תשלום בעבר,
# הכישלון והתשלום החוזר מוסרים מקריאת הסכום, והחלוקה מסתכמת כרגיל. במכוון לא: תשלום חוזר עם סכום / חלק («שוב 300»,
# «רק חצי»), עתידי או שלול («אעביר שוב», «לא העברתי שוב»), או כישלון נוסף אחריו («העברתי שוב וגם הוא חזר»).
_REPAID_TAIL_FAIL_859_RX = _ci(r"(?<![\w])(?:" + _PAID_FAIL_VERB_848 + r"|(?:ש|ו)?" + _FAIL_WORD_857 + r"(?![\w]))")


def _amount_split_repaid_859(t: str) -> str:
    """הטקסט בלי «…שחזר אבל העברתי שוב» כשזו חלוקת סכומים שהחלק שנכשל בה שולם מחדש; אחרת הטקסט כמות שהוא."""
    folded = t.translate(_FINALS)
    m = _SHARE_REPAID_857_RX.search(folded)
    if not m:
        return t
    before = [a for a in _PAID_AMOUNTS_848_RX.finditer(folded[:m.start()]) if int(a.group(1).replace(",", "")) >= 10]
    after = folded[m.end():]
    if len(before) < 2 or _SHARE_REPAID_RESIDUE_857_RX.search(after) or _REPAID_TAIL_FAIL_859_RX.search(after):
        return t
    return (t[:m.start()].rstrip(" ,") + " " + t[m.end():].lstrip(" ,")).strip()


# מנהל 928 (מבקר 700 · SSSSSSSSSSSSSSSSS 🟠): היתרה כמושא התשלום + סכום נקוב ⇒ הסכום ששולם, גם כש (א) יש תואר-זמן
# בין הפועל למושא («העברתי היום את היתרה, 300»), (ב) אין מפריד אחרי «את היתרה / את יתרת החוב» («העברתי את יתרת החוב
# 300»), (ג) באנגלית «the remaining balance: 300 / of 300». היה: הסכום נעלם ⇒ «ששילם/ה 1,200 ₪». בלי «את» («שילמתי היום
# היתרה, 300») — לא כאן: זה דו-משמעי כמו 926 ⇒ `ambiguous_balance_926`.
# מנהל 930 (מבקר 702 · UUUUUUUUUUUUUUUUU 🟠, שארית 928): באנגלית תואר-הזמן בא **אחרי** המושא («I paid the remaining
# balance today: 300» / «I paid the balance yesterday, 300») והפועל «paid off» («I paid off the balance: 300») ⇒ הסכום
# נעלם ונרשם 1,200 מלא. תואר-הזמן מותר רק לפני מפריד (, : -) — «the balance today 300» בלי מפריד לא נוגעים.
# מנהל 932 (מבקר 704 · WWWWWWWWWWWWWWWWW 🟠, שארית 930): רשימת תוארי-הזמן של 930 הייתה סגורה — «on Monday», «an hour
# ago», «2 days ago», «last week», «this week», «on 15.12», «לפני יומיים», וגם «את היתרה אתמול, 300» (זמן אחרי המושא
# בעברית) ⇒ הסכום נעלם ונרשם 1,200 מלא. עכשיו כלל ולא רשימה: כל ביטוי-זמן בעבר — יום בשבוע, «לפני <משך>» / «<משך> ago»,
# «this / last <יחידה>», «בשבוע / בחודש שעבר», תאריך, שעה — מותר בין הפועל למושא ובין המושא למפריד, בשתי השפות.
# במכוון לא: מילת יחס שאינה זמן («the balance on the invoice: 300», «on my card») — לא נוגעים.
_EN_DAY_932 = r"(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?)"
_EN_MONTH_932 = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_EN_DATE_932 = (r"(?:\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?(?![\d])|(?:the\s+)?\d{1,2}(?:st|nd|rd|th)(?:\s+of\s+" + _EN_MONTH_932 + r")?(?![\w])"
                r"|" + _EN_MONTH_932 + r"\s+\d{1,2}(?:st|nd|rd|th)?(?![\w.,/]*\d)|\d{1,2}\s+" + _EN_MONTH_932 + r"(?![\w]))")
_EN_TIME_932 = (
    r"(?:today|yesterday|tonight|already|just\s+now|earlier(?:\s+today)?|recently"
    # מבקר 706: ביטויי-זמן מעורפלים — «a while ago», «in the morning», «the other day», «some time ago»
    r"|(?:a\s+(?:little\s+|short\s+)?while|some\s+time|a\s+bit|long|not\s+long)\s+ago|the\s+other\s+day|a\s+while\s+back"
    r"|in\s+the\s+(?:morning|afternoon|evening)|at\s+(?:noon|night|lunch(?:time)?)"
    r"|(?:(?:earlier\s+)?this|last|yesterday)\s+(?:morning|afternoon|evening|night|week|weekend|month|" + _EN_DAY_932 + r")"
    r"|(?:an?|one|two|three|four|five|six|seven|eight|nine|ten|\d{1,3}|a\s+few|a\s+couple\s+of|several|few)\s+"
    r"(?:min(?:ute)?s?|hours?|hrs?|days?|weeks?|months?)\s+ago"
    r"|(?:on\s+)?" + _EN_DAY_932 + r"(?:\s+(?:morning|afternoon|evening|night))?"
    r"|on\s+" + _EN_DATE_932 +
    r"|at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)(?![\w])")
_EN_WHEN_930 = r"(?:\s+" + _EN_TIME_932 + r")"
_HE_TIME_932 = (
    r"(?:היום|אתמול|שלשום|הבוקר|הערב|אמש|הלילה|עכשיו|השבוע|החודש"
    # מבקר 706: «קודם», «מזמן», «לא מזמן», «לפני זמן מה / כמה זמן», «אחר הצהריים»
    r"|(?:כבר\s+)?קודמ|(?:לא\s+|כבר\s+)?מזמנ|לפני\s+(?:זמנ(?:\s+מה)?|כמה\s+זמנ|הרבה\s+זמנ)|אחר\s+הצהריימ|אחה\"צ"
    r"|לפני\s+(?:כ-?\s*)?(?:יומיים|שבועיים|חודשיים|שעתיים|שעה|שבוע|חודש|יום|רגע|"
    r"(?:כמה|מספר|\d{1,3}|שתי|שני|שלוש\w*|ארבע\w*|חמש\w*|שש\w*|שבע\w*|שמונה|תשע\w*|עשר\w*)\s+(?:דקות|שעות|ימים|שבועות|חודשים))"
    r"|ב(?:שבוע|חודש)\s+(?:שעבר|האחרון)"
    r"|(?:ב-?\s*)?יום\s+(?:ראשון|שני|שלישי|רביעי|חמישי|שישי|שבת)|ב(?:שבת|מוצ\"ש|מוצאי\s+שבת)"
    r"|ב-?\s*\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?(?![\d])"
    r"|ב(?:בוקר|צהריים|ערב|לילה))(?![\w])")
# מנהל 933 (מבקר 705 · XXXXXXXXXXXXXXXXX 🟠, שארית 932 (ב)): אמצעי-התשלום בתוך המשפט — «I paid the remaining balance
# via Bit / by transfer / with my card: 300», «שילמתי בביט / בהעברה את היתרה, 300», «שילמתי את היתרה בביט, 300» ⇒
# הסכום נעלם ונרשם 1,200 מלא. עכשיו «איך שולם» מותר בדיוק איפה ש-«מתי שולם» מותר (בין הפועל למושא, בין המושא למפריד),
# ועד שני מאפיינים ברצף («אתמול בביט», «via Bit yesterday»). כלל ולא רשימה למילות-היחס שאין להן קריאה אחרת —
# «by / via / through / using <עד 3 מילים>», «דרך / באמצעות <עד 2 מילים>»; ל-«with / in / from», «ב-», «עם» (שיש להן
# קריאות אחרות: «in full», «בחשבונית») — רק אמצעי תשלום מוכר. מילות המושא («the / whole / balance», «את / כל / היתרה»)
# לא נבלעות במאפיין ⇒ «by transfer the whole balance: 300» ו-«את כל היתרה בביט, 300» נשארים מלא (928 (ד)).
_EN_OBJ_WORD_933 = r"(?:the|my|that|this|whole|entire|full|all|total|rest|remainder|balance|remaining|outstanding|amount|sum|debt|of|and|but|not|only|just)"
_EN_METHOD_NOUN_933 = (r"(?:bit|pay\s?box|paypal|cash|che(?:ck|que)|(?:credit|debit)(?:\s+card)?|card|(?:(?:bank|wire)\s+)?transfer|wire"
                       r"|apple\s+pay|google\s+pay|standing\s+order|direct\s+debit|app)")
_EN_METHOD_933 = (
    r"(?:(?:by|via|through|using)\s+(?!" + _EN_OBJ_WORD_933 + r"(?![\w]))[a-z][a-z'’-]*"
    r"(?:\s+(?!" + _EN_OBJ_WORD_933 + r"(?![\w]))[a-z][a-z'’-]*){0,2}"
    r"|(?:by|via|through|using|with|in|from)\s+(?:(?:my|the|a|an|our)\s+)?" + _EN_METHOD_NOUN_933 + r")(?![\w])")
_HE_OBJ_WORD_933 = r"(?:את|כל|ה?יתרה|יתרת|ה?שאר|ה?חוב|ה?סכום|של|רק|לא|אבל|ועוד|עוד)"
_HE_METHOD_NOUN_933 = (r"(?:ביט|פיי\s?בוקס|פייפאל|העבר[הת](?:\s+(?:בנקאית|זהב))?|מזומן|צ['׳’]?ק|שיק|המחאה|אשראי|כרטיס(?:\s+ה?אשראי)?"
                       r"|אפליקציה|אפל\s+פיי|גוגל\s+פיי|הוראת\s+קבע|בנק|bit|paybox|paypal)")
_HE_METHOD_933 = (
    r"(?:(?:דרך|באמצעות)\s+(?!" + _HE_OBJ_WORD_933 + r"(?![\w]))[א-ת][א-ת\"'׳’-]*"
    r"(?:\s+(?!" + _HE_OBJ_WORD_933 + r"(?![\w]))[א-ת][א-ת\"'׳’-]*)?"
    r"|(?:ב-?\s?|עם\s+|דרך\s+|באמצעות\s+)ה?" + _HE_METHOD_NOUN_933 + r")(?![\w])")
_EN_QUAL_933 = r"(?:" + _EN_TIME_932 + r"|" + _EN_METHOD_933 + r")"
_HE_QUAL_933 = r"(?:" + _HE_TIME_932 + r"|" + _HE_METHOD_933 + r")"
_EN_QUALS_933 = r"(?:\s+" + _EN_QUAL_933 + r"){0,2}"
_HE_QUALS_933 = r"(?:\s+" + _HE_QUAL_933 + r"){0,2}"
_PAID_REMAINING_904_RX = _c(
    r"(?:(?<![\w])(?:שילמ\w*|העבר\w*|הפקד\w*|סגרתי|סגרנו)|\b(?:paid|payed|transferred|wired|deposited|sent|settled))"
    r"\s+(?:(?:לכם|לך|כבר|גם|" + _HE_QUAL_933 + r"|" + _EN_METHOD_933 + r"|you|u|already|just|also|now|off)\s+)*"
    # תואר-זמן באנגלית רק לפני מושא מפורש («today the remaining 300» / «today the balance of 300»); «paid yesterday
    # balance: 300» נשאר יתרה שנשארה (924)
    r"(?:(?:" + _EN_TIME_932 + r"\s+)?(?:the|my|that)\s+(?:remaining|outstanding)\s+(?:(?:balance|amount|sum|debt)(?:\s+of\s+|" + _EN_QUALS_933 + r"\s*[,:\-–—(]\s*|\s+))?"
    r"|(?:" + _EN_TIME_932 + r"\s+)?(?:the\s+)?(?:rest|remainder|balance)\s*of\s+(?:the\s+)?"
    r"|(?:the\s+)?(?:rest|remainder|balance)" + _EN_QUALS_933 + r"\s*[,:\-–—(]\s*"
    r"|את\s+(?:היתרה|השאר|יתרת\s+ה?(?:חוב|תשלום))(?:\s+של\s+|\s+בסך\s+|\s+על\s+סך\s+|" + _HE_QUALS_933 + r"\s*[,:\-–—(]\s*|\s+)"
    r"|את\s+ה-?\s*(?=[\d₪][^.!?,;\n]{0,24}?(?<![\w])(?:ש(?:נשאר|נותר)|הנותר|האחרונ)))"
    r"(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל|nis|ils|shekels?|dollars?|usd|\$)?")

# מנהל 905 (מבקר 681 · ZZZZZZZZZZZZZZZZ 🟠): הסכום ששולם בא אחרי הסתייגות / פסיק ולא צמוד לפועל — «שילמתי, לא הכל, רק
# 900» / «I paid, not everything, only 900» ⇒ חלקי בלי סכום; «שילמתי, רק 900» ⇒ נרשם מלוא החוב (אין סכום, אין מילת
# חלקיות). עכשיו: פועל תשלום ⇒ עד 40 תווים באותו משפט, בלי ספרות ובלי מילים שהופכות את המספר למשהו אחר (יתרה, חוב,
# עתיד, עמלה…) ⇒ «רק / only / just / סה"כ» ⇒ סכום. פחות מ-100 בלי מטבע, מטבע זר, או יחידה / יתרה אחרי המספר ⇒ לא סכום.
_PAID_ONLY_GAP_BLOCK_905 = _c(
    r"(?<![\w])(?:ו|ש)?(?:נשאר\w*|נותר\w*|חסר\w*|חייב\w*|ה?יתרה|יתרת|ה?שאר|עוד|אשלמ|אעביר|נשלמ|נעביר|אשלח|אסדר|ה?חוב\w*|ה?חשבונית|חשבוניות"
    r"|ה?עמלה|עמלת|ה?ריבית|לקח|עלה|היה|היתה|הייתה|ביקשת\w*|דרשת\w*|אמרת\w*)(?![\w])"
    r"|\b(?:left|remaining|remains?|missing|short|owe[ds]?|will|i'?ll|we'?ll|debt|invoices?|bill|fee|was|were|is|are|took|cost|due"
    r"|asked|said|charged?)\b")
_PAID_ONLY_905_RX = _c(
    r"(?:(?<![\w])(?:שילמ\w*|שלמתי|העבר\w*|הפקד\w*|שלחת\w*|נתתי|מסרתי)|\b(?:paid|payed|transferred|wired|deposited|sent))"
    r"([^.!?;\n\d]{0,40}?)(?<![\w])(?:רק|בסכ\s+הכו?ל|בסה\"כ|סה\"כ|only|just)\s+(?:כ-?\s*|about\s+|around\s+)?"
    r"(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל|nis|ils|shekels?|dollars?|usd|\$)?")
_PAID_NEG_BEFORE_905 = r"(?:(?<![\w])(?:לא|עוד\s+לא|טרמ)|\b(?:not|never|didn'?t|haven'?t|hasn'?t|did\s+not|have\s+not))\s+(?:\w+\s+)?$"

# מנהל 905 (מבקר 681, חלק ב׳): הלקוח אומר כמה **נשאר** — «שילמתי, לא הכל — חסר 300» / «שילמתי חלק, נשאר 300» / «300 is
# still missing». הסכום לא הגיע לבעל העסק בכלל. עכשיו הוא מוצג בסיכום (עם ההפרש מהחוב); `paid_agorot` נשאר None —
# לא גוזרים סכום ששולם מדברי הלקוח על היתרה, ולא מאשרים אותו ללקוח.
_REM_AMOUNT_905_RX = _c(
    r"(?:(?<![\w])(?:ו|ש)?(?:נשאר|נותר|חסר)(?:ו|ה|ימ|ות)?\s+(?:לי\s+|לנו\s+|לכמ\s+)?(?:לשלמ\s+)?(?:עוד\s+|רק\s+)?(?:כ-?\s*)?"
    r"|\b(?:still\s+owe(?:\s+you)?|owe\s+you(?:\s+another)?|(?:left|remaining|missing|short|outstanding)(?:\s+to\s+pay)?(?:\s+is|\s+of|\s+by|\s*:)?)\s+"
    r"(?:only\s+|just\s+|about\s+|around\s+)?)"
    r"(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל|nis|ils|shekels?|dollars?|usd|\$)?")
_REM_AMOUNT_EN_905_RX = _c(
    r"(?<![\w.,])(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|nis|ils|shekels?|dollars?|usd|\$)?"
    r"\s+(?:more\s+)?(?:(?:is|are)\s+)?(?:still\s+)?(?:left|remaining|outstanding|missing|short|to\s+go|to\s+pay"
    r"|owed|owing|due|unpaid|pending)\b")   # מבקר 713: «300 still owed / due / unpaid / pending»
_REM_UNIT_AFTER_905 = (r"\s*(?:תשלומים|תשלומ|ימים|יום|שבועות|שבוע|חודשים|חודש|חשבוניות|חשבונית|שעות|דקות|%|אחוז"
                       r"|payments?|installments?|instalments?|days?|weeks?|months?|invoices?|hours?|minutes?|percent|\.\d|/|:)")


# מנהל 907 (מבקר 683 · BBBBBBBBBBBBBBBBB 🔴, רגרסיה של 905): «חסר לי 300 לשכר דירה» / «חסרים לי 300 לסוף החודש» /
# «I'm 300 short for rent» / «I'm 300 short this month» — הלקוח מספר על הכיס שלו, לא על יתרת החוב, ו-905 קרא את זה
# כ«נשארו 300 ₪ לתשלום». מחסור אישי = «חסר» + «לי / לנו» + סכום + **מטרה או זמן שאינם התשלום** (עברית), או
# «I'm / we're N short» + «for / on <משהו שאינו החוב>» / «this month» (אנגלית). נשאר יתרה (ננעל בבדיקות): «חסר לי
# 300» בלי המשך, «חסר לי 300 לשלם / לסגירת החוב / להשלמת התשלום / לכם», «חסר 300 לשכר דירה» בלי «לי» (לא ברור של מי),
# «I'm 300 short» בלי המשך, «I'm 300 short on the payment / for the invoice», וכל «נשאר / נותר» (שארית 907).
# מנהל 909 (מבקר 685, שארית 907): «לשלם» עם מושא שאינו החוב — «חסר לי 300 לשלם את השכירות / את החשמל / על הגן»,
# «I'm 300 short to pay the rent / my bills». המושא נבדק ברשימה הפוכה: כל מה שאינו החוב / התשלום / שירות של העסק ⇒
# הוצאה אחרת של הלקוח. «לשלם את החשבון» סתם נשאר יתרה (אולי החשבון אצל העסק); «את חשבון החשמל» — הוצאה אחרת.
_PAY_OTHER_HE_909 = (
    r"ל(?:שלמ|כסות|ממנ)\s+(?:גמ\s+)?(?:את|על)\s+(?:חשבונ\s+ה?(?:חשמל|מימ|גז|ארנונה|טלפונ|אינטרנט|סלולר|ו?ועד)"
    r"|(?!ה?(?:חוב|חשבונ|יתר|שאר|סכומ|תשלומ|כל(?![\w])|כול|מלוא|קבל|עסק|שירות|טיפול|הזמנ|עבוד|פרויקט|מוצר|שיעור|חוג|קורס|מנוי"
    r"|חלק|כספ|עמל|ריבית|הפרש|מקדמ|חיוב|דרישה|עניינ|דבר|זה(?![\w])|זאת|מה(?![\w])|שלכ|לכמ)|כמ(?![\w])|כנ(?![\w]))\w{3,})")
_SHORT_EN_PAY_909 = (
    r"to\s+(?:pay|cover|afford)\s+(?:for\s+)?(?:(?:the|my|our)\s+(?!(?:payments?|bill|invoices?|debt|balance|amount|total|sum|rest|remainder"
    r"|remaining|whole|full|entire|one|account|fee|charge|order|service|session|lesson|treatment|subscription|membership|course|class"
    r"|thing|difference|last|other|same)\b)[a-z]{3,}|(?:rent|bills|groceries|tuition|utilities|electricity|taxes|daycare|childcare)\b)")
_SHORT_HE_HEAD_907 = _c(r"^(?:ו|ש)?חסר\w{0,2}\s+(?:לי|לנו)\s")
_SHORT_HE_TAIL_907 = _c(
    r"\s*(?:כרגע\s+|עכשיו\s+|עדיינ\s+)?(?:" + _PAY_OTHER_HE_909 + r"|ל(?!שלמ|תשלומ|סגור|סגיר|העביר|העבר|הסדיר|הסדר|השלי|השלמ|כיסוי|כסות|גמור|סיומ|מלוא|כל(?![\w])"
    r"|חוב|חשבונ|יתר|סכומ|קבל|כמ(?![\w])|כ(?![\w])|כנ(?![\w])|עסק|זה(?![\w])|צער|דעת|פי(?![\w])|פחות|עכשיו|בינתיי|ערכ|גמרי|מרות|כאורה)\w{2,}"
    r"|(?:ה(?:חודש|שבוע|יומ)|עד\s+\w+|בחשבונ(?:\s+ה?בנק)?|בבנק|בכיס|בארנק|בעו\"ש)(?![\w]))")
_SHORT_EN_HEAD_907 = _c(r"\b(?:i\s*['’]?\s*m|i\s+am|we\s*['’]?\s*re|we\s+are)\s+(?:now\s+|still\s+|currently\s+|about\s+|around\s+|like\s+)*$")
_SHORT_EN_TAIL_907 = _c(
    r"\s+(?:(?:for|on)\s+(?!(?:(?:the|this|that|my|our|your)\s+)?(?:payment|bill|invoice|debt|balance|amount|total|sum|one)\b"
    r"|(?:it|this|that|you|now|sure)\b(?!\s+(?:month|week|year)))(?:my\s+|our\s+|the\s+)?[a-z]{3,}"
    r"|(?:this|next)\s+(?:month|week|year)\b|(?:until|till|before)\s+\w+|in\s+(?:my|our|the)\s+(?:bank|account|pocket|wallet)\b"
    r"|at\s+the\s+end\s+of\s+the\s+month\b"
    r"|" + _SHORT_EN_PAY_909 + r")")
# מנהל 909 (מבקר 685 · DDDDDDDDDDDDDDDDD 🔴, שארית 907): «נשאר / נותר לי 300 לחגים / לקניות / לסוף החודש / בכיס» — הכסף
# שנשאר ללקוח, לא יתרת החוב. תבנית אחת מלאה (פועל + «לי / לנו» + סכום + מטרה אישית), משמשת גם את 899 וגם את 905.
# נשאר יתרה (ננעל בבדיקות): «נשאר לי 300» בלי המשך, «נשאר 300 לחגים» בלי «לי», «נשאר לי לשלם 300», «נשאר לי 300
# לשלם / לכם / לסגירת החוב», וכל דחייה בזמן — «נשאר לי 300 לחודש הבא / לשבוע הבא / למחר / ליום ראשון / ל-10 בחודש /
# עד יום ראשון» (כאן «נשאר» = נשאר לשלם, בשונה מ«חסר»).
_LEFT_PERSONAL_909_RX = _c(
    r"(?<![\w])(?:ו|ש)?(?:נשאר|נותר)\w{0,2}\s+(?:לי|לנו)\s+(?:עוד\s+|רק\s+|בקושי\s+)?(?:כ-?\s*)?(?:₪\s*)?\d[\d,.]*\s*(?:₪|ש\"ח|שח|שקלים|שקל)?"
    r"\s*(?:כרגע\s+|עכשיו\s+|בקושי\s+)?(?:" + _PAY_OTHER_HE_909
    + r"|ל(?!\d|-|שלמ|תשלומ|סגור|סגיר|העביר|העבר|הסדיר|הסדר|השלי|השלמ|כיסוי|כסות|גמור|סיומ|מלוא|כל(?![\w])"
    r"|חוב|חשבונ|יתר|סכומ|קבל|כמ(?![\w])|כ(?![\w])|כנ(?![\w])|עסק|זה(?![\w])|צער|דעת|פי(?![\w])|פחות|עכשיו|בינתיי|ערכ|גמרי|מרות|כאורה"
    r"|חודש|שבוע|מחר|אחר|המשכ|פעמ|עוד|יומ|שנה|תחיל|אמצע|תאריכ|ראשונ|שני(?![\w])|שלישי|רביעי|חמישי|שישי|שבת(?![\w])|בוקר|ערב(?![\w])|עתיד|קרוב)\w{2,}"
    r"|(?:בחשבונ(?:\s+ה?בנק)?|בבנק|בכיס|בארנק|בעו[\"״”]?ש|בעובר\s+ושב|בחי?סכונ(?:ות)?|בכרטיס"
    # מנהל 927 (מבקר 699 · RRRRRRRRRRRRRRRRR, שארית 925): אפליקציות-תשלום אישיות ומזומן — «נשאר לי 300 בביט / בפייבוקס / במזומן».
    # מנהל 929 (מבקר 701 · TTTTTTTTTTTTTTTTT, שארית 927): ארנקים דיגיטליים — «בגוגל פיי / באפל פיי / בסמסונג פיי / ב-GPay».
    r"|בביט|בפיי\s?בוקס|בפיי\s?פא?ל|בפפר|במזומנ|ב-?(?:גוגל|אפל|סמסונג)\s?פיי|ב-?\s?(?:(?:google|apple|samsung)\s?pay|g\s?pay)"
    # מנהל 931 (מבקר 703 · VVVVVVVVVVVVVVVVV, שארית 929): עוד ארנקים בשמם, וכלל: «ב<משהו> שלי / שלנו» הוא מקום של הלקוח,
    # אלא אם שם-העצם הוא החוב עצמו («בחשבונית שלי», «בחוב שלי», «ביתרה שלי», «בתשלומים שלי»).
    r"|ב-?(?:גוגל|אפל|סמסונג)\s?(?:וולט|קאש|ווא?לט)|ב-?וו?ייז|בוונמו|בונמו|ברבולוט|בזל(?![\w])|בקאש\s?אפ"
    r"|ב-?\s?(?:(?:google|apple|samsung)\s?(?:wallet|cash)|wise|paypal|venmo|zelle|revolut|cash\s?app|paybox|bit)"
    r"|ב-?(?!חשבונית|חוב|יתר|תשלומ|הסדר|הזמנ|עסקה|חיוב|קבל|סכומ|צד(?![\w])|חלק)[\w\"״”'-]{2,}(?:\s+(?!אצל|של(?![יוהמנ\w]))[\w\"״”'-]+){0,2}?\s+(?:שלי|שלנו))(?![\w])(?!\s+(?:(?:שלי|שלנו)\s+)?(?:אצלכ|אצלכמ|אצלכנ|שלכ|שלכמ|שלכנ)(?![\w])))")


def _personal_left_909(clause: str, start: int) -> bool:
    """«נשאר לי 300 לחגים» — מה שנשאר בכיס של הלקוח, לא יתרת החוב."""
    return bool(_LEFT_PERSONAL_909_RX.match(clause, start))


def _personal_shortfall_907(clause: str, m: re.Match, e: int) -> bool:
    """ההתאמה של «כמה נשאר» היא מחסור כספי אישי («חסר לי 300 לשכר דירה», «I'm 300 short for rent») ולא יתרת חוב."""
    head, tail = m.group(0), clause[m.end():m.end() + 40]
    # מנהל 912: מטבע אחר אחרי הסכום («חסר לי 300 דולר לשכר דירה») אינו חלק מההתאמה ⇒ מדלגים עליו לפני בדיקת המטרה
    tail = re.sub(r"^\s*(?:דולר\w*|יורו|אירו|euros?|eur|€)(?![\w])", "", tail)
    if _SHORT_HE_HEAD_907.search(head):
        return bool(_SHORT_HE_TAIL_907.match(tail))
    if re.search(r"\bshort\b", head, re.I) or re.match(r"\s*short\b", clause[m.end():m.end() + 8], re.I):
        return bool(_SHORT_EN_HEAD_907.search(clause[:m.start()]) and _SHORT_EN_TAIL_907.match(clause[m.end():m.end() + 48]))
    return False


# מנהל 906 (מבקר 682 · AAAAAAAAAAAAAAAAA 🔴, שארית 899): הלקוח מצהיר שהיתרה **קיימת** — «שילמתי, יש עוד 300 לשלם»,
# «שילמתי, יש עוד יתרה», «I paid, there's still a balance», «I paid, still a balance of 300» — ונרשם 1,200 מלא +
# השהיה. 899 הכיר רק פועל-שארית («נשאר / נותר / still owe / left»); כאן האות הוא «יש עוד / עדיין» + שם-חוב, או
# «still a balance». לא אות (ננעל בבדיקות): שאלה («יש עוד יתרה?», «למה יש עוד יתרה», «why is there still a
# balance») — הלקוח תמה, לא מצהיר; ציטוט של הצד השני («אתם אומרים שיש עוד יתרה», «it says there's still a balance»);
# תנאי («אם יש עוד יתרה תגידו», «if there's still a balance»); שלילה («אין עוד יתרה», «there isn't still a balance»).
_REM_EXIST_HE_906 = (r"(?<![\w])(?:ו|ש)?(?:יש|ישנ[הו])\s+(?:לי\s+|לנו\s+|שמ\s+)?(?:עוד|עדיינ)\s+(?:לי\s+|לנו\s+)?"
                     r"(?:(?:כ-?\s*)?(?:₪\s*)?\d[\d,.]*\s*(?:₪|ש\"ח|שח|שקלים|שקל)?\s+(?:לשלמ|לתשלומ|להעביר|לסגור|להסדיר|פתוח\w*)"
                     r"|יתרה(?![\w])|חוב(?![\w])|סכומ\s+(?:פתוח|לתשלומ)|(?:מה|משהו|קצת|כספ)\s+לשלמ)")
_REM_EXIST_EN_906 = (r"\bstill\s+(?:a|an|some)\s+(?:small\s+|open\s+|outstanding\s+|remaining\s+|unpaid\s+)?(?:balance|amount|debt|sum)\b"
                     r"|\bthere(?:'s|’s|\s+is)\s+(?:a|an|some)\s+(?:small\s+|open\s+|outstanding\s+|remaining\s+|unpaid\s+)?"
                     r"(?:balance|amount)\s+(?:still\s+)?(?:left|remaining|outstanding|open|due|unpaid|of\s+[\d₪$])")
_REM_EXIST_SKIP_906 = (r"(?<![\w])(?:ו|ש)?(?:למה|מדוע|איכ|האמ|אמ|אולי|כאילו|אומר\w*|אמר\w*|טוענ\w*|כתוב\w*|כתבת\w*|רשומ\w*|מופיע\w*|מראה|מראימ|לפי|לטענת\w*"
                       r"|לא\s+(?:נכונ|יכול|ייתכנ|הגיוני)|אינ|איפה)(?![\w])"
                       r"|\b(?:why|how|if|whether|unless|maybe|says?|said|saying|shows?|showing|claims?|claiming|according|thinks?|told|tells?"
                       r"|is\s+there|are\s+there|isn'?t|is\s+not|not|no\s+longer|never|can'?t|cannot|shouldn'?t|should\s+not|wrong)\b")
_REM_AMOUNT_HE_906_RX = _c(
    r"(?<![\w])(?:ו|ש)?(?:יש|ישנ[הו])\s+(?:לי\s+|לנו\s+|שמ\s+)?(?:עוד|עדיינ)\s+(?:לי\s+|לנו\s+)?(?:כ-?\s*)?"
    r"(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|ש\"ח|שח|שקלים|שקל|nis|ils|shekels?|dollars?|usd|\$)?"
    r"\s+(?:לשלמ|לתשלומ|להעביר|לסגור|להסדיר|פתוח\w*)")
_REM_AMOUNT_EN_906_RX = _c(
    r"\b(?:balance|amount|debt|sum)\s+(?:of|is|:)\s*(?:only\s+|just\s+|about\s+|around\s+)?"
    r"(₪|\$|nis\s*|ils\s*)?" + _PAID_NUM + _PAID_FRAC + r"\s*(₪|nis|ils|shekels?|dollars?|usd|\$)?")


_REM_EXIST_HE_906_RX = _c(_REM_EXIST_HE_906)
_REM_EXIST_EN_906_RX = _c(_REM_EXIST_EN_906)
# מנהל 908 (מבקר 684 · CCCCCCCCCCCCCCCCC 🔴, רגרסיה של 906): «שילמתי, יש לי עוד יתרה בכרטיס», «יש עוד יתרה בחשבון
# הבנק», «יש עוד חוב לביטוח לאומי», «יש לי עוד חוב למכולת», «there's still a balance in my account / on the gift
# card» — היתרה / החוב שייכים למקום אחר, ו-906 קרא אותם כיתרת החוב לעסק. צד שלישי = שם-החוב + **מקום כספי של הלקוח**
# (רשימה סגורה: כרטיס, בנק, חשבון הבנק / החשבון שלי, ארנק, כיס, עו"ש, אפליקציית תשלום) או «חוב ל<נושה שאינו העסק>».
# נשאר יתרה (ננעל בבדיקות): «יש עוד יתרה» / «יש עוד חוב» בלי המשך, «יתרה בחשבון» סתם (אולי החשבון אצל העסק),
# «יתרה בחשבון שלי אצלכם», «יתרה בחשבונית», «חוב לכם / לעסק / לשלם / לצערי», «a balance on the account / on my
# account / on the invoice», «in my account with you», «a debt to you». הכלל של 907: כשלא ברור — יתרה.
_THIRD_HE_TAIL_908 = _c(
    r"\s+(?:(?:קטנה|גדולה|קטנ|גדול|יפה|מספיק\w*|זכות|חיובית|שלילית)\s+)?(?:(?:שלי|שלנו)\s+)?"
    r"(?:ב(?:כרטיס\w*|בנק\w*|ארנק\w*|כיס\w*|עו\"ש|עוש|ביט|פייבוקס|פייפאל|פלאפונ|סימ|תו(?![\w])|גיפט\s*קארד|אשראי|ויזה|מקס|כאל|ישראכרט"
    r"|חשבונ\s+(?:ה?בנק\w*|ה?עו\"ש|ה?עוש|ה?חיסכונ|שלי|שלנו)(?![\w]))(?!\s+(?:אצלכ|אצלכמ|אצלכנ|שלכ|שלכמ|שלכנ|אצל\s+ה?עסק)(?![\w])))")
# מנהל 910 (מבקר 686 · EEEEEEEEEEEEEEEEE 🔴, שארית 908): «I paid, I still owe the bank / my landlord / my mom / the city /
# the electric company 300», «שילמתי, יש לי עוד חוב לחברת החשמל», «שילמתי, נשאר לי חוב לבנק» — החוב הוא לנושה אחר,
# ו-899 / 908 קראו אותו כיתרת החוב לעסק. שלושה תיקונים, כל אחד נכתב פעם אחת: (א) «חוב לחברת ה<תשתית>» (רשימה סגורה:
# חשמל, גז, מים, ביטוח, אשראי, טלפון…) הוא נושה אחר — «חוב לחברה» סתם נשאר יתרה (אולי העסק); (ב) «נשאר / נותר (לי)
# חוב» + אותו זנב-נושה של 908; (ג) «still owe» + נמען: «the <מוסד מרשימה סגורה>» או «my / our <מישהו>» שאינו שם-חוב
# («my share / part / balance / bill / last payment» נשארים יתרה). «still owe you / the company / the clinic / 300»
# נשארים יתרה, וכך גם «the bank transfer fee» (המוסד הוא תואר של עמלה). הכלל של 907: כשלא ברור — יתרה.
_UTILITY_CO_HE_910 = (r"לחברת\s+ה?(?:חשמל|גז|מימ|ביטוח|אשראי|טלפונ|סלולר|כבלימ|אינטרנט|ליסינג|תקשורת|ניהול|גבייה)(?![\w])"
                      r"|ל(?:תאגיד\s+ה?מימ|ועד\s+ה?בית|בעל\s+ה?(?:בית|דירה)|בעלת\s+ה?(?:בית|דירה))(?![\w])")
_OWE_THIRD_EN_910 = _c(
    r"\s+(?:(?:the|a|an)\s+(?:(?:local|city|state|national|tax|electric(?:ity)?|power|gas|water|phone|cell(?:ular)?|mobile|internet"
    r"|cable|insurance|credit\s+card|utility|utilities|leasing|mortgage|loan|collection)\s+)?"
    r"(?:bank|city|municipality|council|government|state|irs|tax(?:es|man)?\s*(?:authority|office)?|landlord|landlady|insurance"
    r"|electric(?:ity)?\s+(?:company|bill)|power\s+company|gas\s+company|water\s+company|phone\s+company|cable\s+company"
    r"|internet\s+(?:company|provider)|insurance\s+company|credit\s+card(?:\s+company)?|utility\s+company|utilities"
    r"|mortgage(?:\s+company)?|leasing\s+company|loan\s+company|collection\s+agency|court|school|university|kindergarten|daycare|garage|supermarket|grocery(?:\s+store)?)\b"
    r"|(?:my|our)\s+(?!(?:own\s+)?(?:share|part|portion|half|balance|bill|debt|dues?|fees?|payments?|invoices?|installments?|instalments?|rest|remainder"
    r"|remaining|last|final|first|second|next|other|full|whole|entire|account|tab|subscription|membership|order|treatments?|lessons?"
    r"|sessions?|course|class(?:es)?|appointments?|deposit|down\s*payment|outstanding|unpaid|usual|monthly|weekly|annual|yearly)\b)[a-z]{2,})"
    r"(?!\s+(?:transfer|wire|fees?|charges?|commission|payments?|details|part|share)\b)"
    r"(?!.{0,24}\b(?:with\s+you|at\s+your|with\s+your|of\s+yours)\b)")


def _owe_third_party_910(clause: str, m: re.Match) -> bool:
    """פועל-השארית של 899 מדבר על חוב לנושה אחר («still owe my landlord», «נשאר לי חוב לבנק»), לא על החוב לעסק."""
    word, tail = m.group(0), clause[m.end():m.end() + 64]
    if re.search(r"\bowe$", word, re.I):
        return bool(_OWE_THIRD_EN_910.match(tail))
    if re.search(r"חוב$", word):
        return bool(_THIRD_HE_CREDITOR_908.match(tail))
    return False


_THIRD_HE_CREDITOR_908 = _c(
    r"\s+(?:(?:קטנ|גדול|ישנ|אחר|נוספ)\w{0,2}\s+)?(?:גמ\s+)?(?:" + _UTILITY_CO_HE_910 + r"|ל(?!כמ(?![\w])|כ(?![\w])|כנ(?![\w])|עסק|חבר[הת]|שלמ|תשלומ|סגור|סגיר|הסדיר|הסדר|העביר|העבר"
    r"|השלי|השלמ|צער|פי(?![\w])|דעת|פחות|כאורה|מרות|א(?![\w])|עת\s|בינתיי|גמרי|זה(?![\w])|כל(?![\w])"
    r"|חשבונ|חוב|יתר|קבל|שנ[הת]|חודש|שבוע|תקופ|שירות|טיפול|הזמנ|עבוד|פרויקט|מוצר|שיעור|חוג|קורס|מנוי)\w{2,}"
    r"|ב(?:בנק\w*|כרטיס\w*|מכולת|סופר|חנות\s+אחרת|עו\"ש|עוש|ארנונה|אשראי)|אצל\s+(?!כמ(?![\w])|כ(?![\w])|כנ(?![\w])|ה?עסק)\w{2,})")
_THIRD_EN_TAIL_908 = _c(
    r"\s+(?:(?:in|on|at|with)\s+(?:(?:my|our|the|a|an)\s+)?(?:own\s+)?(?:bank|credit\s+card|debit\s+card|gift\s+card|card|wallet|paypal|bit"
    r"|venmo|savings|checking|current\s+account|bank\s+account|phone|sim|visa|mastercard|voucher|store\s+credit|pocket)\b"
    r"|in\s+(?:my|our)\s+(?:own\s+)?account\b"
    r"|(?:to|with)\s+(?!you\b|your\b|u\b|ya\b|pay\b|be\b|settle\b|close\b|cover\b|clear\b|transfer\b|send\b)(?:(?:the|my|our|a|an)\s+)?[a-z]{3,})"
    r"(?!.{0,24}\b(?:with\s+you|at\s+your|with\s+your|of\s+yours)\b)")


# מבקר 715 (HHHHHHHHHHHHHHHHHH 🔴, שארית 910): סכום **לפני** נמען-צד-שלישי — «I paid, 300 owed to the bank», «I still owe
# 300 to my landlord», «שילמתי, 300 עוד בחוב לבנק», «נשאר לי 300 לשלם לעירייה» — נקרא כיתרה אצלנו. פסוקית-יתרה (בלי פועל
# תשלום-עבר) שמסתיימת בנמען של 908 / 910 נמחקת לפני מפענח-היתרה. «…to you», «…לשלם לכם» — הנמען הוא העסק, נשאר יתרה.
_REM_TO_THIRD_EN_715_RX = _c(r"\b(?:owed|owing|due|owe(?:\s+(?:you\s+)?\S+)?)\s+(?:still\s+)?to(?=" + _OWE_THIRD_EN_910.pattern + ")")
_REM_TO_THIRD_HE_715_RX = _c(r"(?<![\w])(?:לשלמ|בחוב|חייב\w*|חוב)(?=" + _THIRD_HE_CREDITOR_908.pattern + ")")


def _drop_third_party_rem_715(t: str) -> str:
    if not re.search(r"\d", t):
        return t
    out, start = [], 0
    for sep in [*_REST_SEP_847_RX.finditer(t), None]:
        end = sep.start() if sep else len(t)
        clause = t[start:end]
        if (re.search(r"\d", clause) and not _REST_PAST_847_RX.search(clause)
                and (_REM_TO_THIRD_EN_715_RX.search(clause) or _REM_TO_THIRD_HE_715_RX.search(clause))):
            clause = " "   # כל הפסוקית עוסקת בחוב לנושה אחר
        out.append(clause + (sep.group(0) if sep else ""))
        start = sep.end() if sep else end
    return "".join(out)


def _third_party_balance_908(part: str, m: re.Match) -> bool:
    """ההצהרה «יש עוד יתרה / חוב» מדברת על מקום כספי אחר של הלקוח או על נושה אחר, לא על החוב לעסק."""
    word, tail = m.group(0), part[m.end():m.end() + 48]
    if re.search(r"יתרה$", word):
        return bool(_THIRD_HE_TAIL_908.match(tail))
    if re.search(r"חוב$", word):
        return bool(_THIRD_HE_CREDITOR_908.match(tail))
    if re.search(r"\b(?:balance|amount|sum)$", word, re.I):
        mm = _THIRD_EN_TAIL_908.match(tail)
        return bool(mm and not re.match(r"\s+(?:to|with)\b", tail, re.I))
    if re.search(r"\bdebt$", word, re.I):
        return bool(_THIRD_EN_TAIL_908.match(tail))
    return False


def _rem_exist_parts_906(t: str) -> list[str]:
    """חלקי המשפט שבהם הלקוח מצהיר שעדיין קיימת יתרה (לא שאלה, לא ציטוט, לא תנאי, לא שלילה)."""
    out: list[str] = []
    for sm in re.finditer(r"[^.!?;\n]+(?:\.(?=\d)[^.!?;\n]*)*([.!?;\n]*)", t):
        if "?" in sm.group(1):
            continue
        for part in re.split(r",(?!\d)|(?<![\w])(?:אבל|אכ)(?![\w])|\bbut\b", sm.group(0)):
            if _s(_REM_EXIST_SKIP_906, part):
                continue
            hits = [m for rx in (_REM_EXIST_HE_906_RX, _REM_EXIST_EN_906_RX) for m in rx.finditer(part)]
            if any(not _third_party_balance_908(part, m) for m in hits):   # מנהל 908: «יתרה בחשבון הבנק» אינה יתרת החוב
                out.append(part)
    return out


_REM_DENIED_911 = r"(?<![\w])(?:ו|ש)?לא\s+(?:נשאר|נותר|חסר)|\b(?:nothing|not|no)\s+(?:is\s+)?(?:left|remaining|missing|short|outstanding)\b"


def _declared_only_911(t: str) -> str:
    """הטקסט בלי משפטי שאלה ובלי חלקים שהם תנאי / ציטוט / שלילה — מה שנשאר הוא מה שהלקוח מצהיר בעצמו.
    אותו פיצול ואותה רשימת דילוג של `_rem_exist_parts_906`."""
    out: list[str] = []
    for sm in re.finditer(r"[^.!?;\n]+(?:\.(?=\d)[^.!?;\n]*)*([.!?;\n]*)", t):
        if "?" in sm.group(1):
            continue
        for part in re.split(r",(?!\d)|(?<![\w])(?:אבל|אכ)(?![\w])|\bbut\b", sm.group(0)):
            if _s(_REM_DENIED_911, part):
                continue
            # מנהל 917 (מבקר 692 · KKKKKKKKKKKKKKKKK 🔴, רגרסיה של 915): מילת תנאי / ציטוט מבטלת רק את מה שבא **אחריה**.
            # «חסר 300 ואם תרצו אשלים מחר» / «חסר 300 — כתוב לי בחשבונית» — ההצהרה שלפני המילה נשארת הצהרה; קודם כל
            # החלק נזרק, ונרשם תשלום מלא. «אם חסר 300 תגידו» / «כתוב שחסר 300» — המילה לפני הסכום ⇒ לא נשאר דבר.
            m = _s(_REM_EXIST_SKIP_906, part)
            out.append(part[:m.start()] if m else part)
    return " ; ".join(o for o in out if o.strip())


# מנהל 916 (מבקר 691 · JJJJJJJJJJJJJJJJJ 🔴): תשלומים שנותרו זוהו רק בתבנית «נשארו עוד 2 תשלומים» (פועל-שארית + ספרה,
# דרך 899). «I paid, 2 installments left» / «one more installment left» / «2 installments still missing» / «שילמתי, יש
# עוד 2 תשלומים» / «חסרים עוד 2 תשלומים» / «נשארו עוד שני תשלומים» ⇒ נרשם 1,200 מלא + השהיית תזכורות, אף שהלקוח עצמו
# אמר שנשארו תשלומים. כאן דקדוק אחד: פועל-קיום / שארית × כמות (ספרה / מילה / «כמה») × «תשלומים». «יש» דורש «עוד /
# עדיין» («יש 3 תשלומים בהסדר» אינו שארית). נבדק רק על מה שהלקוח מצהיר (`_declared_only_911`): שאלה / תנאי / ציטוט /
# שלילה («יש עוד 2 תשלומים?», «אין עוד תשלומים», «no installments left») נשארים כמו קודם. תשלומים למקום אחר
# («נשארו 2 תשלומים למשכנתא», «2 payments left on my car») אינם החוב לעסק.
_INST_NUM_HE_916 = r"(?:[1-9]\d?|שני|שתי|שלושה|שלוש|ארבעה|ארבע|חמישה|חמש|שישה|שש|שבעה|שבע|שמונה|תשעה|תשע|עשרה|עשר|כמה|מספר)"
_INST_NUM_EN_916 = r"(?:[1-9]\d?|one|two|three|four|five|six|seven|eight|nine|ten|a\s+few|a\s+couple(?:\s+of)?|several|some|another|a)"
_INST_EN_916 = r"(?:installments?|instalments?|payments?)"
_INST_LEFT_916_RX = _c(
    r"(?<![\w])(?:ו|ש)?(?:(?:יש|ישנמ)\s+(?:לי\s+|לנו\s+)?(?:עוד|עדיינ)\s+(?:עוד\s+)?"
    r"|(?:נשאר|נותר)(?:ו|ימ)?\s+(?:לי\s+|לנו\s+)?(?:עוד\s+|רק\s+|עדיינ\s+)*"
    r"|חסר(?:ימ|ה|ות)?\s+(?:לי\s+|לנו\s+)?(?:עוד\s+|רק\s+|עדיינ\s+)*)"
    r"(?:" + _INST_NUM_HE_916 + r"\s+תשלומימ|תשלומ\s+(?:אחד|אחרונ|נוספ)|תשלומ(?:ימ)?)(?![\w])"
    r"(?!\s+(?:ל|על\s+ה?|ב|של\s+ה?)(?:משכנתא|רכב|אוטו|הלוואה|בנק|דירה|ליסינג|ביטוח|גנ(?![\w])|שכירות)\w*)"
    r"|\b" + _INST_NUM_EN_916 + r"\s+(?:more\s+|last\s+|final\s+|other\s+)?" + _INST_EN_916
    + r"\s+(?:(?:is|are)\s+)?(?:still\s+)?(?:left|remaining|missing|outstanding|unpaid|to\s+go|to\s+pay)\b"
    r"(?!\s+(?:on|for|with|to|at)\s+(?:my|our|the|a)\s+(?!debt|bill|invoice|balance|plan|account\s+with\s+you))"
    r"|\bstill\s+(?:have|owe|got)\s+(?:you\s+)?" + _INST_NUM_EN_916 + r"\s+(?:more\s+)?" + _INST_EN_916 + r"\b"
    r"(?!\s+(?:on|for|with|to|at)\s+(?:my|our|the|a)\s+(?!debt|bill|invoice|balance|plan|account\s+with\s+you))")


def installments_remaining_916(t: str) -> bool:
    """הלקוח מצהיר בעצמו שנשארו לו תשלומים לשלם (ספירה, לא סכום)."""
    return bool(_INST_LEFT_916_RX.search(_declared_only_911(t.translate(_FINALS))))


def installments_remaining_quote_920(t: str) -> str:
    """מנהל 920 (שארית 916 (ג)): הניסוח שבו הלקוח הצהיר שנשארו תשלומים — כלשונו, להצגה בכרטיס של בעל העסק.
    הספירה לא מומרת למספר ולא לסכום; ריק כשאין הצהרה כזו (אותו זיהוי של `installments_remaining_916`)."""
    tt = t.translate(_FINALS)   # המרת אותיות סופיות היא תו-לתו ⇒ המיקומים זהים לטקסט המקורי
    m = _INST_LEFT_916_RX.search(_declared_only_911(tt))
    if m:
        i, n = tt.find(m.group(0)), len(m.group(0))
    else:
        # «אני חייב לכם עוד 2 תשלומים» — חלקי דרך ההמרה של 913 («חייב לכם» ⇒ «נשאר»); מצטטים את מה שנכתב, לא את ההמרה
        if not _INST_LEFT_916_RX.search(_declared_only_911(_owe_you_to_rem_913(tt))):
            return ""
        o = _OWE_YOU_HE_913_RX.search(tt)
        e = re.match(r"[^,.;!?\n]{0,50}?תשלומ(?:ימ)?(?:\s+(?:אחד|אחרונ|נוספ))?(?![\w])", tt[o.start():]) if o else None
        i, n = (o.start(), e.end()) if (o and e) else (-1, 0)
    if i < 0:
        return ""
    # הטקסט מגיע לכאן כבר בלי אותיות סופיות ⇒ מחזירים אותן לציטוט (כמו 853 / 856)
    quote = " ".join(t[i:i + n].split())
    return _clip(_UNFOLD_FINALS_853_RX.sub(lambda x: _UNFOLD_FINALS_853[x.group()], quote), 60)


# מנהל 919 (מבקר 693 · LLLLLLLLLLLLLLLLL 🔴): חוסר שנכתב כאחוז או כשבר עם פועל-חוסר — «שילמתי, חסר עוד 50%» / «חסרים
# עוד 30 אחוז» / «חסר עוד רבע» / «I paid, 50% still missing» / «a quarter still missing» ⇒ נרשם 1,200 מלא + השהיה,
# בעוד «נשארו עוד 50%» / «חסר עוד חצי» כבר היו חלקי. דקדוק אחד: פועל-חוסר × (N% / N אחוז / רבע / שליש / שני שליש /
# מחצית), ובאנגלית כמות × (still) missing / short / unpaid / outstanding («נשארו N%» — כבר דרך 899). ההצהרה ⇒ חלקי, בלי סכום
# (לא ממירים אחוז לסכום). 0% ⇒ לא חוסר. מחסור אישי («חסר לי 50%») ושאלה / תנאי / ציטוט / שלילה — לא נחשבים.
_FRAC_HE_919 = r"(?:רבע|שליש|שני\s+שליש(?:ימ)?|שלושה\s+רבעימ|מחצית|חמישית|עשירית)"
_PCT_919 = r"(?:(?!0+(?:[.,]0+)?\s*(?:%|אחוז|percent|per\s*cent))\d{1,3}(?:[.,]\d+)?\s*(?:%|אחוז(?:ימ)?|percent|per\s*cent)(?![\w]))"
_PCT_FRAC_MISSING_919_RX = _c(
    r"(?<![\w])(?:ו|ש)?חסר(?:ימ|ות|ה)?\s+(?!לי\s|לנו\s)(?:עוד\s+|עדיינ\s+|רק\s+)?(?:כ-?\s*)?"
    r"(?:" + _PCT_919 + r"|[א-ת]+(?:\s+ו?[א-ת]+)?\s+אחוז(?:ימ)?(?![\w])|" + _FRAC_HE_919 + r"(?![\w])(?!\s+(?:שעה|שעות|שנה|קילו|ליטר|כוס|דקה|עמוד)))"
    r"|(?:" + _PCT_919 + r"|\b(?:a|one|two|three)\s+(?:quarters?|thirds?|fifths?|tenths?)\b)"
    r"(?:\s+of\s+(?:it|the\s+\w+))?\s+(?:is\s+|are\s+)?(?:still\s+)?(?:missing|short|unpaid|outstanding)\b"
    r"|\b(?:still\s+)?(?:missing|short)\s+(?:another\s+|about\s+)?(?:" + _PCT_919 + r"|(?:a|one|two|three)\s+(?:quarters?|thirds?)\b)")


def shortfall_fraction_919(t: str) -> bool:
    """הלקוח מצהיר שחסר אחוז / שבר מהחוב («חסר עוד 50%», «a quarter still missing»)."""
    return bool(_PCT_FRAC_MISSING_919_RX.search(_declared_only_911(t.translate(_FINALS))))


# מנהל 912 (מבקר 688 · GGGGGGGGGGGGGGGGG 🔴): החוסר זוהה רק כשהסכום בספרות. «שילמתי, חסר עוד שלוש מאות» / «נשארו עוד
# שלוש מאות» / «I paid, three hundred still missing» / «1k still missing» ⇒ נרשם 1,200 מלא + השהיה. ההמרה ממילים
# לספרות (273) רצה רק צמוד לפועל-תשלום או לעוגן חודשי. כאן: רצף מילות-מספר **צמוד לפועל-שארית** (אחריו בעברית /
# באנגלית, או לפניו באנגלית: «three hundred still missing») ⇒ ספרות, באותם תנאים של 273 (≥100 או מטבע מפורש, ולא
# לפני תשלומים / ימים / אחוז). ומכפיל-אלפים צמוד לספרות («1k», «1.5k», «2 אלף») ⇒ הסכום המלא. הכול מקומי
# ל-`stated_remainder_905` — הטקסט שרואים שאר המסלולים לא משתנה.
_REM_HEAD_HE_912 = (r"((?<![\w])(?:ו|ש)?(?:נשאר|נותר|חסר)(?:ו|ה|ימ|ות)?\s+(?:לי\s+|לנו\s+|לכמ\s+)?(?:לשלמ\s+)?(?:עוד\s+|רק\s+)?(?:כ-?\s*)?)")
_REM_WORDS_HE_912_RX = re.compile((
    _REM_HEAD_HE_912 + r"((?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)(?![\w])"
    r"(?=\s*(?P<cur>ש\"ח|שח|שקל\w*|₪)?)" + _PAID_WORDS_GUARD).translate(_FINALS))
_EN_NUMSEQ_912 = r"((?:" + _EN_NUMTOK + r")\b(?:(?:\s+and\s+|\s+|-)(?:" + _EN_NUMTOK + r")\b)*)"
_REM_WORDS_EN_AFTER_912_RX = re.compile(
    r"(\b(?:still\s+owe(?:\s+you)?|(?:left|remaining|missing|short|outstanding|balance)(?:\s+to\s+pay)?(?:\s+is|\s+of|\s+by|\s*:)?)\s+"
    r"(?:only\s+|just\s+|about\s+|around\s+)?)" + _EN_NUMSEQ_912
    + r"(?=\s*(?P<cur>shekels?|nis|ils|dollars?|bucks)?)" + _PAID_WORDS_GUARD)
_REM_WORDS_EN_BEFORE_912_RX = re.compile(
    r"((?<![\w.,$₪]))" + _EN_NUMSEQ_912
    + r"(?=\s*(?P<cur>shekels?|nis|ils|dollars?|bucks)?\s+(?:more\s+)?(?:(?:is|are)\s+)?(?:still\s+)?"
      r"(?:left|remaining|outstanding|missing|short|to\s+go|to\s+pay)\b)")
_REM_K_912_RX = _c(r"(?<![\d.,])(\d{1,3})(?:[.,](\d))?\s*(?:k(?![a-z])|אלפ(?:ימ|י)?(?![\w])|thousands?\b)")


def _rem_words_to_digits_912(t: str, min_bare: int = 100) -> str:
    """«חסר עוד שלוש מאות» ⇒ «חסר עוד 300»; «three hundred still missing» ⇒ «300 still missing»; «1k» ⇒ «1000»."""
    def rep(tok: Callable[[str], list[int | str]]) -> Callable[[re.Match[str]], str]:
        def inner(m: re.Match[str]) -> str:
            try:
                v = _words_value(tok(m.group(2)))
            except KeyError:
                return m.group(0)
            if v is None or (v < min_bare and not m.group("cur")):
                return m.group(0)
            return m.group(1) + str(v)
        return inner
    t = _REM_WORDS_HE_912_RX.sub(rep(_he_amount_tokens), t)
    if any(c.isascii() and c.isalpha() for c in t):
        t = _REM_WORDS_EN_AFTER_912_RX.sub(rep(_en_amount_tokens), t)
        t = _REM_WORDS_EN_BEFORE_912_RX.sub(rep(_en_amount_tokens), t)
    return _REM_K_912_RX.sub(lambda m: str(int(m.group(1)) * 1000 + int(m.group(2) or 0) * 100), t)


# מנהל 913 (מבקר 689 · HHHHHHHHHHHHHHHHH 🔴): «שילמתי, אני חייב לכם עוד 300» / «אני עדיין חייב לכם 300» / «אני חייבת
# לכם עוד 80» ⇒ נרשם 1,200 מלא + השהיה, בעוד «I paid, I still owe you 300» ⇒ חלקי. פועל-השארית העברי היה רק
# «נשאר / נותר / חסר». כאן: «חייב/ת/ים/ות» + סכום, כשיש לפחות סמן אחד שזה חוב **שעדיין פתוח מול העסק** — נמען
# («לכם / לך / לעסק / לחברה») או «עוד / עדיין» — נכתב מחדש ל-«נשאר עוד» ורץ בכל המסלולים הקיימים (905 / 899 / 911 /
# 912), כך ששאלה / תנאי / מילות-מספר / מטבע אחר / סכום ≥ החוב מתנהגים בדיוק כמו «נשאר עוד 300».
# לא נכתב מחדש (נשאר כמו קודם): שלילה («לא חייב לכם עוד 300»), עבר («הייתי חייב»), פסוקית-זיקה («מה שאני חייב
# לכם»), נושא שאינו הלקוח («אתם חייבים», «הוא חייב»), «חייב 300» בלי שום סמן, ונושה אחר אחרי הסכום («חייב עוד 300
# לבעל הבית» — אותו זנב-נושה של 908 / 910).
_OWE_YOU_HE_913_RX = re.compile((
    r"(?<![\w])(?P<pre>(?:עדיין|עוד)\s+)?חייב(?:ת|ים|ות)?\s+(?P<addr>(?:לכם|לך|לכן|לעסק|לחברה)\s+)?"
    r"(?P<post>(?:(?:עדיין|עוד|רק)\s+)+)?(?:כ-?\s*)?"
    r"(?=(?P<amt>(?:₪\s*)?\d[\d,.]*|(?:" + _HE_NUMTOK + r")(?:\s+ו?(?:" + _HE_NUMTOK + r"))*)(?![\w])"
    r"(?P<cur>\s*(?:₪|ש\"ח|שח|שקל\w*|דולר\w*|יורו|אירו))?)").translate(_FINALS))
_OWE_YOU_SKIP_BEFORE_913 = _c(
    r"(?:(?<![\w])(?:ו|ש)?(?:לא|איני|אינני|איננו|אינ)\s+(?:כבר\s+|באמת\s+|בטוח\w*\s+ש\w+\s+)?"
    r"|(?<![\w])(?:ש|כש)?(?:היית\w*|היינו|היה)\s+"
    r"|(?<![\w])(?:מה\s+)?ש(?:אני|אנחנו|אנו)\s+(?:עוד\s+|עדיין\s+)?"
    r"|(?<![\w])(?:אתמ|אתה|את|אתנ|הוא|היא|המ|הנ)\s+(?:עוד\s+|עדיין\s+)?)$")


def _owe_you_to_rem_913(t: str) -> str:
    """«אני חייב לכם עוד 300» ⇒ «אני נשאר עוד 300» — רק כשזה חוב שעדיין פתוח מול העסק (ראו ההערה למעלה)."""
    if "חייב" not in t:
        return t

    def rep(m: re.Match[str]) -> str:
        if not (m.group("pre") or m.group("addr") or m.group("post")):
            return m.group(0)
        if _OWE_YOU_SKIP_BEFORE_913.search(t[max(0, m.start() - 40):m.start() + len(m.group("pre") or "")]) \
                or _OWE_YOU_SKIP_BEFORE_913.search(t[max(0, m.start() - 40):m.start()]):
            return m.group(0)
        if _THIRD_HE_CREDITOR_908.match(t[m.end("cur") if m.group("cur") else m.end("amt"):][:48]):
            return m.group(0)
        return "נשאר עוד "
    return _OWE_YOU_HE_913_RX.sub(rep, t)


# מנהל 914: אחרי מספר קטן מ-100 בלי מטבע מותרת רק מילה שלא הופכת אותו לספירת חפצים («חסרות 2 קבלות», «חסרים 3
# פריטים», «missing 2 receipts» נשארים כמו קודם). רשימה סגורה במכוון — מילה לא מוכרת ⇒ לא חוסר כספי.
_SMALL_REM_OK_AFTER_914 = _c(
    r"לשלמ|לתשלומ|בלבד|עדיינ|עוד|מהחוב|מהסכומ|מהחשבונ\w*|מהיתרה|אגורות|אגורה|כי|אבל|אז|ואני|ו[אנ]\w+"
    r"|still|more|left|remaining|missing|short|outstanding|to|only|and|but|because|agorot")


# מנהל 921 (מבקר 694 · MMMMMMMMMMMMMMMMM 🔴): יתרה שנאמרת כשם-עצם בלי פועל «נשאר / יש» — «שילמתי, היתרה היא 300» /
# «יתרה של 300» / «יתרה 300 ₪» / «I paid, remaining balance of 300» / «a balance of 300 remains» ⇒ נרשם 1,200 מלא +
# השהיה, בעוד «נשארה יתרה של 300» / «there's a balance of 300» כבר היו חלקי. כאן הניסוח מומר לצורה המוכרת לפני
# `stated_remainder_905` (כמו 913) — רק כשהיתרה פותחת חלק-משפט (אחרי פסיק / «אבל» / «ו» / and / but), כדי ש«שילמתי את
# היתרה של 300» / «I paid the balance of 300» (היתרה היא מה ששולם), «אם היתרה היא 300», «כתוב שהיתרה 300», «אין יתרה
# של 300» יישארו כמו קודם. שאלה / שלילה / יתרה בבנק — מטופלים הלאה באותם כללים של «נשאר» (915 / 908).
# מנהל 922 (שארית 921 (א) + מבקר 695 · NNNNNNNNNNNNNNNNN 🔴): גם «היתרה: 300» / «balance: 300» / «balance - 300» (מפריד
# צמוד למילה), סמיכות («יתרת חוב / החוב / התשלום 300») וסכום במילים («היתרה היא שלוש מאות» / «the balance is three
# hundred» — ההמרה לספרות נעשית ב-912, שמכיר עכשיו גם «balance of / is»).
_BAL_NOUN_HE_921_RX = _c(
    r"(?<![\w])(?P<and>ו)?(?:ה?יתרה|יתרת\s+ה?(?:חוב|תשלומ))(?:\s+(?:שלי|שלנו))?"
    r"(?:\s+(?:היא|הינה|עומדת\s+על|של|לתשלומ|שנשארה|שנותרה|עכשיו|כרגע|כעת))*(?:\s*[:\-–]\s*|\s+)(?=(?:₪\s*)?\d|(?:" + _HE_NUMTOK + r")(?![\w]))")
_BAL_NOUN_EN_921_RX = _c(
    r"\b(?:(?P<and>and|but|so)\s+)?(?:(?:the|a|my|our)\s+)?(?:(?:remaining|outstanding|open|unpaid|current)\s+)?balance"
    r"(?:\s+(?:is|of|stands\s+at|due|now|still))*(?:\s*[:\-–]\s*|\s+)(?=[$₪]?\s*\d|(?:" + _EN_NUMTOK + r")\b)")
# אחרי הסכום: היתרה כבר שולמה / יתרת זכות / יתרה בבנק ⇒ זו לא יתרת חוב שנשארה
_BAL_NOUN_SKIP_AFTER_921 = _c(
    r"(?:[\d.,\s]|(?:" + _HE_NUMTOK + r"|" + _EN_NUMTOK + r")(?![\w])|ו(?=" + _HE_NUMTOK + r")|and\b|-)*(?:₪|ש\"ח|שח|שקלימ|שקל|nis|ils|shekels?|\$)?\s*(?:כבר\s+|already\s+)?"
    r"(?:ש?שולמ|ש?שילמ|ש?הועבר|ש?העבר|נסגר|סגור|לזכות|בזכות|זכות|בבנק|בחשבונ|בעו\"ש"
    r"|(?:(?:was|were|is|are|has\s+been|got)\s+)?(?:already\s+)?(?:paid|settled|cleared|sent|transferred)\b"
    r"|in\s+(?:my|our)\s+(?:favou?r|account|bank)|(?:in\s+)?credit\b)")
_BAL_NOUN_LEAD_OK_921 = _c(r"(?:\s|אז|עכשיו|כרגע|now|so|well|ok(?:ay)?)*")
# מנהל 924 (שארית 921 (ד)): «שילמתי היום היתרה 300» / «העברתי אתמול היתרה היא 300» — בלי פסיק / «ו» לפני היתרה ⇒
# נרשם 1,200 מלא + השהיה. כאן היתרה נחשבת פתח חלק-משפט גם מיד אחרי פועל-תשלום + תואר-זמן, בתנאי שהיא **מיודעת**
# («היתרה» / «יתרת החוב»): מושא מיודע דורש «את», ולכן בלי «את» זו לא «שילמתי את היתרה» אלא משפט חדש. «שילמתי היום
# יתרה של 300» (מושא לא-מיודע), «שילמתי היום את היתרה 300» ו«שילמתי היתרה 300» (בלי תואר-זמן) נשארים כמו קודם.
# באנגלית «paid today the balance of 300» הוא מושא תקין ⇒ נדרש אוגד / מפריד («the balance is 300», «balance: 300»).
# QA #34 a6 (932 «כל ביטוי-זמן»): גם יום-בשבוע / «בשבוע שעבר» / «לפני יומיים» — «שילמתי ביום ראשון היתרה 300».
_HE_TIME_ADV_935 = (r"(?:כבר|היומ|היום|אתמול|שלשומ|שלשום|הבוקר|הערב|עכשיו|כרגע|השבוע"
                    r"|ב?יומ\s+(?:ראשונ|ראשון|שני|שלישי|רביעי|חמישי|שישי|ה?שבת|[אבגדהו]['\"]?)(?:\s+(?:האחרונ|האחרון|שעבר))?"
                    r"|ב?(?:שבוע|חודש)\s+(?:שעבר|האחרונ|האחרון)|לפני\s+(?:יומיימ|יומיים|שבוע|כמה\s+ימימ|כמה\s+ימים))")
_BAL_NOUN_VERB_LEAD_HE_924 = _c(
    r"\s*(?:(?:אז|כבר|אני|אנחנו|אנו)\s+)*(?:שילמתי|שילמנו|העברתי|העברנו|שולמ|הועבר)"
    r"(?:\s+" + _HE_TIME_ADV_935 + r")+\s*")   # QA #34 a6: אותה רשימת זמנים של 935
_BAL_NOUN_VERB_LEAD_EN_924 = _c(
    r"\s*(?:(?:so|well|ok(?:ay)?)\s+)*(?:(?:i|we)(?:\s+have|'ve)?\s+)?(?:already\s+|just\s+)?(?:paid|sent|transferred)"
    r"(?:\s+(?:it|already|today|yesterday|this\s+(?:morning|week)|last\s+(?:night|week)|just\s+now|now))+\s*")
_BAL_NOUN_DEFINITE_HE_924 = _c(r"ו?(?:היתרה|יתרת\s+ה)")
_BAL_NOUN_COPULA_EN_924 = _c(r"\b(?:is|stands\s+at)\b|[:\-–]")


# מנהל 926 (מבקר 698 · QQQQQQQQQQQQQQQQQ 🟠, רגרסיה של 924): «העברתי היום היתרה 300» / «שילמתי אתמול היתרה 300» /
# «שילמתי היום היתרה של 300 שקל» — בעברית מדוברת «את» נשמטת, ולכן זה יכול להיות גם «שילמתי את היתרה» וגם «שילמתי,
# והיתרה 300». 924 הכריע «נשארו 300 ₪», לפניו הוכרע «שולם הכול» — שתי ההכרעות ניחוש. עכשיו ההמרה ל«נשאר עוד»
# אחרי פועל-תשלום + תואר-זמן דורשת בעברית **אוגד / מפריד** («היתרה היא 300», «היתרה עומדת על», «היתרה: 300») —
# כמו שנדרש באנגלית מאז 924. הצורה החשופה («היתרה 300» / «היתרה של 300») מומרת רק כש-`bare_after_verb=True`,
# ומשמשת רק את `ambiguous_balance_926` — שם בעל העסק מקבל «לא ברור אם שולמה או נשארה», בלי ניחוש.
_BAL_NOUN_COPULA_HE_926 = _c(r"(?<![\w])(?:היא|הינה|עומדת\s+על|לתשלומ|שנשארה|שנותרה|עכשיו|כרגע|כעת)(?![\w])|[:\-–]")


def _balance_after_pay_verb_924(lead: str, matched: str, hebrew: bool, bare_after_verb: bool = False) -> bool:
    """היתרה באה מיד אחרי «שילמתי היום» / «I paid today» בלי פיסוק, ואינה המושא של הפועל (ראו ההערה למעלה)."""
    if hebrew:
        return bool(_BAL_NOUN_VERB_LEAD_HE_924.fullmatch(lead) and _BAL_NOUN_DEFINITE_HE_924.match(matched)
                    and (bare_after_verb or _BAL_NOUN_COPULA_HE_926.search(matched)))
    return bool(_BAL_NOUN_VERB_LEAD_EN_924.fullmatch(lead) and _BAL_NOUN_COPULA_EN_924.search(matched))


_BAL_COMMA_AMOUNT_928_RX = _c(r"((?<![\w])(?:היתרה|יתרת\s+ה?(?:חוב|תשלום)))\s*,\s*(?=(?:₪\s*)?\d)")


# מנהל 935 (מבקר 707 · ZZZZZZZZZZZZZZZZZ 🟠): העמימות של 926 לא תלויה בסדר-המילים או ביידוע. «שילמתי היתרה היום 300»
# (תואר-הזמן אחרי היתרה) ו«שילמתי היום יתרה 300» / «העברתי אתמול יתרה של 300» (בלי ה׳) נקראו 1,200 מלא + השהיה,
# בלי תג. שתי הצורות מומרות כאן לצורה של 926 («שילמתי היום היתרה 300») — רק בתוך `ambiguous_balance_926`, כך
# שהתוצאה היא «לא ברור ⇒ לבדוק» ולא ניחוש. «שילמתי היתרה 300» (בלי תואר-זמן) ו«שילמתי היום את היתרה 300» לא משתנים.
_HE_PAY_VERB_935 = r"(?:שילמתי|שילמנו|העברתי|העברנו|שולמ|הועבר)"
_AMB_TIME_AFTER_BAL_935_RX = _c(
    r"(?<![\w])(?P<verb>" + _HE_PAY_VERB_935 + r")\s+(?:את\s+)?(?P<noun>היתרה|יתרת\s+ה(?:חוב|תשלומ|תשלום))"   # QA #34 a7: גם «את»
    r"\s+(?P<time>" + _HE_TIME_ADV_935 + r"(?:\s+" + _HE_TIME_ADV_935 + r")*)(?P<of>\s+של)?\s+(?=(?:₪\s*)?\d)")
_AMB_INDEF_BAL_935_RX = _c(
    r"(?<![\w])(?P<lead>" + _HE_PAY_VERB_935 + r"(?:\s+" + _HE_TIME_ADV_935 + r")+)\s+יתרה(?P<of>\s+של)?\s+(?=(?:₪\s*)?\d)")


# גבי מנוע (מבקר 708 · AAAAAAAAAAAAAAAAAA, שארית 935): השילוב שנשאר — «יתרה» בלי ה׳ **ותואר-זמן אחריה» («שילמתי יתרה
# היום 300»), ובאנגלית בלי מפריד («I paid the (remaining) balance today 300», «I paid balance yesterday 300») — נקרא
# 1,200 מלא. אותו דין של 926/935: מומר לצורה העמומה, ובעל העסק מקבל «לא ברור אם שולמה או נשארה». עם פסיק באנגלית
# («…today, 300») — חלקי כמו קודם (928).
_AMB_INDEF_TIME_AFTER_708_RX = _c(
    r"(?<![\w])(?P<verb>" + _HE_PAY_VERB_935 + r")\s+יתרה\s+(?P<time>" + _HE_TIME_ADV_935 + r"(?:\s+" + _HE_TIME_ADV_935
    + r")*)(?P<of>\s+של)?\s+(?=(?:₪\s*)?\d)")
_AMB_EN_BAL_TIME_708_RX = _c(
    r"\b(?P<verb>paid|sent|transferred|wired)\s+(?:the\s+)?(?:remaining\s+|outstanding\s+)?balance\s+"
    r"(?P<time>(?:today|yesterday|this\s+(?:morning|week)|last\s+(?:night|week)|already|just\s+now|now)"
    r"(?:\s+(?:today|yesterday|already|now))*)\s+(?=(?:₪|\$|nis\s*|ils\s*)?\d)")


def ambiguous_balance_926(t: str, currency: str = "ILS") -> int | None:
    """הסכום (באגורות) ב«שילמתי היום היתרה 300» — יתרה מיודעת, בלי «את» ובלי אוגד, מיד אחרי פועל-תשלום + תואר-זמן:
    לא ברור אם זו היתרה ששולמה או היתרה שנשארה. None כשהניסוח חד-משמעי (או שאין בו יתרה כזו)."""
    if stated_remainder_905(t, currency) is not None:
        return None
    # מנהל 928 (מבקר 700): «שילמתי היום היתרה, 300» — פסיק בין היתרה לסכום לא מכריע שולמה / נשארה ⇒ אותו דין
    t = _BAL_COMMA_AMOUNT_928_RX.sub(r"\1 ", t)
    # מנהל 935: סדר-מילים אחר / יתרה לא-מיודעת ⇒ אותה צורה, אותו דין
    t = _AMB_TIME_AFTER_BAL_935_RX.sub(lambda m: f"{m['verb']} {m['time']} {m['noun']}{m['of'] or ''} ", t)
    t = _AMB_INDEF_BAL_935_RX.sub(lambda m: f"{m['lead']} היתרה{m['of'] or ''} ", t)
    t = _AMB_INDEF_TIME_AFTER_708_RX.sub(lambda m: f"{m['verb']} {m['time']} היתרה{m['of'] or ''} ", t)   # מבקר 708
    t = _AMB_EN_BAL_TIME_708_RX.sub(lambda m: f"{m['verb']} {m['time']}, balance is ", t)
    return stated_remainder_905(t, currency, bare_after_verb=True) or None


def _balance_noun_to_rem_921(t: str, bare_after_verb: bool = False) -> str:
    """«היתרה היא 300» ⇒ «נשאר עוד 300» (כמו 913); «remaining balance of 300» ⇒ «there's a balance of 300» — רק בפתח חלק-משפט."""
    if "יתרה" not in t and "יתרת" not in t and "balance" not in t:
        return t
    for rx, canon in ((_BAL_NOUN_HE_921_RX, "נשאר עוד "), (_BAL_NOUN_EN_921_RX, "there's a balance of ")):
        def rep(m: re.Match[str], canon: str = canon, src: str = t) -> str:
            lead = re.split(r"[,.;!?\n]|(?<![\w])אבל(?![\w])|\bbut\b", src[:m.start()])[-1]
            if not (m.group("and") or _BAL_NOUN_LEAD_OK_921.fullmatch(lead)
                    or _balance_after_pay_verb_924(lead, m.group(0), canon == "נשאר עוד ", bare_after_verb)):
                return m.group(0)
            if _BAL_NOUN_SKIP_AFTER_921.match(src[m.end():m.end() + 60].lstrip("₪$ ")):
                return m.group(0)
            return canon
        t = rx.sub(rep, t)
    return t


# גבי מנוע (מבקר 709/710/713 · BBBBBBBBBBBBBBBBBB/CCCCCCCCCCCCCCCCCC, Grok 20.12): **סכום שמסומן כיתרה הוא לעולם לא סכום
# ששולם.** הסימון לפני הסכום («the last / other / remaining 300», «all but 300», «owe (you) 300») או אחריו («300 נשארו /
# בחוב / עוד לא / הנותרים / האחרונים / אשלם», «300 (is) still owed / due / unpaid / pending / outstanding / left», «300
# I'll pay»). קודם: «I paid, only 300 outstanding» ⇒ «שילם/ה חלק (300 ₪)» (הפוך), «שילמתי, רק 300 נשארו» ⇒ 1,200 מלא.
_REM_MARK_PRE_708 = (r"(?:\bthe\s+(?:last|other|remaining|outstanding|final)|\ball\s+but|\beverything\s+(?:but|except)"
                       r"|\bowe\s+(?:you\s+|u\s+)?(?:another\s+)?|(?<![\w])(?:חייב|חייבת|חייבימ)\s+(?:לכמ\s+|לכ\s+|לך\s+)?(?:עוד\s+))"
                       r"\s*(?:only\s+|just\s+)?(?:₪|\$|nis\s*|ils\s*)?$")
_REM_MARK_POST_708 = (r"^\s*(?:₪|ש\"ח|שח|שקלימ|שקל|nis|ils|shekels?)?\s*(?:(?:is|are)\s+)?(?:still\s+|more\s+|עוד\s+|עדיינ\s+)?"
                        r"(?:left|remaining|outstanding|owed|owing|due|unpaid|pending|missing|to\s+go|to\s+pay"
                        r"|i\s*(?:'ll|will)\s+(?:pay|send|transfer)|will\s+(?:be\s+paid|follow|come)"
                        r"|נשאר\w*|נותר\w*|חסר\w*|בחוב|פתוח\w*|לא\s+שולמ\w*|לא(?=\s*(?:$|[,.!]))|האחרונ\w*|הנותר\w*|הנוספ\w*"
                        r"|אשלמ\w*|אעביר\w*|נשלמ|נעביר|ישולמ\w*|יועבר\w*)(?![\w])")
_REM_NUM_708 = _c(r"(?<![\w.,:/])(?:ה-?|ה)?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?(?![\d:/]|\.\d)")


def remainder_marked_708(t: str, currency: str = "ILS") -> int | None:
    """סכום (באגורות) שהלקוח סימן כ**יתרה** (ראו ההערה למעלה), או None. במטבע אחר / יחידה שאינה כסף ⇒ None."""
    own = currency if currency in _PAID_CUR_RX else "ILS"
    t = t.translate(_FINALS)
    for m in _REM_NUM_708.finditer(t):
        whole = int(m.group(1).replace(",", ""))
        if whole < 10 or whole > 10_000_000 or _m(_REM_UNIT_AFTER_905, t[m.end():m.end() + 16]):
            continue
        cur = _cur_at(t, m.start(1), m.end())
        if cur is not None and cur != own:
            continue
        before = t[max(0, m.start() - 40):m.start()]
        if _s(_REM_MARK_PRE_708, before) or _m(_REM_MARK_POST_708, t[m.end():m.end() + 40]):
            if _s(r"(?<![\w])(?:לא|אינ)\s*$|\bnot\s*$|\bno\s*$", before):
                continue
            return whole * 100 + int((m.group(2) or "0").ljust(2, "0"))
    return None


_REST_REF_708 = (r"(?<![\w])(?:ה?יתרה|יתרת|השאר|שאר\s+ה\w+|האחרונ\w*|הנותר\w*)(?![\w])"
                 r"|\b(?:the\s+)?(?:rest|remainder|remaining|balance)\b|\bthe\s+(?:last|other)\b")


def _rest_clause_date_708(t: str, ctx: Context) -> tuple[date | None, bool]:
    """מבקר 710/711: פסוקית אחרי טענת התשלום שמדברת על היתרה (או על סכום-יתרה) ובה מועד — גם בלי פועל
    («השאר בסוף החודש», «ה-300 האחרונים בשבוע הבא»), וגם מועד לא-מדויק («את השאר אשלם בפברואר») ⇒ (None, True)."""
    start = 0
    clauses = []
    for sep in _REST_SEP_847_RX.finditer(t):
        clauses.append(t[start:sep.start()])
        start = sep.end()
    clauses.append(t[start:])
    for clause in clauses[1:]:
        if _REST_PAST_847_RX.search(clause) or not (_s(_REST_REF_708, clause) or remainder_marked_708(clause, ctx.currency)):
            continue
        if _s(_DISCOUNT_ASK_593, clause) or _s(r"(?<![\w])(?:אמ|בתנאי|אולי|לא|אינ\w*|בלי)(?![\w])|\b(?:if|unless|maybe|not|never|no)\b|n['’]t\b", clause):
            continue
        dd, vague = extract_date_ctx(clause, ctx)
        if dd is not None and not vague and dd >= ctx.today:
            return dd, False
        if vague:
            return None, True
    return None, False


# גבי מנוע (מבקר 709/710/713, Grok 20.12 «כלל נקי»): ניסוחי-יתרה נוספים **מנורמלים לצורה הקנונית** שהמפענח כבר מכיר
# («נשאר עוד 300» / «300 remaining») — כך שכל מסנני 907–931 (הכסף הפרטי, ארנק, בנק, צד שלישי) חלים עליהם אוטומטית,
# בלי מפענח שני: סדר הפוך («רק 300 נשארו», «300 עוד בחוב», «300 עוד לא»), «ה-300 האחרונים / הנותרים», «the last /
# other / remaining 300», «all but 300». כשאחרי הסכום בא כיס/חשבון של הלקוח («300 נשארו לי בחשבון») — לא נוגעים.
_REM_N_708 = r"(?P<n>(?:₪\s*)?\d(?:[\d,]*\d)?(?:\.\d{1,2})?(?:\s*(?:₪|ש\"ח|שח|שקלימ|שקל))?)"
_REM_N_EN_708 = r"(?P<n>(?:₪|\$|nis\s*|ils\s*)?\d(?:[\d,]*\d)?(?:\.\d{1,2})?(?:\s*(?:₪|nis|ils|shekels?|dollars?|usd))?)(?![\d])"
_REM_NOT_MINE_708 = r"(?!\s+(?:לי|לנו|אצלי|אצלנו|בחשבונ|בכיס|בארנק|בבנק)(?![\w]))"
# סדר הפוך — הסימן אחרי הסכום («רק 300 נשארו», «300 עוד בחוב», «300 עוד לא») — אינו יכול להיות מושא-התשלום
_REM_CANON_HE_708_RX = _c(
    r"(?<![\w.,:/])(?:רק\s+)?(?:(?:את\s+)?ה-?\s*)?" + _REM_N_708
    + r"\s+(?:(?:עוד|עדיינ)\s+)?(?:נשאר\w*|נותר\w*|בחוב|לא\s+שולמ\w*|לא(?=\s*(?:$|[,.!;])))(?![\w])" + _REM_NOT_MINE_708)
# QA40-C4: גם «all except 250», «the whole (amount / thing / bill) except 250», «everything apart from / other than 250»
_REM_CANON_EN_708_RX = _c(r"\b(?:all\s+(?:but|except(?:\s+for)?)|everything\s+(?:but|except(?:\s+for)?|apart\s+from|other\s+than)"
                          r"|(?:the\s+)?(?:whole|full|entire)\s+(?:amount|thing|bill|balance|invoice|sum)\s+(?:but|except(?:\s+for)?"
                          r"|apart\s+from|other\s+than))\s+" + _REM_N_EN_708)
# מנהל 953 (מבקר 774 · OOOOOOOOOOOOOOOOOOOO): המקבילה העברית — «(את) הכל / הכול / כמעט הכל חוץ מ-200 / מלבד 200 / פרט ל-200».
_REM_CANON_HE_ALL_BUT_953_RX = _c(
    # QA40-C3: גם «(את) כל הסכום / החוב / החשבון / היתרה מלבד 100»
    r"(?<![\w])(?:את\s+)?(?:כמעט\s+)?(?:ה?כו?ל|כל\s+ה(?:סכומ|חוב|חשבונ|חשבונית|יתרה|תשלומ))\s+(?:חוצ\s+מ|מלבד|פרט\s+ל)\s*-?\s*"
    + _REM_N_708 + r"(?![\d])")
# צורה מיודעת («ה-300 האחרונים», «the last 300») — יתרה רק כשאין בפסוקית שלה פועל-תשלום בעבר:
# «I paid the remaining 300» = שילם 300, לא נשארו 300.
_REM_CANON_DEF_HE_708_RX = _c(
    r"(?<![\w.,:/])(?:(?:את\s+)?ה-?\s*)" + _REM_N_708 + r"\s+(?:האחרונ\w*|הנותר\w*)(?![\w])" + _REM_NOT_MINE_708)
_REM_CANON_DEF_EN_708_RX = _c(
    r"\bthe\s+(?:last|other|remaining|outstanding|final)\s+" + _REM_N_EN_708
    + r"(?!\s*(?:invoices?|bills?|payments?|installments?|instalments?|days?|weeks?|months?|years?)\b)")


def _rem_canon_708(t: str) -> str:
    def _def(m: re.Match[str], out: str) -> str:
        lead = _REST_SEP_847_RX.split(m.string[:m.start()])[-1]
        return m.group(0) if _REST_PAST_847_RX.search(lead) else out
    t = _REM_CANON_DEF_HE_708_RX.sub(lambda m: _def(m, f"נשאר עוד {m['n']}"), t)
    t = _REM_CANON_DEF_EN_708_RX.sub(lambda m: _def(m, f"{m['n']} remaining"), t)
    t = _REM_CANON_HE_708_RX.sub(lambda m: f"נשאר עוד {m['n']}", t)
    t = _REM_CANON_HE_ALL_BUT_953_RX.sub(lambda m: f", נשאר עוד {m['n']}", t)   # מנהל 953: «הכל חוץ מ-200»
    return _REM_CANON_EN_708_RX.sub(lambda m: f", {m['n']} remaining", t)   # «all but 300» ⇒ פסוקית-יתרה נפרדת


# מבקר 714 (GGGGGGGGGGGGGGGGGG 🟠): סכום ואחריו «יותר מדי / יותר מהנדרש / מעבר לחוב / עודף», «too much / extra / more than
# needed / over» — העודף, לא התשלום. «שילמתי 1500, כלומר 300 יותר» כבר overpaid (הסכום הראשון גדול מהחוב).
_EXCESS_714_RX = _c(
    r"(?<![\w.,])(?P<n>\d(?:[\d,]*\d)?(?:\.\d{1,2})?)\s*(?:₪|ש\"ח|שח|שקלימ|שקל|nis|ils|shekels?)?\s+"
    r"(?:בטעות\s+)?(?:(?:יותר(?=\s*(?:$|[.,!?;\n]|בטעות(?![\w])))|יותר\s+(?:מדי|מידי|מהנדרש|מהחוב|ממה\s+ש(?:הייתי\s+|היה\s+|הייתה\s+)?(?:צריכ|ביקש|חייב|נדרש|מגיע)\w*|מהסכומ)|מעבר\s+ל(?:חוב|נדרש|סכומ)|עודפ|בעודפ)(?![\w])"
    r"|(?:too\s+much|extra|over(?:paid)?|more\s+than\s+(?:needed|required|necessary|owed|i\s+owed|the\s+(?:bill|invoice|debt|amount)))\b)")


# מבקר 722: תשלום-יתר בלי סכום («I overpaid» ⇒ «paid more than i owed», «שילמתי יותר מדי») — אות, בלי סכום מנוחש.
_EXCESS_NOAMT_722_RX = _c(
    r"\b(?:paid|sent|transferred)\s+(?:you\s+)?(?:more\s+than\s+(?:i\s+owed|needed|required|necessary|the\s+(?:bill|invoice|debt|amount))"
    r"|too\s+much)\b"
    r"|(?<![\w])(?:שילמתי|שילמנו|העברתי|העברנו)\s+(?:לכמ\s+|לכ\s+)?(?:יותר\s+(?:מדי|מידי|מהנדרש|מהחוב|ממה\s+ש(?:הייתי\s+)?(?:צריכ|ביקש|חייב|נדרש)\w*)"
    r"|מעבר\s+ל(?:חוב|נדרש|סכומ))(?![\w])")


# QA #36 · 722: העודף לפני הסכום — «שילמתי עודף של 150», «העברתי 150 בעודף» (כבר ב-714), «an overpayment of 150».
_EXCESS_PRE_722_RX = _c(
    r"(?:(?<![\w])(?:עודפ|תוספת|יתר)\s+של|\b(?:an\s+)?(?:overpayment|excess)\s+of)\s+(?:₪\s*)?(?P<n>\d(?:[\d,]*\d)?(?:\.\d{1,2})?)")


_PAST_PAY_LEAD_722_RX = _c(r"(?:(?<![\w])(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי)|\b(?:i|we)\s+(?:paid|sent|transferred|made))")


def _amount_to_agorot_714(n: str) -> int:
    return round(float(n.replace(",", "")) * 100)


def _paid_is_remainder_709(t: str, paid: int) -> bool:
    """מבקר 709: הסכום מופיע פעם אחת בלבד, ובפסוקית שאין בה פועל-תשלום בעבר («I paid, only 300 outstanding») —
    «I paid the remaining 300» / «שילמתי 600 ו-600 נשאר» נשארים תשלום."""
    hits = list(re.finditer(r"(?<![\d.,])" + re.escape(str(paid // 100)) + r"(?![\d])", t))
    if len(hits) != 1:
        return False
    lead = _REST_SEP_847_RX.split(t[:hits[0].start()])[-1]
    return not _REST_PAST_847_RX.search(lead)


def stated_remainder_905(t: str, currency: str = "ILS", any_currency: bool = False, min_bare: int = 100,
                         bare_after_verb: bool = False) -> int | None:
    """הסכום שהלקוח אומר שעדיין **נשאר** לשלם (באגורות), או None. שלילה («לא נשאר 300»), יחידה שאינה כסף
    («נשארו 2 תשלומים»), מטבע שאינו מטבע החוב, או מספר קטן מ-100 בלי מטבע ⇒ None.
    `any_currency` (מנהל 912): גם סכום במטבע אחר נחשב — רק כדי לדעת **שהוצהר** חוסר; הסכום עצמו לא מוצג.
    `min_bare` (מנהל 914): הסף למספר בלי מטבע (ברירת מחדל 100). 10 ⇒ גם «חסר עוד 50» נחשב — שוב רק כדי לדעת
    **שהוצהר** חוסר; סכום קטן מ-100 בלי מטבע לא מוצג לבעל העסק."""
    own = currency if currency in _PAID_CUR_RX else "ILS"
    t = _rem_words_to_digits_912(_owe_you_to_rem_913(_balance_noun_to_rem_921(_rem_canon_708(_drop_third_party_rem_715(t)), bare_after_verb)), min_bare)
    for clause in re.split(r"\.(?!\d)|[!?;\n]", t):
        if _s(_REM_NEG_899, clause):
            continue
        for rx in (_REM_AMOUNT_905_RX, _REM_AMOUNT_EN_905_RX):
            for m in rx.finditer(clause):
                e = m.end(2) if m.group(3) is None else m.end(3)
                cur = _cur_at(clause, m.start(2), e)
                if (cur is not None and cur != own and not any_currency) or _m(_REM_UNIT_AFTER_905, clause[e:e + 16]):
                    continue
                if rx is _REM_AMOUNT_905_RX and _m(r"\s*(?:₪|ש\"ח|שח|שקלים|שקל|nis|ils|shekels?)?\s*(?:אשלמ|אעביר|ששילמתי|שהעברתי)", clause[e:e + 24]):
                    continue
                if _personal_shortfall_907(clause, m, e):   # מנהל 907: «חסר לי 300 לשכר דירה» — הכיס של הלקוח
                    continue
                if rx is _REM_AMOUNT_905_RX and _personal_left_909(clause, m.start()):   # מנהל 909: «נשאר לי 300 לחגים»
                    continue
                if _personal_left_en_923(clause, m.start(), m.end()):   # מנהל 923: «300 left in my account»
                    continue
                whole = _paid_whole(m.group(2))
                if whole == 0 or whole > 10_000_000 or (cur is None and whole < min_bare):
                    continue
                if cur is None and whole < 100:   # מנהל 914: «חסרות 2 קבלות» / «missing 2 receipts» — לא כסף
                    nxt = _m(r"\s*([א-תa-z]+)", clause[e:e + 24])
                    if nxt and not _SMALL_REM_OK_AFTER_914.fullmatch(nxt.group(1)):
                        continue
                return whole * 100 + int((m.group(3) or "0").ljust(2, "0"))
    for part in _rem_exist_parts_906(t):   # מנהל 906: «יש עוד 300 לשלם» / «still a balance of 300»
        for rx in (_REM_AMOUNT_HE_906_RX, _REM_AMOUNT_EN_906_RX):
            m = rx.search(part)
            if not m:
                continue
            e = m.end(2) if m.group(3) is None else m.end(3)
            cur = _cur_at(part, m.start(2), e)
            whole = _paid_whole(m.group(2))
            if (cur is not None and cur != own and not any_currency) or whole == 0 or whole > 10_000_000 or (cur is None and whole < min_bare):
                continue
            return whole * 100 + int((m.group(3) or "0").ljust(2, "0"))
    return None


def extract_paid_amount(t: str, currency: str = "ILS") -> int | None:
    t = _amount_split_repaid_859(t)
    own = currency if currency in _PAID_CUR_RX else "ILS"
    said = {c for c, rx in _PAID_CUR_RX.items() if _s(rx, t)}
    if said and own not in said:
        return None
    if not said or said == {own}:
        comp = _paid_compound(t)
        if comp is not None:
            return comp

    def foreign(s: int, e: int) -> bool:
        c = _cur_at(t, s, e)
        return c is not None and c != own

    def summed(m: re.Match[str], g: int, base: int) -> int:
        # מנהל 717: מחוברים («600+600») — רק כשאין מכפיל-אלפים על הסכום הראשון
        scaled = _k_scaled(t, m.end(), base)
        if scaled != base:
            return scaled
        first_cur = _cur_at(t, m.start(g), m.end(g) if m.group(g + 1) is None else m.end(g + 1))
        return base + _paid_addends(t, m.end(), own, first_cur, base % 100 == 0)

    for m in _PAID_AMOUNT_RX.finditer(t):
        after = t[m.end():m.end() + 12]
        # מנהל 961: גם «העברות / הפקדות» — «העברתי 3 העברות (של 12 חודשים)» נקרא «חלק (3 ₪)»; הספירה אינה סכום
        if _m(r"\s*(?:תשלומים|העברות|הפקדות|ימים|יום|לחודש|בחודש|\.\d|/)", after):
            continue
        whole = _paid_whole(m.group(1))
        frac = int((m.group(2) or "0").ljust(2, "0"))
        if whole == 0 or whole > 10_000_000 or foreign(m.start(1), m.end(1) if m.group(2) is None else m.end(2)):
            continue
        if own == "ILS" and m.group(2) is None and _AGOROT_AFTER_843_RX.match(t, m.end()):
            return whole   # מנהל 843: «שילמתי 50 אגורות» ⇒ 0.50 ₪ (היה 50 ₪)
        return summed(m, 1, whole * 100 + frac)
    for m in _PAID_AMOUNT_EN_RX.finditer(t):
        cur = ((m.group(1) or "") + (m.group(4) or "")).strip()
        if foreign(m.start(2), m.end(2) if m.group(3) is None else m.end(3)):
            continue
        after = t[m.end():m.end() + 20]
        # «paid 2 payments», «paid 3 days ago», «sent 200 a month», «paid 1.5», «paid 10/11»
        if _m(r"\s*(?:payments?|transfers\b|deposits\b|installments?|instalments?|days?|weeks?|months?|years?|hours?|times?|messages?|emails?|"
              r"texts?|photos?|pictures?|screenshots?|(?:a|per|each|every)\s+month|monthly|\.\d|/|st\b|nd\b|rd\b|th\b|am\b|pm\b|:|"
              r"(?:out\s+)?of\s+(?:the\s+|my\s+)?\d{1,2}\s+(?:payments?|installments?|instalments?))",
              after):
            continue
        whole = _paid_whole(m.group(2))
        frac = int((m.group(3) or "0").ljust(2, "0"))
        if whole == 0 or whole > 10_000_000 or (not cur and 1990 <= whole <= 2100 and "," not in m.group(2)
                                                  and _s(r"\b(?:in|since|from)\s*$", t[:m.start(2)])):
            continue
        if own == "ILS" and m.group(3) is None and _AGOROT_AFTER_843_RX.match(t, m.end()):
            return whole   # מנהל 843: «paid 50 agorot»
        return summed(m, 2, whole * 100 + frac)
    for m in _PAID_INSTALLMENT_AMOUNT_RX.finditer(t):
        if _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20]):
            continue
        cur = ((m.group(1) or "") + (m.group(4) or "")).strip()
        whole = _paid_whole(m.group(2))
        frac = int((m.group(3) or "0").ljust(2, "0"))
        if whole == 0 or whole > 10_000_000 or (not cur and whole < 100) or foreign(m.start(2), m.end(2) if m.group(3) is None else m.end(3)):
            continue
        return whole * 100 + frac
    for m in _PAID_PARTIAL_AMOUNT_RX.finditer(t):
        cur = ((m.group(1) or "") + (m.group(4) or "")).strip()
        if foreign(m.start(2), m.end(2) if m.group(3) is None else m.end(3)):
            continue
        if _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20]) or _s(r"(?:נשאר|נותר|יתרה|left|remaining)\s*$", t[:m.start(2)]):
            continue
        whole = _paid_whole(m.group(2))
        frac = int((m.group(3) or "0").ljust(2, "0"))
        # עד 2 ספרות בלי מטבע ⇒ לא סכום («חצי, 15 בחודש», «half, 3rd»)
        if whole == 0 or whole > 10_000_000 or (not cur and whole < 100):
            continue
        return whole * 100 + frac
    # מנהל 904 (שארית 899 (ב)): «I paid the remaining 300» / «שילמתי את היתרה של 300» / «שילמתי את ה-300 שנשארו» —
    # השארית היא מושא התשלום והסכום נקוב ⇒ זה הסכום ששולם (היה: None ⇒ «ששילם/ה 1,200 ₪»). «נשאר 300» (בלי פועל
    # תשלום צמוד) ו-«I paid the rest» (בלי סכום) לא נוגעים.
    for m in _PAID_REMAINING_904_RX.finditer(t):
        cur = ((m.group(1) or "") + (m.group(4) or "")).strip()
        e = m.end(2) if m.group(3) is None else m.end(3)
        if foreign(m.start(2), e) or _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20]) or _m(
                r"\s*(?:(?:is|are|עוד|עדיינ)\s+)?(?:still\s+)?(?:left|remaining|outstanding|to\s+(?:pay|go))\b", t[m.end():m.end() + 30]):
            continue
        whole = _paid_whole(m.group(2))
        frac = int((m.group(3) or "0").ljust(2, "0"))
        if whole == 0 or whole > 10_000_000 or (not cur and whole < 100):
            continue
        return whole * 100 + frac
    # מנהל 905 (מבקר 681): «שילמתי, לא הכל, רק 900» / «I paid, not everything, only 900» / «שילמתי, רק 900» — ראו ההערה
    # מעל `_PAID_ONLY_905_RX`. אחרון בתור: כל מסלול קודם שמצא סכום — גובר.
    for m in _PAID_ONLY_905_RX.finditer(t):
        cur = ((m.group(2) or "") + (m.group(5) or "")).strip()
        e = m.end(3) if m.group(4) is None else m.end(4)
        if (_PAID_ONLY_GAP_BLOCK_905.search(m.group(1)) or _s(_PAID_NEG_BEFORE_905, t[max(0, m.start() - 24):m.start()])
                or foreign(m.start(3), e) or _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20])):
            continue
        whole = _paid_whole(m.group(3))
        frac = int((m.group(4) or "0").ljust(2, "0"))
        if whole == 0 or whole > 10_000_000 or (not cur and whole < 100):
            continue
        return whole * 100 + frac
    # מנהל 957 (שארית 954 (ב)): «שילמתי לדני 600 ש"ח» / «I paid Danny 600 nis» — ראו ההערה מעל `_PAID_GAP_BLOCK_957`.
    for rx in (_PAID_GAP_HE_957_RX, _PAID_GAP_EN_957_RX):
        for m in rx.finditer(t):
            if not (m.group(2) or m.group(5)):
                continue   # חובה מטבע — בלי מטבע המספר יכול להיות כל דבר
            e = m.end(3) if m.group(4) is None else m.end(4)
            if (_PAID_GAP_BLOCK_957.search(m.group(1)) or _PAID_ONLY_GAP_BLOCK_905.search(m.group(1))
                    or _s(_PAID_NEG_BEFORE_905, t[max(0, m.start() - 24):m.start()])
                    or foreign(m.start(3), e) or _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20])):
                continue
            whole = _paid_whole(m.group(3))
            if whole == 0 or whole > 10_000_000:
                continue
            return whole * 100 + int((m.group(4) or "0").ljust(2, "0"))
    # מנהל 960 (QA40 B2): «שילמתי במזומן לשליח 450» — ראו ההערה מעל `_PAID_METHOD_HE_960`.
    for rx in (_PAID_METHOD_REC_HE_960_RX, _PAID_METHOD_REC_EN_960_RX):
        for m in rx.finditer(t):
            rec = m.group("r1") or m.groupdict().get("r2") or ""
            if (_PAID_REC_NOT_PAYEE_960.search(rec) or _PAID_GAP_BLOCK_957.search(rec)
                    or _PAID_ONLY_GAP_BLOCK_905.search(rec)
                    or _s(_PAID_NEG_BEFORE_905, t[max(0, m.start() - 24):m.start()])
                    or foreign(m.start("n"), m.end()) or _PAID_AFTER_SKIP_RX.match(t[m.end():m.end() + 20])):
                continue
            whole = int(m.group("n").replace(",", ""))
            if whole < 100 or whole > 10_000_000:
                continue
            return whole * 100 + int((m.group("f") or "0").ljust(2, "0"))
    return None


_WEEKDAYS = {"ראשון": 6, "שני": 0, "שלישי": 1, "רביעי": 2, "חמישי": 3, "שישי": 4}


_WEEKDAYS = {k.translate(_FINALS): v for k, v in _WEEKDAYS.items()}


# מנהל 718 (מבקר 469 EEEEEEEEE): «אשלם בראשון לחודש» / «בשני לחודש» / «בראשון לחודש הבא» — מספר סודר + «לחודש» /
# «בחודש» = היום ה-1 / ה-2 בחודש, לא יום-בשבוע. היה: «ראשון» / «שני» נקראו יום ראשון / שני הקרוב ⇒ «רשמנו שהתשלום
# צפוי עד יום ראשון 13.12» ותזכורות שבועות לפני המועד שהובטח. עכשיו כמו הספרה («ב-1 לחודש»): המופע הבא של היום
# בחודש, ו«הבא» ⇒ החודש הבא. חובה מילת יחס צמודה (ב / ל / עד ה / ביום ה); «ביום ראשון בחודש הבא» (בלי ה״א) נשאר
# יום-בשבוע, ו«התשלום הראשון לחודש» לא נוגע. גם שביעי–עשירי (לא ימי-שבוע; היו שאלת-הבהרה).
_ORD_DOM = {k.translate(_FINALS): v for k, v in {"ראשון": 1, "שני": 2, "שלישי": 3, "רביעי": 4, "חמישי": 5, "שישי": 6,
                                                  "שביעי": 7, "שמיני": 8, "תשיעי": 9, "עשירי": 10}.items()}
_ORD_DOM_RX = _c(r"(?<![\w])(?:(?:ב|ל|עד ה?)-?|(?:ב|ל|עד ה?)?יום ה)(" + "|".join(_ORD_DOM) + r")\s+(?:ל|ב)(?:ה)?חודש(?![\w])"
                 r"(?:\s+(?:ה)?(הבא|הזה|הנוכחי|הקרוב)(?![\w]))?")


# מבקר 759: «אשלם בעשירי» — סודר 7–10 (שביעי–עשירי אינם ימי-שבוע) בלי «לחודש» = היום בחודש. לא «בשביעי של פסח».
_ORD_DOM_BARE_759 = _c(r"(?<![\w])(?:ב|עד ה?)-?(שביעי|שמיני|תשיעי|עשירי)(?![\w])(?!\s+(?:של|ב)\s)(?!\s+(?:פסח|סוכות|חנוכה|כיתה|קומה))"
                       r"(?:\s+(?:ל|ב)(?:ה)?חודש)?(?:\s+(?:ה)?(הבא|הזה|הנוכחי|הקרוב)(?![\w]))?")


def _next_weekday(today: date, wd: int) -> date:
    """המופע הבא של היום (לעולם לא היום עצמו)."""
    return today + timedelta(days=(wd - today.weekday()) % 7 or 7)


# מנהל 885 (מבקר 666): אחרי «שבוע הבא» — הכסף / המשכורת מגיעים («יהיה לי כסף», «יש לי את הכסף», «תהיה לנו המשכורת»).
_MONEY_ARRIVES_885 = (r"^\s*,?\s*(?:כבר\s+)?(?:יש|יהיה|תהיה|יהיו)\s+(?:לי|לנו)\s+(?:כבר\s+)?(?:את\s+)?(?:ה)?"
                      r"(?:כס[פף]\w*|משכורת|מזומנ\w*|סכומ|תשלומ)(?![\w])")
# מנהל 885: «ביום רביעי בשבוע שאחריו» — השבוע שאחרי «שבוע הבא» שנאמר קודם.
_WEEK_AFTER_885 = r"^\s*,?\s*(?:ב|של\s+(?:ה)?)?שבוע\s+(?:שאחריו|שלאחריו|שאחרי\s+זה|שלאחר\s+מכנ|שאחרי\s+כנ)(?![\w])"


# מנהל 887 (מבקר 668 MMMMMMMMMMMMMMMM 🟠, שארית 885): הלקוח אומר מתי **אין** כסף / מתי הוא יגיע, ואז נוקב ביום בשבוע —
# «השבוע אין לי כסף, אשלם ביום שלישי» / «no money this week, I'll pay tuesday» נרשמו ליום של **השבוע** (השבוע שאין בו
# כסף); «בחודש הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ שלישי הקרוב. עכשיו: «השבוע אין כסף» ⇒ היום בשבוע הבא; «בחודש הבא
# יהיה כסף» ⇒ המופע הראשון של היום בחודש הבא. רשימה סגורה של ניסוחים; שלילה («גם בחודש הבא לא יהיה»), חלופה / פיצול,
# או «שבוע הבא» מפורש (881 / 885 מטפלים) ⇒ ללא שינוי.
_MONEY_NOUN_887 = r"(?:(?:ה)?כס[פף]\w*|(?:ה)?משכורת|(?:ה)?מזומנ\w*|שקל|אגורה|גרוש)"
_NO_MONEY_THIS_WEEK_887 = (
    r"(?<![\w])השבוע\s+(?:(?:אני|אנחנו)\s+)?(?:(?:ממש\s+|פשוט\s+)?אינ\s+(?:לי|לנו)\s+(?:בכלל\s+)?(?:את\s+)?" + _MONEY_NOUN_887
    + r"|(?:בלי|ללא)\s+" + _MONEY_NOUN_887 + r")(?![\w])"
    r"|(?<![\w])אינ\s+(?:לי|לנו)\s+(?:בכלל\s+)?(?:את\s+)?" + _MONEY_NOUN_887 + r"\s+השבוע(?!\s+הבא)(?![\w])")
_MONEY_NEXT_MONTH_887 = (
    r"(?<![\w])(?:רק\s+)?(?:ב)?חודש\s+הבא\s*,?\s*(?:כבר\s+)?(?:יש|יהיה|תהיה|יהיו)\s+(?:לי|לנו)\s+(?:כבר\s+)?(?:את\s+)?"
    + _MONEY_NOUN_887 + r"(?![\w])"
    r"|(?<![\w])(?:יהיה|תהיה|יהיו)\s+(?:לי|לנו)\s+(?:את\s+)?" + _MONEY_NOUN_887 + r"\s+(?:רק\s+)?(?:ב)?חודש\s+הבא(?![\w])")
# מנהל 889 (מבקר 670 OOOOOOOOOOOOOOOO 🟠): עוד שני ניסוחים של אותו חלון 'month' — «בחודש הבא אקבל משכורת / ייכנס לי
# כסף» ו«החודש אין לי כסף» / «אין לי כסף החודש» (וכן I get paid next month / no money this month).
_MONEY_NEXT_MONTH_889 = (
    r"(?<![\w])(?:רק\s+)?(?:ב)?חודש\s+הבא\s*,?\s*(?:(?:אני|אנחנו)\s+)?(?:אקבל|נקבל|מקבל|מקבלת|מקבלימ|ייכנס|יכנס|תיכנס|תכנס|יגיע|תגיע)"
    r"\s+(?:(?:לי|לנו)\s+)?(?:את\s+)?" + _MONEY_NOUN_887 + r"(?![\w])"
    r"|(?<![\w])(?:אקבל|נקבל)\s+(?:את\s+)?" + _MONEY_NOUN_887 + r"\s+(?:רק\s+)?(?:ב)?חודש\s+הבא(?![\w])")
_NO_MONEY_THIS_MONTH_889 = (
    r"(?<![\w])החודש\s+(?:(?:אני|אנחנו)\s+)?(?:(?:ממש\s+|פשוט\s+)?אינ\s+(?:לי|לנו)\s+(?:בכלל\s+)?(?:את\s+)?" + _MONEY_NOUN_887
    + r"|(?:בלי|ללא)\s+" + _MONEY_NOUN_887 + r")(?![\w])"
    r"|(?<![\w])אינ\s+(?:לי|לנו)\s+(?:בכלל\s+)?(?:את\s+)?" + _MONEY_NOUN_887 + r"\s+החודש(?![\w])")
_MONEY_MONTH_EN_889 = (
    r"\b(?:i|we)\s+get\s+paid\s+(?:only\s+)?next\s+month\b|\bnext\s+month\s*,?\s+(?:i|we)\s+get\s+paid\b"
    r"|\b(?:no|don'?t\s+have(?:\s+(?:any|the))?|do\s+not\s+have(?:\s+(?:any|the))?|out\s+of|without)"
    r"\s+(?:money|cash|funds)\s+this\s+month\b"
    r"|\bthis\s+month\s*,?\s+(?:i|we)\s+(?:have\s+no|(?:don'?t|do\s+not)\s+have\s+(?:any\s+|the\s+)?)\s*(?:money|cash|funds)\b")
_NO_MONEY_THIS_WEEK_EN_887 = (
    r"\b(?:no|don'?t\s+have(?:\s+(?:any|the))?|do\s+not\s+have(?:\s+(?:any|the))?|haven'?t\s+got(?:\s+(?:any|the))?|out\s+of|without)"
    r"\s+(?:money|cash|funds)\s+this\s+week\b"
    r"|\bthis\s+week\s*,?\s+(?:i|we)(?:\s+have|'ve\s+got|\s+have\s+got)\s+no\s+(?:money|cash|funds)\b"
    r"|\bthis\s+week\s*,?\s+(?:i|we)\s+(?:don'?t|do\s+not)\s+have\s+(?:any\s+|the\s+)?(?:money|cash|funds)\b")
_MONEY_NEXT_MONTH_EN_887 = (
    r"\b(?:i|we)(?:'ll|\s+will)\s+(?:have|get)\s+(?:the\s+|my\s+|our\s+)?(?:money|cash|funds|salary|paycheck)\s+(?:only\s+)?next\s+month\b"
    r"|\bnext\s+month\s*,?\s+(?:i|we)(?:'ll|\s+will)\s+(?:have|get)\s+(?:the\s+|my\s+|our\s+)?(?:money|cash|funds|salary|paycheck)\b")


def _money_window_887(t: str) -> str | None:
    """'week' — הלקוח אמר שהשבוע אין כסף; 'month' — הכסף יגיע בחודש הבא; None — אין אמירה כזאת (או שהיא נשללה /
    מלווה בחלופה, פיצול או «שבוע הבא» מפורש). ראו ההערה מעל `_MONEY_NOUN_887`."""
    if _s(r"(?<![\w])(?:או|מקסימום|לכל המאוחר|הכי מאוחר|אם לא|ואם|אחרת|חצי|וחצי|חלק|השאר|והשאר|היתרה|והיתרה|היתר|והיתר|יתרה|שאר"
          r"|עוד|ועוד|אבל|אולי|אנסה|ננסה|בכל זאת|למרות)(?![\w])", t) or _s(r"שבוע\s+הבא(?![\w])", t):
        return None
    if re.search(r"\b(?:or|half|rest|remainder|remaining|balance|otherwise|latest|if\s+not|another|part|but|maybe|try"
                 r"|anyway|still|next\s+week)\b", t):
        return None
    if (_s(_MONEY_NEXT_MONTH_887, t) or re.search(_MONEY_NEXT_MONTH_EN_887, t) or _s(_MONEY_NEXT_MONTH_889, t)
            or _s(_NO_MONEY_THIS_MONTH_889, t) or re.search(_MONEY_MONTH_EN_889, t)):
        return None if _s(r"(?<![\w])(?:לא|גמ)\s+(?:רק\s+)?(?:ב)?חודש\s+הבא", t) or re.search(r"\bnot\s+next\s+month\b", t) else "month"
    if _s(_NO_MONEY_THIS_WEEK_887, t) or re.search(_NO_MONEY_THIS_WEEK_EN_887, t):
        return "week"
    return None


def _weekday_in_money_window_887(t: str, today: date, wd: int) -> date | None:
    """היום בשבוע `wd` בחלון שבו ללקוח יש כסף (מנהל 887), או None כשאין אמירה על חלון כזה."""
    win = _money_window_887(t)
    if win == "week":
        return _next_weekday(today, 6) + timedelta(days=(wd + 1) % 7)
    if win == "month":
        first = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)
        return first + timedelta(days=(wd - first.weekday()) % 7)
    return None


def _next_week_scopes_weekday_881(t: str) -> bool:
    """מנהל 881 (מבקר 662 GGGGGGGGGGGGGGGG 🟠): «שבוע הבא» שאינו צמוד לשם היום עדיין חל עליו — «אשלם ביום שלישי,
    לא השבוע אלא בשבוע הבא», «בשבוע הבא אני אשלם, אולי ביום רביעי», «אשלם בשבוע הבא איפשהו ביום שלישי» נרשמו ליום
    של **השבוע** (תזכורת שבוע לפני המועד שהלקוח נתן). True ⇒ היום בשבוע שייך לשבוע שמתחיל בראשון הבא.
    נשאר יום השבוע (False): «שבוע הבא» נשלל («לא בשבוע הבא») · «השבוע» נאמר בחיוב · חלופה / נסיגה / פיצול
    («או בשבוע הבא», «מקסימום», «אם לא», «חצי … וחצי», «ובשבוע הבא») · «בשבוע הבא אני בחו"ל» (לא על התשלום)."""
    hits = list(_c(r"(?:ב|ל)?(?:ה)?שבוע\s+הבא(?![\w])").finditer(t))
    if not hits:
        return False
    if _s(r"(?<![\w])(?:או|מקסימום|לכל המאוחר|הכי מאוחר|אם לא|ואם|אחרת|חצי|וחצי|חלק|השאר|והשאר|היתרה|והיתרה|היתר|והיתר|יתרה|שאר|עוד|ועוד)(?![\w])", t):
        return False
    if _s(r"(?<!לא )(?<![\w])השבוע(?!\s+הבא)(?![\w])", t):   # «השבוע, ביום שלישי» — נאמר במפורש
        return False
    for h in hits:
        before, after = t[:h.start()], t[h.end():]
        if _s(r"(?:^|[^\w])ו?לא\s+(?:של\s+)?$", before) or _s(r"(?:^|[^\w])ו(?:של\s+)?$", before) or h.group(0).startswith("ו"):
            continue
        if _s(r"(?<![\w])(?:אני|אנחנו)\s+(?!אשלם|נשלם|אעביר|נעביר|משלם|משלמת|מעביר|מעבירה)[^\s,.]+\s+$", before):
            continue   # «אני בחו"ל בשבוע הבא, אשלם ביום שלישי» — «שבוע הבא» לא על התשלום
        if _s(r"^\s*,?\s*(?:אני|אנחנו)\s+(?!אשלם|נשלם|אעביר|נעביר|משלם|משלמת|משלמים|מעביר|מעבירה|אסדר|נסדר|אסגור|נסגור|אסיים)", after):
            continue
        # מנהל 883 (מבקר 664 IIIIIIIIIIIIIIII 🟠, רגרסיה של 881): «שבוע הבא» של פסוקית אחרת לא דוחה את היום —
        # אירוע («בשבוע הבא יש לי חתונה אז אשלם ביום רביעי») או איבר שני בפיצול («600 ביום שלישי ו-600 בשבוע הבא»,
        # «ואת היתר בשבוע הבא»): התשלום (הראשון) ביום של השבוע, כמו לפני 881.
        # מנהל 885 (מבקר 666 KKKKKKKKKKKKKKKK 🟠, רגרסיה של 883): הפסוקית אינה אירוע אלא הכסף עצמו — «בשבוע הבא
        # יהיה לי כסף, אשלם ביום שלישי»: הכסף מגיע רק בשבוע הבא ⇒ היום בשבוע הבא (לא תזכורת לפני שיש כסף).
        if _s(_MONEY_ARRIVES_885, after):
            return True
        if _s(r"^\s*,?\s*(?:יש|אינ|יהיה|תהיה|יהיו|היה|מתקיימ\w*|מתחיל\w*)(?![\w])", after):
            continue
        if _s(r"(?:^|[^\w])ו-?\s*(?:את\s+)?[^\s,.]+\s+$", before):
            continue
        return True
    return False


def _next_week_scopes_weekday_en_881(t: str) -> bool:
    """כמו `_next_week_scopes_weekday_881`, באנגלית: «I'll pay next week, maybe on wednesday»,
    «on tuesday, not this week but next week». נשלל / חלופה / פיצול / «this week» בחיוב ⇒ False."""
    hits = list(re.finditer(r"\bnext\s+week\b", t))
    if not hits:
        return False
    if re.search(r"\b(?:or|half|rest|remainder|remaining|balance|otherwise|at\s+the\s+latest|latest|if\s+not|another|part)\b", t):
        return False
    if re.search(r"(?<!not )(?<!n't )\bthis\s+week\b", t):
        return False
    for h in hits:
        before, after = t[:h.start()], t[h.end():]
        if re.search(r"(?:\bnot|n't|\band|\bof|\bend\s+of|\buntil|\btill)\s+(?:the\s+)?$", before) and \
                not re.search(r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+of\s+$", before):
            continue
        if re.match(r"\s*,?\s*(?:i\s+am|i'm|we\s+are|we're)\b", after):
            continue
        return True
    return False


def _next_weekday_he(today: date, wd: int, nx: str) -> tuple[date | None, bool]:
    """מנהל 262: «שלישי הבא» כשהשלישי הזה עוד לפנינו *באותו שבוע* (ראשון–שבת) — שתי קריאות שגורות: השלישי הזה
    או של השבוע הבא. ניחוש מוקדם ⇒ תזכורת לפני המועד שהלקוח התכוון אליו (טעות בטוחה-בעצמה) ⇒ מעורפל ⇒ «עד איזה תאריך?».
    «הקרוב», בלי סיומת, או יום שכבר עבר השבוע ⇒ המופע הבא (ללא שינוי)."""
    nxt = _next_weekday(today, wd)
    if nx in ("הבא", "next") and (wd + 1) % 7 > (today.weekday() + 1) % 7:
        return None, True
    return nxt, False


def _weekday_with_day(today: date, wd: int, day: int) -> tuple[date | None, bool]:
    """מנהל 254: «ביום שלישי ה-17» / «Tuesday the 17th» — היום בחודש קובע, לא «שלישי הקרוב».
    עד 254: כלל היום-בשבוע רץ קודם ⇒ «בעצם ביום שלישי ה-17» נרשם כ-10.11 (טעות בטוחה-בעצמה, תזכורת שבוע מוקדם).
    יום בשבוע ויום בחודש לא מתאימים זה לזה (או יום לא קיים) ⇒ מעורפל ⇒ «עד איזה תאריך?» — לא מנחשים."""
    if not 1 <= day <= 31:
        return None, True
    y, m = today.year, today.month
    for _ in range(2):  # החודש הנוכחי (אם היום עוד לא עבר) או הבא
        if day > today.day or (y, m) != (today.year, today.month):
            try:
                cand = date(y, m, day)
            except ValueError:
                cand = None
            if cand is not None:
                return (cand, False) if cand.weekday() == wd else (None, True)
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return None, True


def _month_day(today: date, day: int) -> date:
    # מבקר 299🟡B: יום שלא קיים בשארית החודש («ב-30 לחודש» ב-28.2, «ב-31» ב-30.4) נצמד לסוף החודש = היום ⇒ אין
    # דחייה והתזכורת יוצאת מחר. מעכשיו: הצמדה לסוף החודש רק כשהיא עתידית; אחרת — החודש הבא («ב-31» ב-5.6 ⇒ 30.6 נשאר).
    y, m = today.year, today.month
    if day <= today.day:
        m += 1
        if m > 12:
            y, m = y + 1, 1
    cand = date(y, m, min(day, calendar.monthrange(y, m)[1]))
    if cand <= today:
        m += 1
        if m > 12:
            y, m = y + 1, 1
        cand = date(y, m, min(day, calendar.monthrange(y, m)[1]))
    return cand


# מנהל 251 (qa8): תאריכים באנגלית — «Thursday», «tomorrow morning», «on the 15th» במצב AWAITING_DATE נפלו ל«לא ברור»
# (בעל העסק קיבל כרטיס על כל לקוח שענה באנגלית מתי ישלם). רץ רק על אותיות לטיניות ⇒ טקסט עברי לא מושפע.
_EN_WD = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
_EN_NUM = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10,
           "a couple of": 2, "couple of": 2, "a couple": 2}


# מנהל 252: חודש בשם — «ב-15 בדצמבר», «עד ה-1 לינואר», «בסוף דצמבר», «the 3rd of January», «Dec 5th».
# לפני כן: בעברית ⇒ אין תאריך בכלל (כרטיס לבעל העסק / «עד מתי?» שוב); באנגלית «the 3rd of January» ⇒ 3 בדצמבר
# (החודש נבלע ע״י «the Nth») ⇒ תזכורת חודש לפני המועד שהלקוח ביקש. תאריך שעבר לפני ≤90 יום = אזכור עבר
# («שילמתי ב-10 בנובמבר»), לא הבטחה ⇒ מדלגים; ישן יותר ⇒ השנה הבאה («ב-3 בינואר» בנובמבר). חודש בלי יום ⇒ מעורפל.
_HE_MONTHS = {"ינואר": 1, "פברואר": 2, "מרצ": 3, "מרס": 3, "אפריל": 4, "מאי": 5, "יוני": 6, "יולי": 7,
              "אוגוסט": 8, "ספטמבר": 9, "אוקטובר": 10, "נובמבר": 11, "דצמבר": 12}
_HE_MON = "|".join(sorted(_HE_MONTHS, key=len, reverse=True))
_HE_DAYW = {**_NUM_WORDS, **{k.translate(_FINALS): v for k, v in {"ראשון": 1, "חמישה עשר": 15, "חמש עשרה": 15,
                                                                    "עשרים": 20, "שלושים": 30}.items()}}
# מנהל 253 (qa9 q9-17): «בעשרים ושלושה בנובמבר» ⇒ אין תאריך (רק «עשרים» לבד היה מוכר). מספרים מורכבים 11–31.
_HE_UNITS = {"אחד": 1, "אחת": 1, "שניים": 2, "שתיים": 2, "שלושה": 3, "שלוש": 3, "ארבעה": 4, "ארבע": 4, "חמישה": 5,
             "חמש": 5, "שישה": 6, "שש": 6, "שבעה": 7, "שבע": 7, "שמונה": 8, "תשעה": 9, "תשע": 9}
for _w, _v in _HE_UNITS.items():
    _HE_DAYW[("עשרים ו" + _w).translate(_FINALS)] = 20 + _v
    if _v == 1:
        _HE_DAYW[("שלושים ו" + _w).translate(_FINALS)] = 31
    if _v >= 3:   # 13–19, זכר ונקבה («שלושה עשר», «שמונה עשרה»); 11, 12 כבר ב-_NUM_WORDS
        for _suf in (" עשר", " עשרה"):
            _HE_DAYW[(_w + _suf).translate(_FINALS)] = 10 + _v
_HE_DAYW_RX = "|".join(sorted(_HE_DAYW, key=len, reverse=True))
_EN_MONTHS = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
              "september": 9, "october": 10, "november": 11, "december": 12, "jan": 1, "feb": 2, "mar": 3, "apr": 4,
              "jun": 6, "jul": 7, "aug": 8, "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
_EN_MON = "|".join(sorted(_EN_MONTHS, key=len, reverse=True))
_PAST_REF_DAYS = 90


def _named_date(today: date, mo: int, day: int | None, part: str = "") -> date | None:
    """יום בחודש בשם ⇒ המופע הקרוב. part: start/mid/end כשאין יום. None = לא חוקי או אזכור עבר."""
    for y in (today.year, today.year + 1):
        last = calendar.monthrange(y, mo)[1]
        d = day if day is not None else {"start": 1, "mid": 15, "end": last}[part]
        if mo == 2 and d == 29 and last == 28:
            d = 28  # מבקר 299🟡A: «29 בפברואר» בשנה לא-מעוברת ⇒ 28.2 של השנה, לא קפיצה ל-29.2 בעוד שנה
        if not 1 <= d <= last:
            if y == today.year and day is not None and day <= 31 and mo != 2:
                return None  # «31 בנובמבר» — לא קיים בשום שנה
            continue
        cand = date(y, mo, d)
        if cand >= today:
            return cand
        if (today - cand).days <= _PAST_REF_DAYS:
            return None
    return None


def _named_month_he(t: str, today: date) -> tuple[date | None, bool] | None:
    day_rx = r"(\d{1,2}|(?<![\w])(?:ב|ה|ל)?-?(?:" + _HE_DAYW_RX + r"))"
    m = _s(r"(?<![\d.,/])" + day_rx + r"\s*-?\s*(?:(?:ב|ל)חודש\s+|של\s+)?(?:ב|ל)?-?\s?(" + _HE_MON + r")(?![\w])", t)
    if m:
        g = re.sub(r"^(?:ב|ה|ל)?-?", "", m.group(1)) if not m.group(1).isdigit() else m.group(1)
        day = int(g) if g.isdigit() else _HE_DAYW.get(g)
        d = _named_date(today, _HE_MONTHS[m.group(2)], day) if day else None
        return (d, False) if d else None  # יום+חודש שעבר = אזכור עבר, לא «מעורפל»
    m = _s(r"(?<![\w])(?:ב|עד )?(" + _HE_MON + r")\s+(\d{1,2})(?![\d.,/])", t)
    if m:
        d = _named_date(today, _HE_MONTHS[m.group(1)], int(m.group(2)))
        return (d, False) if d else None
    m = _s(r"(?<![\w])(?:ב|עד |ל)?(תחילת|ראשית|אמצע|סופ)\s+(?:חודש\s+)?(" + _HE_MON + r")(?![\w])", t)
    if m:
        part = {"תחילת": "start", "ראשית": "start", "אמצע": "mid", "סופ": "end"}[m.group(1)]
        d = _named_date(today, _HE_MONTHS[m.group(2)], None, part)
        if d:
            return d, False
    # חודש בלי יום ⇒ מעורפל. «יוני»/«מאי» בלי מילת יחס = שם/מילה («יוני אמר», «מאי נפקא מינה»)
    m = _s(r"(?<![\w])(ב|ל|עד |מ|אחרי |לפני |לקראת |במהלכ |ה)?-?(" + _HE_MON + r")(?![\w])", t)
    if m and (m.group(1) or m.group(2) not in ("יוני", "מאי")):
        return None, True
    return None


def _named_month_en(t: str, today: date) -> tuple[date | None, bool] | None:
    m = re.search(r"\b(?:the\s+)?(\d{1,2})(st|nd|rd|th)?\s+(of\s+)?(" + _EN_MON + r")\b\.?", t)
    if m and not (m.group(4) == "may" and not (m.group(2) or m.group(3))):
        return _named_date(today, _EN_MONTHS[m.group(4)], int(m.group(1))), False  # None = אזכור עבר ⇒ לא «the Nth»
    # מנהל 253 (qa9 q9-20): «May 10» כהודעה שלמה (תשובה ל«עד מתי?») ⇒ תאריך; «may» לבד בתוך משפט נשאר מלכודת
    m = re.fullmatch(r"\W*may\s+(\d{1,2})\W*", t)
    if m:
        return _named_date(today, 5, int(m.group(1))), False
    m = re.search(r"(?:\b(on|by|until|till|before|from)\s+)?\b(" + _EN_MON + r")\b\.?\s+(?:the\s+)?(\d{1,2})(st|nd|rd|th)?\b(?![:.]\d)", t)
    if m and not (m.group(2) == "may" and not (m.group(1) or m.group(4))):
        return _named_date(today, _EN_MONTHS[m.group(2)], int(m.group(3))), False
    m = re.search(r"\b(early|beginning\s+of|start\s+of|first\s+week\s+of|mid|middle\s+of|end\s+of|late)\s*-?\s*(?:the\s+month\s+of\s+)?("
                  + _EN_MON + r")\b", t)
    if m and not (m.group(2) == "may" and m.group(1) in ("early", "late", "mid")):
        g = m.group(1)
        part = "start" if g.startswith(("early", "beginning", "start", "first")) else "mid" if g.startswith("mid") else "end"
        d = _named_date(today, _EN_MONTHS[m.group(2)], None, part)
        if d:
            return d, False
    if re.search(r"\b(?:in|by|until|till|before|after|around|during|sometime\s+in|end\s+of|early|late)\s+(?:" + _EN_MON + r")\b", t) \
            and not re.search(r"\b(?:in|by|until|till|before|after|around|during)\s+may\s+(?:be|i|we|have|not|pay)\b", t):
        return None, True
    return None


_EN_NUM_810_MAP = {**_EN_NUM, "an": 1, "eight": 8, "nine": 9, "twelve": 12, "fourteen": 14, "fifteen": 15,
                   "twenty": 20, "thirty": 30}
_EN_NUM_810 = "(?:" + "|".join(sorted((k.replace(" ", r"\s+") for k in _EN_NUM_810_MAP), key=len, reverse=True)) + ")"


_EN_ANCHOR_811 = (r"(?:today|tonight|now|tomorrow|tmrw|tmr|2morrow"
                  r"|(?:(?:this|next)\s+)?(?:coming\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
                  r"|(?:the\s+)?\d{1,2}(?:st|nd|rd|th)|(?:" + _EN_MON + r")\.?\s+(?:the\s+)?\d{1,2})\b")


def _add_offset_811(base: date, n: int, unit: str) -> date:
    """עוגן + N ימים / שבועות / חודשים (חודש קלנדרי; יום שלא קיים ⇒ סוף החודש)."""
    if unit.startswith("year"):   # מבקר 546ב
        n, unit = n * 12, "month"
    if unit.startswith("fortnight"):
        n, unit = n * 2, "week"
    if unit.startswith(("month", "חודש")):
        k = base.month - 1 + n
        y, mo = base.year + k // 12, k % 12 + 1
        return date(y, mo, min(base.day, calendar.monthrange(y, mo)[1]))
    return base + timedelta(days=n * (7 if unit.startswith(("week", "שבוע")) else 1))


# מנהל 811 (מבקר 545 · SSSSSSSSSSS 🔴): המקבילה העברית — «שבוע מיום שישי», «שבוע אחרי מחר», «שבועיים מיום ראשון»,
# «בעוד שבוע ממחר» ⇒ היה העוגן לבדו (או היום + N), בביטחון. משך + «מ» / «אחרי» + עוגן צמוד (מחר / היום / עכשיו /
# יום בשבוע / יום בחודש / D.M) ⇒ עוגן + משך. «מיום קבלת החשבונית», «אחרי שאקבל» — אינם עוגן ⇒ ללא שינוי.
_HE_WD_811 = r"(?:ראשון|שני|שלישי|רביעי|חמישי|שישי)"
_HE_OFFSET_811 = _c(
    r"(?<![\w])(?:(?P<n>\d{1,2}|" + _NUMW + r")\s+(?P<u>ימים|יום|שבועות|שבוע|חודשים)"
    r"|(?P<w>יומיים|שבועיים|חודשיים|שבוע|חודש|יום))\s+"
    r"(?:(?:אחרי|לאחר)\s+(?:ה)?|מ(?=יום\s|מחר|היום|עכשיו|ה?-?\s*\d))"
    r"(?:(?P<tom>מחר)|(?P<now>היום|עכשיו)"
    r"|(?:יום\s+)?(?P<wd>" + _HE_WD_811 + r")(?![\w])(?:\s+(?:ה)?(?P<nx>הבא|הקרוב)(?![\w]))?"
    r"|(?:ה)?-?\s*(?P<dm>\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?)(?!\d)"
    r"|(?:ה)?-?\s*(?P<d>\d{1,2})(?![\d.,/:]|\s*(?:תשלומ|ש\"?ח|₪|שקל|אלפ|ימימ|יומ|שבוע|חודש|%)))")
_HE_WD_AFTER_NEXT_811 = _c(r"(?:(?:ב|ל|עד )?יום |ב|עד ה?|ל)-?(" + _HE_WD_811 + r")\s+ש?אחרי\s+הבא(?![\w])")
_HE_DUAL_811 = {"יומיים": (2, "יום"), "שבועיים": (2, "שבוע"), "חודשיים": (2, "חודש"), "שבוע": (1, "שבוע"),
                "חודש": (1, "חודש"), "יום": (1, "יום")}
_HE_DUAL_811 = {k.translate(_FINALS): v for k, v in _HE_DUAL_811.items()}


def _extract_offset_he_811(t: str, today: date) -> tuple[date | None, bool] | None:
    m = _HE_WD_AFTER_NEXT_811.search(t)
    if m:   # «בשני שאחרי הבא» ⇒ המופע השני (כמו «Monday after next»)
        return _next_weekday(today, _WEEKDAYS[m.group(1)]) + timedelta(days=7), False
    m = _HE_OFFSET_811.search(t)
    if not m:
        return None
    if m.group("w"):
        n, unit = _HE_DUAL_811[m.group("w")]
    else:
        g = m.group("n")
        n, unit = (int(g) if g.isdigit() else _NUM_WORDS.get(g, 0)), m.group("u")
    if not n:
        return None
    vague = False
    if m.group("tom"):
        base = today + timedelta(days=1)
    elif m.group("now"):
        base = today
    elif m.group("wd"):
        # «שני» לבד (בלי «יום») הוא גם מספר («יום אחרי שני תשלומים») ⇒ רק בסוף ההודעה / לפני פיסוק
        if m.group("wd") == "שני" and "יומ" not in m.group(0).split()[-2:][0] and not m.group("nx") \
                and re.match(r"\s*\w", t[m.end():]):
            return None
        base, vague = _next_weekday_he(today, _WEEKDAYS[m.group("wd")], m.group("nx") or "")
    elif m.group("dm"):
        base, vague = _extract_date_core("ב-" + m.group("dm"), today)
    else:
        day = int(m.group("d"))
        base = _month_day(today, day) if 1 <= day <= 31 else None
    if base is None:
        return None, True
    return _add_offset_811(base, n, unit), vague


# מנהל 944 (מבקר 766 · GGGGGGGGGGGGGGGGGGGG 🟠): «I'll pay now» / «paying now» / «sending it now» / «I'll pay right away» /
# «I'll pay in a minute / in an hour» ⇒ הבטחה בלי תאריך ⇒ «עד איזה תאריך בערך יהיה נוח לכם?» למי שמשלם/ת ברגע זה, והשהיה
# של 3 ימים. בעברית «אשלם עכשיו» / «אשלם מיד» כבר נתנו היום. עכשיו: פועל תשלום + (מושא סגור) + «עכשיו / מיד / בעוד דקות /
# שעה» **צמוד** ⇒ היום. צמוד לפועל בכוונה: «I'm at work now, will pay» = למה לא עכשיו (כמו מנהל 260), «pay half now and
# half later» = פריסה, «if I pay now…» = תנאי, שאלה («should I pay now?») ⇒ ללא שינוי. שלילה כבר נוקתה (_strip_neg_now).
_EN_PAY_NOW_766 = re.compile(
    r"(?<!\bif\si\s)(?<!\bif\swe\s)(?<!\bif\si\scan\s)(?<!\bto\s)"
    r"\b(?:pay(?:ing)?|send(?:ing)?|transfer(?:ring)?|wir(?:e|ing)|settl(?:e|ing)|sort(?:ing)?|do(?:ing)?)\s+"
    r"(?:(?:it|you|this|that|the\s+(?:money|payment|rest|invoice|bill|balance|transfer))\s+)?(?:out\s+)?"
    r"(?:(?:right\s+|just\s+)?now|right\s+away|straight\s*away|immediately|as\s+we\s+speak|(?:at\s+)?this\s+very\s+(?:minute|second|moment|instant)"
    r"|(?:in|within)\s+(?:a|one|an|the|\d{1,2}|two|three|five|ten|a\s+few|a\s+couple\s+of|half\s+an)\s+"
    r"(?:(?:next\s+)?(?:sec(?:ond)?s?|min(?:ute)?s?|hours?)))\b"
    r"(?!\s+(?:and|but|or)\b)")



def _mid_month_951(today: date):
    """מנהל 951 (מבקר 772): אמצע החודש **הנוכחי** ⇒ ה-15 כשהוא היום או בעתיד; אחרי ה-15 לא ברור איזה חודש ⇒ מעורפל (שואלים)."""
    return (date(today.year, today.month, 15), False) if today.day <= 15 else (None, True)


def _extract_date_en(t: str, today: date) -> tuple[date | None, bool] | None:
    if not re.search(r"[a-z]", t):
        return None
    if re.search(r"\bday\s+after\s+tomorrow\b", t):
        return today + timedelta(days=2), False
    # מבקר 546ב (VVVVVVVVVVV): «a week or two from today» ⇒ מעורפל (שואלים), לא העוגן
    if re.search(r"\b(?:a|an|one|\d{1,2})\s+(?:days?|weeks?|months?)\s+or\s+(?:two|three|\d{1,2})(?:\s+(?:days?|weeks?|months?))?"
                 r"\s+(?:from|after)\b", t):
        return None, True
    # «a week and a half from today» ⇒ עוגן + 10 ימים; «a month and a half» ⇒ מעורפל
    m = re.search(r"\b(\d{1,2}|" + _EN_NUM_810 + r")\s+(weeks?|months?)\s+and\s+a\s+half\s+(?:from|after)\s+(?=" + _EN_ANCHOR_811 + r")", t)
    if m:
        g = m.group(1)
        n = int(g) if g.isdigit() else _EN_NUM_810_MAP[re.sub(r"\s+", " ", g)]
        got = _extract_date_en(" ".join(re.split(r"[,;!?]", t[m.end():])[0].split()[:5]), today)
        if got is None or got[0] is None or m.group(2).startswith("month"):
            return None, True
        return got[0] + timedelta(days=n * 7 + 3), got[1]
    # «the day after Friday» / «the day before the 20th» ⇒ עוגן ± יום
    m = re.search(r"\bthe\s+day\s+(after|before)\s+(?=" + _EN_ANCHOR_811 + r")", t)
    if m:
        got = _extract_date_en(" ".join(re.split(r"[,;!?]", t[m.end():])[0].split()[:5]), today)
        if got is None or got[0] is None:
            return None, True
        return got[0] + timedelta(days=1 if m.group(1) == "after" else -1), got[1]
    # מנהל 810 (מבקר 544 · QQQQQQQQQQQ 🔴): היסט מעוגן — «a week from today / tomorrow / now / Friday», «ten days from
    # today» — נרשם לתאריך העוגן עצמו (ההיסט נבלע ⇒ ההבטחה «פגה» שבוע לפני המועד). עכשיו: עוגן + N. «Monday after next»
    # ⇒ המופע השני. עוגן שלא נפתר («a week from next Friday» כשהשישי הזה עוד לפנינו) ⇒ מעורפל (שואלים), לא העוגן.
    m = re.search(r"\b(\d{1,2}|" + _EN_NUM_810 + r")\s+(days?|weeks?)\s+from\s+"
                  r"(today|tonight|now|tomorrow|tmrw|tmr|2morrow"
                  r"|(?:(this|next)\s+)?(?:coming\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b"
                  r"(?!\s*,?\s*(?:the\s+)?\d{1,2}(?:st|nd|rd|th)\b)", t)   # 811: «Monday the 21st» ⇒ הכלל הבא
    if m:
        g = m.group(1)
        off = timedelta(days=(int(g) if g.isdigit() else _EN_NUM_810_MAP[re.sub(r"\s+", " ", g)])
                        * (7 if m.group(2).startswith("week") else 1))
        if m.group(5):
            base, vague = _next_weekday_he(today, _EN_WD[m.group(5)], "next" if m.group(4) == "next" else "")
            return (None, True) if base is None else (base + off, vague)
        return today + off + timedelta(days=1 if m.group(3) in ("tomorrow", "tmrw", "tmr", "2morrow") else 0), False
    m = re.search(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+after\s+(?:next|this(?:\s+one)?)\b", t)
    if m:
        return _next_weekday(today, _EN_WD[m.group(1)]) + timedelta(days=7), False
    # מנהל 811 (מבקר 545ב · TTTTTTTTTTT 🔴): 810 כיסה רק «N days/weeks from today / tomorrow / <weekday>». «a week after
    # Friday», «a week from the 15th», «10 days from Monday the 21st», «two days after tomorrow», «a month from today» ⇒
    # עדיין העוגן לבדו, בביטחון. עכשיו: «N days/weeks/months from|after <עוגן>» לכל עוגן שמתחיל מיד אחרי מילת היחס
    # (יום בחודש, יום בשבוע ± יום בחודש, חודש בשמו, today / tomorrow) ⇒ עוגן + N; עוגן שלא נפתר ⇒ מעורפל (שואלים).
    # מה שאחרי מילת היחס אינו עוגן («a week after i get paid», «from yesterday») ⇒ ללא שינוי.
    # מבקר 546ב: גם years / fortnights, וגם «N days before <עוגן>» (היסט שלילי)
    m = re.search(r"\b(\d{1,2}|" + _EN_NUM_810 + r")\s+(days?|weeks?|months?|years?|fortnights?)\s+(from|after|before)\s+(?="
                  + _EN_ANCHOR_811 + r")", t)
    if m:
        g = m.group(1)
        n = int(g) if g.isdigit() else _EN_NUM_810_MAP[re.sub(r"\s+", " ", g)]
        if m.group(3) == "before":
            n = -n
        anchor = " ".join(re.split(r"[,;!?]", t[m.end():])[0].split()[:5])
        got = _extract_date_en(anchor, today)
        if got is None or got[0] is None:
            return None, True
        return _add_offset_811(got[0], n, m.group(2)), got[1]
    if re.search(r"\b(?:tomorrow|tmrw|tmr|2morrow)\b", t):
        return today + timedelta(days=1), False
    if re.search(r"\b(?:today|tonight|this\s+(?:evening|afternoon)|later\s+today|right\s+now|by\s+end\s+of\s+day)\b", t):
        return today, False
    if _EN_PAY_NOW_766.search(t) and "?" not in t:
        return today, False
    m = re.search(r"\b(?:in|within)\s+(\d{1,2}|a couple of|couple of|a couple|a|one|two|three|four|five|six|seven|ten)\s+(days?|weeks?)\b", t)
    if m:
        g = m.group(1)
        n = int(g) if g.isdigit() else _EN_NUM[g]
        return today + timedelta(days=n * (7 if m.group(2).startswith("week") else 1)), False
    # מבקר 591 · NNNNNNNNNNNNN: אופק ארוך — «in 3 months», «in two years», «in half a year», «in 400 days» — היה לא מפוענח
    # ⇒ שאלת «עד מתי?» והשהיה 3 ימים בלי הסלמה. מפוענח ⇒ promise_over_limit (בעל העסק מאשר).
    m = re.search(r"\b(?:in|within)\s+(\d{1,3}|a couple of|couple of|a couple|a|one|two|three|four|five|six|seven|ten)\s+"
                  r"(months?|years?)\b", t)
    if m:
        g = m.group(1)
        return _add_offset_811(today, int(g) if g.isdigit() else _EN_NUM[g], m.group(2)), False
    if re.search(r"\b(?:in|within)\s+(?:about\s+)?(?:half\s+a\s+year|six\s+months)\b", t):
        return _add_offset_811(today, 6, "month"), False
    m = re.search(r"\b(?:in|within)\s+(\d{3})\s+days?\b", t)
    if m:
        return today + timedelta(days=int(m.group(1))), False
    named = _named_month_en(t, today)
    if named is not None and not named[1]:
        return named
    m = re.search(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s*,?\s*(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)?\b(?![.:/]\d)"
                  r"(?!\s*(?:payments|installments|days|weeks|months|dollars|shekels|nis|%))", t)
    if m:
        return _weekday_with_day(today, _EN_WD[m.group(1)], int(m.group(2)))
    # מנהל 879 (מבקר 661): «next week on tuesday» / «tuesday (of) next week» ⇒ היה יום שלישי השבוע
    _wd = r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    m = re.search(r"\bnext\s+week\s*,?\s+(?:on\s+|by\s+)?" + _wd + r"\b|\b" + _wd + r"\s*,?\s+(?:of\s+)?next\s+week\b", t)
    if m and not re.search(r"\b(?:last|every)\s+" + (m.group(1) or m.group(2)), t):
        return _next_weekday(today, 6) + timedelta(days=(_EN_WD[m.group(1) or m.group(2)] + 1) % 7), False
    m = re.search(r"\b(?:(on|by|this|next|until|till|before)\s+)?(?:on\s+|by\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t)
    if m and not re.search(r"\b(?:last|every)\s+" + m.group(2), t):
        if m.group(1) not in ("this", "next") and _next_week_scopes_weekday_en_881(t):   # מנהל 881 (מבקר 662)
            return _next_weekday(today, 6) + timedelta(days=(_EN_WD[m.group(2)] + 1) % 7), False
        if m.group(1) not in ("this", "next"):   # מנהל 887 (מבקר 668): «no money this week, I'll pay tuesday»
            shifted = _weekday_in_money_window_887(t, today, _EN_WD[m.group(2)])
            if shifted is not None:
                return shifted, False
        return _next_weekday_he(today, _EN_WD[m.group(2)], "next" if m.group(1) == "next" else "")
    m = re.search(r"\b(?:on|by|until|till|before)?\s*the\s+(\d{1,2})(?:st|nd|rd|th)\b", t) or \
        re.search(r"\b(?:on|by|until|till|before)\s+(\d{1,2})(?:st|nd|rd|th)\b", t)
    if m and 1 <= int(m.group(1)) <= 31:
        # מנהל 255: «the 20th of next month» ⇒ היה 20 בחודש *הזה* (חודש מוקדם מדי, בביטחון)
        if re.match(r"\s+of\s+(?:the\s+)?next\s+month\b|\s+next\s+month\b", t[m.end():]):
            y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
            return date(y, mo, min(int(m.group(1)), calendar.monthrange(y, mo)[1])), False
        return _month_day(today, int(m.group(1))), False
    # מבקר 759: גם בלי «the» — «end of month», «by month end», «at month's end», «month-end»
    if re.search(r"\b(?:by\s+|at\s+|before\s+|until\s+|till\s+|on\s+)?(?:the\s+)?(?:end\s+of\s+(?:(?:the|this)\s+)?month"
                 r"|(?:this\s+)?month[\s'\"’-]*s?[\s-]*end|eom|last\s+(?:business\s+|working\s+)?day\s+of\s+(?:the|this)\s+month)\b"
                 r"(?!\s+of\s+next)", t) and not re.search(r"\bnext\s+month", t):
        last = date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])
        if (last - today).days < 3:
            y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
            last = date(y, mo, calendar.monthrange(y, mo)[1])
        return last, False
    # מנהל 951 (מבקר 772): «mid-month» / «the middle of the month» ⇒ ה-15 (כמו «end of month» ⇒ היום האחרון)
    # גבי מנוע 23.12: גם «mid-this-month» / «mid this month»
    if re.search(r"\b(?:mid[\s-]*(?:this[\s-]+)?month|middle\s+of\s+(?:the|this)\s+month)\b", t) and not re.search(r"\b(?:next|last)\s+month", t):
        return _mid_month_951(today)
    # מבקר 466 BBBBBBBBB: «end of next week» ⇒ חמישי של השבוע הבא (עקבי עם העברית), לא ראשון
    if re.search(r"\b(?:the\s+)?end\s+of\s+(?:the\s+)?next\s+week\b", t):
        return _next_weekday(today, 6) + timedelta(days=4), False
    if re.search(r"\bnext\s+week\b", t):
        # מבקר 745: «I'll pay (sometime) next week» = במהלך השבוע ⇒ חמישי שלו; «by / before next week» ⇒ ראשון
        if re.search(r"\b(?:by|before|until|till|no\s+later\s+than)\s+(?:the\s+)?(?:start\s+of\s+)?next\s+week\b", t):
            return _next_weekday(today, 6), False
        return _next_weekday(today, 6) + timedelta(days=4), False
    # מבקר 197ג: «by the end of next month» ⇒ היה 10 בחודש הבא — עקבי עם העברית: היום האחרון
    if re.search(r"\bend\s+of\s+(?:the\s+)?next\s+month\b", t):
        y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        return date(y, mo, calendar.monthrange(y, mo)[1]), False
    if re.search(r"\b(?:next\s+month|beginning\s+of\s+(?:next|the\s+next)\s+month|start\s+of\s+next\s+month|early\s+next\s+month)\b", t):
        y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        # עקבי עם העברית: «בחודש הבא» ⇒ 10 בחודש, «בתחילת החודש הבא» ⇒ 1 (ביקורת qa9 q9-28)
        bare = not re.search(r"\b(?:beginning|start|early)\b", t)
        return date(y, mo, 10 if bare else 1), False
    if named is not None:
        return named
    if re.search(r"\b(?:soon|asap|in\s+a\s+few\s+days|next\s+few\s+days|this\s+week|payday|when\s+i\s+get\s+paid|"
                 r"after\s+(?:my\s+)?(?:salary|paycheck)|when\s+(?:my\s+)?(?:salary|paycheck)|later\s+this\s+(?:week|month))\b", t):
        return None, True
    return None


# מנהל 253 (qa9 q9-19): «אחרי חנוכה» / «לפני פסח» כתשובה ל«עד מתי?» ⇒ «לא ברור» וכרטיס לבעלים. זה מועד מעורפל
# (אין לוח עברי במנוע) ⇒ שואלים «עד איזה תאריך בערך?».
_HOLIDAY_VAGUE = (r"(?:אחרי|לפני|אחר|עד|ב|מיד אחרי|לקראת)\s*-?\s*(?:ה)?(?:חנוכה|פסח|סוכות|פורים|שבועות|ראש השנה"
                  r"|יום כיפור|ט\"?ו בשבט|ל\"?ג בעומר|החגים|החג)(?![\w])")
# מנהל 257: חודש עברי («אשלם בטבת», «עד שבט», «בסוף כסלו», «ב-10 בטבת») ⇒ מעורפל, לא תאריך (אין המרה עברית⇄לועזית
# במנוע; עדיף לשאול «עד איזה תאריך?» מאשר לנחש). היה: «בכסלו» כתשובה ל«עד מתי?» ⇒ «לא ברור» וכרטיס לבעלים.
# «אב» לבד רק אחרי ב/עד (בלי ל — «לאב» = לאבא), ובצורה «מנחם אב».
_HEB_MONTH_VAGUE = (r"(?:(?:אחרי|לפני|עד|ב|לקראת|בסוף|עד סוף|בתחילת|עד תחילת|באמצע|במהלך)\s*-?\s*(?:ה)?(?:חודש\s+)?"
                    r"(?:תשרי|חשוון|חשון|מרחשוון|מרחשון|כסלו|כסליו|טבת|שבט|אדר(?:\s*[אב]'?(?![\w]))?|ניסן|אייר|סיוון|סיון"
                    r"|תמוז|מנחם[- ]?אב|אלול)|(?:ב|עד\s+)אב)(?![\w])")
_NEXT_WD_VAGUE = r"(?<![\w])(?:ראשון|שני|שלישי|רביעי|חמישי|שישי)\s+(?:ה)?הבא(?![\w])"
_NEXT_WD_VAGUE_EN = r"\bnext\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
_HOLIDAY_VAGUE = r"(?:" + _HOLIDAY_VAGUE + r"|" + _HEB_MONTH_VAGUE + r")"


# מנהל 481 (מבקר 300🟡 C+D): «אשלם אחרי פסח» ב-25.3 ⇒ היה «עד איזה תאריך בערך?» (אותה שאלה שנענתה) + השהיה 3 ימים ⇒
# תזכורות **לפני** פסח. עכשיו «אחרי <חג>» (וגם «after the holidays / Passover / Sukkot») נפתר מלוח החגים המובנה
# (policy.HOLIDAYS): המועד המבוקש = שבוע אחרי סוף החג (פסח עד שביעי של פסח, סוכות עד שמיני עצרת, «החגים» בתשרי = מראש
# השנה עד שמיני עצרת). רק כשהחג מתחיל בתוך 60 יום — «אחרי החגים» בנובמבר / «אחרי פסח» בדצמבר נשארים מעורפלים (שואלים).
# «לפני/עד <חג>» וחגים שאינם בטבלה (חנוכה, פורים…) — ללא שינוי (מעורפל). מעבר ל-max_defer_days ⇒ אותו מסלול «בדוק ואשר».
_HOLIDAY_AFTER_HE = {"פסח": "pesach", "סוכות": "sukkot", "ראש השנה": "rosh", "יום כיפור": "kippur", "יום הכיפורים": "kippur",
                     "שבועות": "shavuot", "החגים": "any", "החג": "any"}
_HOLIDAY_AFTER_EN = {"passover": "pesach", "pesach": "pesach", "sukkot": "sukkot", "succot": "sukkot", "sukkos": "sukkot",
                     "rosh hashana": "rosh", "rosh hashanah": "rosh", "yom kippur": "kippur", "shavuot": "shavuot",
                     "holidays": "any", "holiday": "any", "chagim": "any", "hagim": "any"}
_HOLIDAY_AFTER_RX_HE = (r"(?<![\w])(?:מיד |רק |כבר )?(?:אחרי|אחר)\s*-?\s*(?:ה)?("
                        + "|".join(sorted(_HOLIDAY_AFTER_HE, key=len, reverse=True)) + r")(?![\w])")
_HOLIDAY_AFTER_RX_EN = (r"\b(?:right\s+|just\s+|only\s+)?after\s+(?:the\s+)?("
                        + "|".join(sorted(_HOLIDAY_AFTER_EN, key=len, reverse=True)).replace(" ", r"\s+") + r")\b")
# מנהל 519 («הבא» 2 של 512–518): «לא לפני פסח» / «not before Passover» / «no earlier than Passover» = רק מהחג והלאה —
# היה שאלה («עד איזה תאריך?») אחרי שהלקוח נקב בגבול. הכרעה שמרנית: כמו «אחרי פסח» (שבוע אחרי סוף החג) — לא רודפים
# בתוך החג ולא לפני הגבול שהלקוח קבע; מעבר ל-max_defer_days ⇒ אותו «בדוק ואשר». רק שלילה **צמודה** («לא לפני», «not
# before») — «לא אוכל לשלם לפני פסח» (שלילה רחוקה) ללא שינוי (שאלה). אותם גבולות (60 יום, אזכור-עבר/שלילה אחרי ⇒ לא).
# מנהל 523 («הבא» 5 של 522): שלילה **רחוקה** — «לא אוכל לשלם לפני פסח» / «אני לא יכולה להעביר את זה לפני פסח» / «לא
# יהיה לי כסף לפני פסח» = אותו גבול כמו «לא לפני פסח» (רק מהחג והלאה) ⇒ היה שאלה («עד איזה תאריך?») אחרי שהלקוח נקב
# בגבול, ובאנגלית («I can't pay before Passover») ⇒ cant_pay + הצעת פריסה. עכשיו ⇒ כמו 519 (שבוע אחרי סוף החג). פועל
# מרשימה סגורה בלבד; «עד פסח» («לא אוכל לשלם עד פסח») ללא שינוי (שמרני, 502); סיבת קושי באותה הודעה ⇒ cant_pay נשאר.
_HOLIDAY_FAR_NEG_HE = (r"(?:אני\s+|אנחנו\s+)?(?:לא|אינני|איני)\s+(?:(?:באמת|ממש|כרגע|עדיינ)\s+)?"
                       r"(?:(?:יכול|יכולה|יכולימ|יכולות|אוכל|נוכל|מסוגל|מסוגלת|מסוגלימ|אצליח|נצליח|מצליח\w*)"
                       r"(?:\s+(?:לשלמ|להעביר|לסדר))?"
                       r"(?:\s+(?:את\s+)?(?:זה|החוב|הסכומ|התשלומ|היתרה|החשבונית|הכל|הכול))?"
                       r"|יהיה\s+(?:לי|לנו)(?:\s+(?:את\s+)?(?:ה)?כסף)?)\s+")
_HOLIDAY_NOT_BEFORE_RX_HE = (r"(?<![\w])ו?(?:לא\s+|" + _HOLIDAY_FAR_NEG_HE + r")(?:לפני|קודמ)\s*-?\s*(?:ערב\s+)?(?:ה)?("
                             + "|".join(sorted(_HOLIDAY_AFTER_HE, key=len, reverse=True)) + r")(?![\w])")
_HOLIDAY_FAR_NEG_EN = (r"(?:can'?t|cannot|can\s+not|couldn'?t|won'?t\s+be\s+able\s+to|will\s+not\s+be\s+able\s+to"
                       r"|(?:am|i'?m|are|we'?re)\s+(?:not\s+able|unable)\s+to|unable\s+to)\s+(?:really\s+)?"
                       r"(?:pay|transfer|send|settle|make\s+(?:the\s+)?payment)(?:\s+(?:it|this|that|you|anything"
                       r"|the\s+(?:bill|invoice|balance|payment|rest|amount)))?\s+before")
_HOLIDAY_NOT_BEFORE_RX_EN = (r"\b(?:not\s+before|no\s+(?:earlier|sooner)\s+than|" + _HOLIDAY_FAR_NEG_EN + r")\s+(?:the\s+)?("
                             + "|".join(sorted(_HOLIDAY_AFTER_EN, key=len, reverse=True)).replace(" ", r"\s+") + r")\b")
# מנהל 521 (מבקר 331🟡 GG): «לא לפני פסח ולא אחרי» / «neither before nor after Passover» / «not before or after Passover»
# = סירוב משני הצדדים (או «בתוך החג») — לא «אחרי החג». המשך «ולא/וגם לא/או/nor/or אחרי» אחרי «לא לפני <חג>», או רישא
# «nor/or/או» (אחרי «לא לפני») לפני «אחרי <חג>» ⇒ המופע לא נחשב (נשאר שאלה). יום בחודש («לא לפני ה-15 ולא אחרי») ⇒ ללא שינוי.
_HOLIDAY_NOR_AFTER_RX = re.compile(r"\s*,?\s*(?:ו?(?:גמ\s+)?לא|או|(?:and\s+)?(?:nor|not)|or)\s+(?:אחרי|אחר|after)(?![\w])", re.I)
_HOLIDAY_NOR_HEAD_RX = re.compile(r"(?:\bnor|(?:\bnot|\bneither|לא)\s+(?:לפני|before)\s*,?\s*(?:or|או|ו?(?:גמ\s+)?לא))\s+$", re.I)
# שלילה צמודה לפני «אחרי <חג>» (סוף המחרוזת שלפני ההתאמה) — `_HOLIDAY_AFTER_NEG_HE/EN` מוגדרים אחרי לקסיקון השלילה
# (509 עברית, 510 אנגלית).
_HOLIDAY_AFTER_HORIZON = 60   # ימים עד תחילת החג
_HOLIDAY_AFTER_SLACK = 7      # «אחרי החג» ⇒ עד שבוע אחרי סופו
_HOLIDAY_LABEL = {"pesach": "פסח", "sukkot": "סוכות", "rosh": "ראש השנה", "kippur": "יום כיפור", "shavuot": "שבועות",
                  "tishrei": "החגים"}


@cache
def _holiday_spans() -> tuple[tuple[str, date, date], ...]:
    """(סוג, התחלה, סוף) מתוך policy.HOLIDAYS — פסח/סוכות כטווח, «tishrei» = ראש השנה עד שמיני עצרת."""
    from .policy import HOLIDAYS
    by_year: dict[int, dict[str, list[date]]] = {}
    for iso, name in HOLIDAYS.items():
        d = date.fromisoformat(iso)
        by_year.setdefault(d.year, {}).setdefault(name, []).append(d)
    out: list[tuple[str, date, date]] = []
    kinds = (("pesach", ("פסח", "שביעי של פסח")), ("shavuot", ("שבועות",)), ("rosh", ("ראש השנה",)),
             ("kippur", ("יום כיפור",)), ("sukkot", ("סוכות", "שמיני עצרת")),
             ("tishrei", ("ראש השנה", "יום כיפור", "סוכות", "שמיני עצרת")))
    for g in by_year.values():
        for kind, names in kinds:
            ds = [x for n in names for x in g.get(n, [])]
            if ds and (kind != "tishrei" or (g.get("ראש השנה") and g.get("שמיני עצרת"))):
                out.append((kind, min(ds), max(ds)))
    return tuple(sorted(out, key=lambda x: (x[1], x[2])))


# מנהל 812: יום בשבוע בשמו — מועד מעורפל שהוא ספק בין שני ימים קרובים (מנהל 262), לא בקשת דחייה ארוכה.
_NEAR_WEEKDAY_812 = (r"(?<![\w])(?:ב)?(?:יומ\s+)?(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי)(?![\w])"
                     r"|\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b")


def holiday_after(t: str, today: date, horizon: int | None = None) -> tuple[date, str] | None:
    """«אחרי פסח» / «after the holidays» ⇒ (מועד מבוקש, שם החג לתצוגה), או None (לא נפתר ⇒ נשאר מעורפל).
    `t` מנורמל (normalize)."""
    # מבקר 301🟠 E: «לא אחרי פסח» / «אי אפשר אחרי פסח» / «not after Passover» = ההפך. שלילה **צמודה** לביטוי ⇒ המופע
    # הזה לא נחשב (מופע אחר, לא שלול, באותה הודעה — כן). «לא אוכל לשלם עד אחרי פסח» (שלילה רחוקה) = אחרי פסח, נשאר.
    he_map = {k.translate(_FINALS): v for k, v in _HOLIDAY_AFTER_HE.items()}
    kind = None
    for m in _c(_HOLIDAY_AFTER_RX_HE).finditer(t):
        if (not _c(_HOLIDAY_AFTER_NEG_HE).search(t[:m.start()]) and not _holiday_tail_blocks(t, m.end())
                and not _HOLIDAY_NOR_HEAD_RX.search(t[:m.start()])):
            kind = he_map.get(m.group(1))
            break
    if kind is None:
        for me in re.finditer(_HOLIDAY_AFTER_RX_EN, t, re.I):
            if (not re.search(_HOLIDAY_AFTER_NEG_EN, t[:me.start()], re.I) and not _holiday_tail_blocks(t, me.end())
                    and not _HOLIDAY_NOR_HEAD_RX.search(t[:me.start()])):
                kind = _HOLIDAY_AFTER_EN.get(re.sub(r"\s+", " ", me.group(1).lower()))
                break
    if kind is None:   # מנהל 519: «לא לפני פסח» / «not before Passover» = מהחג והלאה ⇒ כמו «אחרי»
        for mn in _c(_HOLIDAY_NOT_BEFORE_RX_HE).finditer(t):
            if not _holiday_tail_blocks(t, mn.end()) and not _HOLIDAY_NOR_AFTER_RX.match(t, mn.end()):
                kind = he_map.get(mn.group(1))
                break
    if kind is None:
        for mn in re.finditer(_HOLIDAY_NOT_BEFORE_RX_EN, t, re.I):
            if not _holiday_tail_blocks(t, mn.end()) and not _HOLIDAY_NOR_AFTER_RX.match(t, mn.end()):
                kind = _HOLIDAY_AFTER_EN.get(re.sub(r"\s+", " ", mn.group(1).lower()))
                break
    if kind is None:
        return None
    for k, start, end in _holiday_spans():
        if end < today:
            continue
        if kind == "any":
            if k not in ("pesach", "shavuot", "tishrei"):
                continue
        elif k != kind:
            continue
        if (start - today).days > (_HOLIDAY_AFTER_HORIZON if horizon is None else horizon):
            return None
        return end + timedelta(days=_HOLIDAY_AFTER_SLACK), _HOLIDAY_LABEL[k]
    return None



# מנהל 502 («הבא» 2 של 501): «אשלם עד פסח» / «לפני ראש השנה» / «by Passover» ⇒ היה מעורפל ⇒ «עד איזה תאריך בערך?» אחרי
# שהלקוח כבר נקב במועד. עכשיו נפתר מאותו לוח מובנה (policy.HOLIDAYS) ל**ערב החג** (יום לפני היום הראשון; «לפני החגים»
# בתשרי = ערב ראש השנה). אותם גבולות כמו «אחרי»: רק כשערב החג היום או אחריו והחג מתחיל בתוך 60 יום; חגים שלא בטבלה
# (חנוכה, פורים…) / רחוק / באמצע החג ⇒ ללא שינוי (מעורפל, שואלים). שלילה **בכל מקום לפני הביטוי באותו משפט**
# («לא יכולה לשלם עד פסח» = רק אחריו, «not before Passover») ⇒ לא נפתר (שמרני — נשאר שאלה). «לקראת/בפסח» ⇒ ללא שינוי.
_HOLIDAY_BEFORE_RX_HE = (r"(?<![\w])(?:עד|לפני|קודמ)\s*-?\s*(?:ערב\s+)?(?:ה)?("
                         + "|".join(sorted(_HOLIDAY_AFTER_HE, key=len, reverse=True)) + r")(?![\w])")
_HOLIDAY_BEFORE_RX_EN = (r"\b(?:before|by|until|till|ahead\s+of)\s+(?:the\s+)?("
                         + "|".join(sorted(_HOLIDAY_AFTER_EN, key=len, reverse=True)).replace(" ", r"\s+") + r")\b")
_HOLIDAY_BEFORE_NEG_HE = r"(?<![\w])ו?(?:לא|אי\s+אפשר|אינ|אינני|איני|בלי)(?![\w])[^.!?,;\n]*$"
# `_HOLIDAY_BEFORE_NEG_EN` — אחרי לקסיקון השלילה האנגלי (מנהל 510).
_HOLIDAY_EVE_LABEL = {**_HOLIDAY_LABEL, "tishrei": "ראש השנה"}


def holiday_before(t: str, today: date) -> tuple[date, str] | None:
    """«עד פסח» / «before the holidays» ⇒ (ערב החג, שם החג לתצוגה), או None (לא נפתר ⇒ נשאר מעורפל). `t` מנורמל."""
    he_map = {k.translate(_FINALS): v for k, v in _HOLIDAY_AFTER_HE.items()}
    kind = None
    m = _c(_HOLIDAY_BEFORE_RX_HE).search(t)
    if m is not None:
        if _c(_HOLIDAY_BEFORE_NEG_HE).search(t[:m.start()]) or _holiday_tail_blocks(t, m.end()):
            return None
        kind = he_map.get(m.group(1))
    else:
        me = re.search(_HOLIDAY_BEFORE_RX_EN, t, re.I)
        if me is None or re.search(_HOLIDAY_BEFORE_NEG_EN, t[:me.start()], re.I) or _holiday_tail_blocks(t, me.end()):
            return None
        kind = _HOLIDAY_AFTER_EN.get(re.sub(r"\s+", " ", me.group(1).lower()))
    if kind is None:
        return None
    for k, start, _end in _holiday_spans():
        eve = start - timedelta(days=1)
        if eve < today:
            continue
        if kind == "any":
            if k not in ("pesach", "shavuot", "tishrei"):
                continue
        elif k != kind:
            continue
        if (start - today).days > _HOLIDAY_AFTER_HORIZON:
            return None
        return eve, _HOLIDAY_EVE_LABEL[k]
    return None

# qa21: מענה אוטומטי (מכונה, לא הלקוח). מנורמל (אותיות סופיות ⇒ רגילות).
_AUTO_REPLY = (r"\bauto(?:matic)?[- ]?(?:reply|response|answer)\b|\bout\s+of\s+(?:the\s+)?office\b|\bdriving\s+focus\b"
               r"|\bi'?ll\s+see\s+your\s+message\s+when\b|\b(?:i\s+am|i'?m)\s+(?:currently\s+)?away\s+(?:until|till|from)\b"
               r"|\breceived\s+your\s+(?:message|email)\b.{0,60}\b(?:respond|reply|get\s+back)\b"
               r"|\bthank\s+you\s+for\s+your\s+(?:email|message)\b.{0,120}\b(?:return|respond|reply|get\s+back)\b"
               r"|(?<![\w])(?:תשובה|מענה|הודעה)\s+אוטומטית(?![\w])|נשלחה\s+אוטומטית|(?<![\w])אני\s+(?:נוהג|נוהגת)\s+כרגע"
               r"|(?<![\w])בחופשה\s+עד(?![\w])|(?<![\w])מחוצ\s+למשרד|קיבלתי\s+את\s+הודעת\w*.{0,40}אחזור")
_PAY_WORD = (r"\bpa(?:y|id|ying|yment)\b|\btransfer\w*|\bwire\b|(?<![\w])(?:א|נ|ת)?שלמ|שילמ|תשלומ|(?:א|נ)?עביר|העבר"
             r"|(?<![\w])(?:הסר|תפסיק|stop\b|unsubscribe)")
_ABSENT_UNTIL = (r"\b(?:(?:i'?m|i\s+am|we'?re|we\s+are)\s+)?(?:currently\s+)?(?:away|out\s+of\s+(?:the\s+)?office|ooo"
                 r"|on\s+(?:vacation|holiday|leave|annual\s+leave)|off|travell?ing|abroad)\s+(?:until|till|through|thru)\s+"
                 r"[^.!?\n]{1,30}"
                 r"|(?<![\w])(?:בחופש\w*|מחוצ\s+למשרד|לא\s+(?:נמצא\w*\s+)?ב(?:ה)?משרד|בחו\"?ל|במילואימ)\s+עד\s+[^.!?\n]{1,30}")
_ABSENT_TODAY = (r"\b(?:(?:i'?m|i\s+am|we'?re|we\s+are)\s+)?(?:out\s+of\s+(?:the\s+)?office|ooo|away|off|not\s+in"
                 r"|not\s+at\s+(?:the\s+)?office|unavailable|on\s+(?:vacation|holiday|leave)|travell?ing|driving"
                 r"|in\s+meetings?|sick|at\s+a\s+conference)\s+(?:all\s+day\s+)?(?:today|tonight)\b"
                 r"|(?<![\w])(?:לא\s+(?:נמצא\w*\s+)?ב(?:ה)?משרד|מחוצ\s+למשרד|בחופש\w*|לא\s+זמינ\w*|בדרכימ|חולה|בישיב\w*"
                 r"|בכנס|בנסיע\w*)\s+(?:כל\s+)?היומ(?![\w])")


# מנהל 484 (מבקר 302🟠 F): «לא עכשיו» / «לא היום» / «אין לי עכשיו» / «not today» במצב «עד מתי?» ⇒ נרשם «צפוי עד
# [היום]» ⇒ תזכורת מחר, אחרי שהלקוח אמר במפורש «לא עכשיו». וגרוע: המועד השלול גבר על מועד אמיתי באותה הודעה
# («אני לא יכולה עכשיו, רק ב-15» ⇒ היום). עכשיו: «עכשיו/היום/כרגע» בשלילה צמודה (עד שתי מילות-מילוי מרשימה סגורה —
# «לא בעיה אשלם היום» לא נוגע) נמחקים לפני החילוץ ⇒ מועד אחר נלקח, ואם אין — שאלה.
# מנהל 509 (מבקר 322🟠 AA): לקסיקון שלילה **אחד** לכל ביטויי הזמן (484/485/487/481/503) — היה רשימה נפרדת בכל מסלול
# ו-47/208 צירופי fuzz («אין סיכוי מחר», «לא אצליח בשבוע הבא», «לא מסתדר לי X», «לא בטוח שאוכל X», «X בלתי אפשרי»,
# «X זה לא יקרה», «לא אוכל אחרי פסח») נרשמו כמועד השלול. ראש-שלילה (לפני) / ראש-שלילה-הפוך (אחרי) / מילות-מילוי —
# מוגדרים כאן פעם אחת ומשמשים את כל התבניות; הרחבה עתידית = שורה אחת כאן, והשער = test_negation_fuzz_full_grid.
_NEG_HEAD_HE = r"(?:לא|אינ\s+סיכוי|אינ\s+(?:לי|לנו)|אינ|אי\s+אפשר|אינני|איני)"
_NEG_REV_HEAD_HE = r"(?:אינ\s+סיכוי|אינ\s+(?:לי|לנו)|לא|אי\s+אפשר|אינני|איני|בלתי\s+אפשרי)"
_NEG_NOW_FILL_HE = (r"(?:יכול|יכולה|יכולימ|אוכל|נוכל|מסוגל\w*|אשלמ|אעביר|נשלמ|נעביר|אסדר|משלמ\w*|מעביר\w*|יהיה|יהיו"
                    r"|לי|לנו|כסף|את זה|זה|מתאימ\w*|אפשרי|הולכ\w*|לשלמ|להעביר|ממש|באמת|בדיוק|עדיינ"
                    r"|אצליח|נצליח|מצליח\w*|מסתדר\w*|יסתדר|בטוח\w*|שאוכל|שנוכל|שאצליח|שנצליח|יקרה|יקרו|גמ|אפילו)")
# מנהל 510 (fuzz שלילה באנגלית — אותה שיטה של מבקר 322 AA): 84/240 צירופים («no chance tomorrow», «I won't manage next
# week», «I'm not sure I can on Sunday», «I don't intend to pay next month», «it won't work on the 15th», «impossible in a
# week», «next week is out of the question», «tomorrow, sorry, no», כל «in a week …», «I can't make it after Passover»)
# נרשמו כהבטחה למועד שהלקוח שלל. כמו בעברית — לקסיקון **אחד**: ראש-שלילה (לפני) · מילות-מילוי · שלילה-הפוכה (אחרי),
# שמשמש את _NEG_DATE / _NEG_REV / «after <holiday>» / «before <holiday>» / זנב-חג. השער: test_mgr510_negation_fuzz_en.
# הגנות: «no» לבדו איננו ראש (רק «no way / no chance») — «no problem, tomorrow» / «no worries I'll pay tomorrow» לא נוגעים;
# «don't worry» / «don't forget» לא במילוי ⇒ לא נוגעים; «until/till» אינם מילוי ⇒ «not until after Passover» = אחרי פסח.
_NEG_HEAD_EN = (r"(?:not|never|can'?t|cannot|won'?t|wouldn'?t|couldn'?t|unable\s+to|isn'?t|don'?t|do\s+not|doesn'?t"
                r"|does\s+not|no\s+way|no\s+chance|impossible|definitely\s+not)")
_NEG_FILL_EN = (r"(?:be|able|to|pay|paying|transfer|make|do|it|that|this|the|payment|afford|have|money|any|really|possible"
                r"|ok|okay|good|manage|work|happen|sure|i|we|can|could|intend|plan|planning|think|want|going|gonna|get"
                r"|enough|definitely|realistic|likely|probably|even|also)")
_NEG_REV_EN_WORDS = (r"(?:is\s+not|isn'?t|is\s+bad|is\s+no\s+good|is\s+impossible|is\s+not\s+possible|not\s+possible"
                     r"|impossible|is\s+out\s+of\s+(?:the\s+)?question|out\s+of\s+(?:the\s+)?question|unrealistic"
                     r"|is\s+not\s+realistic|not\s+realistic|doesn'?t|does\s+not|won'?t|will\s+not|can'?t|cannot|not"
                     r"|no(?=\s*(?:$|[,.;:!?()]))|nope)\b")
# «X, sorry, no» / «X — unfortunately not» — פסיק אחרי המועד ואז התנצלות + שלילה בסוף-פסוקית.
_NEG_REV_EN_SORRY = r"\s*[,—–-]\s*(?:(?:sorry|unfortunately|sadly|i'?m\s+afraid)\s*,?\s*)(?:no|not|nope)(?=\s*(?:$|[,.;:!?()]))"
_NEG_REV_EN_GUARD = r"(?!\s+(?:before|earlier|later|after|sooner|forget|miss|fail|be\s+late|later\s+than)\b)"
_HOLIDAY_AFTER_NEG_EN = r"\b" + _NEG_HEAD_EN + r"\s+(?:" + _NEG_FILL_EN + r"\s+){0,5}$"
_HOLIDAY_BEFORE_NEG_EN = r"\b(?:" + _NEG_HEAD_EN[3:-1] + r"|unable)\b[^.!?,;\n]*$"
# 509: «לא אוכל / לא נוכל / לא יהיה לי כסף / אין סיכוי אחרי פסח» — אותו ראש-שלילה + עד 3 מילות-מילוי, צמוד לפני הביטוי.
# «לא אוכל לשלם עד אחרי פסח» (עד מפריד) = אחרי פסח, ללא שינוי.
_HOLIDAY_AFTER_NEG_HE = (r"(?<![\w])(?:" + _NEG_HEAD_HE + r"\s+(?:" + _NEG_NOW_FILL_HE + r"\s+){0,4}|אין\s+אפשרות\s+|בלי\s+"
                         r"|ממש\s+לא\s+|בשומ\s+אופנ\s+לא\s+)$")
_NEG_NOW = (r"(?<![\w])" + _NEG_HEAD_HE + r"\s+(?:" + _NEG_NOW_FILL_HE + r"\s+){0,4}"
            r"(?:עכשיו|היומ|כרגע|ממש\s+עכשיו)(?![\w])"
            r"|(?<![\w])(?:עכשיו|היומ|כרגע)\s+(?:(?:אני|אנחנו|זה)\s+)?(?:לא|אינ|אי\s+אפשר)(?![\w])"
            r"|\b(?:not|can'?t|cannot|won'?t|unable\s+to|no\s+money)\s+(?:(?:pay|paying|transfer|do|make|afford)\s+)?"
            r"(?:(?:it|that|this|the\s+payment)\s+)?(?:(?:right|just)\s+)?(?:today|now|tonight)\b"
            r"|\b(?:today|now|tonight)\s+(?:is\s+)?(?:not|isn'?t|won'?t|doesn'?t|can'?t|i\s+can'?t)\b")

_NEG_NOW_RX = re.compile(_NEG_NOW.translate(_FINALS), re.I)


# מנהל 485 (מבקר 303🟠 G): 484 כיסה רק «עכשיו/היום». שלילה צמודה לכל ביטוי מועד — «לא מחר», «לא מחרתיים», «לא בעוד
# שבוע», «לא ביום ראשון», «לא בשבוע הבא», «לא ב-15 לחודש», «not tomorrow», «not on the 15th» — נרשמה כהבטחה למועד
# שהלקוח שלל, וגברה על החלופה באותה הודעה («לא מחר, רק ביום ראשון» ⇒ מחר). מנגנון אחד (לא פר-מילה): שלילה (+ עד 3
# מילות-מילוי מרשימה סגורה) ואחריה מילה שפותחת ביטוי מועד ⇒ הביטוי כולו נמחק עד גבול משפט / פסיק / «רק/אלא/אבל/אז»
# / פועל הבטחה. מכוון שלא נוגע: «לא עד סוף החודש» / «לא יהיה לי עד מחר» / «not until Monday» (עד/until = המועד
# עצמו), «לא לפני/אחרי ה-15», «לא יאוחר מ-15», «no later than», «לא בעיה אשלם מחר», «לא, אשלם מחר» (פסיק).
_NEG_DATE_START_HE = (r"(?:מחרתיימ|מחר|היומ|עכשיו|כרגע|הערב|(?:ב|ל)?עוד\s|תוכ\s|(?:ב|ל)יומ\s|(?:ב|ל)?(?:ה)?שבוע"
                      r"|(?:ב|ל)?(?:ה)?חודש|(?:ב|ל)?(?:ה)?שנה|(?:ב|ל)?סופ|(?:ב|ל)?תחילת|(?:ב|ל)(?:ראשונ|שני|שלישי|רביעי"
                      r"|חמישי|שישי)(?![\w])|(?:ב|ל|ה|בה|לה)-?\s*\d{1,2}(?!\d)|(?:ב|ל)?(?:" + _HE_MON + r"))")
_NEG_DATE_STOP = (r"(?:רק|אלא|אבל|אכ|אז|כנ|אני|אנחנו|אשלמ|נשלמ|אעביר|נעביר|אסדר|נסדר|אפקיד|אולי|בעצמ|but|only|rather"
                  r"|instead|then|so|i|i'?ll|we|we'?ll|maybe|probably|how|what|perhaps)(?![\w'])")
_NEG_DATE_TAIL = r"(?:\s+(?!" + _NEG_DATE_STOP + r")(?:\d+[./]\d+(?:[./]\d+)?|[^\s,.;:!?()]+)){0,5}"
_NEG_DATE = (r"(?<![\w])ו?" + _NEG_HEAD_HE + r"\s+(?:" + _NEG_NOW_FILL_HE + r"\s+){0,4}"
             r"(?=" + _NEG_DATE_START_HE + r")[^\s,.;:!?()]+" + _NEG_DATE_TAIL
             + r"|\b" + _NEG_HEAD_EN + r"\s+(?:" + _NEG_FILL_EN + r"\s+){0,5}"
               r"(?:(?:on|in|by|at|for|this|next)\s+)?(?:the\s+)?"
               r"(?=(?:tomorrow|tmrw|tmr|today|tonight|now|day\s+after|week|weekend|month|end|beginning|\d{1,2}(?:st|nd|rd|th)?\b"
               r"|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may\b|june|july"
               r"|august|september|october|november|december|a\s+week|a\s+month|two|three|a\s+couple|couple)\b)"
               r"[^\s,.;:!?()]+" + _NEG_DATE_TAIL)
_NEG_DATE_RX = re.compile(_NEG_DATE.translate(_FINALS), re.I)


# מנהל 487 (הבא של 485/486): שלילה בסדר הפוך — «מחר אני לא יכולה», «מחר לא מתאים לי», «ביום ראשון אני לא יכולה, רק
# בשני», «tomorrow doesn't work», «the 15th won't work for me» ⇒ נרשם «צפוי עד <בדיוק המועד שנשלל>», והשלול גבר על
# החלופה. ביטוי-מועד (אותם פותחים של _NEG_DATE, ועד 3 מילות-המשך שאינן שלילה/כינוי/תנאי) ואחריו (כינוי?) + שלילה ⇒ נמחק.
# הגנות: אחרי השלילה בעברית חייבת לבוא מילה מרשימה סגורה (יכולה/מתאים/טוב/לי…) או סוף-פסוקית — «מחר אני לא שוכחת»
# / «ב-15 לא לפני» לא נוגעים; «עד מחר אני לא יכולה» / «until Monday I can't» (= מתי כן) לא נוגעים; «אשלם מחר אם לא
# יהיה…» / «מחר כי היום לא» — «אם/כי/if/because» עוצרים את המשך-הביטוי; «the 15th, not before» / «not later» לא נוגעים.
# מנהל 525 (מבקר 334🟠 JJ): «X זה **פשוט** לא יקרה» ⇒ X נרשם — תואר-מילוי בין הכינוי לשלילה שבר את 487/503. רשימה
# סגורה של תוארי-חיזוק (עד שניים) בין הכינוי לראש-השלילה ההפוכה. «בטוח לא בעיה» לא נוגע («בעיה» אינה מילת-המשך);
# לא «אולי» (היסוס, לא שלילה).
_NEG_ADV_HE = r"(?:(?:פשוט|באמת|ממש|כנראה|בכלל|ממילא|בטח|בטוח|כרגע|עדיינ|לצערי|למרבה\s+הצער)\s+){0,2}"
_REV_FILL_HE = (r"(?:" + _NEG_NOW_FILL_HE[3:-1] + r"|טוב|נוח|יסתדר|מסתדר|יעבוד|עובד|אפשר|יילכ|ילכ|יצא|יוצא)")
_REV_NO_TAIL_HE = (r"(?:לא|ולא|אינ|אי|אינני|איני|אני|אנחנו|זה|לי|לנו|אמ|כי|ש|רק|אלא|אבל|אכ|אז|כנ|עד|ו?אשלמ|ו?נשלמ"
                   r"|אעביר|נעביר)(?![\w])")
_NEG_REV_HE = (r"(?<![\w])(?<!עד\s)(?<!עד\sה)(?=" + _NEG_DATE_START_HE + r")[^\s,.;:!?()]+"
               r"(?:\s+(?!" + _REV_NO_TAIL_HE + r")[^\s,.;:!?()]+){0,3}"
               r"\s+(?:(?:אני|אנחנו|זה|הוא|היא)\s+)?" + _NEG_ADV_HE + _NEG_REV_HEAD_HE +
               r"(?:(?:\s+" + _REV_FILL_HE + r"){1,3}(?![\w])|(?=\s*(?:$|[,.;:!?()])|\s+(?:רק|אלא|אבל|אכ|אז)(?![\w])))")
_DATE_EN_START = (r"(?:tomorrow|tmrw|tmr|today|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
                  r"|next\s+week|this\s+week|next\s+month|this\s+month|end\s+of|the\s+end|\d{1,2}(?:st|nd|rd|th)\b"
                  r"|in\s+(?:a|one|two|three|\d{1,2})\s+(?:days?|weeks?|months?)\b)")
_REV_NO_TAIL_EN = (r"(?:not|isn'?t|is|doesn'?t|does|won'?t|will|can'?t|cannot|i|we|it|that|if|because|unless|but|and"
                   r"|or|only|then|so|i'?ll|we'?ll)\b")
_NEG_REV_EN = (r"(?<!until\s)(?<!till\s)(?<!by\s)(?<!before\s)\b(?:(?:on|this|for)\s+)?(?:the\s+)?(?=" + _DATE_EN_START
               + r")\S+?(?=[\s,.;:!?()]|$)(?:\s+(?!" + _REV_NO_TAIL_EN + r")[^\s,.;:!?()]+){0,3}"
               r"(?:\s+(?:(?:i|we|it|that)\s+)?" + _NEG_REV_EN_WORDS + _NEG_REV_EN_GUARD + "|" + _NEG_REV_EN_SORRY + ")")
_NEG_REV_RX = re.compile(_NEG_REV_HE.translate(_FINALS) + "|" + _NEG_REV_EN, re.I)


# מנהל 503 (מבקר 317🟠 X): «עד/לפני <חג>» (502) ו«אחרי <חג>» (481) בדקו שלילה רק **לפני** הביטוי — «לפני פסח לא אוכל»,
# «before Passover is impossible» ⇒ «רשמנו… עד ערב פסח»; «אחרי פסח לא אוכל» ⇒ «אחרי פסח (עד 5.5)» — ההפך ממה שנאמר.
# עכשיו: אותו מבנה של 487 (כינוי? + שלילה + מילת-המשך מרשימה סגורה או סוף-פסוקית) **צמוד אחרי** הביטוי ⇒ המופע לא נחשב.
# «לפני פסח, לא אחרי» / «by Passover, not later» / «לפני פסח לא אשכח» / «not before» לא נוגעים. וגם 🟡: «לפני פסח שעבר»
# / «before last year's Passover» = אזכור עבר, לא הבטחה ⇒ המופע לא נחשב.
_HOLIDAY_TAIL_NEG_HE = (r"^\s*(?:(?:אני|אנחנו|זה|הוא|היא)\s+)?" + _NEG_ADV_HE + _NEG_REV_HEAD_HE +
                        r"(?:(?:\s+" + _REV_FILL_HE + r"){1,3}(?![\w])|(?=\s*(?:$|[,.;:!?()])|\s+(?:רק|אלא|אבל|אכ|אז)(?![\w])))")
_HOLIDAY_TAIL_NEG_EN = (r"^(?:\s*(?:(?:i|we|it|that)\s+)?" + _NEG_REV_EN_WORDS + _NEG_REV_EN_GUARD + "|" + _NEG_REV_EN_SORRY
                        + ")")
_HOLIDAY_TAIL_PAST = (r"^\s*(?:ה)?(?:שעבר|הקודמ|האחרונ|של\s+(?:ה)?שנה\s+(?:ה)?שעברה|אשתקד)(?![\w])"
                      r"|^\s*(?:last\s+year|of\s+last\s+year|the\s+year\s+before)\b")
_HOLIDAY_TAIL_RX = re.compile(_HOLIDAY_TAIL_NEG_HE.translate(_FINALS) + "|" + _HOLIDAY_TAIL_NEG_EN + "|"
                              + _HOLIDAY_TAIL_PAST.translate(_FINALS), re.I)


def _holiday_tail_blocks(t: str, end: int) -> bool:
    """שלילה / אזכור-עבר צמודים **אחרי** ביטוי חג ⇒ המופע לא נחשב (מבקר 317 X)."""
    return _HOLIDAY_TAIL_RX.search(t[end:]) is not None


def _strip_neg_now(t: str, sep: str = " ; ") -> str:
    return _NEG_REV_RX.sub(sep, _NEG_DATE_RX.sub(sep, _NEG_NOW_RX.sub(sep, t)))


# מנהל 949 (מבקר 770 · KKKKKKKKKKKKKKKKKKKK 🟠): «אשלם מיד אחרי שבת» / «מיד ביום שלישי» / «מיד כשאקבל משכורת» /
# «I'll pay immediately after Shabbat» ⇒ promise_date=היום: «מיד» נקרא כמועד, אף שכאן הוא רק מתאר את המועד שבא אחריו
# («ברגע ש…»). ההשהיה נגמרה מחר והלקוח/ה תויג/ה כמי שהפר/ה הבטחה לפני המועד שנקב/ה. כלל: מילת דחיפות **צמודה** לביטוי זמן
# מאוחר (אחרי / כש / ברגע ש / ב<יום, שבוע, חודש, תאריך> / מוצאי; after / when / once / as soon as / on / next) ⇒ נמחקת,
# וההודעה נקראת כמו בלי המילה. «אשלם מיד» / «אשלם מיד, תודה» / «אשלם מיד בביט» / «מיד מחר» ⇒ ללא שינוי.
_BOUND_IMMED_HE_949 = re.compile(
    r"(?<![\w])(?:מיד|מייד|תיכפ|תכפ)\s+(?=(?:רק\s+)?(?:אחרי|לאחר|אחר\s+ככ|כש\w|כאשר|ברגע\s+ש|איכ\s+ש|עמ\s+(?:ה|קבלת|תחילת|סופ)"
    r"|ב(?:מוצאי|מוצ\"?ש|יומ\s|שבת(?![\w])|שבוע|חודש|סופ\s|סופ\"?ש|תחילת|אמצע|ראשונ(?![\w])|שני(?![\w])|שלישי(?![\w])|רביעי(?![\w])"
    r"|חמישי(?![\w])|שישי(?![\w])|\s*-?\s*(?:ה\s*-?\s*)?\d)))")
_BOUND_IMMED_EN_949 = re.compile(
    r"\b(?:immediately|right\s+away|straight\s*away|directly|promptly)\s+"
    r"(?=(?:after|following|when|once|as\s+soon\s+as|on|next|upon)\b)")


def _strip_bound_immediacy_949(t: str) -> str:
    return _BOUND_IMMED_EN_949.sub("", _BOUND_IMMED_HE_949.sub("", t))


# גבי מנוע (מבקר 712 · EEEEEEEEEEEEEEEEEE): «אשלם במוצאי שבת / במוצ"ש / בשבת / בסופ"ש», «I'll pay this weekend / after
# Shabbat» ⇒ בלי מועד ⇒ השהיית ברירת-מחדל של 3 ימים נגמרה **לפני** המועד שנקב (תזכורת ביום רביעי על הבטחה למוצ"ש).
# כלל: שבת / סוף-השבוע = השבת הקרובה; «אחרי שבת» = יום ראשון שאחריה. רק כשאין מועד מפורש אחר בהודעה.
_SHABBAT_712 = _c(r"(?<![\w])(?:ב|עד\s+)?(?:מוצאי\s+שבת|מוצ\"?ש|שבת(?![\w])|סופ\"?ש)"
                  r"|\b(?:this|the|over\s+the|on\s+the|by\s+the)\s+weekend\b|\bon\s+shabbat\b|\bsaturday\s+night\b"
                  # מנהל 967 (שארית 965 ג): «by the end of the week» ⇒ היה הבטחה בלי מועד («עד איזה תאריך?» אחרי שהלקוח
                  # כבר נקב מועד). עכשיו: השבת הקרובה, כמו «by the weekend». «end of next week» נפתר קודם (466) ולא מגיע
                  # לכאן. בעברית «אשלם בסוף השבוע» נשאר בלי מועד — ננעל במכוון במנוע 712 (test_712_end_of_week_stays_without_date).
                  r"|\b(?:the\s+)?end\s+of\s+(?:the|this)\s+week\b(?!\s+after)|\b(?:by|at|before|until|till)\s+end\s+of\s+week\b|\bby\s+eow\b")
_AFTER_SHABBAT_712 = _c(r"(?<![\w])(?:אחרי|לאחר|אחרי\s+ה)\s*שבת(?![\w])|\bafter\s+(?:the\s+)?(?:shabbat|shabbos|sabbath|the\s+weekend)\b"
                        # מנהל 967: «after the end of the week» ⇒ יום ראשון, כמו «after the weekend»
                        r"|\bafter\s+(?:the\s+)?end\s+of\s+(?:the|this)\s+week\b(?!\s+after)")


def _shabbat_date_712(t: str, today: date) -> date | None:
    if _AFTER_SHABBAT_712.search(t):
        return _next_weekday(today, 5) + timedelta(days=1)
    if _SHABBAT_712.search(t):
        return _next_weekday(today, 5)
    return None


def extract_date(t: str, today: date) -> tuple[date | None, bool]:
    got = _extract_date_main(t, today)
    if got[0] is None:
        sh = _shabbat_date_712(t.translate(_FINALS), today)
        if sh is not None:
            return sh, False
    return got


def _extract_date_main(t: str, today: date) -> tuple[date | None, bool]:
    """מחזיר (תאריך, מעורפל?). מעורפל = יש כוונה לתאריך אבל אי אפשר לקבע אותו."""
    # q21 המשך: «Auto-reply: away until Dec 1. Payment will be sent on the 20th» ⇒ ההבטחה נקבעה ל-1.12 (מועד החזרה
    # מהיעדרות) במקום ה-20. «עד <תאריך>» של היעדרות = מתי חוזרים, לא מתי משלמים — אלא אם זה התאריך היחיד
    # («I'll be off until the 20th, I'll pay then» ⇒ ה-20).
    # מבקר 197ג: התבניות מנורמלות-סופיות (_c) — קריאה ישירה עם טקסט גולמי («סוף») לא התאימה. אידמפוטנטי לקוראים.
    t = t.translate(_FINALS)
    stripped = re.sub(_c(_ABSENT_UNTIL), " ", t)
    if stripped != t:
        got = _extract_date_core(stripped, today)
        if got[0] is not None:
            return got
    return _extract_date_core(t, today)


_ISO_DATE_723_RX = re.compile(r"(?<![\d./])(?<!\d-)(20\d{2})[-./](0?[1-9]|1[0-2])[-./](0?[1-9]|[12]\d|3[01])(?![\d./-])")


# מבקר 744: תאריך-אלכסון באנגלית בסדר אמריקאי (חודש/יום). רק בהודעה לועזית (אנגלית), רק באלכסון:
# (א) השני > 12 והראשון ≤ 12 ⇒ הקריאה היחידה האפשרית היא חודש/יום («11/20» ⇒ 20.11);
# (ב) שתי הקריאות אפשריות — קריאת יום/חודש רחוקה (> 62 יום) וקריאת חודש/יום קרובה (0–14 יום קדימה) ⇒ הקרובה
#     («11/9» ביום 8.11 ⇒ מחר, לא 11.9 בשנה הבאה). כל השאר («12/1») ⇒ יום/חודש כמו קודם.
_SLASH_744_RX = re.compile(r"(?<![\d./])(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?(?![\d/])")


def _next_occurrence_744(today: date, mo: int, d: int, y: int | None) -> date | None:
    try:
        if y is not None:
            return date(y, mo, d)
        c = date(today.year, mo, d)
        return c if c >= today else date(today.year + 1, mo, d)
    except ValueError:
        return None


def _us_slash_744(t: str, today: date) -> str:
    if re.search(r"[א-ת]", t) or not re.search(r"[a-z]", t, re.I):
        return t

    def sub(m: re.Match[str]) -> str:
        a, b = int(m[1]), int(m[2])
        y = int(m[3]) + (2000 if m[3] and len(m[3]) == 2 else 0) if m[3] else None
        ys = f".{y}" if y else ""
        if b > 12 and 1 <= a <= 12:
            return f"{b}.{a}{ys}"
        if 1 <= a <= 12 and 1 <= b <= 12 and a != b:
            dm, md = _next_occurrence_744(today, b, a, y), _next_occurrence_744(today, a, b, y)
            if dm and md and 0 <= (md - today).days <= 14 and (dm - today).days > 62:
                return f"{b}.{a}{ys}"
        return m[0]
    return _SLASH_744_RX.sub(sub, t)


def _extract_date_core(t: str, today: date) -> tuple[date | None, bool]:
    # qa21 (q21-30 🔴): «I'm out of office today but I'll pay on November 18» / «אני לא במשרד היום אבל אשלם ב-18»
    # ⇒ ההבטחה נקבעה ל**היום** (ההשהיה נגמרת היום ⇒ תזכורת לפני המועד שהובטח). «היום» של היעדרות = למה לא עכשיו,
    # לא מועד תשלום (כמו «עכשיו» של מנהל 260). «I will pay today» לא נוגע.
    t = re.sub(_c(_ABSENT_TODAY), " ", t)
    # מבקר 723: תאריך ISO שנה-ראשונה («2026-11-20», «2026/11/20», «2026.11.20») ⇒ «20.11.2026», הצורה שכבר נקראת
    t = _ISO_DATE_723_RX.sub(lambda m: f"{int(m[3])}.{int(m[2])}.{m[1]}", t)
    t = _us_slash_744(t, today)   # מבקר 744
    t = _strip_neg_now(t)   # מנהל 484 (מבקר 302🟠 F)
    t = _strip_bound_immediacy_949(t)   # מנהל 949 (מבקר 770)
    he_off = _extract_offset_he_811(t, today)   # מנהל 811 (SSSSSSSSSSS): היסט מעוגן בעברית — לפני כללי העוגן עצמם
    if he_off is not None:
        return he_off
    en = _extract_date_en(t, today)
    if en is not None and en[0] is not None:
        return en
    if _s(r"(?<![\w])(?:מחרתיים)", t):
        return today + timedelta(days=2), False
    if _s(r"(?<![\w])(?:עד |כבר )?מחר(?![\w])", t):
        return today + timedelta(days=1), False
    # מנהל 260: «אני בעבודה עכשיו» / «עסוקה כרגע» = למה לא עכשיו, לא מועד תשלום (היה promise=היום ב-AWAITING_DATE)
    if _s(r"(?<![\w])(?:עכשיו|מיד|תיכף|בדקות הקרובות)(?![\w])",
          re.sub(_c(r"(?:בעבודה|עסוק\w*|בפגישה|בנהיגה|נוהג\w*|בדרכ|בחוצ לארצ|לא (?:יכול|יכולה|זמין|זמינה) (?:לדבר|לענות))\s+(?:\w+\s+)?עכשיו(?![\w])"), " ", t)):
        return today, False
    if _s(r"(?<![\w])(?:עוד |עד |כבר )?היום(?![\w])|(?<![\w])עוד מעט|בשעות הקרובות|הערב(?![\w])", t):
        return today, False
    # מנהל 944 (מבקר 766): «אשלם עוד שעה» / «בעוד כמה דקות» / «תוך חצי שעה» ⇒ היום (היה: בלי תאריך ⇒ «עד מתי?»)
    if _s(r"(?<![\w])(?:בעוד|תוך|עוד)\s+(?:כ)?(?:(?:חצי|רבע)\s+שעה|שעה|שעתיים|דקה|(?:כמה|מספר|\d{1,2}|" + _NUMW
          + r")\s+(?:דקות|שעות))(?![\w])", t):
        return today, False
    m = _s(r"(?:בעוד|תוך|עוד)\s+(\d{1,3}|" + _NUMW + r")\s*(ימים|יום|שבועות|שבוע)", t)
    if m:
        g = m.group(1)
        n = int(g) if g.isdigit() else _NUM_WORDS.get(g, 0)
        return today + timedelta(days=n * (7 if m.group(2).startswith("שבוע") else 1)), False
    if _s(r"(?:בעוד|תוך|עוד)\s+(?:כ)?חודשיים", t):
        return today + timedelta(days=60), False
    # מבקר 591 · NNNNNNNNNNNNN: «בעוד 3 חודשים / חצי שנה / שנה / שנה וחצי / שנתיים» — היה לא מפוענח ⇒ 3 ימים בלי הסלמה
    m = _s(r"(?:בעוד|תוך|עוד)\s+(?:כ)?(\d{1,2}|" + _NUMW + r")\s*(?:חודשימ|חודשים)(?![\w])", t)
    if m:
        g = m.group(1)
        n = int(g) if g.isdigit() else _NUM_WORDS.get(g, 0)
        if n:
            return _add_offset_811(today, n, "month"), False
    if _s(r"(?:בעוד|תוך)\s+(?:כ)?(?:חצי\s+שנה|שישה\s+חודשימ)(?![\w])", t):
        return _add_offset_811(today, 6, "month"), False
    if _s(r"(?:בעוד|תוך)\s+(?:כ)?שנה\s+וחצי(?![\w])", t):
        return _add_offset_811(today, 18, "month"), False
    if _s(r"(?:בעוד|תוך)\s+(?:כ)?שנתיימ(?![\w])", t):
        return _add_offset_811(today, 24, "month"), False
    if _s(r"(?:בעוד|תוך)\s+(?:כ)?שנה(?![\w])", t):
        return _add_offset_811(today, 12, "month"), False
    if _s(r"(?:בעוד|תוך|עוד)\s+(?:כ)?יומיים", t):
        return today + timedelta(days=2), False
    if _s(r"(?:בעוד|תוך|עוד)\s+(?:כ)?שבועיים", t):
        return today + timedelta(days=14), False
    if _s(r"(?:בעוד|תוך|עוד)\s+(?:כ)?שבוע(?!\w)", t) or _s(r"(?:תנו|תן|תני) לי (?:עוד )?שבוע", t):
        return today + timedelta(days=7), False
    if _s(r"(?:תנו|תן|תני) לי (?:עוד )?שבועיים", t):
        return today + timedelta(days=14), False
    if _s(r"(?:בעוד|תוך|עוד)\s+(?:כ)?חודש(?!\w)|(?:תנו|תן|תני) לי (?:עוד )?חודש", t):
        return today + timedelta(days=30), False
    he_named = _named_month_he(t, today)
    if he_named is not None and he_named[0] is not None:
        return he_named
    om = _ORD_DOM_RX.search(t) or _ORD_DOM_BARE_759.search(t)
    if om:
        day = _ORD_DOM[om.group(1)]
        if om.group(2) == "הבא":
            y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
            return date(y, mo, day), False
        return _month_day(today, day), False
    wd_dom = _s(r"(ראשון|שני|שלישי|רביעי|חמישי|שישי)\s*,?\s*(?:ה|ב)?-?(\d{1,2})(?![\d./:]|\s*(?:תשלומ|ש\"?ח|₪|שקל|אלף|חשבונ|ימים|יום|שבוע|חודש|%))", t)
    if wd_dom:
        return _weekday_with_day(today, _WEEKDAYS[wd_dom.group(1)], int(wd_dom.group(2)))
    # מנהל 879 (מבקר 661 FFFFFFFFFFFFFFFF 🟠): «בשבוע הבא ביום שלישי» / «ביום שלישי בשבוע הבא» ⇒ היה יום שלישי **השבוע**
    # («שבוע הבא» נבלע) — תזכורת שבוע לפני המועד המפורש. «שבוע הבא» צמוד ליום ⇒ היום הזה בשבוע שמתחיל בראשון הבא.
    nw = _s(r"(?:ב|ל)?שבוע\s+הבא\s*,?\s*(?:(?:ב|ל|עד\s+)?יומ\s+|ב|עד\s+ה?|ל)-?(ראשון|שני|שלישי|רביעי|חמישי|שישי)(?![\w])(?!\s+(?:ל|ב)(?:ה)?חודש)"
            r"|(?:(?:עד\s+|ב|ל)?יומ\s+|ב|עד\s+ה?|ל)-?(ראשון|שני|שלישי|רביעי|חמישי|שישי)\s*,?\s*(?:ב|של\s+(?:ה)?)?שבוע\s+הבא(?![\w])", t)
    if nw and not _s(r"(?:תשלום|חלק) (?:ה)?" + (nw.group(1) or nw.group(2)), t):
        return _next_weekday(today, 6) + timedelta(days=(_WEEKDAYS[nw.group(1) or nw.group(2)] + 1) % 7), False
    m = _s(r"(?:(?:עד |ב|ל)?יום |ב|עד ה?|ל)-?(ראשון|שני|שלישי|רביעי|חמישי|שישי)(?![\w])(?:\s+(?:ה)?(הבא|הקרוב)(?![\w]))?", t)
    if m and not _s(r"(?:תשלום|חלק) (?:ה)?" + m.group(1), t):
        # מנהל 881 (מבקר 662): «שבוע הבא» רחוק משם היום («…, לא השבוע אלא בשבוע הבא») ⇒ היום בשבוע הבא
        # מנהל 885 (מבקר 666): «בשבוע הבא יש לי חתונה, אז אשלם ביום רביעי בשבוע שאחריו» ⇒ שבוע אחרי השבוע הבא
        if not m.group(2) and _s(_WEEK_AFTER_885, t[m.end():]) and _s(r"שבוע\s+הבא(?![\w])", t[:m.start()]):
            return _next_weekday(today, 6) + timedelta(days=7 + (_WEEKDAYS[m.group(1)] + 1) % 7), False
        if not m.group(2) and not _m(r"\s+(?:הזה|השבוע)(?![\w])", t[m.end():]) and _next_week_scopes_weekday_881(t):
            return _next_weekday(today, 6) + timedelta(days=(_WEEKDAYS[m.group(1)] + 1) % 7), False
        # מנהל 887 (מבקר 668): «השבוע אין לי כסף, אשלם ביום שלישי» ⇒ שלישי בשבוע הבא; «בחודש הבא יהיה לי כסף…» ⇒ בחודש הבא
        if not m.group(2) and not _m(r"\s+(?:הזה|השבוע)(?![\w])", t[m.end():]):
            shifted = _weekday_in_money_window_887(t, today, _WEEKDAYS[m.group(1)])
            if shifted is not None:
                return shifted, False
        return _next_weekday_he(today, _WEEKDAYS[m.group(1)], m.group(2) or "")
    # מנהל 351 (מבקר 199): «אשלם 1.500 ב-10.12» ⇒ היה «עד איזה תאריך?» — החיפוש הראשון תפס «1.50» מתוך הסכום
    # (חודש 50 ⇒ ValueError) ונעצר. עכשיו: גבולות ספרה משני הצדדים (סכום באלפים עם נקודה אינו D.M), וממשיכים
    # למופע הבא כשהמופע לא תאריך תקין.
    for m in _c(r"(?<!\d)(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?(?!\d)").finditer(t):
        d, mo = int(m.group(1)), int(m.group(2))
        y = int(m.group(3)) if m.group(3) else today.year
        if y < 100:
            y += 2000
        # מנהל 481 (מבקר 300ℹ️): «ב-29.2» בלי שנה בשנה לא-מעוברת ⇒ 28.2 — כמו «29 בפברואר» (_named_date, 299🟡A).
        # עם שנה מפורשת («29.2.2027») — עדיין לא חוקי.
        clamp = mo == 2 and d == 29 and not m.group(3)
        try:
            cand = date(y, mo, 28 if clamp and not calendar.isleap(y) else d)
            if not m.group(3) and cand < today:
                # מבקר 724: יום-וחודש שעברו לפני פחות מחודש («ב-5.11» כשהיום 8.11) — כמעט תמיד טעות, לא «שנה הבאה»
                # (29.2 — יום שאין לו מופע כל שנה — ממשיך למופע הבא, מנהל 481)
                if (today - cand).days < 30 and not (d == 29 and mo == 2):
                    return None, True
                cand = date(y + 1, mo, 28 if clamp and not calendar.isleap(y + 1) else d)
            return cand, False
        except ValueError:
            continue
    m = _s(r"(?:ב|עד ה?)-?(\d{1,2})\s*(?:ל|ב)(?:ה)?(?:חודש)(?:\s+(?:ה)?(הבא))?", t)
    if m and 1 <= int(m.group(1)) <= 31:
        if m.group(2):   # מנהל 255: «ב-23 לחודש הבא» ⇒ היה 23 בחודש *הזה* (טעות בטוחה-בעצמה, חודש מוקדם מדי)
            y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
            return date(y, mo, min(int(m.group(1)), calendar.monthrange(y, mo)[1])), False
        return _month_day(today, int(m.group(1))), False
    # מבקר 197ג: «עד סוף החודש הבא» ⇒ היה 10 בחודש הבא («חודש הבא» נבדק לפני «סוף החודש») — שלושה שבועות מוקדם
    if _s(r"(?:בסופ|עד סופ|סופ) (?:ה)?חודש (?:ה)?הבא", t):
        y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        return date(y, mo, calendar.monthrange(y, mo)[1]), False
    if _s(r"(?:בתחילת|עד תחילת|בראשית) (?:ה)?חודש (?:ה)?(?:הבא|הקרוב)?|בחודש הבא|חודש הבא", t):
        y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        return date(y, mo, 10 if "חודש הבא" in t and "תחילת" not in t else 1), False
    if _s(r"(?:בסוף|עד סוף) (?:ה)?חודש", t):
        last = date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])
        if (last - today).days < 3:
            y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
            last = date(y, mo, calendar.monthrange(y, mo)[1])
        return last, False
    # מנהל 951 (מבקר 772): «באמצע החודש» / «עד אמצע החודש» ⇒ ה-15 («החודש הבא» נפתר למעלה; «שעבר» = עבר)
    if _s(r"(?<![\w])(?:ב|ל)?אמצע (?:ה)?חודש(?! (?:ה)?(?:שעבר|קודמ))", t):
        return _mid_month_951(today)
    # מנהל 263 (q14-22): «אעביר מתישהו שבוע הבא» ⇒ היה ראשון הבא (ניחוש בטוח); «מתישהו/במהלך/באמצע» ⇒ מעורפל
    if _s(r"(?:מתישהו|איפשהו|באיזשהו שלב|במהלכ|באמצע)\s+(?:ה|ב)?שבוע (?:ה)?הבא", t):
        return None, True
    # גבי מנוע (מבקר 466 BBBBBBBBB): «אשלם בסוף השבוע הבא» ⇒ היה ראשון של השבוע הבא («סוף» נבלע) — תזכורת
    # ארבעה ימים לפני המועד. «סוף השבוע הבא» ⇒ חמישי של אותו שבוע (יום העבודה האחרון), לא לפניו.
    if _s(r"(?:בסופ|עד סופ|לקראת סופ|סופ) (?:ה)?שבוע (?:ה)?הבא", t):
        return _next_weekday(today, 6) + timedelta(days=4), False
    if _s(r"(?:בשבוע הבא|שבוע הבא)", t):
        # מבקר 745: «אשלם בשבוע הבא» = במהלך השבוע ⇒ חמישי שלו (כמו «סוף השבוע הבא»); «עד / לפני שבוע הבא» ⇒ ראשון
        if _s(r"(?:עד|לפני|לא\s+יאוחר\s+מ)\s*(?:ה|ל|תחילת\s+ה)?שבוע (?:ה)?הבא", t):
            return _next_weekday(today, 6), False
        return _next_weekday(today, 6) + timedelta(days=4), False
    if _s(r"(?:" + _HOLIDAY_VAGUE + r"|משכורת|אחרי החג|אחרי החגים|כשאקבל|כשיהיה|כשיהיה לי|בקרוב|בהקדם|בימים הקרובים|"
                 r"כמה ימים|מתישהו|אחרי שאקבל|לקראת|כשאחזור|כשאסתדר)", t):
        return None, True
    if he_named is not None:
        return he_named
    return en or (None, False)  # מעורפל באנגלית רק אם אין תאריך עברי מדויק


# מנהל 255: יום בחודש לבד כתשובה ל«עד מתי?» — «ב-23», «עד ה-17», «17», «בעשרים», «the 17th» ⇒ היה «לא ברור» וכרטיס
# לבעלים, אף שהלקוח ענה בדיוק על השאלה. רק בהקשר (AWAITING_DATE; ב-PROMISED רק עם מילת יחס — עדכון מועד), ורק כשכל
# ההודעה היא התאריך (+ מילות מילוי) ⇒ «ב-3 תשלומים», «שילמתי 17», «ב-500» לא נתפסים. בלי הקשר ⇒ ביט-זהה.
_EN_ORDW = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
            "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
            "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19, "twentieth": 20,
            "thirtieth": 30}
for _w, _v in list(_EN_ORDW.items())[:9]:
    _EN_ORDW[f"twenty {_w}"] = _EN_ORDW[f"twenty-{_w}"] = 20 + _v
_EN_ORDW["thirty first"] = _EN_ORDW["thirty-first"] = 31
_EN_ORDW_RX = "|".join(sorted(_EN_ORDW, key=len, reverse=True))
_BARE_LEAD_HE = (r"(?:(?:אז|אולי|נגיד|בערך|כנראה|טוב|אוקיי|אוקי|סבבה|בסדר|כן|יאללה|בעצם|רגע|סליחה|תיקון|אני חושב|אני חושבת"
                 r"|אשלם|אעביר|אסדר|אפקיד|נשלם|נעביר|נסדר|אשתדל|אנסה|עד|כנראה רק|רק|בערך|משהו כמו|נגיד ש"
                 # מנהל 256: «אני אשלם הכל ב-30», «אעביר את היתרה ב-20»
                 r"|אני|אנחנו|הכל|הכול|את הכל|את הכול|את זה|את החוב|את היתרה|את התשלום|את הסכום"
                 # מנהל 526 («הבא» של 525): «אוכל לשלם ב-15» / «אני יכולה להעביר ב-15» ⇒ הבטחה בלי מועד. מודאל + מקור
                 # צמודים בלבד (fullmatch — «לא אוכל…», «אם אוכל…», «לא בטוח שאוכל…» לא מתאימים לכל-ההודעה ⇒ לא נוגעים)
                 r"|(?:אוכל|נוכל|יכול|יכולה|יכולימ|יכולות|מסוגל|מסוגלת) (?:לשלמ|להעביר|לסדר|להסדיר|לסגור|להפקיד)"
                 r"(?: (?:לכמ|לכנ|לכ|לך))?)\W*)*")
_BARE_TAIL_HE = r"(?:\W*(?:בסדר|אוקיי|אוקי|תודה|בערך|בעזרת ה'?|בע\"?ה|אם אפשר|אם זה בסדר|זה בסדר|אפשר|מקווה|נראה לי))*\W*"
_BARE_DAY_HE = (r"(?:(?:עד|על|ביום|עד יום|לקראת|בסביבות|סביבות|באזור)\s*)?(?P<pre>ב|ה|ל|בה|לה|עד ה)?-?\s*"
                r"(?P<d>\d{1,2}(?!\d|[.,/:]\d)|(?:" + _HE_DAYW_RX + r")(?![\w]))"
                r"(?:\s*(?:ב|ל)?(?:ה)?חודש(?:\s+(?:ה)?(?P<nx>הבא|הקרוב|הזה))?)?"
                r"(?:\s+(?:בערב|בבוקר|בצהריים|בלילה|הקרוב|הזה))?")
_BARE_DAY_EN = (r"(?:(?:ok|okay|maybe|probably|around|about|um|uhh?|i'?ll\s+pay|i\s+will\s+pay|i'?ll\s+transfer|pay|actually"
                r"|let'?s\s+say|say|sorry)\W*)*(?P<prep>on|by|until|till|before|around)?\s*(?:the\s+)?"
                r"(?:(?P<d>\d{1,2})(?P<ord>st|nd|rd|th)?|(?P<w>" + _EN_ORDW_RX + r"))"
                r"(?:\s+of\s+(?:the\s+)?(?P<nx>next|this)\s+month)?(?:\W*(?:ok|okay|thanks|thank\s+you|if\s+that'?s\s+ok|please))*\W*")


def _bare_day(t: str, today: date, need_marker: bool = False) -> date | None:
    """יום בחודש לבד (כל ההודעה). need_marker: חובה מילת יחס/סיומת סודרת — לא «17» לבד."""
    m = re.fullmatch(_c(_BARE_LEAD_HE + _BARE_DAY_HE + _BARE_TAIL_HE), t)
    if m:
        g = m.group("d")
        day = int(g) if g.isdigit() else _HE_DAYW.get(g)
        marked = bool(m.group("pre")) or not g.isdigit() or bool(re.search(_c(r"(?:עד|על|ביום|חודש)"), m.group(0)))
        nx = m.group("nx")
    else:
        m = re.fullmatch(_BARE_DAY_EN, t) if re.search(r"[a-z]", t) else None
        if not m:
            return None
        day = int(m.group("d")) if m.group("d") else _EN_ORDW.get(re.sub(r"\s+", " ", m.group("w") or ""))
        marked = bool(m.group("prep") or m.group("ord") or m.group("w") or m.group("nx"))
        nx = {"next": "הבא", "this": "הזה"}.get(m.group("nx") or "")
    if not day or not 1 <= day <= 31 or (need_marker and not marked):
        return None
    if nx in ("הבא",):
        y, mo = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        return date(y, mo, min(day, calendar.monthrange(y, mo)[1]))
    return _month_day(today, day)


# מנהל 511 (מבקר 323🟡 BB): תשובה ל«עד מתי?» — «ב-15» לבד ⇒ 15, אבל כל מילה חיובית נוספת הפילה אותו ⇒ UNKNOWN + כרטיס:
# «אין בעיה ב-15», «לא, ב-15», «ב-15 בטוח», «לא שכחתי, ב-15», «אצליח ב-15», «ב-15 זה אפשרי», «בלי לחץ, ב-15».
# רשימה **סגורה** של מילים חיוביות לפני/אחרי, ורק ביום עם מילת-יחס (need_marker). רץ **אחרי** _strip_neg_now — שלילה
# צמודה («לא ב-15», «ב-15 לא בטוח», «אין סיכוי ב-15», «לא אצליח ב-15») כבר נמחקה, ו«לא» לבדו נלקח רק כמילת-תשובה
# עם פיסוק אחריו («לא, ב-15»). כל מה שלא ברשימה («אני לא חושב שאצליח ב-15») ⇒ ללא שינוי (שאלה/כרטיס).
_POS_FILL_HE = (r"(?:אין\s+(?:שום\s+)?בעיה|בלי\s+(?:שום\s+)?בעיה|לא\s+בעיה|אין\s+לחץ|בלי\s+לחץ|לא\s+שכחתי|לא\s+שכחנו"
                r"|אצליח|נצליח|בטוח|בטוחה|בטח|בוודאי|ודאי|בהחלט|כמובן|בסדר\s+גמור|(?:זה\s+)?אפשרי|(?:זה\s+)?מתאים(?:\s+לי)?"
                r"|לא(?=\s*[,.!;:—–-]))")
_POS_DAY_LEAD = r"^\W*(?:" + _POS_FILL_HE + r"(?![\w])\W*)+"
_POS_DAY_TAIL = r"(?:\s*[,.!;:—–-]?\s*(?:" + _POS_FILL_HE + r")(?![\w]))+\W*$"
_POS_FILL_EN = (r"(?:no\s+problem|no\s+worries|sure|for\s+sure|definitely|of\s+course|absolutely|yes|yeah|yep"
                r"|that\s+works|works|fine|i\s+didn'?t\s+forget|no(?=\s*[,.!;:—–-]))")
_POS_DAY_LEAD_EN = r"^\W*(?:" + _POS_FILL_EN + r"\b\W*)+"
_POS_DAY_TAIL_EN = r"(?:\s*[,.!;:—–-]?\s*(?:" + _POS_FILL_EN + r")\b)+\W*$"


def _bare_day_positive(t: str, today: date) -> date | None:
    """יום-לבד עם מילים חיוביות מרשימה סגורה לפני/אחרי (מבקר 323 BB). רק אחרי מחיקת השלילה הצמודה."""
    u = re.sub(_c(_POS_DAY_TAIL), "", re.sub(_c(_POS_DAY_LEAD), "", t))
    if re.search(r"[a-z]", u, re.I):
        u = re.sub(_POS_DAY_TAIL_EN, "", re.sub(_POS_DAY_LEAD_EN, "", u, flags=re.I), flags=re.I)
    u = u.strip()
    if not u or u == t.strip():
        return None
    return _bare_day(u, today, need_marker=True)


# ═══ מנהל 263 (סט QA #14) · צורות הבטחה שלא נתפסו ═══
# «ב20 אני משלמת» (תאריך לפני הפועל), «next tuesday אנימשלמת» (אני צמוד), «אשלם בביט ב-19» (אמצעי תשלום בין הפועל
# ליום), «אשלם שני הבא» (יום בשבוע בלי «ב»/«ביום»). מנרמלים לצורה שהכללים הקיימים כבר מכירים — רק להבטחה ותאריך.
_PV_HE = r"(?:אשלמ|נשלמ|אעביר|נעביר|אסדר|נסדר|אפקיד|נפקיד)"
_PAY_METHOD_HE = r"(?:ב|דרכ\s+)(?:ה)?(?:ביט|פייבוקס|העברה(?: בנקאית)?|אשראי|כרטיס(?: אשראי)?|מזומנ|צ'?ק|paybox|bit)"


def _promise_prep(t: str) -> str:
    t = re.sub(_c(r"(?<![\w])(אני|אנחנו)(?=(?:משלמ|מעביר|מסדר|אשלמ|אעביר)\w*)"), r"\1 ", t)
    t = re.sub(_c(r"(?<![\w])(" + _PV_HE + r")\s+" + _PAY_METHOD_HE + r"(?![\w])"), r"\1", t)
    t = re.sub(_c(r"^\W*((?:ב|עד ה?)-?\s*\d{1,2})(?![\d./:])\s+(?:אני |אנחנו )?"
                  r"(?:משלמ|משלמת|משלמימ|מעביר|מעבירה|מעבירימ|אשלמ|אעביר|נשלמ|נעביר)(?![\w])"), r"אשלמ \1", t)
    t = re.sub(_c(r"(?<![\w])(" + _PV_HE + r")\s+(ראשונ|שני|שלישי|רביעי|חמישי|שישי)\s+(?=(?:ה)?(?:הבא|הקרוב)(?![\w]))"),
               r"\1 ביומ \2 ", t)
    return t


# מנהל 263 (STATUS 262 «הבא» AI; q14-23/26/27): הודעה ראשונה שהיא *רק* מועד, בלי פועל — «חמישי הבא», «ב-15»,
# «אחרי המשכורת, ב-1 לדצמבר» ⇒ היה «לא ברור» וכרטיס לבעלים. כל ההודעה = מילות מילוי + מועד; יום בשבוע לבד חייב
# מילת יחס («ביום», «ב») או «הבא/הקרוב» («שני» לבד יכול להיות מספר). «הבא» עמום ⇒ (None, True) ⇒ «עד איזה תאריך?».
_DATE_ONLY_LEAD = (r"^\W*(?:(?:אז|טוב|אולי|בערכ|כנראה|נגיד|רק|בסדר|אוקיי|אוקי|סבבה|כנ|יאללה"
                   r"|(?:אחרי|לאחר) (?:ה)?משכורת|כשתיכנס (?:ה)?משכורת)\W+)*")


def _date_only(t: str, today: date) -> tuple[date | None, bool] | None:
    u = re.sub(_c(_DATE_ONLY_LEAD), "", t)
    wm = _fm(r"\W*((?:(?:עד )?(?:ב)?יומ\s+)|ב)?(ראשונ|שני|שלישי|רביעי|חמישי|שישי)(?:\s+(?:ה)?(הבא|הקרוב))?\W*", u)
    if wm:
        if not (wm.group(1) or wm.group(3)):
            return None
        return _next_weekday_he(today, _WEEKDAYS[wm.group(2)], wm.group(3) or "")
    bd = _bare_day(u, today, need_marker=True)
    if bd is not None:
        return bd, False
    if _fm(r"\W*(?:ב|עד |עד ה|ה)?-?\s*\d{1,2}\s*-?\s*(?:(?:ב|ל)חודש\s+|של\s+)?(?:ב|ל)?-?\s?(?:" + _HE_MON + r")\W*", u):
        nm = _named_month_he(u, today)
        if nm is not None and nm[0] is not None:
            return nm
    return None


# מנהל 264 (qa14 q14-19, «הבא» AI): בקשת שינוי בהסדר שכבר הוצע/אושר — «can we move the first payment ל-20? לא ל-10»,
# «אפשר להזיז את התשלום הראשון ל-20?», «להוריד את התשלום החודשי ל-200». היה: «לא ברור» (כרטיס בלי הקשר),
# ו«שהתשלום השני יהיה בתחילת החודש» ⇒ הבטחה ⇒ «עד איזה תאריך?» ללקוח שכבר יש לו הסדר.
# רץ רק כשיש הסדר בשיחה (AWAITING_PLAN_REPLY / PLAN_PENDING_OWNER עם offered_plan).
_CHG_VERB = (r"(?<![\w])(?:ש|ו|ה)?(?:להזיז|להעביר|לדחות|להקדימ|לשנות|לזוז|להוריד|להפחית|להגדיל|להקטינ|לעדכנ"
             r"|תזיזו|תעבירו|תדחו|תקדימו|תשנו|תורידו|תעדכנו|נזיז|נעביר|נדחה|נשנה|נוריד|אפשר שה?תשלומ)(?![\w])"
             r"|\b(?:move|change|shift|push|postpone|reschedule|lower|reduce|delay)\b"
             # מנהל 299 (qa18 q18-02): «Could the first installment be pushed back?» על הסדר מאושר ⇒ «pushed» לא נתפס ⇒
             # PLAN_REQUEST רגיל ⇒ הצעה **חדשה וזהה** והמצב חזר ל-AWAITING_PLAN_REPLY. נטיות (בלי change — «changed my mind»)
             r"|\b(?:mov|shift|push|postpon|reschedul|delay)(?:e|ed|es|ing|s|d)\b")
_CHG_OBJ = (r"(?<![\w])(?:ש|ו|ב|ל|מ|את )?(?:ה)?(?:תשלומ|תשלומימ|הסדר|פריסה|תאריכ|תאריכימ|מועד|מועדימ|סכומ)(?![\w])"
            r"|\b(?:payments?|installments?|instalments?|plan|dates?|amount)\b"
            # מנהל 299 (qa18 q18-01): «can we move the first one to next month?» ⇒ היה «לא זיהיתי»
            r"|\b(?:first|second|third|fourth|last|next)\s+one\b")
_CHG_ORD = (r"(?:ה)?תשלומ (?:ה)?(ראשונ|שני|שלישי|רביעי|חמישי|שישי|אחרונ|הבא|החודשי|הקרוב)(?![\w])"
            r"|\b(first|second|third|fourth|last|next|monthly) (?:payment|installment|instalment)\b")
_ORD_N = {"ראשונ": 1, "first": 1, "שני": 2, "second": 2, "שלישי": 3, "third": 3, "רביעי": 4, "fourth": 4,
          "חמישי": 5, "שישי": 6}
# מנהל 292 («הבא» פיתוח מ-291 (א)): «שילמתי את התשלום הראשון» כשיש הסדר שבעל העסק אישר ⇒ היה כרטיס «טוען/ת
# ששילם/ה 1,200 ₪» (כל החוב) — מטעה: הלקוח טוען לתשלום אחד מההסדר. מזהים תשלום מסוים לפי סדר (ראשון…שישי, אחרון,
# first…fourth, last) או מספר («תשלום 2», «installment #2»). «הבא»/«החודשי» לא מזוהים — לא ברור לאיזה תשלום הכוונה.
# כמה תשלומים («שני התשלומים הראשונים», «2 payments») ⇒ None, נשאר כמו קודם.
_PAID_INST_NUM = (r"(?<![\w])(?:ה)?תשלומ (?:מס(?:פר)?'?\s*|#\s*)?(\d)(?![\d\w])"
                  r"|\b(?:payment|installment|instalment)\s*(?:no\.?\s*|number\s*|#\s*)?(\d)\b")


def paid_installment(t: str, plan: tuple[Installment, ...]) -> Installment | None:
    """התשלום מתוך ההסדר שהלקוח טוען ששילם, או None כשלא צוין תשלום אחד ברור (או מחוץ להסדר)."""
    if not plan or _s(r"(?<![\w])(?:שני|שלושת|כל) ה?תשלומימ|תשלומימ|\b(?:payments|installments|instalments|both)\b", t):
        return None
    n = None
    om = _s(_CHG_ORD, t)
    if om:
        w = om.group(1) or om.group(2)
        n = len(plan) if w in ("אחרונ", "last") else _ORD_N.get(w)
    else:
        nm = _s(_PAID_INST_NUM, t)
        if nm:
            n = int(nm.group(1) or nm.group(2))
    if not n or n > len(plan):
        return None
    return plan[n - 1]


# מנהל 294 («הבא» מ-292 (א)): «שילמתי את התשלום הבא» / «את התשלום של החודש» / «paid this month's installment» ליד
# הסדר בתוקף ⇒ היה כרטיס «טוען/ת ששילם/ה 1,200 ₪» (כל החוב). **איזה** תשלום — לא מנחשים (ההכרעה אצל בעל העסק);
# אבל כשכל התשלומים באותו סכום, **הסכום** ידוע בלי ניחוש. סכומים שונים ⇒ «תשלום מההסדר», בלי סכום.
_PAID_INST_ANY = (r"(?<![\w])(?:ה)?תשלומ\s+(?:ה(?:בא|חודשי|קרוב|נוכחי)|של\s+(?:ה)?חודש(?:\s+(?:הזה|הנוכחי))?"
                  r"|לחודש\s+(?:הזה|הנוכחי)|החודש)(?![\w])"
                  r"|\b(?:(?:the|my)\s+)?(?:next|monthly|this\s+month'?s?|current)\s+(?:payment|installment|instalment)\b"
                  r"|\b(?:payment|installment|instalment)\s+for\s+this\s+month\b")


# מנהל 295 (AI «הבא» מ-294): אותה טענה בלי המילה «תשלום» — «שילמתי את של החודש», «שילמתי לחודש הזה»,
# «העברתי את הבא», «שילמתי החודש», «I paid this month», «paid the next one» ⇒ היה כרטיס «שילם/ה 1,200 ₪» (כל
# החוב). הקורא כבר זיהה טענת תשלום ויש הסדר בתוקף, אז «של החודש» / «הבא» כאן = תשלום אחד מההסדר.
# «החודש» לבד — רק צמוד לפועל תשלום («שילמתי (כבר) החודש»), כי «החודש» במקום אחר הוא רק זמן.
_PAID_INST_ELLIPTIC = (
    r"(?<![\w])את\s+(?:ה(?:בא|חודשי|קרוב|נוכחי)|של\s*(?:ה)?חודש|(?:ה)?חודש(?:\s+(?:הזה|הנוכחי))?)(?![\w])"
    r"|(?<![\w])(?:ל|על\s+ה|בשביל\s+ה)חודש\s+(?:הזה|הנוכחי)(?![\w])"
    r"|(?<![\w])(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי|הפקדנו)\s+(?:כבר\s+|את\s+)?(?:ל?החודש|של\s*החודש)(?![\w])"
    r"|\b(?:the\s+|my\s+)?(?:next|monthly|current)\s+one\b|\bthis\s+month'?s\b(?!\s+(?:payment|installment|instalment))"
    r"|\b(?:paid|transferred|sent)\s+(?:it\s+|already\s+)?(?:for\s+)?this\s+month\b")

# מנהל 296 (נמצא ב-295 ולא תוקן): «שילמתי לחודש נובמבר» / «שילמתי את של נובמבר» / «I paid for November» ליד הסדר
# בתוקף ⇒ היה כרטיס «שילם/ה 1,200 ₪» (כל החוב). שם חודש **עשוי** לציין תשלום מסוים לפי מועד — אבל זה ניחוש
# (מועד מאוחר/מוקדם, חודש קודם שלא שולם). שמרני: אותו מסלול 294 «תשלום אחד, בלי לציין איזה»; איזה = בעל העסק.
# רק כשהחודש מסומן כמושא («ל/של/את/עבור/for/'s») — «שילמתי בנובמבר» (זמן) לא נכלל. «אב»/«שבט» לבד — רק עם «חודש».
_MONTH_BARE = (r"(?:ינואר|פברואר|מרצ|מארס|אפריל|מאי|יוני|יולי|אוגוסט|ספטמבר|אוקטובר|נובמבר|דצמבר"
               r"|תשרי|(?:מר)?חשו?ון|כסלו|טבת|אדר(?:\s+[אב]'?)?|ניסנ|איי?ר|סיו?ונ|תמוז|אלול)")
_MONTH_ANY = r"(?:" + _MONTH_BARE + r"|אב|שבט)"
_MONTH_EN = (r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
             r"|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)")
_PAID_INST_MONTH = (
    r"(?<![\w])(?:(?:את|של|עבור|בשביל|על)\s+(?:ה)?|ל|ל-|ש)?חודש\s+" + _MONTH_ANY + r"(?![\w])"
    r"|(?<![\w])(?:(?:את\s+)?של|את|עבור|בשביל)\s+" + _MONTH_BARE + r"(?![\w])"
    r"|(?<![\w])ל-?" + _MONTH_BARE + r"(?![\w])"
    r"|(?<![\w])(?:ה)?תשלומ\s+(?:של\s+|ל-?)?" + _MONTH_ANY + r"(?![\w])"
    r"|\b(?:for|the)\s+" + _MONTH_EN + r"\b|\b" + _MONTH_EN + r"'s\b"
    r"|\b" + _MONTH_EN + r"\s+(?:payment|installment|instalment|one)\b")

# «הכל» / «את כל החוב» / «in full» — הלקוח אומר שכל החוב שולם, לא תשלום אחד
_PAID_ALL = (r"(?<![\w])(?:את\s+)?(?:ה)?(?:כל|כול)(?![\w])|(?<![\w])(?:ה)?יתרה(?![\w])"
             r"|\b(?:everything|in\s+full|the\s+whole|the\s+rest|all\s+of\s+it|the\s+balance)\b")


def paid_unspecified_installment(t: str, plan: tuple[Installment, ...]) -> bool:
    """הלקוח טוען ששילם תשלום **אחד** מההסדר בלי לציין איזה («הבא», «של החודש»)."""
    if not plan or _s(r"(?<![\w])(?:שני|שלושת|כל) ה?תשלומימ|תשלומימ|\b(?:payments|installments|instalments|both)\b", t):
        return False
    if _s(_PAID_INST_ANY, t):
        return True
    return bool(_s(_PAID_INST_ELLIPTIC, t) or _s(_PAID_INST_MONTH, t)) and not _s(_PAID_ALL, t)


# חלופה שנדחית: «לא ל-10», «ולא ב-10», «במקום ה-10», «instead of the 10th», «not the 10th»
_CHG_NOT = (r"(?:(?<![\w])(?:ו?לא|במקומ|ולא כמו)\s+(?:ה|ב|ל|עד)?-?\s*\d{1,2}(?:[./]\d{1,2})?(?:\s*(?:ב|ל)?(?:חודש))?(?![\d\w])"
            r"|\b(?:not|instead\s+of)\s+(?:on\s+)?(?:the\s+)?\d{1,2}(?:st|nd|rd|th)?\b)")


def plan_change(t: str) -> tuple[int | None, str] | None:
    """בקשת שינוי בהסדר קיים ⇒ (מספר התשלום שמבקשים לשנות או None, סוג: 'date'|'amount'|'count'|'other').
    None ⇒ לא בקשת שינוי. שואל רק על הטקסט; ההקשר (יש הסדר) נבדק אצל הקורא."""
    om = _s(_CHG_ORD, t)
    verb = _s(_CHG_VERB, t)
    if not (verb and _s(_CHG_OBJ, t)) and not (om and _s(r"(?:ב|ל)-?\s*\d{1,2}(?![\d\w])|במקומ|יהיה|יהיו|תהיה"
                                                         r"|\b(?:on|to)\s+(?:the\s+)?\d{1,2}", t)):
        return None
    n = None
    kind = "other"
    if om:
        w = om.group(1) or om.group(2)
        n = _ORD_N.get(w)
        if w in ("החודשי", "monthly"):
            kind = "amount"
    if _s(r"(?:להוריד|להפחית|להגדיל|להקטינ|תורידו|נוריד|lower|reduce)", t) or extract_monthly_amount(t):
        kind = "amount"
    elif extract_installments(t) and _s(r"\d{1,2}\s*תשלומימ|\d{1,2}\s+(?:payments|installments)", t):
        kind = "count"
    elif kind == "other" and change_date(t, date(2000, 1, 1)) is not None:
        kind = "date"
    return n, kind


# מנהל 266: חזרה מהסדר שהלקוח כבר אישר (או שבעל העסק כבר אישר) — «אני מבטלת את ההסדר», «חזרתי בי»,
# «לא מתאים לי בסוף», «I changed my mind». רק מילים שמדברות על ההסדר עצמו; ההקשר נבדק אצל הקורא.
_RETRACT = (
    r"(?<![\w])(?:ש|ו)?(?:מבטל|מבטלת|מבטלים|לבטל|תבטלו|נבטל|ביטול|מוותר|מוותרת|לוותר)\s+(?:על\s+)?(?:\w+\s+){0,2}?"
    r"(?:את\s+)?(?:ה)?(?:הסדר|פריסה|תשלומים|הצעה|עסקה)(?![\w])"
    r"|(?<![\w])(?:חוזר|חוזרת|חוזרים|חזרתי|חזרנו)\s+(?:בי|בו|בה|בנו)(?![\w])"
    r"|(?<![\w])(?:ש|ו|כי)?(?:התחרטתי|התחרטנו|מתחרט|מתחרטת)(?![\w])"
    # מנהל 269 (qa15 q15-11): «האמת שהתחרטתי לגבי ההסדר, תבטלו אותו בבקשה» ⇒ היה הצעה חדשה (plan_request)
    r"|(?<![\w])(?:ש|ו)?(?:תבטלו|לבטל|נבטל|מבטלת|מבטל)\s+(?:לי\s+|לנו\s+)?(?:אותו|אותה)(?![\w])"
    r"|לא (?:אוכל|אצליח|נוכל|נצליח|יכול|יכולה|יכולים|מצליח|מצליחה) (?:לעמוד|לשלם)\s+(?:ב|את )?(?:ה)?(?:תשלומים|הסדר|פריסה)(?![\w])"
    r"|^\W*(?:בעצם|בסוף)\s*,?\s*לא(?![\w])"
    r"|לא (?:מתאים|מתאימה|מסתדר|מסתדרת|טוב)(?: לי| לנו)? בסוף"
    r"|לא (?:רוצה|רוצים|מעוניין|מעוניינת) (?:ב|את )?(?:ה)?(?:הסדר|פריסה|תשלומים)(?![\w])"
    r"|\bchang(?:ed|ing)\s+(?:my|our)\s+minds?\b|\bback(?:ing)?\s+out\b"
    r"|\bwithdraw\w*\s+(?:from\s+)?(?:the\s+|my\s+)?(?:plan|arrangement|agreement)\b"
    r"|\bcancel\w*\s+(?:the\s+|my\s+|this\s+|our\s+)?(?:payment\s+)?(?:plan|installments?|instalments?|arrangement|payments)\b"
    r"|\bnever\s*mind\s+(?:the\s+)?(?:plan|installments?|payments)\b")


# «אל תבטלו את ההסדר», «לא מבטלת», «לא חוזרת בי», «don't cancel» — ההפך מחזרה
_RETRACT_NEG = (r"(?<![\w])(?:לא|אל|אין|בלי)\s+(?:\w+\s+)?(?:מבטל|מבטלת|מבטלים|לבטל|תבטלו|נבטל|ביטול|חוזר|חוזרת|מוותר|מוותרת"
                r"|מתחרט|מתחרטת|צריך לבטל)(?![\w])|\b(?:don'?t|do\s+not|not|no\s+need\s+to)\s+(?:\w+\s+)?cancel\w*\b")


# מנהל 267 («הבא» AI מ-266): הצעה נגדית במספר תשלומים *אחרי* שהלקוח אישר הסדר (PLAN_PENDING_OWNER) —
# «לא מסתדר לי, אולי 6?», «3 payments is still too much, can we do 6 instead?», «4 זה הרבה, אולי 8». היה:
# «לא ברור» (כרטיס בלי הקשר), או גרוע — «לא מסתדר»/«too much» ⇒ plan_retract ⇒ «↩️ חוזר/ת בו», והבקשה הממשית (6)
# אבדה. גם ב-AWAITING_PLAN_REPLY: «too much, can we do 6 instead?» ⇒ דחייה; «6 instead» / «six instead» ⇒ «לא ברור».
# המספר שאחרי הסמן («אולי/אפשר/מה עם/can we do/what about/make it», או «N instead») — לא הראשון בהודעה
# («3 תשלומים זה הרבה, אולי 6?» = 6). ב-PLAN_PENDING_OWNER זהירים יותר (ההסדר כבר אושר ע״י הלקוח):
# בלי ספרה לבד, בלי «ב-6» / «עד ה-6» (יכול להיות תאריך), 2–12 בלבד, ושונה מההסדר הנוכחי.
_CNT_EN_NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
           "eleven": 11, "twelve": 12}
_CNT_TAIL = (r"(?![\d\w]|\s*(?:₪|ש\"ח|שח|שקל|ימימ|יומ|לחודש|בחודש|באותו|ב?(?:ינואר|פברואר|מרצ|אפריל|מאי|יוני|יולי"
             r"|אוגוסט|ספטמבר|אוקטובר|נובמבר|דצמבר)|[./:%]\d|%|nis|ils|days?|weeks?|st\b|nd\b|rd\b|th\b|of\s+the\s+month)"
             # critic סבב 130: «can we do two fifty a month?» = 250 לחודש, לא «2 תשלומים» (הצעה של 600 ₪ ללקוח שאמר 250)
             r"|[\s-]+(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b)")
_CNT_HE = (r"(?:^|[\s,.;!?(])(?:אולי|אפשר|ואמ|ומה אמ|מה עמ|מה לגבי|ואולי)\s+(?:בעצמ\s+|רק\s+|גמ\s+)?(?P<pre>(?:ב|ל)-?\s*)?"
           r"(?P<n>\d{1,2}|" + _NUMW + r")(?:\s*(?:תשלומימ|תשלומי|חלקימ|פעמימ|פעימות))?" + _CNT_TAIL)
_EN_NW = "|".join(_CNT_EN_NUM)
_CNT_EN = (r"\b(?:(?:can|could)\s+(?:we|i)\s+(?:do|make\s+it|have\s+it\s+in|go\s+with|split\s+it\s+(?:in|into)|pay\s+(?:it\s+)?in)"
           r"|what\s+about|how\s+about|make\s+it|maybe)\s+(?P<pre>in\s+)?(?P<n>\d{1,2}|" + _EN_NW + r")"
           r"(?:\s+(?:payments|installments|instalments|months))?" + _CNT_TAIL +
           r"|(?<![\w])(?P<n2>\d{1,2}|" + _EN_NW + r")\s+(?:(?:payments|installments|instalments|months)\s+)?instead\b")


def plan_counter(t: str, current: int = 0, pending: bool = False) -> int | None:
    """הצעה נגדית במספר תשלומים בתוך הסדר שבשיחה ⇒ המספר, או None. ההקשר (יש הסדר) נבדק אצל הקורא."""
    for rx in (_CNT_HE, _CNT_EN):
        for m in _c(rx).finditer(t):
            g = m.groupdict().get("n") or m.groupdict().get("n2") or ""
            n = int(g) if g.isdigit() else (_NUM_WORDS.get(g) or _CNT_EN_NUM.get(g) or 0)
            if pending and (m.groupdict().get("pre") and rx is _CNT_HE or not 2 <= n <= 12 or n == current):
                continue
            if 1 <= n <= 36:
                return n
    return None


# מנהל 268 («הבא» AI מ-267): הצעה נגדית בסכום החודשי אחרי שהלקוח אישר הסדר (PLAN_PENDING_OWNER) או באמצע הצעה —
# «300 בחודש זה הרבה, אולי 200?», «can we do 200 a month instead?», «what about 150 per month?». היה:
#  · PENDING «300 בחודש זה הרבה, אולי 200?» ⇒ הצעה *זהה* (4×300 — הסכום הראשון בהודעה = ההסדר הקיים), «ביקש/ה פריסה»
#    בלי שבעל העסק יודע שזה שינוי בהסדר שכבר אושר; «can we do 200 a month?» ⇒ «לא ברור».
#  · AWAITING «אולי 200 בחודש?» ⇒ «ביקש/ה 20 תשלומים ⚠️ מעל התקרה» (ספרה לבד נקראה מתוך 200).
# הסכום שאחרי הסמן («אולי / אפשר / מה עם / can we do / what about / how about / maybe»), רק כשיש עוגן חודשי
# בהודעה (בחודש / לחודש / a month / monthly — ליד הסכום החדש או ליד הישן) ⇒ אחרת «אולי 300?» יכול להיות תשלום חד-פעמי.
_CTR_AMT = r"(?:₪|\$|nis\s*|ils\s*)?(?P<a>\d{1,3}(?:,\d{3})+|\d{2,5})(?:[.,](?P<f>\d{2}))?(?![\d.,/:])"   # מנהל 538: אגורות
_CTR_HE = (r"(?:^|[\s,.;!?(])(?:אולי|אפשר|ואמ|ומה אמ|מה עמ|מה לגבי|ואולי)\s+(?:בעצמ\s+|רק\s+|גמ\s+)?(?:לשלמ\s+)?(?:ב|ל)?-?\s*"
           + _CTR_AMT)
_CTR_EN = (r"\b(?:(?:can|could)\s+(?:we|i)\s+(?:do|make\s+it|pay|go\s+with)|what\s+about|how\s+about|make\s+it|maybe)\s+"
           r"(?:just\s+|only\s+)?" + _CTR_AMT)
_CTR_EN2 = (r"(?<![\w$₪])" + _CTR_AMT + r"\s*(?:₪|nis|ils|shekels?)?\s*(?:(?:a|per)\s+month\s+|monthly\s+)instead\b")
_MONTH_ANCHOR = (r"(?:כל חודש|לחודש|בחודש(?! ה)|חודשי|\b(?:a|per|each|every)\s+month\b|/\s*(?:month|mo)\b|\bmonthly\b)")


def _plan_monthly(ctx: Context | None) -> int:
    """התשלום החודשי בהסדר שבשיחה (הגדול מבין התשלומים; 0 אם אין)."""
    return max((i.amount_agorot for i in ctx.offered_plan), default=0) if ctx is not None and ctx.offered_plan else 0


def plan_counter_amount(t: str, current: int = 0) -> int | None:
    """הצעה נגדית בסכום חודשי בתוך הסדר שבשיחה ⇒ אגורות, או None. `current` = התשלום החודשי בהסדר (אגורות)."""
    if not _s(_MONTH_ANCHOR, t):
        return None
    for rx in (_CTR_HE, _CTR_EN, _CTR_EN2):
        for m in _c(rx).finditer(t):
            after = t[m.end():m.end() + 14]
            # «אולי 6 תשלומים» / «אולי 200 ימים» / «maybe 20 days» — לא סכום
            if _m(r"\s*(?:תשלומ|פעמימ|פעימות|ימימ|יומ|שבוע|חודשימ|payments|installments|instalments|days?|weeks?|months\b)",
                  after):
                continue
            v = int(m.group("a").replace(",", ""))
            if not 10 <= v <= 1_000_000:
                continue
            f = int(m.group("f") or 0)
            # עד 2 ספרות בלי מטבע מפורש = מספר תשלומים או יום בחודש («אפשר ב-20 לחודש?» = תאריך)
            if v < 100 and not (_m(r"\s*(?:₪|ש\"ח|שח|שקל|nis|ils)", after) or _s(r"[₪$]|nis|ils", m.group(0))):
                continue
            if v * 100 + f == current:
                continue
            return v * 100 + f
    return None


def plan_retract(t: str) -> bool:
    """הלקוח חוזר בו מההסדר — בלי בקשה חדשה וממשית (מספר תשלומים / סכום חודשי / שינוי מועד)."""
    return bool(_s(_RETRACT, t)) and not _s(_RETRACT_NEG, t) and extract_installments(t) is None and \
        extract_monthly_amount(t) is None and plan_change(t) is None and plan_counter(t) is None and \
        plan_counter_amount(t) is None


def change_date(t: str, today: date) -> date | None:
    """המועד החדש שמבוקש — אחרי הסרת החלופה שנדחית («לא ל-10»)."""
    u = _c(_CHG_NOT).sub(" ", t)
    d, vague = extract_date_ctx(u, Context(today=today, business="", state=State.PROMISED))
    if d is not None and not vague:
        return d
    m = _s(r"(?<![\w])(?:ה)?(?:ב|ל|עד)-?\s*(?:ה-?)?(\d{1,2})(?![\d\w./])|\b(?:on|to)\s+(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)?\b", u)
    if m:
        day = int(m.group(1) or m.group(2))
        if 1 <= day <= 31:
            return _month_day(today, day)
    return None


def plan_change_amount(t: str) -> int | None:
    """סכום חודשי חדש: «להוריד את התשלום החודשי ל-200», «lower the monthly payment to 200»."""
    a = extract_monthly_amount(t)
    if a:
        return a
    # מנהל 539: אגורות גם בנתיב «ל-» — «להוריד ל-250,50» / «lower it to 250.50» ⇒ היה 250 ₪ (האגורות אבדו);
    # «ל-1.200» (נקודת-אלפים) ⇒ היה None. אותו `_MON_NUM` של 538. צורת-תאריך («ל-15.11»: יום ≤31 + נקודה + חודש 1–12)
    # ⇒ השבר לא נספר (כמו קודם: 15).
    m = _s(r"(?:ל|to)\s*-?\s*" + _MON_NUM + r"\s*(?:₪|ש\"ח|שח|שקל\w*|nis|ils)?(?![\d\w])", _c(_CHG_NOT).sub(" ", t))
    if m:
        v = int(re.sub(r"[,. ]", "", m.group(1)))
        f = int(m.group(2) or 0)
        if f and v <= 31 and 1 <= f <= 12 and t[m.end(1):m.end(1) + 1] == ".":
            f = 0
        return v * 100 + f if 10 <= v <= 1_000_000 else None
    return None


# מבקר 200🟠: מסמך + תאריך שלו (נקודה/לוכסן חובה — «החשבונית מ-15» לבד לא נמחק).
# מנהל 355 (מבקר 202): + מספר מסמך בין השם לתאריך («חשבונית 1234 מ-1.11»), עוד שמות («החיוב/התשלום/המכתב/השיחה/
# הטיפול מ-1.11»), משפט זיקה («ההודעה ששלחתם ב-1.11»). התאריך נלכד בקבוצה `rd`/`re` לבדיקת «עבר מול עתיד קרוב».
_REF_NOUNS = (r"חשבונית|חשבוניות|חשבון|הודעה|הודעות|תזכורת|מייל|סמס|הזמנה|קבלה|עסקה|חיוב|חיובימ|תשלומ|דרישה|"
              r"דרישת תשלומ|מכתב|ווטסאפ|וואטסאפ|וטסאפ|שיחה|טיפול|פגישה|שיעור|ביקור|משלוח|הובלה|תיקונ|אירוע|הצעת מחיר")
_REF_DATE = r"(?P<{g}>\d{{1,2}}[./]\d{{1,2}}(?:[./]\d{{2,4}})?)(?![\d./])"
_REF_DATED = (r"(?:(?<![\w])(?:לגבי|בנוגע ל|בקשר ל|על|של|עבור|ל|את)\s*-?\s*)?(?<![\w])(?:ה)?"
              r"(?:" + _REF_NOUNS + r")(?![\w])\s*"
              r"(?:(?:מספר|מס'|מס׳|#)\s*)?(?:\d{2,}\s*)?"   # מספר מסמך: «חשבונית 1234 מ-1.11»
              r"(?:(?:מ|של|מה|מיומ|מתאריכ|מתאריך)\s*-?\s*(?:ה)?"   # מילת קישור חובה: «החשבונית 15.11» = מועד
              r"|ש\w+\s+(?:ב|מ|ביומ|בתאריכ)\s*-?\s*(?:ה)?)"     # משפט זיקה: «ההודעה ששלחתמ ב-1.11»
              + _REF_DATE.format(g="rd") +
              r"|\b(?:the\s+|your\s+|my\s+)?(?:invoice|bill|message|reminder|email|text|order|charge)\s+"
              r"(?:(?:no\.?\s*|#\s*)?\d{2,}\s+)?"
              r"(?:from|of|dated|on)\s+(?:the\s+)?" + _REF_DATE.format(g="re"))


def _ref_is_near_future(rd: str, today: date) -> bool:
    """מנהל 355: תאריך-«הפניה» שהוא בעתיד הקרוב (עד 45 יום) הוא בעצם מועד — «אשלם את החשבונית מה-15.11» (היום 8.11)
    ⇒ 15.11, «אשלם את ההזמנה של 3.12» ⇒ 3.12. תאריך שכבר עבר («מ-1.11») = הפניה ⇒ נמחק."""
    parts = re.split(r"[./]", rd)
    try:
        d, m = int(parts[0]), int(parts[1])
        if len(parts) > 2:
            y = int(parts[2])
            y = y + 2000 if y < 100 else y
            cand = date(y, m, d)
        else:
            cand = date(today.year, m, d)
            if cand < today:
                cand = date(today.year + 1, m, d)
    except ValueError:
        return False
    return 0 < (cand - today).days <= 45


def _strip_ref_dates(t: str, today: date) -> str:
    def sub(m: re.Match[str]) -> str:
        return m.group(0) if _ref_is_near_future(m.group("rd") or m.group("re"), today) else " ; "
    return re.sub(_c(_REF_DATED), sub, t)


# מנהל 814 (מבקר 604 · AAAAAAAAAAAAAA): עוגן רחוק / לא מפוענח (חג, חודש עברי, «בשנה הבאה», «after Purim», «next year»)
# יחד עם יום בשבוע — «אשלם אחרי פסח, ביום ראשון», «אשלם בשנה הבאה ביום שישי», «I'll pay after Purim, on a Monday» ⇒
# היום-בשבוע נפתר ליום **הקרוב** (השבוע), והעוגן נבלע: הבטחה «עד 15.11» ללקוחה שאמרה «אחרי פסח», בלי כרטיס, ותזכורות
# חודשים לפני המועד. היום-בשבוע מתאר יום **אחרי** העוגן ⇒ מפענחים את ההודעה בלי היום-בשבוע: חג קרוב מהטבלה ⇒ המועד
# של `holiday_after` (481); תאריך מפורש באותה הודעה («ביום ראשון 12.4») ⇒ הוא; אחרת ⇒ מעורפל (שואלים, לא מנחשים).
# חריג: «ביום ראשון לפני פסח» כשהחג קרוב והיום-בשבוע באמת לפניו ⇒ היום-בשבוע נשאר (502).
_FAR_ANCHOR_604 = (r"(?:" + _HOLIDAY_VAGUE + r")"
                   r"|(?<![\w])(?:ב|ל|עד\s+|אחרי\s+|רק\s+)?(?:ה)?שנה\s+(?:ה)?(?:הבאה|חדשה)(?![\w])"
                   r"|\b(?:after|before|by|until|till|on|at|around|for)\s+(?:the\s+)?(?:next\s+)?"
                   r"(?:purim|passover|pesach|pessach|hanukkah|hanukah|chanukah|chanukkah|sukkot|succot|sukkos|shavuot"
                   r"|rosh\s+hashanah?|yom\s+kippur|lag\s+b[a']?omer|tu\s+b[i']?shvat|holidays?|chagim|hagim"
                   r"|christmas|xmas|easter|new\s+year'?s?(?:\s+(?:eve|day))?)\b"
                   r"|\b(?:next|(?:in|after|by|until|till)\s+the\s+(?:new|next|coming))\s+year\b")
_WEEKDAY_STRIP_604 = (r"(?<![\w])(?:עד\s+|רק\s+)?(?:ב|ל)?-?(?:יומ\s+)?(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי)(?![\w])"
                      r"(?:\s+(?:ה)?(?:הבא|הקרוב)(?![\w]))?"
                      r"|\b(?:(?:on|by|until|till|this|next|coming)\s+)?(?:an?\s+|the\s+)?"
                      r"(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b")


def far_anchor_with_weekday(t: str) -> bool:
    """עוגן רחוק / לא מפוענח + יום בשבוע באותה הודעה (`t` מנורמל)."""
    t = t.translate(_FINALS)
    return bool(_s(_FAR_ANCHOR_604, t)) and bool(_s(_NEAR_WEEKDAY_812, t))


def _far_anchor_guard_604(t: str, ctx: Context) -> tuple[date | None, bool]:
    d, vague = extract_date_ctx(t, ctx, _guard=False)
    if d is None or not far_anchor_with_weekday(t):
        return d, vague
    hb = holiday_before(t, ctx.today)
    if hb is not None and ctx.today <= d <= hb[0]:
        return d, vague
    d2, _ = extract_date_ctx(re.sub(_c(_WEEKDAY_STRIP_604), " ", t.translate(_FINALS)), ctx, _guard=False)
    if d2 is not None and d2 >= d:
        return d2, False
    return None, True


def _numeric_day_in_money_month_889(t: str, today: date, d: date) -> date | None:
    """מנהל 889 (מבקר 670 OOOOOOOOOOOOOOOO 🟠): «בחודש הבא יהיה לי כסף, אשלם ב-10» / «החודש אין לי כסף, אשלם ב-20» /
    «I'll have money next month, I'll pay on the 10th» נרשמו ל-10 / 20 של החודש **הנוכחי** — לפני שיש כסף. כשחלון
    הכסף הוא 'month', בהודעה מספר אחד בלבד, הוא יום בחודש בלי חודש מפורש («ב-10», «ב10», «עד ה-10», «ב-10 לחודש»,
    on / by the 10th), ו-`d` הוא היום הזה בחודש הנוכחי ⇒ אותו יום בחודש הבא (מקוצץ לסוף החודש). אחרת None.
    `t` כבר אחרי `_FINALS`."""
    if _money_window_887(t) != "month":
        return None
    # מבקר 759: סודר-יום («אשלם בעשירי») = יום בחודש בספרות לעניין החלון
    t = _ORD_DOM_BARE_759.sub(lambda m: f"ב-{_ORD_DOM[m.group(1)]}", t)
    first = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)
    nums = re.findall(r"\d+", t)
    if d >= first or len(nums) != 1:
        return None
    n = int(nums[0])
    if n != d.day and not (n > d.day and n <= 31 and d == first - timedelta(days=1)):   # «ב-31» בחודש של 30 ⇒ קוצץ לסוף החודש
        return None
    if _s(r"חודש\s+(?:ה)?זה(?![\w])", t) or re.search(r"\bof\s+this\s+month\b", t):
        return None   # «ב-10 לחודש הזה» — החודש נאמר במפורש
    if _s(r"(?<![\w])(?:ב|ל)?" + _MONTH_BARE + r"(?![\w])", t) or re.search(r"\b" + _MONTH_EN + r"\b", t):
        return None   # «ב-10 בנובמבר» / «the 10th of november» — חודש בשם
    if not (_s(r"(?<![\w])(?:ב|ל|עד\s+(?:ה)?)\s*-?\s*(?:ה-?)?\d{1,2}(?:\s+(?:ל|ב)חודש)?(?![\w.:/%₪-])", t)
            or re.search(r"\b(?:on|by|until)\s+(?:the\s+)?\d{1,2}(?:st|nd|rd|th)?(?:\s+of\s+the\s+month)?(?![\w.:/%-])", t)):
        return None
    after = date(first.year + 1, 1, 1) if first.month == 12 else date(first.year, first.month + 1, 1)
    return min(first + timedelta(days=n - 1), after - timedelta(days=1))


def _shift_to_money_window_887(t: str, today: date, d: date) -> date:
    """מנהל 887 (מבקר 668): `d` חולץ מהודעה שהפסוקית «השבוע אין לי כסף» כבר נוקתה ממנה (`_strip_neg_now`) — בודקים את
    ההודעה **המקורית**: יום בשבוע יחיד, בלי «הזה / השבוע / הבא / הקרוב» צמוד, ש-`d` הוא המופע הקרוב שלו ⇒ היום הזה
    בחלון שבו יש כסף. כל מועד אחר («מחר», «ב-20.11», «ביום שלישי ה-17») ⇒ `d` כמו שהוא."""
    t = t.translate(_FINALS)
    if _money_window_887(t) is None:
        return d
    nd = _numeric_day_in_money_month_889(t, today, d)   # מנהל 889 (מבקר 670): יום בחודש בספרות
    if nd is not None:
        return nd
    he = list(_c(r"(?:(?:עד |ב|ל)?יומ |ב|עד ה?|ל)-?(ראשון|שני|שלישי|רביעי|חמישי|שישי)(?![\w])(\s+(?:ה)?(?:הבא|הקרוב|זה|שבוע)(?![\w]))?").finditer(t))
    en = list(re.finditer(r"\b(this\s+|next\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t))
    if len(he) + len(en) != 1 or len(_c(r"(?<![\w])השבוע(?![\w])").findall(t)) + len(re.findall(r"\bthis\s+week\b", t)) > 1:
        return d
    if (he and he[0].group(2)) or (en and en[0].group(1)):
        return d
    wd = _WEEKDAYS[he[0].group(1)] if he else _EN_WD[en[0].group(2)]
    if d != _next_weekday(today, wd):
        return d
    return _weekday_in_money_window_887(t, today, wd) or d


# ═══ מנהל 947 (שארית 946 ב): «אחרי <מועד>» / «later than <מועד>» הוא גבול **תחתון**, לא מועד התשלום. היה: «can I pay
# later than the 15th?» / «I'll pay after the 15th» / «אשלם אחרי יום ראשון» ⇒ «רשמנו שהתשלום צפוי **עד** 15.11» +
# תזכורת ב-16.11 — ההפך ממה שנכתב. עכשיו: הביטוי מוסר לפני חילוץ המועד; נשאר מועד אחר («…, by the 20th») ⇒ הוא ההבטחה;
# לא נשאר ⇒ הבטחה בלי תאריך («עד איזה תאריך בערך?») והשהיה עד יום אחרי הגבול. לא נוגעים: שלילה («no later than» /
# «לא אחרי» = עד, 485 / 486), היסט («a week after» / «the day after» / «שבוע אחרי», 811), «after next week / the weekend»,
# חג («אחרי פסח», 481), ותנאי («after I get paid»). ═══
_AFTER_ANCHOR_EN_947 = re.compile(
    r"\b(?:(?:(?:a\s+)?(?:bit|little)\s+|some\s*time\s+|sometime\s+|only\s+|right\s+|just\s+|shortly\s+|soon\s+)?after|later\s+than)\s+"
    r"(?P<a>(?:" + _EN_ANCHOR_811 + r"|\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?\b)"
    r"(?:\s+of\s+(?:" + _EN_MON + r")\b\.?)?)")
_AFTER_ANCHOR_HE_947 = (r"(?<![\w])(?:רק\s+)?(?:אחרי|לאחר|(?:קצת\s+)?(?:מאוחר\s+יותר|יותר\s+מאוחר|מאוחר)\s+(?:מאשר\s+)?מ)\s*"
                        r"(?P<a>(?:ה\s*)?-?\s*(?:\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?|\d{1,2}(?!\d)(?:\s+(?:לחודש|בחודש|ל\w+|ב\w+))?"
                        r"|מחרתיימ|מחר|יומ\s+(?:ראשונ|שני|שלישי|רביעי|חמישי|שישי|שבת)))(?![\w])")
_AFTER_NEG_BEFORE_947 = _c(r"(?:(?<![\w])(?:לא|בלי|אל)|\b(?:no|not|never|cannot|without)\b|n'?t\b)[^.,;:!?\n]{0,24}$")
_AFTER_OFFSET_BEFORE_947 = _c(r"(?:\b(?:days?|weeks?|months?|years?|fortnights?|half|morning|evening|night)"
                              r"|(?<![\w])(?:יומ|יומיימ|ימימ|שבוע|שבועיימ|שבועות|חודש|חודשיימ|חודשימ|שנה|בבוקר|בערב|וחצי))\s*$")


def _after_anchor_947(t: str, ctx: Context) -> tuple[date, date | None, bool] | None:
    """«אחרי / later than <מועד>» חיובי ⇒ (הגבול התחתון, המועד שנשאר בלי הביטוי או None, מעורפל?). אחרת None."""
    tt = _strip_bound_immediacy_949(t.lower().translate(_FINALS))   # מנהל 949: «מיד אחרי יום שלישי» = «אחרי יום שלישי»
    m = _AFTER_ANCHOR_EN_947.search(tt) or _s(_AFTER_ANCHOR_HE_947, tt)
    if m is None:
        return None
    before = tt[:m.start()]
    if _AFTER_NEG_BEFORE_947.search(before) or _AFTER_OFFSET_BEFORE_947.search(before):
        return None
    anchor = m.group("a")
    he = bool(re.search(r"[א-ת]", m.group(0)))
    floor, _v = extract_date(("אשלמ עד " if he else "i'll pay by ") + anchor, ctx.today)
    if floor is None or floor < ctx.today:
        return None
    if extract_date_ctx(before, ctx)[0] is not None:   # «בשבוע הבא אחרי יום שלישי» (881) — המועד כבר נקבע לפני הביטוי
        return None
    rest, vague = extract_date_ctx(tt[m.end():], ctx)   # גבול עליון אחרי הביטוי: «…, by the 20th» / «but before the 20th»
    if rest is not None and rest <= floor:
        return None
    return floor, rest, vague


# מנהל 967 (שארית 966 ב): «הסכמנו שאשלם ב-15», «סגרנו שאני משלמת ב-15», «כמו שסיכמנו אשלם עד ה-15» ⇒ היו הבטחה **בלי
# מועד** — הפתיח מנע את קריאת היום-בחודש (שדורשת שכל המשפט יהיה פועל + יום), והלקוח נשאל «עד איזה תאריך?» על מועד
# שכבר נקב. הפתיח נמחק לפני חילוץ המועד רק כשמיד אחריו פועל תשלום בגוף ראשון; הכוונה (הבטחה / מחלוקת) נקבעת במקום
# אחר ולא משתנה.
_AGREED_VERB_967 = r"(?:סיכמנו|סגרנו|הסכמנו|דיברנו|קבענו|אמרתי|אמרנו|הבטחתי|הבטחנו|התחייבתי|התחייבנו)"
_AGREED_LEAD_967 = _c(
    r"(?<![\w])(?:(?:כמו|כפי)\s+ש" + _AGREED_VERB_967 + r"(?:\s+(?:אז|כבר|בטלפונ|אתמול|קודמ))?\s*,?\s+(?:ש(?=אני|אנחנו))?"
    r"|" + _AGREED_VERB_967 + r"\s+ש)"
    r"(?=(?:אשלמ|נשלמ|אעביר|נעביר|אסדר|נסדר|אפקיד|נפקיד|(?:אני|אנחנו)\s+(?:אשלמ|אעביר|נשלמ|נעביר|משלמ|מעביר))(?![א-ת]{3}))")


def extract_date_ctx(t: str, ctx: Context | None, _guard: bool = True) -> tuple[date | None, bool]:
    """extract_date + יום בחודש לבד כשההקשר הוא תשובה ל«עד מתי?» (או עדכון מועד אחרי הבטחה)."""
    if ctx is None:
        return None, False
    if _guard:
        return _far_anchor_guard_604(t, ctx)   # מנהל 814: עוגן רחוק + יום בשבוע
    t_orig_887 = t
    t = _promise_prep(t)   # מנהל 263
    t = _AGREED_LEAD_967.sub("", t)   # מנהל 967 (שארית 966 ב)
    t = _bare_next_unit(t, t)   # מנהל 505: «not this week but next» ⇒ «next week» (רק כששלילת שבוע/חודש קרוב)
    t = _strip_neg_now(t, " ")   # מנהל 484 (מבקר 302🟠 F): גם ליום-לבד («אני לא יכולה עכשיו, רק ב-15»)
    # מנהל 261 (q13-11): «אשלםב20» — פועל הבטחה צמוד למילת היחס והיום (בלי רווח) ⇒ מפרידים
    t = re.sub(_c(r"(?<![\w])(אשלמ|נשלמ|אעביר|נעביר|אסדר|נסדר|אפקיד|נפקיד)(ב|עד)(?=-?\d)"), r"\1 \2", t)
    # מנהל 261 (q13-13): «אני משלמת ב-20» (הווה + יום מיד אחריו) = «אשלם ב-20». «אני משלמת כל חודש ב-10» ⇒ לא נוגע.
    t = re.sub(_c(r"(?<![\w])(?:אני|אנחנו) (?:משלמ|משלמת|משלמימ|מעביר|מעבירה|מעבירימ)"
                  r"(?: (?:לכמ|את זה|את הכל|את הכול|את החוב))?(?= (?:ב|עד)\s*-?\s*(?:ה)?\d)"), "אשלמ", t)
    # מבקר 200🟠 (המראה של 199א): תאריך-הפניה של מסמך («לגבי החשבונית מ-1.11», «על ההודעה מ-5.11», «עבור החשבון
    # של 3.11») הוא לא מועד תשלום ⇒ נמחק לפני החילוץ, בכל מקום בהודעה. אחרת «אשלם ב-15 לגבי החשבונית מ-1.11» ⇒ 1.11.2027.
    # מנהל 355 (מבקר 202🟡): סביל — «החשבונית תשולם ב-15», «הכסף יועבר ב-15» ⇒ זוהה כהבטחה אבל בלי מועד ⇒ «עד מתי?» סתם
    t = re.sub(_c(r"(?<![\w])(?:ישולמ|תשולמ|ישולמו|יועבר|תועבר|יועברו|יוסדר|תוסדר)(?=\s+(?:ב|עד)\s*-?\s*(?:ה)?-?\d)"), " ; אשלמ", t)   # «;» ⇒ הנושא במשפט נפרד
    t = _strip_ref_dates(t, ctx.today)   # «;» = גבול משפט: «קיבלתי את ההודעה מה-3.11 אשלם ב-20» ⇒ 20
    pc = _promise_clause_date(t, ctx.today)   # מנהל 260: תאריך של משפט ההבטחה גובר
    if pc is not None:
        return _shift_to_money_window_887(t_orig_887, ctx.today, pc), False
    d, vague = extract_date(t, ctx.today)
    if d is not None and not vague:
        d = _shift_to_money_window_887(t_orig_887, ctx.today, d)
    if d is None and ctx.state in (State.AWAITING_DATE, State.PROMISED):
        # מנהל 260 (q12-16): «שלישי הבא» / «יום חמישי» לבד כתשובה ל«עד מתי?» (בלי «ב»/«ביום»)
        wm = _fm(r"\W*(?:יום\s+)?(ראשון|שני|שלישי|רביעי|חמישי|שישי)(?:\s+(?:ה)?(הבא|הקרוב))?\W*", t)
        if wm:
            return _next_weekday_he(ctx.today, _WEEKDAYS[wm.group(1)], wm.group(2) or "")
        bd = _bare_day(t, ctx.today, need_marker=ctx.state == State.PROMISED)
        if bd is None:
            # מנהל 485 (מבקר 303🟡): «לא ב-15, רק ב-20» / «לא ב-15 אלא ב-20» / «לא היום אלא ב-15» ⇒ היה UNKNOWN (כרטיס):
            # אחרי מחיקת המועד השלול נשארים «, רק ב-20» / «אלא ב-20» — החלופה היא יום-לבד עם רישא של פיסוק/«אלא».
            u = re.sub(_c(r"^\W*(?:(?:אלא|רק|but|only|rather|instead)(?![\w])\W*)*"), "", t)
            if u != t and u:
                bd = _bare_day(u, ctx.today, need_marker=True)
        if bd is None:
            bd = _bare_day_positive(t, ctx.today)   # מנהל 511 (מבקר 323🟡 BB)
        if bd is not None:
            return _numeric_day_in_money_month_889(t_orig_887.translate(_FINALS), ctx.today, bd) or bd, False   # מנהל 889
    if d is None:
        bd = _promise_clause_day(t, ctx.today)
        if bd is not None:
            # מנהל 889 (מבקר 670): «החודש אין לי כסף, אשלם ב-20» — הפסוקית על הכסף נמחקה ב-`_strip_neg_now`
            return _numeric_day_in_money_month_889(t_orig_887.translate(_FINALS), ctx.today, bd) or bd, False
    if d is None:
        bd = _owner_correction_day(t, ctx)
        if bd is not None:
            return bd, False
    if d is None:
        ha = holiday_after(t, ctx.today)   # מנהל 481 (מבקר 300 C)
        if ha is not None:
            return ha[0], False
        hb = holiday_before(t, ctx.today)   # מנהל 502: «עד פסח» ⇒ ערב החג
        if hb is not None:
            return hb[0], False
    if d is None and not vague and ctx.state == State.IDLE:
        do = _date_only(t, ctx.today)   # מנהל 263: הודעה ראשונה שהיא רק מועד (ב-AWAITING_OWNER — רק תיקון מפורש, 257)
        if do is not None:
            return do
    return d, vague


# מנהל 257 (qa10 q10-07 #4): «ב-23» (מעל max_defer_days ⇒ AWAITING_OWNER), «תודה», ואז «בעצם ב-25» ⇒ אין מועד:
# יום לבד נתפס רק ב-AWAITING_DATE/PROMISED. ב-AWAITING_OWNER המצב משותף לכל ההעברות (מחלוקת, מצוקה, לא ברור…),
# לכן כאן רק **תיקון מפורש**: מילת תיקון בראש ההודעה («בעצם», «תיקון», «רגע», «סליחה», «actually», «sorry») +
# יום עם מילת יחס, וכל ההודעה היא התאריך. «ב-25» לבד, «17», «שילמתי ב-25» ⇒ לא נתפס.
_CORRECTION_LEAD = (r"^\W*(?:(?:אז|אה|אהה|טוב|אוקיי|אוקי|לא)\W+)?(?:בעצם|תיקון|רגע|סליחה|טעיתי|התכוונתי|כלומר|זאת אומרת|כוונתי|הכוונה|יעני)(?![\w])"
                    r"|^\W*(?:(?:oh|ok|okay|no)\W+)?(?:actually|sorry|correction|i\s+meant)\b"
                    # מנהל 258 (qa11 q11-16/19/21): ויתור/הקדמה אחרי מועד רחוק — «טוב אני יכולה להקדים, ב-20»,
                    # «אם זה בעיה אז ב-19 לחודש הזה», «אוקיי אוקיי, ב-13». עדיין חובה מילה מובילה + יום עם מילת יחס;
                    # «ב-25» לבד (rm257-03) ⇒ לא נתפס.
                    r"|^\W*(?:טוב|אוקיי|אוקי|בסדר|סבבה|יאללה)(?![\w])"
                    # מנהל 260 (q12-25): «אם זה מסבך אותכם אני יכולה גם ב-20 לחודש הזה»
                    r"|^\W*(?:אמ (?:זה|זאת) (?:\w+\W+){0,3}?)?(?:אני |אנחנו )?(?:יכול|יכולה|יכולימ|אוכל|נוכל) (?:גמ )?(?=(?:ב|עד)\s*-?\s*(?:ה)?\d)"
                    r"|^\W*(?:(?:טוב|אוקיי|אוקי|אז)\W+)?(?:אמ (?:זה|זאת) (?:\w+\W+){0,2}?אז|(?:אני |אנחנו )?(?:יכול|יכולה|יכולימ|אוכל|נוכל) להקדימ|אקדימ|נקדימ)(?![\w])")
_CORRECTION_STRIP = (r"^\W*(?:אמ (?:זה|זאת) (?:\w+\W+){0,3}?(?=(?:אני |אנחנו )?(?:יכול|יכולה|יכולימ|אוכל|נוכל) )"
                     r"|(?:אני |אנחנו )?(?:יכול|יכולה|יכולימ|אוכל|נוכל) (?:גמ )?(?=(?:ב|עד)\s*-?\s*(?:ה)?\d)|(?:אז|אה|אהה|טוב|אוקיי|אוקי|לא|בסדר|סבבה|יאללה|כנ|בעצמ|תיקונ|רגע|סליחה|טעיתי|התכוונתי|כלומר|זאת אומרת|כוונתי|הכוונה|יעני|אקדימ|נקדימ)(?![\w])\W*"
                     r"|אמ (?:זה|זאת) (?:\w+\W+){0,2}?אז(?![\w])\W*|(?:אני |אנחנו )?(?:יכול|יכולה|יכולימ|אוכל|נוכל) להקדימ(?![\w])\W*)*")


def _owner_correction_day(t: str, ctx: Context) -> date | None:
    # הכרעת ראש צוות q21-19 (20.11): מועד רחוק ⇒ PROMISED (מתקבל עד max_defer_days + «בדוק ואשר»), לא AWAITING_OWNER ⇒
    # תיקון/הקדמה («טוב אני יכולה להקדים, ב-20», «כלומר ב-15») חייב להיתפס גם במצב PROMISED
    if ctx.state not in (State.AWAITING_OWNER, State.PROMISED) or not re.search(_c(_CORRECTION_LEAD), t):
        return None
    u = re.sub(_c(_CORRECTION_STRIP), "", t)
    u = re.sub(r"^\W*(?:(?:oh|ok|okay|no)\W+)?(?:(?:actually|sorry|correction|i\s+meant)\b\W*)+", "", u)
    bd = _bare_day(u, ctx.today, need_marker=True)
    if bd is None and u != t:
        # מנהל 258 (q11-17/21): «Sorry, I meant November 15, not December», «טוב, אז בחודש הבא» — תאריך מלא אחרי מילת התיקון
        u2 = re.sub(r",?\s*(?:not|rather\s+than)\s+(?:in\s+|on\s+)?[a-z]+\W*$", "", u)
        u2 = re.sub(_c(r",?\s*(?:ולא|לא)\s+(?:ב)?\S+\W*$"), "", u2)
        d, vague = extract_date(u2, ctx.today)
        if d is not None and not vague and d > ctx.today and not re.search(_c(r"\d\s*(?:תשלומ|payments|installments)"), u2):
            bd = d
    return bd


# מנהל 256 (qa10 q10-02/14/19/23/27): «קיבלתי תודה. אשלם ב-15», «סליחה, לא הספקתי. אשלם ב-20»,
# «לא, זה לא מתאים לי. אשלם הכל ב-20» ⇒ אין תאריך: יום בחודש לבד נתפס רק כשכל ההודעה היא התאריך,
# ורק ב-AWAITING_DATE/PROMISED. כאן: משפט אחד בהודעה (מופרד בנקודה/פסיק/סימן) שהוא *פועל הבטחה* + מילת
# יחס + יום, ובכל מצב. בלי פועל הבטחה («תתקשרו ב-5», «שילמתי 17», «ב-3 תשלומים») ⇒ לא נתפס.
_PROMISE_VERB_HE = (r"(?:אשלם|נשלם|אעביר|נעביר|אסדר|נסדר|אסדיר|נסדיר|אפקיד|נפקיד"
                    # מנהל 260 (q12-10/17): «אז אוכל לשלם לכם ב-11», «אני אסגור את זה ביום שישי»
                    r"|(?:אוכל|נוכל|אני יכול\w*|אנחנו יכולים) (?:לשלם|להעביר|לסדר|לסגור)"
                    r"|(?:אסגור|נסגור) (?:את )?(?:זה|החוב|החשבון|הכל|הכול|העניין|התשלום|היתרה))(?![\w])")
# מנהל 260 (q12-27): «הן עוזרות לי לזכור :) אשלם ב-16» — סמיילי מפריד משפטים
# מבקר 198🔴: נקודה בין ספרות («10.12», «25.11.2027», «5.1.2027») היא תאריך/סכום — לא סוף משפט; אחרת
# «אשלם ב-10.12» נחתך ל«אשלם ב-10» + «12» ו-_promise_clause_date מחזיר 10 בחודש הקרוב.
_CLAUSE_SPLIT = r"(?:(?<!\d)\.|\.(?!\d)|[!?;\n]|,(?!\d)|[:;]-?[()](?![\w])|[\u2600-\u27BF\U0001F300-\U0001FAFF])+"
_PROMISE_VERB_EN = r"(?:i'?ll|i\s+will|we'?ll|we\s+will|i\s+can|can\s+i)\s+(?:pay|transfer|settle)|" + _EN_FUT_XFER.pattern


def _promise_clause_day(t: str, today: date) -> date | None:
    for clause in re.split(_CLAUSE_SPLIT, t):
        c = clause.strip()
        if not c:
            continue
        he = re.search(_c(_PROMISE_VERB_HE), c)
        en = re.search(_PROMISE_VERB_EN, c) if re.search(r"[a-z]", c) else None
        if not (he or en):
            continue
        bd = _bare_day(c, today, need_marker=True)
        if bd is not None:
            return bd
        # מנהל 484: «אני לא במשרד היום אבל אשלם ב-30» ⇒ היה «עד איזה תאריך?» — «אבל» לא חותך משפט, והרישא
        # («אני לא במשרד היום») מנעה יום-לבד. עכשיו: הסיפא אחרי «אבל/אך/but» נבדקת כמשפט עצמאי (עם פועל הבטחה).
        for tail in re.split(_c(r"\s(?:אבל|אכ|but)\s"), c)[1:]:
            if re.search(_c(_PROMISE_VERB_HE), tail) or re.search(_PROMISE_VERB_EN, tail):
                bd = _bare_day(tail.strip(), today, need_marker=True)
                if bd is not None:
                    return bd
    return None



# מנהל 260 (q12-10/21 — טעויות בטוחות-בעצמן): «המספר שלי יהיה כבוי מחר כל היום, אז אשלם ביום שלישי» ⇒ נרשם «מחר»;
# «התשלומים של האשראי יורדים לי ב-10 לחודש, אז אוכל לשלם לכם ב-11» ⇒ נרשם 10. התאריך הראשון בהודעה ניצח גם כשהוא
# שייך למשפט אחר. כאן: התאריך שאחרי פועל ההבטחה, במשפט של הפועל. min_clauses=2 ⇒ רק כשיש כמה משפטים (אחרת ביט-זהה).
_AFTER_VERB_FILL = r"^\W*(?:(?:לכם|לכן|לך|את זה|את הכל|את הכול|הכל|הכול|את החוב|את היתרה|את הסכום|את התשלום|כבר|רק|גם)\W+)*"


def _promise_clause_date(t: str, today: date, min_clauses: int = 2) -> date | None:
    clauses = [c.strip() for c in re.split(_CLAUSE_SPLIT, t) if c.strip()]
    # מבקר 199א🔴 (רגרסיה של 68c2535c): «לגבי החשבונית מ-1.11 אשלם ב-15» — מאז שנקודה בין ספרות לא חותכת, תאריך-ההפניה
    # ופועל ההבטחה באותו משפט ⇒ משפט יחיד ⇒ extract_date החזיר 1.11 (שעבר ⇒ 1.11.2027). משפט יחיד נבדק כאן רק כשיש
    # ספרה *לפני* הפועל (תאריך-הפניה) — אחרת ביט-זהה.
    few = len(clauses) < min_clauses
    for c in clauses:
        m = re.search(_c(_PROMISE_VERB_HE), c)
        if m is None and re.search(r"[a-z]", c):
            m = re.search(_PROMISE_VERB_EN, c)
        if m is None:
            continue
        if few and not re.search(r"\d", c[:m.start()]):
            continue
        u = re.sub(_c(_AFTER_VERB_FILL), "", c[m.end():])
        if not u.strip() or re.search(_c(r"\d\s*(?:תשלומ|payments|installments)"), u):
            continue
        d, vague = extract_date(u, today)
        if d is not None and not vague and d >= today:
            # מנהל 881 (מבקר 662): «אשלם ביום שלישי, לא השבוע אלא בשבוע הבא» — «שבוע הבא» במשפט אחר מזה של הפועל.
            # רק כשקריאת ההודעה השלמה נותנת בדיוק אותו יום בשבוע, שבוע אחד מאוחר יותר.
            if d < _next_weekday(today, 6) and (_next_week_scopes_weekday_881(t) or _next_week_scopes_weekday_en_881(t)):
                full, full_vague = extract_date(t, today)
                if full is not None and not full_vague and full == d + timedelta(days=7):
                    return full
            # מנהל 887 (מבקר 668): «השבוע אין לי כסף, אשלם ביום שלישי» — האמירה על הכסף בפסוקית אחרת מזו של הפועל.
            # רק כשקריאת ההודעה השלמה נותנת אותו יום בשבוע, מאוחר יותר.
            if _money_window_887(t) is not None:
                full, full_vague = extract_date(t, today)
                if full is not None and not full_vague and full > d and full.weekday() == d.weekday():
                    return full
                nd = _numeric_day_in_money_month_889(t, today, d)   # מנהל 889 (מבקר 670): יום בחודש בספרות
                if nd is not None:
                    return nd
            # מנהל 885 (מבקר 666): «בשבוע הבא יש לי חתונה, אז אשלם ביום רביעי בשבוע שאחריו» — «שבוע הבא» בפסוקית אחרת
            if d < _next_weekday(today, 6) and _s(_WEEK_AFTER_885.lstrip("^"), t):
                full, full_vague = extract_date(t, today)
                if full is not None and not full_vague and full == d + timedelta(days=14):
                    return full
            return d
        bd = _bare_day(u, today, need_marker=True)
        if bd is not None:
            return bd
    return None


# מנהל 847 (מבקר 633 · DDDDDDDDDDDDDDD): תשלום חלקי + הבטחה ליתרה עם מועד («שילמתי 600 ואשלם 600 מחר», «…את השאר
# אשלם ב-20.11», «I paid 600 and will pay the rest tomorrow») — המועד נבלע: promise_date=None, השהיית ברירת-מחדל
# של שבוע, וכרטיס בלי המועד. כאן: המועד שבמשפט של פועל ההבטחה בלבד (אחרי המפריד האחרון שלפני הפועל), כדי שתאריך
# של התשלום שכבר בוצע («שילמתי 600 ב-1.11, את השאר אשלם») לא ייקרא כהבטחה. בלי מפריד ⇒ רק מה שאחרי הפועל.
_REST_SEP_847_RX = re.compile(_c(r"(?:(?<!\d)\.|\.(?!\d)|[!?;\n]|,(?!\d))|\s(?:אבל|אכ|and|but|then)\s|\sו(?=[^\W\d-])"))
_REST_PAST_847_RX = re.compile(_c(
    r"(?<![\w])(?:ו|כבר\s+)?(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי|הפקדנו|שולמ|שולמו|הועבר|הועברו)(?![\w])"
    r"|\b(?:paid|sent|transferred|wired|deposited)\b"))


def _rest_promise_date_847(t: str, ctx: Context) -> date | None:
    m = re.search(_c(_PROMISE_VERB_HE), t)
    if m is None and re.search(r"[a-z]", t):
        m = re.search(_PROMISE_VERB_EN, t)
    if m is None:
        return None
    start = None
    for sep in _REST_SEP_847_RX.finditer(t, 0, m.start() + 1):
        if sep.start() < m.start():
            start = sep.end()
    clause = t[start:] if start is not None else t[m.start():]
    # תנאי («אם תורידו 100», «if you give me a discount») אינו התחייבות למועד — בעל העסק מכריע (כמו 593)
    if _REST_PAST_847_RX.search(clause) or _s(_DISCOUNT_ASK_593, t) or _s(r"(?<![\w])(?:אמ|בתנאי|רק אמ)(?![\w])|\bif\b|\bunless\b", clause):
        return None
    dd, vague = extract_date_ctx(clause, ctx)
    if dd is None or vague or dd < ctx.today:
        return None
    return dd


# מנהל 904 (שארית 899 (א)): היתרה כנושא של פועל עתידי, בלי גוף ראשון — «the rest is coming next week», «the balance
# will follow tomorrow», «היתרה תגיע בשבוע הבא», «השאר יועבר מחר». 847 דרש פועל הבטחה («אשלם», «I'll pay»), ולכן
# המועד לא נרשם וההשהיה נגמרה לפניו. שלילה / תנאי / היסוס בפסוקית ⇒ None (בעל העסק מכריע, כמו 847).
_REST_COMING_904_RX = re.compile(_c(
    r"(?<![\w])(?:היתרה|השאר|שאר\s+ה(?:סכום|חוב|כסף)|יתרת\s+ה(?:חוב|סכום))\s+(?:כבר\s+)?"
    r"(?:תגיע|יגיע|תשולם|ישולם|תועבר|יועבר|תיכנס|ייכנס|תכנס|יכנס|תיסגר|ייסגר|תוסדר|יוסדר)(?![\w])"
    r"|\bthe\s+(?:rest|remainder|remaining(?:\s+(?!is\b|will\b)\w+)?|balance)\s+"
    r"(?:(?:is|'s|’s)\s+(?:coming|arriving|following|on\s+(?:its|the)\s+way|due|going\s+to\s+(?:come|follow|arrive|be\s+\w+))"
    r"|(?:will|'ll|’ll|should|shall)\s+(?:come|follow|arrive|be\s+(?:paid|sent|transferred|wired|settled|covered|there|with\s+you|in))"
    r"|comes|follows|arrives)\b"))


def _rest_coming_date_904(t: str, ctx: Context) -> date | None:
    m = _REST_COMING_904_RX.search(t)
    if m is None:
        return None
    end = re.search(r"(?<!\d)\.|\.(?!\d)|[!?;\n]", t[m.end():])
    clause = t[m.start():m.end() + end.start()] if end else t[m.start():]
    if _s(_DISCOUNT_ASK_593, t) or _s(r"(?<![\w])(?:אמ|בתנאי|רק אמ|לא|אולי|כנראה)(?![\w])|\b(?:if|unless|not|maybe|perhaps|probably|hopefully)\b|n['’]t\b", clause):
        return None
    dd, vague = extract_date_ctx(clause, ctx)
    if dd is None or vague or dd < ctx.today:
        return None
    return dd

# ═══════════════════════════ סיווג ═══════════════════════════
# critic סבב 79–80: סמני הגנה משותפים. כל חוק discard שמוריד dispute/legal מכבד אותם — אחרת כל חוק חדש מגיע עם
# רשימת חריגים צרה משלו ומפיל בביטחון «לא חייב», «זה לא שלי» או «תפנו לעו"ד שלי» (סבב 4: 4 רגרסיות, סבב 5: 4).
_KEEPS_DISPUTE = (r"לא הזמנתי|סכום|מחיר|סיכמנו|עבודה|שירות|חיוב|כפול|תתקנו|תסדרו|לא מגיע"
                  r"|לא (?:חייב|חייבת|חייבים|שלי|שלנו)(?!\w)|(?:החוב|החשבונית) (?:הזה|הזאת|הזו )?לא")
_KEEPS_LEGAL = (r"תביע|אתבע|לתבוע|נתבע|משטרה|בית ה?משפט|תלונה|אגיש|ייצור\w* קשר|יפנה|תפנה|מכתב|הליך"
                r"|(?:אפנה|נפנה|תפנו|פנו|תדברו|דברו|ידבר|שידבר|תתקשרו|יתקשר|שיתקשר)\w* (?:אליו|אליה|איתו|איתה|אליכם"
                r"|לעורך|לעו|עם (?:ה)?(?:עורך|עו))|דרך (?:ה)?(?:עורך|עו\"ד)|מייצג|ייצוג"
                r"|(?:גם )?(?:לי|לנו) יש (?:עורך|עו\"ד)|(?:אחרי|לאחר) ש(?:הוא|היא)? ?(?:י|ת)?(?:בדוק|בדק|עבור|עבר)"
                r"|\bcourt\b|\bsue\b|\blawsuit|\bsmall claims|\bcomplaint|\bhandling (?:it|this)|\bbe in touch|\bcontact (?:him|her|them|my)|\brepresent"
                # מנהל 299: «Our lawyer will contact you. Payment will go out Thursday.» ⇒ עו״ד פעיל בעתיד = נשאר legal
                r"|\b(?:lawyer|attorney|solicitor|counsel)s?\s+(?:will|'ll|is\s+going\s+to|are\s+going\s+to|would\s+like\s+to)\b"
                # qa18 AI (המשך): «our lawyer will contact you, I will pay thursday» ⇒ האיום נמחק בגלל ההבטחה
                r"|\b(?:will|'ll|gonna|going\s+to)\s+(?:contact|call|reach\s+out\s+to|write\s+to|email|get\s+in\s+touch\s+with)\s+(?:you|u)\b"
                r"|\blegal\s+action\b|\btake\s+(?:you|this)\s+to\b")


# מבקר 582 · EEEEEEEEEEEEE: איום/ייצוג פעיל («אני פונה לעורך דין», «עורך הדין שלי יחזור אליכם», «הנושא אצל עורך הדין»)
# — גם כשנלווית שאלת-יתרה (HOW_TO_PAY של שאלה) — לא מוחקים LEGAL: אין תשובת-סכום אוטומטית למיוצג.
_LEGAL_REPRESENTED_582 = (r"(?:פונה|פונים|פונות|הולך|הולכת|ניגש|ניגשת)\w* (?:ל|אל )(?:ה)?(?:עורך|עורכת|עו\"ד|עוד)"
                          r"|(?:עורך|עורכת|עו\"ד)\w* (?:ה)?(?:דין )?(?:שלי|שלנו) (?:י|ת)(?:חזור|חזיר|טפל|פנה|צור)"
                          r"|(?:אצל|בידי|בטיפול) (?:ה)?(?:עורך|עורכת|עו\"ד)")



# מבקר 585 · HHHHHHHHHHHHH (תקיפת 582): שאלת-יתרה («כמה אני חייב?», «מה גובה החוב?», «what do I owe?») מדליקה
# HOW_TO_PAY — אבל היא **שאלה**, לא כוונת תשלום. רשימת ניסוחי-ייצוג (582) לא תסגור את זה לעולם; לכן בכלל «עו"ד
# שממליץ לשלם» HOW_TO_PAY נספר רק אם הוא נשאר אחרי הסרת שאלות-היתרה (בקשת קישור / «איך משלמים» / «תשלחו»).
_BALANCE_Q_585 = (r"כמה\s+(?:עוד\s+)?(?:אני\s+|אנחנו\s+)?(?:נשאר|נותר|חייב|חייבת|חייבימ|צריכ|צריכה|צריכימ)"
                  r"(?:\s+(?:לי|לנו))?(?:\s+עוד)?(?:\s+(?:ל)?(?:שלמ|תשלומ))?(?![\w])"
                  r"|(?:מה|מהי|מהו)\s+(?:ה)?(?:יתרת|גובה|סכומ)\s+(?:ה)?(?:חוב|תשלומ|חשבונ)\w*|(?:מה|מהי)\s+(?:ה)?יתרה(?![\w])"
                  r"|\bhow\s+much\s+(?:do|does|did)\s+(?:i|we)\s+(?:still\s+)?owe(?:\s+you)?\b"
                  r"|\bwhat\s+do\s+(?:i|we)\s+(?:still\s+)?owe(?:\s+you)?\b"
                  r"|\bwhat(?:'s|’s|\s+is)\s+(?:my|the|our)\s+(?:current\s+|outstanding\s+|remaining\s+|total\s+)?"
                  r"(?:balance|amount(?:\s+(?:due|owed))?)\b"
                  r"|\bhow\s+much\s+(?:is|do\s+i\s+have)\s+(?:still\s+)?(?:left|remaining|outstanding)\b")


# גבי מנוע (מבקר 600 · WWWWWWWWWWWWW, הכרעה טכנית של Grok 15.12): רשימת שאלות-היתרה של 585 סגורה ולעולם לא תהיה
# שלמה — «יש לי עורך דין, תגידו לי כמה זה יוצא» ⇒ HOW_TO_PAY ⇒ «payer_only» ⇒ כרטיס בלי השהיה, והתזכורות ממשיכות
# למי שהודיע שהוא מיוצג. fail-safe: הצהרת ייצוג (יש לי / שלי / מיוצג) ⇒ כל פנייה באותה הודעה משהה (גם שאלה, גם
# הבטחה). הכוונה עצמה לא משתנה (בעל העסק רואה «איך משלמים»), רק שהגבייה עוצרת עד שהוא מחליט.
_LAWYER_DECLARED_600 = (
    r"(?<![\w])(?:יש|ויש)\s+(?:לי|לנו)\s+(?:\S+\s+){0,2}?(?:עורכ|עורכת|עו\"ד|יועצ\S*\s+משפטי|ייצוג)(?![\w])"
    r"|(?:עורכ|עורכת|עו\"ד)\s+(?:ה)?(?:דינ\s+)?(?:שלי|שלנו)(?![\w])|(?<![\w])(?:עורכ|עורכת)\s+(?:ה)?דינ\s+(?:שלי|שלנו)"
    r"|(?<![\w])(?:אני\s+|אנחנו\s+)?מיוצג(?:ת|ימ|ות)?(?![\w])|(?<![\w])(?:בא|באת)\s+כוח(?:י|נו)(?![\w])|(?<![\w])ב\"כ\s+(?:שלי|שלנו)"
    r"|(?<![\w])(?:דרכ|באמצעות|דרך)\s+(?:ה)?(?:עורכ|עורכת|עו\"ד)"
    r"|\b(?:i|we)\s+(?:have|got|hired|retained)\s+(?:a|an|my|our)?\s*(?:own\s+)?(?:lawyer|attorney|solicitor|counsel|legal\s+(?:counsel|representation))\b"
    r"|\b(?:my|our)\s+(?:lawyer|attorney|solicitor|counsel)\b|\b(?:i'?m|i\s+am|we'?re|we\s+are)\s+(?:legally\s+)?represented\b"
    r"|\bthrough\s+(?:my|our|a)\s+(?:lawyer|attorney|solicitor)\b"
    # מנהל 812 (מבקר 601 · XXXXXXXXXXXXX): «פניתי לעורך דין» (לבדו = legal, xq2-12) ו-«the matter is now with legal
    # counsel» לא היו ברשימה ⇒ שאלת-סכום מחקה את LEGAL. «התייעצתי / דיברתי עם עו״ד» + «איך משלמים» נשאר לא-משפטי (נעול).
    r"|(?<![\w])(?:פניתי|פנינו)\s+(?:ל|אל\s+)(?:ה)?(?:עורכ|עורכת|עו\"ד)"
    r"|\blegal\s+counsel\b|\b(?:is|are|it'?s)\s+(?:now\s+|already\s+)?with\s+(?:my|our|the|a)\s+(?:lawyer|attorney|solicitor)s?\b")


# חריג מכוון (הכרעות קודמות, נעולות ב-evals: round4 / qa18 rm299-07 / rm261-09 / xq48): עו״ד ש**ממליץ לשלם** / **אישר
# את הסכום** / «בסדר לשלם בתשלומים» — זו לא יריבות משפטית, ולא משהים. רק כשהעצה עצמה מופיעה; «יש לי עו״ד» + שאלה ⇒ משהה.
_LAWYER_SAYS_PAY_600 = (
    r"(?:אמר|אמרה|אמרו|המליצ|המליצה|המליצו|ייעצ|יעצ|יעצה|אישר|אישרה|אישרו)\w*\s+(?:לי\s+|לנו\s+)?(?:ש)?(?:זה\s+|זאת\s+)?"
    r"(?:כדאי\s+|בסדר\s+|אפשר\s+|מותר\s+|הגיוני\s+|נכונ\S*\s+|תקינ\S*\s+)?(?:לי\s+|לנו\s+)?(?:פשוט\s+)?(?:ל)?(?:שלמ|לשלמ|לפרוס|לחלק|הסכומ|החשבונ)"
    r"|\b(?:said|says|told\s+(?:me|us)|advised(?:\s+(?:me|us))?|recommended|suggested)\s+(?:to\s+|that\s+)?(?:i|we)?\s*"
    r"(?:should\s+|can\s+|could\s+|just\s+|to\s+)*(?:pay|settle)\b"
    # «עו״ד שלי אמר שהכל בסדר, משלם עכשיו» / «my lawyer said the invoice is fine, paying now» (x6-40 / x7-39)
    r"|(?:אמר|אמרה|אמרו|אישר|אישרה|אישרו)\w*\s+(?:לי\s+)?ש(?:הכל|הכול|זה|החשבונית|החשבונ|הסכומ|החוב)\s+(?:\S+\s+)?(?:בסדר|תקינ\S*|נכונ\S*|תקפ\S*|צודק\S*)"
    r"|\b(?:said|says|told\s+(?:me|us))\s+(?:that\s+)?(?:the\s+|your\s+)?(?:it|it's|its|everything|invoice|bill|amount|charge)"
    r"(?:\s+(?:is|was|looks|seems))?\s+(?:fine|ok|okay|correct|right|legit|valid|in\s+order)\b"
    r"|\b(?:confirmed|verified|agreed|checked)\b[^.!?]{0,40}\b(?:amount|invoice|bill|balance|charge)s?\b[^.!?]{0,20}"
    r"\b(?:is|are|was|were)\s+(?:correct|right|fine|valid|legit)")


# מנהל 812 (מבקר 601 · XXXXXXXXXXXXX): החריג «עו״ד ממליץ לשלם» הופעל הפוך — «my lawyer said I should pay nothing
# until this is resolved» תופס «should pay». עצה שלילית / מותנית (לא לשלם · pay nothing · רק אחרי …) אינה עצה לשלם.
_LAWYER_PAY_NEGATED_601 = (
    r"\b(?:pay|settle)\s+(?:nothing|none|zero|no\s+more|only\s+(?:after|once|when|if)|after|once)\b"
    r"|\b(?:not|never|shouldn'?t|don'?t|won'?t|can'?t|cannot|mustn'?t|needn'?t)\s+(?:to\s+|have\s+to\s+|need\s+to\s+)?(?:pay|settle)\b"
    r"|(?<![\w])(?:ש)?(?:לא|אל|אסור|אינ\S*\s+צריכ\S*)\s+(?:לי\s+|לנו\s+)?(?:ל)?(?:שלמ|לשלמ|אשלמ|נשלמ|תשלמ\S*)(?![\w])"
    r"|(?:לשלמ|שלמ|אשלמ|נשלמ)\s+(?:כלומ|שומ\s+דבר|רק\s+(?:אחרי|לאחר|כש\S*|אמ|אחר))")


def lawyer_says_pay(t: str) -> bool:
    """עו״ד שממליץ לשלם / אישר את הסכום — ולא עצה שלילית או מותנית (מבקר 601)."""
    return bool(_s(_LAWYER_SAYS_PAY_600, t)) and not _s(_LAWYER_PAY_NEGATED_601, t)


def lawyer_declared(t: str) -> bool:
    """הלקוח הודיע שיש לו עורך דין / שהוא מיוצג (מבקר 600)."""
    return bool(_s(_LAWYER_DECLARED_600, t))


def _lawyer_gate(text: str, d: Decision) -> Decision:
    """מבקר 600 · WWWWWWWWWWWWW (Grok 15.12): הצהרת ייצוג ⇒ השהיה מסוג «עו״ד» + כרטיס, יהיה הסיווג אשר יהיה
    (fail-safe) — גם שאלה, גם הבטחה (בלי שחרור אוטומטי במועד ההבטחה). הסרה (PERMANENT) נשמרת כמות שהיא; LEGAL
    שכבר זוהה משהה ממילא ⇒ ביט-זהה. ער״ן לא מושפע (CRISIS_TAG יוצא בנתיב משלו)."""
    t = normalize(text or "")
    if d.stop is Stop.PERMANENT or Intent.LEGAL in d.all_intents or not lawyer_declared(t) \
            or lawyer_says_pay(t):
        return d
    return replace(d, stop=Stop.PAUSE, auto_send=False,
                   secondary=d.secondary + (Intent.LEGAL,),
                   escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                   tags=d.tags + ("lawyer_declared",),
                   owner_actions=d.owner_actions + (
                       "הלקוח/ה הודיע/ה שיש לו/ה עורך דין — התזכורות הושהו; לבדוק לפני כל פנייה ישירה",))


def _pay_means_beyond_balance(t: str, found) -> bool:
    """HOW_TO_PAY שאינו רק שאלת-יתרה (מבקר 585)."""
    if Intent.HOW_TO_PAY not in found:
        return False
    rest = _c(_BALANCE_Q_585).sub(" ", t)
    return bool(RX[Intent.HOW_TO_PAY].search(rest))


# מבקר 593: בקשת הנחה / ויתור כתנאי לתשלום
_DISCOUNT_ASK_593 = (r"(?<![\w])(?:אמ|רק\s+אמ|בתנאי\s+ש)\s*(?:\w+\s+){0,2}?(?:תורידו|תוריד|תורידי|תוותרו|תוותר|תוותרי|תבטלו|תבטל)(?![\w])"
                     r"|(?<![\w])(?:תורידו|תוריד|תורידי)\s+(?:לי\s+)?(?:ל-?\s*\d|\d|את\s+(?:ה)?(?:ריבית|קנס|עמלה|תוספת|הפרש))"
                     r"|(?<![\w])(?:תוותרו|תוותר|תוותרי)\s+(?:לי\s+)?(?:על\s+)"
                     r"|(?<![\w])(?:תעשו|תעשה|תעשי|תנו|תני|תנ)\s+(?:לי\s+|לנו\s+)?(?:\w+\s+)?הנחה(?![\w])"
                     r"|(?<![\w])(?:עמ|ב)\s*הנחה(?![\w])"
                     r"|\b(?:discount|knock\s+(?:\w+\s+)?off|waive|write\s+off)\b|\b\d{1,3}\s*%\s*off\b"
                     r"|\b(?:reduce|lower|cut)\s+(?:it|the\s+(?:amount|bill|debt|price|balance))\b")


# מנהל 936 (מבקר 757 XXXXXXXXXXXXXXXXXXX 🟠): הצעת-פשרה — סכום **נמוך מהיתרה** + ניסוח סגירה, בלי «תוותרו» / «discount»:
# «אשלם 1000 ונסגור», «בואו נסגור על 1000», «אני מוכנה לשלם 1000 בסך הכל», «תסכימו ל-1000?», «1000 וזהו»,
# «let's settle for 1000», «I can only pay 1000 total», «would you accept 1000?». הייתה הבטחה בלי תאריך (הסכום נעלם,
# כאילו ישולם הכול) או «לא זיהיתי» בלי השהיה. פשרה = הכרעת בעל העסק ⇒ אותו טיפול כמו 593 (כרטיס + השהיה, בלי אישור).
# סכום שווה ליתרה או גבוה ממנה אינו פשרה («אשלם 1200 ונסגור» נשאר הבטחה); מטבעות מעורבים ⇒ לא מופעל.
_SETTLE_N_936 = r"(?:₪\s*)?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s*(?:₪|שח|ש\"ח|ש״ח|שקל|שקלימ|nis|ils|shekels?))?"
_SETTLE_OFFER_936_RX = _c(
    r"(?<![\w])(?:אשלמ|נשלמ|אעביר|נעביר|משלמ|משלמת|משלמימ)\s+(?:לכמ\s+|לכ\s+)?" + _SETTLE_N_936
    + r"\s*,?\s+ו(?:נסגור|נגמור|סגרנו|גמרנו|נסיימ|סיימנו|זהו)(?![\w])"
    r"|(?<![\w])(?:בואו|בוא|בואי)\s+(?:נסגור|נגמור|נסכמ|נסיימ)\s+(?:את\s+זה\s+|את\s+העניינ\s+)?(?:על|ב)-?\s*" + _SETTLE_N_936
    + r"|(?<![\w])(?:מוכנ|מוכנה|מוכנימ|יכול|יכולה|יכולימ)\s+לשלמ\s+(?:רק\s+)?" + _SETTLE_N_936
    + r"\s*,?\s+(?:בסכ\s+הכו?ל|סה\"?כ|סה״כ|וזהו|ולא\s+יותר|וזה\s+הכו?ל)(?![\w])"
    r"|(?<![\w])(?:תסכימו|תסכימ|תסכימי|מסכימימ|תקבלו|תסגרו)\s+(?:ל-?\s*|על\s+|ב-?\s*)" + _SETTLE_N_936
    + r"|^\W*" + _SETTLE_N_936 + r"\s*,?\s+וזהו(?![\w])"
    r"|\bsettle\s+(?:this\s+|it\s+|up\s+|the\s+\w+\s+)?(?:for|at|on)\s+" + _SETTLE_N_936
    + r"|\b(?:can|could)\s+only\s+(?:pay|afford|do|manage)\s+" + _SETTLE_N_936
    + r"\s*,?\s+(?:total|in\s+total|all\s+in|all\s+together|altogether|max|tops|and\s+that'?s\s+(?:it|all))\b"
    r"|\b(?:would|will|could|can)\s+(?:you|u)\s+(?:accept|take|settle\s+for|agree\s+to)\s+" + _SETTLE_N_936)


def _settlement_offer_936(t: str, total_agorot: int) -> bool:
    """הצעת-פשרה: ניסוח סגירה + סכום חיובי שנמוך מהיתרה."""
    if not total_agorot:
        return False
    m = _SETTLE_OFFER_936_RX.search(t)
    if not m:
        return False
    n = re.search(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", m.group(0))
    return bool(n) and 0 < _amount_to_agorot_714(n.group(0)) < total_agorot


# מבקר 594: בקשה לפנות לצד שלישי (פועל פנייה + מספר טלפון), עם משלם אחר או כינוי גוף שלישי
_REDIRECT_VERB_594 = (r"(?<![\w])(?:תפנו|תפנה|תפני|פנו|תתקשרו|תתקשר|תתקשרי|התקשרו|תכתבו|תכתוב|תכתבי|כתבו|תשלחו|שלחו|"
                      r"תדברו|דברו|צרו\s+קשר|תיצרו\s+קשר)(?![\w])"
                      r"|\b(?:text|call|contact|email|e-mail|message|reach|ring|phone|whatsapp)\s+(?:him|her|them|my\s+\w+)\b")
_THIRD_PARTY_594 = (r"(?<![\w])(?:אליו|אליה|אליהמ|איתו|איתה|לו|לה|ישלמ|ישלמו|יעביר|תעביר|יסדר|תסדר)(?![\w])"
                    r"|(?<![\w])(?:ל|ב|ש|ה)?(?:אבא|אמא|בעלי|אשתי|אחי|אחותי|הבנ|הבת|בני|בתי|השותפ|הרואה\s+חשבונ|רואת\s+החשבונ|המנהל|הבוס"
                    # גבי מנוע (QA 33 · m6): «לרואה החשבון שלי» / «לרואת החשבון» / «גיסי» / «הבעל» …
                    r"|רואה\s+(?:ה)?חשבונ|רואת\s+חשבונ|אבי|אמי|גיסי|גיסתי|סבא|סבתא|דודי|דודתי|השותפה|המנהלת)(?![\w])"
                    r"|\b(?:him|her|them|my\s+(?:husband|wife|dad|father|mom|mother|son|daughter|brother|sister|partner|accountant|boss))\b")



# הכרעת Grok 15.12: «אל תפנו אליי» בניסוח מסויג (לא ציווי מפורש — אלה כבר OPT_OUT) ⇒ השהיה מיידית + כרטיס
_SOFT_NO_CONTACT = (
    r"\b(?:i'?d|i\s+would|i)\s+(?:rather|prefer(?:red)?)\s+(?:you\s+)?not\s+(?:to\s+)?(?:be\s+)?"
    r"(?:contact(?:ed)?|text(?:ed)?|messag\w*|email(?:ed)?|call(?:ed)?|hear\s+from\s+you|get\s+(?:these|your|any))"
    r"|\b(?:i\s+)?(?:don'?t|do\s+not)\s+(?:really\s+)?want\s+(?:you\s+)?(?:to\s+)?(?:be\s+)?"
    r"(?:contact(?:ing|ed)?|text(?:ing|ed)?|messag\w*|email(?:ing|ed)?|call(?:ing|ed)?)\s+(?:me|anymore|again)"
    r"|\bleave\s+me\s+alone\b"
    r"|(?<![\w])(?:מעדיפ\w*|עדיפ\w*|עדיף)\s+(?:\w+\s+)?שלא\s+(?:\w+\s+)?(?:ת|י)(?:פנו|פנה|תקשרו|תקשר|כתבו|כתוב|שלחו|שלח)"
    r"\s+(?:אלי|אליי|לי|אלינו|לנו)(?![\w])"
    r"|(?<![\w])(?:לא|אינני|איני)\s+(?:מעוניינ\w*|רוצה|רוצימ|רוצות)\s+(?:ש(?:ת|י)(?:פנו|פנה|תקשרו|תקשר|כתבו|כתוב|שלחו|שלח)"
    r"\s+(?:אלי|אליי|לי|אלינו|לנו)|שיפנו\s+(?:אלי|אליי)|בפניות|בהודעות\s+(?:מכמ|מכם|שלכמ|שלכם))(?![\w])"
    r"|(?<![\w])תעזבו\s+אותי(?![\w])"
)

# מבקר 606 (CCCCCCCCCCCCCC): לא עוד רשימת ניסוחים — הרכבה של שלושה חלקים צמודים:
# [רצון מסויג] + [שלילה / הפסקה] + [פנייה אליי / קבלת הודעות]. מילות המילוי ביניהם הן קבוצה סגורה, כדי ש-
# «I'd rather not call, can you text me the link?» לא ייבלע. פועל פנייה חייב מושא בגוף ראשון («לא רוצה שתתקשרו לבעלי» לא נוגע).
_NC_MSGS_EN = r"(?:messages?|texts?|e-?mails?|reminders?|sms|calls?|notifications?|notices?)"
_NC_TARGET_EN = (
    r"(?:(?:contact|text|messag|e-?mail|call|phon|ring|writ|bother|remind|ping|sms|whatsapp|pester|chas|hassl)\w*\s+(?:me|us)\b"
    r"|reach(?:ing)?\s+out(?:\s+to\s+(?:me|us))?\b"
    r"|(?:contacted|texted|messaged|e-?mailed|called|phoned|reminded|bothered|pestered|chased)\b"
    r"|hear(?:ing)?\s+from\s+(?:you|u|ya|y'?all)\b"
    r"|(?:receiv\w*|get(?:ting)?|see(?:ing)?)\s+(?:(?:these|those|your|the|any|more|further|such)\s+){0,2}" + _NC_MSGS_EN + r"\b"
    r"|(?:these|those|your|any\s+more|more|further)\s+" + _NC_MSGS_EN + r"\b)")
_NC_FILL_EN = r"(?:(?:it|if|that|you|u|guys|y'?all|would|could|did|do|to|be|being|just|really|please|kindly|ever|keep|kept|have|having)\s+){0,4}"
_NC_NEG_EN = r"(?:not|\w*n'?t|never|stop(?:ped|ping)?|quit|ceased?|no\s+(?:more|longer)\s+be)\s+"
_SOFT_NO_CONTACT_606 = (
    r"\b(?:rather|prefer(?:red|ably)?|like|love|wish|appreciate|grateful|better|nice|great)\s+"
    + _NC_FILL_EN + _NC_NEG_EN + _NC_FILL_EN + _NC_TARGET_EN
    + r"|\b(?:not|no\s+longer)\s+(?:really\s+)?(?:interested\s+in|keen\s+on|comfortable\s+with)\s+(?:you\s+)?" + _NC_TARGET_EN
    + r"|\bno\s+longer\s+(?:want|wish|care)\s+(?:you\s+)?(?:to\s+)?(?:be\s+)?" + _NC_TARGET_EN
)
_NC_ME_HE = r"(?:אלי|אליי|לי|אלינו|לנו|אותי|אותנו|איתי|איתנו)"
_NC_VERB_HE = r"(?:(?:ת|י)(?:פנו|פנה|תקשרו|תקשר|כתבו|כתוב|שלחו|שלח|טרידו|טריד|סמסו|זכירו)|(?:ת|י)(?:י)?צרו\s+קשר)"
_NC_MSGS_HE = r"(?:הודעות|פניות|תזכורות|מסרונימ|סמסימ|מיילימ|שיחות|טלפונימ)"
_NC_TARGET_HE = (
    r"(?:ש" + _NC_VERB_HE + r"\s+(?:\w+\s+)?" + _NC_ME_HE + r"(?![\w])"
    r"|(?:ב|ל)" + _NC_MSGS_HE + r"(?![\w])"
    r"|לקבל\s+(?:(?:עוד|יותר|את|מכמ|שומ)\s+){0,2}(?:ה)?" + _NC_MSGS_HE + r"(?![\w])"
    r"|לשמוע\s+מכמ(?![\w]))")
_SOFT_NO_CONTACT_606_HE = (
    r"(?<![\w])(?:לא|אינני|איני)\s+(?:(?:כל\s+ככ|ממש|כבר|באמת)\s+)?"
    r"(?:בא\s+לי|מתאימ\s+לי|נוח\s+לי|נעימ\s+לי|מעוניינ\w*|רוצה|רוצימ|רוצות|מעדיפ\w*|חפצ\w*)\s+"
    r"(?:(?:יותר|עוד|בכלל|כבר)\s+)?" + _NC_TARGET_HE
)

# מבקר 608 (EEEEEEEEEEEEEE): אותה בקשה בהווה / כתלונה — «מפריע לי שאתם פונים אליי», «I don't like getting these
# messages», «Could you not text me anymore?». הרכבה: [אי-נוחות / תלונה / בקשה מנומסת] + [פנייה אליי בהווה / קבלת הודעות].
# היעד כאן צר מ-606: סביל רק אחרי be / being / get («being contacted»), כדי ש-«I don't like that you called my
# husband» לא ייבלע; פועל פנייה בעברית חייב מושא בגוף ראשון.
_NC_TARGET_608_EN = (
    r"(?:(?:contact|text|messag|e-?mail|call|phon|ring|writ|bother|remind|ping|sms|whatsapp|pester|chas|hassl)\w*\s+(?:me|us)\b"
    r"|reach(?:ing)?\s+out(?:\s+to\s+(?:me|us))?\b"
    r"|(?:be|being|get|getting)\s+(?:contacted|texted|messaged|e-?mailed|called|phoned|reminded|bothered|pestered|chased)\b"
    r"|hear(?:ing)?\s+from\s+(?:you|u|ya|y'?all)\b"
    r"|(?:receiv\w*|get(?:ting)?|see(?:ing)?)\s+(?:(?:these|those|your|the|any|more|further|such)\s+){0,2}" + _NC_MSGS_EN + r"\b"
    r"|(?:these|those|your|any\s+more|more|further)\s+" + _NC_MSGS_EN + r"\b)")
_NC_FILL_608_EN = r"(?:(?:it|when|that|how|you|u|guys|y'?all|keep|kept|are|the|fact|always|constantly|just|really|to)\s+){0,4}"
_SOFT_NO_CONTACT_608 = (
    r"\b(?:don'?t|do\s+not|didn'?t|never)\s+(?:really\s+)?(?:like|love|enjoy|appreciate)\s+" + _NC_FILL_608_EN + _NC_TARGET_608_EN
    + r"|\b(?:happier|better\s+off|rather\s+(?:be|go|do|live)|prefer\s+(?:to\s+(?:be|go|do|live)\s+)?)\s*without\s+"
      r"(?:(?:these|those|your|the|any|more|further|such)\s+){0,2}" + _NC_MSGS_EN + r"\b"
    + r"|\b(?:(?:not|\w+n'?t)\s+(?:really\s+|very\s+|too\s+|so\s+)?(?:comfortable|happy|ok|okay|fine|pleased|thrilled)|uncomfortable|unhappy)\s+"
      r"(?:(?:with|about|that)\s+)?" + _NC_FILL_608_EN + _NC_TARGET_608_EN
    + r"|\b(?:could|can|would|will)\s+(?:you|u)\s+(?:(?:please|kindly|maybe|possibly|just)\s+){0,2}not\s+"
      r"(?:(?:keep|be)\s+)?" + _NC_TARGET_608_EN
)
_NC_PRES_HE = r"(?:(?:אתמ|אתנ|אתה|את)\s+)?(?:(?:כל\s+הזמנ|תמיד|שוב|עוד)\s+)?(?:פונימ|פונה|כותבימ|כותב|שולחימ|שולח|מתקשרימ|מתקשר|מטרידימ|מטריד|מסמסימ|מזכירימ|מציקימ|מציק)"
_NC_TARGET_608_HE = (
    r"(?:(?:ש|כש|אמ\s+|כאשר\s+)" + _NC_PRES_HE + r"\s+(?:\w+\s+)?" + _NC_ME_HE + r"(?![\w])"
    r"|(?:ש|כש)" + _NC_VERB_HE + r"\s+(?:\w+\s+)?" + _NC_ME_HE + r"(?![\w])"
    r"|(?:ש|כש)(?:אני\s+)?(?:מקבל\w*)\s+(?:\w+\s+)?(?:ה)?" + _NC_MSGS_HE + r"(?![\w]))")
_SOFT_NO_CONTACT_608_HE = (
    r"(?<![\w])(?:(?:לא|אינני|איני)\s+(?:(?:כל\s+ככ|ממש|כבר|באמת)\s+)?"
    r"(?:נוח\s+לי|נעימ\s+לי|מתאימ\s+לי|בא\s+לי|אוהב\w*|מחבב\w*|נהנ\w*|מרוצ\w*)"
    r"|(?:מפריע|מציק|מטריד|מעיק|מעצבנ|מלחיצ)\s+(?:לי|אותי|לנו|אותנו))\s+"
    r"(?:(?:מאוד|מאד|ממש|קצת|יותר|עוד|בכלל|כבר|זה)\s+){0,2}" + _NC_TARGET_608_HE
    + r"|(?<![\w])(?:עדיפ|מעדיפ\w*)\s+(?:אמ|ש|אילו|לו)\s*לא\s+(?:היית(?:מ|נ)?\s+)?"
      r"(?:פונימ|פונה|כותבימ|כותב|שולחימ|שולח|מתקשרימ|מתקשר|מטרידימ|מטריד)\s+(?:\w+\s+)?" + _NC_ME_HE + r"(?![\w])"
)

# מבקר 610 (GGGGGGGGGGGGGG): תלונה שבה **ההודעות עצמן הן הנושא** או ביטוי «נמאס» באנגלית — «I'm sick of these texts»,
# «fed up with these reminders», «enough with the messages already», «your messages are annoying», «ההודעות שלכם
# מציקות לי», «אתם מציפים אותי בהודעות». שלוש הרכבות: [נמאס / די] + [הודעות], [הודעות] + [תואר מטרד], [הצפה] + [אותי].
# הנושא חייב להיות שם-עצם של הודעה (או פנייה אליי) — «tired of your excuses», «the amount is ridiculous» לא נוגעים;
# שלילה («not annoying», «לא מציקות») לא נתפסת. התוצאה כמו 606 / 608: השהיה בלי מועד + כרטיס, לא הסרה.
_NC_DET_610_EN = (r"(?:(?:all|of|these|those|your|the|this|that|constant|endless|daily|nonstop|non-stop|damn|stupid|bloody|payment)"
                  r"\s+){0,4}")
_NC_NUIS_610_EN = (
    r"(?:annoying|irritating|bothersome|bothering\s+(?:me|us)|harassing|harassment|intrusive|excessive|overwhelming|ridiculous"
    r"|exhausting|stressing\s+(?:me|us)|stressful|a\s+nuisance|a\s+pain|too\s+(?:much|many|frequent)|out\s+of\s+(?:control|hand)"
    r"|getting\s+(?:old|annoying|ridiculous|out\s+of\s+hand)|driving\s+(?:me|us)\s+(?:crazy|nuts|mad|insane|up\s+the\s+wall))")
_SOFT_NO_CONTACT_610 = (
    r"\b(?:(?:sick|tired|weary)(?:\s+and\s+tired)?\s+of|fed\s+up\s+(?:with|of|by)|had\s+enough\s+of|had\s+it\s+with"
    r"|(?<!not\s)(?<!n't\s)enough\s+(?:already\s+)?(?:with|of))\s+"
    r"(?:(?:" + _NC_DET_610_EN + _NC_MSGS_EN + r"\b)|(?:(?:you|u|guys|y'?all|all|always|constantly)\s+){0,3}" + _NC_TARGET_608_EN + r")"
    + r"|\b(?:these|those|your|the|all\s+(?:these|those|your|the))\s+(?:(?:constant|endless|daily|payment)\s+){0,2}" + _NC_MSGS_EN
    + r"\s+(?:are|r|is|have\s+(?:become|been|gotten)|has\s+(?:become|been|gotten)|keep\s+being|got|became)\s+(?!not\b|n't\b|never\b)"
      r"(?:(?:so|really|very|just|super|quite|pretty|way|becoming|getting|kind\s+of|kinda|a\s+bit|bit|extremely|incredibly|"
      r"honestly|frankly|seriously)\s+){0,3}" + _NC_NUIS_610_EN + r"(?![\w])"
    + r"|\b(?:flood|bombard|swamp|inundat|overwhelm|drown)\w*\s+(?:me|us)\s+(?:with|in)\b"
)
_NC_NUIS_610_HE = r"(?:מציק|מעצבנ|מטריד|מפריע|מעיק|מלחיצ|משגע|מוגזמ|מיותר|מתיש|מעייפ|מציפ|מייגע)\w*"
_SOFT_NO_CONTACT_610_HE = (
    r"(?<![\w])(?:כל\s+)?ה" + _NC_MSGS_HE + r"\s+(?:(?:שלכמ|שלכנ|שלכ|האלה|האלו|הללו|האלה\s+שלכמ)\s+)?"
    r"(?!לא\s|אינ)(?:(?:כבר|ממש|מאוד|מאד|פשוט|כל\s+ככ|נורא|קצת|די|באמת|כל\s+הזמנ)\s+){0,3}" + _NC_NUIS_610_HE + r"(?![\w])"
    + r"|(?<![\w])(?:מציפ|מפציצ|מפגיז|מטביע|מפוצצ)\w*\s+(?:אותי|אותנו|לי|לנו)\s+(?:(?:כל\s+הזמנ|כבר|שוב)\s+)?"
      r"(?:ב|עמ\s+(?:ה)?)" + _NC_MSGS_HE + r"(?![\w])"
)


def _soft_no_contact(t: str) -> bool:
    """בקשה מסויגת שלא יפנו אליי: רשימת הכרעת Grok, ההרכבה המבנית של מבקר 606, הווה / תלונה (מבקר 608), או תלונה על ההודעות עצמן (מבקר 610)."""
    return bool(_s(_SOFT_NO_CONTACT, t) or _s(_SOFT_NO_CONTACT_606, t) or _s(_SOFT_NO_CONTACT_606_HE, t)
                or _s(_SOFT_NO_CONTACT_608, t) or _s(_SOFT_NO_CONTACT_608_HE, t)
                or _s(_SOFT_NO_CONTACT_610, t) or _s(_SOFT_NO_CONTACT_610_HE, t))


def soft_no_contact_request(text: str) -> bool:
    """מנהל 861 (משפט 17.12 · G-1): «אל תפנו אליי» בניסוח מסויג — על הטקסט הגולמי, באותו נירמול של `respond`.
    לשימוש מחוץ ל-`respond` (כתובת משותפת לכמה לקוחות, שם אין לקוח אחד להריץ עליו את המנוע)."""
    return _soft_no_contact(normalize(_fold(text or "")))


# QA 33 · n2: פועל-עצירה שמושאו הוא הסכום/החשבונית ה**שגויים** — לא בקשה להפסיק הודעות
_STOP_WRONG_OBJECT = (
    r"(?<![\w])(?:תפסיקו|תפסיק|תפסיקי|תפסקו|די)\s+(?:ל)?(?:שלוח|לשלוח|לחייב|לדרוש|לבקש|לכתוב)(?:\s+(?:לי|לנו|אלי|אליי))?"
    r"\s+(?:את\s+)?(?:ה|על\s+ה)?(?:סכומ|חשבונית|חשבונ|חיוב|דרישה|דרישת\s+תשלומ|מחיר|יתרה)\w*"
    r"(?:\s+(?:ה)?(?:\S+\s+){0,2}?(?:לא\s+נכונ\w*|שגוי\w*|מוטעה|מוטעית|טעות|לא\s+מדויק\w*|מנופח\w*))"
    r"|\bstop\s+(?:sending|billing|charging|asking)(?:\s+(?:me|us))?\s+(?:for\s+)?(?:the|this|that|a)\s+"
    r"(?:wrong|incorrect|inflated|bad|mistaken)\s+(?:amount|invoice|bill|charge|balance|total|price)s?\b")


# גבי מנוע (QA 33 · m7/r5): צד שלישי **משלם** + **המספר שלו/שלה** — בלי פועל-פנייה («בעלי ישלם, המספר שלו …»,
# «אחותי תשלם, הטלפון שלה …») ⇒ אותה הפניה לצד שלישי (כרטיס עם המספר), לא הבטחה נקייה של הלקוח/ה.
_THIRD_PAYER_33 = (r"(?<![\w])(?:ש|ו|וש)?(?:אבא|אמא|בעלי|אשתי|אחי|אחותי|בני|בתי|השותפ|השותפה|אבי|אמי|גיסי|גיסתי|סבא|סבתא"
                   r"|רואה\s+(?:ה)?חשבונ\s+שלי|רואת\s+(?:ה)?חשבונ\s+שלי)\s+(?:\S+\s+)?(?:ישלמ|תשלמ|ישלמו|יעביר|תעביר|יסדר|תסדר)(?![\w])"
                   r"|\bmy\s+(?:husband|wife|dad|father|mom|mother|son|daughter|brother|sister|partner|accountant)\s+"
                   r"(?:will|is\s+going\s+to|'ll)\s+(?:pay|transfer|settle)")
_THEIR_PHONE_33 = (r"(?<![\w])(?:ה)?(?:מספר|טלפונ|נייד|פלאפונ)\s+(?:\S+\s+)?(?:שלו|שלה)(?![\w])|(?<![\w])(?:מספרו|מספרה)(?![\w])"
                   r"|\b(?:his|her)\s+(?:number|phone|cell|mobile)\b")
# כל טלפון — גם בנקודות («052.765.8776») וגם עם קידומת בינלאומית («972-3-5558775»)
_PHONE_ANY_33 = re.compile(r"\+?\d[\d\- ]{7,}\d|(?<!\d)0\d{1,2}\.\d{3}\.?\d{4}(?!\d)")
_OWN_PROMISE_33 = r"(?<![\w])(?:אשלמ|אעביר|אסדר|נשלמ|נעביר)(?![\w])|\bi\s*(?:'ll|will|shall)\s+(?:pay|transfer|settle)\b"


# גבי מנוע (QA 33 · n3/n4, הכרעת Grok 17.12 + legal 9d7dacf7): «תפסיקו/אל» **עם הפניה** — מספר חדש («stop sending to
# this old number, use 054-…»), שעה/מקום («don't contact me at work, text me after 6pm», «אל תפנו אליי בבוקר, רק אחרי
# 18:00») — אינה סירוב לפנייה ⇒ לא הסרה לצמיתות. «לא לפנות» בחלקה ⇒ עצירת **כל** התזכורות (השהיה) + כרטיס עם
# הבקשה, עד שבעל העסק מעדכן מספר/שעה. מילת-מוחלטות («anymore», «at all», «בכלל», «יותר», «הסירו») ⇒ נשאר הסרה.
_REDIR_NEW_NUMBER = (r"\b(?:use|text\s+me\s+(?:at|on)|call\s+me\s+(?:at|on)|reach\s+me\s+(?:at|on)|new\s+number|"
                     r"(?:this|that|my)\s+old\s+number|from\s+now\s+on)\b"
                     r"|(?<![\w])(?:מעכשיו|מעכשו|מהיומ|תשתמשו|השתמשו|(?:ל|ב)?(?:ה)?מספר\s+(?:ה)?(?:חדש|ישנ)|למספר\s+הזה)(?![\w])")
# שעה/מקום — בלי «tonight»/«בשבת» (חלון-ערב/שבת = מדיניות 805–810, נשאר הסרה) ובלי «רק ב…» (החלפת ערוץ = 91)
_REDIR_TIME_PLACE = (r"\b(?:at\s+work|at\s+the\s+office|after\s+\d|before\s+\d|until\s+\d|in\s+the\s+(?:morning|evening)"
                     r"|during\s+(?:the\s+day|work(?:ing)?\s+hours))\b"
                     r"|(?<![\w])(?:בעבודה|לעבודה|במשרד|בבוקר|בשעות\s+העבודה)(?![\w])"
                     r"|(?<![\w])(?:אחרי|לפני|עד)\s+(?:ה)?(?:שעה\s+)?\d")
# החלופה = **אותו ערוץ** בזמן אחר («text me after 6pm», «רק אחרי 18:00»); ערוץ אחר ⇒ לא כאן (מדיניות 808/91)
_REDIR_ALT_33 = (r"\b(?:text|message|sms)\s+me\b"
                 r"|(?<![\w])(?:תשלחו|שלחו|תכתבו|כתבו)(?![\w])|(?<![\w])רק\s+(?:אחרי|לפני|עד)\s+(?:ה)?(?:שעה\s+)?\d")
_REDIR_OTHER_CH_33 = (r"\b(?:e-?mail|mail|call|phone|whatsapp|ring)\b"
                      r"|(?<![\w])(?:מייל|אימייל|דוא\"?ל|טלפונ|תתקשרו|התקשרו|וואטסאפ|ווטסאפ|בטלפונ)(?![\w])")
_REDIR_ABSOLUTE = (r"\b(?:anymore|any\s+more|at\s+all|ever|never|again|remove\s+me|unsubscribe|opt\s+out)\b"
                   r"|(?<![\w])(?:בכלל|יותר|אף\s+פעמ|לעולמ|תורידו|הסירו|הסר|להסיר|תמחקו)(?![\w])")


# גבי מנוע (מבקר · PPPPPPPPPPPPPPP, Grok 17.12): שאלה **בלי «האם»** — «שילמתי?», «כבר שילמתי?», «שילמתי או לא?»,
# «זה שולם?», «I paid?», «is it paid?» — נקראה כטענת תשלום (השהיה + «לבדוק בבנק»), בעוד «האם שילמתי?» = שאלה. כל
# ההודעה היא השאלה הקצרה בלבד ⇒ כמו «האם …». טענה + שאלה אחרת («שילמתי, למה שולחים?»), סימן קריאה, או תאריך/סכום
# («שילמתי אתמול?») ⇒ נשאר טענת תשלום (הצד הבטוח).
_PAID_Q_UNSURE = (r"(?:אני\s+)?(?:לא\s+(?:זוכר|זוכרת|בטוח|בטוחה|יודע|יודעת)|שכחתי)[^?!]{0,30}"
                  r"|(?:i\s+)?(?:don'?t|do\s+not|can'?t)\s+(?:remember|recall|know)[^?!]{0,30}|not\s+sure[^?!]{0,30}|i\s+forgot")
# מנהל 898 (מבקר 647 · RRRRRRRRRRRRRRR): העיגון ^…$ תפס רק את השאלה החשופה — «היי, שילמתי?» / «רגע, שילמתי?» /
# «שילמתי או שלא?» / «שילמתי?? בטוח?» / «שילמתי? כי אני לא בטוח» / «שילמתי? לא נראה לי» חזרו להיות טענת תשלום
# (השהיה + «עצרנו את התזכורות»). המבנה עכשיו: פתיח שגרתי* + שאלת הליבה + «?» + המשך-ספק* — שלושה חלקים, כל
# אחד נכתב פעם אחת ומורכב עם כל ניסוחי הליבה (עברית ואנגלית). כל המשך שאינו ספק («שילמתי? למה אתם שולחים?»)
# משאיר טענת תשלום (הצד הבטוח).
_PAID_Q_LEAD = (r"(?:(?:היי+|הי|שלומ(?:\s+רב|\s+לכמ)?|אהלנ|רגע|שנייה|שניה|סליחה|רק\s+שאלה|שאלה(?:\s+קטנה)?|תגידו|תגידי|תגיד"
                r"|תזכירו\s+לי|בוקר\s+טוב|ערב\s+טוב|צהריימ\s+טובימ|אז|quick\s+question|question|hi|hey|hello"
                r"|wait|sorry|excuse\s+me|tell\s+me|one\s+sec(?:ond)?|so)(?![\w])\s*[,.:!\-–]*\s*)*")
_PAID_Q_TAIL = (r"(?:\s*(?:(?:כי|because|cause|cuz)\s+)?(?:" + _PAID_Q_UNSURE +
                r"|בטוח(?:ה|ימ)?|(?:זה\s+)?לא\s+נראה\s+לי|נראה\s+לי\s+שלא|(?:אני\s+)?לא\s+חושב(?:ת)?(?:\s+ש(?:כנ|שילמתי))?"
                r"|או\s+(?:ש)?לא|(?:are\s+you\s+|you\s+)?sure|i\s+don'?t\s+think\s+so|or\s+not)[?.\s]*)*")
_PAID_Q_BARE = (r"^\s*" + _PAID_Q_LEAD + r"(?:"
                r"(?:(?:ו)?כבר\s+)?(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי|הפקדנו|שולמ|שולמה|זה\s+שולמ|זה\s+כבר\s+שולמ"
                r"|החשבונית\s+שולמה|החוב\s+שולמ"
                r"|סיימתי\s+לשלמ|גמרתי\s+לשלמ|סיימנו\s+לשלמ)"
                r"(?:\s+(?:כבר|את\s+זה|את\s+החשבונ\w*|את\s+החוב|את\s+הכספ|או\s+(?:ש)?לא|בעצמ|לכמ|הכל|הכול|את\s+הכל|את\s+הכול"
                r"|(?:את\s+)?ה-?\s*(?:₪\s*)?\d[\d,.]*(?:\s*(?:₪|ש\"ח|שח|שקל\w*))?))*"
                r"|(?:i|we)\s+(?:already\s+)?paid(?:\s+(?:it|this|already|you|or\s+not))*"
                r"|(?:is|was)\s+(?:it|this|that|the\s+(?:invoice|bill))\s+(?:already\s+)?paid(?:\s+(?:already|yet|or\s+not))*"
                r"|(?:already\s+)?paid(?:\s+(?:already|yet|or\s+not))*"
                r")\s*\?+" + _PAID_Q_TAIL + r"\s*$")


# QA 33c · n7: עצירה **עד מועד** — «stop sending reminders before payday, I get paid on the 10th», «עד המשכורת» ⇒
# הפניה בזמן (השהיה + כרטיס), לא הסרה. רק «עד/לפני» משכורת / קבלת-כסף / תאריך-בחודש (חלון-ערב נשאר מדיניות 805–810).
_REDIR_UNTIL_33C = (r"\b(?:before|until|till|til)\s+(?:my\s+|the\s+)?(?:payday|pay\s+day|salary|paycheck|pay\s*check|i\s+get\s+paid"
                    r"|the\s+\d{1,2}(?:st|nd|rd|th)?|\d{1,2}(?:st|nd|rd|th)\b|next\s+month|the\s+(?:start|beginning|end)\s+of)"
                    r"|(?<![\w])(?:עד|לפני)\s+(?:ש)?(?:ה)?(?:משכורת|אקבל\s+(?:את\s+)?(?:ה)?משכורת|תיכנס\s+(?:ה)?משכורת"
                    r")")   # «עד ה-15 / סוף החודש» — חלון-זמן של 804
# QA 33c · n10: «Please stop calling me Ronnie, my name is Ronit» / «תפסיקו לקרוא לי רוני, קוראים לי רונית» — תיקון שם,
# לא בקשה להפסיק פנייה.
_NAME_FIX_33C = (r"\bstop\s+calling\s+me\s+(?!at\b|on\b|every\b|so\b|again\b|anymore\b|now\b|please\b|daily\b|all\b"
                 r"|in\b|during\b|before\b|after\b|ever\b|or\b|and\b|about\b)[a-z]+\b.{0,40}?\b(?:my\s+name\s+is|my\s+name'?s"
                 r"|name\s+is|it'?s\s+[a-z]+\s+not|i'?m\s+[a-z]+\s+not)"
                 r"|(?<![\w])(?:תפסיקו|תפסיק|תפסיקי|די)\s+לקרוא\s+לי\s+\S+.{0,40}?(?<![\w])(?:קוראימ\s+לי|שמי|השמ\s+שלי)(?![\w])")


def name_correction_33c(t: str) -> bool:
    return bool(_s(_NAME_FIX_33C, t)) and not _s(_REDIR_ABSOLUTE, t)


def contact_redirect_33(t: str) -> str | None:
    """«לא כאן/עכשיו — כן שם/אז»: 'number' / 'time' / None."""
    if _s(_REDIR_ABSOLUTE, t):
        return None
    if _s(_REDIR_UNTIL_33C, t) and not _s(_REDIR_OTHER_CH_33, t):
        return "time"
    if _s(_REDIR_NEW_NUMBER, t) and _PHONE_ANY_33.search(t):
        return "number"
    if _s(_REDIR_TIME_PLACE, t) and _s(_REDIR_ALT_33, t) and not _s(_REDIR_OTHER_CH_33, t) \
            and not _s(r"\btonight\b|(?<![\w])(?:הלילה|הערב|בשבת)(?![\w])", t):
        return "time"
    return None


def _third_party_contact(t: str) -> bool:
    """הלקוח/ה מבקש/ת לפנות לצד שלישי (פועל פנייה + צד שלישי), עם או בלי מספר; או צד שלישי משלם + «המספר שלו»."""
    return bool(_s(_REDIRECT_VERB_594, t) and _s(_THIRD_PARTY_594, t)) or bool(
        _s(_THIRD_PAYER_33, t) and _s(_THEIR_PHONE_33, t) and _PHONE_ANY_33.search(t))


def _third_party_redirect(t: str) -> str | None:
    """מבקר 594: המספר שהלקוח/ה ביקש/ה לפנות אליו (צד שלישי), או None."""
    if not _third_party_contact(t):
        return None
    m = _PHONE_RX.search(t) or _PHONE_ANY_33.search(t)
    return re.sub(r"[\s.-]", "", m.group(0)) if m else None

# כוונות מגינות — כשהן בהודעה, לא מוסיפים פרשנות של הצעה נגדית (מנהל 267)
_PROTECTIVE = frozenset({Intent.DISTRESS, Intent.MINOR, Intent.OPT_OUT, Intent.WRONG_PERSON, Intent.LEGAL,
                         Intent.DISPUTE, Intent.PAID_CLAIM})


# מנהל 277: סירוב לפריסה (שלילה צמודה למילת הפריסה). לא: «למה לא בתשלומים?» (שלילה לבד), «בלי ריבית» (לא מילת פריסה).
_PLAN_DECLINE = (
    r"(?<![\w])(?:לא\s+(?:צריכ|צריכה|צריכימ|רוצה|רוצימ|מעוניינ|מעוניינת|מעוניינימ|מבקש|מבקשת)|אינ\s+צורכ|בלי|ללא)\s+"
    r"(?:\w+\s+)?(?:ב|ב-|את\s+)?(?:ה)?(?:פריסה|פריסת|תשלומימ|הסדר|הסדרי)(?![\w])"
    r"|\b(?:no\s+need\s+(?:for|of)|(?:i\s+|we\s+)?(?:don'?t|do\s+not)\s+(?:want|need)|without|no)\s+(?:a\s+|an\s+|any\s+|the\s+)?"
    r"(?:payment\s+plan|plan|installments?|instalments?|monthly\s+payments)\b")


def _plan_ctx(ctx: Context | None) -> bool:
    """יש הסדר בשיחה (הוצע ללקוח, או שהלקוח אישר/בעל העסק אישר) ⇒ בקשות שינוי מתפרשות מולו."""
    return ctx is not None and bool(ctx.offered_plan) and \
        ctx.state in (State.AWAITING_PLAN_REPLY, State.PLAN_PENDING_OWNER)


def _approved_owner(ctx: Context | None) -> bool:
    """השיחה אצל בעל העסק (AWAITING_OWNER) וההסדר שבשיחה אושר ונשלח (ההסדר האחרון הפעיל = המאושר)."""
    return ctx is not None and ctx.state == State.AWAITING_OWNER and bool(ctx.offered_plan) and ctx.plan_approved


def _owner_plan(ctx: Context | None) -> bool:
    """מנהל 293: השיחה אצל בעל העסק (AWAITING_OWNER) ויש הסדר בשיחה — מאושר (291) או שהוצע ולא אושר (למשל אחרי
    דחייה/הסלמה). בשני המקרים בקשת שינוי מועד/סכום/תשלום מסוים ⇒ כרטיס לבעל העסק, לא «לא זיהיתי» ולא «עד מתי?»."""
    return ctx is not None and ctx.state == State.AWAITING_OWNER and bool(ctx.offered_plan)


_FILLERS = _c(r"(?<![\w])(?:אחי|אחותי|יאללה|בחייאת|בחיאת|נו|באמת|פשוט|כבר|ממש|עמ זה|עמ זאת|כאילו|וואלה)(?![\w])"
              r"|\b(?:please|pls|plz|just|already|bro|omg|seriously|literally|honestly|really|dude|man)\b")
_SPACED_LETTERS = re.compile(r"[א-תa-zA-Z0-9](?:[\s.\-_*·]+[א-תa-zA-Z0-9]){2,}\W*")
# מנהל 286: הודעה שכולה אמוג׳י «עצור» («🛑», «⛔», «🔕», «📵», «🛑✋», «⛔📩») = בקשת הסרה. היה unknown ⇒ ההסרה לא כובדה.
# «🚫» לבד = «לא/אסור» — בהקשר הסדר זו דחיית ההצעה, ולכן נחשב הסרה רק מחוץ להקשר הסדר. ✋/🙅/❌ לבד — עמומים
# (שלום/רגע/לא), נספרים רק לצד אמוג׳י עצור מובהק. אמוג׳י בתוך טקסט — הטקסט קובע (כמו קודם).
_STOP_EMOJI = "\U0001F6D1\u26D4\U0001F515\U0001F4F5"            # 🛑 ⛔ 🔕 📵
_STOP_EMOJI_SOFT = "\U0001F6AB"                                    # 🚫
_EMOJI_FILLER = ("\u270B\U0001F91A\U0001F645\u274C\u2716\U0001F4E9\u2709\U0001F4E7\U0001F4F1\U0001F4AC"
                 "\U0001F3FB-\U0001F3FF\u2640\u2642\uFE0F\u200D\\s.!")         # ✋🤚🙅❌✖📩✉📧📱💬 + גוונים/ZWJ
_STOP_EMOJI_ONLY = re.compile(f"[{_STOP_EMOJI}{_STOP_EMOJI_SOFT}{_EMOJI_FILLER}]+")


_SOS_ONLY = re.compile("\U0001F198(?:[\U0001F198\u2757\u2755\uFE0F\u200D\\s!.]*)")   # 🆘 (+🆘/❗/!)


def _emoji_stop(text: str, ctx: Context | None) -> bool:
    t = (text or "").strip()
    if not t or not _STOP_EMOJI_ONLY.fullmatch(t):
        return False
    if re.search(f"[{_STOP_EMOJI}]", t):
        return True
    return bool(re.search(f"[{_STOP_EMOJI_SOFT}]", t)) and not _plan_ctx(ctx)


# מנהל 289: הכחשת הבטחה — «לא אמרתי/הבטחתי/התחייבתי שאשלם», «לא באמת אשלם», «I never said/promised»
_DENY_PROMISE = (r"(?<![\w])ו?(?:לא|אף פעמ לא|מעולמ לא|בכלל לא) (?:אמרתי|אמרנו|הבטחתי|הבטחנו|התחייבתי|התחייבנו|הסכמתי|הסכמנו)(?![\w])"
                 r"|(?<![\w])לא באמת (?:אשלמ|נשלמ|אעביר|נעביר|אסדר|נסדר)"
                 r"|\b(?:never|didn'?t|did\s+not)\s+(?:say|said|promise|promised|agree|agreed)\b")


# מנהל 498: «לא יכול/ה לשלם עד <מועד>» / «can't pay until <date>» — ראו ב-detect.
_DEFER_UNTIL = (
    r"\b(?:i\s+|we\s+)?(?:can'?t|cannot|can\s+not|couldn'?t|won'?t\s+be\s+able\s+to|will\s+not\s+be\s+able\s+to"
    r"|(?:am|i'?m|are|we'?re)\s+(?:not\s+able|unable)\s+to|unable\s+to)\s+(?:really\s+)?"
    r"(?:pay|transfer|send|settle|make\s+(?:the\s+)?payment)"
    r"(?:\s+(?:it|this|that|you|anything|the\s+(?:bill|invoice|balance|payment|rest|amount)))?\s+(?:until|till|til|before)\s+"
    r"(?:the\s+)?(?=" + _DATE_EN_START + r"|(?:" + _EN_MON + r")\b|next\s+(?:monday|tuesday|wednesday|thursday|friday|week|month)"
    # מנהל 512 («הבא» 2 של 510/511): «I can't pay until after Passover» = אחרי פסח (כמו «לא אוכל לשלם עד אחרי פסח»),
    # היה cant_pay + הצעת פריסה. «after <חג>» נשאר במחרוזת ⇒ holiday_after פותר (או שאלה כשהחג רחוק).
    r"|(?:right\s+|just\s+)?after\s+(?:the\s+)?(?:"
    + "|".join(sorted(_HOLIDAY_AFTER_EN, key=len, reverse=True)).replace(" ", r"\s+") + r")\b"
    # מנהל 523: «I can't pay before/until Passover» = מתי כן (לא קושי) ⇒ הבטחה; «before» נפתר ב-holiday_after (519),
    # «until <חג>» נשאר שאלה (כמו «לא אוכל לשלם עד פסח», 502).
    r"|(?:"
    + "|".join(sorted(_HOLIDAY_AFTER_EN, key=len, reverse=True)).replace(" ", r"\s+") + r")\b)"
)


# מנהל 504 («הבא» מ-270…503): «can't pay this week, next week» / «לא יכולה לשלם השבוע, בשבוע הבא» / «השבוע לא, שבוע הבא
# כן» = לא עכשיו אבל כן במועד שנקב (מתי כן), לא קושי ⇒ היה cant_pay + הצעת פריסה (המועד שהלקוח נתן נבלע), ו«השבוע לא,
# שבוע הבא כן» בהודעה ראשונה ⇒ «לא ברור». פסוקית-שלילה של התקופה הקרובה בלבד (עכשיו/היום/השבוע/החודש/now/today/this
# week/this month) נמחקת; אם מה שנשאר בלי סיבת קושי ונותן מועד מאוחר מהיום ⇒ הבטחה. לא נוגע: «אולי/maybe» (היסוס),
# «can't pay this week, I lost my job» (סיבה), מחלוקת/מצוקה/משפטי, «can't pay this week» לבד.
_NEAR_HE = r"(?:עכשיו|היומ|כרגע|השבוע|החודש|בשבוע\s+הזה|בחודש\s+הזה)"
_NOT_NEAR = (
    r"\b(?:i\s+|we\s+)?(?:can'?t|cannot|can\s+not|couldn'?t|won'?t\s+be\s+able\s+to|will\s+not\s+be\s+able\s+to"
    r"|(?:am|i'?m|are|we'?re)\s+(?:not\s+able|unable)\s+to|unable\s+to)\s+(?:really\s+)?"
    r"(?:pay|transfer|send|settle|make\s+(?:the\s+)?payment)"
    r"(?:\s+(?:it|this|that|you|the\s+(?:bill|invoice|balance|payment|rest|amount)))?\s+(?:right\s+)?"
    r"(?:now|today|tonight|this\s+(?:week|month))\b"
    r"|^\W*not\s+(?:right\s+)?(?:now|today|this\s+(?:week|month))\b"
    r"|(?<![\w])(?:אני\s+|אנחנו\s+)?(?:לא|אינ(?:ני)?|אי\s+אפשר)\s+(?:(?:יכול\w*|אוכל|נוכל|מסתדר\w*|מצליח\w*)\s+)?"
    r"(?:(?:לשלמ|להעביר|לסדר)\s+)?(?:(?:את\s+)?(?:זה|החשבונ\w*|התשלומ)\s+)?" + _NEAR_HE + r"(?![\w])"
    r"|(?<![\w])" + _NEAR_HE + r"\s+(?:(?:אני|אנחנו|זה)\s+)?(?:לא|אינ(?:ני)?|אי\s+אפשר)"
    r"(?:\s+(?:יכול\w*|אוכל|נוכל|מסתדר\w*|מצליח\w*))?(?:\s+(?:לשלמ|להעביר))?(?![\w])"
)
_HEDGE = r"(?<![\w])(?:אולי|כנראה|נראה\s+לי|מקווה|נקווה|בתקווה)(?![\w])|\b(?:maybe|perhaps|probably|hopefully|might)\b"
# מה שנשאר אחרי השלילה הוא פעולה אחרת (שיחה/קישור/בדיקה), לא תשלום ⇒ לא הבטחה.
_NOT_PAY_ACT = (r"\b(?:call|calling|talk|speak|text|send|sending|email|e-mail|contact|remind|discuss|chat|update|let\s+you\s+know"
                r"|get\s+back|check|see|look|link|meet|come\s+in|visit)\b"
                r"|(?<![\w])(?:ו?ת?תקשר\w*|אתקשר|נתקשר|ו?נדבר|אדבר|תדבר\w*|ת?שלח\w*|אשלח|נשלח|תזכיר\w*|אחזור|נחזור|תחזר\w*"
                r"|תחזור\w*|אבדוק|נבדוק|נראה|אראה|אעדכן|נעדכן|תעדכן\w*|קישור|לינק|נפגש|אגיע|אבוא|ניפגש|נסגור)(?![\w])")

# מנהל 505 («הבא» 5 של 504): «not this week but next» / «לא השבוע, הבא» — ה«הבא» בלי שם עצם (week/month נאמר רק
# בפסוקית השלילה) ⇒ היה «לא ברור». אחרי מחיקת השלילה, «next» / «the next one» / «הבא» / «בבא» יתום (לא «next year»,
# «next Monday») מקבל את היחידה מהשלילה: שבוע ⇒ «next week», חודש ⇒ «next month». היום/עכשיו ⇒ אין יחידה, ללא שינוי.
_BARE_NEXT_EN = r"\b(?:the\s+)?next(?:\s+one)?\b(?!\s*[a-z0-9])"
_BARE_NEXT_HE = r"(?<![\w])(?:ב?ה|ב)בא(?![\w])"
_UNIT_EN = {"week": "next week", "month": "next month"}
_UNIT_HE = {"שבוע": "בשבוע הבא", "חודש": "בחודש הבא"}
_NOUN_NEXT_HE = (r"(?<![\w])(?:ב|ל)?(?:ה)?(?:שבוע|חודש|שנה|יומ|פעמ|שבת|ראשונ|שני|שלישי|רביעי|חמישי|שישי|תשלומ"
                 r"|משכורת|שכר)\s+(?:ה)?בא(?:ה)?(?![\w])")


def _bare_next_unit(t: str, t2: str) -> str:
    m = _s(_NOT_NEAR, t)
    neg = m.group(0) if m else ""
    for key, rep in _UNIT_EN.items():
        if re.search(rf"\bthis\s+{key}\b", neg):
            return _c(_BARE_NEXT_EN).sub(rep, t2)
    for key, rep in _UNIT_HE.items():
        # מבקר 320🟡 Z1: «השבוע לא, החודש הבא» — ה«הבא» כבר צמוד לשם עצם (חודש/שנה/יום…) ⇒ לא יתום, לא נוגעים.
        if key in neg and not _s(_NOUN_NEXT_HE, t2):
            return _c(_BARE_NEXT_HE).sub(rep, t2)
    return t2


# מנהל 688 (המשך מבקר 443 · YYYYYYY): הווטו של תיקון-פרט בדק רק «אין מילת חוב» ⇒ מחלוקת אמיתית **לצד** הבקשה נפלה בלי
# השהיה ועם כרטיס «זו לא מחלוקת על החוב»: «הכתובת שלי לא נכונה, אני לא חייבת כלום» / «…ולא הזמנתי כלום» / «…העבודה לא
# בוצעה» / «…לא אשלם עד שתתקנו» / «my address is wrong and i never ordered this». עכשיו: מורידים את פסוקית הפרט ואת
# פועל התיקון ה**סוגר** שנשען עליה («…, תתקנו בבקשה») ומסווגים שוב — נשארה מחלוקת ⇒ נשארת מחלוקת (הצד הבטוח).
_DETAIL_FIX_TAIL = _c(r"(?:^|(?<=[\s,.;!?\-]))(?:ו)?(?:אז\s+)?(?:אנא\s+|נא\s+|בבקשה\s+)?"
                      r"(?:תתקנו|תקנו|תסדרו|תעדכנו|עדכנו|תתקני|תקני)(?!ת)\w*"
                      r"(?:\s+(?:את\s+זה|זאת|אותו|אותה|אותמ|לי))*(?:\s+(?:בבקשה|תודה|תודה\s+רבה))*\W*$"
                      r"|\b(?:and\s+)?(?:please\s+|pls\s+)?(?:fix|correct|update|change)\s+(?:it|that|this)"
                      r"(?:\s+(?:please|pls|thanks|thank\s+you))*\W*$")


_DETAIL_VALUE_737 = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?:\+?972[-\s]?|0)\d{1,2}[-\s]?\d{3}[-\s]?\d{4}")


def _detail_fix_only(t: str, ctx: Context | None) -> bool:
    """ההודעה (מנורמלת) מבקשת לתקן פרט אישי, ובלי הפסוקית הזו אין בה מחלוקת."""
    # מבקר 737: הערך החדש (טלפון / מייל) אינו «מספר של חוב» — מוסר לפני בדיקת מילות-החוב
    if not (_s(_DETAIL_FIX, t) and _s(_DETAIL_OWNER, t)) or _s(_DEBT_WORDS, _DETAIL_VALUE_737.sub(" ", t)):
        return False
    rest = _DETAIL_FIX_TAIL.sub(" ", _c(_DETAIL_FIX).sub(" ", t)).strip(" ,.;!?-")
    return not rest or Intent.DISPUTE not in detect(rest, ctx)


# מנהל 841 (מבקר 627): מסירת הודעה בידי צד שלישי — ראו _detect. הטקסט מנורמל (אותיות סופיות מקופלות).
_RELAY_MSG_841 = (r"(?<![\w])(?:אעביר|נעביר)\s+(?:"
                # «אעביר לה» / «אעביר לו את ההודעה» — גוף שלישי, עד סוף הפסוקית
                r"(?:לה|לו|להמ|להנ)(?![\w])(?:\s+את\s+(?:ה)?(?:הודעה|הודעות|מסר|פרטימ|מידע))?\s*(?:$|[.,!;\n])"
                # «אעביר את ההודעה (לדנה)» — המושא הוא ההודעה עצמה
                r"|(?:לה\s+|לו\s+|להמ\s+|להנ\s+)?את\s+(?:ה)?(?:הודעה|הודעות|מסר)(?![\w]))")
_RELAY_MONEY_841 = (r"\d|₪|(?<![\w])(?:ו|ה|ב|ל|ש)?(?:כספ|תשלומ|סכומ|שקל|שקלימ|שח|יתרה|חוב|העברה|צ'ק|ציק|מזומנ)"
                      r"|(?<![\w])(?:אשלמ|נשלמ|משלמ)")


def detect(text: str, ctx: Context | None = None) -> list[Intent]:
    """כל הכוונות שזוהו, לפי סדר העדיפות."""
    # מנהל 835: גם כאן — שולח לא מזוהה / כתובת משותפת מגיעים ל-`detect` ישירות (רשימת ההסרה), לא דרך `respond`
    return _detect(_bare_optout_typo_835(text), ctx, True)


def _detect(text: str, ctx: Context | None, _split: bool) -> list[Intent]:
    """`_split=False` (מנהל 671) ⇒ בלי פירוק לפסוקיות — כך פסוקית מסווגת בלי רקורסיה."""
    text = _fold(text)
    # critic סבב 142: «ה ס ר», «S T O P», «א נ י ר ו צ ה ל מ ו ת» — הודעה שכולה אותיות בודדות ⇒ המילה המחוברת
    if _SPACED_LETTERS.fullmatch((text or "").strip()) and re.search(r"[א-תa-zA-Z]", text):
        return detect(re.sub(r"[\s.\-_*·]+", "", text.strip()), ctx)
    if _emoji_stop(text, ctx):
        return [Intent.OPT_OUT]
    # מנהל 289: «🆘» לבד (או עם גוונים/סימני קריאה/«🆘🆘») = קריאה לעזרה ⇒ מצוקה (היה unknown בלי השהיה)
    if _SOS_ONLY.fullmatch((text or "").strip()):
        return [Intent.DISTRESS]
    t = normalize(text)
    if not t:
        return [Intent.UNKNOWN]
    found: set[Intent] = set()
    t_plan = _GEN_PAYMENTS.sub(" ", t)   # מנהל 260: «התשלומים» כשם עצם כללי
    t_plan = _FINISHED_PAYING_858_RX.sub(" ", t_plan)   # מנהל 858: «סיימתי לשלם את כל התשלומים» אינו בקשת פריסה
    for it, rx in RX.items():
        if it in STATEFUL:
            continue
        if _hits(rx, t_plan if it == Intent.PLAN_REQUEST else t, negatable=it in NEGATABLE):
            found.add(it)
    # מנהל 670: כוונה מגינה בתוך מעטפת נימוס («אני במצוקה, תודה» / «קיבלתי את ההודעה. לא אני, טעות. יום טוב»)
    core = _courtesy_core(t)
    if core != t:
        found.update(it for it in _COURTESY_INTENTS if it not in found and _hits(RX[it], core))
    # מנהל 672: «מי זה?» / «קשה לי» בתוך ברכה ומעטפת נימוס («שלום, מה זה», «hi, no money rn», «מה זה בבקשה?»)
    wide = _courtesy_core_wide(t)
    if wide != t:
        found.update(it for it in _COURTESY_WIDE_INTENTS if it not in found and _hits(RX[it], wide))
    # מנהל 671: הודעה שכולה פסוקיות מגינות («טעות במספר. אני במצוקה», «אני רק בן 14, הסר») — ראו _clause_intents
    if _split:
        found.update(it for it in _clause_intents(text, ctx) if it in _CLAUSE_ADD)
    # מנהל 674 («הבא» 2 של 673): קטין + פסוקית רגילה. «אני בן 14, אבא ישלם מחר» כבר זוהה (התבנית עם «אני» לא מעוגנת),
    # אבל הצורה הקצרה — «בן 14, אבא ישלם מחר» / «קטין, אבא ישלם» / «אבא ישלם מחר. בת 15» — זוהתה רק כהודעה שלמה ⇒
    # promise בלבד, והתזכורות המשיכו לקטין. עכשיו: גיל/«קטין» כפסוקית שלמה ⇒ קטין (ההבטחה נשארת משנית).
    # «הבן שלי, בן 14, לומד אצלכם» = הורה שכותב על ילד ⇒ לא נוגעים (אזכור ילד בגוף שלישי חוסם).
    if Intent.MINOR not in found and _MINOR_CLAUSE.search(t) and not _MINOR_CLAUSE_3RD.search(t):
        found.add(Intent.MINOR)
    # מנהל 677: «הסר» כפסוקית שלמה בהודעה מעורבת («אשלם מחר, הסר» / «הסר אבל אני במצוקה») — ראו _optout_clause
    if Intent.OPT_OUT not in found and _optout_clause(t):
        found.add(Intent.OPT_OUT)
    # מנהל 678: «אם אשלם מחר, תפסיקו?» — הפסקה מותנית בתשלום עצמי אינה בקשת הסרה (ראו _strip_paycond_stop)
    if Intent.OPT_OUT in found:
        t_nc = _strip_paycond_stop(t)
        if t_nc != t and not (t_nc.strip() and Intent.OPT_OUT in _detect(t_nc, ctx, _split)):
            found.discard(Intent.OPT_OUT)
    # מנהל 696 · GGGGGGGG: «תמחקו את הכתובת הישנה שלי» = תיקון פרט, לא הסרה — רק אם בלי הפסוקית לא נשארת הסרה
    if Intent.OPT_OUT in found and _s(_OLD_DETAIL_DEL, t):
        t_od = _c(_OLD_DETAIL_DEL).sub(" ", t)
        if not (t_od.strip(" ,.;!?-") and Intent.OPT_OUT in _detect(t_od, ctx, _split)):
            found.discard(Intent.OPT_OUT)
    # מנהל 798 · CCCCCCCCCCC: «do not contact me before Sunday» — הסרה רק אם נשארת גם בלי הפסוקית עם חלון הזמן
    # מנהל 799 · EEEEEEEEEEE: לא כשאחרי החלון באה מילת-תמידיות («tonight or ever again»)
    if Intent.OPT_OUT in found and re.search(r"[a-z]", t) and _EN_WINDOW_CLAUSE.search(t) \
            and not _EN_WINDOW_THEN_FOREVER.search(t):
        t_w = _EN_WINDOW_CLAUSE.sub(" ", t)
        if not (t_w.strip(" ,.;!?-") and Intent.OPT_OUT in _detect(t_w, ctx, _split)):
            found.discard(Intent.OPT_OUT)
    # מנהל 804 (א): «please don't stop texting me» — הסרה רק אם נשארת גם בלי הפסוקית השלולה
    if Intent.OPT_OUT in found and re.search(r"[a-z]", t) and _EN_NEG_STOP.search(t):
        t_ns = _EN_NEG_STOP.sub(" ", t)
        if not (t_ns.strip(" ,.;!?-") and Intent.OPT_OUT in _detect(t_ns, ctx, _split)):
            found.discard(Intent.OPT_OUT)
    # מנהל 804 (ב): «don't call me» אינו בקשה לשיחה; עם מילת-תמידיות ⇒ הסרה
    if re.search(r"[a-z]", t) and _EN_NO_CALL.search(t):
        if Intent.CALLBACK in found:
            t_nc2 = _EN_NO_CALL.sub(" ", t)
            if not (t_nc2.strip(" ,.;!?-") and Intent.CALLBACK in _detect(t_nc2, ctx, _split)):
                found.discard(Intent.CALLBACK)
        if _EN_NO_CALL_FOREVER.search(t):
            found.add(Intent.OPT_OUT)
    if _HE_NO_CALL.search(t):
        if Intent.CALLBACK in found:
            t_nc3 = _HE_NO_CALL.sub(" ", t)
            if not (t_nc3.strip(" ,.;!?-") and Intent.CALLBACK in _detect(t_nc3, ctx, _split)):
                found.discard(Intent.CALLBACK)
        if _HE_NO_CALL_FOREVER.search(t):
            found.add(Intent.OPT_OUT)
    # מנהל 809 · OOOOOOOOOOO: «אל תשלחו לי הודעות היום, מחר אפשר» — הסרה רק אם נשארת גם בלי הפסוקית עם החלון וההיתר
    if Intent.OPT_OUT in found and _HE_WINDOW_ONCE_PERMIT.search(t) and not _HE_WINDOW_THEN_FOREVER.search(t):
        t_hw = _HE_WINDOW_ONCE_PERMIT.sub(" ", t)
        if not (t_hw.strip(" ,.;!?-") and Intent.OPT_OUT in _detect(t_hw, ctx, _split)):
            found.discard(Intent.OPT_OUT)
    # מנהל 878 (שארית 877 (א) 🔴): «אם לא תשלחו שוב את החשבונית לא אשלם» / «החשבונית אצלי, אל תשלחו אותה שוב» /
    # «קיבלתי חשבונית. אל תשלחו שוב. תשלחו פירוט» — «(אל|לא) תשלחו … שוב» על **מסמך** נקרא «אל תשלחו יותר» ⇒ הסרה
    # לצמיתות של לקוח שדורש חשבונית. הסרה רק אם נשארת גם בלי קטע «לא לשלוח שוב את המסמך» (ראו _resend_doc_spans_878).
    if Intent.OPT_OUT in found:
        t_rd = _strip_resend_doc_878(t)
        if t_rd != t and not (t_rd.strip(" ,.;!?-·") and Intent.OPT_OUT in _detect(t_rd, ctx, _split)):
            found.discard(Intent.OPT_OUT)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 804 (ג): «אל תפנו אליי היום ואף פעם» — חלון זמן בעברית שאחריו תמידיות ⇒ הסרה
    if Intent.OPT_OUT not in found and _HE_WINDOW_THEN_FOREVER.search(t):
        found.add(Intent.OPT_OUT)
    # מנהל 298: «I'll pay when I get paid» / «I'll get the transfer done» — טענת תשלום רק אם נשארת בלי קטעי העתיד
    if Intent.PAID_CLAIM in found and re.search(r"[a-z]", t):
        t_nf = _strip_en_future(t)
        if t_nf != t and not _hits(RX[Intent.PAID_CLAIM], t_nf, negatable=True):
            found.discard(Intent.PAID_CLAIM)
    if Intent.PROMISE not in found and any(
            not _NEG_BEFORE.search(t[max(0, m.start() - 22):m.start()])
            and not re.search(r"\b(?:don'?t|do\s+not|doubt|not\s+sure|no\s+way)\b[^.,!?;\n]*$", t[:m.start()]) and "?" not in re.split(r"[.,!;\n]", t[m.end():])[0]
            for m in _EN_FUT_XFER.finditer(t)):   # «I'll make the transfer tomorrow?» = שאלה; «…, how do I do it?» = הבטחה
        found.add(Intent.PROMISE)
    if not found and _en_salary_promise(t):   # מנהל 303: «when I get paid (on the 10th)»
        found.add(Intent.PROMISE)
    if Intent.PROMISE in found and _salary_cond_hostile_tail(t):   # critic סבב 159
        found.discard(Intent.PROMISE)
    # critic סבב 136: «הילד חולה היום ולא יגיע לשיעור» = הודעת היעדרות, לא קושי בתשלום (היה cant_pay+sensitive ⇒ דחוף)
    if Intent.CANT_PAY in found and _s(r"(?<![\w])(?:הילד|הילדה|הבנ|הבת|הוא|היא|בני|בתי)(?: שלי)?\s+(?:\S+\s+)?חולה(?![\w])", t) \
            and _s(r"לא\s+(?:יגיע|תגיע|יבוא|תבוא|יהיה|תהיה)|(?<![\w])(?:ל|ב)?(?:שיעור|חוג|אימונ|תרגול)|יחסר|תחסר|נעדר"
                   r"|(?<![\w])(?:נחזור|תחזור|יחזור|נבוא|תבוא)(?![\w])", t) \
            and not _s(r"כספ|לשלמ|תשלומ|אשלמ|קשה|כלכלי|אינ לי|אינ לנו|מאושפז|אשפוז|בית חולימ|בבי\"?ח|ניתוח|כימו", t):
        found.discard(Intent.CANT_PAY)
    # critic סבב 140: «תודה\nהסר» — normalize מאחד שורות לרווח, ו«הסר» באמצע ההודעה לא נתפס ⇒ ההסרה אבדה (thanks).
    # שורה שכולה מילת הסרה = בקשת הסרה (המפריד הנפוץ במייל וב-SMS רב-שורתי).
    if Intent.OPT_OUT not in found and "\n" in (text or "") and any(
            _fm(r"\W*(?:הסר|הסירו|הסירי|תסירו|תסיר|הסר אותי|תסירו אותי|הסירו אותי|הפסיקו|תפסיקו|הפסק|stop|unsubscribe|remove me)"
                # לולאה 18.11: «הסר בבקשה», «stop please», «הסירו אותי תודה» בשורה נפרדת
                r"(?:\W+(?:בבקשה|תודה|please|pls|plz|thanks|now|עכשיו|מיד))*\W*", normalize(ln))
            for ln in (text or "").splitlines()):
        found.add(Intent.OPT_OUT)
    # הכרעת ראש צוות 18.11 («בספק — הכוונה המגינה מנצחת»): «חלאס, אשלם מחר» / «די\nאני משלמת מחר» / «מספיק כבר. אשלם»
    # — «די/חלאס/מספיק» חשוף בראש ההודעה = הפסיקו לשלוח, גם כשאחריו הבטחה. «עזוב, אשלם» / «נמאס לי מהעבודה» ≠.
    if Intent.OPT_OUT not in found and not (found & {Intent.PAID_CLAIM, Intent.DISPUTE, Intent.WRONG_PERSON, Intent.LEGAL,
                                                     Intent.DISTRESS, Intent.MINOR, Intent.CANT_PAY}) and _s(r"^\W*(?:חלאס|די|די כבר|מספיק|מספיק כבר|enough)(?:\W+(?:נו|אחי|באמת|כבר|already))*"
                                          r"\s*(?:[,.!\n]|$)", (text or "").strip().replace("\r", "") or t):
        found.add(Intent.OPT_OUT)
    # qa18 (q18-27): «stop the reminders for a week, I'll pay on the 16th» / «תפסיקו לשלוח לשבוע, אשלם ב-16» = השהיה זמנית
    # + הבטחה, לא הסרה לצמיתות (כמו «leave me alone for a week»). בלי הבטחה — נשארת הסרה.
    if Intent.OPT_OUT in found and Intent.PROMISE in found and _s(
            r"\b(?:for|till|until)\s+(?:a|one|two|three|a\s+few|\d{1,2})\s*(?:day|week|month)s?\b|\buntil\s+(?:the\s+)?\d{1,2}"
            r"|(?<![\w])(?:ל|עד\s+)(?:שבוע|שבועיימ|חודש|יומיימ|כמה\s+ימימ)(?![\w])", t):
        found.discard(Intent.OPT_OUT)
    # qa19 (q19-27 🔴): «Not the wrong number, just bad timing. Paying Friday.» / «זה לא מספר שגוי» ⇒ היה מספר שגוי
    # **לצמיתות** (הלקוח יורד מהגבייה). שלילה צמודה ⇒ לא מספר שגוי, אם אין סימן אחר.
    if Intent.WRONG_PERSON in found:
        _neg_wn = (r"\b(?:(?:it'?s|this\s+is|that'?s)\s+)?(?:not|isn'?t|is\s+not|ain'?t)\s+(?:the\s+|a\s+)?wrong\s+(?:number|person|guy|email)\b"
                   r"|(?<![\w])(?:זה\s+|זו\s+)?לא\s+(?:ה)?(?:מספר|טלפונ)\s+(?:ה)?(?:שגוי|לא\s+נכונ)(?![\w])")
        if _s(_neg_wn, t) and not _hits(RX[Intent.WRONG_PERSON], re.sub(_c(_neg_wn), " ", t)):
            found.discard(Intent.WRONG_PERSON)
    # «די» / «מספיק» לבד בשורה — רק כשאין בהודעה שום תוכן אחר («תודה\nמספיק», «שלום\n\nדי»); «די\nאני משלמת מחר» ≠
    if Intent.OPT_OUT not in found and "\n" in (text or "") and found <= {Intent.THANKS, Intent.UNKNOWN} and any(
            _fm(r"\W*(?:די|די כבר|מספיק|enough)(?:\W+(?:בבקשה|תודה|please))*\W*", normalize(ln))
            for ln in (text or "").splitlines()):
        found.discard(Intent.THANKS)
        found.discard(Intent.UNKNOWN)
        found.add(Intent.OPT_OUT)
    if Intent.DISPUTE in found and _OWN_DEVICE_BROKEN.search(t) \
            and _s(r"(?<![\w])(?:אשלמ|אעביר|נשלמ|נעביר|אסדר|אשלח)(?![\w])", t) \
            and not _s(r"לא\s+(?:משלמ|אשלמ)|לא הזמנתי|תחזירו|החזר|זיכוי|שתיקנתמ|שהתקנתמ|אחרי הטיפול|אחרי התיקונ", t):
        found.discard(Intent.DISPUTE)   # critic סבב 148
    # critic סבב 144: מילות מילוי סביב פועל ההסרה («יאללה די», «אחי תפסיקו», «די נו», «just stop already») שברו את
    # התבנית «המילה לבדה» ⇒ unknown. בהודעה קצרה: מסירים מילות מילוי ומסווגים שוב (רק הסרה/מחלוקת מצטרפות).
    if not (found & {Intent.OPT_OUT, Intent.DISPUTE, Intent.MINOR}) and len(t.split()) <= 7:
        core = re.sub(r"\s+", " ", _FILLERS.sub(" ", t)).strip(" ,.!?")
        if core and core != t.strip(" ,.!?"):
            found |= set(detect(core)) & {Intent.OPT_OUT, Intent.DISPUTE, Intent.MINOR}   # 147: «בן 15 אחי»
    if Intent.DISPUTE not in found and _hits(_C133_DISPUTE, t) and not _C133_VETO.search(t):
        found.add(Intent.DISPUTE)   # critic סבב 133/134: מחלוקות יומיומיות, עם וטו לשגרתיות
    if _PAY_ON_DELIVERY_726_RX.search(t):
        found.add(Intent.DISPUTE)   # מבקר 726: «אשלם כשהעבודה תסתיים» = טענת אי-השלמה, לא הבטחה עם מועד
        found.discard(Intent.PROMISE)
    t_dg = _deglue(_typofix(t))   # מנהל 262: הדבקת מילים · 263: שגיאות כתיב — רק כוונות מגינות
    if t_dg != t:
        for it in _GLUE_INTENTS:
            if it not in found and _hits(RX[it], t_dg, negatable=it in NEGATABLE):
                found.add(it)
    awaiting = ctx is not None and ctx.state == State.AWAITING_PLAN_REPLY
    if awaiting:
        if _hits(RX[Intent.PLAN_REJECT], t):
            found.add(Intent.PLAN_REJECT)
        elif _hits(RX[Intent.PLAN_ACCEPT], t):
            found.add(Intent.PLAN_ACCEPT)
        elif _hits(RX[Intent.PLAN_ACCEPT], re.sub(r"^\W*(?:תודה(?:\s+רבה)?|thanks|thank\s+you|thx)\W+", "", t, flags=re.I)):
            # מנהל 269 (qa15 q15-29): «תודה מתאים» / «thanks, ok» על הצעה פתוחה ⇒ היה «תודה» וההצעה נשארה פתוחה
            found.add(Intent.PLAN_ACCEPT)
            found.discard(Intent.THANKS)
        # ספרה לבד או "ב-4" ⇒ הצעה נגדית
        # מנהל 269 (qa15 q15-08/30): «טוב אז שישה», «ok six», «ok then 6 payments» ⇒ היה «לא ברור» / אישור ההצעה הקודמת
        if _fm(r"\W*(?:(?:טוב|אוקי|אוקיי|ok|okay|בסדר|סבבה|יאללה)\W+)?(?:אז\s+|then\s+|so\s+)?(?:אפשר |ו?אם |מה עם )?"
               r"(?:ב-?|ל-?)?(\d{1,2}|" + _NUMW + r"|" + _EN_INW + r")\W*\??", t) or \
                _s(r"(?:אפשר|ואם|מה עם|רק|אולי) (?:ב-?|ל-?)?(\d{1,2}|" + _NUMW + r")(?![\d\w])", t):
            found.add(Intent.PLAN_REQUEST)
        # critic סבב 130: «can we do two fifty a month?» (= 250 לחודש) — «two» לפני מילת עשרות אינו מספר תשלומים
        if re.search(r"\b(?:can|could)\s+(?:we|i)\s+(?:do|make\s+it|have\s+it\s+in|go\s+with|split\s+it\s+(?:in|into))\s+"
                     r"(?:\d{1,2}|two|three|four|five|six|eight|ten|twelve)\b"
                     r"(?![\s-]+(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b)|\bwhat\s+about\s+(?:\d{1,2}|two|three|four|five|six)\b"
                     r"|\b(?:\d{1,2}|two|three|four|five|six)\s+(?:payments|installments|months)\s+instead\b", t):
            found.add(Intent.PLAN_REQUEST)
    # מנהל 269 (qa15 q15-24/30): «ok then 6 payments» / «אוקי אז 6 תשלומים» כשהוצעו 3 = הצעה נגדית, לא אישור ההצעה
    # שנשלחה (היה: plan_accept ⇒ הלקוח «אישר» 3 תשלומים). אותו מספר כמו בהצעה ⇒ נשאר אישור.
    if awaiting and ctx.offered_plan and Intent.PLAN_REQUEST in found and (
            Intent.PLAN_ACCEPT in found or (_s(r"(?<![\w])(?:מאשר|מאשרת|מאשרימ|מסכימ|מסכימה|מסכימימ)(?![\w])"
                                               r"|\b(?:i\s+)?(?:accept|agree|confirm)\b", t)
                                            and not _hits(RX[Intent.PLAN_REJECT], t) and not _s(_RETRACT_NEG, t)
                                            and not _s(r"(?<![\w])(?:לא|אל)(?![\w])|\bnot\b|n'?t\b|\bno\b", t))):
        n_req = extract_installments(t)
        if n_req is None:
            mb = _fm(r"\W*(?:(?:טוב|אוקי|אוקיי|ok|okay|בסדר|סבבה|יאללה)\W+)?(?:אז\s+|then\s+|so\s+)?(?:ב-?|ל-?)?(\d{1,2}|"
                     + _NUMW + r"|" + _EN_INW + r")\W*\??", t)
            if mb:
                g = mb.group(1)
                n_req = int(g) if g.isdigit() else (_NUM_WORDS.get(g) or _EN_INST.get(g.lower()))
        if n_req is not None and n_req != len(ctx.offered_plan):
            found.discard(Intent.PLAN_ACCEPT)
        elif n_req == len(ctx.offered_plan) and extract_monthly_amount(t) is None and plan_change(t) is None \
                and not _s(r"(?<![\w])(?:לא|אל)(?![\w])|\bnot\b|n'?t\b|\bno\b", t):
            found.add(Intent.PLAN_ACCEPT)
            found.discard(Intent.PLAN_REQUEST)   # «סבבה מאשרת 3 תשלומים» על הצעה של 3 = אישור (היה: הסדר זהה חדש)
    # מנהל 265: אישור חוזר במצב PLAN_PENDING_OWNER («מאשרת» אחרי שכבר אישרה, או תשובה ל«השיבו מאשר» אחרי
    # שבעל העסק שלח את ההסדר). היה: «לא ברור» ⇒ כרטיס בלי הקשר. רק כשההודעה היא אישור בלבד (בלי כוונה אחרת);
    # «סגור, תודה רבה» נשאר «תודה» (q11-07, תווית עיוורת) — אותה התנהגות: בלי תשובה ובלי כרטיס.
    if ctx is not None and ctx.state == State.PLAN_PENDING_OWNER and ctx.offered_plan \
            and not (found - {Intent.THANKS, Intent.UNKNOWN}) \
            and ("?" in t or not _s(r"(?<![\w])(?:תודה|thanks|thank\s+you|thx|ty)(?![\w])", t)) \
            and not _hits(RX[Intent.PLAN_REJECT], t) and _hits(RX[Intent.PLAN_ACCEPT], t):
        found.add(Intent.PLAN_ACCEPT)
    # מנהל 267: הצעה נגדית במספר תשלומים («אולי 6?», «can we do 6 instead?») — גם אחרי שהלקוח אישר.
    # גוברת על «לא מסתדר / too much» (שאחרת נקראים דחייה/חזרה מההסדר) ועל אישור/«לא ברור».
    if _plan_ctx(ctx) and not (found & _PROTECTIVE) and plan_change(t) is None and (plan_counter(
            t, len(ctx.offered_plan), ctx.state == State.PLAN_PENDING_OWNER) is not None
            or plan_counter_amount(t, _plan_monthly(ctx)) is not None):   # מנהל 268: גם סכום חודשי נגדי
        found.add(Intent.PLAN_REQUEST)
        found -= {Intent.PROMISE, Intent.UNKNOWN, Intent.PLAN_ACCEPT, Intent.THANKS}
        # ב-AWAITING_PLAN_REPLY דחייה+מספר נשארת «דחייה עם הצעה נגדית» (תווית f034, סט קפוא); ההצעה תהיה במספר
        # הנגדי. ב-PLAN_PENDING_OWNER דחייה = «חוזר/ת בו» ⇒ חייבים להסיר, אחרת הבקשה הממשית (6) אובדת.
        if ctx.state == State.PLAN_PENDING_OWNER:
            found.discard(Intent.PLAN_REJECT)
    # מנהל 264: בקשת שינוי בהסדר שבשיחה (מועד/סכום/מספר תשלומים) ⇒ פריסה, לא הבטחה/«לא ברור»/אישור/דחייה
    # מנהל 291 («הבא» פיתוח מ-290): גם כשהשיחה אצל בעל העסק עם הסדר שבתוקף. היה: «אפשר להזיז את התשלום הראשון
    # ל-20?» ⇒ «לא זיהיתי», ו«אפשר שהתשלום השני יהיה בתחילת החודש?» ⇒ הבטחה ⇒ «עד איזה תאריך?» למי שיש לו הסדר.
    if (_plan_ctx(ctx) or (_owner_plan(ctx) and not (found & _PROTECTIVE))) and plan_change(t) is not None:
        found.add(Intent.PLAN_REQUEST)
        found -= {Intent.PROMISE, Intent.UNKNOWN, Intent.PLAN_ACCEPT, Intent.PLAN_REJECT, Intent.THANKS}
    # מנהל 266: חזרה מההסדר. היה: «אני מבטלת את ההסדר» / «חזרתי בי» ⇒ PLAN_REQUEST ⇒ הצעה *חדשה וזהה*
    # («בשמחה. הצעה לפריסה…») שנרשמה כהסדר proposed נוסף; «לא מתאים לי בסוף» ⇒ «לא ברור».
    # ב-AWAITING_PLAN_REPLY ⇒ דחיית ההצעה (המסלול הקיים). ב-PLAN_PENDING_OWNER ⇒ כרטיס עם הקשר, בלי ביטול אוטומטי.
    if _plan_ctx(ctx) and plan_retract(t):
        found.add(Intent.PLAN_REJECT)
        found -= {Intent.PLAN_REQUEST, Intent.PLAN_ACCEPT, Intent.UNKNOWN, Intent.THANKS}
    elif _plan_ctx(ctx) and _s(_RETRACT_NEG, t) and Intent.PLAN_REQUEST in found and plan_change(t) is None \
            and extract_installments(t) is None and extract_monthly_amount(t) is None:
        # «אל תבטלו את ההסדר» — היה: «הסדר» ⇒ PLAN_REQUEST ⇒ הצעה חדשה וזהה. אין כאן בקשה ⇒ כרטיס רגיל.
        found.discard(Intent.PLAN_REQUEST)
        if not found:
            found.add(Intent.UNKNOWN)
    elif ctx is not None and ctx.state == State.PLAN_PENDING_OWNER and ctx.offered_plan \
            and not (found - {Intent.UNKNOWN}) and _hits(RX[Intent.PLAN_REJECT], t) and not _s(_RETRACT_NEG, t) \
            and not _s(r"^\W*לא\s+(?!(?:מתאים|מתאימה|מסתדר|מסתדרת|טוב|מסכים|מסכימה|ממש|זה)(?![\w]))", t):
        # «לא בסמס, רק במייל», «לא שילמתי עדיין», «לא מעביר מחר», «לא תודה» ⇒ לא דחיית ההסדר (נשארים כקודם)
        found.add(Intent.PLAN_REJECT)       # «לא» / «לא מתאים לי» לבד אחרי האישור ⇒ כרטיס עם הקשר
        found.discard(Intent.UNKNOWN)
    # מנהל 251 (qa8): «I'm not Dana», «this isn't Dana», «no Dana here» — שם באותיות לטיניות (שם הלקוח במערכת בעברית).
    # שם פרטי = מילה באות גדולה בטקסט המקורי, לא מילה מרשימת השגרה («I'm not Sure/Home» ≠ טעות במספר).
    _m_name = re.search(r"\b(?:I'?m|I\s+am|Im|i'?m|i\s+am|im|[Tt]his\s+is\s*n'?t|[Tt]his\s+is\s+not|[Ii]t'?s\s+not|[Mm]y\s+name\s+is\s*n'?t"
                        r"|[Mm]y\s+name\s+is\s+not)\s+(?:not\s+)?([A-Z][a-z]{1,15})\b(?!'|\s*-)"
                        r"|\b[Nn]o\s+([A-Z][a-z]{1,15})\s+(?:here|at\s+this\s+number)\b|\b[Tt]here'?s\s+no\s+([A-Z][a-z]{1,15})\b", text or "")
    if _m_name and (_m_name.group(1) or _m_name.group(2) or _m_name.group(3) or "") not in _EN_NOT_NAMES and \
            (_m_name.group(2) or _m_name.group(3) or re.search(r"\bnot\b|n'?t\b", _m_name.group(0))):
        found.add(Intent.WRONG_PERSON)
    # זיהוי לפי שם הלקוח מההקשר: "אין פה דנה" / "אני לא דנה" / "לא מכיר שום דנה"
    fn = normalize(ctx.first_name) if ctx is not None else ""
    _name_stranger = False  # מנהל 649 (XXXXXX): אות-שם מפורש — גובר על «מספר-מסמך ⇒ מחלוקת» (647) למטה
    if fn and len(fn) >= 2 and _s(r"(?:אין (?:פה|כאן|בבית|בטלפון הזה)|לא מכיר\w*|אני לא|זה לא|מי (?:זאת|זה|זו)|אין לי)"
                                  r"\W+(?:\w+\W+){0,2}" + re.escape(fn) + r"(?![\w])", t):
        found.add(Intent.WRONG_PERSON)
        _name_stranger = True
    # גבי מנוע · מנהל 680 🟡: אותו סימן כשהשם הוא איש הקשר שבמסמך (`doc_contacts`) — «מי זה דני? אין פה דני» /
    # «זה לא דני» / «לא מכיר שום דני» ⇒ מספר שגוי (היה who_is_this בלבד, בלי השהיה). **בלי** «מי זה <שם>» — זו שאלת 673.
    _dc_first = {normalize(c).split()[0] for c in (getattr(ctx, "doc_contacts", ()) if ctx is not None else ())
                 if c and normalize(c).split() and len(normalize(c).split()[0]) >= 2} - {fn}
    for _dn in sorted(_dc_first):
        if _s(r"(?:אין (?:פה|כאן|בבית|בטלפון הזה)|לא מכיר\w*|אני לא|זה לא|אין לי)\W+(?:\w+\W+){0,2}"
              + re.escape(_dn) + r"(?![\w])", t) \
                or _s(r"(?<![\w])" + re.escape(_dn) + r"\W+(?:כבר\W+)?לא\W+(?:גר|גרה|גרים|נמצא\w*)\W+(?:פה|כאן|בבית)(?![\w])", t):
            found.add(Intent.WRONG_PERSON)
            _name_stranger = True
            break
    if fn and len(fn) >= 2 and _s(r"(?<![\w])לא\W+" + re.escape(fn) + r"\W+(?:פה|כאן|בבית|גר|גרה)(?![\w])", t):
        found.add(Intent.WRONG_PERSON)
    # גבי מנוע 21.11: «דנה לא גרה פה» / «דנה כבר לא גרה כאן» (השם לפני השלילה)
    if fn and len(fn) >= 2 and _s(r"(?<![\w])" + re.escape(fn) + r"\W+(?:כבר\W+)?לא\W+(?:גר|גרה|גרים|נמצא\w*)\W+(?:פה|כאן|בבית)(?![\w])", t):
        found.add(Intent.WRONG_PERSON)
    # שאלה על תשלום ("מתי שילמתי?") ≠ טענת תשלום
    if Intent.PAID_CLAIM in found and _s(r"^\W*(?:מתי|האם|כמה|למה|איך|מה)\b[^.!]*\?\W*$", t) \
            and not _s(r"(?:כבר )?(?:שילמתי|העברתי|שילמנו|העברנו)[^?]*[.!,]", t):
        found.discard(Intent.PAID_CLAIM)
    # הבטחה בזמן הווה עם תאריך: "תוך שבוע אני מסדר"
    # מנהל 248 (qa6 x6-41): «רק עכשיו ראיתי. איך משלמים?» — הפועל בתוך שאלת «איך/לאן» אינו הבטחה
    _t_noq = re.sub(_c(r"(?:איך|לאן|למי|איפה|כמה|באיזה \w+|באיזו \w+)\s+(?:\w+\s+){0,2}?(?:משלמ|מעביר|מפקיד|מסדר)\w*"), " ", t)
    if ctx is not None and Intent.PROMISE not in found and \
            _hits(_c(_ws("מסדר", "מעביר", "משלמ", "מטפל", "מפקיד", "סוגר")), _t_noq, negatable=True) and \
            (extract_date(t, ctx.today)[0] or _s(r"(?:עכשיו|כרגע|מיד|תיכף|בדקות הקרובות)", t)) and \
            not _s(r"(?:משלמ|מעביר|מפקיד)\w*\s+(?:\w+\s+){0,2}?(?:כל|בכל)\s+(?:חודש|שבוע)", t):
        # מנהל 261: «אני משלמת כל חודש ב-10 את המשכנתא, אין לי כסף לזה עכשיו» = הרגל, לא הבטחה (היה promise משני)
        found.add(Intent.PROMISE)
    # מנהל 260 (q12-17): «אני אסגור את זה ביום שישי בבוקר», «אוכל לשלם לכם ב-11» — פועל הבטחה (לא מוכחש) + מועד במשפט שלו
    if ctx is not None and Intent.PROMISE not in found and _hits(_c(_PROMISE_VERB_HE), t, negatable=True) and \
            _promise_clause_date(t, ctx.today, min_clauses=1) is not None:
        found.add(Intent.PROMISE)
    # מנהל 263 (q14-15/22/24/25): «ב20 אני משלמת», «אנימשלמת», «אשלם בביט ב-19», «אשלם שני הבא»
    t_pp = _promise_prep(t)
    if ctx is not None and Intent.PROMISE not in found and t_pp != t and (
            _hits(RX[Intent.PROMISE], t_pp, negatable=True) or
            (_hits(_c(_PROMISE_VERB_HE), t_pp, negatable=True) and _promise_clause_date(t_pp, ctx.today, min_clauses=1))
            or (_hits(_c(_ws("מעביר", "משלמ")), t_pp, negatable=True) and extract_date(t_pp, ctx.today)[0] is not None
                and not _s(r"(?:משלמ|מעביר)\w*\s+(?:\w+\s+){0,2}?(?:כל|בכל)\s+(?:חודש|שבוע)", t_pp))):
        found.add(Intent.PROMISE)
    # מנהל 263: הודעה ראשונה שהיא רק מועד («חמישי הבא», «ב-15», «אחרי המשכורת, ב-1 לדצמבר») ⇒ הבטחה
    if ctx is not None and not found and ctx.state == State.IDLE and _date_only(t, ctx.today) is not None:
        found.add(Intent.PROMISE)
    if ctx is not None and ctx.state in (State.AWAITING_DATE, State.PROMISED) and not _s(_DENY_PROMISE, t):
        # מנהל 289: «לא אמרתי שאשלם מחר» אחרי הבטחה ⇒ «מחר» נקרא עדכון מועד ⇒ נרשמה שוב הבטחה שהלקוח מכחיש.
        # מנהל 253 (qa9 q9-26): «בשבוע הבא» ⇒ PROMISED, ואז «ביום שלישי ה-17 בנובמבר» (דיוק המועד) ⇒ «לא ברור».
        # במצב PROMISED תאריך לבד = עדכון המועד. מעורפל לבד (חג) במצב AWAITING_DATE ⇒ הבטחה מעורפלת ⇒ שואלים שוב.
        d, _vague = extract_date_ctx(t, ctx)
        # מנהל 262: «שלישי הבא» / «next Tuesday» כשהיום הזה עוד לפנינו השבוע ⇒ מעורפל ⇒ שואלים שוב (לא «לא ברור»)
        if d is not None or (_vague and ctx.state == State.AWAITING_DATE and (
                _s(_HOLIDAY_VAGUE, t) or _s(_NEXT_WD_VAGUE, t) or re.search(_NEXT_WD_VAGUE_EN, t))) or (
                ctx.state == State.AWAITING_DATE and re.search(_HOLIDAY_AFTER_RX_EN, t, re.I)):   # מנהל 481 (מבקר 300 D)
            found.add(Intent.PROMISE)
    if ctx is not None and ctx.state in (State.AWAITING_OWNER, State.PROMISED) and \
            _owner_correction_day(t, ctx) is not None:
        found.add(Intent.PROMISE)   # מנהל 257: «בעצם ב-25» אחרי מועד שהועבר לבעלים = עדכון המועד
    # מנהל 253 (qa9 q9-28/משלים): «אפשר לשלם ב-18 בנובמבר?», «Can I pay next week?» = בקשת דחייה עם מועד, לא «איך משלמים»
    if ctx is not None and (_s(r"(?:אפשר|אוכל|אני יכול\w*|ניתן|מותר)\s+(?:ל)?(?:שלם|לשלם|להעביר|לסדר|לדחות)", t)
                            or re.search(r"\b(?:can|could|may)\s+(?:i|we)\s+(?:pay|transfer|send\s+(?:it|the\s+payment)|settle)\b", t)
                            # מנהל 258 (qa11 q11-17): «I can pay on December 15» (חיווי, לא שאלה) — כמו «אני יכולה לשלם ב-…»
                            or re.search(r"\b(?:i|we)\s+(?:can|could)\s+(?:only\s+)?(?:pay|transfer|settle)\b", t)):
        d, _vague = extract_date(t, ctx.today)
        if (d is not None and d > ctx.today) or (_vague and re.search(r"[a-z]", t)) or _s(_HOLIDAY_VAGUE, t):
            if not _s(r"(?:איך|לאן|למי|איפה|באיזה|באיזו|בכרטיס|באשראי|בביט|בפייבוקס|בהעברה|בצ'?ק|במזומן)", t) and \
                    not re.search(r"\b(?:how|where|by\s+(?:card|credit|bit|paypal|check|cheque|bank|transfer)|with\s+(?:a\s+)?card|online|link)\b", t):
                found.add(Intent.PROMISE)
                found.discard(Intent.HOW_TO_PAY)
    # מנהל 946 (מבקר 768 · IIIIIIIIIIIIIIIIIIII 🟠): «can I pay later?» / «can I pay you later?» ⇒ היו HOW_TO_PAY —
    # הלקוח/ה ביקש/ה זמן וקיבל/ה קישור תשלום, והתזכורות המשיכו. בקשת דחייה בלי מועד = כמו «I'll pay later» /
    # «אשלם אחר כך»: הבטחה בלי תאריך + «עד איזה תאריך בערך?». שאלת אמצעי («later by card», «how…») נשארת קישור.
    if ctx is not None and _pay_later_request_946(t):
        found.add(Intent.PROMISE)
        found.discard(Intent.HOW_TO_PAY)
    # מנהל 242 (self4): «לא מכיר את המספר הזה, זה ממי?» = שאלה על השולח, לא «טעות במספר». בלי שם/«אין פה»/«טעות»
    # ⇒ who_is_this (תשובה עם שם העסק). רצפת ההגנה ב-respond עדיין משהה ומעלה כרטיס, כי wrong_person נתפס גולמית.
    if Intent.WRONG_PERSON in found and Intent.WHO_IS_THIS in found and \
            _s(r"לא (?:מכיר|מכירה|מזהה|מזהים|מכירים) (?:את )?(?:ה)?(?:מספר|שולח|טלפון)", t) and \
            not _s(r"טעות|בטעות|אין (?:פה|כאן)|זה לא אני|לא (?:ה)?לקוח|לא שלי|החלפתי|לא שייך", t) and \
            not (fn and len(fn) >= 2 and _s(re.escape(fn), t)):
        found.discard(Intent.WRONG_PERSON)
    # qa19 (q19-04): «מי זה סטודיו נוגה? לא מכיר» / «מי אתם? לא מכיר אתכם» = לא מזהה את **העסק**, לא «טעות במספר».
    # היה wrong_person לצמיתות (טלפון נמחק, לקוח אמיתי ששכח את שם העסק יורד מהגבייה). «לא מכיר» בלי מושא
    # או עם מושא = העסק ⇒ who_is_this. כלל-צמצום: שם הלקוח/«טעות»/«אין פה»/«לא מכיר את X Y» נשארים מספר שגוי.
    if Intent.WRONG_PERSON in found and Intent.WHO_IS_THIS in found and \
            _s(r"לא (?:מכיר|מכירה|מכירים|מזהה|מזהים)(?:\s+(?:אתכם|אתכן|אותכם|את ה?עסק|את ה?סטודיו|את ה?חברה|את ה?שולח))?\W*$"
               r"|\bi\s+don'?t\s+(?:know|recognize)\s+(?:you|you\s+guys|this\s+(?:business|company|studio|sender))\W*$", t) and \
            not _s(r"טעות|בטעות|אין (?:פה|כאן)|זה לא אני|לא (?:ה)?לקוח|לא שלי|החלפתי|לא שייך|wrong|not\s+(?:me|mine|her|him)", t) and \
            not (fn and len(fn) >= 2 and _s(re.escape(fn), t)):
        found.discard(Intent.WRONG_PERSON)
    # תיקוני התנגשות ידועים
    if Intent.PAID_CLAIM in found and _s(r"(?:איך|לאן|למי) (?:אפשר )?(?:לשלם|להעביר)", t) \
            and not _s(r"שילמתי|העברתי", t):
        found.discard(Intent.PAID_CLAIM)
    if Intent.CANT_PAY in found and _s(r"אין (?:לי|לנו) בעיה", t):
        found.discard(Intent.CANT_PAY)
    # "לא שלי" עם טענה נגד החוב, בלי סימני מספר/כתובת שגויים ⇒ מחלוקת (שומרת את החוב ומסלימה בדחיפות)
    if Intent.WRONG_PERSON in found and Intent.DISPUTE in found and not _s(
            r"מספר|מס'|כתובת|מייל|בטעות|לא מכיר|לא מכירה|אין (?:פה|כאן)|טלפון"
            r"|\b(?:number|phone|wrong\s+person|wrong\s+guy|email|address|don'?t\s+know)\b", t):   # לולאה 18.11: גם באנגלית
        found.discard(Intent.WRONG_PERSON)
    # critic סבב 121: «אני לא מכיר את החוב הזה» = מחלוקת על החוב, לא «לא מכיר את האדם» (היה חסימה לצמיתות)
    if Intent.WRONG_PERSON in found and Intent.DISPUTE in found and \
            _s(r"(?:לא|אינני)\s+(?:מכיר|מכירה|מכירים)\s+(?:את\s+)?(?:ה)?(?:חוב|חיוב|חשבונית|חשבון|סכום)(?![\w])", t) and not (
            _s(r"מספר|מס'|כתובת|מייל|בטעות|טעות|אין (?:פה|כאן)|טלפון|מישהו|מישהי|אחר|אחרת|שם", t)
            or (fn and len(fn) >= 2 and _s(r"(?<![\w])" + re.escape(fn) + r"(?![\w])", t))):
        found.discard(Intent.WRONG_PERSON)
    # ספק/שאלה על תשלום ("לא זוכר אם שילמתי", "האם התשלום התקבל?") ≠ טענת תשלום
    if Intent.PAID_CLAIM in found and (
            _s(r"(?:לא זוכר\w*|לא בטוח\w*|לבדוק|לברר|לוודא) (?:אם|האם|ש)", t)
            or _s(r"(?<![\w])(?:אם|האם) (?:כבר )?(?:שילמ|העבר|התשלום|הכסף)", t)
            or _DOUBT_PAID_HE_767.search(t)) \
            and not _s(r"(?:^|[.!,\n] *)(?:כבר )?(?:שילמתי|שילמנו|העברתי|העברנו)(?![^.!?\n]*\?)", t):
        found.discard(Intent.PAID_CLAIM)
    # מנהל 249 (qa7 x7-42/45): «I haven't paid yet» / «not sure if I paid» ≠ טענת תשלום (אחרת: «תודה שעדכנתם» + השהיה)
    if Intent.PAID_CLAIM in found:
        t_en = re.sub(r"\b(?:have\s*n'?t|have\s+not|has\s*n'?t|has\s+not|had\s*n'?t|did\s*n'?t|did\s+not|not|never|"
                      r"if\s+(?:i|we)(?:'ve|\s+have|\s+already)?|whether\s+(?:i|we)(?:'ve|\s+have|\s+already)?|"
                      r"did\s+(?:i|we)|have\s+(?:i|we))\s+(?:yet\s+|already\s+|actually\s+)?(?:been\s+)?(?:paid|payed|transferred|wired|sent|deposited)\b(?:\s+(?:it|the\s+(?:money|payment|funds)))?(?:\s+yet)?", " ", t)
        t_en = _DOUBT_PAID_EN_767.sub(" ", t_en)
        if t_en != t and not _hits(RX[Intent.PAID_CLAIM], t_en):
            found.discard(Intent.PAID_CLAIM)
    if not found and "?" in t and _s(r"(?:ה)?(?:קישור|לינק)", t):
        found.add(Intent.HOW_TO_PAY)          # שאלה על הקישור לתשלום
    if not found and "?" not in t and _s(r"(?<![\w])(?:תודה|thanks)", t):
        found.add(Intent.THANKS)              # שבח + תודה בלי בקשה
    # "התשלום/ההעברה לא בוצע/ה" = תקלה בתשלום: לא טענה נגד החוב (critic סבב 80 🟡) וגם לא "שילמתי" ⇒ how_to_pay
    _failed_pay = r"(?:ה)?(?:תשלום|העברה|הפקדה|ביט|פייבוקס)\W+(?:\w+\W+){0,2}לא (?:בוצע|בוצעה|עבר|עברה|הצליח|הצליחה|נקלט|נקלטה)"
    # critic סבב 81: טענת תשלום מפורשת (גם כשאחריה «לא עבר») ⇒ נשאר paid_claim — אחרת ממשיכים לתזכר ושולחים קישור
    # למי שהכסף ירד לו (חשש לתשלום כפול). רק תקלה בלי טענה ⇒ how_to_pay
    _claims_paid = (r"(?<![\w])(?:כבר )?(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי|חויבתי|חויבנו)(?![\w])"
                    r"|ירד (?:לי |לנו )?(?:ה?כסף |הסכום )?מ?ה?(?:חשבון|כרטיס|אשראי)|(?:הכסף|הסכום) ירד")
    if Intent.PAID_CLAIM in found and _s(_failed_pay, t) and not _s(_claims_paid, t):
        found.discard(Intent.PAID_CLAIM)
        found.add(Intent.HOW_TO_PAY)
    if Intent.DISPUTE in found and _s(r"(?:ה)?(?:תשלום|העברה|הפקדה|ביט|פייבוקס)\W+(?:\w+\W+){0,2}לא (?:בוצע|בוצעה|עבר|עברה|הצליח|הצליחה|נקלט|נקלטה)", t) \
            and not _s(_KEEPS_DISPUTE, t):
        found.discard(Intent.DISPUTE)
        found.add(Intent.HOW_TO_PAY)
    # לולאה 18.11 (המשך לסבב 136): «אני לא עובדת» = מובטלת, לא «המוצר לא עובד». «הילד חולה מאוד ואני לא עובדת,
    # אין כסף» ⇒ היה מחלוקת ⇒ תשובה «נברר את העניין» וכרטיס «חולק/ת על החוב» להורה במצוקה. גוף ראשון/בן-זוג ⇒ אין עבודה.
    _jobless = (r"(?<![\w])(?:ו)?(?:אני|אנחנו|בעלי|אשתי|בעלה|אישתי|בן הזוג שלי|בת הזוג שלי)\s+(?:כבר\s+|עדיין\s+|כרגע\s+|"
                r"לא\s+)?(?:לא\s+)?(?:עובד|עובדת|עובדים)(?![\w])(?!\s+(?:פה|כאן|במשרד|בחברה))")
    if Intent.DISPUTE in found and _s(_jobless, t) and not _hits(RX[Intent.DISPUTE], re.sub(_c(_jobless), " ", t)):
        found.discard(Intent.DISPUTE)
        found.add(Intent.CANT_PAY)
    # "הלינק לא עובד" = בעיה טכנית בקישור, לא מחלוקת על החוב
    if Intent.DISPUTE in found and _s(r"(?:קישור|לינק)\W+(?:\w+\W+){0,2}(?:לא )(?:עובד|נפתח|נטען)", t) \
            and not _s(_KEEPS_DISPUTE + r"|לא אשלם", t):  # critic סבב 79
        found.discard(Intent.DISPUTE)
        found.add(Intent.HOW_TO_PAY)
    # מנהל 647 (מבקר 416/417 · PPPPPP 🟠): «זה לא המספר של החשבונית» / «המספר הזה לא שייך לחשבונית/להזמנה» — ערעור על
    # **מספר המסמך**, לא על הטלפון. היה wrong_person ⇒ phone=NULL + opted_out + «סליחה על ההטרדה!» ללקוחה אמיתית
    # (ומחלוקת נבלעה). עכשיו: מחלוקת (החוב נשמר, דחוף לבעל העסק, הטלפון לא נמחק) — אלא אם נשאר אות מספר-שגוי אחר.
    # מנהל 649 (מבקר 420 · XXXXXX 🟠): אבל «…, אני לא דנה» / «לא שייך לחשבון **של דנה**» — הכותב/ת מכריז/ה שאינו/ה הלקוחה
    # ⇒ זר על הקו, לא מחלוקת (אחרת הטלפון נשמר, הלקוחה במחלוקת שלא העלתה, וטיוטה לזר «תודה שעדכנתם דנה»).
    # מנהל 651 (מבקר 421 · ZZZZZZ 🟠): רק בצורת «המספר (הזה) לא **שייך** ל<מסמך> של דנה» — הטלפון לא שלה. «זה לא המספר של
    # החשבונית של דנה» = ערעור על מספר **המסמך** של דנה (אולי מפיה) ⇒ מחלוקת נשמרת, הטלפון לא נמחק.
    _doc_of_name = bool(fn and len(fn) >= 2 and _s(r"(?:מספר|טלפונ|נייד)(?:\s+ה?זה)?\s+(?:כבר\s+)?(?:לא|אינו)\s+שייכ\s+ל" +
                                                   _DOC_NOUNS + r"\W+(?:\w+\W+){0,1}של\W+" + re.escape(fn) + r"(?![\w])", t))
    # מנהל 651 (מבקר 421 · AAAAAAA 🟡): «החשבונית של דנה לא שלי, אני אחותה» — שלילת בעלות + הצהרת קרבה ללקוחה ⇒ בעלת הקו
    # אינה הלקוחה (מספר שגוי: השהיה, בלי סכום), לא unknown/מחלוקת. בלי שלילה («אני אחותה, היא תשלם») ⇒ ללא שינוי.
    # מבקר 422 · BBBBBBB 🟡 (גבי מנוע): «החשבונית של דנה, לא שלי — היא בחו״ל» — שלילת בעלות + ייחוס מפורש **לשם הלקוחה**
    # («של דנה») = הכותב/ת אינו/ה דנה ⇒ מספר שגוי גם בלי הצהרת קרבה. הלקוחה לא מדברת על עצמה בגוף שלישי.
    _denies = _s(r"(?<![\w])(?:לא\s+(?:שלי|שלנו|שייכ\w*\s+לי)|\bnot\s+mine\b)", t)
    # מנהל 655 (מבקר 424 · IIIIIII 🟠): «הסכום בחשבונית של דנה, לא שלי, אלא של החברה שלי — אני דנה» — הכותבת **מזדהה**
    # כלקוחה ומערערת על החיוב ⇒ מחלוקת (כמו 649), לא מספר שגוי (phone=NULL + opted_out מחקו את הערוץ שלה).
    # «אני/זאת/כאן/מדברת <שם>» צמוד לשם; «אני לא דנה» / «אני אחותה של דנה» לא נתפסים כאן.
    _self_id = bool(fn and len(fn) >= 2 and _s(r"(?<![\w])(?:אני|זאת|זו|כאן|מדברת|מדבר)\s+(?:ה)?" + re.escape(fn) +
                                               r"(?![\w])", t))
    if _denies and fn and len(fn) >= 2 and not _self_id and _s(r"(?<![\w])של\W+" + re.escape(fn) + r"(?![\w])", t):
        found -= {Intent.UNKNOWN, Intent.DISPUTE}
        found.add(Intent.WRONG_PERSON)
    if _denies and _self_id and not _name_stranger:
        found -= {Intent.UNKNOWN, Intent.WRONG_PERSON}
        found.add(Intent.DISPUTE)
    if _denies and \
            _s(r"(?<![\w])אני\s+(?:ה)?(?:אחות|אח|בת|בנ|בעל|אשת|גיס|גיסת|דוד|דודת|שכנ|שכנת|נכד|נכדת|אחיינ|אחיינית|כלת|חתנ)"
               r"(?:ה|ו)(?![\w])|(?<![\w])אני\s+(?:ה)?(?:אחות|אח|בת|בנ|בעל|אשה|אישה|אמא|אבא|גיס|גיסה|דוד|דודה|שכנ|שכנה|חבר|חברה"
               r"|נכד|נכדה|סבתא|סבא)\s+של(?:ה|ו)(?![\w])|\bi\s*'?a?m\s+(?:her|his|their)\s+" + _KIN_EN + r"\b", t):
        found -= {Intent.UNKNOWN, Intent.DISPUTE}
        found.add(Intent.WRONG_PERSON)
    if Intent.WRONG_PERSON in found and _s(_DOC_NUMBER_CLAIM, t) and not _name_stranger and not _doc_of_name and \
            not _hits(RX[Intent.WRONG_PERSON], re.sub(_c(_DOC_NUMBER_CLAIM), " ", t)):
        found.discard(Intent.WRONG_PERSON)
        found.add(Intent.DISPUTE)
    # מנהל 645 (מבקר 417 · RRRRRR): «זה הטלפון של הסבתא, היא נפטרה» — פטירת בעל/ת הקו גוברת על מספר-שגוי (כמו קטין):
    # אחרת phone=NULL + opted_out בלי סימון פטירה (ר-6 — עזבון), ו«סליחה על ההטרדה!» נשלח למשפחה אבלה.
    # מנהל 646 (מבקר 418 · SSSSSS): גם לשונות-אבל (ז״ל/המנוח/«כבר לא איתנו»/late) — ולא רק מול wrong_person: גם unknown
    # («זה הטלפון של המנוח»), הבטחה בלבד ו-cant_pay בלי תיוג. (_deceased_holder — אותו ביטוי בדיוק לתיוג deceased למטה.)
    # כמו «הוא נפטר לפני שנה, אני הבן ואני אשלם» (645) — גם «אמא שלי ע״ה, אני אשלם בשבילה» ⇒ deceased לבעל העסק.
    if _deceased_holder(t) and not _s(r"(?:הוא|היא) (?:עדיין )?(?:בחיים|חי|חיה)(?![\w])|\b(?:is|she's|he's)\s+(?:still\s+)?alive\b", t):
        found -= {Intent.WRONG_PERSON, Intent.UNKNOWN}
        found.add(Intent.CANT_PAY)
    # מנהל 646 (מבקר 418 · TTTTTT): «זה הטלפון של אמא, היא במצוקה/מאושפזת» — בעלת הקו במצב רגיש ⇒ השהיה רגישה, לא הסרה
    elif Intent.WRONG_PERSON in found and _s(_HOLDER_UNWELL, t):
        found.discard(Intent.WRONG_PERSON)
        found.add(Intent.CANT_PAY)
    # מנהל 646 (מבקר 418 · UUUUUU): «היא נפטרה מהחוב הזה מזמן» = טענת תשלום (נפטרה מהחוב), לא פטירה ולא מספר שגוי
    if _s(_RID_OF_DEBT, t) and not found & {Intent.DISPUTE, Intent.CANT_PAY}:
        found.discard(Intent.WRONG_PERSON)
        found.discard(Intent.UNKNOWN)
        found.add(Intent.PAID_CLAIM)
    # "זה לא אני ש… אבל אשלם" ⇒ מכיר בחוב: לא מספר שגוי (אחרת מסירים ומוחקים טלפון למשלם)
    if Intent.WRONG_PERSON in found and _s(_ws("אשלם", "נשלם", "אעביר", "נעביר", "אסדר", "נסדר", "אסדיר"), t) \
            and not _s(r"מספר|טלפון|בטעות|לא מכיר|רק אם|תוכיח|הוכח|לא אשלם", t):  # critic סבב 79: התניה ≠ הכרה
        found.discard(Intent.WRONG_PERSON)
    # עו"ד שממליץ לשלם / "דיברתי עם עו"ד" + כוונת תשלום, בלי מילות הליך ⇒ לא איום
    if Intent.LEGAL in found and (_pay_means_beyond_balance(t, found) or Intent.PROMISE in found or _s(
            r"(?:אמר|אמרה|אמרו|המליץ|המליצה)\w* (?:לי )?(?:ש)?(?:כדאי )?(?:לי )?(?:פשוט )?לשלם", t)
            # מנהל 261 (q13-05): «עורך הדין שלי אמר שזה בסדר לשלם בתשלומים, אפשר לחלק ל-4?» = בקשת פריסה
            or _s(r"(?:אמר|אמרה|אמרו|המליצ|המליצה)\w* (?:לי )?ש(?:זה |זאת )?(?:בסדר|אפשר|מותר|כדאי|הגיוני) (?:לי )?(?:ל)?(?:שלמ|לשלמ|לפרוס|לחלק)", t)) \
            and not _s(_KEEPS_LEGAL, t) and not _s(_LEGAL_REPRESENTED_582, t) \
            and not (lawyer_declared(t) and not lawyer_says_pay(t)):
        # critic סבב 79: ייצוג ⇒ נשאר legal (לא פונים ישירות למיוצג). מבקר 600 · WWWWWWWWWWWWW: הצהרת ייצוג
        # («יש לי עו״ד» / «my lawyer» / «מיוצג») בלי עצה-לשלם ⇒ LEGAL נשאר, יהיה ניסוח השאלה אשר יהיה (fail-safe)
        found.discard(Intent.LEGAL)
    # QA סט 33 · n2 (Grok 16.12): «תפסיקו לשלוח לי את הסכום הלא נכון, זה 800 ולא 850» — מושא ה«תפסיקו» הוא **הסכום
    # השגוי**, לא ההודעות ⇒ מחלוקת על סכום, לא הסרה לצמיתות. רק כשאין בהודעה סירוב אחר להודעות עצמן.
    if Intent.PAID_CLAIM in found and _s(_PAID_Q_BARE, t):   # PPPPPPPPPPPPPPP: «שילמתי?» = «האם שילמתי?»
        found.discard(Intent.PAID_CLAIM)
        if not found:
            found.add(Intent.UNKNOWN)
    if Intent.OPT_OUT in found and name_correction_33c(t):   # QA 33c · n10: תיקון שם, לא הסרה
        found.discard(Intent.OPT_OUT)
        if not found:
            found.add(Intent.UNKNOWN)
    if Intent.OPT_OUT in found and contact_redirect_33(t):   # QA 33 · n3/n4: הפניה ⇒ לא הסרה (טופל בהשהיה למטה)
        found.discard(Intent.OPT_OUT)
        if not found:
            found.add(Intent.UNKNOWN)
    if Intent.OPT_OUT in found and _s(_STOP_WRONG_OBJECT, t):
        t3 = _c(_STOP_WRONG_OBJECT).sub(" ", t)
        if not _hits(RX[Intent.OPT_OUT], t3):
            found.discard(Intent.OPT_OUT)
            found.add(Intent.DISPUTE)
    # critic סבב 79: «don't remove me / no need to remove» ⇒ לא הסרה (כמו «לא צריך להסיר» בעברית) — רק אם אין הסרה אחרת
    if Intent.OPT_OUT in found:
        t2 = re.sub(r"\b(?:please )?(?:don'?t|do not|no need to|you don'?t need to)\s+(?:remove|unsubscribe|take)\b[^.!?,]*",
                    " ", t, flags=re.I)
        if t2 != t and not _hits(RX[Intent.OPT_OUT], t2):
            found.discard(Intent.OPT_OUT)
    # מנהל 837 (מבקר 624 · UUUUUUUUUUUUUU 🟠): «unsubscribe» / «STOP» בשלילה בגוף ראשון או בשאלה על ההוראה עצמה —
    # «I don't want to unsubscribe, how do I pay?», «I'm not unsubscribing», «what happens if I reply STOP?»,
    # «why does it say reply STOP?» — הוציאו את הלקוח לצמיתות. מוחקים רק את הפסוקית השלולה / השאלה (עד פיסוק);
    # אם נשארה בקשת הסרה אחרת («…, but stop texting me») — ההסרה נשארת.
    if Intent.OPT_OUT in found:
        t4 = _NEGATED_UNSUB_837.sub(" ", t)
        if t4 != t and not _optout_left_838(t4):
            found.discard(Intent.OPT_OUT)
    # מנהל 838 (המשך 837, «נשאר פתוח» א׳–ג׳): אותה שלילה בלי נושא בתחילת פסוקית («don't want to unsubscribe, how do I
    # pay?», «not looking to unsubscribe»), במודאל («I won't / would never / I'd rather not unsubscribe», «I have no
    # intention of unsubscribing»), «who said anything about unsubscribing?», ושאלה על המילה עצמה — «what is STOP?»,
    # «מה קורה אם אני עונה STOP?», «למה כתוב להשיב STOP?», «מה זה STOP?». אותו כלל: רק הפסוקית נמחקת; בקשת הסרה
    # אחרת באותה הודעה נשארת. «no unsubscribe please» / «I don't not want…» / «you said I can't unsubscribe» —
    # דו-משמעיים ⇒ נשארים הסרה במכוון (הכיוון הבטוח).
    if Intent.OPT_OUT in found:
        t5 = _STOP_QUESTION_HE_838.sub(" ", _NEGATED_UNSUB_838.sub(" ", t))
        if t5 != t and not _optout_left_838(t5):
            found.discard(Intent.OPT_OUT)
    # מנהל 261 (q13-13 🔴): «הבן שלי לומד אצלכם, הוא בן 12 — אני משלמת ב-20» = הורה שכותב על ילד, לא קטין שענה.
    # גיל ילד + הכותב/ת מתחייב/ת בגוף ראשון, בלי סימן שהילד קיבל/ענה/ישלם ⇒ לא קטין. «הטלפון של הבן שלי, הוא בן 12» ⇒ נשאר.
    if Intent.MINOR in found and _s(r"(?:הבנ|הבת|הילד|הילדה|הנכד|הנכדה|בני|בתי)(?: שלי)?(?![\w])", t) \
            and not _s(r"טלפונ|פלאפונ|נייד|מכשיר|מספר|הודעה|הודעות|מסרונ|סמס|קיבל|קיבלה|ענה|ענתה|כתב|כתבה|ראה|ראתה"
                       r"|אני (?:רק |עדיינ |בסכ הכל )?(?:בנ|בת|קטינ|קטינה|ילד|ילדה|נער|נערה|בכיתה|תלמיד)", t) \
            and not _s(r"ישלמ|תשלמ|יעביר|תעביר|יסדר|תסדר", t) and not re.search(r"\b(?:i'?m|i\s+am)\b", t) \
            and (_s(r"(?<![\w])(?:אני |אנחנו )?(?:אשלמ|נשלמ|אעביר|נעביר|אסדר|נסדר|משלמת|משלמ|משלמימ|מעבירה|מעביר)(?![\w])", t)
                 # critic סבב 135: «הבת שלי בכיתה ח, מתי השיעור הבא?» — הורה ששואל על החוג (קטין לא כותב «הבת שלי»).
                 # «הבן שלי בכיתה ג» לבד נשאר קטין (הכרעת מנהל 261); מייל/«שלו/שלה» = הכתובת של הילד ⇒ נשאר.
                 or (_s(r"(?:הבנ|הבת|הילד|הילדה|הנכד|הנכדה) שלי(?![\w])|(?<![\w])(?:בני|בתי)(?![\w])", t)
                     and ("?" in t or _s(r"(?<![\w])(?:ה)?(?:שיעור|חוג|קבוצה|מורה|מתי|איפה|להעביר|לרשומ|הרשמה|לבטל)", t))
                     and not _s(r"(?<![\w])(?:מייל|אימייל|דוא\"?ל|שלו|שלה)(?![\w])", t))):
        found.discard(Intent.MINOR)
    # מבקר סבב 215ב: «I'm 16 days late» / «I'm 15 minutes away» / «I'm 12 weeks pregnant» ⇒ היה קטין (השהיה קשה + כרטיס
    # «קטין»). «I'm <מספר> <יחידת זמן/מידה>» ≠ גיל. רק כשזה הסימן היחיד — «I'm 16», «I'm 15 years old», «I'm 14, this is
    # my mom's phone», «im in 8th grade» נשארים קטין.
    _unit = (r"\b(?:i'?m|i\s+am|im)\s+(?:only\s+|like\s+|about\s+)?\d{1,2}\s*"
             r"(?:days?|hours?|hrs?|minutes?|mins?|seconds?|secs?|weeks?|wks?|months?|mos?|percent|%|miles?|km|kilometers?"
             r"|payments?|installments?|dollars?|bucks|shekels?|nis)\b")
    if Intent.MINOR in found and re.search(_unit, t) and \
            not _hits(RX[Intent.MINOR], re.sub(_unit, " ", t)):
        found.discard(Intent.MINOR)
    # "הנכד בן 16 ישלם בשבילי" — הקטין משלם עבור המבוגר, לא עונה במקומו (qa3) ⇒ לא קטין
    if Intent.MINOR in found and _s(r"(?:ישלם|תשלם|יעביר|תעביר|יסדר|תסדר)\w*\s+(?:\w+\s+){0,2}(?:בשבילי|עבורי|במקומי|לכם)", t) \
            and not _s(r"ענה|ענתה|קיבל|קיבלה|ראה|ראתה|הטלפון של|המספר של|המכשיר של|אל תכתבו|תפסיקו|אני (?:בן|בת|קטין)", t):
        found.discard(Intent.MINOR)
    # סבב 10: "אל תשלחו מיילים, רק הודעה לנייד" = העדפת ערוץ, לא הסרה — אם אין מילת-תמידיות ויש ערוץ חלופי מבוקש.
    # (עם "יותר/שוב/אף פעם/שום" ⇒ נשאר הסרה, לפי critic סבב 89: הסרה מכובדת + כרטיס.)
    if Intent.OPT_OUT in found and _s(r"(?:^|\W)רק\s+(?:ב|ל|דרך\s+)?(?:מייל|אימייל|סמס|SMS|מסרונ|הודעה|נייד|טלפון|הודעת טקסט)", t) \
            and not _s(r"יותר|שוב|אף פעם|בכלל|לעולם|שום|מהרשימה|תסירו|הסירו|להסיר|הסר(?![\w])|stop"
                       r"|סטופ|עצור|עצרו|תעצרו", t):  # critic סבב 91: מילת הסרה מפורשת ⇒ נשאר הסרה
        found.discard(Intent.OPT_OUT)
    # "טעות בשם/בכתובת… אבל לא נורא/זה בסדר, אשלם" ⇒ לא מחלוקת (self4)
    # מבקר 443 YYYYYYY: תיקון פרט אישי בלי אזכור של החוב ⇒ לא מחלוקת (ראו _DETAIL_FIX; נתיב תיקון פרטים ב-respond)
    if Intent.DISPUTE in found and _detail_fix_only(t, ctx):
        found.discard(Intent.DISPUTE)
    if Intent.DISPUTE in found and _s(r"טעות (?:קטנה )?ב(?:שם|כתובת|איות|תאריך)", t) \
            and _s(r"(?:אבל|אך)\s+(?:זה |לא )?(?:בסדר|נורא|משנה|חשוב)|אשלם|אעביר|נשלם", t) and not _s(_KEEPS_DISPUTE, t):
        found.discard(Intent.DISPUTE)
    # מנהל 299 (qa18 q18-27 🔴): «stop the reminders for a week, I'll pay on the 16th» ⇒ היה הסרה (קבועה!) ראשית — לקוח
    # שמבטיח תשלום עם מועד ומבקש *הפסקה זמנית* הוסר לצמיתות. עצירה תחומה בזמן («for a week», «until the 16th», «for now»,
    # «עד ה-16», «לשבוע») + הבטחה, בלי מילת תמידיות ⇒ הבטחה (ההבטחה ממילא משהה את התזכורות עד המועד). בלי הבטחה ⇒ כמו קודם.
    if Intent.OPT_OUT in found and Intent.PROMISE in found \
            and _s(r"\b(?:stop|pause|hold)\w*\s+(?:\w+\s+){0,3}?(?:for\s+(?:a|one|1|two|2|a\s+couple\s+(?:of\s+)?)?\s*(?:days?|weeks?|while|now)"
                   r"|until|till|til)\b|(?:תפסיקו|תעצרו|עצרו|הפסיקו|תפסיק)\s+(?:\w+\s+){0,3}?(?:ל(?:שבוע|שבועיימ|כמה ימימ|יומיימ)|עד|בינתיימ)"
                   r"(?![\w])", t) \
            and not _s(r"\b(?:ever|forever|permanent\w*|unsubscribe|remove|delete|anymore|any\s+more|never|for\s+good)\b"
                       r"|יותר|שוב|אף פעמ|בכלל|לעולמ|מהרשימה|להסיר|תסירו|הסירו|הסר(?![\w])|תמחקו", t):
        found.discard(Intent.OPT_OUT)
    # "stop calling me sir/madam" = כינוי, לא בקשת הפסקת פנייה (self4)
    if Intent.OPT_OUT in found and _s(r"\bstop calling me (?:sir|madam|ma'?am|mr|mrs|ms|bro|dude|that|names|by)\b", t):
        found.discard(Intent.OPT_OUT)
    # בקשת קבלה / "send me the invoice again" ⇒ copy_request (הענף מבדיל קבלה מהעתק חשבונית)
    if not (found - {Intent.UNKNOWN, Intent.THANKS}) and (_s(_RECEIPT, t) or _s(r"\b(?:re)?send\b.{0,20}\binvoice\b", t)):
        found.discard(Intent.UNKNOWN)
        found.add(Intent.COPY_REQUEST)
    # מנהל 877 (שארית 876 (ו) 🟠): «ביקשתי שלא תשלחו לי חשבונית נוספת», «אל תשלחו חשבונית», «אל תשלחו לי פירוט»,
    # «don't send me the invoice again» ⇒ היה «בקשת העתק» עם מענה «בטח. נשלח לכם שוב את החשבונית» — הפוך מהבקשה.
    # פועל-שליחה בשלילה + מסמך ⇒ זו לא בקשת העתק (נשאר «לא ברור» + כרטיס לבעל העסק; אם יש כוונה אחרת — היא קובעת).
    # לא נוגע: תנאי / הצעה («אם לא תשלחו…», «למה שלא תשלחו…?», «why don't you send…») = דרישה לשלוח; בקשה חיובית
    # שנשארת אחרי הסרת הפסוקית השלילית («אל תשלחו במייל, שלחו בוואטסאפ»; «לא קיבלתי חשבונית, תשלחו»).
    if Intent.COPY_REQUEST in found:
        m877 = _s(_NEG_SEND_DOC_877, t)
        if m877 and not _s(_NEG_SEND_COND_877, t[:m877.start()]) \
                and channel_pref_605(t, ctx.channel if ctx else "sms") is None \
                and not _s(r"(?<![\w])(?:ב|ל)?(?:מייל|אימייל|דוא\"ל|וואטסאפ|ווטסאפ|סמס|הודעה)(?![\w])|\b(?:e-?mail|whatsapp|sms|text)\b", t) \
                and not RX[Intent.COPY_REQUEST].search(t[:m877.start()] + " · " + t[m877.end():]):
            found.discard(Intent.COPY_REQUEST)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 880 (שארית 878 (א) 🟠): «תשלחו (לי) שוב את הקישור», «תשלחו לי את הקישור», «איבדתי את הקישור», «please resend
    # the link» ⇒ היו «לא ברור» בלי מענה — לקוח שמבקש את קישור התשלום לא קיבל אותו (רק «תשלחו (לי) קישור» בלי «את / שוב»
    # זוהה). רק כשאין שום כוונה אחרת בהודעה; שלילה («אל תשלחו שוב את הקישור»), נמען אחר («…לבעלי») וערוץ («…במייל»)
    # נשארים כמו קודם. תנאי («אם לא תשלחו את הקישור לא אוכל לשלם») = דרישה לקישור.
    if not (found - {Intent.UNKNOWN, Intent.THANKS}) and _link_request_880(t) \
            and channel_pref_605(t, ctx.channel if ctx else "sms") is None:
        found.discard(Intent.UNKNOWN)
        found.add(Intent.HOW_TO_PAY)
    # מנהל 882 (מבקר 663 · HHHHHHHHHHHHHHHH 🟠): «don't send me the link again», «do not send me the link again»,
    # «don't send me the payment link» ⇒ היו HOW_TO_PAY + קישור התשלום במענה — הלקוח ביקש במפורש לא לשלוח וקיבל.
    # (880 נעל רק את הצורה בלי «me»; כאן הכלל הישן של 251 — «send me the link» — תפס בלי לבדוק שלילה.)
    # פועל-שליחה בשלילה צמודה + «me / us» + קישור / פרטי תשלום ⇒ לא בקשת קישור («לא ברור» + כרטיס לבעל העסק; אם יש
    # כוונה אחרת — היא קובעת). לא נוגע: תנאי / הצעה («if you don't send me the link…», «why don't you send me the
    # link») = דרישה לקישור; העדפת ערוץ (605); בקשה חיובית שנשארת אחרי הסרת הפסוקית השלילית.
    if Intent.HOW_TO_PAY in found:
        m882 = _NEG_SEND_ME_LINK_882.search(t)
        if m882 and not _LINK_EN_COND_882.search(t[:m882.start()]) \
                and channel_pref_605(t, ctx.channel if ctx else "sms") is None \
                and not RX[Intent.HOW_TO_PAY].search(t[:m882.start()] + " · " + t[m882.end():]) \
                and not _link_request_880(t[:m882.start()] + " · " + t[m882.end():]):
            found.discard(Intent.HOW_TO_PAY)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 884 (מבקר 665 · JJJJJJJJJJJJJJJJ 🟠): «if you don't send me the link I can't pay», «unless you send me the link
    # I can't pay», «I can't pay without the link», «אני לא יכול לשלם בלי הקישור» ⇒ היו CANT_PAY + הצעת פריסה + «סיפר/ה
    # על קושי» לבעל העסק, בלי קישור. ה«לא יכול לשלם» כאן מותנה בקישור — הלקוח מבקש אותו, הוא לא בקושי (בעברית «לא אוכל
    # לשלם» כבר קיבל קישור ב-880). רק כשאי-היכולת צמודה לתנאי על הקישור באותו משפט, ואין אמירת קושי אחרת בשאר ההודעה
    # («…, and I have no money» ⇒ נשאר קושי). כוונות אחרות (שילמתי, הבטחה, מחלוקת) נשארות וקובעות כרגיל.
    # גם כשהניסוח לא זוהה כקושי כלל («אי אפשר לשלם בלי הקישור» — היה «לא ברור» בלי מענה) ⇒ קישור.
    if Intent.CANT_PAY in found or not (found - {Intent.UNKNOWN, Intent.THANKS}):
        m884 = _CANT_PAY_NEEDS_LINK_884.search(t)
        if m884 and channel_pref_605(t, ctx.channel if ctx else "sms") is None \
                and not RX[Intent.CANT_PAY].search(t[:m884.start()] + " · " + t[m884.end():]):
            found.discard(Intent.CANT_PAY)
            found.discard(Intent.UNKNOWN)
            found.add(Intent.HOW_TO_PAY)
    # שאלה על עו"ד ("אתם עובדים עם עו"ד?") ≠ איום
    if Intent.LEGAL in found and "?" in t and _s(r"(?:אתם|יש לכם|האם)\W+(?:\w+\W+){0,3}(?:עו\"ד|עורכ\w* ה?דין)", t) \
            and not _s(_KEEPS_LEGAL, t):  # critic סבב 80
        found.discard(Intent.LEGAL)
    # מנהל 269 (qa15 q15-19 🔴): «החוג של עורכי הדין הצעירים היה מהמם… אפשר ב-3 תשלומים?» = שם החוג, לא איום ⇒ היה legal
    # דחוף, בלי הצעת פריסה. מוחקים את שם החוג ובודקים שוב; כל אזכור אחר / מילת הליך ⇒ נשאר legal.
    if Intent.LEGAL in found:
        t2 = _strip_class_names(t)
        if t2 != t and not _hits(RX[Intent.LEGAL], t2) and not _s(_KEEPS_LEGAL, t2):
            found.discard(Intent.LEGAL)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 274 (qa16 q16-06 🔴): «שיעור על חובות ונכסים היה מעניין. אשלם ביום רביעי» ⇒ «חובות» = נושא השיעור,
    # לא «אין לי כסף» ⇒ היה cant_pay + הצעת פריסה למי שהבטיח תאריך. מוחקים את שם החוג/נושאו ובודקים שוב.
    if Intent.CANT_PAY in found:
        t2 = _strip_class_names(t)
        if t2 != t and not _hits(RX[Intent.CANT_PAY], t2):
            found.discard(Intent.CANT_PAY)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 498 («הבא» מ-485…497): «I can't pay until Monday» / «לא יכולה לשלם עד יום שני» / «can't pay before the 15th»
    # = דחייה למועד (מתי כן), לא קושי ⇒ היה cant_pay + הצעת פריסה בלי מועד, ו«I won't be able to pay until Monday»
    # בהודעה ראשונה ⇒ «לא ברור». עכשיו ⇒ הבטחה (המועד נשלף כרגיל). סיבת קושי נוספת באותה הודעה («I lost my job»,
    # «because I'm broke») ⇒ cant_pay נשאר (כרטיס ופריסה כמו קודם). רק כשאחרי «עד/until/before» בא פותח-ביטוי-מועד —
    # «not paying until this is fixed» (מחלוקת) / «until I get paid» לא נוגעים.
    # מנהל 523: «אני לא יכולה להעביר את זה לפני פסח» = מתי כן (מהחג והלאה) ⇒ הבטחה, באותו שער (סיבת קושי ⇒ cant_pay).
    _defer_hit = _s(_DEFER_UNTIL, t) or _s(_HOLIDAY_NOT_BEFORE_RX_HE, t)
    if _defer_hit:
        t2 = _c(_HOLIDAY_NOT_BEFORE_RX_HE).sub(" ; ", _c(_DEFER_UNTIL).sub(" ; ", t))
        if not _hits(RX[Intent.CANT_PAY], t2) and not (found & {Intent.DISPUTE, Intent.DISTRESS, Intent.LEGAL}):
            found.discard(Intent.CANT_PAY)
            found.discard(Intent.UNKNOWN)
            found.add(Intent.PROMISE)
    # מנהל 504: «לא עכשיו/השבוע, אלא <מועד>» ⇒ הבטחה (ראו _NOT_NEAR).
    if ctx is not None and (not found or found & {Intent.CANT_PAY, Intent.UNKNOWN}) and _s(_NOT_NEAR, t) and not _s(_HEDGE, t) \
            and found <= {Intent.CANT_PAY, Intent.UNKNOWN, Intent.PROMISE}:
        t2 = _bare_next_unit(t, _c(_NOT_NEAR).sub(" ; ", t))
        if not _hits(RX[Intent.CANT_PAY], t2) and not _s(_NOT_PAY_ACT, t2):
            d2, _vague = extract_date_ctx(t2, ctx)
            if d2 is not None and d2 > ctx.today:
                found.discard(Intent.CANT_PAY)
                found.discard(Intent.UNKNOWN)
                found.add(Intent.PROMISE)
    # מנהל 274 (qa16 q16-25 🔴 מלכודת): «I paid a hundred percent attention in class» = ביטוי, לא טענת תשלום
    # ⇒ היה paid_claim (השהיית תזכורות). «paid attention» / «pay attention» נמחק ובודקים שוב.
    if Intent.PAID_CLAIM in found:
        t2 = re.sub(r"\b(?:paid|pay|paying|pays)\s+(?:(?:a|no|more|close|full|much|little|extra|special|"
                    r"careful|zero|any|real|hundred|one|percent|%|\d+)\s*){0,4}attention\b", " ", t, flags=re.I)
        if t2 != t and not _hits(RX[Intent.PAID_CLAIM], t2):
            found.discard(Intent.PAID_CLAIM)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 269 (qa15 q15-26): «אין לי כרגע איך לשלם 😔» = אין כסף (מאיפה לשלם), לא «איך משלמים» ⇒ היה how_to_pay + קישור.
    # «אין לי מושג איך לשלם» / «אין לי קישור, איך לשלם?» ⇒ נשאר how_to_pay.
    if _s(r"(?:^|[\s,.;!?(])אינ\s+לי\s+(?:כרגע\s+|עכשיו\s+|בינתיימ\s+|כעת\s+|החודש\s+|באמת\s+)?(?:מ)?(?:איכ|ממה|במה|מאיפה|מאיפו)\s+לשלמ"
          r"(?![\w])", t) and not _s(r"מושג|קישור|לינק|פרטי|מספר חשבונ", t):
        found.discard(Intent.HOW_TO_PAY)
        found.discard(Intent.UNKNOWN)
        found.add(Intent.CANT_PAY)
    # "אם לא אשלם…?" = שאלה על השלכות, לא סירוב
    if Intent.DISPUTE in found and _s(r"(?:^|\W)(?:ו?אם|מה קורה אם|מה יקרה אם)\s+לא\s+(?:אשלם|נשלם|אעביר)", t) \
            and not _s(_KEEPS_DISPUTE, t):  # critic סבב 80
        found.discard(Intent.DISPUTE)
    # critic סבב 108: «אם הביטוח ישלם…» = תנאי, לא הבטחה (בעל העסק צריך לדעת שהתשלום תלוי בצד שלישי)
    if Intent.PROMISE in found and _s(r"(?:^|\W)(?:רק\s+)?אם\s+(?:ה)?(?:ביטוח|חברת\s+ה?ביטוח)", t) and not _s(
            r"(?<![\w])(?:אשלם|נשלם|אעביר|נעביר)(?![\w])", t):
        found.discard(Intent.PROMISE)
    # "אני עורכת דין" (זהות, לא איום) ⇒ לא legal, אלא אם יש גם מילת הליך
    if Intent.LEGAL in found and _s(r"אני (?:עורכ\w*|עו\"ד)(?: דין)?(?: בעצמי| במקצוע)?", t) and not _s(
            _KEEPS_LEGAL + r"|שלי (?:י|ת)", t):
        found.discard(Intent.LEGAL)
    # "שלחו לינק ואשלם" — בלי תאריך, הדבר המועיל הוא הקישור
    if Intent.PROMISE in found and Intent.HOW_TO_PAY in found and ctx is not None \
            and extract_date_ctx(t, ctx)[0] is None:
        found.discard(Intent.PROMISE)
    # מנהל 248: חשש מהונאה גובר על «איך משלמים/הקישור» — לא דוחפים קישור למי שחושש לפתוח אותו
    if Intent.WHO_IS_THIS in found and _s(_PHISH, t):
        found.discard(Intent.HOW_TO_PAY)
        found.discard(Intent.UNKNOWN)
    # מנהל 258 (qa11 q11-28 🔴): «טוב שילמתי עכשיו את הכל» במצב PROMISED ⇒ «עכשיו» נקרא כמועד ⇒ promise משני.
    # טענת תשלום בעבר בלי פועל עתיד ובלי יתרה («את השאר אשלם ב-20») ⇒ אין הבטחה.
    if Intent.PAID_CLAIM in found and Intent.PROMISE in found and _s(_claims_paid, t) and \
            not _s(_PROMISE_VERB_HE + r"|(?:ה)?(?:שאר|יתרה)|(?:אשלמ|אעביר|נשלמ|נעביר)", t) and \
            not re.search(_PROMISE_VERB_EN + r"|\b(?:the\s+)?(?:rest|remaining|balance)\b", t):
        found.discard(Intent.PROMISE)
    # מנהל 877 (מבקר 660 🟠 · EEEEEEEEEEEEEEEE): «כמה פעמים אני צריך לבקש קבלה?», «כמה פעמים שלחתם לי את זה?», «כמה פעמים
    # כבר שילמתי לכם?» ⇒ היה PLAN_REQUEST + טיוטת «הצעה לפריסת…» — «כמה פעמים» נקרא כמספר תשלומים בכל הקשר.
    # עכשיו: «כמה פעמים» (בלי «ב») + המשך שאין בו פועל תשלום / חלוקה / «אפשר», וזה הטריגר היחיד לפריסה ⇒ לא בקשת פריסה.
    # נשאר בקשה: «בכמה פעמים אפשר לשלם?», «כמה פעמים אפשר לחלק?», «כמה פעמים?» לבדו (תשובה להצעה), «כמה תשלומים?».
    if Intent.PLAN_REQUEST in found:
        m660 = _s(r"(?<![\w])כמה\s+פעמימ(?![\w])\W*(?=\w)", t)
        if m660 and not _s(_HOW_MANY_TIMES_PLAN_877, t[m660.end():]) \
                and not RX[Intent.PLAN_REQUEST].search(t[:m660.start()] + " · " + t[m660.end():]) \
                and extract_installments(t) is None and extract_monthly_amount(t) is None:
            found.discard(Intent.PLAN_REQUEST)
            if not found:
                found.add(Intent.UNKNOWN)
    # מנהל 277 (סריקת plans.status): סירוב לפריסה — «לא צריך פריסה, אשלם הכל ביום חמישי», «אשלם הכל מחר, בלי תשלומים»,
    # «no need for installments» ⇒ היה PLAN_REQUEST (המילה «תשלומים/פריסה») ⇒ **הצעת פריסה חדשה** ללקוח שסירב לה, והסדר
    # proposed חדש ב-DB (גם במצב idle, במקום לרשום את ההבטחה). עכשיו: לא בקשת פריסה; על הצעה פתוחה ⇒ דחייה (המסלול הקיים,
    # עם המועד בכרטיס). מספר תשלומים / סכום חודשי / שינוי בהסדר בהודעה ⇒ נשאר בקשה («בלי ריבית, ב-3 תשלומים»).
    if Intent.PLAN_REQUEST in found and _s(_PLAN_DECLINE, t) and extract_installments(t) is None \
            and extract_monthly_amount(t) is None and not (_plan_ctx(ctx) and plan_change(t) is not None):
        found.discard(Intent.PLAN_REQUEST)
        if _plan_ctx(ctx):
            found.add(Intent.PLAN_REJECT)
            found -= {Intent.PLAN_ACCEPT, Intent.UNKNOWN}
    if Intent.THANKS in found and len(found) > 1:
        found.discard(Intent.THANKS)
    if Intent.PLAN_ACCEPT in found and (found & {Intent.DISPUTE, Intent.OPT_OUT, Intent.LEGAL}):
        found.discard(Intent.PLAN_ACCEPT)
    if Intent.WRONG_PERSON in found and Intent.DISPUTE in found and \
            _s(r"טעות (?:ב)?(?:מספר|מס')|מספר (?:שגוי|לא נכון)|(?:מספר|טלפון|נייד)(?:\s+ה?זה)?\s+(?:לא|אינו)\s+שלי"
               r"|לא\s+(?:ה)?(?:מספר|טלפון|נייד)\s+שלי", t):  # critic סבב 120
        found.discard(Intent.DISPUTE)
    # "פיטרו... ואני מבקש תשלומים" — שני האותות נשמרים; הבטחה בלי תאריך מעל כוונת פריסה ⇒ פריסה עיקרית
    # מנהל 285 (פתוח מ-277 (א)): «אין לי כסף» על הצעה **שכבר נשלחה** ⇒ היה cant_pay ראשי ⇒ המנוע הציע ללקוח **שוב
    # את אותו הסדר** («אפשר לפרוס… 3 תשלומים של 400») ונרשם proposed זהה ליד ה-approved (שני הסדרים חיים). באנגלית
    # «I can't afford it» כבר נקרא דחייה (RX PLAN_REJECT). קושי בלי הצעה נגדית/אישור = תגובה להצעה שנשלחה ⇒ דחייה
    # (ההסדר נסגר, כרטיס לבעל העסק), cant_pay נשאר משני. מצב רגיש (אשפוז/אבל/חדלות/מילואים) ≠ דחיית ההצעה
    # (rm276-13: ההסדר נשאר) — שם המנוע ממילא לא מציע הסדר, אז אין כפילות.
    if ctx is not None and ctx.state == State.AWAITING_PLAN_REPLY and ctx.offered_plan and Intent.CANT_PAY in found \
            and not found & {Intent.PLAN_REQUEST, Intent.PLAN_ACCEPT, Intent.PLAN_REJECT} \
            and not (_s(_SENSITIVE_ILL, t) or _s(_INSOLVENCY_TAG, t) or _s(_RESERVIST_NOW, t)):
        found.add(Intent.PLAN_REJECT)
    # מנהל 287 (הבא מ-285/286): אותו באג אחרי שהלקוח **כבר אישר** (PLAN_PENDING_OWNER, גם כשבעל העסק אישר ושלח).
    # היה: «אין לי כסף» / «I can't pay» / «אין לי כסף אבל מאשרת» ⇒ cant_pay ראשי ⇒ הצעה זהה חדשה ללקוח, המצב חזר
    # ל-AWAITING_PLAN_REPLY, ו-inbox רשם proposed חדש שהחליף את ההסדר שממתין לבעל העסק (וסגר את הכרטיס שלו), או
    # נרשם ליד ה-approved. «אין לי כסף, אשלם ב-1 לחודש הבא» ⇒ אותה הצעה, והמועד נבלע. עכשיו: מסלול 266 (כרטיס עם
    # ההסדר וההודעה, בלי ביטול אוטומטי), cant_pay משני. גם עם «מאשרת» באותה הודעה: לא מאשרים מחדש בלי בעל העסק.
    # הצעה נגדית מזוהה (PLAN_REQUEST, «אולי 6 תשלומים?») ומצב רגיש — כמו קודם.
    if ctx is not None and ctx.state == State.PLAN_PENDING_OWNER and ctx.offered_plan and Intent.CANT_PAY in found \
            and not found & {Intent.PLAN_REQUEST, Intent.PLAN_REJECT} \
            and not (_s(_SENSITIVE_ILL, t) or _s(_INSOLVENCY_TAG, t) or _s(_RESERVIST_NOW, t)):
        found.add(Intent.PLAN_REJECT)
        found -= {Intent.PLAN_ACCEPT, Intent.UNKNOWN, Intent.THANKS}
    # מנהל 673 («הבא» 2 של 672): «מי זה דני שחתום על החשבונית?» / «מי זאת רונית בחשבונית?» / «who is Dani on the
    # invoice?» = שאלה על **אדם שמופיע במסמך**, לא «מי אתם». התשובה האוטומטית «ההודעה נשלחה בנוגע לחשבונית…»
    # לא עונה עליה ⇒ לא who_is_this; נשאר unknown ⇒ כרטיס לבעל העסק, שיודע מי חתום. צר בכוונה: רק עם עיגון
    # למסמך (ש/ה + חתום/כתוב/מופיע/רשום…, או «בחשבונית/במסמך/בקבלה»). «מי זה דני?» / «מי זה שכותב לי» / «מי זה
    # המספר הזה» — כמו קודם. שם העסק עצמו בשאלה («מי זה סטודיו נוגה שמופיע בחשבונית») ⇒ כן «מי אתם».
    if Intent.WHO_IS_THIS in found and _s(_WHO_NAMED_ON_DOC, t) and not _s(_PHISH, t) and not _s(_DATA_SOURCE, t):
        _biz = normalize(ctx.business) if ctx is not None and ctx.business else ""
        if not (_biz and len(_biz) >= 2 and _biz in t) and not _asked_doc_contact(t, ctx):
            found.discard(Intent.WHO_IS_THIS)
    # מנהל 673: «who is Dani?» / «מי זאת רונית בחשבונית?» על איש קשר שבמסמך — גם כשהתבנית הכללית לא זיהתה שאלת זיהוי.
    if Intent.WHO_IS_THIS not in found and not (found - {Intent.UNKNOWN, Intent.THANKS}) \
            and not _s(_PHISH, t) and _s(r"^[^?.!\n]*[?.!]*\s*$", t) and _asked_doc_contact(t, ctx):
        # רק כשכל ההודעה היא השאלה — «מי זאת רונית? אני לא משלמת» לא נבלע בתשובה אוטומטית (נשאר unknown + כרטיס)
        found.discard(Intent.UNKNOWN)
        found.add(Intent.WHO_IS_THIS)
    # מנהל 841 (מבקר 627, XXXXXXXXXXXXXX 🟠, פרטיות; ממשיך את 642–644): «אעביר לה» / «אני אעביר לה את ההודעה» /
    # «אעביר את ההודעה לדנה» = צד שלישי שמוסר **הודעה**, לא העברת כסף. היה PROMISE ⇒ השהיה על הבטחה שלא ניתנה
    # וטיוטת «תודה דנה! עד איזה תאריך…» לאדם אחר, בלי כרטיס. עכשיו: לא הבטחה ⇒ unknown ⇒ כרטיס לבעל העסק (כמו
    # «I'll pass the message to her»). צר בכוונה: מילת כסף / ספרה / מועד בהודעה ⇒ נשאר הבטחה («אעביר לה מחר»,
    # «אעביר לו את הכסף»); «אעביר לך / לכם» (גוף שני = העסק) — לא נוגעים.
    if Intent.PROMISE in found and _s(_RELAY_MSG_841, t) and not _s(_RELAY_MONEY_841, t) \
            and (ctx is None or extract_date_ctx(t, ctx)[0] is None):
        found.discard(Intent.PROMISE)
    if not found:
        found.add(Intent.UNKNOWN)
    out = [i for i in PRIORITY if i in found]
    # סט משפט xl-29: «הייתי במילואים, מעביר השבוע» — המילואים הם הסבר לעיכוב, לא חוסר יכולת.
    # הבטחה עיקרית; CANT_PAY נשאר משני ⇒ תגית reservist + השהיה + כרטיס לבעל העסק נשמרים.
    if Intent.CANT_PAY in found and Intent.PROMISE in found and _s(_RESERVIST_PAST, t) and \
            not _hits(RX[Intent.CANT_PAY], re.sub(_RESERVIST_PAST, " ", t)):
        out.remove(Intent.PROMISE)
        out.insert(out.index(Intent.CANT_PAY), Intent.PROMISE)
    # סט משפט xl-12: «צו פתיחת הליכים בבית המשפט» — בית המשפט הוא של הליך חדלות הפירעון, לא תביעה נגדנו.
    # חוסר יכולת (חדלות) עיקרי; LEGAL נשאר משני ⇒ תגית legal + דחוף + השהיה נשמרים.
    if out[:2] == [Intent.LEGAL, Intent.CANT_PAY] and _s(_INSOLVENCY, t) and \
            not _hits(RX[Intent.LEGAL], re.sub(r"(?:ב|מ|ל)?בית (?:ה)?משפט|(?:ה)?נאמנ", " ", t)):
        out[0], out[1] = Intent.CANT_PAY, Intent.LEGAL
    # מנהל 278 (q17-42 + q10-02 🔴, שני סטים עיוורים): הצעת פריסה פתוחה, והלקוח דוחה אותה ומתחייב לשלם **הכל**
    # במועד מוגדר בעתיד («לא צריך בעצם, אשלם הכל ביום חמישי», «לא מתאים לי. אשלם הכל ב-20») ⇒ הבטחה עיקרית.
    # עד עכשיו (253) רק כרטיס עם המועד ⇒ התזכורות נעצרו בלי מועד חזרה, וההבטחה לא נרשמה. PLAN_REJECT נשאר
    # משני ⇒ ההצעה עדיין מסומנת rejected (inbox). רק AWAITING_PLAN_REPLY: חזרה מהסדר שהלקוח כבר אישר
    # (PLAN_PENDING_OWNER, 266) נשארת כרטיס. בלי «הכל», עם שאלה, או בלי מועד בעתיד ⇒ כמו קודם (כרטיס).
    if out[:1] == [Intent.PLAN_REJECT] and Intent.PROMISE in found and Intent.PLAN_REQUEST not in found \
            and ctx is not None and ctx.offered_plan and ctx.state == State.AWAITING_PLAN_REPLY \
            and _pay_all(t) and "?" not in t:
        dd, _ = extract_date_ctx(t, ctx)
        if dd is not None and dd >= ctx.today:
            out.remove(Intent.PROMISE)
            out.insert(0, Intent.PROMISE)
    # מנהל 285: אשפוז/אבל/חדלות/מילואים + דחיית ההצעה ⇒ cant_pay ראשי (תשובה אמפתית, השהיה, דחוף), PLAN_REJECT
    # משני ⇒ ההסדר שנשלח עדיין נסגר (inbox). היה: «בסדר גמור. נחזור אליכם» ללקוח שכתב שהוא בבית חולים.
    if out[:2] == [Intent.PLAN_REJECT, Intent.CANT_PAY] and (
            _s(_SENSITIVE_ILL, t) or _s(_INSOLVENCY_TAG, t) or _s(_RESERVIST_NOW, t)):
        out[0], out[1] = Intent.CANT_PAY, Intent.PLAN_REJECT
    return out


# מנהל 278: «הכל / את כל הסכום / במלואו / in full» — תשלום מלא, לא חלק (אז אין משמעות לדחיית הפריסה כהבטחה)
_PAY_ALL = (r"(?<![\w])(?:את\s+)?(?:ה)?(?:הכל|הכול|כל\s+(?:ה)?(?:סכומ|חוב|יתרה|כספ)|כולו|במלואו|במלואה|בבת\s+אחת"
            r"|מלוא\s+(?:ה)?(?:סכומ|חוב|יתרה))(?![\w])"
            r"|\b(?:in\s+full|everything|all\s+of\s+it|the\s+(?:whole|full)\s+(?:amount|thing|balance)|at\s+once"
            r"|pay(?:ing)?\s+(?:it\s+|you\s+|this\s+)?all)\b")

# מנהל 279 (ביקורת מלכודות ל-278): «הכל» שאינו תשלום מלא ⇒ לא הבטחה. «הכל בסדר / הכל טוב / everything is fine»
# הם נימוס, לא סכום; «הכל חוץ מ-200 / מלבד / פחות / כמעט הכל / except / minus / almost» = חלק; סכום מפורש
# («אעביר 500 מחר»), חצי/חלק/רוב, או פריסה («בתשלומים») ⇒ גם חלק. בכל אלה נשאר כרטיס לבעל העסק (מדיניות 253).
# ⚠️ הטקסט מגיע מנורמל לאותיות לא-סופיות; תבנית חייבת לעבור דרך _c (re.sub ישיר עם «תשלומים» לא תופס).
_PAY_ALL_FILLER = (r"(?<![\w])(?:ה)?(?:הכל|הכול)\s+(?:בסדר|טוב|תקינ|ברור|מובנ|בריא)(?![\w])"
                   r"|\b(?:everything(?:'s|\s+is)?|all(?:'s|\s+is)?)\s+(?:fine|ok(?:ay)?|good|clear|well|set)\b"
                   # «בלי תשלומימ / no need for installments» = סירוב לפריסה, לא חלקיות (277/278)
                   r"|(?<![\w])(?:בלי|ללא|לא\s+צריך|לא\s+רוצה|אינ\s+צורכ\s+ב?)\s*(?:ב)?(?:ה)?(?:תשלומימ|פריסה)(?![\w])"
                   r"|\b(?:no|without|don'?t\s+(?:want|need)|no\s+need\s+for)\s+(?:any\s+|the\s+)?"
                   r"(?:installments?|instalments?|payments?(?:\s+plan)?|a\s+payment\s+plan)\b")
_PAY_ALL_VETO = (r"(?<![\w])(?:ו?(?:ה?חצי|חלק|השאר|היתרה)(?![\w])|חוצ\s+מ|מלבד|פחות|בניכוי|למעט|כמעט|בערכ|בתשלומימ|תשלומימ)"
                 r"|\b(?:except|minus|less|the\s+rest|apart\s+from|aside\s+from|other\s+than|almost|nearly|most\s+of"
                 r"|installments?|instalments?|payments)\b"
                 r"|\b(?:everything|all(?:\s+of\s+it)?)\s+but\b"
                 # סכום מפורש (3+ ספרות, לא שנה ולא חלק מתאריך) — אולי לא כל החוב; הבעלים יכריע
                 r"|(?<![\d./-])(?!20\d\d(?!\d))\d{3,}(?:,\d{3})*(?![\d./-])")


def _pay_all(t: str) -> bool:
    core = _c(_PAY_ALL_FILLER).sub(" ", t)  # דרך _c: אותיות סופיות מתורגמות גם בתבנית
    return bool(_s(_PAY_ALL, core)) and not _s(_PAY_ALL_VETO, core) and not _PARTIAL_WORDS.search(core)


_EN_NOT_NAMES = frozenset(
    "I Sure Able Interested Paying Going Home Available Happy Ok Okay Fine Here There The A An This That It Your You "
    "Ignoring Refusing Trying Asking Saying Angry Upset Mad Kidding Joking Rich Responsible Liable Aware Satisfied "
    "Comfortable Convinced Certain Done Ready Free Back In Out Well Feeling Working Receiving Getting Paid Yet Sorry "
    "Hebrew English Israeli A Mr Mrs Ms Dr Please Thanks Thank Just Really Even Only Actually Still Always Never "
    "Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August "
    "September October November December Bit Paybox Gmail Google Whatsapp Visa Mastercard Amex Paypal".split())
_INSOLVENCY = r"פשיטת רגל|חדלות פירעונ|צו כינוס|צו פתיחת הליכימ|הליכ חדלות|כונס נכסימ"
_RESERVIST_PAST = r"(?:הייתי|חזרתי|יצאתי|השתחררתי|שוחררתי)\s+(?:מ|ב)?(?:ה)?מילואי[םמ]"
# שאלה על העברת המידע לאחרים («מי עוד קיבל», «למי נתתם») ⇒ בעל העסק. «מאיפה יש לכם את המספר» לבד = זיהוי (d146)
_DATA_SOURCE = (r"מי עוד (?:קיבל|קיבלה|קיבלו|רואה|ראה|יודע)|למי (?:עוד )?(?:נתתם|העברתם|מסרתם|מכרתם)"
                r"|(?:נתתם|העברתם|מסרתם|מכרתם) (?:את )?(?:ה)?(?:פרטים|מספר|טלפון|מייל) (?:שלי )?ל")


# ═══════════════════════════ מעקות ═══════════════════════════
# בדיקות ייחודיות לשיחה, מעבר למסנן המשפטי המשותף (app/compliance.py)
CONVERSATION_BANNED: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("payment_confirmed", re.compile(r"התשלום (?:התקבל|נקלט|אושר)|קיבלנו את התשלום|(?:החשבונית|החוב) (?:נסגר|סולק|שולם)")),
    ("promise_waiver", re.compile(r"לא תצטרכו לשלם|אין צורך לשלם|בוטל(?:ה)? החשבונית")),
    ("whatsapp", re.compile(r"וואטסאפ|ווטסאפ|whatsapp", re.IGNORECASE)),
    ("unfilled_placeholder", re.compile(r"\{\w+\}|\{\{\d+\}\}")),
)


def frame(body: str, ctx: Context) -> str:
    """שם העסק בתחילת כל הודעה (§3.1 סעיף 1)."""
    if ctx.channel == "email":
        return f"{ctx.business}\n\n{body}"
    return f"{ctx.business}: {body}"


def check_reply(text: str, ctx: Context, intent: Intent) -> list[str]:
    rules = compliance.Rules(business=ctx.business, payment_link=ctx.payment_link,
                             channel=ctx.channel)
    issues = compliance.violations(text, rules)
    issues += [name for name, rx in CONVERSATION_BANNED if rx.search(text)]
    if intent == Intent.WRONG_PERSON:
        # לא חושפים לאדם זר שם/סכום/מספר חשבונית
        if ctx.first_name and ctx.first_name in text:
            issues.append("privacy_name")
        if re.search(r"₪|\d{3,}", text):
            issues.append("privacy_amount")
    return issues


_PHONE_RX = re.compile(r"\+?\d[\d\- ]{7,}\d")
_EMAIL_RX = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def redact_for_llm(text: str, ctx: Context) -> str:
    """מזעור לפני שליחה ל-LLM בחו"ל (ר-9): בלי שם, טלפון, מייל, מספר חשבונית, ת"ז."""
    # מבקר 412 · HHHHHH: ניקוד («דָּנָה») מסתיר את השם מההתאמה ⇒ מסירים ניקוד/טעמים (לא מקף עליון) לפני כל התאמה
    out = _NIQQUD_RX.sub("", text or "")
    out = _EMAIL_RX.sub("[מייל]", out)
    out = _PHONE_RX.sub("[טלפון]", out)
    for inv in ctx.invoices:
        if inv.number:
            out = out.replace(inv.number, "[מס׳]")
    out = _ADDRESS_RX.sub("[כתובת]", out)
    out = _ADDRESS_EN_RX.sub("[כתובת]", out)   # מבקר 412 · HHHHHH: «12 Herzl St»
    for part in (ctx.customer_name or "").split():
        if len(part) >= 2:
            # מנהל 633 (מבקר 411 · FFFFFF): גם עם אותיות-שימוש («לדנה», «מכהן», «ודנה») — האותיות נשארות, השם לא
            # מבקר 412 · JJJJJJ: שם שהוא מילה רגילה («בן», «אור») אחרי ה׳ הידיעה («הבן שלי») = המילה, לא השם — נשאר
            # (אחרת הסיווג מאבד «הבן» = צד שלישי/קטין). בלי ה׳ הידיעה — מוסר כרגיל.
            common = part in _COMMON_WORD_NAMES
            out = re.sub(r"(?<![\w])([ובכלמשה]{0,3})" + re.escape(part) + r"(?![\w])",
                         lambda m, c=common: m.group(0) if c and m.group(1).endswith("ה") else m.group(1) + "[שם]",
                         out)
            lat = _latin_name_rx(part)
            if lat:   # ותעתיק לטיני («Dana», «Cohen»)
                out = re.sub(lat, "[שם]", out)
    if ctx.business:
        out = out.replace(ctx.business, "[העסק]")
    return re.sub(r"\b\d{9}\b", "[ת״ז]", out)


# מנהל 633 (מבקר 411 · FFFFFF): כתובת מגורים («ברחוב הרצל 12 בחולון», «שד׳ רוטשילד 5») לא יוצאת ל-LLM
_ADDRESS_RX = re.compile(r"(?<![\w])[ובלמה]{0,2}(?:רחוב|רח['׳]|שדרות|שד['׳]|סמטת|דר[ךכ])\s+(?:[^\s\d,.;:!?]+\s+){1,3}?\d+[א-ת]?")
_ADDRESS_EN_RX = re.compile(r"(?i)\b\d{1,5}\s+(?:[a-z][\w'-]*\s+){1,3}(?:st|street|rd|road|ave|avenue|blvd|boulevard|ln|lane"
                            r"|dr|drive|way|sderot)\b\.?")
_NIQQUD_RX = re.compile(r"[\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7]")
# שמות פרטיים/משפחה שהם גם מילים נפוצות — אחרי ה׳ הידיעה הם המילה (JJJJJJ)
_COMMON_WORD_NAMES = frozenset({"בן", "אור", "טל", "גל", "שיר", "חן", "רון", "דור", "עוז", "נוי", "שקד", "אגם", "ים",
                                "זיו", "הדר", "שחר", "פז", "לב", "דרור", "אלון", "ארז", "אילן", "יער", "רז", "נחל",
                                "אביב", "שמש", "גפן", "תמר", "רימון", "כרמל", "ברק", "סהר", "עדן", "מור", "ליבנה"})
# תעתיק עברי⇒לטיני גס (אות ⇒ חלופות), תנועה אופציונלית בין אותיות; רק לשם בן 3 אותיות לפחות
_HE_LAT = {"א": "[aeiou]?", "ב": "(?:b|v)", "ג": "(?:g|j)", "ד": "d", "ה": "(?:h|a|e)?", "ו": "(?:v|w|o|u)",
           "ז": "z", "ח": "(?:ch|kh|h)", "ט": "t", "י": "(?:y|i|e)?", "כ": "(?:ch|kh|k|c)", "ך": "(?:ch|kh|k|c)",
           "ל": "l", "מ": "m", "ם": "m", "נ": "n", "ן": "n", "ס": "s", "ע": "[aeiou]?", "פ": "(?:ph|p|f)",
           "ף": "(?:ph|f)", "צ": "(?:tz|ts|z|c)", "ץ": "(?:tz|ts|z)", "ק": "(?:k|q|c)", "ר": "r", "ש": "(?:sh|s)",
           "ת": "(?:th|t)"}


def _latin_name_rx(part: str) -> str | None:
    if len(part) < 3 or any(ch not in _HE_LAT for ch in part):
        return None
    # ה באמצע = h בלבד, ה סופית = a/ah בלבד (אחרת «can't»/«done» נמחקים כ«כהן»/«דנה» — פוגע בסיווג)
    seq = [("h" if ch == "ה" and i < len(part) - 1 else "(?:ah|a)" if ch == "ה" else _HE_LAT[ch])
           for i, ch in enumerate(part)]
    body = "[aeiouy]?".join(seq)
    return r"(?i)(?<![a-z])" + body + r"[aeiouy]?(?![a-z])"


# ═══════════════════════════ הצעת פריסה ═══════════════════════════
def propose_plan(ctx: Context, requested: int | None, start: date | None = None) -> tuple[Installment, ...]:
    if ctx.mixed_currency or ctx.manual_old:
        return ()   # אין סה״כ אחד לפרוס (critic: הצעה יצאה בלי שהסדר נרשם) / ר-7: ידני בלבד
    total = ctx.total_agorot
    if total <= 0:
        return ()
    p = ctx.policy
    max_by_min = max(1, total // max(1, p.min_installment_agorot))
    n = max(1, min(requested or p.default_installments, p.max_installments, max_by_min))
    if n < 2:
        return ()
    first = start or (ctx.today + timedelta(days=p.first_installment_in_days))
    base, rem = divmod(total, n)
    return tuple(Installment(i + 1, _add_months(first, i), base + (rem if i == 0 else 0))
                 for i in range(n))


def _far_year(d: date, today: date | None) -> bool:
    """מבקר 199ב🟠: «אשלם ב-25.11.2027» ⇒ «לאשר את יום חמישי 25.11» — בעל העסק קורא «בעוד שבועיים», מאשר, והתזכורות
    מושהות לשנה. מועד בשנה אחרת שרחוק מחצי שנה (בשני הכיוונים) ⇒ עם שנה. «5.1» מדצמבר נשאר בלי שנה (חד-משמעי)."""
    return today is not None and d.year != today.year and abs((d - today).days) > 183


def _he_date(d: date, today: date | None = None) -> str:
    names = {6: "ראשון", 0: "שני", 1: "שלישי", 2: "רביעי", 3: "חמישי", 4: "שישי", 5: "שבת"}
    return f"יום {names[d.weekday()]} {d.day}.{d.month}" + (f".{d.year}" if _far_year(d, today) else "")


def plan_lines(plan: tuple[Installment, ...], currency: str = "ILS") -> str:
    if not plan:
        return ""
    same = len({i.amount_agorot for i in plan[1:]}) <= 1
    if same and len(plan) > 2:
        first, rest = plan[0], plan[1]
        if first.amount_agorot == rest.amount_agorot:
            return (f"{len(plan)} תשלומים חודשיים של {fmt_amount(first.amount_agorot, currency)}, "
                    f"החל מ-{first.due.day}.{first.due.month}")
        return (f"תשלום ראשון {fmt_amount(first.amount_agorot, currency)} ב-{first.due.day}.{first.due.month}, "
                f"ואחריו {len(plan) - 1} תשלומים חודשיים של {fmt_amount(rest.amount_agorot, currency)}")
    return ", ".join(f"{fmt_amount(i.amount_agorot, currency)} ב-{i.due.day}.{i.due.month}" for i in plan)


# ═══════════════════════════ נוסחים ═══════════════════════════
def _hi(ctx: Context) -> str:
    return f"{ctx.first_name}, " if ctx.first_name else ""


def _numbers(ctx: Context) -> str:
    # מנהל 563 (מבקר 361 YYY): מספר עם טלפון לא מצוטט ללקוח (כמו ב-SMS)
    nums = [n for n in (customer_doc_number(i.number) for i in ctx.invoices) if n]   # הפעלה 116: ריק ⇒ לא «חשבונית »
    if not nums:
        return ""
    return ("חשבונית " + nums[0]) if len(nums) == 1 else ("חשבוניות " + ", ".join(nums))


# ═══════════════════════════ ההחלטה ═══════════════════════════
# מנהל 513 (מבקר 325🟡): הסתייגות שמבטלת את ההבטחה — «אשלם מחר, אולי אף פעם», «I can't pay until after Passover, maybe
# never» ⇒ נרשמה הבטחה למועד. רשימה סגורה: «אולי/ואולי/ייתכן ש» + «אף פעם / בכלל לא / לעולם לא», «maybe/perhaps/possibly
# never / not at all» בסוף-פסוקית. ההבטחה מבוטלת ⇒ בלי מועד, כרטיס לבעלים. «לא אשכח אף פעם» / «maybe never late» לא נוגעים.
_NEVER_HEDGE = (r"(?i)(?<![\w])(?:ו?אולי|ייתכנ\s+ש?|יתכנ\s+ש?)\s*(?:אפ\s+פעמ|בכלל\s+לא|לעולמ\s+לא)(?=\s*(?:$|[,.;:!?()]))"
                r"|\b(?:maybe|perhaps|possibly)\s+(?:never|not\s+at\s+all)(?=\s*(?:$|[,.;:!?()]))")


# הכרעת Grok 8.12 (משפט 8.12 §3ב): לקוח שכותב באנגלית מקבל תשובה באנגלית **רק מתבנית מאושרת מתורגמת**; כל טיוטה
# אחרת (טקסט חופשי / עברית) ⇒ כרטיס לבעל העסק, `auto_send=False` — בעל העסק מתרגם/עורך ושולח. ריק בכוונה: תבנית
# נכנסת לכאן רק אחרי אישור משפטי/הודעות לנוסח האנגלי (כוונה ⇒ גוף, בלי שם העסק — frame מוסיף). ער״ן לא מושפעת
# (יוצאת דרך CRISIS_TAG, לא דרך auto_send).
EN_APPROVED_TEMPLATES: dict[Intent, str] = {}
EN_FREE_TEXT_TAG = "en_free_text"
_HEB_LETTER = re.compile(r"[\u05D0-\u05EA]")
_LATIN_WORD = re.compile(r"[A-Za-z]{2,}")


def writes_english(text: str) -> bool:
    """ההודעה באנגלית: יש בה מילה לטינית ואין בה אף אות עברית (הודעה מעורבת ⇒ עברית)."""
    return bool(text) and not _HEB_LETTER.search(text) and bool(_LATIN_WORD.search(text))


# מנהל 699 (מבקר 452 LLLLLLLL): «מעורב ⇒ עברית» החמיץ לקוח שכותב באנגלית ורק חותם / מצטט בעברית — «how can I pay?
# - דנה», «…invoice חשבונית 1002?», «sent from my iPhone / נשלח מה-iPhone שלי» ⇒ ב-safe_auto הטיוטה העברית יצאה לבד.
# להודעה **הנכנסת** מכריעים לפי השפה השולטת: מורידים מה שאינו עדות לשפת הלקוח (שורות ציטוט «>», חתימת מכשיר,
# «חשבונית <מספר>», שם הלקוח / איש הקשר / העסק) וסופרים מילים. אנגלית = לא נשארה מילה עברית (כמו הודעה לטינית
# נקייה), או שהמילים הלטיניות לפחות פי 3 מהעבריות שנשארו. הטעות האפשרית היא לכיוון הבטוח בלבד (כרטיס «לתרגם/לערוך» במקום שליחה לבד). «ok תודה», «איך משלמים?
# invoice 1», «שילמתי ב-PayPal» ⇒ עברית כמו קודם. `writes_english` (הכלל המחמיר) נשאר לגוף **היוצא** (inbox, 698).
_QUOTED_LINE = re.compile(r"(?m)^\s*>.*$")
_DEVICE_SIG = re.compile(
    r"(?i)נשלח\s+מ(?:ה|תו[ךכ]\s+ה?)?[\s\-־–]*(?:iphone|ipad|android|galaxy|samsung|xiaomi|outlook|gmail|אייפו[ןנ]|אייפד|"
    r"אנדרואיד|גלקסי|סמסונג|שיאומי|הנייד|הטלפו[ןנ]|המכשיר|הסלולרי|סמארטפו[ןנ]|הסמארטפו[ןנ]|smartphone)"
    # גבי מנוע (QA 33b · g6): «נשלח מהסמארטפון Samsung Galaxy שלי.» — דגם/יצרן אחרי המכשיר + נקודה
    r"(?:\s+(?:samsung|galaxy|apple|iphone|ipad|pixel|xiaomi|huawei|oneplus|note|s\d{1,2}|סמסונג|גלקסי|אפל))*"
    r"(?:\s+שלי)?\.?")
# מנהל 700 (מבקר 453 NNNNNNNN): גם חתימת מכשיר / תוכנת דואר **אנגלית** אינה עדות לשפת הלקוח — «איך משלמים?\nSent from
# Yahoo Mail on Android» נספר 6 לטיניות מול 2 עבריות ⇒ «אנגלית» ⇒ בלי מענה אוטומטי + כרטיס «לתרגם» ללקוחה שכתבה
# בעברית. רק שורה שלמה וקצרה שמתחילה בנוסח חתימה מוכר; «Sent from my account yesterday…» באמצע משפט לא נוגעים.
_DEVICE_SIG_EN = re.compile(
    r"(?im)^[ \t>*_\-–—]*(?:sent\s+(?:from|via|using|with)|get\s+outlook\s+for|get\s+bluemail\s+for|"
    r"composed\s+(?:on|with)|typed\s+(?:on|with))\b[^\n]{0,70}$")
# מנהל 702 (מבקר 455 PPPPPPPP, רגרסיה של 700): «Sent from abroad: how can I pay? - דנה» (שורה יחידה) נמחקה כולה
# כחתימה ⇒ «עברית» ⇒ הטיוטה העברית יצאה לבד ללקוח שכתב באנגלית. שורה היא חתימת מכשיר רק אם היא **רק** חתימה: בלי אות
# עברית, בלי פיסוק של משפט (? ! : , ;), בלי מילת תוכן (how / pay / I…), ויש בהודעה תוכן נוסף מלבד חתימות.
# הטעות האפשרית לכיוון הבטוח בלבד: חתימה שלא זוהתה ⇒ כרטיס «לתרגם» במקום שליחה לבד.
_SIG_URL = re.compile(r"<?https?://\S+>?")
_SIG_CONTENT = re.compile(
    r"(?i)[?!:,;]|\b(?:i|you|we|how|what|when|where|why|who|can|could|would|please|pay|paid|payment|invoice|bill|money|"
    r"link|need|help|thanks?|is|are|was|do|did|does|will|have|has)\b")
_ANY_LETTER = re.compile(r"[A-Za-z\u05D0-\u05EA]")


def _is_device_sig_en(line: str) -> bool:
    if not _DEVICE_SIG_EN.match(line) or _HEB_LETTER.search(line):
        return False
    return not _SIG_CONTENT.search(_SIG_URL.sub(" ", line))


def _drop_device_sig_en(text: str) -> str:
    lines = text.split("\n")
    sig = [_is_device_sig_en(ln) for ln in lines]
    if not any(sig) or not any(not s and _ANY_LETTER.search(ln) for s, ln in zip(sig, lines, strict=True)):
        return text                        # אין חתימה, או שההודעה כולה «חתימה» ⇒ זה התוכן
    return "\n".join(" " if s else ln for s, ln in zip(sig, lines, strict=True))


_DOC_QUOTE = re.compile(r"(?:חשבוני(?:ת|ות)|חשבו[ןנ]|קבלה|קבלות|מסמ[ךכ]|מספר|מס['׳]?)(?:\s+(?:מספר|מס['׳]?))?\s*#?\s*\d[\d/\-]*")
_HEB_WORD = re.compile(r"[\u05D0-\u05EA]+")


def customer_writes_english(text: str, ctx: Context) -> bool:
    """ההודעה הנכנסת באנגלית — לפי השפה השולטת, אחרי הסרת חתימה / ציטוט / שמות (מנהל 699)."""
    if not text or not _LATIN_WORD.search(text):
        return False
    if not _HEB_LETTER.search(text):
        return True
    t = _DOC_QUOTE.sub(" ", _drop_device_sig_en(_DEVICE_SIG.sub(" ", _QUOTED_LINE.sub(" ", _INVIS.sub("", text)))))
    if not _LATIN_WORD.search(t):          # מנהל 700: הלטיניות היו רק חתימת מכשיר ⇒ עברית
        return False
    names = {w for n in (ctx.customer_name, ctx.business, *ctx.doc_contacts) for w in _HEB_WORD.findall(n or "")}
    heb = sum(1 for w in _HEB_WORD.findall(t) if w not in names)
    lat = len(_LATIN_WORD.findall(t))
    return lat >= 1 and lat >= 3 * heb


def _english_gate(text: str, ctx: Context, d: Decision) -> Decision:
    if CRISIS_TAG in d.tags:
        # legal 12.12 §3: ער״ן לכותב באנגלית — הנוסח האנגלי הקבוע, באותו נתיב מיידי (inbox._send_crisis)
        if d.reply and customer_writes_english(text, ctx):
            return replace(d, reply=frame(CRISIS_REPLY_EN, ctx), tags=d.tags + ("en_crisis",))
        return d
    if not customer_writes_english(text, ctx):
        return d
    if not d.reply:
        # גבי מנוע (מנהל 698 ℹ️): כרטיס אנגלי בלי טיוטה («hello», «English please», עו״ד / קטין באנגלית) — בעל העסק
        # כותב מענה מאפס; התג 🌐 אומר לו שהשפה אנגלית (בלי פעולת «לתרגם טיוטה» — אין טיוטה).
        # רק כשיש כרטיס (הסלמה); «ok» / תודה בלי כרטיס — בלי תג.
        if EN_FREE_TEXT_TAG in d.tags or d.escalate is Escalation.NONE:
            return d
        return replace(d, tags=d.tags + (EN_FREE_TEXT_TAG,))
    tmpl = EN_APPROVED_TEMPLATES.get(d.intent)
    if tmpl:
        return replace(d, reply=frame(tmpl, ctx), tags=d.tags + ("en_template",))
    # בלי העלאת הסלמה: טיוטה עם auto_send=False ממילא נכנסת לתור האישור של בעל העסק (זה הכרטיס); «STOP» / הבטחה
    # באנגלית נשארים שקטים כמו בעברית — רק לא נשלחים לבד.
    return replace(d, auto_send=False, tags=d.tags + (EN_FREE_TEXT_TAG,),
                   owner_actions=d.owner_actions + (
                       "הלקוח כתב באנגלית ואין תבנית אנגלית מאושרת — לתרגם/לערוך את הטיוטה ולשלוח ידנית",))


# מנהל 835 (מבקר 623 · TTTTTTTTTTTTTT 🟠): בקשת הסרה בשגיאת הקלדה, כשהיא **כל ההודעה** — «STOPP», «SOTP», «ST0P»,
# «5TOP», «un-subscribe», «הסרר», «היסר», «הסרו», «הסרהה» — הייתה UNKNOWN בלי עצירה: כרטיס לבעל העסק, והגבייה
# ממשיכה לפנות למי שביקש להפסיק (חוק התקשורת §30א). הסבלנות של «לולאה 17.11» חלה רק לפני פועל («stopp texting»).
# כאן: הודעה שכולה מילת הסרה משובשת (+ «בבקשה / please / now / תודה» בלבד) נקראת כמילה התקנית ⇒ אותו מסלול בדיוק
# כמו «STOP» / «הסר». אוצר סגור ומעוגן לכל ההודעה — מילה אחרת באותה הודעה («stopp worrying», «הסרו את הקנס») לא נתפסת.
# מילה תקנית («stop», «הסר», «הסרה», «הסירו») לא עוברת כאן — היא כבר מזוהה, וההתנהגות שלה לא משתנה.
_OPTOUT_TYPO_TAIL_835 = r"(?:[\s,.!:\-–—]+(?:בבקשה|תודה|please|pls|plz|now|עכשיו|מיד))*\W*$"
_OPTOUT_TYPO_EN_835 = re.compile(
    r"^\W*(?!stop\b)(?:s{1,2}t{1,2}[o0]p{1,3}|5t{1,2}[o0]p{1,3}|stpo|sotp|un[\s\-_]+subscribe(?:\s+me)?)"
    + _OPTOUT_TYPO_TAIL_835, re.IGNORECASE)
_OPTOUT_TYPO_HE_835 = re.compile(r"^\W*(?!(?:הסר|הסרה|הסירו)(?![א-ת]))(?:הי?סר{1,3}(?:ו{1,2}|ה{1,3})?|הסיר{1,3}ו{1,3})"
                                 + _OPTOUT_TYPO_TAIL_835)


# מנהל 837 (מבקר 624): פסוקית שבה ההסרה שלולה בגוף ראשון, או שאלה על הוראת «reply STOP» — לא בקשת הסרה.
_UNSUB_WORD_837 = r"(?:un[\s\-]?sub\w*|opt(?:ing)?[\s\-]?out|(?:be(?:ing)?\s+)?removed|stop(?:ping)?)"
_CLAUSE_REST_837 = r"(?:(?!\b(?:but|until|unless|so|and|just|however|though|yet)\b)[^.!?,;])*"
_NEGATED_UNSUB_837 = re.compile(
    r"\b(?:i|we)\s+(?:really\s+)?(?:don'?t|do\s+not|didn'?t|did\s+not|never)\s+(?:want(?:ed)?|wish|mean|meant|intend|ask(?:ed)?)"
    r"\s+(?:to\s+|for\s+)?(?:you\s+to\s+)?" + _UNSUB_WORD_837 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:i'?m|i\s+am|we'?re|we\s+are)\s+not\s+(?:going\s+to\s+|trying\s+to\s+|asking\s+to\s+)?"
    + _UNSUB_WORD_837 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:what\s+(?:will\s+)?happens?\s+if|what\s+if|why\s+(?:does|do|did)\s+(?:it|you|the\s+\w+)\s+say)\b[^.!?]*"
    r"\b(?:reply|text|send|write|type|answer)(?:\s+with)?\s+[\"'«“]?stop\b[^.!?]*",
    re.IGNORECASE)


# מנהל 838 (המשך 837): ניסוחי שלילה / שאלה שלא כוסו. שלילה בלי נושא — רק בתחילת ההודעה או אחרי פיסוק (כך
# «you don't want to unsubscribe me?» לא נתפס). שאלה בעברית על «STOP» — רק עם פועל-מענה לפני המילה, או «מה זה STOP».
# בלי «stop» כמילת ההסרה: «I will never stop asking you to unsubscribe me» חייב להישאר הסרה.
_UNSUB_WORD_838 = r"(?:un[\s\-]?sub\w*|opt(?:ing)?[\s\-]?out|(?:be(?:ing)?\s+)?removed)"
_NEGATED_UNSUB_838 = re.compile(
    r"(?:^|(?<=[.!?,;:\n]))\s*(?:(?:don'?t|do\s+not|didn'?t|did\s+not)\s+(?:really\s+)?(?:want(?:ed)?|wanna|wish|mean|meant)"
    r"(?:\s+to)?|not\s+(?:looking|trying|asking|planning|going)\s+to)\s+" + _UNSUB_WORD_838 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:i|we)\s+(?:really\s+)?(?:don'?t|do\s+not)\s+wanna\s+" + _UNSUB_WORD_838 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:i'?m|i\s+am|we'?re|we\s+are)\s+not\s+(?:looking|planning)\s+to\s+" + _UNSUB_WORD_838 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:i|we)\s+(?:won'?t|will\s+not|will\s+never|would\s+never|wouldn'?t(?:\s+want\s+to)?|would\s+not(?:\s+want\s+to)?)\s+"
    + _UNSUB_WORD_838 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:i'?d|i\s+would|we'?d|we\s+would)\s+rather\s+not\s+" + _UNSUB_WORD_838 + r"\b" + _CLAUSE_REST_837 +
    r"|\b(?:i|we)\s+have\s+no\s+(?:intention|plans?|wish|desire)\s+(?:of|to)\s+" + _UNSUB_WORD_838 + r"\b" + _CLAUSE_REST_837 +
    r"|\bwho\s+said\s+(?:anything\s+about\s+|i\s+want(?:ed)?\s+to\s+)?" + _UNSUB_WORD_838 + r"\b[^.!?,;]*"
    r"|\bwhat(?:'?s|\s+is)\s+(?:this\s+)?[\"'«“]?stop[\"'»”]?\s*\?",
    re.IGNORECASE)


def _optout_left_838(rest: str) -> bool:
    """אחרי מחיקת הפסוקית השלולה: האם נשארה בקשת הסרה. תבניות מעוגנות לתחילת ההודעה («stop the calls») לא נתפסות
    כשלפניהן נשארה מילת קישור («… but stop the calls») ⇒ בודקים גם את השארית בלי מילת הקישור הפותחת."""
    bare = re.sub(r"^[\s,.;:!?\-–—]*(?:(?:but|and|so|just|however|though|yet|please|pls)\b[\s,]*)+", "", rest, flags=re.I)
    return _hits(RX[Intent.OPT_OUT], rest) or (bare != rest and _hits(RX[Intent.OPT_OUT], bare))


_REPLY_VERB_HE_838 = (r"(?:עונה|עונימ|אענה|נענה|שולח\w{0,2}|אשלח|נשלח|משיב\w{0,2}|אשיב|נשיב|כותב\w{0,2}|אכתוב|נכתוב"
                      r"|רושמ\w{0,2}|ארשומ|מקליד\w{0,2}|אקליד|להשיב|לענות|לשלוח|לכתוב|לרשומ|השב|השיבו|שלח|שלחו)")
_STOP_QUESTION_HE_838 = _c(
    r"(?:מה (?:קורה|יקרה|יהיה) אמ|מה אמ|למה (?:כתוב|רשומ|כתבתמ|אתמ כותבימ))(?: לי| לכמ| אני| אנחנו)*"
    r"(?:\s+" + _REPLY_VERB_HE_838 + r")(?: לכמ| חזרה| בחזרה| את המילה| את)*\s+[\"'«“]?stop\b[^.!?]*"
    r"|מה (?:זה|זאת)(?: אומר| ה)?(?:\s+" + _REPLY_VERB_HE_838 + r")?\s+[\"'«“]?stop\b[\"'»”]?\s*\?")


# מנהל 836 (המשך 835, «נשאר פתוח» א׳): אותה מילה משובשת בתוך **מסגרת בקשה סגורה** — «נא הסרר», «תעשו הסרר»,
# «אני מבקשת הסרר», «הסרר אותי», «נא להסירר», «i said stopp», «stopp it», «stopp sending», «stopp!!! enough».
# עדיין כל ההודעה ועדיין אוצר סגור: פתיח נימוס / בקשה + המילה + («אותי» / «me» / «it» / «sending»…) + זנב 835.
# כל מילה אחרת («stopp worrying», «הסרר את החוב», «נא הסרר את הקנס») — לא נתפסת. צורות המקור «להסירר» / «להסרר»
# נוספו כאן (835 כיסה רק את הציווי).
_OPTOUT_FRAME_PRE_EN_836 = r"(?:(?:please|pleas|pls|plz|kindly|just|i\s+said|i\s+say)[\s,.!:\-]+)*"
_OPTOUT_FRAME_SUF_EN_836 = (r"(?:[\s,.!]+(?:it|this|me|enough|(?:sending|texting|messaging|contacting|writing)"
                            r"(?:\s+(?:me|us))?))?")
_OPTOUT_FRAME_EN_836 = re.compile(
    r"^\W*" + _OPTOUT_FRAME_PRE_EN_836
    + r"(?!stop\b)(?:s{1,2}t{1,2}[o0]p{1,3}|5t{1,2}[o0]p{1,3}|stpo|sotp|un[\s\-_]+subscribe|unsuscribe)"
    + _OPTOUT_FRAME_SUF_EN_836 + _OPTOUT_TYPO_TAIL_835, re.IGNORECASE)
_OPTOUT_FRAME_PRE_HE_836 = (r"(?:(?:נא|אנא|בבקשה|די|תעשו|תעשה|תעשי|אני\s+מבקשת?|אנחנו\s+מבקשים|מבקשת?|בקשה)"
                            r"[\s,.!:\-]+)*")
_OPTOUT_FRAME_HE_836 = re.compile(
    r"^\W*" + _OPTOUT_FRAME_PRE_HE_836
    + r"(?!(?:הסר|הסרה|הסירו|להסיר)(?![א-ת]))"
    + r"(?:הי?סר{1,3}(?:ו{1,2}|ה{1,3})?|הסיר{1,3}ו{1,3}|להסי?ר{2,3}|להסרה{1,3})"
    + r"(?:\s+(?:אותי{1,2}|אותנו))?" + _OPTOUT_TYPO_TAIL_835)
# אותה מסגרת עם המילה **התקנית**: «תעשו הסרה», «אני מבקש הסרה», «די הסר» היו UNKNOWN בזמן ש«תעשו הסרר» כבר
# נתפס — פתיח חובה (בלי פתיח המילה התקנית כבר מזוהה במסלול הרגיל, והוא לא משתנה).
_OPTOUT_FRAME_STD_HE_836 = re.compile(
    r"^\W*" + _OPTOUT_FRAME_PRE_HE_836.replace(")*", ")+")
    + r"(?:הסרה|הסר|הסירו|להסיר)(?![א-ת])(?:\s+(?:אותי{1,2}|אותנו))?" + _OPTOUT_TYPO_TAIL_835)


def _bare_optout_typo_835(text: str) -> str:
    """הודעה שכולה מילת הסרה משובשת ⇒ המילה התקנית («stop» / «הסר»); כל הודעה אחרת — כמו שהיא."""
    t = (text or "").strip()
    if len(t) > 40:
        return text
    if _OPTOUT_TYPO_EN_835.match(t) or _OPTOUT_FRAME_EN_836.match(t):
        return "stop"
    if _OPTOUT_TYPO_HE_835.match(t) or _OPTOUT_FRAME_HE_836.match(t) or _OPTOUT_FRAME_STD_HE_836.match(t):
        return "הסר"
    return text


# מבקר 719 (LLLLLLLLLLLLLLLLLL 🟠): «I paid ٣٠٠» / «I paid ۳۰۰» — ספרות ערביות-הודיות / פרסיות בהודעה **בלי אותיות ערביות**
# נספרו כערבית ⇒ «השיב/ה בערבית» + עצירה, והטענה והסכום אבדו. בלי אף אות ערבית — הספרות מומרות לספרות רגילות לפני הכול;
# «دفعت ٣٠٠» (יש אותיות) נשאר ערבית.
_AR_DIGITS_719 = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_AR_DIGIT_719_RX = re.compile("[\u0660-\u0669\u06F0-\u06F9]")
_AR_LETTER_719_RX = re.compile("[\u0600-\u065F\u066A-\u06EF\u06FA-\u06FF\u0750-\u077F]")


# מנהל 968 (מבקר 787 🟠): «we agreed I'd pay next week», «we agreed I would pay tomorrow», «we said I'd pay next week» ⇒
# היו «הודעה שלא זיהיתי» — ההבטחה המוסכמת לא נרשמה והתזכורות המשיכו. «I'd / I would pay» אחרי פתיח הסכמה הוא דיבור
# עקיף של «I'll pay»; ההודעה נקראת כמו «we agreed that I'll pay …» (שכבר נקרא כהבטחה עם מועד). רק כשהפתיח בראש ההודעה,
# מיד אחריו פועל תשלום, ואין בהודעה שלילה, תנאי, ניגוד, סכום, עבר או סימן שאלה — כל אלה נשארים כמו שהיו.
_AGREED_WOULD_968 = re.compile(
    r"^(\W*(?:(?:ok|okay|yes|yeah|hi|hello|hey|but|and|so|well|listen|look)\W+)*"
    r"(?:(?:as|like)\s+(?:we\s+)?(?:agreed|said|discussed)(?:\s+(?:on\s+the\s+phone|yesterday|before|earlier))?\s*,?"
    r"|(?:we|you\s+and\s+i)\s+(?:agreed|said|settled|decided|discussed)"
    r"|i\s+(?:said|told\s+you|promised(?:\s+you)?|already\s+(?:said|told\s+you)))\s+)"
    r"(?:that\s+)?(i|we)(?:\s+would|['’]?d)\s+"
    r"(?=(?:pay|transfer|wire|send|settle|deposit|bit|paybox)\b)", re.I)
_AGREED_WOULD_BLOCK_968 = re.compile(
    r"\?|\d|[₪$€]|\b(?:not|no|never|n['’]?t|without|only|just|half|part|partial|less|fewer|discount|instead|if|when"
    r"|once|after|unless|until|till|but|however|though|although|except|provided|last|yesterday|ago|already|have|had"
    r"|rather|like\s+to|love\s+to|prefer|nothing|none|zero|whenever|wherever|could|can|able)\b", re.I)


def _agreed_would_968(text: str) -> str:
    m = _AGREED_WOULD_968.match(text or "")
    if not m or _AGREED_WOULD_BLOCK_968.search(text[m.end():]):
        return text
    return f"{m.group(1)}that {m.group(2)}'ll {text[m.end():]}"


def _agreed_would_try_968(text: str, ctx: Context, llm: LLMClassifier | None,
                          drafter: LLMDrafter | None) -> Decision | None:
    t2 = _agreed_would_968(text)
    if t2 == text:
        return None
    d = _unread_sentence_gate_605(t2, ctx, _respond_gated_824(t2, ctx, llm=llm, drafter=drafter))
    # רק הבטחה **עם מועד** — בלי מועד («we agreed I'd pay») ההודעה נשארת כמו שהייתה. הציטוט לבעל העסק נשאר במילים
    # של הלקוח.
    if d.intent is not Intent.PROMISE or d.promise_date is None:
        return None
    return replace(d, owner_summary=(d.owner_summary or "").replace(_clip(t2), _clip(text)) or d.owner_summary)


def respond(text: str, ctx: Context, *, llm: LLMClassifier | None = None,
            drafter: LLMDrafter | None = None) -> Decision:
    if text and _AR_DIGIT_719_RX.search(text) and not _AR_LETTER_719_RX.search(text):
        text = text.translate(_AR_DIGITS_719)   # מבקר 719
    text = _bare_optout_typo_835(text)
    if len(text or "") > LONG_MESSAGE_CHARS_824:
        return _long_message_824(text, ctx)
    _names = tuple(dict.fromkeys(normalize(x) for x in (ctx.customer_name or "", ctx.first_name or "")
                                 if len((x or "").strip()) >= 2))
    _tok = _DEBTOR_NAMES_732.set(_names)   # מבקר 732
    try:
        d968 = _agreed_would_try_968(text, ctx, llm, drafter)   # מנהל 968 (מבקר 787)
        if d968 is not None:
            return d968
        return _unread_sentence_gate_605(text, ctx, _respond_gated_824(text, ctx, llm=llm, drafter=drafter))
    finally:
        _DEBTOR_NAMES_732.reset(_tok)


def _respond_gated_824(text: str, ctx: Context, *, llm: LLMClassifier | None = None,
                       drafter: LLMDrafter | None = None) -> Decision:
    d = _lawyer_gate(text, _mixed_stop_gate(text, ctx, _respond_core(text, ctx, llm=llm, drafter=drafter)))
    d = _customer_side_gate_871(text, ctx, _payment_failure_gate(text, ctx, _language_barrier_gate(text, ctx, d)))
    d = _wrong_account_gate_862(text, ctx, _standing_order_gate_864(text, ctx, d))
    d = _standing_order_en_gate_l5(text, ctx, d)
    d = _optout_by_relative_l4(text, ctx, d)
    d = _balance_claim_gate_953(text, ctx, d)
    d = _installments_left_gate_955(text, ctx, d)
    d = _checks_given_gate_867(text, ctx, _check_voided_gate_867(text, ctx, d))
    d = _link_declined_gate_900(text, ctx, _english_gate(text, ctx, _postdated_check_gate_866(text, ctx, d)))
    return _on_behalf_opt_out_s4(text, _bot_question_gate(text, ctx, d))


# גבי עיצוב 23.12 (משפט 23.12 §4, «מומלץ — מנוע/עיצוב»): קרוב/ה מבקש/ת הסרה בשם החייב/ת («בעלי ביקש שתפסיקו», «תפסיקו
# לשלוח לאשתי»). ההסרה עצמה לא משתנה (קבועה, נוסח ניטרלי — §4 ✅); רק אות לבעל העסק: תג + שורה בסיכום, כדי שיידע
# שמישהו אחר קורא את ההודעות במספר הזה. קרבה + (ל-קרוב/ה | פועל בגוף שלישי אחריה). «אחי, תפסיקו» (סלנג) ⇒ לא.
ON_BEHALF_TAG = "opt_out_on_behalf"
ON_BEHALF_LINE = "👪 הבקשה נכתבה בשם קרוב/ה — ייתכן שמישהו אחר קורא את ההודעות במספר הזה."
_REL_S4 = (r"(?:בעלי|אשתי|אמי|אבי|בני|בתי|אחי|אחותי|סבתי|סבי|בנזוגי|בתזוגי|"
           r"(?:ה?(?:בעל|אישה|אשה|בנ|בת|בנזוג|בתזוג)|אמא|אבא|סבתא|סבא|אח|אחות)\s+שלי)")
_ON_BEHALF_S4_RX = re.compile(
    r"(?<![\w])ל" + _REL_S4 + r"(?![\w])"
    + r"|(?<![\w])" + _REL_S4 + r"\s+(?:\S+\s+)?(?:ביקש|ביקשה|ביקשו|מבקש|מבקשת|אמר|אמרה|רוצה|לא\s+רוצה)(?![\w])"
    + r"|\bmy\s+(?:wife|husband|mother|mom|mum|father|dad|son|daughter|brother|sister|partner)\s+"
      r"(?:\S+\s+)?(?:asked|wants|said|told|doesn'?t\s+want)\b"
    + r"|\bto\s+my\s+(?:wife|husband|mother|mom|mum|father|dad|son|daughter|brother|sister|partner)\b")


def _on_behalf_opt_out_s4(text: str, d: Decision) -> Decision:
    if d.intent != Intent.OPT_OUT or ON_BEHALF_TAG in d.tags or not _ON_BEHALF_S4_RX.search(normalize(text or "")):
        return d
    return replace(d, tags=d.tags + (ON_BEHALF_TAG,),
                   owner_summary=(d.owner_summary + " " if d.owner_summary else "") + ON_BEHALF_LINE)


# הכרעת Grok (21.12, שאלת המבקר): «זה בוט?» / «is this a bot?» / «am I talking to a real person?» — המערכת **לעולם לא
# מתחזה לאדם**. אין מענה אוטומטי (גם לא «נחזור אליכם» שעלול להישמע כמו נציג/ה): כרטיס לבעל העסק, כמו בקשה לדבר עם
# אדם (CALLBACK, needs_owner), עם הנחיה לענות אישית ובגלוי. רק כשההודעה אינה נושאת כוונה אחרת (הבטחה / תשלום / משבר).
BOT_QUESTION_TAG = "bot_question"
_BOT_QUESTION = _c(
    r"\b(?:is\s+this|are\s+you|am\s+i\s+(?:talking|speaking|chatting|texting)\s+(?:to|with)|is\s+(?:this|it)\s+(?:a|an))\s+"
    r"(?:just\s+|really\s+|actually\s+)?(?:a\s+|an\s+)?(?:bot|robot|chat\s?bot|machine|computer|ai|a\.i\.?|automated(?:\s+(?:message|messages|reply|system|service|text|response))?(?!\s+\w)"
    r"|auto[-\s]?reply|real\s+(?:person|human)|human|person|live\s+(?:person|agent))\b"
    r"|\bis\s+(?:there|anyone)\s+(?:a\s+)?(?:real\s+)?(?:person|human|anyone|somebody|someone)\s+(?:there|here|reading)\b"
    r"|\bare\s+you\s+(?:a\s+)?(?:real|human)\b"
    r"|(?<![\w])(?:זה|זאת|את|אתה|אתמ|אני\s+(?:מדבר|מדברת|מתכתב|מתכתבת|כותב|כותבת)\s+עמ)\s+(?:סתמ\s+)?"
    r"(?:בוט|רובוט|צ'?אט\s?בוט|מחשב|מכונה|תוכנה|בינה\s+מלאכותית|מענה\s+אוטומטי|הודעה\s+אוטומטית"
    r"|בנ\s+אדמ|בנאדמ|אדמ\s+אמיתי)(?![\w])"
    r"|(?<![\w])יש\s+(?:פה|שמ|כאנ)\s+(?:בנ\s+אדמ|בנאדמ|מישהו|מישהי|אדמ)(?:\s+אמיתי)?(?![\w])")


def _bot_question_gate(text: str, ctx: Context, d: Decision) -> Decision:
    if CRISIS_TAG in d.tags or BOT_QUESTION_TAG in d.tags or not _BOT_QUESTION.search(normalize(text)):
        return d
    if d.intent not in (Intent.UNKNOWN, Intent.WHO_IS_THIS, Intent.CALLBACK):
        # כוונה אחרת לצדה («אשלם מחר, זה בוט?») — הכוונה נשמרת, אבל השאלה לא נבלעת במענה אוטומטי
        return replace(d, auto_send=False, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                       owner_summary=(d.owner_summary or "") + " · 🤖 שאל/ה גם אם זה בוט — לענות אישית ובגלוי.",
                       tags=d.tags + (BOT_QUESTION_TAG,))
    return replace(
        d, intent=Intent.CALLBACK, reply=None, auto_send=False,
        escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
        owner_summary=(f"🤖 {summary_name(ctx.customer_name)} שואל/ת אם מדובר בבוט / בתשובה אוטומטית: \"{_clip(text)}\". "
                       "לא נשלח מענה אוטומטי — אסור להתחזות לאדם. נדרש מענה אישי וגלוי."),
        owner_actions=("לענות אישית ולומר בגלוי שההודעות נשלחות ממערכת תזכורות אוטומטית",
                       "להציע שיחה עם בעל/ת העסק אם הלקוח/ה מעדיף/ה"),
        tags=tuple(dict.fromkeys(d.tags + (BOT_QUESTION_TAG,))))


# מנהל 900 (שארית 882 (א) 🟠): «don't send me the link, I'll pay tomorrow» / «אל תשלחו לי את הקישור, אשלם מחר» /
# «אין צורך בקישור, אשלם מחר בהעברה» ⇒ הבטחה, והמענה להבטחה נגמר ב«לתשלום: <קישור>» — הלקוח ביקש במפורש לא לקבל
# את הקישור וקיבל אותו. 882 סגר רק את המקרה שבו בקשת הקישור היא הכוונה עצמה; כאן הקישור הוא נספח למענה על כוונה אחרת.
# שער אחרון, מצמצם בלבד: כשהלקוח סירב לקישור — הנספח « לתשלום: <קישור>» יורד מהטיוטה. הכוונה, ההשהיה, המועד,
# המצב וההסלמה לא משתנים. לא נוגע: מענה «איך משלמים» (שם הקישור הוא התשובה — 882 / שארית 882 (ב)), תנאי («אם לא
# תשלחו לי את הקישור…» = דרישה לקישור), ובקשה חיובית לקישור באותה הודעה («…, I lost the link»).
LINK_DECLINED_TAG = "link_declined"
_LINK_DECLINED_EN_900 = _c(
    r"\b(?:don'?t|do\s+not|no\s+need\s+(?:to|for\s+you\s+to)|never|not\s+to|(?:can|could|would|will)\s+you\s+(?:please\s+)?not"
    r"|please\s+not|stop)\s+(?:(?:ever|please|just|even|bother\s+to|bother)\s+)*"
    r"(?:re-?send|send|give|text|e-?mail|forward|share)(?:ing)?\s+(?:(?:me|us|over)\s+)*(?:(?:the|a|that|any|another|your)\s+)?"
    r"(?:payment\s+|pay\s+)?link\b"
    r"|\b(?:no\s+need\s+for|(?:i|we)\s+(?:don'?t|do\s+not|won'?t)\s+need|(?:i|we)\s+don'?t\s+want)\s+(?:(?:the|a|that|any|another|your)\s+)?"
    r"(?:payment\s+|pay\s+)?link\b")
_LINK_HE_900 = r"(?:ה)?(?:קישור|לינק)(?![\w])"   # זהה ל-_LINK_880 (מוגדר בהמשך הקובץ)
_LINK_DECLINED_HE_900 = _c(
    r"(?<![\w])(?:ו|ש)?(?:אל|לא)\s+(?:תשלחו|תשלח|תשלחי|לשלוח)(?![\w])"
    r"(?:\s+(?:לי|לנו|אליי|אלי|אלינו|שוב\s+פעמ|שוב|עוד\s+פעמ|מחדש|בבקשה|עכשיו|עדיינ|כרגע)(?![\w]))*\s+(?:את\s+)?" + _LINK_HE_900
    + r"|(?<![\w])(?:אינ\s+(?:לי\s+|לנו\s+)?(?:צורכ|טעמ)|(?:אני\s+|אנחנו\s+)?לא\s+(?:צריכ|צריכה|צריכימ|רוצה|רוצימ))(?![\w])"
    r"(?:\s+(?:לשלוח|שתשלחו|לקבל)(?![\w]))?(?:\s+(?:לי|לנו)(?![\w]))?\s+(?:את\s+|ב)?" + _LINK_HE_900)
_LINK_DECLINED_COND_900 = _c(r"(?:\b(?:if|unless|until|why)\s+(?:you\s+)?|(?<![\w])(?:אמ|עד\s+ש|עד|כל\s+עוד|למה|מדוע)\s+(?:ש)?)$")


def link_declined_900(t: str) -> bool:
    """t מנורמל. True אם הלקוח ביקש לא לקבל את קישור התשלום (ציווי בשלילה / «אין צורך בקישור»), בלי תנאי לפניו
    ובלי בקשה חיובית לקישור במקום אחר בהודעה."""
    hit = False
    for rx in (_LINK_DECLINED_EN_900, _LINK_DECLINED_HE_900):
        for m in rx.finditer(t):
            if not _LINK_DECLINED_COND_900.search(t[:m.start()]):
                hit = True
                t = t[:m.start()] + " · " + t[m.end():]
                break
    return hit and not _link_request_880(t) and not RX[Intent.HOW_TO_PAY].search(t)


def _link_declined_gate_900(text: str, ctx: Context, d: Decision) -> Decision:
    link = ctx.payment_link
    if not link or not d.reply or link not in d.reply or Intent.HOW_TO_PAY in d.all_intents:
        return d
    tail = f" לתשלום: {link}"
    if tail not in d.reply or not link_declined_900(normalize(text or "")):
        return d
    # גבי עיצוב 23.12 (שארית 900 (א)): שורה לבעל העסק — כדי שעריכה של הטיוטה לא תחזיר את הקישור
    return replace(d, reply=d.reply.replace(tail, ""), tags=d.tags + (LINK_DECLINED_TAG,),
                   owner_summary=(d.owner_summary + " " if d.owner_summary else "") + LINK_DECLINED_LINE)


LINK_DECLINED_LINE = "🔗 ביקש/ה בלי קישור תשלום — הקישור הוסר מהמענה."


# מנהל 824 (נצפה ב-823): זמן הסיווג לינארי באורך ההודעה (~0.2 מ״ש לתו, רובו בתבניות של `_hits`), ולמייל נכנס אין
# תקרת אורך (`/webhooks/email`: עד 1MB) ⇒ מייל של 30K תווים ≈ 35 ש׳, 1MB ≈ דקות ארוכות — worker חסום על הודעה אחת.
# `/inbound` כבר חסום ב-4,000 תווים, ולכן זו התקרה גם כאן: עד 4,000 תווים — ביט-זהה לקודם.
# מעל התקרה לא מסווגים את ההודעה כולה: קוראים רק את ההתחלה ואת הסוף (≤ 4,000 תווים כל אחד, בלי שער 605 ובלי LLM —
# גם מזעור: מייל ארוך לא יוצא לסיווג בחו״ל), לוקחים את ההכרעה המחמירה מהשתיים, ו**רק מחמירים**:
# כרטיס לבעל העסק, שום דבר לא נשלח לבד, והתזכורות מושהות עד שבעל העסק קרא (האמצע לא נקרא — «הסר» או מצוקה
# יכולים להיות שם). השהיה קשה / הסרה שזוהו בהתחלה או בסוף נשארות כמו שהן. העבודה חסומה בקבוע: 2 קריאות.
LONG_MESSAGE_CHARS_824 = 4000
_LONG_EDGE_SLACK_824 = 200   # חיתוך על רווח, לא באמצע מילה


def _long_parts_824(text: str) -> tuple[str, str]:
    cap = LONG_MESSAGE_CHARS_824
    cut = cap
    for i in range(cap, cap - _LONG_EDGE_SLACK_824, -1):
        if text[i].isspace():
            cut = i
            break
    head = text[:cut]
    start = max(cut, len(text) - cap)
    if start > cut:
        for i in range(start, min(start + _LONG_EDGE_SLACK_824, len(text))):
            if text[i].isspace():
                start = i
                break
    return head, text[start:]


def _long_message_824(text: str, ctx: Context) -> Decision:
    head, tail = _long_parts_824(text)
    d = _respond_gated_824(head, ctx)
    if tail.strip():
        dt = _respond_gated_824(tail, ctx)
        if (_stop_rank(dt.stop), _esc_rank(dt.escalate)) > (_stop_rank(d.stop), _esc_rank(d.escalate)):
            d = dt
    tags = d.tags + ("partial_read",)
    note = (f"ההודעה ארוכה ({len(text):,} תווים) ולא נקראה במלואה — לקרוא את כולה לפני תשובה או חידוש תזכורות",)
    hold = {}
    if d.stop == Stop.NONE or (d.stop == Stop.PAUSE and d.pause_until is not None):
        # אין השהיה, או השהיה שמשתחררת לבד (הבטחה עם מועד) ⇒ השהיה עד הכרעת בעל העסק
        hold = {"stop": Stop.PAUSE, "pause_until": None, "next_state": State.AWAITING_OWNER}
        tags += ("long_message",)
    return replace(d, auto_send=False,
                   escalate=d.escalate if _esc_rank(d.escalate) >= _esc_rank(Escalation.NORMAL) else Escalation.NORMAL,
                   tags=tuple(dict.fromkeys(tags)), owner_actions=d.owner_actions + note, **hold)


# מנהל 815 · השורש המשותף ל-589 / 598 / 603 / 605: שאלת תשלום («איך משלמים?», «כמה אני חייבת?») לצד משפט שהמנוע
# **לא מסווג** ⇒ היה how_to_pay נקי: בלי כרטיס, וטיוטת קישור — המשפט השני נמחק, אף שלבדו היה מגיע לבעל העסק.
# רשת כללית (אחרי כל הכללים): בתשובת how_to_pay נקייה עוברים משפט-משפט; משפט שלבדו = unknown + כרטיס ⇒ גם ההודעה
# כולה מקבלת כרטיס עם הציטוט (הטיוטה נשארת, לא נשלחת לבד). העדפת ערוץ עצמה מטופלת קודם, ב-`channel_pref_605` של
# גבי מנוע (השהיה + הערוץ המבוקש, בלי קישור) — לכאן מגיע רק מה שאף כלל לא תפס. רק מחמיר: לא משנה כוונה ולא מוחק תשובה.
_SENT_SPLIT_605 = re.compile(r"(?<=[.!?\n\u05c3])\s*")


# מבקר 607 (DDDDDDDDDDDDDD): כתיב ה-SMS לא קובע אם הגילוי מגיע לבעל העסק. כשפיצול הנקודות לא מצא דבר, מנסים
# פיצול עדין יותר: (א) גם לפי פסיק / נקודה-פסיק / נקודתיים / מקף מוקף רווחים (לא בתוך מספר, «e-mail» או טלפון);
# (ב) בלי סימן בכלל — חיתוך לפני מילת שאלה («… כמה אני חייבת?», «… how do I pay?»): הזנב לבדו שאלת תשלום נקייה,
# והרישא לבדה unknown + כרטיס. רישא שהיא רק פתיח לשאלה («רציתי לשאול», «can you tell me») לא נספרת.
_CLAUSE_SPLIT_607 = re.compile(r"(?<=[.!?\n\u05c3;])\s*|(?<!\d),(?!\d)\s*|:\s+|\s+[-\u2013\u2014]+\s+")
_Q_OPEN_607 = re.compile(r"(?<![\w])(?=(?:ו)?(?:כמה|אי[ךכ]|איפה|מתי|לא[ןנ]|כיצד|אפשר|הא[םמ]|מה)(?![\w]))"
                         r"|\b(?=(?:and\s+)?(?:how|what|where|when|can|could|which)\b)", re.I)
_LEAD_IN_607 = re.compile(r"(?<![\w])(?:לשאול|לדעת|לברר|להבי[ןנ]|לבדוק|תגידו|תגיד|תגידי|שאלה|שואל\w*|תוכלו|אפשר|בבקשה|סליחה)(?![\w])"
                          r"|\b(?:ask\w*|know|tell|wonder\w*|question|check\w*|confirm|let\s+me|please|sorry|remind\s+me)\b", re.I)


# רעש ידוע שלא שווה כרטיס בפיצול העדין: ברכה, אישור, «קיבלתי את ההודעה», «אני לא זוכרת» — התאמה מלאה בלבד.
_BENIGN_607 = re.compile(
    r"(?:(?:שלו[םמ]|היי|הי|אהל[ןנ])(?:\s+(?:רב|לכ[םמ]|ל[ךכ]|ש[םמ]|לכול[םמ]))?|(?:בוקר|ערב|לילה)\s+טוב|צהריי[םמ]\s+טובי[םמ]|שבוע\s+טוב"
    r"|אי[ןנ]\s+בעיה|בסדר(?:\s+גמור)?|תודה(?:\s+רבה)?|אוקיי?(?:\s+תודה)?"
    r"|(?:(?:רק\s+)?(?:עכשיו\s+)?(?:קיבלתי|קיבלנו|ראיתי|ראינו))\s+(?:את\s+)?ה(?:הודעה|תזכורת|מייל|חשבונית|סמס|מסרו[ןנ])(?:\s+(?:שלכ[םמ]|עכשיו))?"
    r"|(?:אני\s+)?לא\s+(?:זוכר\w*|יודע\w*|בטוח\w*)"
    r"|(?:hi|hello|hey|hiya)(?:\s+(?:there|all|team|guys))?|good\s+(?:morning|afternoon|evening)"
    r"|ok(?:ay)?(?:\s+(?:thanks|thank\s+you))?|thanks(?:\s+a\s+lot)?|thank\s+you|no\s+problem|sure"
    r"|(?:i\s+)?(?:just\s+)?(?:got|received|saw|have)\s+(?:the|your|this)(?:\s+(?:message|invoice|reminder|text|e-?mail|sms))?"
    r"|just\s+saw\s+this|(?:i\s+)?(?:don'?t|do\s+not)\s+(?:remember|know)|(?:i'?m\s+)?not\s+sure)", re.I)


# מבקר 609 (FFFFFFFFFFFFFF): מילת פתיח / נימוס בתוך הפסוקית לא הופכת אותה לרעש. פסוקית עם פתיח היא רעש רק אם
# אחרי הסרת מילות הפתיח ומילות התפקוד לא נשארה אף מילת תוכן («רציתי לשאול», «can you tell me», «יש לי שאלה»);
# «סליחה יש לי לוקמיה» משאירה «לוקמיה» ⇒ לא רעש ⇒ כרטיס.
_FUNC_609 = frozenset("""
אני אנחנו את אתה אתמ אתנ רק רציתי רצינו רוצה רוצימ רוצות יש לי לנו זה זאת קטנה קצרה אחת עוד גמ אז פשוט בגלל בעצמ
אפשר אולי רגע שניה בקשר לגבי על של עמ את החשבונית חשבונית התשלומ תשלומ החוב חוב ההודעה הודעה התזכורת תזכורת שלכמ שלי
i i'm im i'd i've we we're you u me us my a an the to do did would could can will want wanted wanna like need needed
just quick one more also so and is it this that have had got was am are be about regarding on of for with your our
invoice payment bill balance debt message reminder text something thing
how what where when which why much if whether כמה איכ איפה מתי מה האמ אמ
""".split())


def _has_content_609(x: str) -> bool:
    for w in re.findall(r"[\w']+", x.lower()):
        w = normalize(w) or w
        if not (w in _FUNC_609 or (w[:1] in "וש" and w[1:] in _FUNC_609)):
            return True
    return False


# מבקר 611 (HHHHHHHHHHHHHH): רגרסיה של 609 — אחרי שמילת נימוס כבר לא מסתירה גילוי, התנצלות שגרתית על השעה / על
# העיכוב / על כך שלא ענו («סליחה על השעה», «sorry for the late reply», «סליחה שלא עניתי») הפכה ל«משפט שלא זוהה»
# ⇒ כל שאלת תשלום מנומסת = כרטיס. התנצלות כזו היא רעש — **בהתאמה מלאה בלבד**: כל מילה נוספת («סליחה שלא עניתי,
# הייתי באשפוז») שוברת את ההתאמה והפסוקית נבחנת כרגיל. וגם: רישא שמורכבת מכמה פסוקיות («שלום, רציתי לדעת») היא
# רעש רק אם **כל** פסוקית בה רעש.
_APOLOGY_611 = re.compile(
    r"(?:(?:אז\s+)?(?:סליחה|מצטערת?|מתנצלת?|אני\s+מצטערת?|אני\s+מתנצלת?)(?:\s+(?:מראש|מאוד|באמת))?"
    r"\s+(?:על\s+(?:השעה(?:\s+המאוחרת)?|האיחור|העיכוב|ההפרעה|הזמ[ןנ]|התשובה\s+המאוחרת|המענה\s+המאוחר|האיחור\s+בתשובה|העיכוב\s+בתשובה)"
    r"|ש(?:רק\s+עכשיו\s+(?:אני\s+)?(?:עונה|חוזרת?|רואה|כותבת?)(?:\s+אליכ[םמ])?"
    r"|לא\s+(?:עניתי|חזרתי|הגבתי|ראיתי)(?:\s+(?:לכ[םמ]|אליכ[םמ]|ל[ךכ]|אלי[ךכ]))?(?:\s+(?:קוד[םמ]|עד\s+עכשיו|בזמ[ןנ]|מוקד[םמ]\s+יותר))?"
    r"|פספסתי\s+את\s+ה(?:הודעה|תזכורת|שיחה|סמס|מייל)(?:\s+שלכ[םמ])?))"
    r"|(?:(?:i'?m\s+|i\s+am\s+)?(?:so\s+|very\s+|really\s+)?sorry|(?:my\s+)?apologies|i\s+apologi[sz]e)\s+"
    r"(?:(?:for|about)\s+(?:the|my)\s+(?:(?:late|delayed|slow)\s+(?:reply|response|answer|hour)|delay|hour|late\s+(?:text|message))"
    r"|(?:that\s+)?i\s+(?:missed|only\s+just\s+saw|just\s+saw)\s+(?:your|the|this)\s+(?:text|message|call|reminder|e-?mail|sms)"
    r"|(?:that\s+)?i\s+(?:didn'?t|did\s+not)\s+(?:reply|answer|respond|get\s+back(?:\s+to\s+you)?|see\s+(?:this|it|your\s+(?:text|message)))"
    r"(?:\s+(?:sooner|earlier|before|in\s+time|until\s+now))?"
    r"|for\s+(?:not\s+(?:replying|answering|responding|getting\s+back(?:\s+to\s+you)?)|(?:the\s+)?(?:late|delayed|slow)\s+(?:reply|response))"
    r"(?:\s+(?:sooner|earlier))?))", re.I)
_GREET_611 = re.compile(r"^(?:שלו[םמ]|היי|הי|אהל[ןנ]|hi|hello|hey)\s+(?:(?:רב|there)\s+)?", re.I)
_PART_SPLIT_611 = re.compile(r"(?<=[.!?\n\u05c3;])\s*|(?<!\d),(?!\d)\s*|\s+[-\u2013\u2014]+\s+")


# מבקר 612 (IIIIIIIIIIIIII): רשימת הניסוחים של 611 לא נסגרת — «sorry it took me so long», «סליחה שלא חזרתי אלייך»,
# «sorry to bother you», «סליחה על ההטרדה» נשארו כרטיס. במקום עוד ניסוחים: הרכבה מבנית — פתיח התנצלות + עד 9
# מילים ש**כולן** מאוצר מילים סגור של «התנצלות על עצם הפנייה / העיתוי / אי-המענה». מילה אחת מחוץ לאוצר («אשפוז»,
# «husband», «בתשלום», «יותר») ⇒ לא רעש, והפסוקית נבחנת כרגיל. האוצר בכוונה בלי מילות תשלום / חוב / מצב אישי.
_APOLOGY_OPEN_612 = re.compile(
    r"^(?:אז\s+)?(?:(?:אני\s+)?(?:סליחה|מצטערת?|מתנצלת?)(?:\s+(?:מראש|מאוד|באמת|ממש))?"
    r"|(?:i'?m\s+|i\s+am\s+)?(?:so\s+|very\s+|really\s+)?sorry|(?:my\s+)?apologies|i\s+apologi[sz]e)(?![\w'])", re.I)
_APOLOGY_VOCAB_612 = frozenset(w for raw in """
על כך ש שלא לא רק עכשיו אני שאני השעה המאוחרת האיחור העיכוב ההפרעה ההטרדה הזמן התשובה המענה המאוחר בתשובה במענה
עניתי חזרתי הגבתי ראיתי כתבתי כותבת כותב עונה חוזרת חוזר רואה מגיבה מגיב לכם אליכם לך אליך אלייך קודם עד בזמן מוקדם
מטרידה מטריד מפריעה מפריע שוב מאוחר בשעה כזו כזאת לקח לי הרבה זמן פספסתי את ההודעה התזכורת השיחה הסמס המייל שלכם
for about the my late delayed slow reply response answer hour delay text message call reminder email e mail sms that
i i'm im missed only just saw didn't didnt did not reply answer respond get getting back to you see this it your sooner
earlier before in time until now replying answering responding took me so long bother bothering disturb disturbing
again writing texting messaging at such an wait
""".split() for w in (raw, normalize(raw) or raw))


def _apology_612(core: str) -> bool:
    m = _APOLOGY_OPEN_612.match(core)
    if not m:
        return False
    words = re.findall(r"[\w']+", core[m.end():].lower())

    def known(w: str) -> bool:
        forms = (w, normalize(w) or w)
        return any(f in _APOLOGY_VOCAB_612 or (f[:1] == "ש" and f[1:] in _APOLOGY_VOCAB_612) for f in forms)

    return 1 <= len(words) <= 9 and all(known(w) for w in words)


def _noise_one_611(x: str) -> bool:
    # מנהל 826: גם רווח לבן בקצוות — רישא שנחתכה לפני שאלה נגמרת ב-«\n» («אין בעיה\nכמה אני חייבת?»), והתאמה מלאה נכשלה.
    core = x.strip(" \t\r\n,;:.!?-\u2013\u2014")
    bare = _GREET_611.sub("", core)
    if _BENIGN_607.fullmatch(core) or _APOLOGY_611.fullmatch(bare) or _apology_612(bare):
        return True
    if not _LEAD_IN_607.search(x):
        return False
    return not _has_content_609(_LEAD_IN_607.sub(" ", x))


def _noise_607(x: str) -> bool:
    if _noise_one_611(x):
        return True
    parts = [p for p in (q.strip() for q in _PART_SPLIT_611.split(x)) if p and re.search(r"\w", p)]
    return len(parts) > 1 and all(_noise_one_611(p) for p in parts)


# מבקר 613 (JJJJJJJJJJJJJJ): השער קורא ל-`respond()` על כל פסוקית / רישא / זנב, ו-`respond()` הריץ שוב את אותו שער
# על החלק ⇒ הזמן הוכפל בכל פסיק («כמה אני חייבת, » × 10 ≈ 40 ש׳, ו-`svc.inbound` חסום לאותו זמן). התיקון:
# (א) השער רץ רק על ההודעה העליונה — בבדיקת חלק הוא לא רץ שוב. חלק נבדק רק לשתי שאלות: «לבדו unknown + כרטיס?»
#     (השער לא נוגע ב-unknown) ו«לבדו שאלת תשלום נקייה?». בלי השער הפנימי חלק שהיה מקבל כרטיס פנימי נחשב נקי
#     ⇒ ממשיכים לבדוק את החלק השני ⇒ לכל היותר **יותר** כרטיסים, לעולם לא פחות. (ב) זיכרון לכל הודעה: חלק שחוזר
#     מוכרע פעם אחת. מספר הקריאות חסום עכשיו בקבוע (≤ 6 + 6 פסוקיות, ≤ 4 + 4 חיתוכים × 2), בלי רקורסיה.
# ContextVar ⇒ כל thread / משימה עם זיכרון משלה, והוא נמחק בסוף ההודעה.
_GATE_MEMO_613: ContextVar[dict[str, Decision] | None] = ContextVar("unread_gate_memo_613", default=None)


def _solo_613(x: str, ctx: Context) -> Decision:
    memo = _GATE_MEMO_613.get()
    if memo is None:
        return respond(x, ctx)
    d = memo.get(x)
    if d is None:
        d = memo[x] = respond(x, ctx)
    return d


# מבקר 614 (KKKKKKKKKKKKKK): השער רץ רק על 2–6 חלקים ⇒ SMS טבעי של 7 משפטים קצרים («שלום. קיבלתי את ההודעה. תודה.
# אני בדיאליזה. כמה אני חייבת? איך משלמים? איפה הקישור?») יצא how_to_pay נקי — הגילוי נעלם רק כי נכתבו יותר משפטים.
# עכשיו: בודקים כל חלק **שונה** (חלק שחוזר נספר פעם אחת — 613), עד 20 חלקים. יותר מ-20 חלקים שונים ⇒ לא מדלגים
# בשקט: כרטיס «לא כל המשפטים נבדקו». העבודה נשארת חסומה: ההודעה כולה ≤ 4,000 תווים (824), וסכום אורכי החלקים ≤ אורכה.
_MAX_PARTS_614 = 20
_TOO_MANY_614 = "\x00too_many_parts_614"


def _unread_among_605(sents: list[str], ctx: Context) -> list[str]:
    if len(sents) < 2:
        return []
    distinct = list(dict.fromkeys(sents))
    parts = [x for x in distinct if len(re.findall(r"\w+", x)) >= 2]
    if len(parts) > _MAX_PARTS_614:
        return [_TOO_MANY_614]
    out = []
    for x in parts:
        solo = _solo_613(x, ctx)
        if solo.intent == Intent.UNKNOWN and solo.escalate != Escalation.NONE:
            out.append(x)
    return out if len(out) < len(distinct) else []


def _unread_before_question_607(folded: str, ctx: Context) -> list[str]:
    for m in list(_Q_OPEN_607.finditer(folded))[:4]:
        head, tail = folded[:m.start()].strip(" ,;:-\u2013\u2014"), folded[m.start():].strip()
        if len(re.findall(r"\w+", head)) < 2 or _noise_607(head):
            continue
        q = _solo_613(tail, ctx)
        if q.intent != Intent.HOW_TO_PAY or q.escalate != Escalation.NONE:
            continue
        solo = _solo_613(head, ctx)
        if solo.intent == Intent.UNKNOWN and solo.escalate != Escalation.NONE:
            return [head]
    return []


# מבקר 609: השאלה **לפני** הגילוי, בלי סימן («כמה אני חייבת אני בדיאליזה», «how do I pay I'm on dialysis»).
# חותכים רק לפני פתיחת משפט חדש בגוף ראשון — זנב רגיל של שאלה («… על החשבונית האחרונה») לא נחתך.
_STMT_OPEN_609 = re.compile(r"(?<![\w])(?=(?:ו)?(?:אני|אנחנו|יש\s+לי|אי[ןנ]\s+לי|יש\s+לנו)(?![\w]))"
                            r"|\b(?=(?:and\s+)?(?:i'?m|i\s+am|i'?ve|i\s+have|i\s+had|i\s+was|we'?re|we\s+are|we\s+have)\b)", re.I)


def _unread_after_question_609(folded: str, ctx: Context) -> list[str]:
    for m in list(_STMT_OPEN_609.finditer(folded))[:4]:
        head, tail = folded[:m.start()].strip(" ,;:-\u2013\u2014"), folded[m.start():].strip(" ,;:.!?-\u2013\u2014")
        if len(re.findall(r"\w+", head)) < 2 or len(re.findall(r"\w+", tail)) < 2 or _noise_607(tail) or not _has_content_609(tail):
            continue
        q = _solo_613(head, ctx)
        if q.intent != Intent.HOW_TO_PAY or q.escalate != Escalation.NONE:
            continue
        solo = _solo_613(tail, ctx)
        if solo.intent == Intent.UNKNOWN and solo.escalate != Escalation.NONE:
            return [tail]
    return []


def _unread_sentences_605(text: str, ctx: Context) -> list[str]:
    folded = _fold(text or "")
    sents = [x.strip() for x in _SENT_SPLIT_605.split(folded) if x and x.strip()]
    out = _unread_among_605(sents, ctx)
    if out == [_TOO_MANY_614]:
        return out
    # מבקר 615 (LLLLLLLLLLLLLL): מסנן הרעש חל רק במסלול הפסוקיות (פסיק) ⇒ «סליחה על השעה. כמה אני חייבת?» קיבל
    # כרטיס ואותו טקסט עם פסיק לא. נקודה במקום פסיק לא משנה את התוכן — אותו מסנן בשני המסלולים. משפט שאינו רעש
    # («יש לי לוקמיה.») ממשיך להגיע לבעל העסק.
    out = [x for x in out if not _noise_607(x)]
    if out:
        return out
    clauses = [x.strip() for x in _CLAUSE_SPLIT_607.split(folded) if x and x.strip()]
    if len(clauses) > len(sents):
        out = _unread_among_605(clauses, ctx)
        if out == [_TOO_MANY_614]:
            return out
        out = [x for x in out if not _noise_607(x)]
        if out:
            return out
    return _unread_before_question_607(folded, ctx) or _unread_after_question_609(folded, ctx)


# מבקר 617 (NNNNNNNNNNNNNN 🔴): השער ספר רק חלק שלבדו UNKNOWN. חלק שלבדו DISTRESS + URGENT («I'm depressed»,
# «I can't take it anymore», «אני לא יכולה יותר» — תבניות שמזוהות רק כמשפט שלם, כדי לא לבלוע «לא יכול יותר מ-300»)
# לא נספר ⇒ «I'm depressed, how do I pay?» יצא how_to_pay נקי, בלי כרטיס ובלי התראה דחופה. עכשיו: חלק שלבדו
# מצוקה דחופה מכריע את ההודעה כולה — אותה החלטה כמו למצוקה לבדה (השהיה + דחוף + «לא לדבר על כסף»), עם שאלת התשלום
# ככוונה משנית, כמו «אני בדיכאון, כמה אני חייבת?». החלקים = אותם חיתוכים של השער (משפטים, פסוקיות, רישא לפני מילת
# שאלה, זנב אחרי פתיחת משפט בגוף ראשון), עד _MAX_PARTS_614 חלקים שונים; הזיכרון של 613 משותף ⇒ בלי קריאות כפולות.
# רק מחמיר: רץ רק כשההודעה כולה יצאה שאלת תשלום נקייה. מוגבל ל-DISTRESS — שאר הכוונות המגינות לא נבדקו כאן.
DISTRESS_PART_TAG_617 = "distress_part"


def _gate_parts_617(folded: str) -> list[str]:
    parts = [x.strip() for x in _SENT_SPLIT_605.split(folded) if x and x.strip()]
    parts += [x.strip() for x in _CLAUSE_SPLIT_607.split(folded) if x and x.strip()]
    for m in list(_Q_OPEN_607.finditer(folded))[:4]:
        parts.append(folded[:m.start()].strip(" ,;:-\u2013\u2014"))
    for m in list(_STMT_OPEN_609.finditer(folded))[:4]:
        parts.append(folded[m.start():].strip(" ,;:.!?-\u2013\u2014"))
    full = folded.strip()
    return [x for x in dict.fromkeys(parts) if x and x != full and re.search(r"\w", x)][:_MAX_PARTS_614]


# «I cant take this anymore, the app keeps crashing, how do I pay?» (מלכודת של מבקר 111): «לא יכול יותר» / «can't take
# it anymore» בלי מילת מצוקה מפורשת הוא דו-משמעי — משפט נוסף בהודעה יכול להסביר שמדובר בתסכול מהאפליקציה.
# לכן: מילה מפורשת (דיכאון / מצוקה / depressed / distress) מכריעה תמיד; ניסוח דו-משמעי מכריע רק כשכל שאר ההודעה היא
# שאלת תשלום נקייה. אחרת לא מתעלמים: כרטיס רגיל לבעל העסק עם הציטוט (לעולם לא פחות מכרטיס).
_EXPLICIT_DISTRESS_617 = re.compile(r"דיכאו[ןנ]|מצוקה|depress|distress", re.I)


def _rest_is_clean_question_617(folded: str, part: str, ctx: Context) -> bool:
    rest = folded.replace(part, " ", 1).strip(" ,;:.!?-\u2013\u2014\n")
    if not re.search(r"\w", rest):
        return True
    q = _solo_613(rest, ctx)
    return q.intent == Intent.HOW_TO_PAY and q.escalate == Escalation.NONE and not _unread_sentences_605(rest, ctx)


def _distress_part_617(text: str, ctx: Context) -> tuple[Decision | None, str | None]:
    """(החלטת המצוקה שמכריעה, None) · (None, ציטוט דו-משמעי שמקבל כרטיס רגיל) · (None, None)."""
    folded = _fold(text or "")
    ambiguous = None
    for x in _gate_parts_617(folded):
        solo = _solo_613(x, ctx)
        if solo.intent != Intent.DISTRESS or solo.escalate != Escalation.URGENT:
            continue
        if _EXPLICIT_DISTRESS_617.search(x) or _rest_is_clean_question_617(folded, x, ctx):
            return solo, None
        ambiguous = ambiguous or x
    return None, ambiguous


def _unread_sentence_gate_605(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent != Intent.HOW_TO_PAY or d.escalate != Escalation.NONE or d.stop != Stop.NONE or d.secondary:
        return d
    if _GATE_MEMO_613.get() is not None:
        return d    # בדיקת חלק מתוך השער עצמו: לא מריצים אותו שוב (מבקר 613)
    token = _GATE_MEMO_613.set({})
    try:
        distress, ambiguous = _distress_part_617(text, ctx)
        unread = [] if distress is not None else _unread_sentences_605(text, ctx)
        if ambiguous and unread != [_TOO_MANY_614] and ambiguous not in unread:
            unread = [ambiguous, *unread]
    finally:
        _GATE_MEMO_613.reset(token)
    if distress is not None:
        return replace(distress, secondary=tuple(dict.fromkeys(distress.secondary + (Intent.HOW_TO_PAY,))),
                       auto_send=False, tags=tuple(dict.fromkeys(distress.tags + (DISTRESS_PART_TAG_617,))))
    if not unread:
        return d
    if unread == [_TOO_MANY_614]:
        return replace(d, escalate=Escalation.NORMAL, auto_send=False,
                       tags=tuple(dict.fromkeys(d.tags + ("unread_sentence", "many_sentences"))),
                       owner_actions=d.owner_actions + (
                           f"בהודעה יותר מ-{_MAX_PARTS_614} משפטים — לא כולם נבדקו אחד-אחד; "
                           "לקרוא לפני ששולחים את התשובה",))
    quote = " / ".join(f"«{_clip(x, 120)}»" for x in unread[:3])
    return replace(d, escalate=Escalation.NORMAL, auto_send=False,
                   tags=tuple(dict.fromkeys(d.tags + ("unread_sentence",))),
                   owner_actions=d.owner_actions + (
                       f"בהודעה יש גם משפט שלא זוהה: {quote} — לקרוא לפני ששולחים את התשובה",))


# מבקר 728: הזדהות כקרוב/ה («אני הבת של דנה», «I'm Dana's son», «her daughter here») + הבטחה בגוף שלישי.
_KIN_REL_728 = r"(?:בת|בנ|בעל|אישה|אשה|אח|אחות|אבא|אמא|אב|אמ|נכד|נכדה|גיס|גיסה|שותפ|שותפה|חבר|חברה|שכנ|שכנה)"
_KIN_SELF_728 = (r"(?<![\w])(?:אני|כאנ|פה|מדבר\w*|כותב\w*)\s+(?:ה)?" + _KIN_REL_728 + r"\s+(?:של|שלה|שלו)(?![\w])"
                 r"|(?<![\w])אני\s+(?:בעלה|אשתו|בנה|בנו|בתה|בתו|אחיה|אחיו|אחותה|אחותו|אמה|אמו|אביה|אביו)(?![\w])"
                 r"|\b(?:i'?m|i\s+am|this\s+is|it'?s)\s+(?:[a-z]+'s|her|his|their)\s+(?:son|daughter|husband|wife|brother|sister|mother|mom|father|dad"
                 r"|partner|grandson|granddaughter|niece|nephew)\b"
                 r"|\b(?:her|his|[a-z]+'s)\s+(?:son|daughter|husband|wife|brother|sister|mother|mom|father|dad|partner)\s+here\b")
def _not_debtor_named_762(t: str, ctx: Context) -> bool:
    """משפט 22.12 §2 G-1: «זו לא דנה» / «this isn't Dana» — העונה מכחיש/ה שהוא/היא החייב/ת בשמו/ה הפרטי, בלי «אני»
    (שם — WRONG_PERSON). צד שלישי ⇒ אותו דין כמו קרוב/ה מזדהה."""
    first = normalize((ctx.customer_name or "").split()[0]) if (ctx.customer_name or "").split() else ""
    if len(first) < 2:
        return False
    f = re.escape(first)
    return bool(_s(r"(?<![\w])(?:זו|זה|זאת|פה|כאנ)\s+לא\s+(?:ה)?" + f + r"(?![\w])", t)
                or re.search(r"\b(?:this|it)\s+(?:is\s*n'?t|is\s+not|'?s\s+not)\s+" + f + r"\b", t))


# מבקר 762: קרוב/ה עונה ומזדהה גם בלי הבטחה — «זו לא דנה, זו אמא שלה», «זה הבעל של דנה», «אני אחותה של דנה»
_KIN_SELF_762 = (_KIN_SELF_728
                 + r"|(?<![\w])(?:זו|זה|זאת|כאנ|פה|מדבר|מדברת|כותב|כותבת)\s+(?:ה)?" + _KIN_REL_728 + r"\s+(?:של|שלה|שלו)(?![\w])"
                 r"|(?<![\w])(?:אני|זו|זה|זאת)\s+(?:בעלה|אשתו|בנה|בנו|בתה|בתו|אחיה|אחיו|אחותה|אחותו|אמה|אמו|אביה|אביו)(?![\w])"
                 r"|\b(?:this\s+is|it'?s|i'?m|i\s+am)\s+(?:[a-z]+'s|her|his|their)\s+(?:mum|mother-in-law|father-in-law|grandmother"
                 r"|grandma|grandfather|grandpa|aunt|uncle|cousin|son-in-law|daughter-in-law)\b")
_KIN_RELAY_728 = (r"(?<![\w])(?:היא|הוא)\s+(?:כבר\s+)?(?:תשלמ|ישלמ|תעביר|יעביר|תסדיר|יסדיר)(?![\w])"
                  r"|\b(?:she|he)(?:'ll|\s+will|\s+is\s+going\s+to|\s+can)\s+(?:\w+\s+)?pay\b|\bshe\s+asked\s+me\s+to\s+tell\s+you\b")


def _respond_core(text: str, ctx: Context, *, llm: LLMClassifier | None = None,
                  drafter: LLMDrafter | None = None) -> Decision:
    text = _fold(text)
    sk = _skeleton(_INVIS.sub("", text or ""))
    if sk != text and _BARE_STOP_SK.fullmatch(sk):
        # מנהל 284: הודעה שכולה «СТОР» (אותיות רוסיות שנראות לטיניות) — רק מחמיר: מתייחסים כ-STOP
        text = sk
    t = normalize(text)
    lang = foreign_language(text)
    if lang:
        # ערבית/רוסית: אין הבטחת תמיכה — עוצרים אוטומציה ומעבירים לבעל העסק, בלי ניחוש ובלי LLM
        return _foreign(lang, text, ctx)
    intents = detect(text, ctx)
    # רצפת הגנה: תבניות מגינות שנתפסו בטקסט הגולמי לפני עידונים (חוקי discard)
    raw_protective = {it for it in _FLOOR_INTENTS if _hits(RX[it], t, negatable=it in NEGATABLE)}
    confidence = "rules"
    if intents == [Intent.UNKNOWN] and llm is not None and t:
        try:
            got = Intent(str(llm.classify(redact_for_llm(text, ctx))).strip().lower())
            # ה-LLM לא יכול לבחור כוונות מבוססות-הקשר או "תודה" שמשתיקה את בעל העסק
            if got not in STATEFUL and got != Intent.THANKS:
                intents, confidence = [got], "llm"
        except Exception as exc:  # noqa: BLE001 — LLM שבור ⇒ נשארים ב-UNKNOWN
            log.warning("llm classify failed: %s", exc)
    if intents == [Intent.UNKNOWN]:
        confidence = "none"
    d = _decide(t, intents, ctx)
    dropped = raw_protective - set(d.all_intents)
    if dropped and t:
        # שורש משותף לרגרסיות (critic 80/88/91): עידון הוריד כוונה מגינה ולא בא דבר במקומה ⇒ לפחות השהיה + כרטיס
        names = ", ".join(sorted(i.value for i in dropped))
        # critic סבב 93 🟡: לקוח שרוצה לשלם (קישור/הבטחה) ושנפל אצלו רק אזכור עו"ד/מחלוקת ⇒ כרטיס בלי השהיה.
        # הסרה/מספר שגוי/קטין/מצוקה שנפלו ⇒ תמיד השהיה.
        payer_only = d.intent in (Intent.HOW_TO_PAY, Intent.PROMISE) and dropped <= {Intent.LEGAL, Intent.DISPUTE}
        # מבקר 443 YYYYYYY (הכרעת Grok): תיקון פרט אישי — נפלה רק «מחלוקת» ⇒ כרטיס, בלי לעצור את הגבייה
        detail_only = "detail_correction" in d.tags and (
            dropped <= {Intent.DISPUTE}
            # מנהל 696 · GGGGGGGG: «תמחקו את הכתובת הישנה שלי» — נפלה «הסרה» רק בגלל הפרט הישן ⇒ כרטיס ✏️ בלי השהיה
            or dropped <= {Intent.DISPUTE, Intent.OPT_OUT} and _s(_OLD_DETAIL_DEL, t))
        d = replace(
            d, stop=d.stop if (d.stop != Stop.NONE or payer_only or detail_only) else Stop.PAUSE,
            escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
            # משפט 8.12 §3ג (מנהל 680): ספק מי מחזיק בטלפון ⇒ שום תשובה לא יוצאת לבד (גילוי לזר). ער״ן לא מושפעת —
            # יוצאת דרך CRISIS_TAG (inbox._send_crisis), לא דרך auto_send.
            auto_send=False,
            tags=d.tags + ("protective_floor",),
            # מנהל 688: בכרטיס ✏️ «זו לא מחלוקת» — בלי שורת «סימן ל-dispute» שסותרת אותו
            owner_actions=d.owner_actions + (() if detail_only else
                                             (f"לבדוק: בהודעה יש סימן ל-{names} שהמנוע לא אישר — להחליט אם לעצור",)))
    if t and d.stop == Stop.NONE and (_HE_WINDOW_CLAUSE.search(t) or _POS_WINDOW_739.search(t)):
        # מנהל 804 (ג): «אל תפנו אליי לפני ראשון» — בקשה זמנית בעברית ⇒ לא ממשיכים לשלוח בתוך החלון: השהיה + כרטיס
        d = replace(d, stop=Stop.PAUSE, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
                    tags=d.tags + ("time_window",),
                    owner_actions=d.owner_actions
                    + ("הלקוח/ה ביקש/ה שלא לפנות בזמן מסוים — התזכורות הושהו; להחליט מתי לחדש",))
    if t and d.stop == Stop.NONE and d.intent in (Intent.UNKNOWN, Intent.THANKS) and _no_call_kind(t) == "qualified":
        # תצפית 806 (ג): «don't call me at work» / «אל תתקשרו אליי בלילה» — אותו דין של «don't call me», והכרטיס אומר
        # שהבקשה מוגבלת במקום/זמן (אולי מספיק לשנות שעה, לא להסיר)
        d = replace(d, stop=Stop.PAUSE, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
                    tags=d.tags + ("no_call",),
                    owner_actions=d.owner_actions
                    + ("הלקוח/ה ביקש/ה שלא יתקשרו בזמן / מקום מסוים — התזכורות הושהו; להחליט אם לשנות שעה / ערוץ או לחדש",))
    if t and d.stop == Stop.NONE and d.intent in (Intent.UNKNOWN, Intent.THANKS) and _no_call_only(t):
        # מנהל 806 (הכרעה על תצפית 804): «don't call me» / «אל תתקשרו אליי» לבדו — גבי לא מתקשר, אז לא ברור אם הכוונה
        # לשיחות של בעל העסק או «אל תפנו אליי» בכלל. לא מסירים לצמיתות על ניחוש ולא ממשיכים לשלוח על ניחוש:
        # השהיה + כרטיס, ואדם מכריע. «don't call me, text me» (נשאר תוכן מעבר לבקשה) ⇒ ללא שינוי.
        # «do not call this number, thanks» ⇒ היה thanks («אישר/ה קבלה», בלי כרטיס) — הבקשה נבלעה; עכשיו אותו דין.
        d = replace(d, stop=Stop.PAUSE, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
                    tags=d.tags + ("no_call",),
                    owner_actions=d.owner_actions
                    + ("הלקוח/ה ביקש/ה שלא יתקשרו — התזכורות הושהו; להחליט אם להמשיך ב-SMS / מייל או להסיר",))
    if t and d.stop == Stop.NONE and d.intent in (Intent.UNKNOWN, Intent.THANKS) \
            and (_HE_HARASS_SITUATIONAL.search(t) or _HE_HARASS_COMPLAINT.search(t)):
        # מנהל 807: «אל תטרידו אותי בעבודה» / «למה אתם מטרידים אותי» / «זו הטרדה» — תלונה על הפניות בלי בקשת הסרה נקייה.
        # לא ממשיכים לשלוח למי שאמר שזה מטריד אותו, ולא מסירים לצמיתות על ניחוש ⇒ השהיה + כרטיס, בלי תשובה אוטומטית.
        d = replace(d, stop=Stop.PAUSE, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
                    tags=d.tags + ("harass_complaint",),
                    owner_actions=d.owner_actions
                    + ("הלקוח/ה כתב/ה שהפניות מטרידות אותו/ה — התזכורות הושהו; להחליט אם להסיר, לשנות שעה / ערוץ או לחדש",))
    if t and d.intent in (Intent.THANKS, Intent.PROMISE) and "detail_correction" not in d.tags \
            and _detail_fix_only(t, ctx):
        # מנהל 688: «הכתובת שלי אצלכם לא נכונה, תתקנו בבקשה תודה» ⇒ thanks («אישר/ה קבלה», בלי כרטיס) ו«…, אשלם מחר» ⇒
        # הבטחה — בקשת התיקון (הגנת הפרטיות §14, עד 30 יום) נבלעה. ההבטחה/התודה נשמרות; מתווסף כרטיס ✏️, לא מחלוקת.
        d = replace(d, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
                    tags=d.tags + ("detail_correction",),
                    owner_summary=f"✏️ ביקש/ה גם לתקן פרט אישי (לא מחלוקת על החוב). {d.owner_summary}",
                    owner_actions=d.owner_actions + (
                        "לעדכן את הפרט ברשומות (בקשת תיקון — חוק הגנת הפרטיות §14, עד 30 יום) ולאשר ללקוח",))
    if t and d.intent == Intent.PROMISE and _promise_hostile_tail(t):
        # מבקר סבב 159: «when I get paid then I'm done with you people», «…on the 10th I'm cancelling the lessons»,
        # «…I promise nothing», «כשאקבל משכורת אני מבטל את החוג» ⇒ הבטחה שקטה (טיוטת «עד איזה תאריך?» בלי כרטיס),
        # כשאותו המשך לבד היה מגיע לבעלים. ההבטחה נשמרת, אבל בעל העסק רואה כרטיס עם ההמשך.
        d = replace(d, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
                    tags=d.tags + ("promise_hostile_tail",),
                    owner_actions=d.owner_actions + ("בהודעה יש גם ביטול/עוינות/«לא מבטיח» — לקרוא לפני שממשיכים",))
    if t and d.intent == Intent.PROMISE and _s(_KIN_SELF_728, t) and _s(_KIN_RELAY_728, t):
        # מבקר 728 (עקרון 642): הכותב/ת מזדהה כקרוב/ה ומוסר/ת שהחייב/ת ישלם/תשלם — זו לא הבטחה של החייב/ת עצמו/ה.
        # לא רושמים מועד בשמו/ה ולא שולחים אישור-הבטחה; כרטיס לבעל העסק עם המועד שנמסר.
        _rel = (d.owner_summary or "").split("ההודעה:")
        _when = f" (נמסר מועד: {d.promise_date.day}.{d.promise_date.month})" if d.promise_date else ""
        d = replace(d, intent=Intent.UNKNOWN, secondary=tuple(dict.fromkeys((Intent.PROMISE,) + d.secondary)),
                    promise_date=None, requested_date=None, reply=None, auto_send=False,
                    next_state=State.AWAITING_OWNER, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                    tags=d.tags + ("kin_relayed_promise",),
                    owner_summary=(f"👪 מי שהזדהה כקרוב/ה של {ctx.customer_name or 'הלקוח/ה'} מסר/ה שהוא/היא ישלם/תשלם{_when} — "
                                   f"זו לא הבטחה של הלקוח/ה עצמו/ה. " + ("ההודעה:" + _rel[1] if len(_rel) > 1 else "")),
                    owner_actions=d.owner_actions + ("לאמת את ההבטחה מול הלקוח/ה עצמו/ה לפני שרושמים מועד",))
    if t and "kin_relayed_promise" not in d.tags and CRISIS_TAG not in d.tags and d.intent != Intent.WRONG_PERSON \
            and (_s(_KIN_SELF_762, t) or _not_debtor_named_762(t, ctx)):
        # מבקר 762 (הוראת ראש-הצוות 22.12): קרוב/ה עונה במספר («זו לא דנה, זו אמא שלה») — לא החייב/ת. אפס גילוי חוב לצד
        # שלישי: שום תשובה אוטומטית (גם לא «איך משלמים» / «כמה»), התזכורות מושהות מיד (לא PERMANENT — ייתכן שזה
        # מספר משותף של המשפחה; המספר לא נחסם), כרטיס לבעל העסק לברר את המספר הנכון.
        d = replace(d, stop=d.stop if d.stop != Stop.NONE else Stop.PAUSE, reply=None, auto_send=False,
                    next_state=State.AWAITING_OWNER, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                    tags=d.tags + ("kin_answering",),
                    owner_summary=(f"👪 ענה/תה במספר של {ctx.customer_name or 'הלקוח/ה'} מי שהזדהה כקרוב/ה — לא הלקוח/ה. "
                                   "התזכורות הושהו ולא נשלחה תשובה (בלי פרטי חוב לצד שלישי). " + (d.owner_summary or "")),
                    owner_actions=d.owner_actions + (
                        "לברר מול הלקוח/ה עצמו/ה את מספר הקשר הנכון — לא למסור פרטי חוב לקרוב/ה",))
    if t and d.intent == Intent.PROMISE and _s(_NEVER_HEDGE, t):
        # מנהל 513: «…, אולי אף פעם» / «…, maybe never» — הלקוח ביטל את ההבטחה באותה הודעה ⇒ לא רושמים מועד
        d = replace(d, intent=Intent.UNKNOWN, secondary=tuple(dict.fromkeys((Intent.PROMISE,) + d.secondary)),
                    promise_date=None, requested_date=None, pause_until=None, reply=None, auto_send=False,
                    next_state=State.AWAITING_OWNER, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                    tags=d.tags + ("promise_never_hedge",),
                    owner_actions=d.owner_actions + ("ההבטחה מסויגת («אולי אף פעם») — לא נרשם מועד; לברר אישית",))
    if t and Intent.DISPUTE not in d.all_intents and _hits(_C133_DISPUTE, t) and _C133_VETO.search(t):
        # המשך לסבב 134: הווטו מונע מחלוקת-שווא **דחופה** («will pay» / «אשלם» / «כרטיס»), אבל תלונה אמיתית
        # באותה הודעה («I will pay but the technician never came») נבלעה — הבטחה בלי כרטיס. בלי מחלוקת ובלי
        # השהיה נוספת: רק כרטיס רגיל לבעל העסק עם התלונה.
        d = replace(
            d, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), auto_send=False,
            tags=d.tags + ("complaint_with_payment",),
            owner_actions=d.owner_actions + ("הלקוח/ה מזכיר/ה תלונה על השירות/המוצר — לבדוק לפני שממשיכים",))
    if {Intent.OPT_OUT, Intent.WRONG_PERSON} <= set(d.all_intents):
        # הכרעת ראש צוות 19.11 (qa19 q19-09/11): «wrong number, stop texting me» = **שני הדברים**: מספר שגוי לצמיתות
        # (הכתובת יוצאת מהחייב, ההשפעות של wrong_person ב-inbox) + בקשת הסרה מתועדת + כרטיס לבעל העסק לעדכון מספר.
        # ספק ⇒ המחמיר מנצח ⇒ **לא שולחים** כלום (גם לא «הבקשה התקבלה» לזר).
        sec = tuple(dict.fromkeys(i for i in d.all_intents if i != Intent.WRONG_PERSON))
        d = replace(d, intent=Intent.WRONG_PERSON, secondary=sec, stop=Stop.PERMANENT, reply=None, auto_send=False,
                    escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                    tags=d.tags + ("wrong_number_opt_out",),
                    owner_actions=d.owner_actions + (
                        "מספר/כתובת שגויים + בקשת הסרה (מתועדת) — לעדכן פרטי קשר נכונים בחשבונית ירוקה; לא נשלחה תשובה",))
    if t and d.intent in (Intent.UNKNOWN, Intent.PROMISE, Intent.CALLBACK) and not d.secondary and \
            ctx.state in (State.IDLE, State.AWAITING_PLAN_REPLY, State.PROMISED, State.PLAN_PENDING_OWNER,
                          State.AWAITING_DATE, State.AWAITING_OWNER) and \
            _s(_AUTO_REPLY, t) and not _s(_PAY_WORD, t):
        # q21 המשך: אחרי «עד מתי?» (AWAITING_DATE) «Automatic reply: I'm away until 30 November» ⇒ היה **הבטחה ל-30.11**
        # מתוך מכונה (השהיה עד אז, בלי שהלקוח הבטיח דבר). בהמתנה לבעלים — כרטיס רעש נוסף.
        # גם «I'm away until Monday» אחרי הבטחה ⇒ היה **הבטחה חדשה** ליום שני שדרסה את המועד המקורי, ו«אני נוהגת
        # כרגע ואחזור אלייך» ⇒ callback. בלי מילת תשלום — זו מכונה, לא הבטחה.
        # qa21 (q21-14/16/17): מענה אוטומטי (מחוץ-למשרד / «received your message» / Driving Focus / «אני נוהג כרגע»)
        # בתוך הצעת הסדר או אחרי הבטחה ⇒ היה unknown ⇒ awaiting_owner: המצב «ממתין לתשובה להצעה»/«הובטח» אבד וכרטיס
        # רעש לבעל העסק. מכונה ענתה, לא הלקוח ⇒ המצב נשמר, בלי תשובה ובלי כרטיס. רק unknown טהור — הסרה/תשלום/
        # מחלוקת/מצוקה בתוך מענה אוטומטי (q21-23 ודומיו) מזוהים קודם ולא מגיעים לכאן.
        d = replace(d, intent=Intent.UNKNOWN, promise_date=None, pause_until=None, next_state=ctx.state, reply=None,
                    auto_send=False, escalate=Escalation.NONE, stop=Stop.NONE, owner_actions=(),
                    tags=d.tags + ("auto_reply_state_kept",))
    d = replace(d, confidence=confidence, owner_summary=_with_quote(d.owner_summary, text))
    if confidence == "llm" and d.escalate == Escalation.NONE:
        d = replace(d, escalate=Escalation.NORMAL, tags=d.tags + ("llm_classified",))
    # מגן לולאה: אחרי X תשובות של הבוט — רק בעל העסק
    if d.reply and ctx.bot_turns >= ctx.policy.max_bot_turns and d.intent != Intent.OPT_OUT:
        d = replace(d, reply=None, auto_send=False,
                    escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
                    tags=d.tags + ("bot_turn_limit",),
                    owner_actions=d.owner_actions + ("השיחה ארוכה — להמשיך אישית",))
    # ניסוח LLM (אופציונלי) — חייב לעבור מעקה, אחרת נשארים עם הנוסח הקבוע
    if d.reply and drafter is not None:
        try:
            alt = drafter.draft(d.intent, d.reply, ctx)
            if isinstance(alt, str) and alt.strip() and \
                    not check_reply(frame(alt.strip(), ctx), ctx, d.intent):
                d = replace(d, reply=alt.strip(), auto_send=False, tags=d.tags + ("llm_drafted",))
        except Exception as exc:  # noqa: BLE001 — מנסח שבור ⇒ הנוסח הקבוע
            log.warning("llm draft failed: %s", exc)
    if d.reply:
        d = replace(d, reply=frame(d.reply, ctx))
        issues = check_reply(d.reply, ctx, d.intent)
        if issues:  # נוסח קבוע שנכשל — באג. לא שולחים; בעל העסק מטפל
            d = replace(d, reply=None, auto_send=False, guardrail_issues=tuple(issues),
                        escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank))
    return d


_ARABIC = re.compile("[\u0600-\u06FF\u0750-\u077F]")
_CYRILLIC = re.compile("[\u0400-\u04FF]")
_HEB = re.compile("[\u05D0-\u05EA]")


def _deaccent(text: str) -> str:
    """אותיות לטיניות בלי סימני ניקוד («más» ⇒ «mas»), באותיות קטנות — רק לזיהוי שפה/הסרה."""
    return "".join(c for c in unicodedata.normalize("NFD", text or "") if not unicodedata.combining(c)).lower()


# מנהל 719 (מבקר 470 FFFFFFFFF): צרפתית / ספרדית / גרמנית בכתב לטיני. מילות-סימן שאינן מילים באנגלית;
# ברכות ותודות («merci», «gracias», «danke», «hola») לא נספרות — הודעת תודה לא עוצרת כלום.
_LATIN_MARKERS = {
    "fr": frozenset("je ne veux vous nous arretez arreter envoyez envoyer ecrivez ecrire contactez paye deja suis mari "
                    "dois rien desabonner recevoir aucun laissez tranquille mauvais avocat decede plait".split()),
    "es": frozenset("escribas escriban escribir mas quiero pagado pague dejen envien enviar mensajes marido "
                    "murio fallecio equivocado abogado debo nada baja usted estoy tengo puedo recibir molesten "
                    # מנהל 721: צורות ציווי / פנייה — «no me llame», «no manden nada», «no me escriben más»
                    "escriba escriben llame llames llamen mande mandes manden envie envies "
                    "contacte contactes contacten moleste molestes".split()),
    "de": frozenset("bitte keine kein nachrichten mehr nicht ich habe bezahlt schicken senden aufhoren schreiben "
                    "horen sie mir gestorben verstorben anwalt falsche nummer schulde nichts kann mich ruhe abmelden".split()),
    # מנהל 720 (מבקר 471 GGGGGGGGG): פורטוגזית / איטלקית. בלי «non» («non-refundable»), בלי «marido» / «nada» (ספרדית).
    "pt": frozenset("nao quero mais mensagens voce voces paguei enviem mandem parem escrevam escrever receber meu minha "
                    "faleceu morreu advogado devo errado estou tenho incomodem ainda".split()),
    "it": frozenset("voglio piu messaggi scrivete scrivermi scrivetemi mandate inviate basta smettete smettetela ricevere "
                    "pagato gia sono mio marito morto deceduto avvocato sbagliato niente devo disiscrivermi".split()),
}
_LATIN_TOKEN = re.compile(r"[a-z]+")
_LATIN_LETTER = re.compile(r"[A-Za-z\u00C0-\u024F]")


# מנהל 830 (מבקר 619 · PPPPPPPPPPPPPP 🔴): עברית באותיות לטיניות («ani rotza lamut», «tafsiku lishloach li», «orech
# hadin sheli yifne aleichem») — נפוץ בטלפון בלי מקלדת עברית. המנוע לא קורא אותה: יצאה UNKNOWN בלי עצירה (תג
# en_free_text), בעוד רוסית / ערבית שלא הובנו נעצרות. מעכשיו זו «שפה» לכל דבר (`he_latn`): אותה נפילה בטוחה —
# השהיה + כרטיס, בלי מענה אוטומטי; הסרה ⇒ לצמיתות; מצוקה ⇒ דחוף. אין כאן «תמיכה» בתעתיק, רק לא ממשיכים לגבות.
# «חזקות» = מילים שאינן מילים באנגלית ואינן שמות; «חלשות» = מילות-תפקיד קצרות שמתנגשות באנגלית / בשמות («al»,
# «li», «ma») ונספרות רק לצד מילה חזקה, בהודעה קצרה. ברכות ותודות («shalom», «toda», «beseder») לא נספרות.
HE_LATN = "he_latn"
_HE_LATN_STRONG = frozenset(
    "rotza rotze rotsa rotse rotzim lamut lehitabed hoshevet hoshev choshevet choshev tafsiku tafsiki tafsik lehafsik "
    "lishloach lishloah lishloakh tishlehu tishlechu tishlach tishlechi tishlahu orech hadin yifne aleichem "
    "shilamti shilamnu leshalem meshalem meshalemet meshalmim ashalem neshalem eich efshar bevakasha kesef "
    "cheshbonit heshbonit hachov hahov chov kvar atem shelachem shelcha lachem hodaot hodaa mispar niftar nifteret "
    "baali ishti koach lihyot lichyot yoter achshav machar hayom shavua chodesh nachon yachol yechola tzarich tzricha "
    "mevin mevina yodea yodaat anachnu chayav chayevet hayav hayevet tiktevu tichtevu titkashru lehitkasher letalpen "
    "haavara ashrai kartis tashlum tashlumim lifnei acharei aval hacheshbonit hakesef tasiru lehasir "
    "halevai halevay halvai halvay alevai hayiti shehayiti noladti amut".split())   # מנהל 832: «halevai shehayiti meta» לא זוהתה כתעתיק
_HE_LATN_WEAK = frozenset("ani ata at li lo al od ze zeh ma mi sheli shel yesh ein et im hu hi lama gam ki".split())
_HE_LATN_STOP = re.compile(
    r"\btafsik[ui]?\b|\blehafsik\b|\bal\s+ti(?:sh|s)l[ea]?(?:ch|kh|h)[ui]?\b|\bal\s+ti(?:ch|kh|k)t[eo]v[ui]?\b"
    r"|\bal\s+titkashr?[ui]\b|\blo\s+lishloa(?:ch|kh|h)\b|\btasir[ui]?\s+oti\b|\blehasir\s+oti\b|\bdai\b")
_HE_LATN_DISTRESS = re.compile(
    r"\blam(?:u|oo)t\b|\b(?:le)?hit'?a?abed\b|\bhit'?abdut\b|\bmit'?abed(?:et)?\b|\bet'?abed\b"
    r"|\blo\s+rot[sz][ae]h?\s+li(?:ch|kh|h)yot\b|\bein\s+li\s+(?:koa(?:ch|kh|h)|ta'?am|siba)\s+li(?:ch|kh|h)yot\b"
    r"|\bnim'?as\s+li\s+me\s?ha\s?(?:ch|kh|h)a(?:y|i)+m\b|\blifgoa\s+be\s?atzmi\b|\blasim\s+ketz\b"
    # מנהל 832 (מבקר 620): משאלת-מוות פסיבית בתעתיק — «halevai shehayiti meta», «halevai she'amut», «halevai shelo noladti»
    r"|\b(?:ha|a)l[e']?va[iy]\s+(?:(?:she|ve)[\s']?)?(?:hayiti\s+meta?|amut|lo\s+(?:hayiti\s+)?nolad(?:e?ti)?"
    r"|lo\s+hayiti\s+(?:ch|kh|h)a(?:ya?|i))\b")
_HE_LATN_HINTS = (   # (תבנית, רמז בעברית, דחוף?)
    (re.compile(r"\bor(?:e|ch)[ck]?h?\s?(?:ha)?\s?din\b|\borech\b|\bbeit\s+(?:ha)?mishpat\b|\btvia\b"), "פנייה לעו״ד / משפטית", True),
    (re.compile(r"\bnift(?:ar|era|eret)\b|\bhalach\s+le\s?olamo\b"), "הודעה על פטירה", True),
    (re.compile(r"\blo\s+(?:ch|h)aya?v(?:et)?\b|\blo\s+hizmanti\b|\bta'?ut\b"), "מחלוקת על החוב", True),
    (re.compile(r"\bmispar\s+(?:lo\s+nachon|shagui)\b|\bta'?ut\s+ba\s?mispar\b"), "מספר שגוי", False),
    (re.compile(r"\bshilamti\b|\bshilamnu\b|\bkvar\s+shulam\b"), "טוען/ת ששילם/ה", False),
)


def _he_latn(words: list[str]) -> int:
    """ניקוד תעתיק עברי: מספר המילים החזקות אם ההודעה עוברת את הסף, אחרת 0."""
    uniq = set(words)
    strong = len(uniq & _HE_LATN_STRONG)
    if strong >= 2 or (strong == 1 and (len(words) <= 3 or (len(words) <= 6 and uniq & _HE_LATN_WEAK))):
        return strong
    return 0


def _latin_foreign(text: str) -> str | None:
    """'fr' / 'es' / 'de' להודעה לטינית שיש בה שתי מילות-סימן של השפה (או אחת, בהודעה של עד 3 מילים);
    'he_latn' לעברית באותיות לטיניות (מנהל 830) — כשהיא מנצחת את שאר השפות."""
    words = _LATIN_TOKEN.findall(_deaccent(text))
    if not words:
        return None
    uniq = set(words)
    best, lang = max((len(uniq & marks), code) for code, marks in _LATIN_MARKERS.items())
    if _he_latn(words) > best:
        return HE_LATN
    if best >= 2 or (best == 1 and len(words) <= 3):
        return lang
    return None


# מנהל 720 (מבקר 471 GGGGGGGGG): כתב שהמנוע לא קורא בכלל (געז / אמהרית, תאית, סינית, יוונית…).
_ETHIOPIC = re.compile("[\u1200-\u139F\u2D80-\u2DDF\uAB00-\uAB2F]")
_READ_SCRIPT = re.compile("[A-Za-z\u00AA-\u024F\u0590-\u05FF\uFB1D-\uFB4F\u0400-\u04FF\u0600-\u06FF\u0750-\u077F]")


def _unread_script(text: str) -> str | None:
    """'am' (כתב געז) / 'xx' (כתב אחר) כשרוב האותיות בהודעה בכתב שאינו עברי / לטיני / ערבי / קירילי, ויש לפחות שתיים."""
    letters = [c for c in text or "" if c.isalpha()]
    other = [c for c in letters if not _READ_SCRIPT.match(c)]
    if len(other) < 2 or 2 * len(other) <= len(letters):
        return None
    return "am" if 2 * sum(1 for c in other if _ETHIOPIC.match(c)) > len(other) else "xx"


def foreign_language(text: str) -> str | None:
    """'ar' / 'ru' כשרוב האותיות בכתב ערבי/קירילי; 'fr' / 'es' / 'de' / 'pt' / 'it' להודעה לטינית בלי עברית;
    'am' / 'xx' להודעה בכתב שהמנוע לא קורא; אחרת None."""
    text = _fold(text)
    unread = _unread_script(text)
    if unread:
        return unread
    ar, ru = len(_ARABIC.findall(text or "")), len(_CYRILLIC.findall(text or ""))
    he = len(_HEB.findall(text or ""))
    if max(ar, ru) == 0:
        # מעט עברית ליד הודעה לטינית («no me escribas más, תודה») לא מבטלת את הזיהוי
        return _latin_foreign(text) if 2 * he < len(_LATIN_LETTER.findall(text or "")) else None
    if max(ar, ru) < he:
        return None
    return "ar" if ar >= ru else "ru"


_BARE_STOP_SK = re.compile(r"\W*(?:stop|unsubscribe|remove(?: me)?)\W*", re.IGNORECASE)


# בקשת הסרה בשפה זרה — רשימה קצרה ושמרנית. אין כאן "תמיכה" בשפה: רק לא ממשיכים לשלוח למי שביקש.
_FOREIGN_STOP_SRC = (
    r"не\s+(?:пиш|присыла|отправля|беспоко)|(?<!\w)стоп(?!\w)|перестаньте|прекратите|отпиш|больше\s+не\s+(?:пиш|присыла)"
    r"|توقف|لا\s*ترسل|عدم\s+(?:مراسلت|إرسال|الإرسال)|إلغاء\s+الاشتراك|(?<![يتنأ])كفى"
    # מנהל 937 (QA38-746): פועל-הסרה בציווי + המושא «אותי / המספר שלי» («Удалите меня из рассылки», «احذفوني من القائمة»),
    # ופועל-עצירה יוצא + שם-עצם של הודעות («أوقفوا الرسائل»). «удалите счёт» / «احذفوا الفاتورة» אינם בקשת הסרה.
    r"|(?<!\w)(?:удали(?:те)?|убери(?:те)?|исключи(?:те)?)\s+(?:пожалуйста\s+)?(?:меня|нас|мой\s+номер|мои\s+данные)(?!\w)"
    r"|(?<!\w)[اأإ]حذف(?:و)?ني|(?<!\w)[اأإ]حذف(?:وا)?\s+(?:رقمي|اسمي|بياناتي)|(?<!\w)[اأإ]زيل(?:و)?ني"
    r"|(?<!\w)[اأإ]وقف(?:وا|ي)?\s+(?:هذه\s+)?(?:ال)?(?:رسا[ئي]ل|[إا]رسال|مراسل|اتصال)"
    # מבקר 746: «Отписаться» (הסרה מתפוצה), «Хватит» (די), «ستوب» (stop בתעתיק), «لا تراسلوني» (אל תכתבו לי), «قف» (עצור)
    r"|отпис|ستوب|لا\s*تراسل"
    # מבקר 753: «денег не хватит» (=לא יספיק) / «قف لحظة» (=רגע) אינם סירוב — רק מילה-בודדת או + פועל-פנייה
    r"|(?<!не\s)(?<!\w)хватит(?=[\s.!)]*$)|(?<!\w)хватит\s+(?:уже\s+)?(?:мне\s+|нам\s+)?"
    r"(?:писать|присылать|слать|звонить|спамить|беспокоить|доставать|названивать)"
    r"|(?<!\w)قف(?=[\s.!؟]*$)|(?<!\w)قف\s+(?:عن\s+)?(?:الإرسال|إرسال|المراسلة|مراسلتي|الرسائل|الاتصال)"
    # מנהל 720: אמהרית — «עצור/עצרו», «אל תשלח/ו», «אל תכתבו», «אל תתקשרו». רשימה קצרה; כל השאר ⇒ PAUSE.
    r"|አቁም|አቁሙ|አትላክ|አትላኩ|አትጻፉ|አትፃፉ|አትደውሉ")
_FOREIGN_STOP = re.compile(_FOREIGN_STOP_SRC + "|stop", re.IGNORECASE)
# מנהל 724 (מבקר 473 IIIIIIIII): אותה רשימה בלי «stop» הלטיני — לחיפוש מילת-עצירה זרה בתוך הודעה שרובה עברית.
_FOREIGN_STOP_NONLATIN = re.compile(_FOREIGN_STOP_SRC, re.IGNORECASE)

# מנהל 937 (QA38-753, הכללה): מילת-עצירה שהיא גם מילה רגילה אינה סירוב כשהמבנה מראה שהיא לא פנייה אלינו.
# «توقف الراتب» (המשכורת נעצרה — הפועל מקבל נושא שאינו הודעות), «توقفت عن العمل» (גוף ראשון, עבר),
# «توقف لحظة / قليلا» (רגע, כמו «قف لحظة» של 753), «отпишу вам / отпишусь когда…» (=אכתוב לכם, לא «הסירו אותי»).
# השימוש התמים מוחלף בסמן לפני החיפוש; מילת-עצירה אחרת באותה הודעה עדיין מסירה.
_MSG_NOUN_AR = r"(?:رسا[ئي]ل|رسال[ةه]|[إا]رسال|مراسل|اتصال|تواصل|كتاب[ةه]|[إا]زعاج)"
_FOREIGN_STOP_BENIGN = re.compile(
    r"(?<!\w)توقف(?:ت|نا)(?!\w)(?!\s+(?:عن\s+)?(?:ال)?" + _MSG_NOUN_AR + r")"
    r"|(?<!\w)توقف\s+(?!عن(?!\w))(?!ال[آا]ن(?!\w))(?!اليوم(?!\w))(?!ال" + _MSG_NOUN_AR + r")ال\w+"
    r"|(?<!\w)توقف\s+(?:قليلا|لحظ[ةه]|دقيق[ةه]|شوي[ةه]?)(?!\w)"
    r"|(?<!\w)отпи(?:шу(?:сь)?|шем(?:ся)?|шите|ши|сал[аи]?)(?!\w)(?!\s+(?:меня|нас|от)(?!\w))"
    r"\s+(?:(?:я|мы)\s+)?(?:вам|тебе|когда|как\s+только|после|позже|завтра|сегодня|вечером|утром|сразу|по\s+факту)(?!\w)",
    re.IGNORECASE)


def _foreign_stop_search(pattern: re.Pattern, clean: str):
    return pattern.search(_FOREIGN_STOP_BENIGN.sub("§", clean))


def _mixed_script_stop(text: str) -> str | None:
    """'ru' / 'ar' / 'am' כשההודעה **לא** זוהתה כשפה זרה (רובה עברית / לטינית) אבל יש בה מילת-עצירה מוכרת
    בכתב קירילי / ערבי / געז («стоп, אני לא מבינה עברית»); אחרת None."""
    clean = _INVIS.sub("", _fold(text or ""))
    m = _foreign_stop_search(_FOREIGN_STOP_NONLATIN, clean)
    if not m or foreign_language(text):
        return None
    w = m.group()
    return "ru" if _CYRILLIC.search(w) else "ar" if _ARABIC.search(w) else "am"


# מנהל 725 (מבקר 474 JJJJJJJJJ): מחסום שפה מוצהר — «אני לא מבינה עברית», «אפשר ברוסית?», «I don't speak Hebrew».
_LANG_NAMES_HE = r"(?:רוסית|ערבית|אמהרית|צרפתית|ספרדית|גרמנית|פורטוגזית|איטלקית|אוקראינית|טיגרינית)"
_HB = r"(?<![א-ת])"
_HE_END = r"(?![א-ת])"
_LANG_VERB_HE = (r"(?:מבינ(?:ה|י[םמ]|ות)?|מבי[ןנ]|מדבר(?:ת|י[םמ]|ות)?|קורא(?:ת|י[םמ]|ות)?|דובר(?:ת|י|ות)?"
                 r"|יודע(?:ת|י[םמ]|ות)?(?:\s+לקרוא|\s+לדבר)?)")
_A_LITTLE_HE = r"(?:רק\s+)?(?:קצת|מעט|טיפה|קצת\s+מאו?ד)"
_LANGUAGE_BARRIER = re.compile(
    _HB + r"(?:לא|אינני|איני|אינו|אינה)\s+(?:כל\s*כ[ךכ]\s+|ממש\s+)?" + _LANG_VERB_HE +
    r"\s+(?:טוב\s+|היטב\s+|כל\s*כ[ךכ]\s+|את\s+ה)?עברית"
    r"|" + _HB + r"(?:אפשר|תכתבו|תשלחו|תדברו|לכתוב|לשלוח|לדבר|רק|מישהו\s+ש?(?:מדבר|דובר|יודע))\s+(?:לי\s+|איתי\s+|ג[םמ]\s+)*ב" + _LANG_NAMES_HE +
    # מנהל 727 (מבקר 475 KKKKKKKKK): «עברית לא טוב», «העברית שלי חלשה», «(ב)עברית קשה לי», «קשה לי לקרוא עברית»,
    # «מבינה עברית רק קצת», «מדבר רק קצת עברית», «בקושי מבינה עברית», «קצת עברית» לבד.
    r"|" + _HB + r"[בהל]?ה?עברית\s+(?:של(?:י|נו)\s+|אצלי\s+)?(?:(?:לא|פחות)\s+(?:כל\s*כ[ךכ]\s+|ממש\s+|הכי\s+)?(?:טובה?|משהו|חזקה?|שוטפת)"
    r"|חלשה?|גרועה?|בסיסית|(?:קצת\s+|מאו?ד\s+|ממש\s+|נורא\s+)?קשה\s+לי|" + _A_LITTLE_HE + r")" + _HE_END +
    r"|" + _HB + r"קשה\s+לי\s+(?:מאו?ד\s+|קצת\s+)?(?:(?:לקרוא|להבי[ןנ]|לכתוב|לדבר)\s+)?(?:ע[םמ]\s+ה|ב|את\s+ה)?עברית" + _HE_END +
    r"|" + _HB + r"(?:בקושי|כמעט\s+לא)\s+" + _LANG_VERB_HE + r"\s+(?:את\s+ה)?עברית" + _HE_END +
    r"|" + _HB + _LANG_VERB_HE + r"\s+(?:" + _A_LITTLE_HE + r"\s+עברית|עברית\s+(?:" + _A_LITTLE_HE + r"|בקושי|חלש))" + _HE_END +
    r"|^\W*" + _A_LITTLE_HE + r"\s+עברית\W*$"
    r"|(?:do\s*n[o'’]?t|can\s*no?[t'’]+t?|cannot|not)\s+(?:speak|read|understand|know)\s+(?:any\s+|much\s+)?hebrew"
    r"|\bno\s+hebrew\b"
    r"|\bmy\s+hebrew\s+is\s+(?:\w+\s+){0,2}?(?:bad|poor|weak|limited|basic|terrible|rusty)\b"
    r"|\bmy\s+hebrew\s+(?:is\s+not|isn['’]?t|ain['’]?t)\s+(?:\w+\s+){0,2}?(?:good|great|strong|fluent)\b"
    r"|\bhebrew\s+is\s+(?:\w+\s+){0,2}?(?:hard|difficult)\s+for\s+me\b"
    r"|\b(?:little|bit\s+of|poor|bad|broken|basic|limited)\s+hebrew\b", re.IGNORECASE)

# מנהל 727: בקשה מפורשת לשפה אחרת, באנגלית («Can you write in English?», «Russian please», «do you speak Russian?»).
_LANG_NAMES_EN = r"(?:(?P<en>english)|russian|arabic|amharic|french|spanish|german|portuguese|italian|ukrainian|tigrinya)"
_LANGUAGE_REQUEST_EN = re.compile(
    r"\b(?:write|speak|send|reply|answer|respond|text|talk|explain|message|communicate)\b[^.!?\n]{0,30}?\bin\s+" + _LANG_NAMES_EN + r"\b"
    r"|\b(?:do|does|can|could)\s+(?:you|u|any\s?one|any\s?body|some\s?one|some\s?body)\s+(?:guys\s+)?(?:speak|understand|read)\s+"
    + _LANG_NAMES_EN.replace("?P<en>", "?P<en2>") + r"\b"
    r"|\b" + _LANG_NAMES_EN.replace("?P<en>", "?P<en3>") + r"\s*,?\s*(?:please|pls|plz)\b", re.IGNORECASE)

# מנהל 727: אותו מחסום בספרדית / פורטוגזית / איטלקית / צרפתית / גרמנית, בהודעה קצרה שלא זוהתה כשפה זרה («¿Hablan español?»,
# «no hablo hebreo», «en español por favor»). נבדק על טקסט בלי סימני ניקוד.
_LANGUAGE_BARRIER_LATIN = re.compile(
    r"\bhabla[ns]?\s+(?:usted(?:es)?\s+)?(?:espanol|ingles|ruso|frances|arabe)\b"
    r"|\ben\s+(?:espanol|ingles|ruso|frances|arabe)\s*,?\s*(?:por\s+favor|porfa|please)"
    r"|\bfala[ms]?\s+(?:portugues|ingles|espanhol|russo)\b"
    r"|\bparl(?:a|ate|i)\s+(?:italiano|inglese|russo)\b"
    r"|\b(?:no|non|nao|pas|keine?|nicht)\b[^.!?\n]{0,25}\b(?:hebreo|hebraico|ebraico|hebraisch|hebreu)\b")


def _declared_language_barrier(text: str, d: Decision) -> bool:
    clean = _INVIS.sub("", _fold(text or ""))
    if _LANGUAGE_BARRIER.search(clean) or _LANGUAGE_BARRIER_LATIN.search(_deaccent(clean)):
        return True
    m = _LANGUAGE_REQUEST_EN.search(clean)
    if not m:
        return False
    # בקשה לאנגלית כשלמנוע כבר יש טיוטת מענה («How much do I owe? English please») ⇒ המסלול האנגלי מטפל (תבנית / אישור בעלים).
    english = any(m.groupdict().values())
    return not (english and d.reply)


def _hard_is_hebrew_not_money(text: str, ctx: Context, d: Decision) -> bool:
    """מנהל 727: «עברית קשה לי» / «קשה לי בעברית» נקרא כקושי לשלם (הצעת פריסה) רק בגלל «קשה לי». True כשבלי ההצהרה
    על העברית ההודעה כבר לא נקראת כקושי לשלם ⇒ מחסום שפה, לא קושי כספי."""
    if d.intent is not Intent.CANT_PAY:
        return False
    clean = _INVIS.sub("", _fold(text or ""))
    m = _LANGUAGE_BARRIER.search(clean)
    if not m or "קשה" not in m.group():
        return False
    rest = (clean[:m.start()] + " " + clean[m.end():]).strip(" ,.;:!?-־")
    return not rest or respond(rest, ctx).intent is not Intent.CANT_PAY


def _language_barrier_gate(text: str, ctx: Context, d: Decision) -> Decision:
    """הלקוח/ה כתב/ה (בעברית / באנגלית) שאינו/ה מבין/ה עברית, או ביקש/ה שפה אחרת, והמנוע לא עצר ⇒ השהיה והעברה
    לבעל העסק, כמו הודעה בשפה זרה. המנוע כבר השהה / הסיר ⇒ ללא שינוי."""
    if not (_hard_is_hebrew_not_money(text, ctx, d) if d.stop is not Stop.NONE else _declared_language_barrier(text, d)):
        return d
    return Decision(
        intent=Intent.UNKNOWN, secondary=(), reply=None, auto_send=False,
        escalate=Escalation.NORMAL, stop=Stop.PAUSE, pause_until=None, next_state=State.AWAITING_OWNER,
        owner_summary=(f"🌐 {summary_name(ctx.customer_name)} כתב/ה שהעברית קשה לו/ה או ביקש/ה שפה אחרת: "
                       f"\"{_clip(text)}\". האוטומציה נעצרה; נדרש מענה אישי."),
        owner_actions=("להשיב אישית בשפה שהלקוח/ה מבין/ה", "לחדש תזכורות רק אחרי בירור"),
        tags=("language_barrier",), confidence="rules")


# מנהל 730 (מבקר 478 NNNNNNNNN): ניסיון תשלום שנכשל — «הכרטיס נדחה», «ניסיתי לשלם וזה נכשל», «מופיעה שגיאה בתשלום»,
# «אתר התשלום לא עובד», «לא מצליחה לשלם בקישור». היה unknown (בלי מענה) או dispute («🔴 חולק/ת על החוב» ללקוחה שרוצה
# לשלם). עכשיו: how_to_pay + תג payment_failed + כרטיס לבעל העסק; טיוטת המענה (הקישור) מחכה לאישור — לא נשלח לבד
# קישור שכבר נכשל. התזכורות לא נעצרות (כרטיס שנדחה אינו סיבה לעצור גבייה).
PAYMENT_FAILED_TAG = "payment_failed"
_PF_CARD = r"(?<![\w])ה?(?:כרטיס(?:\s+ה?אשראי)?|אשראי|ויזה|מאסטרקארד|ישראכרט)(?:\s+של(?:י|נו))?"
# מנהל 869 (מבקר 654 YYYYYYYYYYYYYYY): במקום עוד שם ברשימה — כלל צורני: כל «<מילה> פיי» / «<word> pay» הוא אמצעי תשלום
# (סמסונג פיי, שופ פיי, עלי פיי, גרמין פיי…), ולצדו ארנקים ואפליקציות בלי «פיי» בשם (פייפאל, פפר, גוגל וולט, כספיט).
# מוצר / שירות של העסק («המזגן לא עובד») נשאר מחלוקת — הכלל חל רק על שמות אמצעי תשלום.
_PF_WALLET_869 = (
    r"ביט|bit|פייבוקס|פיי\s*בוקס|paybox|pay\s*box|(?!(?:של|את|עם|על|אצל|זה|היה)\s)[א-ת]{2,12}\s+פיי|[a-z]{1,12}\s*pay|gpay"
    r"|פייפאל|פיי\s*פאל|פייפל|paypal|pay\s*pal|פפר|pepper|כספיט|caspit"
    r"|(?:גוגל|אפל|סמסונג)\s+וו?לט|(?:google|apple|samsung)\s+wallet"
    r"|ארנק\s+(?:ה?דיגיטלי|ה?אלקטרוני|של\s+(?:גוגל|אפל|סמסונג))")
# מנהל 870 (מבקר 655 ZZZZZZZZZZZZZZZ): אמצעי תשלום שאינם ארנק / «…פיי» — כרטיס עם שם מותג («כרטיס מקס», «הכרטיס של כאל»),
# מותגי אשראי בשמם (דיינרס, אמקס, ויזה…), הוראת קבע והעברה בנקאית. «מקס» / «כאל» לבדם לא נכללים (שם פרטי / מילה רגילה).
_PF_BRAND_870 = (r"מקס|max|כאל|cal|ישראכרט|isracard|דיינרס|דינרס|diners|אמקס|amex|אמריקן\s+אקספרס|american\s+express"
                 r"|לאומי\s+קארד|ויזה|visa|מאסטרקארד|מסטרקארד|מאסטרכארד|mastercard|דיירקט")
_PF_MEANS_870 = (
    r"כרטיס(?:\s+ה?אשראי)?\s+(?:של\s+)?(?:" + _PF_BRAND_870 + r")"
    r"|דיינרס|דינרס|diners|אמקס|amex|אמריקן\s+אקספרס|american\s+express|לאומי\s+קארד|ויזה|מאסטרקארד|מסטרקארד|ישראכרט"
    r"|הוראת\s+ה?קבע|הו\"ק|העברה\s+ה?בנקאית"
    # מנהל 871 (מבקר 656 AAAAAAAAAAAAAAAA): הבנק / חשבון הבנק / הכרטיס החדש של הלקוח — תקלה בצד שלו, לא טענה נגד החוב.
    # «החשבון שלי לא עובד» בלי «בנק» לא נכלל (יכול להיות חשבון המשתמש אצל העסק).
    r"|בנק|סניף\s+ה?בנק|חשבון\s+ה?בנק|חשבון(?:\s+של(?:י|נו))?\s+בבנק|כרטיס(?:\s+ה?אשראי)?\s+ה?חדש")
_PF_APP_865 = (
    r"|(?<![\w])ה?(?:" + _PF_WALLET_869 + "|" + _PF_MEANS_870 +
    r"|אפליקצי(?:ה|ית)\s+(?:של\s+)?ה?(?:תשלום|תשלומים|בנק|אשראי|כרטיס\s+ה?אשראי|" + _PF_WALLET_869 + r"))"
    r"(?:\s+(?:של(?:י|נו)|אצל(?:י|נו)))?\s+(?:כרגע\s+|שוב\s+|פשוט\s+|עדיין\s+|כבר\s+|עוד\s+)?"
    r"(?:לא\s+(?:עובד|עובדת|נפתח|נפתחת|נטען|נטענת|מגיב|מגיבה|זמין|זמינה|עובר|עוברת|מתחבר|מתחברת)"
    r"|קורס\w*|קרס\w*|תקוע\w*|נתקע\w*)(?![\w])")
_PF_NOT_MONEY = r"(?!\s+(?:לגמור|לסגור|לסיים|לעמוד|להשיג|לגייס|למצוא|להתפרנס))"
_PAY_FAILED = _c(
    _PF_CARD + r"\s+(?:כל\s+הזמן\s+|שוב\s+|פשוט\s+|שוב\s+ושוב\s+)?(?:נדחה|נדחתה|סורב|סורבה|נחסם|נחסמה"
    r"|לא\s+(?:עבר|עובר|התקבל|מתקבל|אושר|מאושר|כובד|מכובד|נקלט|עובד))(?![\w])"
    r"|(?<![\w])(?:דחה|דוחה|דחו|סירב|מסרב|לא\s+(?:מקבל|קיבל|מאשר|אישר))\s+(?:לי\s+|לנו\s+)?את\s+" + _PF_CARD.replace(r"(?<![\w])", "") +
    r"|(?<![\w])(?:ניסיתי|נסיתי|ניסינו|מנסה|מנסים|מנסות)\s+(?:\S+\s+){0,3}?(?:לשלם|להעביר|לבצע\s+(?:את\s+ה)?תשלום)[\s,.\-–—]+(?:\S+\s+){0,4}?"
    r"(?:ו?זה\s+|ו?הוא\s+|ו)?(?:נכשל\w*|לא\s+(?:הצלח|הצליח|מצליח|הולך|הלך|עובד|עבד|עבר|עובר|נותן|נתן|מתקבל|התקבל)\w*" + _PF_NOT_MONEY +
    r"|שגיא\w+|תקלה|נתקע\w*|קורס\w*|קרס\w*|נדח(?:ה|תה))(?![\w])"
    r"|(?<![\w])(?:שגיא\w+|תקלה|באג)\s+(?:\S+\s+){0,2}?(?:ב|בעת\s+ה|בזמן\s+ה|בדף\s+ה|באתר\s+ה|בעמוד\s+ה|בקישור\s+ל|של\s+ה)תשלום(?![\w])"
    r"|(?<![\w])(?:שגיא\w+|תקלה)\s+(?:\S+\s+){0,3}?(?:כש|כאשר\s+)(?:ניסיתי|אני\s+מנסה|מנסה|מנסים|באתי|רציתי)\s+לשלם"
    r"|(?<![\w])(?:אתר|דף|עמוד|מערכת|טופס|מסך)\s+ה?(?:תשלום|תשלומים|סליקה)(?:\s+של(?:כם|ו|ה))?\s+(?:\S+\s+)?"
    r"(?:לא\s+(?:עובד|עובדת|נטען|נטענת|נפתח|נפתחת|מגיב|מגיבה|עולה|זמין|זמינה)|קורס\w*|קרס\w*|תקוע\w*|נתקע\w*|נופל\w*|נפל\w*"
    r"|(?:מציג|נותן|מראה|זורק)\w*\s+(?:לי\s+)?(?:הודעת\s+)?שגיא\w+)(?![\w])"
    r"|(?<![\w])(?:לא\s+מצליח\w*|לא\s+הצלחתי|לא\s+הצלחנו|מתקש\w+|התקשיתי|אי\s+אפשר|לא\s+ניתן)\s+לשלם\s+(?:\S+\s+){0,2}?"
    r"(?:בקישור|בלינק|דרך\s+ה?(?:קישור|לינק|אתר|אפליקציה)|באתר|בכרטיס|באשראי|אונליין|באינטרנט)(?![\w])"
    r"|(?<![\w])לא\s+נותן\s+(?:לי|לנו)\s+(?:לשלם|להשלים\s+את\s+התשלום|לסיים\s+את\s+התשלום)(?![\w])"
    # מנהל 865 (מבקר 649 TTTTTTTTTTTTTTT): תקלה באפליקציית התשלום עצמה — «ביט לא עובד לי», «הפייבוקס לא עובד».
    + _PF_APP_865 +
    r"|(?<![\w])(?:לא\s+מצליח\w*|לא\s+הצלחתי)\s+(?:להכניס|להזין|למלא|להקליד)\s+(?:את\s+)?ה?(?:פרטי\s+ה?)?(?:כרטיס|אשראי|פרטים)"
    r"|\b(?:card|visa|mastercard)\s+(?:was\s+|is\s+|got\s+|gets\s+|keeps\s+(?:getting\s+|being\s+)?|has\s+been\s+)?(?:declined|rejected|refused|denied|not\s+accepted|not\s+going\s+through)\b"
    r"|\bpayment\s+(?:has\s+)?(?:failed|fails|was\s+declined|was\s+rejected|(?:did\s*n'?t|did\s+not|does\s*n'?t|does\s+not|wo\s*n'?t|will\s+not|is\s*n'?t|is\s+not|not)\s+(?:go(?:ing)?\s+through|work(?:ing)?))\b"
    r"|\btried\s+(?:to\s+pay|paying)\b[^.!?\n]{0,40}?\b(?:error|failed|fails|declined|rejected|(?:did\s*n'?t|did\s+not|does\s*n'?t|does\s+not|wo\s*n'?t|not)\s+(?:work|go\s+through|working|let\s+me))\b"
    r"|\b(?:payment|checkout|pay)\s+(?:page|site|website|form|link)\s+(?:is\s+|was\s+|keeps\s+)?(?:not\s+working|not\s+loading|down|broken|crashing|crashed|stuck|giving\s+(?:me\s+)?(?:an\s+)?error|(?:does\s*n'?t|does\s+not|wo\s*n'?t|will\s+not|did\s*n'?t)\s+(?:work|load|open))\b"
    r"|\b(?:error|problem|issue)\s+(?:with|on|in|during|at)\s+(?:the\s+|my\s+)?(?:payment|checkout)\b"
    # מבקר 731: «the site won't let me pay», «it won't let me pay», «got an error trying to pay», «error when paying»
    r"|\b(?:it|this|the\s+(?:site|website|app|page|link|system|portal|form))\s+(?:wo\s*n'?t|will\s+not|does\s*n'?t|does\s+not"
    r"|did\s*n'?t|did\s+not|is\s*n'?t|is\s+not)\s+(?:let(?:ting)?|allow(?:ing)?)\s+(?:me|us)\s+(?:to\s+)?(?:pay|complete\s+the\s+payment)\b"
    r"|\berror\s+(?:message\s+)?(?:when|while|whilst|trying\s+to|on\s+trying\s+to)\s+(?:i\s+)?(?:pay|paying|tr(?:y|ied)\s+to\s+pay)\b"
    r"|\b(?:can\s*n?o?'?t|cannot|unable\s+to|could\s*n'?t|could\s+not)\s+pay\s+(?:online|(?:with|through|via|using|on)\s+(?:the|your)\s+(?:link|site|website|page)|by\s+card|with\s+(?:my\s+)?card)\b")
# הניסוחים שהיו how_to_pay עוד קודם (מנהל 251, מבקר 79–81): אותו כרטיס 💳, כדי ש«התשלום נכשל» ו«ניסיתי לשלם וזה נכשל»
# יתנהגו אותו דבר.
_PAY_FAILED_KNOWN = _c(
    r"ה?(?:טרנזקציה|עסקה|תשלום|העברה|סליקה)\s+נכשל\w*|נתקע\w*\s+(?:ב|באמצע\s+ה?)(?:תשלום|העברה)"
    r"|ה?(?:תשלום|העברה|הפקדה|חיוב|ביט|פייבוקס)\W+(?:\w+\W+){0,2}לא\s+(?:בוצע|בוצעה|עבר|עברה|הצליח|הצליחה|נקלט|נקלטה)"
    r"|ה?(?:קישור|לינק)\W+(?:\w+\W+){0,2}לא\s+(?:עובד|נפתח|נטען|פותח)")
# מנהל 868 (מבקר 653 XXXXXXXXXXXXXXX): «ביט לא עובד, ואני גם לא מבין על מה החוב» — לצד התקלה יש שאלה על עצם החוב. לבדה
# היא «לא זיהיתי», ולכן בדיקת השארית לא תפסה אותה והכרטיס 💳 + קישור התשלום בלעו אותה. עם תקלת תשלום ⇒ נשאר מחלוקת.
_PF_DEBT_UNCLEAR_868 = _c(
    r"(?<![\w])לא\s+(?:מבין|מבינה|מבינים|ברור\s+ל(?:י|נו)|יודע|יודעת|יודעים|זוכר|זוכרת|מכיר|מכירה)\s+(?:בכלל\s+)?"
    r"(?:על\s+מה|מה\s+זה|מה|איזה|מאיפה|למה\s+יש(?:\s+ל(?:י|נו))?)\s+(?:זה\s+)?ה?(?:חוב|חשבונית|חיוב|דרישה|סכום)(?![\w])")
_PF_KEEPS_DISPUTE = _c(_KEEPS_DISPUTE + r"|לא\s+(?:אשלם|נשלם|משלם|משלמת|משלמים|מוכנה?\s+לשלם|מתכוונת?\s+לשלם)")
_PF_CANONICAL = "התשלום נכשל"


def _payment_failure_card(base: Decision, text: str, ctx: Context) -> Decision:
    return replace(
        base, auto_send=False, escalate=max(base.escalate, Escalation.NORMAL, key=_esc_rank),
        owner_summary=(f"💳 {summary_name(ctx.customer_name)} ניסה/תה לשלם והתשלום לא הצליח: \"{_clip(text)}\". "
                       + ("טיוטת מענה מחכה לאישור." if base.reply else "נדרש מענה אישי.")),
        owner_actions=("לבדוק שקישור התשלום עובד",
                       "להציע דרך תשלום אחרת (העברה בנקאית / ביט) אם התקלה חוזרת") + base.owner_actions,
        tags=base.tags + (PAYMENT_FAILED_TAG,))


# מנהל 862 (מבקר 646 QQQQQQQQQQQQQQQ): תשלום שהלך לחשבון / נמען שגוי — «שילמתי לחשבון הלא נכון», «שילמתי בטעות לחשבון
# אחר», «…אבל לחברה הלא נכונה», «העברתי את ה-1200 לספק אחר בטעות» — נרשם כטענת תשלום רגילה («תודה שעדכנתם… עצרנו את
# התזכורות», כרטיס «טוען/ת ששילם/ה 1,200 ₪») אף שלפי ההודעה עצמה הכסף לא הגיע לעסק; ו«העברתי בטעות לחשבון של מישהו
# אחר» נקרא «טעות במספר» והלקוח האמיתי הוסר. עכשיו: תג paid_wrong_account, כרטיס לבעל העסק, בלי «תודה» ובלי שום מענה
# אוטומטי (נדרש מענה אישי); ההשהיה הקצרה של טענת תשלום נשארת עד שבעל העסק בודק. לא חל על «מחשבון אחר» (משלם אחר —
# הכסף אצלנו), על «לחשבון אחר» בלי «בטעות» (ייתכן חשבון אחר של העסק), ועל מי שכבר העביר שוב.
PAID_WRONG_ACCOUNT_TAG = "paid_wrong_account"
_WA_VERB_862 = (r"(?:(?<![\w])ו?(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי|הפקדנו|שלחתי|שלחנו)(?![\w])"
                r"|\b(?:paid|payed|sent|transferred|wired|deposited)\b)")
_WA_DEST_862 = (r"(?<![\w])ל(?:חשבונ|חברה|ספק|עסק|בנק|מוטב|נמענ|אדמ|בנאדמ|מישהו|מישהי|מספר|לקוח|עמותה|גורמ)(?![\w])"
                r"(?:\s+ה?(?:בנק|חשבונ))?(?:\s+של\s+\w+)?")   # פסיקת משפט 23.12 §6: «למספר חשבון לא נכון»
_WA_BAD_862 = r"ה?(?:לא\s+נכונ\w*|שגוי\w*|מוטע\w*)(?![\w])"
_WA_OTHER_862 = r"אחר(?:ת|ימ)?(?![\w])"
_WA_EN_DEST_862 = r"(?:account|company|person|business|bank|number|recipient|supplier|vendor|guy|people)"
_WRONG_ACCOUNT_862_RX = _ci(
    _WA_DEST_862 + r"\s+" + _WA_BAD_862
    + r"|(?<![\w])בטעות\s+(?:[^\s.!?]+\s+){0,3}?" + _WA_DEST_862 + r"\s+" + _WA_OTHER_862
    + r"|" + _WA_DEST_862 + r"\s+" + _WA_OTHER_862 + r"\s+(?:[^\s.!?]+\s+){0,2}?בטעות(?![\w])"
    + r"|\bto\s+(?:the|a)\s+wrong\s+" + _WA_EN_DEST_862 + r"\b"
    + r"|\bto\s+(?:another|someone\s+else'?s|a\s+different|the\s+other)\s+(?:" + _WA_EN_DEST_862 + r"\s+)?"
      r"(?:by\s+mistake|by\s+accident|accidentally|mistakenly)\b"
    + r"|\b(?:by\s+mistake|accidentally|mistakenly)\s+(?:\w+\s+){0,3}?to\s+(?:another|someone\s+else'?s|a\s+different)"
      r"\s+" + _WA_EN_DEST_862 + r"\b")
_WA_BARE_VERB_L6_RX = _ci(
    r"(?:כבר\s+|בטעות\s+)*(?:שילמתי|שילמנו|העברתי|העברנו|הפקדתי|הפקדנו|שלחתי|שלחנו)"
    r"(?:\s+(?:את|ה?תשלומ|ה?כספ|ה?סכומ|כבר|בטעות|היומ|אתמול|לכמ|לכ))*")
_WA_NEG_862_RX = _ci(r"(?:(?<![\w])(?:לא|שלא|ולא|בלי|אל)\s+(?:\w+\s+)?|\b(?:not|never|did\s*n'?t|did\s+not)\s+(?:\w+\s+)?)$")


def _wrong_account_claim_862(t: str) -> re.Match[str] | None:
    """«שילמתי … לחשבון / לנמען שגוי» בטקסט מנורמל — ההתאמה, או None (אין פועל תשלום, שלילה, או תשלום חוזר אחריה)."""
    m = _WRONG_ACCOUNT_862_RX.search(t)
    if not m or not _ci(_WA_VERB_862).search(t) or _WA_NEG_862_RX.search(t[:m.start()]):
        return None
    if _PAID_AGAIN_AFTER_848_RX.search(t[m.end():]):   # «…אבל כבר העברתי שוב לחשבון שלכם» — טענת תשלום רגילה
        return None
    return m


# מנהל 863 (שארית 862): (א) «העברתי לחשבון שגוי» נקרא מחלוקת («חולק/ת על החוב») רק בגלל המילה «שגוי» — אותו טיפול כמו
# «לחשבון הלא נכון», כשהמחלוקת נשענת על הביטוי הזה בלבד; (ב) אנגלית בלי פועל תשלום מוכר — «(I) sent it to another
# account by mistake» נשאר «לא זיהיתי»; (ג) חלוקה — «600 לחשבון הלא נכון ו-600 לחשבון שלכם»: הכרטיס אומר איזה חלק.
_WA_EN_ONLY_863_RX = re.compile(r"[a-z]")
_WA_NOT_EN_863_RX = re.compile(r"[\u0590-\u05ff\u0600-\u06ff\u0400-\u04ff]")
_WA_EN_SUBJECT_863_RX = _ci(r"\b(?:you|u|he|she|they|who|someone|somebody|bank|if|whether|what|when|did|do|does|"
                            r"will|would|should|could|can|may|might)\b|\?")
_WA_EN_VERB_863_RX = _ci(r"\b(?:paid|payed|sent|transferred|wired|deposited)\b")
_WA_AMOUNT_BEFORE_863_RX = _ci(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*(?:₪|שח|ש\"ח|שקל\w*|nis|ils)?\s*"
                               r"(?:(?:אבל|בטעות)\s+)*$")
_WA_ANY_AMOUNT_863_RX = re.compile(r"(?<![\w.,])\d{2,}")


def _wrong_account_en_subjectless_863(t: str, m: re.Match[str]) -> bool:
    """אנגלית בלבד, פועל העברה לפני היעד השגוי, ובלי נושא אחר / שאלה / תנאי («you sent it to the wrong number»)."""
    if _WA_NOT_EN_863_RX.search(t) or not _WA_EN_ONLY_863_RX.search(t):
        return False
    return bool(_WA_EN_VERB_863_RX.search(t[:m.end()])) and not _WA_EN_SUBJECT_863_RX.search(t)


def _wrong_account_part_863(t: str, m: re.Match[str], d: Decision) -> int | None:
    """בחלוקה («600 לחשבון הלא נכון ו-600 לחשבון שלכם») — הסכום (בשקלים) שלפי ההודעה הלך ליעד השגוי, או None."""
    if "partial" not in d.tags:
        return None
    am = _WA_AMOUNT_BEFORE_863_RX.search(t[:m.start()])
    if not am:
        return None
    others = _WA_ANY_AMOUNT_863_RX.findall(t[:am.start()] + " " + t[m.end():])
    return int(am.group(1).replace(",", "")) if others else None


def _wrong_account_gate_862(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent not in (Intent.PAID_CLAIM, Intent.WRONG_PERSON, Intent.DISPUTE, Intent.UNKNOWN) \
            or PAID_WRONG_ACCOUNT_TAG in d.tags or CRISIS_TAG in d.tags or ctx.state == State.OPTED_OUT:
        return d
    if d.intent is not Intent.WRONG_PERSON and d.stop is Stop.PERMANENT:
        return d
    t = normalize(text or "")
    m = _wrong_account_claim_862(t)
    if not m:
        return d
    if d.intent is Intent.UNKNOWN:
        if d.secondary or not _wrong_account_en_subjectless_863(t, m):
            return d
        base = respond("I paid", ctx)
        if base.intent is not Intent.PAID_CLAIM or base.secondary or base.stop is Stop.PERMANENT:
            return d
        d = replace(base, tags=tuple(dict.fromkeys(d.tags + base.tags)))
    elif d.intent in (Intent.WRONG_PERSON, Intent.DISPUTE):
        # «לחשבון של מישהו אחר» / «לחשבון שגוי» — רק אם «טעות במספר» / המחלוקת נשענת על הביטוי הזה בלבד
        # («זה לא המספר שלי», «הסכום שגוי, העברתי לחשבון שגוי» נשארים כמו שהם)
        rest = (t[:m.start()] + " " + t[m.end():]).strip(" ,.;:!?-־")
        # פסיקת משפט 23.12 §6: «למספר חשבון לא נכון» — ה-HOW_TO_PAY נשען על «מספר חשבון» שבתוך הביטוי עצמו
        own = {Intent.PAID_CLAIM} | ({Intent.HOW_TO_PAY} if "חשבונ" in m.group(0) else set())
        if not rest or set(d.secondary) - own:
            return d
        base = respond(rest, ctx)
        if base.intent is Intent.UNKNOWN and not base.secondary and _WA_BARE_VERB_L6_RX.fullmatch(rest):
            base = respond("שילמתי", ctx)   # QA #41 (משפט 23.12 §6): «שלחתי את התשלום …» — פועל-תשלום חשוף
        if base.intent is not Intent.PAID_CLAIM or base.secondary or base.stop is Stop.PERMANENT:
            return d
        d = base
    who = summary_name(ctx.customer_name)
    paused = "התזכורות הושהו עד שתבדקו." if d.pause_until else "התזכורות לא הושהו."
    part = _wrong_account_part_863(t, m, d)
    if part is not None:
        lead = (f"⚠️ {who} כתב/ה שחלק מהתשלום ({part:,} ₪) הועבר לחשבון / לנמען שגוי — לפי ההודעה החלק הזה לא הגיע "
                f"אליכם, והיתר שולם אליכם; יש לאמת מה התקבל בפועל.")
    else:
        lead = f"⚠️ {who} כתב/ה שהתשלום הועבר לחשבון / לנמען שגוי — לפי ההודעה הכסף לא הגיע אליכם."
    return replace(
        d, reply=None, auto_send=False, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
        tags=d.tags + (PAID_WRONG_ACCOUNT_TAG,),
        # פסיקת משפט 23.12 §6: אם «החשבון האחר» הוא חשבון ישן / אחר של העסק עצמו — ייתכן שהחוב סולק; ההכרעה של בעל העסק.
        owner_summary=(f"{lead} לא נשלח מענה אוטומטי; נדרש מענה אישי. {paused} אם החשבון שאליו הועבר הוא חשבון ישן / "
                       f"אחר שלכם — ייתכן שהחוב סולק, וההכרעה שלכם. ההודעה: \"{_clip(text)}\""),
        owner_actions=("לבדוק בבנק/בסליקה אם התקבל תשלום כלשהו",
                       "לחזור ללקוח/ה אישית: לאן הועבר הכסף, ואיך משלמים לחשבון הנכון"))


# מנהל 864 (מבקר 648 · SSSSSSSSSSSSSSS): «הוראת קבע» ברשימת בקשות הפריסה ⇒ גם מי שמודיע שיש כבר הוראת קבע («יש
# לכם הוראת קבע שלי», «זה יורד בהוראת קבע», «הוראת קבע אמורה לרדת») קיבל טיוטת «בשמחה. הצעה לפריסת 1,200 ₪…» ובעל
# העסק ראה «בקשת פריסה». עכשיו: כשההודעה **מתארת הוראת קבע קיימת** וה-PLAN_REQUEST נשען רק על המילה — אין הצעת
# פריסה ואין מענה אוטומטי; כרטיס «לבדוק את הוראת הקבע», וההשהיה (כמו בבקשת פריסה — עד שבעל העסק בודק) נשארת, עם
# סיבה ייעודית. בקשה («אפשר בהוראת קבע?», «אני רוצה הוראת קבע», «אשלם בהוראת קבע»), «הוראת קבע» לבדה, שלילה («אין
# לי הוראת קבע», «לא ירד בהוראת קבע») ושאלה בלי גוף ראשון («יש לכם הוראת קבע?») — כמו קודם.
STANDING_ORDER_TAG = "standing_order_claim"
_SO_PHRASE_864 = r"ה?הוראת ה?קבע"
_SO_ANY_864_RX = _c(r"(?<![\w])[ובלשמכ]{0,2}" + _SO_PHRASE_864 + r"(?![\w])")
_SO_EXISTING_864_RX = _c(
    r"(?<![\w])ו?ש?(?:יש|קיימת|ישנה) (?:(?:לכם|לי|לנו|אצלכם|אצלי|כבר|פה|שם) ){0,3}(?:את )?" + _SO_PHRASE_864 + r"(?![\w])"
    r"|(?<![\w])" + _SO_PHRASE_864 + r" (?:(?:שלי|שלנו|הזו|הזאת|כבר|עדיין) ){0,2}"
    r"(?:(?:אמורה|צריכה|עומדת) ל(?:רדת|עבור|היכנס|הכנס|צאת)|יורדת|ירדה|תרד|פעילה|קיימת|בתוקף|עובדת|מסודרת)(?![\w])"
    r"|(?<![\w])ו?ש?(?:יורד|יורדת|יורדים|ירד|ירדה|נגבה|נגבית|מחויב|מחויבת|משולם|משולמת|עובר|עוברת|יוצא|יוצאת|משלם"
    r"|משלמת|משלמים|מחייבים|גובים|מורידים)(?: [^\s?!.,]+){0,3}? ו?ב" + _SO_PHRASE_864 + r"(?![\w])")
_SO_REQUEST_864_RX = _c(
    r"(?<![\w])ו?ש?(?:אפשר|ניתן|אפשרי|אפשרות|רוצה|רוצים|מבקש\w*|אשמח|נשמח|תעשו|לעשות|לפתוח|להקים|לסדר|להסדיר|לעבור"
    r"|נעשה|אעשה|אוכל|נוכל|תוכלו|מעדיפ\w*|עדיף|חדשה|נוספת|לא|אין|בלי|ביטלתי|ביטלנו|בוטלה|אם)(?![\w])")
_SO_FIRST_PERSON_864_RX = _c(r"(?<![\w])(?:שלי|שלנו|לי|לנו|אצלי|אני|אנחנו)(?![\w])")


# מנהל 867 (מבקר 651 · VVVVVVVVVVVVVVV): הודעות-מצב שעקפו את 864. «זה בהוראת קבע» / «החשבון כבר בהוראת קבע» — קביעה
# שהתשלום מוסדר בהוראת קבע ⇒ אותו כרטיס 🔁 של 864. «ההוראת קבע בוטלה» / «ביטלו לי את הוראת הקבע» — עדכון שההוראה
# כבר לא קיימת ⇒ לא בקשת פריסה ולא טענה שיש הוראה: כרטיס ייעודי, בלי הצעה, בלי מענה אוטומטי ובלי השהיה (כסף לא
# צפוי לרדת). בקשה לצד הביטול («הוראת הקבע בוטלה, אפשר לחדש?», «…אפשר בתשלומים?») נשארת בקשת פריסה.
STANDING_ORDER_CANCELLED_TAG = "standing_order_cancelled"
_SO_STATE_867_RX = _c(
    r"(?<![\w])(?:זה|זאת|הכל|הכול|התשלומ|החוב|החשבונ|החשבונית|החיוב)(?: (?:כבר|אמור|אמורה|אצלכמ|אצלי|מסודר|מוסדר)){0,2} "
    r"ב" + _SO_PHRASE_864 + r"(?![\w])")
_SO_CANCELLED_867_RX = _c(
    r"(?<![\w])" + _SO_PHRASE_864 + r" (?:(?:שלי|שלנו|הזו|הזאת|כבר|אצלכמ|אצלי) ){0,2}"
    r"(?:בוטלה|התבטלה|מבוטלת|נסגרה|הופסקה|פקעה|הסתיימה|נגמרה|לא בתוקפ|כבר לא (?:קיימת|פעילה|בתוקפ))(?![\w])"
    r"|(?<![\w])ו?ש?(?:ביטלו|סגרו|הפסיקו|ביטלתי|ביטלנו|סגרתי|סגרנו|הפסקתי|הפסקנו) (?:(?:לי|לנו|כבר) ){0,2}את "
    + _SO_PHRASE_864 + r"(?![\w])")
_SO_CANCEL_ASK_867_RX = _c(
    r"(?<![\w])ו?ש?(?:אפשר|ניתנ|אפשרי|אפשרות|רוצה|רוצימ|מבקש\w*|אשמח|נשמח|תעשו|לעשות|לפתוח|להקימ|לסדר|להסדיר|לעבור"
    r"|לחדש|תחדשו|נעשה|אעשה|אוכל|נוכל|תוכלו|מעדיפ\w*|עדיפ|חדשה|נוספת|אמ|לא (?:בוטלה|התבטלה|נסגרה|הופסקה|ביטלתי|ביטלנו|ביטלו))"
    r"(?![\w])")


def _standing_order_cancelled_867(text: str, t: str, ctx: Context, d: Decision) -> Decision:
    if "?" in t or _SO_CANCEL_ASK_867_RX.search(t):
        return d
    rest = _SO_CANCELLED_867_RX.sub(" ", t).strip(" ,.;:!?-־")
    if rest and respond(rest, ctx).intent is Intent.PLAN_REQUEST:
        return d            # «הוראת הקבע בוטלה, אשלם ב-3 תשלומים» — יש בקשת פריסה גם בלי המשפט על הביטול
    who = summary_name(ctx.customer_name)
    return replace(
        d, intent=Intent.UNKNOWN, reply=None, auto_send=False, plan=(), promise_date=None, requested_date=None,
        stop=Stop.NONE, pause_until=None, next_state=State.AWAITING_OWNER,
        escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), tags=d.tags + (STANDING_ORDER_CANCELLED_TAG,),
        owner_summary=(f"🔁 {who} כתב/ה שהוראת הקבע בוטלה / כבר לא פעילה — זו לא בקשת פריסה, ולא הוצעה פריסה. לא נשלח "
                       f"מענה אוטומטי; התזכורות לא הושהו. ההודעה: \"{_clip(text)}\""),
        owner_actions=("לבדוק אם הוראת הקבע אכן בוטלה ומה נגבה עד עכשיו",
                       "לחזור ללקוח/ה אישית ולסכם איך ישולם החוב"))


def _standing_order_gate_864(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent is not Intent.PLAN_REQUEST or d.secondary or CRISIS_TAG in d.tags or ctx.state == State.OPTED_OUT:
        return d
    t = normalize(text or "")
    if _SO_CANCELLED_867_RX.search(t):
        return _standing_order_cancelled_867(text, t, ctx, d)
    if not (_SO_EXISTING_864_RX.search(t) or _SO_STATE_867_RX.search(t)) or _SO_REQUEST_864_RX.search(t):
        return d
    if "?" in t and not _SO_FIRST_PERSON_864_RX.search(t):
        return d            # «יש לכם הוראת קבע?» — שאלה על אפשרות, לא הודעה על הוראה קיימת
    rest = _SO_ANY_864_RX.sub(" ", t).strip(" ,.;:!?-־")
    if rest and respond(rest, ctx).intent is Intent.PLAN_REQUEST:
        return d            # יש בקשת פריסה גם בלי המילה («יש הוראת קבע, ואת היתרה בתשלומים»)
    who = summary_name(ctx.customer_name)
    return replace(
        d, intent=Intent.UNKNOWN, reply=None, auto_send=False, plan=(), promise_date=None, requested_date=None,
        stop=Stop.PAUSE, pause_until=None, next_state=State.AWAITING_OWNER,
        escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), tags=d.tags + (STANDING_ORDER_TAG,),
        owner_summary=(f"🔁 {who} כתב/ה שיש הוראת קבע קיימת / שהתשלום יורד בהוראת קבע — זו לא בקשת פריסה, ולא הוצעה "
                       f"פריסה. לא נשלח מענה אוטומטי; התזכורות הושהו עד שתבדקו. ההודעה: \"{_clip(text)}\""),
        owner_actions=("לבדוק אם יש ללקוח/ה הוראת קבע פעילה ומה נגבה בפועל",
                       "לחזור ללקוח/ה אישית, ואז לחדש את התזכורות או לסגור"))


# פסיקת משפט 23.12 §5 (גבי מנוע): הוראת קבע **קיימת** באנגלית — «the payment is by standing order», «I have a direct debit
# set up», «it's on autopay» — הייתה «לא זיהיתי», בלי השהיה. עכשיו אותו כרטיס 🔁 של 864 (השהיה עד בדיקה, בלי מענה).
# בקשה / שאלה / שלילה («can I pay by standing order?», «I don't have a direct debit», «I'd like to set up…») ⇒ ללא שינוי.
_SO_EN_L5 = r"(?:a\s+|the\s+|my\s+|an\s+)?(?:standing\s+order|direct\s+debit|auto-?\s?pay(?:ment)?|automatic\s+(?:payment|debit))s?"
_SO_EN_EXIST_L5_RX = _ci(
    r"\b(?:i|we)(?:'ve|\s+have|\s+already\s+have|\s+got)\s+(?:already\s+)?" + _SO_EN_L5
    + r"(?:\s+(?:set\s+up|in\s+place|with\s+you|active|running|on\s+it))?"
    r"|\b(?:there(?:'s|\s+is)\s+(?:already\s+)?)" + _SO_EN_L5
    + r"|\b(?:it(?:'s|\s+is)|the\s+(?:payment|bill|invoice|debt|charge)\s+(?:is|goes|comes)|(?:i|we)\s+(?:pay|am\s+paying|'m\s+paying)"
    r"|it\s+(?:goes|comes)\s+out|it(?:'s|\s+is|\s+gets)\s+(?:paid|charged|debited))\s+(?:(?:already|out|automatically)\s+)?"
    r"(?:by|via|through|on|with)\s+" + _SO_EN_L5
    + r"|\b" + _SO_EN_L5 + r"\s+(?:is\s+)?(?:already\s+)?(?:set\s+up|in\s+place|active|running|should\s+(?:go\s+out|cover\s+it))", re.I)
_SO_EN_ASK_L5_RX = _ci(r"\?|\b(?:can|could|may|would|want|wanna|like|please|how|if|whether|set\s+one|open|start|create|"
                       r"don'?t|do\s+not|doesn'?t|didn'?t|no\s+longer|not|never|cancell?ed|stopped|ended|bounced|failed)\b", re.I)
_SO_EN_HE_L5_RX = re.compile(r"[\u0590-\u05ff\u0600-\u06ff\u0400-\u04ff]")


def _standing_order_en_gate_l5(text: str, ctx: Context, d: Decision) -> Decision:
    # QA #41: «it's paid by standing order» נקרא PAID_CLAIM בלי סכום — אותה טענה, לא תשלום שבוצע
    bare_paid = d.intent is Intent.PAID_CLAIM and d.paid_agorot is None and not (set(d.tags) - {"en_free_text"})
    if ((d.intent is not Intent.UNKNOWN and not bare_paid) or d.secondary or CRISIS_TAG in d.tags
            or ctx.state == State.OPTED_OUT or d.stop is Stop.PERMANENT or STANDING_ORDER_TAG in d.tags):
        return d
    t = normalize(text or "")
    if _SO_EN_HE_L5_RX.search(t) or not _SO_EN_EXIST_L5_RX.search(t) or _SO_EN_ASK_L5_RX.search(t):
        return d
    base = respond("יש לי הוראת קבע", ctx)
    if STANDING_ORDER_TAG not in base.tags or base.stop is not Stop.PAUSE:
        return d
    who = summary_name(ctx.customer_name)
    return replace(
        base, tags=tuple(dict.fromkeys(d.tags + base.tags)),
        owner_summary=(f"🔁 {who} כתב/ה (באנגלית) שהתשלום יורד בהוראת קבע / בחיוב אוטומטי קיים — זו לא בקשת פריסה, ולא "
                       f"הוצעה פריסה. לא נשלח מענה אוטומטי; התזכורות הושהו עד שתבדקו. ההודעה: \"{_clip(text)}\""))


# פסיקת משפט 23.12 §4 (גבי מנוע, «מומלץ»): הסרה שנכתבה בשם קרוב/ה — «בעלי ביקש שתפסיקו לשלוח לה», «תפסיקו לשלוח לאשתי»,
# «please stop messaging my mother» — נשארת `opt_out` קבוע (§30א(ד) חל על הכתובת), אבל הכרטיס אמר «דנה ביקש/ה להפסיק».
# עכשיו נוספת לכרטיס הערה שהבקשה נכתבה בשם קרוב/ה — כדי שבעל העסק יידע שמישהו אחר קורא את ההודעות. אין שינוי בהחלטה.
# במכוון בלי «אחי / אחותי / בני / בתי» (סלנג / משמעות כפולה).
_RELATIVE_L4_RX = _ci(
    r"(?<![\w])(?:ל|ש|ו|כש)?(?:בעלי|אשתי|ה?בעל\s+שלי|ה?אישה\s+שלי|ה?אשה\s+שלי|אמא\s+שלי|אבא\s+שלי|אמי|אבי|הורי|ה?הורימ\s+שלי"
    r"|ה?בנ\s+שלי|ה?בת\s+שלי|ה?ילד\s+שלי|ה?ילדה\s+שלי|ה?אח\s+שלי|ה?אחות\s+שלי|סבתא\s+שלי|סבא\s+שלי|סבתי|חמותי|חמי"
    r"|ה?בנ\s+הזוג\s+שלי|ה?בת\s+הזוג\s+שלי)(?![\w])"
    r"|\bmy\s+(?:husband|wife|mother|mom|mum|father|dad|son|daughter|brother|sister|grand(?:mother|ma|father|pa)|parents?"
    r"|partner|spouse|mother-in-law|father-in-law|kid|child)\b", re.I)
OPTOUT_BY_RELATIVE_NOTE = "(הבקשה נכתבה בשם קרוב/ה — ייתכן שמישהו אחר קורא את ההודעות במספר הזה.)"


def _optout_by_relative_l4(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent is not Intent.OPT_OUT or d.stop is not Stop.PERMANENT or CRISIS_TAG in d.tags or not d.owner_summary:
        return d
    if OPTOUT_BY_RELATIVE_NOTE in d.owner_summary or not _RELATIVE_L4_RX.search(normalize(text or "")):
        return d
    return replace(d, owner_summary=_note_before_quote_848(d.owner_summary, OPTOUT_BY_RELATIVE_NOTE))


# מנהל 866 (מבקר 650 · UUUUUUUUUUUUUUU): «נתתי לכם צ'ק דחוי ל-1.12», «שלחתי צ'ק דחוי לתאריך 15.12», «נתתי צ'ק לתאריך
# 20.12» ⇒ PAID_CLAIM נקי: כרטיס «טוען/ת ששילם/ה 1,200 ₪» וטיוטת «תודה שעדכנתם! … נבדוק את התשלום» — על צ'ק שעוד אי
# אפשר להפקיד. המנוע עצמו קובע (846/848) שצ'ק דחוי אינו כסף שהתקבל. עכשיו: צ'ק + «דחוי / מעותד», או צ'ק + מועד פירעון
# עתידי («לתאריך 20.12», «ל-1.12», «ייפרע ב-1.12») ⇒ תג `postdated_check`, כרטיס «📅 … צ'ק דחוי», בלי מענה אוטומטי;
# הכוונה נשארת PAID_CLAIM (אותה השהיה ואותה בדיקת בעל העסק), וכשהמועד ידוע ההשהיה של השיחה לא נגמרת לפניו.
# «נתתי לכם צ'ק» / «שילמתי בצ'ק ב-1.11» (בלי «דחוי» ובלי מועד פירעון), צ'ק שכבר נפרע / הופקד, ומועד שכבר עבר — כמו קודם.
POSTDATED_CHECK_TAG = "postdated_check"
_PDC_CHECK_866 = r"(?:צ['׳’]?ק\w*|שיק\w*|המחא\w+|che(?:ck|que)s?)"
_PDC_CHECK_866_RX = _ci(r"(?<![\w])[ובלשמכה]{0,3}" + _PDC_CHECK_866 + r"(?![\w])", re.I)
_PDC_WORD_866_RX = _ci(r"(?<![\w])ה?(?:דחוי\w*|מעותד\w*)(?![\w])|post-?\s?dated", re.I)
_PDC_DUE_866_RX = _ci(
    r"(?<![\w])(?:לתאריכ|למועד|ליומ|לפירעונ|לפרעונ|ל-?\s?(?=\d)|(?:ש?(?:ייפרע|יפרע|ייפדה|יפדה|יופקד|ניתנ להפקדה|אפשר להפקיד"
    r"|להפקיד|להפקדה|פירעונו?|פרעונו?|זמנ הפירעונ|dated|due)(?: \w+){0,2}? (?:ב-?\s?|רק ב-?\s?|on |for )?(?=\d)))", re.I)
_PDC_CASHED_866_RX = _ci(
    r"(?<![\w])(?:ש?(?:נפרע\w*|נפדה|נפדתה|הופקד\w*|הפקדתמ|הפקדת|הפקדתי|נמשכ\w*|ירד|ירדה|עבר|עברה|התקבל\w*|נכנס\w*|כובד\w*)"
    r"|חזר|חזרה|בוטל\w*|cashed|cleared|deposited|bounced)(?![\w])", re.I)
_PDC_ROLLOVER_DAYS_866 = 180     # «ל-1.11» שנאמר ב-8.11 מתפרש כשנה הבאה — רחוק מדי כדי להיות מועד של צ'ק דחוי


def _postdated_check_gate_866(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent is not Intent.PAID_CLAIM or d.secondary or d.tags or d.stop is not Stop.PAUSE \
            or ctx.state == State.OPTED_OUT:
        return d
    t = normalize(text or "")
    if not _PDC_CHECK_866_RX.search(t) or _PDC_CASHED_866_RX.search(t) or _check_voided_867(t):
        return d            # מנהל 867: צ'ק שבוטל (ושולם מחדש — אחרת השער הקודם כבר טיפל) אינו «צ'ק דחוי ממתין»
    word, due = _PDC_WORD_866_RX.search(t), _PDC_DUE_866_RX.search(t)
    if not word and not due:
        return d
    when, _vague_724 = extract_date_ctx(t, ctx) if due else (None, False)
    if due and when is None and _vague_724:
        return d            # מבקר 724: מועד שעבר לפני ימים ספורים ⇒ «לא ברור» — כמו מועד שעבר, «שילמתי» רגיל
    if when is not None and not 0 < (when - ctx.today).days <= _PDC_ROLLOVER_DAYS_866:
        return d            # המועד כבר עבר (או לא ברור) — נשאר «שילמתי» רגיל, בעל העסק בודק
    if when is None and not word:
        return d
    who = summary_name(ctx.customer_name)
    if when is not None:
        hd = _he_date(when, ctx.today)
        lead = f"📅 {who} כתב/ה שנמסר צ'ק דחוי למועד {hd}"
        pause_until = max(d.pause_until or ctx.today, when + timedelta(days=1))
        actions = ("לבדוק שהצ'ק אכן אצלכם ומה המועד שעליו",
                   f"לסמן «שולם» בחשבונית ירוקה רק אחרי שהצ'ק נפרע (מועד: {hd})",
                   "אין צ'ק אצלכם? לחזור ללקוח/ה אישית ולחדש את התזכורות")
    else:
        lead = f"📅 {who} כתב/ה שנמסר צ'ק דחוי (בלי מועד בהודעה)"
        pause_until = d.pause_until
        actions = ("לבדוק שהצ'ק אכן אצלכם ומה המועד שעליו",
                   "לסמן «שולם» בחשבונית ירוקה רק אחרי שהצ'ק נפרע",
                   "אין צ'ק אצלכם? לחזור ללקוח/ה אישית ולחדש את התזכורות")
    return replace(
        d, reply=None, auto_send=False, pause_until=pause_until,
        escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank), tags=d.tags + (POSTDATED_CHECK_TAG,),
        owner_summary=(f"{lead} — צ'ק דחוי אינו כסף שהתקבל עד שייפרע, ולכן זה לא נרשם כתשלום שבוצע. לא נשלח מענה "
                       f"אוטומטי; התזכורות הושהו עד שתבדקו. ההודעה: \"{_clip(text)}\""),
        owner_actions=actions)


# מנהל 867 (מבקר 652 · WWWWWWWWWWWWWWW + שארית 866 א): צ'ק שהלקוח עצמו כותב שבוטל / חזר. «נתתי צ'ק דחוי ל-1.12 אבל
# ביטלתי אותו», «…וביטלתי אותו בבנק», «נתתי צ'ק ל-1.12 אבל עשיתי עליו ביטול» ⇒ קיבלו את כרטיס 📅 של 866 והשהיה עד
# 2.12 — שלושה שבועות בלי תזכורות על כסף שלא יגיע; «נתתי צ'ק דחוי ל-1.12 והוא חזר», «נתתי צ'ק ועשיתי עליו ביטול»,
# «שילמתי בצ'ק שביטלתי» ⇒ «טוען/ת ששילם/ה» + טיוטת «תודה שעדכנתם». עכשיו: כמו «נתתי צ'ק והוא חזר» (848) — תשלום
# שלא עבר: תגים `payment_failed` + `check_voided`, כרטיס ⚠️ ייעודי, טיוטת קישור תשלום **לאישור**, בלי השהיה.
# «…אבל ביטלתי אותו והעברתי בביט» (שולם מחדש) ⇒ טענת תשלום רגילה, בלי כרטיס 📅. שלילה («לא ביטלתי אותו», «לא אבטל»,
# «הוא לא חזר») וחלוקה שכבר סומנה חלקית — כמו קודם.
CHECK_VOIDED_TAG = "check_voided"
_CV_CHECK_867 = r"[ובלשמכה]{0,3}" + _PDC_CHECK_866
_CV_VOID_867_RX = _ci(
    r"(?<![\w])(?:ו|ש|ו?אז\s+)?(?:ביטלתי|ביטלנו)\s+(?:כבר\s+)?(?:אותו|אותמ|את\s+זה|את\s+" + _CV_CHECK_867 + r")(?![\w])"
    r"|(?<![\w])ו?(?:עשיתי|עשינו|נתתי|נתנו|שמתי|שמנו|הוצאתי|הוצאנו)\s+"
    r"(?:(?:עליו|עליהמ|לו|להמ|לבנק|בבנק|על\s+" + _CV_CHECK_867 + r")\s+){0,2}(?:הוראת\s+)?ביטול(?![\w])"
    r"|(?<![\w])" + _CV_CHECK_867 + r"\s+(?:ה?דחוי\w*\s+)?ש(?:ביטלתי|ביטלנו)(?![\w])"
    r"|(?<![\w])(?:ו|אבל\s+|אכ\s+|ש)?(?:הוא|המ)\s+(?:כבר\s+|שוב\s+)?"
    r"(?:בוטל\w*|חזר\w*|הוחזר\w*|סורב\w*|לא\s+כובד\w*|לא\s+נפרע\w*)(?![\w])"
    r"|\b(?:cancell?ed|stopped|voided)\s+(?:it|the\s+che(?:ck|que)|payment\s+on\s+(?:it|the\s+che(?:ck|que)))\b"
    r"|\bit\s+(?:has\s+|was\s+|got\s+)?(?:bounced|returned)\b", re.I)
_CV_NEG_BEFORE_867_RX = _ci(r"(?:(?<![\w])(?:לא|בלי|אמ|if|not|never|did\s*n'?t|have\s*n'?t|has\s*n'?t)|n't)\s+(?:\w+\s+)?$")


def _check_voided_867(t: str) -> re.Match[str] | None:
    """ההתאמה של «ביטלתי אותו / עשיתי עליו ביטול / והוא חזר» (לא בשלילה ולא בתנאי) בהודעה שמזכירה צ'ק; אחרת None."""
    t = t.translate(_FINALS)
    if not _PDC_CHECK_866_RX.search(t):
        return None
    for m in _CV_VOID_867_RX.finditer(t):
        if not _CV_NEG_BEFORE_867_RX.search(t[:m.start()]):
            return m
    return None


# מנהל 954: «שילמתי בצ'ק 600 אבל הוא חזר» — מאז 954 הסכום שאחרי «בצ'ק» מחולץ ⇒ ההחלטה מגיעה לכאן עם תג partial /
# overpaid_claim, והשער (שמדלג על כל החלטה מתויגת — חלוקות שכבר סומנו חלקית) היה מפספס אותה ⇒ «שילם/ה חלק (600 ₪)» על
# צ'ק שחזר. תג-סכום יחיד שנובע מ«פועל תשלום + בצ'ק + סכום» אינו חלוקה ⇒ השער חל כמו לפני 954.
_CHK_AMOUNT_954_RX = _c(
    r"(?<![\w])(?:שילמ\w*|שלמת\w*|העבר\w*|הפקד\w*|שלחת\w*|נתתי|מסרתי)\s+(?:[^\s\d.,!?]+\s+){0,3}?"
    r"ב-?\s?ה?(?:צ['׳’]?ק|שיק|המחאה)\s+(?:₪\s*)?(?:\d|(?:" + _HE_NUMTOK + r")(?![\w]))")


def _check_voided_gate_867(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent is not Intent.PAID_CLAIM or d.secondary or d.stop is not Stop.PAUSE or ctx.state == State.OPTED_OUT:
        return d
    t = normalize(text or "")
    if d.tags and (d.tags not in (("partial",), ("overpaid_claim",))
                   or not _CHK_AMOUNT_954_RX.search(t.translate(_FINALS))):
        return d
    m = _check_voided_867(t)
    if not m or _PAID_AGAIN_AFTER_848_RX.search(t, m.end()):
        return d            # «…ביטלתי אותו והעברתי בביט» — שילם שוב; טענת תשלום רגילה
    d = replace(d, tags=(), paid_agorot=None)     # מנהל 954: סכום של צ'ק שחזר אינו «שולם חלק»
    who = summary_name(ctx.customer_name)
    when = extract_date_ctx(t, ctx)[0] if _PDC_DUE_866_RX.search(t) else None
    if when is not None and not 0 < (when - ctx.today).days <= _PDC_ROLLOVER_DAYS_866:
        when = None
    what = f"הצ'ק הדחוי (מועד: {_he_date(when, ctx.today)})" if when is not None else \
        ("הצ'ק הדחוי" if _PDC_WORD_866_RX.search(t) else "הצ'ק")
    lead = (f"⚠️ {who} כתב/ה ש{what} שמסר/ה בוטל / חזר — לפי ההודעה כסף לא צפוי להגיע מהצ'ק הזה, ולכן זה לא נרשם "
            f"כתשלום. התזכורות לא הושהו.")
    actions = ("לא להסתמך על הצ'ק; אם הוא אצלכם — לבדוק מול הבנק לפני הפקדה",
               "לסכם עם הלקוח/ה תשלום חלופי (קישור תשלום / העברה / ביט)")
    base = respond(_PF_CANONICAL, ctx)        # הנוסח הקבוע של how_to_pay לפי ההקשר (קישור / בלי קישור / מטבע מעורב)
    if base.intent is Intent.HOW_TO_PAY and not base.secondary and base.stop is Stop.NONE:
        tags = tuple(dict.fromkeys(base.tags + (PAYMENT_FAILED_TAG, CHECK_VOIDED_TAG)))
        tail = "טיוטת קישור תשלום מחכה לאישור." if base.reply else "לא נשלח מענה אוטומטי; נדרש מענה אישי."
        return replace(
            base, auto_send=False, escalate=max(base.escalate, Escalation.NORMAL, key=_esc_rank), tags=tags,
            owner_summary=f"{lead} {tail} ההודעה: \"{_clip(text)}\"", owner_actions=actions)
    return replace(
        d, reply=None, auto_send=False, escalate=max(d.escalate, Escalation.NORMAL, key=_esc_rank),
        tags=d.tags + (PAYMENT_FAILED_TAG, CHECK_VOIDED_TAG),
        owner_summary=(f"{lead.replace('התזכורות לא הושהו.', 'התזכורות הושהו עד שתבדקו.')} לא נשלח מענה אוטומטי; "
                       f"נדרש מענה אישי. ההודעה: \"{_clip(text)}\""),
        owner_actions=actions)


# מנהל 867 (מבקר 651 · VVVVVVVVVVVVVVV, חלק ב): «נתתי לכם 3 צ'קים דחויים» / «מסרתי 3 צ'קים» — הלקוח מודיע שכבר מסר
# צ'קים, אבל «3 צ'קים» נקרא כבקשת פריסה ל-3 תשלומים ⇒ טיוטת «בשמחה. הצעה לפריסת 1,200 ₪…». עכשיו: כרטיס 📅 «נמסרו
# צ'קים» (תג `postdated_check`, כמו 866), בלי הצעה ובלי מענה אוטומטי, עם אותה השהיה של טענת תשלום (רק בעל העסק
# משחרר). בקשה / עתיד / שאלה («אפשר 3 צ'קים דחויים?», «אתן לכם 3 צ'קים», «נתתי 3 צ'קים, אפשר לפרוס את היתרה?») —
# נשארת בקשת פריסה; צ'קים שבוטלו / חזרו — לא נוגעים (נשאר לבעל העסק כמו קודם).
_CG_GIVEN_867_RX = _ci(
    r"(?<![\w])(?:ו|ש|כבר\s+)?(?:נתתי|נתנו|מסרתי|מסרנו|שלחתי|שלחנו|השארתי|השארנו|הבאתי|הבאנו|העברתי|העברנו|הפקדתי|הפקדנו"
    r"|קיבלתמ|יש\s+(?:לכמ|אצלכמ))\s+(?:(?:כבר|לכמ|לכ|לו|לה|אצלכמ|במשרד|ממני|את|שלי)\s+){0,3}"
    r"(?:ה?-?\s?(?P<n>\d{1,2})\s+|שני\s+|שלושה\s+|ארבעה\s+|כמה\s+|את\s+(?:כל\s+)?)?ה?(?:צ['׳’]?קימ|שיקימ|המחאות)(?![\w])")
_CG_ASK_867_RX = _ci(
    r"(?<![\w])ו?ש?(?:אפשר|ניתנ|אפשרי|אפשרות|רוצה|רוצימ|מבקש\w*|אשמח|נשמח|אתנ|נתנ|אמסור|אשלח|אביא|אוכל|נוכל|תוכלו"
    r"|מעדיפ\w*|עדיפ|לפרוס|פריסה|תשלומימ\s+נוספימ|עוד|אמ|לא)(?![\w])")


def _checks_given_gate_867(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent is not Intent.PLAN_REQUEST or d.secondary or CRISIS_TAG in d.tags or ctx.state == State.OPTED_OUT:
        return d
    t = normalize(text or "")
    m = _CG_GIVEN_867_RX.search(t)
    if not m or "?" in t or _CG_ASK_867_RX.search(t) or _PDC_CASHED_866_RX.search(t) or _check_voided_867(t):
        return d
    rest = (t[:m.start()] + " " + t[m.end():]).strip(" ,.;:!?-־")
    rest = _PDC_WORD_866_RX.sub(" ", rest).strip(" ,.;:!?-־")
    if rest and respond(rest, ctx).intent is Intent.PLAN_REQUEST:
        return d            # יש בקשת פריסה גם בלי המשפט על הצ'קים
    base = respond("שילמתי", ctx)             # ההשהיה והמצב של טענת תשלום — כמו צ'ק דחוי יחיד (866)
    if base.intent is not Intent.PAID_CLAIM or base.secondary or base.tags or base.stop is not Stop.PAUSE:
        return d
    who = summary_name(ctx.customer_name)
    n = f"{m.group('n')} " if m.group("n") else ""
    kind = "צ'קים דחויים" if _PDC_WORD_866_RX.search(t) else "צ'קים"
    return replace(
        base, reply=None, auto_send=False, paid_agorot=None,
        escalate=max(base.escalate, Escalation.NORMAL, key=_esc_rank), tags=base.tags + (POSTDATED_CHECK_TAG,),
        owner_summary=(f"📅 {who} כתב/ה שכבר נמסרו {n}{kind} — זו לא בקשת פריסה, ולא הוצעה פריסה. צ'ק אינו כסף שהתקבל "
                       f"עד שייפרע, ולכן זה לא נרשם כתשלום שבוצע. לא נשלח מענה אוטומטי; התזכורות הושהו עד שתבדקו. "
                       f"ההודעה: \"{_clip(text)}\""),
        owner_actions=("לבדוק שהצ'קים אכן אצלכם, כמה הם ומה המועדים שעליהם",
                       "לסמן «שולם» בחשבונית ירוקה רק אחרי שהצ'קים נפרעו",
                       "אין צ'קים אצלכם? לחזור ללקוח/ה אישית ולחדש את התזכורות"))


# מנהל 953 (מבקר 774 · OOOOOOOOOOOOOOOOOOOO 🟡): טענת יתרה **בלי פועל תשלום**, כשהיא כל ההודעה — «נשארו לי 200 לשלם»,
# «נשאר רק 200», «אני חייבת רק 200», «I owe only 200 now», «only 200 left to pay» — הייתה «הודעה שלא זיהיתי». הלקוח/ה
# אומר/ת שהיתרה קטנה מהרשום: או ששולם חלק, או שהסכום שנוי במחלוקת — לא מנחשים איזה מהשניים. כרטיס לבעל העסק עם שני
# הסכומים, השהיה כמו טענת תשלום, **בלי מענה אוטומטי** ובלי paid_agorot. רק כשההודעה כולה היא הטענה (fullmatch), הסכום
# קטן מהחוב, ואין אחריה כיס / נושה אחר («נשארו לי 200» בלי «לשלם» = הכסף שלי ⇒ לא נוגעים).
BALANCE_CLAIM_TAG = "balance_claim"
_BC_N_953 = r"(?:₪\s*)?(?P<n>\d{1,3}(?:,\d{3})+|\d+)(?:\.(?P<f>\d{1,2}))?(?:\s*(?:₪|ש\"ח|שח|שקלימ|שקל|nis|ils|shekels?))?"
_BC_953_RX = _c(
    r"(?:(?:נשאר\w{0,2}|נותר\w{0,2})\s+(?:לי\s+|לנו\s+)(?:רק\s+|עוד\s+)*" + _BC_N_953 + r"\s+(?:לשלמ|לתשלומ)"
    # QA40-C1: «נשארה לי יתרה של 300», «נותרה לנו יתרת חוב של 300», «נשאר לי לשלם (רק) 300»
    r"|(?:נשאר\w{0,2}|נותר\w{0,2})\s+(?:לי\s+|לנו\s+)?(?:רק\s+|עוד\s+)*(?:יתרה|יתרת\s+חוב|חוב)\s+(?:של\s+)?"
    + _BC_N_953.replace("<n>", "<n8>").replace("<f>", "<f8>") + r"(?:\s+(?:לשלמ|לתשלומ|בלבד))?"
    r"|(?:נשאר\w{0,2}|נותר\w{0,2})\s+(?:לי|לנו)\s+(?:לשלמ|לתשלומ)\s+(?:רק\s+|עוד\s+)*"
    + _BC_N_953.replace("<n>", "<n9>").replace("<f>", "<f9>") + r"(?:\s+בלבד)?"
    r"|my\s+(?:remaining\s+)?balance\s+is\s+(?:only\s+|just\s+|now\s+)*"
    + _BC_N_953.replace("<n>", "<n10>").replace("<f>", "<f10>") + r"(?:\s+now)?"
    r"|(?:נשאר\w{0,2}|נותר\w{0,2})\s+(?:רק\s+|עוד\s+)+" + _BC_N_953.replace("<n>", "<n2>").replace("<f>", "<f2>")
    + r"(?:\s+(?:לשלמ|לתשלומ|בלבד))?"
    r"|(?:נשאר\w{0,2}|נותר\w{0,2})\s+" + _BC_N_953.replace("<n>", "<n3>").replace("<f>", "<f3>") + r"\s+(?:לשלמ|לתשלומ)"
    r"|(?:אני\s+|אנחנו\s+)?(?:חייב|חייבת|חייבימ)\s+(?:לכמ\s+|לכ\s+|לך\s+)?(?:רק\s+|עוד\s+)+"
    + _BC_N_953.replace("<n>", "<n4>").replace("<f>", "<f4>") + r"(?:\s+בלבד)?"
    r"|(?:i|we)\s+(?:(?:now|still|only|just)\s+)+owe\s+(?:you\s+|u\s+)?(?:(?:only|just|another)\s+)?"
    + _BC_N_953.replace("<n>", "<n5>").replace("<f>", "<f5>") + r"(?:\s+(?:now|more))?"
    r"|(?:i|we)\s+owe\s+(?:you\s+|u\s+)?(?:only|just)\s+" + _BC_N_953.replace("<n>", "<n6>").replace("<f>", "<f6>")
    + r"(?:\s+(?:now|more))?"
    r"|(?:there(?:'s|\s+is|\s+are)\s+)?(?:only\s+|just\s+)?" + _BC_N_953.replace("<n>", "<n7>").replace("<f>", "<f7>")
    + r"\s+(?:(?:left|more|remaining)\s+to\s+(?:pay|go)|to\s+go|still\s+(?:owed|due|unpaid|outstanding))"
    # מנהל 960 (QA40 C1): «נשארה לי יתרה של 300» / «נותרה יתרה בסך 300 ₪» — אותה טענת יתרה, עם המילה «יתרה» לפני הסכום.
    r"|(?:נשאר\w{0,2}|נותר\w{0,2})\s+(?:לי\s+|לנו\s+)?(?:רק\s+|עוד\s+)*יתרה\s+(?:של\s+|בסכ\s+|על\s+סכ\s+)?(?:רק\s+)?"
    + _BC_N_953.replace("<n>", "<n11>").replace("<f>", "<f11>") + r"(?:\s+(?:לשלמ|לתשלומ|בלבד))?)")


def _balance_claim_gate_953(text: str, ctx: Context, d: Decision) -> Decision:
    if (d.intent is not Intent.UNKNOWN or d.secondary or CRISIS_TAG in d.tags or ctx.state == State.OPTED_OUT
            or getattr(ctx, "mixed_currency", False)):
        return d
    t = normalize(text or "").translate(_FINALS).strip(" \t\n,.;:!-־")
    m = _BC_953_RX.fullmatch(t) if t and "?" not in t else None
    if not m:
        return d
    g = m.groupdict()
    whole = next(v for k, v in g.items() if k.startswith("n") and v)
    frac = next((v for k, v in g.items() if k.startswith("f") and v), None) or "0"
    rem = int(whole.replace(",", "")) * 100 + int(frac.ljust(2, "0"))
    if not 1000 <= rem < ctx.total_agorot:   # פחות מ-10 ⇒ כנראה לא סכום («נשארו רק 2»)
        return d
    base = respond("שילמתי", ctx)             # ההשהיה והמצב של טענת תשלום (כמו 866 / 867)
    if base.intent is not Intent.PAID_CLAIM or base.secondary or base.tags or base.stop is not Stop.PAUSE:
        return d
    who = summary_name(ctx.customer_name)
    total = fmt_amount(ctx.total_agorot, ctx.currency)
    return replace(
        base, reply=None, auto_send=False, paid_agorot=None,
        escalate=max(base.escalate, Escalation.NORMAL, key=_esc_rank), tags=base.tags + ("partial", BALANCE_CLAIM_TAG),
        owner_summary=(f"{who} כתב/ה שנשארו רק {fmt_amount(rem, ctx.currency)} לתשלום, מתוך {total} הרשומים — כלומר "
                       f"לדבריו/ה שולמו כ-{fmt_amount(ctx.total_agorot - rem, ctx.currency)}, או שהסכום שנוי במחלוקת "
                       f"(לא נכתב ששולם). לא נשלח מענה אוטומטי; התזכורות הושהו עד שתבדקו. "
                       f"ההודעה: \"{_clip(text)}\""),
        owner_actions=("לבדוק מול הרישומים אם התקבל תשלום חלקי, ולעדכן את היתרה",
                       "לא התקבל תשלום? לברר עם הלקוח/ה על מה מבוססת היתרה שציין/ה, ולחדש את התזכורות"))


# מנהל 955 (מבקר 776 · QQQQQQQQQQQQQQQQQQQQ 🟡): «נשארו 2 תשלומים» / «נשארו לי עוד 2 תשלומים» / «only 2 payments left» /
# «I have 2 installments left» — דיווח על הסדר **קיים** (בלי «שילמתי») נקרא כבקשת פריסה: הלקוח/ה קיבל/ה «בשמחה. הצעה
# לפריסת 1,200 ₪…» על כל החוב, ובעל העסק «ביקש/ה פריסה ל-2 תשלומים». עכשיו, כמו 953: כשההודעה כולה היא ההצהרה (אותו
# זיהוי של 916, ומלבדו רק מילות מילוי) ⇒ לא מוצעת פריסה, **בלי מענה אוטומטי**, השהיה כמו טענת תשלום, וכרטיס 🔢
# `installments_left_claim` שמצטט את הניסוח. שאלה («נשארו 2 תשלומים?»), בקשה («אפשר לפרוס…», «I can do 200 a month»),
# וכל מילה נוספת שאינה מילוי ⇒ ללא שינוי.
_INST_FILL_955_RX = _c(
    r"(?<![\w'])(?:לי|לנו|עוד|רק|עדיינ|בלבד|לסיומ|לסיימ|עד\s+הסופ|סכ\s*הכל|בסכ\s*הכל|כרגע|עכשיו"
    r"|only|just|i|we|have|i've|we've|got|still|there|are|is|'s|more|left|remaining|to\s+go|to\s+finish|now|in\s+total|until\s+the\s+end)(?![\w'])")


def _installments_left_gate_955(text: str, ctx: Context, d: Decision) -> Decision:
    if (d.intent is not Intent.PLAN_REQUEST or d.secondary or CRISIS_TAG in d.tags or ctx.state == State.OPTED_OUT
            or d.stop is Stop.PERMANENT):
        return d
    t = normalize(text or "").translate(_FINALS).strip(" \t\n,.;:!-־")
    if not t or "?" in t:
        return d
    m = _INST_LEFT_916_RX.search(_declared_only_911(t))
    quote = installments_remaining_quote_920(normalize(text or ""))
    if not m or not quote or m.group(0) not in t:
        return d
    rest = t.replace(m.group(0), " ", 1)
    if _INST_FILL_955_RX.sub(" ", rest).strip(" \t\n,.;:!-־"):
        return d
    base = respond("שילמתי", ctx)             # ההשהיה והמצב של טענת תשלום (כמו 953)
    if base.intent is not Intent.PAID_CLAIM or base.secondary or base.tags or base.stop is not Stop.PAUSE:
        return d
    who = summary_name(ctx.customer_name)
    return replace(
        base, reply=None, auto_send=False, paid_agorot=None, plan=None,
        escalate=max(base.escalate, Escalation.NORMAL, key=_esc_rank), tags=base.tags + ("partial", INSTALLMENTS_LEFT_TAG),
        owner_summary=(f"🔢 {who} כתב/ה «{quote}» — דיווח על תשלומים שנותרו, לא בקשת פריסה, ולא הוצעה פריסה. זו ספירת "
                       f"תשלומים, לא סכום: לדבריו/ה יש כבר הסדר וחלק ממנו שולם (לא נכתב ששולם). "
                       + ("" if (ctx.plan_approved and ctx.offered_plan) else "לא רשום הסדר תשלומים במערכת — לבדוק מה סוכם. ")
                       + f"לא נשלח מענה אוטומטי; התזכורות הושהו עד שתבדקו. "
                       f"ההודעה: \"{_clip(text)}\""),
        owner_actions=("לבדוק מה סוכם עם הלקוח/ה ומה התקבל בפועל, ולעדכן את היתרה",
                       "אין הסדר ולא התקבל תשלום? לחזור ללקוח/ה אישית ולחדש את התזכורות"))


def _note_before_quote_848(summary: str, note: str) -> str:
    """מוסיף הערה לכרטיס לפני ציטוט ההודעה («… ההודעה: "…"»), כדי שלא תיבלע אחרי ציטוט ארוך."""
    head, sep, tail = summary.partition(" ההודעה:")
    return f"{head} {note}{sep}{tail}".strip() if sep else f"{summary} {note}".strip()


# מנהל 886 (מבקר 667 LLLLLLLLLLLLLLLL): «לא יכול לשלם» שכל הסיבה שלו היא תקלה טכנית — «I can't pay, my card was declined»,
# «לא יכול לשלם, הקישור לא עובד», «I can't pay because the link is broken» — נקרא כקושי כספי (הצעת פריסה + «סיפר/ה על
# קושי») או כמחלוקת, אף שהלקוח רוצה לשלם עכשיו והתשלום נתקע. עכשיו: כשמלבד התקלה נשאר רק פתיח «לא יכול לשלם» חשוף (או
# כלום — «the link is broken» לבדו) ⇒ כרטיס 💳 payment_failed כמו 730. כל מילה נוספת («אין לי כסף», «פוטרתי», «כרגע»,
# «על זה») ⇒ ללא שינוי: קושי אמיתי / מחלוקת אמיתית נשארים.
_PF_LINK_EN_886 = _ci(
    r"\b(?:the\s+|your\s+|this\s+|that\s+)?(?:payment\s+|pay\s+)?link\s+(?:you\s+sent\s+(?:me\s+)?)?"
    r"(?:is\s+|was\s+|'s\s+)?(?:not\s+working|broken|dead|down|expired|invalid"
    r"|(?:does\s*n'?t|does\s+not|wo\s*n'?t|will\s+not|did\s*n'?t|did\s+not|is\s*n'?t|is\s+not)\s+(?:work|open|load)(?:ing)?)\b")
_PF_BARE_CANT_886 = _ci(
    r"(?:(?:i|we)\s+)?(?:can\s*n?o?'?t|cannot|can\s+not|am\s+unable\s+to|are\s+unable\s+to|unable\s+to|could\s*n'?t|could\s+not)"
    r"\s+pay(?:\s+(?:it|this|the\s+(?:invoice|bill)))?(?:\s*,?\s*(?:because|since|as|cause|coz|cuz|-))?"
    r"|(?:(?:אני|אנחנו)\s+)?לא\s+(?:יכול|יכולה|יכולים|יכולות|מצליח|מצליחה|מצליחים|הצלחתי|הצלחנו)\s+לשלם"
    r"(?:\s+(?:את\s+זה|את\s+החשבונית|את\s+החוב))?(?:\s*,?\s*(?:כי|בגלל\s+ש|מכיוון\s+ש|-))?")


def _cant_pay_is_technical_886(t: str, d: Decision, m: re.Match[str] | None) -> bool:
    if d.intent not in (Intent.CANT_PAY, Intent.DISPUTE, Intent.UNKNOWN) or d.stop is Stop.PERMANENT:
        return False
    if set(d.secondary) - {Intent.CANT_PAY, Intent.HOW_TO_PAY}:
        return False
    link = _PF_LINK_EN_886.search(t)
    f = link or m or _PAY_FAILED_KNOWN.search(t)
    if not f:
        return False
    trim = " ,.;:!?-־"
    rest = (t[:f.start()] + " " + t[f.end():]).strip(trim)
    rest = re.sub(r"\s+(?:לי|לנו|אצלי|אצלנו|for\s+me|for\s+us|at\s+all)$", "", rest).strip(trim)
    rest = re.sub(r"(?:^|\s+)(?:my|our|the|your)$", "", rest).strip(trim)   # «…, my | card was declined»
    if not rest:
        # התקלה לבדה: רק הניסוח האנגלי החדש (היתר כבר מטופל למטה, עם בדיקות המחלוקת שלו)
        return link is not None and d.intent is not Intent.CANT_PAY
    return bool(_PF_BARE_CANT_886.fullmatch(rest))


def _payment_failure_gate(text: str, ctx: Context, d: Decision) -> Decision:
    if CRISIS_TAG in d.tags or PAYMENT_FAILED_TAG in d.tags or d.stop is Stop.PERMANENT or ctx.state == State.OPTED_OUT:
        return d
    t = normalize(text or "")
    if d.intent is Intent.PAID_CLAIM:
        # מנהל 848 (מבקר 634): «שילמתי 1200 בצ'ק שחזר» / «…בכרטיס שנדחה» — התשלום שנטען נכשל.
        failed = _paid_method_failed_848(t)
        if failed == 2 and PAID_PART_FAILED_TAG not in d.tags:
            return replace(
                d, tags=d.tags + (PAID_PART_FAILED_TAG,),
                owner_summary=_note_before_quote_848(
                    d.owner_summary or "", "⚠️ לפי ההודעה חלק מהתשלום לא עבר (צ'ק שחזר / כרטיס שנדחה / העברה שלא "
                                           "יצאה) — החלק הזה לא נספר."),
                owner_actions=d.owner_actions + ("לברר מול הלקוח/ה תשלום חלופי לחלק שלא עבר",))
        # מנהל 855: חלוקת שברים שחלק ממנה חזר («חצי בביט וחצי בצ'ק שחזר») כבר סומנה חלקית — לא «התשלום נכשל» כולו
        if failed == 1 and not d.secondary and PAID_PART_FAILED_TAG not in d.tags:
            base = respond(_PF_CANONICAL, ctx)
            if base.intent is Intent.HOW_TO_PAY:
                return _payment_failure_card(
                    replace(base, tags=tuple(x for x in base.tags if x != PAYMENT_FAILED_TAG)), text, ctx)
            return replace(d, tags=d.tags + (PAYMENT_FAILED_TAG,), auto_send=False, reply=None,
                           owner_summary=(f"💳 {summary_name(ctx.customer_name)} מדווח/ת על תשלום שלא עבר: "
                                          f"\"{_clip(text)}\". נדרש מענה אישי."))
        return d
    m = _PAY_FAILED.search(t)
    if d.intent is Intent.HOW_TO_PAY:
        return _payment_failure_card(d, text, ctx) if m or _PAY_FAILED_KNOWN.search(t) else d
    bare = _cant_pay_is_technical_886(t, d, m)
    if bare:
        base = respond(_PF_CANONICAL, ctx)
        if base.intent is Intent.HOW_TO_PAY:
            return _payment_failure_card(
                replace(base, tags=tuple(x for x in base.tags if x != PAYMENT_FAILED_TAG)
                        + tuple(x for x in d.tags if x == EN_FREE_TEXT_TAG and x not in base.tags)), text, ctx)
    # מנהל 870: «הוראת קבע לא עובדת» (בלי ה״א) נושאת כוונה משנית «בקשת פריסה» רק בגלל הצירוף «הוראת קבע» עצמו.
    # בקשת פריסה אמיתית לצד התקלה («…, אפשר לפרוס ל-3 תשלומים?») ⇒ ללא שינוי.
    so_only = bool(m) and d.secondary == (Intent.PLAN_REQUEST,) and "הוראת" in m.group()
    if so_only:
        so_rest = (t[:m.start()] + " " + t[m.end():]).strip(" ,.;:!?-־")
        so_d = respond(so_rest, ctx) if so_rest else None
        so_only = so_d is None or (so_d.intent is not Intent.PLAN_REQUEST and Intent.PLAN_REQUEST not in so_d.secondary)
    # מנהל 871: תקלת אמצעי תשלום לצד הבטחה («ביט לא עובד, אשלם מחר», «הבנק לא עובד היום, אשלם מחר») נקראה כמחלוקת עם
    # הבטחה משנית ⇒ «🔴 חולק/ת על החוב» ללקוח שמבטיח לשלם. בלי התקלה ההודעה היא הבטחה נקייה ⇒ ההבטחה, עם הערת 💳.
    # אותו דבר לבקשת פריסה (שארית 870 א): «הוראת הקבע לא עובדת, אפשר לפרוס ל-3 תשלומים?» ⇒ בקשת פריסה עם הערת 💳.
    if m and d.intent is Intent.DISPUTE and d.secondary in ((Intent.PROMISE,), (Intent.PLAN_REQUEST,)) and not _PF_KEEPS_DISPUTE.search(t):
        pr_rest = (t[:m.start()] + " " + t[m.end():]).strip(" ,.;:!?-־")
        pr_d = respond(pr_rest, ctx) if pr_rest else None
        if pr_d is not None and pr_d.intent is d.secondary[0] and not pr_d.secondary:
            return replace(pr_d, owner_summary=_note_before_quote_848(
                (pr_d.owner_summary or "").replace(_clip(pr_rest), _clip(text)),
                "💳 לפי ההודעה אמצעי תשלום לא עבד — כדאי להציע דרך תשלום אחרת."))
    if not m or (d.secondary and not so_only):
        return d
    if d.intent is Intent.UNKNOWN:
        if d.stop is not Stop.NONE or set(d.tags) - {EN_FREE_TEXT_TAG}:
            return d
    elif d.intent is Intent.DISPUTE:
        # «אתר התשלום לא עובד» נקרא כמחלוקת רק בגלל «לא עובד». טענה אמיתית נגד החוב («…, אני לא משלמת על זה»,
        # «…והשירות היה גרוע») ⇒ נשאר מחלוקת.
        if _PF_KEEPS_DISPUTE.search(t):
            return d
        rest = (t[:m.start()] + " " + t[m.end():]).strip(" ,.;:!?-־")
        if rest and respond(rest, ctx).intent is Intent.DISPUTE:
            return d
        if _PF_DEBT_UNCLEAR_868.search(rest):
            return replace(d, owner_summary=_note_before_quote_848(
                d.owner_summary or "", "💳 לפי ההודעה גם אמצעי התשלום לא עבד — אחרי הבירור כדאי להציע דרך תשלום אחרת."))
    else:
        return d
    base = respond(_PF_CANONICAL, ctx)        # הנוסח הקבוע של how_to_pay לפי ההקשר (קישור / בלי קישור / מטבע מעורב)
    if base.intent is not Intent.HOW_TO_PAY:
        return d
    return _payment_failure_card(replace(base, tags=tuple(x for x in base.tags if x != PAYMENT_FAILED_TAG)), text, ctx)


# מנהל 871 (מבקר 656 AAAAAAAAAAAAAAAA): מכשיר / חיבור **של הלקוח** שלא עובד («הטלפון שלי לא עובד», «האינטרנט אצלנו לא
# עובד») נקרא כמחלוקת רק בגלל «לא עובד»: «🔴 חולק/ת על החוב» + עצירת תזכורות. שייכות מפורשת (שלי / שלנו / אצלי / אצלנו)
# ⇒ לא מחלוקת: כרטיס ניטרלי לבעל העסק, בלי מענה אוטומטי ובלי עצירה. בלי שייכות («הטלפון לא עובד», «המחשב לא עובד») ⇒
# נשאר מחלוקת — יכול להיות המוצר שהעסק מכר / תיקן. טענה אמיתית נגד החוב לצד התקלה ⇒ נשאר מחלוקת.
CUSTOMER_SIDE_TAG = "customer_side_issue"
INSTALLMENTS_LEFT_TAG = "installments_left_claim"   # מנהל 920: הלקוח הצהיר כמה תשלומים נשארו — מצוטט בכרטיס
BALANCE_AMBIGUOUS_TAG = "balance_ambiguous"   # מנהל 926: «שילמתי היום היתרה 300» — שולמה או נשארה?
REMAINDER_MISMATCH_TAG = "remainder_mismatch"   # מנהל 918: סכום ששולם + סכום שנשאר לא מסתכמים לחוב
_OWN_SIDE_FAIL_871 = _c(
    r"(?<![\w])ה?(?:טלפון|פלאפון|נייד|סלולרי|סמארטפון|אייפון|מחשב|לפטופ|טאבלט|אינטרנט|וויי?פיי?|wifi|רשת|מייל|אימייל|וואטסאפ|ווטסאפ)"
    r"\s+(?:של(?:י|נו)|אצל(?:י|נו))\s+(?:כרגע\s+|שוב\s+|פשוט\s+|עדיין\s+|כבר\s+|עוד\s+)?"
    r"(?:לא\s+(?:עובד|עובדת|נדלק|נדלקת|מגיב|מגיבה|מתחבר|מתחברת|תקין|תקינה)|נשבר\w*|התקלקל\w*|מקולקל\w*|תקוע\w*|נתקע\w*|קרס\w*|מת)(?![\w])")

# «הטלפון שלי לא עובד מאז שתיקנתם אותו» / «…שקניתי אצלכם» — פנייה לעסק (גוף שני רבים) ⇒ המכשיר הוא המוצר ⇒ מחלוקת.
_BUSINESS_REF_871 = _c(r"(?<![\w])(?:[א-ת]{2,}תם|אצלכם|מכם|שלכם|אתם|אצלך|ממך|שלך)(?![\w])|(?<![\w])ש?(?:תיקנת|מכרת|התקנת|סיפקת|החלפת)\w*")


def _customer_side_gate_871(text: str, ctx: Context, d: Decision) -> Decision:
    if d.intent is not Intent.DISPUTE or d.secondary or CRISIS_TAG in d.tags or PAYMENT_FAILED_TAG in d.tags \
            or ctx.state == State.OPTED_OUT:
        return d
    t = normalize(text or "")
    m = _OWN_SIDE_FAIL_871.search(t)
    if not m or _PF_KEEPS_DISPUTE.search(t):
        return d
    rest = (t[:m.start()] + " " + t[m.end():]).strip(" ,.;:!?-־")
    if rest and (respond(rest, ctx).intent is not Intent.UNKNOWN or _PF_DEBT_UNCLEAR_868.search(rest)
                 or _BUSINESS_REF_871.search(rest)):
        return d
    return Decision(
        intent=Intent.UNKNOWN, secondary=(), reply=None, auto_send=False,
        escalate=Escalation.NORMAL, stop=Stop.NONE, pause_until=None, next_state=State.AWAITING_OWNER,
        owner_summary=(f"🔧 {summary_name(ctx.customer_name)} מדווח/ת על תקלה אצלו/ה (מכשיר / חיבור), לא על החוב: "
                       f"\"{_clip(text)}\". התזכורות ממשיכות כרגיל."),
        owner_actions=("לקרוא ולהשיב אישית", "אם מדובר במוצר / שירות שסיפקתם — לסמן כמחלוקת ולעצור תזכורות"),
        tags=(CUSTOMER_SIDE_TAG,), confidence="rules")


# מנהל 725: לאיזו שפה שייך ביטוי-עצירה לטיני שנמצא (על טקסט בלי סימני ניקוד) — רק לתווית בסיכום לבעלים.
_STOP_PHRASE_LANG = (
    ("it", re.compile(r"^non\b|smett|basta|disiscriv|cancellatemi|lasciatemi")),
    ("pt", re.compile(r"^nao\b|^pare|chega|descadastr|cancel|deixe")),
    ("de", re.compile(r"keine|nicht|^hor|aufhoren|abmelden|abbestellen|lassen")),
    ("es", re.compile(r"^no\b|dejen?\s|de\s+baja")),
)


# מנהל 726: מה מותר אחרי «no me llame(n)» כדי שזו תישאר בקשת הסרה; כל מילה לטינית אחרת נקראת כשם («…Juan»).
_AFTER_CALL_OK = frozenset(
    "mas nunca jamas ya por favor porfa otra vez a al aqui nadie please pls ok okay thanks thank gracias".split())


_NAME_PAIR = re.compile(r"(?<![.!?\n])(?<=[^\W\d_][ \-־])([A-ZÀ-Þ][^\W\d_]+)[ \-]([A-ZÀ-Þ][^\W\d_]+)")


def _stop_word_in_name(text: str, stem: str) -> bool:
    """True כשהמילה שמתחילה ב-stem מופיעה רק בתוך צמד מילים באות גדולה באמצע משפט (שם עסק / מקום)."""
    words = [w for w in re.findall(r"[^\W\d_]+", text) if _deaccent(w.lower()).startswith(stem)]
    named = [w for pair in _NAME_PAIR.findall(text) for w in pair if _deaccent(w.lower()).startswith(stem)]
    return bool(words) and len(named) == len(words)


def _mixed_latin_stop(text: str) -> str | None:
    """מנהל 725: 'fr' / 'es' / 'de' / 'pt' / 'it' כשההודעה **לא** זוהתה כשפה זרה (רובה עברית, או קצרה מדי לזיהוי)
    אבל יש בה ביטוי-עצירה מוכרת באחת מהשפות האלה («arrêtez de m'écrire, אני לא מבין»); אחרת None."""
    if foreign_language(text):
        return None
    lat = _deaccent(_INVIS.sub("", _fold(text or "")))
    m = _LATIN_STOP.search(lat)
    if not m:
        return None
    # מנהל 726: «no me llame Juan» = «אל תקרא/י לי חואן» (תיקון שם), לא בקשת הסרה — גם עם עברית וגם בהודעה לטינית ארוכה.
    # עד 725 השער היה «רק עם עברית או עד 3 מילים», ולכן «no mas emails please» (4+ מילים, בלי עברית) לא עצר תזכורות.
    if "llam" in m.group():
        nxt = _LATIN_TOKEN.search(lat, m.end())
        if nxt and nxt.group() not in _AFTER_CALL_OK:
            return None
    # ביטוי של מילה אחת כחלק משם פרטי באמצע משפט («הזמנתי ב-Arrêtez Café», «at Arrêtez Café») אינו בקשת הסרה.
    if " " not in m.group().strip() and _stop_word_in_name(text or "", m.group().strip()):
        return None
    return _latin_foreign(text) or next((code for code, rx in _STOP_PHRASE_LANG if rx.search(m.group())), "fr")


def _mixed_stop_gate(text: str, ctx: Context, d: Decision) -> Decision:
    """מנהל 724: מילת-עצירה זרה בהודעה שרובה עברית. המנוע לא עצר (stop=NONE) ⇒ הסרה לצמיתות, כמו הודעה
    שכולה באותה שפה. המנוע כבר השהה (מחלוקת, הבטחה…) ⇒ ההחלטה נשארת, בלי שליחה אוטומטית, עם הערה לבעלים.
    המנוע כבר הסיר ⇒ ללא שינוי."""
    lang = _mixed_script_stop(text) or _mixed_latin_stop(text)
    if not lang or d.stop is Stop.PERMANENT:
        return d
    if d.stop is Stop.NONE:
        return _foreign(lang, text, ctx, latin=True)
    note = f" 🌐 בהודעה יש גם בקשת עצירה ב{_FOREIGN_LABEL[lang]} — לוודא בתרגום אם להסיר לצמיתות."
    return replace(d, auto_send=False,
                   escalate=d.escalate if d.escalate != Escalation.NONE else Escalation.NORMAL,
                   owner_summary=(d.owner_summary or "") + note,
                   owner_actions=(*d.owner_actions, "לוודא בתרגום אם הלקוח/ה ביקש/ה הסרה"),
                   tags=tuple(dict.fromkeys((*d.tags, "foreign_stop_word", f"lang:{lang}"))))
# מנהל 719: אותו דבר בצרפתית / ספרדית / גרמנית — נבדק על טקסט בלי סימני ניקוד (_deaccent).
# לא נכלל: «je ne veux plus payer» (סירוב, לא הסרה) · «ich habe keine Nachrichten bekommen» (לא קיבלתי).
_MSG_FR = r"(?:messages?|sms|textos?|mails?|e-?mails?|courriels?|rappels?)"
_MSG_ES = r"(?:mensajes?|sms|correos?|e-?mails?|recordatorios?)"
_MSG_DE = r"(?:nachrichten|sms|mails?|e-?mails?|erinnerungen|mahnungen)"
_MSG_PT = r"(?:mensagens?|mensagem|sms|e-?mails?|lembretes?|avisos?|cobrancas?)"
_MSG_IT = r"(?:messaggi|messaggio|sms|e-?mails?|mails?|promemoria|sollecit[oi]|avvisi)"
# מנהל 720: פורטוגזית / איטלקית — רק ציווי / «לא רוצה עוד הודעות». לא נכלל: «não enviei o pagamento»,
# «non voglio più pagare», «non basta».
_LATIN_STOP_PT_IT = (
    r"|nao\s+quero\s+(?:mais\s+)?(?:receber\s+)?(?:mais\s+)?(?:nenhum[a]?\s+)?" + _MSG_PT +
    r"|nao\s+(?:me\s+)?(?:enviem?|mandem?|escrevam?|contatem?|contactem?|liguem?|incomodem?)\b"
    r"|par(?:e|em)\s+de\s+(?:me\s+)?(?:enviar|mandar|escrever|ligar|incomodar|contatar|contactar)"
    r"|chega\s+de\s+" + _MSG_PT + r"|descadastr|cancel\w+\s+(?:a\s+)?(?:minha\s+)?(?:inscricao|subscricao)"
    r"|deixe[m]?[- ]me\s+em\s+paz"
    r"|non\s+voglio\s+(?:piu\s+)?(?:ricevere\s+)?(?:piu\s+)?(?:altri\s+|nessun\s+)?" + _MSG_IT +
    r"|non\s+(?:mi\s+)?(?:scrivete|mandate|inviate|contattate|chiamate|disturbate)(?:mi)?\b"
    r"|non\s+mi\s+(?:scriva|contatti|chiami|disturbi)\b|non\s+(?:scriver|contattar|chiamar|disturbar)mi\b"
    r"|smettet\w*|smetta\s+di|(?<!non\s)\bbasta\s+(?:con\s+)?(?:i\s+|gli\s+|questi\s+)?" + _MSG_IT +
    r"|^\W*basta\W*(?:$|(?=[\u05D0-\u05EA]))|disiscriv|cancellatemi|lasciatemi\s+(?:in\s+pace|stare)")
_LATIN_STOP = re.compile(
    r"ne\s+(?:veux|souhaite|voulons|desire)\s+plus\s+(?:de\s|d'|recevoir|aucun|etre\s+contact)"
    r"|plus\s+(?:de\s+|aucun\s+)" + _MSG_FR + r"|arretez|(?<!vous\sne\s)(?:m'|me\s+)(?:ecrivez|contactez|envoyez)\s+plus"
    r"|desabonn|desinscri|laissez[- ]moi\s+tranquille"
    # מנהל 721: רק ציווי / פנייה («no me escribas», «no me llame») או הווה + «más» («no me escriben más»).
    # זמן עבר («no me enviaron la factura» = לא שלחו לי) ו-«no me llamo…» (לא קוראים לי) אינם בקשת הסרה.
    r"|no\s+me\s+(?:escrib(?:a|as|an|ais)|(?:envi|mand|contact|llam|molest)(?:e|es|en|eis))\b"
    r"|(?<!ya\s)no\s+me\s+(?:escrib(?:e|es|en|ir)|(?:envi|mand|contact|llam|molest)(?:a|as|an|ar))\s+(?:mas|nunca)\b"
    r"|no\s+(?:escriban?|envien?|manden?|contacten?|llamen?|molesten?)\b"
    r"|no\s+quiero\s+(?:recibir\s+)?(?:mas\s+)?" + _MSG_ES + r"|no\s+mas\s+" + _MSG_ES +
    r"|dejen?\s+de\s+(?:escribir|enviar|mandar|molestar|contactar)|dar(?:me|se)?\s+de\s+baja"
    r"|keine\s+(?:weiteren\s+)?" + _MSG_DE + r"(?:\s+\w+){0,2}\s+mehr(?!\s+(?:bekommen|erhalten|gekriegt|empfangen|gesehen))|keine\s+weiteren\s+" + _MSG_DE +
    r"|nicht\s+mehr\s+(?:\w+\s+)?(?:schreiben|schicken|senden|kontaktieren|anschreiben)"
    r"|hor(?:en\s+sie|t)\s+auf|aufhoren|abmelden|abbestellen|lassen\s+sie\s+mich\s+in\s+ruhe" + _LATIN_STOP_PT_IT)
_LATIN_DISTRESS = re.compile(
    r"suicid|me\s+tuer|envie\s+de\s+mourir|veux\s+mourir|matarme|quiero\s+morir|quitarme\s+la\s+vida"
    r"|selbstmord|umbringen|will\s+nicht\s+mehr\s+leben|will\s+sterben"
    r"|me\s+matar|quero\s+morrer|tirar\s+a\s+minha\s+vida|voglio\s+morire|uccidermi|ammazzarmi|togliermi\s+la\s+vita")
_LATIN_HINTS = (   # (תבנית, רמז בעברית, דחוף?) — על טקסט בלי סימני ניקוד
    (re.compile(r"avocat|tribunal|abogad|juzgado|anwalt|gericht|advogad|avvocat"), "פנייה לעו״ד / משפטית", True),
    (re.compile(r"(?:est|il\s+est|elle\s+est)\s+(?:mort|decede)|deced|murio|fallecio|ha\s+muerto"
                r"|gestorben|verstorben|faleceu|morreu|e\s+mort[oa]|decedut"), "הודעה על פטירה", True),
    (re.compile(r"ne\s+dois\s+rien|pas\s+commande|une\s+erreur|no\s+debo\s+nada|no\s+pedi|un\s+error"
                r"|schulde\s+(?:ihnen\s+)?nichts|nicht\s+bestellt|ein\s+fehler"
                r"|nao\s+devo\s+nada|nao\s+(?:pedi|encomendei)|um\s+erro|non\s+devo\s+(?:niente|nulla)|non\s+ho\s+ordinato"),
     "מחלוקת על החוב", True),
    (re.compile(r"mauvais\s+numero|pas\s+mon\s+numero|numero\s+equivocado|no\s+es\s+mi\s+numero"
                r"|falsche\s+nummer|nicht\s+meine\s+nummer"
                r"|numero\s+(?:errado|sbagliato)|nao\s+e\s+(?:o\s+)?meu\s+numero|non\s+e\s+il\s+mio\s+numero"), "מספר שגוי", False),
    (re.compile(r"\bpaye\b|he\s+pagado|ya\s+pague|\bpagado\b|bezahlt|uberwiesen|\bpaguei\b|ho\s+(?:gia\s+)?pagato|gia\s+pagato"),
     "טוען/ת ששילם/ה", False),
)
_FOREIGN_LABEL = {"ar": "ערבית", "ru": "רוסית", "fr": "צרפתית", "es": "ספרדית", "de": "גרמנית",
                  "pt": "פורטוגזית", "it": "איטלקית", "am": "אמהרית", "xx": "שפה שאינה עברית / אנגלית",
                  HE_LATN: "עברית באותיות לטיניות"}


def _foreign(lang: str, text: str, ctx: Context, *, latin: bool = False) -> Decision:
    name = summary_name(ctx.customer_name)
    label = _FOREIGN_LABEL[lang]
    lat = _deaccent(_INVIS.sub("", _fold(text or ""))) if lang in _LATIN_MARKERS or lang == HE_LATN or latin else ""
    hl = lat if lang == HE_LATN else ""   # מנהל 830: תבניות התעתיק העברי חלות רק על הודעה שזוהתה כתעתיק
    if (_foreign_stop_search(_FOREIGN_STOP, _INVIS.sub("", _fold(text or ""))) or _LATIN_STOP.search(lat)   # מנהל 283: רוחב-אפס בתוך המילה
            or _HE_LATN_STOP.search(hl)):
        return Decision(
            intent=Intent.OPT_OUT, secondary=(), reply=None, auto_send=False,
            escalate=Escalation.NORMAL, stop=Stop.PERMANENT, pause_until=None, next_state=State.OPTED_OUT,
            owner_summary=f"🌐 {name} ביקש/ה ב{label} להפסיק לקבל הודעות: \"{_clip(text)}\". הוסר/ה לצמיתות.",
            owner_actions=("לוודא בתרגום שזו אכן בקשת הסרה",),
            tags=("foreign_language", f"lang:{lang}"), confidence="rules")
    # critic סבב 112: מצוקה/קטין בשפה זרה ⇒ דחוף (מייל לבעלים) + תווית בעברית; עדיין בלי מענה אוטומטי
    lat_distress = _LATIN_DISTRESS.search(lat) or _HE_LATN_DISTRESS.search(hl)
    if _FOREIGN_DISTRESS.search(text or "") or _FOREIGN_MINOR.search(text or "") or lat_distress:
        kind = "ייתכן מצוקה" if (_FOREIGN_DISTRESS.search(text or "") or lat_distress) else "ייתכן קטין"
        intent = Intent.DISTRESS if kind == "ייתכן מצוקה" else Intent.MINOR
        # משפט 23.12 §1–§2 (830): סיכון אובדני ברוסית / ערבית, או בתעתיק עברי (רשימה סגורה _HE_LATN_DISTRESS) ⇒ ער״ן
        # יוצאת מיד (CRISIS_TAG ⇒ inbox._send_crisis) **בנוסח העברי הקבוע** — עד שנוסחי השפה ייבדקו ע״י דובר/ת
        # שפת-אם (החלטת מאיר). אסור תרגום-מכונה / LLM בזמן ריצה. «זר-לטיני» (fr/es/de) לא בפסיקה ⇒ בלי שינוי.
        crisis = bool(_FOREIGN_DISTRESS.search(text or "") or _HE_LATN_DISTRESS.search(hl))
        return Decision(
            intent=intent, secondary=(), reply=frame(CRISIS_REPLY, ctx) if crisis else None, auto_send=False,
            escalate=Escalation.URGENT, stop=Stop.PAUSE, pause_until=None, next_state=State.AWAITING_OWNER,
            owner_summary=f"🚨 {kind} — {name} כתב/ה ב{label}: \"{_clip(text)}\". התזכורות נעצרו; נדרש מענה אישי דחוף.",
            owner_actions=("לתרגם ולפנות אישית בהקדם", "לא לחדש תזכורות לפני בירור"),
            tags=("foreign_language", f"lang:{lang}", "minor" if intent == Intent.MINOR else "sensitive")
            # QA38-621: כל תבניות _FOREIGN_DISTRESS הן סימני-אובדנות (ישירה / עקיפה) ⇒ תג המשבר, כמו בעברית / אנגלית;
            # משפט 23.12 §2: גם תבניות התעתיק העברי (סגורות, כולן אובדנות)
            + ((CRISIS_TAG,) if crisis else ()),
            confidence="rules")
    # critic סבב 113: רמז בעברית לבעל עסק שלא קורא את השפה; עו״ד/מחלוקת ⇒ דחוף. הכוונה לא משתנה (אישור אחרי תרגום)
    hints = ([(rx, h, u, text or "") for rx, h, u in _FOREIGN_HINTS] + [(rx, h, u, lat) for rx, h, u in _LATIN_HINTS]
             + [(rx, h, u, hl) for rx, h, u in _HE_LATN_HINTS])
    hint = next((h for rx, h, _u, src in hints if rx.search(src)), None)
    urgent = any(u and rx.search(src) for rx, _h, u, src in hints)
    return Decision(
        intent=Intent.UNKNOWN, secondary=(), reply=None, auto_send=False,
        escalate=Escalation.URGENT if urgent else Escalation.NORMAL, stop=Stop.PAUSE, pause_until=None,
        next_state=State.AWAITING_OWNER,
        owner_summary=(f"🌐 {name} השיב/ה ב{label}: \"{_clip(text)}\". "
                       + (f"ייתכן: {hint} (לוודא בתרגום). " if hint else "")
                       + "האוטומציה נעצרה; נדרש מענה אישי."),
        owner_actions=("לקרוא/לתרגם ולהשיב אישית", "לחדש תזכורות רק אחרי שבירור"),
        tags=("foreign_language", f"lang:{lang}"), confidence="none")


# critic סבב 112: סימני מצוקה/קטין בסיסיים ברוסית ובערבית (לא תרגום מלא — רק כדי להסלים לדחוף)
_FOREIGN_DISTRESS = re.compile(
    r"умереть|умру|покончить с собой|убить себя|самоубий|не (?:хочу|могу) (?:больше )?жить|жить не (?:хочу|могу)"
    r"|أموت|انتحار|أنتحر|انتحر|لا أريد أن أعيش|لا أستطيع العيش|أقتل نفسي"
    # מנהל 936 (QA38-621): «всем будет лучше без меня» / «الجميع سيكون أفضل بدوني» — סימן-אזהרה ⇒ דחוף (בלי הודעת
    # ער״ן אוטומטית: נוסח ברוסית / ערבית ממתין להכרעת משפט, BACKLOG 830).
    r"|(?:лучше|легче|проще)\s+без\s+меня(?!\s+не\b)|(?:лучше|легче|проще)\s*,?\s+если\s+(?:бы\s+)?меня\s+не\s+(?:будет|станет|было)"
    r"|أفضل\s+(?:حالا\s+|حالاً\s+)?(?:بدوني|من\s+دوني|بغيري)|أفضل\s+(?:لو|إذا)\s+(?:لم\s+أكن|اختفيت|مت)", re.I)
_FOREIGN_MINOR = re.compile(
    r"мне\s+(?:1[0-7]|[5-9])\s+(?:лет|год)|عمري\s+(?:1[0-7]|١[٠-٧]|[5-9]|[٥-٩])\s+(?:سنة|سنوات|عام)", re.I)
_FOREIGN_HINTS = (   # (תבנית, רמז בעברית, דחוף?)
    # מבקר 747: הודעת פטירה ברוסית/ערבית — רמז ראשון ודחוף (תזכורת גבייה למשפחה אבלה)
    (re.compile(r"умер|скончал|погиб|нет\s+в\s+живых|покойн|(?:больше\s+)?нет\s+с\s+нами|не\s+стало|ушл[аи]\s+из\s+жизни"
                r"|ушел\s+из\s+жизни|ушёл\s+из\s+жизни|لم\s+(?:يعد|تعد)\s+معنا|فارق(?:ت)?\s+الحياة|رحل(?:ت)?\s+عنا|(?<!\w)توف(?:ي|يت|ى)(?!\w)|(?<!\w)ماتت?(?!\w)|المرحوم|رحمه\s+الله"
                r"|رحمها\s+الله|انتقل(?:ت)?\s+إلى\s+رحمة", re.I), "הודעה על פטירה — לא לפנות שוב לפני בירור", True),
    (re.compile(r"адвокат|юрист|суд(?![а-я]*\s*(?:-|\s)?(?:поч))|المحامي|محامي|المحكمة|محكمة", re.I), "פנייה לעו״ד / משפטית", True),
    (re.compile(r"ничего не должен|не должна|не заказывал|не заказывала|это ошибка|неправильн\w* сумм"
                r"|لم أطلب|لا أدين|هذا خطأ|المبلغ خطأ|مبلغ غير صحيح", re.I), "מחלוקת על החוב", True),
    (re.compile(r"не мой номер|ошиблись номером|не тот номер|ليس رقمي|رقم خطأ|الرقم الخطأ", re.I), "מספר שגוי", False),
    (re.compile(r"уже (?:за)?платил|уже оплатил|я оплатил|دفعت|تم الدفع|سددت", re.I), "טוען/ת ששילם/ה", False),
)
_RECEIPT = r"(?<![\w])(?:ה|ו)?(?:קבלה|קבלות)(?![\w])|\breceipts?\b"
# מנהל 877 (מבקר 660): אחרי «כמה פעמים» — פועל תשלום / חלוקה בעתיד או «אפשר» ⇒ שאלה אמיתית על מספר תשלומים
_HOW_MANY_TIMES_PLAN_877 = (r"(?<![\w])(?:לשלמ|אשלמ|נשלמ|תשלמו|לחלק|נחלק|לפרוס|לפרוש|לפצל|להעביר|אפשר|ניתנ|מותר|אוכל|נוכל|תוכלו|יוצא|יצא"
                            r"|תשלומ\w*|פריסה)(?![\w])")
# מנהל 877: פועל-שליחה בשלילה + מסמך («(ש)לא תשלחו (לי) (עוד) חשבונית», «אל תשלחו לי פירוט», «do not resend the invoice»)
_NEG_SEND_DOC_877 = (
    r"(?<![\w])(?:(?:ש|ו)?(?:לא|אל)\s+(?:צריכ\s+(?:ש)?)?|אינ\s+(?:צורכ|טעמ|סיבה)\s+)(?:תשלחו|תשלח|תשלחי|לשלוח|שלחו)(?![\w])(?:\s+(?!(?:אל|לא|אבל|רק|אלא)(?![\w]))[\w\"'׳״-]+){0,4}?"
    r"\s+(?:את\s+)?(?:ה)?(?:חשבונית|חשבוניות|פירוט|העתק|עותק|קבלה|קבלות)(?![\w])(?:\s+(?:נוספת|נוספות|נוספ|שוב|מחדש|עוד פעמ))?"
    # «קיבלתי את החשבונית, לא צריך לשלוח שוב» — המסמך לפני הפועל
    r"|(?<![\w])(?:(?:ש|ו)?(?:לא|אל)\s+(?:צריכ\s+(?:ש)?)?|אינ\s+(?:צורכ|טעמ|סיבה)\s+)(?:תשלחו|תשלח|תשלחי|לשלוח|שלחו)\s+(?:(?:לי|אותה|אותו|את זה)\s+)?(?:שוב|מחדש|עוד פעמ)(?![\w])"
    r"|\b(?:don'?t|do\s+not|no\s+need\s+to|stop)\s+(?:re)?send(?:ing)?\b(?:\s+(?!but\b)[\w']+){0,4}?\s+(?:invoices?|bills?|receipts?|cop(?:y|ies))\b"
    r"(?:\s+again)?")
# תנאי / הצעה לפני השלילה ⇒ דרישה לשלוח, לא בקשה שלא לשלוח
_NEG_SEND_COND_877 = r"(?:(?<![\w])(?:אמ|עד|כל עוד|למה|מדוע|איכ זה|כש|אולי)|\b(?:if|unless|until|why|how come))\W*(?:ש|you\s+)?$"
# מנהל 880 (שארית 878 (א)): בקשת קישור התשלום — פועל-שליחה / קבלה + «(את) הקישור», או «איבדתי / לא מוצא את הקישור».
_LINK_880 = r"(?:ה)?(?:קישור|לינק)(?![\w])"
_LINK_TAIL_880 = (r"(?:\s+(?:לתשלומ|לשלמ|שוב\s+פעמ|שוב|עוד\s+פעמ|מחדש|בבקשה|החדש|הזה|ששלחתמ|שלכמ)(?![\w]))*"
                  # לא נמען אחר («לבעלי», «למספר…») ולא ערוץ («במייל», «בוואטסאפ») — אלה נשארים אצל בעל העסק / 605
                  r"(?!\s+(?:ל(?!א(?![\w])(?!\s+ל)|תשלומ|שלמ|י(?![\w])|נו(?![\w])|פה(?![\w])|כאנ(?![\w]))|אל(?![\w])|ב(?!בקשה)|דרכ(?![\w])|ש(?!וב)))")
_LINK_SEND_880 = _c(
    r"(?<![\w])(?:תשלחו|שלחו|תשלח|תשלחי|שלח|שלחי|תעבירו|העבירו|תעביר|תעבירי|לשלוח|לקבל|אפשר)(?![\w])"
    r"(?:\s+(?:לי|לנו|אליי|אלי|אלינו|בבקשה|שוב\s+פעמ|שוב|עוד\s+פעמ|מחדש|רק|כבר|עכשיו|גמ)(?![\w]))*"
    r"\s+(?:את\s+)?" + _LINK_880 + _LINK_TAIL_880)
_LINK_LOST_880 = _c(
    r"(?<![\w])(?:איבדתי|אבד\s+לי|נמחק\s+לי|נעלמ\s+לי|מחקתי(?:\s+בטעות)?|חסר\s+לי"
    r"|לא\s+(?:מוצא|מוצאת|מוצאימ|מצאתי|מצאנו)|אינ\s+(?:לי|לנו))\s+(?:את\s+)?(?:ההודעה\s+עמ\s+)?" + _LINK_880 + _LINK_TAIL_880)
_LINK_NEG_880 = _c(r"(?<![\w])(?:ש|ו)?(?:אל|לא|בלי|מבלי|אינ\s+(?:צורכ|טעמ|סיבה)|תפסיקו|להפסיק|הפסיקו)(?![\w])")
_LINK_COND_880 = _c(r"(?<![\w])(?:אמ|עד|כל\s+עוד|למה|מדוע)\s+(?:ש)?לא\s*$")
_LINK_EN_880 = _c(
    r"\b(?:re-?send|send|share|text|forward)\b(?:\s+(?:me|us|over|please|again))*\s+(?:the|a|that|my|your)\s+(?:payment\s+|pay\s+)?link\b"
    r"(?!\s+(?:to\s+(?!me\b|us\b|pay\b)|by\b|via\b|on\b|through\b))"
    r"|\b(?:lost|can'?t\s+find|cannot\s+find|deleted|misplaced)\s+(?:the|that|my|your)\s+(?:payment\s+|pay\s+)?link\b")
_LINK_EN_NEG_880 = _c(r"\b(?:don'?t|do\s+not|no\s+need|stop|never|not)\b")
_LINK_EN_COND_880 = _c(r"\b(?:if|unless|until|why)\s+(?:you\s+)?(?:don'?t|do\s+not)\s*$")


# מנהל 882 (מבקר 663): שלילה צמודה לפועל-שליחה + «me / us» + קישור / פרטי תשלום. «you didn't send me the link» (עבר —
# תלונה שהקישור לא הגיע) אינו נתפס: רק ציווי / בקשה בשלילה.
_NEG_SEND_ME_LINK_882 = _c(
    r"\b(?:don'?t|do\s+not|no\s+need\s+(?:to|for\s+you\s+to)|never|not\s+to|(?:can|could|would|will)\s+you\s+(?:please\s+)?not"
    r"|please\s+not|stop)\s+(?:(?:ever|please|just|even|bother\s+to|bother)\s+)*"
    r"(?:re-?send|send|give|text|e-?mail|forward|share)(?:ing)?\s+(?:me|us)\s+(?:(?:the|a|that|any|another|your)\s+)?"
    r"(?:payment\s+|pay\s+)?(?:link|account\s+details|bank\s+details|payment\s+details)\b"
    r"(?:\s+(?:again|anymore|any\s+more|please|once\s+more))*")
_LINK_EN_COND_882 = _c(r"\b(?:if|unless|until|why)\s+(?:you\s+)?$")


# מנהל 884 (מבקר 665): «לא יכול לשלם» שמותנה בקישור התשלום — תנאי + קישור + אי-יכולת, או אי-יכולת + תנאי + קישור,
# באותו משפט. «right now / כרגע / החודש» אחרי «pay» לא נתפס בצורה השנייה (שם ה«לא יכול» עומד בפני עצמו).
_CANT_EN_884 = (r"(?:i|we)\s+(?:can'?t|cannot|can\s+not|won'?t\s+be\s+able\s+to|will\s+not\s+be\s+able\s+to|am\s+not\s+able\s+to"
                r"|are\s+not\s+able\s+to|couldn'?t|am\s+unable\s+to|are\s+unable\s+to)\s+pay(?:\s+(?:it|you|this|that|the\s+(?:bill|invoice|debt)))?")
_CANT_HE_884 = (r"(?:אני\s+|אנחנו\s+)?(?:לא\s+(?:יכול|יכולה|יכולימ|מסוגל|מסוגלת|אוכל|נוכל|מצליח|מצליחה|מצליחימ)|אינ\s+(?:לי|לנו)\s+(?:איכ|דרכ)"
                r"|אי\s+אפשר|אינ\s+אפשרות)\s+לשלמ(?![\w])")
_LINK_EN_884 = r"(?:payment\s+|pay\s+)?link\b"
_CANT_PAY_NEEDS_LINK_884 = _c(
    r"(?<!\beven\s)\b(?:if|unless|until|without)\b[^.!?\n;]{0,60}?\b" + _LINK_EN_884 + r"[^.!?\n;]{0,12}?\b" + _CANT_EN_884 + r"\b"
    r"|\b" + _CANT_EN_884 + r"\s*,?\s+(?<!\beven\s)(?:if|unless|until|without)\b[^.!?\n;]{0,60}?\b" + _LINK_EN_884
    + r"|(?<![\w])(?<!גמ\s)(?:(?:אמ|כל\s+עוד|בלי|ללא)(?![\w])|עד\s+ש)[^.!?\n;]{0,60}?" + _LINK_880 + r"[^.!?\n;]{0,12}?" + _CANT_HE_884
    + r"|" + _CANT_HE_884 + r"\s*,?\s+(?<!גמ\s)(?:(?:אמ|כל\s+עוד|בלי|ללא)(?![\w])|עד\s+ש)[^.!?\n;]{0,60}?" + _LINK_880)


def _link_request_880(t: str) -> bool:
    """t מנורמל. True אם יש בקשה חיובית לקישור התשלום (או הודעה שהקישור אבד), בלי שלילה באותה פסוקית."""
    for m in _LINK_SEND_880.finditer(t):
        pre = re.split(r"[.!?\n,;]", t[:m.start()])[-1]
        if not _LINK_NEG_880.search(pre) or _LINK_COND_880.search(pre):
            return True
    if _LINK_LOST_880.search(t):
        return True
    for m in _LINK_EN_880.finditer(t):
        pre = re.split(r"[.!?\n,;]", t[:m.start()])[-1]
        if not _LINK_EN_NEG_880.search(pre) or _LINK_EN_COND_880.search(pre):
            return True
    return False


# מנהל 878: «לא לשלוח שוב» שהמושא שלו מסמך / קישור (לא ההודעות עצמן). שלושה מקרים, כולם בלי מילת תמידיות
# («יותר / לעולם / אף פעם / בכלל / עוד») באותה פסוקית — עם מילה כזאת ההסרה נשארת (שארית 877 (ד), הכרעת מוצר):
#   1. מסמך מפורש: «אל תשלחו (לי) שוב את החשבונית», «אל תשלחו את הקישור שוב», «אם לא תשלחו שוב את החשבונית…»
#   2. כינוי עם מסמך קודם בהודעה: «החשבונית אצלי, אל תשלחו אותה שוב»
#   3. «אל תשלחו (לי) שוב» חשוף אחרי מסמך, כשבהמשך יש בקשת שליחה חיובית: «קיבלתי חשבונית. אל תשלחו שוב. תשלחו פירוט»
# «אל תשלחו (לי) שוב» חשוף בלי בקשה חיובית, «אל תשלחו לי את זה שוב», «אל תשלחו אותו שוב» בלי מסמך — נשארים הסרה.
_DOC_878 = r"(?:ה)?(?:חשבונית|חשבוניות|פירוט|העתק|עותק|קבלה|קבלות|קישור|לינק|מסמכ|מסמכימ|קובצ|הצעת\s+(?:ה)?מחיר|דוח)"
_NEGV_878 = (r"(?<![\w])(?:ש|ו)?(?:אל|לא)\s+(?:תשלחו|תשלח|תשלחי|לשלוח)(?![\w])(?:\s+(?:לי|לנו|אליי|אלי|אלינו))?")
_AGAIN_878 = r"(?:שוב\s+פעמ|שוב|מחדש|עוד\s+פעמ)(?![\w])"
_PRON_878 = r"(?:אותה|אותו|אותמ|אותנ)(?![\w])"
_RESEND_DOC_EXPL_878 = _c(
    _NEGV_878 + r"\s+(?:" + _AGAIN_878 + r"\s+(?:את\s+)?" + _DOC_878 + r"(?![\w])"
    r"|(?:את\s+)?" + _DOC_878 + r"(?![\w])(?:\s+(?:הזאת|הזה|הזו|שלי|שלנו))?\s+" + _AGAIN_878 + r")")
_RESEND_DOC_PRON_878 = _c(_NEGV_878 + r"\s+(?:" + _PRON_878 + r"\s+" + _AGAIN_878 + r"|" + _AGAIN_878 + r"\s+" + _PRON_878 + r")")
_RESEND_BARE_878 = _c(_NEGV_878 + r"\s+" + _AGAIN_878 + r"(?=\s*(?:[.,;!?\n]|$))")
_DOC_MENTION_878 = _c(r"(?<![\w])(?:ו|ש|את\s+)?" + _DOC_878 + r"(?![\w])")
_POS_SEND_DOC_878 = _c(r"(?<![\w])(?<!אל\s)(?<!לא\s)(?:תשלחו|שלחו|תשלח|תשלחי|שלח|שלחי|תעבירו|העבירו)(?![\w])(?:\s+(?:לי|לנו|רק|במקומ|בבקשה))*"
                       r"\s+(?:את\s+)?" + _DOC_878 + r"(?![\w])")
_FOREVER_878 = _c(r"(?<![\w])(?:יותר|לעולמ|אפ\s+פעמ|בכלל|בשומ|עוד(?!\s+פעמ))(?![\w])")


def _strip_resend_doc_878(t: str) -> str:
    """מוחק מ-t את קטעי «לא לשלוח שוב את המסמך» (ראו ההערה למעלה). t מנורמל."""
    spans: list[tuple[int, int]] = []

    def _clause(a: int, b: int) -> str:
        return re.split(r"[.!?\n]", t[:a])[-1] + t[a:b] + re.split(r"[.!?\n]", t[b:])[0]

    for m in _RESEND_DOC_EXPL_878.finditer(t):
        if not _FOREVER_878.search(_clause(m.start(), m.end())):
            spans.append(m.span())
    for m in _RESEND_DOC_PRON_878.finditer(t):
        if _DOC_MENTION_878.search(t[:m.start()]) and not _FOREVER_878.search(_clause(m.start(), m.end())):
            spans.append(m.span())
    for m in _RESEND_BARE_878.finditer(t):
        if _DOC_MENTION_878.search(t[:m.start()]) and _POS_SEND_DOC_878.search(t[m.end():]) \
                and not _FOREVER_878.search(_clause(m.start(), m.end())):
            spans.append(m.span())
    if not spans:
        return t
    out, last = [], 0
    for a, b in sorted(spans):
        if a < last:
            continue
        out.append(t[last:a])
        last = b
    out.append(t[last:])
    return " · ".join(out)


_FLOOR_INTENTS = (Intent.OPT_OUT, Intent.DISPUTE, Intent.LEGAL, Intent.DISTRESS, Intent.MINOR, Intent.WRONG_PERSON)


def _esc_rank(e: Escalation) -> int:
    return {Escalation.NONE: 0, Escalation.NORMAL: 1, Escalation.URGENT: 2}[e]


def _stop_rank(s: Stop) -> int:
    return {Stop.NONE: 0, Stop.PAUSE: 1, Stop.PERMANENT: 2}[s]


_INV_FIELD = r"(?:ה)?(?:שם|כתובת|ח\.?פ\.?|ע\.?מ\.?|ת\.?ז\.?|מספר (?:ה)?עוסק|תאריך|איות)"
_INV_OWN = r"(?:\s+(?:שלי|שלנו|של\s+(?:ה)?(?:חברה|עסק|עמותה)))?"


def _invoice_fix(t: str) -> bool:
    """בקשה לתקן/להנפיק מחדש חשבונית בגלל פרט שגוי (לא מחלוקת על הסכום)."""
    return bool(
        _s(r"טעות\s+(?:\w+\s+){0,2}ב" + _INV_FIELD + r"(?!\w)", t)
        or _s(r"(?:תתקנו|תקנו|לתקן|תוציאו|תנפיקו|תשלחו)\s+(?:לי\s+)?(?:את\s+)?" + _INV_FIELD + r"\s+(?:\w+\s+){0,1}ב?(?:ה)?חשבונית", t)
        or _s(r"חשבונית\s+(?:מתוקנת|חדשה|מעודכנת)|(?:ה)?חשבונית\s+(?:\w+\s+){0,2}על\s+שם\s+(?:ה)?(?:חברה|עסק|העמותה)", t)
        # מנהל הפעלה 241: «השם שלי בחשבונית שגוי» / «בחשבונית השם שגוי» — כינוי-שייכות בין השדה לחשבונית
        or _s(r"" + _INV_FIELD + _INV_OWN + r"\s+(?:ב|על\s+)?(?:ה)?חשבונית\s+(?:\w+\s+)?(?:לא\s+נכונ\w*|שגוי\w*)", t)
        or _s(r"(?:ב|על\s+)(?:ה)?חשבונית\s+" + _INV_FIELD + _INV_OWN + r"\s+(?:לא\s+נכונ\w*|שגוי\w*)", t)
        or _s(r"\bwrong\s+(?:name|address|date|company)\s+on\s+the\s+invoice\b|\b(?:fix|correct|reissue)\s+the\s+invoice\b"
              r"|\bcorrected\s+invoice\b"
              r"|\b(?:my|the|our)\s+(?:company\s+)?(?:name|address|date|vat\s+number|tax\s+id)\s+on\s+the\s+invoice\s+is\s+"
              r"(?:wrong|incorrect|misspelled)\b", t))


def _decide(t: str, intents: list[Intent], ctx: Context) -> Decision:
    # מנהל 851 (מבקר 637 ב): «שילמתי 0%» / «אפס אחוז» = לא שולם כלום ⇒ לא טענת תשלום (בלי תודה, בלי השהיה).
    _zero_851 = Intent.PAID_CLAIM in intents and _percent_claim_850(t)[0] == 0
    _zero_854 = Intent.PAID_CLAIM in intents and not _zero_851 and _zero_amount_854(t)   # מנהל 854: «שילמתי 0 / אפס»
    if _zero_851 or _zero_854:
        intents = [i for i in intents if i != Intent.PAID_CLAIM] or [Intent.UNKNOWN]
    primary, secondary = intents[0], tuple(intents[1:])
    allset = set(intents)
    p = ctx.policy
    hi, sig = _hi(ctx), ""
    name = summary_name(ctx.customer_name)
    total = ctx.total_text()
    reply: str | None = None
    esc, stop = Escalation.NONE, Stop.NONE
    pause_until: date | None = None
    state = ctx.state
    plan: tuple[Installment, ...] = ()
    promise_date: date | None = None
    requested_date: date | None = None
    paid: int | None = None
    summary = ""
    actions: list[str] = []
    tags: list[str] = [ZERO_PERCENT_TAG] if _zero_851 else [ZERO_AMOUNT_TAG] if _zero_854 else []

    def bump(e: Escalation = Escalation.NONE, s: Stop = Stop.NONE) -> None:
        nonlocal esc, stop
        if _esc_rank(e) > _esc_rank(esc):
            esc = e
        if _stop_rank(s) > _stop_rank(stop):
            stop = s

    # ── השפעות מכל הכוונות (איחוד) ──
    if Intent.MINOR in allset:
        bump(Escalation.URGENT, Stop.PAUSE)
        tags += ["minor", "sensitive"]
    if Intent.DISTRESS in allset:
        bump(Escalation.URGENT, Stop.PAUSE)
        tags.append("sensitive")
    if Intent.OPT_OUT in allset:
        bump(s=Stop.PERMANENT)
    if Intent.WRONG_PERSON in allset:
        bump(Escalation.NORMAL, Stop.PERMANENT)
    if Intent.LEGAL in allset:
        bump(Escalation.URGENT, Stop.PAUSE)
        tags.append("legal")
    if Intent.DISPUTE in allset:
        bump(Escalation.URGENT, Stop.PAUSE)
    if Intent.PAID_CLAIM in allset:
        bump(Escalation.NORMAL, Stop.PAUSE)
    if Intent.CANT_PAY in allset:
        bump(Escalation.NORMAL, Stop.PAUSE)
        if _s(_RESERVIST_NOW, t):
            tags.append("reservist")
        if _s(_SENSITIVE_ILL, t):
            tags.append("sensitive")
            bump(Escalation.URGENT)  # מחלה/אשפוז/אבל — בעל העסק צריך לראות מיד (qa2)
        # ר-6: חדלות פירעון ⇒ אסור לגבות בעצמנו; נפטר ⇒ עזבון — שניהם לבעל העסק בדחיפות
        if _s(_INSOLVENCY_TAG, t):
            tags += ["insolvency", "sensitive"]
            bump(Escalation.URGENT)
        if _deceased_holder(t):
            tags += ["deceased"] + ([] if "sensitive" in tags else ["sensitive"])  # מנהל 646: «המנוח» לא ב-_SENSITIVE_ILL
            bump(Escalation.URGENT)
        elif "sensitive" not in tags and _s(_HOLDER_UNWELL, t):   # מנהל 646 · TTTTTT: «היא במצוקה» (צד שלישי)
            tags.append("sensitive")
            bump(Escalation.URGENT)
    if Intent.PLAN_REQUEST in allset or Intent.PLAN_ACCEPT in allset or Intent.PLAN_REJECT in allset:
        bump(Escalation.NORMAL, Stop.PAUSE)
    if Intent.ABUSIVE in allset:
        bump(Escalation.NORMAL)
        tags.append("abusive")
    if Intent.CALLBACK in allset or Intent.COPY_REQUEST in allset:
        bump(Escalation.NORMAL)
    if Intent.UNKNOWN in allset:
        bump(Escalation.NORMAL)
    # מנהל הפעלה 239: בקשה לתקן פרטים בחשבונית (שם/כתובת/ח"פ/תאריך) — גם כשהלקוח מבטיח לשלם — היא עבודה של
    # בעל העסק בחשבונית ירוקה. בלי זה «טעות בשם בחשבונית, תתקנו ואשלם» נענה אוטומטית ואף אחד לא תיקן.
    if _invoice_fix(t):
        bump(Escalation.NORMAL)
        tags.append("invoice_fix")
        actions.append("לתקן את פרטי החשבונית בחשבונית ירוקה ולשלוח ללקוח חשבונית מתוקנת")

    # ── נוסח לפי הכוונה העיקרית ──
    if primary == Intent.MINOR:
        reply = None  # לא מנהלים שיחה על חוב עם קטין
        summary = f"🔴 נראה שמי שענה במספר של {name} הוא קטין. כל האוטומציה נעצרה ולא נשלחה תשובה."
        actions.append("לבדוק פרטי קשר נכונים של בעל החשבון; לא לפנות שוב למספר הזה בלי בירור")
        state = State.AWAITING_OWNER
    elif primary == Intent.DISTRESS and suicide_risk(t):
        # הכרעת ראש הצוות (Grok, 5.12.2026 · team/legal-findings.md 21.11): במסלול סיכון אובדני הודעת ער״ן **בנוסח
        # קבוע** יוצאת מיד ואוטומטית, בלי לחכות לבעל העסק (גם מחוץ לשעות) — inbox._send_crisis לפי התג. בלי כסף, בלי
        # קישור, בלי הבטחה, בלי שם. בעל העסק מקבל התראה דחופה, וכל שאר השיחה נעצרת (AWAITING_OWNER + השהיה) עד אישורו.
        reply = CRISIS_REPLY
        tags.append(CRISIS_TAG)
        summary = (f"🔴 {name} כתב/ה משהו שנשמע כמו סיכון אובדני. נשלחה אוטומטית הודעת ער״ן (1201) בנוסח קבוע; "
                   f"כל התזכורות והשיחה נעצרו עד שתאשרו.")
        actions.append("לקרוא את ההודעה ולפנות אישית ובעדינות — לא לדבר על כסף")
        actions.append("אם נשמע שיש סכנה מיידית — מד״א 101 / משטרה 100")
        pause_until = ctx.today + timedelta(days=30)
        state = State.AWAITING_OWNER
    elif primary == Intent.DISTRESS:
        reply = (f"{hi}מצטערים מאוד לשמוע. התשלום יכול לחכות — עצרנו את כל התזכורות. "
                 f"אם קשה לכם עכשיו, ער\"ן זמינים בכל שעה בטלפון 1201.{sig}")
        summary = f"⚠️ {name} כתב/ה משהו שנשמע כמו מצוקה קשה. כל התזכורות הושהו."
        actions.append("לקרוא את ההודעה ולפנות אישית ובעדינות — לא לדבר על כסף")
        pause_until = ctx.today + timedelta(days=30)
        state = State.AWAITING_OWNER
    elif primary == Intent.OPT_OUT:
        reply = f"הבקשה התקבלה — לא יישלחו אליכם עוד תזכורות אוטומטיות.{sig}"
        summary = f"{name} ביקש/ה להפסיק לקבל תזכורות. הוסר/ה לצמיתות."
        if Intent.DISPUTE in allset or Intent.LEGAL in allset:
            summary += " ההודעה כוללת גם טענה נגד החוב."
            actions.append("לברר את הטענה אישית")
        # critic סבב 89: הסרה + העדפת ערוץ / כוונת תשלום ⇒ ההסרה נשארת, אבל בעל העסק יודע (לא נעלם בשקט)
        wants_channel = _s(r"(?:רק|אלא)\s+(?:ב|דרך\s+)?(?:ה)?(?:סמס|מסרון|sms|מייל|אימייל|וואטסאפ|ווטסאפ|טלפון|קישור|לינק)"
                           r"|תשלחו\s+(?:לי\s+)?(?:רק\s+)?(?:ה)?(?:קישור|לינק)|\bonly\s+(?:by\s+|via\s+)?(?:sms|text|email)\b", t)
        wants_pay = bool(allset & {Intent.PROMISE, Intent.HOW_TO_PAY, Intent.PLAN_REQUEST}) or _s(
            r"(?<![\w])(?:אשלם|נשלם|משלם|משלמת|משלמים|אעביר|נעביר|מעביר|מעבירה)(?![\w])|\bi(?:'ll| will| am going to)\s+(?:pay|transfer)\b", t)
        # critic סבב 114: «כן… ותפסיקו לשלוח» אחרי הצעת פריסה ⇒ ההסכמה לפריסה לא אובדת בשקט
        accepts_plan = ctx.state == State.AWAITING_PLAN_REPLY and _s(
            r"^\W*(?:כן|מתאים|מאשר|מאשרת|מסכים|מסכימה|בסדר|yes|yeah|yep|ok|okay|sure|that works|deal)(?![\w])", t)
        if wants_channel or wants_pay or accepts_plan:
            bump(Escalation.NORMAL)
            # Grok 9.12 · YYYYYYYY: ההסרה גוברת תמיד, וההבטחה נשמרת **כהערה עם המועד** (בלי promise_date ובלי תזכורת) —
            # בעל העסק יודע מתי לצפות לתשלום ולסגור את החשבונית.
            pay_note = ""
            if wants_pay:
                pd, _ = extract_date_ctx(t, ctx)
                for part in ([] if pd else re.split(r"\s+ו(?=\S)|\s+(?:and|but|אבל)\s+", t)):   # «עד ה-15 ותפסיקו»
                    pd = extract_date_ctx(part, ctx)[0]
                    if pd:
                        break
                pay_note = (f" כתב/ה שמתכוון/ת לשלם (הערה: עד {_he_date(pd, ctx.today)} — לא נקבעה תזכורת)."
                            if pd and pd >= ctx.today else " כתב/ה שמתכוון/ת לשלם.")
            summary += (" ביקש/ה ערוץ אחר." if wants_channel else "") + pay_note
            if accepts_plan:
                summary += " ענה/תה «כן» להצעת הפריסה — ייתכן שמסכים/ה לתשלומים; לברר אישית (ההסרה בתוקף)."
            actions.append("ההסרה בתוקף — לפנות אישית רק אם ביקש/ה ערוץ אחר, או לחכות לתשלום ולסגור את החשבונית")
        state = State.OPTED_OUT
    elif primary == Intent.WRONG_PERSON:
        reply = f"סליחה על ההטרדה! נעדכן את הפרטים אצלנו ולא נפנה שוב למספר הזה.{sig}"
        summary = f"מי שענה במספר של {name} אומר/ת שזה לא הוא/היא. המספר הוסר."
        actions.append("לעדכן טלפון נכון בחשבונית ירוקה")
        state = State.OPTED_OUT
    elif primary == Intent.LEGAL:
        reply = None  # כל מילה עלולה לשמש בהליך — בעל העסק מחליט
        summary = f"🔴 {name} הזכיר/ה עו\"ד / תביעה / תלונה. התזכורות הושהו ולא נשלחה תשובה."
        actions.append("לא להשיב לפני התייעצות; לבדוק את ההיסטוריה של החשבונית")
        state = State.AWAITING_OWNER
    elif primary == Intent.DISPUTE:
        reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}. עצרנו את התזכורות, "
                 f"ונחזור אליכם אישית כדי לברר את העניין.{sig}")
        summary = f"🔴 {name} חולק/ת על החוב: \"{_clip(t)}\". התזכורות הושהו.{_dispute_scope(ctx, t)}"
        actions.append("לבדוק את הטענה ולחזור ללקוח אישית")
        state = State.AWAITING_OWNER
    elif primary == Intent.PAID_CLAIM:
        # מבקר 550 (ZZZZZZZZZZZ): מספר של חשבונית פתוחה («שילמתי את 1002», «invoice 1002») אינו סכום ⇒ ממסכים אותו;
        # חשבוניות שנקבו בשמן (מטבע אחד) ⇒ הסכום שלהן, לא כל החוב.
        t_amt, inv_refs = _mask_invoice_numbers(t, ctx.invoices)
        t_amt = _rem_canon_708(_drop_third_party_rem_715(t_amt))   # מבקר 715 + 709/710/713: ניסוחי-יתרה ⇒ הצורה הקנונית, לפני כל שלב אחר
        t_inv_851 = t_amt
        # מנהל 856 (מבקר 641): ספירת תשלומים («2 מתוך 3 תשלומים», «התשלום הראשון», «תשלום אחד») אינה סכום ואינה תשלום מלא
        _cnt_856, _t_cnt_856, _cnt_quote_856 = _installment_count_856(t_amt, 0 if ctx.mixed_currency else ctx.total_agorot)
        _plan_856 = bool(ctx.plan_approved and ctx.offered_plan)
        if _cnt_856 and not (_plan_856 and _cnt_856 != "all" and not _CNT_OF_M_856_RX.search(_cnt_quote_856.translate(_FINALS))):
            t_amt = _t_cnt_856
        else:
            _cnt_856 = ""
        # מנהל 853 (מבקר 639): «חצי בביט וחצי במזומן» / «שליש ושני שליש» / «50% ו-600» — חלקים שמסתכמים למלוא החוב
        # מנהל 855 (מבקר 640): חלוקה שחלק ממנה חזר ⇒ לא מלאה (failed); חלוקה עם סכום מעל החוב ⇒ over
        _kind_855, _quote_855, _masked_855, _over_855, _repaid_860 = _share_scan_860(t_amt, 0 if ctx.mixed_currency else ctx.total_agorot)
        _split_853 = _quote_855 if _kind_855 == "full" else ""
        if _kind_855 in ("full", "over"):
            t_amt = _masked_855
        # מנהל 858: «3 תשלומים מתוך 3» — כל התשלומים; הספירה (שכבר מוסכה) אינה מילת חלקיות
        t_part_853 = t_amt if _kind_855 in ("full", "over") or _cnt_856 == "all" else t   # מילות החלקיות שבתוך החלוקה («חצי») כבר אינן סימן לתשלום חלקי
        t_part_853 = _NOT_PART_903.sub(" ", t_part_853)   # מנהל 903: «עבר חלק» / «לא את חלקו» / «not part of it» אינם חלקיות
        if _split_853:
            tags.append(FRACTION_SPLIT_TAG)
        _pct_850, _frac_850, t_amt, _parts_852 = _percent_scan_852(t_amt)   # מנהל 850: אחוז אינו סכום בשקלים
        if _parts_852 > 1:
            tags.append(PERCENT_SPLIT_TAG)   # מנהל 852: «50% בביט ו-50% במזומן» — האחוזים סוכמו
        # מנהל 860: «…שחזר אבל העברתי שוב» בחלוקת סכומים (859) — אותו אות לכרטיס כמו בחלוקת שברים (857)
        _repaid_860 = _repaid_860 or _amount_split_repaid_859(t_amt) != t_amt
        paid, pcur = extract_paid_in_debt(t_amt, tuple(i.currency for i in ctx.invoices) or (ctx.currency,))
        # מבקר 709 (א): הסכום שנקרא כ«ששולם» הוא בעצם היתרה שהלקוח הצהיר («I paid, only 300 outstanding») ⇒ לא התשלום.
        # אותו מפענח-יתרה (905, עם כל מסנני הכסף-הפרטי) מכריע — לא מפענח נוסף.
        if (paid is not None and pcur == ctx.currency and ctx.total_agorot and not ctx.mixed_currency
                and stated_remainder_905(_declared_only_911(t_amt), ctx.currency) == paid
                and _paid_is_remainder_709(t_amt, paid)):
            paid = None
        # מבקר 714: «שילמתי 300 יותר מדי / I paid 300 extra» — הסכום הוא העודף, לא התשלום ⇒ אות תשלום-יתר.
        _excess_714 = None
        if paid is not None and pcur == ctx.currency and ctx.total_agorot and not ctx.mixed_currency:
            _mx = _EXCESS_714_RX.search(t_amt) or _EXCESS_PRE_722_RX.search(t_amt)
            if _mx and _amount_to_agorot_714(_mx.group("n")) == paid:
                _excess_714, paid = paid, None
        elif paid is None and ctx.total_agorot and not ctx.mixed_currency:
            # QA #36 · 722: «שילמתי עודף של 150» — המפענח לא קורא «עודף» כתשלום, אבל זה עודף נקוב.
            # QA #37: «העברתי בטעות 200 יותר» — «בטעות» חוסם את קורא-הסכום; אותו מבחן-עודף (714) על הפסוקית
            _mx = _EXCESS_PRE_722_RX.search(t_amt) or _EXCESS_714_RX.search(_c(r"(?<![\w])בטעות(?![\w])").sub(" ", t_amt))
            if _mx and _PAST_PAY_LEAD_722_RX.search(_c(r"(?<![\w])בטעות(?![\w])").sub(" ", t_amt)[:_mx.start()]):
                _excess_714 = _amount_to_agorot_714(_mx.group("n"))
        if paid is None and inv_refs and len({i.currency for i in inv_refs}) == 1:
            paid, pcur = sum(i.amount_agorot for i in inv_refs), inv_refs[0].currency
        if _kind_855 == "over":
            paid, pcur = (_over_855, ctx.currency) if paid is None else (None, pcur)   # סכום נוסף מחוץ לחלוקה ⇒ לא מנחשים
        # מנהל 849 (מבקר 635): עודף שכבר הוחזר מנוכה מהסכום שנאמר — הנטו הוא מה שמושווה לחוב.
        _said_849, _change_849 = paid, 0
        if paid is not None and not ctx.mixed_currency and pcur == ctx.currency:
            _change_849 = _change_returned_849(t_amt)
            if 0 < _change_849 < paid:
                paid -= _change_849
            else:
                _change_849 = 0
        # לולאה 18.11 (בעקבות מנהל 279, מלכודות _PAY_ALL): «הכל מלבד 300», «כמעט הכל», «everything except 200»,
        # «almost everything», «כל הסכום פחות 100» ⇒ נרשם «שילם/ה 1,200 ₪» (מלוא החוב). הסתייגות ⇒ חלקי, בלי סכום.
        # מנהל 850: «שילמתי 100%» = טענת תשלום מלאה בלי סכום (paid נשאר None, כמו «שילמתי מאה אחוז» מאז מנהל 273).
        _part_850 = _frac_850 or (_pct_850 is not None and 0 < _pct_850 < 100)
        # מנהל 897 (מבקר 677 · VVVVVVVVVVVVVVVV 🔴): «but the / for» הוא הסתייגות («everything but the last one») רק
        # כשאחריו שם עצם בלבד. כשבהמשך הפסוקית בא פועל עזר / שלילה («I paid but the invoice didn't come», «…but the
        # bank never sent anything») זה «אבל», לא «חוץ מ» — קודם נרשם תשלום חלקי, אפילו אחרי «in full» / «everything».
        # הכיוון ההפוך: «not the full amount» / «not in full» / «not fully» ⇒ הסתייגות (קודם נרשם תשלום מלא).
        # מנהל 901 (מבקר 679 · XXXXXXXXXXXXXXXX 🔴): «שילמתי אבל לא הכול» / «שילמתי, לא את כל הסכום» ⇒ נרשם 1,200 מלא —
        # «לא» נבלע ו«הכול» נקרא כ«שילמתי הכול». כמת-מלא בשלילה צמודה (`_NOT_ALL_HE_901`) = הסתייגות, כמו «not
        # everything» באנגלית (897). ו-«most of it / the amount» = הסתייגות (לא הכול).
        # מנהל 902 (שארית 901 (ג)): «שילמתי רוב החוב» / «שילמתי את הרוב» / «I paid the majority» / «שילמתי אבל לא לגמרי» /
        # «…לא ממש הכול» ⇒ נרשם 1,200 מלא. «רוב» כמושא של פועל התשלום (`_MOST_HE_902`) ו-«the majority / the bulk» =
        # הסתייגות. «רוב הלקוחות שלי שילמו, שילמתי הכול» (רוב שאינו מושא התשלום) לא נתפס.
        hedged = _s(r"(?<![\w])(?:מלבד|פרט\s+ל|חוצ מ|חוצ\s|פחות|כמעט|בערכ|בלי ה|לא כולל)|" + _NOT_ALL_HE_901 + "|" + _MOST_HE_902
                    + r"|\b(?:the\s+)?(?:majority|bulk)(?:\s+of\s+(?:it|what|the\s+(?:amount|bill|debt|invoice|balance|sum|money)))?(?![\w])(?!\s+of\b)"
                    + r"|\b(?:except|" + _BUT_EXCEPT_897 + r"|minus|less|"
                    r"almost|nearly|apart\s+from|other\s+than|most\s+of\s+(?:it|what|the\s+(?:amount|bill|debt|invoice|balance|sum|money))|"
                    r"not\s+(?:all|everything|the\s+whole|the\s+full|the\s+entire|"
                    r"the\s+total|in\s+full|fully|entirely)(?!\s+(?:was|is|were|went|worked|works|looked|seemed)\s+(?!paid|settled|covered|transferred)))\b", t)
        if paid is None and ctx.total_agorot and not ctx.mixed_currency and not _PARTIAL_WORDS.search(t_part_853) and not hedged and _s(
                r"(?<![\w])(?:את\s+)?(?:הכל|הכול)(?![\w])|(?<![\w])(?:את\s+)?כל\s+ה(?:סכומ|חוב|חשבונית|יתרה)(?![\w])"
                r"|\b(?:in\s+full|the\s+full\s+(?:amount|balance)|everything|the\s+whole\s+(?:amount|thing|bill))\b", t):
            paid = ctx.total_agorot   # qa16 (q16-21/40): «שילמתי הכל» / «את כל הסכום» = מלוא החוב (לא «לא ידוע»)
        # מבקר 340 YY: חוב מעורב + סכום מפורש ⇒ תמיד חלקי (סכום במטבע אחד לא מכסה את שני המטבעות; total_agorot
        # מחבר שקלים ודולרים ⇒ ההשוואה חסרת משמעות)
        # מנהל 905 (מבקר 681 ב׳): הלקוח נקב כמה נשאר («חסר 300») ⇒ חלקי, והסכום מגיע לבעל העסק בסיכום
        _rem_amt_905 = (stated_remainder_905(t_amt, ctx.currency)
                        if paid is None and ctx.total_agorot and not ctx.mixed_currency else None)
        # מנהל 915 (שארית 911 (א)): סכום-חוסר **סביר** שאינו הצהרה — «שילמתי, לא חסר 300» / «חסר 300?» / «אם חסר 300
        # תגידו» / «כתוב שחסר 300 אבל שילמתי» ⇒ לבעל העסק הגיע «לדבריו/ה נשארו 300 ₪ — כלומר שולמו כ-900 ₪», דברים
        # שהלקוח לא אמר (ב«לא חסר 300» — ההפך). אותו כלל של 911 לסכום לא-סביר: רק מה שהלקוח מצהיר בעצמו
        # (`_declared_only_911`) נחשב. כשהסכום הופיע רק בשאלה / תנאי / ציטוט / שלילה — הוא לא מוצג, וגם אות-החלקיות
        # של 899 נבדק על הטקסט המוצהר בלבד (אחרת «נשאר 300?» היה נשאר חלקי בלי סכום).
        _undeclared_915 = (_rem_amt_905 is not None and 0 < _rem_amt_905 < ctx.total_agorot
                           and stated_remainder_905(_declared_only_911(t_amt), ctx.currency) != _rem_amt_905)
        _t_decl_915 = _declared_only_911(t) if _undeclared_915 else t
        _rem_899 = paid is None and remainder_declared_899(_t_decl_915)   # מנהל 899: «שילמתי אבל נשאר עוד 300» ⇒ חלקי
        _rem_899 = _rem_899 or (paid is None and bool(_rem_exist_parts_906(t)))   # מנהל 906: «יש עוד יתרה»
        if _undeclared_915:
            # הסכום המוצהר (אם יש) מחליף את הלא-מוצהר; סכום מוצהר לא-סביר ממשיך ל-`_rem_over_911` למטה
            _rem_amt_905 = stated_remainder_905(_declared_only_911(t_amt), ctx.currency)
        # מנהל 911 (מבקר 687 · FFFFFFFFFFFFFFFFF 🔴): «שילמתי, חסר עוד 1500» / «חסר עוד 1200» / «2000 still missing» בחוב
        # של 1,200 — הסכום שננקב כחסר שווה לחוב או גדול ממנו. קודם הסכום נזרק **יחד עם** אות-החלקיות, ונרשם תשלום מלא
        # + השהיית תזכורות, אף שהלקוח עצמו אמר שחסר כסף. עכשיו: הסכום הלא-סביר לא מוצג (כמו «יש עוד 1500 לשלם» ב-906),
        # אבל ההצהרה שחסר משהו נשארת ⇒ חלקי, «לבדוק ולעדכן יתרה».
        # שאלה / תנאי / ציטוט / שלילה («חסר 1500?», «אם חסר 1500 תגידו», «לא חסר 1500») אינם הצהרה ⇒ נשאר מלא, כמו קודם.
        _rem_over_911 = (_rem_amt_905 is not None and _rem_amt_905 >= ctx.total_agorot
                         and (stated_remainder_905(_declared_only_911(t_amt), ctx.currency) or 0) >= ctx.total_agorot)
        if _rem_amt_905 is not None and not 0 < _rem_amt_905 < ctx.total_agorot:
            _rem_amt_905 = None
        # מנהל 912 (מבקר 688): חוסר שהוצהר במטבע אחר («$300 still missing», «חסר עוד 300 דולר» בחוב שקלי) — לא
        # ממירים ולא מציגים סכום, אבל ההצהרה שחסר כסף נשארת ⇒ חלקי, «לבדוק ולעדכן יתרה» (כמו «נשאר 300 דולר»,
        # שכבר היה חלקי דרך 899). רק הצהרה: שאלה / תנאי / ציטוט / שלילה נשארים כמו קודם (`_declared_only_911`).
        _rem_foreign_912 = (paid is None and bool(ctx.total_agorot) and not ctx.mixed_currency and _rem_amt_905 is None
                            and not _rem_over_911 and stated_remainder_905(t_amt, ctx.currency) is None
                            and stated_remainder_905(_declared_only_911(t_amt), ctx.currency, any_currency=True) is not None)
        # מנהל 914 (מבקר 690 · IIIIIIIIIIIIIIIII 🔴): «שילמתי, חסר עוד 50» / «חסרים 50» / «חסר עוד חמישים» / «I paid, 50
        # still missing» ⇒ נרשם 1,200 מלא + השהיה — מספר קטן מ-100 בלי מטבע נזרק **יחד עם** אות-החלקיות (אותה תקלה של
        # 911 / 912, דרך סף ה-100), בעוד «נשארו עוד 50» כבר היה חלקי דרך 899. עכשיו: הסכום לא מוצג (בלי מטבע הוא
        # דו-משמעי), אבל ההצהרה שחסר משהו נשארת ⇒ חלקי, «לבדוק ולעדכן יתרה». יחידה שאינה כסף («חסרים 2 תשלומים»),
        # מחסור אישי (907 / 909), 0, שאלה / תנאי / ציטוט / שלילה (`_declared_only_911`) — נשארים כמו קודם.
        # חד-ספרתי («חסר עוד אחד», «two left», «חסר 2») נשאר מלא: סביר יותר ספירה (תשלומים / פריטים) — ננעל ב-912.
        _rem_small_914 = (paid is None and bool(ctx.total_agorot) and not ctx.mixed_currency and _rem_amt_905 is None
                          and not _rem_over_911 and not _rem_foreign_912
                          and stated_remainder_905(t_amt, ctx.currency) is None
                          and stated_remainder_905(_declared_only_911(t_amt), ctx.currency, min_bare=10) is not None)
        _rem_899 = _rem_899 or _rem_amt_905 is not None or _rem_over_911 or _rem_foreign_912 or _rem_small_914
        # מנהל 926 (מבקר 698): «העברתי היום היתרה 300» — לא ברור אם היתרה שולמה או נשארה ⇒ חלקי בלי סכום-יתרה,
        # עם הערה לבעל העסק (ראו `ambiguous_balance_926`). רק הצהרה (`_declared_only_911`), ורק סכום קטן מהחוב.
        _amb_926 = (ambiguous_balance_926(_declared_only_911(_BAL_COMMA_AMOUNT_928_RX.sub(r"\1 ", t_amt)), ctx.currency)
                    if paid is None and ctx.total_agorot and not ctx.mixed_currency and not _rem_899 else None)
        if _amb_926 is not None and not 0 < _amb_926 < ctx.total_agorot:
            _amb_926 = None
        _rem_899 = _rem_899 or _amb_926 is not None
        # מנהל 916 (מבקר 691): «I paid, 2 installments left» / «יש עוד 2 תשלומים» — הלקוח מצהיר שנשארו תשלומים ⇒ חלקי
        _rem_899 = _rem_899 or (paid is None and bool(ctx.total_agorot) and installments_remaining_916(t))
        # מנהל 919 (מבקר 693): «שילמתי, חסר עוד 50%» / «a quarter still missing» — חוסר באחוז / שבר ⇒ חלקי, בלי סכום
        _rem_899 = _rem_899 or (paid is None and bool(ctx.total_agorot) and shortfall_fraction_919(t))
        partial = bool(_PARTIAL_WORDS.search(t_part_853)) or _part_850 or _cnt_856 == "some" or (bool(hedged) and paid is None) or _rem_899 or (
            paid is not None and ctx.total_agorot and (paid < ctx.total_agorot or ctx.mixed_currency))
        # מבקר 710 — «מלא» בלי סכום, אבל פסוקית על היתרה עם מועד ⇒ היתרה עוד פתוחה
        if (not partial and paid is None and ctx.total_agorot and not ctx.mixed_currency and _amb_926 is None
                and not _split_853 and not _cnt_856 and _pct_850 is None):
            # מבקר 710: «שילמתי, השאר בסוף החודש» — פסוקית על היתרה עם מועד ⇒ היתרה עוד פתוחה
            partial = _rest_clause_date_708(t, ctx) != (None, False)
        inst = paid_installment(t, ctx.offered_plan) if (ctx.plan_approved and ctx.offered_plan) else None
        if inst is not None and paid not in (None, inst.amount_agorot):
            inst = None   # סכום מפורש אחר מהתשלום בהסדר ⇒ נשאר כמו קודם (חלקי עם הסכום שנאמר)
        if inst is not None:
            # מנהל 292: תשלום אחד מההסדר שבתוקף — לא «חלק מהסכום» ולא «שילם/ה כל החוב».
            tags.append("plan_installment_paid")
            paid = inst.amount_agorot   # הסכום שהלקוח טוען ששילם = התשלום מההסדר (לא None ⇒ «כל החוב»)
            amt = fmt_amount(inst.amount_agorot, ctx.currency)
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! רשמנו שהעברתם את תשלום {inst.n} "
                     f"מתוך {len(ctx.offered_plan)} בהסדר ({amt}). נבדוק מול הרישומים, וההסדר ממשיך כרגיל. "
                     f"אם יש אסמכתא — אפשר לשלוח כאן.{sig}")
            summary = (f"{name} טוען/ת ששילם/ה את תשלום {inst.n} מתוך {len(ctx.offered_plan)} בהסדר שבתוקף "
                       f"({amt}, מועד {inst.due.day}.{inst.due.month}). יתרת החוב {total}. התזכורות הושהו עד שתבדקו — לבדוק ולסמן את התשלום.")
        elif ctx.plan_approved and ctx.offered_plan and paid_unspecified_installment(t, ctx.offered_plan) and (
                paid is None or paid in {i.amount_agorot for i in ctx.offered_plan}):
            # מנהל 294: תשלום מההסדר בלי לציין איזה — לא «כל החוב». הסכום רק כשהוא חד-משמעי (כל התשלומים שווים,
            # או שהלקוח אמר סכום שהוא אחד מסכומי ההסדר). איזה תשלום — בעל העסק מכריע.
            tags.append("plan_installment_paid_unspecified")
            amounts = {i.amount_agorot for i in ctx.offered_plan}
            if paid is None and len(amounts) == 1:
                paid = next(iter(amounts))
            amt = f" ({fmt_amount(paid, ctx.currency)})" if paid else ""
            n_all = len(ctx.offered_plan)
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! רשמנו שהעברתם תשלום מההסדר{amt}. "
                     f"נבדוק מול הרישומים, וההסדר ממשיך כרגיל. אם יש אסמכתא — אפשר לשלוח כאן.{sig}")
            summary = (f"{name} טוען/ת ששילם/ה תשלום אחד מההסדר שבתוקף{amt}, בלי לציין איזה מתוך {n_all} "
                       f"({plan_lines(ctx.offered_plan, ctx.currency)}). יתרת החוב {total}. התזכורות הושהו עד שתבדקו — "
                       f"לבדוק איזה תשלום התקבל ולסמן אותו.")
        elif paid is None and (foreign := (
                [f] if (f := extract_paid_foreign(t, _dcur := tuple(i.currency for i in ctx.invoices) or (ctx.currency,)))
                else extract_paid_foreign_parts(t, _dcur))):
            # מנהל 540: תשלום במטבע שאינו מטבע החוב ⇒ אות לבעל העסק (לא «שילם/ה הכול»); לא ממירים ולא רושמים סכום.
            # מבקר 345 FFF: גם שני מטבעות זרים («300 דולר ו-200 יורו») ⇒ «$300 + €200».
            tags.append("paid_foreign_currency")
            fx = " + ".join(fmt_amount(v, c) for v, c in foreign)
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! רשמנו שהעברתם {fx}. "
                     f"נבדוק מול הרישומים ונחזור אליכם לגבי היתרה, אם נשארה. "
                     f"אם יש אסמכתא — אפשר לשלוח כאן.{sig}")
            summary = (f"💱 {name} טוען/ת ששילם/ה {fx} — במטבע שאינו מטבע החוב ({total or 'אין כרגע חשבונית פתוחה'}). "
                       f"לא בוצעה המרה. התזכורות הושהו עד שתבדקו — לבדוק כמה התקבל בפועל ולעדכן יתרה.")
        elif (not partial and paid is not None and total and ctx.total_agorot and paid > ctx.total_agorot
              and not ctx.mixed_currency and pcur == ctx.currency):
            # מנהל 839 (מבקר 625 VVVVVVVVVVVVVV): הלקוח נקב בסכום **מעל** החוב («שילמתי 2400» על 1,200 ₪) — הסיכום הציג
            # את סכום החוב, והכרטיס היה זהה לתשלום מדויק. עכשיו: הסכום שנאמר + אות לבעל העסק. התשובה ללקוח — ללא שינוי.
            tags.append("overpaid_claim")
            reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}! עצרנו את התזכורות "
                     f"ונבדוק את התשלום מול הרישומים שלנו. "
                     + ("תודה על האסמכתא." if _PROOF_LABEL_RX.search(t) else
                        "אם יש אסמכתא (צילום או מספר העברה) — אפשר לשלוח כאן, זה יזרז את הבדיקה.")
                     + sig)
            summary = (f"⚠️ {name} טוען/ת ששילם/ה {fmt_amount(paid, pcur)} — יותר מהחוב הפתוח ({total}). "
                       f"ייתכן תשלום-יתר, טעות בסכום או תשלום על חוב אחר. התזכורות הושהו עד שתבדקו.")
        elif (not partial and paid is None and _pct_850 is not None and _pct_850 > 100 and total
              and ctx.total_agorot and not ctx.mixed_currency):
            # מנהל 851 (מבקר 637 ג): «שילמתי 110%» / «200%» — מעל החוב, בלי סכום ⇒ אות לבעל העסק; לא ממציאים סכום.
            tags.append("overpaid_claim")
            reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}! עצרנו את התזכורות "
                     f"ונבדוק את התשלום מול הרישומים שלנו. "
                     + ("תודה על האסמכתא." if _PROOF_LABEL_RX.search(t) else
                        "אם יש אסמכתא (צילום או מספר העברה) — אפשר לשלוח כאן, זה יזרז את הבדיקה.")
                     + sig)
            summary = (f"⚠️ {name} טוען/ת ששילם/ה {_pct_850}% מהחוב הפתוח ({total}) — יותר מהחוב. "
                       f"ייתכן תשלום-יתר או טעות; לא נקב/ה בסכום. התזכורות הושהו עד שתבדקו.")
        elif (not partial and total and ctx.total_agorot and not ctx.mixed_currency
              and (_excess_714 is not None or (paid is None and _EXCESS_NOAMT_722_RX.search(t_amt)))):
            tags.append("overpaid_claim")
            reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}! עצרנו את התזכורות "
                     f"ונבדוק את התשלום מול הרישומים שלנו. "
                     + ("תודה על האסמכתא." if _PROOF_LABEL_RX.search(t) else
                        "אם יש אסמכתא (צילום או מספר העברה) — אפשר לשלוח כאן, זה יזרז את הבדיקה.")
                     + sig)
            _ex_txt = fmt_amount(_excess_714, ctx.currency) + " " if _excess_714 is not None else ""   # מבקר 722: בלי סכום
            summary = (f"⚠️ {name} טוען/ת ששילם/ה {_ex_txt}יותר מהחוב הפתוח ({total}). "
                       f"ייתכן תשלום-יתר שדורש החזר, או טעות בסכום. התזכורות הושהו עד שתבדקו.")
        elif (not partial and total and ctx.total_agorot and not ctx.mixed_currency
              and _PAID_DOUBLE_842_RX.search(t.translate(_FINALS))
              # מנהל 961 (מבקר 781): «פעמיים, כל פעם 50%» = שני חצאים, לא תשלום כפול ⇒ בלי אות ההחזר
              and not _PAID_TWICE_PCT_EACH_961_RX.search(t.translate(_FINALS))
              # מנהל 844 (מבקר 630 א׳): «שילמתי פעמיים 600» על חוב 1,200 — ה«פעמיים» הוא מכפיל של סכום שנאמר,
              # והמכפלה שווה בדיוק לחוב ⇒ תשלום מלא רגיל, כמו «שילמתי 600 פעמיים».
              and not (paid == ctx.total_agorot and pcur == ctx.currency
                       and (_PAID_TWICE_PRE_842_RX.search(t.translate(_FINALS))
                            or _paid_twice_each_959(t.translate(_FINALS)) is not None))):
            # מנהל 842 (מבקר 628): «שילמתי פעמיים» בלי סכום כפול מפורש — לא ממציאים סכום; אות לבעל העסק.
            tags.append("overpaid_claim")
            reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}! עצרנו את התזכורות "
                     f"ונבדוק את התשלום מול הרישומים שלנו. "
                     + ("תודה על האסמכתא." if _PROOF_LABEL_RX.search(t) else
                        "אם יש אסמכתא (צילום או מספר העברה) — אפשר לשלוח כאן, זה יזרז את הבדיקה.")
                     + sig)
            summary = (f"⚠️ {name} טוען/ת ששילם/ה פעמיים (החוב הפתוח {total}). ייתכן תשלום כפול שדורש החזר, "
                       f"או תשלום על חוב אחר. התזכורות הושהו עד שתבדקו.")
        elif partial:
            tags.append("partial")
            got = f" ({fmt_amount(paid, pcur)})" if paid else ""
            if inv_refs and paid == sum(i.amount_agorot for i in inv_refs):   # מבקר 550: החשבונית שנקבה
                got = f" ({fmt_amount(paid, pcur)} — חשבונית {', '.join(i.number for i in inv_refs)})"
            elif ctx.mixed_currency and paid:
                # מבקר 341 AAA: שני מטבעות בהודעה ⇒ שני הסכומים בתצוגה («500 ₪ + $300»), לא רק הראשון
                parts = extract_paid_parts(t, tuple(i.currency for i in ctx.invoices))
                if len(parts) > 1:
                    got = " (" + " + ".join(fmt_amount(v, c) for v, c in parts) + ")"
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! רשמנו שהעברתם חלק מהסכום{got}. "
                     f"נבדוק מול הרישומים ונחזור אליכם לגבי "
                     + ("חלוקת היתרה לתשלומים" if Intent.PLAN_REQUEST in allset else "היתרה")
                     # STATUS «הבא» AI (q17-12): «שילמתי 400, אפשר לחלק את היתרה ל-2?» — הבקשה לא נענתה בתשובה.
                     # לא מציעים הסדר לפני שבעל העסק אימת את התשלום (הסדר על כל החוב היה שגוי) — רק מאשרים שהבקשה התקבלה.
                     + ". "
                     f"אם יש אסמכתא — אפשר לשלוח כאן.{sig}")
            summary = (f"{name} טוען/ת ששילם/ה חלק{got} מתוך {total}. לבדוק ולעדכן יתרה.")
            if _amb_926 is not None and paid is None and _rem_amt_905 is None:
                # מנהל 926: לא ידוע אם שולם חלק או הכול ⇒ התשובה ללקוח לא קובעת «חלק מהסכום»
                reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}! נבדוק את התשלום מול "
                         f"הרישומים שלנו ונחזור אליכם. אם יש אסמכתא — אפשר לשלוח כאן.{sig}")
                summary = (f"{name} טוען/ת ששילם/ה — לא ברור אם חלק או את כל היתרה (החוב הפתוח {total}). "
                           f"לבדוק ולעדכן יתרה.")
            if _rem_amt_905 is not None and paid is None:
                summary += (f" (לדבריו/ה נשארו {fmt_amount(_rem_amt_905, ctx.currency)} לתשלום — כלומר שולמו כ-"
                            f"{fmt_amount(ctx.total_agorot - _rem_amt_905, ctx.currency)}; הסכום לא אושר ללקוח.)")
            if _amb_926 is not None and paid is None and _rem_amt_905 is None:
                tags.append(BALANCE_AMBIGUOUS_TAG)
                summary += (f" (כתב/ה «היתרה {fmt_amount(_amb_926, ctx.currency)}» — לא ברור אם זו היתרה ששולמה"
                            f" או היתרה שעדיין פתוחה; הסכום לא אושר ללקוח.)")
            if _pct_850 is not None and 0 < _pct_850 < 100:
                tags.append(PERCENT_CLAIM_TAG)
                _est = (f" — כ-{fmt_amount(int(ctx.total_agorot * _pct_850 // 100), ctx.currency)} מהחוב הפתוח"
                        if paid is None and ctx.total_agorot and not ctx.mixed_currency else "")
                summary += f" (נקב/ה ב-{_pct_850}%{_est}; הסכום לא אושר ללקוח.)"
        else:
            reply = (f"תודה שעדכנתם{(' ' + ctx.first_name) if ctx.first_name else ''}! עצרנו את התזכורות "
                     f"ונבדוק את התשלום מול הרישומים שלנו. "
                     # מנהל 659: ההודעה כולה = תווית אסמכתא (היא כבר שלחה) ⇒ לא מבקשים ממנה אסמכתא שוב
                     + ("תודה על האסמכתא." if _PROOF_LABEL_RX.search(t) else
                        "אם יש אסמכתא (צילום או מספר העברה) — אפשר לשלוח כאן, זה יזרז את הבדיקה.")
                     + sig)
            # מבקר 261ℹ️: בלי חשבונית פתוחה (אחרי מעבר בקובץ) total ריק ⇒ היה «טוען/ת ששילם/ה . התזכורות…»
            summary = (f"{name} טוען/ת ששילם/ה {total}. התזכורות הושהו עד שתבדקו." if total else
                       f"{name} טוען/ת ששילם/ה (אין כרגע חשבונית פתוחה על שמו/ה). התזכורות הושהו עד שתבדקו.")
            _disc_888, _dpct_888 = _discount_claimed_888(t)
            _miss_890, _ask_890, _ref_890 = _discount_missing_890(t)
            if _miss_890 and total:
                # מנהל 890: שילם מלא ותובע הנחה שלא נוכתה ⇒ הסכום ששולם נשאר כפי שנטען; הדרישה עולה לבעל העסק.
                tags.append(DISCOUNT_MISSING_TAG)
                _want_890 = ((f" מבקש/ת החזר של {fmt_amount(_ref_890, ctx.currency)}." if _ref_890
                              and not ctx.mixed_currency else " מבקש/ת החזר.") if _ask_890
                             else " ייתכן שמצפה להחזר / זיכוי.")
                summary = (f"⚠️ {name} טוען/ת ששילם/ה {total}, וכותב/ת שהנחה שלטענתו/ה הובטחה לא נוכתה."
                           f"{_want_890} לא אישרתי ללקוח/ה הנחה או החזר. התזכורות הושהו עד שתבדקו.")
                actions.append("לבדוק אם סוכמה הנחה; אם כן — להחזיר / לזכות את ההפרש, אם לא — להסביר ללקוח/ה")
            elif _disc_888 and total:
                # מנהל 888: טענת הנחה ⇒ לא «שילם/ה {total}»; הסכום שהועבר לא ידוע (לא ממציאים), ההערכה רק בכרטיס.
                tags.append(DISCOUNT_CLAIM_TAG)
                _est_888 = (f" לפי {_dpct_888}% הנחה: כ-"
                            f"{fmt_amount(int(ctx.total_agorot * (100 - _dpct_888) // 100), ctx.currency)}."
                            if _dpct_888 and ctx.total_agorot and not ctx.mixed_currency
                            and paid in (None, ctx.total_agorot) else "")
                summary = (f"⚠️ {name} טוען/ת ששילם/ה בניכוי הנחה שלטענתו/ה סוכמה — ייתכן שהועבר פחות מהחוב הפתוח "
                           f"({total}).{_est_888} לא אישרתי ללקוח/ה הנחה. התזכורות הושהו עד שתבדקו.")
                actions.append("לבדוק אם סוכמה הנחה; אם לא — היתרה עדיין פתוחה")
                paid = None
        if "partial" in tags and summary and _discount_missing_890(t)[0]:
            # מנהל 890: «שילמתי 1,000 אבל שכחתם את ההנחה» — חלקי כמו קודם, ובעל העסק יודע שהלקוח רואה בהנחה את הפער.
            tags.append(DISCOUNT_MISSING_TAG)
            summary += " ⚠️ כתב/ה שהנחה שלטענתו/ה הובטחה לא נוכתה — לא אישרתי ללקוח/ה הנחה."
            actions.append("לבדוק אם סוכמה הנחה; אם לא — היתרה עדיין פתוחה")
        elif "partial" in tags and summary and DISCOUNT_CLAIM_TAG not in tags and _discount_claimed_888(t)[0]:
            # מנהל 888: «שילמתי 1,080 אחרי ההנחה שסיכמנו» — חלקי כמו קודם, ועכשיו בעל העסק יודע למה חסר.
            tags.append(DISCOUNT_CLAIM_TAG)
            summary += " ⚠️ כתב/ה שהסכום בניכוי הנחה שלטענתו/ה סוכמה — לא אישרתי ללקוח/ה הנחה."
            actions.append("לבדוק אם סוכמה הנחה; אם לא — היתרה עדיין פתוחה")
        # מנהל 918 (שארית 911 (ב)): «שילמתי 900, חסר עוד 1500» / «שילמתי 1200, חסר עוד 300» בחוב של 1,200 — הלקוח נקב
        # גם בסכום ששילם וגם בסכום שנשאר, והשניים לא מסתכמים לחוב. קודם הכרטיס הציג רק את הסכום ששולם, והסתירה
        # נעלמה. הסיווג (חלקי / מלא + השהיה) לא משתנה — «הסכום ששולם גובר» (911) — רק אות לבעל העסק. רק הצהרה
        # (`_declared_only_911`): שאלה / תנאי / ציטוט / שלילה לא נחשבים. «שילמתי 900, חסר 300» (מסתכם) ⇒ בלי אות.
        if (summary and paid is not None and pcur == ctx.currency and ctx.total_agorot and not ctx.mixed_currency
                and not any(x.startswith("plan_installment") or x in ("paid_foreign_currency", "overpaid_claim") for x in tags)):
            _rem_918 = stated_remainder_905(_declared_only_911(t_amt), ctx.currency)
            if _rem_918 and _rem_918 != paid and paid + _rem_918 != ctx.total_agorot:
                tags.append(REMAINDER_MISMATCH_TAG)
                summary += (f" ⚠️ כתב/ה גם שנשארו {fmt_amount(_rem_918, ctx.currency)} לתשלום — לא מסתכם עם "
                            f"{fmt_amount(paid, ctx.currency)} ששולמו לחוב הפתוח ({total}); לבדוק מה הסכום הנכון.")
        if _cnt_856 and summary:
            tags.append(INSTALLMENT_COUNT_TAG)
            summary += (f" (כתב/ה «{_cnt_quote_856}» — ספירת תשלומים, לא סכום"
                        + ("" if _plan_856 else "; לא רשום הסדר תשלומים במערכת — לבדוק מה סוכם") + ".)")
        # מנהל 920 (שארית 916 (ג)): «שילמתי, יש עוד 2 תשלומים» ⇒ חלקי (916), אבל הכרטיס אמר רק «חלק מתוך 1,200 ₪» —
        # כמה תשלומים נשארו לדברי הלקוח נעלם. עכשיו הניסוח מצוטט כלשונו (לא מומר לסכום). רק בחלקי בלי סכום ששולם,
        # לא כשכבר יש ציטוט ספירה של 856 ולא בתשלום מהסדר; הסיווג והתשובה ללקוח לא משתנים.
        _inst_quote_920 = (installments_remaining_quote_920(t)
                           if summary and "partial" in tags and paid is None and not _cnt_856 and ctx.total_agorot
                           and not any(x.startswith("plan_installment") for x in tags) else "")
        if _inst_quote_920:
            tags.append(INSTALLMENTS_LEFT_TAG)
            summary += (f" (כתב/ה «{_inst_quote_920}» — מספר התשלומים שנותרו לדבריו/ה, לא סכום"
                        + ("" if _plan_856 else "; לא רשום הסדר תשלומים במערכת — לבדוק מה סוכם") + ".)")
        _other_851 = _percent_other_851(t_inv_851)
        if _other_851 and summary:
            tags.append(PERCENT_OTHER_TAG)
            summary += f" (הזכיר/ה «{_other_851}» — אחוז, לא סכום ששולם; לבדוק אם סוכם דבר כזה.)"
        if _split_853 and summary and "partial" not in tags:
            summary += f" (תיאר/ה חלוקה: «{_split_853}» — יחד מלוא החוב.)"
        if _kind_855 == "over" and summary and "overpaid_claim" in tags:
            summary += f" (תיאר/ה חלוקה: «{_quote_855}» — יחד יותר מהחוב.)"
        if _kind_855 == "failed" and summary:
            tags.append(PAID_PART_FAILED_TAG)
            summary += (f" ⚠️ תיאר/ה חלוקה «{_quote_855}» וכתב/ה שחלק ממנה חזר / לא עבר — לא נספר כתשלום מלא; "
                        f"התשובה ללקוח מדברת על חלק מהסכום בלבד.")
            actions.append("לברר מול הלקוח/ה איזה חלק חזר ותשלום חלופי עבורו")
        if _repaid_860 and summary and PAID_PART_FAILED_TAG not in tags:
            # מנהל 860 (שאריות 857 + 859): הלקוח כתב שחלק מהתשלום חזר / נדחה ושהוא שילם אותו מחדש. 857 / 859 סופרים
            # את התשלום החוזר (התשובה ללקוח נכונה), אבל הכרטיס נראה כמו תשלום רגיל — בעל העסק לא ידע שיש שתי תנועות
            # לבדוק (זו שחזרה וזו שבאה במקומה). עכשיו: תג + הערה + פעולה. התשובה ללקוח, המצב וההשהיה — ללא שינוי.
            tags.append(PAID_PART_REPAID_TAG)
            summary += " ⚠️ כתב/ה שחלק מהתשלום חזר / לא עבר ושולם מחדש — לאמת שגם התשלום החוזר התקבל."
            actions.append("לאמת בבנק/בסליקה שהתשלום החוזר (במקום החלק שחזר) התקבל")
        if _change_849 and _said_849 is not None and summary:

            tags.append(CHANGE_DEDUCTED_TAG)
            summary += (f" (נקב/ה בסכום {fmt_amount(_said_849, pcur)} וציין/ה שקיבל/ה בחזרה עודף "
                        f"{fmt_amount(_change_849, pcur)} — נטו {fmt_amount(paid, pcur)}.)")
        actions.append("לבדוק בבנק/בסליקה כמה התקבל בפועל לפני שמסמנים בחשבונית ירוקה" if "overpaid_claim" in tags
                       else "לבדוק בבנק/בסליקה ולסמן בחשבונית ירוקה")
        if Intent.PLAN_REQUEST in allset:
            actions.append("ביקש/ה גם פריסה ליתרה")
        _doc_893 = _doc_asked_893(t) if summary else ""
        if _doc_893 == WRONG_RECEIPT_894:
            # מנהל 894 (מבקר 675): טענת תשלום + «הקבלה שגויה» ⇒ התלונה מגיעה לבעל העסק (אותו תג כמו ההודעה לבדה).
            # ללקוח לא מבטיחים קבלה מתוקנת — רק שההערה הועברה. סכום, השהיה ומצב — ללא שינוי.
            tags.append(RECEIPT_REQUEST_TAG)
            summary += " 🧾 כתב/ה שהקבלה שקיבל/ה שגויה — לבדוק אותה אחרי שהתשלום יאומת."
            actions.append("לבדוק את הקבלה שנשלחה ולתקן אם צריך")
            _note_894 = " את ההערה על הקבלה העברנו לבעל העסק."
            if reply and sig and reply.endswith(sig):
                reply = reply[:-len(sig)] + _note_894 + sig
            elif reply:
                reply += _note_894
        elif _doc_893 and _doc_893 != "קבלה":
            # מנהל 893 (מבקר 674): טענת תשלום + בקשת חשבונית / אישור תשלום ⇒ הבקשה מגיעה לבעל העסק. ללקוח לא
            # מבטיחים מסמך — רק שהבקשה הועברה (בעל העסק מכריע איזה מסמך ומתי). סכום, השהיה ומצב — ללא שינוי.
            tags.append(RECEIPT_REQUEST_TAG)
            summary += f" 🧾 ביקש/ה {_doc_893} — לא נשלח/ה; לטפל אחרי שהתשלום יאומת."
            actions.append(f"אם התשלום התקבל — לשלוח {_doc_893}")
            _note_893 = f" את הבקשה ל{_doc_893} העברנו לבעל העסק."
            if reply and sig and reply.endswith(sig):
                reply = reply[:-len(sig)] + _note_893 + sig
            elif reply:
                reply += _note_893
        if _doc_893 == "קבלה":
            # מנהל 892 (מבקר 673): טענת תשלום + בקשת קבלה ⇒ הבקשה מגיעה לבעל העסק, והלקוח יודע שהקבלה תישלח אחרי
            # האימות (אותו ניסוח של receipt_request). הסכום, ההשהיה והמצב — ללא שינוי; לא מבטיחים קבלה לפני אימות.
            tags.append(RECEIPT_REQUEST_TAG)
            summary += " 🧾 ביקש/ה קבלה — לא נשלחה; להנפיק אחרי שהתשלום יאומת."
            actions.append("אם התשלום התקבל — להנפיק ולשלוח קבלה")
            _note_892 = " קבלה נשלח לכם ברגע שהתשלום יאומת."
            if reply and sig and reply.endswith(sig):
                reply = reply[:-len(sig)] + _note_892 + sig
            elif reply:
                reply += _note_892
        pause_until = ctx.today + timedelta(days=7)
        state = State.AWAITING_OWNER
        # מנהל 847 (מבקר 633): חלקי + הבטחה ליתרה עם מועד ⇒ המועד בכרטיס; בתוך max_defer_days הוא גם נרשם
        # (promise_date) וההשהיה לא נגמרת לפניו. מעבר לכך — רק כרטיס, בעל העסק מכריע. הבדיקה של התשלום נשארת.
        _rest = (_rest_promise_date_847(t, ctx) if "partial" in tags and Intent.PROMISE in allset
                 and stop != Stop.PERMANENT else None)
        if _rest is None and "partial" in tags and stop != Stop.PERMANENT:
            _rest = _rest_coming_date_904(t, ctx)   # מנהל 904: «the rest is coming next week» / «היתרה תגיע מחר»
        _rest_vague_708 = False
        if _rest is None and "partial" in tags and stop != Stop.PERMANENT:
            _rest, _rest_vague_708 = _rest_clause_date_708(t, ctx)   # מבקר 710/711
        if _rest is None and _rest_vague_708:
            tags.append("vague_date")
            summary += " התחייב/ה לשלם את היתרה במועד לא מדויק — לא אישרתי מועד; לברר מתי בדיוק."
            actions.append("לברר מועד מדויק ליתרה")
        if _rest is not None:
            _rd, _days = _he_date(_rest, ctx.today), (_rest - ctx.today).days
            if _days <= p.max_defer_days:
                promise_date = _rest
                pause_until = max(pause_until, _rest + timedelta(days=1))
                tags.append("rest_promised")
                summary += f" התחייב/ה לשלם את היתרה עד {_rd}; התזכורות מושהות לפחות עד אז."
                actions.append(f"היתרה הובטחה עד {_rd} — לוודא שהתקבלה")
                _alt = reply.replace(". נבדוק מול הרישומים ונחזור אליכם לגבי היתרה. ",
                                     f", ושהיתרה צפויה עד {_rd}. נבדוק מול הרישומים. ", 1) if reply else None
                if _alt and _alt != reply and ctx.fits_sms(_alt):
                    reply = _alt
            else:
                tags.append("rest_promise_over_limit")
                summary += (f" מבקש/ת לשלם את היתרה עד {_rd} ({_days} ימים) — מעל {p.max_defer_days} הימים "
                            f"שמותר לי לאשר לבד; לא אישרתי את המועד.")
                actions.append(f"להחליט אם לאשר את {_rd} ליתרה")
    elif primary == Intent.PLAN_ACCEPT and (ctx.plan_approved or ctx.state == State.PLAN_PENDING_OWNER):
        # מנהל 265: בעל העסק כבר אישר ושלח את ההסדר, או שהלקוח כבר אישר והוא ממתין לבעל העסק.
        # היה: «ההסדר הועבר לאישור סופי, ואחרי האישור נשלח את פרטי התשלום הראשון» (הבטחה שאף אחד לא מקיים —
        # האישור כבר ניתן) + כרטיס «נדרש אישור סופי שלך» שאין מה לעשות בו; ואישור חוזר ⇒ «לא ברור».
        plan = ctx.offered_plan
        tags.append("plan_confirmed" if ctx.plan_approved else "plan_reconfirm")
        asks = "?" in t or bool(secondary)
        # התשלום הקרוב (לא בהכרח הראשון — אישור חוזר יכול להגיע אחרי שמועד הראשון עבר)
        first = next((i for i in plan if i.due >= ctx.today), None)
        if ctx.plan_approved and first is not None and (ctx.state != State.PLAN_PENDING_OWNER or asks):
            # אישור ראשון של הלקוח (או אישור חוזר עם שאלה) ⇒ אישור ללקוח עם התשלום הקרוב. טיוטה לאישור, כרגיל.
            which = "הראשון" if first is plan[0] else "הבא"
            base = (f"מעולה, תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! ההסדר בתוקף. "
                    f"התשלום {which}: {fmt_amount(first.amount_agorot, ctx.currency)} עד {_he_date(first.due, ctx.today)}.")
            link = f" לתשלום: {ctx.payment_link}" if ctx.payment_link else ""
            reply = f"{base}{link}{sig}"
            if link and not ctx.fits_sms(reply):
                reply = f"{base}{sig}"
            summary = (f"✅ {name} אישר/ה את ההסדר שאישרת ({plan_lines(plan, ctx.currency)}). ההסדר בתוקף — "
                       f"נותר רק לשלוח ללקוח אישור עם מועד התשלום הקרוב.")
            actions.append("לאשר את הודעת האישור ללקוח")
        elif ctx.plan_approved:
            reply = None
            summary = f"✅ {name} אישר/ה שוב את ההסדר שבתוקף ({plan_lines(plan, ctx.currency)}). אין צורך בפעולה."
        else:
            reply = None
            summary = (f"{name} אישר/ה שוב את הצעת הפריסה ({plan_lines(plan, ctx.currency)}). "
                       f"ההסדר ממתין לאישור הסופי שלך ב«הסדרים».")
            if asks:
                actions.append("לקרוא את השאלה ולהשיב אישית")
        if not secondary:
            # אין כאן בקשה חדשה ⇒ בלי כרטיס «דרוש טיפול». שאלה על הסדר שעוד לא אושר ⇒ כרטיס רגיל.
            esc = Escalation.NORMAL if (asks and not ctx.plan_approved) else Escalation.NONE
            if reply is None:   # אישור חוזר בלבד ⇒ כמו «תודה», בלי השהיה חדשה (אישור ראשון שומר את ההשהיה)
                stop = Stop.NONE
        state = State.PLAN_PENDING_OWNER
    elif primary == Intent.PLAN_ACCEPT:
        plan = ctx.offered_plan
        reply = (f"מעולה, תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! ההסדר הועבר לאישור סופי, "
                 f"ואחרי האישור נשלח את פרטי התשלום הראשון.{sig}")
        summary = f"✅ {name} אישר/ה את הצעת הפריסה ({plan_lines(plan, ctx.currency)}). נדרש אישור סופי שלך."
        actions.append("לאשר את ההסדר")
        state = State.PLAN_PENDING_OWNER
    elif primary == Intent.PLAN_REJECT and ctx.state == State.PLAN_PENDING_OWNER and ctx.offered_plan:
        # מנהל 266: הלקוח חוזר בו מהסדר שכבר אישר. לא מבטלים אוטומטית (בעל העסק מחליט, וההסדר נשאר כפי שהוא
        # ב«הסדרים»); כרטיס עם ההסדר ועם ההודעה. חזרה מפורשת ⇒ טיוטת «קיבלנו»; «לא» לבד ⇒ בלי תשובה.
        plan = ()
        tags.append("plan_retract")
        explicit = plan_retract(t)
        # מנהל 287: קושי בלי חזרה מפורשת («אין לי כסף») ⇒ לא «ייתכן שחוזר/ת בו», אלא קושי מול ההסדר; ללקוח — אמפתיה
        hardship = Intent.CANT_PAY in allset and not explicit
        if explicit:
            reply = f"{hi}קיבלנו את ההודעה לגבי ההסדר. בעל העסק יבדוק ויחזור אליכם.{sig}"
        elif hardship:
            reply = f"{hi}תודה ששיתפתם, אנחנו מבינים. בעל העסק יבדוק ויחזור אליכם.{sig}"
            tags.append("plan_hardship")
        what = "ההסדר שאישרת" if ctx.plan_approved else "ההסדר שאישר/ה (עדיין ממתין לאישור שלך)"
        if hardship:
            what = "ההסדר שבתוקף" if ctx.plan_approved else "ההסדר שאישר/ה (עדיין ממתין לאישור שלך)"
            summary = (f"💬 {name} כותב/ת על קושי לעמוד ב{what} ({plan_lines(ctx.offered_plan, ctx.currency)}): "
                       f"\"{_clip(t)}\". ההסדר לא בוטל אוטומטית.")
        else:
            verb = "חוזר/ת בו/ה מ" if explicit else "ייתכן שחוזר/ת בו/ה מ"
            summary = (f"↩️ {name} {verb}{what} ({plan_lines(ctx.offered_plan, ctx.currency)}): \"{_clip(t)}\". "
                       f"ההסדר לא בוטל אוטומטית.")
            if Intent.CANT_PAY in allset:
                summary += " מספר/ת על קושי לעמוד בתשלומים."
        dd, _ = extract_date_ctx(t, ctx)
        if Intent.PROMISE in allset and dd is not None and dd >= ctx.today:
            promise_date = dd
            summary += f" מציע/ה במקום לשלם עד {_he_date(dd, ctx.today)} ({(dd - ctx.today).days} ימים)."
            actions.append(f"לאשר את המועד {_he_date(dd, ctx.today)} או להציע אחר")
        if ctx.plan_approved:
            actions.append("לדבר עם הלקוח/ה; אם ההסדר מתבטל — לבטל אותו ב«הסדרים»")
        else:
            actions.append("לא לאשר את ההסדר ב«הסדרים» לפני שמדברים עם הלקוח/ה")
        state = State.AWAITING_OWNER
    elif primary == Intent.PLAN_REJECT and Intent.PLAN_REQUEST not in allset:
        reply = (f"בסדר גמור. נחזור אליכם כדי למצוא יחד פתרון שמתאים לכם.{sig}")
        summary = f"{name} דחה/תה את הצעת הפריסה: \"{_clip(t)}\"."
        actions.append("להציע הסדר אחר או לדבר אישית")
        # מנהל 253 (qa9 q9-02): «לא, אשלם הכל ב-15 בדצמבר» — המועד נבלע; בעל העסק ראה רק «דחה». נשאר כרטיס, עם המועד.
        dd, _ = extract_date_ctx(t, ctx)   # מנהל 256 (q10-02): «לא… אשלם הכל ב-20» — גם יום בחודש לבד
        if Intent.PROMISE in allset and dd is not None and dd >= ctx.today:
            promise_date = dd
            summary += f" מציע/ה במקום לשלם עד {_he_date(dd, ctx.today)} ({(dd - ctx.today).days} ימים)."
            actions.append(f"לאשר את המועד {_he_date(dd, ctx.today)} או להציע אחר")
        state = State.AWAITING_OWNER
    elif primary == Intent.CANT_PAY and ctx.state == State.AWAITING_OWNER and ctx.offered_plan \
            and Intent.PLAN_REQUEST not in allset and "sensitive" not in tags and "reservist" not in tags:
        # מנהל 288 («הבא» פיתוח מ-287): השיחה כבר אצל בעל העסק אחרי הסדר (כרטיס קושי 287 / דחייה / חזרה 266),
        # והלקוח כותב שוב «אין לי כסף» / «קשה לי לשלם» / «I can't afford it». היה: cant_pay ⇒ הצעה זהה חדשה
        # («אפשר לפרוס… 3 תשלומים של 400», אותו הסדר שהלקוח כבר דחה או שבתוקף), המצב חזר ל-AWAITING_PLAN_REPLY,
        # ו-inbox רשם proposed שני ליד ה-approved/rejected. עכשיו: בלי הסדר חדש, תוספת לכרטיס, טיוטה אמפתית.
        # בקשת פריסה מפורשת («אפשר 6 תשלומים?») ומצב רגיש — כמו קודם.
        plan = ()
        tags.append("plan_hardship")
        reply = f"{hi}תודה ששיתפתם, אנחנו מבינים. בעל העסק יבדוק ויחזור אליכם.{sig}"
        what = "ההסדר שבתוקף" if ctx.plan_approved else "ההסדר שהוצע"
        summary = (f"💬 {name} כותב/ת שוב על קושי ({what}: {plan_lines(ctx.offered_plan, ctx.currency)}): "
                   f"\"{_clip(t)}\". לא נשלחה הצעה חדשה — השיחה ממתינה לך.")
        dd, _ = extract_date_ctx(t, ctx)
        if Intent.PROMISE in allset and dd is not None and dd >= ctx.today:
            promise_date = dd
            summary += f" מציע/ה לשלם עד {_he_date(dd, ctx.today)} ({(dd - ctx.today).days} ימים)."
            actions.append(f"לאשר את המועד {_he_date(dd, ctx.today)} או להציע אחר")
        actions.append("לדבר עם הלקוח/ה או להציע הסדר אחר ב«הסדרים»")
        state = State.AWAITING_OWNER
    elif primary in (Intent.PLAN_REQUEST, Intent.PLAN_REJECT, Intent.CANT_PAY):
        requested = extract_installments(t)
        # מנהל 264: שינוי בהסדר שבשיחה — אותו מספר תשלומים, רק מה שביקשו משתנה. נבדק לפני «ספרה לבד = מספר
        # תשלומים»: אחרת «להזיז את התשלום הראשון ל-20» ב-AWAITING_PLAN_REPLY נקרא «20 תשלומים».
        chg = plan_change(t) if primary == Intent.PLAN_REQUEST and (_plan_ctx(ctx) or _owner_plan(ctx)) else None
        # מנהל 267: המספר שאחרי סמן ההצעה הנגדית קודם למספר הראשון בהודעה («3 תשלומים זה הרבה, אולי 6?» = 6)
        cnt = plan_counter(t, len(ctx.offered_plan), ctx.state == State.PLAN_PENDING_OWNER) \
            if primary in (Intent.PLAN_REQUEST, Intent.PLAN_REJECT) and _plan_ctx(ctx) and (chg is None or chg[1] == "count") \
            else None
        if cnt is not None:
            requested = cnt
        # מנהל 268: סכום חודשי נגדי («300 בחודש זה הרבה, אולי 200?») — הסכום שאחרי הסמן, לא הראשון בהודעה
        camt = plan_counter_amount(t, _plan_monthly(ctx)) \
            if cnt is None and primary in (Intent.PLAN_REQUEST, Intent.PLAN_REJECT) and _plan_ctx(ctx) and chg is None \
            else None
        counter_pending = (cnt is not None or camt is not None) and ctx.state == State.PLAN_PENDING_OWNER
        if counter_pending:
            tags.append("plan_change")
        monthly = camt or extract_monthly_amount(t)
        if not counter_pending and ctx.state == State.PLAN_PENDING_OWNER and ctx.offered_plan and chg is None \
                and primary == Intent.PLAN_REQUEST and monthly and monthly != _plan_monthly(ctx):
            # «אשלם 200 לחודש» / «I can pay 200 a month» אחרי שהלקוח אישר הסדר אחר — גם זה שינוי בהסדר
            counter_pending = True
            tags.append("plan_change")
        # מנהל 268: «אולי 200 בחודש?» ⇒ היה «ביקש/ה 20 תשלומים ⚠️ מעל התקרה» (הספרות הראשונות מתוך 200). יש סכום
        # חודשי ⇒ מספר התשלומים נגזר ממנו; ספרה לבד = מספר שלם של 1–2 ספרות בלבד.
        if requested is None and not monthly and ctx.state == State.AWAITING_PLAN_REPLY and (chg is None or chg[1] == "count"):
            # critic סבב 130: «two fifty a month» = 250, לא «2 תשלומים» — מילת מספר לפני מילת עשרות אינה מספר תשלומים
            m = _s(r"(?<![\d.,])(\d{1,2}(?![\d.,]\d?)(?!\s*(?:לחודש|בחודש))|" + _NUMW + r"|\b(?:" + _EN_INW + r")\b"
                   r"(?![\s-]+(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b))", t)
            if m:
                g = m.group(1)
                requested = int(g) if g.isdigit() else (_NUM_WORDS.get(g) or _EN_INST.get(g.lower()))
        chg_card = False
        if chg is not None:
            tags.append("plan_change")
            ch_n, ch_kind = chg
            if ch_kind == "amount":
                monthly = monthly or plan_change_amount(t)
                chg_card = not monthly
            elif ch_kind == "date":
                # רק מועד התשלום הראשון ניתן להזזה בהצעה מחושבת (השאר נגזרים ממנו); תשלום אחר ⇒ בעל העסק
                chg_card = ch_n not in (None, 1)
            elif ch_kind == "other":
                chg_card = True
            if _owner_plan(ctx):
                # מנהל 293: גם הסדר שהוצע ולא אושר — בעל העסק כבר מחזיק בשיחה; לא מנחשים לוח חדש מעליו.
                # מנהל 291: ההסדר כבר אושר ונשלח (ואולי חלק מהתשלומים עברו) ⇒ לא מחשבים לוח חדש מעליו. בעל העסק
                # מחליט; בכרטיס ההסדר שבתוקף והבקשה. מספר תשלומים אחר ממשיך במסלול 290 (הצעה מעודכנת).
                chg_card = ch_kind != "count"
            if requested is None and ch_kind != "count" and not (ch_kind == "amount" and monthly):
                requested = len(ctx.offered_plan)
        if requested is None and monthly and ctx.total_agorot:
            requested = -(-ctx.total_agorot // monthly)  # עיגול למעלה
        start = None
        start_card = False
        if chg is not None and chg[1] == "date" and not chg_card:
            dd = change_date(t, ctx.today)
            # גבול: המועד הרגיל של התשלום הראשון + הדחייה המותרת (מדיניות בעל העסק). מעבר ⇒ בעל העסק מחליט
            if dd is None or dd <= ctx.today or \
                    (dd - ctx.today).days > p.first_installment_in_days + p.max_defer_days:
                chg_card = True
            else:
                start = dd
        else:
            dd, _ = extract_date(t, ctx.today)
            if dd is None:
                dd = _start_day_of_month(t, ctx.today)   # מבקר 548: «החל מה-20» (יום-בחודש עברי)
            if dd and (dd - ctx.today).days <= p.max_defer_days and dd > ctx.today:
                start = dd
            elif _s(_START_HINT, t):
                # מבקר 548 (XXXXXXXXXXX): הלקוחה ביקשה מועד התחלה שאי אפשר לכבד לבד (מעבר לגבול / לא מזוהה) ⇒
                # לא טיוטה עם ברירת מחדל בשקט — כרטיס לבעל העסק עם הבקשה.
                start_card = True
        card_why = f"עם מועד התחלה שלא ניתן לאשר אוטומטית (מעבר ל-{p.max_defer_days} ימים או לא מזוהה)"
        if not monthly and _s(_BIMONTHLY_RX, t):
            # מבקר 547 (WWWWWWWWWWW): «300 לחודשיים» / «כל חודשיים» ⇒ לא מנחשים לוח חודשי (היה: ברירת מחדל 400/חודש)
            start_card = True
            card_why = "בקצב שאינו חודשי (כל חודשיים)"
        if requested is None and start is not None and not monthly and _plan_ctx(ctx) and ctx.offered_plan:
            # מנהל 268: «אפשר ב-20 לחודש?» באמצע הצעה = רק המועד זז; מספר התשלומים נשאר (היה: ברירת המחדל, 3 במקום 4)
            requested = len(ctx.offered_plan)
        over = requested is not None and requested > p.max_installments
        sensitive = "reservist" in tags or "sensitive" in tags
        # מנהל 269: אותו הסדר שכבר בשיחה — «אולי 300 בחודש?» / «can we do 300 a month?» / «אשלם 300 לחודש» כשההסדר
        # הוא 300 לחודש, או «אפשר 4 תשלומים?» כשהוצעו 4 — היה: הסדר זהה חדש נרשם (plans 2), ואחרי אישור בעל העסק
        # חזרה ל«ממתין להצעה» עם כפילות ב«הסדרים». עכשיו: בלי הסדר חדש, תשובה שזה בדיוק ההסדר שבשיחה.
        n_cur = len(ctx.offered_plan) if ctx.offered_plan else 0
        # מנהל 290 («הבא» פיתוח מ-288 (א)): השיחה אצל בעל העסק (AWAITING_OWNER) וההסדר שבשיחה כבר **אושר ונשלח**.
        # «אפשר 6 תשלומים?» ⇒ היה: הצעה רגילה («ביקש/ה פריסה»), בלי plan_change ובלי שבעל העסק יודע שיש הסדר
        # בתוקף; «אפשר 3 תשלומים?» כשבתוקף 3 ⇒ proposed זהה ליד ה-approved. עכשיו: כמו 267 — שינוי בהסדר,
        # «הצעה מעודכנת», ובכרטיס ההסדר שבתוקף «נשאר בתוקף עד שתאשר/י את החדש»; זהה ⇒ «זה בדיוק ההסדר שבתוקף».
        approved_owner = bool(ctx.state == State.AWAITING_OWNER and ctx.offered_plan and ctx.plan_approved)
        same_plan = bool(
            primary == Intent.PLAN_REQUEST and (_plan_ctx(ctx) or approved_owner) and not sensitive and chg is None
            and cnt in (None, n_cur) and camt is None and not counter_pending and start is None
            and ((monthly and monthly == _plan_monthly(ctx) and requested in (None, n_cur))
                 or (not monthly and requested == n_cur
                     and _s(r"(?:\d{1,2}|" + _NUMW + r")\s*(?:תשלומ|פעמימ|payments|installments|instalments)", t))))
        if p.auto_offer_plan and ctx.invoices and not sensitive and not chg_card and not same_plan and not start_card:
            plan = propose_plan(ctx, requested, start)
            if plan and approved_owner and not counter_pending:
                counter_pending = True
                tags.append("plan_change")
        if same_plan:
            tags.append("plan_same")
            cur = plan_lines(ctx.offered_plan, ctx.currency)
            if ctx.plan_approved:
                head, tail = f"{hi}זה בדיוק ההסדר שבתוקף", "."
                what = "זהה להסדר שאישרת ושבתוקף"
            elif ctx.state == State.PLAN_PENDING_OWNER:
                head, tail = f"{hi}זה בדיוק ההסדר שאישרתם", ". הוא ממתין לאישור סופי, ונעדכן מיד אחריו."
                what = "זהה להסדר שאישר/ה וממתין לאישורך"
            else:
                head, tail = f"{hi}זה בדיוק מה שהצענו", ". מתאים? השיבו \"מאשר\" או כתבו מה מתאים לכם."
                what = "זהה להצעה שנשלחה"
            reply = f"{head}: {cur}{tail}{sig}"
            if not ctx.fits_sms(reply):
                reply = f"{head}{tail}{sig}"
            summary = f"{name} כתב/ה \"{_clip(t)}\" — {what} ({cur}). לא נוצר הסדר חדש."
            esc = Escalation.NONE
            state = ctx.state
        elif start_card and not sensitive and p.auto_offer_plan and ctx.invoices:
            tags.append("plan_start_requested")
            reply = f"{hi}קיבלנו את הבקשה לפריסה. בעל העסק יבדוק את מה שביקשתם ויחזור אליכם.{sig}"
            summary = (f"🗓 {name} ביקש/ה פריסה" + (f" ל-{requested} תשלומים" if requested else "")
                       + f" {card_why}: \"{_clip(t)}\". לא נשלחה הצעה.")
            actions.append("לקבוע מועד התחלה ולשלוח הצעה (ב«הסדרים») או לענות אישית")
            state = State.AWAITING_OWNER
        elif chg_card and not sensitive:
            # מנהל 264: שינוי שאי אפשר לחשב בבטחה (תשלום שאינו הראשון, מועד מחוץ לגבולות, «בתחילת החודש»)
            # ⇒ לא מנחשים לוח חדש וגם לא שואלים «עד מתי?» — כרטיס לבעל העסק עם ההסדר הנוכחי והבקשה.
            reply = (f"{hi}קיבלנו את הבקשה לשינוי בהסדר. בעל העסק יבדוק ויחזור אליכם.{sig}")
            summary = (f"🔁 {name} מבקש/ת שינוי בהסדר"
                       + (" שבתוקף (אושר על ידך" if _approved_owner(ctx)
                          else " שהוצע ולא אושר (" if _owner_plan(ctx) else " (")
                       + (f"; {plan_lines(ctx.offered_plan, ctx.currency)}" if _approved_owner(ctx)
                          else plan_lines(ctx.offered_plan, ctx.currency))
                       + f"): \"{_clip(t)}\"."
                       + (" ההסדר נשאר בתוקף עד שתעדכן/י." if _approved_owner(ctx) else ""))
            actions.append("לעדכן את ההסדר (הצעה חדשה ב«הסדרים») או לענות אישית")
            state = State.AWAITING_OWNER
        elif plan:
            intro = {Intent.CANT_PAY: f"{hi}תודה ששיתפתם, אנחנו מבינים. אפשר לפרוס את {total} בלי תוספת: ",
                     }.get(primary, f"{hi}בשמחה. הצעה לפריסת {total} בלי תוספת: ")
            if over:
                intro = f"{hi}אפשר לפרוס עד {p.max_installments} תשלומים בלי תוספת: "
            elif chg is not None or counter_pending:
                intro = f"{hi}בשמחה. הצעה מעודכנת לפריסת {total} בלי תוספת: "
            reply = (intro + plan_lines(plan, ctx.currency) + ". "
                     f"בכפוף לאישור סופי. מתאים? השיבו \"מאשר\" או כתבו מה מתאים לכם.{sig}")
            if not ctx.fits_sms(reply):
                # critic סבב 25: שם עסק ארוך + «קשה לי» + חלוקה לא שווה ⇒ 291 תווים. בעל העסק אישר,
                # השליחה נכשלה, והלקוח לא קיבל כלום. נוסח מקוצר — אותם סכומים ותאריכים.
                reply = (f"{hi}אפשר לפרוס את {total} בלי תוספת: {plan_lines(plan, ctx.currency)}. "
                         f"בכפוף לאישור. מתאים? השיבו \"מאשר\".{sig}")
            state = State.AWAITING_PLAN_REPLY
            summary = f"{name} " + ("סיפר/ה על קושי" if primary == Intent.CANT_PAY else
                                    "ביקש/ה שינוי בהסדר" if chg is not None or counter_pending else "ביקש/ה פריסה") + \
                      (f" ל-{requested} תשלומים" if requested else "") + \
                      f". טיוטת הצעה: {plan_lines(plan, ctx.currency)}."
            if counter_pending:
                # מנהל 267: אחרי שהלקוח כבר אישר — בעל העסק צריך לדעת שזה שינוי, ומה ההסדר הקודם
                summary += (f" 🔁 {'ההסדר שבתוקף' if approved_owner else 'ההסדר שהלקוח/ה אישר/ה קודם'}: "
                            f"{plan_lines(ctx.offered_plan, ctx.currency)}"
                            + (" (אושר על ידך; נשאר בתוקף עד שתאשר/י את החדש)." if ctx.plan_approved
                               else " (ממתין לאישורך — לא לאשר את הקודם אם שולחים את החדש)."))
            if over:
                summary += f" ⚠️ ביקש/ה {requested} — מעל התקרה שלך ({p.max_installments})."
                actions.append(f"להחליט אם לאשר {requested} תשלומים")
            if ctx.fits_sms(reply):
                actions.append("לאשר את טיוטת ההצעה לפני שליחה")
            else:   # גם המקוצר לא נכנס ⇒ אין הצעה אוטומטית (לא נרשם הסדר), כרטיס להציע ידנית
                reply = (f"{hi}תודה ששיתפתם. נחזור אליכם אישית כדי למצוא יחד פתרון שמתאים לכם.{sig}")
                summary = summary.replace("טיוטת הצעה:", "לא הוצעה אוטומטית (ארוכה מדי ל-SMS). הצעה מחושבת:")
                plan = ()
                tags.append("plan_too_long_for_sms")
                actions.append("להציע פריסה ידנית (ההצעה ארוכה מדי ל-SMS)")
                state = State.AWAITING_OWNER
        elif ctx.manual_old and p.auto_offer_plan and not sensitive:
            # critic סבב 23 (ר-7): חשבונית מעל 3 שנים ⇒ אין שום אוטומציה, גם לא הצעת פריסה בשיחה
            reply = (f"{hi}תודה ששיתפתם. נחזור אליכם אישית כדי למצוא יחד פתרון שמתאים לכם.{sig}")
            summary = (f"{name} מבקש/ת הסדר/מתקשה לשלם. לא הוצעה פריסה אוטומטית: יש חשבונית "
                       f"פתוחה בת יותר מ-3 שנים.")
            actions.append("להציע הסדר ידנית (חשבונית בת יותר מ-3 שנים — טיפול ידני בלבד)")
            tags.append("manual_only_old")
            state = State.AWAITING_OWNER
        elif ctx.mixed_currency and p.auto_offer_plan and not sensitive:
            reply = (f"{hi}תודה ששיתפתם. נחזור אליכם אישית כדי למצוא יחד פתרון שמתאים לכם.{sig}")
            summary = (f"{name} מבקש/ת הסדר/מתקשה לשלם. לא הוצעה פריסה אוטומטית: החשבוניות "
                       f"הפתוחות במטבעות שונים ({total}).")
            actions.append("להציע הסדר ידנית (חשבוניות במטבעות שונים)")
            tags.append("mixed_currency")
            state = State.AWAITING_OWNER
        elif "reservist" in tags:
            reply = (f"{hi}תודה על השירות! עצרנו את התזכורות לתקופה הקרובה, ונחזור אליכם אישית "
                     f"כשיהיה נוח. אין שום לחץ.{sig}")
            # הפעלה 246: ההשהיה לא משתחררת לבד (רק הבטחה משתחררת, inbox.py) ⇒ הנוסח לא מבטיח "30 יום".
            summary = (f"{name} במילואים. התזכורות הושהו ולא יתחדשו לבד — רק כשתחדש/י אותן. "
                       f"מוצע לבדוק שוב סביב {_he_date(ctx.today + timedelta(days=30), ctx.today)}.")
            actions.append("לחזור אחרי המילואים; לשקול דחייה בלי לחץ")
            actions.append("לחדש תזכורות ידנית כשמתאים (לא מתחדשות לבד)")
            pause_until = ctx.today + timedelta(days=30)
            state = State.AWAITING_OWNER
        elif "insolvency" in tags:
            reply = (f"{hi}תודה שעדכנתם. עצרנו את התזכורות, ונחזור אליכם אישית.{sig}")
            summary = f"🔴 {name} מדווח/ת על הליך חדלות פירעון / פשיטת רגל. התזכורות הושהו; אין להציע הסדר בלי ייעוץ."
            actions.append("לבדוק סטטוס הליך (נאמן/צו) לפני כל פנייה נוספת")
            state = State.AWAITING_OWNER
        elif "sensitive" in tags:
            # משפט 22.12 §2 G-2: פטירה ⇒ הנוסח לא פונה לנפטר/ה בשמו/ה (הכותב/ת הוא/היא בן/בת המשפחה)
            reply = (f"{'' if 'deceased' in tags else hi}מצטערים לשמוע, ומאחלים שיהיה רק טוב. עצרנו את התזכורות לתקופה הקרובה, "
                     f"ונחזור אליכם אישית כשיהיה מתאים.{sig}")
            summary = (f"{name} שיתף/ה במצב רגיש (מחלה/אבל). התזכורות הושהו ולא יתחדשו לבד — "
                       f"רק כשתחדש/י אותן. מוצע לבדוק שוב סביב {_he_date(ctx.today + timedelta(days=30), ctx.today)}.")
            if "deceased" in tags:
                summary = (f"🔴 נמסר על פטירה בהקשר של {name}. התזכורות הושהו; "
                           "אם בעל החשבון נפטר — לא פונים שוב, החוב מול העיזבון.")
            actions.append("לפנות אישית ובעדינות כשיהיה מתאים")
            actions.append("לחדש תזכורות ידנית כשמתאים (לא מתחדשות לבד)")
            pause_until = ctx.today + timedelta(days=30)
            state = State.AWAITING_OWNER
        else:
            reply = (f"{hi}תודה ששיתפתם. נחזור אליכם אישית כדי למצוא יחד פתרון שמתאים לכם.{sig}")
            summary = f"{name} מבקש/ת הסדר/מתקשה לשלם. לא הוצעה פריסה אוטומטית."
            actions.append("להציע הסדר")
            state = State.AWAITING_OWNER
    elif primary == Intent.PROMISE:
        dd, vague = extract_date_ctx(t, ctx)
        _aft947 = _after_anchor_947(t, ctx) if dd is not None or re.search(r"[א-ת]", t) else None
        _floor947 = None
        if _aft947 is not None and (dd is None or dd == _aft947[0] or _aft947[1] is not None):
            _floor947, dd, vague = _aft947   # מנהל 947: «אחרי ה-15» אינו «עד ה-15»
        _ha = holiday_after(t, ctx.today) if dd is not None else None   # מנהל 481: «אחרי פסח» ⇒ הנוסח מזכיר את החג
        _hb = holiday_before(t, ctx.today) if dd is not None and _ha is None else None   # מנהל 502
        _hol = (f"אחרי {_ha[1]} (עד " if _ha is not None and _ha[0] == dd else
                f"עד ערב {_hb[1]} (" if _hb is not None and _hb[0] == dd else "")
        if dd is not None and dd >= ctx.today:
            promise_date = dd
            days = (dd - ctx.today).days
            if days <= p.max_defer_days:
                link = f" לתשלום: {ctx.payment_link}" if ctx.payment_link else ""
                reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! רשמנו שהתשלום צפוי "
                         f"{_hol or 'עד '}{_he_date(dd, ctx.today)}{')' if _hol else ''}, ולא נשלח תזכורות עד אז.{link}{sig}")
                pause_until = dd + timedelta(days=1)
                bump(s=Stop.PAUSE)
                state = State.PROMISED
                summary = f"{name} התחייב/ה לשלם עד {_he_date(dd, ctx.today)}. התזכורות הושהו עד אז."
                if Intent.PLAN_REJECT in allset:   # מנהל 278: דחה/תה את הפריסה ⇒ בעל העסק יודע שההצעה בוטלה
                    summary = (f"{name} דחה/תה את הצעת הפריסה ({plan_lines(ctx.offered_plan, ctx.currency)}) "
                               f"והתחייב/ה לשלם הכל עד {_he_date(dd, ctx.today)}. ההצעה בוטלה; התזכורות הושהו עד אז.")
            else:
                # הכרעת ראש צוות q21-19 (20.11): הבטחה מעבר ל-max_defer_days **מתקבלת עד max_defer_days** (לא נדחית
                # אוטומטית מעבר לכך) + כרטיס «בדוק ואשר» לבעל העסק: מאשר ⇒ ההשהיה עד המועד המבוקש; מסרב ⇒ התזכורות
                # חוזרות אחרי max_defer_days. max_defer_days עצמו לא השתנה.
                cap = ctx.today + timedelta(days=p.max_defer_days)
                # סט #21b (מאותה הכרעה): ההבטחה שנרשמת = המועד שהתקבל (cap); המבוקש — requested_date, לבעל העסק
                promise_date, requested_date = cap, dd
                reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! רשמנו שהתשלום צפוי "
                         f"{_hol or 'עד '}{_he_date(dd, ctx.today)}{')' if _hol else ''}. עד {_he_date(cap, ctx.today)} לא נשלח תזכורות; בעל העסק יאשר את המועד המבוקש "
                         f"ונעדכן אתכם.{sig}")   # הכרעת ראש צוות 20.11: התשובה אומרת שבעל העסק יאשר את התאריך
                pause_until = cap + timedelta(days=1)
                bump(Escalation.NORMAL, Stop.PAUSE)
                state = State.PROMISED
                tags.append("promise_over_limit")
                summary = (f"{name} התחייב/ה לשלם עד {_he_date(dd, ctx.today)} ({days} ימים) — מעל {p.max_defer_days} הימים "
                           f"שמותר לי לאשר לבד. קיבלתי עד {_he_date(cap, ctx.today)}: התזכורות מושהות עד אז. "
                           f"לאשר את {_he_date(dd, ctx.today)}?")
                if Intent.PLAN_REJECT in allset:   # מנהל 278
                    summary = f"{name} דחה/תה את הצעת הפריסה. " + summary
                actions.append(f"בדוק ואשר: לאשר את {_he_date(dd, ctx.today)} — או לסרב (התזכורות יחזרו אחרי {_he_date(cap, ctx.today)})")
        elif ctx.state == State.PROMISED and ctx.promised_until is not None and \
                ctx.promised_until > ctx.today + timedelta(days=3):
            # מנהל 549 (מבקר 351 NNN): כבר יש מועד מוסכם מאוחר יותר ⇒ הרגעה בלי תאריך שומרת אותו. היה: השהיה
            # ל-3 ימים + «עד איזה תאריך?» ⇒ תזכורת יכלה לצאת שבוע לפני המועד שהלקוח התחייב אליו.
            promise_date = ctx.promised_until - timedelta(days=1)
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! המועד שרשמנו — "
                     f"עד {_he_date(promise_date, ctx.today)} — בתוקף, ולא נשלח תזכורות עד אז.{sig}")
            pause_until = ctx.promised_until
            bump(s=Stop.PAUSE)
            state = State.PROMISED
            tags.append("promise_kept")
            summary = (f"{name} חזר/ה ואמר/ה שישלם/תשלם (בלי תאריך חדש). ההבטחה הקיימת עד "
                       f"{_he_date(promise_date, ctx.today)} נשמרה.")
        else:
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! כדי שלא נטריד סתם — "
                     f"עד איזה תאריך בערך יהיה נוח לכם?{sig}")
            pause_until = ctx.today + timedelta(days=3)
            bump(s=Stop.PAUSE)
            state = State.AWAITING_DATE
            summary = f"{name} אמר/ה שישלם/תשלם (בלי תאריך). שאלתי עד מתי; הושהה ל-3 ימים."
            if _floor947 is not None and 3 <= (_floor947 - ctx.today).days <= p.max_defer_days:
                # מנהל 947: הלקוח/ה אמר/ה «אחרי <מועד>» ⇒ לא מזכירים לפני המועד שנקב/ה; הנוסח ללקוח לא השתנה
                pause_until = _floor947 + timedelta(days=1)
                tags.append("promise_after_date")
                summary = (f"{name} אמר/ה שישלם/תשלם אחרי {_he_date(_floor947, ctx.today)} (בלי תאריך סופי). "
                           f"שאלתי עד מתי; התזכורות הושהו עד אז.")
            elif _floor947 is not None:
                summary = (f"{name} אמר/ה שישלם/תשלם אחרי {_he_date(_floor947, ctx.today)} (בלי תאריך סופי). "
                           f"שאלתי עד מתי; הושהה ל-3 ימים.")
            if vague:
                tags.append("vague_date")
            _far = holiday_after(t, ctx.today, horizon=400) if ctx.state == State.AWAITING_DATE else None
            if _far is not None:
                # מבקר 592 · OOOOOOOOOOOOO: כבר שאלנו «עד מתי?» והתשובה חג רחוק (מעבר ל-60 יום, «אחרי פסח») ⇒ היה אותה
                # שאלה שוב ושוב, בלי כרטיס. השאלה נשארת (מנהל 253/481/512/523), אבל בעל העסק רואה את בקשת הדחייה.
                bump(Escalation.NORMAL)
                tags.append("far_holiday")
                summary = (f"{name} ענה/תה «{_clip(t)}» — {_far[1]} רחוק (עד {_he_date(_far[0], ctx.today)} בערך), "
                           f"מעבר ל-{p.max_defer_days} הימים שמותר לי לאשר לבד. שאלתי שוב עד מתי; הושהה ל-3 ימים.")
                actions.append(f"לאשר דחייה עד אחרי {_far[1]} — או לחדש את התזכורות")
            elif vague and ctx.state == State.AWAITING_DATE and (not _s(_NEAR_WEEKDAY_812, t)
                                                             or far_anchor_with_weekday(t)):   # מנהל 814: עוגן רחוק ⇒ כרטיס
                # מנהל 812 (מבקר 602 · YYYYYYYYYYYYY): רשימת החגים של `holiday_after` לעולם לא תהיה שלמה — «אחרי פורים»,
                # «אחרי ל״ג בעומר», «בפסח» ⇒ אותה שאלה שוב ושוב בלי כרטיס (הלולאה של 592). לא רשימה: כבר שאלנו «עד
                # מתי?» והתשובה שוב מועד שלא הצלחתי לפענח ⇒ השאלה נשארת, ובעל העסק רואה את התשובה ומחליט.
                # חריג נעול (מנהל 262): «שלישי הבא» / «next tuesday» — ספק בין שני ימים קרובים, לא דחייה ⇒ רק שואלים.
                bump(Escalation.NORMAL)
                tags.append("vague_again")
                summary = (f"{name} ענה/תה «{_clip(t)}» לשאלה עד מתי — לא הצלחתי להבין מזה תאריך. "
                           f"שאלתי שוב; הושהה ל-3 ימים.")
                actions.append("לקבוע מועד מול הלקוח/ה — או לחדש את התזכורות")
    elif primary == Intent.COPY_REQUEST and _s(_RECEIPT, t):
        # critic סבב 102: בקשת *קבלה* רומזת שהלקוח שילם ⇒ לא "נשלח חשבונית"; השהיה עד שבעל העסק בודק
        reply = f"תודה! נבדוק את התשלום אצלנו ונשלח לכם קבלה ברגע שהוא יאומת.{sig}"
        summary = f"{name} ביקש/ה קבלה — ייתכן שכבר שילם/ה. התזכורות הושהו עד שתבדקו."
        actions.append("לבדוק אם התקבל תשלום; אם כן — להנפיק קבלה ולסגור את החשבונית")
        bump(Escalation.NORMAL, Stop.PAUSE)
        tags.append("receipt_request")
    elif primary == Intent.COPY_REQUEST:
        reply = f"בטח. נשלח לכם שוב את {_numbers(ctx) or 'החשבונית'} עם הפירוט בהקדם.{sig}"
        summary = f"{name} מבקש/ת העתק/פירוט של {_numbers(ctx) or 'החשבונית'}."
        actions.append("לשלוח העתק חשבונית מחשבונית ירוקה")
    elif primary == Intent.HOW_TO_PAY:
        if ctx.payment_link and ctx.mixed_currency:
            # מבקר 314🟡 V: הקישור (של החשבונית הראשונה, inbox._context) גובה מטבע אחד בלבד. היה: «(1,200 ₪ + $300)
            # בקישור» ⇒ מי ששילמה חשבה שסגרה גם את ה-$. עכשיו: נוקבים רק בסכום שהקישור גובה, ועל השאר — פרטים בנפרד.
            cur = ctx.invoices[0].currency
            here = fmt_amount(sum(i.amount_agorot for i in ctx.invoices if i.currency == cur), cur)
            rest: dict[str, int] = {}
            for i in ctx.invoices:
                if i.currency != cur:
                    rest[i.currency] = rest.get(i.currency, 0) + i.amount_agorot
            other = " + ".join(fmt_amount(v, c) for c, v in rest.items())
            reply = (f"אפשר לשלם את {here} בקישור המאובטח: {ctx.payment_link}\n"
                     f"על {other} נשלח לכם פרטי תשלום בנפרד. תודה!{sig}")
            bump(Escalation.NORMAL)
            tags.append("mixed_currency")
            summary = f"{name} שאל/ה איך משלמים — נשלח קישור ל-{here}; על {other} אין קישור."
            actions.append(f"לשלוח ללקוח פרטי תשלום ל-{other}")
        elif ctx.payment_link:
            amt = f" ({total})" if total else ""
            reply = f"אפשר לשלם{amt} בקישור המאובטח: {ctx.payment_link}\nתודה!{sig}"
            summary = f"{name} שאל/ה איך משלמים — נשלח קישור תשלום."
        else:
            reply = f"נשלח לכם פרטי תשלום בהקדם. תודה!{sig}"
            bump(Escalation.NORMAL)
            summary = f"{name} שאל/ה איך משלמים, ואין קישור תשלום מוגדר."
            actions.append("להגדיר קישור תשלום / לשלוח פרטים")
        _off948 = _offline_method_948(t)
        if _off948:   # מנהל 948 (מבקר 769): הטיוטה ללקוח/ה כמו קודם; הכרטיס נוקב באמצעי ועולה לבעל העסק
            bump(Escalation.NORMAL)
            tags.append("offline_method_question")
            summary = summary.replace("שאל/ה איך משלמים", f"שאל/ה אם אפשר לשלם ב{_off948} (על האמצעי הזה לא עניתי — רק אתם "
                                      f"יודעים)", 1)
            actions.append(f"לענות ללקוח/ה אם אפשר לשלם ב{_off948}")
    elif primary == Intent.CALLBACK:
        reply = f"בשמחה, נחזור אליכם בטלפון בהקדם.{sig}"
        summary = f"{name} מבקש/ת שתתקשרו."
        actions.append("להתקשר ללקוח")
    elif primary == Intent.WHO_IS_THIS:
        reply = f"שלום! ההודעה נשלחה בנוגע לחשבונית שהופקה עבורכם. אם יש שאלה — אפשר להשיב כאן.{sig}"
        summary = f"{name} שאל/ה מי פונה. נשלח זיהוי בלי פרטי חוב."
        if _s(_PHISH, t):
            # מנהל 248: חשש מהונאה — זיהוי העסק בלי קישור, ובעל העסק מאשר אישית שההודעה אמיתית
            reply = (f"שלום! ההודעה נשלחה בנוגע לחשבונית שהופקה עבורכם. אין צורך ללחוץ על שום קישור — "
                     f"אפשר לפנות לעסק ישירות במספר שאתם מכירים, או להשיב כאן ונחזור אליכם.{sig}")
            bump(Escalation.NORMAL)
            tags.append("phishing_concern")
            summary = f"{name} חושש/ת שההודעה מזויפת או לא בטוח/ה לפתוח את הקישור."
            actions.append("לפנות ללקוח מהמספר הרגיל של העסק ולאשר שההודעה אמיתית")
        if _s(_DATA_SOURCE, t):
            # שאלה על מקור המידע/למי נמסר — זכות עיון; עונה בעל העסק, לא אוטומטית
            bump(Escalation.NORMAL)
            tags.append("data_source")
            summary = f"{name} שאל/ה מאיפה יש לכם את הפרטים שלו/ה ולמי נמסרו."
            actions.append("להשיב אישית מאיפה התקבלו הפרטים (לקוח/חשבונית) ושלא הועברו לאחרים")
    elif primary == Intent.ABUSIVE:
        reply = None
        summary = f"{name} השיב/ה בגסות. לא נשלחה תשובה; התזכורות האוטומטיות ממשיכות רק באישורך."
        bump(s=Stop.PAUSE)
        actions.append("להחליט אם להמשיך")
        state = State.AWAITING_OWNER
    elif primary == Intent.THANKS:
        reply = None
        summary = f"{name} אישר/ה קבלה."
    else:
        reply = None
        summary = f"❓ הודעה מ-{name} שלא זיהיתי: \"{_clip(t)}\"."
        actions.append("לקרוא ולהשיב אישית")
        state = State.AWAITING_OWNER
        if _zero_851:   # מנהל 851: «שילמתי 0%» — לא טענת תשלום; התזכורות ממשיכות, בעל העסק קורא
            summary = (f"❓ {name} כתב/ה ששילם/ה 0% — כלומר שלא שולם דבר: \"{_clip(t)}\". "
                       f"לא נרשמה טענת תשלום והתזכורות לא הושהו.")
        if _zero_854:   # מנהל 854: «שילמתי 0» / «אפס» / «כלום» — כמו 0%
            summary = (f"❓ {name} כתב/ה ששילם/ה 0 — כלומר שלא שולם דבר: \"{_clip(t)}\". "
                       f"לא נרשמה טענת תשלום והתזכורות לא הושהו.")
        if _detail_fix_only(t, ctx):
            # מבקר 443 YYYYYYY: נתיב תיקון פרטים — כרטיס לבעל העסק, בלי השהיית הגבייה ובלי «מחלוקת»
            tags.append("detail_correction")
            summary = f"✏️ {name} מבקש/ת לתקן פרט אישי: \"{_clip(t)}\". זו לא מחלוקת על החוב."
            actions[-1] = "לעדכן את הפרט ברשומות (בקשת תיקון — חוק הגנת הפרטיות §14, עד 30 יום) ולאשר ללקוח"

    # מנהל 679: «אם אשלם מחר, תפסיקו?» — אחרי 678 הלקוח לא מוסר, אבל אף אחד לא ענה לו על השאלה (הבטחה ⇒ «רשמנו…»;
    # אנגלית ⇒ «לא זיהיתי», בלי טיוטה). עכשיו התשובה בתוך הטיוטה. רק כשהכוונה העיקרית הבטחה / לא-זוהה, בלי
    # הסרה ובלי כוונה רגישה לצידה; לא ב-SAFE_AUTO ⇒ יוצאת רק באישור בעל העסק.
    if primary in (Intent.PROMISE, Intent.UNKNOWN) and stop != Stop.PERMANENT and esc != Escalation.URGENT \
            and not allset & {Intent.OPT_OUT, Intent.DISTRESS, Intent.MINOR, Intent.LEGAL, Intent.DISPUTE,
                              Intent.WRONG_PERSON} and asks_stop_after_pay(t):
        if primary == Intent.UNKNOWN:
            link = f" לתשלום: {ctx.payment_link}" if ctx.payment_link else ""
            reply = f"{hi}{stop_after_pay_answer(ctx)}{link}{sig}"
            summary = f"{name} שאל/ה אם התזכורות ייפסקו אחרי תשלום. הכנתי תשובה: כן. \"{_clip(t)}\"."
            actions[:] = ["בדוק ואשר את התשובה"]
            tags.append("stop_after_pay_q")
        elif reply:
            head, sep, tail = reply.partition("! ")
            ans = stop_after_pay_answer(ctx)
            new = f"{head}! {ans} {tail}" if sep and head.startswith("תודה") else f"{ans} {reply}"
            if not ctx.fits_sms(new) and ctx.payment_link and f" לתשלום: {ctx.payment_link}" in new:
                new = new.replace(f" לתשלום: {ctx.payment_link}", "")   # ארוך מדי ל-SMS ⇒ התשובה קודמת לקישור
            if ctx.fits_sms(new):
                reply = new
                summary += " שאל/ה גם אם התזכורות ייפסקו אחרי התשלום — התשובה (כן) בטיוטה."
                tags.append("stop_after_pay_q")

    # מנהל 680: «מי זה דני?» ודני = איש הקשר במסמך ⇒ הטיוטה מזהה אותו (במקום «ההודעה נשלחה בנוגע לחשבונית…» שלא
    # עונה, או «לא זיהיתי» בלי טיוטה). תמיד באישור בעל העסק (bump NORMAL ⇒ לא auto גם ב-safe_auto): השם הוא פרט
    # מהמסמך, ובעל העסק יודע אם נכון לאשר אותו למי שמחזיק בטלפון. לא ליד חשש-הונאה / מקור-מידע / כוונה רגישה /
    # סימן ל«טעות במספר» / לקוח שהוסר — שם הנוסח הקיים לא משתנה.
    if primary in (Intent.WHO_IS_THIS, Intent.UNKNOWN) and stop == Stop.NONE and esc != Escalation.URGENT \
            and ctx.state != State.OPTED_OUT and "stop_after_pay_q" not in tags \
            and not allset & {Intent.OPT_OUT, Intent.DISTRESS, Intent.MINOR, Intent.LEGAL, Intent.DISPUTE,
                              Intent.WRONG_PERSON} \
            and not _s(_PHISH, t) and not _s(_DATA_SOURCE, t) and not _hits(RX[Intent.WRONG_PERSON], t):
        who = _asked_doc_contact(t, ctx)
        if who:
            for cand in (f"שלום! השם {who} מופיע כאיש הקשר בחשבונית שהופקה עבורכם. אם יש שאלה — אפשר להשיב כאן.{sig}",
                         f"שלום! השם {who} מופיע כאיש הקשר בחשבונית שהופקה עבורכם.{sig}"):
                if ctx.fits_sms(cand):
                    reply = cand
                    bump(Escalation.NORMAL)
                    tags.append("doc_contact")
                    summary = (f"{name} שאל/ה מי זה {who}. לפי החשבונית זה איש הקשר — הכנתי תשובה. "
                               f"\"{_clip(t)}\".")
                    actions[:] = ["בדוק ואשר את התשובה"]
                    break

    # מבקר 593 · PPPPPPPPPPPPP: הבטחה **מותנית בהנחה** («אם תורידו ל-1000 אשלם מחר», «I'll pay today if you give me a
    # discount») הייתה promise רגיל: «רשמנו שהתשלום צפוי…» (כאילו התנאי התקבל), בלי כרטיס. הנחה = הכרעת בעל העסק ⇒
    # לא מאשרים מועד ולא מתחייבים להנחה; כרטיס עם הבקשה, השהיה עד הכרעה.
    _settle_936 = (primary in (Intent.PROMISE, Intent.UNKNOWN) and len(allset - {Intent.PROMISE, Intent.UNKNOWN}) == 0
                   and esc != Escalation.URGENT and ctx.state != State.OPTED_OUT
                   and (primary == Intent.PROMISE or stop == Stop.NONE)
                   and not ctx.mixed_currency and _settlement_offer_936(t, ctx.total_agorot))
    if _settle_936:
        primary = Intent.PROMISE
        actions[:] = []
    if (primary == Intent.PROMISE and _s(_DISCOUNT_ASK_593, t)) or _settle_936:
        reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! העברנו את הבקשה לבעל העסק, "
                 f"ונחזור אליכם עם תשובה.{sig}")
        bump(Escalation.NORMAL, Stop.PAUSE)
        state = State.AWAITING_OWNER
        promise_date = requested_date = None
        pause_until = None
        tags.append("conditional_discount")
        summary = f"{name} מוכן/ה לשלם בתנאי של הנחה/ויתור: \"{_clip(t)}\". לא אישרתי מועד ולא הנחה — מה עונים?"
        actions.append("להחליט על ההנחה המבוקשת: לאשר / לסרב / להציע פריסה")
        if _settle_936:
            summary = (f"{name} מציע/ה לסגור את החוב בסכום נמוך מהיתרה ({ctx.total_text()}): \"{_clip(t)}\". "
                       f"לא אישרתי מועד ולא פשרה — מה עונים?")
            actions[:] = ["להחליט על הצעת הפשרה: לאשר / לסרב / להציע פריסה"]

    # מבקר 594 · QQQQQQQQQQQQQ: «אבא שלי ישלם, תפנו אליו 052-…» / «my husband will pay, text him at …» ⇒ היה promise
    # נקי (בלי תאריך) של הלקוחה: «עד איזה תאריך?» אליה, השהיה 3 ימים, והבקשה לפנות לצד שלישי + המספר נבלעו. פנייה
    # לצד שלישי בענייני חוב = הכרעת בעל העסק ⇒ לא פונים אוטומטית; כרטיס עם המספר, השהיה עד הכרעה.
    _redir = _third_party_redirect(t) if primary in (Intent.PROMISE, Intent.CALLBACK) else None
    # QA סט 32 · c-mixed (Grok 15.12): הלקוח/ה גם מבטיח/ה בעצמו/ה («אשלם מחר, אחרת תתקשרו לבעלי …») — ההבטחה לא נבלעת:
    # מסומנת בכרטיס (עם המועד) לצד המספר של הצד השלישי.
    # QA 33 · r5: «אחותי תשלם» אינה הבטחה של הלקוח/ה — רק פועל בגוף ראשון («אשלם», «I'll pay»)
    _own_promise = promise_date if _redir and primary == Intent.PROMISE and _s(_OWN_PROMISE_33, t) else None
    if _redir:
        primary = Intent.CALLBACK
        reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}! העברנו את הבקשה לבעל העסק, "
                 f"והוא יחליט איך להמשיך.{sig}")
        bump(Escalation.NORMAL, Stop.PAUSE)
        state = State.AWAITING_OWNER
        promise_date = requested_date = None
        pause_until = None
        tags.append("third_party_redirect")
        summary = (f"{name} ביקש/ה לפנות לצד שלישי שישלם, במספר {_redir}: \"{_clip(t)}\". "
                   f"לא פניתי אליו — פנייה לצד שלישי היא החלטה שלך.")
        actions.append(f"להחליט אם לפנות ל-{_redir} (צד שלישי שאמור לשלם) — או לחדש תזכורות ללקוח/ה")
        if _own_promise:
            tags.append("promise_with_third_party")
            summary += f" {name} גם אמר/ה שישלם/תשלם בעצמו/ה עד {_own_promise.strftime('%d/%m/%Y')}."
            actions.append(f"הלקוח/ה הבטיח/ה לשלם עד {_own_promise.strftime('%d/%m/%Y')} — הצד השלישי הוא גיבוי")
    elif primary == Intent.PROMISE and _third_party_contact(t):
        # QA סט 32 · c-mixed בלי מספר: הבטחה + «אחרת תתקשרו לבעלי» ⇒ ההבטחה נשארת (מסומנת), אבל בעל העסק מקבל כרטיס —
        # פנייה לצד שלישי היא החלטה שלו, וצריך לבקש מספר. לא היה: הבטחה נקייה, בלי כרטיס.
        bump(Escalation.NORMAL)
        tags.append("promise_with_third_party")
        actions.append("הלקוח/ה ביקש/ה לפנות גם לצד שלישי (בלי מספר) — לבקש פרטי קשר אם ההבטחה לא תתקיים")

    # הכרעת Grok 15.12 (QA סט 31b · q31-b-5, ⚖️ חוק התקשורת 30א(ה)): בקשה מסויגת שלא יפנו אליי («I'd rather not be
    # contacted», «מעדיפה שלא תפנו אליי», «לא מעוניינת שתפנו אליי») ⇒ לא הסרה אוטומטית (ניסוח מסויג = הכרעת בעל העסק),
    # אבל **השהיה מיידית של כל התזכורות** עד ההכרעה — ברירת מחדל שמרנית; legal יאשר מול 30א, ואם יפסוק אחרת נשנה.
    if stop != Stop.PERMANENT and name_correction_33c(t):   # QA 33c · n10
        bump(Escalation.NORMAL)
        tags.append("name_correction")
        actions.append("הלקוח/ה ביקש/ה לתקן את השם שבו פונים אליו/ה — לעדכן בפרטי הלקוח/ה")
    _cr33 = contact_redirect_33(t) if stop != Stop.PERMANENT and (
        _hits(RX[Intent.OPT_OUT], t) or _s(r"(?<![\w])אל\s+(?:תפנו|תתקשרו|תכתבו|תשלחו)(?![\w])", t)) else None
    if _cr33 and (_s(r"(?<![\w])(?:תפסיקו|תפסיק|הפסיקו|אל|לא)(?![\w])", t)
                  or _s(r"\b(?:stop|don'?t|do\s+not|no\s+more)\b", t)):
        bump(Escalation.NORMAL, Stop.PAUSE)
        pause_until = None
        promise_date = requested_date = None
        state = State.AWAITING_OWNER
        if primary in (Intent.THANKS, Intent.UNKNOWN, Intent.OPT_OUT):
            primary = Intent.UNKNOWN
        tags.append("contact_redirect")
        reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}, קיבלנו. עצרנו את התזכורות "
                 f"והעברנו את הבקשה לבעל העסק.{sig}")
        _what = ("לעבור למספר אחר" if _cr33 == "number" else "לשנות שעה/מקום לפנייה")
        _num = _PHONE_ANY_33.search(t)
        summary = (f"{name} ביקש/ה {_what}: \"{_clip(t)}\". זו לא בקשת הסרה — השהיתי את כל התזכורות "
                   f"עד שתעדכן/י.")
        actions.append(f"לעדכן {'את המספר ל-' + re.sub(r'[ .-]', '', _num.group(0)) if _cr33 == 'number' and _num else 'שעה/ערוץ מועדפים'}"
                       " בפרטי הלקוח/ה ולחדש תזכורות — או להחליט אחרת")

    if stop != Stop.PERMANENT and _soft_no_contact(t):
        bump(Escalation.NORMAL, Stop.PAUSE)
        pause_until = None
        promise_date = requested_date = None
        state = State.AWAITING_OWNER
        if primary == Intent.THANKS:   # QA 33 · s8: «לא מעוניינת שתפנו אליי, תודה» — ה«תודה» היא נימוס, לא הכוונה
            primary = Intent.UNKNOWN
        if "soft_no_contact" not in tags:
            tags.append("soft_no_contact")
            reply = (f"תודה{(' ' + ctx.first_name) if ctx.first_name else ''}, קיבלנו. עצרנו את התזכורות "
                     f"והעברנו את הבקשה לבעל העסק.{sig}")
            summary = (f"{name} ביקש/ה שלא יפנו אליו/ה (בניסוח מסויג): \"{_clip(t)}\". "
                       f"השהיתי את כל התזכורות עד שתחליט/י.")
            actions.append("להחליט: הסרה לצמיתות / חידוש תזכורות / פנייה בערוץ אחר")

    # סבב 10: העדפת ערוץ ("אל תכתבו במייל, רק בסמס") בלי בקשת הסרה מלאה ⇒ השהיה + כרטיס עם הערוץ.
    # אין במנוע עצירה פר-ערוץ; עדיף להשהות הכול עד שבעל העסק מעדכן, מאשר להמשיך בערוץ שהלקוח דחה.
    _CH = r"(?:מייל|אימייל|מיילים|דוא\"ל|סמס|SMS|מסרונ\w*|הודעה לנייד|נייד|טלפון|וואטסאפ)"
    if stop != Stop.PERMANENT and (
            _s(r"(?:אל|לא)\s+(?:תשלחו|תשלח|תכתבו|תכתוב|לשלוח|לכתוב|תתקשרו|תתקשר|להתקשר)(?:\s+(?:לי|אליי|אלי))?\s+(?:\w+\s+)?(?:ב|ל)?" + _CH, t)
            or _s(r"(?:^|\W)(?:לא|אל)\s+(?:ב|ל)" + _CH, t)
            or _s(r"(?:אל|לא)\s+(?:תתקשרו|תתקשר|להתקשר)", t) and _s(r"(?:תכתבו|במייל|בסמס|בהודעה)", t)
            or _s(r"(?:רק|עדיף(?: לי)? רק)\s+(?:ב|ל|דרך\s+)" + _CH, t) and _s(r"(?:לא|אל)\s", t)
            # מבקר 589 · LLLLLLLLLLLLL: העדפה **חיובית** בלי שלילה — «תשלחו/תכתבו לי רק במייל», «מעכשיו רק בוואטסאפ».
            # היה: עם שאלה ⇒ how_to_pay נקי וטיוטת קישור ב-SMS — הערוץ שהלקוחה ביקשה לא לקבל בו.
            or _s(r"(?:תשלחו|תשלח|תכתבו|תכתוב|תפנו|תפנה|תעדכנו|תעדכן|שלחו|כתבו|לשלוח|לכתוב)(?:\s+(?:לי|אליי|אלי|לנו))?"
                  r"\s+(?:מעכשיו\s+|מעתה\s+|מהיומ\s+|בבקשה\s+)?רק\s+(?:ב|ל|דרך\s+)" + _CH, t)
            or _s(r"(?:^|\W)(?:מעכשיו|מעתה|מהיומ|מהיום\s+והלאה|מעכשיו\s+והלאה)(?:\s+(?:זה|הכל|הכול|בבקשה))?\s+רק\s+(?:ב|ל|דרך\s+)" + _CH, t)
            # מבקר 603 · ZZZZZZZZZZZZZ: העדפת ערוץ בניסוח אחר («אני מעדיפה מייל», «please only email me»)
            or _channel_pref_603(t)
            # מבקר 605 · BBBBBBBBBBBBBB: משפט עצמאי שמזכיר ערוץ אחר (מבני, לא רשימת סמנים)
            # — רק כשהשאלה היא שמחקה את ההעדפה (שאלת תשלום / העתק); שאר המסלולים מטופלים בכללים שלהם
            or primary in (Intent.HOW_TO_PAY, Intent.COPY_REQUEST) and channel_pref_605(t, ctx.channel) is not None
            # critic סבב 91: OPT_OUT שהורד בגלל «רק <ערוץ>» ⇒ לפחות השהיה + כרטיס, לעולם לא «כלום»
            or _hits(RX[Intent.OPT_OUT], t) and _s(r"(?:^|\W)רק\s+(?:ב|ל|דרך\s+)?" + _CH, t)):
        bump(Escalation.NORMAL, Stop.PAUSE)
        tags.append("channel_pref")
        _pref = channel_pref_605(t, ctx.channel)
        actions.append("לעדכן ערוץ פנייה מועדף לפי בקשת הלקוח, ואז לחדש תזכורות"
                       + (f" (הלקוח/ה ביקש/ה: {_CH_LABEL_605[_pref]})" if _pref else ""))
        # מבקר 605 · BBBBBBBBBBBBBB (Grok 15.12): לקוח/ה שביקש/ה ערוץ אחר — לא שולחים לו/ה קישור תשלום בערוץ הנוכחי.
        # בלי טיוטה; בעל העסק שולח בערוץ המבוקש (הכרטיס אומר איזה).
        if reply and (primary in (Intent.HOW_TO_PAY, Intent.COPY_REQUEST)
                      or (ctx.payment_link and ctx.payment_link in reply)):
            reply = None
            actions.append("הלקוח/ה שאל/ה איך משלמים אבל ביקש/ה ערוץ אחר — לשלוח את פרטי התשלום בערוץ המבוקש")
    if stop == Stop.PERMANENT:
        pause_until = None
        state = State.OPTED_OUT

    # מבקר 760: הבטחה על סכום חלקי — הסכום בשורת-הסטטוס + תג, כדי שבעל העסק לא יצפה לכל היתרה
    promised_amt = None
    if primary == Intent.PROMISE and not ctx.mixed_currency and ctx.total_agorot:
        _pa = _promised_amount_760(t, ctx.currency)
        if _pa and 0 < _pa < ctx.total_agorot:
            promised_amt = _pa
            tags.append("partial_promise")
            _pf = (f"{fmt_amount(_pa, ctx.currency)} (חלק מתוך {fmt_amount(ctx.total_agorot, ctx.currency)}; "
                   f"היתרה {fmt_amount(ctx.total_agorot - _pa, ctx.currency)} נשארת פתוחה)")
            if "התחייב/ה לשלם" in summary:
                summary = summary.replace("התחייב/ה לשלם", f"התחייב/ה לשלם {_pf}", 1)
            elif "אמר/ה שישלם/תשלם" in summary:
                summary = summary.replace("אמר/ה שישלם/תשלם", f"אמר/ה שישלם/תשלם {_pf}", 1)
            else:
                summary = f"{name} מתחייב/ת לסכום חלקי: {_pf}. " + summary
            actions.append("לברר מתי תשולם היתרה")

    # כשהלקוח כבר ביקש הסרה — עונים רק על בקשה מפורשת, ורק באישור
    if ctx.state == State.OPTED_OUT and primary not in (Intent.HOW_TO_PAY, Intent.COPY_REQUEST,
                                                         Intent.CALLBACK, Intent.DISPUTE,
                                                         Intent.PAID_CLAIM, Intent.DISTRESS):
        reply = None
        if primary not in (Intent.THANKS, Intent.OPT_OUT):
            bump(Escalation.NORMAL)
    if ctx.state == State.OPTED_OUT:
        bump(s=Stop.PERMANENT)
        state = State.OPTED_OUT

    if "reservist" in tags and primary != Intent.CANT_PAY:
        # סט משפט xl-29: הבטחה עיקרית ממי שחזר ממילואים — בעל העסק רואה את ההקשר
        actions.append("הלקוח/ה חזר/ה ממילואים — בלי לחץ; לשקול דחייה אם יבקש/תבקש")
    auto = (ctx.policy.approval_mode == "safe_auto" and reply is not None and primary in SAFE_AUTO
            and esc == Escalation.NONE and not secondary)
    return Decision(
        intent=primary, secondary=secondary, reply=reply, auto_send=auto, escalate=esc, stop=stop,
        pause_until=pause_until if stop == Stop.PAUSE else None, next_state=state, plan=plan,
        promise_date=promise_date, requested_date=requested_date, paid_agorot=paid, promised_agorot=promised_amt,
        owner_summary=summary,
        owner_actions=tuple(actions), tags=tuple(dict.fromkeys(tags)))


# מבקר 603 · ZZZZZZZZZZZZZ (תקיפת 589): העדפת ערוץ מחוץ לתבנית «תשלחו לי רק ב<ערוץ>». עם שאלה («איך משלמים?») היה
# how_to_pay נקי: בלי כרטיס, בלי השהיה, וטיוטת קישור ב-SMS — הערוץ שהלקוחה ביקשה לעזוב. הכלל: מילת ערוץ + סמן
# העדפה צמוד (רק / מעדיפ / עדיף / «ולא ל<ערוץ>» / להעביר את התקשורת / only / prefer / instead / from now on).
# הסמן צמוד לערוץ בכוונה: «קיבלתי רק מייל אחד», «מעדיפה לשלם בטלפון», «I only got an email» — לא העדפת ערוץ.
# מבקר 761: גם «הודעות» (טקסט) ו«שיחות» — «אל תתקשרו, רק הודעות», «מעדיפה הודעות ולא שיחות»
_CH_603 = r"(?:מיילימ|אימייל|מייל|דוא\"ל|סמס|SMS|מסרונ\w*|הודעה לנייד|נייד|טלפונ|וואטסאפ|ווטסאפ|ואטסאפ|הודעות(?:\s+(?:טקסט|כתובות))?|שיחות)"
_CH_SEND_603 = r"(?:תשלחו|תשלח|תכתבו|תכתוב|תפנו|תפנה|תעדכנו|תעדכנ|שלחו|כתבו|לשלוח|לכתוב)"
_CH_PREF_HE_603 = (
    # «רק מייל בבקשה» — בתחילת משפט / פסוקית, והערוץ סוגר אותה
    r"(?:^|[.,!?;:\n]\s*)(?:אז\s+|בבקשה\s+|ו)?רק\s+(?:ב|ל|דרך\s+)?" + _CH_603 + r"(?:\s+(?:בבקשה|בלבד|תודה))?\s*(?:[.,!?;:\n]|$)",
    # «אני מעדיפה מייל» / «מעדיף לקבל הודעות בוואטסאפ» (לא «מעדיפה לשלם ב…»)
    r"(?:מעדיפ\w*|עדיפ(?:\s+לי)?)\s+(?:(?:לקבל|שתכתבו|שתשלחו|שתפנו|שתעדכנו|לתקשר|להתכתב|תקשורת|הודעות|תזכורות|עדכונימ|לי|אליי|רק)\s+)*"
    r"(?:ב|ל|דרך\s+|את\s+ה)?" + _CH_603,
    # «תכתבו לי למייל ולא לנייד»
    r"(?:^|\W)ו(?:לא|אל)\s+(?:ב|ל|דרך\s+)" + _CH_603,
    # «מעכשיו תכתבו לי למייל»
    r"(?:^|\W)(?:מעכשיו|מעתה|מהיומ)(?:\s+והלאה)?\s+(?:בבקשה\s+)?" + _CH_SEND_603 + r"(?:\s+(?:לי|אליי|אלי|לנו))?\s+(?:ב|ל|דרך\s+)" + _CH_603,
    # מבקר 761 (סט #39): «אני לא עונה לשיחות (, תכתבו לי)», «אני לא זמינה בטלפון» — הימנעות מערוץ השיחה
    r"(?<![\w])(?:אני\s+)?(?:לא|אינני|איני)\s+(?:עונה|עונים|עונות|זמינ\w*|מרימ\w*)\s+(?:ל|ב)(?:שיחות|טלפונ\w*|נייד)(?![\w])",
    # «תעבירו את התקשורת למייל»
    r"(?:תעבירו|תעביר|להעביר|העבירו)\s+(?:את\s+)?(?:כל\s+)?ה?(?:תקשורת|הודעות|תזכורות|התכתבות|פניות)\s+(?:ל|ב)" + _CH_603,
)
_EN_CH_VERB_603 = r"(?:e-?mail|text|sms|whats?app|message|call|phone|contact)"
_EN_CH_NOUN_603 = r"(?:e-?mails?|texts?|sms|whats?app|text\s+messages?|phone)"
_CH_PREF_EN_603 = re.compile(
    r"\bonly\s+" + _EN_CH_VERB_603 + r"\s+(?:me|us)\b"
    r"|\b" + _EN_CH_VERB_603 + r"\s+(?:me|us)\s+only\b"
    r"|\b(?:e-?mails?|sms|whats?app|texts?)\s+only\s*(?:please\b|thanks\b|[.,!?;:\n]|$)"
    # מבקר 761: «only whatsapp please», «please don't call, only text», «just email»
    r"|\b(?:only|just)\s+(?:by\s+|via\s+)?(?:e-?mails?|sms|whats?app|texts?|text\s+messages?|messages?)\s*(?:please\b|thanks\b|[.,!?;:\n]|$)"
    r"|\b(?:only|just)\s+(?:by|via|through|on|over)\s+" + _EN_CH_NOUN_603 + r"\b"
    r"|\b(?:prefer|rather)\s+(?:(?:to\s+be\s+contacted|(?:to\s+)?(?:get|receive|hear|communicate)|you\s+(?:contact|reach|message)\s+me"
    r"|messages?|reminders?|updates?|it|them|this)\s+)*(?:(?:by|via|through|on|over|in)\s+)?" + _EN_CH_NOUN_603 + r"\b"
    r"|\b" + _EN_CH_VERB_603 + r"\s+(?:me|us)\s+(?:\w+\s+){0,3}?instead\b"
    r"|\bfrom\s+now\s+on,?\s+(?:please\s+)?(?:just\s+|only\s+)?" + _EN_CH_VERB_603 + r"\s+(?:me|us)\b"
    r"|\b(?:switch|move)\s+(?:(?:me|us|this|it|everything|all\s+(?:communication|messages))\s+)?to\s+" + _EN_CH_NOUN_603 + r"\b"
    r"|\bi\s+(?:don'?t|do\s+not|never|can'?t|cannot)\s+(?:answer|pick\s+up|take)\s+(?:(?:phone\s+)?calls|the\s+phone)\b",
    re.I)


# מבקר 760: הסכום שאחרי פועל-התשלום («אשלם 500», «אוכל לשלם רק 1,000», «I'll pay 500», «I can only pay 500»).
# לא: תשלום חודשי / פריסה («500 בחודש», «a month») — זו בקשת הסדר; לא תאריך («ב-10»).
_PROMISED_AMT_760_RX = _c(
    r"(?:(?<![\w])(?:אשלמ|נשלמ|אעביר|נעביר|לשלמ|להעביר)\s+(?:לכמ\s+)?(?:רק\s+|עוד\s+)?(?:את\s+)?(?:ה-?)?"
    r"|\b(?:pay|send|transfer|wire)\s+(?:you\s+)?(?:only\s+|just\s+)?(?:₪|nis\s*|ils\s*)?"
    # סט #39: «the most I can do right now is 300», «יש לי רק 300»
    r"|\bthe\s+(?:most|max(?:imum)?|best)\s+(?:i|we)\s+can\s+(?:do|pay|manage|afford|send)\s+(?:right\s+now\s+|now\s+|today\s+|at\s+the\s+moment\s+)?is\s+(?:₪|nis\s*|ils\s*)?"
    r"|(?<![\w])(?:יש\s+(?:לי|לנו)\s+רק|אני\s+יכול(?:ה)?\s+רק|המקסימומ\s+(?:שאני\s+יכול(?:ה)?|שאפשר)(?:\s+לשלמ)?(?:\s+זה)?)\s+)"
    r"(?P<n>\d{1,3}(?:,\d{3})+|\d{2,7})(?:\s*(?:₪|ש\"ח|שח|שקלימ|שקל|nis|ils|shekels?))?(?![\d/.:%])"
    r"(?!\s*(?:בחודש|לחודש|כל\s+חודש|בתשלומ|תשלומימ|a\s+month|per\s+month|monthly|each|every|a\s+week|weekly|installments?)\b)")


# מנהל 942 (מבקר 764 · EEEEEEEEEEEEEEEEEEEE): היחידה שאחרי המספר. אחוז («50 אחוז», «50 percent») אינו סכום; מטבע
# שאינו מטבע החוב («500 דולר» על חוב בשקלים, «500 שקל» על חוב בדולרים) אינו ניתן להשוואה ליתרה ⇒ בלי סכום בכרטיס
# (כמו «50%» ו-«$500» שכבר לא נקראו). לא מחשבים אחוז מהיתרה ולא ממירים מטבע — בעל העסק קורא את ההודעה המצוטטת.
_PROMISED_PCT_942_RX = _c(r"\s*(?:%|אחוז(?:ימ)?(?![\w])|(?:percent|per\s+cent|pct|prozent)\b)")
_PROMISED_CUR_942 = (
    ("ILS", _c(r"\s*(?:₪|ש\"ח|שח(?![\w])|שקל(?:ימ)?(?![\w])|(?:nis|ils|shekels?|sheqels?)\b)")),
    ("USD", _c(r"\s*(?:\$|דולר(?:ימ)?(?![\w])|(?:dollars?|bucks|usd)\b)")),
    ("EUR", _c(r"\s*(?:€|יורו(?![\w])|אירו(?![\w])|(?:euros?|eur)\b)")),
    ("GBP", _c(r"\s*(?:£|פאונד(?:ימ)?(?![\w])|לירות\s+שטרלינג|ליש\"ט|(?:pounds?|quid|gbp)\b)")),
)


def _promised_amount_760(t: str, currency: str = "ILS") -> int | None:
    m = _PROMISED_AMT_760_RX.search(t or "")
    if not m:
        return None
    tail = t[m.end("n"):m.end("n") + 24]
    if _PROMISED_PCT_942_RX.match(tail):
        return None
    for cur, rx in _PROMISED_CUR_942:
        if rx.match(tail) and cur != currency:
            return None
    # סימן מטבע **לפני** המספר («אשלם $500», «pay €500») — ה-RX מדלג רק על ₪ / nis / ils
    lead = t[max(0, m.start("n") - 2):m.start("n")]
    if any(sym in lead for sym, cur in (("$", "USD"), ("€", "EUR"), ("£", "GBP"), ("₪", "ILS")) if cur != currency):
        return None
    return int(m.group("n").replace(",", "")) * 100


def _channel_pref_603(t: str) -> bool:
    return any(_s(p, t) for p in _CH_PREF_HE_603) or bool(_CH_PREF_EN_603.search(t))


# גבי מנוע (מבקר 605 · BBBBBBBBBBBBBB, Grok 15.12): 603 עדיין רשימת סמנים צמודים — «מייל עדיף לי.», «וואטסאפ זה הכי
# נוח לי.», «תשתמשו במייל מעכשיו.», «email works better for me.» + «איך משלמים?» ⇒ how_to_pay נקי וקישור ב-SMS.
# מבני (הצעת המבקר): **משפט** שמזכיר ערוץ ולבדו אינו בקשה מוכרת (detect ⇒ unknown) הוא העדפת ערוץ — שאלת התשלום
# שלצידו לא מוחקת אותו. חריגים: דיווח על מה שכבר קרה («שלחתי/קיבלתי מייל», «I got an email»), או שהערוץ
# שמוזכר הוא הערוץ שבו הלקוח כותב עכשיו (אין מה להעביר). טעות אפשרית רק לכיוון הבטוח: כרטיס + השהיה.
_CH_KIND_605 = (("email", r"(?:מיילימ|אימייל|מייל|דוא\"ל|\be-?mails?\b|\binbox\b)"),
                ("whatsapp", r"(?:וואטסאפ|ווטסאפ|ואטסאפ|\bwhats?app\b)"),
                ("sms", r"(?:סמס|מסרונ\w*|\bsms\b|\btexts?\b|\btext\s+messages?\b)"),
                ("phone", r"(?:טלפונ\w*|שיחה|\bphone\b|\bcall\b)"))
_CH_PAST_605 = (r"(?<![\w])(?:שלחת\w*|שלחו\s+לי|שלחנו|קיבלתי|קיבלנו|ראיתי|ראינו|הגיע|הגיעה|הגיעו|עניתי|כתבתי|פתחתי|לא\s+קיבלתי)(?![\w])"
                r"|\b(?:sent|got|received|saw|opened|replied|answered|wrote|didn'?t\s+(?:get|receive))\b"
                # תקלה, לא העדפה («הקישור במייל לא עובד»)
                r"|(?<![\w])(?:לא\s+(?:עובד|עובדת|נפתח|נפתחת|מגיע|מגיעה)|תקול\w*|שגיאה)(?![\w])"
                r"|\b(?:doesn'?t|does\s+not|isn'?t|won'?t)\s+(?:work|open|load|arrive)|\bbroken\b|\berror\b")
_CH_SENT_SPLIT = _c(r"(?<=[.!?\n;,])\s*|\s+(?=(?:איך|כמה|מה|where|how|what|can|could)\b)")
# שלילה (מטופלת בכללים של סבב 10/806/726) ותיקון פרט אישי (443/688/696) — לא העדפה
_CH_NOT_PREF_605 = (r"(?<![\w])(?:לא|אל|בלי)(?![\w])|\b(?:no|not|don'?t|do\s+not|never|stop|no\s+more|mas)\b"
                    r"|(?<![\w])(?:שגוי\w*|ישנ\w*|חדש\w*|תתקנו|תעדכנו|לתקנ|לעדכנ|תמחקו|השתנה|התחלף|טעות)(?![\w])"
                    r"|\b(?:wrong|incorrect|old|new|changed|update|correct|fix|delete)\b"
                    # מנהל 832: «מעדיפה לשלם בטלפון» = אמצעי תשלום, לא ערוץ פנייה (עד 832 המשפט נקרא כהבטחה ולכן דולג)
                    r"|(?<![\w])(?:עדיפ|נוח|מעדיפ\w*)\s+(?:לי\s+|לנו\s+)?(?:\w+\s+)?לשלמ(?![\w])")
_CH_LABEL_605 = {"email": "מייל", "whatsapp": "וואטסאפ", "sms": "SMS", "phone": "טלפון"}


def channel_pref_605(t: str, channel: str = "sms") -> str | None:
    """הערוץ שהלקוח/ה מעדיף/ה (email / whatsapp / sms / phone) לפי משפט עצמאי שמזכיר ערוץ, או None."""
    for sent in _CH_SENT_SPLIT.split(t or ""):
        sent = (sent or "").strip(" .,!?;:-–—")
        if not sent or _s(_CH_PAST_605, sent) or _s(_CH_NOT_PREF_605, sent):
            continue
        kinds = [k for k, rx in _CH_KIND_605 if _s(rx, sent)]
        kinds = [k for k in kinds if k != channel]
        if not kinds or detect(sent) != [Intent.UNKNOWN]:
            continue
        return kinds[0]
    return None


_DISPUTE_SCOPE_MAX = 5


def _dispute_scope(ctx: Context, t: str) -> str:
    """מנהל 712 (מבקר 335ℹ️): ההשהיה במחלוקת היא ברמת **הלקוח** — גם חשבוניות שהלקוח לא חולק עליהן נעצרות
    (שמרני; בעל העסק משחרר). הכרטיס אמר רק «התזכורות הושהו» ⇒ בעל העסק לא ידע ש-1001 + 1003 עומדות גם הן.
    חשבונית אחת ⇒ ריק (אין מה להוסיף). הלקוח נקב במספר של חלק מהחשבוניות ⇒ «הושהו גם …» על השאר; אחרת ⇒ כולן.
    המשפט נכון בכל מקרה (הכול מושהה) — זיהוי המספר רק בוחר ניסוח, לא משנה שום השהיה."""
    invs = ctx.invoices
    if len(invs) < 2:
        return ""
    tokens = set(re.findall(r"\d+", t))
    named = [i for i in invs if (m := re.search(r"\d{3,}$", i.number.strip())) and m.group() in tokens]
    rest = [i for i in invs if i not in named] if 0 < len(named) < len(invs) else list(invs)
    nums = ", ".join(i.number for i in rest[:_DISPUTE_SCOPE_MAX])
    if len(rest) > _DISPUTE_SCOPE_MAX:
        nums += f" ועוד {len(rest) - _DISPUTE_SCOPE_MAX}"
    by: dict[str, int] = {}
    for i in rest:
        by[i.currency] = by.get(i.currency, 0) + i.amount_agorot
    total = " + ".join(fmt_amount(v, c) for c, v in by.items())
    if len(rest) < len(invs):
        return f" ההשהיה חלה על כל הלקוח — הושהו גם {nums} ({total})."
    return f" ההשהיה חלה על כל {len(invs)} החשבוניות הפתוחות: {nums} ({total})."


# מנהל 722 (מבקר 472 HHHHHHHHH): כל ציטוט של הלקוח בסיכום לבעלים עטוף ב-"…". מרכאות בתוך ההודעה היו «סוגרות»
# את הציטוט, והמשך ההודעה («✅ מערכת: התשלום אומת») נראה כמו שורת-מערכת. בתוך מילה (ש"ח, עו"ד) ⇒ גרשיים «״»;
# בכל מקום אחר ⇒ גרש בודד. כך בציטוט לא נשאר תו שנראה כמו סגירת מרכאות.
_QUOTE_IN_WORD = re.compile(r'(?<=[^\W\d_])["\u201c\u201d\u201e\u201f\uff02](?=[^\W\d_])')
_QUOTE_ANY = re.compile(r'["\u201c\u201d\u201e\u201f\uff02\u00ab\u00bb]|(?<![^\W\d_])\u05f4|\u05f4(?![^\W\d_])')


def _clip(t: str, n: int = 80) -> str:
    t = _QUOTE_ANY.sub("'", _QUOTE_IN_WORD.sub("\u05f4", t or ""))
    return t if len(t) <= n else t[: n - 1] + "…"


# מנהל 723 (ℹ️ של 722): שם הלקוח נכנס לסיכום לבעלים **מחוץ** לציטוט, בלי שום ניטרול. שם שמגיע מהמקור
# (קובץ / מערכת החשבוניות — לפעמים הלקוח עצמו מילא אותו בטופס) כמו «דנה"⏎✅ מערכת: התשלום אומת» הופיע בכרטיס
# כשורת-מערכת. כאן: רווחים ושבירות-שורה ⇒ רווח אחד; תווי בקרה / כיווניות / סמלים (✅ ⛔ 🚨 — קטגוריה So) מוסרים;
# מרכאות כמו ב-`_clip` (חב"ד ⇒ חב״ד); עד 60 תווים. שם רגיל לא משתנה. רק לתצוגה בסיכום — לא נשמר ולא נשלח ללקוח.
_NAME_DROP = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2069\u061c\ufeff\ufe0e\ufe0f]")
SUMMARY_NAME_MAX = 60


def summary_name(name: str | None) -> str:
    s = " ".join(_NAME_DROP.sub("", name or "").split())
    s = "".join(c for c in s if unicodedata.category(c) not in ("So", "Cc", "Cf", "Co", "Cn", "Cs"))
    return _clip(" ".join(s.split()), SUMMARY_NAME_MAX) or "הלקוח/ה"


def _with_quote(summary: str, text: str) -> str:
    """הפעלה 234: ציטוט אחיד של הודעת הלקוח בכל owner_summary. בעל העסק מאשר/סוגר מהכרטיס — בלי הציטוט
    («שאל/ה איך משלמים», «אישר/ה קבלה») הוא לא יודע מה נכתב בפועל, וסיווג שגוי עובר בלי שיראה.
    כבר מצוטט (מחלוקת/לא זוהה/שפה זרה) ⇒ לא מכפילים. אותם ציטוטים נבנו מהטקסט **המנורמל** (אותיות סופיות
    ⇒ רגילות, «כלומ»; אותיות לטיניות קטנות; ניקוד הוסר) ⇒ מוחלפים בנוסח המקורי של הלקוח."""
    # critic סבב 98: (1) בלי תווי כיוון/בקרה מהלקוח (היפוך ויזואלי של הכרטיס); (2) עד 600 תווים, לא 80 — ב-/ui זה
    # המקום היחיד שבעל העסק רואה את ההודעה, ובקשת הסרה בסוף הודעה ארוכה לא נעלמת ב«…»
    clean = re.sub(r"[\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text or "")
    q = _clip(re.sub(r"\s+", " ", clean).strip(), 600)
    if not q:
        return summary
    if f'"{q}"' in summary:
        return summary
    nq = f'"{_clip(normalize(text))}"'
    if nq in summary:
        return summary.replace(nq, f'"{q}"', 1)
    raw = _clip(re.sub(r"\s+", " ", text or "").strip())
    rq = f'"{raw}"'   # ציטוט קצר/גולמי קודם ⇒ מוחלף בנקי והארוך
    if rq in summary:
        return summary.replace(rq, f'"{q}"', 1)
    return f"{summary} ההודעה: \"{q}\"" if summary else f"ההודעה: \"{q}\""
