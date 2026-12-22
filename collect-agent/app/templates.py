"""נוסחי תזכורת — SMS ומייל. מנומסים, עובדתיים, מזהים את העסק, עם קישור תשלום והסרה.

אין בהם שום תוכן שיווקי (מבצע/הנחה/מוצר) — אחרת ההודעה עלולה להפוך ל"דבר פרסומת"
לפי סעיף 30א לחוק התקשורת ולדרוש הסכמה מראש. נאכף בבדיקות (`MARKETING_WORDS`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape

from .security import clean_client_name, customer_doc_number, sanitize_field

MARKETING_WORDS = ("מבצע", "הנחה", "הטבה", "מתנה", "קופון", "חדש!", "הזדמנות", "במיוחד בשבילך")
THREAT_WORDS = ("הוצאה לפועל", "תביעה", "משטרה", "עונש", "עו\"ד", "עורך דין", "אחרונה!")

PRODUCT = "גבי"
SLOGAN = "גבי – תזכורות תשלום"
TAGLINE = "הכסף שלך חוזר. בלי שתצטרך לרדוף."   # לבעל העסק בלבד, לעולם לא בהודעה לחייב


@dataclass(frozen=True)
class Step:
    key: str
    sms: str
    subject: str
    email: str


# 3 שלבים בלבד (הכרעת מאיר): ידידותית +1 · פתוחה+פריסה +7 · אחרונה +14 ⇒ עצירה והתראה לבעל העסק.
# שדות: {biz} {name} {first} {num} {amount} {link} {unsub} {short} {stop}
# SMS: קישור קצר אחד על הדומיין שלנו ({short} ⇒ עמוד תשלום + הפסקת תזכורות) ⇒ ≤2 חלקי SMS.
# מייל: קישור התשלום הישיר + קישור הסרה (One-Click).
STEPS: tuple[Step, ...] = (
    Step("friendly",
         "{biz}: שלום {first}, חשבונית {num} ע\"ס {amount} טרם סומנה כשולמה. "
         "לתשלום: {short} {stop}",
         "תזכורת ידידותית: חשבונית {num} מ-{biz}",
         "שלום {name},\n\nזו תזכורת ידידותית שחשבונית {num} על סך {amount} טרם סומנה כשולמה.\n"
         "אפשר לשלם בקישור: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר להתעלם מהודעה זו.\n\n"
         "בברכה,\n{biz}"),
    Step("plan_offer",
         "{biz}: {first}, חשבונית {num} ({amount}) פתוחה, אפשר בתשלומים. "
         "{plan_cta}: {short} {stop}",
         "חשבונית {num} מ-{biz} עדיין פתוחה",
         "שלום {name},\n\nחשבונית {num} על סך {amount} עדיין פתוחה.\n"
         "אם נוח לכם, אפשר לפרוס את הסכום לכמה תשלומים ללא כל תוספת — השיבו \"פריסה\".\n"
         "לתשלום מלא: {link}\n\nבברכה,\n{biz}"),
    Step("final",
         "{biz}: {first}, תזכורת אוטומטית אחרונה לחשבונית {num} ({amount}). "
         "לתשלום: {short} {stop}",
         "תזכורת אחרונה: חשבונית {num} מ-{biz}",
         "שלום {name},\n\nזו התזכורת האוטומטית האחרונה לגבי חשבונית {num} ({amount}).\n"
         "בעל העסק ייצור איתכם קשר אישית בהמשך.\nלתשלום: {link}\n\nבברכה,\n{biz}"),
)


@dataclass(frozen=True)
class MultiStep:
    """תזכורת מאוחדת ללקוח עם כמה חשבוניות פתוחות (critic 15.1/2.12, הכרעת מאיר 7.11.2026).
    שדות נוספים: {count} {nums} {lines}; {amount} = הסה״כ. ב-SMS: אם רשימת המספרים חורגת מ-2 חלקים
    (SMS_TARGET) ⇒ `sms_count` (כמה חשבוניות + סה״כ), והקישור הקצר מוביל לעמוד שמפרט את כולן."""
    key: str
    sms: str
    sms_count: str
    subject: str
    email: str


# אותו סולם (ידידותית ⇒ פריסה ⇒ אחרונה), אותו טון, אותם כללי ניסוח — בלשון רבים.
STEPS_MULTI: tuple[MultiStep, ...] = (
    MultiStep("friendly",
              "{biz}: שלום {first}, חשבוניות {nums} (סה\"כ {amount}) טרם סומנו כשולמו. "
              "לתשלום: {short} {stop}",
              "{biz}: שלום {first}, {count} חשבוניות (סה\"כ {amount}) טרם סומנו כשולמו. "
              "לתשלום: {short} {stop}",
              "תזכורת ידידותית: {count} חשבוניות מ-{biz}",
              "שלום {name},\n\nזו תזכורת ידידותית ש-{count} חשבוניות על סך כולל של {amount} טרם "
              "סומנו כשולמו:\n{lines}\nלפירוט ולתשלום: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר "
              "להתעלם מהודעה זו.\n\nבברכה,\n{biz}"),
    MultiStep("plan_offer",
              "{biz}: {first}, חשבוניות {nums} (סה\"כ {amount}) פתוחות, אפשר בתשלומים. "
              "{plan_cta}: {short} {stop}",
              "{biz}: {first}, {count} חשבוניות (סה\"כ {amount}) פתוחות, אפשר בתשלומים. "
              "{plan_cta}: {short} {stop}",
              "{count} חשבוניות מ-{biz} עדיין פתוחות",
              "שלום {name},\n\n{count} חשבוניות על סך כולל של {amount} עדיין פתוחות:\n{lines}\n"
              "אם נוח לכם, אפשר לפרוס את הסכום הכולל לכמה תשלומים ללא כל תוספת — השיבו \"פריסה\".\n"
              "לפירוט ולתשלום: {link}\n\nבברכה,\n{biz}"),
    MultiStep("final",
              "{biz}: {first}, תזכורת אוטומטית אחרונה לחשבוניות {nums} (סה\"כ {amount}). "
              "לתשלום: {short} {stop}",
              "{biz}: {first}, תזכורת אוטומטית אחרונה ל-{count} חשבוניות (סה\"כ {amount}). "
              "לתשלום: {short} {stop}",
              "תזכורת אחרונה: {count} חשבוניות מ-{biz}",
              "שלום {name},\n\nזו התזכורת האוטומטית האחרונה לגבי {count} חשבוניות על סך כולל של "
              "{amount}:\n{lines}\nבעל העסק ייצור איתכם קשר אישית בהמשך.\nלפירוט ולתשלום: {link}"
              "\n\nבברכה,\n{biz}"),
)
if [s.key for s in STEPS_MULTI] != ["friendly", "plan_offer", "final"]:  # לא assert: python -O מוחק
    raise RuntimeError("STEPS_MULTI: סדר השלבים השתנה")


# ═══ תבניות אנגליות (Grok 9.12; צ'קליסט legal: team/legal-checklist-english-templates.md, 675f2bf4) ═══
# טיוטה – לבדיקת עו״ד. נכללות ב-template_version() (ר-12, §6) ונבדקות ב-tests/test_legal_english_templates.py.
# **לא מחוברות לשליחה:** השירות שולח רק מ-STEPS / STEPS_MULTI; חיבור לשפת הלקוח = שלב נפרד אחרי אישור.
# ═══ תזכורות (מראה של templates.STEPS) — אותם מפתחות, אותם שדות, אותו סדר ═══
STEPS_EN: tuple[Step, ...] = (
    Step("friendly",
         "{biz}: Hi {first}, invoice {num} for {amount} has not been marked as paid yet. "
         "To pay: {short} {stop}",
         "Friendly reminder: invoice {num} from {biz}",
         "Hello {name},\n\nThis is a friendly reminder that invoice {num} for {amount} has not been marked as "
         "paid yet.\n"
         "You can pay here: {link}\n\nIf you've already paid — thank you, please ignore this message.\n\n"
         "Best regards,\n{biz}"),
    Step("plan_offer",
         "{biz}: {first}, invoice {num} ({amount}) is still open; installments are possible. "
         "{plan_cta}: {short} {stop}",
         "Invoice {num} from {biz} is still open",
         "Hello {name},\n\nInvoice {num} for {amount} is still open.\n"
         "If it's more convenient, you can split the amount into several installments at no extra cost — "
         "just reply \"installments\".\n"
         "To pay in full: {link}\n\nBest regards,\n{biz}"),
    Step("final",
         "{biz}: {first}, last automatic reminder for invoice {num} ({amount}). "
         "To pay: {short} {stop}",
         "Last automatic reminder: invoice {num} from {biz}",
         "Hello {name},\n\nThis is the last automatic reminder about invoice {num} ({amount}).\n"
         "The business owner will contact you personally.\nTo pay: {link}\n\nBest regards,\n{biz}"),
)

# ═══ תזכורת מאוחדת (מראה של templates.STEPS_MULTI) ═══
STEPS_MULTI_EN: tuple[MultiStep, ...] = (
    MultiStep("friendly",
              "{biz}: Hi {first}, invoices {nums} (total {amount}) have not been marked as paid yet. "
              "To pay: {short} {stop}",
              "{biz}: Hi {first}, {count} invoices (total {amount}) have not been marked as paid yet. "
              "To pay: {short} {stop}",
              "Friendly reminder: {count} invoices from {biz}",
              "Hello {name},\n\nThis is a friendly reminder that {count} invoices totaling {amount} have not "
              "been marked as paid yet:\n{lines}\nDetails and payment: {link}\n\nIf you've already paid — thank "
              "you, please ignore this message.\n\nBest regards,\n{biz}"),
    MultiStep("plan_offer",
              "{biz}: {first}, invoices {nums} (total {amount}) are still open; installments are possible. "
              "{plan_cta}: {short} {stop}",
              "{biz}: {first}, {count} invoices (total {amount}) are still open; installments are possible. "
              "{plan_cta}: {short} {stop}",
              "{count} invoices from {biz} are still open",
              "Hello {name},\n\n{count} invoices totaling {amount} are still open:\n{lines}\n"
              "If it's more convenient, you can split the total into several installments at no extra cost — "
              "just reply \"installments\".\n"
              "Details and payment: {link}\n\nBest regards,\n{biz}"),
    MultiStep("final",
              "{biz}: {first}, last automatic reminder for invoices {nums} (total {amount}). "
              "To pay: {short} {stop}",
              "{biz}: {first}, last automatic reminder for {count} invoices (total {amount}). "
              "To pay: {short} {stop}",
              "Last automatic reminder: {count} invoices from {biz}",
              "Hello {name},\n\nThis is the last automatic reminder about {count} invoices totaling "
              "{amount}:\n{lines}\nThe business owner will contact you personally.\nDetails and payment: {link}"
              "\n\nBest regards,\n{biz}"),
)


# ═══ מבקר 333 · הכרעת Grok 21.12: התזכורת הראשונה אחרי הבטחה שפגה ═══
# «אשלם עד חמישי», חמישי עבר בלי תשלום ⇒ התזכורת הבאה הייתה «תזכורת ידידותית» גנרית שמתעלמת מההבטחה. עכשיו — נוסח
# מנומס ולא מאשים שמזכיר את התאריך שהלקוח/ה ציינ/ה. אותו תנאי של האות לבעלים (`promise_lapsed`). רק במקום שלב
# ידידותית/פריסה; «תזכורת אוטומטית אחרונה» נשארת כפי שהיא (הודעה מהותית — בעל העסק ייצור קשר). שדה נוסף: {date}
# (יום.חודש). אין «חוב» (גם כשבא במקום שלב 2). המפתח בפועל = מפתח השלב שהנוסח בא במקומו (`lapsed_step`).
# SMS ≤2 חלקים: בלי מספר/סכום (הם במייל ובעמוד הקישור); באנגלית בלי «—» ⇒ GSM-7.
PROMISE_LAPSED = Step(
    "promise_lapsed",
    "{biz}: שלום {first}, ציינת שתוכל/י לשלם עד {date} — רק מוודאים שהכול בסדר. לתשלום: {short} {stop}",
    "חשבונית {num} מ-{biz}: רק מוודאים שהכול בסדר",
    "שלום {name},\n\nציינת שתוכל/י לשלם את חשבונית {num} על סך {amount} עד {date} — רק מוודאים שהכול בסדר.\n"
    "כאן הקישור לתשלום: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר להתעלם מהודעה זו.\n\nבברכה,\n{biz}")
PROMISE_LAPSED_MULTI = MultiStep(
    "promise_lapsed",
    "{biz}: שלום {first}, ציינת שתוכל/י לשלם עד {date} — רק מוודאים שהכול בסדר. לתשלום: {short} {stop}",
    "{biz}: שלום {first}, ציינת שתוכל/י לשלם עד {date} — רק מוודאים שהכול בסדר. לתשלום: {short} {stop}",
    "{count} חשבוניות מ-{biz}: רק מוודאים שהכול בסדר",
    "שלום {name},\n\nציינת שתוכל/י לשלם עד {date} — רק מוודאים שהכול בסדר. {count} חשבוניות על סך כולל של "
    "{amount}:\n{lines}\nכאן הקישור לפירוט ולתשלום: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר להתעלם מהודעה זו."
    "\n\nבברכה,\n{biz}")
PROMISE_LAPSED_EN = Step(
    "promise_lapsed",
    "{biz}: Hi {first}, you mentioned you could pay by {date}, just checking that all is well. "
    "To pay: {short} {stop}",
    "Invoice {num} from {biz}: just checking in",
    "Hello {name},\n\nYou mentioned you could pay invoice {num} for {amount} by {date} — just checking that all "
    "is well.\nHere is the payment link: {link}\n\nIf you've already paid — thank you, please ignore this "
    "message.\n\nBest regards,\n{biz}")
PROMISE_LAPSED_MULTI_EN = MultiStep(
    "promise_lapsed",
    "{biz}: Hi {first}, you mentioned you could pay by {date}, just checking that all is well. "
    "To pay: {short} {stop}",
    "{biz}: Hi {first}, you mentioned you could pay by {date}, just checking that all is well. "
    "To pay: {short} {stop}",
    "{count} invoices from {biz}: just checking in",
    "Hello {name},\n\nYou mentioned you could pay by {date} — just checking that all is well. {count} invoices "
    "totaling {amount}:\n{lines}\nDetails and payment: {link}\n\nIf you've already paid — thank you, please "
    "ignore this message.\n\nBest regards,\n{biz}")
# מבקר 741/743 · הכרעת Grok 22.12: מצטטים {date} **רק** כשהלקוח/ה נקב/ה בתאריך מפורש. הבטחה בלי תאריך («אשלם»,
# «I'll pay soon»), עמומה («אחרי חנוכה») או מקוצרת לתקרה ⇒ נוסח עדין בלי תאריך (לא ממציאים ולא טוענים «עבר»).
PROMISE_LAPSED_NODATE = Step(
    "promise_lapsed",
    "{biz}: שלום {first}, בהמשך להודעתך על התשלום — רק מוודאים שהכול בסדר. לתשלום: {short} {stop}",
    "חשבונית {num} מ-{biz}: רק מוודאים שהכול בסדר",
    "שלום {name},\n\nבהמשך להודעתך על התשלום של חשבונית {num} על סך {amount} — רק מוודאים שהכול בסדר.\n"
    "כאן הקישור לתשלום: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר להתעלם מהודעה זו.\n\nבברכה,\n{biz}")
PROMISE_LAPSED_NODATE_MULTI = MultiStep(
    "promise_lapsed",
    "{biz}: שלום {first}, בהמשך להודעתך על התשלום — רק מוודאים שהכול בסדר. לתשלום: {short} {stop}",
    "{biz}: שלום {first}, בהמשך להודעתך על התשלום — רק מוודאים שהכול בסדר. לתשלום: {short} {stop}",
    "{count} חשבוניות מ-{biz}: רק מוודאים שהכול בסדר",
    "שלום {name},\n\nבהמשך להודעתך על התשלום — רק מוודאים שהכול בסדר. {count} חשבוניות על סך כולל של "
    "{amount}:\n{lines}\nכאן הקישור לפירוט ולתשלום: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר להתעלם מהודעה זו."
    "\n\nבברכה,\n{biz}")
PROMISE_LAPSED_NODATE_EN = Step(
    "promise_lapsed",
    "{biz}: Hi {first}, following up on your message about the payment, just checking that all is well. "
    "To pay: {short} {stop}",
    "Invoice {num} from {biz}: just checking in",
    "Hello {name},\n\nFollowing up on your message about paying invoice {num} for {amount} — just checking that "
    "all is well.\nHere is the payment link: {link}\n\nIf you've already paid — thank you, please ignore this "
    "message.\n\nBest regards,\n{biz}")
PROMISE_LAPSED_NODATE_MULTI_EN = MultiStep(
    "promise_lapsed",
    "{biz}: Hi {first}, following up on your message about the payment, just checking that all is well. "
    "To pay: {short} {stop}",
    "{biz}: Hi {first}, following up on your message about the payment, just checking that all is well. "
    "To pay: {short} {stop}",
    "{count} invoices from {biz}: just checking in",
    "Hello {name},\n\nFollowing up on your message about the payment — just checking that all is well. {count} "
    "invoices totaling {amount}:\n{lines}\nDetails and payment: {link}\n\nIf you've already paid — thank you, "
    "please ignore this message.\n\nBest regards,\n{biz}")
PROMISE_LAPSED_STEPS = ("friendly", "plan_offer")   # לא במקום «אחרונה»


def lapsed_step(step: Step | MultiStep, *, lang: str = "he", dated: bool = True) -> Step | MultiStep:
    """נוסח «הבטחה שפגה» במקום שלב ידידותית/פריסה, עם המפתח של השלב המקורי (סולם, כללי «חוב», רישום).
    `dated=False` (מבקר 741/743) ⇒ הנוסח העדין בלי {date}."""
    from dataclasses import replace
    if step.key not in PROMISE_LAPSED_STEPS:
        return step
    multi = isinstance(step, MultiStep)
    if dated:
        base = (PROMISE_LAPSED_MULTI_EN if multi else PROMISE_LAPSED_EN) if lang == "en" else \
            (PROMISE_LAPSED_MULTI if multi else PROMISE_LAPSED)
    else:
        base = (PROMISE_LAPSED_NODATE_MULTI_EN if multi else PROMISE_LAPSED_NODATE_EN) if lang == "en" else \
            (PROMISE_LAPSED_NODATE_MULTI if multi else PROMISE_LAPSED_NODATE)
    return replace(base, key=step.key)


def fmt_promise_date(iso: str) -> str:
    """«2026-11-13» ⇒ «13.11» (כמו בצ׳יפ לבעלים)."""
    y, m, d = iso.split("-")
    return f"{int(d)}.{int(m)}"


# §3.1 סעיף 4 (team/legal.md): המילה «חוב» אסורה בשתי התזכורות הראשונות. מקור יחיד — השירות וספריית
# הנוסחים שואלים כאן (באג 15.11: השירות בדק שם שלב "second" שכבר לא קיים ⇒ «חוב» הותר בתזכורת השנייה).
DEBT_WORD_FORBIDDEN_STEPS = tuple(s.key for s in STEPS[:2])


def debt_word_allowed(step_key: str) -> bool:
    return step_key not in DEBT_WORD_FORBIDDEN_STEPS


def fmt_amount(agorot: int, currency: str = "ILS") -> str:
    sym = {"ILS": "₪", "USD": "$", "EUR": "€", "GBP": "£"}.get(currency, currency + " ")
    whole, frac = divmod(agorot, 100)
    s = f"{whole:,}" + (f".{frac:02d}" if frac else "")
    return f"{s} {sym}" if sym == "₪" else f"{sym}{s}"


def fmt_due(iso: str | None) -> str:
    """הפעלה 207: מועד לתצוגה ללקוח-של-הלקוח — «20.11.2026» במקום ISO «2026-11-20» (עמוד /p).
    התצוגה בלבד: ב-DB וב-API המועד נשאר ISO. ערך לא-ISO (או ריק) ⇒ כמו שהוא, לא נופלים."""
    if not iso:
        return ""
    try:
        from datetime import date
        d = date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso)
    return f"{d.day:02d}.{d.month:02d}.{d.year}"


SMS_TARGET = 134          # 2 חלקי UCS-2 (67×2) — יעד עלות (team/market.md)
SMS_HARD_MAX = 201        # 3 חלקים — תקרה משפטית (team/legal.md §3.1 סעיף 6)
STOP_REPLY = "להסרה השיבו הסר"      # רק כשיש מספר שמקבל תשובות (2-way)
STOP_LINK = "להפסקה: בקישור"         # שם שולח אלפאנומרי — ההפסקה בעמוד הקישור
# מנהל 792 · legal-decision-en-templates-2026-12-12 §3 (חוסמים A–C): רינדור לפי שפה. `lang="en"` ⇒ כל מה שהמנוע
# מוסיף סביב הנוסח (הוראת הסרה, ברירות מחדל לשם חסר, שורת הסרה/כפתור/פוטר במייל, כיווניות) באנגלית.
# ברירת המחדל "he" ביט-זהה. **עדיין לא מחובר לשליחה** — השירות לא מעביר lang.
LANGS = ("he", "en")
STOP_REPLY_EN = "Reply STOP to opt out"       # 2-way
STOP_LINK_EN = "To opt out: use the link"     # שם שולח אלפאנומרי
NAME_DEFAULT_EN = "Dear customer"
# מנהל 767 · מבקר 508 MMMMMMMMMM: ltd/inc/llc רק כמילה עצמאית — לא בתוך Vincent / Prince / Lincoln.
_ORG = re.compile(r"בע[\"״]?מ|חברת|עמותת|מרפאת|משרד|סטודיו|קבוצת|(?<![^\W\d_])(?:ltd|inc|llc)(?![^\W\d_])", re.I)
# גבי מכירות, ערכת בטא (קליניקה): «הורי איתי» ⇒ «שלום הורי,» — מילת קשר במקום שם. תיאור קבוצה בתחילת
# השם נשמר בשלמותו (כמו ארגון), אם אינו ארוך מ-FIRST_MAX+12 (אחרת SMS עובר ל-3 חלקים) ⇒ «שלום,».
_GROUP = re.compile(r"^(הורי|הוריו|הוריה|משפחת|אמא|אבא)(\s+של)?\s+\S")


_TITLES = frozenset({"מר", "מרת", "גב'", "גב׳", "גברת", 'ד"ר', "ד״ר", "דר'", "דר׳", "הרב", "הרבנית",
                     'עו"ד', "עו״ד", 'רו"ח', "רו״ח", "פרופ'", "פרופ׳", "פרופסור",
                     "mr", "mr.", "mrs", "mrs.", "ms", "ms.", "dr", "dr.", "prof", "prof."})
FIRST_MAX = 20   # שם פרטי ארוך מזה ⇒ «שלום,» (אחרת SMS עובר ל-3 חלקים — הפעלה 115)


def first_name(name: str) -> str:
    """שם פרטי לפנייה (legal §3.1). שם של ארגון ⇒ השם המלא. ריק ⇒ ''.
    הפעלה 115: תואר מוביל ("מר דוד כהן") ⇒ «שלום דוד» ולא «שלום מר»; תואר + שם יחיד ⇒ שניהם
    ("מר כהן"); פיסוק נגרר ("Cohen,") מוסר; שם פרטי ארוך מ-FIRST_MAX ⇒ ''."""
    n = (name or "").strip()
    if not n:
        return ""
    if _ORG.search(n):
        return n
    if _GROUP.match(n):
        return n if len(n) <= FIRST_MAX + 12 else ""
    parts = n.split()
    if parts[0].lower() in _TITLES and len(parts) >= 2:
        first = parts[1] if len(parts) >= 3 else f"{parts[0]} {parts[1]}"
    else:
        first = parts[0]
    first = first.strip(",;:.-")
    if first.lower() in _TITLES or len(first) > FIRST_MAX:
        return ""
    return first


def shown_doc_number(num: object) -> str:
    """מספר המסמך בדיוק כפי שהוא מופיע בהודעה ללקוח (מנהל 565 · AAAA: פטור הצעקה במסנן חל רק על המחרוזת הזו)."""
    return sanitize_field(customer_doc_number(num), 30)


def fields(*, biz: str, name: str, num: str, amount_agorot: int, currency: str,
           link: str, unsub: str, short: str = "", two_way: bool = False,
           lang: str = "he") -> dict[str, str]:
    if lang not in LANGS:
        raise ValueError(f"lang לא נתמך: {lang!r}")
    if lang == "en":
        name = clean_client_name(name)
        return {"biz": sanitize_field(biz), "name": name or NAME_DEFAULT_EN,
                "first": first_name(name),      # ריק ⇒ render_sms משמיט את הפנייה («Hi,»)
                "num": shown_doc_number(num), "amount": fmt_amount(amount_agorot, currency),
                "link": link, "unsub": unsub, "short": short or link,
                "stop": STOP_REPLY_EN if two_way else STOP_LINK_EN,
                "ask": " Questions? Reply." if two_way else "",
                "plan_cta": "Installments/payment", "lang": "en"}
    # שם/מספר מגיעים מחשבונית ירוקה = קלט חיצוני. CR/LF ב-Subject היה מפיל את בניית
    # המייל (ValueError) ⇒ plan() כולו; RLO/שורות חדשות מאפשרים להסוות קישור ב-SMS.
    name = clean_client_name(name)
    return {"biz": sanitize_field(biz), "name": name or "לקוח/ה יקר/ה",
            "first": first_name(name) or "שלום",
            "num": shown_doc_number(num), "amount": fmt_amount(amount_agorot, currency),
            "link": link, "unsub": unsub, "short": short or link,
            "stop": STOP_REPLY if two_way else STOP_LINK,
            "ask": " שאלות? השיבו." if two_way else "",
            "plan_cta": "פריסה/תשלום"}   # העמוד מאפשר גם פריסה (גם בלי 2-way)


def fields_multi(*, biz: str, name: str, invoices: list[tuple[str, int]], currency: str,
                 link: str, unsub: str, short: str = "", two_way: bool = False,
                 lang: str = "he") -> dict[str, str]:
    """invoices = [(מספר, סכום באגורות)] לפי מועד. {amount} = הסה״כ (מטבע אחד בלבד)."""
    nums = [shown_doc_number(n) for n, _ in invoices]
    joined = ", ".join(n for n in nums if n)    # הפעלה 116: מספר ריק לא משאיר ", ," ברשימה
    total = sum(a for _, a in invoices)
    f = fields(biz=biz, name=name, num=joined, amount_agorot=total, currency=currency,
               link=link, unsub=unsub, short=short, two_way=two_way, lang=lang)
    f["count"] = str(len(invoices))
    f["nums"] = f["num"] = joined
    word, missing = ("Invoice", "(no number)") if lang == "en" else ("חשבונית", "(ללא מספר)")
    f["lines"] = "\n".join(f"• {word} {n or missing} — {fmt_amount(a, currency)}"
                           for n, (_, a) in zip(nums, invoices, strict=True))
    f["incomplete"] = "1" if any(not n for n in nums) else ""
    return f


_EMPTY_NUM_GAP = re.compile(r"(חשבוניו?ת|[Ii]nvoices?) {2,}")


def _tidy(s: str) -> str:
    """הפעלה 116: מספר חשבונית ריק ⇒ «חשבונית  ע"ס» (רווח כפול) ⇒ «חשבונית ע"ס»."""
    return _EMPTY_NUM_GAP.sub(r"\1 ", s)


def _sms_en(tmpl: str, f: dict[str, str]) -> str:
    """אנגלית: שם חסר ⇒ «Hi,» / בלי פנייה — משמיטים מהנוסח עצמו (לא מהפלט: שם עסק לא יכול להשפיע)."""
    if not f["first"]:
        tmpl = tmpl.replace("Hi {first},", "Hi,").replace("{first}, ", "")
    return _tidy(tmpl.format(**f))


def render_sms(step: Step | MultiStep, f: dict[str, str]) -> str:
    if f.get("lang") == "en":
        out = _sms_en(step.sms, f)
        if isinstance(step, MultiStep) and (len(out) > SMS_TARGET or f.get("incomplete")):
            out = _sms_en(step.sms_count, f)
        return out
    out = _tidy(step.sms.format(**f))
    # critic סבב 46: חשבונית בלי מספר ⇒ הרשימה לא שלמה ⇒ «חשבוניות 1002 (סה"כ X)» ייחס את כל הסכום ל-1002
    if isinstance(step, MultiStep) and (len(out) > SMS_TARGET or f.get("incomplete")):
        out = _tidy(step.sms_count.format(**f))   # רשימה ארוכה ⇒ כמה + סה״כ; הפירוט בעמוד הקישור
    # "שלום שלום," כשאין שם — מנקים
    return out.replace("שלום שלום,", "שלום,").replace(": שלום, ", ": שלום, ")


def _render_email_en(step: Step | MultiStep, f: dict[str, str]) -> tuple[str, str, str]:
    """חוסם B: שורת הסרה, כפתור ופוטר באנגלית, dir=ltr. שם חסר ⇒ «Dear customer,» (לא «Hello Dear customer,»)."""
    body = _tidy(step.email.format(**f))
    if f["name"] == NAME_DEFAULT_EN:
        body = body.replace(f"Hello {NAME_DEFAULT_EN},", f"{NAME_DEFAULT_EN},", 1)
    text = body + f"\n\nTo unsubscribe from reminders: {f['unsub']}"
    esc = {k: escape(v) for k, v in f.items()}
    body_html = "<br>".join(escape(line) for line in body.split("\n"))
    body_html = body_html.replace(escape(f["link"]), f'<a href="{esc["link"]}">{esc["link"]}</a>')
    html = (f'<div dir="ltr" lang="en" style="font-family:Arial,sans-serif;font-size:15px;'
            f'line-height:1.6;color:#1f2937">{body_html}'
            f'<p style="margin-top:24px"><a href="{esc["link"]}" style="background:#0f766e;'
            f'color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none">Pay</a></p>'
            f'<p style="font-size:12px;color:#6b7280">Automated message on behalf of <bdi>{esc["biz"]}</bdi>. '
            f'<a href="{esc["unsub"]}">Unsubscribe from reminders</a></p></div>')
    return _tidy(step.subject.format(**f)), text, html


def render_email(step: Step | MultiStep, f: dict[str, str]) -> tuple[str, str, str]:
    if f.get("lang") == "en":
        return _render_email_en(step, f)
    text = _tidy(step.email.format(**f)) + f"\n\nלהסרה מתזכורות: {f['unsub']}"
    esc = {k: escape(v) for k, v in f.items()}
    body_html = "<br>".join(escape(line) for line in _tidy(step.email.format(**f)).split("\n"))
    body_html = body_html.replace(escape(f["link"]),
                                  f'<a href="{esc["link"]}">{esc["link"]}</a>')
    html = (f'<div dir="rtl" style="font-family:Arial,sans-serif;font-size:15px;'
            f'line-height:1.6;color:#1f2937">{body_html}'
            f'<p style="margin-top:24px"><a href="{esc["link"]}" style="background:#0f766e;'
            f'color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none">לתשלום</a></p>'
            f'<p style="font-size:12px;color:#6b7280">הודעה אוטומטית מטעם {esc["biz"]}. '
            f'<a href="{esc["unsub"]}">להסרה מתזכורות</a></p></div>')
    return _tidy(step.subject.format(**f)), text, html


def template_version() -> str:
    """ר-12: טביעת הנוסחים (12 תווי sha256). כל שינוי בנוסח ⇒ גרסה חדשה ⇒ אישורים קודמים בטלים."""
    import hashlib
    import json

    # §6 צ'קליסט legal: גם הסטים האנגליים — שינוי נוסח אנגלי ⇒ גרסה חדשה ⇒ אישורים קודמים בטלים.
    src = json.dumps([s.__dict__ for s in (*STEPS, *STEPS_MULTI, *STEPS_EN, *STEPS_MULTI_EN)],
                     ensure_ascii=False, sort_keys=True)
    # מבקר 333: גם נוסח «הבטחה שפגה» (שני השפות, יחידה+מאוחדת) — שינוי בו ⇒ גרסה חדשה (ר-12)
    src += json.dumps([s.__dict__ for s in (PROMISE_LAPSED, PROMISE_LAPSED_MULTI, PROMISE_LAPSED_EN,
                                            PROMISE_LAPSED_MULTI_EN, PROMISE_LAPSED_NODATE,
                                            PROMISE_LAPSED_NODATE_MULTI, PROMISE_LAPSED_NODATE_EN,
                                            PROMISE_LAPSED_NODATE_MULTI_EN)], ensure_ascii=False, sort_keys=True)
    # חוסם משפט D (Grok 15.12): גם מה שהמנוע מוסיף סביב הנוסח — הוראת הסרה, ברירת מחדל לשם חסר, שורת הסרה,
    # כפתור ופוטר במייל, בעברית ובאנגלית — חלק מהנוסח שאושר. רינדור-דוגמה דטרמיניסטי של כל שלב בשתי השפות
    # ובשני סוגי השולח ⇒ שינוי באחת המחרוזות האלה ⇒ גרסה חדשה ⇒ אישורים קודמים בטלים (ר-12).
    src += json.dumps(_render_fingerprint_samples(), ensure_ascii=False)
    return hashlib.sha256(src.encode()).hexdigest()[:12]


def _render_fingerprint_samples() -> list:
    out = []
    for lang, single, multi in (("he", STEPS, STEPS_MULTI), ("en", STEPS_EN, STEPS_MULTI_EN)):
        for two_way in (False, True):
            for name in ("Dana Cohen", ""):
                base = {"biz": "BIZ", "name": name, "currency": "ILS", "link": "https://pay.example/p",
                        "unsub": "https://pay.example/u", "two_way": two_way, "lang": lang}
                f1 = fields(num="1001", amount_agorot=123456, **base)
                fm = fields_multi(invoices=[("1001", 100000), ("1002", 23456)], **base)
                out += [[lang, two_way, name, st.key, render_sms(st, f1), *render_email(st, f1)] for st in single]
                out += [[lang, two_way, name, st.key, render_sms(st, fm), *render_email(st, fm)] for st in multi]
                f1d, fmd = {**f1, "date": "13.11"}, {**fm, "date": "13.11"}
                out += [[lang, two_way, name, "lapsed", render_sms(lapsed_step(single[0], lang=lang), f1d),
                         *render_email(lapsed_step(single[0], lang=lang), f1d),
                         render_sms(lapsed_step(multi[0], lang=lang), fmd)]]
                out += [[lang, two_way, name, "lapsed_nodate", render_sms(lapsed_step(single[0], lang=lang,
                                                                                     dated=False), f1d),
                         *render_email(lapsed_step(single[0], lang=lang, dated=False), f1d),
                         render_sms(lapsed_step(multi[0], lang=lang, dated=False), fmd)]]
    return out
