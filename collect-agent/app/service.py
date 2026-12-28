"""תזמור: סנכרון ⇒ תכנון תור ⇒ אישור בעלים ⇒ שליחה (dry-run, SMS+מייל) ⇒ מענה לתשובות."""
from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import re
import secrets
import sqlite3
import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from typing import Any

from . import compliance, jsonsafe, orbit_entitlement, paylinks, plans, restore_guard, templates
from .channels import (
    SMS_BACKUP_LABEL,
    SMS_PRIMARY_LABEL,
    DryRunSender,
    Message,
    build_adapters,
    clean_email,
    internal_error,
    is_il_mobile,
    message_from_json,
    message_to_json,
    normalize_il_phone,
    owner_safe,
    valid_email,
)
from .config import SafetyError, Settings
from .db import DB, token_hash
from .greeninvoice import AS_OF, GreenInvoiceClient, Invoice, issued_in_far_future
from .inbox import source_wording
from .integrations.base import MALFORMED_RUN, IntegrationError
from .integrations.sources import (
    SOURCE_SYSTEMS,
    CreditAmbiguous,
    InvoiceSource,
    provider_of,
    source_provider,
)
from .policy import (
    APPROVAL_VALID_DAYS,
    HOLD_HE,
    LANDING_HOLDS,
    MAX_REMINDERS_PER_INVOICE,
    NEGLIGIBLE_BALANCE_AGOROT,
    OWNER_HOLDS,
    RETENTION_DAYS,
    SEND_CUT_CHECK_HE,
    SEND_CUT_REFUSED_HE,
    SEND_CUT_SHORT_HE,
    SEND_CUT_SHORT_REFUSED_HE,
    SOFT_NO_CONTACT,
    TZ,
    Policy,
    amount_outlier,
    customer_blocked,
    gap_ok,
    invoice_too_old,
    negligible_balance,
)
from .security import clean_client_name, customer_doc_number
from .sms_push import inforu_dlr_url

# ימים אחרי מועד-התשלום לכל שלב
# הכרעת ראש צוות 8.12: שמות ספקי ה-SMS רק כאן (יומן השרת). audit גלוי לבעל העסק (מסך «יומן פעולות»).
log_sms = logging.getLogger("gabi.sms")
STEP_OFFSETS_DAYS = (1, 7, 14)   # 3 תזכורות לכל היותר (הכרעת מאיר) ⇒ עצירה + התראה לבעל העסק
ACTIVE = ("pending_approval", "approved")
ORBIT_FIRST_LINK = "orbit_first_linked_at"   # critic סבב 68: סימון «היה מקושר לאורביט» (לא ניתן לעריכה ב-API)
AWAITING_OWNER = "awaiting_owner"   # critic סבב 64: הודעת הלקוח ממתינה לבעל העסק ⇒ אין תזכורת עד שיטפל
# סט #26 q26-10 (הכרעת המקשר 25.11): לקוח **אחר** על אותו טלפון/מייל מוחזק (critic 65), אבל הוא לא כתב — היה מוצג
# «הלקוח כתב לכם». סיבה נפרדת, דינמית (לא paused_reason; משתחררת לבד כשבעל העסק מטפל), עם שם הכותב/ת ב-hold_with.
SHARED_CONTACT_HOLD = "shared_contact_hold"
# מבקר 263🟡: הסרה שעברה בירושה (219א/239) הוצגה בטבלת החובות «הלקוח ביקש הסרה» — סותר את כרטיס inherited_optout.
# סיבה נפרדת לתצוגה; ההתנהגות זהה (opted_out=1 ⇒ אין שליחה).
INHERITED_OPTOUT = "inherited_optout"
AMOUNT_CHECK = "amount_check"   # הפעלה 123: סכום חריג ⇒ אישור מפורש (לא חסימה קשה)
HARD_BLOCKS = {"no_contact", "no_payment_link", "compliance", "no_reply_to", "business_name_ack",
               "business_name_invalid", "sms_sender_unverified"}
# R5/H3 (הכרעת Grok 25.12): שם השולח ב-SMS לא אומת אצל ספק ה-SMS ⇒ שום SMS לא יוצא. יש מייל תקין ⇒ התזכורת
# נבנית למייל (SENDER_FALLBACK — רך, מאשרים כרגיל); אין ⇒ ממתינה (SENDER_UNVERIFIED — קשה) + כרטיס אחד לבעלים.
# השם אומת ⇒ ההמתנות מבוטלות והתכנון בונה אותן מחדש עם SMS (כמו NAME_BLOCK). בכרטיס אין שם ספק (הכרעה 8.12).
SENDER_UNVERIFIED = "sms_sender_unverified"
SENDER_FALLBACK = "sms_sender_unverified_email"
SENDER_CARD = "sms_sender_unverified"
SENDER_REJECTED_KEY = "sms_sender_rejected"   # business_settings: {name, at} — הספק דחה את השם הזה ⇒ failed
SENDER_UNVERIFIED_HE = ("שם השולח ב-SMS עוד לא אומת (או שנדחה) אצל ספק ה-SMS, ואין ללקוח מייל תקין — התזכורת ממתינה. "
                        "הוסיפו ללקוח מייל, או המתינו לאימות השם; אחרי האימות התזכורת תיבנה מחדש עם SMS")
# מנהל 565 (הכרעת Grok על XXX): שם העסק סומן כפרסומי ועוד לא אושר במפורש ⇒ הטיוטה ממתינה לאישור השם (לא שולחת,
# לא נעלמת). משתחרר ברגע שבעל העסק מאשר את השם פעם אחת בהגדרות (או מחליף לשם שלא מסומן).
BIZ_NAME_ACK = "business_name_ack"
# מנהל 734: שם העסק הנוכחי לא עובר את בדיקות ההגדרות של היום ⇒ חסימה קשה, עם סיבה משלה (לא «compliance»):
# כך התזכורות האלה — ורק הן — נבנות מחדש ברגע שהשם מתוקן (`_release_name_blocks`).
NAME_BLOCK = "business_name_invalid"
NAME_BLOCK_HE = ("שם העסק לא עובר את בדיקות ההגדרות (למשל כתובת אתר בתוך השם) — תקנו אותו בהגדרות, "
                 "והתזכורת תיבנה מחדש בתכנון הבא")
# מנהל 735 («הבא» 1א של 734): כרטיס אחד + מייל אחד לבעל העסק כשהשם שלו נחסם — בלי זה עסק שלא נכנס לא ידע
# שכל ההודעות ללקוחות נעצרו. בלי השם עצמו בנוסח (הוא הפסול: קישור / תווים בלתי-נראים / כותרת מייל).
NAME_BLOCK_CARD = "business_name_blocked"
NAME_BLOCK_EMAIL_MAX_TRIES = 7   # מנהל 736: ניסיון ראשון + עד 6 חוזרים (אחד ביום), ואז עוצרים
NAME_BLOCK_CARD_HE = ("שם העסק שמוגדר אצלכם לא עובר את בדיקות ההגדרות של היום (למשל כתובת אתר בתוך השם), ולכן גבי "
                      "לא שולחת עכשיו שום הודעה ללקוחות: תזכורות, תשובות והצעות פריסה ממתינות. היכנסו להגדרות, "
                      "תקנו את שם העסק ושמרו — התזכורות ייבנו מחדש עם השם המתוקן והכרטיס הזה ייסגר לבד.")
# מנהל 609: אישור תזכורת שה-payload שלה פגום — זהה ל-REMINDER_CORRUPT ב-web/src/api.ts וב-app/ui.html
REMINDER_CORRUPT_HE = "נתוני התזכורת פגומים — היא בוטלה ולא תישלח. התכנון הבא ייצור תזכורת חדשה"

# מנהל 322 (פתוח-לביקורת ממבקר 170): כשל רענון בגלל גבול 10,000 קבלות/זיכויים מאז תאריך החשבונית ⇒
# סיבה נפרדת, כי היא לא חולפת מעצמה בריצה הבאה כמו תקלת רשת. ההתנהגות זהה ל-refresh_failed:
# התזכורת נשארת מאושרת, לא נשלחת, ומנסים שוב בכל ריצה.
REFRESH_PAGE_CAP = "refresh_page_cap"


# מנהל 323: אחרי כמה שעות של כשל רענון רצוף בעל העסק מקבל התראה (לא רק תווית בטבלה)
REFRESH_STUCK_HOURS = 48
REFRESH_STUCK_SHOW = 5


OPTOUT_LEDGER_FAILED_TEXT = ("בקשת הסרה נקלטה וחסומה במערכת, אבל לא נרשמה ביומן ההסרות שמחוץ למסד הנתונים "
                             "(בעיית כתיבה בשרת). אם תשחזרו בעתיד גיבוי, ההסרה הזו עלולה לא לחזור — ולקוח שביקש "
                             "הסרה יקבל שוב תזכורת. פנו לתמיכה הטכנית לתיקון הרשאות היומן (OPTOUT_LEDGER).")


def _owner_hold_tail(hold: str) -> str:
    """מנהל 628 (מבקר 408 · BBBBBB): לקוח מסומן ר-6 — הכרטיס לא מציע הסדר חדש ולא מבטיח תזכורות."""
    label = HOLD_HE[hold] if hold in HOLD_HE else hold
    return (f"הלקוח מסומן ({label}), ולכן לא נשלחות אליו תזכורות או הצעת הסדר — "
            "«חידוש» בכרטיס הלקוח רק אם הסימון שגוי.")


# גבי מנוע (מנהל 686 · הכרעת Grok 9.12 — בעלות מנוע): «ללקוח יש השהיה נוספת (למשל «שילמתי» או מחלוקת)» כשההשהיה
# האמיתית היא, למשל, «שילמתי» שנכתב **לפני** ההסדר — בעל העסק לא ידע מה לבדוק. עכשיו הכרטיס אומר את הסיבה והתאריך.
# לא משחררים את ההשהיה (אירוע מגן לפני ההסדר עדיין דורש בדיקה — fuzz ב׳ זרע 5170): רק מנסחים לפי הסיבה.
PAUSE_CAUSE_HE = {"paid_claim": "הלקוח כתב/ה ששילם/ה («שילמתי»)", "dispute": "מחלוקת על החוב",
                  "legal": "פנייה משפטית / עו״ד", "minor": "ייתכן שעונה קטין/ה", "distress": "מצוקה",
                  "deceased": "דיווח על פטירה", "insolvency": "הליך חדלות פירעון", "sensitive": "נושא רגיש",
                  "opt_out": "בקשת הסרה", "wrong_person": "«מספר שגוי»", "credit_review": "קבלה / זיכוי לבדיקה"}


def _pause_extra(cause: str | None) -> str:
    return f"ללקוח יש השהיה נוספת: {cause}" if cause else "ללקוח יש השהיה נוספת (למשל «שילמתי» או מחלוקת)"


def plan_missed_text(name: str | None, n: int, of: int, amount_agorot: int, due: str, open_agorot: int,
                     still_paused: bool = False, currency: str = "ILS", partial_agorot: int = 0,
                     owner_hold: str | None = None, exhausted: bool = False, pause_cause: str | None = None) -> str:
    """מנהל 332: כרטיס לבעל העסק כשתשלום בהסדר לא התקבל. בלי פרטי קשר — רק שם, כמו שאר הכרטיסים.
    fuzz ב׳ (20.11): still_paused ⇒ ללקוח השהיה אחרת («שילמתי»/מחלוקת/רגיש…) — לא מבטיחים שהתזכורות חוזרות.
    מנהל 628: owner_hold (ר-6) ⇒ אומרים את הסימון ולא מציעים הסדר חדש.
    מנהל 687 (מבקר 442 · XXXXXXX): exhausted ⇒ כל התזכורות על החוב כבר נשלחו — התכנון לא ייצור עוד אחת, אז לא
    מבטיחים «חוזרות לאישורכם» (וגם לא «עד שתחדשו» — חידוש לא יחזיר אותן)."""
    who = name or "לקוח"
    _extra = _pause_extra(pause_cause)
    spent = f"{MAX_REMINDERS_PER_INVOICE} התזכורות על החוב הזה כבר נשלחו"
    tail = ("ההסדר סומן «הוחמץ». " + _owner_hold_tail(owner_hold) if owner_hold else
            f"ההסדר סומן «הוחמץ». {_extra}, וגם {spent} — גבי לא ישלח "
            "תזכורות נוספות גם אחרי חידוש. בדקו את ההשהיה; אפשר להציע הסדר חדש או לפנות ללקוח ישירות."
            if still_paused and exhausted else
            f"ההסדר סומן «הוחמץ». {_extra}, ולכן התזכורות לא חוזרות עד "
            "שתבדקו ותחדשו אותן — אפשר גם להציע הסדר חדש." if still_paused else
            f"ההסדר סומן «הוחמץ». {spent}, ולכן גבי לא ישלח תזכורות נוספות — אפשר להציע הסדר חדש או לפנות "
            "ללקוח ישירות." if exhausted else
            "ההסדר סומן «הוחמץ» והתזכורות הרגילות חוזרות לאישורכם — אפשר גם להציע הסדר חדש.")
    # מבקר 203ב: הגיע חלק מהתשלום ⇒ אומרים כמה (בעל העסק שמתקשר צריך לדעת שהגיעו 200 ₪ מתוך 400)
    got = (f"התקבלו רק {templates.fmt_amount(partial_agorot, currency)} מתוכו" if 0 < partial_agorot < amount_agorot
           else "לא התקבל")
    return (f"הסדר התשלומים של {who} לא נשמר: תשלום {n} מתוך {of} ({templates.fmt_amount(amount_agorot, currency)}, "
            f"מועד {due}) {got}. היתרה הפתוחה: {templates.fmt_amount(open_agorot, currency)}. " + tail)


def plan_corrupt_text(name: str | None, status: str, still_paused: bool = False,
                      owner_hold: str | None = None, exhausted: bool = False, pause_cause: str | None = None) -> str:
    """מנהל 610 (מבקר 395 IIIII): כרטיס לבעל העסק כשנתוני הסדר נפגמו. בלי פרטי קשר — רק שם.
    מנהל 691 («הבא» 6 של 687–690): exhausted ⇒ כל התזכורות על החוב כבר נשלחו — התכנון לא ייצור עוד אחת, אז לא
    מבטיחים «חוזרות לאישורכם» / «עד שתחדשו» (אותו דפוס כמו `plan_missed_text`, 687)."""
    who = name or "לקוח"
    _extra = _pause_extra(pause_cause)
    what = "הסדר התשלומים" if status == "approved" else "הצעת הסדר התשלומים"
    if owner_hold:   # מנהל 628: ר-6 ⇒ בלי «אפשר להציע הסדר חדש»
        return (f"נתוני {what} של {who} נפגמו ואי אפשר לעקוב אחריו. ההסדר בוטל. " + _owner_hold_tail(owner_hold) +
                " אם זה חוזר — פנו לתמיכה.")
    if exhausted:
        spent = f"{MAX_REMINDERS_PER_INVOICE} התזכורות על החוב הזה כבר נשלחו"
        tail = (f"{_extra}, וגם {spent} — גבי לא ישלח תזכורות נוספות גם "
                "אחרי חידוש. בדקו את ההשהיה;" if still_paused else
                f"{spent}, ולכן גבי לא ישלח תזכורות נוספות — החוב נשאר פתוח בלי מעקב אוטומטי.")
        return (f"נתוני {what} של {who} נפגמו ואי אפשר לעקוב אחריו. ההסדר בוטל. " + tail +
                " אפשר להציע הסדר חדש או לפנות ללקוח ישירות; אם זה חוזר — פנו לתמיכה.")
    tail = (f"{_extra}, ולכן התזכורות לא חוזרות עד שתבדקו ותחדשו אותן."
            if still_paused else "התזכורות הרגילות על החשבוניות שלו חוזרות לאישורכם.")
    return (f"נתוני {what} של {who} נפגמו ואי אפשר לעקוב אחריו. ההסדר בוטל כדי שהחוב לא ייתקע בלי מעקב, ו" + tail +
            " אפשר להציע הסדר חדש; אם זה חוזר — פנו לתמיכה.")


def plan_expired_text(name: str | None, paused: bool = True) -> str:
    """מנהל 613: בקשת פריסה של לקוח שלא אושרה עד המועד הראשון שבהצעה. בלי פרטי קשר — רק שם."""
    who = name or "לקוח"
    tail = ("התזכורות אליו מושהות מאז הבקשה ולא יחזרו מעצמן — הציעו הסדר חדש ב«הסדרי תשלומים», "
            "או חדשו את התזכורות בכרטיס הלקוח." if paused else
            "אם עדיין מתאים — הציעו הסדר חדש ב«הסדרי תשלומים».")
    return f"{who} ביקש/ה פריסה לתשלומים, וההצעה לא אושרה עד המועד הראשון שבה — היא בוטלה ולא תישלח. " + tail


def plan_raised_text(name: str | None, number: str, old_agorot: int, new_agorot: int, currency: str = "ILS",
                     csv: bool = False) -> str:
    """מבקר 203: סכום חשבונית עלה בזמן הסדר פעיל. ההסדר ממשיך על מה שאושר; התוספת לא כלולה בו.
    מבקר 225א: ב-CSV עלייה כזו היא לרוב קובץ ישן — ה«תוספת» היא תשלום שכבר שולם; לא ממליצים «לתאם» בעיוור."""
    who = name or "לקוח"
    head = (f"הסכום של חשבונית {number} ({who}) עלה מ-{templates.fmt_amount(old_agorot, currency)} ל-"
            f"{templates.fmt_amount(new_agorot, currency)} בזמן שהסדר התשלומים שלו פעיל. ההסדר ממשיך על הסכום שאושר, "
            f"והתוספת ({templates.fmt_amount(new_agorot - old_agorot, currency)}) לא כלולה בו")
    tail = "כשכל תשלומי ההסדר יתקבלו, התזכורות על היתרה יחזרו לאישורכם."
    if csv:
        return (head + ". ייתכן שהועלה בטעות קובץ ישן, והתוספת היא תשלום שהלקוח כבר שילם — אם כן, העלו את הקובץ "
                "העדכני ואל תדרשו אותה שוב. אם החוב באמת גדל — כדאי לתאם עם הלקוח. " + tail)
    return head + " — כדאי לתאם עם הלקוח. " + tail


def plan_dropped_text(name: str | None, number: str, old_agorot: int, new_agorot: int, paid_agorot: int,
                      left_installments_agorot: int, currency: str = "ILS") -> str:
    """מנהל 537 (מבקר 342 EEE): יתרת חשבונית ירדה בזמן הסדר פעיל בסכום שלא תואם את לוח התשלומים. גבי לא יכולה
    לדעת אם זה תשלום (חלקי/עודף) או זיכוי/הנחה במקור — ההסדר סופר את הירידה כתשלום; ההכרעה של בעל העסק."""
    who = name or "לקוח"
    f = lambda a: templates.fmt_amount(a, currency)   # noqa: E731
    return (f"היתרה של חשבונית {number} ({who}) ירדה מ-{f(old_agorot)} ל-{f(new_agorot)} בזמן שהסדר התשלומים שלו פעיל, "
            f"בסכום שלא תואם את תשלומי ההסדר. ההסדר סופר את הירידה כתשלום (נספר עד עכשיו: {f(paid_agorot)}). "
            f"אם הלקוח שילם — אין צורך בפעולה. אם זה זיכוי או הנחה במקור — הלקוח לא שילם את זה, ותשלומי ההסדר "
            f"שנותרו ({f(left_installments_agorot)}) כבר לא תואמים את היתרה; כדאי לעדכן את ההסדר מול הלקוח.")


def csv_balance_rose_text(number: str, old_agorot: int, new_agorot: int, currency: str = "ILS") -> str:
    """מבקר 225ב: יתרה של חשבונית CSV פתוחה עלתה בין קבצים — לרוב קובץ ישן שהועלה בטעות."""
    return (f"היתרה של חשבונית {number} עלתה מ-{templates.fmt_amount(old_agorot, currency)} ל-"
            f"{templates.fmt_amount(new_agorot, currency)} לפי הקובץ שהועלה עכשיו. אם הועלה בטעות קובץ ישן — "
            "העלו את הקובץ העדכני, כדי לא לדרוש מהלקוח תשלום שכבר שילם. אם החוב באמת גדל — אפשר להמשיך. "
            "בדקו לפני שאתם מאשרים תזכורת עליה.")


def currency_changed_text(number: str, old_agorot: int, old_cur: str, new_agorot: int, new_cur: str,
                          plan: bool = False) -> str:
    """מבקר 244🟠: מטבע החשבונית השתנה במקור — סכומים במטבעות שונים לא מושווים, וההחלטה של בעל העסק."""
    tail = (" ההסדר על החשבונית היה במטבע הקודם ולכן הוחלף — אם צריך, הציעו הסדר חדש." if plan else "")
    return (f"המטבע של חשבונית {number} השתנה: {templates.fmt_amount(old_agorot, old_cur)} ⇒ "
            f"{templates.fmt_amount(new_agorot, new_cur)}. לא נשלחות תזכורות ללקוח עד שתבדקו — אם זו טעות "
            f"בקובץ/במערכת החשבוניות תקנו שם, ואם השינוי נכון חדשו את הלקוח.{tail}")


def plan_outside_text(name: str | None, number: str, amount_agorot: int, due: str | None,
                      currency: str = "ILS") -> str:
    """מבקר 204ב: חשבונית שאינה בהסדר הגיעה למועד בזמן שהסדר פעיל — ההסדר חוסם תזכורות ללקוח כולו."""
    who = name or "לקוח"
    d = date.fromisoformat(due[:10]) if due else None
    when = f" (מועד {d.day}.{d.month}.{d.year})" if d else ""
    return (f"חשבונית {number} ({who}) על {templates.fmt_amount(amount_agorot, currency)}{when} אינה כלולה בהסדר "
            "התשלומים הפעיל של הלקוח, ובזמן ההסדר לא יוצאות אליו תזכורות — גם לא עליה. כדאי להחליט: לפנות ללקוח "
            "בעצמכם או לצרף אותה להסדר חדש. אחרת, התזכורות עליה יחזרו לאישורכם כשההסדר יסתיים.")


def refresh_stuck_text(items: list[tuple[str, str, str]]) -> str:
    """(שם לקוח, מספר חשבונית, סיבה) ⇒ גוף ההתראה. טהור — נבדק ביחידה. עד 5 שמות, והשאר «ועוד N»."""
    n = len(items)
    names = "; ".join(f"{name} (חשבונית {num})" for name, num, _ in items[:REFRESH_STUCK_SHOW])
    more = f" ועוד {n - REFRESH_STUCK_SHOW}" if n > REFRESH_STUCK_SHOW else ""
    head = ("תזכורת מאושרת אחת לא יוצאת" if n == 1 else f"{n} תזכורות מאושרות לא יוצאות") + \
        f" כבר יותר מ-{REFRESH_STUCK_HOURS} שעות: {names}{more}."
    parts = [head]
    if any(w != REFRESH_PAGE_CAP for _, _, w in items):
        parts.append("לא הצלחנו לוודא את הסכום מול מערכת החשבוניות — ננסה שוב אוטומטית, אבל כדאי לבדוק "
                     "שהחיבור למערכת החשבוניות תקין (הגדרות).")
    if any(w == REFRESH_PAGE_CAP for _, _, w in items):
        parts.append("אצל חלק מהלקוחות יש יותר מ-10,000 קבלות/זיכויים מאז תאריך החשבונית, ואי אפשר לוודא "
                     "שלא שולמה — לבדוק ידנית ולפנות ללקוח בעצמכם אם צריך.")
    parts.append("עד שהבדיקה תצליח לא נשלחת להם תזכורת.")
    return " ".join(parts)


def is_page_cap(e: BaseException) -> bool:
    """מנהל 431: הסריקה הגיעה לתקרת העמודים. GI זורק PageCapError; iCount/EZcount זורקים ProviderError שהטקסט
    שלו מתחיל בשם הספק («icount: page_cap: …») — קודם `startswith("page_cap:")` לא זיהה אותם."""
    from .greeninvoice import PageCapError
    return isinstance(e, PageCapError) or re.match(r"^(?:[\w-]+: )?page_cap:", str(e)) is not None


# מנהל 431 (430 «הבא 4»): הסנכרון נכשל על תקרת העמודים ⇒ טקסט ברור לבעל העסק במקום «page_cap: more than…»
SYNC_PAGE_CAP_MSG = ("במערכת החשבוניות יש יותר מ-10,000 חשבוניות פתוחות — יותר ממה שגבי קורא בסנכרון אחד. "
                     "כדי לא לסמן בטעות חוב פתוח כשולם, הסנכרון נעצר בלי לסגור אף חשבונית ובלי לקלוט חדשות. "
                     "חשבוניות שכבר ברשימה ממשיכות כרגיל (עם בדיקת סכום מול המקור לפני כל שליחה). "
                     "לטיפול: פנו לתמיכה של גבי.")


def refresh_block_reason(e: BaseException) -> str:
    if is_page_cap(e):
        return REFRESH_PAGE_CAP
    return "refresh_failed"


class AlreadyDecided(ValueError):
    """הפעלה 146: ניסיון חוזר של הכרעה שכבר נרשמה (למשל אישור שהתשובה שלו אבדה ברשת).
    עדיין 409 (לא משנים מצב ולא רושמים שוב ביומן), אבל עם `state` שהממשק מזהה:
    "approved" / "rejected" = הפעולה שביקשתם כבר נעשתה ⇒ מוצג כ«כבר אושרה/נדחתה», לא כשגיאה."""

    def __init__(self, msg: str, state: str):
        super().__init__(msg)
        self.state = state


class StalePreview(ValueError):
    """הפעלה 149 (המלצת critic סבב 56): האישור נשלח על נוסח ישן (seen_hash לא תואם). עדיין 409 ושום דבר לא
    מאושר, אבל עם `stale` שהממשק מזהה (X-Gabi-Stale) ⇒ טוען את התצוגה המקדימה מחדש ומציג מה השתנה,
    במקום שורת שגיאה ו«פתחו שוב»."""

    stale = "preview"


# מצבים שבהם האישור כבר נרשם (גם אם ההודעה כבר יצאה או שהשליחה נקטעה)
_APPROVED_STATES = ("approved", "sending", "sent_dry_run", "sent", "send_unknown")
_NOT_PENDING_HE = {
    "approved": "התזכורת כבר אושרה",
    "sending": "התזכורת כבר אושרה, והיא בשליחה",
    "sent_dry_run": "התזכורת כבר אושרה ונשלחה",
    "sent": "התזכורת כבר אושרה ונשלחה",
    "send_unknown": f"התזכורת כבר אושרה. {SEND_CUT_SHORT_HE}",
    "rejected": "התזכורת כבר נדחתה",
    "cancelled": "התזכורת בוטלה (החשבונית נסגרה או השתנתה)",
}


def _not_pending(status: str, action: str, who=None, *, not_sent: bool = False) -> ValueError:
    """סירוב להכרעה על תזכורת שכבר הוכרעה: נוסח בעברית בלי קוד סטטוס גולמי.
    action = "approve" / "reject". אותה הכרעה שוב ⇒ AlreadyDecided (הממשק מציג «כבר…»).
    מנהל 456 (מבקר 280ℹ️ — 275 חלקי): who = פונקציה שמקבלת את הנוסח ומוסיפה «— על ידי X ב-D.M HH:MM»."""
    he = _NOT_PENDING_HE.get(status, "התזכורת כבר לא ממתינה להכרעה")
    if not_sent and status == "send_unknown":   # מנהל 778: הספק סירב ⇒ לא שולחים את בעל העסק ליומנים
        he = f"התזכורת כבר אושרה. {SEND_CUT_SHORT_REFUSED_HE}"
    if who is not None:
        he = who(he)
    if action == "approve" and status in _APPROVED_STATES:
        return AlreadyDecided(he, "approved")
    if action == "reject" and status == "rejected":
        return AlreadyDecided(he, "rejected")
    tail = "אי אפשר לאשר אותה" if action == "approve" else "אי אפשר לדחות אותה"
    return ValueError(f"{he}. {tail}")


# הפעלה 147: אותו כלל להצעת פריסה. approved = האישור כבר נרשם ⇒ AlreadyDecided («כבר אושרה», לא שגיאה).
_PLAN_NOT_PROPOSED_HE = {
    "approving": "הצעת הפריסה נמצאת באישור כרגע. המתינו רגע ורעננו",
    "superseded": "הצעת הפריסה הוחלפה כי המצב מול הלקוח השתנה. נדרשת הצעה חדשה",
}


def _plan_not_proposed(status: str) -> ValueError:
    if status == "approved":
        return AlreadyDecided("הצעת הפריסה כבר אושרה", "approved")
    return ValueError(_PLAN_NOT_PROPOSED_HE.get(status, "הצעת הפריסה כבר הוכרעה. אי אפשר לאשר אותה"))


_B62 = "abcdefghijkmnpqrstuvwxyz23456789"  # אותיות קטנות+ספרות, בלי 0/o/1/l (קריא, ~31 ביט)


def shared_split_rename_text(number: str, *, csv: bool = True) -> str:
    """מנהל 388: נוסח הכרטיס כשחשבונית קיימת הגיעה בשם אחר ושאר חשבוניות הלקוח לא (ייבוא חלקי). בלי שמות/טלפון —
    כמו כרטיס 26; מספר החשבונית מספיק כדי למצוא אותה. שתי האפשרויות + מה לעשות בכל אחת, בלי לנחש בשקט."""
    where = "בקובץ" if csv else "מהמערכת"
    fix = ("והעלו קובץ עם כולן; גבי תאחד אותן ללקוח אחד" if csv
           else "; בסנכרון הבא גבי תאחד אותן ללקוח אחד")
    return (f"חשבונית {number} הגיעה {where} בשם אחר מזה שרשום אצלנו, עם אותו טלפון/מייל. "
            "לאותו לקוח יש עוד חשבוניות פתוחות שלא הגיעו בשם החדש, ולכן שמרנו אותה כלקוח נפרד "
            "(לא מאחדים חובות של אנשים שונים). אולי שינוי שם? אם זה אותו אדם — עדכנו את השם בכל "
            f"החשבוניות שלו במערכת החשבוניות {fix}. "
            "אם החשבונית עברה לאדם אחר — אין צורך לעשות דבר.").replace("החשבוניות ;", "החשבוניות;")


def shared_split_rename_plan_text(number: str) -> str:
    """מנהל 397 (גבי מנוע, «הבא» מ-396🟡): ב-API חשבונית בהסדר פעיל **לא זזה** לשם החדש (הסדר שבעל העסק אישר
    קשור ללקוח) — אז הנוסח של 388 («שמרנו אותה כלקוח נפרד… בסנכרון הבא גבי תאחד») לא נכון. כאן: מה קרה באמת
    (נשארה בשם הקודם, ההסדר ממשיך) ומה לעשות בכל אחת מהאפשרויות. בלי שמות/טלפון — מספר החשבונית בלבד."""
    return (f"חשבונית {number} הגיעה מהמערכת בשם אחר מזה שרשום אצלנו, עם אותו טלפון/מייל. "
            "היא בהסדר תשלומים פעיל, ולכן נשארה בשם הקודם וההסדר ממשיך כרגיל (לא משנים הסדר שאישרתם). "
            "אולי שינוי שם? אם זה אותו אדם — אין צורך לעשות דבר. "
            "אם החשבונית עברה לאדם אחר — בדקו את ההסדר בכרטיס הלקוח לפני התשלום הבא.")


# מנהל 307: כרטיסי «כתובת משותפת» (inbox.SHARED_CARDS — כאן כמחרוזות כדי לא לייבא את inbox)
_SHARED_URGENT_INTENT = "shared_contact_urgent"
# מבקר 195א + מנהל 422 (מבקר 253🟡): כרטיסים שרק בעל העסק סוגר ב«טופל». עובד/ת ⇒ 403 + audit. api_mass_vanish:
# «טופל» של עובד/ת הוריד את הכרטיס מבעל העסק לפני שראה אותו (ההכרעה «כולן שולמו» / «השאר פתוחות» — שלו).
# web/src/lib/roles.ts OWNER_ONLY_NOTICES = אותה רשימה (tests/test_owner_only_ui_sync.py)
_OWNER_ONLY_NOTICES = {
    "settings_changed": "את ההתראה על שינוי ההגדרות הרגישות סוגר רק בעל העסק.",
    "api_mass_vanish": "רק בעל העסק מכריע אם החשבוניות שנעלמו באמת שולמו או נשארות פתוחות.",
    # מנהל 423 (מבקר 254🟡): «טופל» של עובד/ת הסתיר לצמיתות את הכרעת ההסרה שעברה (מפתח קבוע ⇒ לא חוזר)
    "inherited_optout": "רק בעל העסק מכריע אם הלקוח שקיבל חשבונית מפרטי קשר שביקשו הסרה הוא אדם אחר.",
    # מנהל 658 (KKKKKKK): «טופל» של עובד/ת היה מוריד לתמיד את ההכרעה «פרטים חדשים אחרי מספר שגוי — לחדש?»
    "wrong_number_new_contact": "רק בעל העסק מכריע אם לחדש תזכורות לפרטים החדשים אחרי «מספר שגוי».",
    # מנהל 763: מפתח קבוע לסימון ⇒ «טופל» של עובד/ת היה מסתיר לתמיד את השאלה «סומנה שולם בטעות?» (הביטול — של בעל העסק)
    "paid_mark_still_open": "רק בעל העסק מכריע אם חשבונית שסומנה «שולם» ועדיין פתוחה במקור סומנה בטעות.",
}
_SHARED_CARD_INTENTS = (_SHARED_URGENT_INTENT, "shared_contact_paid_claim", "shared_contact_promise",
                        "shared_contact_plan_request")   # מבקר 233 · 234א


def _linked_ids(payload) -> set:
    try:
        return {x.get("id") for x in jsonsafe.loads(payload or "{}").get("linked_customers", [])}
    except (ValueError, AttributeError, TypeError, RecursionError):
        return set()


def _stored_json(raw):
    """מנהל 603: JSON שמור ⇒ ערך מפוענח; פגום (שבור / מקונן-עמוק — RecursionError / לא-מחרוזת) ⇒ None."""
    try:
        return jsonsafe.loads(raw)
    except (ValueError, RecursionError, TypeError):
        return None


def _stored_seq(raw) -> list:
    """רשימה שמורה (owner_actions וכד׳): ריק/פגום/לא-רשימה ⇒ []."""
    out = _stored_json(raw or "[]")
    return out if isinstance(out, list) else []


def _promise_info_ok(info) -> bool:
    """מנהל 603: פרטי בקשת promise_over_limit — מילון עם requested/until כתאריכי ISO."""
    if not isinstance(info, dict):
        return False
    for k in ("requested", "until"):
        v = info.get(k)
        if not isinstance(v, str):
            return False
        try:
            date.fromisoformat(v)
        except ValueError:
            return False
    return True


def _scrub_linked_names(payload, only: int | None = None):
    """שמות הלקוחות המקושרים ⇒ None (כולם, או רק `only`); המזהים ושאר ה-payload נשמרים. JSON פגום ⇒ NULL."""
    try:
        info = jsonsafe.loads(payload or "{}")
        for x in info.get("linked_customers", []):
            if only is None or x.get("id") == only:
                x["name"] = None
        return json.dumps(info, ensure_ascii=False)
    except (ValueError, AttributeError, TypeError, RecursionError):
        return None


def _unverified_note() -> str:
    from .inbox import UNVERIFIED_EMAIL_NOTE  # מקומי: inbox מייבא מ-service בזמן ריצה

    return UNVERIFIED_EMAIL_NOTE


def _mark_unverified(payload) -> str:
    """critic סבב 169: מייל שלא עבר SPF/DKIM/DMARC ⇒ `email_verified: false` ב-payload של הכרטיס. JSON פגום/לא-מילון ⇒
    מילון חדש (הסימן חשוב יותר מתוכן פגום שממילא לא מוצג)."""
    try:
        info = jsonsafe.loads(payload or "{}")
        if not isinstance(info, dict):
            info = {}
    except (ValueError, TypeError, RecursionError):
        info = {}
    info["email_verified"] = False
    return json.dumps(info, ensure_ascii=False)


def _inheritable_pause(reason: str | None) -> str | None:
    """מנהל 412 (409🟡): השהיית `csv_contact_changed` מגינה על **הפרטים הישנים** של לקוח עם חשבונית בהסדר
    (219א) — היא לא עוברת עם חשבונית שזזה ללקוח אחר (אחרת הלקוח החדש מושהה בלי כרטיס משלו, ושחרור 409 לא
    נוגע בו). כל השהיה אחרת עוברת — שינוי טלפון לא משחרר עצירה."""
    return None if reason == "csv_contact_changed" else reason


# מנהל 425 (מבקר 256🟡): מפתח התממה של 424 = "purged:" + sha256 (64 hex) — הפיך בסריקת מרחב הטלפונים
_HASHED_PURGED_LEN = len("purged:") + 64
_HEX = set("0123456789abcdef")


def _is_hashed_purged_key(ext: str) -> bool:
    return len(ext) == _HASHED_PURGED_LEN and ext.startswith("purged:") and set(ext[7:]) <= _HEX


def _iso(dt: datetime) -> str:
    return dt.astimezone(TZ).isoformat(timespec="seconds")


def _step_id(row) -> tuple[int, int]:
    """מפתח «התזכורת האחרונה»: אותו סדר כמו `ORDER BY r.step DESC, r.id DESC` (step NOT NULL)."""
    return (row["step"], row["id"])


def _cur(row) -> str:
    """מטבע של שורת חשבונית; ריק/חסר ⇒ ILS (ברירת המחדל של הסכימה)."""
    return (row["currency"] or "ILS").upper()


def _other_currency(open_rows, closed_rows) -> list[dict]:
    """סיכום לכל מטבע שאינו ₪ (ממוין לפי קוד): פתוח/באיחור/בסיכון/נגבה. בלי המרה ובלי חיבור בין מטבעות."""
    by: dict[str, dict] = {}

    def slot(c: str) -> dict:
        return by.setdefault(c, {"currency": c, "open_invoices": 0, "open_agorot": 0,
                                 "overdue_agorot": 0, "at_risk_agorot": 0, "collected_agorot": 0})
    for x in open_rows:
        if _cur(x) == "ILS":
            continue
        s = slot(_cur(x))
        s["open_invoices"] += 1
        s["open_agorot"] += x["amount_agorot"]
        if x["days_overdue"] > 0:
            s["overdue_agorot"] += x["amount_agorot"]
        if x["days_overdue"] > 60:
            s["at_risk_agorot"] += x["amount_agorot"]
    for r in closed_rows:
        if _cur(r) != "ILS":
            slot(_cur(r))["collected_agorot"] += collected_of(r)
    return [by[c] for c in sorted(by)]


def collected_of(row) -> int:
    """מנהל 494 (מבקר 310🟡 Q): כמה נגבה בחשבונית סגורה = היתרה בסגירה + מה ששולם קודם בתשלומים חלקיים.
    שורה בלי העמודה (שאילתה ישנה / DB לפני ההגירה) ⇒ היתרה בלבד, כמו קודם."""
    if is_cancelled_close(row):
        return 0    # מנהל 496 (מבקר 310🟡 R): בוטלה במקור — זיכוי/ביטול, לא תשלום
    try:
        before = row["paid_before_agorot"] or 0
    except (KeyError, IndexError):
        before = 0
    return row["amount_agorot"] + max(0, before)


CANCELLED_STATUSES = frozenset({3, 4})   # GI: 3 מבטל · 4 מבוטל; iCount is_cancelled ⇒ 4 (מיפוי המחבר)
NOT_COLLECTED_REASONS = ("cancelled", "unverified", "moved")   # close_reason שאינו «נגבה»


def moved_at_source(doc, external_id: str) -> bool:
    """מבקר 576: המקור החזיר את המסמך **במזהה אחר** (רווחית: הלקוח חלק מהמזהה) ופתוח ⇒ עבר לקוח, לא שולם."""
    return doc is not None and doc.external_id != external_id and doc.status == 0 and doc.amount_agorot > 0


def _refresh_close_why(doc, external_id: str) -> str | None:
    """סיבת סגירה ברענון: בוטלה במקור ⇒ cancelled (מנהל 496); עברה ללקוח אחר ⇒ moved (מבקר 576); אחרת ⇒ «שולם»."""
    if doc is not None and doc.status in CANCELLED_STATUSES:
        return "cancelled"
    return "moved" if moved_at_source(doc, external_id) else None


def _audit_addr(v):
    """מבקר 577: כתובת מייל ב-audit (הוספה-בלבד, שורד wipe) ⇒ `***@דומיין#גיבוב` — מזהה שינוי בלי PII.
    ערך שאינו מייל (קישור/שם שולח) ⇒ כפי שהוא."""
    if not isinstance(v, str) or "@" not in v:
        return v
    norm = v.strip().lower()
    return f"***@{norm.rsplit('@', 1)[1]}#{hashlib.sha256(norm.encode()).hexdigest()[:10]}"


# מבקר 587: מייל בתוך טקסט שגיאה (כולל גרש בחלק המקומי, TLD לא-אותיות) — מאמת המייל מחזיר את הכתובת בהודעה
_AUDIT_EMAIL_IN_TEXT = re.compile(r"[\w.+%-]+(?:'[\w.+%-]+)*@[\w-]+(?:\.[\w-]+)+")


def _audit_err(e) -> str:
    """מבקר 587: `error` ל-audit (הוספה-בלבד, שורד wipe) ⇒ כל מייל בטקסט ממוסך כמו `_audit_addr`, ובלי שמות ספקים."""
    text = owner_safe(str(e))
    return _AUDIT_EMAIL_IN_TEXT.sub(lambda m: _audit_addr(m.group(0)), text)[:300]


def is_cancelled_close(row) -> bool:
    """מנהל 496: שורת חשבונית סגורה שבוטלה במקור. שורה בלי העמודה (שאילתה ישנה) ⇒ False (ביט-זהה)."""
    try:
        # מבקר 558: unverified גם לא «נגבה»; מבקר 576: moved (המסמך עבר ללקוח אחר במקור) — החוב לא שולם
        return row["close_reason"] in NOT_COLLECTED_REASONS
    except (KeyError, IndexError):
        return False


def partial_paid_delta(prev_amount: int, prev_credit: int, new_amount: int, new_credit: int) -> int:
    """מנהל 494: שינוי ב«שולם קודם» כשיתרה פתוחה זזה באותו מטבע. ירידה שאינה זיכוי חדש = תשלום חלקי (+);
    עלייה (קבלה שבוטלה במקור / תיקון כלפי מעלה) מחזירה תשלום שנרשם (−, ה-caller חוסם ב-0). טהור."""
    credit_up = max(0, (new_credit or 0) - (prev_credit or 0))
    drop = prev_amount - new_amount
    if drop > 0:
        return max(0, drop - credit_up)
    return drop   # ≤ 0


def ratio_half_up(num: int, den: int, scale: int = 1) -> int:
    """round(scale*num/den) בעיגול «חצי למעלה» בחשבון שלמים (num,den ≥ 0; den=0 ⇒ 0).
    הפעלה 129: round() של Python מעגל חצי-לזוגי (12.5 ⇒ 12, 2.5 ⇒ 2), והממשק (Math.round)
    מעגל 12.5 ⇒ 13 — ההדגמה והחי הראו מספר אחר. מראה: web/src/lib/format.ts ratioHalfUp."""
    if den <= 0:
        return 0
    return (2 * scale * num + den) // (2 * den)


def _dt(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s) if s else None


def _export_not_before(at: str | None, cut: datetime) -> bool:
    """האם `at` לא מוקדם מ-`cut`. זמן שאי אפשר להשוות (חסר / פורמט / naive מול aware) ⇒ True — הכיוון הזהיר:
    עדיף לא למסור שורה של הלקוחה עצמה מאשר למסור לה בקשה של צד שלישי."""
    try:
        t = _dt(at)
        if t is None:
            return True
        if (t.tzinfo is None) != (cut.tzinfo is None):
            t, cut = t.replace(tzinfo=None), cut.replace(tzinfo=None)
        return t >= cut
    except (ValueError, TypeError):
        return True


def build_dry_sender(s: Settings) -> DryRunSender:
    """adapters של app/integrations (שכבת הספקים היחידה) במצב dry-run."""
    sms, email = build_adapters(provider=s.sms_provider, username=s.sms_username, token=s.sms_token,
                                sender=s.sms_sender_id, email_from=s.email_from,
                                email_from_name=s.business_name,   # מבקר 327 DD: «סטודיו מאיר» ולא «no-reply»
                                smtp_host=s.smtp_host or "smtp.example",
                                backup_username=s.sms_backup_username,
                                backup_token=s.sms_backup_token,
                                # InforU שולח DLR רק לכתובת שבבקשה (DeliveryNotificationUrl);
                                # בלי מפתח ה-webhook סגור ⇒ אין טעם לשלוח כתובת
                                # גבי חיבורים: מפתח מקודד ב-URL (`+`/`&`/`#` היו שוברים אותו ⇒ 403 שקט)
                                inforu_dlr_url=inforu_dlr_url(s.public_base_url, s.sms_webhook_key))
    return DryRunSender(sms=sms, email=email, reply_to=s.email_reply_to)


TRIAL_WARN_DAYS = 3

class PromoNameNeedsAck(ValueError):
    """מנהל 565: שם עסק שסומן כפרסומי — לא חסימה שקטה; צריך אישור חד-פעמי מפורש (business_name_promo_ack)."""
    code = "business_name_promo_ack_required"


class OwnerOnly(PermissionError):
    """מבקר 192: פעולה שמותרת לבעל העסק בלבד (עובד/ת מחובר/ת בתפקיד staff ⇒ 403 + audit)."""


class RealDataBlocked(PermissionError):
    """שער בטא 4: נתונים שאינם דמו מסומן נחסמים כל עוד REAL_DATA_ALLOWED כבוי."""


REAL_DATA_MSG = ("שלב בטא (dry-run): מותרים רק נתוני דמו מסומנים (טלפון 05X-000XXXX, מייל בדומיין example.*). "
                 "נתונים אמיתיים חסומים עד שמתקיימים שערי legal/BETA-GATE.md. לא נשמר דבר.")
# מבקר 347 HHH: 7+ ספרות (עם מפרידים) בשם לקוח = מספר טלפון
# מנהל 564 (מבקר 362 ZZZ): + קוד כוכבית («*6789», «*2626») — 4 ספרות, מתחת לסף ה-7 (1-900/1-800 כבר נתפסים ב-7+)
_PHONE_IN_NAME = re.compile(r"(?:\d[\s\-.()]*){7,}|(?<![\w*])\*\d{3,5}(?!\d)")
_SYN_PHONE = re.compile(r"^(?:\+?972|0)5\d0000\d{3}$")


def _closable_by(provider: str, external_id: str) -> bool:
    """סנכרון מלא סוגר רק חשבוניות שהמקור הזה אחראי להן. חשבונית ירוקה — כמו תמיד (הכול, חוץ
    מחשבוניות של adapter אחר); iCount/רווחית/EZcount — רק חשבוניות עם הקידומת שלהם."""
    # מנהל 493 (מבקר 309🟠 P): עד כאן חשבונית ירוקה «סגרה» גם חשבוניות CSV. אחרי מעבר CSV ⇒ API, חשבונית שקיימת
    # רק בקובץ (חוב ישן / מערכת אחרת) נסגרה בסנכרון המלא הראשון ונספרה «נגבה». תאום באותו מספר כבר מאומץ ל-API
    # (`_merge_csv_twin`, critic 3.6.4) לפני חישוב הנעלמות — אז מה שנשאר CSV הוא באמת לא של ה-API ⇒ לא נסגר כאן;
    # `_flag_csv_unmatched` מסמן ומודיע לבעל העסק.
    return provider_of(external_id) == provider


def source_switch_preview(rows: list[tuple[str, str, str]], current: str) -> dict[str, int]:
    """מנהל 506 (עיצוב, פתוח מאז 492): כמה חשבוניות **פתוחות** יושפעו ממעבר לכל מקור אחר — כדי שבעל העסק יראה
    את המספר **לפני** השמירה, לא רק כרטיסים אחריה. טהור. rows = (external_id, source, number) של הפתוחות.
    • יעד CSV (492 `_adopt_for_csv`): פתוחות שלא מהקובץ, עם מספר, שאין להן כבר תאום `csv:{מספר}` ⇒ יעברו לקובץ.
    • יעד API (493 `_flag_csv_unmatched` / 495 `_flag_other_provider`): פתוחות שלא שייכות לספק היעד ⇒ ייבדקו
      מולו בסנכרון הראשון. המקור הנוכחי לא מופיע (אין מעבר). רק ספירות — בלי מספרים/סכומים/PII."""
    csv_ids = {ext for ext, src, _ in rows if src == "csv"}
    out: dict[str, int] = {}
    for key, sysdef in SOURCE_SYSTEMS.items():
        if key == current:
            continue
        if sysdef.kind == "csv":
            out[key] = sum(1 for ext, src, num in rows
                           if src != "csv" and (num or "").strip() and "csv:" + num not in csv_ids)
        else:
            out[key] = sum(1 for ext, src, _ in rows
                           if (src == "csv" or provider_of(ext) != key))
    return out


def csv_not_in_source_text(number: str, label: str) -> str:
    """מנהל 493 (מבקר 309🟠 P): כרטיס לבעל העסק — טהור, בלי סכום/פרטי לקוח מעבר למספר."""
    return (f"חשבונית {number} הגיעה מהקובץ (לפני המעבר ל{label}) ולא נמצאה ב{label}. היא לא סומנה כשולמה "
            "ונשארת פתוחה. שולמה? סמנו «שולם». עדיין פתוחה? אשרו מחדש את התזכורת עליה — או הוסיפו אותה "
            f"ב{label}.")


PAID_MARK_STILL_OPEN_DAYS = 3   # מנהל 763: «שולם» ידני שהמקור עדיין מציג כפתוח — אחרי כמה ימים שואלים את בעל העסק


# מנהל 768: סימון ב-messages.payload — הכרטיס ירד לבד (לא «טופל» של בעל העסק) ⇒ מותר לפתוח אותו מחדש
_NEGLIGIBLE_AUTO_RESOLVED = '{"auto_resolved": true}'
_CARD_AUTO_RESOLVED = _NEGLIGIBLE_AUTO_RESOLVED   # מנהל 769: אותו סימון גם לכרטיסי התאריך (אין מועד / ישנה)


def negligible_balance_text(number: str, name: str | None, amount_agorot: int, currency: str | None) -> str:
    """מנהל 765 (מבקר 340🟡 ZZ): כרטיס לבעל העסק על יתרה זניחה — טהור."""
    cur = currency or "ILS"
    return (f"בחשבונית {number} ({name or 'לקוח'}) נשארה יתרה פתוחה של {templates.fmt_amount(amount_agorot, cur)} — "
            "כנראה שארית עיגול. גבי לא שולחת תזכורת על יתרה של פחות מ-"
            f"{templates.fmt_amount(NEGLIGIBLE_BALANCE_AGOROT, cur)}. אם זו שארית — סגרו את החשבונית במערכת "
            "החשבוניות, או סמנו אותה «שולם» בטבלת החובות. אם הסכום שגוי — תקנו אותו במערכת החשבוניות, "
            "והתזכורת תוכן לאישורכם.")


def paid_mark_still_open_text(number: str, days: int, label: str) -> str:
    """מנהל 763 (מבקר 326ℹ️): כרטיס לבעל העסק — טהור, בלי סכום/פרטי לקוח מעבר למספר."""
    return (f"חשבונית {number} סומנה אצלכם «שולם» לפני {days} ימים, וב{label} היא עדיין פתוחה. "
            f"הכסף נכנס? סגרו אותה גם ב{label} (למשל הפקת קבלה), כדי שהרישומים יתאימו. "
            "סומנה בטעות? בטבלת החובות לחצו «↺ בטל סימון «שולם»» — היא תחזור לגבייה, ותזכורת תוכן לאישורכם. "
            "עד אז היא נשארת סגורה אצל גבי ולא נשלחות עליה תזכורות.")


def api_from_previous_text(number: str, old: str, new: str) -> str:
    """מנהל 495 (מבקר 311🟡 S): כרטיס לבעל העסק אחרי מעבר בין שני ספקי API — טהור, בלי סכום/פרטי לקוח."""
    return (f"חשבונית {number} הגיעה מ{old} (לפני המעבר ל{new}), ו{new} לא מכיר אותה — אז גבי לא יכולה לוודא "
            "מולה שהיא עדיין פתוחה. היא לא סומנה כשולמה ונשארת פתוחה. שולמה? סמנו «שולם». עדיין פתוחה? אשרו "
            f"מחדש את התזכורת עליה (האישור תקף 24 שעות) — או הוסיפו אותה ב{new}.")


def _src_label(provider: str) -> str:
    return SOURCE_SYSTEMS[provider].label if provider in SOURCE_SYSTEMS else "מערכת החשבוניות"


def is_synthetic_contact(phone: str, email: str) -> bool:
    """טלפון בטווח הדמו 05X-000XXXX (או ריק) ומייל בדומיין example.* (או ריק). חייב לפחות אחד."""
    ph = re.sub(r"[\s\-()]", "", phone or "")
    em = (email or "").strip().lower()
    ok_p = not ph or bool(_SYN_PHONE.match(ph))
    ok_e = not em or bool(re.fullmatch(r"[^@\s]+@(?:[\w-]+\.)*example\.(?:com|org|net)", em))
    return ok_p and ok_e


def _api_gate_ok(phone: str, email: str) -> bool:
    """מנהל 380 (שער בטא 4 בסנכרון API): כמו `is_synthetic_contact`, ובנוסף קווי בטווח הדמו 0X-0000XXX
    (קליניקת הדמו) נחשב מסומן, ו«טלפון» עם פחות מ-7 ספרות («123») אינו פרט קשר שמזהה אדם ⇒ מתעלמים ממנו.
    המייל נבדק תמיד. ייבוא CSV ממשיך עם `is_synthetic_contact` הקפדני (ללא שינוי)."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 7 or re.fullmatch(r"0[2-9]0000\d{3}", digits):
        phone = ""
    return is_synthetic_contact(phone, email)


def _missing_doc_id(ext: str) -> bool:
    """מזהה מסמך ריק/חסר: "" · "None" · קידומת מקור בלבד ("ezcount:") · "ezcount:None"."""
    tail = (ext or "").split(":", 1)[-1].strip()
    return tail in ("", "None", "null")


# QA 21.12 (621c423a): ביטוי אי-פנייה מפורש — לזיהוי חזרה על בקשת «אל תפנו» בתוך השהיית soft (לסגירת הכרטיס בהסרה).
_NO_CONTACT_ECHO = re.compile(
    r"(?<![\w])(?:ש|ו|וש)?(?:לא|אל)\s+(?:ת|י)(?:פנו|פנה|פני|צרו\s+(?:איתי\s+)?קשר|תקשרו|תקשר)(?![\w])"
    r"|\b(?:do\s*n['’]?t|do\s+not|please\s+don['’]?t|stop)\s+(?:contact(?:ing)?|messag(?:e|ing)|text(?:ing)?)\s+me\b",
    re.IGNORECASE)


class CollectService:
    def __init__(self, settings: Settings, db: DB, *, sender: DryRunSender | None = None,
                 gi: GreenInvoiceClient | InvoiceSource | None = None,
                 clock: Callable[[], datetime] | None = None,
                 source_factory: Callable[[str], InvoiceSource | None] | None = None) -> None:
        if not settings.dry_run:
            raise SafetyError("שלב 1: dry-run בלבד")
        from . import settings_api
        self.db = db
        # הגדרות שבעל העסק שמר דרך /api/settings גוברות על ברירות המחדל (בלי סודות)
        # מנהל 606: שורה/ערך פגומים לא מפילים את האתחול — נשארים על ברירת המחדל ומדווחים ב-settings_view
        _corrupt: list[str] = []
        settings, _dropped = settings_api.overlay_report(settings, settings_api.load_overrides(db, _corrupt))
        self.settings_corrupt: list[str] = sorted(set(_corrupt) | set(_dropped))
        self.s = settings
        self._custom_sender = sender is not None
        self.sender = sender or build_dry_sender(settings)
        if getattr(self.sender, "mode", None) != "dry_run":
            raise SafetyError("שלב 1: רק DryRunSender מותר")
        # מקור החשבוניות (app/integrations/sources.py). `gi` נשאר שם השדה מטעמי תאימות; הוא כל
        # InvoiceSource. מקורות שנבנו נשמרים, כך שחזרה למקור קודם לא מאבדת את החיבור שלו.
        self._sources: dict[str, InvoiceSource] = {source_provider(gi): gi} if gi is not None else {}
        self._source_factory = source_factory
        self.gi = gi
        # מנהל 752 (מבקר 496): סדר הסנכרונים המקבילים — ראו `sync`
        self._sync_gate = threading.RLock()
        self._sync_seq = 0
        self._sync_ingested = 0
        self.policy = Policy(frozenset(settings.holidays))
        self.clock = clock or (lambda: datetime.now(TZ))
        if gi is not None and settings.source_system != source_provider(gi):
            self._switch_source(settings.source_system)

    # ---------- מקור החשבוניות ----------
    def _switch_source(self, system: str) -> None:
        """בחירת מקור. CSV ⇒ אין API. מקור שלא חובר (אין סודות/factory) ⇒ None ⇒ «לא מחובר»."""
        if system == "csv":
            self.gi = None
            self._adopt_for_csv()
            return
        if system not in self._sources and self._source_factory is not None:
            built = self._source_factory(system)
            if built is not None:
                self._sources[system] = built
        self.gi = self._sources.get(system)

    def _adopt_for_csv(self) -> int:
        """מנהל 492 (מבקר 308🟡 N): מעבר API ⇒ CSV השאיר את החשבוניות הפתוחות מה-API יתומות — קובץ עם אותו מספר
        «יובאו 0» בלי הסבר, שורה «שולם» לא סגרה, ותזכורת מאושרת נתקעה לתמיד ב«ננסה שוב אוטומטית» (אין API).
        עכשיו: הן עוברות לבעלות הקובץ (`csv:{מספר}`, source=csv) עם ההיסטוריה, הלקוח והמצב — ו-`adopted_from`
        = המקור הקודם, עד ששורה בקובץ מאשרת אותן. מספר שכבר קיים כ-CSV ⇒ לא נוגעים (אין דריסה). חזרה ל-API ⇒
        `_merge_csv_twin` מאמץ בחזרה (305). אידמפוטנטי."""
        # מנהל 493: חזרה לקובץ — הסימון «מהקובץ, לא נמצאה במקור ה-API» כבר לא רלוונטי (הקובץ הוא שוב המקור)
        self.db.x("UPDATE invoices SET adopted_from=NULL WHERE source='csv' AND adopted_from='csv'")
        n = 0
        for row in self.db.q("SELECT id, number, external_id FROM invoices WHERE status='open' AND source!='csv' "
                             "AND number IS NOT NULL AND number!=''"):
            new_ext = "csv:" + row["number"]
            if self.db.one("SELECT 1 FROM invoices WHERE external_id=?", (new_ext,)):
                continue
            prev = provider_of(row["external_id"])
            if self.db.update("UPDATE invoices SET external_id=?, source='csv', adopted_from=? "
                              "WHERE id=? AND status='open' AND source!='csv'", (new_ext, prev, row["id"])):
                n += 1
        if n:
            self.audit("system", "api_invoices_adopted_by_csv", {"invoices": n})
        return n

    @property
    def source_system(self) -> str:
        return self.s.source_system

    def _source_owns(self, external_id: str) -> bool:
        """רענון רק מול המקור שממנו הגיעה החשבונית. מזהה של ספק אחר ⇒ לא שואלים (ולא סוגרים)."""
        return _closable_by(source_provider(self.gi), external_id)

    # ---------- הגדרות עסק (API מאומת) ----------
    def settings_view(self) -> dict:
        from . import settings_api
        view = {**settings_api.public_view(self.s), "profile": settings_api.profile(self.db)}
        view["business"]["sms_sender_status"] = self.sender_status()   # R5/H3: verified/pending/failed
        if getattr(self, "settings_corrupt", None):   # מנהל 606: הגדרה שמורה פגומה ⇒ ברירת מחדל + אומרים זאת
            view["corrupt_settings"] = list(self.settings_corrupt)
        return view

    def design_settings(self) -> dict:
        from . import settings_api
        has_csv = self.db.one("SELECT 1 FROM invoices WHERE source='csv' LIMIT 1") is not None
        connected = self.gi is not None and source_provider(self.gi) == self.s.source_system
        view = settings_api.design_view(self.s, self.db, api_connected=connected, has_csv=has_csv)
        rows = [(r["external_id"] or "", r["source"] or "", r["number"] or "") for r in
                self.db.q("SELECT external_id, source, number FROM invoices WHERE status='open'")]
        view["source"]["switch_preview"] = source_switch_preview(rows, self.s.source_system)
        view["sms"]["sender_status"] = self.sender_status()   # R5/H3 (team/spec-sms-sender-status.md)
        return view

    def update_design_settings(self, body: dict, actor: str = "owner", is_owner: bool = True) -> dict:
        from . import settings_api
        if isinstance(body, dict):
            bad = settings_api.reject_secret_fields(body)
            if bad:
                raise PermissionError("סודות לא נשלחים דרך ה-API: " + ", ".join(bad))
        self.update_settings(settings_api.from_design(body), actor, is_owner)
        return self.design_settings()

    def update_settings(self, raw: dict, actor: str = "owner", is_owner: bool = True) -> dict:
        from pydantic import ValidationError

        from . import settings_api
        if not isinstance(raw, dict):
            raise ValueError("גוף הבקשה חייב להיות אובייקט JSON")
        bad = settings_api.reject_secret_fields(raw)
        if bad:
            raise PermissionError("סודות לא נשלחים דרך ה-API (רק בסביבה/בכספת): " + ", ".join(bad))
        try:
            data = settings_api.SettingsIn.model_validate(raw)
        except ValidationError as e:
            raise ValueError("; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}"
                                       for x in e.errors())) from None
        # מנהל 565 (הכרעת Grok): שם שהמסווג (המוקפא) סימן כפרסומי ⇒ אישור חד-פעמי מפורש של בעל העסק, נרשם ב-DB
        ack_name = None
        target = data.business_name if data.business_name is not None else self.s.business_name
        if data.business_name_promo_ack:
            if not is_owner:
                self.audit(actor, "settings_sensitive_refused", {"fields": ["business_name_promo_ack"]})
                raise OwnerOnly("רק בעל העסק יכול לאשר את שם העסק")
            if compliance.promo_business_name(target):
                ack_name = target
        if data.business_name is not None and ack_name is None and \
                settings_api.promo_needs_ack(self.db, data.business_name):
            raise PromoNameNeedsAck(settings_api.PROMO_ACK_EXPLAIN)
        new, keys = settings_api.apply(self.s, data)
        if not is_owner:
            # מבקר 192: מאז critic 179 יש תפקידים — אבל עובד/ת עדיין החליף/ה את קישור התשלום (לעמוד שלו/ה אצל אותו
            # ספק), את Reply-To או את שם השולח, ובעל העסק רק קיבל התראה **אחרי** שהכסף כבר הופנה. עכשיו: שדות רגישים
            # ומקור הנתונים = בעל העסק בלבד; שאר ההגדרות (שעות, ימי חג וכו') — עובד/ת ממשיך/ה. כלום לא נשמר בדחייה.
            prof = settings_api.profile(self.db)
            blocked = sorted([k for k in (*self._SENSITIVE_SETTINGS, "source_system")
                              if getattr(self.s, k) != getattr(new, k)]
                             + [k for k in settings_api.PROFILE   # זהות העסק בעמוד ההסרה/בחשבונית
                                if getattr(data, k) is not None and getattr(data, k) != prof.get(k, "")])
            if blocked:
                self.audit(actor, "settings_sensitive_refused", {"fields": blocked})
                names = ", ".join(self._OWNER_ONLY_LABELS.get(k, k) for k in blocked)
                raise OwnerOnly(f"רק בעל העסק יכול לשנות: {names}")
        old_s = self.s
        settings_api.save_overrides(self.db, new, keys, _iso(self.clock()))
        keys += settings_api.save_profile(self.db, data, _iso(self.clock()))
        if "business_name" in keys:
            settings_api.save_name_source(self.db, "manual", _iso(self.clock()))
        if ack_name is not None:
            settings_api.save_promo_ack(self.db, ack_name, actor, _iso(self.clock()))
            self.audit(actor, "business_name_promo_ack", {"name": ack_name})
            keys.append("business_name_promo_ack")
        switched = new.source_system != self.s.source_system
        self.s = new
        if switched:
            self._switch_source(new.source_system)
            self.audit(actor, "source_system_changed", {"to": new.source_system,
                                                        "connected": self.gi is not None})
        self.policy = Policy(frozenset(new.holidays))
        if not self._custom_sender:
            self.sender = build_dry_sender(new) if not self.sender.sent else \
                _rebuild_keep_log(self.sender, new)
        self._release_name_ack_holds()
        self._release_name_blocks()
        self.audit(actor, "settings_updated", {"fields": keys})
        self._notify_sensitive_settings(old_s, new, actor)
        return self.settings_view()

    def business_name_needs_ack(self) -> bool:
        """מנהל 565: שם העסק הנוכחי סומן כפרסומי ועוד לא אושר במפורש."""
        from . import settings_api
        return settings_api.promo_needs_ack(self.db, self.s.business_name)

    def business_name_blocked(self) -> str | None:
        """מנהל 734 (ℹ️ של 733): שם העסק הנוכחי נכשל בבדיקות ההגדרות של היום ⇒ הסיבה; None ⇒ תקין.
        השם פותח כל SMS והוא שם השולח במייל. שם שנשמר לפני שבדיקה נוספה (דומיין חשוף, 733) או שהגיע מהסביבה
        המשיך לצאת ללקוחות — נמדד: «פיצה noga.live: שלום דנה…». עכשיו: תזכורת חדשה נחסמת (compliance), תזכורת
        שממתינה / אושרה לא מאושרת ולא יוצאת, ו-`gate` עוצר תשובות והצעות פריסה, עד שהשם מתוקן בהגדרות."""
        from . import settings_api
        return settings_api.business_name_error(self.s.business_name)

    def _release_name_blocks(self) -> int:
        """מנהל 734: השם תוקן (בהגדרות או בסביבה) ⇒ תזכורות שנחסמו בגללו מבוטלות, והתכנון בונה אותן מחדש
        באותה רשומה עם השם התקין (כמו שלב שבוטל). כל עוד השם פסול — לא נוגעים."""
        if self.business_name_blocked():
            return 0
        self._resolve_name_blocked_notice()
        n = self.db.update("UPDATE reminders SET status='cancelled' WHERE status='pending_approval' "
                           "AND block_reason=?", (NAME_BLOCK,))
        if n:
            self.audit("system", "business_name_block_released", {"reminders": n})
        return n

    def _name_block_key(self) -> str:
        return "name_blocked:" + hashlib.sha256(str(self.s.business_name).encode("utf-8", "replace")).hexdigest()[:16]

    def _notify_name_blocked(self) -> bool:
        """מנהל 735 («הבא» 1א של 734): שם העסק נחסם ⇒ כרטיס «דורש טיפול שלך» אחד + מייל אחד לבעל העסק.
        פעם אחת לכל שם פסול (המפתח = גיבוב השם, לא תלוי ב-needs_owner ⇒ «טופל» ידני לא מחזיר את הכרטיס בכל
        תכנון). השם תוקן ⇒ `_resolve_name_blocked_notice` סוגר את הכרטיס ומשחרר את המפתח, כך שחסימה חוזרת
        (אותו שם חזר מהסביבה) מתריעה שוב. הנוסח בלי השם עצמו ובלי פרטי לקוח. מחזיר True כשנוצר כרטיס."""
        if not self.business_name_blocked():
            return False
        key = self._name_block_key()
        card = self.db.one("SELECT needs_owner FROM messages WHERE intent=? AND message_id=?", (NAME_BLOCK_CARD, key))
        if card:
            if card["needs_owner"]:
                self._retry_name_blocked_email(key)
            return False
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(NULL,'system','owner',?,?,1,?,?)",
                  (NAME_BLOCK_CARD_HE, NAME_BLOCK_CARD, key, _iso(self.clock())))
        self.audit("system", "business_name_blocked_notice", {"key": key})
        self._email_owner_name_blocked()
        return True

    def _retry_name_blocked_email(self, key: str) -> str | None:
        """מנהל 736 («הבא» 1א של 735): המייל «השם נחסם» נכשל אצל הספק ⇒ ניסיון חוזר **פעם ביום** (יום קלנדרי,
        שעון העסק), עד שנשלח או עד NAME_BLOCK_EMAIL_MAX_TRIES ניסיונות בסך הכול. רק כשהכרטיס עדיין פתוח
        («טופל» ידני ⇒ בעל העסק כבר יודע). «אין כתובת» / «אין ערוץ» ⇒ נשלח כשהחסר נוסף (מנהל 771).
        המצב נגזר מה-audit שאחרי רשומת הכרטיס של המפתח הזה. מחזיר את תוצאת הניסיון, או None כשלא נוסה."""
        notice = self.db.one("SELECT MAX(id) AS id FROM audit WHERE action='business_name_blocked_notice' "
                             "AND detail=?", (json.dumps({"key": key}, ensure_ascii=False),))
        if not notice or notice["id"] is None:
            return None
        rows = self.db.q("SELECT at, action FROM audit WHERE id>? AND action IN ('name_blocked_email_sent',"
                         "'name_blocked_email_failed','name_blocked_email_skipped','name_blocked_email_gave_up') "
                         "ORDER BY id", (notice["id"],))
        if rows and rows[-1]["action"] == "name_blocked_email_skipped":
            # מנהל 771 (ℹ️ של 736): המייל דולג כי לא הייתה כתובת תשובות / ערוץ מייל. מה שחסר נוסף בינתיים ⇒
            # שולחים עכשיו (לא היה ניסיון ⇒ אין המתנה ליום הבא). עדיין חסר ⇒ שקט, בלי audit «דולג» נוסף.
            # כשל ספק בשליחה הזו נכנס למסלול הרגיל של 736 (פעם ביום, עד התקרה).
            if (valid_email(clean_email(self.s.email_reply_to or ""))
                    and getattr(self.sender, "email", None) is not None):
                return self._email_owner_name_blocked()
            return None
        if not rows or rows[-1]["action"] != "name_blocked_email_failed":
            return None
        fails = sum(1 for r in rows if r["action"] == "name_blocked_email_failed")
        if fails >= NAME_BLOCK_EMAIL_MAX_TRIES:
            self.audit("system", "name_blocked_email_gave_up", {"key": key, "tries": fails})
            return None
        last = _dt(rows[-1]["at"])
        if last is not None and last.date() >= self.clock().date():
            return None
        return self._email_owner_name_blocked()

    def _resolve_name_blocked_notice(self) -> None:
        rows = self.db.q("SELECT id, needs_owner FROM messages WHERE intent=? AND message_id LIKE 'name_blocked:%'",
                         (NAME_BLOCK_CARD,))
        if not rows:
            return
        for r in rows:   # המפתח משתחרר ⇒ אותו שם פסול שיחזור יתריע שוב
            self.db.x("UPDATE messages SET needs_owner=0, message_id=? WHERE id=?", (f"name_ok:{r['id']}", r["id"]))
        if any(r["needs_owner"] for r in rows):
            self.audit("system", "business_name_blocked_notice_resolved", {})

    def _email_owner_name_blocked(self) -> str:
        """מייל אחד לבעל העסק (כתובת התשובות), דרך send_owner (לא נספר כפנייה ללקוח; DryRunSender עד אישור ספק).
        **בלי שם העסק** — לא בנושא ולא בגוף: הוא הפסול. אין כתובת / אין ערוץ / כשל ספק ⇒ audit בלבד."""
        to = clean_email(self.s.email_reply_to or "")
        if not valid_email(to) or getattr(self.sender, "email", None) is None:
            self.audit("system", "name_blocked_email_skipped",
                       {"reason": "no_owner_address" if not valid_email(to) else "no_email_channel"})
            return "skipped"
        msg = Message("email", to,
                      "שלום,\n\n" + NAME_BLOCK_CARD_HE + "\n\n"
                      f"לכניסה: {self.s.public_base_url}/app/\n\n"
                      "המייל נשלח פעם אחת. הוא לא כולל את שם העסק ולא פרטי לקוחות.",
                      subject="גבי: ההודעות ללקוחות נעצרו — צריך לתקן את שם העסק")
        send = getattr(self.sender, "send_owner", None) or self.sender.send
        # שם השולח במייל (From) = שם העסק ⇒ במייל הזה בלבד הוא יוצא בלי שם תצוגה (כתובת בלבד), ומוחזר מיד אחריו
        adapter = self.sender.email
        had = getattr(adapter, "from_name", None)
        try:
            if had:
                adapter.from_name = ""
            mid = send(msg)
        except IntegrationError as e:
            self.audit("system", "name_blocked_email_failed", {"error": _audit_err(e)})
            return "failed"
        finally:
            if had:
                adapter.from_name = had
        self.audit("system", "name_blocked_email_sent", {"message": mid})
        return "sent"

    def _release_name_ack_holds(self) -> None:
        """טיוטות שהמתינו לאישור השם משתחררות (חוזרות לאישור רגיל) כשהשם כבר לא צריך אישור."""
        if not self.business_name_needs_ack():
            self.db.x("UPDATE reminders SET block_reason=NULL WHERE status='pending_approval' AND block_reason=?",
                      (BIZ_NAME_ACK,))

    # ---------- R5/H3: אימות שם השולח ב-SMS ----------
    def sender_verified(self) -> bool:
        """שם השולח הנוכחי ב-SMS אומת אצל הספק ⇔ השם שאומת == השם שמוגדר. החלפת שם ⇒ לא מאומת עד אימות חדש."""
        from . import settings_api
        return settings_api.sender_verified(self.s)

    def sender_status(self) -> str:
        """R5/H3 · מקור יחיד לסטטוס שם השולח במסך (team/spec-sms-sender-status.md):
        pending — השם לא אומת (או ריק): אין SMS, מייל במקום / המתנה + כרטיס.
        failed — השם סומן מאומת, אבל ספק ה-SMS דחה את **השם הזה** (דגל SENDER_REJECTED_KEY). **חוסם כמו pending**
                 (הכרעת Grok/בעלים 28.12): אין SMS, מייל במקום / המתנה + כרטיס.
        verified — מאומת ולא נדחה. failed ⇒ verified: סימון אימות מחדש (אחרי תיקון השם אצל הספק), או SMS שיצא.
        זול (O(1), מפתח אחד ב-business_settings) — נקרא בשער של כל הודעה."""
        if not self.sender_verified():
            return "pending"
        row = self.db.one("SELECT value FROM business_settings WHERE key=?", (SENDER_REJECTED_KEY,))
        try:
            rej = jsonsafe.loads(row["value"]) if row else None
        except (ValueError, TypeError, RecursionError):
            rej = {"name": self.s.sms_sender_id}   # דגל פגום ⇒ שמרני: נדחה (לא שולחים SMS בשם שאולי נדחה)
        if isinstance(rej, dict) and str(rej.get("name") or "").strip() == (self.s.sms_sender_id or "").strip():
            return "failed"
        return "verified"

    def sms_sender_ok(self) -> bool:
        """R5/H3: מותר לשלוח SMS בשם הנוכחי ⇔ sender_status == verified (pending וגם failed חוסמים)."""
        return self.sender_status() == "verified"

    def _note_sender_rejected(self) -> None:
        sid = (self.s.sms_sender_id or "").strip()
        self.db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE "
                  "SET value=excluded.value, updated_at=excluded.updated_at",
                  (SENDER_REJECTED_KEY, json.dumps({"name": sid, "at": _iso(self.clock())}), _iso(self.clock())))

    def _clear_sender_rejected(self, why: str) -> None:
        if self.db.update("DELETE FROM business_settings WHERE key=?", (SENDER_REJECTED_KEY,)):
            self.audit("system", "sms_sender_rejection_cleared", {"why": why})

    def mark_sender_verified(self, name: str | None, actor: str = "system") -> bool:
        """רישום השם שאומת אצל ספק ה-SMS (None/"" ⇒ אף שם). מוק עד שיש לספק API אימות (מסמך 019 — ממתין למאיר).
        **לא חשוף לבעל העסק** (סימון עצמי היה עוקף את השער): קונפיג (SMS_SENDER_VERIFIED) / בדיקת ספק / תפעול."""
        from . import settings_api
        v = (name or "").strip()
        self.s = replace(self.s, sms_sender_verified=v)
        settings_api.save_overrides(self.db, self.s, ["sms_sender_verified"], _iso(self.clock()))
        self.audit(actor, "sms_sender_verified_set", {"name": v})
        self._clear_sender_rejected("reverified")   # סימון מחדש = השם תוקן/אושר אצל הספק
        self._sync_sender_holds()
        return self.sms_sender_ok()

    def _sender_card_key(self) -> str:
        k = "sender_unverified:" + hashlib.sha256(str(self.s.sms_sender_id).encode()).hexdigest()[:16]
        return k + (":failed" if self.sender_status() == "failed" else "")

    def _sync_sender_holds(self) -> int:
        """אומת (או שאין ערוץ SMS) ⇒ טיוטות שהמתינו בגלל השם / שהועברו למייל בגללו מבוטלות — התכנון בונה אותן מחדש
        באותה רשומה, עם SMS — והכרטיס יורד. לא אומת ⇒ יש טיוטות ממתינות ⇒ כרטיס אחד לבעלים (פעם אחת לכל שם)."""
        if self.sms_sender_ok() or "sms" not in self.s.channels:
            n = self.db.update("UPDATE reminders SET status='cancelled' WHERE status='pending_approval' "
                               "AND block_reason IN (?,?)", (SENDER_UNVERIFIED, SENDER_FALLBACK))
            if n:
                self.audit("system", "sms_sender_holds_released", {"reminders": n})
            for r in self.db.q("SELECT id FROM messages WHERE intent=? AND message_id LIKE 'sender_unverified:%'",
                               (SENDER_CARD,)):
                self.db.x("UPDATE messages SET needs_owner=0, message_id=? WHERE id=?",
                          (f"sender_ok:{r['id']}", r["id"]))
            return n
        key = self._sender_card_key()
        for r in self.db.q("SELECT id FROM messages WHERE intent=? AND message_id LIKE 'sender_unverified:%' "
                           "AND message_id!=?", (SENDER_CARD, key)):   # שם קודם הוחלף ⇒ הכרטיס שלו לא נכון עוד
            self.db.x("UPDATE messages SET needs_owner=0, message_id=? WHERE id=?", (f"sender_old:{r['id']}", r["id"]))
        held = self.db.one("SELECT COUNT(*) n FROM reminders WHERE status='pending_approval' AND block_reason=?",
                           (SENDER_UNVERIFIED,))["n"]
        if not held or self.db.one("SELECT 1 FROM messages WHERE intent=? AND message_id=?", (SENDER_CARD, key)):
            return 0
        what = ("נדחה אצל ספק ה-SMS. בדקו שהשם רשום אצל הספק בדיוק כך, או החליפו שם" if key.endswith(":failed")
                else "עוד לא אומת אצל ספק ה-SMS")
        body = (f"שם השולח ב-SMS ({self.s.sms_sender_id}) {what}, ולכן גבי לא שולחת SMS ללקוחות. "
                "לקוחות עם מייל תקין מקבלים את התזכורת במייל. "
                f"ללקוחות בלי מייל תקין התזכורות ממתינות (כרגע {held}). הוסיפו להם מייל, או המתינו לאימות השם — "
                "אחרי האימות התזכורות ייבנו מחדש עם SMS.")
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(NULL,'system','owner',?,?,1,?,?)", (body, SENDER_CARD, key, _iso(self.clock())))
        self.audit("system", "sms_sender_unverified_notice", {"held": held})
        return 0

    def adopt_source_business_name(self) -> str | None:
        """מנהל 565 (הכרעת Grok): ברירת המחדל לשם שנשלח ללקוח = השם בפרופיל העסק במערכת החשבוניות.
        רק כששם העסק לא נערך ידנית בהגדרות. שם מהפרופיל שנכשל בבדיקות הקשות (קישור/תווים בלתי-נראים/התחזות)
        — לא נלקח. נראה פרסומי ⇒ נלקח, והטיוטות ממתינות לאישור חד-פעמי (כמו שם ידני). כשל ⇒ שקט, לא מפיל סנכרון."""
        from . import settings_api
        get = getattr(self.gi, "business_profile", None)
        if get is None or settings_api.name_source(self.db) == "manual":
            return None
        try:
            name = " ".join(str(get().get("name") or "").split())
        except Exception:   # noqa: BLE001 — נתיב לא מאומת (לאמת); לא מפילים סנכרון
            return None
        if not name or name == self.s.business_name:
            return None
        try:
            data = settings_api.SettingsIn.model_validate({"business_name": name})
        except Exception:   # noqa: BLE001 — שם מהפרופיל שלא עובר את הבדיקות הקשות
            self.audit("system", "business_name_profile_rejected", {"len": len(name)})
            return None
        new, keys = settings_api.apply(self.s, data)
        settings_api.save_overrides(self.db, new, keys, _iso(self.clock()))
        settings_api.save_name_source(self.db, self.s.source_system, _iso(self.clock()))
        self.s = new
        if not self._custom_sender:
            self.sender = build_dry_sender(new) if not self.sender.sent else _rebuild_keep_log(self.sender, new)
        self.audit("system", "business_name_from_source", {"source": self.s.source_system,
                                                            "needs_ack": self.business_name_needs_ack()})
        return name

    def notify_owner_sensitive(self, text: str, actor: str) -> None:
        """critic סבב 73: פעולה רגישה שאינה הגדרה (ניתוק אורביט) ⇒ אותה הודעה לבעל העסק כמו settings_changed,
        **עם המשנה ב-message_id** (הפעלה 199) — מי שניתק לא סוגר בעצמו את ההתראה."""
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(NULL,'system','owner',?,'settings_changed',1,?,?)",
                  (text, f"settings_changed:{actor}", _iso(self.clock())))

    _SENSITIVE_SETTINGS = {"payment_link": "קישור התשלום", "payment_provider": "ספק התשלום",
                           "email_reply_to": "כתובת התשובה (Reply-To)", "sms_sender_id": "שם השולח ב-SMS",
                           "business_name": "שם העסק"}
    # מבקר 192: שדות שרק בעל העסק משנה (הרגישים + מקור הנתונים + זהות העסק)
    _OWNER_ONLY_LABELS = {**_SENSITIVE_SETTINGS, "source_system": "מקור הנתונים",
                          "owner_name": "שם בעל העסק", "vat_id": "מספר עוסק/ח.פ."}

    def _notify_sensitive_settings(self, old_s: Settings, new: Settings, actor: str) -> None:
        """critic סבב 72: אין תפקידים — כל עובד מחובר יכול לשנות את קישור התשלום (לעמוד שלו אצל אותו ספק) או את
        Reply-To. ה-audit רשם רק שמות שדות ובעל העסק לא ידע. עכשיו: ישן→חדש ומי ב-audit, והודעה אחת לבעל העסק."""
        changed = [(k, getattr(old_s, k), getattr(new, k)) for k in self._SENSITIVE_SETTINGS
                   if getattr(old_s, k) != getattr(new, k)]
        for k, a, b in changed:
            # מבקר 577 · ZZZZZZZZZZZZ: audit שורד wipe ⇒ כתובת מייל נרשמת מסוכה (דומיין + גיבוב), לא גולמית
            self.audit(actor, "settings_sensitive_changed", {"field": k, "from": _audit_addr(a), "to": _audit_addr(b)})
        if changed:
            lines = "; ".join(f"{self._SENSITIVE_SETTINGS[k]}: «{a or '—'}» ⇒ «{b or '—'}»" for k, a, b in changed)
            # הפעלה 199: מי ששינה נשמר ב-message_id ⇒ owner_message_done לא נותן לו לסמן «טופל» בעצמו
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                      "created_at) VALUES(NULL,'system','owner',?,'settings_changed',1,?,?)",
                      (f"הגדרות רגישות שונו על ידי {self.alert_actor_he(actor)}: {lines}. אם לא אתם שיניתם — בדקו מיד.",
                       f"settings_changed:{actor}", _iso(self.clock())))
            self._email_owner_settings_changed(old_s, actor, lines)

    def _email_owner_settings_changed(self, old_s: Settings, actor: str, lines: str) -> None:
        """הפעלה 200 («הבא» 2 מ-199): ההתראה בתיבה המשותפת היא רשת ביטחון **בתוך** המערכת — מי שגנב סשן רואה
        אותה ויכול לחכות. עכשיו גם מייל לבעל העסק, לכתובת ה-Reply-To **הקודמת** (לפני השינוי): אם התוקף החליף את
        Reply-To לכתובת שלו, ההתראה עדיין מגיעה לבעלים האמיתי — ולעולם לא לכתובת החדשה. השליחה דרך self.sender
        (DryRunSender עד אישור ספק). אין כתובת / אין ערוץ מייל / כשל ספק ⇒ audit בלבד, השמירה לא נכשלת."""
        to = clean_email(old_s.email_reply_to or "")
        if not valid_email(to) or getattr(self.sender, "email", None) is None:
            self.audit("system", "settings_changed_email_skipped",
                       {"reason": "no_owner_address" if not valid_email(to) else "no_email_channel"})
            return
        who = self.alert_actor_he(actor)   # מנהל 470: שם, לא user:N
        msg = Message("email", to,
                      f"שלום,\n\nבמערכת גבי של {old_s.business_name} שונו הגדרות רגישות על ידי {who}:\n{lines}\n\n"
                      "אם לא אתם שיניתם — היכנסו מיד, החזירו את הערכים והחליפו סיסמאות.\n"
                      "ההודעה נשלחה לכתובת התשובות שהייתה מוגדרת לפני השינוי.",
                      subject=f"גבי: שינוי בהגדרות רגישות ({old_s.business_name})")
        # הפעלה 203: דרך send_owner ⇒ לא נספר במונה «מיילים שנשלחו» (פניות ללקוחות). sender מותאם בלי
        # send_owner ⇒ send רגיל, כמו קודם
        send = getattr(self.sender, "send_owner", None) or self.sender.send
        try:
            mid = send(msg)
        except IntegrationError as e:
            self.audit("system", "settings_changed_email_failed", {"to": _audit_addr(to), "error": _audit_err(e)})
            return
        self.audit("system", "settings_changed_email_sent", {"to": _audit_addr(to), "message": mid})

    # ---------- התראת מייל לבעלים על כרטיס דחוף (מבקר סבב 99 🟡) ----------
    URGENT_EMAIL_MIN_GAP = timedelta(minutes=30)   # throttle: לכל היותר מייל אחד בחצי שעה
    URGENT_EMAIL_DAY_MAX = 8                       # ותקרה יומית (ספאם לבעלים = הוא יפסיק לקרוא)
    _URGENT_KIND = {"distress": "מצוקה", "minor": "ייתכן שקטין", "legal": "פנייה משפטית",
                    "dispute": "מחלוקת על החוב", "opt_out": "בקשת הסרה", "wrong_person": "מספר שגוי",
                    # מנהל 243: מצבים שהמנוע מסווג cant_pay + תג (עקבי עם 14 מקרי evals) — בלי זה המייל אמר רק
                    # «הודעה דחופה» על חדלות פירעון/פטירה/אשפוז. קטגוריה בלבד, בלי פרטי לקוח.
                    "insolvency": "הליך חדלות פירעון / פשיטת רגל", "deceased": "דיווח על פטירה",
                    "sensitive": "מצב רגיש (מחלה/אשפוז/אבל)",
                    # מנהל 861 (משפט G-1): «אל תפנו אליי» מסויג מכתובת של כמה לקוחות — כרטיס שיוך דחוף
                    "soft_no_contact": "בקשה שלא יפנו (מכתובת של כמה לקוחות)"}

    def email_owner_urgent(self, intent: str, *, unmatched: bool | str = False, auto_replied: bool = False,
                           force: bool = False) -> str:
        """כרטיס דחוף (מצוקה/קטין/מחלוקת/משפטי/הסרה) ⇒ מייל קצר לבעל העסק מחוץ לאפליקציה, כדי שאדם במצוקה
        יקבל מענה אנושי גם אם בעל העסק לא נכנס היום. **בלי טקסט הלקוח, בלי שם, בלי טלפון, בלי סכום** — רק
        סוג הפנייה, כמה כרטיסים דחופים ממתינים, וקישור כניסה. throttle: 30 דק׳ + 8 ביום; פנייה שנבלעה
        בהגבלה נספרת במייל הבא (המונה = כל הכרטיסים הדחופים הפתוחים). דרך self.sender (DryRunSender עד אישור
        ספק) ו-send_owner (לא נספר כפנייה ללקוח). מחזיר: sent / throttled / skipped / failed."""
        kind = self._URGENT_KIND.get(intent, "הודעה דחופה")
        to = clean_email(self.s.email_reply_to or "")
        if not valid_email(to) or getattr(self.sender, "email", None) is None:
            self.audit("system", "urgent_owner_email_skipped",
                       {"intent": intent, "reason": "no_owner_address" if not valid_email(to)
                        else "no_email_channel"})
            return "skipped"
        now = self.clock()
        sent = [_dt(r["at"]) for r in self.db.q(
            # RRRRRRR: julianday ⇒ חלון 24 השעות נכון גם בלילה של מעבר השעון (at עם היסט +03:00/+02:00)
            "SELECT at FROM audit WHERE action='urgent_owner_email_sent' AND julianday(at)>=julianday(?) "
            "ORDER BY id DESC",
            (_iso(now - timedelta(days=1)),))]
        # force (סיכון אובדני, Grok 5.12.2026): ההתראה לא נבלעת ב-throttle — כל מקרה כזה מגיע לבעל העסק מיד
        throttled = (sent and now - sent[0] < self.URGENT_EMAIL_MIN_GAP) or len(sent) >= self.URGENT_EMAIL_DAY_MAX
        if throttled and not force:
            self.audit("system", "urgent_owner_email_throttled", {"intent": intent})
            return "throttled"
        waiting = self._open_urgent_count()   # מנהל 653: כולל כרטיסי שולח לא משויך/משותף (לא +1 קבוע)
        msg = Message("email", to,
                      f"שלום,\n\nבמערכת גבי של {self.s.business_name} מחכה פנייה דחופה של לקוח ({kind}).\n"
                      f"כרטיסים דחופים שממתינים לכם עכשיו: {waiting}.\n\n"
                      + (  # החלטה 5 (18.11): כתובת משותפת לכמה לקוחות — כרטיס אחד, בלי שיוך אוטומטי
                          "הפנייה הגיעה מכתובת/מספר המשותפים לכמה לקוחות, ולכן לא שויכה אוטומטית לאף אחד מהם. "
                          "בכרטיס מופיעים כל הלקוחות המקושרים — בחרו למי היא שייכת. אף תשובה לא נשלחת בלי "
                          "אישורכם.\n" if unmatched == "shared" else
                          # critic סבב 126: שולח שלא משויך ללקוח ⇒ אין תזכורות שנעצרו
                          "הפנייה הגיעה מכתובת/מספר שלא משויכים לאף לקוח, ולכן התזכורות לא נעצרו אוטומטית — "
                          "כדאי לבדוק למי היא שייכת.\n" if unmatched else
                          # critic סבב 152: safe_auto ⇒ אישור (למשל הסרה) כבר יצא ללקוח — לא לטעון «לא נשלחת»
                          "התזכורות האוטומטיות ללקוח הזה כבר נעצרו. אישור קצר נשלח ללקוח אוטומטית (מצב תשובות "
                          "מידע אוטומטיות); כל תשובה נוספת ממתינה לאישורכם.\n" if auto_replied else
                          "התזכורות האוטומטיות ללקוח הזה כבר נעצרו. התשובה ממתינה לכם, ואף הודעה לא נשלחת בלי "
                          "אישורכם.\n")
                      # critic סבב 127: /ui לא מציג הודעות משולח לא משויך — רק /app/ (הודעות מערכת)
                      + f"לכניסה: {self.s.public_base_url}{'/app/' if unmatched else '/ui'}\n\n"
                      "מטעמי פרטיות, המייל לא כולל את תוכן ההודעה ולא פרטי לקוח.",
                      subject=f"גבי: פנייה דחופה ממתינה לטיפולכם ({self.s.business_name})")
        send = getattr(self.sender, "send_owner", None) or self.sender.send
        try:
            mid = send(msg)
        except IntegrationError as e:
            self.audit("system", "urgent_owner_email_failed", {"intent": intent, "error": _audit_err(e)})
            return "failed"
        self.audit("system", "urgent_owner_email_sent", {"intent": intent, "waiting": waiting,
                                                          "message": mid})
        return "sent"

    def _flush_urgent_owner_email(self) -> str | None:
        """critic סבב 102: כרטיס דחוף שנבלע ב-throttle «נספר במייל הבא» — אבל בלי כרטיס דחוף נוסף אין מייל הבא.
        dispatch (ה-cron) שולח מייל השלמה כשהיה throttle אחרי המייל האחרון ועדיין יש כרטיס דחוף/התראה פתוח
        שנוצר אחרי המייל האחרון. אותו throttle, אותו נוסח בלי טקסט לקוח."""
        # מבקר 432 · RRRRRRR: `at` = מחרוזת בשעון ישראל **עם היסט** (+03:00/+02:00). בלילה של המעבר לשעון חורף הסדר
        # הלקסיקלי הפוך מהזמן ⇒ «האחרון» לפי id (היומן append-only), והשוואות זמן ב-julianday (מנרמל ל-UTC)
        sent_row = self.db.one("SELECT id, at FROM audit WHERE action='urgent_owner_email_sent' "
                               "ORDER BY id DESC LIMIT 1")
        thr_row = self.db.one("SELECT id FROM audit WHERE action='urgent_owner_email_throttled' "
                              "ORDER BY id DESC LIMIT 1")
        last_sent = sent_row["at"] if sent_row else None
        if not thr_row or (sent_row and thr_row["id"] <= sent_row["id"]):
            return None
        # בתוך חלון ה-throttle / מעבר לתקרה ⇒ לא קוראים (אחרת כל ריצת cron מוסיפה audit «throttled»)
        now = self.clock()
        if last_sent and now - _dt(last_sent) < self.URGENT_EMAIL_MIN_GAP:
            return None
        if self.db.one("SELECT COUNT(*) n FROM audit WHERE action='urgent_owner_email_sent' "
                       "AND julianday(at)>=julianday(?)",
                       (_iso(now - timedelta(days=1)),))["n"] >= self.URGENT_EMAIL_DAY_MAX:
            return None
        from app.inbox import _URGENT_OWNER_ALERT
        try:
            rows = self.db.q("SELECT intent, escalate, created_at FROM drafts WHERE status IN "
                             "('pending_approval','needs_owner') AND (?='' OR julianday(created_at)>julianday(?))",
                             (last_sent or "", last_sent or ""))
        except sqlite3.OperationalError:
            return None
        if not any(r["escalate"] == "urgent" or r["intent"] in _URGENT_OWNER_ALERT for r in rows) \
                and not self._open_urgent_orphans(last_sent):   # מנהל 653: גם כרטיס דחוף בלי לקוח שנבלע ב-throttle
            return None
        return self.email_owner_urgent("pending")

    def _open_urgent_count(self) -> int:
        """מבקר 290🟡: אותו קריטריון כמו המייל עצמו (inbox: escalate=urgent **או** כוונה ב-_URGENT_OWNER_ALERT)
        וכמו _flush_urgent_owner_email — אחרת «הסר» (טיוטת אישור escalate='none') שלח «כרטיסים דחופים: 0»."""
        from app.inbox import _URGENT_OWNER_ALERT
        kinds = json.dumps(sorted(_URGENT_OWNER_ALERT))   # SQL קבוע (test_no_dynamic_sql) — רשימה כ-JSON
        try:
            n = self.db.one("SELECT COUNT(*) n FROM drafts WHERE status IN ('pending_approval','needs_owner') "
                            "AND (escalate='urgent' OR intent IN (SELECT value FROM json_each(?)))",
                            (kinds,))["n"]
        except sqlite3.OperationalError:
            n = 0
        return n + self._open_urgent_orphans()

    # מנהל 653 (מבקר 422 · CCCCCCC): מצוקה/קטין/משפטי/מחלוקת מטלפון משותף או ממספר זר ⇒ אין שורת drafts, רק
    # כרטיס `messages` (customer_id NULL). קודם המייל הדחוף הוסיף +1 «לאירוע הזה» בלבד, וסיכום הבוקר / הרצועה
    # «תשובות ממתינות» אמרו 0 — סתירה בכרטיס הרגיש. עכשיו מקור אחד: כרטיס פתוח (needs_owner=1) נספר עד שמשויך/טופל.
    URGENT_ORPHAN_CARDS = ("unknown_sender_urgent", "shared_contact_urgent")   # = web URGENT_ORPHANS

    def _open_urgent_orphans(self, since: str | None = None) -> int:
        kinds = json.dumps(list(self.URGENT_ORPHAN_CARDS))
        return self.db.one("SELECT COUNT(*) n FROM messages WHERE needs_owner=1 AND customer_id IS NULL "
                           "AND direction='in' AND intent IN (SELECT value FROM json_each(?)) "
                           "AND (?='' OR julianday(created_at)>julianday(?))",   # RRRRRRR: לא השוואת מחרוזות עם היסט
                           (kinds, since or "", since or ""))["n"]

    # ---------- audit ----------
    def audit(self, actor: str, action: str, detail: Any = None) -> None:
        self.db.x("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                  (_iso(self.clock()), actor, action,
                   json.dumps(detail, ensure_ascii=False) if detail is not None else None))

    # ---------- תיעוד גישה (תקנות אבטחת מידע) ----------
    def log_access(self, actor: str, method: str, route: str, path: str) -> None:
        self.db.x("INSERT INTO access_log(at,actor,method,route,path) VALUES(?,?,?,?,?)",
                  (_iso(self.clock()), actor, method, route, path[:300]))

    # ---------- sync ----------
    @staticmethod
    def customer_key(inv: Invoice) -> str:
        """ממצא מבקר 2.0.2: לקוחות בלי מזהה ובלי טלפון התמזגו ל-"phone:" ⇒ חוב של א' למייל של ב'.
        סדר: מזהה GI ⇒ מייל ⇒ טלפון מנורמל ⇒ מזהה המסמך. לעולם לא ריק ולא משותף בטעות."""
        if inv.client_external_id:
            return inv.client_external_id
        if valid_email(inv.client_email):
            return "email:" + inv.client_email.strip().lower()
        norm = normalize_il_phone(inv.client_phone)
        if norm:
            return "phone:" + norm
        return "doc:" + inv.external_id

    @staticmethod
    def _norm_name(name: str | None) -> str:
        # הפעלה 115: אותו ניקוי כמו בתזכורת — "\\u200fדוד כהן" ו-"None" לא מפצלים לקוח בשקר
        return clean_client_name(name)

    def _customer_key_db(self, inv: Invoice) -> str:
        """critic סבב 26 (2.11): בלי מזהה לקוח, המפתח הוא מייל/טלפון — ושני אנשים שונים עם אותו
        טלפון (משפחה, משרד) התמזגו: השם נדרס והתזכורת המאוחדת חשפה את החוב של אחד לשני. עכשיו: אם
        כבר קיים לקוח במפתח הזה **בשם אחר** ⇒ מפתח נפרד לפי השם, והודעה אחת לבעל העסק. אותו שם (גם
        עם רווחים שונים) או לקוח קיים בלי שם ⇒ אותו מפתח, כך שמיפויים קיימים לא זזים."""
        key = self.customer_key(inv)
        if inv.client_external_id or key.startswith("doc:"):
            return key
        name = self._norm_name(inv.client_name)
        row = self.db.one("SELECT name FROM customers WHERE external_id=?", (key,))
        if row is None and inv.external_id.startswith("csv:"):
            api = self._api_customer_for_csv(key, name)
            if api is not None:
                return api
        if row is None or not name or not self._norm_name(row["name"]) \
                or self._norm_name(row["name"]) == name:
            return key
        alt = f"{key}|name:{name}"
        same = self._same_contact_by_name(key, name)
        if same is not None:
            return same
        renamed = self._renamed_owner(inv, key)
        if renamed is not None:
            return renamed
        if not self.db.one("SELECT 1 FROM customers WHERE external_id=?", (alt,)):
            maybe_rename = self._owned_by_same_contact(inv, key)
            is_csv = inv.external_id.startswith("csv:")
            body = (shared_split_rename_plan_text(inv.number) if maybe_rename and not is_csv
                    and self._invoice_in_live_plan_by_ext(inv.external_id)     # מנהל 397
                    else shared_split_rename_text(inv.number, csv=is_csv) if maybe_rename
                    else f"חשבונית {inv.number}: שני לקוחות בשמות שונים עם אותו טלפון/מייל ובלי מזהה לקוח נשמרו "
                         "כלקוחות נפרדים (לא מאחדים חובות של אנשים שונים). אם זה אותו אדם — אחדו את השם "
                         "במערכת החשבוניות.")
            # מנהל 394: לכרטיס «אולי שינוי שם?» — מזהה החשבונית (פנימי, בלי PII) ב-payload, כדי שירד אחרי האיחוד
            ref = self.db.one("SELECT id, customer_id FROM invoices WHERE external_id=?",
                              (inv.external_id,)) if maybe_rename else None
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                      "message_id,created_at,payload) VALUES(NULL,'system','owner',?,'shared_contact',1,?,?,?)",
                      (body, "shared:" + hashlib.sha256(alt.encode()).hexdigest()[:24], _iso(self.clock()),
                       json.dumps({"rename_invoice": ref["id"], "from_customer": ref["customer_id"]}) if ref else None))
            self.audit("system", "shared_contact_split", {"maybe_rename": True} if maybe_rename else {})
        return alt

    def _api_customer_for_csv(self, key: str, name: str) -> str | None:
        """מנהל 497 (מבקר 312🟡 U): אחרי מעבר API ⇒ CSV שורה בקובץ (בלי מזהה לקוח) קיבלה מפתח `phone:…`/`email:…`
        ו«דנה» של ה-API (`cl1`) התפצלה ללקוח חדש — ההתכתבות נשארה אצל הישן, וייצוא בקשת העיון (סעיף 13) של לקוח
        החשבונית יצא חלקי. עכשיו: כשאין עדיין לקוח במפתח הקשר הזה, ויש **בדיוק** לקוח API אחד באותו טלפון/מייל
        **ובאותו שם** — זה אותו אדם ⇒ אותו לקוח (כמו ששני חשבוניות באותו טלפון ובאותו שם מתאחדות היום).
        שם אחר / כמה מועמדים / בלי שם ⇒ ללא שינוי (הפיצול הבטוח של critic 26). עסק CSV בלבד ⇒ אין לקוחות API
        ⇒ ביט-זהה. האינדקס נבנה פעם אחת לייבוא."""
        if not name:
            return None
        idx = getattr(self, "_api_contact_idx", None)
        if idx is None:
            idx = {}
            for c in self.db.q("SELECT external_id, name, phone, email, blocked_phone, blocked_email FROM customers "
                               "WHERE external_id NOT LIKE 'phone:%' AND external_id NOT LIKE 'email:%' "
                               "AND external_id NOT LIKE 'doc:%' AND external_id NOT LIKE 'csv:%'"):
                cname = self._norm_name(c["name"])
                if not cname:
                    continue
                keys = set()
                ph = normalize_il_phone(c["phone"] or "")
                if ph and ph != normalize_il_phone(c["blocked_phone"] or ""):
                    keys.add("phone:" + ph)
                em = (c["email"] or "").strip().lower()
                if valid_email(em) and em != (c["blocked_email"] or "").strip().lower():
                    keys.add("email:" + em)
                for k in keys:
                    idx.setdefault((k, cname), []).append(c["external_id"])
            self._api_contact_idx = idx
        hits = idx.get((key, name), [])
        if len(hits) != 1:
            return None
        if not getattr(self, "_api_join_noted", False):
            self._api_join_noted = True     # פעם אחת לייבוא — לא שורת יומן לכל שורה בקובץ
            self.audit("system", "csv_joined_api_customer", {})
        return hits[0]

    def _owned_by_same_contact(self, inv: Invoice, key: str) -> bool:
        """מנהל 388: החשבונית **כבר רשומה** אצל לקוח באותו טלפון/מייל (בשם אחר) — כלומר הפיצול נבע מייבוא
        חלקי/שיוך שבו רק חלק מהחשבוניות הגיעו בשם החדש (383). זה יכול להיות שינוי שם אמיתי שלא הגיע לכל
        החשבוניות, ולכן הכרטיס שואל «אולי שינוי שם?» ואומר מה לעשות בכל מקרה. חשבונית חדשה ⇒ False (נוסח 26)."""
        cur = self.db.one("SELECT c.external_id FROM invoices i JOIN customers c ON c.id=i.customer_id "
                          "WHERE i.external_id=?", (inv.external_id,))
        ext = (cur["external_id"] or "") if cur else ""
        return bool(ext) and (ext == key or ext.startswith(key + "|name:"))

    def _same_contact_customers(self, key: str) -> list:
        return self.db.q("SELECT id, name, external_id FROM customers WHERE external_id=? "
                         "OR substr(external_id, 1, ?)=?", (key, len(key) + 6, key + "|name:"))

    def _same_contact_by_name(self, key: str, name: str) -> str | None:
        """לקוח קיים באותו טלפון/מייל שזה שמו **הנוכחי** (גם אם המפתח שלו נגזר משם קודם — מנהל 382)."""
        for c in self._same_contact_customers(key):
            if self._norm_name(c["name"]) == name:
                return c["external_id"]
        return None

    def _renamed_owner(self, inv: Invoice, key: str) -> str | None:
        """מנהל 382: שם בלבד השתנה בקובץ (תיקון כתיב / «בע״מ» / שם מלא) — אותה חשבונית, אותו טלפון/מייל.
        אותו מסמך = אותו חייב ⇒ אותו לקוח (השם מתעדכן ב-upsert), לא «שני אנשים באותו טלפון» (critic 26):
        בלי לקוח-רפאים, בלי ביטול התזכורת הממתינה (contact_changed) ובלי כרטיס shared_contact שגוי.
        רק כשהבעלים הנוכחי של החשבונית הוא באותו מפתח קשר; חשבונית חדשה בשם אחר ⇒ ללא שינוי (פיצול)."""
        cur = self.db.one("SELECT c.external_id FROM invoices i JOIN customers c ON c.id=i.customer_id "
                          "WHERE i.external_id=?", (inv.external_id,))
        if cur is None:
            return None
        ext = cur["external_id"] or ""
        if (ext == key or ext.startswith(key + "|name:")) and self._only_debts_renamed(inv, ext):
            self.audit("system", "csv_customer_renamed" if inv.external_id.startswith("csv:")
                       else "customer_renamed", {})
            return ext
        return None

    def _only_debts_renamed(self, inv: Invoice, ext: str) -> bool:
        """מנהל 383 (ביקורת 223): «שינוי שם» רק כשאין ללקוח חשבונית פתוחה **אחרת** שנשארת תחת השם הישן.
        לקוח עם 7001+7002 שרק 7002 הגיעה בשם חדש («שרה לוי») = שיוך מחדש לאדם אחר באותו טלפון, לא שינוי שם —
        אחרת כל הלקוח הופך ל«שרה» והתזכורת שלה מפרטת גם את החוב של דויד (חשיפה). חשבונית אחרת נחשבת «מאושרת»
        רק אם הגיעה באותו ייבוא (`_batch_names`) באותו שם חדש. ספק ⇒ פיצול + כרטיס (הכיוון הבטוח)."""
        name = self._norm_name(inv.client_name)
        batch = getattr(self, "_batch_names", None) or {}
        for r in self.db.q("SELECT i.external_id FROM invoices i JOIN customers c ON c.id=i.customer_id "
                           "WHERE c.external_id=? AND i.status='open' AND i.external_id<>?",
                           (ext, inv.external_id)):
            if batch.get(r["external_id"]) != name:
                return False
        return True

    def ingest(self, invoices: list[Invoice], *, source: str = "api",
               full: bool = True, review: list[tuple[Invoice, str]] = (),
               provider: str | None = None) -> dict[str, int]:
        """upsert. full=True (סנכרון API מלא): חשבונית פתוחה שנעלמה ⇒ נסגרה ⇒ ביטול תזכורות.
        ייבוא CSV חלקי (full=False) לא סוגר חשבוניות שלא הופיעו בקובץ.
        review (ממצא 2.16): זיכוי/המרה שלא שויכו בביטחון ⇒ הלקוח מושהה לבדיקת בעל העסק."""
        # critic סבב 38: טרנזקציה אחת — commit לכל שורה עלה 7 שנ׳ ל-5,000 בדיסק, וסנכרון שנפל באמצע
        # השאיר חלק מהחשבוניות מעודכנות. עכשיו: הכול או כלום (והרבה יותר מהר).
        with self.db.batch():
            plan_before = self._plan_amounts_snapshot()
            out = self._ingest_rows(invoices, source=source, full=full, review=review,
                                    provider=provider)
            self._note_plan_raises(plan_before, csv=source == "csv")
            self._rebuild_pending_on_amount_drift()
            self._resolve_rename_cards()   # מנהל 394
            return out

    def _rebuild_pending_on_amount_drift(self) -> None:
        """הפעלה 153: סכום שהשתנה במקור בזמן שהתזכורת **ממתינה לאישור**. עד כאן הנוסח נשאר על הסכום הישן
        (3,450.50 ₪) בזמן שכותרת התצוגה המקדימה כבר הציגה את החדש (3,600.50 ₪); בעל העסק אישר את הנוסח הישן,
        והשליחה סירבה והחזירה לאישור (שום דבר שגוי לא יצא, אבל האישור התבזבז). עכשיו הנוסח נבנה מחדש כבר
        בסנכרון. רק כשכל החשבוניות שבהודעה פתוחות; סגירה/הצטרפות מטופלות במסלולים הקיימים. תזכורת מאושרת
        לא משתנה כאן: היא נבדקת מול המקור רגע לפני השליחה (_refresh_before_send)."""
        for r in self.db.q("SELECT * FROM reminders WHERE status='pending_approval' "
                           "AND amount_agorot IS NOT NULL"):
            ids = self.reminder_invoice_ids(r["id"]) or [r["invoice_id"]]
            invs = [self.db.one("SELECT * FROM invoices WHERE id=?", (i,)) for i in ids]
            if any(i is None or i["status"] != "open" for i in invs):
                continue
            if sum(i["amount_agorot"] for i in invs) != r["amount_agorot"]:
                self._rebuild_for_amount(r, invs)

    def _ingest_rows(self, invoices: list[Invoice], *, source: str, full: bool,
                     review: list[tuple[Invoice, str]], provider: str | None) -> dict[str, int]:
        now = _iso(self.clock())
        seen: set[str] = set()
        no_id = 0
        # מנהל 383: שמות החשבוניות בייבוא הזה — להבחין בין שינוי שם (כל חשבוניות הלקוח בשם החדש) לשיוך מחדש
        self._batch_names = {i.external_id: self._norm_name(i.client_name) for i in invoices
                             if i.status == 0 and i.amount_agorot > 0}
        self._api_contact_idx = None   # מנהל 497
        self._api_join_noted = False
        marked_open: list[dict] = []   # מנהל 763
        for inv in invoices:
            if _missing_doc_id(inv.external_id):
                # critic סבב 43: מסמך בלי מזהה (id=null ב-GI, doc_uuid חסר ב-EZcount) ⇒ "" / "ezcount:" /
                # "ezcount:None" — ושני כאלה התמזגו לחשבונית אחת. בלי מזהה אין רענון מהמקור (ר-4) ⇒ מדלגים.
                no_id += 1
                continue
            if inv.status != 0 or inv.amount_agorot <= 0:
                continue   # ממצא 2.10: רק «פתוח» עם יתרה חיובית הוא חוב
            if not self._merge_csv_twin(inv, source):
                continue
            seen.add(inv.external_id)
            cust_ext = self._customer_key_db(inv)
            # מנהל 658 (מבקר 426 · KKKKKKK): הפרטים לפני העדכון — כדי לזהות טלפון/מייל **חדש** מהמקור
            prev_contact = self.db.one("SELECT phone, email FROM customers WHERE external_id=?", (cust_ext,))
            self.db.x(
                "INSERT INTO customers(external_id,name,phone,email) "
                "VALUES(?,?,?,?) ON CONFLICT(external_id) DO UPDATE SET "
                # הפעלה 115: שם ריק/ממלא-מקום ("None") לא מוחק שם אמיתי שכבר ידוע
                "name=COALESCE(NULLIF(excluded.name,''), customers.name), "
                # ר-3: טלפון/מייל שסומנו «מספר שגוי» לא חוזרים, גם אם עדיין רשומים בחשבונית ירוקה
                "phone=CASE WHEN customers.blocked_phone=excluded.phone THEN NULL "
                "ELSE excluded.phone END, "
                "email=CASE WHEN customers.blocked_email=excluded.email THEN NULL "
                "ELSE excluded.email END",
                (cust_ext, clean_client_name(inv.client_name), inv.client_phone, inv.client_email))
            cid = self.db.one("SELECT id FROM customers WHERE external_id=?", (cust_ext,))["id"]
            if prev_contact is not None:
                self._wrong_number_new_contact(cid, prev_contact)
            elif restore_guard.pending_hold_apply(self.db.conn, cust_ext, cid):   # מנהל 663 (מבקר 431 QQQQQQQ)
                self.db.conn.commit()
                self.audit("system", "restore_hold_pending_applied", {"customer": cid})
            reopened = None
            was_open = None
            if source != "csv":
                # מנהל 763 (מבקר 326ℹ️): «שולם» ידני שהמקור עדיין מציג כפתוח — נאסף, הכרטיס אחרי הלולאה
                mk = self.db.one("SELECT id, number, owner_paid_at FROM invoices WHERE external_id=? "
                                 "AND status='closed' AND owner_paid_at IS NOT NULL AND purged_at IS NULL",
                                 (inv.external_id,))
                if mk:
                    marked_open.append(dict(mk))
            if source == "csv":
                self._csv_contact_moved(inv, cid)
                reopened = self.db.one("SELECT id, adopted_from FROM invoices WHERE external_id=? "
                                       "AND status='closed' AND owner_paid_at IS NULL", (inv.external_id,))
                was_open = self.db.one("SELECT id, amount_agorot, currency FROM invoices WHERE external_id=? "
                                       "AND status='open' AND owner_paid_at IS NULL", (inv.external_id,))
            else:
                # מנהל 415 (מבקר 248🟡): מסמך שנסגר (נעלם מסנכרון מלא) וחוזר פתוח — קבלה שבוטלה במקור — נפתח בשקט
                reopened = self.db.one("SELECT id FROM invoices WHERE external_id=? AND status='closed' "
                                       "AND owner_paid_at IS NULL", (inv.external_id,))
            if source != "csv" and not inv.client_external_id:
                self._api_same_contact_moved(inv, cid)   # מנהל 396
                if self._api_contact_changed(inv, cid):   # מנהל 414 (מבקר 247🟠): 219א גם ב-API
                    self._csv_contact_moved(inv, cid, api=True)
            # מבקר 244🟠: מטבע שהשתנה במקור נשאר הישן ⇒ «$1,100» כשהקובץ אומר ₪1,100
            prev_cur = self.db.one("SELECT id, amount_agorot, currency, credit_agorot FROM invoices "
                                   "WHERE external_id=? AND status='open'", (inv.external_id,))
            self.db.x(
                "INSERT INTO invoices(external_id,number,doc_type,amount_agorot,currency,issued,"
                "due,customer_id,status,payment_url,synced_at,source,credit_agorot,due_estimated,contact_name) "
                "VALUES(?,?,?,?,?,?,?,?, 'open', ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(external_id) DO UPDATE SET amount_agorot=excluded.amount_agorot, "
                "currency=COALESCE(NULLIF(excluded.currency,''), invoices.currency), "
                # מנהל 769: תאריך הנפקה שתוקן במקור (2016 ⇒ 2026) לא התעדכן אף פעם ⇒ «ישנה מ-3 שנים» נשאר לתמיד,
                # גם אחרי שבעל העסק עשה מה שהכרטיס מבקש. מקור בלי תאריך הנפקה לא מוחק תאריך ידוע.
                "issued=COALESCE(excluded.issued, invoices.issued), "
                # מועד שבעל העסק תיקן ברשימת הפתוחות (due_owner_at) לא נדרס בסנכרון, וגם לא חוזר ל«מוערך»
                "due=CASE WHEN invoices.due_owner_at IS NOT NULL THEN invoices.due ELSE excluded.due END, "
                "due_estimated=CASE WHEN invoices.due_owner_at IS NOT NULL THEN 0 "
                "ELSE excluded.due_estimated END, synced_at=excluded.synced_at, "
                # שער רשימת הפתוחות: «שולם» שסימן בעל העסק (ביט/העברה) לא נפתח מחדש בסנכרון,
                # גם אם המסמך עדיין פתוח בחשבונית ירוקה
                "status=CASE WHEN invoices.owner_paid_at IS NOT NULL THEN invoices.status "
                "ELSE 'open' END, "
                "source=excluded.source, credit_agorot=excluded.credit_agorot, adopted_from=NULL, "
                "contact_name=excluded.contact_name, "   # מנהל 673: המקור קובע (נמחק במקור ⇒ NULL)
                # מנהל 496: נפתחה מחדש ⇒ סיבת הסגירה הקודמת (בוטלה) לא רלוונטית
                "close_reason=CASE WHEN invoices.owner_paid_at IS NOT NULL THEN invoices.close_reason ELSE NULL END, "
                # סכום השתנה (תשלום חלקי) ⇒ טופס התשלום השמור נבנה על הסכום הישן ⇒ לא בשימוש
                "payment_url=CASE WHEN invoices.amount_agorot<>excluded.amount_agorot "
                "THEN NULLIF(excluded.payment_url,'') "
                "ELSE COALESCE(NULLIF(excluded.payment_url,''), invoices.payment_url) END",
                (inv.external_id, inv.number, inv.doc_type, inv.amount_agorot, inv.currency,
                 inv.issued.isoformat() if inv.issued else None,
                 inv.due.isoformat() if inv.due else None, cid, inv.payment_url, now, source,
                 inv.credit_agorot, int(bool(getattr(inv, "due_estimated", False))),
                 getattr(inv, "contact_name", "") or None))
            # מבקר 556 (FFFFFFFFFFFF): גם אימוץ-תאום csv⇒API — השורה קיימת (prev_cur), אבל «שולם» שסומן על המזהה של
            # ה-API אחרי הגיבוי ממתין בדיוק לה; בלי זה הממתין לא נצרך והחשבונית ששולמה חוזרת לתזכורות.
            adopted = inv.external_id in getattr(self, "_twin_adopted", ())
            if prev_cur is None or adopted:
                self._twin_adopted = getattr(self, "_twin_adopted", set()) - {inv.external_id}
                self._apply_pending_paid_mark(inv.external_id)   # מנהל 580
            cur_changed = prev_cur is not None and self._note_currency_change(
                prev_cur["id"], prev_cur["currency"], inv.currency, prev_cur["amount_agorot"], inv.amount_agorot)
            if prev_cur is not None:
                # מנהל 494 (מבקר 310🟡 Q): תשלום חלקי במקור — נצבר, כדי ש«נגבה» יספור את כל מה ששולם
                if cur_changed:
                    self.db.x("UPDATE invoices SET paid_before_agorot=0 WHERE id=?", (prev_cur["id"],))
                else:
                    d = partial_paid_delta(prev_cur["amount_agorot"], prev_cur["credit_agorot"],
                                           inv.amount_agorot, inv.credit_agorot)
                    if d:
                        self.db.x("UPDATE invoices SET paid_before_agorot=MAX(0, paid_before_agorot+?) "
                                  "WHERE id=?", (d, prev_cur["id"]))
            if reopened:
                self._notify_csv_reopened(inv, reopened["id"], api=source != "csv",
                                          prev_source=reopened["adopted_from"] if source == "csv" else None)
            elif cur_changed:
                pass   # «היתרה עלתה» בין מטבעות אינה השוואה — כרטיס המטבע מכסה
            elif was_open is not None and inv.amount_agorot > was_open["amount_agorot"] \
                    and not self._in_approved_plan(was_open["id"]):
                # בהסדר מאושר — הכרטיס של _note_plan_raises (בנוסח CSV) מכסה; לא שני כרטיסים
                self._notify_csv_balance_rose(inv, was_open["id"], was_open["amount_agorot"],
                                              was_open["currency"] or inv.currency)
        held = self._hold_for_credit_review(review)
        if no_id:
            self._notify_docs_without_id(no_id)
        self._notify_paid_mark_still_open(marked_open, provider or source)   # מנהל 763
        closed = 0
        if not full:
            self.audit("system", "import", {"source": source, "rows": len(seen)})
            return {"open": len(seen), "closed": 0}
        base = [row for row in self.db.q("SELECT id, external_id FROM invoices WHERE status='open'")
                # חשבונית של מקור אחר — העדרה מהסנכרון הזה לא אומר שנסגרה
                if provider is None or _closable_by(provider, row["external_id"])]
        gone = [row["id"] for row in base if row["external_id"] not in seen]
        if source != "csv" and self._mass_vanish(len(gone), len(base), len(seen)):
            # מנהל 416 (מבקר 249🟠): רשימה ריקה/מקוצרת ב-HTTP 200 (פילטר שגוי, חשבון אחר, תקלה אצל הספק) סגרה את כל
            # החובות בשקט כ«שולמו». עכשיו: לא סוגרים, כרטיס לבעל העסק — הוא מכריע («כולן שולמו» ⇒ accept_mass_close)
            self._hold_mass_vanish(gone, len(base), len(seen))
            self.audit("system", "sync", {"open": len(seen), "closed": 0, "review": held,
                                          "vanish_held": len(gone)})
            out = {"open": len(seen), "closed": 0, "vanish_held": len(gone)}
            if held:
                out["review"] = held
            return out
        credited_full = set(getattr(self, "_credited_full", ()) or ()) if source != "csv" else set()
        self._credited_full = set()
        ext_of = {row["id"]: row["external_id"] for row in base}
        credited = {iid for iid in gone if ext_of.get(iid) in credited_full}
        cancelled, still_open, unverified, moved = self._cancelled_at_source(
            [iid for iid in gone if iid not in credited]) if source != "csv" else (set(), set(), set(), set())
        for iid in gone:
            if iid in still_open:
                continue   # מבקר 559 (IIIIIIIIIIII): המקור אומר «פתוחה» — החיפוש החסיר אותה, היא לא שולמה
            # מנהל 482 (המשך 477): «שולם» של בעל העסק בין ה-SELECT לסגירה ⇒ closed_at שלו לא נדרס ולא נספר פעמיים
            # מבקר 560: זוכתה במלואה ⇒ cancelled; מבקר 558: מעבר לתקרת הבדיקה ⇒ unverified (לא נספרת «נגבה»)
            reason = "cancelled" if iid in cancelled or iid in credited else "unverified" if iid in unverified \
                else "moved" if iid in moved else None   # מבקר 576: עבר ללקוח אחר במקור ⇒ לא «נגבה»
            if self.db.update("UPDATE invoices SET status='closed', closed_at=?, close_reason=? "
                              "WHERE id=? AND status='open'", (now, reason, iid)):
                closed += 1
            self._cancel_invoice(iid, "invoice_closed")
        if cancelled or credited:
            self.audit("system", "invoices_cancelled_at_source",
                       {"invoices": len(cancelled), "credited": len(credited)})
        if still_open:
            self.audit("system", "vanished_but_open_at_source", {"invoices": len(still_open)})
        if unverified:
            self.audit("system", "vanished_unverified", {"invoices": len(unverified)})
        if source != "csv":
            self._resolve_mass_vanish()
            self._resolve_paid_mark_cards(seen, provider)   # מנהל 763: נסגרה גם במקור ⇒ הכרטיס יורד
            self._flag_csv_unmatched(provider or source, seen)
            self._flag_other_provider(provider or source)
        self._resolve_negligible_cards()   # מנהל 768: הסכום תוקן / נסגרה במקור ⇒ הכרטיס יורד כבר בסנכרון
        self._resolve_date_cards()   # מנהל 769: כרטיס «אין מועד» / «ישנה» שכבר לא נכון יורד
        self._resolve_amount_check_cards()   # מנהל 772: כרטיס «סכום חריג» שכבר לא נכון יורד
        self.audit("system", "sync", {"open": len(seen), "closed": closed, "review": held})
        out = {"open": len(seen), "closed": closed}
        if held:
            out["review"] = held   # לקוחות שהושהו לבדיקת זיכוי (2.16) — רק כשיש
        return out

    # מנהל 496: תקרת בדיקת ביטול לנעלמות בסנכרון. מבקר 558: 50 ⇒ 500 (ממילא חסום בסף ההיעלמות ההמונית), ומעבר לה
    # ⇒ close_reason='unverified' (לא «נגבה»), לא «שולם» בשקט.
    CANCEL_CHECK_MAX = 500

    def _cancelled_at_source(self, gone: list[int]) -> tuple[set[int], set[int], set[int], set[int]]:
        """מנהל 496 (מבקר 310🟡 R): חשבונית שנעלמה מחיפוש הפתוחות — שולמה, או **בוטלה** במקור (GI status 4,
        iCount is_cancelled). החיפוש לא מבחין, ולכן בוטלה נספרה «נגבה» ו«שיעור החזר» דיווח הכנסה שלא הייתה.
        שואלים את המקור על כל נעלמת (`get_document`): סטטוס 3/4 ⇒ 'cancelled'. כשל/404/מקור בלי get_document ⇒
        «לא ידוע» ⇒ נסגרת ונספרת כמו קודם (לא חוסמים סגירה בגלל תקלת רשת)."""
        # מבקר 559 (IIIIIIIIIIII): מחזיר גם «עדיין פתוחה במקור» (status 0 עם יתרה) — לא נסגרת.
        # מבקר 558 (HHHHHHHHHHHH): מעבר לתקרה ⇒ «לא נבדקה» (unverified) — נסגרת אבל לא נספרת «נגבה».
        get = getattr(self.gi, "get_document", None) if self.gi is not None else None
        if get is None or not gone:
            return set(), set(), set(), set()
        out: set[int] = set()
        still_open: set[int] = set()
        moved: set[int] = set()   # מבקר 576
        unverified = set(gone[self.CANCEL_CHECK_MAX:])
        for iid in gone[: self.CANCEL_CHECK_MAX]:
            row = self.db.one("SELECT external_id FROM invoices WHERE id=?", (iid,))
            if not row or not self._source_owns(row["external_id"]):
                continue
            try:
                doc = get(row["external_id"])
            except KeyError:   # המסמך לא קיים במקור (404 מפורש) ⇒ כמו קודם: נסגרת ונספרת
                doc = None
            except Exception:  # noqa: BLE001 — תקלה ⇒ «לא ידוע», הסגירה ממשיכה כרגיל
                # מבקר 580 · CCCCCCCCCCCCC: «לא נבדקה בגלל תקלה» (timeout/5xx) = אותה אי-ודאות כמו «מעבר לתקרה» ⇒
                # unverified (נסגרת, לא נספרת «נגבה»). קודם: close_reason=None ⇒ «נגבה» לתמיד (אין בדיקה חוזרת).
                unverified.add(iid)
                continue
            if doc is not None and getattr(doc, "status", 0) in CANCELLED_STATUSES:
                out.add(iid)
            elif moved_at_source(doc, row["external_id"]):
                moved.add(iid)
            elif getattr(self, "_sync_verify_open", False) and doc is not None and getattr(doc, "status", None) == 0 \
                    and (getattr(doc, "amount_agorot", 0) or 0) > 0:
                still_open.add(iid)
        return out, still_open, unverified, moved

    def _flag_csv_unmatched(self, provider: str, seen: set) -> int:
        """מנהל 493 (מבקר 309🟠 P): מעבר CSV ⇒ API. חשבונית פתוחה מהקובץ שהמקור החדש לא מכיר **לא נסגרת** (היא לא
        נגבתה — אחרת «נגבה» ו«שיעור החזר» מדווחים הכנסה שלא הייתה) ולא מבוטלת בשקט. פעם אחת לחשבונית
        (`adopted_from='csv'` = «מהקובץ, לא נמצאה במקור הנוכחי»): תזכורת מאושרת עליה חוזרת לאישור עם סיבה
        `csv_not_in_source`, וכרטיס לבעל העסק — שולמה ⇒ «שולם»; עדיין פתוחה ⇒ אישור מחדש (תקף 24 שעות, כמו CSV).
        מסמך API באותו מספר בהמשך ⇒ `_merge_csv_twin` מאמץ ו-upsert מנקה את הסימון."""
        label = SOURCE_SYSTEMS[provider].label if provider in SOURCE_SYSTEMS else "מערכת החשבוניות"
        n = 0
        for row in self.db.q("SELECT id, number, external_id, customer_id FROM invoices WHERE status='open' "
                             "AND source='csv' AND adopted_from IS NULL"):
            if row["external_id"] in seen or not self.db.update(
                    "UPDATE invoices SET adopted_from='csv' WHERE id=? AND adopted_from IS NULL", (row["id"],)):
                continue
            n += 1
            for r in self.db.q("SELECT id, status FROM reminders WHERE status='approved' AND (invoice_id=? OR id IN "
                               "(SELECT reminder_id FROM reminder_invoices WHERE invoice_id=?))",
                               (row["id"], row["id"])):
                self._invalidate(r, "csv_not_in_source")
            key = f"csvunm:{row['id']}"
            if not self.db.one("SELECT 1 FROM messages WHERE message_id=?", (key,)):
                self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                          "message_id,created_at) VALUES(?,'system','owner',?,'csv_not_in_source',1,?,?)",
                          (row["customer_id"], csv_not_in_source_text(row["number"], label), key,
                           _iso(self.clock())))
        if n:
            self.audit("system", "csv_invoices_not_in_source", {"invoices": n, "provider": provider})
        return n

    def _from_other_provider(self, inv) -> bool:
        """מנהל 495: חשבונית API (לא CSV) של ספק אחר מהמקור הנוכחי — אין מול מה לרענן אותה."""
        return inv["source"] != "csv" and self.s.source_system != "csv" and \
            provider_of(inv["external_id"]) != self.s.source_system

    def _unverifiable(self, inv) -> bool:
        """אין מקור חי לרענון ⇒ בעל העסק מאשר במפורש «הסכום עדיין פתוח» (confirm_open, תקף 24 שעות)."""
        return inv["source"] == "csv" or bool(inv["adopted_from"]) and self._from_other_provider(inv)

    def _mark_from_previous_provider(self, inv) -> bool:
        """מנהל 495 (מבקר 311🟡 S): מעבר בין ספקי API (חשבונית ירוקה ⇒ iCount) — החשבוניות הפתוחות של הספק הקודם
        נשארו יתומות: אף סנכרון לא סוגר אותן (493 — «ה-API סוגר רק את שלו»), ותזכורת מאושרת עליהן נתקעה
        «ננסה שוב אוטומטית» (refresh_failed) לתמיד. עכשיו, פעם אחת לחשבונית: `adopted_from` = הספק הקודם, תזכורת
        מאושרת חוזרת לאישור עם `api_from_previous_source`, וכרטיס לבעל העסק (שולמה ⇒ «שולם»; פתוחה ⇒ אישור מחדש
        עם «הסכום עדיין פתוח», תקף 24 שעות כמו CSV). לא נסגרת ולא נספרת «נגבה». חזרה לספק הקודם ⇒ upsert מנקה."""
        old = provider_of(inv["external_id"])
        if not self.db.update("UPDATE invoices SET adopted_from=? WHERE id=? AND adopted_from IS NULL "
                              "AND status='open' AND source!='csv'", (old, inv["id"])):
            return False
        for r in self.db.q("SELECT id, status FROM reminders WHERE status='approved' AND (invoice_id=? OR id IN "
                           "(SELECT reminder_id FROM reminder_invoices WHERE invoice_id=?))", (inv["id"], inv["id"])):
            self._invalidate(r, "api_from_previous_source")
        key = f"apiprev:{inv['id']}"
        if not self.db.one("SELECT 1 FROM messages WHERE message_id=?", (key,)):
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                      "message_id,created_at) VALUES(?,'system','owner',?,'api_from_previous_source',1,?,?)",
                      (inv["customer_id"], api_from_previous_text(inv["number"] or "", _src_label(old),
                                                                  _src_label(self.s.source_system)),
                       key, _iso(self.clock())))
        return True

    def _flag_other_provider(self, provider: str) -> int:
        """אחרי סנכרון מלא של `provider` — חשבוניות פתוחות של ספק API אחר מסומנות (`_mark_from_previous_provider`)."""
        if provider != self.s.source_system:
            return 0
        n = sum(1 for row in self.db.q("SELECT * FROM invoices WHERE status='open' AND source!='csv' "
                                       "AND adopted_from IS NULL")
                if self._from_other_provider(row) and self._mark_from_previous_provider(row))
        if n:
            self.audit("system", "api_invoices_from_previous_source", {"invoices": n, "provider": provider})
        return n

    MASS_VANISH_MIN = 5   # מבקר 249: פחות מזה — עסק קטן שבאמת נגבה כולו (2–4 חשבוניות) לא נעצר

    @classmethod
    def _mass_vanish(cls, gone: int, base: int, got: int | None = None) -> bool:
        """מבקר 249🟠: סנכרון מלא שבו נעלמו ≥5 חשבוניות פתוחות שהן ≥50% מהפתוחות של המקור ⇒ חשוד כתקלה.
        מנהל 418 (ביקורת 250🟡): תשובה **ריקה** (0 מסמכים) כשנעלמו ≥2 ⇒ גם חשוד, גם בעסק קטן מתחת לסף —
        רשימה ריקה היא האות החזק ביותר לתקלה. חשבונית יחידה שנעלמה נסגרת כרגיל (לא חוסמים סגירה לגיטימית)."""
        if got == 0 and gone >= 2:
            return True
        return gone >= cls.MASS_VANISH_MIN and gone * 2 >= base

    def _hold_mass_vanish(self, gone: list[int], base: int, got: int) -> None:
        """כרטיס אחד ליום (מזהי החשבוניות ב-payload, בלי PII). כבר קיים היום ⇒ מעדכנים את הרשימה; אם בעל העסק
        כבר סגר אותו היום («השאר פתוחות») — לא מציקים שוב באותו יום."""
        key = "mass_vanish:" + self.clock().date().isoformat()
        payload = json.dumps({"invoice_ids": gone, "gone": len(gone), "base": base, "got": got})
        # מנהל 438 (ℹ️ QA): «1 מסמכים פתוחים» ⇒ יחיד
        got_txt = "מסמך פתוח אחד" if got == 1 else f"{got} מסמכים פתוחים"
        body = (f"מערכת החשבוניות החזירה בסנכרון {got_txt}, ו-{len(gone)} מתוך {base} החשבוניות "
                "הפתוחות אצלנו לא הופיעו בה. זה נראה כמו תקלה (חיבור לחשבון אחר, סינון או תקלה אצל הספק), ולכן גבי "
                "לא סימנה אותן כשולמו — הן נשארות פתוחות. בדקו את החיבור. אם כולן באמת שולמו — סמנו כאן.")
        # מנהל 419 (ביקורת 251🟡): תקלה שנמשכת כמה ימים פתחה כרטיס חדש כל יום והקודמים נשארו פתוחים (5 כרטיסים
        # זהים). עכשיו: כרטיס **פתוח** אחד לתקלה — קיים (מכל יום) ⇒ מעדכנים אותו; רק אם אין פתוח בודקים את מפתח היום
        open_row = self.db.one("SELECT id FROM messages WHERE intent='api_mass_vanish' AND needs_owner=1 "
                               "ORDER BY id DESC LIMIT 1")
        if open_row:
            self.db.x("UPDATE messages SET body=?, payload=? WHERE id=?", (body, payload, open_row["id"]))
            return
        if self.db.one("SELECT 1 FROM messages WHERE intent='api_mass_vanish' AND message_id=?", (key,)):
            return   # בעל העסק הוריד את כרטיס היום («השאר פתוחות») — לא מציקים שוב באותו יום
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,payload,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,'api_mass_vanish',1,?,?,?)",
                  (body, payload, key, _iso(self.clock())))
        self.audit("system", "api_mass_vanish", {"gone": len(gone), "base": base, "got": got})

    def _vanish_held(self, iid: int) -> bool:
        """מנהל 417 (ביקורת 250🟠): החשבונית ברשימת כרטיס api_mass_vanish שלא הוכרע? גם אחרי «השאר פתוחות» (הכרטיס
        ירד, needs_owner=0) — ההחזקה נשארת עד סנכרון תקין (`_resolve_mass_vanish`) או «כולן שולמו»,
        שמסמנים את הכרטיס `resolved`. אחרת ה-dispatch הבא היה סוגר אותן ב-404 מיד אחרי «השאר פתוחות»."""
        for row in self.db.q("SELECT payload FROM messages WHERE intent='api_mass_vanish'"):
            try:
                p = jsonsafe.loads(row["payload"] or "{}")
                if not p.get("resolved") and iid in {int(x) for x in p.get("invoice_ids", [])}:
                    return True
            except (ValueError, TypeError, AttributeError, RecursionError):
                continue
        return False

    def _mark_vanish_resolved(self, mid: int | None = None) -> None:
        rows = self.db.q("SELECT id, payload FROM messages WHERE intent='api_mass_vanish'")
        for row in rows:
            if mid is not None and row["id"] != mid:
                continue
            try:
                p = jsonsafe.loads(row["payload"] or "{}")
            except (ValueError, TypeError, RecursionError):
                p = {}
            if not isinstance(p, dict) or p.get("resolved"):
                continue
            p["resolved"] = 1
            self.db.x("UPDATE messages SET payload=? WHERE id=?", (json.dumps(p), row["id"]))

    def _settle_stale_vanish_cards(self) -> None:
        """מנהל 419 (ביקורת 251🟡): אחרי «כולן שולמו» — כרטיסי api_mass_vanish פתוחים אחרים (ממסד שנוצר לפני 419,
        כרטיס ליום) שכל החשבוניות שלהם כבר לא פתוחות אומרים «הן נשארות פתוחות» — כבר לא נכון ⇒ יורדים ומסומנים
        resolved. כרטיס שעדיין יש בו חשבונית פתוחה — נשאר (לא סוגרים חוב בלי הכרעה)."""
        for row in self.db.q("SELECT id, payload FROM messages WHERE intent='api_mass_vanish' AND needs_owner=1"):
            try:
                ids = [int(x) for x in jsonsafe.loads(row["payload"] or "{}").get("invoice_ids", [])]
            except (ValueError, TypeError, AttributeError, RecursionError):
                continue
            if any(self.db.one("SELECT 1 FROM invoices WHERE id=? AND status='open'", (i,)) for i in ids):
                continue
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (row["id"],))
            self._mark_vanish_resolved(row["id"])

    def _resolve_mass_vanish(self) -> None:
        """סנכרון תקין אחרי הכרטיס (המסמכים חזרו, או שנעלמו מעט ונסגרו כרגיל) ⇒ הכרטיס יורד."""
        if self.db.one("SELECT 1 FROM messages WHERE intent='api_mass_vanish' AND needs_owner=1"):
            self.db.x("UPDATE messages SET needs_owner=0 WHERE intent='api_mass_vanish' AND needs_owner=1")
            self.audit("system", "api_mass_vanish_resolved", {})
        self._mark_vanish_resolved()   # מנהל 417: גם כרטיס שבעל העסק הוריד («השאר פתוחות») — ההחזקה מסתיימת

    def accept_mass_close(self, mid: int, actor: str = "owner") -> dict:
        """מבקר 249: בעל העסק מאשר «כולן באמת שולמו» ⇒ החשבוניות מהכרטיס שעדיין פתוחות נסגרות כמו בסנכרון רגיל
        (closed_at=עכשיו, תזכורות מבוטלות). בעל העסק בלבד — סגירת חובות בהיקף. חשבונית שתחזור פתוחה בסנכרון הבא
        ⇒ כרטיס api_reopened (415)."""
        row = self.db.one("SELECT payload, needs_owner FROM messages WHERE id=? AND intent='api_mass_vanish'", (mid,))
        if not row:
            raise KeyError(mid)
        if not row["needs_owner"]:   # מנהל 459: כבר הוכרע («השאר פתוחות»/«כולן שולמו») ⇒ 409 עם מי ומתי, לא 404
            raise ValueError(self._mass_vanish_handled_he(mid))
        if not self._actor_is_owner(actor):
            self.audit(actor, "api_mass_close_refused", {"message": mid})
            raise OwnerOnly("רק בעל העסק מאשר שכל החשבוניות האלה שולמו.")
        try:
            ids = [int(x) for x in jsonsafe.loads(row["payload"] or "{}").get("invoice_ids", [])]
        except (ValueError, TypeError, AttributeError, RecursionError):
            ids = []
        now = _iso(self.clock())
        closed = 0
        with self.db.batch():
            # מנהל 459 (check-then-update): «השאר פתוחות» (owner_message_done) של מכשיר אחר רץ בין הקריאה למעלה לבין
            # הסגירה ⇒ היה: החשבוניות נסגרו בכל זאת (בעל העסק בחר להשאיר אותן פתוחות). עכשיו התפיסה מותנית ובתוך
            # הטרנזקציה — המאוחר מקבל «כבר טופל» ולא נסגר דבר.
            if not self.db.update("UPDATE messages SET needs_owner=0 WHERE id=? AND needs_owner=1", (mid,)):
                raise ValueError(self._mass_vanish_handled_he(mid))
            for iid in ids:
                if self.db.update("UPDATE invoices SET status='closed', closed_at=? WHERE id=? AND status='open'",
                                  (now, iid)):
                    self._cancel_invoice(iid, "invoice_closed")
                    closed += 1
            self._mark_vanish_resolved(mid)
            self._settle_stale_vanish_cards()
        self.audit(actor, "api_mass_close_accepted", {"message": mid, "closed": closed})
        return {"id": mid, "closed": closed}

    def _mass_vanish_handled_he(self, mid: int) -> str:
        """מנהל 459: מה קרה לכרטיס api_mass_vanish — «כולן שולמו» (api_mass_close_accepted) או «השאר פתוחות»
        (owner_message_done) — עם מי ומתי (already_decided_he)."""
        row = self.db.one("SELECT at, actor, action FROM audit WHERE action IN "
                          "('api_mass_close_accepted','owner_message_done') AND "
                          "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.message')=? "
                          "ORDER BY id DESC LIMIT 1", (mid,))
        base = "הכרטיס כבר טופל"
        if row:
            base += (" (סומנו כשולמו)" if row["action"] == "api_mass_close_accepted"
                     else " (נבחר «השאר פתוחות»)")
        return self.already_decided_he(base, row)

    def _notify_malformed(self, n: int, info: list | None = None) -> None:
        key = "malformed:" + self.clock().date().isoformat()
        if self.db.one("SELECT 1 FROM messages WHERE intent='doc_malformed' AND message_id=?", (key,)):
            return
        info = list(info or [])
        # מבקר 365 · CCCC: הסיבה האמיתית (מטבע / סכום או תאריך) ומספרי המסמכים — לא «סכום או תאריך» קבוע.
        reasons = [r for r in ("מטבע", "סכום או תאריך") if any(x[0] == r for x in info)] or ["סכום או תאריך"]
        nums = list(dict.fromkeys(x[1] for x in info if x[1]))
        why = " / ".join(reasons)
        body = f"{n} מסמכים ממערכת החשבוניות הגיעו עם נתון לא תקין ({why}), ולכן דולגו. "
        if nums:
            shown = ", ".join(nums[:5]) + (f" ועוד {len(nums) - 5}" if len(nums) > 5 else "")
            body += f"מספרי מסמך: {shown}. "
        if "מטבע" in reasons:
            body += "קוד מטבע לא מוכר — יש לתקן את המטבע במסמך במערכת החשבוניות. "
        body += "בסנכרון הזה גבי לא סגרה אף חשבונית, כדי לא לסמן בטעות חוב פתוח כשולם."
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,'doc_malformed',1,?,?)",
                  (body, key, _iso(self.clock())))
        self.audit("system", "doc_malformed", {"count": n, "reasons": reasons})

    def _notify_sync_page_cap(self, provider: str) -> None:
        """מנהל 431: כרטיס פתוח אחד (לא אחד ליום — הבעיה נמשכת עד שתטופל), בלי PII. יורד בסנכרון הבא שמצליח."""
        if self.db.one("SELECT 1 FROM messages WHERE intent='sync_page_cap' AND needs_owner=1"):
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,'sync_page_cap',1,?,?)",
                  (SYNC_PAGE_CAP_MSG, "page_cap:" + self.clock().date().isoformat(), _iso(self.clock())))
        self.audit("system", "sync_page_cap", {"provider": provider})

    def _resolve_sync_page_cap(self) -> None:
        if self.db.one("SELECT 1 FROM messages WHERE intent='sync_page_cap' AND needs_owner=1"):
            self.db.x("UPDATE messages SET needs_owner=0 WHERE intent='sync_page_cap' AND needs_owner=1")
            self.audit("system", "sync_page_cap_resolved", {})

    def _notify_docs_without_id(self, n: int) -> None:
        """התראה אחת ליום (בלי PII) — לא בכל סנכרון."""
        key = "noid:" + self.clock().date().isoformat()
        if self.db.one("SELECT 1 FROM messages WHERE intent='doc_without_id' AND message_id=?", (key,)):
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,'doc_without_id',1,?,?)",
                  (f"{n} מסמכים ממערכת החשבוניות הגיעו בלי מזהה, ולכן גבי לא שולחת עליהם תזכורות "
                   "(אי אפשר לאמת מולם סכום לפני שליחה). בדקו אותם במערכת החשבוניות.", key,
                   _iso(self.clock())))
        self.audit("system", "doc_without_id", {"count": n})

    def _api_contact_changed(self, inv: Invoice, cid: int) -> bool:
        """מנהל 414 (מבקר 247🟠): סנכרון API בלי מזהה לקוח שבו **פרטי הקשר** של חשבונית התחלפו במקור (טלפון/מייל
        אחרים — לא רק שם; שינוי שם בתוך אותו טלפון/מייל = 396/397). החשבונית רשומה אצל לקוח שהמפתח שלו נגזר
        מפרטי קשר (`phone:`/`email:`, כולל גרסת-שם) ששונים מהמפתח הנוכחי ⇒ אותו כלל כמו 219א: המסמך הוא מקור
        האמת לפרטי הקשר. לקוח קודם עם מזהה מקור או `doc:` / מסמך בלי פרטי קשר ⇒ לא נוגעים (שמרני)."""
        key = self.customer_key(inv)
        if key.startswith("doc:"):
            return False
        old = self.db.one("SELECT i.customer_id, c.external_id ext FROM invoices i "
                          "JOIN customers c ON c.id=i.customer_id WHERE i.external_id=?", (inv.external_id,))
        if old is None or old["customer_id"] == cid:
            return False
        ext = old["ext"] or ""
        if not ext.startswith(("phone:", "email:")):
            return False
        return not (ext == key or ext.startswith(key + "|name:"))

    def _csv_contact_moved(self, inv: Invoice, cid: int, api: bool = False) -> None:
        """מבקר 219א🟠: ב-CSV אין מזהה לקוח — המפתח נגזר מהטלפון/מייל. קובץ עם טלפון/מייל חדשים לאותה
        חשבונית ⇒ לקוח חדש, אבל ה-upsert לא העביר אליו את החשבונית ⇒ התזכורת יצאה לפרטים **הישנים** (מספר
        שעבר לאדם אחר ⇒ פרטי חוב לזר). עכשיו: הקובץ הוא מקור האמת לפרטי הקשר — החשבונית עוברת ללקוח
        הנוכחי (חשבונית בהסדר פעיל לא זזה: הלקוח הישן מושהה + כרטיס), תזכורת פעילה שנבנתה לפרטים הישנים
        מבוטלת (התכנון הבא בונה חדשה, לאישור),
        ומצבי עצירה של הלקוח הישן (מחלוקת/השהיה/הסרה/עיכוב משפטי) עוברים איתה — שינוי טלפון לא משחרר עצירה."""
        old = self.db.one("SELECT id, customer_id FROM invoices WHERE external_id=?", (inv.external_id,))
        if old is None:
            return
        if old["customer_id"] == cid:
            self._contact_plan_card_back(inv.external_id, cid)   # מנהל 409
            return
        if self._in_live_plan(old["id"]):
            # הסדר שבעל העסק אישר קשור ללקוח — לא משכתבים אותו במקום (מגן-מקור). הלקוח הישן מושהה (שום
            # תזכורת/תשלום-בהסדר לא יוצאים לפרטים הישנים) ובעל העסק מעדכן ידנית ומחדש.
            self.db.x("UPDATE customers SET paused_reason=COALESCE(paused_reason, 'csv_contact_changed') WHERE id=?",
                      (old["customer_id"],))
            self._cancel_invoice(old["id"], "contact_changed")
            self._csv_contact_card(inv, old["customer_id"], api=api)
            # מנהל 409: `to` — לאן החשבונית תעבור כשההסדר יסתיים (`_apply_deferred_contact_moves`)
            self.audit("system", "csv_contact_changed_in_plan",
                       {"invoice": old["id"], "to": cid, **({"api": True} if api else {})})
            return
        prev = self.db.one("SELECT opted_out, disputed, paused_reason, legal_hold FROM customers WHERE id=?",
                           (old["customer_id"],))
        if prev is not None:
            # הכרעת ראש צוות 5.12 (סט QA #27): opted_out **לא** עובר — ההסרה שייכת לנמען הקודם (_carry_consent_on_move)
            self.db.x("UPDATE customers SET disputed=MAX(disputed, ?), "
                      "paused_reason=COALESCE(paused_reason, ?), legal_hold=COALESCE(legal_hold, ?) WHERE id=?",
                      (prev["disputed"], _inheritable_pause(prev["paused_reason"]), prev["legal_hold"], cid))
            self._carry_consent_on_move(prev, old["customer_id"], cid, old["id"])
        rot = self._move_invoice(old["id"], old["customer_id"], cid)
        if rot is None:
            return
        self._cancel_invoice(old["id"], "contact_changed")
        self.audit("system", "csv_contact_changed", {"invoice": old["id"], "from": old["customer_id"], "to": cid,
                                                     **({"api": True, "contact": True} if api else {}),
                                                     "upto_reminder": self._last_reminder_id(old["id"]), **rot})

    def _move_invoice(self, invoice_id: int, from_cid: int, to_cid: int) -> dict | None:
        """מנהל 592 (סריקת check-then-write): העברת חשבונית ללקוח אחר מותנית בכך שהיא **עדיין** אצל הלקוח שנבדק
        (`customer_id=from`). היה: «אצל מי?» ואז UPDATE לא-מותנה ⇒ סנכרון API וייבוא CSV מקבילים (או הסבב
        המושהה 409) העבירו את אותה חשבונית פעמיים — audit `csv_contact_changed` כפול עם `from` שגוי (הכרטיס
        «עברה ללקוח אחר» ו-`_optout_lift_covers` נשענים עליו) וביטול תזכורת של הלקוח החדש.
        0 שורות ⇒ None (לא זזים, הקוד הקצר לא מסובב).
        המעבר וסיבוב הקוד (280) באותה טרנזקציה ⇒ אין רגע שבו החשבונית אצל החדש עם הקוד של הקודם."""
        with self.db.batch():
            if self.db.update("UPDATE invoices SET customer_id=? WHERE id=? AND customer_id=?",
                              (to_cid, invoice_id, from_cid)) != 1:
                return None
            return self._rotate_code_on_move(invoice_id)

    def _rotate_code_on_move(self, invoice_id: int) -> dict:
        """מבקר 280🟠: הקוד הקצר (/p/) נשלח לנמען מסוים. חשבונית שעוברת ללקוח אחר ⇒ הקוד הישן יוצא ממנה (הלקוח
        החדש יקבל קוד חדש בהודעה הבאה), והגיבוב שלו נרשם ב-audit של המעבר — כך שלחיצה בקישור שנשלח לקודם פועלת
        על **הקודם** בלבד (`_moved_landing`). היה: הקוד נשאר על החשבונית ⇒ «הפסיקו» מהקישור של דנה הסיר את מיכל
        לצמיתות, ו«שילמתי» השהה את מיכל. ב-audit רק גיבוב (הקוד הוא אסימון פעולה; ה-audit לא נמחק)."""
        r = self.db.one("SELECT short_code FROM invoices WHERE id=?", (invoice_id,))
        if not r or not r["short_code"]:
            return {}
        self.db.x("UPDATE invoices SET short_code=NULL WHERE id=?", (invoice_id,))
        return {"old_code_sha": _sha(r["short_code"])}

    def _optout_lift_covers(self, cid: int, prev_cid: int) -> bool:
        """מנהל 407 (מבקר 241🟡): בעל העסק כבר הכריע «זה אדם אחר שלא ביקש הסרה» (`inherited_optout_lifted`) על
        הסרה שעברה ל-cid מ-prev_cid ⇒ מעבר חשבונית נוספת מאותו לקוח קודם לא מוריש שוב את **אותה** הסרה בשקט.
        מכסה רק: (1) היה ביטול ל-cid, (2) לפניו כבר עברה חשבונית מ-prev_cid ל-cid, (3) prev_cid לא ביקש הסרה
        מחדש אחרי הביטול. בקשת הסרה חדשה של הקודם ⇒ עוברת (שמרני) + כרטיס חדש (`_inherited_optout_card`)."""
        lift = self.db.one("SELECT MAX(id) m FROM audit WHERE action='inherited_optout_lifted' "
                           "AND json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?", (cid,))
        lid = lift["m"] if lift else None
        if not lid:
            return False
        if not self.db.one("SELECT 1 FROM audit WHERE action='csv_contact_changed' AND id<? "
                           "AND "
                           "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.from')=? AND "
                           "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.to')=?",
                           (lid, prev_cid, cid)):
            return False
        return not self.db.one("SELECT 1 FROM audit WHERE action='opt_out' AND id>? "
                               "AND "
                               "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?",
                               (lid, prev_cid))

    def _last_reminder_id(self, invoice_id: int) -> int:
        """מנהל 405 (מבקר 240ב): התזכורת האחרונה שנבנתה לחשבונית לפני מעבר — כל תזכורת עד אליה שייכת ללקוח הקודם."""
        r = self.db.one("SELECT MAX(id) m FROM reminders WHERE invoice_id=?", (invoice_id,))
        return int(r["m"] or 0) if r else 0

    def _api_same_contact_moved(self, inv: Invoice, cid: int) -> None:
        """מנהל 396 (ממצא 394🟡, נוסח API של 388): בסנכרון API בלי מזהה לקוח ה-upsert לא העביר את החשבונית ללקוח
        שהמפתח שלה נגזר אליו ⇒ חשבונית שהגיעה בשם חדש נשארה אצל השם הקודם (לקוח-רפאים בשם החדש), התזכורת המשיכה
        בשם הקודם, והכרטיס «אולי שינוי שם?» אמר «שמרנו אותה כלקוח נפרד… בסנכרון הבא גבי תאחד» — ושניהם לא קרו.
        עכשיו: כמו CSV (219א) — אבל **רק בתוך אותו טלפון/מייל** (הבעלים הנוכחי במפתח הקשר הזה או בגרסת-שם שלו), כך
        שאין כאן שינוי של פרטי קשר: רק לאיזה שם החשבונית שייכת. החלפת טלפון/מייל ב-API ⇒
        `_api_contact_changed` (מנהל 414, 219א).
        חשבונית בהסדר פעיל לא זזה (הסדר שבעל העסק אישר קשור ללקוח; audit בלבד). אותו audit `csv_contact_changed`
        עם `api: true` — כך שירידת הכרטיס (394, united/back) ו«שילמתי» אחרי מעבר (395) עובדים גם ב-API."""
        key = self.customer_key(inv)
        if key.startswith("doc:"):
            return
        old = self.db.one("SELECT i.id, i.customer_id, c.external_id ext FROM invoices i "
                          "JOIN customers c ON c.id=i.customer_id WHERE i.external_id=?", (inv.external_id,))
        if old is None or old["customer_id"] == cid:
            return
        ext = old["ext"] or ""
        if not (ext == key or ext.startswith(key + "|name:")):
            return
        if self._in_live_plan(old["id"]):
            self.audit("system", "api_same_contact_move_skipped_plan", {"invoice": old["id"]})
            return
        prev = self.db.one("SELECT opted_out, disputed, paused_reason, legal_hold FROM customers WHERE id=?",
                           (old["customer_id"],))
        if prev is not None:
            # הכרעת ראש צוות 5.12 (סט QA #27): opted_out **לא** עובר — ההסרה שייכת לנמען הקודם (_carry_consent_on_move)
            self.db.x("UPDATE customers SET disputed=MAX(disputed, ?), "
                      "paused_reason=COALESCE(paused_reason, ?), legal_hold=COALESCE(legal_hold, ?) WHERE id=?",
                      (prev["disputed"], _inheritable_pause(prev["paused_reason"]), prev["legal_hold"], cid))
            self._carry_consent_on_move(prev, old["customer_id"], cid, old["id"])
        rot = self._move_invoice(old["id"], old["customer_id"], cid)
        if rot is None:
            return
        self._cancel_invoice(old["id"], "contact_changed")
        self.audit("system", "csv_contact_changed", {"invoice": old["id"], "from": old["customer_id"], "to": cid,
                                                     "api": True, "upto_reminder": self._last_reminder_id(old["id"]),
                                                     **rot})

    def moved_away_open(self, cid: int, after_audit_id: int = 0) -> list:
        """מנהל 395 (מבקר 231/232): חשבוניות פתוחות שקובץ CSV העביר **מ**-cid ללקוח אחר (audit csv_contact_changed,
        219א) ועדיין רשומות על הלקוח שאליו עברו. מזהים פנימיים + מספר חשבונית + שם הלקוח הנוכחי (לכרטיס של בעל העסק)."""
        out, seen = [], set()
        for a in self.db.q("SELECT id, detail FROM audit WHERE action='csv_contact_changed' AND id>? "
                           "AND "
                           "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.from')=? "
                           "ORDER BY id", (after_audit_id, cid)):
            iid = jsonsafe.loads(a["detail"]).get("invoice")
            if iid in seen:
                continue
            seen.add(iid)
            row = self.db.one("SELECT i.id, i.number, i.customer_id, c.name, c.paused_reason FROM invoices i "
                              "JOIN customers c ON c.id=i.customer_id WHERE i.id=? AND i.status='open' "
                              "AND i.customer_id!=?", (iid, cid))
            if row is not None:
                out.append(row)
        return out

    def _invoice_in_live_plan_by_ext(self, external_id: str) -> bool:
        row = self.db.one("SELECT id FROM invoices WHERE external_id=?", (external_id,))
        return row is not None and self._in_live_plan(row["id"])

    def _in_live_plan(self, iid: int) -> bool:
        return any(iid in self._plan_invoice_ids(p) for p in self.db.q(
            "SELECT invoice_id, invoice_ids FROM plans WHERE status IN ('proposed','approving','approved')"))

    def _contact_plan_card_back(self, external_id: str, cid: int) -> None:
        """מנהל 409: קובץ מחזיר לחשבונית בהסדר את פרטי הקשר המקוריים (הלקוח שאצלו היא רשומה) ⇒ כרטיס «פרטי הקשר
        השתנו … עדכנו וחדשו» כבר לא נכון: יורד, וההשהיה `csv_contact_changed` שהוא הטיל משתחררת (אם אין כרטיס
        כזה פתוח על חשבונית אחרת שלו). audit בלי PII."""
        m = self.db.one("SELECT id FROM messages WHERE intent='csv_contact_plan' AND needs_owner=1 AND message_id=?",
                        (f"csv_contact_plan:{external_id}",))
        if m is None:
            return
        self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
        self.audit("system", "plan_card_resolved", {"message": m["id"], "card": "csv_contact_plan", "why": "back"})
        self._release_contact_pause(cid)

    def _release_contact_pause(self, cid: int) -> None:
        """מנהל 409: ההשהיה `csv_contact_changed` (219א — «שום הודעה לא תצא לפרטים הישנים» של חשבונית בהסדר) קיימת
        רק בגלל כרטיס csv_contact_plan פתוח. כשאין יותר כרטיס כזה על הלקוח ⇒ משתחררת. השהיה אחרת — לא נוגעים."""
        if self.db.one("SELECT 1 FROM messages WHERE intent='csv_contact_plan' AND needs_owner=1 AND customer_id=?",
                       (cid,)):
            return
        if self.db.update("UPDATE customers SET paused_reason=NULL WHERE id=? AND paused_reason='csv_contact_changed'",
                          (cid,)) == 1:
            self.audit("system", "csv_contact_pause_released", {"customer": cid})

    def _apply_deferred_contact_moves(self) -> int:
        """מנהל 409 (גבי מנוע, «הבא» מאז 397): קובץ שינה את פרטי הקשר של חשבונית **בהסדר פעיל** ⇒ היא לא זזה
        (219א: הסדר לא משוכתב במקום) והלקוח הקודם הושהה + כרטיס csv_contact_plan. כשההסדר הסתיים בלי שהחשבונית
        נסגרה (הוחמץ / נדחה / הוחלף) — היא נשארה על הקודם עד הקובץ הבא, וההחמצה שחררה את השהיית ההסדר ⇒ תזכורת
        רגילה נבנתה ל**פרטים הישנים** (בדיוק מה ש-219א חוסם), והכרטיס «עדכנו וחדשו» נשאר על לקוח שכבר לא שלו.
        עכשיו, בכל סבב (לפני בניית התזכורות): ההסדר כבר לא חי ⇒ המעבר שנדחה מתבצע ללקוח שהקובץ האחרון הראה
        (`to` מ-audit `csv_contact_changed_in_plan`), כמו 219א (מחלוקת/הסרה/עיכוב משפטי עוברים; ההשהיה
        `csv_contact_changed` עצמה **לא** — היא הגנה על הפרטים הישנים), תזכורת פעילה מבוטלת, הכרטיס יורד
        (why=moved) וההשהיה של הקודם משתחררת. אם החשבונית כבר עברה (קובץ מאוחר יותר / audit ישן בלי `to`) ⇒ רק
        הכרטיס יורד. audit בלי PII."""
        n = 0
        for m in self.db.q("SELECT id, customer_id, message_id FROM messages WHERE intent='csv_contact_plan' "
                           "AND needs_owner=1 AND message_id IS NOT NULL"):
            ext = m["message_id"].split(":", 1)[1] if ":" in m["message_id"] else ""
            row = self.db.one("SELECT id, customer_id FROM invoices WHERE external_id=? AND status='open'", (ext,))
            if row is None or self._in_live_plan(row["id"]):
                continue
            from_cid = m["customer_id"]
            if row["customer_id"] == from_cid:
                a = self.db.one("SELECT detail FROM audit WHERE action='csv_contact_changed_in_plan' "
                                "AND "
                                "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.invoice')=? "
                                "ORDER BY id DESC LIMIT 1", (row["id"],))
                to = jsonsafe.loads(a["detail"]).get("to") if a else None
                if not to or to == from_cid or not self.db.one("SELECT 1 FROM customers WHERE id=?", (to,)):
                    continue   # audit ישן בלי יעד ⇒ הכרטיס נשאר, בעל העסק מעדכן ידנית
                prev = self.db.one("SELECT opted_out, disputed, paused_reason, legal_hold FROM customers WHERE id=?",
                                   (from_cid,))
                if prev is not None:
                    pause = _inheritable_pause(prev["paused_reason"])
                    self.db.x("UPDATE customers SET disputed=MAX(disputed, ?), "
                              "paused_reason=COALESCE(paused_reason, ?), legal_hold=COALESCE(legal_hold, ?) "
                              "WHERE id=?", (prev["disputed"], pause, prev["legal_hold"], to))
                    self._carry_consent_on_move(prev, from_cid, to, row["id"])
                rot = self._move_invoice(row["id"], from_cid, to)
                if rot is None:
                    continue   # הועברה בינתיים (סבב/קובץ מקבילי) — הכרטיס ייבדק שוב בסבב הבא
                self._cancel_invoice(row["id"], "contact_changed")
                self.audit("system", "csv_contact_changed", {"invoice": row["id"], "from": from_cid, "to": to,
                                                             "deferred": True,
                                                             "upto_reminder": self._last_reminder_id(row["id"]),
                                                             **rot})
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
            self.audit("system", "plan_card_resolved", {"message": m["id"], "card": "csv_contact_plan",
                                                        "why": "moved"})
            if from_cid is not None:
                self._release_contact_pause(from_cid)
            n += 1
        return n

    def _csv_contact_card(self, inv: Invoice, old_cid: int, api: bool = False) -> None:
        key = f"csv_contact_plan:{inv.external_id}"
        if self.db.one("SELECT 1 FROM messages WHERE intent='csv_contact_plan' AND message_id=?", (key,)):
            return
        where = "במערכת החשבוניות" if api else "בקובץ החדש"   # מנהל 414: אותו כרטיס גם ב-API
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,'csv_contact_plan',1,?,?)",
                  (old_cid, f"חשבונית {inv.number} בהסדר תשלומים, ו{where} פרטי הקשר של הלקוח השתנו. "
                   "הלקוח הושהה — שום הודעה לא תצא לפרטים הישנים. עדכנו את הטלפון/המייל בכרטיס הלקוח וחדשו.",
                   key, _iso(self.clock())))

    def _notify_csv_reopened(self, inv: Invoice, iid: int, api: bool = False,
                             prev_source: str | None = None) -> None:
        """מבקר 219ב🟡: חשבונית CSV שנסגרה לפי קובץ («שולם» / יתרה 0) ומופיעה שוב כפתוחה (קובץ ישן שהועלה
        בטעות / ייצוא לא מעודכן) נפתחה מחדש בשקט. עכשיו: כרטיס לבעל העסק — התזכורות עליה ממילא דורשות
        אישור פרטני, והכרטיס אומר לו לבדוק לפני שמאשר. כרטיס אחד לחשבונית ליום."""
        intent = "api_reopened" if api else "csv_reopened"   # מנהל 415: אותו כרטיס גם בסנכרון API
        key = f"{'api' if api else 'csv'}_reopen:{iid}:{self.clock().date().isoformat()}"
        prev = self.db.one("SELECT id, needs_owner FROM messages WHERE intent=? AND message_id=?", (intent, key))
        if prev:
            if not prev["needs_owner"]:   # מנהל 389: ירד (227) והקובץ הישן חזר באותו יום ⇒ הכרטיס חוזר
                self.db.x("UPDATE messages SET needs_owner=1 WHERE id=?", (prev["id"],))
            return
        cust = self.db.one("SELECT customer_id FROM invoices WHERE id=?", (iid,))
        body = (f"חשבונית {inv.number} נסגרה קודם במערכת החשבוניות, ועכשיו היא שוב פתוחה שם (למשל קבלה שבוטלה). "
                "כדאי לוודא שהחוב באמת פתוח; אם היא נפתחה בטעות — סגרו אותה במערכת החשבוניות או השהו את הלקוח."
                if api else
                # מנהל 501: נסגרה במקור הקודם (לפני המעבר לקובץ), לא לפי קובץ — נוסח משלה
                f"חשבונית {inv.number} נסגרה ב{_src_label(prev_source)} — המקור הקודם, לפני המעבר לקובץ — "
                "ובקובץ הזה היא פתוחה. כדאי לוודא שהחוב באמת פתוח (אולי שולמה כבר); אם לא — סמנו שולם. "
                "תזכורת עליה לא תצא בלי אישורכם."
                if prev_source else
                f"חשבונית {inv.number} נסגרה לפי קובץ קודם (שולם / יתרה 0), ובקובץ הזה היא שוב פתוחה. "
                "אם הועלה בטעות קובץ ישן — העלו את הקובץ העדכני; אם החוב באמת פתוח — אפשר להמשיך. "
                "תזכורת עליה לא תצא בלי אישורכם.")
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,?,1,?,?)",
                  (cust["customer_id"] if cust else None, body, intent, key, _iso(self.clock())))
        self.audit("system", "api_invoice_reopened" if api else "csv_invoice_reopened", {"invoice": iid})

    def _notify_paid_mark_still_open(self, marked: list[dict], provider: str) -> int:
        """מנהל 763 (מבקר 326ℹ️): בעל העסק סימן «שולם מחוץ למערכת», והמקור ממשיך להחזיר את המסמך כפתוח. לפי התכנון
        הסנכרון לא פותח אותה — אבל סימון בטעות של חשבונית לא נכונה נשאר שקט לתמיד (החוב ירד מהגבייה ונספר «נגבה»).
        עכשיו: אחרי `PAID_MARK_STILL_OPEN_DAYS` ימים מהסימון ⇒ כרטיס אחד לסימון (המפתח כולל את רגע הסימון: ביטול
        וסימון מחדש ⇒ ספירה חדשה). כרטיס שבעל העסק סגר ב«טופל» לא חוזר. רק סנכרון API — קובץ CSV ישן שמציג אותה
        כפתוחה אינו אות. לא משנה סטטוס, לא פותח חשבונית, לא יוצר תזכורת."""
        n = 0
        now = self.clock()
        label = _src_label(provider)
        for m in marked:
            try:
                days = (now - datetime.fromisoformat(m["owner_paid_at"])).days
            except (TypeError, ValueError):
                continue   # זמן סימון לא קריא (naive / פגום) ⇒ לא מנחשים
            if days < PAID_MARK_STILL_OPEN_DAYS:
                continue
            key = f"paid_mark_open:{m['id']}:{m['owner_paid_at']}"
            if self.db.one("SELECT 1 FROM messages WHERE intent='paid_mark_still_open' AND message_id=?", (key,)):
                continue
            cust = self.db.one("SELECT customer_id FROM invoices WHERE id=?", (m["id"],))
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                      "message_id,created_at) VALUES(?,'system','owner',?,'paid_mark_still_open',1,?,?)",
                      (cust["customer_id"] if cust else None,
                       paid_mark_still_open_text(m["number"], days, label), key, _iso(now)))
            self.audit("system", "paid_mark_still_open", {"invoice": m["id"], "days": days})
            n += 1
        return n

    def _resolve_paid_mark_cards(self, seen: set | None = None, provider: str | None = None) -> int:
        """מנהל 763: כרטיס `paid_mark_still_open` יורד לבד כשהשאלה נפתרה — (א) הסימון בוטל (`reopen_invoice`) או
        הוחלף בסימון אחר; (ב) אחרי סנכרון API **מלא** (`seen` — המזהים שהגיעו פתוחים) המסמך כבר לא פתוח במקור.
        חשבונית של ספק אחר — העדרה מהסנכרון אינה סגירה ⇒ נשאר. `seen=None` ⇒ רק (א)."""
        n = 0
        for m in self.db.q("SELECT id, message_id FROM messages WHERE needs_owner=1 "
                           "AND intent='paid_mark_still_open' AND message_id IS NOT NULL"):
            parts = m["message_id"].split(":", 2)
            try:
                iid, marked_at = int(parts[1]), parts[2]
            except (IndexError, ValueError):
                continue
            inv = self.db.one("SELECT external_id, status, owner_paid_at FROM invoices WHERE id=?", (iid,))
            why = None
            if inv is None or inv["status"] != "closed" or inv["owner_paid_at"] != marked_at:
                why = "mark_undone"
            elif seen is not None and inv["external_id"] not in seen \
                    and (provider is None or _closable_by(provider, inv["external_id"])):
                why = "closed_at_source"
            if why is None:
                continue
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
            self.audit("system", "paid_mark_card_resolved", {"message": m["id"], "invoice": iid, "why": why})
            n += 1
        return n

    def _in_approved_plan(self, iid: int) -> bool:
        return any(iid in self._plan_invoice_ids(p) for p in self.db.q(
            "SELECT invoice_id, invoice_ids FROM plans WHERE status='approved'"))

    def _note_currency_change(self, iid: int, old_cur: str | None, new_cur: str | None, old_agorot: int,
                              new_agorot: int) -> bool:
        """מבקר 244🟠: המקור (קובץ / API / רענון לפני שליחה) שינה את מטבע חשבונית פתוחה. היה: הסכום החדש נקלט
        **במטבע הישן** ⇒ «$1,100» כשהחוב ₪1,100; ובהסדר דולרי הירידה 1,200⇒1,100 נספרה «שולם $100».
        עכשיו (המטבע כבר עודכן ע״י הקורא): תזכורות פעילות על החשבונית מבוטלות, הלקוח מושהה (`currency_changed`,
        לא דורס השהיה קיימת), הסדר מאושר שכולל אותה מוחלף (`superseded` — מטבע ההסדר כבר לא נכון), וכרטיס
        לבעל העסק — אחד לחשבונית ולמעבר. True ⇒ המטבע השתנה (הקורא מדלג על השוואות סכום)."""
        old_c, new_c = (old_cur or "ILS").upper(), (new_cur or "").upper()
        if not new_c or old_c == new_c:
            return False
        self._cancel_invoice(iid, "currency_changed")
        inv = self.db.one("SELECT number, customer_id FROM invoices WHERE id=?", (iid,))
        cid = inv["customer_id"] if inv else None
        if cid is not None:
            self.db.x("UPDATE customers SET paused_reason=COALESCE(paused_reason, 'currency_changed') WHERE id=?",
                      (cid,))
        replaced = []
        for p in self.db.q("SELECT * FROM plans WHERE status='approved'"):
            # מנהל 477: מותנה ב-approved — הסדר שהושלם/הוחמץ בינתיים לא נדרס ל«הוחלף»
            if iid in self._plan_invoice_ids(p) and self.db.update(
                    "UPDATE plans SET status='superseded' WHERE id=? AND status='approved'", (p["id"],)) == 1:
                replaced.append(p["id"])
        key = f"currency_changed:{iid}:{old_c}:{new_c}:{new_agorot}"
        if not self.db.one("SELECT 1 FROM messages WHERE message_id=?", (key,)):
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                      "message_id,created_at) VALUES(?,'system','owner',?,'currency_changed',1,?,?)",
                      (cid, currency_changed_text(inv["number"] if inv else "", old_agorot, old_c, new_agorot,
                                                  new_c, plan=bool(replaced)), key, _iso(self.clock())))
        self.audit("system", "currency_changed", {"invoice": iid, "was": old_c, "now": new_c,
                                                  "was_agorot": old_agorot, "now_agorot": new_agorot,
                                                  "plans_superseded": replaced})
        return True

    def _notify_csv_balance_rose(self, inv: Invoice, iid: int, old_agorot: int, currency: str) -> None:
        """מבקר 225ב🟡: יתרה של חשבונית CSV פתוחה שעלתה בין קבצים (1,200 ⇒ 800 ⇒ 1,200 — קובץ ישן) עברה בשקט,
        והתזכורת חזרה לאישור על הסכום הישן-הגבוה. עכשיו: כרטיס לבעל העסק, כמו csv_reopened. אחד לחשבונית
        ולסכום ליום."""
        key = f"csv_rose:{iid}:{inv.amount_agorot}:{self.clock().date().isoformat()}"
        prev = self.db.one("SELECT id, needs_owner FROM messages WHERE intent='csv_balance_rose' "
                           "AND message_id=?", (key,))
        if prev:
            if not prev["needs_owner"]:   # מנהל 389: ירד (227) והקובץ הישן חזר באותו יום ⇒ הכרטיס חוזר
                self.db.x("UPDATE messages SET needs_owner=1 WHERE id=?", (prev["id"],))
            return
        cust = self.db.one("SELECT customer_id FROM invoices WHERE id=?", (iid,))
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,'csv_balance_rose',1,?,?)",
                  (cust["customer_id"] if cust else None,
                   csv_balance_rose_text(inv.number, old_agorot, inv.amount_agorot, currency),
                   key, _iso(self.clock())))
        self.audit("system", "csv_balance_rose", {"invoice": iid, "was": old_agorot, "now": inv.amount_agorot})

    def _merge_csv_twin(self, inv: Invoice, source: str) -> bool:
        """critic 3.6.4: אותה חשבונית מ-CSV (`csv:{מספר}`) ומה-API היו שני שרשורים. סנכרון API מלא
        «סגר» את עותק ה-CSV ⇒ נספר כ«נגבה» בדשבורד, ומונה 3 התזכורות התחיל מאפס בשרשור החדש.
        API: עותק CSV פתוח באותו מספר (חשבונית 305) מאומץ — מקבל את המזהה של ה-API, וההיסטוריה,
        הלקוח ומצבו (השהיה/מחלוקת/הסרה) נשמרים. CSV: מספר שכבר מגיע מה-API ⇒ השורה מדולגת
        (ה-API הוא מקור האמת). False ⇒ לדלג על השורה."""
        if source == "csv":
            if self.s.source_system == "csv":
                self._adopt_closed_for_csv(inv)
            return self.db.one("SELECT 1 FROM invoices WHERE number=? AND doc_type=? AND "
                               "source!='csv'", (inv.number, inv.doc_type)) is None
        if inv.doc_type != 305 or self.db.one("SELECT 1 FROM invoices WHERE external_id=?",
                                              (inv.external_id,)):
            return True
        twin = self.db.one("SELECT id FROM invoices WHERE external_id=? AND status='open'",
                           ("csv:" + inv.number,))
        if twin:
            self.db.x("UPDATE invoices SET external_id=?, source=? WHERE id=?",
                      (inv.external_id, source, twin["id"]))
            self.audit("system", "csv_invoice_adopted_by_api", {"invoice": twin["id"]})
            self._twin_adopted = getattr(self, "_twin_adopted", set()) | {inv.external_id}   # מבקר 556
        return True

    def _adopt_closed_for_csv(self, inv: Invoice) -> None:
        """מנהל 501 (שארית 🟡 N של 308/492): אחרי מעבר ל-CSV, `_adopt_for_csv` מאמץ רק חשבוניות **פתוחות**. חשבונית
        שהמקור הקודם **סגר** (שולמה/בוטלה שם) ומופיעה בקובץ כפתוחה באותו מספר דולגה בשקט — «יובאו 0», והחוב
        לא נראה בשום מקום. עכשיו: הקובץ הוא המקור ⇒ אותה שורה עוברת לבעלותו (`csv:{מספר}`), וה-ingest מזהה אותה
        כ«נסגרה ונפתחה» ⇒ נפתחת מחדש עם כרטיס `csv_reopened` (נוסח «המקור הקודם») ואישור לפני כל תזכורת.
        «שולם» של בעל העסק (owner_paid_at) ⇒ לא נוגעים (כמו היום). מספר שכבר קיים כ-CSV ⇒ לא נוגעים."""
        new_ext = "csv:" + inv.number
        if self.db.one("SELECT 1 FROM invoices WHERE external_id=?", (new_ext,)):
            return
        row = self.db.one("SELECT id, external_id FROM invoices WHERE number=? AND doc_type=? AND source!='csv' "
                          "AND status='closed' AND owner_paid_at IS NULL ORDER BY id DESC LIMIT 1",
                          (inv.number, inv.doc_type))
        if row is None or self.db.one("SELECT 1 FROM invoices WHERE number=? AND doc_type=? AND source!='csv' "
                                      "AND status='open'", (inv.number, inv.doc_type)):
            return
        prev = provider_of(row["external_id"])
        if self.db.update("UPDATE invoices SET external_id=?, source='csv', adopted_from=? "
                          "WHERE id=? AND status='closed' AND source!='csv'", (new_ext, prev, row["id"])):
            self.audit("system", "api_invoice_adopted_reopened_by_csv", {"invoice": row["id"]})

    def file_source(self) -> bool:
        """מקור שמגיע בקובץ: CSV, או מערכת שמוגדרת kind=csv (EZcount — QA 20.12) כשלא הוזרק לה לקוח API."""
        return self.s.source_system == "csv" or (
            SOURCE_SYSTEMS[self.s.source_system].kind == "csv" and self.gi is None)

    def sync(self) -> dict[str, int]:
        if self.s.source_system == "csv":
            raise RuntimeError("מקור החשבוניות הוא קובץ CSV — אין סנכרון API (ייבוא דרך /settings/source/csv)")
        if self.file_source():
            # QA 20.12: היה «לא הוגדר חיבור ל-EZcount (שלב 1)» — הבטחה לחיבור שלא יגיע
            raise RuntimeError(f"{SOURCE_SYSTEMS[self.s.source_system].label}: החשבוניות מגיעות בקובץ CSV — "
                               "אין סנכרון API (ייבוא דרך /settings/source/csv)")
        if self.gi is None:
            if self.s.source_system == "greeninvoice":
                raise RuntimeError("לא הוגדר חיבור Green Invoice (sandbox)")
            raise RuntimeError(f"לא הוגדר חיבור ל-{SOURCE_SYSTEMS[self.s.source_system].label} "
                               "(שלב 1: mock בלבד)")
        provider = source_provider(self.gi)
        gi = self.gi   # מנהל 752: אותו אובייקט ספק לכל אורך הריצה, גם אם המקור הוחלף בינתיים
        gi.__dict__["malformed"] = 0
        gi.__dict__["malformed_info"] = []
        # מנהל 752 (מבקר 496 · EEEEEEEEEE): המסמכים הפגומים נספרים ברשימה של הריצה הזו (ContextVar), לא במונה
        # המשותף שעל הספק — סנכרון מקביל שמתחיל מאפס את המונה המשותף, והריצה שכבר משכה הייתה קוראת 0 וסוגרת.
        malformed_run: list = []
        run_token = MALFORMED_RUN.set(malformed_run)
        with self._sync_gate:
            self._sync_seq += 1
            seq = self._sync_seq   # סדר תחילת המשיכה: ריצה שהתחילה מאוחר יותר מחזיקה תמונה חדשה יותר
        # הפעלה 121: "היום" של חישוב המועד = שעון השירות (הנפקה רחוקה בעתיד = טעות בשנה)
        as_of_token = AS_OF.set(self.clock().date())
        try:
            if hasattr(gi, "open_debts"):   # ממצא 2.16: החוב אחרי קיזוז זיכויים והמרות 300⇒305
                net = gi.open_debts()
                invs, review = net.invoices, net.review
                self._credited_full = set(getattr(net, "credited", ()) or ())   # מבקר 560
            else:
                invs, review = list(gi.iter_open_invoices()), []
                self._credited_full = set()
        except Exception as e:
            if is_page_cap(e):   # מנהל 431: כרטיס לבעל העסק — עד היום רק הניטור ידע, והממשק שתק
                self._notify_sync_page_cap(provider)
            raise
        finally:
            AS_OF.reset(as_of_token)
            MALFORMED_RUN.reset(run_token)
        self._resolve_sync_page_cap()
        # critic סבב 44: מסמך פגום (סכום/תאריך לא תקין) דולג. ייתכן שזה מסמך פתוח שכבר אצלנו ⇒
        # בסנכרון הזה לא סוגרים כלום (אחרת הוא ייראה «שולם»), ובעל העסק מקבל התראה.
        if not self.s.real_data_allowed:
            # מבקר 222🟡 (שער בטא 4, legal/BETA-GATE.md): «ייבוא CSV **וחיבור API** מקבלים רק נתוני דמו מסומנים».
            # הסביבה מוגבלת ל-sandbox/mock, אבל חשבון sandbox של עסק בבטא יכול להכיל לקוחות אמיתיים שהוקלדו
            # לבדיקה ⇒ אותו שער כמו ב-CSV: כל מסמך (גם זיכוי לבדיקה) נבדק לפני ingest; fail-closed, אין שמירה
            # חלקית, הניסיון ב-audit בלי תוכן. הקוראים (POST /sync ⇒ 403, webhooks, עבודת הבוקר) כבר תופסים.
            blocked = sum(1 for i in (*invs, *(d for d, _ in review))
                          if not _api_gate_ok(i.client_phone, i.client_email))
            if blocked:
                self.audit("system", "api_sync_blocked", {"docs": blocked, "provider": provider})
                raise RealDataBlocked(REAL_DATA_MSG)
        bad = len(malformed_run)
        # מנהל 752: הקליטה עצמה אחת-אחת. ריצה שמשיכתה התחילה **לפני** ריצה שכבר נקלטה מחזיקה תמונה ישנה
        # (חשבונית חדשה שהריצה המאוחרת קלטה חסרה בה, ו-full=True היה סוגר אותה כ«שולמה»).
        # מנהל 753 (מבקר 497 · FFFFFFFFFF): תמונה ישנה **לא נקלטת בכלל** — גם full=False היה פותח מחדש חשבונית
        # שהריצה המאוחרת סגרה כשולמה (הלקוח ששילם חוזר לתור + כרטיס «נפתחה שוב» כוזב), ומחזיר סכום/מועד ישנים.
        # כל מה שיש בה כבר נקלט מהתמונה החדשה יותר; מה שהשתנה מאז ייקלט בסנכרון הבא.
        with self._sync_gate:
            if self._sync_ingested > seq:
                self.audit("system", "sync_stale_snapshot", {"provider": provider, "skipped": len(invs)})
                n = self.db.one("SELECT COUNT(*) AS n FROM invoices WHERE status='open'")["n"]
                return {"open": n, "closed": 0}
            # מנהל 754: שם העסק מהפרופיל וכרטיס המסמכים הפגומים — רק לריצה שנקלטת, ובתוך הנעילה. ריצה ישנה
            # הייתה דורסת שם עסק שהריצה החדשה כבר אימצה, ופותחת כרטיס «מסמכים פגומים» על מסמך שכבר תוקן במקור.
            self.adopt_source_business_name()   # מנהל 565: שם העסק מהפרופיל (אם לא נערך ידנית)
            if bad:
                self._notify_malformed(bad, malformed_run)
            # מבקר 559: רק בסנכרון אמיתי (תמונת חיפוש טרייה) «פתוחה במקור» מונעת סגירה; ingest ישיר = תמונת הקורא
            self._sync_verify_open = True
            try:
                out = self.ingest(invs, review=review, provider=provider, full=not bad)
            finally:
                self._sync_verify_open = False
            self._sync_ingested = max(self._sync_ingested, seq)
            self._resolve_paid_claims_closed_at_source()   # מבקר 224
            self._resolve_csv_cards()   # מנהל 415: כרטיס api_reopened יורד כשהמסמך נסגר שוב
            self._resolve_plan_cards()   # מבקר 237 (plan_amount_changed גם בסנכרון API)
        return out

    def contact_coverage(self) -> dict[str, int]:
        """H10 · R4 (מחקר אונבורדינג 17.12, G6): כיסוי פרטי הקשר של החשבוניות הפתוחות — לפני שבעל העסק עובר על
        הרשימה: «מתוך N חשבוניות פתוחות: X עם נייד, Y עם מייל בלבד, Z בלי פרטי קשר». בלי זה הוא רואה «פחות תזכורות»
        ולא יודע למה. ספירה לפי חשבונית; אותם כללים כמו בבניית התזכורת: SMS רק לנייד ישראלי תקין (קווי ⇒ לא),
        מייל רק לכתובת תקינה. לא תלוי בערוצים שנבחרו — זה מצב הנתונים במקור, לא מה שייצא. בלי PII: רק מספרים.
        R5/H3 (תוספת): `sms_waiting` — מתוך `sms`, חשבוניות שלא יקבלו כלום עד אימות שם השולח: SMS בערוצים, השם לא
        אומת, ואין מסלול מייל (אותו `email_on` כמו בבניית התזכורת). מאומת / SMS לא בערוצים ⇒ 0. בלי זה בעל העסק קורא
        «X עם נייד» ולא יודע שהן ממתינות."""
        out = {"invoices": 0, "sms": 0, "email_only": 0, "none": 0, "sms_waiting": 0}
        gated = "sms" in self.s.channels and not self.sms_sender_ok()
        mail_ok = "email" in self.s.channels and valid_email(self.s.email_reply_to or "")
        for r in self.db.q("SELECT c.phone, c.email FROM invoices i JOIN customers c ON c.id=i.customer_id "
                           "WHERE i.status='open'"):
            out["invoices"] += 1
            if is_il_mobile(normalize_il_phone(r["phone"])):
                out["sms"] += 1
                if gated and not (mail_ok and valid_email(r["email"])):
                    out["sms_waiting"] += 1
            elif valid_email(r["email"]):
                out["email_only"] += 1
            else:
                out["none"] += 1
        return out

    CREDIT_REVIEW = "credit_review"

    def _hold_for_credit_review(self, review: list[tuple[Invoice, str]]) -> int:
        """ממצא 2.16 (שמרני): זיכוי שלא ניתן לשייך לחשבונית ⇒ לא מנחשים את הסכום. הלקוח מושהה
        (paused_reason=credit_review, משתחרר רק ב-resume של בעל העסק) + התראה אחת לבעל העסק.
        התראה לכל צירוף מסמכים — אחרי resume אותו זיכוי לא משהה שוב; זיכוי חדש כן.
        זיכוי שלא מזוהה לשום לקוח קיים (אין מזהה/מייל/טלפון תואם) ⇒ התראה כללית לבעל העסק, בלי
        השהיה של אף לקוח (לא מנחשים למי הוא שייך)."""
        by_cust: dict[str, dict[str, str]] = {}
        for doc, why in review:
            by_cust.setdefault(self._credit_customer_key(doc), {})[doc.external_id] = why
        held = 0
        for key, docs in by_cust.items():
            cust = self.db.one("SELECT * FROM customers WHERE external_id=?", (key,))
            if not cust:
                self._orphan_credit_alert(docs)
                continue
            held += self._hold_customer_for_credit(cust, docs)
        return held

    def _credit_customer_key(self, doc: Invoice) -> str:
        """מבקר 561 KKKKKKKKKKKK 🔴 + 562 LLLLLLLLLLLL: הזיכוי משויך **באותו מפתח שהקליטה נותנת לחשבונית** של אותו
        אדם (`_customer_key_db`), לא ב-`customer_key` הגולמי. היה: (561) בלי מזהה לקוח, דנה ויוסי באותו טלפון נקלטו
        בנפרד (`phone:…` / `phone:…|name:יוסי לוי`, critic 26), וזיכוי של יוסי מופה ל-`phone:…` ⇒ **דנה** הושהתה
        («לדנה יש זיכוי») ויוסי קיבל תזכורת על מלוא החוב; (562) אחרי מעבר API ⇒ CSV דנה שמורה כ-`cl1` ושורת הזיכוי
        מהקובץ מופתה ל-`phone:…` ⇒ כרטיס «אין לקוח תואם» כוזב ודנה לא הושהתה. כאן אותם כללים **בלי תופעות-לוואי**
        (בלי כרטיס shared_contact / audit — זה תפקיד הקליטה): שם אחר באותו קשר ⇒ הלקוח בשם הזה, ואם אין — מפתח
        שאינו קיים ⇒ התראה כללית בלי השהיית אדם אחר (לא מנחשים)."""
        key = self.customer_key(doc)
        if doc.client_external_id or key.startswith("doc:"):
            return key
        name = self._norm_name(doc.client_name)
        row = self.db.one("SELECT name FROM customers WHERE external_id=?", (key,))
        if row is None:
            if name and doc.external_id.startswith("csv:"):
                api = self._api_customer_for_csv(key, name)
                if api is not None:
                    return api
            return key
        if not name and len(self._same_contact_customers(key)) > 1:
            # מבקר 581 · DDDDDDDDDDDDD: זיכוי **בלי שם** בקשר שמשותף לכמה לקוחות ⇒ לא מנחשים (קודם: הראשון שנקלט
            # בטלפון — דנה — הושהה, ויוסי שאולי הזיכוי שלו המשיך לקבל תזכורת). מפתח שאינו קיים ⇒ התראה כללית.
            return f"{key}|name:"
        if not name or not self._norm_name(row["name"]) or self._norm_name(row["name"]) == name:
            return key
        same = self._same_contact_by_name(key, name)
        return same if same is not None else f"{key}|name:{name}"

    def _hold_customer_for_credit(self, cust, docs: dict[str, str]) -> int:
        """1 ⇒ הלקוח הושהה עכשיו (חדש). 0 ⇒ אין חוב פתוח, או שבעל העסק כבר קיבל התראה על אותם
        מסמכים (ואם חידש — זו הכרעה שלו, לא משהים שוב)."""
        if not self.db.one("SELECT 1 FROM invoices WHERE customer_id=? AND status='open'",
                           (cust["id"],)):
            return 0   # אין חוב פתוח ללקוח ⇒ אין על מה להזכיר
        mid = f"credit:{cust['id']}:" + ",".join(sorted(docs))
        if self.db.one("SELECT 1 FROM messages WHERE intent=? AND message_id=?",
                       (self.CREDIT_REVIEW, mid)):
            return 0
        old = cust["paused_reason"] or ""
        # fuzz ב׳ (20.11): קבלה/זיכוי על לקוח שכבר מושהה **השהיה רכה** (הסדר שנולד בשיחה, או הבטחה שפגה לבד —
        # `:until=`) לא נרשמה ⇒ כשההשהיה הרכה השתחררה (הסדר הוחמץ / המועד עבר) התזכורת יצאה למי שכנראה שילם,
        # והרענון שלפני השליחה לא השהה שוב (ההתראה כבר קיימת). credit_review גובר על השהיה רכה; השהיה קשה נשארת.
        if not old or old.split(":", 1)[0] in self.PLAN_PAUSES or ":until=" in old:
            # מנהל 482: מותנה בהשהיה שנקראה — השהיה קשה שנרשמה בינתיים (מחלוקת/הסרה) לא נדרסת לרכה
            self.db.update("UPDATE customers SET paused_reason=? WHERE id=? AND COALESCE(paused_reason,'')=?",
                           (self.CREDIT_REVIEW, cust["id"], old))
        for inv in self.db.q("SELECT id FROM invoices WHERE customer_id=?", (cust["id"],)):
            self._cancel_invoice(inv["id"], self.CREDIT_REVIEW)
        # critic סבב 92: חשבונית שיש עליה קבלה ⇒ חוזרת ל«ממתינה לאישור» ברשימת הפתוחות. «חידוש» של הלקוח לבדו
        # (לחיצה אחת) לא מספיק כדי לתזכר מי שכנראה שילם — צריך «עדיין פתוח» או «כבר שולם» מפורש על החשבונית.
        for ext, why in docs.items():
            if why.startswith("receipt"):
                self.db.x("UPDATE invoices SET open_reviewed_at=NULL WHERE external_id=? AND customer_id=? "
                          "AND status='open'", (ext, cust["id"]))
        label = SOURCE_SYSTEMS[self.s.source_system].label
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,?,1,?,?)",
                  (cust["id"], (f"ל{cust['name'] or 'לקוח'} יש קבלה על חשבונית שעדיין רשומה כפתוחה "
                   "— ייתכן שהלקוח כבר שילם. כדי לא להזכיר למי ששילם, התזכורות ללקוח הזה "
                   f"נעצרו. בדקו ב{label} (סגרו את החשבונית אם שולמה) ואז חדשו את התזכורות"
                   + (" וסמנו את החשבונית ברשימת הפתוחות («עדיין פתוח» או «כבר שולם»)."
                      if self.s.open_review else ".")
                   if any(w.startswith("receipt") for w in docs.values()) else
                   f"ל{cust['name'] or 'לקוח'} יש זיכוי או המרת מסמך שלא הצלחנו "
                   "לשייך בוודאות לחשבונית. כדי לא לדרוש סכום שגוי, התזכורות ללקוח הזה "
                   f"נעצרו. בדקו ב{label} ואז חדשו את התזכורות."), self.CREDIT_REVIEW,
                   mid, _iso(self.clock())))
        self.audit("system", "credit_review", {"customer": cust["id"],
                                               "reasons": sorted(set(docs.values()))})
        return 1

    def _orphan_credit_alert(self, docs: dict[str, str]) -> None:
        mid = "credit:orphan:" + ",".join(sorted(docs))
        if self.db.one("SELECT 1 FROM messages WHERE intent=? AND message_id=?",
                       (self.CREDIT_REVIEW, mid)):
            return
        label = SOURCE_SYSTEMS[self.s.source_system].label
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,?,1,?,?)",
                  (f"נמצא ב{label} זיכוי שלא הצלחנו לשייך לשום לקוח (אין מזהה, מייל או טלפון "
                   "תואמים). בדקו למי הוא שייך, ואם צריך — השהו את התזכורות ללקוח הזה.",
                   self.CREDIT_REVIEW, mid, _iso(self.clock())))
        self.audit("system", "credit_review_orphan", {"docs": len(docs),
                                                      "reasons": sorted(set(docs.values()))})

    def _csv_prefer_known_phone(self, res) -> None:
        """QA 21.12 §1א (Grok): תא עם כמה מספרים שאחד מהם כבר רשום ללקוח/ה **באותו שם** («052… / 050…» אחרי
        שנקלט 050) ⇒ בחרנו את הנייד הראשון ⇒ לקוח כפול, החשבונית עברה אליו ותזכורת חדשה למספר השני — אף שהקובץ לא
        שינה פרטי קשר, רק את הסדר בתא. עכשיו: מספר שכבר רשום ללקוח/ה באותו שם (או בלי שם) עדיף; אחרת — כמו קודם.
        לקוח בשם אחר על אותו מספר לא נחשב (טלפון משותף ⇒ נשאר המסלול הקיים)."""
        if not res.phone_options:
            return
        for lst in (res.invoices, res.credits):
            for k, inv in enumerate(lst):
                opts = res.phone_options.get(inv.number)
                if not opts:
                    continue
                name = self._norm_name(inv.client_name)
                # QA 21.12 (621c423a): מוכר-קווי לא גובר על נייד חדש — «050… / 03…» כשרשום רק 03 ⇒ הנייד (אחרת אין SMS
                # אף שהקובץ נתן נייד). מוכר-נייד עדיין עדיף (אין ירידה בערוץ).
                first_mobile = is_il_mobile(normalize_il_phone(opts[0]))
                for o in opts:
                    if first_mobile and not is_il_mobile(normalize_il_phone(o)):
                        break
                    norm = normalize_il_phone(o)
                    rows = self.db.q("SELECT name, phone FROM customers WHERE external_id=? OR phone=?",
                                     ("phone:" + norm, o))
                    if any((not self._norm_name(r["name"]) or self._norm_name(r["name"]) == name)
                           and normalize_il_phone(r["phone"]) == norm for r in rows):
                        if o != inv.client_phone:
                            lst[k] = replace(inv, client_phone=o)
                            self.audit("system", "csv_phone_known_preferred", {"number": inv.number})
                        break

    def import_csv(self, raw: bytes, actor: str = "owner") -> dict:
        """חלופה ל-API: ייבוא חלקי (לא סוגר חשבוניות שלא בקובץ). שגיאות לפי שורה."""
        from . import csv_import
        from .morning import CSV_LAST_IMPORT_KEY
        res = csv_import.parse(raw, today=self.clock().date())
        self._csv_prefer_known_phone(res)   # QA 21.12 §1א
        aliases = self._csv_leading_zero_aliases(res)   # מנהל 743 (מבקר 489)
        if not self.s.real_data_allowed:
            # גבי משפט (שער בטא 4): גם שורות **זיכוי** (968e9ee: «(500)»/«500-») נושאות שם/טלפון/מייל ונכנסות
            # ל-ingest — השער חל על כל שורה בקובץ, לא רק על חשבוניות (fail-closed, לא תלוי בשיוך הזיכוי)
            bad = [i.number for i in (*res.invoices, *res.credits)
                   if not is_synthetic_contact(i.client_phone, i.client_email)]
            if bad:
                self.audit(actor, "csv_import_blocked", {"rows": len(bad)})
                raise RealDataBlocked(REAL_DATA_MSG)
        with self.db.batch():
            counts = self.ingest(res.invoices, source="csv", full=False,
                                 review=[(c, "csv_negative_balance") for c in res.credits])
            closed = self._csv_close_paid(res)
            self._resolve_paid_claims_closed_at_source()   # מבקר 224
            self._resolve_csv_cards()   # מבקר 227
            self._resolve_plan_cards()   # מבקר 237
            # מנהל 374 (מבקר 217): טריות = מועד הייבוא האחרון שזוהו בו שורות (או קובץ נקי בלי חוב פתוח בכלל),
            # לא MAX(synced_at) של חשבוניות פתוחות — אחרת קובץ שבו הכול שולם לא מוריד את הבאנר לעולם.
            # קובץ שכל שורותיו נדחו לא נחשב טרי (הרשימה לא התעדכנה).
            if res.invoices or res.credits or res.closed or not res.errors:
                self.db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) "
                          "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                          (CSV_LAST_IMPORT_KEY, json.dumps(_iso(self.clock())), _iso(self.clock())))
            self.audit(actor, "csv_import", {"rows": len(res.invoices), "errors": len(res.errors),
                                             "credits": len(res.credits), "closed": closed})
            if aliases:
                self.audit("system", "csv_number_leading_zero_matched", {"rows": len(aliases)})
        return {"imported": counts["open"], "errors": res.errors, "credits": len(res.credits),
                "closed": closed, "date_order": res.date_order,
                # מנהל 743: מספרים שזוהו כחשבונית קיימת למרות אפסים מובילים שונים ⇒ גלוי לבעל העסק
                "number_aliases": [{"file": k, "existing": v} for k, v in aliases.items()],
                # מנהל 681 (VVVVVVV): חשבוניות שנקלטו **בלי מועד** (אין עמודת מועד/תאריך מזוהה, או תא ריק) ⇒ לא
                # תצא עליהן תזכורת. קודם הייבוא דיווח הצלחה ובעל העסק גילה רק מהתראה פר-חשבונית אחרי התכנון.
                "no_due": [i.number for i in res.invoices if i.due is None],
                # מנהל 681 → חיבורים: «תאריך תשלום» פורש כמועד (היו ערכים בעתיד) ⇒ שם העמודה, אחרת ""
                "due_guessed": res.due_guessed,
                "contacts": self.contact_coverage(),   # H10 · R4: כיסוי פרטי קשר אחרי הייבוא
                "amount_check": self._csv_amount_check(res.invoices)}

    def _csv_leading_zero_aliases(self, res) -> dict[str, str]:
        """מנהל 743 (מבקר 489 · YYYYYYYYY): Excel מוחק אפסים מובילים ממספר מסמך («01001» ⇒ «1001»). הזיהוי היה לפי
        המחרוזת המדויקת ⇒ חשבונית פתוחה שנייה לאותו חוב ⇒ תזכורת על סכום כפול. עכשיו, לפני הקליטה: מספר בקובץ
        שכולו ספרות, **שאינו קיים** במאגר, ושקיים במאגר מספר **אחד** שכולו ספרות וזהה לו עד כדי אפסים מובילים ⇒
        השורה מקבלת את המספר הקיים (משנה את `res` במקום). שמרני — לא ממזגים כש:
          · שני המספרים מופיעים באותו קובץ (שתי חשבוניות נפרדות), או שני מספרים בקובץ מתאימים לאותו קיים;
          · יש יותר ממספר קיים אחד מתאים;
          · לשורת חוב / זיכוי: הלקוח של החשבונית הקיימת אינו אותו לקוח (טלפון / מייל / שם).
        שורת «שולם» (אין בה פרטי לקוח בתוצאת הפענוח) מותאמת לפי המספר בלבד. מחזיר {מספר בקובץ: מספר קיים}."""
        rows = {i.number: i for i in (*res.invoices, *res.credits)}
        in_file = set(rows) | set(res.closed)
        found: dict[str, str] = {}
        for num in in_file:
            if not (num.isascii() and num.isdigit()):
                continue
            if self.db.one("SELECT 1 FROM invoices WHERE number=?", (num,)):
                continue
            cands = [r["number"] for r in self.db.q(
                "SELECT DISTINCT number FROM invoices WHERE ltrim(number,'0')=? AND number!=?",
                (num.lstrip("0"), num)) if r["number"].isascii() and r["number"].isdigit()]
            if len(cands) != 1 or cands[0] in in_file:
                continue
            inv = rows.get(num)
            if inv is not None and not self._csv_alias_same_customer(inv, cands[0]):
                continue
            found[num] = cands[0]
        targets = list(found.values())
        found = {k: v for k, v in found.items() if targets.count(v) == 1}
        if found:
            def fix(i):
                to = found.get(i.number)
                return replace(i, number=to, external_id="csv:" + to) if to else i
            res.invoices[:] = [fix(i) for i in res.invoices]
            res.credits[:] = [fix(i) for i in res.credits]
            res.closed[:] = [found.get(n, n) for n in res.closed]
            # מבקר 579 · BBBBBBBBBBBBB: גם רשימת המבוטלים — אחרת «123 מבוטל» סוגר את «0123» כ«נגבה»
            res.cancelled[:] = [found.get(n, n) for n in res.cancelled]
        return dict(sorted(found.items()))

    def _csv_alias_same_customer(self, inv: Invoice, number: str) -> bool:
        """האם אחת החשבוניות הקיימות במספר הזה שייכת לאותו לקוח כמו שורת הקובץ — טלפון, מייל או שם מנורמל."""
        name = self._norm_name(inv.client_name)
        for c in self.db.q("SELECT c.name, c.phone, c.email FROM invoices i JOIN customers c "
                           "ON c.id=i.customer_id WHERE i.number=?", (number,)):
            if inv.client_phone and c["phone"] == inv.client_phone:
                return True
            if inv.client_email and (c["email"] or "").lower() == inv.client_email.lower():
                return True
            if name and self._norm_name(c["name"] or "") == name:
                return True
        return False

    def _resolve_paid_claims_closed_at_source(self, customer_id: int | None = None,
                                              action: str = "paid_claim_confirmed_by_source") -> int:
        """מבקר סבב 224: «שילמתי» ⇒ כרטיס «לבדוק מול הרישומים». כשהמקור (סנכרון API / קובץ CSV) כבר סגר את כל
        החשבוניות הפתוחות של הלקוח — וחשבונית נסגרה **אחרי** הכרטיס — הבדיקה נעשתה: הכרטיס יורד מ«דורש טיפול»
        (audit `paid_claim_confirmed_by_source`). לקוח שעוד יש לו חשבונית פתוחה / שום דבר לא נסגר מאז ⇒ נשאר."""
        n = 0
        for m in self.db.q("SELECT id, customer_id, created_at FROM messages WHERE needs_owner=1 "
                           "AND intent='paid_claim' AND customer_id IS NOT NULL AND (? IS NULL OR customer_id=?)",
                           (customer_id, customer_id)):
            cid = m["customer_id"]
            if self.db.one("SELECT 1 FROM invoices WHERE customer_id=? AND status='open'", (cid,)):
                continue
            if not self.db.one("SELECT 1 FROM invoices WHERE customer_id=? AND status='closed' "
                               "AND closed_at >= ?", (cid, m["created_at"])):
                continue
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
            self.audit("system", action, {"message": m["id"], "customer": cid})
            n += 1
        return n

    def _resolve_csv_cards(self) -> int:
        """מבקר סבב 227🟡: כרטיסי `csv_reopened` / `csv_balance_rose` («אולי הועלה קובץ ישן?») נשארו ב«דורש טיפול»
        גם אחרי שהקובץ הבא כבר פתר את השאלה. עכשיו, אחרי כל ייבוא CSV:
          · csv_reopened — החשבונית נסגרה שוב **אחרי** הכרטיס ⇒ יורד.
          · csv_balance_rose — החשבונית נסגרה אחרי הכרטיס, או שהיתרה חזרה ל≤ הסכום שלפני העלייה ⇒ יורד.
        עוד פתוחה / עדיין מעל הסכום הקודם ⇒ נשאר. audit `csv_card_resolved` (בלי PII). מספר החשבונית נלקח
        מהמפתח (`csv_reopen:{iid}:…` / `csv_rose:{iid}:{סכום}:…`); הסכום הקודם מה-audit של הכרטיס."""
        n = 0
        for m in self.db.q("SELECT id, intent, message_id, created_at FROM messages WHERE needs_owner=1 "
                           "AND intent IN ('csv_reopened','api_reopened','csv_balance_rose') "
                           "AND message_id IS NOT NULL"):
            parts = m["message_id"].split(":")
            try:
                iid = int(parts[1])
                risen = int(parts[2]) if m["intent"] == "csv_balance_rose" else None
            except (IndexError, ValueError):
                continue
            inv = self.db.one("SELECT status, closed_at, amount_agorot FROM invoices WHERE id=?", (iid,))
            if inv is None:
                continue
            why = None
            if inv["status"] == "closed" and (inv["closed_at"] or "") >= m["created_at"]:
                why = "closed"
            elif m["intent"] == "csv_balance_rose" and inv["status"] == "open":
                was = self._csv_rose_was(iid, risen, m["created_at"])
                if inv["amount_agorot"] <= (was if was is not None else risen - 1):
                    why = "balance_back"
            if why is None:
                continue
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
            self.audit("system", "csv_card_resolved", {"message": m["id"], "invoice": iid,
                                                        "card": m["intent"], "why": why})
            n += 1
        return n

    def _resolve_plan_cards(self) -> int:
        """מבקר סבב 237🟡: כרטיסי הסדר — `csv_contact_plan` («פרטי הקשר השתנו … עדכנו וחדשו») ו-`plan_amount_changed`
        («הסכום עלה בזמן ההסדר») — נשארו ב«דורש טיפול» אחרי שהמקור סימן את החשבונית «שולם» וההסדר הושלם: בעל העסק
        התבקש לעדכן טלפון ולחדש לקוח על חשבונית ששולמה. עכשיו (כמו 227/224): החשבונית נסגרה **אחרי** הכרטיס, או
        ההסדר completed ⇒ הכרטיס יורד. audit `plan_card_resolved` (בלי PII). עוד פתוחה ⇒ נשאר."""
        self._complete_missed_plans()   # מנהל 402
        n = self._apply_deferred_contact_moves()   # מנהל 409
        for m in self.db.q("SELECT id, intent, message_id, created_at FROM messages WHERE needs_owner=1 "
                           "AND intent IN ('csv_contact_plan','plan_amount_changed','plan_missed') "
                           "AND message_id IS NOT NULL"):
            parts = m["message_id"].split(":")
            inv, plan = None, None
            if m["intent"] == "plan_missed" and len(parts) == 2:
                try:
                    plan = self.db.one("SELECT status FROM plans WHERE id=?", (int(parts[1]),))
                except ValueError:
                    continue
            if m["intent"] == "csv_contact_plan" and len(parts) >= 2:
                inv = self.db.one("SELECT id, status, closed_at FROM invoices WHERE external_id=?",
                                  (":".join(parts[1:]),))
            elif m["intent"] == "plan_amount_changed" and len(parts) >= 3:
                try:
                    pid, iid = int(parts[1]), int(parts[2])
                except ValueError:
                    continue
                inv = self.db.one("SELECT id, status, closed_at FROM invoices WHERE id=?", (iid,))
                plan = self.db.one("SELECT status FROM plans WHERE id=?", (pid,))
            why = None
            if inv and inv["status"] == "closed" and (inv["closed_at"] or "") >= m["created_at"]:
                why = "closed"
            elif plan and plan["status"] == "completed":
                why = "plan_completed"
            if why is None:
                continue
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
            self.audit("system", "plan_card_resolved", {"message": m["id"], "card": m["intent"], "why": why})
            n += 1
        return n + self._resolve_plan_request_cards()

    def _resolve_plan_request_cards(self, customer_id: int | None = None) -> int:
        """מנהל 460 (מבקר 283🟡): «אפשר לשלם ב-3 תשלומים?» (`plan_request`, needs_owner=1) נשאר «דורש טיפול שלך»
        לנצח אחרי שהצעת הפריסה אושרה ויצאה, הלקוחה «מאשר» וההסדר בתוקף. עכשיו: הסדר של אותו לקוח שנוצר **אחרי**
        הבקשה ונמצא ב-approved/completed (בעל העסק כבר אישר ושלח) ⇒ הכרטיס יורד. הסדר שנדחה/הוצע-בלבד ⇒ נשאר.
        מותנה (`AND needs_owner=1`) ⇒ אין שורת יומן כפולה במקביל. audit `plan_request_resolved` (בלי PII; פעולה
        נפרדת מ-`plan_card_resolved` כדי לא לערבב עם כרטיסי ההסדר של 237/402/409)."""
        sql = ("SELECT m.id FROM messages m WHERE m.needs_owner=1 AND m.intent='plan_request' "
               "AND m.customer_id IS NOT NULL AND EXISTS (SELECT 1 FROM plans p WHERE p.customer_id=m.customer_id "
               "AND p.status IN ('approved','completed') AND p.created_at >= m.created_at)")
        args: tuple = ()
        if customer_id is not None:
            sql += " AND m.customer_id=?"
            args = (customer_id,)
        n = 0
        for m in self.db.q(sql, args):
            if self.db.update("UPDATE messages SET needs_owner=0 WHERE id=? AND needs_owner=1", (m["id"],)):
                self.audit("system", "plan_request_resolved", {"message": m["id"], "why": "plan_in_force"})
                n += 1
        return n

    def _complete_missed_plans(self) -> list[int]:
        """מנהל 402: הסדר שסומן «הוחמץ» וכל חשבוניותיו נסגרו מאז (קובץ/סנכרון/סימון ידני) ⇒ `completed`, כמו
        ב-`_sweep_plans` (אותו כלל: יתרה פתוחה ≤ התוספת שנרשמה). לפני כן נשאר «הוחמץ» לנצח והכרטיס «לא התקבל»
        נשאר ב«דורש טיפול» על חשבונית ששולמה. תשלום חלקי ⇒ ללא שינוי (חזרה ל-approved = הכרעת בעל העסק).
        audit `plan_completed` עם `after_missed` (בלי PII).
        מנהל 552 (ℹ️ 550): אותו דבר להסדר `approved` — עד עכשיו רק ריצת התכנון היומית (`_sweep_plans`) סימנה
        «הושלם», ואחרי הסנכרון/הקובץ/הסימון הידני שסגר את התשלום האחרון בעל העסק ראה «מאושר 3/3» עד הבוקר. אותן
        תופעות לוואי בדיוק כמו ב-`_sweep_plans` (ניקוי ההצעה, שחרור השהיית ההסדר); הסדר בלי לוח — ללא שינוי."""
        done: list[int] = []
        for p in self.db.q("SELECT * FROM plans WHERE status IN ('missed','approved') ORDER BY id"):
            was = p["status"]
            items = self._plan_items(p)
            if items is None or (was == "approved" and not items):
                continue   # מנהל 602: לוח פגום ⇒ לא משלימים בעיוור (ולא מפילים את כל הריצה)
            open_now = self.db.one("SELECT COALESCE(SUM(amount_agorot),0) n FROM invoices WHERE status='open' "
                                   "AND id IN (SELECT value FROM json_each(?))",
                                   (json.dumps(self._plan_invoice_ids(p)),))["n"]
            if open_now > self._plan_raised(p):
                continue
            if self.db.update("UPDATE plans SET status='completed' WHERE id=? AND status=?", (p["id"], was)) == 1:
                if was == "missed":
                    self.audit("system", "plan_completed", {"plan": p["id"], "after_missed": True})
                else:   # ההצעה בשיחה נשארת עד ריצת התכנון (`_sweep_plans` ⇒ `_clear_completed_offers`), כדי ש«מאשר»
                    # מאותו יום יקבל את כרטיס האמת של 399 («סומנה כשולמה», בלי טיוטה) ולא «❓ לא זיהיתי»
                    self.audit("system", "plan_completed", {"plan": p["id"], "at_sync": True})
                self._release_completed_plan_pause(p, self.clock().date())
                done.append(p["id"])
        return done

    def _resolve_rename_cards(self) -> int:
        """מנהל 394 (ממצא QA 393🟡): כרטיס «אולי שינוי שם?» (388) ביקש «העלו קובץ עם כולן; גבי תאחד» — ואחרי שבעל
        העסק עשה בדיוק את זה והאיחוד הצליח, הכרטיס נשאר ב«דורש טיפול» עם כותרת «נשמרו כלקוחות נפרדים» שכבר לא נכונה.
        עכשיו, בסוף כל ייבוא/סנכרון, לפי `payload` של הכרטיס (מזהים פנימיים בלי PII: החשבונית + הלקוח שהחזיק בה):
          · החשבונית עברה לשם החדש, ולשם הקודם לא נשארה אף חשבונית פתוחה (קובץ עם כולן ⇒ איחוד) ⇒ יורד;
          · החשבונית חזרה ללקוח שהחזיק בה (קובץ בשם הקודם) ⇒ אין עוד פיצול שלה ⇒ יורד.
        עוד חשבונית פתוחה בשם הקודם (המצב שהכרטיס מתאר) / החשבונית נסגרה ⇒ נשאר. אדם שלישי באותו טלפון לא משנה
        את ההכרעה. audit `shared_contact_resolved` (בלי PII). כרטיסי נוסח 26 (בלי payload) — ללא שינוי."""
        n = 0
        for m in self.db.q("SELECT id, payload, created_at FROM messages WHERE needs_owner=1 "
                           "AND intent='shared_contact' AND payload IS NOT NULL"):
            try:
                info = jsonsafe.loads(m["payload"] or "{}")
                iid, frm = info.get("rename_invoice"), info.get("from_customer")
            except (ValueError, AttributeError):
                continue
            if not isinstance(iid, int) or not isinstance(frm, int):
                continue
            own = self.db.one("SELECT customer_id FROM invoices WHERE id=? AND status='open'", (iid,))
            if own is None:
                continue
            if own["customer_id"] == frm:
                # «חזרה» רק אם החשבונית באמת עברה ממנו וחזרה (audit csv_contact_changed אחרי הכרטיס; גם API מ-396).
                if not self._moved_back_since(iid, frm, m["created_at"]):
                    continue
                why = "back"
            elif self.db.one("SELECT 1 FROM invoices WHERE customer_id=? AND status='open'", (frm,)):
                continue
            else:
                why = "united"
            self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (m["id"],))
            self.audit("system", "shared_contact_resolved", {"message": m["id"], "invoice": iid, "why": why})
            n += 1
        return n

    def _moved_back_since(self, iid: int, cid: int, at: str) -> bool:
        for a in self.db.q("SELECT detail FROM audit WHERE action='csv_contact_changed' AND at>=? ORDER BY id DESC",
                           (at,)):
            try:
                d = jsonsafe.loads(a["detail"] or "{}")
            except ValueError:
                continue
            if d.get("invoice") == iid:
                return d.get("to") == cid
        return False

    def _csv_rose_was(self, iid: int, risen: int, at: str) -> int | None:
        """הסכום שלפני העלייה — מה-audit `csv_balance_rose` שנכתב יחד עם הכרטיס."""
        for a in self.db.q("SELECT detail FROM audit WHERE action='csv_balance_rose' AND at=? ORDER BY id DESC",
                           (at,)):
            try:
                d = jsonsafe.loads(a["detail"] or "{}")
            except ValueError:
                continue
            if d.get("invoice") == iid and d.get("now") == risen and isinstance(d.get("was"), int):
                return d["was"]
        return None

    def _csv_close_paid(self, res) -> int:
        """מנהל 374 (מבקר 217🟠): ייבוא CSV חלקי לא סוגר חשבונית **שלא** בקובץ — אבל שורה שהקובץ מסמן במפורש
        «שולם»/«מבוטל»/יתרה 0 היא ראיה שהחוב נסגר (כמו סנכרון API). קודם השורה דולגה ⇒ החשבונית נשארה פתוחה
        (חוב בדשבורד). רק חשבונית CSV פתוחה באותו מספר; מספר שמופיע באותו קובץ גם כפתוח/זיכוי ⇒ סותר ⇒ לא
        נסגר. חשבונית שהגיעה מה-API לא נסגרת מ-CSV (ה-API הוא מקור האמת)."""
        live = {i.number for i in (*res.invoices, *res.credits)}
        now = _iso(self.clock())
        n = 0
        for num in dict.fromkeys(res.closed):
            if num in live:
                continue
            row = self.db.one("SELECT id FROM invoices WHERE external_id=? AND source='csv' AND status='open'",
                              ("csv:" + num,))
            if not row:
                continue
            # מנהל 482: מותנה — נסגרה בינתיים במסלול אחר ⇒ לא נדרסת ולא נספרת
            # מבקר 557 (GGGGGGGGGGGG): «מבוטל» בקובץ ⇒ close_reason='cancelled' (כמו API, מנהל 496) — לא «נגבה»
            reason = "cancelled" if num in set(getattr(res, "cancelled", ()) or ()) else None
            if self.db.update("UPDATE invoices SET status='closed', closed_at=?, close_reason=? WHERE id=? "
                              "AND status='open'", (now, reason, row["id"])):
                n += 1
            self._cancel_invoice(row["id"], "invoice_closed")
        return n

    def _csv_amount_check(self, invoices) -> list[dict]:
        """הפעלה 124: סכום חריג (פי 50 מהרגיל ללקוח) כבר ברגע הייבוא — לא רק בתכנון. בעל העסק רואה
        את השורה מיד, כשהקובץ עוד פתוח אצלו, וגם מקבל את אותה התראה (מפתח זהה ⇒ בלי כפילות בתכנון)."""
        rows = [r for r in (self.db.one("SELECT * FROM invoices WHERE external_id=? AND status='open'",
                                        (i.external_id,)) for i in invoices) if r]
        out = []
        for inv, usual in self._amount_outliers(rows):
            cust = self.db.one("SELECT * FROM customers WHERE id=?", (inv["customer_id"],))
            if cust:
                self._notify_amount_check(inv, cust, usual)
            out.append({"number": inv["number"], "amount_agorot": inv["amount_agorot"],
                        "usual_agorot": usual, "currency": inv["currency"]})
        return out

    # ---------- payment link ----------
    def _payment_link(self, inv_row) -> str | None:
        """קישור לעמוד התשלום של העסק (Green Invoice/Meshulam/Bit) — רק מדומיין מותר.
        לא נוצר שום מסמך/דף תשלום בחשבונית ירוקה (ממצא מבקר 2.0.5; הכרעת מאיר 6.11)."""
        return paylinks.resolve(doc_link=inv_row["payment_url"] or "",
                                # מנהל 563 (YYY): מספר עם טלפון ⇒ בלי `invoice=` (העמוד הכללי), כמו מספר ריק (47)
                                static_link=self.s.payment_page, number=customer_doc_number(inv_row["number"]),
                                allowed=self.s.allowed_payment_domains)

    def _invoice_obj(self, r) -> Invoice:
        c = self.db.one("SELECT * FROM customers WHERE id=?", (r["customer_id"],))
        return Invoice(r["external_id"], r["number"], r["doc_type"], r["amount_agorot"],
                       r["currency"], None, None, c["external_id"], c["name"], c["phone"],
                       c["email"])

    def _short_code(self, inv_row) -> str:
        """מנהל 592 (סריקת check-then-write): הקוד נקרא **מה-DB** ולא מהשורה שהועברה (ייתכן שנקראה לפני ביטול
        `revoke_short_codes` / מעבר `_rotate_code_on_move` ⇒ היה נשלח קוד מבוטל, או קוד של הלקוח הקודם ללקוח
        החדש). הנפקה = UPDATE מותנה `short_code IS NULL`: שתי הנפקות מקבילות (תזכורת + עמוד/תשובה) לא דורסות
        זו את זו — היה: השנייה דרסה ⇒ הקישור בהודעה הראשונה החזיר 404."""
        cur = self.db.one("SELECT short_code FROM invoices WHERE id=?", (inv_row["id"],))
        if cur is None:   # שורה שאינה ב-DB (קריאה ישירה בבדיקות) — ההתנהגות הקודמת
            cur = {"short_code": inv_row["short_code"]}
        while not cur["short_code"]:
            while True:
                code = "".join(secrets.choice(_B62) for _ in range(7))
                if not self.db.one("SELECT 1 FROM invoices WHERE short_code=?", (code,)):
                    break
            # מנהל 593 (ביקורת 383 על 592): לא מנפיקים קוד לחשבונית שהותממה (ר-10 איפס את הקוד והקישור) — היה:
            # שורה שנקראה לפני `purge_closed` ⇒ קוד חדש נכתב על שורה מותממת (ר-10 = אין קישור חי)
            if self.db.update("UPDATE invoices SET short_code=? WHERE id=? AND short_code IS NULL "
                              "AND purged_at IS NULL", (code, inv_row["id"])) == 1:
                return code
            cur = self.db.one("SELECT short_code, purged_at FROM invoices WHERE id=?", (inv_row["id"],))
            if cur is None or cur["purged_at"]:
                return code   # לא נשמר ⇒ /p/{code} = 404, כמו כל קוד שאינו קיים
        return cur["short_code"]

    def revoke_short_codes(self, customer_id: int, why: str) -> int:
        """מבקר סבב 163: הקוד הקצר (/p/{code}) נשלח לכתובת שהתבררה כשגויה ⇒ מי שמחזיק אותו הוא זר. הקוד
        מבוטל (`short_code=NULL`) — העמוד מחזיר 404, והזר לא יכול לרשום «שילמתי»/«פריסה» בשם הלקוח. הלקוח
        האמיתי יקבל קוד חדש בהודעה הבאה לכתובת המתוקנת (`_short_code` מנפיק מחדש כשהשדה ריק)."""
        rows = self.db.q("SELECT id FROM invoices WHERE customer_id=? AND short_code IS NOT NULL",
                         (customer_id,))
        for r in rows:
            self.db.x("UPDATE invoices SET short_code=NULL WHERE id=?", (r["id"],))
        n = len(rows)
        # מנהל 791: גם בלי קוד חי — קוד ישן שיצא מחשבונית במעבר (`old_code_sha`) יכול לחזור לחיים אם החשבונית
        # חזרה ללקוח (`_moved_back_invoice`); רישום הביטול הוא שמשאיר אותו מת.
        if n or self.db.one("SELECT 1 FROM audit WHERE action='csv_contact_changed' AND "
                            "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.from')=? AND "
                            "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.old_code_sha') "
                            "IS NOT NULL", (customer_id,)):
            self.audit("system", "short_codes_revoked", {"customer": customer_id, "via": why, "n": n})
        return n

    def short_url(self, inv_row) -> str:
        return f"{self.s.public_base_url}/p/{self._short_code(inv_row)}"

    def new_unsub_token(self, customer_id: int, channel: str | None = None, addr: str | None = None) -> str:
        """טוקן חדש (128 ביט, ממצא 2.3.1) לכל הודעה. ב-DB נשמר רק ה-sha256 ⇒ הקישורים הישנים
        ממשיכים לעבוד, ודליפת הטבלאות לא מאפשרת להסיר לקוחות בשמם.
        מנהל 458 (מבקר 282🟡): `channel`/`addr` = לאן ההודעה עם הקישור יוצאת בפועל ⇒ נרשם ב-sent_to כרשומה
        מסומנת [ערוץ, גיבוב, "to"] (לצד כתובות הלקוח בהנפקה — לזיהוי) ⇒ בלחיצה הכתובת הזו נחסמת תמיד."""
        tok = secrets.token_urlsafe(16)
        c = self.db.one("SELECT phone, email FROM customers WHERE id=?", (customer_id,))
        sent: list[list[str]] = self._contact_hashes(c) if c else []
        if channel in ("sms", "email"):
            a = addr if addr is not None else (c[{"sms": "phone", "email": "email"}[channel]] if c else "")
            if (a or "").strip() and (channel == "email" or normalize_il_phone(a)):
                h = self.addr_hash(channel, a)
                sent = [e for e in sent if e != [channel, h]] + [[channel, h, "to"]]
        self.db.x("INSERT INTO link_tokens(token_hash,customer_id,kind,created_at,sent_to) "
                  "VALUES(?,?, 'unsub', ?, ?)", (token_hash(tok), customer_id, _iso(self.clock()),
                                                 json.dumps(sent) if sent else None))
        return tok

    def _unsub_customer(self, token: str):
        if not token or len(token) > 64:
            return None
        return self.db.one("SELECT customer_id id, sent_to FROM link_tokens WHERE token_hash=? "
                           "AND kind='unsub'", (token_hash(token),))

    def _contact_hashes(self, c) -> list[list[str]]:
        """מנהל 457: [[ערוץ, addr_hash]] של הכתובות הנוכחיות של לקוח (טלפון תקין / מייל)."""
        out = []
        if c["phone"] and normalize_il_phone(c["phone"]):
            out.append(["sms", self.addr_hash("sms", c["phone"])])
        if (c["email"] or "").strip():
            out.append(["email", self.addr_hash("email", c["email"])])
        return out

    def _stale_link_targets(self, cust, sent) -> list[tuple[str, str]] | None:
        """מנהל 457 (מבקר 281🟠, משפחת 265): קישור הסרה (/u/) או «הפסיקו» (/p/) שנשלח לכתובות **שכבר אינן**
        של הלקוח (המקור החליף טלפון ומייל). מחזיר את (ערוץ, גיבוב) של הכתובות שאליהן נשלח — רק כשאף אחת מהן אינה
        כתובת נוכחית של הלקוח. לא ידוע לאן נשלח (טוקן/הודעה ישנים) או שאחת מהן עדיין שלו ⇒ None (הסרת הלקוח,
        כמו קודם — שמרני: ייתכן שזה הוא)."""
        targets = {(str(e[0]), str(e[1])) for e in (sent or [])
                   if isinstance(e, (list, tuple)) and len(e) >= 2 and e[0] in ("sms", "email") and e[1]}
        if not targets:
            return None
        if targets & {(ch, h) for ch, h in self._contact_hashes(cust)}:
            return None
        return self._delivered_targets(sent) or sorted(targets)

    @staticmethod
    def _delivered_targets(sent) -> list[tuple[str, str]]:
        """מנהל 458 (מבקר 282🟡): הכתובות שאליהן ההודעה עם הקישור יצאה בפועל (רשומות מסומנות "to").
        טוקן ישן (457 ולפני) בלי סימון ⇒ [] (לא יודעים — לא חוסמים מעבר למה שחסמנו קודם)."""
        return sorted({(str(e[0]), str(e[1])) for e in (sent or [])
                       if isinstance(e, (list, tuple)) and len(e) >= 3 and e[2] == "to"
                       and e[0] in ("sms", "email") and e[1]})

    def _suppress_delivered(self, cid: int, targets, how: str) -> None:
        """מנהל 458 (מבקר 282🟡): בהסרה מלאה של הלקוח — גם הכתובת שאליה נשלח הקישור נחסמת, גם אם כבר אינה
        שלו (הוחלף רק המייל ⇒ המייל הישן שביקש הסרה לא נשאר פתוח לשיוך עתידי). כתובת נוכחית — `_opt_out` כבר
        חסם (ולא נכתוב שורה כפולה ליומן ההסרה החיצוני)."""
        c = self.db.one("SELECT phone, email FROM customers WHERE id=?", (cid,))
        cur = {(ch, h) for ch, h in self._contact_hashes(c)} if c else set()
        for ch, h in targets or []:
            if (ch, h) not in cur and not self.db.one("SELECT 1 FROM suppressions WHERE hash=?", (h,)):
                self._suppress_hash(ch, h, how)

    def _code_sent_hashes(self, cid: int, code: str) -> list[tuple[str, str]]:
        """מנהל 457: לאן נשלח קישור /p/<code> ללקוח — `to` מרשומות השליחה שגוף ההודעה מכיל את הקוד."""
        if not code or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", code):
            return []
        out = set()
        for m in self.db.q("SELECT channel, payload FROM messages WHERE customer_id=? AND direction='out' "
                           "AND instr(body, ?) > 0", (cid, f"/p/{code}")):
            try:
                to = str(jsonsafe.loads(m["payload"] or "{}").get("to") or "")
            except (ValueError, AttributeError):
                to = ""
            if to and m["channel"] in ("sms", "email"):
                out.add((m["channel"], self.addr_hash(m["channel"], to)))
        return sorted(out)

    def _stale_link_opt_out(self, cust, targets: list[tuple[str, str]], how: str) -> None:
        """מנהל 457: «הסירו אותי» מקישור שנשלח לכתובת קודמת ⇒ חוסמים את הכתובת **שאליה נשלח** (היא שביקשה);
        לקוחות שזו עדיין הכתובת שלהם — מוסרים (כתובת משותפת); הלקוח עצמו לא מוסר והכתובות החדשות שלו לא נחסמות
        ⇒ כרטיס לבעל העסק. אותו עיקרון כמו DLR 201 (265)."""
        hit = set()
        for ch, h in targets:
            self._suppress_hash(ch, h, how)
            for o in self.db.q("SELECT id, phone, email FROM customers WHERE opted_out=0 AND id!=?", (cust["id"],)):
                if [ch, h] in self._contact_hashes(o):
                    hit.add(o["id"])
        for oid in sorted(hit):
            self._opt_out(oid, how)
        body = ("קישור הסרה מהודעה ישנה נלחץ — ההודעה נשלחה לטלפון/מייל הקודם של הלקוח/ה. הכתובת הקודמת נחסמה; "
                "הטלפון/המייל הנוכחי לא נחסם והתזכורות ממשיכות אליו. אם זה אותו אדם — הסירו ידנית.")
        if not self.db.one("SELECT 1 FROM messages WHERE customer_id=? AND intent='optout_old_address' "
                           "AND needs_owner=1", (cust["id"],)):
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
                      " VALUES(?,'system','owner',?, 'optout_old_address', 1, ?)",
                      (cust["id"], body, _iso(self.clock())))
        self.audit("customer", "optout_old_address", {"customer": cust["id"], "via": how,
                                                      "channels": sorted({ch for ch, _ in targets}),
                                                      "shared": sorted(hit)})

    def _targets_suppressed(self, targets) -> bool:
        return bool(targets) and all(self.db.one("SELECT 1 FROM suppressions WHERE hash=?", (h,))
                                     for _, h in targets)

    def unsub_url(self, token: str) -> str:
        return f"{self.s.public_base_url}/u/{token}"

    # ---------- message building ----------
    def build_messages(self, invs, cust, step_idx: int,
                       link: str) -> tuple[list[Message], str | None]:
        """invs = החשבוניות שהתזכורת כוללת (לפי מועד; הראשונה = עוגן). אחת ⇒ הנוסח הרגיל, אות-באות.
        כמה ⇒ נוסח מאוחד (critic 15.1/2.12): סה״כ + מספרים (או כמה, אם ארוך), קישור קצר אחד לעמוד
        שמפרט את כולן. במייל המאוחד הקישור הוא אותו עמוד (כל חשבונית וקישור התשלום שלה שם)."""
        if not isinstance(invs, (list, tuple)):
            invs = [invs]
        inv_row = invs[0]
        if self.business_name_blocked():
            return [], NAME_BLOCK   # מנהל 734: שם העסק עצמו פסול ⇒ אין נוסח שאפשר לשלוח
        # קישור ההסרה נכנס רק במייל (templates.render_email) ⇒ sent_to מסמן את המייל (מנהל 458)
        unsub = self.unsub_url(self.new_unsub_token(cust["id"], "email", cust["email"]))
        short = self.short_url(inv_row)
        step: templates.Step | templates.MultiStep
        step = templates.STEPS[step_idx] if len(invs) == 1 else templates.STEPS_MULTI[step_idx]
        # מבקר 333 · הכרעת Grok 21.12: התזכורת הראשונה אחרי הבטחה שפגה ⇒ נוסח «ציינת שתוכל/י לשלם עד … — רק
        # מוודאים שהכול בסדר» (במקום ידידותית/פריסה; «אחרונה» לא משתנה). אותו תנאי של האות לבעלים.
        lapsed = self.promise_lapsed_for(cust["id"]) if step.key in templates.PROMISE_LAPSED_STEPS else None
        # מבקר 741/743: מצטטים תאריך רק כשהלקוח/ה נקב/ה בו — לא סוף-ההשהיה (תאריך+1), לא תקרה ולא ברירת-מחדל
        said = self.promise_said_for(cust["id"], lapsed) if lapsed else None
        if lapsed:
            step = templates.lapsed_step(step, dated=said is not None)
        if len(invs) != 1:
            link = short

        link_full = link
        link_nonum = link
        if len(invs) == 1 and link and link == self._payment_link(inv_row):
            # מנהל 566: מספר שהוסתר מהנוסח לא נשאר ב-`invoice=` של הקישור הסטטי (כמו YYY)
            link_nonum = paylinks.resolve(doc_link=inv_row["payment_url"] or "", static_link=self.s.payment_page,
                                          number="", allowed=self.s.allowed_payment_domains) or link

        def _fields(name: str, hide_num: bool = False) -> dict[str, str]:
            link = link_nonum if hide_num else link_full
            if len(invs) == 1:
                f = templates.fields(biz=self.s.business_name, name=name,
                                     num="" if hide_num else inv_row["number"],
                                     amount_agorot=inv_row["amount_agorot"],
                                     currency=inv_row["currency"], link=link, unsub=unsub, short=short,
                                     two_way=self.s.sms_two_way)
            else:
                f = templates.fields_multi(biz=self.s.business_name, name=name,
                                           invoices=[("" if hide_num else r["number"], r["amount_agorot"])
                                                     for r in invs],
                                           currency=inv_row["currency"], link=link, unsub=unsub,
                                           short=short, two_way=self.s.sms_two_way)
            if said:
                f["date"] = templates.fmt_promise_date(said)
            return f

        phone = normalize_il_phone(cust["phone"])
        sms_ok = "sms" in self.s.channels and is_il_mobile(phone)
        sms_on = sms_ok and self.sms_sender_ok()   # R5/H3: שם שולח שלא אומת ⇒ אין SMS (מייל במקום, או המתנה)
        email_ok = "email" in self.s.channels and valid_email(cust["email"])
        # review חור 6: המייל אומר «השיבו למייל הזה». בלי Reply-To לתיבה של העסק (או ל-inbound שלנו)
        # «שילמתי» הולך לכתובת מתה והתזכורות ממשיכות ⇒ ערוץ המייל חסום עד שמוגדר Reply-To.
        email_on = email_ok and valid_email(self.s.email_reply_to)

        shown = tuple(templates.shown_doc_number(r["number"]) for r in invs)   # מנהל 565 AAAA

        def _render(name: str, hide_num: bool = False) -> list[Message] | None:
            f = _fields(name, hide_num)
            nums = () if hide_num else shown
            link = link_nonum if hide_num else link_full
            out: list[Message] = []
            if sms_on:
                sms = templates.render_sms(step, f)
                # ר-1 (team/legal.md): מסנן הניסוח חוסם — לא מזהיר
                if compliance.violations(sms, compliance.Rules(
                        business=self.s.business_name, payment_link=short, doc_numbers=nums,
                        max_sms_chars=templates.SMS_HARD_MAX,
                        allow_debt_word=templates.debt_word_allowed(step.key))):
                    return None
                out.append(Message("sms", phone, sms))
            if email_on:
                subj, text, html = templates.render_email(step, f)
                # ר-1 גם על המייל (מבקר סבב 3 🟠): שם לקוח מ-CSV עם «תביעה»/קישור זר נחסם
                if compliance.violations(subj + "\n" + text, compliance.Rules(
                        business="", payment_link=link, unsubscribe_url=unsub, channel="email", doc_numbers=nums,
                        own_name=self.s.business_name,
                        allow_debt_word=templates.debt_word_allowed(step.key))):
                    return None
                out.append(Message("email", cust["email"], text, subject=subj, html=html,
                                   unsubscribe_url=unsub))
            return out

        # מבקר 347 HHH: טלפון בשם הלקוח («050-9999999 התקשרו») ⇒ מספר זר + הנחיה מגיעים ללקוח ⇒ פנייה בלי שם
        nm = "" if _PHONE_IN_NAME.search(cust["name"] or "") else cust["name"]
        msgs = _render(nm)
        if msgs is None and nm:
            # מבקר 346 GGG: שם לקוח לגיטימי שנתפס במסנן («IKEA ישראל», «עו״ד רחל לוי», «משה פרקליט»,
            # «רחל עקל») חסם את התזכורת כולה, עם סיבה שמפנה לשם העסק. השם הוא הגורם ⇒ פנייה בלי שם
            # («שלום,», כמו שם שהוא מספר). ההגנה של מבקר 3 נשמרת: השם עם «תביעה»/קישור זר **לא מגיע ללקוח**.
            # הנוסח בלי השם עדיין נבדק במלואו — אם גם הוא נחסם, החסימה נשארת.
            msgs = _render("")
        if msgs is None and any(shown):
            # מנהל 566 (המשך AAAA): כמו GGG בשם — מספר מסמך שהוא עצמו לחץ («URGENT-12», «תביעה 5», «דחוף 12»)
            # לא מפיל את התזכורת כולה: הוא לא מגיע ללקוח («חשבונית ע"ס…»), והנוסח בלעדיו נבדק במלואו.
            msgs = _render(nm, hide_num=True)
            if msgs is None and nm:
                msgs = _render("", hide_num=True)
        if msgs is None:
            return [], "compliance"
        if msgs:
            if self.business_name_needs_ack():
                return msgs, BIZ_NAME_ACK
            return msgs, (SENDER_FALLBACK if sms_ok and not sms_on else None)
        if sms_ok and not sms_on:
            return msgs, SENDER_UNVERIFIED
        return msgs, ("no_reply_to" if email_ok else "no_contact")

    # ---------- שער שליחה יחיד (ממצא מבקר 2.6 §5) ----------
    @staticmethod
    def addr_hash(channel: str, addr: str) -> str:
        # הפעלה 117: אותו מנקה כמו בייבוא — "mailto:"/RLM/אותיות גדולות לא עוקפים הסרה
        norm = normalize_il_phone(addr) if channel == "sms" else (clean_email(addr) or (addr or "").strip().lower())
        return hashlib.sha256(f"{channel}:{norm or addr}".encode()).hexdigest()

    def suppress(self, channel: str, addr: str, reason: str) -> None:
        if not addr:
            return
        self._suppress_hash(channel, self.addr_hash(channel, addr), reason)

    def _suppress_hash(self, channel: str, h: str, reason: str) -> None:
        """מנהל 457: חסימה לפי גיבוב (קישור שנשלח לכתובת קודמת — הכתובת הגלויה לא נשמרה)."""
        self.db.x("INSERT OR IGNORE INTO suppressions(hash,channel,reason,created_at) "
                  "VALUES(?,?,?,?)", (h, channel, reason, _iso(self.clock())))
        if self.s.optout_ledger:
            # critic 175: גם מחוץ ל-DB, כדי ששחזור גיבוי לא יבטל את ההסרה. כשל בכתיבה ליומן לא מבטל את
            # ההסרה ב-DB (היא כבר נרשמה) — רק נרשם ב-audit
            try:
                restore_guard.ledger_append(self.s.optout_ledger, h, channel, reason,
                                            _iso(self.clock()))
            except OSError as e:
                self.audit("system", "optout_ledger_failed", {"error": str(e)[:200]})
                self._alert_ledger_failed()
        # critic סבב 59: הסרה לפי כתובת בלבד (כתובת משותפת שלא זוהה בה לקוח, חסימת ספק) לא עצרה טיוטה שנוסחה
        # קודם לאותה כתובת. בכוונות שמותרות אחרי הסרה (איך משלמים / עותק / חזרו אליי) השער מדלג על בדיקת
        # הכתובת ⇒ הטיוטה הייתה יוצאת לכתובת שביקשה הסרה. עכשיו: כל טיוטה ממתינה לכתובת הזו נעצרת.
        if self._table_exists("drafts"):
            hit = []
            for d in self.db.q("SELECT d.id, d.customer_id, d.status, d.to_addr, c.phone, c.email FROM drafts d "
                               "JOIN customers c ON c.id=d.customer_id WHERE d.channel=? AND d.status IN "
                               "('pending_approval','approved') AND d.intent NOT IN ('opt_out','wrong_person')",
                               (channel,)):
                to = d["to_addr"] or (d["phone"] if channel == "sms" else d["email"]) or ""
                if to and self.addr_hash(channel, to) == h:
                    hit.append(d)
            self._stop_drafts(hit)

    def suppressed(self, channel: str, addr: str) -> bool:
        return bool(addr) and self.db.one("SELECT 1 FROM suppressions WHERE hash=?",
                                          (self.addr_hash(channel, addr),)) is not None

    def _csv_freshness(self) -> dict | None:
        """מקור CSV ⇒ {last_import (YYYY-MM-DD|None), upload_needed}; מקור אחר ⇒ None.
        מקור יחיד: morning._csv_freshness (אותו סף 24 שעות כמו סיכום הבוקר)."""
        if not self.file_source():
            return None
        from .morning import _csv_freshness
        f = _csv_freshness(self)
        return {"last_import": f["csv_last_import"], "upload_needed": f["csv_upload_needed"]}

    def email_states(self) -> Callable[[str | None], str | None]:
        """גבי עיצוב: מצב כתובת המייל לתצוגה בטבלת החובות — 'spam' (הלקוח סימן ספאם ⇒ suppress, סעיף 30א,
        לא שולחים שוב למייל הזה) · 'bounced' (bounce קבוע ⇒ הכתובת לא קיימת; לתקן במקור ⇒ גיבוב חדש) · None.
        שתי שאילתות לכל הדשבורד (לא לכל שורה — test_queries_do_not_grow_with_sent_rows); הגיבוב בזיכרון."""
        spam = {r["hash"] for r in self.db.q("SELECT hash FROM suppressions WHERE channel='email' "
                                             "AND reason='spam_complaint'")}
        bounced = ({r["hash"] for r in self.db.q("SELECT hash FROM email_bounces")}
                   if self._table_exists("email_bounces") else set())

        def state(addr: str | None) -> str | None:
            if not addr:
                return None
            h = self.addr_hash("email", addr)
            return "spam" if h in spam else "bounced" if h in bounced else None
        return state

    def email_bounce_confirmed(self, addr: str) -> bool:
        """critic 188: הכתובת החזירה bounce קבוע (מאומת, או שבעל העסק אישר) ⇒ חסומה למייל עד שהכתובת משתנה."""
        return bool(addr) and self._table_exists("email_bounces") and self.db.one(
            "SELECT 1 FROM email_bounces WHERE hash=?", (self.addr_hash("email", addr),)) is not None

    def email_bounce_pending(self, addr: str) -> bool:
        """q22-04: DSN לא מאומת על הכתובת ⇒ מייל מושהה עד הכרעת בעל העסק (לא קבוע)."""
        return bool(addr) and self._table_exists("email_bounce_review") and self.db.one(
            "SELECT 1 FROM email_bounce_review WHERE hash=?", (self.addr_hash("email", addr),)) is not None

    def email_bounced(self, addr: str) -> bool:
        """לא שולחים מייל לכתובת: bounce קבוע **או** ממתין להכרעת בעל העסק (השהיה בלבד; SMS ממשיך)."""
        return self.email_bounce_confirmed(addr) or self.email_bounce_pending(addr)

    def confirm_email_bounce(self, customer_id: int, confirm: bool, actor: str = "owner") -> dict:
        """בעל העסק מכריע על DSN שלא אומת: confirm ⇒ הכתובת חסומה למייל (email_bounces) · אחרת ⇒ ההשהיה
        מוסרת והמיילים חוזרים. בשני המקרים הכרטיס נסגר."""
        c = self.db.one("SELECT email FROM customers WHERE id=?", (customer_id,))
        if not c:
            raise KeyError(customer_id)
        if not self.email_bounce_pending(c["email"] or ""):
            raise ValueError("אין מייל ממתין לבדיקה ללקוח הזה")
        h, now = self.addr_hash("email", c["email"]), _iso(self.clock())
        if confirm:
            self.db.x("INSERT OR IGNORE INTO email_bounces(hash,created_at) VALUES(?,?)", (h, now))
        self.db.x("DELETE FROM email_bounce_review WHERE hash=?", (h,))
        self.db.x("UPDATE messages SET needs_owner=0 WHERE intent='email_bounce_review' AND customer_id=?",
                  (customer_id,))
        self.audit(actor, "email_bounce_confirmed" if confirm else "email_bounce_dismissed",
                   {"customer": customer_id})
        return {"customer": customer_id, "email": "blocked" if confirm else "resumed"}

    def _hold_unverified_bounce(self, b: dict) -> list[int]:
        """q22-04: DSN שלא אומת, קבוע (5.x), ו-Final-Recipient תואם לקוח קיים ⇒ השהיית מייל ללקוח + כרטיס «בדוק
        ואשר». לא email_bounces (זה קבוע) — זיוף לכל היותר משהה מייל עד שבעל העסק דוחה."""
        if not (b["permanent"] and b["recipient"]):
            return []
        held: list[int] = []
        now = _iso(self.clock())
        h = self.addr_hash("email", b["recipient"])
        for c in self.db.q("SELECT id, name, email FROM customers WHERE email IS NOT NULL AND purged_at IS NULL"):
            if self.addr_hash("email", c["email"]) != h:
                continue
            new = self.db.update("INSERT OR IGNORE INTO email_bounce_review(hash,customer_id,code,created_at) "
                                 "VALUES(?,?,?,?)", (h, c["id"], b.get("code", ""), now)) == 1
            if new:
                self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
                          " VALUES(?,'system','email',?, 'email_bounce_review', 1, ?)",
                          (c["id"], f"ייתכן שהמייל של {c['name'] or 'הלקוח'} לא תקין (התקבלה הודעת החזרה שלא אומתה). "
                           "מיילים אליו מושהים עד שתבדוק/י: «המייל באמת חזר — חסום» = הכתובת תיחסם למייל · "
                           "«הכתובת תקינה — החזר מיילים» = המיילים חוזרים. SMS ממשיך.", now))
            held.append(c["id"])
        return held

    def gate(self, cust, channel: str, to: str, *, opt_out_ack: bool = False, crisis: bool = False) -> str | None:
        """כל הודעה יוצאת עוברת כאן: תזכורת, תשובה, אישור פריסה. None ⇒ מותר עכשיו.
        'outside_window' ⇒ מותר מאוחר יותר (נשאר בתור); כל ערך אחר ⇒ אסור.
        crisis (הכרעת Grok 5.12.2026 — הודעת ער״ן הקבועה בסיכון אובדני): לא גבייה ולא שיווק ⇒ יוצאת מיד, גם מחוץ
        לשעות/בשבת, אחרי ניסיון, בזמן השהיית-שחזור ולכתובת שביקשה הסרה. נשאר רק מה שמונע מסירה (מייל שחזר)."""
        if crisis:
            return "email_bounced" if channel == "email" and self.email_bounced(to) else None
        if restore_guard.active(self.db):
            return "restore_hold"   # critic 175: DB משוחזר — עד שבעל העסק מאשר שהחיל הסרות/מחיקות מאז הגיבוי
        if not self.trial()["active"]:
            return "trial_expired"
        if not opt_out_ack and (cust["opted_out"] or self.suppressed(channel, to)):
            return "opted_out"
        if channel == "email" and self.email_bounced(to):
            return "email_bounced"
        if self.business_name_blocked():
            return "business_name"   # מנהל 734: השם פותח את ה-SMS / שם השולח במייל — פסול ⇒ שום הודעה לא יוצאת
        if channel == "sms" and not self.sms_sender_ok():
            return SENDER_UNVERIFIED   # R5/H3: גם טיוטה/תשובה שנבנו כשהשם עוד היה מאומת
        if self.policy.reason_closed(self.clock()):
            return "outside_window"
        return None

    # ---------- ניסיון 14 יום ----------
    def trial(self) -> dict:
        """ניסיון: בסופו התזכורות נעצרות (הנתונים נשמרים) עד הצטרפות. אין trial_start ⇒ פעיל.

        הכרעת מאיר 8.11.2026 — חיוב דרך אורביט: עסק **מקושר** לאורביט שקיבל זכאות מאומתת ⇒ המצב
        נלקח ממנה (app/orbit_entitlement.py: ניסיון 14 יום מ-trial_start של אורביט · active עד
        paid_until · חסד 7 ימים · cancelled ⇒ עצירה). עסק לא-מקושר / בלי זכאות ⇒ כמו היום."""
        ent = orbit_entitlement.current(self.db)
        if ent is not None:
            first = None
            if self.s.orbit_trial_from_first_link:   # BACKLOG 1034 — מאחורי דגל עד החלטת מדיניות
                row = self.db.one("SELECT value FROM business_settings WHERE key=?", (ORBIT_FIRST_LINK,))
                try:
                    first = jsonsafe.loads(row["value"]) if row else None
                except (TypeError, ValueError, RecursionError):
                    first = None
            return orbit_entitlement.evaluate(ent, self.clock().date(), trial_days=self.s.trial_days,
                                              price_ils_month=self.s.price_ils_month, first_linked=first)
        info = {"price_ils_month": self.s.price_ils_month, "trial_days": self.s.trial_days}
        trial_start = self.s.trial_start
        if not trial_start:
            # critic סבב 21 (שוחזר): עסק מקושר לאורביט (חיוב דרך אורביט) שלא קיבל אף זכאות מאומתת היה
            # active לתמיד. הזכאות עוברת בדפדפן של הלקוח, ומספיק להסיר אותה. עכשיו: ניסיון מתאריך הקישור.
            try:
                link = self.db.one("SELECT created_at FROM orbit_links LIMIT 1")
            except Exception:   # noqa: BLE001 — טבלת הקישור נוצרת רק עם OrbitConnect (אין ⇒ לא מקושר)
                link = None
            if link and link["created_at"]:
                try:
                    trial_start = date.fromisoformat(str(link["created_at"])[:10]).isoformat()
                except ValueError:   # תאריך פגום לא מפיל את trial(); שמרני ⇒ הניסיון מתחיל היום
                    trial_start = self.clock().date().isoformat()
                # critic סבב 68: זוכרים שהעסק היה מקושר (גם לפריסות שקושרו לפני התיקון)
                self.db.x("INSERT OR IGNORE INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
                          (ORBIT_FIRST_LINK, json.dumps(trial_start), _iso(self.clock())))
                # critic סבב 69: הניסיון מהקישור **הראשון**. «ניתוק» + קישור מחדש נתן created_at = היום ⇒ עוד 14 יום,
                # וכך כל שבועיים
                first = self.db.one("SELECT value FROM business_settings WHERE key=?", (ORBIT_FIRST_LINK,))
                try:
                    f = date.fromisoformat(str(jsonsafe.loads(first["value"]))[:10]).isoformat() if first else ""
                except (ValueError, TypeError, RecursionError):
                    f = ""
                if f and f < trial_start:
                    trial_start = f
            else:
                # critic סבב 68: ניתוק מאורביט (`/orbit/link/unlink`, בעל העסק) מחק את הזכאות ⇒ «אין TRIAL_START
                # ⇒ active לתמיד» ⇒ עסק שהמנוי שלו בוטל או שהניסיון נגמר המשיך בחינם בלי הגבלה. עסק **שאי-פעם**
                # קושר ⇒ ניסיון מתאריך הקישור הראשון, כמו 21.1. עסק שמעולם לא קושר ⇒ כמו היום (PRICING.md).
                first = self.db.one("SELECT value FROM business_settings WHERE key=?", (ORBIT_FIRST_LINK,))
                if first:
                    try:
                        trial_start = date.fromisoformat(str(jsonsafe.loads(first["value"]))[:10]).isoformat()
                    except (ValueError, TypeError, RecursionError):   # סימון פגום ⇒ שמרני: הניסיון כבר נגמר
                        trial_start = (self.clock().date() - timedelta(days=self.s.trial_days)).isoformat()
        if not trial_start:
            return {**info, "on_trial": False, "active": True, "days_left": None,
                    "ending_soon": False}
        start = date.fromisoformat(trial_start)
        left = self.s.trial_days - (self.clock().date() - start).days
        return {**info, "on_trial": True, "active": left > 0, "days_left": max(left, 0),
                "ending_soon": 0 < left <= TRIAL_WARN_DAYS,
                "ends": (start + timedelta(days=self.s.trial_days)).isoformat()}

    def _notify_trial_ending(self) -> None:
        """הכרעת מאיר: תזכורת לבעל העסק {TRIAL_WARN_DAYS} ימים לפני סוף הניסיון. פעם אחת."""
        t = self.trial()
        if t.get("active") and not t.get("on_trial"):
            self._resolve_trial_ending_cards(t)
            return
        if not t.get("ending_soon"):
            return
        key = f"trial_end:{t['ends']}"
        if self.db.one("SELECT 1 FROM messages WHERE intent='trial_ending' AND message_id=?",
                       (key,)):
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,'trial_ending',1,?,?)",
                  (f"תקופת הניסיון של גבי מסתיימת {_in_days(t['days_left'])} ({t['ends']}). "
                   "לאחריה התזכורות נעצרות (הנתונים נשמרים) עד שתבחרו להצטרף. "
                   "לא יבוצע חיוב אוטומטי." + _orbit_join(t), key,
                   _iso(self.clock())))
        self.audit("system", "trial_ending", {"ends": t["ends"]})

    def _resolve_trial_ending_cards(self, t: dict) -> int:
        """מנהל 442 (מבקר 269🟡): בעל העסק הצטרף (מנוי פעיל, לא ניסיון) ⇒ כרטיס «תקופת הניסיון מסתיימת… עד
        שתבחרו להצטרף» יורד מ«דורש טיפול». ההודעה עצמה נשארת בהיסטוריה; המפתח (`trial_end:{ends}`) לא משתנה ⇒
        ניסיון חדש עם תאריך סיום אחר עדיין מייצר תזכורת חדשה, ואותו ניסיון לא מתריע פעמיים."""
        rows = self.db.q("SELECT id FROM messages WHERE intent='trial_ending' AND needs_owner=1")
        if not rows:
            return 0
        ids = [r["id"] for r in rows]
        with self.db.batch():
            for i in ids:
                self.db.x("UPDATE messages SET needs_owner=0 WHERE id=?", (i,))
        self.audit("system", "trial_ending_resolved", {"state": t.get("state"), "cards": ids})
        return len(ids)

    def _notify_orbit_billing(self, t: dict) -> None:
        """חיוב דרך אורביט: חסד / סיום / ביטול ⇒ הודעה אחת לבעל העסק (עם קישור לחיוב באורביט)."""
        if t.get("source") != "orbit":
            return
        if t.get("active") and t.get("state") in ("active", "trial"):
            self._resolve_orbit_billing_cards(t)
            return
        n = orbit_entitlement.notice(t)
        if not n:
            return
        key, body = n
        if self.db.one("SELECT 1 FROM messages WHERE intent='orbit_billing' AND message_id=?",
                       (key,)):
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(NULL,'system','owner',?,'orbit_billing',1,?,?)",
                  (body, key, _iso(self.clock())))
        self.audit("system", "orbit_billing_notice", {"state": t.get("state"),
                                                      "ends": t.get("ends")})

    def _resolve_orbit_billing_cards(self, t: dict) -> int:
        """מנהל 441 (מבקר 268א+ב🟡): המנוי חזר לפעול (active / ניסיון פעיל) ⇒ כרטיסי חסד/סיום/ביטול יורדים
        מ«דורש טיפול» (בעל העסק ראה «התזכורות נעצרו» כשהן פועלות). המפתח מקבל סיומת `:ended:{id}` — כך ביטול
        **חדש** אחרי החידוש (גם בלי paid_until, שהמפתח שלו `orbit_billing:cancelled:` זהה) מייצר הודעה חדשה
        ולא נבלע ב«כבר טופל». ביטול שנשלח שוב בלי חידוש באמצע ⇒ אותו מפתח ⇒ אין כפילות (כמו קודם)."""
        rows = self.db.q("SELECT id, needs_owner FROM messages WHERE intent='orbit_billing' "
                         "AND message_id IS NOT NULL AND message_id NOT LIKE '%:ended:%'")
        if not rows:
            return 0
        with self.db.batch():
            for r in rows:
                self.db.x("UPDATE messages SET needs_owner=0, message_id=message_id || ':ended:' || id "
                          "WHERE id=?", (r["id"],))
        self.audit("system", "orbit_billing_resolved", {"state": t.get("state"),
                                                        "cards": [r["id"] for r in rows],
                                                        "open": sum(1 for r in rows if r["needs_owner"])})
        return len(rows)

    # ---------- planning ----------
    # ---------- שער «אישור רשימת הפתוחות» ----------
    def open_list(self) -> dict:
        """החשבוניות הפתוחות שממתינות לאישור בעל העסק לפני תזכורת ראשונה."""
        rows = self.db.q("SELECT i.id, i.number, i.amount_agorot, i.currency, i.due, i.source, "
                         "i.due_estimated, i.open_reviewed_at, c.name customer FROM invoices i "
                         "JOIN customers c ON c.id=i.customer_id WHERE i.status='open' ORDER BY i.due, i.id")
        # due_estimated: אין מועד במקור ⇒ הנפקה+30. גלוי, כדי שבעל העסק יתקן לפני «עדיין פתוח» (POST עם due)
        items = [{**dict(r), "due_estimated": bool(r["due_estimated"])} for r in rows]
        return {"enabled": self.s.open_review,
                "pending": [x for x in items if not x["open_reviewed_at"]],
                "confirmed": [x for x in items if x["open_reviewed_at"]]}

    def confirm_open_list(self, still_open: list[int], paid: list[int],
                          actor: str = "owner", due: dict[int, str] | None = None,
                          plan_now: bool = False) -> dict:
        """בעל העסק מסמן: still_open ⇒ מותר לתזכר · paid ⇒ שולם מחוץ למערכת (ביט/העברה), נסגר כאן
        ולא יתוזכר. כל חשבונית פתוחה ממתינה עד שמסומנת. חשבונית בשני הצדדים ⇒ שגיאה.
        due = {id: YYYY-MM-DD}: תיקון מועד התשלום (בעיקר למועד מוערך) — רק לחשבונית שמסומנת «עדיין פתוח».
        התיקון מבטל את ה«מוערך» ונשמר מול הסנכרון (due_owner_at)."""
        if set(still_open) & set(paid):
            raise ValueError("אותה חשבונית סומנה גם «פתוחה» וגם «שולמה»")
        # מנהל 593 (ביקורת 383 על 591): אותה חשבונית פעמיים באותה רשימה (לחיצה כפולה בממשק / לקוח API) — היה:
        # ב-paid הכתיבה השנייה נכשלה (כבר נסגרה — ע״י הפעולה הזו עצמה) ⇒ דווחה גם ב-already_closed ⇒ «נסגרה
        # בינתיים» על חשבונית שבעל העסק סגר עכשיו; ב-still_open — confirmed/due_fixed כפולים ב-audit.
        still_open, paid = list(dict.fromkeys(still_open)), list(dict.fromkeys(paid))
        due = due or {}
        if set(due) - set(still_open):
            raise ValueError("תיקון מועד רק לחשבונית שמסומנת «עדיין פתוח»")
        fixed: dict[int, str] = {}
        for iid, d in due.items():
            try:
                fixed[iid] = date.fromisoformat(d).isoformat() if isinstance(d, str) and len(d) == 10 \
                    else ""
            except ValueError:
                fixed[iid] = ""
            if not fixed[iid]:
                raise ValueError(f"מועד לא תקין לחשבונית {iid} (YYYY-MM-DD)")
        now = _iso(self.clock())
        done: dict = {"confirmed": [], "paid": [], "due_fixed": [], "already_closed": []}
        invs: dict[int, dict] = {}
        for iid in still_open + paid:
            inv = self._invoice(iid)
            if inv is None or inv["status"] != "open":
                raise ValueError(f"חשבונית {iid} לא קיימת או לא פתוחה")
            invs[iid] = dict(inv)
        # מנהל 591 (סריקת check-then-write): כל כתיבה מותנית status='open' — חשבונית שנסגרה בין הבדיקה לכתיבה
        # («שולם» ממכשיר אחר / המקור סגר בסנכרון) לא נדרסת: לא owner_paid_at על סגירת-מקור, לא audit «שולם» כפול,
        # לא «אושרה» בדיעבד. היא מדווחת ב-already_closed.
        for iid in still_open:
            if iid in fixed and self.db.update(
                    "UPDATE invoices SET due=?, due_estimated=0, due_owner_at=? WHERE id=? AND status='open'",
                    (fixed[iid], now, iid)):
                done["due_fixed"].append(iid)
                self._resolve_date_cards(iid)   # מנהל 769: המועד הושלם בגבי ⇒ כרטיס «אין מועד» יורד מיד
            if self.db.update("UPDATE invoices SET open_reviewed_at=? WHERE id=? AND status='open'", (now, iid)):
                done["confirmed"].append(iid)
            else:
                done["already_closed"].append(iid)
        for iid in paid:
            if not self.db.update("UPDATE invoices SET status='closed', open_reviewed_at=?, owner_paid_at=?, "
                                  "closed_at=? WHERE id=? AND status='open'",
                                  (now, now, now, iid)):   # critic 157: closed_at ⇒ ר-10
                done["already_closed"].append(iid)
                continue
            self._cancel_invoice(iid, "owner_marked_paid")
            self._resolve_negligible_cards(iid)   # מנהל 768
            self._resolve_date_cards(iid)   # מנהל 769
            self._resolve_amount_check_cards(iid)   # מנהל 772
            # מנהל 591: אותו מסלול כמו «שולם» מהדשבורד — יומן השלילות (שורד שחזור, 579) + כרטיס «שילמתי» (284)
            self._ledger_paid(iid, invs[iid]["external_id"], True, actor)
            self._resolve_paid_claims_closed_at_source(invs[iid]["customer_id"], "paid_claim_confirmed_by_owner")
            done["paid"].append(iid)
        self.audit(actor, "open_list_confirmed", done)
        # מנהל 488: plan_now (מסלול ה-API של הממשק) ⇒ טיוטות לאישור מיד; קוראים פנימיים (דמו/cron/CLI) כמקודם
        done["planned"] = self._plan_after_confirm(still_open) if plan_now else []
        return {**done, **self.open_list()}

    def _plan_after_confirm(self, still_open: list[int]) -> list[int]:
        """מנהל 488 (מבקר 305🟡 J): אישור רשימת הפתוחות ⇒ מכינים מיד תזכורות **לאישור** ללקוחות של החשבוניות
        שאושרו (אותו `_plan_customer` של ה-cron — אותם שערים: השהיה/מחלוקת/דחייה/סולם/מועד). היה: עסק חדש אישר
        ונשאר עם «0 תזכורות מוכנות» + «הכול מטופל ✨» מול חוב באיחור עד ה-cron של הבוקר. לא שולח דבר — רק טיוטות
        שממתינות לאישור. מנוי/ניסיון לא פעיל ⇒ כלום (כמו plan()). לקוחות אחרים לא נוגעים (ה-cron שלהם)."""
        if not still_open or not self.trial()["active"]:
            return []
        now = self.clock()
        cids = sorted({self._invoice(i)["customer_id"] for i in still_open})
        self._roll_episodes(now)
        created: list[int] = []
        with self.db.batch():
            for cid in cids:
                rid = self._plan_customer(cid, now)
                if rid:
                    created.append(rid)
        if created:
            self.audit("system", "plan", {"created": created, "after": "open_list_confirmed"})
        return created

    def stated_remainder_open(self, cid: int) -> str | None:
        """שארית 905 (ג) · עיצוב 25.12 → backend: היתרה שהלקוח/ה נקב/ה בעצמו/ה («שילמתי, חסר 300») בכרטיס שעוד לא
        טופל (טיוטה ממתינה / דורש-טיפול) — הטקסט המעוצב («300 ₪») או None. האחרונה קובעת (טיוטה חדשה מחליפה)."""
        # שירות בלי מודול השיחה (אין טבלת drafts / עמודה מלפני 25.12) ⇒ אין כרטיס ⇒ אין יתרה מוצהרת
        if not self.db.one("SELECT 1 FROM pragma_table_info('drafts') WHERE name='stated_remainder_text'"):
            return None
        row = self.db.one("SELECT stated_remainder_text FROM drafts WHERE customer_id=? AND "
                          "status IN ('pending_approval','needs_owner') ORDER BY id DESC LIMIT 1", (cid,))
        v = row["stated_remainder_text"] if row else None
        return v if isinstance(v, str) and v.strip() else None

    def mark_paid_outside(self, iid: int, actor: str = "owner", confirm_full: bool | None = None) -> dict:
        """BACKLOG גבייה סוכן #3: «שולם מחוץ למערכת» (ביט/העברה/מזומן) מכל חשבונית פתוחה בדשבורד.
        סוגר כאן, מבטל תזכורות פעילות (גם מאושרות), לא נפתח מחדש בסנכרון, ומתועד ב-audit.

        שארית 905 (ג) (עיצוב 25.12): «שולם» סוגר את **כל** החשבונית — גם כשהלקוח/ה כתב/ה שנשארה יתרה («שילמתי, חסר
        300»), ואין סגירה חלקית. השרת לא חוסם כברירת מחדל (הלחיצה הכפולה בממשק היא האישור, ולקוח ישן לא נשבר), אבל:
          · `confirm_full=False` (לקוח שמבקש בדיקה) ויש יתרה מוצהרת בכרטיס פתוח ⇒ 409 + `X-Gabi-Needs-Confirm:
            stated_remainder` עם הסכום — שום דבר לא נסגר; שליחה חוזרת עם `confirm_full=True` סוגרת.
          · בכל סגירה מעל יתרה מוצהרת — ה-audit רושם `stated_remainder` + `confirmed_full`, והתשובה מחזירה
            `stated_remainder_text` (לטוסט «נסגר במלואו — לדבריו/ה נשארו 300 ₪ · ביטול»)."""
        inv = self._invoice(iid)
        if inv is None:
            raise KeyError(iid)
        if inv["status"] != "open":
            raise ValueError("החשבונית כבר לא פתוחה")
        stated = self.stated_remainder_open(inv["customer_id"])
        if stated and confirm_full is False:
            e = ValueError(f"הלקוח/ה כתב/ה שנשארו {stated}. «שולם» סוגר את כל החשבונית — לאשר סגירה מלאה?")
            e.needs_confirm = "stated_remainder"   # type: ignore[attr-defined]
            e.stated_remainder = stated            # type: ignore[attr-defined]
            raise e
        now = _iso(self.clock())
        # מנהל 482: מותנה — לחיצה כפולה/שני מכשירים ⇒ השני מקבל «כבר לא פתוחה» (לא audit כפול, closed_at לא נדרס)
        if not self.db.update("UPDATE invoices SET status='closed', open_reviewed_at=COALESCE(open_reviewed_at,?), "
                              "owner_paid_at=?, closed_at=? WHERE id=? AND status='open'",
                              (now, now, now, iid)):   # critic 157
            raise ValueError("החשבונית כבר לא פתוחה")
        self._cancel_invoice(iid, "owner_marked_paid")
        self._resolve_negligible_cards(iid)   # מנהל 768: «שולם» על שארית העיגול ⇒ כרטיס «יתרה זניחה» יורד מיד
        self._resolve_date_cards(iid)   # מנהל 769: כרטיס «אין מועד» / «ישנה» שכבר לא נכון יורד
        self._resolve_amount_check_cards(iid)   # מנהל 772
        self._ledger_paid(iid, inv["external_id"], True, actor)
        self.audit(actor, "invoice_marked_paid", {"invoice": iid, "number": inv["number"],
                                                  "amount_agorot": inv["amount_agorot"],
                                                  **({"stated_remainder": True, "confirmed_full": confirm_full is True}
                                                     if stated else {})})
        # מבקר 284ℹ️: בעל העסק סימן «שולם» בעצמו = הבדיקה של «שילמתי» נעשתה ⇒ הכרטיס יורד מיד (אותו כלל של 224:
        # רק כשאין ללקוח עוד חשבונית פתוחה). היה: יורד רק בסנכרון/ייבוא הבא — בעסק CSV עד הקובץ הבא.
        self._resolve_paid_claims_closed_at_source(inv["customer_id"], "paid_claim_confirmed_by_owner")
        out = dict(self._invoice(iid))
        if stated:
            out["stated_remainder_text"] = stated
        return out

    def reopen_invoice(self, iid: int, actor: str = "owner") -> dict:
        """מנהל 570 (מבקר 366🟡 DDDD): ביטול «שולם» ידני שסומן בטעות. היה: הסימון סופי — הסנכרון לא פותח
        (owner_paid_at), התזכורת בוטלה, «נגבה» סופר את הסכום ⇒ חוב שנעלם מהגבייה לתמיד. עכשיו: רק חשבונית שנסגרה
        ע״י «שולם» ידני (לא ע״י המקור/ביטול) ושלא הותממה (ר-10) נפתחת; owner_paid_at/closed_at מתאפסים ⇒ הסנכרון
        הבא שוב קובע לפי המקור (נסגרה במקור ⇒ נסגרת שוב). התזכורות שבוטלו לא חוזרות — התכנון הבא מכין טיוטה
        **לאישור** (לא שליחה אוטומטית). מותנה (שתי לחיצות ⇒ השנייה «לא סומנה כשולמה»), audit."""
        inv = self._invoice(iid)
        if inv is None:
            raise KeyError(iid)
        if inv["status"] != "closed" or not inv["owner_paid_at"]:
            raise ValueError("החשבונית לא סומנה «שולם» ידנית — אין מה לבטל")
        if inv["purged_at"]:
            raise ValueError("החשבונית כבר הותממה (90 יום מסגירה) — לא ניתן לפתוח מחדש")
        if not self.db.update("UPDATE invoices SET status='open', owner_paid_at=NULL, closed_at=NULL, "
                              "close_reason=NULL WHERE id=? AND status='closed' AND owner_paid_at IS NOT NULL "
                              "AND purged_at IS NULL", (iid,)):
            raise ValueError("החשבונית לא סומנה «שולם» ידנית — אין מה לבטל")
        self.audit(actor, "invoice_mark_paid_undone", {"invoice": iid, "number": inv["number"],
                                                       "amount_agorot": inv["amount_agorot"],
                                                       "marked_at": inv["owner_paid_at"]})
        self._ledger_paid(iid, inv["external_id"], False, actor)
        self._reopen_plans_completed_by_mark(iid, inv["owner_paid_at"])
        self._restore_paid_claims_resolved_by_mark(inv["customer_id"], inv["owner_paid_at"])
        self._resolve_paid_mark_cards()   # מנהל 763: הסימון בוטל ⇒ כרטיס «עדיין פתוחה במקור» יורד
        return dict(self._invoice(iid))

    def _apply_pending_paid_mark(self, external_id: str) -> None:
        """מנהל 580 (תקיפה עצמית של 579): «שולם» ידני על חשבונית שבזמן הגיבוי עוד לא הייתה ב-DB נשמר בשחזור כממתין
        (restore_guard.paid_marks_apply). כשהסנכרון יוצר אותה — נסגרת כמו בסימון (owner_paid_at = רגע הסימון ⇒ ניתן
        לביטול כרגיל). רק חשבונית פתוחה שלא סומנה; הממתין נצרך פעם אחת. audit בלי PII."""
        at = restore_guard.pending_paid_take(self.db.conn, external_id)
        if not at:
            return
        row = self.db.one("SELECT id FROM invoices WHERE external_id=? AND status='open' AND owner_paid_at IS NULL "
                          "AND purged_at IS NULL", (external_id,))
        if row is None:
            return
        self.db.x("UPDATE invoices SET status='closed', open_reviewed_at=COALESCE(open_reviewed_at,?), "
                  "owner_paid_at=?, closed_at=? WHERE id=? AND status='open'", (at, at, at, row["id"]))
        self._cancel_invoice(row["id"], "restored_paid_mark")
        self.audit("system", "restore_paid_mark_pending_applied", {"invoice": row["id"]})

    def _ledger_paid(self, iid: int, external_id: str | None, paid: bool, actor: str) -> None:
        """מנהל 579 (מבקר 372 NNNN): «שולם» ידני וביטולו נרשמים גם ביומן השלילות מחוץ ל-DB — שחזור מגיבוי מחיל אותם
        מחדש (restore_guard.paid_marks_apply). גיבוב מזהה החשבונית בלבד. כשל כתיבה לא מבטל את הסימון — רק audit."""
        st = restore_guard.revoke("inv_paid", restore_guard.invoice_key(external_id, iid), at=_iso(self.clock()),
                                  paid=paid)
        if st == "failed":
            self.audit(actor, "revocation_ledger_failed", {"invoice": iid, "kind": "inv_paid"})

    def _restore_paid_claims_resolved_by_mark(self, cid: int, marked_at: str) -> list[int]:
        """מנהל 572 (תקיפה עצמית של 570): «שילמתי» ⇒ השהיית `paid_claim` + כרטיס «לבדוק מול הרישומים». «שולם» ידני
        הוריד את הכרטיס (`paid_claim_confirmed_by_owner`, מבקר 284) — ההשהיה נשארת (בלי תאריך, רק בעל העסק משחרר).
        ביטול הסימון פתח את החשבונית אבל **לא החזיר את הכרטיס** ⇒ חוב פתוח, לקוח מושהה לתמיד, ושום דבר ב«דורש טיפול»
        — אף תזכורת לא יוצאת ובעל העסק לא יודע. עכשיו: כרטיס שירד בגלל הסימון (audit ≥ marked_at, אותו לקוח) חוזר
        ל«דורש טיפול» — הטענה «שילמתי» שוב לא נבדקה. audit `paid_claim_reopened_after_unmark` (בלי PII)."""
        back: list[int] = []
        for a in self.db.q("SELECT detail FROM audit WHERE action='paid_claim_confirmed_by_owner' AND at>=? "
                           "AND "
                           "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? "
                           "ORDER BY id", (marked_at, cid)):
            mid = jsonsafe.loads(a["detail"] or "{}").get("message")
            if not isinstance(mid, int) or mid in back:
                continue
            if self.db.update("UPDATE messages SET needs_owner=1 WHERE id=? AND customer_id=? AND intent='paid_claim' "
                              "AND needs_owner=0", (mid, cid)) == 1:
                self.audit("system", "paid_claim_reopened_after_unmark", {"message": mid, "customer": cid})
                back.append(mid)
        return back

    def _reopen_plans_completed_by_mark(self, iid: int, marked_at: str) -> list[int]:
        """מנהל 571 (תקיפה עצמית של 570): «שולם» ידני בטעות על חשבונית של הסדר מאושר סימן את ההסדר «הושלם»
        (`_complete_missed_plans`/`_sweep_plans`) ושחרר את השהיית ההסדר. ביטול הסימון פתח רק את החשבונית ⇒ ההסדר נשאר
        «הושלם», בלי השהיה, והתכנון הבא הכין **תזכורת גבייה רגילה** ללקוח שעומד בהסדר (התשלום הראשון עוד לא הגיע).
        עכשיו: הסדר שהושלם **מאז** הסימון (audit `plan_completed` ≥ marked_at) וכולל את החשבונית ⇒ חוזר למצבו הקודם
        (`approved`, או `missed` אם הושלם אחרי «הוחמץ»), בתנאי שהוא באמת כבר לא שולם (יתרה פתוחה > התוספת שנרשמה);
        השהיית ההסדר ששוחררה באותה השלמה חוזרת — רק אם ללקוח אין כרגע השהיה אחרת. audit `plan_reopened_after_unmark`."""
        back: list[int] = []
        for p in self.db.q("SELECT * FROM plans WHERE status='completed' ORDER BY id"):
            ids = self._plan_invoice_ids(p)
            if iid not in ids:
                continue
            done = self.db.one("SELECT detail FROM audit WHERE action='plan_completed' AND at>=? "
                               "AND "
                               "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.plan')=? "
                               "ORDER BY id DESC LIMIT 1", (marked_at, p["id"]))
            if done is None:
                continue
            open_now = self.db.one("SELECT COALESCE(SUM(amount_agorot),0) n FROM invoices WHERE status='open' "
                                   "AND id IN (SELECT value FROM json_each(?))", (json.dumps(ids),))["n"]
            if open_now <= self._plan_raised(p):
                continue
            prev = "missed" if jsonsafe.loads(done["detail"] or "{}").get("after_missed") else "approved"
            if self.db.update("UPDATE plans SET status=? WHERE id=? AND status='completed'", (prev, p["id"])) != 1:
                continue
            detail = {"plan": p["id"], "invoice": iid, "status": prev}
            rel = self.db.one("SELECT detail FROM audit WHERE action='plan_completed_pause_released' AND at>=? "
                              "AND "
                              "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.plan')=? "
                              "ORDER BY id DESC LIMIT 1", (marked_at, p["id"]))
            was = jsonsafe.loads(rel["detail"] or "{}").get("was") if rel else None
            if was in self.PLAN_PAUSES and self.db.update(
                    "UPDATE customers SET paused_reason=? WHERE id=? AND paused_reason IS NULL",
                    (was, p["customer_id"])) == 1:
                detail["pause"] = was
            self.audit("system", "plan_reopened_after_unmark", detail)
            back.append(p["id"])
        return back

    def plan(self) -> list[int]:
        now = self.clock()
        t = self.trial()
        self._notify_orbit_billing(t)   # גם (ובעיקר) כשהשליחה נעצרה — בעל העסק צריך לדעת למה
        # מנהל 427 (מבקר 257🟠): ר-10 (התממה 90 יום מסגירה) לפני שער הניסיון/המנוי — התממה אינה שליחה, ועסק
        # שהמנוי שלו נגמר (בדיוק כשהמידע כבר לא משמש לכלום) שמר PII לתמיד. זול, פעם בסבב.
        self.purge_closed()
        self.inbox._recover_stuck_assigns()   # מנהל 455 (279א): שיוך שנקטע ⇒ ההשהיות חוזרות לפני התכנון
        # מנהל 428 (מבקר 258🟡): מועדי בקשות עיון/תיקון/מחיקה (30 יום, חוק הגנת הפרטיות) — חובה משפטית והתראה
        # פנימית לבעל העסק בלבד (לא שליחה ללקוח) ⇒ לפני שער הניסיון/המנוי, כמו ר-10.
        from . import dsr
        dsr.sweep(self)   # בקשות עיון/תיקון/מחיקה: התראה 5 ימים לפני המועד ובאיחור
        self._release_name_blocks()   # מנהל 734: גם כשהשם תוקן בסביבה (בלי update_settings)
        self._notify_name_blocked()   # מנהל 735: לפני שער הניסיון — בעל העסק צריך לדעת למה ההודעות נעצרו
        self._sync_sender_holds()   # R5/H3: השם אומת (גם בסביבה) ⇒ ההמתנות משתחררות לפני הבנייה
        self._resolve_negligible_cards()   # מנהל 768: כרטיס «יתרה זניחה» שכבר לא נכון יורד (ניקוי פנימי, לא שליחה)
        self._resolve_date_cards()   # מנהל 769: כרטיס «אין מועד» / «ישנה» שכבר לא נכון יורד
        self._resolve_amount_check_cards()   # מנהל 772
        if not t["active"]:
            return []
        # באג: release_expired_pauses לא נקרא מאף מקום ⇒ "אשלם בחמישי" שלא שולם השהה לנצח
        self.inbox.release_expired_pauses()
        self._notify_trial_ending()
        self._sweep_refresh_stuck()   # מנהל 323: תזכורת מאושרת שתקועה על כשל רענון >48 שעות ⇒ התראה
        self._sweep_plans()   # מנהל 332 (מבקר 183): הסדר שהושלם/הוחמץ/הצעה שפגה — לא חוסם לתמיד
        self._resolve_plan_cards()   # מנהל 402: הסדר «מוחמץ» שחשבוניותיו נסגרו (גם בסימון ידני) ⇒ הושלם + הכרטיס יורד
        self._roll_episodes(now)
        created: list[int] = []
        custs = self.db.q("SELECT DISTINCT customer_id FROM invoices WHERE status='open' "
                          "ORDER BY customer_id")
        # critic סבב 38: במנות של 200 לקוחות לטרנזקציה — commit לכל כתיבה עלה 17 שנ׳ ל-5,000 בדיסק
        for i in range(0, len(custs), 200):
            with self.db.batch():
                for c in custs[i:i + 200]:
                    rid = self._plan_customer(c["customer_id"], now)
                    if rid:
                        created.append(rid)
        if created:
            self.audit("system", "plan", {"created": created})
        self._sync_sender_holds()   # R5/H3: נוצרו המתנות בגלל שם השולח ⇒ כרטיס לבעלים
        return created

    # ---------- תזכורת מאוחדת ללקוח (critic 15.1/2.12, הכרעת מאיר 7.11.2026) ----------
    # הכלל (שמרני — אף לקוח לא מקבל יותר הודעות מבעבר):
    #   • הודעה אחת ללקוח בכל שלב, על כל החשבוניות הפתוחות שכבר עברו את מועד התזכורת הראשונה
    #     (מועד+1), באותו מטבע של החשבונית הוותיקה (אין סה״כ של שקל+דולר; מטבע אחר ממתין).
    #   • סולם 3 התזכורות (ידידותית +1 ⇒ פריסה +7 ⇒ אחרונה +14) נספר **ללקוח לאפיזודת חוב**:
    #     התזכורות שנשלחו ללקוח וכוללות חשבונית שעדיין פתוחה, או שנשלחו מאז תחילת האפיזודה
    #     (`customers.episode_since` — מתאפס רק כשאין ללקוח אף חשבונית פתוחה בסבב התכנון).
    #   • חשבונית חדשה שנוספה באמצע אפיזודה **מצטרפת לשלב הבא** — לא מתחילה מ-1. אחרי 3 — עצירה
    #     ללקוח כולו (גם חשבונית חדשה לא מתחילה סולם חדש עד שהחוב כולו נסגר) + התראה אחת לבעל העסק.
    #   • מועד השלב: מועד החשבונית הוותיקה שבהודעה + היסט השלב (כמו קודם), ו-72 שעות ללקוח.
    #   • דחייה של בעל העסק חלה על החשבוניות שבהודעה — הן לא ייכללו שוב (כמו קודם, לחשבונית).
    #   • נתונים ישנים (תזכורת לחשבונית) נספרים כמו שהם ⇒ 2 חשבוניות × 2 תזכורות = 4 ⇒ עצירה.
    def _roll_episodes(self, now: datetime) -> None:
        self.db.x("UPDATE customers SET episode_since=NULL WHERE episode_since IS NOT NULL AND id "
                  "NOT IN (SELECT customer_id FROM invoices WHERE status='open')")
        self.db.x("UPDATE customers SET episode_since=? WHERE episode_since IS NULL AND id IN "
                  "(SELECT customer_id FROM invoices WHERE status='open')", (_iso(now),))

    def reminder_invoice_ids(self, rid: int) -> list[int]:
        """החשבוניות שהתזכורת כוללת, לפי מועד (העוגן ראשון)."""
        return [r["id"] for r in self.db.q(
            "SELECT i.id FROM reminder_invoices x JOIN invoices i ON i.id=x.invoice_id "
            "WHERE x.reminder_id=? ORDER BY i.due, i.id", (rid,))]

    def reminder_totals(self, rid: int, anchor_id: int, ids: list[int] | None = None) -> dict:
        """כמה חשבוניות בתזכורת ומה הסכום הכולל שלה, לרשימת התזכורות (הפעלה 134).

        `/reminders` מחזיר את סכום התזכורת לצד `number`/`currency` של חשבונית העוגן בלבד ⇒ תזכורת מאוחדת
        של 3 חשבוניות הוצגה ברשימה כ«חשבונית N» על כל הסכום, וסה״כ במטבעות שונים במטבע של העוגן.
        מטבעות שונים לא מחוברים («1,200 ₪ + $500», כמו `conversation.total_text`)."""
        ids = (ids if ids is not None else self.reminder_invoice_ids(rid)) or [anchor_id]
        by: dict[str, int] = {}
        for iid in ids:
            i = self._invoice(iid)
            by[_cur(i)] = by.get(_cur(i), 0) + i["amount_agorot"]
        return {"invoice_count": len(ids),
                "total_text": " + ".join(templates.fmt_amount(v, c) for c, v in by.items())}

    def reminder_extras_many(self, rows) -> dict[int, dict]:
        """הפעלה 179: `invoice_ids` / `invoice_count` / `total_text` / `amount_drift` / `numbers` לכל שורות
        `/reminders` בשתי שאילתות קבועות, במקום `reminder_invoice_ids` + `_invoice` לכל חשבונית +
        `reminder_amount_drift` לכל שורה (2,000 תזכורות ≈ 7,000 שאילתות). אותו פלט בדיוק כמו המימוש
        שורה-שורה (נבדק בזהות): אותו סדר (מועד, מזהה), אותה נפילה לעוגן כשאין קישורים, אותו פער מאושרת."""
        links: dict[int, list] = {}
        for x in self.db.q("SELECT x.reminder_id rid, i.* FROM reminder_invoices x "
                           "JOIN invoices i ON i.id=x.invoice_id ORDER BY x.reminder_id, i.due, i.id"):
            links.setdefault(x["rid"], []).append(x)
        anchors = {i["id"]: i for i in self.db.q(
            "SELECT DISTINCT i.* FROM invoices i JOIN reminders r ON r.invoice_id=i.id")}
        out: dict[int, dict] = {}
        for r in rows:
            linked = links.get(r["id"], [])
            invs = linked or [anchors[r["invoice_id"]]]
            by: dict[str, int] = {}
            for i in invs:
                by[_cur(i)] = by.get(_cur(i), 0) + i["amount_agorot"]
            text = " + ".join(templates.fmt_amount(v, c) for c, v in by.items())
            out[r["id"]] = {"invoice_ids": [i["id"] for i in linked], "invoice_count": len(invs),
                            "total_text": text, "currency": next(iter(by)) if len(by) == 1 else None,
                            "amount_drift": (self._approved_amount_drift(r, invs, text)
                                             if r["status"] == "approved" else None),
                            "numbers": [i["number"] for i in linked]}
        return out

    def _link_invoices(self, rid: int, ids: list[int]) -> None:
        self.db.x("DELETE FROM reminder_invoices WHERE reminder_id=?", (rid,))
        for iid in ids:
            self.db.x("INSERT OR IGNORE INTO reminder_invoices(reminder_id, invoice_id) VALUES(?,?)",
                      (rid, iid))

    def _customer_reminders(self, cid: int, statuses: tuple[str, ...] | None = None, *,
                            sent: bool = False) -> list:
        """כל התזכורות של הלקוח (לפי עוגן), לפי זמן שליחה. SQL קבוע (שער האבטחה), סינון בפייתון."""
        rows = self.db.q("SELECT r.* FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                         "WHERE i.customer_id=? ORDER BY r.sent_at, r.id", (cid,))
        return [r for r in rows if (statuses is None or r["status"] in statuses)
                and (not sent or str(r["status"]).startswith("sent")
                     or r["status"] == "send_unknown")]   # critic סבב 39: אולי יצאה ⇒ נספרת (שמרני)

    def episode_sent(self, cid: int) -> list:
        """התזכורות שנשלחו ללקוח באפיזודת החוב הנוכחית (ראו הכלל למעלה)."""
        cust = self.db.one("SELECT episode_since FROM customers WHERE id=?", (cid,))
        since = _dt(cust["episode_since"]) if cust else None
        open_ids = {r["id"] for r in self.db.q(
            "SELECT id FROM invoices WHERE customer_id=? AND status='open'", (cid,))}
        out = []
        for r in self._customer_reminders(cid, sent=True):
            sent_at = _dt(r["sent_at"])
            if set(self.reminder_invoice_ids(r["id"])) & open_ids or \
                    (since is not None and sent_at is not None and sent_at >= since):
                out.append(r)
        return out

    def _ladder_exhausted(self, cid: int) -> bool:
        """מנהל 687: הסולם מוצה — אותו תנאי שבו `_plan_customer` עוצר ומתריע (`max_reminders`)."""
        return len(self.episode_sent(cid)) >= MAX_REMINDERS_PER_INVOICE

    def _plan_customer(self, cid: int, now: datetime) -> int | None:
        cust = self.db.one("SELECT * FROM customers WHERE id=?", (cid,))
        if self._customer_block(cid):
            return None
        rejected = {iid for r in self._customer_reminders(cid, ("rejected",))
                    for iid in self.reminder_invoice_ids(r["id"])}
        cands = []
        for r in self.db.q("SELECT * FROM invoices WHERE customer_id=? AND status='open' "
                           "ORDER BY due, id", (cid,)):
            if r["id"] in rejected:
                continue  # בעל העסק דחה ⇒ אין תזכורות נוספות לחשבונית הזו
            if self.s.open_review and not r["open_reviewed_at"]:
                continue  # שער «אישור רשימת הפתוחות»: עוד לא אושרה ⇒ אין תזכורת
            if invoice_too_old(r, now.date()):
                self._notify_too_old(r, cust)   # ר-7: אין שום אוטומציה, רק התראה אחת
                continue
            if negligible_balance(r["amount_agorot"]):
                self._notify_negligible(r, cust)   # מנהל 765 (מבקר 340 ZZ): שארית עיגול ⇒ כרטיס, לא תזכורת
                continue
            if r["due"]:
                cands.append(r)
            else:   # critic סבב 25: בלי שום תאריך ⇒ לא מתזמנים, אבל גם לא שותקים
                self._notify_no_due(r, cust)
        # מבקר סבב 3 (8): שלב נקבע לפי מה **שנשלח**, לא לפי תזכורות שבוטלו (השהיה/ביטול)
        done = len(self.episode_sent(cid))
        if done >= MAX_REMINDERS_PER_INVOICE:
            self._notify_exhausted(cust)
            return None

        def due_at(r) -> datetime:
            return datetime.combine(date.fromisoformat(r["due"]), time(10), TZ)

        if not self._customer_reminders(cid, ("sending",)):
            for a in self._customer_reminders(cid, ACTIVE):
                self._due_moved(a)   # מנהל 683: טיוטה/מאושרת על מועד שנדחה קדימה לא מחכה ל-dispatch
        ready = [r for r in cands if now >= due_at(r) + timedelta(days=STEP_OFFSETS_DAYS[0])]
        if not ready:
            return None
        ready = [r for r in ready if r["currency"] == ready[0]["currency"]]
        lead = ready[0]
        if self._customer_reminders(cid, ("sending",)):
            return None   # critic סבב 39: באמצע שליחה (או נתקעה) ⇒ לא בונים/משנים כלום עד שיוכרע
        act = self._customer_reminders(cid, ACTIVE)
        if act:   # הודעה אחת בתור ללקוח
            # חשבונית שהבשילה בזמן שהטיוטה ממתינה מצטרפת אליה (אותו שלב) ⇒ נבנית מחדש ולאישור מחדש
            covered = set(self.reminder_invoice_ids(act[0]["id"]))
            if act[0]["invoice_id"] == lead["id"] and {r["id"] for r in ready} > covered:
                self._rebuild_for_amount(act[0], ready, why="invoices_joined")
            return None
        if now < due_at(lead) + timedelta(days=STEP_OFFSETS_DAYS[done]):
            return None
        last = _dt(cust["last_sent_at"])
        earliest = max(now, last + timedelta(hours=72)) if last else now
        when = self.policy.next_allowed(earliest)
        step = templates.STEPS[done]
        links = [self._payment_link(r) for r in ready]
        msgs, block = self.build_messages(ready, cust, done, links[0] or "")
        if any(x is None for x in links):
            block = "no_payment_link"
        odd = self._amount_outliers(ready)
        for r, usual in odd:
            self._notify_amount_check(r, cust, usual)
        if odd and not block:
            block = AMOUNT_CHECK   # רך: מותר לאשר, רק עם confirm_amount (נבדק מחדש ב-approve)
        total = sum(r["amount_agorot"] for r in ready)
        # אישור פרטני (הכרעת מאיר, בטא = טיוטות בלבד): כל תזכורת ממתינה לאישור בעל העסק
        payload = "[" + ",".join(message_to_json(m) for m in msgs) + "]"
        vals = (step.key, _iso(when), "pending_approval", 1, msgs[0].body if msgs else "",
                payload, block, templates.template_version(), _sha(payload), total)
        old = self.db.one("SELECT id, status FROM reminders WHERE invoice_id=? AND step=?",
                          (lead["id"], done))
        if old and str(old["status"]).startswith("sent"):
            # לא אמור לקרות (תזכורת שנשלחה ומכסה חשבונית פתוחה נספרת ב-done); לא דורסים ראיה
            self.audit("system", "plan_conflict", {"reminder": old["id"]})
            return None
        if old:   # שלב שבוטל/נדחה קודם — נבנה מחדש באותה רשומה (UNIQUE(invoice_id, step))
            self.db.x("UPDATE reminders SET template_key=?, scheduled_for=?, status=?, "
                      "requires_approval=?, body=?, payload=?, block_reason=?, "
                      "template_version=?, body_hash=?, amount_agorot=?, approved_hash=NULL, "
                      "approved_version=NULL, approved_by=NULL, decided_at=NULL WHERE id=?",
                      (*vals, old["id"]))
            rid = old["id"]
        else:
            rid = self.db.x(
                "INSERT INTO reminders(invoice_id,step,template_key,scheduled_for,status,"
                "requires_approval,body,payload,block_reason,template_version,body_hash,"
                "amount_agorot) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (lead["id"], done, *vals))
        self._link_invoices(rid, [r["id"] for r in ready])
        return rid

    def _csv_unverified(self) -> int:
        last = self.db.one("SELECT MAX(synced_at) m FROM invoices WHERE source='csv'")["m"]
        if not last:
            return 0
        return self.db.one("SELECT COUNT(*) n FROM invoices WHERE source='csv' AND status='open' "
                           "AND synced_at < ?", (last,))["n"]

    def _notify_exhausted(self, cust) -> None:
        """אחרי 3 תזכורות שנשלחו ללקוח באפיזודה והחוב עדיין פתוח ⇒ עצירה + התראה אחת לבעל העסק."""
        sent = self.episode_sent(cust["id"])
        if len(sent) < MAX_REMINDERS_PER_INVOICE:
            return
        key = f"cust:{cust['id']}:{cust['episode_since'] or ''}"
        if self.db.one("SELECT 1 FROM messages WHERE intent='max_reminders' AND message_id=?",
                       (key,)):
            return
        # מבקר 246: הכרטיס מונה רק חשבוניות שנכללו בתזכורות שנשלחו; פתוחה שלא הוזכרה (מטבע אחר ממתין —
        # הכרעת מאיר 7.11) מצוינת בנפרד, כדי שבעל העסק לא יקרא שגם עליה נשלחו תזכורות.
        covered = {i for r in sent for i in self.reminder_invoice_ids(r["id"])}
        rows = self.db.q("SELECT id, number, amount_agorot, currency FROM invoices "
                         "WHERE customer_id=? AND status='open' ORDER BY due, id", (cust["id"],))
        on = [r for r in rows if r["id"] in covered] or rows
        off = [r for r in rows if r not in on]
        nums = [r["number"] for r in on]
        what = (f"לחשבונית {nums[0]}" if len(nums) == 1 else
                f"על {len(nums)} חשבוניות פתוחות ({', '.join(nums)})")
        cur = {r["currency"] for r in on}
        unsent = "".join(
            f" {r['number']} ({templates.fmt_amount(r['amount_agorot'], r['currency'])}) — לא נשלחה עליה "
            f"תזכורת{' (מטבע אחר)' if r['currency'] not in cur else ''}, והיא עדיין פתוחה." for r in off)
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,'max_reminders',1,?,?)",
                  (cust["id"], f"נשלחו {MAX_REMINDERS_PER_INVOICE} תזכורות {what} ({cust['name']}) "
                   f"והחוב עדיין פתוח.{unsent} התזכורות האוטומטיות נעצרו — מומלץ קשר אישי.", key,
                   _iso(self.clock())))
        self.audit("system", "max_reminders_reached", {"customer": cust["id"]})

    def owner_message_done(self, mid: int, actor: str = "owner") -> dict:
        """critic סבב 34: בעל העסק מסמן הודעה כ«טופל». רק needs_owner=1 ⇒ 0 (התוכן לא נמחק — ר-10 מטפל
        בזה). הדה-דופ של ההתראות (message_id) לא תלוי ב-needs_owner, ולכן היא לא נוצרת מחדש."""
        row = self.db.one("SELECT intent, message_id FROM messages WHERE id=? AND needs_owner=1", (mid,))
        if not row:
            raise KeyError(mid)
        if row["intent"] in _SHARED_CARD_INTENTS:
            # critic סבב 149: «טופל» על כרטיס כתובת משותפת = «אף אחד מהם» — אחרת ההשהיה נשארה על כל המקושרים לתמיד
            return {"id": mid, "done": True, **self.inbox.assign_shared_card(mid, None, actor=actor)}
        if row["intent"] == restore_guard.HOLD_INTENT and restore_guard.active(self.db):
            # critic סבב 177א: «טופל» הוריד את הכרטיס והעצירה נשארה בשקט ולתמיד. כל עוד העצירה פעילה הכרטיס נשאר;
            # הוא יורד רק בשחרור המתועד (restore_guard.release). לא חריגה: «טופל» כפול/ישן לא מפיל את המסך.
            self.audit(actor, "owner_message_done_refused", {"message": mid, "reason": "restore_hold_active"})
            return {"id": mid, "done": False, "restore_hold": True,
                    "reason": "השליחה עדיין עצורה אחרי השחזור. הכרטיס יורד רק בחידוש השליחה, עם תיעוד."}
        if row["intent"] == "email_bounce_review" and self._bounce_review_open(mid):
            # critic סבב 192: «טופל» הוריד את הכרטיס וההשהיה נשארה — 0 מיילים ללקוח ושום דבר במסך. כמו 177א: כל עוד
            # ההשהיה פעילה הכרטיס נשאר; הוא יורד רק בהכרעה (confirm_email_bounce: «חסום» / «החזר מיילים»).
            self.audit(actor, "owner_message_done_refused", {"message": mid, "reason": "email_bounce_pending"})
            return {"id": mid, "done": False, "email_bounce_review": True,
                    "reason": "המיילים ללקוח עדיין מושהים. הכרטיס יורד רק בהכרעה: «המייל באמת חזר — חסום» "
                              "או «הכתובת תקינה — החזר מיילים»."}
        held = row["intent"] == self.CREDIT_REVIEW and self.db.one(
            "SELECT c.id FROM messages m JOIN customers c ON c.id=m.customer_id WHERE m.id=? AND c.paused_reason=?",
            (mid, self.CREDIT_REVIEW))
        if held and not self.db.one("SELECT 1 FROM invoices WHERE customer_id=? AND status='open'", (held["id"],)):
            # מנהל 755 (מבקר 499 · HHHHHHHHHH): ההנחיה אומרת «או סגרו את החשבונית אם שולמה» — אבל סגירה במקור + סנכרון
            # לא שחררו את ההשהיה, והכרטיס נתקע לתמיד. ללקוח בלי אף חשבונית פתוחה אין מה לעצור: «טופל» משחרר את
            # השהיית credit_review (מותנה בכך שהיא עדיין זו) ויורד כרגיל — אחרת חשבונית עתידית הייתה מושהית בשקט.
            if self.db.update("UPDATE customers SET paused_reason=NULL WHERE id=? AND paused_reason=?",
                              (held["id"], self.CREDIT_REVIEW)):
                self.audit(actor, "credit_review_released", {"customer": held["id"], "message": mid,
                                                             "reason": "no_open_invoices"})
            held = None
        if held:
            # מנהל 754 (מבקר 498 · GGGGGGGGGG): «טופל» הוריד את הכרטיס וההשהיה נשארה — אין תזכורות, והסנכרון הבא לא
            # פותח כרטיס חדש (אותו מפתח). כמו 177א/192: כל עוד הלקוח מושהה לבדיקת זיכוי הכרטיס נשאר; הוא יורד
            # ב«טופל» רק אחרי «חידוש» ללקוח (או סגירת החשבונית). כרטיס זיכוי בלי לקוח (orphan) נסגר כרגיל.
            self.audit(actor, "owner_message_done_refused", {"message": mid, "reason": "credit_review_paused"})
            return {"id": mid, "done": False, "credit_review": True,
                    "reason": "התזכורות ללקוח עדיין עצורות בגלל הקבלה/הזיכוי. בדקו במערכת החשבוניות, ואז «חידוש» "
                              "בכרטיס הלקוח (או סגרו את החשבונית אם שולמה) — אחר כך אפשר לסמן «טופל»."}
        if row["intent"] in _OWNER_ONLY_NOTICES and not self._actor_is_owner(actor):
            # מבקר 195א: התראת-הביטחון «הגדרות רגישות שונו — ודאו שזה אתם» מיועדת לבעל העסק. עובד/ת שסגר/ה אותה
            # הוריד/ה אותה מ«דורש טיפול שלך» בלי שבעל העסק ראה. עכשיו: בעל העסק בלבד (403 + audit). מנהל 422: גם
            # כרטיס api_mass_vanish (מבקר 253🟡). מנהל 423: גם inherited_optout (מבקר 254🟡)
            self.audit(actor, "owner_message_done_refused", {"message": mid, "reason": "owner_only"})
            raise OwnerOnly(_OWNER_ONLY_NOTICES[row["intent"]])
        if self._self_dismiss_blocked(row, actor, mid):
            self.audit(actor, "owner_message_done_refused", {"message": mid, "reason": "self_dismiss"})
            raise ValueError("את ההתראה על שינוי ההגדרות הרגישות צריך לסמן «טופל» בעל עסק אחר — "
                             "לא מי שביצע את השינוי, ולא מי שהוא איפס או קידם לאחרונה.")
        # מנהל 459 (check-then-update): «טופל» במקביל להכרעה אחרת על אותו כרטיס (למשל «כולן שולמו» על api_mass_vanish)
        # ⇒ רק מי שבאמת הוריד את הכרטיס נרשם ביומן; המאוחר מקבל «כבר טופל» (לא «בוצע» על החלטה שלא קרתה).
        if not self.db.update("UPDATE messages SET needs_owner=0 WHERE id=? AND needs_owner=1", (mid,)):
            if row["intent"] == "api_mass_vanish":
                raise ValueError(self._mass_vanish_handled_he(mid))
            return {"id": mid, "done": True}
        self.audit(actor, "owner_message_done", {"message": mid})
        return {"id": mid, "done": True}

    def _bounce_review_open(self, mid: int) -> bool:
        """critic סבב 192: לכרטיס email_bounce_review יש השהיה פעילה (ללקוח שלו, לכתובת הנוכחית)."""
        c = self.db.one("SELECT c.email FROM messages m JOIN customers c ON c.id=m.customer_id WHERE m.id=?", (mid,))
        return bool(c) and self.email_bounce_pending(c["email"] or "")

    def _self_dismiss_blocked(self, row, actor: str, mid: int | None = None) -> bool:
        """הפעלה 199 (critic סבב 72, המגבלה שנשארה): ההתראה settings_changed נכנסת לתיבה המשותפת, ומי שהחליף את
        קישור התשלום יכול היה לסמן אותה «טופל» מיד — ובעל העסק לא רואה כלום. עכשיו: עובד (user:N) שביצע את השינוי
        לא סוגר את ההתראה בעצמו, **כל עוד יש עובד פעיל אחר** שיכול (עסק עם עובד יחיד לא ננעל לנצח). הטוקן המשותף
        (owner) הוא בעל העסק עצמו ⇒ מותר.
        מבקר 195ב: מאז שרק בעל העסק סוגר את ההתראה, «אחר» = **בעל עסק** פעיל אחר. אחרת בעסק «בעלים + עובדת» רק
        העובדת יכלה לסגור התראה שמיועדת לבעלים (הסמכות הפוכה)."""
        if row["intent"] != "settings_changed" or not actor.startswith("user:"):
            return False
        if row["message_id"] != f"settings_changed:{actor}":
            return self._puppet_dismiss_blocked(row, actor, mid)
        try:
            others = self.db.one("SELECT COUNT(*) AS n FROM users WHERE active=1 AND role='owner' AND id<>?",
                                 (int(actor.split(":", 1)[1]),))
        except Exception:  # noqa: BLE001 — בלי טבלת users (דמו) אין עובד אחר
            return False
        return bool(others and others["n"])

    def _puppet_dismiss_blocked(self, row, actor: str, mid: int | None) -> bool:
        """מנהל 704 (מבקר 457 🔴 RRRRRRRR): «בעל עסק אחר» חייב להיות **בלתי תלוי** במי שיצר את ההתראה. סשן גנוב של
        בעלים A איפס עובדת (קיבל סיסמה + TOTP), קידם אותה לבעלים, נכנס בשמה וסגר את ההתראות של עצמו — והבעלים
        האמיתי B לא ראה כלום. עכשיו: מי ש-A «עשה» (איפס לו/ה כניסה או קידם לבעלים — כולל שרשרת), ולהפך (מי שעשה
        את A), לא סוגר את ההתראה של A **כל עוד יש בעל עסק פעיל בלתי תלוי** שיכול (עסק שכל הבעלים שלו קשורים לא
        ננעל לנצח). החלון: מ-OWNER_RESET_DAYS ימים לפני ההתראה ועד עכשיו — הבובה לא «מתיישנת» מול התראה פתוחה.
        fail-closed: מזהה / תאריך פגום ⇒ חסום (אם יש בלתי תלוי) — לא «מותר»."""
        from .users import OWNER_RESET_DAYS, team_made

        try:
            cid = int(row["message_id"].split("settings_changed:user:", 1)[1])
            aid = int(actor.split(":", 1)[1])
        except (IndexError, ValueError):
            return False   # ההתראה של הטוקן המשותף / מערכת — אין «יוצר» לקשר אליו
        if not self._table_exists("users"):
            return False
        try:
            # שאילתה נפרדת (לא ב-SELECT של owner_message_done — בדיקות המרוץ של 459 נעולות על הנוסח שלו)
            at = self.db.one("SELECT created_at FROM messages WHERE id=?", (mid,)) if mid is not None else None
            since = datetime.fromisoformat(at["created_at"]) - timedelta(days=OWNER_RESET_DAYS)
        except (TypeError, ValueError):
            since = datetime(1970, 1, 1, tzinfo=TZ)
        made = team_made(self.db, cid, since)

        def linked(uid: int) -> bool:
            return uid in made or cid in team_made(self.db, uid, since)

        if not linked(aid):
            return False
        owners = [r["id"] for r in self.db.q("SELECT id FROM users WHERE active=1 AND role='owner' AND id<>?",
                                              (cid,))]
        return any(not linked(o) for o in owners)

    def _notify_no_due(self, inv_row, cust) -> None:
        self._date_card("no_due_date", f"nodue:{inv_row['id']}", self._no_due_text(inv_row, cust), inv_row, cust)

    def _date_card(self, intent: str, key: str, text: str, inv_row, cust) -> None:
        """כרטיס אחד לחשבונית («אין מועד» / «ישנה מ-3 שנים»). מנהל 769: כרטיס פתוח ⇒ הנוסח עוקב אחרי התאריך של
        עכשיו; כרטיס שירד **לבד** (`_resolve_date_cards`) והבעיה חזרה ⇒ נפתח מחדש — אחרת החשבונית נשארת בלי
        תזכורת ובלי כרטיס. «טופל» של בעל העסק (בלי הסימון ב-payload) נשאר סופי, כמו קודם."""
        old = self.db.one("SELECT id, body, needs_owner, payload FROM messages WHERE intent=? AND message_id=? "
                          "ORDER BY id LIMIT 1", (intent, key))
        if old:
            if old["needs_owner"]:
                if old["body"] != text:
                    self.db.x("UPDATE messages SET body=? WHERE id=?", (text, old["id"]))
            elif old["payload"] == _CARD_AUTO_RESOLVED:
                self.db.x("UPDATE messages SET needs_owner=1, body=?, payload=NULL, created_at=? WHERE id=?",
                          (text, _iso(self.clock()), old["id"]))
                self.audit("system", intent, {"invoice": inv_row["id"], "again": True})
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,?,1,?,?)",
                  (cust["id"], text, intent, key, _iso(self.clock())))
        self.audit("system", intent, {"invoice": inv_row["id"]})

    _DATE_CARD_PREFIX = {"no_due_date": "nodue", "manual_only_old": "old"}

    def _resolve_date_cards(self, only: int | None = None) -> int:
        """מנהל 769 (המשך 768): כרטיסי «אין מועד תשלום» ו«חשבונית ישנה — טיפול ידני» נפתחו פעם אחת ולא ירדו לבד —
        גם אחרי שבעל העסק עשה בדיוק מה שהכרטיס מבקש (השלים מועד / תיקן שנה במקור), ואז «גבי לא שולחת עליה
        תזכורות» סתר תזכורת שנבנתה. עכשיו: החשבונית כבר לא פתוחה / לא קיימת, או שהתנאי של הכרטיס כבר לא מתקיים
        (יש מועד / כבר לא מעל 3 שנים) ⇒ `needs_owner=0` + audit. עובדות מקומיות בלבד ⇒ נכון לכל מקור. `only` —
        חשבונית אחת."""
        n = 0
        today = self.clock().date()
        for m in self.db.q("SELECT id, intent, message_id FROM messages WHERE needs_owner=1 "
                           "AND intent IN ('no_due_date','manual_only_old') AND message_id IS NOT NULL"):
            pre, _, tail = m["message_id"].partition(":")
            if pre != self._DATE_CARD_PREFIX[m["intent"]] or not tail.isdigit():
                continue
            iid = int(tail)
            if only is not None and iid != only:
                continue
            inv = self.db.one("SELECT status, issued, due FROM invoices WHERE id=?", (iid,))
            if inv is None or inv["status"] != "open":
                why = "not_open"
            elif m["intent"] == "no_due_date":
                if not inv["due"]:
                    continue
                why = "date_fixed"
            elif invoice_too_old(inv, today):
                continue
            else:
                why = "date_fixed"
            if self.db.update("UPDATE messages SET needs_owner=0, payload=? WHERE id=? AND needs_owner=1",
                              (_CARD_AUTO_RESOLVED, m["id"])):
                self.audit("system", "date_card_resolved", {"message": m["id"], "invoice": iid,
                                                            "intent": m["intent"], "why": why})
                n += 1
        return n

    def _no_due_text(self, inv_row, cust) -> str:
        issued = date.fromisoformat(inv_row["issued"]) if inv_row["issued"] else None
        if issued_in_far_future(issued, self.clock().date()):   # הפעלה 121: לא «אין תאריך» — תאריך שגוי
            return (f"לחשבונית {inv_row['number']} ({cust['name']}) תאריך הנפקה {issued:%d/%m/%Y} — רחוק "
                    "בעתיד, אולי טעות בשנה? — ואין מועד תשלום, ולכן גבי לא שולחת עליה תזכורות. "
                    "תקנו את התאריך במערכת החשבוניות.")
        return (f"לחשבונית {inv_row['number']} ({cust['name']}) אין תאריך הנפקה ואין מועד "
                "תשלום, ולכן גבי לא שולחת עליה תזכורות. השלימו תאריך במערכת החשבוניות.")

    # ---------- הפעלה 123: סכום חריג (נקודה עשרונית במקום הלא נכון?) ----------
    def _amount_outliers(self, invs, *, include_confirmed: bool = False) -> list[tuple]:
        """החשבוניות שבהודעה שסכומן חריג מול שאר החשבוניות של אותו לקוח (אותו מטבע) ⇒ [(row, רגיל)].
        מנהל 772 · הכרעת Grok 21.12: חשבונית שבעל העסק כבר אישר במפורש את הסכום **הזה** שלה (`amount_confirmed`)
        לא נחשבת חריגה — השלב הבא לא נתקע ב-confirm_amount בלי כרטיס. סכום שהשתנה ⇒ חריגה רגילה (שואלים שוב).
        `include_confirmed` — לבדיקת העובדה עצמה (האם הסכום חריג), בלי הזיכרון."""
        out = []
        for inv in invs:
            hist = [h["amount_agorot"] for h in self.db.q(
                "SELECT amount_agorot FROM invoices WHERE customer_id=? AND currency=? AND id<>?",
                (inv["customer_id"], inv["currency"], inv["id"]))]
            usual = amount_outlier(inv["amount_agorot"], hist)
            if usual is not None and (include_confirmed or not self._amount_confirmed(inv)):
                out.append((inv, usual))
        return out

    # (SQL קבוע — tests/test_security + ruff S608)
    _AMOUNT_CONFIRMED_SQL = (
        "SELECT 1 FROM audit WHERE action='amount_confirmed' AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.invoice')=? AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.amount')=? AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.currency') IS ? LIMIT 1")

    def _amount_confirmed(self, inv) -> bool:
        """מנהל 772: בעל העסק אישר במפורש (confirm_amount באישור תזכורת) את הסכום הזה, במטבע הזה, לחשבונית הזו."""
        return self.db.one(self._AMOUNT_CONFIRMED_SQL,
                           (inv["id"], inv["amount_agorot"], inv["currency"])) is not None

    def _remember_amount_confirm(self, invs, actor: str) -> None:
        for inv, _usual in self._amount_outliers(invs, include_confirmed=True):
            if not self._amount_confirmed(inv):
                self.audit(actor, "amount_confirmed", {"invoice": inv["id"], "amount": inv["amount_agorot"],
                                                       "currency": inv["currency"]})

    def _notify_amount_check(self, inv_row, cust, usual: int) -> None:
        """התראה אחת לחשבונית ולסכום (סכום אחר ⇒ התראה חדשה). מנהל 772: כרטיס שירד **לבד** והסכום שוב חריג ⇒
        נפתח מחדש (נוסח מעודכן); «טופל» של בעל העסק ואישור מפורש של הסכום נשארים סופיים."""
        key = f"amt:{inv_row['id']}:{inv_row['amount_agorot']}"
        cur = inv_row["currency"]
        text = (f"לחשבונית {inv_row['number']} ({cust['name'] or 'לקוח'}) סכום "
                f"{templates.fmt_amount(inv_row['amount_agorot'], cur)} — פי "
                f"{inv_row['amount_agorot'] // usual} ויותר מהסכום הרגיל של הלקוח "
                f"({templates.fmt_amount(usual, cur)}). אולי הנקודה העשרונית במקום הלא נכון? "
                "גבי לא תשלח את התזכורת עד שתאשרו במפורש שהסכום נכון. אם הוא שגוי — "
                "תקנו אותו במערכת החשבוניות.")
        old = self.db.one("SELECT id, needs_owner, payload FROM messages WHERE intent=? AND message_id=? "
                          "ORDER BY id LIMIT 1", (AMOUNT_CHECK, key))
        if old:
            if not old["needs_owner"] and old["payload"] == _CARD_AUTO_RESOLVED:
                self.db.x("UPDATE messages SET needs_owner=1, body=?, payload=NULL, created_at=? WHERE id=?",
                          (text, _iso(self.clock()), old["id"]))
                self.audit("system", AMOUNT_CHECK, {"invoice": inv_row["id"], "again": True})
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,?,1,?,?)",
                  (cust["id"], text, AMOUNT_CHECK, key, _iso(self.clock())))
        self.audit("system", AMOUNT_CHECK, {"invoice": inv_row["id"]})

    def _resolve_amount_check_cards(self, only: int | None = None, *, confirmed: bool = False) -> int:
        """מנהל 772 (ה«לידיעה» של 769): כרטיס «סכום חריג» (`amt:{id}:{סכום}`) נפתח פעם אחת ולא ירד לבד — גם אחרי
        שבעל העסק עשה בדיוק מה שהכרטיס מבקש: תיקן את הסכום במקור, או אישר במפורש שהסכום נכון (ואז «גבי לא תשלח
        את התזכורת עד שתאשרו» נשאר מעל תזכורת שכבר אושרה), וגם אחרי שהחשבונית נסגרה. עכשיו: החשבונית לא פתוחה /
        לא קיימת, הסכום שונה מזה שבכרטיס, או שהוא כבר לא חריג מול שאר חשבוניות הלקוח ⇒ `needs_owner=0` + audit,
        עם סימון «ירד לבד» (מותר לפתוח מחדש). `confirmed` (רק עם `only`, מאישור התזכורת עם confirm_amount) ⇒ יורד
        בלי הסימון — הכרעת בעל העסק סופית. עובדות מקומיות בלבד ⇒ נכון לכל מקור."""
        n = 0
        for m in self.db.q("SELECT id, message_id FROM messages WHERE needs_owner=1 AND intent=? "
                           "AND message_id IS NOT NULL", (AMOUNT_CHECK,)):
            parts = m["message_id"].split(":")
            if len(parts) != 3 or parts[0] != "amt" or not parts[1].isdigit() or not parts[2].isdigit():
                continue
            iid, amount = int(parts[1]), int(parts[2])
            if only is not None and iid != only:
                continue
            inv = self.db.one("SELECT * FROM invoices WHERE id=?", (iid,))
            mark = _CARD_AUTO_RESOLVED
            if inv is None or inv["status"] != "open":
                why = "not_open"
            elif inv["amount_agorot"] != amount:
                why = "amount_changed"
            elif not self._amount_outliers([inv], include_confirmed=True):
                why = "not_unusual"
            elif confirmed and only is not None:
                why, mark = "confirmed", None
            else:
                continue
            if self.db.update("UPDATE messages SET needs_owner=0, payload=? WHERE id=? AND needs_owner=1",
                              (mark, m["id"])):
                self.audit("system", "amount_card_resolved", {"message": m["id"], "invoice": iid, "why": why})
                n += 1
        return n

    def _notify_too_old(self, inv_row, cust) -> None:
        key = f"old:{inv_row['id']}"
        row = self.db.one("SELECT needs_owner, payload FROM messages WHERE intent='manual_only_old' AND message_id=? "
                          "ORDER BY id LIMIT 1", (key,))
        if row is None or (not row["needs_owner"] and row["payload"] == _CARD_AUTO_RESOLVED):
            # כרטיס חדש / נפתח מחדש (769: בינתיים אולי נבנתה תזכורת על התאריך המתוקן) ⇒ מבטלים את הפעילה
            self._cancel_invoice(inv_row["id"], "manual_only_old")
        self._date_card("manual_only_old", key, self._too_old_text(inv_row, cust), inv_row, cust)

    def _notify_negligible(self, inv_row, cust) -> None:
        """מנהל 765 (מבקר 340🟡 ZZ): חשבונית פתוחה עם יתרה מתחת ליחידת מטבע אחת (0.01 ₪ / 0.50 ₪ — שארית עיגול
        מהמקור) קיבלה תזכורת «חשבונית 1001 ע"ס 0.01 ₪ טרם סומנה כשולמה». עכשיו: לא נכנסת לתזכורת (גם לא מאוחדת),
        תזכורת פעילה שכוללת אותה מבוטלת (הנוסח כבר לא נכון; התכנון בונה מחדש על השאר), וכרטיס אחד לחשבונית
        לבעל העסק. לא סוגרת את החשבונית ולא משנה סכום — ההכרעה אצל בעל העסק, במקור."""
        self._cancel_invoice(inv_row["id"], "negligible_balance")
        key = f"tiny:{inv_row['id']}"
        text = negligible_balance_text(inv_row["number"], cust["name"], inv_row["amount_agorot"], inv_row["currency"])
        old = self.db.one("SELECT id, body, needs_owner, payload FROM messages WHERE intent='negligible_balance' "
                          "AND message_id=? ORDER BY id LIMIT 1", (key,))
        if old:
            # מנהל 768 (מבקר 509 NNNNNNNNNN): כרטיס פתוח ⇒ הנוסח עוקב אחרי היתרה של עכשיו (0.50 ⇒ 0.30). כרטיס שירד
            # **לבד** (הסכום תוקן / נסגרה) והיתרה שוב זניחה ⇒ נפתח מחדש — אחרת החשבונית נשארת בלי תזכורת ובלי כרטיס.
            # «טופל» של בעל העסק (בלי הסימון ב-payload) נשאר סופי, כמו קודם.
            if old["needs_owner"]:
                if old["body"] != text:
                    self.db.x("UPDATE messages SET body=? WHERE id=?", (text, old["id"]))
            elif old["payload"] == _NEGLIGIBLE_AUTO_RESOLVED:
                self.db.x("UPDATE messages SET needs_owner=1, body=?, payload=NULL, created_at=? WHERE id=?",
                          (text, _iso(self.clock()), old["id"]))
                self.audit("system", "negligible_balance", {"invoice": inv_row["id"], "again": True,
                                                            "amount_agorot": inv_row["amount_agorot"]})
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,'negligible_balance',1,?,?)",
                  (cust["id"], text, key, _iso(self.clock())))
        self.audit("system", "negligible_balance", {"invoice": inv_row["id"],
                                                    "amount_agorot": inv_row["amount_agorot"]})

    def _resolve_negligible_cards(self, only: int | None = None) -> int:
        """מנהל 768 (מבקר 509🟡 NNNNNNNNNN): כרטיס «יתרה זניחה» נפתח פעם אחת ולא ירד לבד — גם אחרי שבעל העסק עשה
        בדיוק מה שהכרטיס מבקש: תיקן את הסכום במקור (ואז הכרטיס «גבי לא שולחת תזכורת» סתר תזכורת שנבנתה על הסכום
        החדש) או סגר את החשבונית. עכשיו: החשבונית כבר לא פתוחה / לא קיימת, או שהיתרה כבר לא זניחה ⇒ `needs_owner=0`
        + audit. עובדות מקומיות בלבד (סטטוס וסכום ב-DB) ⇒ נכון לכל מקור, גם CSV. `only` — חשבונית אחת."""
        n = 0
        for m in self.db.q("SELECT id, message_id FROM messages WHERE needs_owner=1 "
                           "AND intent='negligible_balance' AND message_id IS NOT NULL"):
            try:
                iid = int(m["message_id"].split(":", 1)[1])
            except (IndexError, ValueError):
                continue
            if only is not None and iid != only:
                continue
            inv = self.db.one("SELECT status, amount_agorot FROM invoices WHERE id=?", (iid,))
            if inv is None or inv["status"] != "open":
                why = "not_open"
            elif not negligible_balance(inv["amount_agorot"]):
                why = "amount_changed"
            else:
                continue
            if self.db.update("UPDATE messages SET needs_owner=0, payload=? WHERE id=? AND needs_owner=1",
                              (_NEGLIGIBLE_AUTO_RESOLVED, m["id"])):
                self.audit("system", "negligible_card_resolved", {"message": m["id"], "invoice": iid, "why": why})
                n += 1
        return n

    @staticmethod
    def _too_old_text(inv_row, cust) -> str:
        # הפעלה 122: התאריך + רמז לטעות — 2016 במקום 2026 נראה כמו חוב ישן, ובעל העסק צריך רק לתקן תאריך
        born = inv_row["issued"] or inv_row["due"]
        when = f" (מ-{date.fromisoformat(born):%d/%m/%Y})" if born else ""
        return (f"חשבונית {inv_row['number']} ({cust['name']}){when} בת יותר מ-3 שנים. "
                "גבי לא שולחת עליה תזכורות אוטומטיות — לטיפול ידני בלבד. "
                "אם התאריך שגוי (טעות בשנה?) — תקנו אותו במערכת החשבוניות.")

    # ---------- ר-6: סימון בעל העסק (קטין / נפטר / חדלות פירעון) ----------
    def set_hold(self, customer_id: int, reason: str, note: str = "", actor: str = "owner") -> dict:
        """השהיה קשה (כמו זו שמנוע השיחה קובע): עוצרת הכול, רק בעל העסק משחרר (resume)."""
        if reason not in OWNER_HOLDS:
            raise ValueError(f"סימון לא מוכר: {reason}")
        c = self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,))
        if not c:
            raise KeyError(customer_id)
        self.db.x("UPDATE customers SET paused_reason=? WHERE id=?", (reason, customer_id))
        self._ledger_hold(customer_id, actor, pause=reason)   # מבקר 289: שורד שחזור מגיבוי
        for inv in self.db.q("SELECT id FROM invoices WHERE customer_id=?", (customer_id,)):
            self._cancel_invoice(inv["id"], reason)
        # מנהל 359 (מבקר 205🔴): גם תשובות שכבר נוסחו וממתינות (לאישור או לחלון) לא יוצאות אחרי הסימון —
        # אחרת «אפשר לשלם בקישור…» / «הצעה לפריסה…» נשלחו למשפחת נפטר/ת, לקטין/ה, למי שבהליך.
        stopped = self._hold_pending_drafts(customer_id)
        note_id = self._owner_note(customer_id, "hold_note", note)
        self.audit(actor, "customer_hold", {"customer": customer_id, "reason": reason,
                                            "note_id": note_id, "drafts_stopped": stopped})
        return dict(self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,)))

    def _ledger_hold(self, customer_id: int, actor: str = "system", **fields) -> None:
        """מבקר 289: השהיה מגנה (קטין/פטירה/חדלות/מחלוקת/הבטחה/עצירה משפטית) ושחרורה נרשמים גם ביומן השלילות מחוץ
        ל-DB — שחזור מגיבוי מחיל אותם מחדש (restore_guard.holds_apply). גיבוב מזהה הלקוח בלבד, בלי הערה. כשל כתיבה
        לא מבטל את ההשהיה ב-DB (כבר בוצעה) — רק audit."""
        c = self.db.one("SELECT external_id FROM customers WHERE id=?", (customer_id,))
        if c is None:
            return
        st = restore_guard.revoke("cust_hold", restore_guard.customer_key(c["external_id"], customer_id),
                                  at=_iso(self.clock()), **fields)
        if st == "failed":
            self.audit(actor, "revocation_ledger_failed", {"customer": customer_id, "kind": "cust_hold"})

    # ---------- ר-10: legal hold + מחיקה/התממה אחרי 90 יום ----------
    def set_legal_hold(self, customer_id: int, note: str | None, actor: str = "owner") -> dict:
        """note מתועד ⇒ פטור ממחיקה; None/"" ⇒ ביטול. שניהם נרשמים ב-audit."""
        if not self.db.one("SELECT 1 FROM customers WHERE id=?", (customer_id,)):
            raise KeyError(customer_id)
        val = (note or "").strip() or None
        if val is not None and len(val) < 10:
            raise ValueError("legal hold דורש סיבה מתועדת (תיק, בקשת עו״ד, חובה חוקית)")
        self.db.x("UPDATE customers SET legal_hold=? WHERE id=?", (val, customer_id))
        self._ledger_hold(customer_id, actor, legal=val is not None)   # מבקר 289🟡: הסיבה עצמה לא ביומן
        # הסיבה עצמה נשמרת ב-customers.legal_hold (מתרוקן בשחרור); ב-audit רק עובדה + מזהה הערה
        note_id = self._owner_note(customer_id, "legal_hold_note", val or "")
        self.audit(actor, "legal_hold", {"customer": customer_id, "on": val is not None,
                                         "note_id": note_id})
        return dict(self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,)))

    # מנהל 309: זכות עיון (סעיף 13 לחוק הגנת הפרטיות; DPA 9.1 — «בקשת עיון מועברת לעסק»).
    # עד היום לבעל העסק לא היה איך לענות לבקשה כזו בלי לחפש ידנית בכמה מסכים. ייצוא קריאה-בלבד של כל
    # מה שגבי מחזיקה על לקוח אחד. לא כולל: אסימונים (unsub_token, link_tokens — מפתחות גישה, לא מידע עליו),
    # payload פנימי של הודעות, וכרטיסי «כתובת משותפת» (customer_id=NULL — מכילים שמות של לקוחות אחרים).
    # הייצוא נרשם ב-access_log (PII_READ_ROUTES) וגם ב-audit (בלי תוכן).
    # critic 164: blocked_phone/blocked_email = הכתובת של **מי שענה «מספר שגוי»** (צד שלישי), לא של הלקוח
    _EXPORT_CUSTOMER_HIDE = frozenset({"unsub_token", "blocked_phone", "blocked_email"})
    _EXPORT_THIRD_PARTY_NOTE = ("התקבלה הודעה ממספר/כתובת שאינם של הלקוח («מספר שגוי»). "
                                "פרטי השולח ותוכן ההודעה לא נמסרים.")

    def customer_data_export(self, customer_id: int, actor: str = "owner") -> dict:
        row = self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,))
        if not row:
            raise KeyError(customer_id)
        customer = {k: row[k] for k in row.keys() if k not in self._EXPORT_CUSTOMER_HIDE}
        # מנהל 636 (KKKKKK): סיבת עצירת-המחיקה היא אותה הערה פנימית (`legal_hold_note`) — העובדה נמסרת, הנוסח לא
        if customer.get("legal_hold"):
            customer["legal_hold"] = self._EXPORT_OWNER_NOTE
        invoices = [dict(r) for r in self.db.q(
            "SELECT id,number,doc_type,amount_agorot,credit_agorot,currency,issued,due,status,"
            "payment_url,closed_at,owner_paid_at,purged_at FROM invoices WHERE customer_id=? ORDER BY id",
            (customer_id,))]
        # תזכורת משולבת (כמה חשבוניות) מקושרת דרך reminder_invoices — שאילתה קבועה, בלי SQL דינמי
        reminders = [dict(r) for r in self.db.q(
            "SELECT r.id,r.invoice_id,r.step,r.scheduled_for,r.status,r.body,r.sent_at,r.decided_at "
            "FROM reminders r WHERE r.invoice_id IN (SELECT id FROM invoices WHERE customer_id=?) "
            "OR r.id IN (SELECT ri.reminder_id FROM reminder_invoices ri JOIN invoices i "
            "ON i.id=ri.invoice_id WHERE i.customer_id=?) ORDER BY r.id", (customer_id, customer_id))]
        reminders = self._export_reminders_by_owner(customer_id, reminders)
        # critic 164: התכתבות עם זר שענה «מספר שגוי» היא מידע על **צד שלישי**, לא על הלקוח (סעיף 13 = מידע עליו).
        # ההודעה הנכנסת נשארת כשורה (התאריך = עובדה על הטיפול בחוב שלה) אבל בלי התוכן; טיוטת התשובה לזר
        # וההודעה היוצאת אליו לא נמסרות. שאילתות קבועות, בלי SQL דינמי.
        # critic 165: «מספר שגוי» גם ככוונה משנית (ליד הסרה/גיל) ⇒ ה-intent הראשי הוא opt_out/minor. לכן צד
        # שלישי מזוהה גם לפי סימון ה-payload של ההודעה הנכנסת, וטיוטה/הודעה יוצאת לפי הכתובת שנחסמה
        # (blocked_phone/blocked_email = הכתובת של הזר; תזכורות שנשלחו אליה בשם הלקוחה נשארות).
        blocked = {a for a in (normalize_il_phone(row["blocked_phone"] or ""),
                               (row["blocked_email"] or "").strip().lower()) if a}
        try:
            all_drafts = [dict(r) for r in self.db.q(
                "SELECT id,channel,body,intent,status,created_at,sent_at,to_addr,message_id FROM drafts "
                "WHERE customer_id=? ORDER BY id", (customer_id,))]
        except sqlite3.OperationalError:
            all_drafts = []
        drafts, third_mids = [], set()
        for dr in all_drafts:
            to_addr, mid = dr.pop("to_addr"), dr.pop("message_id")
            addr = (normalize_il_phone(to_addr) if dr["channel"] == "sms" else (to_addr or "").strip().lower())
            if dr["intent"] == "wrong_person" or (addr and addr in blocked):
                if mid:
                    third_mids.add(mid)
                # מנהל 776: טיוטה לזר שהשליחה שלה נקטעה באמצע — אין לה message_id, רק שורת «בדרך» (מנהל 775)
                # עם `sendref:d<id>`. גם היא התכתבות עם צד שלישי ⇒ לא נמסרת, כמו שורת ה-'out'.
                third_mids.add(f"sendref:d{dr['id']}")
                continue
            drafts.append(dr)
        raw_msgs = []
        for r in self.db.q("SELECT id,direction,channel,body,intent,created_at,delivery_status,message_id,"
                           "payload FROM messages WHERE customer_id=? ORDER BY id", (customer_id,)):
            m = dict(r)
            payload = m.pop("payload") or ""
            if m.pop("message_id") in third_mids and m["direction"] in ("out", self.OUT_PENDING):
                continue
            m["_third"] = m["intent"] == "wrong_person" or (
                m["direction"] == "in" and payload == compliance.THIRD_PARTY_PAYLOAD)
            raw_msgs.append(m)
        # מנהל 578 (מבקר 371 🟡 LLLL): מי שענה «מספר שגוי» לא תמיד פותח בזה — «אפשר בשלושה תשלומים?» ואחר כך
        # «זה מספר שגוי». כל הודעה נכנסת באותו ערוץ שקדמה לסימון (עד סימון «מספר שגוי» קודם באותו ערוץ) נשלחה
        # מאותה כתובת — של הזר ⇒ השורה נשארת (התאריך = עובדה על הטיפול בחוב) בלי התוכן. כיוון זהיר: עדיף להסתיר
        # גוף הודעה של הלקוחה עצמה (מופיע בייצוא העסקי) מאשר למסור לה תוכן של צד שלישי.
        stranger_from: str | None = None
        own = {a for a in (normalize_il_phone(row["phone"] or ""), (row["email"] or "").strip().lower()) if a}
        review: dict[int, dict] = {}
        for i, m in enumerate(raw_msgs):
            if not (m["_third"] and m["direction"] == "in"):
                continue
            stranger_from = stranger_from or m["created_at"]
            # מנהל 581 (מבקר 373 🟡 OOOO): ההליכה אחורה רק בתוך אותה שיחה — נעצרת בפער של יותר מ-
            # STRANGER_CHAIN_GAP_DAYS בין הודעות נכנסות רצופות באותו ערוץ. «שילמתי אתמול» של הלקוחה עצמה מלפני
            # 60 יום (המספר היה עדיין שלה) אינו חלק מההתכתבות עם הזר ⇒ נשאר בעיון שלה.
            anchor = _dt(m["created_at"])
            for prev in reversed(raw_msgs[:i]):
                if prev["channel"] != m["channel"] or prev["direction"] != "in":
                    continue
                if prev["_third"]:
                    break
                at = _dt(prev["created_at"])
                if anchor and at and anchor - at > timedelta(days=self.STRANGER_CHAIN_GAP_DAYS):
                    # מנהל 582 (מבקר 374 🟡 QQQQ): זמן לבדו לא מבדיל בין «שילמתי» של הלקוחה מלפני 60 יום לבין זר
                    # שכתב «רונית, 054-7777777» 10 ימים לפני «מספר שגוי». מעבר לפער: הודעה עם טלפון/מייל שאינם
                    # של הלקוחה ⇒ פרטי צד שלישי ⇒ מוסתרת; השאר נשאר גלוי אבל מסומן «לבדוק לפני מסירה».
                    self._export_review_older(raw_msgs[:raw_msgs.index(prev) + 1], m["channel"], own, review)
                    break
                anchor = at or anchor
                prev["_third"] = True
                stranger_from = min(stranger_from, prev["created_at"])
        messages = []
        for m in raw_msgs:
            if m["_third"]:
                review.pop(m["id"], None)
            # מנהל 587 (UUUU, הצעת המבקר השנייה): הודעה שהוסתרה **רק** לפי היוריסטיקת-תוכן (טלפון/מייל זר מעבר
            # לפער) — ייתכן שהלקוחה עצמה כתבה אותה («המספר של בעלי 052…») ⇒ בעל העסק יודע שחסרה, לא רק שקיימת.
            if m.pop("_heur", False) and m["_third"]:
                review[m["id"]] = {"message_id": m["id"], "created_at": m["created_at"], "hidden": True,
                                   "note": self._EXPORT_HIDDEN_NOTE}
            if m.pop("_third"):
                m["body"] = self._EXPORT_THIRD_PARTY_NOTE
            # מנהל 636 (מבקר 412 🟡 KKKKKK): הערה פנימית של בעל העסק (סימון ר-6 / עצירת מחיקה — `_owner_note`) היא
            # טקסט חופשי שנכתב על הלקוח, לרוב עם פרטים על אחרים («אחות המנוחה ביקשה…, הבן מסוכסך»). לא נמסרת כמו
            # שהיא: השורה נשארת (התאריך = עובדה על הטיפול) בלי התוכן, ונכנסת ל«לבדוק לפני מסירה» — בעל העסק מחליט.
            elif m["direction"] == "note":
                m["body"] = self._EXPORT_OWNER_NOTE
                review[m["id"]] = {"message_id": m["id"], "created_at": m["created_at"], "hidden": True,
                                   "owner_note": True, "note": self._EXPORT_OWNER_NOTE_REVIEW}
            # מנהל 776: שורת «בדרך» שנשארה אחרי נפילה (מנהל 775) — מידע על הלקוח, נמסרת; אבל היא לא הודעה
            # שנשלחה בוודאות ⇒ הסבר בעברית על השורה + «לבדוק לפני מסירה» (בעל העסק בודק ביומן של הספק).
            elif m["direction"] == self.OUT_PENDING:
                m["note"] = self._EXPORT_PENDING_NOTE
                review[m["id"]] = {"message_id": m["id"], "created_at": m["created_at"],
                                   "pending": True, "note": self._EXPORT_PENDING_REVIEW}
            messages.append(m)
        plans_ = [dict(r) for r in self.db.q(
            "SELECT id,invoice_id,installments,status,created_at FROM plans WHERE customer_id=? "
            "ORDER BY id", (customer_id,))]
        # מנהל 553 (מבקר 354 🟡 PPP): טיוטה ממתינה / תזכורת שטרם יצאה נושאות טוקן הסרה **חי** (/u/<token>) —
        # בקובץ הייצוא מוסווה כמו בהודעות שנשלחו (critic 6). ה-DB לא משתנה: הטיוטה עדיין יוצאת עם הקישור העובד.
        reminders, messages, drafts = (_redact_rows(x) for x in (reminders, messages, drafts))
        # מבקר 370 · KKKK: מצב השיחה עם הלקוח (הבטחת תשלום ומועדה, הסדר שהוצע לו) — מידע עליו (זכות העיון)
        conversation = None
        if self._table_exists("conversations"):
            c = self.db.one("SELECT state,offered_plan,pause_until,updated_at FROM conversations "
                            "WHERE customer_id=?", (customer_id,))
            conversation = dict(c) if c else None
            # LLLL: הסדר שהוצע בתוך ההתכתבות עם הזר (עודכן מאז ההודעה הראשונה שלו) הוצע לו, לא ללקוחה
            if conversation and stranger_from and (conversation["updated_at"] or "") >= stranger_from:
                conversation["offered_plan"] = None
        # מנהל 714 (מבקר 465 🟡 AAAAAAAAA): בקשות הפרטיות של הלקוח עצמו (עיון / תיקון / מחיקה — מתי התקבלה, המועד
        # האחרון, הסטטוס, מתי טופלה) הן מידע עליו ⇒ נמסרות. ה-`note` (טקסט חופשי של בעל העסק / העובד/ת) והערוץ
        # הפנימי לא נמסרים — כמו legal_hold. בקשה שהגיעה **בהודעה נכנסת** מאז שהכתובת ענתה «מספר שגוי» היא של
        # הזר (LLLL) ⇒ לא נמסרת; מספרן נמסר כדי שבעל העסק יידע שחסרה שורה. שאילתה קבועה, בלי SQL דינמי.
        privacy_requests, privacy_withheld = [], 0
        if self._table_exists("dsr"):
            cut = _dt(stranger_from)
            for r in self.db.q("SELECT id,kind,channel,received_at,due_at,status,done_at FROM dsr "
                               "WHERE customer_id=? ORDER BY id", (customer_id,)):
                d = dict(r)
                if d.pop("channel") != "owner" and cut and _export_not_before(d["received_at"], cut):
                    privacy_withheld += 1
                    continue
                privacy_requests.append(d)
        self.audit(actor, "customer_data_export", {"customer": customer_id})
        return {"customer": customer, "invoices": invoices, "reminders": reminders,
                "messages": messages, "plans": plans_, "drafts": drafts, "conversation": conversation,
                "privacy_requests": privacy_requests, "privacy_requests_withheld": privacy_withheld,
                "review_before_handover": sorted(review.values(), key=lambda r: r["message_id"]),
                "generated_at": _iso(self.clock()),
                "note": "ייצוא לפי בקשת עיון (סעיף 13). מפתחות גישה, כרטיסים משותפים עם לקוחות אחרים "
                        "ופרטים של צד שלישי (מי שענה «מספר שגוי») אינם כלולים. בקשות הפרטיות של הלקוח/ה "
                        "(privacy_requests) כלולות בלי ההערה הפנימית של העסק."}

    _EXPORT_PENDING_NOTE = "ההודעה נמסרה לספק השליחה, אבל לא התקבל אישור שיצאה (השליחה נקטעה באמצע)."
    _EXPORT_PENDING_REVIEW = ("הודעה שנמסרה לספק ולא התקבל אישור שיצאה (שליחה שנקטעה באמצע). בדקו ביומן ההודעות "
                              "של ספק ה-SMS/המייל אם יצאה, לפני מסירת העיון.")

    _EXPORT_OWNER_NOTE = "הערה פנימית של בעל העסק — התוכן לא נמסר בעיון."
    _EXPORT_OWNER_NOTE_REVIEW = ("הערה פנימית שלכם (סימון/עצירת מחיקה) — הוסתרה בקובץ. אם אין בה פרטים על אנשים "
                                 "אחרים ותרצו למסור אותה — הוסיפו אותה לפני המסירה.")

    _EXPORT_REVIEW_NOTE = ("נשלחה מהכתובת שסומנה מאוחר יותר «מספר שגוי», לפני הסימון. ייתכן שנכתבה ע״י צד שלישי — "
                           "בדקו לפני מסירת העיון.")

    _EXPORT_HIDDEN_NOTE = ("הוסתרה בעיון כי מכילה טלפון/מייל שאינם של הלקוח, אחרי שהכתובת סומנה «מספר שגוי». "
                           "אם הלקוח/ה כתב/ה אותה בעצמו/ה (למשל מספר של בן/בת זוג) — הוסיפו אותה לפני המסירה.")

    def _export_review_older(self, older: list[dict], channel: str, own: set[str], review: dict) -> None:
        """מנהל 582 (QQQQ): הודעות נכנסות באותו ערוץ שקודמות לפער — עד סימון «מספר שגוי» קודם. טלפון/מייל זר
        בגוף ⇒ _third (מוסתר); אחרת נשאר גלוי ונכנס לרשימת «לבדוק לפני מסירה» (בלי תוכן)."""
        for prev in reversed(older):
            if prev["channel"] != channel or prev["direction"] != "in":
                continue
            if prev["_third"]:
                break
            if self._has_foreign_contact(prev["body"] or "", own):
                prev["_third"] = prev["_heur"] = True
            else:
                review[prev["id"]] = {"message_id": prev["id"], "created_at": prev["created_at"],
                                      "note": self._EXPORT_REVIEW_NOTE}

    @staticmethod
    def _has_foreign_contact(body: str, own: set[str]) -> bool:
        # חלק מקומי ASCII — «ל-c1@example.com» לא נבלע לתוך הכתובת (\w תופס עברית)
        for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+", body):
            if e.strip(".-_%+").lower() not in own:
                return True
        for n in CollectService._phone_candidates(body):
            if n not in own:   # אסמכתא/מספר חשבונית ארוך ⇒ לא טלפון ⇒ לא נחשב
                return True
        return False

    # מנהל 583: קבוצת ספרות + מפרידים אפשריים בטלפון (רווח/מקף/נקודה/סוגריים, + בינלאומי)
    # מנהל 584 (TTTT, מבקר 376): גם מקפי Unicode (‐‑‒–—― U+2010–2015, מינוס U+2212), קו תחתון, לוכסן ורווח
    # לא-שביר/צר (U+00A0/U+202F), ועד 3 תווי הפרדה («054 – 7777777») — אייפון/וורד ממירים «-» ל-«–»
    # ⇒ «054–7777777» נמסר קודם בעיון של הלקוחה.
    _PHONE_SEP = " .\\-_/\u00a0\u202f\u2010-\u2015\u2212"
    _PHONE_GROUPS_RX = re.compile(rf"\+?\(?\d+\)?(?:[{_PHONE_SEP}]{{1,3}}\(?\d+\)?)*")

    @staticmethod
    def _phone_candidates(body: str) -> set[str]:
        """מנהל 583 (תקיפת 582): כל טלפון ישראלי תקין שמופיע בגוף — מכל תת-רצף רציף של קבוצות ספרות.
        קודם כל הרצף נורמל כמקשה אחת ⇒ «054-7777777 3 תשלומים» / שני טלפונים צמודים ⇒ 11+ ספרות ⇒ «לא טלפון»;
        סוגריים/נקודות («(054) 777-7777») לא נתפסו כלל. קבוצה אחת ארוכה (אסמכתא) לא מתפצלת ⇒ עדיין לא טלפון."""
        out: set[str] = set()
        for run in CollectService._PHONE_GROUPS_RX.findall(body):
            groups = re.findall(r"\d+", run)
            for i in range(len(groups)):
                for j in range(i + 1, min(len(groups), i + 6) + 1):
                    raw = "".join(groups[i:j])
                    if raw.startswith("00") and not raw.startswith("00972"):
                        continue   # UUUU: «00…» = חיוג בינלאומי רק עם 972; אחרת זה חלק מ-IBAN/אסמכתא («0009 9999 999»)
                    n = normalize_il_phone(raw)
                    if n and CollectService._plausible_il_phone(n):
                        out.add(n)
        return out

    @staticmethod
    def _plausible_il_phone(n: str) -> bool:
        """מנהל 586 (מבקר 377 · UUUU): `normalize_il_phone` מקבל כל 9 ספרות שמתחילות ב-0 (מכוון — נתוני לקוח אמיתיים).
        בסריקת גוף הודעה זה הפך ת״ז («012345678»), «054777777» (נייד חסר ספרה) ו-IBAN ל«טלפון זר» ⇒ הודעת
        הלקוחה עצמה הוסתרה בעיון. כאן רק תבנית תקינה: נייד 5X+7 ספרות · 07X+7 · קווי 0[2-489]+7."""
        nat = n[3:]
        return (len(nat) == 9 and nat[0] in "57") or (len(nat) == 8 and nat[0] in "23489")

    # מנהל 581 (OOOO): פער מרבי בין הודעות נכנסות רצופות שעוד נחשבות לאותה התכתבות עם מי שענה «מספר שגוי»
    STRANGER_CHAIN_GAP_DAYS = 7

    # מנהל 429 (מבקר 259🟡): ייצוא עסקי מלא — TERMS §9 / DPA 4.3 «30 יום לייצוא», «היומן מיוצא לעסק לפני המחיקה».
    # רשימת טבלאות קבועה (SQL קבוע, בלי שמות דינמיים מקלט); עמודות לפי denylist כדי שעמודה חדשה תיוצא מעצמה.
    # לא נכללים: סודות/טוקנים (link_tokens, orbit_links, כספת, סיסמה/TOTP של users), גיבובי הסרה/bounce, dedupe פנימי;
    # הצוות עצמו (בלי סודות) מיוצא בנפרד ב-_export_team (מנהל 749).
    # מצד הלקוח — טוקן הסרה וכתובות של צד שלישי («מספר שגוי»), payload גולמי של ספקים ו-to_addr של טיוטות.
    _BUSINESS_EXPORT_TABLES = (
        ("customers", "SELECT * FROM customers ORDER BY id", _EXPORT_CUSTOMER_HIDE),
        ("invoices", "SELECT * FROM invoices ORDER BY id", frozenset()),
        ("reminders", "SELECT * FROM reminders ORDER BY id", frozenset({"payload"})),
        ("reminder_invoices", "SELECT * FROM reminder_invoices ORDER BY reminder_id", frozenset()),
        ("plans", "SELECT * FROM plans ORDER BY id", frozenset()),
        # מבקר 370 · KKKK: מצב השיחה — הבטחת תשלום (promised + pause_until) וההסדר שהוצע (offered_plan) הם
        # מידע עסקי על החוב (לא סוד/גיבוב) ⇒ מיוצאים. bot_turns = מונה פנימי, נשאר (לא PII).
        ("conversations", "SELECT * FROM conversations ORDER BY customer_id", frozenset()),
        ("messages", "SELECT * FROM messages ORDER BY id", frozenset({"payload"})),
        ("drafts", "SELECT * FROM drafts ORDER BY id", frozenset({"to_addr"})),
        ("dsr", "SELECT * FROM dsr ORDER BY id", frozenset()),
        ("business_settings", "SELECT key, value, updated_at FROM business_settings ORDER BY key", frozenset()),
        ("access_log", "SELECT * FROM access_log ORDER BY id", frozenset()),
        ("audit", "SELECT * FROM audit ORDER BY id", frozenset()),
    )

    def business_export(self, actor: str = "owner") -> dict:
        """ייצוא כל נתוני העסק (בעל העסק בלבד — נאכף ב-API). יומן הביקורת מלא, לא 200 אחרונות."""
        out: dict = {}
        for name, sql, hide in self._BUSINESS_EXPORT_TABLES:
            if not self._table_exists(name):
                out[name] = []
                continue
            out[name] = _redact_rows([{k: r[k] for k in r.keys() if k not in hide} for r in self.db.q(sql)])
        out["users"] = self._export_team()
        self.audit(actor, "business_export", {k: len(v) for k, v in out.items()})
        out["generated_at"] = _iso(self.clock())
        # מבקר 260ℹ️ (גבי משפט): הנוסח הקודם טען ש«פרטי צד שלישי אינם כלולים» — אבל הודעת הזר («מספר שגוי») וסיכום
        # שמצטט אותה כן ב-messages/drafts (חלק מהמאגר של העסק; לא דליפה). מה שבאמת מוסתר: המספר/הכתובת שנחסמו.
        out["note"] = ("ייצוא כל נתוני העסק (תנאי השימוש §9, DPA 4.3). הצוות (users: מזהה, שם, מייל, תפקיד) כלול כדי "
                       "לפענח «user:N» ביומן הביקורת — בלי סיסמאות וקודי אימות. "
                       "לא כלולים: סודות, מפתחות גישה, טוקני הסרה, "
                       "גיבובי רשימת ההסרה, והטלפון/המייל של מי שענה «מספר שגוי». שימו לב: ההודעות עצמן כלולות, "
                       "כולל הודעה של אדם זר שענה «מספר שגוי» וסיכום שמצטט אותה — הן חלק מהמאגר שלכם; "
                       "שמרו את הקובץ בהתאם. רישום הייצוא עצמו נכנס ליומן אחרי הפקת הקובץ.")
        return out

    def _export_team(self) -> list[dict]:
        """מנהל 749 (מבקר 493 CCCCCCCCCC): הצוות בייצוא העסקי — כדי ש«user:N» ביומן הביקורת המיוצא ימופה לאדם.
        allowlist של עמודות (לא denylist כמו בשאר הטבלאות): עמודה חדשה ב-users לא תיוצא מעצמה, כי בטבלה הזו
        יושבים גיבוב הסיסמה, סוד ה-TOTP ומצב הנעילה. כולל עובדים מושבתים (הם מופיעים ביומן). SQL קבוע."""
        if not self._table_exists("users"):
            return []
        has_role = any(c["name"] == "role" for c in self.db.q("PRAGMA table_info(users)"))
        sql = ("SELECT id, email, name, role, active, created_at FROM users ORDER BY id" if has_role else
               "SELECT id, email, name, NULL AS role, active, created_at FROM users ORDER BY id")
        return [{"id": r["id"], "actor": f"user:{r['id']}", "email": r["email"], "name": r["name"],
                 "role": r["role"], "active": bool(r["active"]), "created_at": r["created_at"]}
                for r in self.db.q(sql)]

    def _export_reminders_by_owner(self, customer_id: int, reminders: list[dict]) -> list[dict]:
        """מבקר 240ב🟡: חשבונית שקובץ העביר ללקוח אחר (219א/396, audit `csv_contact_changed`) נושאת איתה תזכורות שנשלחו
        לבעל הפרטים **הקודם** («שלום דנה…») — מידע על צד שלישי בייצוא של הלקוחה החדשה (העיקרון של critic 164).
        בעלות על תזכורת = הלקוח שהחשבונית הייתה רשומה עליו כשהתזכורת נבנתה/יצאה: לפי `upto_reminder` שנרשם במעבר
        (מנהל 405), ובמעבר ישן בלעדיו — לפי זמן השליחה/ההכרעה מול זמן המעבר. תזכורת של הלקוח הקודם יורדת מהייצוא
        של החדש ונכנסת לייצוא של הקודם (זכות העיון שלו — היא נשלחה אליו). SQL קבוע."""
        moves: dict[int, list[dict]] = {}
        for a in self.db.q("SELECT at, detail FROM audit WHERE action='csv_contact_changed' ORDER BY id"):
            try:
                d = jsonsafe.loads(a["detail"] or "{}")
                moves.setdefault(int(d["invoice"]), []).append(
                    {"at": a["at"], "from": int(d["from"]), "upto": d.get("upto_reminder")})
            except (ValueError, KeyError, TypeError):
                continue
        if not moves:
            return reminders
        moved_from_me = [iid for iid, ms in moves.items() if any(m["from"] == customer_id for m in ms)]
        if moved_from_me:
            have = {r["id"] for r in reminders}
            reminders = reminders + [dict(r) for r in self.db.q(
                "SELECT r.id,r.invoice_id,r.step,r.scheduled_for,r.status,r.body,r.sent_at,r.decided_at "
                "FROM reminders r WHERE r.invoice_id IN (SELECT value FROM json_each(?)) ORDER BY r.id",
                (json.dumps(moved_from_me),)) if r["id"] not in have]
            reminders.sort(key=lambda r: r["id"])
        current = {r["id"]: r["customer_id"] for r in self.db.q(
            "SELECT id, customer_id FROM invoices WHERE id IN (SELECT value FROM json_each(?))",
            (json.dumps(sorted({r["invoice_id"] for r in reminders})),))}

        def owner(r: dict) -> int | None:
            when = r["sent_at"] or r["decided_at"] or r["scheduled_for"]
            for m in moves.get(r["invoice_id"], []):
                before = (r["id"] <= m["upto"]) if isinstance(m["upto"], int) else bool(when and when < m["at"])
                if before:
                    return m["from"]
            return current.get(r["invoice_id"])

        return [r for r in reminders if owner(r) == customer_id]

    def purge_closed(self, actor: str = "system") -> dict[str, int]:
        """חוב סגור מעל 90 יום ⇒ ריקון תוכן ההודעות והתממת הלקוח (כשאין לו חוב פתוח),
        אלא אם יש legal hold מתועד. רשימת ההסרה (suppressions, גיבוב בלבד) ו-audit נשארים.
        critic סבב 37: הכול בטרנזקציה אחת — אטומי (אין לקוח חצי-מותמם) ו-commit אחד במקום ~5 לחוב."""
        with self.db.batch():
            inv_n, cust_n, unk = self._purge_rows()
        if inv_n or cust_n or unk:
            # critic סבב 73: הפעלה ידנית (/maintenance/purge) נרשמת עם מי שהפעיל, לא «system»
            self.audit(actor, "retention_purge", {"invoices": inv_n, "customers": cust_n,
                                                     "unknown_messages": unk})
            self.db.scrub()   # critic סבב 24: גם דפים פנויים מלפני secure_delete (DB קיים)
        return {"invoices": inv_n, "customers": cust_n}

    def _purged_customer_key(self, cid: int) -> str:
        """מנהל 424: external_id אחרי התממה. `phone:…`/`email:…` (כולל `|name:…`) ⇒ `purged:<אקראי>`.
        מנהל 425 (מבקר 256🟡): לא גיבוב — sha256 בלי מלח על מרחב הניידים (~10⁸) נסרק בדקות והטלפון חוזר. המפתח
        לא משמש להתאמה (ייבוא עתידי של אותו אדם יוצר לקוח חדש ונקי), ולכן אקראי (128 ביט, ייחודי) מספיק.
        רשימת ההסרה נשמרת בנפרד (גיבוב הכתובת) ולכן הסרה ממשיכה לחול. מפתח `purged:` ישן (גיבוב 64 תווים, 424)
        ⇒ מוחלף גם הוא."""
        row = self.db.one("SELECT external_id FROM customers WHERE id=?", (cid,))
        ext = (row["external_id"] if row else "") or ""
        if not (ext.startswith(("phone:", "email:")) or _is_hashed_purged_key(ext)):
            return ext
        return "purged:" + secrets.token_hex(16)

    def _purge_rows(self) -> tuple[int, int, int]:
        cutoff = _iso(self.clock() - timedelta(days=RETENTION_DAYS))
        now = _iso(self.clock())
        inv_n = cust_n = 0
        # critic 157: ריפוי — חשבונית סגורה בלי closed_at (מסלולי סגירה ישנים) לא נמחקה לעולם.
        # owner_paid_at = מועד מדויק; אחרת «עכשיו» — שמרני: 90 הימים נספרים מהיום, אף פעם לא מחיקה מוקדמת
        # critic 158ב: בלי owner_paid_at — synced_at (הפעם האחרונה שנראתה פתוחה, ≤ מועד הסגירה) לפני «עכשיו»;
        # אחרת סגירה ישנה נספרת כגבייה של השבוע בגרף ובמדדים. מחיקה מוקדמת? לכל היותר מעט לפני 90 יום מהסגירה
        # האמיתית — ר-10 הוא תקרת שמירה, לא רצפה.
        self.db.x("UPDATE invoices SET closed_at=COALESCE(owner_paid_at, synced_at, ?) "
                  "WHERE status='closed' AND closed_at IS NULL AND purged_at IS NULL", (now,))
        for r in self.db.q("SELECT i.id FROM invoices i JOIN customers c ON c.id=i.customer_id "
                           "WHERE i.status='closed' AND i.purged_at IS NULL AND i.closed_at "
                           "IS NOT NULL AND i.closed_at<=? AND c.legal_hold IS NULL", (cutoff,)):
            self.db.x("UPDATE reminders SET body='', payload='[]' WHERE invoice_id=? OR id IN "
                      "(SELECT reminder_id FROM reminder_invoices WHERE invoice_id=?)",
                      (r["id"], r["id"]))
            # critic סבב 28: גם הקוד של הקישור הקצר (/p/) — אחרת הוא חי לנצח אחרי המחיקה
            self.db.x("UPDATE invoices SET purged_at=?, payment_url=NULL, short_code=NULL, contact_name=NULL "
                      "WHERE id=?",
                      (now, r["id"]))
            inv_n += 1
        # מנהל 424: ריפוי — לקוחות שהותממו לפני 424 עם מפתח phone:/email: גלוי (ריקים לגמרי, בלי חשבונית חיה)
        # מנהל 425 (מבקר 256🟡): וגם מפתח 424 מגובב (purged:<64 hex>, הפיך בסריקה) ⇒ אקראי
        for c in self.db.q("SELECT id FROM customers c WHERE purged_at IS NOT NULL AND name IS NULL AND phone IS NULL "
                           "AND email IS NULL AND (external_id LIKE 'phone:%' OR external_id LIKE 'email:%' OR "
                           "(external_id LIKE 'purged:%' AND length(external_id)=?)) AND NOT "
                           "EXISTS (SELECT 1 FROM invoices i WHERE i.customer_id=c.id AND i.purged_at IS NULL)",
                           (_HASHED_PURGED_LEN,)):
            self.db.x("UPDATE customers SET external_id=? WHERE id=?", (self._purged_customer_key(c["id"]), c["id"]))
        for c in self.db.q("SELECT id FROM customers WHERE purged_at IS NULL AND "
                           "legal_hold IS NULL"):
            left = self.db.one("SELECT COUNT(*) n FROM invoices WHERE customer_id=? AND "
                               "purged_at IS NULL", (c["id"],))["n"]
            if left:
                continue
            # מנהל 408 (מבקר 242🟠): לקוח בלי חשבוניות שכל חשבוניותיו עברו בקובץ ללקוח אחר (219א) — מותמם כשכל
            # מה שעבר ממנו כבר נמחק (90 יום מסגירת החוב, אצל מי שזה לא יהיה). אחרת דנה נשארת לתמיד.
            # גבייה סוכן (במקביל ל-408): ובלי פעילות ב-90 הימים האחרונים — לקוח שעוד כותב לא מותמם באמצע שיחה
            if not self.db.one("SELECT 1 FROM invoices WHERE customer_id=?", (c["id"],)) and (
                    not self._moved_away_all_purged(c["id"]) or
                    self.db.one("SELECT 1 FROM messages WHERE customer_id=? AND created_at>?", (c["id"], cutoff))):
                continue
            # critic 158א: כרטיס דחוף פתוח ב«דורש טיפול שלך» ⇒ לא מתממים עכשיו (תקרה: 180 יום מהכרטיס),
            # אחרת בעל העסק רואה כרטיס דחוף ריק (בלי שם, טלפון ותוכן). ה-purge ממשיך אחרי «טופל».
            if self._has_open_card(c["id"]):
                if not self.db.one("SELECT 1 FROM audit WHERE action='purge_deferred_open_card' "
                                   "AND detail=?", (json.dumps({"customer_id": c["id"]}),)):
                    self.audit("system", "purge_deferred_open_card", {"customer_id": c["id"]})
                continue
            # מנהל 615 (מבקר 399 · NNNNN🟠): בקשת עיון/תיקון פתוחה (30 יום מענה לפי החוק) ⇒ לא מתממים עכשיו —
            # אחרת «⬇ ייצוא מידע» ריק, המרשם מציג בקשה בלי לקוח והכרטיס מרוקן. ההתממה ממשיכה אחרי סגירת הבקשה.
            # בקשת מחיקה לא דוחה (ההתממה עונה עליה). תקרה: בקשה שהתקבלה לפני 2×RETENTION_DAYS לא דוחה עוד.
            if self._has_open_dsr(c["id"]):
                if not self.db.one("SELECT 1 FROM audit WHERE action='purge_deferred_open_dsr' "
                                   "AND detail=?", (json.dumps({"customer_id": c["id"]}),)):
                    self.audit("system", "purge_deferred_open_dsr", {"customer_id": c["id"]})
                continue
            self.db.x("UPDATE messages SET body='', payload=NULL WHERE customer_id=?", (c["id"],))
            # QA: גם טיוטות (כתובת יעד + גוף + סיכום לבעל העסק), מצב שיחה וטוקני הסרה
            if self._table_exists("drafts"):
                self.db.x("UPDATE drafts SET to_addr=NULL, body='', owner_summary=NULL, "
                          "owner_actions=NULL WHERE customer_id=?", (c["id"],))
            if self._table_exists("conversations"):
                self.db.x("UPDATE conversations SET offered_plan=NULL WHERE customer_id=?",
                          (c["id"],))
            self.db.x("DELETE FROM link_tokens WHERE customer_id=?", (c["id"],))
            # critic סבב 75: גם יומן ה-dry-run בזיכרון (/outbox) — לפי הכתובות, לפני שמתממים אותן
            self._scrub_sent_log(self.db.one("SELECT phone, email FROM customers WHERE id=?", (c["id"],)))
            self._scrub_shared_card_name(c["id"])
            self._release_bounce_on_purge(c["id"])
            # מנהל 424 (מבקר 255🟠): מפתח לקוח שנגזר מטלפון/מייל (`phone:`/`email:`, ובפיצול גם `|name:`) נשמר
            # גלוי לתמיד ⇒ מוחלף בגיבוב חד-כיווני. מזהה GI/`doc:` אינו פרט קשר ונשאר.
            self.db.x("UPDATE customers SET name=NULL, phone=NULL, email=NULL, blocked_phone=NULL,"
                      " blocked_email=NULL, purged_at=?, external_id=? WHERE id=?",
                      (now, self._purged_customer_key(c["id"]), c["id"]))
            cust_n += 1
        self._close_purged_drafts(now)
        self._close_purged_dsr_deletions(now)
        self._close_purged_cards(now)
        # QA: הודעה משולח לא מוכר (customer_id=NULL) = PII של מי שאינו לקוח ⇒ 90 יום מקבלתה
        unk = self.db.q("SELECT id, intent, needs_owner, payload, created_at FROM messages WHERE customer_id IS NULL "
                        "AND direction='in' AND body<>'' AND created_at<=?", (cutoff,))
        floor = _iso(self.clock() - timedelta(days=2 * RETENTION_DAYS))
        purged_unk = 0
        for m in unk:
            if m["intent"] in _SHARED_CARD_INTENTS:
                # מנהל 307: כרטיס 👥 דחוף פתוח ⇒ לא מרוקנים (כמו 158א, תקרה 180 יום); אחרת — גוף + שמות נמחקים,
                # המזהים נשמרים (בלי שם ⇒ ה-web לא מציע אותו לשיוך; «אף אחד מהם» עדיין עובד)
                if m["intent"] == _SHARED_URGENT_INTENT and m["needs_owner"] and m["created_at"] > floor:
                    continue
                self.db.x("UPDATE messages SET body='', payload=? WHERE id=?",
                          (_scrub_linked_names(m["payload"]), m["id"]))
            else:
                self.db.x("UPDATE messages SET body='', payload=NULL WHERE id=?", (m["id"],))
            purged_unk += 1
        # critic סבב 42 (ℹ️): מפתחות dedupe של webhooks גדלו לנצח. ספק לא שולח retry אחרי 90 יום,
        # ומזהה הודעת מייל יכול לשאת דומיין/שם שולח ⇒ אותו חלון שמירה.
        self.db.x("DELETE FROM webhook_dedupe WHERE at<=?", (cutoff,))
        return inv_n, cust_n, purged_unk

    def _moved_away_all_purged(self, cid: int) -> bool:
        """מנהל 408 (מבקר 242🟠, ר-10): True רק כשמ-cid עברה לפחות חשבונית אחת (audit `csv_contact_changed` from=cid,
        CSV וגם API) וכל החשבוניות שעברו ממנו כבר נמחקו (purged_at) או אינן קיימות. לקוח שמעולם לא היו לו
        חשבוניות — False (ההתנהגות הקודמת נשמרת)."""
        # הכרעת ראש צוות 5.12 (סט QA #27 (2), q27-23): פרטי הלקוח הקודם נשמרים לפי מדיניות השמירה **מההעברה** — לא
        # «כל עוד החוב של מישהו אחר פתוח» (אולי ללא הגבלה). חשבונית שעברה ממנו «סגורה» לגביו כשנמחקה **או** כשההעברה
        # עצמה ישנה מ-RETENTION_DAYS. (פעילות אחרונה שלו ו-legal_hold / כרטיס פתוח נבדקים ב-_purge_rows.)
        cutoff = _iso(self.clock() - timedelta(days=RETENTION_DAYS))
        r = self.db.one("SELECT COUNT(*) n, SUM(CASE WHEN i.id IS NULL OR i.purged_at IS NOT NULL OR a.at<=? "
                        "THEN 1 ELSE 0 END) done FROM audit a LEFT JOIN invoices i ON i.id="
                        "json_extract(CASE WHEN json_valid(a.detail) THEN a.detail END,'$.invoice') "
                        "WHERE a.action='csv_contact_changed' AND "
                        "json_extract(CASE WHEN json_valid(a.detail) THEN a.detail END,'$.from')=?", (cutoff, cid))
        return bool(r["n"]) and r["done"] == r["n"]

    def _open_urgent_shared_cards(self, floor: str):
        return self.db.q("SELECT id, payload FROM messages WHERE customer_id IS NULL AND intent=? AND "
                         "needs_owner=1 AND created_at>?", (_SHARED_URGENT_INTENT, floor))

    def _scrub_shared_card_name(self, customer_id: int) -> None:
        """מנהל 307 (ר-10): לקוח שהותמם — השם שלו נמחק גם מ-payload של כרטיסי «כתובת משותפת» (customer_id=NULL,
        ולכן לא נתפסו בהתממה). המזהה נשאר, כדי שהכרטיס לא יישבר."""
        for m in self.db.q("SELECT id, payload FROM messages WHERE customer_id IS NULL AND intent IN "
                           "(SELECT value FROM json_each(?))", (json.dumps(_SHARED_CARD_INTENTS),)):
            if customer_id in _linked_ids(m["payload"]):
                self.db.x("UPDATE messages SET payload=? WHERE id=?",
                          (_scrub_linked_names(m["payload"], only=customer_id), m["id"]))

    def _has_open_dsr(self, customer_id: int) -> bool:
        """מנהל 615 (מבקר 399 · NNNNN): בקשת עיון/תיקון פתוחה ⇒ ההתממה נדחית (הלקוח זכאי לעיין/לתקן את מה שקיים).
        מחיקה — לא דוחה. תקרה 2×RETENTION_DAYS מקבלת הבקשה, כדי שבקשה שנשכחה לא תשמור PII לעולם."""
        if not self._table_exists("dsr"):
            return False
        floor = _iso(self.clock() - timedelta(days=2 * RETENTION_DAYS))
        return self.db.one("SELECT 1 FROM dsr WHERE customer_id=? AND status='open' AND "
                           "kind IN ('access','correction') AND received_at>?",
                           (customer_id, floor)) is not None

    def _has_open_card(self, customer_id: int) -> bool:
        """critic 158א: כרטיס **דחוף** פתוח (טיוטה escalate='urgent' שבעל העסק עוד לא טיפל בה) ⇒ ההתממה נדחית.
        כרטיס רגיל לא דוחה (אחרת PII נשמר לנצח על כרטיס שנשכח, וזו הפרת ר-10, כמו ב-157). תקרה: כרטיס שנוצר
        לפני יותר מ-2×RETENTION_DAYS לא דוחה עוד, כדי שגם כרטיס דחוף שננטש לא ישמור PII לעולם."""
        if not self._table_exists("drafts"):
            return False
        floor = _iso(self.clock() - timedelta(days=2 * RETENTION_DAYS))
        # critic סבב 159: «טופל» על הכרטיס מאפס רק messages.needs_owner — הטיוטה הדחופה נשארה פתוחה ⇒ ההתממה נדחתה
        # עד התקרה אף שבעל העסק סיים. הכרטיס = ההודעה ב«דורש טיפול»; טיוטה דחופה דוחה רק כל עוד הכרטיס עצמו פתוח.
        # מנהל 307: כרטיס 👥 דחוף פתוח (customer_id=NULL, הלקוח ב-payload) ⇒ גם הוא דוחה — אחרת «שייכו» נכשל
        # («כבר לא קיים») ובעל העסק מאבד את מי שכתב «אני בן 15».
        if any(customer_id in _linked_ids(m["payload"]) for m in self._open_urgent_shared_cards(floor)):
            return True
        return self.db.one(
            "SELECT 1 FROM drafts WHERE customer_id=? AND escalate='urgent' AND "
            "status IN ('pending_approval','needs_owner') AND created_at>? AND EXISTS("
            "SELECT 1 FROM messages WHERE customer_id=? AND needs_owner=1)",
            (customer_id, floor, customer_id)) is not None

    def _release_bounce_on_purge(self, cid: int) -> None:
        """גבי משפט (ר-10, מזעור): סימון bounce (גיבוב מייל) נועד רק לא לשלוח שוב ללקוח **קיים** לכתובת מתה.
        כשהלקוח מותמם אין לו עוד מטרה ⇒ נמחק, אלא אם לקוח חי אחר משתמש באותה כתובת (כתובת משותפת).
        שונה מ-suppressions (הסרה / תלונת ספאם = סירוב לפי 30א) — שם השמירה נמשכת כדי לכבד את הסירוב."""
        if not self._table_exists("email_bounces"):
            return
        c = self.db.one("SELECT email, blocked_email FROM customers WHERE id=?", (cid,))
        for addr in {(a or "").strip().lower() for a in (c["email"], c["blocked_email"]) if a}:
            h = self.addr_hash("email", addr)
            live = [o for o in self.db.q("SELECT email FROM customers WHERE id<>? AND purged_at IS NULL "
                                         "AND email IS NOT NULL", (cid,))
                    if self.addr_hash("email", o["email"]) == h]
            if not live:
                self.db.x("DELETE FROM email_bounces WHERE hash=?", (h,))
                self.db.x("DELETE FROM email_bounce_review WHERE hash=?", (h,))
                self.db.x("DELETE FROM email_policy_streak WHERE hash=?", (h,))

    def _scrub_sent_log(self, cust) -> None:
        """critic סבב 75 (ר-10): רשומות יומן ה-dry-run (`sender.sent`, /outbox) של לקוח שהותמם — נשחרות במקום:
        הנמען, הגוף, הנושא, ה-HTML ובקשת הספק. לא נמחקות, כדי ש-total/sent_mark (מונים לכל חיי התהליך) יישארו נכונים."""
        if not cust:
            return
        mine = {a for a in (normalize_il_phone(cust["phone"] or ""), (cust["email"] or "").strip().lower()) if a}
        if not mine:
            return
        for rec in getattr(self.sender, "sent", []):
            to = str(rec.get("to") or "")
            if (normalize_il_phone(to) or to.strip().lower()) in mine:
                for k in ("to", "body", "subject", "html"):
                    if k in rec:
                        rec[k] = ""
                rec["request"] = {}
                rec["purged"] = True

    def _table_exists(self, name: str) -> bool:
        return self.db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                           (name,)) is not None

    def _owner_note(self, customer_id: int, intent: str, note: str) -> int | None:
        """טקסט חופשי של בעל העסק (יכול להכיל שם/טלפון) נשמר כהודעה של הלקוח — נמחק עם
        הלקוח (ר-10) — ולא ב-audit, שהוא הוספה-בלבד ולא נמחק לעולם."""
        note = (note or "").strip()[:500]
        if not note:
            return None
        return self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,"
                         "needs_owner,created_at) VALUES(?,'note','owner',?,?,0,?)",
                         (customer_id, note, intent, _iso(self.clock())))

    def preview(self, reminder_id: int) -> dict:
        r = self._reminder(reminder_id)
        invs = [self._invoice(i) for i in self.reminder_invoice_ids(reminder_id)] or \
            [self._invoice(r["invoice_id"])]
        # מנהל 603: payload פגום ⇒ תצוגה עם corrupt:true ובלי הודעות (היה 500). השליחה עצמה מבטלת אותה (602).
        parsed = self._reminder_messages(r["payload"])
        msgs = parsed or []
        totals = self.reminder_totals(reminder_id, r["invoice_id"], [i["id"] for i in invs])
        return {"reminder_id": reminder_id, "status": r["status"], "corrupt": parsed is None,
                # מנהל 789: נקטעה והספק סירב ⇒ הכותרת אומרת «לא יצאה». קיים רק כשנכון.
                **({"send_not_sent": True} if self.reminders_cut_refused([r]) else {}),
                # הפעלה 154: תזכורת **מאושרת** שהסכום שלה השתנה במקור לא נבנית מחדש בסנכרון (זה היה מבטל
                # אישור קיים; נבדקת רגע לפני השליחה). עד אז הרשימה הציגה את הסכום החדש והנוסח את הישן, בלי
                # הסבר. הממשק מציג: הנוסח לא יישלח כך, והתזכורת תחזור לאישור עם הסכום המעודכן.
                "amount_drift": self._approved_amount_drift(r, invs, totals["total_text"]),
                # critic סבב 56: הממשק מחזיר אותו באישור (seen_hash) ⇒ מאשרים רק את מה שהוצג
                "body_hash": _sha(r["payload"]),
                "block_reason": r["block_reason"], "template_key": r["template_key"],
                "scheduled_for": r["scheduled_for"],
                "amount_check": [{"number": i["number"], "amount_agorot": i["amount_agorot"],
                                  "usual_agorot": u, "currency": i["currency"]}
                                 for i, u in self._amount_outliers(invs)],
                # הפעלה 133: approve דורש confirm_open לחשבונית מ-CSV; הממשק צריך לדעת להציג את התיבה
                "needs_confirm_open": any(self._unverifiable(i) for i in invs),   # מנהל 495: גם ספק קודם
                # הפעלה 135: `/app/` הציג תזכורת מאוחדת כחשבונית העוגן בלבד (מספר אחד, סכום חלקי)
                "numbers": [i["number"] for i in invs],
                # הכרעת רכז: אילו מהחשבוניות בתזכורת על מועד מוערך (הנפקה+30, לא מועד מהמקור)
                "due_estimated": [i["number"] for i in invs if i["due_estimated"]],
                # מנהל 365: קטין/מצוקה/משפטי מכתובת משותפת שבעל העסק שייך ל«אף אחד מהם» ⇒ סימון באישור
                "shared_warning": self.inbox.released_nobody_warning(invs[0]["customer_id"]),
                # מנהל 543 (הבא של 542): שם הלקוח הושמט מהפנייה כי נתפס במסנן הניסוח ⇒ סימון לבעל העסק
                "name_omitted": self.name_omitted(self._customer_name(invs[0]["customer_id"]), msgs),
                **totals,
                "messages": [self.sender.preview(m) for m in msgs]}

    def _customer_name(self, cid) -> str:
        row = self.db.one("SELECT name FROM customers WHERE id=?", (cid,))
        return (row["name"] if row else "") or ""

    @staticmethod
    def name_omitted(name: str, msgs: list[Message]) -> bool:
        """מנהל 543: build_messages (542) משמיט שם לקוח שנתפס במסנן הניסוח («IKEA ישראל», «משה פרקליט») ושולח
        «שלום,». בעל העסק ראה בתצוגה «שלום,» בלי הסבר. True ⇒ ערוץ שבו השם היה אמור להופיע והוא לא שם.
        שם שהתבנית משמיטה ממילא (ריק / מספר / ממלא-מקום ⇒ clean_client_name ריק; שם פרטי ארוך מ-FIRST_MAX ב-SMS)
        ⇒ False — זו התנהגות התבנית, לא המסנן. ההשוואה מדויקת לתבנית: SMS « {first},» · מייל «שלום {name},»."""
        cn = templates.clean_client_name(name)
        if not cn:
            return False
        first = templates.first_name(cn)
        for m in msgs:
            want = f" {first}," if m.channel == "sms" else f"שלום {cn},"
            if m.channel == "sms" and not first:
                continue
            if want not in (m.body or ""):
                return True
        return False

    def reminder_amount_drift(self, r) -> dict | None:
        """הפעלה 157: אותו פער כמו ב-/preview, לשורה ברשימת התזכורות (`/reminders`). הרשימה ב-/ui סימנה תזכורת
        מאושרת כזו «הסכום התעדכן מהמקור» (שארית מבנייה קודמת) או סתם «מאושרת», בלי רמז שהיא תחזור לאישור."""
        if r["status"] != "approved":
            return None
        ids = self.reminder_invoice_ids(r["id"]) or [r["invoice_id"]]
        return self._approved_amount_drift(
            r, [self._invoice(i) for i in ids],
            self.reminder_totals(r["id"], r["invoice_id"], ids)["total_text"])

    @staticmethod
    def _approved_amount_drift(r, invs: list, now_text: str) -> dict | None:
        """הסכום שעליו נבנה הנוסח המאושר מול הסכום במקור עכשיו. None כשאין פער, כשהתזכורת לא מאושרת
        (ממתינה נבנית מחדש בסנכרון, הפעלה 153), או כשחשבונית נסגרה (מסלול אחר מבטל את התזכורת)."""
        if r["status"] != "approved" or r["amount_agorot"] is None:
            return None
        if any(i["status"] != "open" for i in invs):
            return None
        if sum(i["amount_agorot"] for i in invs) == r["amount_agorot"]:
            return None
        curs = {_cur(i) for i in invs}
        # מטבעות שונים לא מחוברים ⇒ אין «סכום קודם» אחד להציג; הממשק מציג רק את הסכום העדכני
        was = templates.fmt_amount(r["amount_agorot"], curs.pop()) if len(curs) == 1 else None
        return {"was_text": was, "now_text": now_text}

    # ---------- owner decisions ----------
    def approve(self, reminder_id: int, actor: str = "owner", *, confirm_open: bool = False,
                confirm_amount: bool = False, seen_hash: str | None = None) -> dict:
        r = self._reminder(reminder_id)
        if r["status"] != "pending_approval":
            raise _not_pending(r["status"], "approve", self._reminder_who(reminder_id, r["status"]),
                               not_sent=self._cut_not_sent(reminder_id, r["status"]))
        if self._reminder_messages(r["payload"]) is None:
            # מנהל 609: payload פגום ⇒ התצוגה המקדימה מציגה corrupt:true בלי הודעות (603), אבל האישור עבר ⇒ בעל העסק
            # «אישר» הודעה שלא ראה, וריצת השליחה ביטלה אותה בשקט (602). עכשיו: מבוטלת כאן (מותנה במצב), נרשמת ביומן,
            # 409 מוסבר. התכנון הבא בונה תזכורת חדשה מנתונים טריים (כמו 602).
            if self.db.update("UPDATE reminders SET status='cancelled', block_reason='payload_corrupt' "
                              "WHERE id=? AND status='pending_approval'", (reminder_id,)):
                self.audit("system", "reminder_payload_corrupt", {"reminder": reminder_id, "where": "approve"})
            raise ValueError(REMINDER_CORRUPT_HE)
        # critic סבב 56: תזכורת שנבנתה מחדש (סכום השתנה ⇒ amount_changed) חוזרת לאישור **באותו מזהה**. בעל עסק
        # שתצוגה מקדימה ישנה (1,200 ₪) פתוחה אצלו אישר בלחיצה את הנוסח החדש (1,500 ₪) בלי לראות אותו, והוא יצא.
        # seen_hash = הגיבוב של מה שהוצג לו (מ-/preview). שונה מהנוסח הנוכחי ⇒ סירוב, ופותחים מחדש.
        if seen_hash is not None and seen_hash != _sha(r["payload"]):
            raise StalePreview("הנוסח או הסכום השתנו מאז שפתחתם את התצוגה המקדימה. "
                               "פתחו אותה שוב, בדקו ואשרו")
        invs = [self._invoice(i) for i in self.reminder_invoice_ids(reminder_id)] or \
            [self._invoice(r["invoice_id"])]
        if any(self._unverifiable(i) for i in invs) and not confirm_open:
            # review חור 7: ב-CSV אין מקור לרענון ⇒ בעל העסק מאשר במפורש שהסכום עדיין פתוח
            what = "מ-CSV" if any(i["source"] == "csv" for i in invs) else "מהמקור הקודם"   # מנהל 495
            raise ValueError(f"חשבונית {what}: יש לאשר במפורש שהסכום עדיין פתוח (confirm_open). "
                             "האישור תקף 24 שעות")
        if self.business_name_blocked():
            # מנהל 734: תזכורת שנבנתה כשהשם עוד התקבל (לפני 733) — הנוסח שבה נושא את השם הפסול
            raise ValueError(NAME_BLOCK_HE)
        if r["block_reason"] == BIZ_NAME_ACK and not self.business_name_needs_ack():
            self._release_name_ack_holds()   # השם אושר/הוחלף בינתיים
            r = self._reminder(reminder_id)
        if r["block_reason"] in HARD_BLOCKS:
            raise ValueError({"no_contact": source_wording(   # מנהל 520 (מבקר 330 FF): שם המקור של העסק
                                  "אין נייד או מייל תקין ללקוח — יש לעדכן בחשבונית ירוקה", self.s.source_system),
                              "no_payment_link": "אין קישור תשלום מאובטח — יש להגדיר PAYMENT_LINK",
                              "compliance": "הנוסח נחסם במסנן הניסוח (מילה אסורה/ארוך מדי) — "
                                            "יש לתקן את שם העסק או את הנוסח",
                              "no_reply_to": "ללקוח יש רק מייל, ולא הוגדרה כתובת תשובה (Reply-To) "
                                             "לעסק — הגדירו אותה ב-/settings",
                              BIZ_NAME_ACK: "שם העסק נראה כמו פרסומת ועוד לא אושר — אשרו אותו פעם אחת "
                                            "בהגדרות (או החליפו את השם), והתזכורת תשתחרר",
                              NAME_BLOCK: NAME_BLOCK_HE,
                              SENDER_UNVERIFIED: SENDER_UNVERIFIED_HE,
                              }[r["block_reason"]])
        tiny = [i for i in invs if negligible_balance(i["amount_agorot"])]
        if tiny:
            # מנהל 765 (מבקר 340 ZZ): היתרה ירדה לשארית עיגול אחרי שהטיוטה נבנתה (רענון/סנכרון) — לא מאשרים דרישה
            # על אגורות. התכנון הבא מבטל את הטיוטה, מציג כרטיס «יתרה זניחה» ובונה תזכורת על מה שנשאר.
            raise ValueError(f"בחשבונית {tiny[0]['number']} נשארה יתרה זניחה "
                             f"({templates.fmt_amount(tiny[0]['amount_agorot'], tiny[0]['currency'] or 'ILS')}) — "
                             "גבי לא שולחת תזכורת על שארית עיגול. סגרו אותה במערכת החשבוניות או סמנו «שולם»")
        # הפעלה 123: נבדק מחדש על הסכומים של עכשיו (גם אחרי בנייה מחדש, כש-block_reason הוא amount_changed)
        if self._amount_outliers(invs) and not confirm_amount:
            raise ValueError("סכום חריג מאוד מהרגיל ללקוח (אולי נקודה עשרונית במקום הלא נכון?) — "
                             "יש לאשר במפורש שהסכום נכון (confirm_amount)")
        h = _sha(r["payload"])
        # מבקר 275א🟠: UPDATE מותנה במצב שנבדק. היה `WHERE id=?` בלבד ⇒ דחייה של עובדת אחרת שנכנסה בין הבדיקה
        # לעדכון נדרסה (שתיהן 200, התזכורת approved ונשלחת). עכשיו ההחלטה השנייה מקבלת 409 לפי המצב החדש.
        if not self.db.update("UPDATE reminders SET status='approved', decided_at=?, approved_hash=?, "
                              "approved_version=?, approved_by=?, body_hash=? "
                              "WHERE id=? AND status='pending_approval'",
                              (_iso(self.clock()), h, r["template_version"] or templates.template_version(),
                               actor, h, reminder_id)):
            raise self._not_pending_now(reminder_id, "approve")
        cid = self._invoice(r["invoice_id"])["customer_id"]
        self.db.x("UPDATE customers SET approved_first=1 WHERE id=?", (cid,))
        # ר-12: מי אישר, מתי, איזו גרסת נוסח ואיזה גוף בדיוק (גיבוב)
        self.audit(actor, "approve", {"reminder": reminder_id, "body_sha256": h,
                                      "template_version": r["template_version"],
                                      "confirm_open": bool(confirm_open),
                                      "confirm_amount": bool(confirm_amount)})
        if confirm_amount:   # מנהל 772: בעל העסק אישר במפורש שהסכום נכון ⇒ כרטיס «סכום חריג» יורד
            self._remember_amount_confirm(invs, actor)   # הכרעת Grok 21.12: נזכר לחשבונית ולסכום הזה
            for i in invs:
                self._resolve_amount_check_cards(i["id"], confirmed=True)
        return dict(self._reminder(reminder_id))

    def _reminder_who(self, reminder_id: int, status: str):
        """מנהל 456 (מבקר 280ℹ️ — 275 חלקי): מי הכריע על התזכורת ומתי, מתוך היומן (approve/reject האחרון).
        רק למצבים שאדם הכריע בהם (אושרה/נדחתה); בוטלה/הוחלפה = מערכת ⇒ בלי ייחוס."""
        if status in _APPROVED_STATES:
            act = "approve"
        elif status == "rejected":
            act = "reject"
        else:
            return None
        row = self.db.one("SELECT at, actor FROM audit WHERE action=? AND "
                          "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.reminder')=? "
                          "ORDER BY id DESC LIMIT 1", (act, reminder_id))
        return (lambda he: self.already_decided_he(he, row)) if row else None

    def _not_pending_now(self, reminder_id: int, action: str) -> ValueError:
        st = self._reminder(reminder_id)["status"]
        return _not_pending(st, action, self._reminder_who(reminder_id, st),
                            not_sent=self._cut_not_sent(reminder_id, st))

    def _cut_not_sent(self, reminder_id: int, status: str) -> bool:
        return status == "send_unknown" and bool(self.send_cut_not_sent([f"sendunk:{reminder_id}"]))

    def reject(self, reminder_id: int, actor: str = "owner") -> dict:
        r = self._reminder(reminder_id)
        if r["status"] not in ACTIVE:
            raise _not_pending(r["status"], "reject", self._reminder_who(reminder_id, r["status"]),
                               not_sent=self._cut_not_sent(reminder_id, r["status"]))
        if not self.db.update("UPDATE reminders SET status='rejected', decided_at=? WHERE id=? AND status=?",
                              (_iso(self.clock()), reminder_id, r["status"])):   # מבקר 275א🟠
            raise self._not_pending_now(reminder_id, "reject")
        self.audit(actor, "reject", {"reminder": reminder_id})
        return dict(self._reminder(reminder_id))

    # ---------- dispatch (dry-run) ----------
    def dispatch_hold(self) -> str | None:
        """מנהל 444 (מבקר 271ℹ️): למה dispatch לא שולח עכשיו כלום — אותו סדר כמו `gate`
        (restore_hold ⇒ trial_expired ⇒ outside_window). None ⇒ חלון פתוח."""
        if restore_guard.active(self.db):
            return "restore_hold"
        if not self.trial()["active"]:
            return "trial_expired"
        if not self.policy.can_send_at(self.clock()):
            return "outside_window"
        return None

    def dispatch(self) -> list[dict]:
        now = self.clock()
        out: list[dict] = []
        self._flush_urgent_owner_email()   # critic סבב 102: לפני חלון השליחה — התראה לבעלים לא תלויה בשעות הלקוח
        self.check_sms_outage()            # מבקר 422: גם מחוץ לחלון — השבתה שהתחילה ב-19:30 מתריעה ב-20:30
        if not self.policy.can_send_at(now) or not self.trial()["active"] or restore_guard.active(self.db):
            return out   # critic 175: אחרי שחזור — התזכורות והתשובות המאושרות ממתינות (לא מבוטלות) עד החידוש
        # critic סבב 13: ה-cron היחיד במפרט הוא dispatch. תשובות והצעות פריסה שבעל העסק אישר מחוץ
        # לחלון חיכו ל-/conversation/flush ידני, כלומר בפועל לא יצאו לעולם. עכשיו גם הן יוצאות כאן,
        # דרך אותו שער שליחה (הסרה, שעות, שבת וחג, ניסיון).
        self.inbox.flush()
        self._recover_stuck_sends(now)
        self._recover_stuck_plans(now)
        self.inbox._recover_stuck_assigns()
        rows = self.db.q("SELECT * FROM reminders WHERE status='approved' AND scheduled_for<=? "
                         "ORDER BY scheduled_for", (_iso(now),))
        # critic סבב 66: מרווח 72 השעות לפי **כתובת**, לא רק לפי רשומת לקוח (כמו ההסרה וההחזקה). שני לקוחות על
        # אותו נייד קיבלו שני SMS גבייה באותה שנייה. מפה כתובת ⇒ השליחה האחרונה אליה, מתעדכנת תוך כדי הסבב.
        last_by_contact: dict[tuple[str, str], datetime] = {}
        for c in self.db.q("SELECT phone, email, last_sent_at FROM customers WHERE last_sent_at IS NOT NULL"):
            t = _dt(c["last_sent_at"])
            for k in self._contacts_of(c):
                if t and (k not in last_by_contact or t > last_by_contact[k]):
                    last_by_contact[k] = t
        # מבקר סבב 170: שליפת הקבלות לרענון פעם אחת לריצה (לא N×עמודים); בלי batch ⇒ כמו קודם
        batch = getattr(self.gi, "receipt_batch", None)
        with batch() if callable(batch) else contextlib.nullcontext():
            for r in rows:
                # ר-12: אושר בדיוק הגוף הזה ובגרסת הנוסח הנוכחית? אחרת האישור בטל
                if r["approved_hash"] != _sha(r["payload"]) or \
                        (r["approved_version"] or "") != templates.template_version():
                    self._invalidate(r, "approval_invalidated")
                    continue
                if self.business_name_blocked():
                    # מנהל 734: אושרה כשהשם עוד התקבל ⇒ לא יוצאת. חסימה קשה (HARD_BLOCKS), לא «לאשר מחדש»
                    self._invalidate(r, NAME_BLOCK)
                    continue
                # critic סבב 31: אישור שחיכה (סוף ניסיון/חסימה) יצא 22 יום אחר כך, עם כל התור באותו בוקר.
                # תקף APPROVAL_VALID_DAYS מהמאוחר מבין האישור והמועד המתוכנן (אישור מראש לעתיד נשמר).
                anchor = max(d for d in (_dt(r["decided_at"]), _dt(r["scheduled_for"])) if d is not None)
                if now - anchor > timedelta(days=APPROVAL_VALID_DAYS):
                    self._invalidate(r, "approval_expired")
                    continue
                # ר-4: רענון מהמקור לפני כל שליחה; כשל ⇒ לא שולחים
                fresh = self._refresh_before_send(r)
                if fresh != "ok":
                    continue
                r = self._reminder(r["id"])
                inv = self._invoice(r["invoice_id"])
                cust = self.db.one("SELECT * FROM customers WHERE id=?", (inv["customer_id"],))
                reason = self._customer_block(cust["id"])
                if reason:
                    # מנהל 477: מותנה ב-approved — ריצה מקבילה שכבר תפסה (sending) לא מסומנת «בוטלה» באמצע שליחה
                    self.db.x("UPDATE reminders SET status='cancelled', block_reason=? "
                              "WHERE id=? AND status='approved'", (reason, r["id"]))
                    continue
                if not gap_ok(_dt(cust["last_sent_at"]), now):
                    continue  # ננסה בסבב הבא
                shared = [last_by_contact[k] for k in self._contacts_of(cust) if k in last_by_contact]
                if shared and not gap_ok(max(shared), now):
                    continue  # critic סבב 66: אותה כתובת קיבלה תזכורת (של לקוח אחר) לפני פחות מ-72 שעות
                msgs = self._reminder_messages(r["payload"])
                if msgs is None:
                    # מנהל 602: payload פגום ⇒ התזכורת מבוטלת (מותנה ב-approved) ונרשמת ביומן; התכנון הבא יוצר חדשה
                    # מנתונים טריים. קודם: חריגה ⇒ כל ריצת השליחה נפלה ⇒ אף תזכורת אחרת לא יצאה.
                    if self.db.update("UPDATE reminders SET status='cancelled', block_reason='payload_corrupt' "
                                      "WHERE id=? AND status='approved'", (r["id"],)):
                        self.audit("system", "reminder_payload_corrupt", {"reminder": r["id"]})
                    continue
                if not self._claim_reminder(r["id"]):
                    continue   # critic סבב 39: ריצה אחרת כבר תפסה אותה (אין שליחה כפולה במקביל)
                ids = []
                failed = False
                maybe_pend: list[int] = []   # מבקר 572: timeout ⇒ ייתכן שיצאה
                gated: set[str] = set()
                stopped = None
                for n, msg in enumerate(msgs):
                    if n:
                        # מבקר 277ℹ️: בין ה-SMS למייל של אותה תזכורת — שורת לקוח טרייה. «הסר אותי»/«שולם»/השהיה
                        # שהגיעו אחרי שההודעה הראשונה יצאה עוצרים את השאר (gate רואה opted_out עדכני).
                        cust = self.db.one("SELECT * FROM customers WHERE id=?", (cust["id"],))
                        stopped = stopped or self._midsend_block(r, cust["id"])
                        if stopped:
                            gated.add(stopped)
                            continue
                    why = self.gate(cust, msg.channel, msg.to)
                    if why:
                        gated.add(why)
                        continue
                    pend = self._log_out_begin(cust["id"], msg, now, f"sendref:r{r['id']}")
                    try:
                        mid = self.sender.send(msg)
                    except IntegrationError as e:
                        # כל ספקי הערוץ נכשלו (019 ⇒ InforU) ⇒ לא מסמנים "נשלח" ⇒ ננסה בסבב הבא
                        if getattr(e, "maybe_sent", False):
                            maybe_pend.append(pend)   # מבקר 572: שורת ה«בדרך» נשמרת לפירוט בכרטיס
                        else:
                            self._log_out_abort(pend)
                        self.note_sms_failure(e)
                        self.audit("system", "send_failed", {"reminder": r["id"],
                                                             "channel": msg.channel,
                                                             "error": owner_safe(str(e))[:300]})
                        failed = True
                        continue
                    ids.append(mid)
                    self._log_out(cust["id"], msg, mid, now, pend)
                if failed and not ids and maybe_pend:
                    # מבקר 572 · UUUUUUUUUUUU: timeout («ייתכן שנשלח») ⇒ לא משחררים ל-approved (הסבב הבא היה שולח
                    # שוב — כפילות ללקוח) אלא send_unknown + כרטיס «לא תישלח שוב אוטומטית», כמו _recover_stuck_sends.
                    if self.db.update("UPDATE reminders SET status='send_unknown' WHERE id=? AND status='sending'",
                                      (r["id"],)) == 1:
                        self._open_send_unknown_card(r["id"], now)
                    continue
                for pend_id in maybe_pend:
                    self._log_out_abort(pend_id)   # הודעה אחרת של אותה תזכורת יצאה בוודאות ⇒ נספרת כנשלחה
                if failed and not ids:
                    # שום הודעה לא יצאה ⇒ משחררים את התפיסה, וננסה בסבב הבא.
                    # מנהל 471: מותנה ב-sending. אם בינתיים _recover_stuck_sends סימן send_unknown ופתח לבעל העסק
                    # כרטיס «לא תישלח שוב אוטומטית, בדקו לפני שליחה ידנית» — לא מחזירים ל-approved (אחרת הסבב הבא
                    # שולח אוטומטית בזמן שבעל העסק אולי כבר שלח ידנית ⇒ כפילות ללקוח). ההבטחה בכרטיס נשמרת.
                    if not self.db.update("UPDATE reminders SET status='approved', claimed_at=NULL "
                                          "WHERE id=? AND status='sending'", (r["id"],)):
                        cur = self.db.one("SELECT status FROM reminders WHERE id=?", (r["id"],))
                        self.audit("system", "send_release_skipped",
                                   {"reminder": r["id"], "status": cur["status"] if cur else None})
                        if cur and cur["status"] == "send_unknown":
                            # מנהל 777 (מבקר 516 · PPPPPPPPPP): הכרטיס שנפתח בזמן הקריאה האיטית טוען «נמסר לספק»;
                            # הספק סירב לכל ההודעות ⇒ שום דבר לא יצא ⇒ הכרטיס אומר את זה (התזכורת נשארת send_unknown).
                            inv = self._invoice(r["invoice_id"])
                            self._send_cut_card_refused(
                                f"sendunk:{r['id']}", f"sendref:r{r['id']}",
                                f"שליחת תזכורת לחשבונית {inv['number'] if inv else ''} נקטעה באמצע, "
                                + SEND_CUT_REFUSED_HE, {"reminder": r["id"]})
                    continue
                if stopped and ids:
                    self.audit("system", "dispatch_stopped_midway", {"reminder": r["id"], "reason": stopped,
                                                                     "sent": len(ids)})
                if not ids and SENDER_UNVERIFIED in gated and gated <= {SENDER_UNVERIFIED, "email_bounced"} \
                        and not stopped:
                    # R5/H3: אושרה כ-SMS כשהשם עוד היה מאומת ⇒ נבנית מחדש (מייל אם יש, אחרת המתנה) וחוזרת לאישור —
                    # ערוץ אחר = נוסח אחר, ולא שולחים נוסח שבעל העסק לא ראה (ר-12)
                    cur = self._reminder(r["id"])
                    invs = [self._invoice(i) for i in self.reminder_invoice_ids(r["id"])] or \
                        [self._invoice(r["invoice_id"])]
                    if cur and cur["status"] == "sending":
                        self._rebuild_for_amount(cur, invs, why=SENDER_FALLBACK)
                    self._sync_sender_holds()
                    continue
                if not ids:
                    # critic 188: כל הערוצים נחסמו רק בגלל מייל שחזר ⇒ סיבה מדויקת (לא «ביקש הסרה»)
                    why = "email_bounced" if gated == {"email_bounced"} else (stopped or "opted_out")
                    was_unknown = self.db.one("SELECT 1 FROM reminders WHERE id=? AND status='send_unknown'",
                                              (r["id"],)) is not None
                    self.db.x("UPDATE reminders SET status='cancelled', block_reason=? "   # מנהל 477: רק מהתפיסה שלנו
                              "WHERE id=? AND status IN ('sending','send_unknown')", (why, r["id"]))
                    if was_unknown:
                        # מנהל 471: שום הודעה לא יצאה והתזכורת בוטלה (הסרה/השהיה/מייל חוזר) ⇒ כרטיס «נקטעה… לפני
                        # שליחה ידנית» מזמין את בעל העסק לשלוח ידנית ללקוח שביקש הסרה. הכרטיס יורד.
                        self._resolve_send_unknown_card(f"sendunk:{r['id']}", {"reminder": r["id"]})
                    continue
                was_unknown = self.db.one("SELECT 1 FROM reminders WHERE id=? AND status='send_unknown'",
                                          (r["id"],)) is not None
                self.db.x("UPDATE reminders SET status='sent_dry_run', sent_at=?, message_id=?, "
                          "payload=?, body=? WHERE id=?",
                          (_iso(now), ",".join(ids), redact_tokens(r["payload"]),
                           redact_tokens(r["body"]), r["id"]))
                if was_unknown:
                    # מנהל 469: נתקעה ⇒ _recover_stuck_sends סימן send_unknown + כרטיס «נקטעה» ⇒ ואז הסתיימה
                    # בהצלחה. הכרטיס יורד (אחרת בעל העסק בודק/שולח ידנית תזכורת שכבר יצאה)
                    self._resolve_send_unknown_card(f"sendunk:{r['id']}", {"reminder": r["id"]})
                self.db.x("UPDATE customers SET last_sent_at=? WHERE id=?", (_iso(now), cust["id"]))
                for k in self._contacts_of(cust):
                    last_by_contact[k] = now
                out.append({"reminder_id": r["id"], "message_ids": ids, "dry_run": True})
        if out:
            self.audit("system", "dispatch_dry_run", {"count": len(out)})
        return out

    CLAIM_STALE = timedelta(minutes=30)

    # ---------- מבקר 422: השבתה של כל ספקי ה-SMS (019 + InforU) ----------
    # היה: כל שליחה נכשלה, נרשם send_failed ב-audit וננסה בסבב הבא — 30 שעות בלי שבעל העסק ידע. עכשיו: כשל ברמת
    # הספק (IntegrationError.sms_provider_outage) נרשם; השבתה = כשלים כאלה מאז ה-SMS האחרון שיצא בהצלחה. מעל
    # SMS_OUTAGE_ALERT ⇒ כרטיס לבעל העסק (needs_owner, באנר בדשבורד) + מייל — ערוץ שאינו SMS — פעם אחת להשבתה.
    # SMS שיוצא בהצלחה ⇒ ההשבתה הסתיימה, הכרטיס יורד. דחייה של נמען (מספר לא נייד) לא נספרת.
    SMS_OUTAGE_ALERT = timedelta(hours=1)
    SMS_OUTAGE_INTENT = "sms_outage"

    def note_sms_failure(self, e: Exception) -> None:
        if getattr(e, "sms_provider_outage", False):
            d = {"error": owner_safe(str(e))[:300]}
            log_sms.warning("sms_providers_failed: %s", internal_error(e)[:500])
            if getattr(e, "sms_account_blocked", False):
                d["account"] = True   # מבקר 424 HHHHHHH ⇒ התראה מהכשל הראשון (sms_outage)
                from .integrations.sms import sms_sender_error
                if sms_sender_error(internal_error(e)):
                    d["sender"] = True   # R5/H3: הספק דחה את שם השולח ⇒ sender_status «נכשל» (חוסם כמו pending)
                    self._note_sender_rejected()
            self.audit("system", "sms_providers_failed", d)

    def sms_outage(self) -> dict | None:
        """השבתה פעילה: כשלים ברמת הספק מאז ה-SMS האחרון שיצא. None ⇒ אין."""
        last_ok = self.db.one("SELECT MAX(created_at) m FROM messages WHERE direction='out' AND channel='sms'")["m"]
        row = self.db.one("SELECT MIN(at) since, MAX(at) last, COUNT(*) n FROM audit "
                          "WHERE action='sms_providers_failed' AND at>?", (last_ok or "",))
        if not row["n"]:
            return None
        hours = (self.clock() - _dt(row["since"])).total_seconds() / 3600
        alerted = self.db.one("SELECT 1 FROM messages WHERE message_id=?",
                              (f"{self.SMS_OUTAGE_INTENT}:{row['since']}",)) is not None
        # מבקר 424 HHHHHHH: דחייה ברמת החשבון (הרשאה/יתרה/שם שולח) לא תחלוף לבד ⇒ אין טעם לחכות שעה
        account = self.db.one("SELECT 1 FROM audit WHERE action='sms_providers_failed' AND at>? "
                              "AND detail LIKE '%\"account\": true%'", (last_ok or "",)) is not None
        return {"since": row["since"], "last_failure": row["last"], "failures": row["n"],
                "hours": round(hours, 1),
                "over_threshold": account or hours * 3600 >= self.SMS_OUTAGE_ALERT.total_seconds(),
                "alerted": alerted, "account": account}

    def check_sms_outage(self) -> str | None:
        """נקרא מ-dispatch (ה-cron). מחזיר alerted / resolved / None."""
        o = self.sms_outage()
        if o is None:
            if self.db.update("UPDATE messages SET needs_owner=0 WHERE intent=? AND needs_owner=1",
                              (self.SMS_OUTAGE_INTENT,)):
                self.audit("system", "sms_outage_resolved", None)
                return "resolved"
            return None
        if not o["over_threshold"] or o["alerted"]:
            return None
        since = _dt(o["since"]).astimezone(TZ)
        if o.get("account"):
            body = (f"ה-SMS לא יוצאים: ספק ה-SMS דחה את החשבון מאז {since:%d.%m %H:%M} ({o['failures']} ניסיונות) — "
                    "כנראה יתרה שנגמרה, סיסמה/מפתח שפג תוקפם, או שם שולח שלא מאושר. זה לא יסתדר לבד: בדקו את "
                    "חשבון ה-SMS או פנו לספק. התזכורות שאישרתם ממתינות ויֵצאו כשהחשבון יחזור לפעול. מיילים "
                    "ממשיכים לצאת כרגיל.")
        else:
            # הכרעת ראש צוות 8.12: בלי שמות ספקים בהודעות לבעל העסק — «ספק ה-SMS» / «ערוץ הגיבוי»
            body = (f"ה-SMS לא יוצאים: ספק ה-SMS וגם ערוץ הגיבוי נכשלים מאז {since:%d.%m %H:%M} "
                    f"({o['failures']} ניסיונות). התזכורות שאישרתם לא נשלחות ב-SMS וממתינות — הן ייצאו לבד כשהשירות "
                    "יחזור. מיילים ממשיכים לצאת כרגיל. אם זה נמשך — בדקו את חשבון ה-SMS (יתרה/הרשאה) או פנו לספק.")
        mid = f"{self.SMS_OUTAGE_INTENT}:{o['since']}"
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(NULL,'system','owner',?,?,1,?,?)",
                  (body, self.SMS_OUTAGE_INTENT, mid, _iso(self.clock())))
        to = clean_email(self.s.email_reply_to or "")
        mail = "skipped"
        if valid_email(to) and getattr(self.sender, "email", None) is not None:
            try:
                what = "חשבון ה-SMS חסום" if o.get("account") else "ה-SMS לא יוצאים"
                self.sender.send_owner(Message("email", to, f"שלום,\n\n{body}\n\nגבי",
                                               subject=f"גבי: {what} ({self.s.business_name})"))
                mail = "sent"
            except IntegrationError as e:
                mail = "failed"
                self.audit("system", "sms_outage_email_failed", {"error": _audit_err(e)})
        self.audit("system", "sms_outage_alert", {"since": o["since"], "failures": o["failures"], "email": mail,
                                                  "account": bool(o.get("account"))})
        return "alerted"

    def _resolve_send_unknown_card(self, card_mid: str, ref: dict) -> None:
        """מנהל 469: שליחה שסומנה send_unknown («נקטעה, ייתכן שיצאה») חזרה בהצלחה ⇒ כרטיס הבדיקה לבעל העסק
        מיותר. מוריד אותו (מותנה — רק אם עדיין פתוח) ומתעד; בלי PII."""
        n = self.db.update("UPDATE messages SET needs_owner=0 WHERE message_id=? AND intent='send_unknown' "
                           "AND needs_owner=1", (card_mid,))
        self.audit("system", "send_unknown_resolved", {**ref, "card_closed": n})

    # מנהל 778: סימון על הכרטיס עצמו (payload) — «הספק סירב, ההודעה לא יצאה». ממנו נגזרים הרמזים הקצרים
    # (טבלת החשבוניות, כותרת הכרטיס, סירוב לאישור חוזר), שהמשיכו לשלוח את בעל העסק ליומנים אחרי הסירוב.
    SEND_CUT_NOT_SENT_PAYLOAD = '{"not_sent": true}'

    def send_cut_not_sent(self, card_mids) -> set[str]:
        """מנהל 778: אילו מכרטיסי «שליחה נקטעה» (לפי message_id) מסומנים «הספק סירב — לא יצאה». הסימון נשאר
        גם אחרי «טופל». שאילתה אחת (json_each, בלי SQL דינמי)."""
        mids = sorted({m for m in card_mids if m})
        if not mids:
            return set()
        return {r["message_id"] for r in self.db.q(
            "SELECT message_id FROM messages WHERE intent='send_unknown' AND payload=? "
            "AND message_id IN (SELECT value FROM json_each(?))", (self.SEND_CUT_NOT_SENT_PAYLOAD, json.dumps(mids)))}

    # גבי עיצוב 20.12 (מבקר 333ℹ️, חלק העיצוב): הלקוח הבטיח «אשלם עד שישי», שישי עבר בלי תשלום ⇒ ההשהיה פגה
    # (`pause_expired`, was=promise:until=…) והתזכורת הבאה היא תזכורת רגילה שלא מזכירה את ההבטחה. כאן רק **אות לבעל
    # העסק**: תאריך ההבטחה, לתזכורת שממתינה/מאושרת, כשהשחרור האחרון של הלקוח היה הבטחה ומאז לא יצאה אליו אף תזכורת.
    # הנוסח ללקוח לא משתנה (הצעת המוצר ממתינה). נבנה **בתוך** השאילתה הראשית של `/reminders` (מעבר אחד על audit,
    # בלי שאילתה נוספת — תקציב השאילתות של הרשימה, test_reminders_batched). audit פגום ⇒ json_valid מדלג (מנהל 601).
    # {cust} = עמודת מזהה הלקוח בשאילתה המארחת; `r` = התזכורת. SQLite: עמודה חשופה עם MAX ⇒ מאותה שורה.
    PROMISE_LAPSED_JOIN = (
        " LEFT JOIN (SELECT json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer') lp_c, "
        "MAX(at) lp_at, json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.was') lp_was, "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.kept') lp_kept FROM audit "
        "WHERE action='pause_expired' GROUP BY lp_c) lp ON lp.lp_c={cust}")
    PROMISE_LAPSED_COL = (
        "CASE WHEN r.status IN ('pending_approval','approved') AND lp.lp_at IS NOT NULL "
        # מבקר 760: הבטחה חלקית שקוימה (שולם לפחות הסכום שהובטח) ⇒ אין «הבטחה שפגה»
        "AND COALESCE(lp.lp_kept,0)=0 "
        # QA 21.12 (c72b7dc5): רק לחוב שבו ההבטחה נשברה — (א) באפיזודת החוב הנוכחית (episode_since לפני הפקיעה), וגם
        # (ב) עדיין פתוחה חשבונית שכבר קיבלה תזכורת לפני הפקיעה — כלומר הייתה בחוב שעליו הובטח. חוב ששולם ⇒ חשבונית
        # חדשה מתחילה נקי, גם כשהתשלום והחשבונית החדשה הגיעו לפני סבב תכנון שמאפס את האפיזודה (לא לפי תאריך הנפקה:
        # יש חשבוניות בתאריך אחורה). הבטחה בלי תזכורת קודמת ⇒ בלי אות (שמרני: לא מאשימים בלי בסיס).
        "AND EXISTS (SELECT 1 FROM customers lc WHERE lc.id=lp.lp_c AND lc.episode_since IS NOT NULL "
        "AND lc.episode_since<=lp.lp_at) "
        "AND EXISTS (SELECT 1 FROM invoices li JOIN reminder_invoices lx ON lx.invoice_id=li.id "
        "JOIN reminders lr ON lr.id=lx.reminder_id WHERE li.customer_id=lp.lp_c AND li.status='open' "
        "AND lr.sent_at IS NOT NULL AND lr.sent_at<lp.lp_at) AND NOT EXISTS "
        "(SELECT 1 FROM reminders r2 JOIN invoices i2 ON i2.id=r2.invoice_id WHERE i2.customer_id=lp.lp_c "
        "AND r2.sent_at IS NOT NULL AND r2.sent_at>=lp.lp_at) THEN lp.lp_was END lp_was, lp.lp_c lp_cust")

    # גבי עיצוב 23.12 (משפט 23.12 §6, «מומלץ — עיצוב»): «שילמתי לחשבון שגוי» ⇒ השהיה קצרה, ואחריה התזכורות חוזרות.
    # כדי שאישור מרוכז לא יהיה עיוור — התזכורת **הבאה** (ממתינה/מאושרת, אחרי הטענה, לפני שיצאה ללקוח תזכורת נוספת,
    # באפיזודת החוב הנוכחית) מסומנת `wrong_account_claim` = יום הטענה. בתוך השאילתה הראשית (תקציב השאילתות).
    WRONG_ACCOUNT_JOIN = (
        " LEFT JOIN (SELECT customer_id wa_c, MAX(created_at) wa_at FROM drafts "
        "WHERE tags LIKE '%\"paid_wrong_account\"%' GROUP BY customer_id) wa ON wa.wa_c={cust}")
    WRONG_ACCOUNT_COL = (
        "CASE WHEN r.status IN ('pending_approval','approved') AND wa.wa_at IS NOT NULL "
        "AND EXISTS (SELECT 1 FROM customers wc WHERE wc.id=wa.wa_c AND wc.episode_since IS NOT NULL "
        "AND wc.episode_since<=wa.wa_at) AND NOT EXISTS (SELECT 1 FROM reminders r3 JOIN invoices i3 "
        "ON i3.id=r3.invoice_id WHERE i3.customer_id=wa.wa_c AND r3.sent_at IS NOT NULL AND r3.sent_at>wa.wa_at) "
        "THEN substr(wa.wa_at,1,10) END wa_claim")

    def promise_said_many(self, rows) -> dict[tuple[int, str], str]:
        """התאריך שנאמר בלבד (ראו `promise_said_info_many`)."""
        return {k: v["said"] for k, v in self.promise_said_info_many(rows).items() if v["said"]}

    def promise_said_info_many(self, rows) -> dict[tuple[int, str], dict]:
        """גבי עיצוב 23.12 (מבקר 760 בצד הבעלים): כמו למטה, ובנוסף `amount` — הסכום החלקי שהובטח (audit
        `promise_said.amount`), כדי שהצ׳יפ 💔 לא ירמוז שהובטחה כל היתרה. אותה שאילתה אחת (test_reminders_batched).
        גבי עיצוב 22.12 (מבקר 741/743 בצד הבעלים): לשורות `/reminders` עם הבטחה שפגה — התאריך **שהלקוח/ה נקב/ה**
        (audit `promise_said`), לפי (לקוח, until). סוף-ההשהיה (`promise_lapsed`) הוא התאריך+1 או תקרה/ברירת-מחדל, ולכן
        לבעלים מציגים את מה שנאמר, כמו בנוסח ללקוח (`promise_said_for`). שאילתה אחת, ורק כשיש שורה כזו."""
        want = {(r["lp_cust"], lapsed) for r in rows if (lapsed := self.promise_lapsed_of(r))}
        if not want:
            return {}
        cids = sorted({c for c, _ in want})
        out: dict[tuple[int, str], dict] = {}
        last: dict[int, tuple] = {}
        # SQL קבוע (test_no_dynamic_sql): רשימת הלקוחות כפרמטר JSON יחיד ⇒ json_each
        for a in self.db.q(
                "SELECT json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer') c, "
                "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.until') u, "
                "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.said') s, "
                "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.amount') a FROM audit "
                "WHERE action='promise_said' AND json_extract(CASE WHEN json_valid(detail) THEN detail END,"
                "'$.customer') IN (SELECT value FROM json_each(?)) ORDER BY id", (json.dumps(cids),)):
            last[a["c"]] = (a["u"], a["s"], a["a"])
        # מבקר 752: ההבטחה **האחרונה** של הלקוח/ה קובעת — כמו `promise_said_for` (הבטחה מאוחרת בלי תאריך מבטלת)
        for c, lapsed in want:
            u, s, amt = last.get(c, (None, None, None))
            if u != lapsed:
                continue
            said = s if isinstance(s, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else None
            amount = amt if isinstance(amt, int) and not isinstance(amt, bool) and amt > 0 else None
            if said or amount:
                out[(c, lapsed)] = {"said": said, "amount": amount}
        return out

    # מבקר 333 · הכרעת Grok 21.12 (הנוסח ללקוח): **אותו תנאי** של `PROMISE_LAPSED_COL`, ללקוח אחד, בזמן בניית
    # התזכורת (בלי התנאי על מצב התזכורת — היא עוד לא קיימת). SQL קבוע (S608): אותם קטעים מילוליים.
    _PROMISE_LAPSED_CUST_SQL = (
        "SELECT CASE WHEN lp.lp_at IS NOT NULL AND COALESCE(lp.lp_kept,0)=0 "
        "AND EXISTS (SELECT 1 FROM customers lc WHERE lc.id=lp.lp_c AND lc.episode_since IS NOT NULL "
        "AND lc.episode_since<=lp.lp_at) "
        "AND EXISTS (SELECT 1 FROM invoices li JOIN reminder_invoices lx ON lx.invoice_id=li.id "
        "JOIN reminders lr ON lr.id=lx.reminder_id WHERE li.customer_id=lp.lp_c AND li.status='open' "
        "AND lr.sent_at IS NOT NULL AND lr.sent_at<lp.lp_at) AND NOT EXISTS "
        "(SELECT 1 FROM reminders r2 JOIN invoices i2 ON i2.id=r2.invoice_id WHERE i2.customer_id=lp.lp_c "
        "AND r2.sent_at IS NOT NULL AND r2.sent_at>=lp.lp_at) THEN lp.lp_was END lp_was FROM "
        "(SELECT json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer') lp_c, "
        "MAX(at) lp_at, json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.was') lp_was, "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.kept') lp_kept FROM audit "
        "WHERE action='pause_expired' AND json_extract(CASE WHEN json_valid(detail) THEN detail END,"
        "'$.customer')=? GROUP BY lp_c) lp")

    def promise_lapsed_for(self, cid: int) -> str | None:
        """תאריך ההבטחה שפגה (ISO) ללקוח, אם התזכורת הבאה היא הראשונה אחריה באותה אפיזודת חוב; אחרת None."""
        row = self.db.one(self._PROMISE_LAPSED_CUST_SQL, (cid,))
        return self.promise_lapsed_of(row) if row else None

    def promise_said_for(self, cid: int, until_iso: str) -> str | None:
        """מבקר 741/743 · הכרעת Grok 22.12: התאריך שהלקוח/ה **נקב/ה** בהבטחה שהשהייתה `promise:until=until_iso` — רק
        מ-audit `promise_said` (נרשם בהבטחה מתוארכת בתוך התקרה, או באישור בעל העסק למועד המבוקש). הבטחה בלי תאריך
        («אשלם», «אחרי חנוכה» ⇒ השהיית «עד מתי?»), או מקוצרת לתקרה ⇒ None ⇒ נוסח עדין בלי תאריך."""
        # מבקר 752: ההבטחה **האחרונה** של הלקוח/ה קובעת (כל הבטחה נרשמת, גם בלי תאריך ⇒ said=null). רק אם היא
        # שייכת להשהיה שפגה (until תואם) — מצטטים את התאריך שלה; הבטחה מאוחרת יותר בלי תאריך מבטלת תאריך קודם.
        row = self.db.one(
            "SELECT json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.said') said, "
            "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.until') until FROM audit "
            "WHERE action='promise_said' "
            "AND json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? ORDER BY id DESC LIMIT 1",
            (cid,))
        said = row["said"] if row and row["until"] == until_iso else None
        return said if isinstance(said, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", said) else None

    @staticmethod
    def promise_lapsed_of(row) -> str | None:
        """תאריך ההבטחה שפגה (ISO) מתוך עמודת `lp_was` של השאילתה — רק `promise:until=YYYY-MM-DD`, אחרת None."""
        m = re.match(r"promise:until=(\d{4}-\d{2}-\d{2})$", row["lp_was"] or "")
        return m.group(1) if m else None

    def reminders_cut_refused(self, rows) -> set[int]:
        """מנהל 789: אילו מהתזכורות (שורות עם id + status) נקטעו והספק סירב להן ⇒ «לא יצאה» גם ב-`/reminders`
        ובתצוגה המקדימה (778 סימן רק את טבלת החשבוניות). שאילתה אחת לכל הרשימה; אין `send_unknown` ⇒ בלי שאילתה."""
        marked = self.send_cut_not_sent(f"sendunk:{r['id']}" for r in rows if r["status"] == "send_unknown")
        return {int(m.split(":", 1)[1]) for m in marked}

    def _send_cut_card_refused(self, card_mid: str, ref: str, body: str, detail: dict, *,
                               refused: bool = True) -> None:
        """מנהל 777 (מבקר 516 · PPPPPPPPPP): כרטיס «שליחה נקטעה באמצע» נפתח בזמן קריאה איטית לספק (עם «נמסר
        לספק… בלי אישור שיצא», מנהל 775) — ואז הקריאה חזרה בלי שההודעה יצאה, ושורת ה«בדרך» נמחקה. הכרטיס הפתוח
        מקבל את הנוסח הנכון (`body`). עדיין יש שורת «בדרך» של אותה שליחה ⇒ הטענה בכרטיס נכונה — לא נוגעים.
        כרטיס שכבר נסגר / לא קיים ⇒ לא נוגעים ולא רושמים."""
        if self.send_cut_detail(ref):
            return
        # מנהל 778: refused=True (הספק סירב) ⇒ הכרטיס מסומן «לא יצאה»; שגיאה אחרת ⇒ בלי סימון («ייתכן שיצאה»).
        if self.db.update("UPDATE messages SET body=?, payload=? WHERE message_id=? AND intent='send_unknown' "
                          "AND needs_owner=1",
                          (body, self.SEND_CUT_NOT_SENT_PAYLOAD if refused else None, card_mid)):
            self.audit("system", "send_unknown_not_sent", detail)

    def _recover_stuck_plans(self, now: datetime) -> None:
        """critic סבב 76: הסדר שנשאר `approving` (התהליך נהרג באמצע אישור; ה-finally לא רץ) היה תקוע לתמיד:
        לא מוצג בממשק (רק proposed), וכל אישור חוזר ⇒ «נמצאת באישור כרגע». ישן מ-CLAIM_STALE (או בלי חותמת, מגרסה
        קודמת) ⇒ אם כבר נוצרה טיוטת ההצעה (אחרי נקודת האל-חזור) — approved; אחרת — חזרה ל-proposed."""
        cutoff = _iso(now - self.CLAIM_STALE)
        for p in self.db.q("SELECT id FROM plans WHERE status='approving' AND (claimed_at IS NULL OR claimed_at<=?)",
                           (cutoff,)):
            # מנהל 627: רק טיוטה חיה/שיצאה = נקודת האל-חזור. היה: כל plan_offer (גם rejected/superseded של ניסיון
            # קודם שנכשל) ⇒ approved — הסדר «פעיל» על הצעה שהלקוח מעולם לא קיבל
            offered = self._table_exists("drafts") and self.db.one(
                "SELECT 1 FROM drafts WHERE plan_id=? AND intent='plan_offer' AND status IN "
                "('approved','sending','sent_dry_run','sent','send_unknown')", (p["id"],))
            new = "approved" if offered else "proposed"
            if self.db.update("UPDATE plans SET status=? WHERE id=? AND status='approving'", (new, p["id"])) == 1:
                self.audit("system", "plan_approving_recovered", {"plan": p["id"], "to": new})

    PLAN_GRACE_DAYS = 7   # מנהל 332: ימי חסד אחרי מועד תשלום בהסדר לפני שהוא נחשב «הוחמץ»

    def _plan_invoice_ids(self, p) -> list[int]:
        """מנהל 602: `invoice_ids` פגום (JSON שבור/מקונן-עמוק/לא-רשימת-מספרים) ⇒ חשבונית העוגן בלבד — לא 500 בתכנון
        היומי/בסנכרון. העוגן תמיד חלק מההסדר, כך שההחזקה עליו נשמרת."""
        if not p["invoice_ids"]:
            return [p["invoice_id"]]
        try:
            ids = jsonsafe.loads(p["invoice_ids"])
        except (ValueError, RecursionError, TypeError):
            ids = None
        if isinstance(ids, list) and ids and all(isinstance(i, int) and not isinstance(i, bool) for i in ids):
            return ids
        return [p["invoice_id"]] if p["invoice_id"] is not None else []

    @staticmethod
    def _plan_items(p) -> list[dict] | None:
        """מנהל 602: `installments` שמור ⇒ רשימת תשלומים תקינה (כל פריט: amount_agorot שלם, due תאריך ISO).
        ריק/NULL ⇒ []. פגום מכל סוג ⇒ None — הקוראים מדלגים על ההסדר (לא משלימים/מחמיצים/מפילים את הריצה)."""
        raw = p["installments"]
        if raw is None or raw == "":
            return []
        try:
            items = jsonsafe.loads(raw)
        except (ValueError, RecursionError, TypeError):
            return None
        if not isinstance(items, list):
            return None
        for i in items:
            if not isinstance(i, dict):
                return None
            amt, due = i.get("amount_agorot"), i.get("due")
            if not isinstance(amt, int) or isinstance(amt, bool) or not isinstance(due, str):
                return None
            try:
                date.fromisoformat(due[:10])
            except ValueError:
                return None
        return items

    def plan_currency(self, p) -> str:
        """מבקר 185 🔴: מטבע ההסדר = מטבע חשבונית העוגן. הסדר תמיד חד-מטבעי (`open_debt` מחזיר 0 על מטבעות
        מעורבים ⇒ אין הצעה), ולכן העוגן מייצג את כולן. בלי זה כל `fmt_amount` במסלולי ההסדר נפל ל-₪."""
        r = self.db.one("SELECT currency FROM invoices WHERE id=?", (p["invoice_id"],))
        return (r["currency"] if r and r["currency"] else "ILS")

    def plan_progress(self, p) -> dict:
        """מנהל 334: התקדמות הסדר לתצוגה — אותו חישוב «שולם» של `_sweep_plans` (סה״כ ההסדר פחות היתרה הפתוחה
        בחשבוניות שלו), כדי שהמסך והסריקה לא יחלקו. `next` = התשלום הראשון שעוד לא כוסה במצטבר (None = כוסו כולם)."""
        items = self._plan_items(p)
        if items is None:   # מנהל 603: הסדר פגום ⇒ ValueError (הקוראים מסמנים corrupt), לא KeyError/500
            raise ValueError("נתוני ההסדר פגומים")
        total = sum(i["amount_agorot"] for i in items)
        open_now = self.db.one("SELECT COALESCE(SUM(amount_agorot),0) n FROM invoices WHERE status='open' "
                               "AND id IN (SELECT value FROM json_each(?))",
                               (json.dumps(self._plan_invoice_ids(p)),))["n"]
        paid = max(0, min(total, total + self._plan_raised(p) - open_now))   # מבקר 203: תוספת ≠ «לא שולם»
        acc, nxt, done = 0, None, 0
        for i in items:
            acc += i["amount_agorot"]
            if paid >= acc:
                done += 1
            elif nxt is None:
                nxt = {"n": i.get("n"), "due": i["due"], "amount_agorot": i["amount_agorot"]}
        return {"total_agorot": total, "paid_agorot": paid, "open_agorot": max(0, open_now),
                "done": done, "count": len(items), "next": nxt, "currency": self.plan_currency(p)}

    # השהיות שנוצרו מהשיחה על ההסדר עצמו — משתחררות כשההסדר הוחמץ (שאר ההשהיות לא)
    PLAN_PAUSES = ("plan_request", "plan_accept", "cant_pay")

    # כוונות שמחייבות בדיקת בעל העסק לפני תזכורת. paid_claim אינה השהיה «קשה» (_keeps_old_pause), ולכן בקשת
    # הסדר אחריה דורסת אותה — fuzz ב׳ זרע 5170: «כבר שולם» ⇒ «אפשר בתשלומים?» ⇒ ההסדר הוחמץ ⇒ תזכורת למי שטען ששילם
    _PROTECTIVE_INTENTS = ("paid_claim", "dispute", "legal", "minor", "distress", "deceased", "insolvency",
                           "sensitive", "opt_out", "wrong_person")

    def _protective_since_resume(self, cid: int) -> bool:
        """הלקוח כתב משהו מגן (שילמתי / מחלוקת / מצוקה …) או שנמצאה קבלה/זיכוי לבדיקה, מאז שבעל העסק חידש אותו
        לאחרונה (או מאז ומעולם)."""
        last = self.db.one("SELECT MAX(at) at FROM audit WHERE action='resume_customer' "
                           "AND "
                           "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?",
                           (cid,))["at"] or ""
        # זרע 5494: גם התראת קבלה/זיכוי (credit_review) — בקשת הסדר אחריה דורסת את ההשהיה שלה
        return self.db.one("SELECT 1 FROM messages WHERE customer_id=? AND created_at>? AND ("
                           "(direction='in' AND intent IN (SELECT value FROM json_each(?))) OR intent=?)",
                           (cid, last, json.dumps(self._PROTECTIVE_INTENTS), self.CREDIT_REVIEW)) is not None

    def _pause_cause(self, cid: int, reason: str, p) -> str | None:
        """גבי מנוע (מנהל 686): הסיבה האמיתית להשהיה שנשארה אחרי הסדר שהוחמץ/נפגם — לכרטיס. השהיית הסדר שלא
        שוחררה (בגלל אירוע מגן מאז החידוש) ⇒ האירוע המגן האחרון + תאריכו (+ «לפני ההסדר» כשקדם לו); השהיה אחרת ⇒
        לפי הקידומת שלה. לא ידוע ⇒ None (הניסוח הכללי)."""
        kind = (reason or "").split(":", 1)[0]
        if kind and kind not in self.PLAN_PAUSES:
            return PAUSE_CAUSE_HE.get(kind)
        last = self.db.one("SELECT MAX(at) at FROM audit WHERE action='resume_customer' AND "
                           "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?",
                           (cid,))["at"] or ""
        row = self.db.one("SELECT intent, created_at FROM messages WHERE customer_id=? AND created_at>? AND ("
                          "(direction='in' AND intent IN (SELECT value FROM json_each(?))) OR intent=?) "
                          "ORDER BY created_at DESC, id DESC LIMIT 1",
                          (cid, last, json.dumps(self._PROTECTIVE_INTENTS), self.CREDIT_REVIEW))
        if not row or row["intent"] not in PAUSE_CAUSE_HE:
            return None
        when = row["created_at"][:10]
        d = f"{int(when[8:10])}.{int(when[5:7])}" if len(when) == 10 else when
        created = (p["created_at"] or "") if "created_at" in p.keys() else ""
        before = " — לפני ההסדר; אם כבר טופל, חדשו את הלקוח" if created and row["created_at"] < created else ""
        return f"{PAUSE_CAUSE_HE[row['intent']]} (נכתב ב-{d}{before})"

    def _plan_raised(self, p) -> int:
        """מבקר 203: כמה עלו חשבוניות ההסדר מאז שאושר (מצטבר, נרשם בזמן הסנכרון/הרענון)."""
        try:
            return int(p["raised_agorot"] or 0)
        except (IndexError, KeyError):
            return 0

    def _plan_amounts_snapshot(self) -> dict[int, int]:
        """סכומי החשבוניות הפתוחות שבהסדרים פעילים (approved) — לפני סנכרון/רענון, כדי לזהות עלייה."""
        out: dict[int, int] = {}
        for p in self.db.q("SELECT invoice_id, invoice_ids FROM plans WHERE status='approved'"):
            for iid in self._plan_invoice_ids(p):
                r = self.db.one("SELECT amount_agorot FROM invoices WHERE id=? AND status='open'", (iid,))
                if r:
                    out[iid] = r["amount_agorot"]
        return out

    def _note_plan_raises(self, before: dict[int, int], *, csv: bool = False) -> None:
        """מבקר 203🟠: חשבונית בהסדר פעיל שהסכום שלה **עלה** ⇒ התוספת נרשמת על ההסדר (`raised_agorot`), כך
        ש«שולם» נמדד מול הסכום שאושר — תשלום בזמן לא נספר «לא התקבל» וההסדר לא «מוחמץ»; ובעל העסק מקבל כרטיס.
        ירידה = תשלום (כמו קודם). ירידה שהיא בעצם ביטול התוספת — לא ניתנת להבחנה; נספרת כתשלום.
        מנהל 537: ירידה שלא נופלת על גבול תשלום ⇒ כרטיס (`_note_plan_drop`)."""
        if not before:
            return
        for p in self.db.q("SELECT * FROM plans WHERE status='approved'"):
            for iid in self._plan_invoice_ids(p):
                old = before.get(iid)
                inv = self.db.one("SELECT * FROM invoices WHERE id=?", (iid,))
                if old is None or not inv or inv["status"] != "open" or inv["amount_agorot"] == old:
                    continue
                if inv["amount_agorot"] < old:
                    self._note_plan_drop(p, inv, old)   # מנהל 537 (מבקר 342 EEE)
                    continue
                delta = inv["amount_agorot"] - old
                self.db.x("UPDATE plans SET raised_agorot=COALESCE(raised_agorot,0)+? WHERE id=?", (delta, p["id"]))
                cust = self.db.one("SELECT name FROM customers WHERE id=?", (p["customer_id"],))
                body = plan_raised_text(cust["name"] if cust else None, inv["number"], old, inv["amount_agorot"],
                                        self.plan_currency(p), csv=csv)
                now = _iso(self.clock())
                self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                          "created_at) VALUES(?,'system','owner',?,'plan_amount_changed',1,?,?)",
                          (p["customer_id"], body, f"plan_raised:{p['id']}:{iid}:{inv['amount_agorot']}", now))
                self.audit("system", "plan_amount_changed_active",
                           {"plan": p["id"], "invoice": iid, "was": old, "now": inv["amount_agorot"]})

    def _note_plan_drop(self, p, inv, old: int) -> None:
        """מנהל 537 (מבקר 342 EEE🟡): ירידה ביתרה בזמן הסדר מאושר נספרת כתשלום (כמו קודם — אי אפשר להבחין בין
        תשלום לזיכוי במקור כשאין סימן זיכוי). זיכוי 500 על הסדר 3×400 נראה «תשלום 1 שולם», וההחמצה מוסתרת. עכשיו:
        כשהמצטבר-ששולם אחרי הירידה **לא נופל על גבול תשלום** (0 / 400 / 800 …) — כרטיס `plan_amount_changed`
        לבעל העסק (פעם אחת לכל הסדר+חשבונית+סכום; יורד מעצמו כשההסדר הושלם/החשבונית נסגרה, 237). תשלום בדיוק
        לפי הלוח ⇒ בלי כרטיס (ביט-זהה). החישוב עצמו (plan_progress/_sweep_plans) ללא שינוי."""
        items = self._plan_items(p)
        if not items:
            return   # מנהל 602: לוח פגום ⇒ בלי כרטיס (ולא מפילים את הסנכרון)
        total = sum(i["amount_agorot"] for i in items)
        open_now = self.db.one("SELECT COALESCE(SUM(amount_agorot),0) n FROM invoices WHERE status='open' "
                               "AND id IN (SELECT value FROM json_each(?))",
                               (json.dumps(self._plan_invoice_ids(p)),))["n"]
        paid = max(0, total + self._plan_raised(p) - open_now)
        if paid >= total:
            return   # כל ההסדר כוסה ⇒ ההשלמה מטפלת
        acc, bounds = 0, {0}
        for i in items:
            acc += i["amount_agorot"]
            bounds.add(acc)
        if paid in bounds:
            return
        mid = f"plan_dropped:{p['id']}:{inv['id']}:{inv['amount_agorot']}"
        if self.db.one("SELECT 1 FROM messages WHERE message_id=?", (mid,)):
            return
        cust = self.db.one("SELECT name FROM customers WHERE id=?", (p["customer_id"],))
        left = sum(i["amount_agorot"] for i in items) - max(b for b in bounds if b <= paid)
        body = plan_dropped_text(cust["name"] if cust else None, inv["number"], old, inv["amount_agorot"], paid,
                                 left, self.plan_currency(p))
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(?,'system','owner',?,'plan_amount_changed',1,?,?)",
                  (p["customer_id"], body, mid, _iso(self.clock())))
        self.audit("system", "plan_amount_dropped_active",
                   {"plan": p["id"], "invoice": inv["id"], "was": old, "now": inv["amount_agorot"]})

    def _note_outside_invoices(self, p, ids: list[int], today: date) -> None:
        """מבקר 204ב🟡: `plan_active` חוסם את **הלקוח** כולו, כך שחשבונית חדשה שלא בהסדר שותקת עד סוף ההסדר (חודשים)
        ובעל העסק לא יודע. ההסדר עדיין פעיל וחשבונית מחוץ לו הגיעה למועד ⇒ כרטיס אחד לבעל העסק (פעם אחת לכל
        הסדר+חשבונית). לא שולחים ללקוח כלום — ההכרעה (לפנות / לצרף להסדר) של בעל העסק."""
        for inv in self.db.q("SELECT * FROM invoices WHERE customer_id=? AND status='open' ORDER BY id",
                             (p["customer_id"],)):
            if inv["id"] in ids or (inv["due"] and date.fromisoformat(inv["due"][:10]) >= today):
                continue
            mid = f"plan_outside:{p['id']}:{inv['id']}"
            if self.db.one("SELECT 1 FROM messages WHERE message_id=?", (mid,)):
                continue
            cust = self.db.one("SELECT name FROM customers WHERE id=?", (p["customer_id"],))
            body = plan_outside_text(cust["name"] if cust else None, inv["number"], inv["amount_agorot"], inv["due"],
                                     inv["currency"] or "ILS")
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                      "created_at) VALUES(?,'system','owner',?,'plan_outside_invoice',1,?,?)",
                      (p["customer_id"], body, mid, _iso(self.clock())))
            self.audit("system", "plan_outside_invoice", {"plan": p["id"], "invoice": inv["id"]})

    def _sweep_plans(self) -> dict[str, list[int]]:
        """מנהל 332 (מבקר סבב 183 🟠): להסדר לא היה מחזור-חיים — `approved` (= ההצעה נשלחה) חסם כל תזכורת **לתמיד**,
        גם כשכל המועדים עברו והחשבונית פתוחה, ובלי כרטיס לבעל העסק; וגם ללקוח שהתעלם מההצעה. עכשיו בכל סבב תכנון:
        * `approved` וכל חשבוניות ההסדר נסגרו ⇒ `completed`.
        * `approved` ומה ששולם (סה״כ ההסדר פחות היתרה הפתוחה בחשבוניות שלו) קטן ממה שהיה צריך להשתלם עד היום
          פחות PLAN_GRACE_DAYS ⇒ `missed` + כרטיס «דורש טיפול» לבעל העסק (איזה תשלום, כמה, מתי). החסימה משתחררת ⇒
          התזכורות הרגילות חוזרות **לאישור** בעל העסק (שום דבר לא יוצא בלי אישור). לקוח שלא ענה «מאשר» לא שילם את
          התשלום הראשון ⇒ אותו מסלול.
        * `proposed` (בעל העסק לא אישר) שמועד התשלום הראשון שלו עבר ⇒ `superseded` (אי אפשר לאשר אותו ממילא —
          `approve_plan` דוחה תאריכים שעברו), כדי שלא יחסום.
        מוחזר: מזהי ההסדרים לפי מצב חדש."""
        today = self.clock().date()
        out: dict[str, list[int]] = {"completed": [], "missed": [], "expired": [], "corrupt": []}
        self._clear_completed_offers()   # מנהל 552
        for p in self.db.q("SELECT * FROM plans WHERE status IN ('proposed','approved') ORDER BY id"):
            items = self._plan_items(p)   # מנהל 602: פגום ⇒ None (הסדר אחד לא מפיל את התכנון היומי)
            if items is None:   # מנהל 610 (מבקר 395 IIIII): פגום ⇒ משתחרר + כרטיס, לא קופא לנצח
                if self._release_corrupt_plan(p, today):
                    out["corrupt"].append(p["id"])
                continue
            if not items:
                continue
            if p["status"] == "proposed":
                if date.fromisoformat(items[0]["due"]) < today and self.db.update(
                        "UPDATE plans SET status='superseded' WHERE id=? AND status='proposed'", (p["id"],)) == 1:
                    self.audit("system", "plan_proposal_expired", {"plan": p["id"]})
                    self._expire_proposal_side_effects(p)   # מנהל 613
                    out["expired"].append(p["id"])
                continue
            ids = self._plan_invoice_ids(p)
            open_now = self.db.one("SELECT COALESCE(SUM(amount_agorot),0) n FROM invoices WHERE status='open' "
                                   "AND id IN (SELECT value FROM json_each(?))", (json.dumps(ids),))["n"]
            raised = self._plan_raised(p)
            # מבקר 203: חשבונית שעלתה בזמן ההסדר — כל תשלומי ההסדר התקבלו ⇒ הושלם (התוספת חוזרת לתזכורות הרגילות)
            if open_now <= raised:
                if self.db.update("UPDATE plans SET status='completed' WHERE id=? AND status='approved'",
                                  (p["id"],)) == 1:
                    self.audit("system", "plan_completed", {"plan": p["id"]})
                    self._clear_plan_offer(p)
                    self._release_completed_plan_pause(p, today)
                    out["completed"].append(p["id"])
                continue
            total = sum(i["amount_agorot"] for i in items)
            paid = max(0, total + raised - open_now)
            cutoff = today - timedelta(days=self.PLAN_GRACE_DAYS)
            owed, late = 0, None
            before_late = 0
            for i in items:
                if date.fromisoformat(i["due"]) >= cutoff:
                    break
                if late is None and paid < owed + i["amount_agorot"]:
                    late, before_late = i, owed
                owed += i["amount_agorot"]
            if late is None:
                self._note_outside_invoices(p, ids, today)
                continue
            # מבקר 236🟡: במקור CSV «שולם» נמדד מהקובץ האחרון. קובץ שלא הועלה אחרי מועד התשלום שהוחמץ לא יודע אם
            # שולם ⇒ לא מסמנים «הוחמץ — לא התקבל» לפי מידע ישן (תזכורות CSV ממילא לא יוצאות בלי קובץ טרי, ר-4,
            # וסיכום הבוקר מבקש קובץ). קובץ חדש שמראה את התשלום ⇒ ההסדר ממשיך; שלא מראה ⇒ «הוחמץ» כרגיל.
            fresh = self._csv_freshness()
            if fresh is not None and (fresh["last_import"] or "") <= late["due"][:10]:
                continue
            if self.db.update("UPDATE plans SET status='missed' WHERE id=? AND status='approved'", (p["id"],)) != 1:
                continue
            self._clear_plan_offer(p)
            cust = self.db.one("SELECT name, paused_reason FROM customers WHERE id=?", (p["customer_id"],))
            reason = self._release_plan_pause(p, today, "plan_missed_pause_released",
                                              (cust["paused_reason"] or "") if cust else "")
            body = plan_missed_text(cust["name"] if cust else None, late["n"], len(items), late["amount_agorot"],
                                    late["due"], open_now, still_paused=bool(reason),
                                    currency=self.plan_currency(p), partial_agorot=max(0, paid - before_late),
                                    owner_hold=self._owner_hold(p["customer_id"]),
                                    exhausted=self._ladder_exhausted(p["customer_id"]),
                                    pause_cause=self._pause_cause(p["customer_id"], reason, p) if reason else None)
            now = _iso(self.clock())
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                      "created_at) VALUES(?,'system','owner',?,'plan_missed',1,?,?)",
                      (p["customer_id"], body, f"plan_missed:{p['id']}", now))
            self.audit("system", "plan_missed", {"plan": p["id"], "installment": late["n"], "of": len(items)})
            out["missed"].append(p["id"])
        return out

    def _release_corrupt_plan(self, p, today: date) -> bool:
        """מנהל 610 (מבקר 395 IIIII 🟠): הסדר `proposed`/`approved` עם `installments` פגום דולג בכל סבב (602) ⇒ נשאר חי
        לנצח: `_in_live_plan` אמת ⇒ החשבוניות שלו בלי תזכורות, בלי החמצה, בלי פקיעה ובלי כרטיס — החוב קפוא בשקט.
        עכשיו: ההסדר עובר ל-`superseded` (מותנה במצב — פעם אחת), השהיית ההסדר של הלקוח משתחררת (כמו הוחמץ),
        יומן `plan_corrupt` (`where: sweep`) וכרטיס «דורש טיפול» `plan_corrupt` — התזכורות הרגילות חוזרות **לאישור**
        בעל העסק (שום דבר לא יוצא בלי אישור). את הלוח הפגום לא מנחשים. מנהל 612: ההצעה בשיחה יורדת וטיוטות ההצעה
        הממתינות נסגרות (`_clear_corrupt_plan_offer`)."""
        if self.db.update("UPDATE plans SET status='superseded' WHERE id=? AND status=?",
                          (p["id"], p["status"])) != 1:
            return False
        self.audit("system", "plan_corrupt", {"plan": p["id"], "where": "sweep", "was": p["status"]})
        self._supersede_plan_drafts(p["id"], "system:plan_corrupt")
        self._clear_corrupt_plan_offer(p)
        cust = self.db.one("SELECT name, paused_reason FROM customers WHERE id=?", (p["customer_id"],))
        still = ""
        if not self.db.one("SELECT 1 FROM plans WHERE customer_id=? AND id<>? AND status IN ('proposed','approved')",
                           (p["customer_id"], p["id"])):
            still = self._release_plan_pause(p, today, "plan_corrupt_pause_released",
                                             (cust["paused_reason"] or "") if cust else "")
        body = plan_corrupt_text(cust["name"] if cust else None, p["status"], still_paused=bool(still),
                                 owner_hold=self._owner_hold(p["customer_id"]),
                                 exhausted=self._ladder_exhausted(p["customer_id"]),
                                 pause_cause=self._pause_cause(p["customer_id"], still, p) if still else None)
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(?,'system','owner',?,'plan_corrupt',1,?,?)",
                  (p["customer_id"], body, f"plan_corrupt:{p['id']}", _iso(self.clock())))
        return True

    def _expire_proposal_side_effects(self, p) -> None:
        """מנהל 613: הצעת פריסה `proposed` שהמועד הראשון שלה עבר בלי אישור עברה ל-`superseded` (332) — אבל שלושה
        דברים נשארו תקועים: (1) טיוטת ההצעה ללקוח («…החל מ-15.11») נשארה `pending_approval` ⇒ בעל העסק אישר אותה
        ויצאה ללקוח הצעה עם מועד שעבר, על הסדר שכבר לא קיים; (2) השהיית `plan_request` נשארה בלי שום כרטיס ⇒ החוב קפוא
        בשקט; (3) השיחה נשארה `awaiting_plan_reply` ⇒ «מאשר» = plan_accept על הסדר שלא קיים: השהיה
        חוזרת + טיוטה «ההסדר הועבר לאישור סופי» (כמו LLLLL/612). עכשיו: הטיוטות הממתינות נסגרות
        (`system:plan_expired`), ההצעה בשיחה יורדת (רק אם היא הלוח של ההסדר — `_clear_plan_offer`), וכרטיס אחד לבעל
        העסק — רק כשהייתה בקשה ממתינה (הצעה שבעל העסק יצר בעצמו ב-/plans ולא אישר — בלי כרטיס, כמו קודם).
        ההשהיה **לא** משתחררת אוטומטית: לקוח שביקש פריסה ולא נענה לא מקבל תזכורת גבייה אוטומטית (סימולציית 60 הימים,
        `test_e2e`, נועלת זאת) — הכרטיס הופך את ההקפאה לגלויה, ובעל העסק מכריע (הצעה חדשה / חידוש)."""
        try:
            n = self.db.update("UPDATE drafts SET status='superseded', decided_by='system:plan_expired' "
                               "WHERE plan_id=? AND status IN ('pending_approval','needs_owner')", (p["id"],))
        except self.db.OperationalError:   # טבלת הטיוטות נוצרת רק עם מנוע השיחה
            n = 0
        if n:
            self.audit("system", "plan_drafts_superseded", {"plan": p["id"], "by": "system:plan_expired"})
        self._clear_plan_offer(p)
        if not n:
            return
        cust = self.db.one("SELECT name, paused_reason FROM customers WHERE id=?", (p["customer_id"],))
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(?,'system','owner',?,'plan_proposal_expired',1,?,?)",
                  (p["customer_id"], plan_expired_text(cust["name"] if cust else None,
                                                       paused=bool(cust and cust["paused_reason"])),
                   f"plan_expired:{p['id']}", _iso(self.clock())))

    def _clear_corrupt_plan_offer(self, p) -> None:
        """מנהל 612 (מבקר 397 LLLLL 🟠): הסדר פגום שוחרר (610) — אבל השיחה נשארה `awaiting_plan_reply` ⇒ «מאשר» של
        הלקוח = plan_accept על הסדר שלא קיים: השהיה חוזרת (החוב קופא שוב, בניגוד לכרטיס «התזכורות חוזרות»), כרטיס
        «✅ אישר/ה…» וטיוטה «ההסדר הועבר לאישור סופי…» (רגרסיית 204). `_clear_plan_offer` משווה את ההצעה ללוח
        ההסדר — וכאן הלוח פגום, אין למה להשוות. לכן: אם ללקוח **אין הסדר חי אחר** (מוצע/מאושר), ההצעה שבשיחה
        שייכת בהכרח להסדר הזה (או לאחד שכבר נסגר) ⇒ idle. יש הסדר חי אחר ⇒ ההצעה אולי שלו — לא נוגעים.
        מותנה במצב (UPDATE … AND state IN …) ⇒ תשובה שנקלטה בינתיים לא נדרסת. ההשהיה ומונה התורות נשמרים."""
        if not self._table_exists("conversations"):
            return
        if self.db.one("SELECT 1 FROM plans WHERE customer_id=? AND id<>? AND status IN ('proposed','approved',"
                       "'approving')", (p["customer_id"], p["id"])):
            return
        conv = self.db.one("SELECT state FROM conversations WHERE customer_id=?", (p["customer_id"],))
        if not conv or conv["state"] not in ("awaiting_plan_reply", "plan_pending_owner"):
            return
        if self.db.update("UPDATE conversations SET state='idle', offered_plan=NULL, updated_at=? WHERE "
                          "customer_id=? AND state IN ('awaiting_plan_reply','plan_pending_owner')",
                          (_iso(self.clock()), p["customer_id"])) == 1:
            self.audit("system", "plan_offer_cleared", {"plan": p["id"], "was": conv["state"], "why": "corrupt"})

    def _clear_completed_offers(self) -> None:
        """מנהל 552: הסדר שהושלם כבר בסנכרון (`_complete_missed_plans`, at_sync) משאיר את ההצעה בשיחה עד ריצת
        התכנון הבאה — כאן היא יורדת (אותו `_clear_plan_offer` של מבקר 204: רק אם ההצעה בשיחה היא הלוח של ההסדר)."""
        if not self._table_exists("conversations"):
            return
        for p in self.db.q("SELECT p.* FROM plans p JOIN conversations c ON c.customer_id=p.customer_id "
                           "WHERE p.status='completed' AND c.offered_plan IS NOT NULL "
                           "AND c.state IN ('awaiting_plan_reply','plan_pending_owner') ORDER BY p.id"):
            self._clear_plan_offer(p)

    def _release_plan_pause(self, p, today: date, action: str, reason: str | None = None) -> str:
        """משחרר את השהיית **ההסדר** (plan_request / plan_accept / cant_pay) של לקוח ההסדר; מחזיר את ההשהיה שנשארה.
        fuzz ב׳ (20.11): הסדר שנולד בשיחה («אפשר בתשלומים?» / «אין לי כסף» / «מאשר») השהה את הלקוח — וההשהיה
        נשארה לנצח אחרי שההסדר הוחמץ. משחררים רק השהיה של ההסדר; «שילמתי», מחלוקת, הסרה וכל השאר — נשארים.
        fuzz ב׳ זרעים 40605/40950: הבטחה בזמן ההסדר (השיחה ב-PROMISED עם מועד עתידי) ⇒ ההשהיה הופכת להבטחה עד אז.
        מנהל 415 (מבקר 248🟡): אותו שחרור גם כשההסדר **הושלם** — אחרת חשבונית חדשה / שנפתחה מחדש ללקוח הזה לא
        קיבלה תזכורת לעולם."""
        cid = p["customer_id"]
        if reason is None:
            row = self.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))
            reason = (row["paused_reason"] or "") if row else ""
        if reason.split(":", 1)[0] not in self.PLAN_PAUSES or self._protective_since_resume(cid):
            return reason
        conv = self.db.one("SELECT state, pause_until FROM conversations WHERE customer_id=?",
                           (cid,)) if self._table_exists("conversations") else None
        keep = (f"promise:until={conv['pause_until']}" if conv and conv["state"] == "promised"
                and conv["pause_until"] and conv["pause_until"] > today.isoformat() else None)
        if self.db.update("UPDATE customers SET paused_reason=? WHERE id=? AND paused_reason=?",
                          (keep, cid, reason)) != 1:
            return reason
        self.audit("system", action, {"plan": p["id"], "was": reason.split(":", 1)[0],
                                      **({"promise_until": keep[14:]} if keep else {})})
        return keep or ""

    def _release_completed_plan_pause(self, p, today: date) -> None:
        """מנהל 415: הסדר הושלם ⇒ השהיית ההסדר משתחררת, אלא אם ללקוח עוד הסדר חי (מוצע/מאושר)."""
        if self.db.one("SELECT 1 FROM plans WHERE customer_id=? AND id<>? AND status IN ('proposed','approved')",
                       (p["customer_id"], p["id"])):
            return
        self._release_plan_pause(p, today, "plan_completed_pause_released")

    def _midsend_block(self, r, cid: int) -> str | None:
        """מבקר 277ℹ️: נבדק לפני כל הודעה נוספת של תזכורת שכבר התחילה לצאת. None ⇒ ממשיכים.
        חסימת לקוח (הסרה/השהיה/מחלוקת/הסדר/ממתין לבעל העסק) או חשבונית שכבר לא פתוחה ⇒ עוצרים."""
        block = self._customer_block(cid)
        if block:
            return block
        iids = {r["invoice_id"]} | {x["invoice_id"] for x in self.db.q(
            "SELECT invoice_id FROM reminder_invoices WHERE reminder_id=?", (r["id"],))}
        for iid in iids:
            inv = self._invoice(iid)
            if inv is not None and inv["status"] != "open":
                return "invoice_closed"
        return None

    def _claim_reminder(self, rid: int) -> bool:
        """critic סבב 39: תפיסה אטומית לפני השליחה. False ⇒ מישהו אחר כבר תפס/שלח."""
        return self.db.update("UPDATE reminders SET status='sending', claimed_at=? "
                              "WHERE id=? AND status='approved'", (_iso(self.clock()), rid)) == 1

    def _recover_stuck_sends(self, now: datetime) -> None:
        """תזכורת שנתפסה ולא סומנה תוך 30 דק׳ = נפילה באמצע שליחה. **לא שולחים שוב** (אולי חלק יצא):
        send_unknown + הודעה לבעל העסק לבדוק ביומן היוצאים וביומן של הספק (מנהל 774) לפני שליחה ידנית."""
        cutoff = _iso(now - self.CLAIM_STALE)
        for r in self.db.q("SELECT id FROM reminders WHERE status='sending' AND claimed_at<=?", (cutoff,)):
            if self.db.update("UPDATE reminders SET status='send_unknown' WHERE id=? AND status='sending'",
                              (r["id"],)) != 1:
                continue
            self._open_send_unknown_card(r["id"], now)

    def _open_send_unknown_card(self, rid: int, now: datetime) -> None:
        """כרטיס «נקטעה, ייתכן שיצאה — לא תישלח שוב אוטומטית» (תקיעה / timeout אצל הספק — מבקר 572)."""
        inv = self._invoice(self._reminder(rid)["invoice_id"])
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,'send_unknown',1,?,?)",
                  (inv["customer_id"] if inv else None,
                   f"שליחת תזכורת לחשבונית {inv['number'] if inv else ''} נקטעה באמצע. ייתכן שחלק "
                   "מההודעות יצא — היא לא תישלח שוב אוטומטית. " + SEND_CUT_CHECK_HE
                   + self.send_cut_detail(f"sendref:r{rid}"),
                   f"sendunk:{rid}", _iso(now)))
        self.audit("system", "send_unknown", {"reminder": rid})

    @staticmethod
    def _reminder_messages(payload) -> list[Message] | None:
        """מנהל 602: payload של תזכורת ⇒ הודעות. JSON שבור/מקונן-עמוק/לא-רשימה/פריט שאינו Message ⇒ None."""
        try:
            raw = jsonsafe.loads(payload)
        except (ValueError, RecursionError, TypeError):
            return None
        if not isinstance(raw, list):
            return None
        try:
            return [Message(**m) for m in raw]
        except TypeError:
            return None

    def _invalidate(self, r, why: str) -> bool:
        """מנהל 477: מותנה במצב שה-SELECT ראה (`r["status"]`). תזכורת שריצה מקבילה תפסה בינתיים (sending) או
        שבוטלה/נשלחה — לא חוזרת ל«ממתינה לאישור» (אחרת בעל העסק מאשר שוב משהו שכבר בדרך ⇒ שליחה כפולה)."""
        if not self.db.update("UPDATE reminders SET status='pending_approval', approved_hash=NULL, "
                              "approved_version=NULL, approved_by=NULL, block_reason=? WHERE id=? AND status=?",
                              (why, r["id"], r["status"])):
            self._state_moved(r, why)
            return False
        self.audit("system", why, {"reminder": r["id"]})
        return True

    def _state_moved(self, r, why: str) -> None:
        cur = self.db.one("SELECT status FROM reminders WHERE id=?", (r["id"],))
        self.audit("system", "reminder_update_skipped", {"reminder": r["id"], "why": why, "saw": r["status"],
                                                         "status": cur["status"] if cur else None})

    def _refresh_before_send(self, r) -> str:
        """ר-4: הסכום, הסטטוס והקשר נבדקים מול המקור רגע לפני השליחה — לכל חשבונית שבהודעה.
        'ok' ⇒ אפשר לשלוח. אחרת התזכורת לא נשלחת:
          • העוגן נסגר/נמחק ⇒ בוטלה (התכנון הבא בונה הודעה חדשה על מה שנשאר, לאישור מחדש)
          • חשבונית אחרת בהודעה נסגרה, או סכום השתנה ⇒ נבנתה מחדש וחוזרת לאישור
          • כשל ברענון ⇒ נשארת מאושרת ולא נשלחת (block_reason=refresh_failed), ננסה שוב
          • CSV (אין API) ⇒ תקף 24 שעות מהייבוא; אחרי כן נדרש ייבוא חדש."""
        ids = self.reminder_invoice_ids(r["id"]) or [r["invoice_id"]]
        still: list = []
        for iid in ids:
            res = self._refresh_invoice(r, self._invoice(iid))
            if res == "failed":
                return "failed"
            if res == "open":
                still.append(self._invoice(iid))
        if not still or still[0]["id"] != r["invoice_id"]:
            if not self.db.update("UPDATE reminders SET status='cancelled', block_reason='invoice_closed' "
                                  "WHERE id=? AND status=?", (r["id"], r["status"])):
                self._state_moved(r, "invoice_closed")   # מנהל 477
            return "closed"
        moved = self._due_moved(r, still)
        if moved:
            return moved
        total = sum(i["amount_agorot"] for i in still)
        sent_amount = r["amount_agorot"] if r["amount_agorot"] is not None else total
        # מבקר סבב 3 (🔴): משווים לסכום **שבהודעה שאושרה**, לא ל-invoices — אחרת sync() בין האישור
        # לשליחה עדכן את invoices, ההשוואה יצאה שווה, ונשלח הסכום הישן.
        if total != sent_amount or len(still) != len(ids):
            return self._rebuild_for_amount(r, still)
        if r["block_reason"] in ("refresh_failed", REFRESH_PAGE_CAP, "csv_stale"):
            self.db.x("UPDATE reminders SET block_reason=NULL WHERE id=?", (r["id"],))
        return "ok"

    def _due_moved(self, r, invs: list | None = None) -> str | None:
        """מנהל 683 (מבקר 438🟠 WWWWWWW): מועד התשלום נדחה קדימה אחרי שהתזכורת נבנתה (ייבוא CSV חוזר, סנכרון API,
        תיקון מועד של בעל העסק) ⇒ «טרם סומנה כשולמה» יצאה שבועות **לפני** המועד החדש. הרענון בדק סטטוס וסכום בלבד.
          • העוגן כבר לא בפיגור לשלב הזה (או נשאר בלי מועד) ⇒ התזכורת מבוטלת (`due_moved`); התכנון יבנה חדשה
            כשהמועד החדש יגיע. מחזיר 'closed'.
          • חשבונית נוספת בהודעה שעוד לא הגיע מועדה ⇒ ההודעה נבנית מחדש בלעדיה וחוזרת לאישור. מחזיר 'changed'.
          • הכול עדיין בפיגור ⇒ None."""
        now = self.clock()
        if invs is None:
            invs = [i for i in (self._invoice(x) for x in self.reminder_invoice_ids(r["id"]) or [r["invoice_id"]])
                    if i is not None and i["status"] == "open"]
        if not invs or invs[0]["id"] != r["invoice_id"]:
            return None   # העוגן נסגר — מסלול invoice_closed מטפל

        def ripe(inv, step: int) -> bool:
            try:
                due = date.fromisoformat(inv["due"] or "")
            except ValueError:
                return False
            return now >= datetime.combine(due, time(10), TZ) + timedelta(days=STEP_OFFSETS_DAYS[step])

        step = min(max(int(r["step"] or 0), 0), len(STEP_OFFSETS_DAYS) - 1)
        if not ripe(invs[0], step):
            if self.db.update("UPDATE reminders SET status='cancelled', block_reason='due_moved' "
                              "WHERE id=? AND status=?", (r["id"], r["status"])):
                self.audit("system", "due_moved", {"reminder": r["id"], "invoice": invs[0]["id"],
                                                   "due": invs[0]["due"]})
            else:
                self._state_moved(r, "due_moved")
            return "closed"
        keep = [i for i in invs if ripe(i, 0)]
        if len(keep) != len(invs):
            self._rebuild_for_amount(r, keep, why="due_moved")
            return "changed"
        return None

    def _refresh_invoice(self, r, inv) -> str:
        """חשבונית אחת מתוך התזכורת ⇒ 'open' (הסכום ב-invoices מעודכן) · 'closed' · 'failed'."""
        if inv["status"] != "open":
            return "closed"
        if inv["source"] == "csv":
            if inv["adopted_from"] and self.s.source_system == "csv":
                # מנהל 493: תחת מקור API הסימון הוא «מהקובץ, לא נמצאה במקור» — בעל העסק כבר קיבל כרטיס ואישר מחדש ⇒
                # כלל ה-24 שעות של CSV חל (למטה), בלי לולאת «חוזרת לאישור» לתמיד.
                # מנהל 492 (מבקר 308🟡 N): הגיעה מהמקור הקודם ועוד לא הופיעה בקובץ ⇒ אין מול מה לוודא. חוזרת לאישור
                # עם סיבה שאפשר לפעול לפיה (להעלות קובץ שכולל אותה / לסמן שולם), לא «ננסה שוב» לתמיד.
                self._invalidate(r, "csv_from_previous_source")
                return "failed"
            # review חור 7: תוקף 24 שעות **מאישור «הסכום עדיין פתוח»**, לא מהייבוא. פג ⇒ חוזר לאישור
            approved = _dt(r["decided_at"])
            if approved is None or self.clock() - approved > timedelta(hours=24):
                self._invalidate(r, "csv_stale")
                return "failed"
            # review חור 7 (שארית, שוחזר): ייבוא CSV **אחרי** האישור שלא כלל את החשבונית = סימן
            # שהיא אולי שולמה. בלי זה נשלחה תזכורת ללקוח שבעל העסק כבר הוריד מהקובץ.
            last = self.db.one("SELECT MAX(synced_at) m FROM invoices WHERE source='csv'")["m"]
            if last and inv["synced_at"] and inv["synced_at"] < last and \
                    _dt(last) > approved:
                self._invalidate(r, "csv_missing_from_import")
                return "failed"
            return "open"   # ייבוא חוזר עם יתרה אחרת כבר עדכן את invoices (מבקר סבב 3)
        if self._from_other_provider(inv):
            # מנהל 495 (מבקר 311🟡 S): חשבונית של הספק הקודם — היה refresh_failed «ננסה שוב» לתמיד
            if not inv["adopted_from"]:
                self._mark_from_previous_provider(inv)   # מחזיר את התזכורת לאישור + כרטיס
                if self.db.one("SELECT 1 FROM reminders WHERE id=? AND status='approved'", (r["id"],)):
                    self._invalidate(r, "api_from_previous_source")
                return "failed"
            # בעל העסק קיבל כרטיס ואישר מחדש «הסכום עדיין פתוח» ⇒ תקף 24 שעות מהאישור (כמו CSV)
            approved = _dt(r["decided_at"])
            if approved is None or self.clock() - approved > timedelta(hours=24):
                self._invalidate(r, "api_from_previous_source")
                return "failed"
            return "open"
        if self.gi is None or not self._source_owns(inv["external_id"]):
            self._mark_refresh_failed(r, "refresh_failed")
            return "failed"
        try:
            doc = self._fresh_doc(inv)
        except _CreditHeld:
            return "failed"     # הלקוח הושהה לבדיקת זיכוי; התזכורת בוטלה (credit_review)
        except Exception as e:  # noqa: BLE001 — כל כשל ברענון (כולל זיכויים) חוסם שליחה
            self._mark_refresh_failed(r, refresh_block_reason(e), str(e))
            return "failed"
        if doc is None and self._vanish_held(inv["id"]):
            # מנהל 417 (ביקורת 250🟠): חשבונית שמוחזקת בכרטיס api_mass_vanish ו«לא קיימת» במקור (404 — אותה תקלה:
            # חשבון אחר/טוקן אחר) נסגרה כאן בשקט בכל dispatch ⇒ עקפה את ההחזקה של 416ב. עכשיו: לא נסגרת, לא נשלחת;
            # בעל העסק מכריע בכרטיס. מסמך שנמצא ונסגר במקור (שולם באמת, מאומת) — נסגר כרגיל.
            self._mark_refresh_failed(r, "refresh_failed", "mass_vanish_hold")
            return "failed"
        if doc is None or doc.status != 0 or doc.amount_agorot <= 0 or moved_at_source(doc, inv["external_id"]):
            # מנהל 482: הרענון יוצא לרשת; «שולם» של בעל העסק בינתיים ⇒ closed_at/owner_paid_at שלו נשמרים
            why = _refresh_close_why(doc, inv["external_id"])   # מנהל 496 · מבקר 576
            if self.db.update("UPDATE invoices SET status='closed', closed_at=?, close_reason=? "
                              "WHERE id=? AND status='open'",
                              (_iso(self.clock()), why, inv["id"])):   # critic 157
                self.audit("system", "refresh_closed", {"invoice": inv["id"], **({"reason": why} if why else {})})
            return "closed"
        self.db.x("UPDATE invoices SET synced_at=? WHERE id=?", (_iso(self.clock()), inv["id"]))
        if doc.due and not inv["due_owner_at"] and doc.due.isoformat() != (inv["due"] or ""):
            # מנהל 683: המועד השתנה במקור מאז הסנכרון האחרון ⇒ מתעדכן כאן (כמו ב-sync; מועד שבעל העסק תיקן לא
            # נדרס), ו-`_due_moved` מכריע אם התזכורת עדיין במקומה.
            self.db.x("UPDATE invoices SET due=?, due_estimated=? WHERE id=? AND due_owner_at IS NULL",
                      (doc.due.isoformat(), int(bool(getattr(doc, "due_estimated", False))), inv["id"]))
        if (doc.currency or "") and (doc.currency or "").upper() != (inv["currency"] or "ILS").upper():
            # מבקר 244🟠: המטבע השתנה במקור ⇒ לא שולחים; כרטיס + השהיה
            self.db.x("UPDATE invoices SET amount_agorot=?, currency=?, payment_url=NULL WHERE id=?",
                      (doc.amount_agorot, doc.currency, inv["id"]))
            self._note_currency_change(inv["id"], inv["currency"], doc.currency, inv["amount_agorot"],
                                       doc.amount_agorot)
            return "failed"
        if doc.amount_agorot != inv["amount_agorot"]:
            self.db.x("UPDATE invoices SET amount_agorot=?, payment_url=NULL WHERE id=?",
                      (doc.amount_agorot, inv["id"]))
            self._note_plan_raises({inv["id"]: inv["amount_agorot"]})   # מבקר 203
        return "open"

    def _rebuild_for_amount(self, r, invs: list, why: str = "amount_changed") -> str:
        """ההודעה נבנית מחדש על החשבוניות שעדיין פתוחות והסכומים העדכניים ⇒ חוזרת לאישור."""
        cust = self.db.one("SELECT * FROM customers WHERE id=?", (invs[0]["customer_id"],))
        links = [self._payment_link(i) for i in invs]
        msgs, block = self.build_messages(invs, cust, r["step"], links[0] or "")
        if any(x is None for x in links):
            block = "no_payment_link"
        payload = "[" + ",".join(message_to_json(m) for m in msgs) + "]"
        total = sum(i["amount_agorot"] for i in invs)
        # מנהל 477: מותנה במצב שנראה — לא משכתבים נוסח של תזכורת שריצה מקבילה כבר תפסה/שלחה
        if not self.db.update("UPDATE reminders SET payload=?, body=?, body_hash=?, amount_agorot=? "
                              "WHERE id=? AND status=?",
                              (payload, msgs[0].body if msgs else "", _sha(payload), total, r["id"], r["status"])):
            self._state_moved(r, why)
            return "skipped"
        self._link_invoices(r["id"], [i["id"] for i in invs])
        self._invalidate(r, block if block in HARD_BLOCKS else why)
        if cust:   # מנהל 772: גם הסכום החדש חריג ⇒ כרטיס על הסכום של עכשיו (הישן ירד ב-`_resolve_amount_check_cards`)
            for i, usual in self._amount_outliers(invs):
                self._notify_amount_check(i, cust, usual)
        self.audit("system", why, {"invoice": invs[0]["id"], "reminder": r["id"],
                                                "to_agorot": total, "invoices": len(invs)})
        return "changed"

    def _customer_row(self, cid: int):
        return self.db.one("SELECT * FROM customers WHERE id=?", (cid,))

    def _fresh_doc(self, inv) -> Invoice | None:
        """ר-4, **לכל מקור**: המסמך מהמקור + הזיכויים העדכניים שלו (critic סבב 20), כיתרה נטו.
        None ⇒ המסמך לא קיים. חריגה ⇒ אסור לשלוח: כשל רענון, או מקור בלי `credits_for`
        (credits_unverifiable — לא מניחים «אין זיכויים»).
        זיכוי שלא ניתן לשייך (CreditAmbiguous): חדש ⇒ הלקוח מושהה לבדיקת בעל העסק (`_CreditHeld`).
        אותו זיכוי שבעל העסק כבר בדק וחידש ⇒ מקזזים רק את מה שמשויך בוודאות (הכרעה שלו)."""
        try:
            doc = self.gi.get_document(inv["external_id"])
        except KeyError:
            return None
        if doc.status != 0 or doc.amount_agorot <= 0 or moved_at_source(doc, inv["external_id"]):
            return doc   # מבקר 576: עבר ללקוח אחר ⇒ לא שולחים על המזהה הישן (הקורא סוגר 'moved')
        credits_for = getattr(self.gi, "credits_for", None)
        if credits_for is None:
            raise IntegrationError(f"credits_unverifiable: {source_provider(self.gi)}")
        try:
            credit = credits_for(inv["external_id"], since=doc.issued, doc=doc)
        except CreditAmbiguous as e:
            if self._hold_customer_for_credit(self._customer_row(inv["customer_id"]),
                                              {c.external_id: why for c, why in e.items}):
                raise _CreditHeld from e
            credit = e.certain
        receipts_for = getattr(self.gi, "receipts_for", None)
        if receipts_for is not None:
            # fuzz 19.11: קבלה שהונפקה אחרי הסנכרון (החשבונית עדיין «פתוחה») ⇒ כמו בסנכרון: credit_review,
            # הלקוח מושהה והתזכורת לא יוצאת. בעל העסק כבר בדק אותה וחידש ⇒ ההכרעה שלו (0 ⇒ ממשיכים)
            why = receipts_for(inv["external_id"], since=doc.issued, doc=doc)
            if why and self._hold_customer_for_credit(self._customer_row(inv["customer_id"]), why):
                raise _CreditHeld
        if credit > 0 and doc.amount_agorot - credit <= 0:
            # מבקר 575 · XXXXXXXXXXXX: זוכה במלואו (כמו Netting.credited בסנכרון) ⇒ ביטול, לא תשלום — שתי נקודות
            # הסגירה (_refresh_invoice / refresh_customer) רושמות close_reason='cancelled' ⇒ לא «נגבה».
            return replace(doc, amount_agorot=doc.amount_agorot - credit, status=4)
        return replace(doc, amount_agorot=doc.amount_agorot - credit)

    def refresh_customer(self, cid: int) -> bool:
        """ר-4 לטיוטות ולהסדרים (מבקר סבב 3): רענון כל החשבוניות הפתוחות של הלקוח מהמקור.
        True ⇒ הנתונים טריים (invoices עודכנו). False ⇒ כשל/אין מקור/זיכוי שלא שויך ⇒ אסור
        לשלוח טקסט עם כסף. אותו רענון כמו לפני תזכורת (`_fresh_doc`), כולל זיכויים — לכל מקור."""
        ok = True
        for inv in self.db.q("SELECT * FROM invoices WHERE customer_id=? AND status='open'", (cid,)):
            if inv["source"] == "csv":
                synced = _dt(inv["synced_at"])
                ok = ok and synced is not None and self.clock() - synced <= timedelta(hours=24)
                continue
            if self.gi is None or not self._source_owns(inv["external_id"]):
                return False
            try:
                doc = self._fresh_doc(inv)
            except _CreditHeld:
                return False
            except Exception as e:  # noqa: BLE001
                self.audit("system", "refresh_failed", {"invoice": inv["id"], "error": str(e)[:200]})
                return False
            if doc is None and self._vanish_held(inv["id"]):
                # מנהל 417 (ביקורת 250🟠): כמו ב-_refresh_invoice — 404 על חשבונית מוחזקת אינו «שולם»
                self.audit("system", "refresh_failed", {"invoice": inv["id"], "error": "mass_vanish_hold"})
                return False
            if doc is None or doc.status != 0 or doc.amount_agorot <= 0 or moved_at_source(doc, inv["external_id"]):
                why = _refresh_close_why(doc, inv["external_id"])   # מנהל 496 · מבקר 576
                self.db.update("UPDATE invoices SET status='closed', closed_at=?, close_reason=? "
                               "WHERE id=? AND status='open'",
                               (_iso(self.clock()), why, inv["id"]))   # critic 157 · מנהל 482: מותנה
                self._cancel_invoice(inv["id"], "invoice_closed")
            elif (doc.currency or "") and (doc.currency or "").upper() != (inv["currency"] or "ILS").upper():
                self.db.x("UPDATE invoices SET amount_agorot=?, currency=?, synced_at=?, payment_url=NULL "
                          "WHERE id=?", (doc.amount_agorot, doc.currency, _iso(self.clock()), inv["id"]))
                self._note_currency_change(inv["id"], inv["currency"], doc.currency, inv["amount_agorot"],
                                           doc.amount_agorot)   # מבקר 244🟠
                ok = False
            elif doc.amount_agorot != inv["amount_agorot"]:
                self.db.x("UPDATE invoices SET amount_agorot=?, synced_at=? WHERE id=?",
                          (doc.amount_agorot, _iso(self.clock()), inv["id"]))
                self._note_plan_raises({inv["id"]: inv["amount_agorot"]})   # מבקר 203
        return ok

    def _mark_refresh_failed(self, r, why: str, err: str = "") -> None:
        # מנהל 323: refresh_failed_since נשמר מהכשל הראשון ברצף (COALESCE) — לא מתאפס בכל ניסיון חוזר
        self.db.x("UPDATE reminders SET block_reason=?, refresh_failed_since=COALESCE(refresh_failed_since,?) "
                  "WHERE id=?", (why, _iso(self.clock()), r["id"]))
        self.audit("system", why, {"reminder": r["id"], "error": err[:200]})

    def _alert_ledger_failed(self) -> None:
        """critic סבב 176 (חלק ב׳): כשל כתיבה ליומן ההסרות נרשם רק ב-audit ⇒ אחרי שחזור גיבוי ההסרה הזו לא
        תוחזר, ואיש לא ידע. עכשיו: כרטיס אחד ב«דורש טיפול» (לא כפול כל עוד הקודם פתוח). ההסרה ב-DB עצמה כבר
        נרשמה — השליחה לכתובת הזו חסומה גם בלי היומן. **בלי כתובת או שם** בגוף הכרטיס (היומן שומר גיבובים בלבד)."""
        if self.db.one("SELECT 1 FROM messages WHERE intent='optout_ledger_failed' AND needs_owner=1"):
            return
        now = _iso(self.clock())
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(NULL,'system','owner',?,'optout_ledger_failed',1,?,?)",
                  (OPTOUT_LEDGER_FAILED_TEXT, "optout_ledger_failed:" + now, now))

    def _sweep_refresh_stuck(self) -> int:
        """מנהל 323 (פתוח-לביקורת מ-322): תזכורת מאושרת שלא יוצאת כבר יותר מ-REFRESH_STUCK_HOURS כי הרענון מול
        מערכת החשבוניות נכשל (מקור לא זמין / 10,000+ קבלות) — עד עכשיו רק תווית בצ׳יפ; בעל העסק שלא נכנס לטבלה
        לא ידע שהלקוח לא מקבל תזכורת. עכשיו: התראה אחת מרוכזת (כל התזכורות שנתקעו מאז ההתראה הקודמת), ופעם אחת
        לכל רצף כשל — רענון שהצליח מאפס, וכשל חדש אחר כך יתריע מחדש. **בלי שום שינוי בשליחה** (עדיין לא יוצאת)."""
        stuck = ("refresh_failed", REFRESH_PAGE_CAP)
        # רצף שנגמר (נשלחה/בוטלה/חזרה לאישור/נוקתה הסיבה) ⇒ מאפסים, כדי שכשל עתידי יספר מחדש
        self.db.x("UPDATE reminders SET refresh_failed_since=NULL, refresh_alerted_at=NULL "
                  "WHERE (refresh_failed_since IS NOT NULL OR refresh_alerted_at IS NOT NULL) AND "
                  "(status!='approved' OR block_reason IS NULL OR block_reason NOT IN (?,?))", stuck)
        now = self.clock()
        cutoff = _iso(now - timedelta(hours=REFRESH_STUCK_HOURS))
        rows = self.db.q("SELECT r.id, r.block_reason, r.refresh_failed_since, i.number, c.name, c.id cid "
                         "FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                         "JOIN customers c ON c.id=i.customer_id WHERE r.status='approved' "
                         "AND r.block_reason IN (?,?) AND r.refresh_failed_since IS NOT NULL "
                         "AND r.refresh_failed_since<=? AND r.refresh_alerted_at IS NULL "
                         "ORDER BY r.refresh_failed_since, r.id", (*stuck, cutoff))
        if not rows:
            return 0
        body = refresh_stuck_text([(r["name"] or f"#{r['cid']}", r["number"], r["block_reason"]) for r in rows])
        ids = [r["id"] for r in rows]
        cust = {r["cid"] for r in rows}
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                  "created_at) VALUES(?,'system','owner',?,'refresh_stuck',1,?,?)",
                  (next(iter(cust)) if len(cust) == 1 else None, body,
                   "refresh_stuck:" + ",".join(map(str, ids)), _iso(now)))
        for rid in ids:
            self.db.x("UPDATE reminders SET refresh_alerted_at=? WHERE id=?", (_iso(now), rid))
        self.audit("system", "refresh_stuck_alert", {"reminders": ids})
        return len(ids)

    # ---------- inbound ----------
    def _find_customers(self, channel: str, sender: str) -> list:
        """כל הלקוחות עם הכתובת הזו (טלפון משותף / מייל משותף ⇒ יותר מאחד — סבב 26)."""
        if channel == "email":
            e = (sender or "").strip().lower()
            found = self.db.q("SELECT * FROM customers WHERE lower(email)=? ORDER BY id", (e,)) if e else []
        else:
            norm = normalize_il_phone(sender)
            if not norm:
                return []
            found = [c for c in self.db.q("SELECT * FROM customers ORDER BY id")
                     if normalize_il_phone(c["phone"]) == norm]
        return self._drop_ghosts(found)

    def _drop_ghosts(self, custs: list) -> list:
        """מנהל 392 (ממצא 388): לקוח-רפאים — לקוח שכל החשבוניות שלו עברו ללקוח אחר (איחוד אחרי ייבוא
        חלקי, 388) ונשאר **בלי אף שורת חשבונית**. הוא עדיין מחזיק את הטלפון/המייל, ולכן כל תשובה של האדם
        נחשבה «כמה לקוחות על אותה כתובת» ⇒ הסלמה דו-משמעית לנצח, ואם ההודעה האחרונה יצאה לפני האיחוד —
        התשובה שויכה לרפאים בלי חוב. לקוחות נוצרים רק מחשבוניות ⇒ בלי חשבוניות = רפאים. מסננים רק כשנשאר
        לפחות לקוח אחד עם חשבוניות (אחרת — כמו קודם)."""
        if len(custs) <= 1:
            return custs
        real = [c for c in custs if self.db.one("SELECT 1 FROM invoices WHERE customer_id=? LIMIT 1", (c["id"],))]
        return real or custs

    def _resolve_sender(self, channel: str, sender: str) -> tuple[Any, bool]:
        """critic סבב 27: ⇒ (לקוח, דו-משמעי). כמה לקוחות על אותה כתובת ⇒ מי שקיבל את ההודעה
        היוצאת האחרונה בערוץ הזה (התשובה היא לה). אף אחד לא קיבל ⇒ (None, True): לא מנחשים — היה
        «הראשון בטבלה», ו«איך משלמים?» של משה קיבל טיוטה עם החוב של רונית."""
        custs = self._find_customers(channel, sender)
        if len(custs) <= 1:
            return (custs[0] if custs else None), False
        last = {c["id"]: self.db.one("SELECT MAX(id) m FROM messages WHERE direction='out' AND "
                                     "channel=? AND customer_id=?", (channel, c["id"]))["m"] or 0
                for c in custs}
        best = max(last, key=last.get)
        if not last[best]:
            return None, True
        return next(c for c in custs if c["id"] == best), False

    def _find_customer(self, channel: str, sender: str):
        return self._resolve_sender(channel, sender)[0]

    @property
    def inbox(self):
        """מנוע השיחה (app/conversation.py) מחובר ל-DB (app/inbox.py). נוצר בפעם הראשונה."""
        if getattr(self, "_inbox", None) is None:
            from .inbox import ConversationInbox
            self._inbox = ConversationInbox(self)
        return self._inbox

    def inbound(self, channel: str, sender: str, text: str) -> dict:
        """תשובת לקוח ⇒ מנוע השיחה: עצירה/השהיה/הסלמה מיד, ותשובה = טיוטה לאישור בעל העסק.
        (assistant.py הוסר — docs/MIGRATION-assistant.md.)"""
        return self.inbox.handle(channel, sender, text)

    def _handle(self, cust, channel: str, text: str) -> dict:
        """channel='web' = פעולה מעמוד הקישור הקצר: אין טיוטת תשובה (העמוד עצמו מאשר),
        אבל כל ההשפעות (השהיה/הסדר/הסלמה) חלות כרגיל."""
        return self.inbox.handle_customer(cust, channel, text)

    # ---------- עמוד הקישור הקצר (/p/{code}) ----------
    def landing(self, code: str) -> dict:
        inv = self.db.one("SELECT * FROM invoices WHERE short_code=?", (code,))
        if inv is None:
            inv = self._moved_back_invoice(code)   # הכרעת ראש צוות 8.12 (מבקר 527)
            if inv is None:
                return self._moved_landing(code)
        if inv["purged_at"]:
            raise KeyError(code)
        cust = self.db.one("SELECT * FROM customers WHERE id=?", (inv["customer_id"],))
        held = self._landing_held(cust)
        items = self._landing_items(inv)
        if held:   # critic 166: השהיה מגינה ⇒ אין קישור תשלום, גם לא לחשבונית בודדת ברשימה
            # מנהל 631: וגם בלי סכום/מועד — 625 חוסם כל סכום/יתרה בנוסח ללקוח מסומן; העמוד הציג אותם בגדול
            items = [i | {"pay_url": None, "amount_agorot": 0, "amount": "", "due": None} for i in items]
        total = sum(i["amount_agorot"] for i in items)
        links = {i["pay_url"] for i in items}
        # מנהל 782 (מבקר 519 SSSSSSSSSS): חשבונית הקוד נסגרה אבל נשארו חשבוניות פתוחות מאותה תזכורת מאוחדת ⇒
        # המספר, הסכום, המועד וקישור התשלום הם של הפתוחה הראשונה — לא של זו ששולמה.
        shown = items[0] if items and inv["status"] != "open" else None
        if shown is not None:
            number, amount, due, pay_url = shown["number"], shown["amount"], shown["due"], shown["pay_url"]
            shown_agorot = shown["amount_agorot"]
        else:
            number = inv["number"]
            amount = "" if held else templates.fmt_amount(inv["amount_agorot"], inv["currency"])
            due = None if held or _estimated(inv) else inv["due"]
            pay_url = self._payment_link(inv) if inv["status"] == "open" and not held else None
            shown_agorot = 0 if held else inv["amount_agorot"]
        return {"code": code, "business": self.s.business_name, "number": number,
                "amount": amount, "amount_agorot": shown_agorot,
                # גבי משפט (הגנת הצרכן §2): מועד **מוערך** (אין מועד במסמך; הנפקה+30) לא מוצג לחייב כמועד התשלום —
                # הוא כלי פנימי של בעל העסק. מועד מהמסמך או שבעל העסק קבע ⇒ מוצג כרגיל.
                "due": due, "open": bool(items),
                # מנהל 457: קישור שנשלח לכתובת קודמת שכבר נחסמה ⇒ «הופסקו» עבור מי שלחץ
                "opted_out": bool(cust["opted_out"]) or self._targets_suppressed(
                    self._stale_link_targets(cust, self._code_sent_hashes(cust["id"], code))),
                "pay_url": pay_url,
                "held": held,
                # critic 15.1/2.12: הודעה מאוחדת ⇒ העמוד מפרט את כל החשבוניות שבה, עם סה״כ
                "invoices": [{k: v for k, v in i.items() if k != "pay_url"}
                             | {"can_pay": bool(i["pay_url"])} for i in items],
                "count": len(items), "total_agorot": total,
                "total": "" if held else templates.fmt_amount(total, inv["currency"]),
                # קישור תשלום אחד לכולן (עמוד קבוע של העסק) ⇒ כפתור אחד; אחרת כפתור לכל חשבונית
                "pay_shared": len(items) > 1 and len(links) == 1 and None not in links,
                "_cust": cust}

    def _moved_back_invoice(self, code: str):
        """מבקר 527 VVVVVVVVVV (הכרעת ראש צוות): קוד שסובב במעבר (280) כשהחשבונית **חזרה** בינתיים לנמען המקורי
        (`from` של אותו מעבר — CSV שתוקן) ⇒ הקישור שנשלח לו עובד שוב כרגיל: תשלום, פריסה, «שילמתי». היה: עמוד
        «עברה ללקוח אחר» בלי תשלום (409), ו«שילמתי» ⇒ כרטיס שקרי «שום דבר לא שונה» בזמן שהחוב רשום על שמו.
        הלקוח שבאמצע לא רואה אותה — הקוד שלו סובב במעבר-החזרה ו-`from` שלו ≠ הלקוח הנוכחי ⇒ `_moved_landing`.
        לא מחיים: חשבונית מותממת, או ביטול קודים (`short_codes_revoked`, 163 — כתובת שגויה, זר מחזיק בקוד) של
        הנמען אחרי המעבר. מחזיר את שורת החשבונית, או None."""
        a = self.db.one("SELECT id, detail FROM audit WHERE action='csv_contact_changed' "
                        "AND "
                        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.old_code_sha')=? "
                        "ORDER BY id DESC LIMIT 1", (_sha(code),))
        if a is None:
            return None
        d = _stored_json(a["detail"])
        if not isinstance(d, dict) or not isinstance(d.get("from"), int) or isinstance(d.get("from"), bool):
            return None
        inv = self._invoice(d.get("invoice"))
        if inv is None or inv["purged_at"] or inv["customer_id"] != d["from"]:
            return None
        if self.db.one("SELECT 1 FROM audit WHERE action='short_codes_revoked' AND id>? "
                       "AND json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?",
                       (a["id"], d["from"])):
            return None
        return inv

    def _moved_landing(self, code: str) -> dict:
        """מבקר 280🟠: קישור /p/ שנשלח ללקוח קודם של חשבונית שעברה (CSV/API, 219א). העמוד לא מציע תשלום/פריסה
        (החוב כבר לא רשום על שמו), «הפסיקו» מסיר את **הנמען** (מי שקיבל את הקישור ולחץ), ו«שילמתי»/פריסה ⇒
        כרטיס לבעל העסק בלי השפעה על הלקוח הנוכחי של החשבונית. לא נמצא / הקודם נמחק ⇒ 404 כמו קוד לא קיים."""
        a = self.db.one("SELECT detail FROM audit WHERE action='csv_contact_changed' "
                        "AND "
                        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.old_code_sha')=? "
                        "ORDER BY id DESC LIMIT 1", (_sha(code),))
        if a is None:
            raise KeyError(code)
        d = _stored_json(a["detail"])
        if not isinstance(d, dict):   # מנהל 603: detail פגום/מקונן-עמוק ⇒ 404 כמו קוד לא קיים (לא 500 בעמוד ציבורי)
            raise KeyError(code)
        inv = self._invoice(d.get("invoice"))
        cust = self.db.one("SELECT * FROM customers WHERE id=?", (d.get("from"),))
        if inv is None or cust is None or inv["purged_at"]:
            raise KeyError(code)
        return {"code": code, "business": self.s.business_name, "number": inv["number"],
                "amount": templates.fmt_amount(inv["amount_agorot"], inv["currency"]),
                "due": None, "open": False, "opted_out": bool(cust["opted_out"]), "pay_url": None,
                "held": False, "invoices": [], "count": 0, "total_agorot": 0,
                "total": templates.fmt_amount(0, inv["currency"]), "pay_shared": False,
                "moved": True, "_cust": cust, "_currency": inv["currency"]}

    def _moved_landing_card(self, info: dict, action: str) -> None:
        cid = info["_cust"]["id"]
        body = (f"לחיצה על «{self.LANDING_TEXT[action]}» בקישור ישן לחשבונית {info['number']}, שנשלח ללקוח/ה הזה/ו "
                "לפני שהחשבונית עברה בקובץ ללקוח/ה אחר/ת. שום דבר לא שונה אצל הלקוח/ה הנוכחי/ת — בדקו מול שניהם.")
        if not self.db.one("SELECT 1 FROM messages WHERE customer_id=? AND intent='landing_moved' AND needs_owner=1 "
                           "AND body=?", (cid, body)):
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at) "
                      "VALUES(?,'system','owner',?,'landing_moved',1,?)", (cid, body, _iso(self.clock())))
        self.audit("customer", "landing_moved_link", {"customer": cid, "action": action})

    @staticmethod
    def _landing_held(cust) -> bool:
        """critic סבב 166: קישור /p/ שכבר נשלח ללקוח שסומן אחר כך קטין/מצוקה/פטירה/חדלות פירעון ⇒ העמוד
        לא מציע תשלום, פריסה או «שילמתי» (ברוח 153: אין בקשת כסף בלי עין אנושית). הסרה נשארת."""
        return (cust["paused_reason"] or "").split(":", 1)[0] in LANDING_HOLDS

    def _landing_items(self, inv) -> list[dict]:
        """החשבוניות הפתוחות שבתזכורת האחרונה שכוללת את החשבונית של הקוד (לפי מועד). אין תזכורת
        (קישור מתשובה בשיחה) ⇒ החשבונית עצמה. סגורה ⇒ לא מוצגת לתשלום."""
        rem = self.db.one("SELECT r.id FROM reminders r JOIN reminder_invoices x ON "
                          "x.reminder_id=r.id WHERE x.invoice_id=? AND r.status NOT IN "
                          "('cancelled','rejected') ORDER BY r.id DESC LIMIT 1", (inv["id"],))
        ids = self.reminder_invoice_ids(rem["id"]) if rem else [inv["id"]]
        if inv["id"] not in ids:
            ids = [inv["id"], *ids]
        out = []
        for iid in ids:
            r = self._invoice(iid)
            if r is None or r["status"] != "open" or r["currency"] != inv["currency"]:
                continue
            out.append({"number": r["number"], "due": None if _estimated(r) else r["due"],
                        "amount_agorot": r["amount_agorot"],
                        "amount": templates.fmt_amount(r["amount_agorot"], r["currency"]),
                        "code": self._short_code(r), "pay_url": self._payment_link(r)})
        return out

    LANDING_TEXT = {"plan": "אני מבקש פריסה לתשלומים", "paid": "שילמתי"}

    def landing_action(self, code: str, action: str, installments: int | None = None) -> dict:
        info = self.landing(code)
        cust = info["_cust"]
        if action == "stop":
            stale = None if info.get("moved") or cust["opted_out"] else \
                self._stale_link_targets(cust, self._code_sent_hashes(cust["id"], code))
            if stale:   # מנהל 457 (מבקר 281🟠): /p/ שנשלח לטלפון/מייל קודם ⇒ חוסמים אותו, לא את הלקוח
                self._stale_link_opt_out(cust, stale, "landing")
                return {"action": "stop", "ok": True}
            self._opt_out(cust["id"], "landing")
            if not info.get("moved"):   # מנהל 458: /p/ — `to` מרשומות השליחה = הכתובות שאליהן יצא בפועל
                self._suppress_delivered(cust["id"], self._code_sent_hashes(cust["id"], code), "landing")
            return {"action": "stop", "ok": True}
        if action not in self.LANDING_TEXT:
            raise ValueError("פעולה לא מוכרת")
        if info.get("moved"):   # מבקר 280🟠: לא נוגעים בלקוח הנוכחי של החשבונית
            self._moved_landing_card(info, action)
            raise ValueError("החשבונית הזו כבר לא רשומה על שמכם — בעל העסק ייצור איתכם קשר")
        if info["held"]:
            self.audit("customer", "landing_held", {"customer": cust["id"], "action": action})
            raise ValueError("הפעולה אינה זמינה — בעל העסק ייצור איתכם קשר")
        text = self.LANDING_TEXT[action]
        if action == "plan" and installments:
            text += f" ב-{int(installments)} תשלומים"
        with self.db.lock:   # בדיקה+יצירה כיחידה אחת (שתי לחיצות מהירות לא עוקפות את הדדופ)
            dup = self._landing_duplicate(cust["id"], text)
            if dup is not None:
                self.audit("customer", "landing_duplicate", {"customer": cust["id"], "action": action,
                                                             "draft": dup})
                return {"action": action, "ok": True, "duplicate": True, "draft_id": dup}
            res = self._handle(cust, "web", text)
        return {"action": action, "ok": True, **res}

    LANDING_DEDUPE_MIN = 30

    def _landing_duplicate(self, cid: int, text: str) -> int | None:
        """הפעלה 210: «שילמתי»/פריסה כפולים מעמוד החייב. PRG (209) לא מכסה לחיצה כפולה מהירה,
        שליחה משני מכשירים או «חזרה» לטופס ושליחה מחדש — כל אחת יצרה כרטיס נוסף אצל בעל העסק (ובפריסה:
        הסדר נוסף, והכרטיס הקודם נשאר מצביע על הסדר שנדחה). אותו טקסט בדיוק מאותו לקוח מהעמוד, תוך
        LANDING_DEDUPE_MIN דקות, כשהכרטיס שנוצר ממנו עדיין פתוח ⇒ המזהה שלו (בלי פעולה חדשה).
        בעל העסק כבר הכריע / עבר הזמן / טקסט אחר (מספר תשלומים אחר) ⇒ None, פעולה רגילה."""
        m = self.db.one("SELECT body, created_at FROM messages WHERE customer_id=? AND direction='in' "
                        "AND channel='web' ORDER BY id DESC LIMIT 1", (cid,))
        at = _dt(m["created_at"]) if m else None
        if not m or m["body"] != text or at is None or \
                self.clock() - at > timedelta(minutes=self.LANDING_DEDUPE_MIN):
            return None
        d = self.db.one("SELECT id FROM drafts WHERE customer_id=? AND channel='web' AND created_at>=? "
                        "AND status IN ('pending_approval','needs_owner') ORDER BY id DESC LIMIT 1",
                        (cid, m["created_at"]))
        return d["id"] if d else None

    def email_webhook(self, sender: str, text: str, message_id: str = "", *,
                      auth_results: str = "", subject: str = "") -> dict:
        try:
            return self._email_webhook(sender, text, message_id, auth_results=auth_results, subject=subject)
        except Exception:
            self._release_webhook(self._email_key(sender, text, message_id, subject))
            raise

    def _subject_protective_with_empty_body(self, subject: str, body: str) -> str:
        """המשך לסבב 125: נושא «הסר»/«לא חייב לכם» עם גוף שלא אומר כלום («תודה», «נשלח מה-iPhone», «בברכה, דנה»)
        ⇒ ההסרה נבלעה בשקט (הגוף לא ריק ⇒ הנושא לא נקרא). הנושא מצטרף רק כשהגוף עצמו בלי תוכן (תודה/לא ברור)
        **וגם** הנושא מגן (הסרה/מחלוקת/משפטי/מצוקה/קטין/מספר שגוי). גוף עם תוכן ⇒ הנושא לא משנה דבר (סבב 125)."""
        from .conversation import _FLOOR_INTENTS, Intent, detect

        if set(detect(body)) - {Intent.THANKS, Intent.UNKNOWN}:
            return body
        s = self._email_subject_text(subject)
        if not s or not set(detect(s)) & set(_FLOOR_INTENTS):
            return body
        return s + "\n" + body

    @staticmethod
    def _email_key(sender: str, text: str, message_id: str, subject: str) -> str:
        """critic סבב 129: בלי message_id — הנושא נכנס למפתח (רק כשקיים ⇒ מפתח בלי נושא ביט-זהה לקודם).
        אחרת שני מיילים עם גוף ריק ונושא שונה («שילמתי» ואז «הסר») ⇒ השני «duplicate» ⇒ ההסרה נבלעה."""
        raw = f"{sender}|{text}" + (f"|{subject}" if subject else "")
        return "mail:" + (message_id or hashlib.sha256(raw.encode()).hexdigest())

    def _email_subject_text(self, subject: str) -> str:
        """critic סבב 125: נושא מייל ⇒ טקסט לסיווג, רק אם הוא אומר משהו (בלי Re:/Fwd:, בלי שם העסק)."""
        from .conversation import Intent, detect

        s = (subject or "").replace("\r", " ").replace("\n", " ").strip()
        prev = None
        while prev != s:
            prev = s
            s = re.sub(r"^\s*(?:re|fwd?|fw|aw|wg|sv|tr|השב|תשובה|הועבר|העבר)\s*(?:\[\d+\])?\s*:\s*", "", s, flags=re.I)
        name = (self.s.business_name or "").strip()
        if name:
            s = s.replace(name, " ")
        s = re.sub(r"\s+", " ", s).strip(" -–—:|")
        if not s or detect(s) == [Intent.UNKNOWN]:
            return ""
        return s

    def _email_webhook(self, sender: str, text: str, message_id: str = "", *,
                       auth_results: str = "", subject: str = "") -> dict:
        """מייל נכנס (ספק inbound-parse כלשהו, מנורמל ל-from/text/message_id). אידמפוטנטי.
        critic 3.6.7: מייל נכנס לא מאומת יכול להתחזות ללקוח. ההשפעות של מייל נכנס הן רק עצירה
        (השהיה/מחלוקת/הסרה — שמרני), ולכן לא חוסמים; אבל **מתעדים** את פסיקת SPF/DKIM/DMARC של
        הספק (`email_auth` ב-audit, בלי כתובות), ומייל שלא עבר אימות מסומן לבעל העסק."""

        from .channels import parse_address, parse_bounce, parse_complaint, strip_reply

        key = self._email_key(sender, text, message_id, subject)
        if not self._claim_webhook(key) or self.db.one("SELECT 1 FROM messages WHERE message_id=?", (key,)):
            return {"ok": True, "duplicate": True}
        complaint = parse_complaint(sender, text, subject)
        if complaint is not None:
            # «סומן כספאם» אצל ספק הדואר = סירוב (30א) ⇒ עוצרים מייל לכתובת. לא תשובת לקוח.
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at)"
                      " VALUES(NULL,'webhook','email','complaint',?,?)", (key, _iso(self.clock())))
            return {"ok": True, **self._email_complaint(complaint)}
        bounce = parse_bounce(sender, text, subject)
        if bounce is not None:
            bounce["auth"] = email_auth_verdict(auth_results, authserv_id=self.s.inbound_authserv_id,
                                                multi_each=self.s.inbound_auth_multi_each)
            # מייל שחזר: לא תשובת לקוח (לא «שולח לא מוכר»). מסמנים את המייל המקורי ומתריעים לבעל העסק
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at)"
                      " VALUES(NULL,'webhook','email','bounce',?,?)", (key, _iso(self.clock())))
            return {"ok": True, **self._email_bounce(bounce)}
        addr, body = parse_address(sender), strip_reply(text)
        body = self._drop_own_echo(addr, body)   # מנהל 803: משפט שאנחנו שלחנו אינו דברי הלקוח
        if not body and subject:   # critic סבב 125: «הסר» בשורת הנושא עם גוף ריק/ציטוט בלבד נבלע בשקט
            body = self._email_subject_text(subject)
        elif body and subject:
            body = self._subject_protective_with_empty_body(subject, body)
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at)"
                  " VALUES(NULL,'webhook','email','inbound',?,?)", (key, _iso(self.clock())))
        if not addr or not body:
            if addr:
                self._email_no_text_notice(addr, key)
            return {"ok": True, "ignored": True}
        auth = email_auth_verdict(auth_results, addr.rsplit("@", 1)[-1],   # מבקר 528: התאמה לדומיין השולח
                                  self.s.inbound_authserv_id, multi_each=self.s.inbound_auth_multi_each)
        if auth["verified"] and self._table_exists("email_bounces"):
            # critic 188: מייל מאומת מהכתובת = היא חיה ⇒ מסירים את סימון ה-bounce (לא על מייל שאולי מזויף)
            self.db.x("DELETE FROM email_bounces WHERE hash=?", (self.addr_hash("email", addr),))
            self.db.x("DELETE FROM email_bounce_review WHERE hash=?", (self.addr_hash("email", addr),))
            self.db.x("DELETE FROM email_policy_streak WHERE hash=?", (self.addr_hash("email", addr),))
        self.audit("system", "email_auth", {"message": key[:80], **auth})
        before = self.db.one("SELECT COALESCE(MAX(id), 0) AS m FROM messages")["m"]
        out = self.inbound("email", addr, body)
        if not auth["verified"] and not out.get("draft_id"):
            # critic סבב 169: כרטיס **בלי** טיוטה (כתובת משותפת + «שילמתי»/דחוף, שולח לא מוכר) ⇒ גם הוא מסומן,
            # אחרת בעל העסק משייך/מסמן «שולם» על בסיס מייל שאולי מזויף בלי שום סימן. payload נשמר (linked_customers)
            for m in self.db.q("SELECT id, payload FROM messages WHERE id>? AND direction='in' AND needs_owner=1",
                               (before,)):
                self.db.x("UPDATE messages SET payload=? WHERE id=?", (_mark_unverified(m["payload"]), m["id"]))
        if not auth["verified"] and out.get("draft_id"):
            # כרטיס/טיוטה: בעל העסק יודע שהמייל לא אומת אצל הספק (אולי התחזות)
            self.db.x("UPDATE drafts SET owner_summary=COALESCE(owner_summary,'') || ? WHERE id=?",
                      (_unverified_note(), out["draft_id"]))
        return {"ok": True, **out, "email_verified": auth["verified"]}

    def _drop_own_echo(self, addr: str | None, body: str) -> str:
        """מנהל 803 (מבקר 538 · JJJJJJJJJJJ): ציטוט של ההודעה שלנו בלי «>» ועם כותרת שלא ברשימה ⇒ «reply STOP» שלנו
        סווג כבקשת הלקוח ⇒ הסרה לצמיתות על «ok thanks». משפטים שזהים למה ששלחנו ללקוחות של הכתובת הזו יורדים
        מהטקסט המסווג (`channels.drop_echoed`); שולח לא מוכר / שום הודעה יוצאת ⇒ הגוף לא משתנה."""
        from .channels import drop_echoed

        if not addr or not body:
            return body
        sent = [m["body"] for c in self._find_customers("email", addr)
                for m in self.db.q("SELECT body FROM messages WHERE direction='out' AND customer_id=? "
                                   "ORDER BY id DESC LIMIT 200", (c["id"],))]
        return drop_echoed(body, sent) if sent else body

    EMAIL_NO_TEXT = "email_no_text"

    def _email_no_text_notice(self, addr: str, key: str) -> None:
        """מנהל 659 (מבקר 428 · MMMMMMM 🟡): מייל מלקוחה **מוכרת** בלי טקסט ובלי נושא שאומר משהו (בדרך כלל קובץ מצורף
        בלבד — אסמכתא/צילום) ⇒ היה נבלע בשקט, בעל העסק לא ידע שכתבה. עכשיו כרטיס אחד «התקבל מייל בלי טקסט — בדקו בתיבה»,
        **בלי** השהיה/שינוי מצב (אין מה לסווג). שולח לא מוכר ⇒ כמו קודם (התעלמות — אין למי לשייך). כרטיס פתוח אחד ללקוח
        (מייל נוסף כזה לפני «טופל» לא מוסיף כרטיס). בלי PII בגוף — השיוך דרך customer_id."""
        custs = self._find_customers("email", addr)
        if not custs:
            return
        cid = custs[0]["id"] if len(custs) == 1 else None
        if cid is not None and self.db.one("SELECT 1 FROM messages WHERE intent=? AND needs_owner=1 AND customer_id=?",
                                           (self.EMAIL_NO_TEXT, cid)):
            return
        body = ("התקבל מייל מהלקוח/ה בלי טקסט (כנראה קובץ מצורף בלבד — אולי אסמכתת תשלום). "
                "גבי לא יכול/ה לקרוא קבצים — בדקו בתיבת הדואר. התזכורות לא שונו."
                + ("" if cid is not None else f" הכתובת משותפת ל-{len(custs)} לקוחות."))
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,created_at)"
                  " VALUES(?,'system','owner',?,?,1,?,?)",
                  (cid, body, self.EMAIL_NO_TEXT, key + ":no_text", _iso(self.clock())))
        self.audit("system", self.EMAIL_NO_TEXT, {"customer": cid, "shared": len(custs)})

    @staticmethod
    def _payload_to(payload: str | None) -> str | None:
        """מנהל 608 (מבקר 391 · FFFFF 🟡): כתובת היעד מרשומת השליחה. payload פגום / שאינו אובייקט (`[1]`, `5`, `"x"`) /
        `to` שאינו מחרוזת ⇒ None («אין נמען ברשומה» ⇒ unverified) — לא AttributeError שמפיל את ה-webhook ב-500 בכל
        ניסיון חוזר (תלונת ספאם §30א / bounce קבוע לא נקלטו)."""
        try:
            to = jsonsafe.loads_obj(payload or "{}").get("to")
        except ValueError:
            return None
        return (clean_email(to) or None) if isinstance(to, str) else None

    def _email_complaint(self, c: dict) -> dict:
        """תלונת ספאם ⇒ suppress למייל שאליו נשלחה ההודעה + התראה לבעל העסק, פעם אחת. SMS לא נעצר אוטומטית.

        critic סבב 189 (🟠) + הכרעת ראש צוות: כל שולח יכול לכתוב `Feedback-Type: abuse` + `Original-Rcpt-To: <לקוח אחר>`
        ⇒ הסרה קבועה של המייל של הלקוח + כרטיס כוזב. עכשיו תלונה נקלטת **רק** כשהיא מתייחסת למייל ששלחנו: ה-Message-ID
        המקורי תואם רשומת שליחה שלנו, ו-Original-Rcpt-To (כשמופיע) תואם לכתובת שאליה המייל נשלח בפועל. אחרת ⇒ audit
        בלבד (בלי כתובות), שום דבר לא נעצר. בלי Original-Rcpt-To (שדה אופציונלי ב-RFC 5965) ⇒ הכתובת מהרשומה שלנו."""
        row = sent_to = None
        for mid in c["message_ids"]:
            row = self.db.one("SELECT customer_id, payload FROM messages WHERE direction='out' AND channel='email' "
                              "AND provider_id=?", (mid,))
            if row:
                sent_to = self._payload_to(row["payload"])   # מנהל 608 (מבקר 391 · FFFFF)
                break
        why = ("no_message_id" if not c["message_ids"] else "not_our_message" if row is None else
               "no_recipient_on_record" if not sent_to else
               "recipient_mismatch" if c["recipient"] and clean_email(c["recipient"]) != sent_to else None)
        if why:
            self.audit("system", "email_complaint_unverified", {"type": c["type"], "reason": why})
            return {"complaint": "unverified", "reason": why}
        addr, cid = sent_to, row["customer_id"]
        already = self.suppressed("email", addr)
        self.suppress("email", addr, "spam_complaint")
        if cid is None:
            row = self.db.one("SELECT id FROM customers WHERE lower(email)=?", (addr.lower(),))
            cid = row["id"] if row else None
        if not already and cid is not None:
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                      "created_at) VALUES(?,'system','email',?, 'email_complaint', 1, ?)",
                      (cid, "הלקוח סימן את מייל התזכורת כספאם. מיילים אליו נעצרו (סעיף 30א). "
                       "SMS ממשיך עד שתחליט/י אחרת.", _iso(self.clock())))
        self.audit("system", "email_complaint", {"customer": cid, "type": c["type"]})
        return {"complaint": "suppressed", "customer": cid}

    def _email_bounce(self, b: dict) -> dict:
        """bounce ⇒ המייל היוצא שחזר. 5.x.x ⇒ 'failed' + התראה (פעם אחת) · 4.x.x ⇒ 'delayed'.

        critic 190 / QA סט #22 (כמו ARF ב-189): DSN נקלט **רק** כשהוא מתייחס למייל ששלחנו — ה-Message-ID המקורי
        (בכותרות המוחזרות / Original-Message-ID) תואם רשומת שליחה, ו-Final-Recipient (כשמופיע) תואם לכתובת שאליה
        נשלח בפועל — ושום אימות של הדומיין לא **נכשל** במפורש (spf/dkim/dmarc=fail). אחרת ⇒ audit בלבד, בלי שינוי
        מצב. בלי Authentication-Results בכלל ⇒ נקלט (ה-Message-ID האקראי הוא ההגנה מזיוף; נרשם auth_missing).
        אין יותר נפילה ל«המייל האחרון לנמען» — זה מה שאפשר לזייף."""
        row = sent_to = None
        for mid in b["message_ids"]:
            row = self.db.one("SELECT * FROM messages WHERE direction='out' AND channel='email' "
                              "AND provider_id=?", (mid,))
            if row:
                sent_to = self._payload_to(row["payload"])   # מנהל 608 (מבקר 391 · FFFFF)
                break
        auth = b.get("auth") or {"verified": False, "spf": "none", "dkim": "none", "dmarc": "none"}
        # מנהל 793: כותרת שבורה (מירכאות/סוגריים לא סגורים) = נכשל, לא «חסר» — אחרת היא מסתירה fail אמיתי
        failed_auth = not auth["verified"] and (
            "fail" in (auth["spf"], auth["dkim"], auth["dmarc"]) or bool(auth.get("malformed")))
        why = ("no_message_id" if not b["message_ids"] else "not_our_message" if row is None else
               "recipient_mismatch" if b["recipient"] and sent_to and clean_email(b["recipient"]) != sent_to else
               "auth_failed" if failed_auth else None)
        if why:
            self.audit("system", "email_bounce_unverified", {"permanent": b["permanent"], "reason": why})
            held = self._hold_unverified_bounce(b)
            return {"bounce": "unverified", "reason": why, **({"review": True} if held else {})}
        if auth["verified"] is False and not failed_auth:
            self.audit("system", "email_bounce_auth_missing", {"message": row["id"]})
        if not b["permanent"]:
            return {"bounce": "delayed", "matched": True}
        if row["delivery_status"] == "failed":
            return {"bounce": "failed", "matched": True, "final": True}
        now = _iso(self.clock())
        self.db.x("UPDATE messages SET delivery_status='failed', delivery_at=? WHERE id=?", (now, row["id"]))
        # critic 188: הכתובת שאליה יצא המייל (מה-payload; אחרת מה-DSN) מסומנת ⇒ השער מדלג על מייל אליה
        dead = self._payload_to(row["payload"]) or b["recipient"]   # מנהל 608: `to` שאינו מחרוזת לא מפיל
        if dead and b.get("address_invalid", True):
            # רק כתובת שלא קיימת (5.1.x / 5.2.1 / «user unknown»). 5.7.x = מדיניות/אבטחה: הכתובת תקינה
            self.db.x("INSERT OR IGNORE INTO email_bounces(hash,created_at) VALUES(?,?)",
                      (self.addr_hash("email", dead), now))
            text = ("המייל ללקוח חזר (הכתובת לא קיימת או חסומה). מיילים לכתובת הזו נעצרו; SMS ממשיך. "
                    "אחרי תיקון הכתובת בחשבונית ירוקה המיילים יחזרו לכתובת החדשה.")
        else:
            text = (f"המייל ללקוח נדחה על ידי שרת הדואר שלו ({b.get('code') or 'דחייה'}: מדיניות/אבטחה), "
                    "אבל הכתובת קיימת — היא לא נחסמה. אם זה חוזר, כדאי לברר עם הלקוח.")
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
                  " VALUES(?,'system','email',?, 'email_bounced', 1, ?)", (row["customer_id"], text, now))
        self.audit("system", "email_bounced", {"message": row["id"], "code": b.get("code", ""),
                                               "address_invalid": bool(b.get("address_invalid", True))})
        streak = self._policy_streak(dead, row["customer_id"], str(b.get("code") or ""), now)
        return {"bounce": "failed", "matched": True, **({"policy_streak": streak} if streak else {})}

    POLICY_STREAK_CARD = 3

    def _policy_streak(self, addr: str | None, customer_id: int, code: str, now: str) -> int:
        """הכרעת מקשר (q22-10): 5.7.x לא חוסם כתובת. אבל אותה כתובת שמחזירה 5.7.x שלוש פעמים ברצף ⇒ כרטיס
        email_policy_repeat לבעל העסק (פעם אחת לרצף) — לא חסימה. כל קוד אחר לכתובת מאפס את הרצף."""
        if not addr:
            return 0
        h = self.addr_hash("email", addr)
        if not code.startswith("5.7."):
            self.db.x("DELETE FROM email_policy_streak WHERE hash=?", (h,))
            return 0
        self.db.x("INSERT INTO email_policy_streak(hash,count,carded,updated_at) VALUES(?,1,0,?) "
                  "ON CONFLICT(hash) DO UPDATE SET count=count+1, updated_at=excluded.updated_at", (h, now))
        r = self.db.one("SELECT count, carded FROM email_policy_streak WHERE hash=?", (h,))
        if r["count"] >= self.POLICY_STREAK_CARD and not r["carded"]:
            self.db.x("UPDATE email_policy_streak SET carded=1 WHERE hash=?", (h,))
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
                      " VALUES(?,'system','email',?, 'email_policy_repeat', 1, ?)",
                      (customer_id, f"המייל ללקוח נדחה {r['count']} פעמים ברצף מסיבת מדיניות/אבטחה ({code}). "
                       "הכתובת לא נחסמה. לרוב זו בעיה אצל השולח (הגדרות SPF/DKIM/DMARC של הדומיין, מוניטין "
                       "או תוכן) — כדאי לבדוק, או לברר עם הלקוח אם הוא חוסם את המיילים שלנו.", now))
            self.audit("system", "email_policy_repeat", {"customer": customer_id, "count": r["count"]})
        return int(r["count"])

    def sms_webhook_019(self, raw: bytes, *, type_hint: str = "") -> dict:
        try:
            return self._sms_webhook_019(raw, type_hint=type_hint)
        except Exception:
            self._release_webhook("019:" + hashlib.sha256(raw).hexdigest())
            raise

    def _sms_webhook_019(self, raw: bytes, *, type_hint: str = "") -> dict:
        import hashlib
        from urllib.parse import parse_qs

        key = "019:" + hashlib.sha256(raw).hexdigest()
        f = {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace")).items()}
        # התיעוד של 019: ה-URL מוגדר לכל סוג push בנפרד, ובגוף ה-DLR **אין** type. בלי זיהוי לפי צורה, DLR
        # אמיתי (shipment_id+status, בלי message) נחשב incoming_sms בלי טקסט ⇒ נבלע בשקט
        kind = f.get("type") or type_hint or (
            "dlr" if f.get("shipment_id") and "status" in f and "message" not in f else "incoming_sms")
        # critic סבב 42: התפיסה לפני העיבוד (הרשומה ב-messages נכתבת רק בסוף ⇒ חלון לעיבוד כפול).
        # מנהל 518 (מבקר 329🟠 EE): ב-SMS נכנס של 019 אין מזהה ואין זמן בגוף ⇒ sha256(raw) זהה גם כשהלקוחה כותבת
        # שוב אותו נוסח ימים אחר כך («שילמתי», «?»). כפילות = retry של הספק בלבד ⇒ חלון קצר
        # (SMS_INBOUND_DEDUPE_MIN); אחריו המפתח נתפס מחדש והודעה זהה מעובדת כרגיל.
        window = self.SMS_INBOUND_DEDUPE_MIN if kind == "incoming_sms" else None
        if not self._claim_webhook(key, window_min=window) or self._webhook_seen(key, window_min=window):
            return {"ok": True, "duplicate": True}
        if kind == "blacklist" and f.get("phone"):
            # מבקר סבב 3: גם מספר שעוד לא ב-DB נחסם (לקוח שיתווסף אחר כך עם המספר לא יקבל SMS)
            self.suppress("sms", f["phone"], "carrier_blacklist")
            for cust in self._find_customers("sms", f["phone"]):   # טלפון משותף ⇒ כולם
                self._opt_out(cust["id"], "carrier_blacklist")
            res: dict = {"ok": True, "kind": kind}
        elif kind == "incoming_sms" and f.get("phone") and f.get("message") is not None:
            res = {"ok": True, "kind": kind, **self.inbound("sms", f["phone"], f["message"])}
        elif kind == "dlr":
            from .integrations.sms import dlr_019_category, parse_019_dlr
            pid, st = parse_019_dlr(f)
            cat = dlr_019_category(f)
            is201 = cat == "blocked" and f.get("status", "").strip() == "201"
            res = {"ok": True, "kind": kind, **self.delivery_report("019", pid, st, category=cat,
                                                                     blacklist=is201)} if pid \
                else {"ok": True, "kind": kind, "ignored": True}
            if cat == "blocked" and f.get("status", "").strip() == "201" and res.get("matched"):
                # 201 «נחסם לפי בקשה» = כמו push מסוג blacklist ⇒ אותו טיפול: עצירת SMS למספר
                self._dlr_019_blacklist(pid)
        else:
            res = {"ok": True, "kind": kind, "ignored": True}
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at)"
                  " VALUES(NULL,'webhook','sms',?,?,?)", (kind, key, _iso(self.clock())))
        return res

    def _dlr_019_blacklist(self, pid: str, provider: str = "019") -> None:
        """DLR 201 «נחסם לפי בקשה». מבקר 265🟠: החסימה חלה על המספר **שאליו נשלחה ההודעה** (`to` ברשומת השליחה),
        לא על הטלפון הנוכחי של הלקוח — DLR מאוחר אחרי שהמקור עדכן טלפון חסם את המספר החדש והסיר את הלקוח, והמספר
        שבאמת חסם נשאר פתוח. מסירים רק לקוחות שזה עדיין הטלפון שלהם; לקוח שהטלפון שלו כבר אחר ⇒ כרטיס לבעל העסק."""
        row = self.db.one("SELECT m.customer_id, m.payload, c.phone FROM messages m LEFT JOIN customers c "
                          "ON c.id=m.customer_id WHERE m.direction='out' AND m.provider=? AND m.provider_id=?",
                          (provider, pid))
        if not row:
            return
        try:
            sent_to = str(jsonsafe.loads(row["payload"] or "{}").get("to") or "")
        except (ValueError, AttributeError):
            sent_to = ""
        sent_to = sent_to or (row["phone"] or "")          # רשומה ישנה בלי payload ⇒ ההתנהגות הקודמת
        if not normalize_il_phone(sent_to):
            return
        self.suppress("sms", sent_to, "carrier_blacklist")
        hit = self._find_customers("sms", sent_to)
        for cust in hit:                                     # טלפון משותף ⇒ כולם
            self._opt_out(cust["id"], "carrier_blacklist")
        cid = row["customer_id"]
        if cid is not None and row["phone"] is not None and all(c["id"] != cid for c in hit):
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at)"
                      " VALUES(?,'system','sms',?, 'carrier_blacklist_old_phone', 1, ?)",
                      (cid, "המספר הקודם של הלקוח חסם הודעות (דיווח מספק ה-SMS). המספר הקודם נעצר; "
                            "המספר הנוכחי שלו לא נחסם וההודעות ממשיכות אליו.", _iso(self.clock())))
            self.audit("system", "carrier_blacklist_old_phone", {"customer": cid})

    def sms_webhook_inforu(self, raw: bytes) -> dict:
        try:
            return self._sms_webhook_inforu(raw)
        except Exception:
            self._release_webhook("inforu:" + hashlib.sha256(raw).hexdigest())
            raise

    def _sms_webhook_inforu(self, raw: bytes) -> dict:
        """DLR של InforU (ספק הגיבוי). בלי זה SMS שיצא בגיבוי ולא נמסר נשאר 'sent' לנצח, ובעל העסק
        לא מקבל התראה. JSON או form; התאמה לפי המזהה של InforU, או לפי המזהה שלנו (CustomerMessageId)."""
        import json as _json
        from urllib.parse import parse_qs

        from .integrations.sms import inforu_dlr_category, parse_inforu_dlr

        key = "inforu:" + hashlib.sha256(raw).hexdigest()
        if not self._claim_webhook(key) or self.db.one("SELECT 1 FROM messages WHERE message_id=?", (key,)):
            return {"ok": True, "duplicate": True}
        text = raw.decode("utf-8", "replace").strip()
        try:
            f = _json.loads(text) if text.startswith("{") else \
                {k: v[0] for k, v in parse_qs(text).items()}
        except (ValueError, RecursionError):   # מנהל 598: JSON מקונן עמוק ⇒ «התעלמנו», לא 500 + retry אינסופי
            f = {}
        f = f if isinstance(f, dict) else {}
        pid, ours, st = parse_inforu_dlr(f)
        icat = inforu_dlr_category(f)   # מבקר 569: «Blocked» ⇒ blocked, לא «לבדוק את המספר»
        if not pid and ours:
            row = self.db.one("SELECT provider_id FROM messages WHERE direction='out' AND "
                              "provider='inforu' AND message_id=?", (ours,))
            pid = (row["provider_id"] or "") if row else ""
        # BACKLOG 1334: מאחורי דגל (חוזה לא מאומת) — «Blocked» ⇒ כמו 019 קוד 201: עצירת SMS למספר שאליו נשלח
        bl = self.s.inforu_blocked_suppress and icat == "blocked" and st == "failed"
        res = {"ok": True, "kind": "dlr", **self.delivery_report("inforu", pid, st, category=icat,
                                                                  blacklist=bl)} if pid \
            else {"ok": True, "kind": "dlr", "ignored": True}
        if res.get("matched") is False and ours:
            row = self.db.one("SELECT provider_id FROM messages WHERE direction='out' AND "
                              "provider='inforu' AND message_id=?", (ours,))
            if row and row["provider_id"]:
                pid = row["provider_id"]
                res = {"ok": True, "kind": "dlr", **self.delivery_report("inforu", pid, st, category=icat,
                                                                          blacklist=bl)}
        if bl and res.get("matched"):
            self._dlr_019_blacklist(pid, "inforu")
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at)"
                  " VALUES(NULL,'webhook','sms','dlr',?,?)", (key, _iso(self.clock())))
        return res

    SMS_INBOUND_DEDUPE_MIN = 15

    def _claim_webhook(self, key: str, *, window_min: int | None = None) -> bool:
        """critic סבב 42: True רק לבקשה הראשונה עם המפתח הזה (אטומי). retry של הספק / worker שני ⇒ False.
        מנהל 518: window_min ⇒ מפתח שנתפס לפני יותר מ-window_min דקות נתפס מחדש (UPDATE מותנה — עדיין אטומי)."""
        now = _iso(self.clock())
        if self.db.update("INSERT OR IGNORE INTO webhook_dedupe(key, at) VALUES(?,?)", (key, now)) == 1:
            return True
        if window_min is None:
            return False
        cutoff = _iso(self.clock() - timedelta(minutes=window_min))
        return self.db.update("UPDATE webhook_dedupe SET at=? WHERE key=? AND at<=?", (now, key, cutoff)) == 1

    def _webhook_seen(self, key: str, *, window_min: int | None = None) -> bool:
        """רשומת ה-webhook ב-messages (גיבוי לטבלת ה-dedupe). window_min ⇒ רק רשומה מתוך החלון נחשבת כפילות."""
        if window_min is None:
            return bool(self.db.one("SELECT 1 FROM messages WHERE message_id=?", (key,)))
        cutoff = _iso(self.clock() - timedelta(minutes=window_min))
        return bool(self.db.one("SELECT 1 FROM messages WHERE message_id=? AND created_at>?", (key, cutoff)))

    def _release_webhook(self, key: str) -> None:
        """עיבוד נכשל ⇒ משחררים את המפתח, כדי ש-retry של הספק יעובד («הסר» לא הולך לאיבוד)."""
        self.db.x("DELETE FROM webhook_dedupe WHERE key=?", (key,))

    def has_unsub_token(self, token: str) -> bool:
        return self._unsub_customer(token) is not None

    def unsub_opted_out(self, token: str) -> bool | None:
        """None = טוקן לא קיים. אחרת: האם הלקוח של הטוקן מוסר כרגע (עמוד התוצאה של PRG ב-/u)."""
        c = self._unsub_customer(token)
        if not c:
            return None
        row = self.db.one("SELECT opted_out, phone, email FROM customers WHERE id=?", (c["id"],))
        if row is None:
            return False
        if row["opted_out"]:
            return True
        return self._targets_suppressed(self._stale_link_targets(row, self._token_sent(c)))

    @staticmethod
    def _token_sent(c) -> list:
        try:
            return jsonsafe.loads(c["sent_to"] or "[]")
        except (ValueError, TypeError, IndexError, KeyError):
            return []

    def _unsub_settled(self, c, cust) -> bool:
        """מנהל 515 (מבקר 324ℹ️): ההסרה של הטוקן הזה כבר בוצעה במלואה — «חזרה אחורה» בדפדפן / לחיצה שנייה לא
        כותבת שוב (`opt_out` / `optout_old_address` כפולים ביומן, שורה כפולה ביומן ההסרה החיצוני). «במלואה» =
        הלקוח מוסר (לא בירושה — 239) וכל הכתובות שלו ושאליהן יצא הקישור חסומות; או קישור לכתובת קודמת שכבר נחסמה.
        חסר משהו ⇒ False — ממשיכים במסלול הרגיל (שמרני: עדיף שורה כפולה מהסרה חלקית)."""
        if cust is None:
            return False
        sent = self._token_sent(c)
        if not cust["opted_out"]:
            stale = self._stale_link_targets(cust, sent)
            return bool(stale) and self._targets_suppressed(stale)
        if self._inherited_optout(cust["id"]):
            return False
        need = [(str(ch), str(h)) for ch, h in self._contact_hashes(cust)] + self._delivered_targets(sent)
        return all(self.db.one("SELECT 1 FROM suppressions WHERE hash=?", (h,)) for _, h in need)

    def unsub_settled(self, token: str) -> bool:
        """מנהל 515: לעמוד /u/ — ההסרה כבר בוצעה ⇒ מציגים «הוסרתם» במקום הטופס."""
        c = self._unsub_customer(token)
        if not c:
            return False
        cust = self.db.one("SELECT id, phone, email, opted_out FROM customers WHERE id=?", (c["id"],))
        return self._unsub_settled(c, cust)

    def unsubscribe(self, token: str) -> bool:
        c = self._unsub_customer(token)
        if not c:
            return False
        cust = self.db.one("SELECT id, phone, email, opted_out FROM customers WHERE id=?", (c["id"],))
        if self._unsub_settled(c, cust):   # מנהל 515: אידמפוטנטי — כבר הוסר, אין מה לכתוב
            return True
        stale = self._stale_link_targets(cust, self._token_sent(c)) if cust and not cust["opted_out"] else None
        if stale:   # מנהל 457 (מבקר 281🟠): נשלח לכתובת קודמת ⇒ חוסמים אותה, לא את הלקוח
            self._stale_link_opt_out(cust, stale, "link")
            return True
        self._opt_out(c["id"], "link")
        self._suppress_delivered(c["id"], self._delivered_targets(self._token_sent(c)), "link")
        return True

    def owner_opt_out(self, customer_id: int, actor: str = "owner") -> dict:
        """critic סבב 97: בעל העסק קרא הודעה שהמנוע לא זיהה כבקשת הסרה ⇒ מסיר בעצמו. אותו מסלול כמו קישור
        ההסרה (כתובת משותפת, טיוטות ממתינות) — סופי, כמו כל הסרה."""
        if not self.db.one("SELECT 1 FROM customers WHERE id=?", (customer_id,)):
            raise KeyError(customer_id)
        soft = (self.db.one("SELECT paused_reason FROM customers WHERE id=?", (customer_id,))["paused_reason"]
                or "").split(":", 1)[0] == SOFT_NO_CONTACT
        # הכרטיס שממנו בעל העסק הסיר — נסגר (הוא זה שפעל, אין צורך בהודעה).
        # משפט 20.12 N-1 (Grok): הסגירה רצה **אחרי** `_opt_out`, שכבר עצר את הטיוטה הממתינה עם הודעת
        # `draft_stopped_opt_out` («הלקוח ביקש הסרה… פנו ללקוח אישית») — הודעה מטעה על פעולה של בעל העסק עצמו.
        # עכשיו לפני: טיוטה שלא אושרה נסגרת בשקט; תשובה **שאושרה** ונעצרת — עדיין מודיעה (מידע אמיתי).
        if self._table_exists("drafts"):
            self.db.x("UPDATE drafts SET status='superseded', decided_by=? WHERE customer_id=? AND "
                      "status IN ('needs_owner','pending_approval')", (f"{actor}:opt_out", customer_id))
        self._opt_out(customer_id, "owner", actor)
        closed = 0
        if soft:
            # N-1: ההודעה הנכנסת «אל תפנו אליי» נשארה `needs_owner` ב-/owner/inbox גם אחרי ההסרה ממנה.
            # רק כשהלקוח/ה בהשהיית soft_no_contact (זה הכרטיס עם כפתור «⛔ הסרה»); הודעה רגילה לא נסגרת.
            # QA 21.12 (3fa3e118, רגרסיה של c16b8805): נסגרו **כל** ההודעות הנכנסות — גם «שילמתי אתמול 500» ⇒ בעל
            # העסק לא ידע שיש 500 ₪ לבדוק בבנק. עכשיו רק כרטיסי «אל תפנו» / לא מזוהה (intent=unknown), ולא בקשת
            # עיון/תיקון/מחיקה (גם היא unknown — יש לה מועד חוקי). טענת תשלום / מחלוקת / כל כוונה אחרת — נשארות.
            # QA 21.12 (621c423a): גם unknown אינו בהכרח «אל תפנו» — «יש לי שאלה על החשבונית 1001» נסגרה יחד איתו.
            # עכשיו רק בקשת ה-soft עצמה: הגוף מזוהה כבקשת «אל תפנו» (אותו גלאי שהשהה, `_soft_no_contact_bounded`),
            # או חזרה עליה בתוך ההשהיה («באמת, עדיף שלא תפנו») — ביטוי אי-פנייה מפורש (`_NO_CONTACT_ECHO`).
            from . import dsr
            from .inbox import _soft_no_contact_bounded
            for m in self.db.q("SELECT id, body FROM messages WHERE customer_id=? AND direction='in' AND "
                               "needs_owner=1 AND intent='unknown'", (customer_id,)):
                body = m["body"] or ""
                if (_soft_no_contact_bounded(body) or _NO_CONTACT_ECHO.search(body)) and not dsr.detect(body):
                    closed += self.db.update("UPDATE messages SET needs_owner=0 WHERE id=? AND needs_owner=1",
                                             (m["id"],))
        self.audit(actor, "owner_opt_out", {"customer": customer_id, **({"closed_cards": closed} if closed else {})})
        return dict(self.db.one("SELECT id, opted_out FROM customers WHERE id=?", (customer_id,)))

    def restore_hold(self) -> dict | None:
        """critic 175: שחזור גיבוי שעוד לא שוחרר (שליחה עצורה) — לתצוגה ב-/app/."""
        return restore_guard.active(self.db)

    def release_restore_hold(self, note: str, actor: str = "owner") -> dict:
        out = restore_guard.release(self.db, actor=actor, note=note, at=_iso(self.clock()))
        self.audit(actor, "restore_hold_released", {"restored_at": out["restored_at"]})
        return out

    def alert_actor_he(self, actor: str | None) -> str:
        """מנהל 470 (מבקר 291🟡): «על ידי …» בהתראות אבטחה לבעל העסק — שם, לא פסאודונים. user:N ⇒ שם העובד/ת
        (actor_label_he); הטוקן המשותף «owner» ⇒ «בעל העסק»; כל מבצע אחר (דמו/מערכת) ⇒ כפי שהוא. ה-audit וה-message_id
        ממשיכים לשמור את הפסאודונים — רק הטקסט שבעל העסק קורא משתנה."""
        a = actor or ""
        if a.startswith("user:") or a == "owner":
            return self.actor_label_he(a)
        return a

    def actor_label_he(self, actor: str | None) -> str:
        """מנהל 454 (מבקר 275/276ℹ️): שם אנושי למבצע פעולה — «user:N» ⇒ שם העובד/ת; אחר ⇒ «בעל העסק»."""
        a = actor or ""
        if a.startswith("user:"):
            try:
                r = self.db.one("SELECT name FROM users WHERE id=?", (int(a.split(":", 1)[1].split(":")[0]),))
            except Exception:  # noqa: BLE001 — בלי טבלת users (דמו) / מזהה פגום
                r = None
            return (r["name"] or "").strip() if r and (r["name"] or "").strip() else "עובד/ת"
        return "בעל העסק"

    def already_decided_he(self, base: str, row) -> str:
        """מנהל 454: «כבר הוכרעה/טופל» + מי ומתי (מתוך שורת היומן), כדי שהעובדת השנייה תדע מה קרה בלי לחפש."""
        if not row:
            return base
        if str(row["actor"] or "").startswith("system"):   # מנהל 456: הכרעת מערכת ⇒ בלי «על ידי»
            return base
        try:
            dt = datetime.fromisoformat(str(row["at"]))
            when = f" ב-{dt.day}.{dt.month} {dt:%H:%M}"
        except (TypeError, ValueError):  # חותמת פגומה ⇒ בלי זמן
            when = ""
        return f"{base} — על ידי {self.actor_label_he(row['actor'])}{when}"

    def decide_promise_request(self, cid: int, approve: bool, actor: str = "owner") -> dict:
        """הכרעת ראש צוות q21-19: הלקוח הבטיח לשלם במועד שמעבר ל-max_defer_days ⇒ ההבטחה התקבלה עד max_defer_days,
        ובעל העסק מכריע על המועד המבוקש. מאשר ⇒ ההשהיה (promise:until) נמשכת עד יום אחרי המועד המבוקש. מסרב ⇒ נשאר
        עד max_defer_days, ואז התזכורות חוזרות. רק על הבקשה האחרונה שעוד לא הוכרעה, ורק כשהלקוח עדיין בהשהיית הבטחה."""
        req = self.db.one("SELECT id, detail FROM audit WHERE action='promise_over_limit' "
                          "AND "
                          "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? "
                          "ORDER BY id DESC LIMIT 1", (cid,))
        if req is None:
            raise KeyError(cid)
        decided_sql = ("SELECT 1 FROM audit WHERE action IN ('promise_request_approved','promise_request_refused') "
                       "AND id>? AND json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?")
        def _already() -> ValueError:
            row = self.db.one("SELECT at, actor, action FROM audit WHERE action IN "
                              "('promise_request_approved','promise_request_refused') AND id>? "
                              "AND "
                              "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? "
                              "ORDER BY id LIMIT 1", (req["id"], cid))
            base = "הבקשה כבר הוכרעה" + (
                "" if not row else " (אושרה)" if row["action"] == "promise_request_approved" else " (נדחתה)")
            return ValueError(self.already_decided_he(base, row))

        if self.db.one(decided_sql, (req["id"], cid)):
            raise _already()
        info = _stored_json(req["detail"])
        if not _promise_info_ok(info):
            # מנהל 603: בקשה פגומה (requested/until חסר או לא תאריך) ⇒ 409 בעברית, לא KeyError⇒«לא נמצא»/הודעת Python
            raise ValueError("נתוני הבקשה פגומים — לא ניתן להכריע עליה. בדקו את השיחה ידנית")
        c = self.db.one("SELECT paused_reason, disputed FROM customers WHERE id=?", (cid,))
        if approve and not (c and (c["paused_reason"] or "").startswith("promise:until=")):
            raise ValueError("הלקוח כבר לא בהשהיית הבטחה (השהיה אחרת גוברת) — אין מה להאריך")
        until = (date.fromisoformat(info["requested"]) + timedelta(days=1)).isoformat() if approve else None
        # מבקר 276א🟡: ההכרעה נרשמת ביומן **לפני** ההשפעות, ב-INSERT מותנה (אטומי מול «כבר הוכרעה?»). היה: בדיקה
        # ביומן ואז רישום בלי תנאי ⇒ «אשר»‖«סרב» משני מכשירים — שתי ההכרעות ושתי טיוטות סותרות ללקוחה.
        # מנהל 455 (מבקר 279ב🟡): הרישום, ההשפעות וטיוטת העדכון ללקוחה — טרנזקציה אחת. היה: ההכרעה נרשמה ואז
        # כשל ב-_promise_decision_notice ⇒ «הבקשה כבר הוכרעה» בניסיון חוזר, והלקוחה לא עודכנה. עכשיו כשל ⇒ כלום לא
        # נרשם, וניסיון חוזר מצליח. (אין כאן שליחה — רק טיוטה לאישור — ולכן rollback בטוח.)
        with self.db.batch():
            if not self.db.update(
                    "INSERT INTO audit(at,actor,action,detail) SELECT ?,?,?,? WHERE NOT EXISTS (" + decided_sql + ")",
                    (_iso(self.clock()), actor, "promise_request_approved" if approve else "promise_request_refused",
                     json.dumps({"customer": cid, "requested": info["requested"]}, ensure_ascii=False),
                     req["id"], cid)):
                raise _already()
            if approve:
                # מנהל 486 (מבקר 304🟡 H): העדכון מותנה בהשהיה שנקראה. היה `WHERE id=?` בלבד ⇒ לקוחה שכתבה «אני חולקת»
                # בין הקריאה לאישור ⇒ paused_reason חזר ל-promise:until (בעל העסק ראה «הבטחה», לא «מחלוקת») ונוצרה טיוטה
                # «בעל העסק אישר» ללקוחה שחלקה. עכשיו: השהיה השתנתה ⇒ ValueError ⇒ rollback (גם רישום ההכרעה) ⇒ «רעננו».
                if not self.db.update("UPDATE customers SET paused_reason=? "
                                      "WHERE id=? AND paused_reason=? AND disputed=?",
                                      (f"promise:until={until}", cid, c["paused_reason"], c["disputed"])):
                    raise ValueError("המצב השתנה (הלקוח כבר לא בהשהיית הבטחה — ייתכן שהגיעה מחלוקת) — רעננו")
                self._ledger_hold(cid, actor, pause=f"promise:until={until}")
                self.db.x("UPDATE conversations SET pause_until=? WHERE customer_id=?", (until, cid))
                # מבקר 743: בעל העסק אישר את המועד **שהלקוח/ה ביקש/ה** ⇒ זה התאריך שמותר לצטט אם יעבור בלי תשלום
                self.audit(actor, "promise_said", {"customer": cid, "said": info["requested"], "until": until})
                # מנהל 395 (מבקר 232🟡): החשבונית שעליה ההבטחה עברה בקובץ CSV ללקוח אחר אחרי הבקשה (219א), והוא ירש את
                # השהיית ההבטחה **כפי שהייתה** (promise:until=<התקרה>). האישור הוא על החוב, לא על הטלפון ⇒ מאריכים גם
                # אותו — רק כשההשהיה שלו היא בדיוק הירושה (השהיה אחרת/חזקה יותר לא נדרסת, הבטחה משלו לא משתנה).
                inherited = f"promise:until={info['until']}"
                for r in self.moved_away_open(cid, after_audit_id=req["id"]):
                    if r["paused_reason"] == inherited:
                        self.db.x("UPDATE customers SET paused_reason=? WHERE id=? AND paused_reason=?",
                                  (f"promise:until={until}", r["customer_id"], inherited))
                        self.db.x("UPDATE conversations SET pause_until=? WHERE customer_id=?",
                                  (until, r["customer_id"]))
                        self.audit(actor, "promise_extended_moved_invoice",
                                   {"invoice": r["id"], "customer": r["customer_id"], "from": cid})
            notice = self._promise_decision_notice(cid, req["id"], info, approve)
        return {"customer": cid, "requested": info["requested"], "approved": approve,
                "paused_until": until if approve else info["until"], "customer_update": notice}

    def _promise_decision_notice(self, cid: int, req_audit_id: int, info: dict, approve: bool) -> dict | None:
        """מבקר 197א+ב: התשובה ללקוח אמרה «בעל העסק יאשר את המועד המבוקש ונעדכן אתכם» — ההכרעה לא הגיעה אליו.
        (א) טיוטה שעוד לא יצאה (ממתינה לאישור / אושרה וממתינה לחלון) ⇒ הנוסח מוחלף בנוסח הסופי וכפתורי «בדוק ואשר»
        יורדים. (ב) התשובה כבר יצאה ⇒ טיוטת עדכון חדשה **לאישור** בעל העסק (לא נשלחת לבד). לקוח שביקש הסרה ⇒ כלום."""
        if not self._table_exists("drafts"):
            return None
        from .conversation import _far_year, _he_date  # noqa: PLC0415 — אותו פורמט תאריך כמו בתשובה המקורית
        cust = self.db.one("SELECT id, name, phone, email, opted_out, disputed FROM customers WHERE id=?", (cid,))
        # מנהל 486 (מבקר 304🟡 H): לקוחה שחלקה על החוב (גם אם המחלוקת נכנסה תוך כדי ההכרעה) לא מקבלת «בעל העסק
        # אישר/בדק את בקשתכם» — המחלוקת בטיפול בעל העסק, וההודעה הבאה אליה היא שלו.
        if cust is None or cust["opted_out"] or cust["disputed"]:
            return None
        requested = date.fromisoformat(info["requested"])
        cap = date.fromisoformat(info["until"]) - timedelta(days=1)
        from .templates import first_name as _tpl_first_name
        first = _tpl_first_name(cust["name"] or "")   # מבקר 549: אותו כלל כמו בתזכורת
        today = self.clock().date()

        def _body(hi: str, dt, tail: bool) -> str:
            if approve:
                return f"שלום{hi}, בעל העסק אישר: התשלום צפוי עד {dt(requested)}. עד אז לא נשלח תזכורות."
            return (f"שלום{hi}, בעל העסק בדק את בקשתכם: נוכל להמתין עד {dt(cap)}, ולא עד {dt(requested)}. "
                    f"אחרי {dt(cap)} התזכורות יחזרו." + (" אם יש קושי — השיבו להודעה זו." if tail else ""))

        if approve:
            summary = f"עדכון ללקוח/ה: אישרת את {_he_date(requested, today)}."
        else:
            summary = f"עדכון ללקוח/ה: סירבת ל-{_he_date(requested, today)}; ההמתנה עד {_he_date(cap, today)}."
        # הטיוטה לא נכתבת מחדש במקום (מגן `test_drafts_and_plans_are_not_rewritten_in_place`: מה שיוצא = מה שבעל
        # העסק ראה ואישר) ⇒ הטיוטה הישנה מוחלפת (superseded) וטיוטה חדשה בנוסח הסופי ממתינה לאישור — גם אם הישנה
        # כבר אושרה וממתינה לחלון השליחה.
        pending = [d for d in self.db.q(
            "SELECT id, channel, owner_actions, status FROM drafts WHERE customer_id=? AND status IN "
            "('pending_approval','approved') ORDER BY id DESC", (cid,))
            if any(str(a).startswith("בדוק ואשר:") for a in _stored_seq(d["owner_actions"]))]   # מנהל 603: פגום ⇒ ()
        # מנהל 474: מותנה במצב שה-SELECT ראה — טיוטה שנתפסה בינתיים לשליחה לא נדרסת ל-superseded
        pending = [d for d in pending if self.db.update(
            "UPDATE drafts SET status='superseded', decided_by='system:promise_decision' WHERE id=? AND status=?",
            (d["id"], d["status"])) == 1]
        last = self.db.one("SELECT channel FROM drafts WHERE customer_id=? AND intent='promise' "
                           "ORDER BY id DESC LIMIT 1", (cid,))
        channel = pending[0]["channel"] if pending else last["channel"] if last else (
            "sms" if is_il_mobile(normalize_il_phone(cust["phone"])) else "email")
        if not self.inbox._addr(cust, channel):
            return None
        # מבקר 198🟡: כל הודעה ללקוח נפתחת בשם העסק (§3.1 סעיף 1) — כמו התשובה המקורית ו-`approve_draft`.
        from .conversation import Context, frame  # noqa: PLC0415
        ctx = Context(today=self.clock().date(), business=self.s.business_name, channel=channel,
                      footer_len=len("\nלהפסקה: " + self.unsub_url("x" * 22)) if channel == "sms" else 0)
        # מנהל 351 (מבקר 199): שם עסק ארוך (עד 40) + שם פרטי ארוך ⇒ הסירוב יצא 274 תווים (> 268) ⇒ בעל העסק אישר
        # והטיוטה נדחתה בשער («לא נשלחה») — הלקוח לא שמע על ההכרעה. סולם קיצור: בלי «אם יש קושי» ⇒ תאריך בלי
        # שם היום ⇒ בלי השם הפרטי. המועדים עצמם נשארים תמיד.
        # מבקר 199ב: מועד בשנה אחרת ורחוקה ⇒ עם שנה גם בסולם הקיצור (המועדים נשארים חד-משמעיים)
        def _short(d: date) -> str:
            return f"{d.day}.{d.month}" + (f".{d.year}" if _far_year(d, today) else "")

        def _full(d: date) -> str:
            return _he_date(d, today)
        hi = f" {first}" if first else ""
        ladder = [(hi, _full, True), (hi, _full, False), (hi, _short, False), ("", _short, False)]
        for step in ladder:
            body = _body(*step)
            if ctx.fits_sms(body):
                break
        body = frame(body, ctx)
        did = self.db.x(
            "INSERT INTO drafts(customer_id,channel,to_addr,body,intent,status,escalate,owner_summary,"
            "owner_actions,created_at,total_agorot) VALUES(?,?,?,?, 'promise', 'pending_approval', 'none', ?, "
            "'[]', ?, ?)",
            (cid, channel, self.inbox._addr(cust, channel),
             self.inbox._with_footer(cust, channel, body, "promise"), summary, _iso(self.clock()),
             self.inbox._open_total(cid)))
        replaced = [d["id"] for d in pending]
        self.audit("system", "promise_decision_update_drafted",
                   {"customer": cid, "draft": did, "request": req_audit_id, "replaced": replaced})
        return {"draft": did, "replaced": replaced}

    # מבקר 292ℹ️: מי ביקש בפועל. היה actor קבוע 'customer' ⇒ הסרה של עובדת/בעלים נרשמה «customer opt_out» — ראיה
    # מטעה במחלוקת «לא ביקשתי הסרה». ספק (רשימה שחורה של הספק) = system; בעלים/עובדת = המבצע שהועבר.
    _OPT_OUT_SYSTEM_VIAS = frozenset({"carrier_blacklist"})

    def _opt_out(self, cid: int, how: str, actor: str | None = None) -> None:
        self.db.x("UPDATE customers SET opted_out=1 WHERE id=?", (cid,))
        c = self.db.one("SELECT phone, email FROM customers WHERE id=?", (cid,))
        # ממצא 2.5: הסרה לפי כתובת, לא רק לפי רשומת לקוח (טלפון משותף / לקוח כפול)
        self.suppress("sms", c["phone"] or "", how)
        self.suppress("email", c["email"] or "", how)
        for inv in self.db.q("SELECT id FROM invoices WHERE customer_id=?", (cid,)):
            self._cancel_invoice(inv["id"], "opted_out")
        # critic סבב 58: תשובה שנוסחה **לפני** ההסרה («איך משלמים?» ⇒ קישור תשלום) ואושרה בלילה, יצאה בבוקר
        # אחרי שהלקוח לחץ «הסר» — כי HOW_TO_PAY ברשימת המותרים אחרי הסרה. המותר נועד לשאלה ששאל **אחרי**
        # ההסרה (טיוטה חדשה, שנוצרת מכאן והלאה). הרצון האחרון שלו הוא ההסרה ⇒ טיוטות קודמות שממתינות נעצרות.
        # אישור ההסרה עצמו (opt_out / wrong_person) לא נעצר.
        self._stop_pending_drafts(cid)
        self.audit(actor or ("system" if how in self._OPT_OUT_SYSTEM_VIAS else "customer"), "opt_out",
                   {"customer": cid, "via": how})
        # review חור 1 (הכרעת המבקר לפי הכללים, שמרני): לקוח אחר על אותו נייד/מייל הוא כמעט תמיד
        # אותו אדם או משק בית ⇒ «הסר» עוצר גם את שאר הערוצים שלו (היה: מייל לכתובת שלו נשלח).
        phone, email = normalize_il_phone(c["phone"]), (c["email"] or "").strip().lower()
        for o in self.db.q("SELECT id, phone, email FROM customers WHERE opted_out=0 AND id!=?",
                           (cid,)):
            if (phone and normalize_il_phone(o["phone"]) == phone) or \
                    (email and (o["email"] or "").strip().lower() == email):
                self.db.x("UPDATE customers SET opted_out=1 WHERE id=?", (o["id"],))
                self.suppress("sms", o["phone"] or "", how)
                self.suppress("email", o["email"] or "", how)
                for inv in self.db.q("SELECT id FROM invoices WHERE customer_id=?", (o["id"],)):
                    self._cancel_invoice(inv["id"], "opted_out")
                # critic סבב 59: גם הטיוטות של הלקוח עם הכתובת המשותפת (סבב 58 עצר רק את של המבקש)
                self._stop_pending_drafts(o["id"])
                self.audit("customer", "opt_out", {"customer": o["id"], "via": how,
                                                    "shared_contact_of": cid})

    # ---------- מנהל 658 (מבקר 426 · KKKKKKK): «מספר שגוי» של זר מול פרטים חדשים מהמקור ----------
    WRONG_NUMBER_NEW_CONTACT = "wrong_number_new_contact"
    # ההסרה נרשמה רק מ«מספר שגוי» (זר ענה בכתובת הישנה) — ולא מבקשה של הלקוח עצמו (כל via אחר)
    # (SQL קבוע — אותו תנאי מילולי בשתי השאילתות, בלי שרשור; tests/test_security + ruff S608)
    _STRANGER_ONLY_CHECK_SQL = (
        "SELECT 1 WHERE "
        "EXISTS (SELECT 1 FROM audit WHERE action='opt_out' AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.via')='wrong_number') "
        "AND NOT EXISTS (SELECT 1 FROM audit WHERE action='opt_out' AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? AND "
        "COALESCE(json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.via'),'')!='wrong_number')")
    _LIFT_WRONG_NUMBER_SQL = (
        "UPDATE customers SET opted_out=0 WHERE id=? AND opted_out=1 AND "
        "EXISTS (SELECT 1 FROM audit WHERE action='opt_out' AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.via')='wrong_number') "
        "AND NOT EXISTS (SELECT 1 FROM audit WHERE action='opt_out' AND "
        "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=? AND "
        "COALESCE(json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.via'),'')!='wrong_number') "
        # לפחות כתובת נוכחית אחת שלא ברשימת ההסרה (ה«מספר שגוי» הכניס לרשימה גם את המייל הקיים של הלקוחה —
        # לא מוציאים ממנה כאן; חוזרים בכתובת החדשה בלבד)
        "AND ((?!='' AND ? NOT IN (SELECT hash FROM suppressions)) OR "
        "(?!='' AND ? NOT IN (SELECT hash FROM suppressions)))")

    def _stranger_only_optout(self, cid: int) -> bool:
        return bool(self.db.one(self._STRANGER_ONLY_CHECK_SQL, (cid, cid)))

    def _wrong_number_new_contact(self, cid: int, prev) -> None:
        """מבקר 426 · KKKKKKK 🟡: זר כתב «זה לא המספר של דנה» ⇒ `opted_out=1` לדנה (שמרני — כל הערוצים עוצרים).
        אחר כך המקור נותן נייד/מייל **חדש** ⇒ הסנכרון כתב אותו, אבל ההסרה נשארה לתמיד ואף אחד לא ידע. הכרעת 5.12:
        «ההסרה שייכת לנמען» — וכאן הנמען שביקש הוא הזר. לא מחדשים לבד (אולי המקור טועה שוב): כרטיס אחד לבעל העסק
        לכל כתובת חדשה, וחידוש רק בלחיצה שלו (`lift_wrong_number_optout`). הכתובת החסומה / כתובת ברשימת ההסרה /
        הסרה של הלקוח עצמו ⇒ אין כרטיס. audit בלי PII."""
        c = self.db.one("SELECT opted_out, phone, email, blocked_phone, blocked_email FROM customers WHERE id=?",
                        (cid,))
        if not c or not c["opted_out"]:
            return
        fresh = []
        for ch, cur, old, blocked in (("sms", c["phone"], prev["phone"], c["blocked_phone"]),
                                      ("email", c["email"], prev["email"], c["blocked_email"])):
            if not cur:
                continue
            h = self.addr_hash(ch, cur)
            if h in {self.addr_hash(ch, old) if old else "", self.addr_hash(ch, blocked) if blocked else ""}:
                continue   # לא חדש / זו הכתובת של הזר
            if self.suppressed(ch, cur):
                continue
            fresh.append((ch, h))
        if not fresh or not self._stranger_only_optout(cid):
            return
        for ch, h in fresh:
            key = f"{self.WRONG_NUMBER_NEW_CONTACT}:{cid}:{h[:16]}"
            if self.db.one("SELECT 1 FROM messages WHERE intent=? AND message_id=?",
                           (self.WRONG_NUMBER_NEW_CONTACT, key)):
                continue
            what = "מספר טלפון חדש" if ch == "sms" else "כתובת מייל חדשה"
            body = (f"התקבל מהמקור {what} ללקוח הזה. הפרטים הקודמים סומנו «מספר שגוי» על ידי מי שענה שם — "
                    "לא הלקוח עצמו — ולכן התזכורות אליו עצורות. אם הפרטים החדשים נכונים, חדשו את התזכורות; "
                    "אם לא — השאירו עצור.")
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,message_id,"
                      "created_at) VALUES(?,'system','owner',?,?,1,?,?)",
                      (cid, body, self.WRONG_NUMBER_NEW_CONTACT, key, _iso(self.clock())))
            self.audit("system", self.WRONG_NUMBER_NEW_CONTACT, {"customer": cid, "channel": ch})

    def lift_wrong_number_optout(self, customer_id: int, actor: str = "owner") -> dict:
        """מנהל 658 (KKKKKKK): בעל העסק מאשר שהפרטים החדשים נכונים ⇒ ההסרה שנרשמה מ«מספר שגוי» של זר מבוטלת.
        באותה פקודה: רק כשכל ההסרות על שם הלקוח הן «מספר שגוי», ולפחות כתובת נוכחית אחת שלו לא ברשימת ההסרה (§30א —
        בקשת הסרה של הלקוח עצמו לא מבוטלת כאן). רשימת ההסרה לא נוגעת: הכתובת של הזר — וגם מייל קיים שנכנס אליה
        יחד איתה ב-`_opt_out` — נשארים חסומים; התזכורות הבאות (בתכנון הבא) יוצאות רק לכתובת החדשה."""
        c = self.db.one("SELECT phone, email FROM customers WHERE id=?", (customer_id,))
        if not c:
            raise KeyError(customer_id)
        if not (c["phone"] or c["email"]):
            raise ValueError("אין ללקוח טלפון או מייל חדשים — עדכנו את הפרטים במקור קודם")
        hashes = (self.addr_hash("sms", c["phone"]) if c["phone"] else "",
                  self.addr_hash("email", c["email"]) if c["email"] else "")
        if not self.db.update(self._LIFT_WRONG_NUMBER_SQL, (customer_id, customer_id, customer_id,
                                                            hashes[0], hashes[0], hashes[1], hashes[1])):
            raise ValueError("ההסרה של הלקוח לא נרשמה רק מ«מספר שגוי» (או שהפרטים שלו ברשימת ההסרה) — "
                             "אי אפשר לחדש כאן")
        self.db.x("UPDATE conversations SET state='idle', updated_at=? WHERE customer_id=? AND state='opted_out'",
                  (_iso(self.clock()), customer_id))
        self.db.x("UPDATE messages SET needs_owner=0 WHERE customer_id=? AND intent=? AND needs_owner=1",
                  (customer_id, self.WRONG_NUMBER_NEW_CONTACT))
        self.audit(actor, "wrong_number_optout_lifted", {"customer": customer_id})
        # מבקר 554 (DDDDDDDDDDDD): גם ביומן השלילות — שחזור גיבוי לא מסיר אותה שוב מהסרת ה-wrong_number שקדמה
        ext = self.db.one("SELECT external_id FROM customers WHERE id=?", (customer_id,))["external_id"]
        if restore_guard.revoke("cust_wn_lift", restore_guard.customer_key(ext, customer_id),
                                at=_iso(self.clock())) == "failed":
            self.audit(actor, "revocation_ledger_failed", {"customer": customer_id, "kind": "cust_wn_lift"})
        return dict(self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,)))

    def _own_optout(self, cid: int, c) -> bool:
        """הסרה של הלקוח עצמו: הכתובת שלו ברשימת ההסרה, או audit `opt_out` על שמו."""
        if (c["phone"] and self.suppressed("sms", c["phone"])) or (c["email"] and self.suppressed("email", c["email"])):
            return True
        return bool(self.db.one("SELECT 1 FROM audit WHERE action='opt_out' AND "
                                "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?", (cid,)))

    def _carry_consent_on_move(self, prev, from_cid: int, to_cid: int, invoice_id: int) -> None:
        """הכרעת ראש צוות 5.12 (סט QA #27, q27-06/07/17): הסרה **לא** עוברת בהעברת חשבונית — היא שייכת לנמען הקודם;
        הלקוח החדש כפוף רק להסכמה שלו (ולרשימת ההסרה לפי כתובת, אם הכתובת שלו היא הכתובת שהוסרה). כשהקודם ביקש
        הסרה: השהיית-בדיקה `inherited_optout` (לא opted_out, לא suppression) + כרטיס לבעל העסק **כבר בהעברה** —
        שהחשבונית הועברה ומה מצב ההסכמה של החדש; בעל העסק משחרר (`lift_inherited_optout`, בעלים בלבד). audit בלי PII."""
        if not prev["opted_out"] or self._optout_lift_covers(to_cid, from_cid):
            return
        self.db.x("UPDATE customers SET paused_reason=COALESCE(paused_reason, ?) WHERE id=?",
                  (INHERITED_OPTOUT, to_cid))
        c = self.db.one("SELECT opted_out, phone, email FROM customers WHERE id=?", (to_cid,))
        addr_blocked = bool(c and ((c["phone"] and self.suppressed("sms", c["phone"])) or
                                   (c["email"] and self.suppressed("email", c["email"]))))
        self._inherited_optout_card(to_cid, moved_invoice=invoice_id, addr_blocked=addr_blocked,
                                    own_opt_out=bool(c and c["opted_out"]))
        self.audit("system", "invoice_moved_consent", {"invoice": invoice_id, "from": from_cid, "to": to_cid,
                                                       "from_opted_out": True,
                                                       "to_opted_out": bool(c and c["opted_out"]),
                                                       "to_address_suppressed": addr_blocked, "held": True})

    def _inherited_optout(self, cid: int) -> bool:
        """מבקר 239🟡: opted_out של הלקוח הגיע **בירושה** — קובץ CSV העביר אליו חשבונית מלקוח שביקש הסרה (219א,
        `csv_contact_changed`), והוא עצמו מעולם לא ביקש: הכתובת שלו לא ברשימת ההסרה ואין audit הסרה על שמו.
        הסרה אמיתית (שלו / כתובת משותפת / שחזור — כולן מסמנות suppression או audit) ⇒ False."""
        c = self.db.one("SELECT opted_out, phone, email, paused_reason FROM customers WHERE id=?", (cid,))
        if c is not None and (c["paused_reason"] or "") == INHERITED_OPTOUT and not c["opted_out"]:
            # 5.12: השהיית-בדיקה אחרי העברה (לא opted_out) — ראו _carry_consent_on_move. הסרה **שלו** (הכתובת שלו
            # ברשימה / audit opt_out על שמו) ⇒ זו כבר לא «ירושה»
            return not self._own_optout(cid, c)
        if c is None or not c["opted_out"]:
            return False
        if (c["phone"] and self.suppressed("sms", c["phone"])) or (c["email"] and self.suppressed("email", c["email"])):
            return False
        if self.db.one("SELECT 1 FROM audit WHERE action='opt_out' AND "
                       "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?", (cid,)):
            return False
        return bool(self.db.one("SELECT 1 FROM audit WHERE action='csv_contact_changed' "
                                "AND json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.to')=?", (cid,)))

    def _inherited_optout_card(self, cid: int, *, moved_invoice: int | None = None, addr_blocked: bool = False,
                               own_opt_out: bool = False) -> None:
        """מבקר 239🟡: הודעה מלקוח שההסרה שלו ירושה, והיא אינה בקשת הסרה ⇒ לא נרשמת כבקשה שלו (בלי suppression,
        בלי audit `opt_out` על שמו — §30א). העצירה נשארת (שמרני: אין תזכורות), ובעל העסק מכריע. כרטיס אחד ללקוח."""
        key = f"inherited_optout:{cid}"
        lift = self.db.one("SELECT MAX(id) m FROM audit WHERE action='inherited_optout_lifted' "
                           "AND json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?", (cid,))
        if lift and lift["m"]:
            # מנהל 407 (מבקר 241): הסרה שעברה שוב **אחרי** ביטול (בקשת הסרה חדשה של הקודם) ⇒ כרטיס חדש
            key = f"{key}:{lift['m']}"
        if self.db.one("SELECT 1 FROM messages WHERE intent='inherited_optout' AND message_id=?", (key,)):
            return
        self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                  "message_id,created_at) VALUES(?,'system','owner',?,'inherited_optout',1,?,?)",
                  (cid, self._inherited_optout_text(moved_invoice, addr_blocked, own_opt_out, cid=cid), key,
                   _iso(self.clock())))
        self.audit("system", "inherited_optout_not_applied", {"customer": cid})

    def _inherited_optout_text(self, moved_invoice: int | None, addr_blocked: bool, own_opt_out: bool,
                               cid: int | None = None) -> str:
        """נוסח הכרטיס. בלי פרטי הלקוח הקודם (סט #27 (2): רק ביומן הביקורת) — רק מספר החשבונית ומצב ההסכמה.
        q28b-06 (23.12): שם הלקוח **החדש** (בעל הכרטיס עצמו — לא הקודם) בגוף הכרטיס, כדי שבעל העסק יידע במי מדובר
        בלי לפתוח את הכרטיס."""
        if moved_invoice is None:   # כרטיס ישן (לקוח שההסרה עברה אליו לפני 5.12 וכתב עכשיו)
            return ("חשבונית עברה בקובץ ללקוח הזה מפרטי קשר קודמים, ואיתה עברה גם בקשת הסרה של בעל הפרטים "
                    "הקודמים. הלקוח כתב עכשיו ולא ביקש הסרה — לא רשמנו זאת כבקשת הסרה שלו. תזכורות אליו עדיין "
                    "עצורות. אם זה אדם אחר שלא ביקש הסרה — עדכנו בכרטיס הלקוח.")
        num = (self.db.one("SELECT number FROM invoices WHERE id=?", (moved_invoice,)) or {"number": ""})["number"]
        consent = ("הלקוח הזה ביקש הסרה בעצמו — ההסרה שלו בתוקף." if own_opt_out else
                   "הלקוח הזה לא ביקש הסרה" + (", אבל הטלפון/המייל שלו ברשימת ההסרה — אליהם לא נשלח."
                                                 if addr_blocked else "."))
        who = (self.db.one("SELECT name FROM customers WHERE id=?", (cid,)) or {"name": ""})["name"] if cid else ""
        to = f"ללקוח הזה ({who})" if who else "ללקוח הזה"
        return (f"חשבונית {num} הועברה בקובץ מפרטי קשר קודמים {to}. בעל הפרטים הקודמים ביקש הסרה — ההסרה שייכת "
                f"לו ולא עוברת. {consent} עד שתאשרו בכרטיס הלקוח («זה אדם אחר»), תזכורות אליו מוחזקות.")

    def lift_inherited_optout(self, customer_id: int, actor: str = "owner") -> dict:
        """מנהל 405 (מבקר 240א🟡): כרטיס «ההסרה עברה בירושה» ביקש הכרעה שלא הייתה לה דרך — אין מסלול שמבטל
        opted_out. בעל העסק קובע «זה אדם אחר שלא ביקש הסרה» ⇒ ההסרה שעברה מבוטלת **רק** לו. מותר רק כשההסרה
        באמת ירושה (`_inherited_optout`: הכתובת שלו לא ברשימת ההסרה ואין בקשת הסרה על שמו) — הסרה אמיתית לא
        מבוטלת כאן. עצירות אחרות שעברו (מחלוקת/השהיה/עיכוב) נשארות. הכרטיס יורד, audit בלי PII. התזכורות
        הבאות נבנות בתכנון הבא — לאישור, כרגיל."""
        c = self.db.one("SELECT id FROM customers WHERE id=?", (customer_id,))
        if not c:
            raise KeyError(customer_id)
        if not self._inherited_optout(customer_id):
            raise ValueError("ההסרה של הלקוח לא הגיעה בירושה מפרטי קשר קודמים — אי אפשר לבטל אותה כאן")
        cc0 = self.db.one("SELECT phone, email FROM customers WHERE id=?", (customer_id,))
        h0 = (self.addr_hash("sms", cc0["phone"]) if cc0["phone"] else "",
              self.addr_hash("email", cc0["email"]) if cc0["email"] else "")
        if self.db.update("UPDATE customers SET paused_reason=NULL WHERE id=? AND paused_reason=? AND opted_out=0 "
                          "AND NOT EXISTS (SELECT 1 FROM audit WHERE action='opt_out' AND "
                          "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?) "
                          "AND NOT EXISTS (SELECT 1 FROM suppressions WHERE hash IN (?,?) AND hash!='')",
                          (customer_id, INHERITED_OPTOUT, customer_id, *h0)):
            # 5.12: השהיית-הבדיקה — שום הסרה לא הועברה; ההסכמה של הלקוח עצמו (opted_out / רשימת הסרה) נשארת כמות שהיא
            self.db.x("UPDATE messages SET needs_owner=0 WHERE customer_id=? AND intent='inherited_optout' "
                      "AND needs_owner=1", (customer_id,))
            self.audit(actor, "inherited_optout_lifted", {"customer": customer_id})
            return dict(self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,)))
        # מנהל 483: הבדיקה והביטול באותה פקודה — בקשת הסרה אמיתית של הלקוח שנכנסה בין הבדיקה לעדכון (audit
        # opt_out על שמו / הכתובת שלו נוספה לרשימת ההסרה) ⇒ לא מבוטלת (§30א); בעל העסק מקבל הודעה.
        cc = self.db.one("SELECT phone, email FROM customers WHERE id=?", (customer_id,))
        hashes = (self.addr_hash("sms", cc["phone"]) if cc["phone"] else "",
                  self.addr_hash("email", cc["email"]) if cc["email"] else "")
        if not self.db.update(
                "UPDATE customers SET opted_out=0 WHERE id=? AND opted_out=1 "
                "AND NOT EXISTS (SELECT 1 FROM audit WHERE action='opt_out' AND "
                "json_extract(CASE WHEN json_valid(detail) THEN detail END,'$.customer')=?) "
                "AND NOT EXISTS (SELECT 1 FROM suppressions WHERE hash IN (?,?) AND hash!='')",
                (customer_id, customer_id, *hashes)):
            raise ValueError("הלקוח ביקש בינתיים הסרה בעצמו — ההסרה לא בוטלה")
        # מנהל 407: מצב השיחה נשמר כ-opted_out מההודעה שנכנסה בזמן הירושה ⇒ בלי איפוס, ההודעה הבאה שלה
        # (גם «מתי צריך לשלם?») נרשמה כבקשת הסרה **שלה** (suppression + audit opt_out) — הפוך מההכרעה.
        self.db.x("UPDATE conversations SET state='idle', updated_at=? WHERE customer_id=? AND state='opted_out'",
                  (_iso(self.clock()), customer_id))
        self.db.x("UPDATE messages SET needs_owner=0 WHERE customer_id=? AND intent='inherited_optout' "
                  "AND needs_owner=1", (customer_id,))
        self.audit(actor, "inherited_optout_lifted", {"customer": customer_id})
        return dict(self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,)))

    def _close_purged_drafts(self, now: str) -> int:
        """מנהל 614 (מבקר 398 · MMMMM🟡): ההתממה מרוקנת טיוטות (בלי שם/תוכן/כתובת) — טיוטה שעוד חיכתה
        (pending_approval/needs_owner/approved) נשארה בתור ככרטיס רפאים, «אישור» עבר ונתקע approved לנצח
        (`flush` לא שולח ולא מנקה). עכשיו ⇒ superseded (`system:purged`) + שיחה ⇒ idle. רץ על כל לקוח
        מותמם ⇒ גם ריפוי של מה שהותמם לפני 614. 'sending' לא נגוע (כבר בדרך)."""
        if not self._table_exists("drafts"):
            return 0
        rows = self.db.q("SELECT d.id, d.customer_id, d.status FROM drafts d JOIN customers c ON "
                         "c.id=d.customer_id WHERE c.purged_at IS NOT NULL AND d.status IN "
                         "('pending_approval','needs_owner','approved')")
        done: dict[int, int] = {}
        for d in rows:
            if self.db.update("UPDATE drafts SET status='superseded', decided_by='system:purged', decided_at=? "
                              "WHERE id=? AND status=?", (now, d["id"], d["status"])) == 1:
                done[d["customer_id"]] = done.get(d["customer_id"], 0) + 1
        for cid, n in done.items():
            if self._table_exists("conversations"):
                self.db.x("UPDATE conversations SET state='idle', offered_plan=NULL, updated_at=? "
                          "WHERE customer_id=? AND state NOT IN ('idle','opted_out')", (now, cid))
            self.audit("system", "drafts_purged", {"customer_id": cid, "n": n})
        return sum(done.values())

    def _close_purged_dsr_deletions(self, now: str) -> int:
        """מנהל 618 (מבקר 401 · PPPPP🟡): בקשת **מחיקה** פתוחה לא דוחה התממה (615 — ההתממה עונה עליה), אבל
        נשארה פתוחה במרשם (בלי לקוח) ו-`dsr.sweep` פתח «נותרו N ימים» ואז «⚠️ עברה את המועד» על מחיקה שבוצעה.
        עכשיו ⇒ done + תיעוד «נמחק בהתממה» + יומן `dsr_closed` (actor=system, by_purge). רץ על כל לקוח מותמם ⇒
        ריפוי גם למה שהותמם לפני 618. עיון/תיקון — לא נסגרות כאן (הן דוחות התממה; מעבר לתקרה בעל העסק מכריע)."""
        if not self._table_exists("dsr"):
            return 0
        from . import dsr as _dsr
        n = 0
        for r in self.db.q("SELECT d.id, d.due_at FROM dsr d JOIN customers c ON c.id=d.customer_id WHERE "
                           "c.purged_at IS NOT NULL AND d.kind='deletion' AND d.status='open'"):
            note = f"נמחק בהתממה אוטומטית ({now[:10]}) — פרטי הלקוח, ההודעות והטיוטות רוקנו."
            if self.db.update("UPDATE dsr SET status='done', done_at=?, note=? WHERE id=? AND status='open'",
                              (now, note, r["id"])) != 1:
                continue
            late = _dsr.days_left(datetime.fromisoformat(r["due_at"]), self.clock()) < 0
            self.audit("system", "dsr_closed", {"dsr": r["id"], "late": late, "by_purge": True})
            _dsr.resolve_cards(self, r["id"], "by_purge")   # מנהל 770
            n += 1
        return n

    def _close_purged_cards(self, now: str) -> int:
        """מנהל 616 (מבקר 400 · OOOOO🟡): ההתממה מרוקנת את גוף ההודעות — כרטיס «דורש טיפול שלך» של הלקוח
        (callback/legal/dispute, `needs_owner=1`) שעוד היה פתוח (דחה את ההתממה עד תקרת 180 יום, 158א) הגיע
        ל-/owner/inbox ולמונה תדרוך הבוקר ריק: בלי שם, טלפון ותוכן. עכשיו ⇒ needs_owner=0 + יומן
        `owner_cards_purged` פעם אחת ללקוח. רץ על כל לקוח מותמם ⇒ גם ריפוי של מה שהותמם לפני 616."""
        rows = self.db.q("SELECT m.id, m.customer_id FROM messages m JOIN customers c ON c.id=m.customer_id "
                         "WHERE c.purged_at IS NOT NULL AND m.needs_owner=1 AND m.body=''")
        # מנהל 618 (מבקר 401 · PPPPP): רק כרטיסים שההתממה רוקנה — התראה עם תוכן שנוצרה אחרי ההתממה
        # (למשל «עברה את המועד» על בקשת עיון מעבר לתקרה) נשארת גלויה לבעל העסק
        done: dict[int, int] = {}
        for m in rows:
            if self.db.update("UPDATE messages SET needs_owner=0 WHERE id=? AND needs_owner=1 AND body=''",
                              (m["id"],)) == 1:
                done[m["customer_id"]] = done.get(m["customer_id"], 0) + 1
        for cid, n in done.items():
            self.audit("system", "owner_cards_purged", {"customer_id": cid, "n": n})
        return sum(done.values())

    def _stop_pending_drafts(self, cid: int) -> None:
        """critic סבב 58–59: טיוטות שנוסחו לפני ההסרה וממתינות (לאישור או לחלון) לא יוצאות אחריה, גם בכוונות
        שמותרות אחרי הסרה (איך משלמים / עותק / חזרו אליי) — המותר נועד לשאלה שנשאלה *אחרי* ההסרה.
        אישור ההסרה עצמו (opt_out / wrong_person) לא נעצר."""
        if self._table_exists("drafts"):
            self._stop_drafts(self.db.q(
                "SELECT id, customer_id, status FROM drafts WHERE customer_id=? AND status IN "
                "('pending_approval','approved') AND intent NOT IN ('opt_out','wrong_person')", (cid,)))

    def _hold_pending_drafts(self, cid: int) -> int:
        """מנהל 359: סימון קטין/פטירה/חדלות פירעון (ר-6) עוצר טיוטות ממתינות. בלי כרטיס לבעל העסק — הוא סימן
        עכשיו; `approve_draft` מסביר למה הטיוטה לא תישלח (decided_by='system:owner_hold'). אישור הסרה /
        «מספר שגוי» לא נעצרים (כמו בהסרה)."""
        if not self._table_exists("drafts"):
            return 0
        rows = self.db.q("SELECT id, status FROM drafts WHERE customer_id=? AND status IN "
                         "('pending_approval','approved') AND intent NOT IN ('opt_out','wrong_person')", (cid,))
        # מנהל 474: מותנה במצב שה-SELECT ראה (sending/נשלחה בינתיים ⇒ לא נספרת כ«נעצרה»)
        return sum(1 for d in rows if self.db.update(
            "UPDATE drafts SET status='superseded', decided_by='system:owner_hold' WHERE id=? AND status=?",
            (d["id"], d["status"])) == 1)

    HELD_DRAFT_REVIVE_DAYS = 180   # מנהל 619: תשובה ישנה מזה (DB מלפני התיקון / השהיה ארוכה מאוד) לא חוזרת

    def _revive_held_drafts(self, cid: int) -> int:
        """מנהל 619 (מבקר 402 · RRRRR): «חידוש» אחרי סימון ר-6 מחזיר לאישור את התשובות שהסימון עצר
        (`system:owner_hold`) — אחרת «איך אפשר לשלם?» נשאר בלי תשובה ובלי כרטיס. חוזרות ל-`pending_approval`
        (גם מה שאושר לפני הסימון — אישור ישן לא נשלח בלי עין חדשה) עם הערה בכרטיס. לא חוזרות: הצעת פריסה
        (התאריכים/הסכום כבר לא תקפים — שולחים הצעה חדשה), לקוח מותמם, אחרי הסרה (רק מה שמותר אחרי הסרה),
        ותשובה בת יותר מ-180 יום. מותנה במצב (superseded+owner_hold) ⇒ ריצה כפולה לא מחזירה פעמיים."""
        if not self._table_exists("drafts"):
            return 0
        c = self.db.one("SELECT opted_out, purged_at FROM customers WHERE id=?", (cid,))
        if c is None or c["purged_at"]:
            return 0
        from .inbox import _ALLOWED_AFTER_OPT_OUT, _MONEY_INTENTS
        cutoff = self.clock() - timedelta(days=self.HELD_DRAFT_REVIVE_DAYS)
        open_total = self.db.one("SELECT COALESCE(SUM(amount_agorot),0) t FROM invoices "
                                 "WHERE customer_id=? AND status='open'", (cid,))["t"]
        n = 0
        for d in self.db.q("SELECT id, intent, plan_id, created_at, body, total_agorot FROM drafts "
                           "WHERE customer_id=? AND status='superseded' AND decided_by='system:owner_hold' "
                           "ORDER BY id", (cid,)):
            if d["plan_id"] or (c["opted_out"] and d["intent"] not in _ALLOWED_AFTER_OPT_OUT):
                continue
            # מנהל 630 (מבקר 409 · CCCCCC): תשובת גבייה שנוסחה על יתרה שהשתנתה בזמן ההשהיה (שולם/נסגר/עודכן)
            # לא חוזרת לתור — הסכום בה כבר לא נכון, ואישורה היה נדחה ממילא (amount_changed) ⇒ רק רעש.
            # התזכורות שחוזרות לאישור אחרי «חידוש» נושאות את היתרה הנוכחית. נרשם ביומן.
            money = "₪" in (d["body"] or "") or d["intent"] in _MONEY_INTENTS
            if money and d["total_agorot"] is not None and open_total != d["total_agorot"]:
                self.db.update("UPDATE drafts SET decided_by='system:held_amount_changed' WHERE id=? "
                               "AND status='superseded' AND decided_by='system:owner_hold'", (d["id"],))
                self.audit("system", "held_draft_not_revived", {"draft": d["id"], "why": "amount_changed",
                                                                "was": d["total_agorot"], "now": open_total})
                continue
            try:   # תאריך פגום/בלי אזור זמן ⇒ לא מחזירים (fail-closed, כמו 606)
                if _dt(d["created_at"]) < cutoff:
                    continue
            except (TypeError, ValueError):
                continue
            n += self.db.update(
                "UPDATE drafts SET status='pending_approval', decided_by=NULL, decided_at=NULL, "
                "owner_summary=COALESCE(owner_summary,'') || ? WHERE id=? AND status='superseded' "
                "AND decided_by='system:owner_hold'",
                (" ⏸ התשובה נעצרה בזמן ההשהיה — לבדוק שעדיין רלוונטית לפני אישור.", d["id"])) == 1
        return n

    def _stop_drafts(self, rows) -> None:
        """critic סבב 60: עוצר את הטיוטות **ומודיע לבעל העסק**. בסבבים 58–59 הטיוטה נעלמה בשקט מהתור, גם כשבעל
        העסק כבר אישר אותה ⇒ הוא חשב שהלקוח קיבל את קישור התשלום. הודעה אחת לכל לקוח (כמה טיוטות ⇒ ספירה)."""
        by: dict[int, list] = {}
        for d in rows:
            # מנהל 474: מותנה במצב שה-SELECT ראה. טיוטה שנתפסה בינתיים לשליחה (sending) כבר בדרך — היא לא
            # «נעצרה», ובעל העסק לא מקבל «לא נשלחה» על הודעה שיצאה. ההסרה עצמה חלה על כל שליחה מכאן והלאה.
            if self.db.update("UPDATE drafts SET status='superseded', decided_by='system:opted_out' WHERE id=? "
                              "AND status=?", (d["id"], d["status"])) != 1:
                self.audit("system", "draft_stop_skipped", {"draft": d["id"], "why": "opted_out"})
                continue
            by.setdefault(d["customer_id"], []).append(d)
        for cid, ds in by.items():
            c = self.db.one("SELECT name FROM customers WHERE id=?", (cid,))
            who = (c["name"] if c and c["name"] else "הלקוח")
            approved = sum(1 for d in ds if d["status"] == "approved")
            what = ("התשובה שאישרתם" if approved else "התשובה שהוכנה") if len(ds) == 1 else \
                f"{len(ds)} תשובות שהוכנו" + (f" (מהן {approved} שאישרתם)" if approved else "")
            body = (f"{what} ל{who} לא {'נשלחה' if len(ds) == 1 else 'נשלחו'}: הלקוח ביקש הסרה אחרי "
                    f"{'שהיא נוסחה' if len(ds) == 1 else 'שהן נוסחו'}, ולכן אסור לשלוח. אם צריך, פנו ללקוח אישית.")
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,created_at) "
                      "VALUES(?,'system','owner',?,'draft_stopped_opt_out',1,?)", (cid, body, _iso(self.clock())))

    def _reply(self, cust, channel: str, text: str, now: datetime) -> str | None:
        """שליחה ביוזמת בעל העסק (למשל אישור פריסה). עוברת בשער ונושאת קישור הסרה (ממצא 2.3.5).
        מחוץ לחלון ⇒ לא נשלחת עכשיו (None); המתקשר אחראי לתור."""
        unsub = self.unsub_url(self.new_unsub_token(cust["id"], channel))
        if channel == "sms":
            to = normalize_il_phone(cust["phone"])
            if not is_il_mobile(to):
                return None
            msg = Message("sms", to, f"{self.s.business_name}: {text} להסרה: {unsub}")
        else:
            if not valid_email(cust["email"]):
                return None
            msg = Message("email", cust["email"], f"{text}\n\nלהסרה מתזכורות: {unsub}",
                          subject=f"תשובה מ-{self.s.business_name}", unsubscribe_url=unsub)
        if self.gate(cust, channel, msg.to):
            return None
        pend = self._log_out_begin(cust["id"], msg, now, "sendref:reply")
        try:
            mid = self.sender.send(msg)
        except IntegrationError as e:
            self._log_out_abort(pend)
            self.note_sms_failure(e)
            raise
        self._log_out(cust["id"], msg, mid, now, pend)
        return mid

    # מנהל 775 (ה«לידיעה» של 774): ההודעה נרשמה ב-messages רק **אחרי** שהספק ענה ⇒ נפילת תהליך באמצע הקריאה
    # לספק = ההודעה אולי יצאה ואין לה שום זכר במאגר. עכשיו נרשמת שורת «בדרך» (OUT_PENDING) **לפני** הקריאה:
    # הספק ענה ⇒ אותה שורה הופכת לשורת 'out' הרגילה (אותם שדות בדיוק כמו קודם); הספק סירב ⇒ השורה נמחקת
    # (לא יצאה); נפילה ⇒ השורה נשארת, וכרטיס «שליחה נקטעה באמצע» אומר לבעל העסק איזו הודעה נמסרה לספק ומתי.
    # direction נפרד בכוונה: כל מי שקורא שורות 'out' (השבתת SMS, ערוצי «נשלח», שיוך תשובה נכנסת, DLR, bounce) לא רואה
    # שורת «בדרך» — אחרי נפילה ההתנהגות שלהם זהה לקודם (אז לא הייתה שורה בכלל).
    OUT_PENDING = "out_pending"

    def _log_out_begin(self, cid: int, msg: Message, now: datetime, ref: str) -> int:
        # BACKLOG מנהל 775 (ב): שורת ה«בדרך» שווה משהו רק אם היא **מתחייבת לדיסק לפני** הקריאה לספק. בתוך `db.batch()`
        # ה-INSERT לא נכתב ל-commit עד סוף הבלוק ⇒ נפילה באמצע הקריאה = הודעה שאולי יצאה בלי זכר (בדיוק מה ש-775 סגר).
        # היום אין שליחה מתוך batch; אם תיכתב — נכשלים **לפני** הספק (שום הודעה לא יוצאת), לא commit באמצע ה-batch
        # (שהיה שובר את האטומיות שלו).
        if self.db.in_batch:
            raise RuntimeError("send inside db.batch(): the out_pending row would not be committed before the provider "
                               "call (BACKLOG 775 b) — send after the batch")
        return self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,payload,created_at) "
                         "VALUES(?,?,?,?,?,?,?)",
                         (cid, self.OUT_PENDING, msg.channel, redact_tokens(msg.body), ref,
                          redact_tokens(message_to_json(msg)), _iso(max(now, self.clock()))))

    def _log_out_abort(self, pending: int) -> None:
        """הספק סירב / כל הספקים נכשלו ⇒ ההודעה לא יצאה ⇒ שורת ה«בדרך» נמחקת (רק אם היא עדיין «בדרך»)."""
        self.db.x("DELETE FROM messages WHERE id=? AND direction=?", (pending, self.OUT_PENDING))

    def send_cut_detail(self, ref: str) -> str:
        """לכרטיס «שליחה נקטעה באמצע»: מה נמסר לספק ולא התקבל עליו אישור, לפי שורות ה«בדרך» של אותה שליחה.
        אין שורות (נפילה בין הודעות / שליחה מלפני מנהל 775) ⇒ '' — לא טוענים כלום."""
        parts = []
        for m in self.db.q("SELECT channel, created_at FROM messages WHERE direction=? AND message_id=? "
                           "ORDER BY id", (self.OUT_PENDING, ref)):
            what = "הודעת SMS" if m["channel"] == "sms" else "מייל"
            at = _dt(m["created_at"])
            parts.append(f"{what} ({at.astimezone(TZ).strftime('%H:%M')})" if at else what)
        if not parts:
            return ""
        return (" לפי הרישום של גבי, ברגע הקטיעה נמסר לספק: " + " · ".join(parts) +
                " — בלי אישור שיצא. זו ההודעה לחפש ביומן של הספק.")

    def _log_out(self, cid: int, msg: Message, mid: str, now: datetime, pending: int | None = None) -> None:
        provider, pid = getattr(self.sender, "provider_ids", {}).get(mid, (None, None))
        if msg.channel == "sms":
            self._clear_sender_rejected("sms_sent")   # R5/H3: הספק קיבל SMS בשם הזה ⇒ כבר לא «נדחה»
        # מנהל 764 (מבקר 506 · KKKKKKKKKK): `now` הוא תחילת ריצת ה-dispatch. ריצה שנמשכת (רענון מהמקור לפני כל
        # שליחה): כשל ספק ב-10:00:20 נרשם ב-audit בשעון האמיתי, ו-SMS שיצא ב-10:00:40 נרשם 10:00:00 — «לפני» הכשל
        # ⇒ `sms_outage` לא נסגרה והריצה הבאה התריעה «ה-SMS לא יוצאים». ההודעה נרשמת ברגע שיצאה (לא לפני `now`).
        sent_at = max(now, self.clock())
        # מנהל 775: שורת ה«בדרך» של ההודעה הזאת הופכת לשורת השליחה. לא נמצאה (נמחקה / אין) ⇒ INSERT כמו קודם.
        if pending is None or self.db.update(
                "UPDATE messages SET direction='out', message_id=?, created_at=?, provider=?, provider_id=?, "
                "delivery_status=? WHERE id=? AND direction=?",
                (mid, _iso(sent_at), provider, pid or None, "sent" if pid else None,
                 pending, self.OUT_PENDING)) != 1:
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,payload,"
                      "created_at,provider,provider_id,delivery_status) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (cid, "out", msg.channel, redact_tokens(msg.body), mid,
                       redact_tokens(message_to_json(msg)), _iso(sent_at),
                       provider, pid or None, "sent" if pid else None))
        if pid:
            self._apply_pending_dlr(provider, pid)

    DLR_PENDING_HOURS = 48       # מנהל 522: DLR מוקדם שלא נמצאה לו רשומת שליחה בזמן הזה ⇒ נזרק
    DLR_PENDING_MAX = 5000       # תקרה: גם webhook מאומת לא ממלא את הטבלה בלי גבול
    DLR_CARD_INTENTS = ("sms_undelivered", "sms_account_issue")

    def delivery_report(self, provider: str, provider_id: str, status: str, *,
                        category: str | None = None, blacklist: bool = False) -> dict:
        """DLR מהספק ⇒ עדכון ההודעה היוצאת. 'failed' ⇒ התראה לבעל העסק (לא הסרה אוטומטית:
        מספר שלא קיבל יכול להיות תקלה זמנית אצל המפעיל — ההחלטה של בעל העסק).

        מנהל 522 (מבקר 330ℹ️): (1) DLR שמגיע לפני שרשומת השליחה נכתבה (הספק עונה מהר מה-INSERT שאחרי send)
        היה נזרק (`matched: False`, בלי ניסיון חוזר) ⇒ «לא נמסר» אבד בשקט. עכשיו נשמר ב-`dlr_pending` וממומש
        ב-`_log_out` (`pending: True`). (2) «delivered» אחרי «failed» = ההודעה בכל זאת הגיעה ⇒ הסטטוס «נמסר»
        והכרטיס «לא נמסר» של אותה הודעה נסגר מעצמו. «failed» אחרי «delivered» — עדיין לא דורס. חסימה (201) לא
        מבוטלת ולא נסגרת (ההסרה נשארת החלטה של בעל העסק)."""
        row = self.db.one("SELECT * FROM messages WHERE direction='out' AND provider=? AND "
                          "provider_id=?", (provider, provider_id)) if provider_id else None
        if row is None:
            if provider_id and status in ("delivered", "failed"):
                self._store_pending_dlr(provider, provider_id, status, category, blacklist)
                return {"matched": False, "pending": True}
            return {"matched": False}
        if row["delivery_status"] == "failed" and status == "delivered":
            return self._late_delivered(row, provider)
        # מנהל 766 (מבקר 507 · LLLLLLLLLL): כשל זמני (747 «מחוץ לכיסוי») נרשם 'failed' בלי כרטיס — ומאז נחשב סופי,
        # כך שכשל סופי שהגיע אחריו (המכשיר לא חזר לכיסוי) נזרק: בלי כרטיס «לא נמסר» ובלי audit. כשל זמני אינו
        # סופי: דוח כשל לא-זמני אחריו מתקבל ופותח את הכרטיס. זמני חוזר / זמני אחרי סופי — עדיין לא משנים דבר.
        after_transient = (row["delivery_status"] == "failed" and row["delivery_category"] == "transient"
                           and status == "failed" and category != "transient")
        if row["delivery_status"] in ("delivered", "failed") and not after_transient:
            return {"matched": True, "status": row["delivery_status"], "final": True}
        now = _iso(self.clock())
        self.db.x("UPDATE messages SET delivery_status=?, delivery_at=?, delivery_category=? WHERE id=?",
                  (status, now, (category or "recipient") if status == "failed" else None, row["id"]))
        if status == "failed" and category != "transient":   # זמני (מחוץ לכיסוי) ⇒ בלי התראה
            intent, text = {
                "account": ("sms_account_issue", "ה-SMS לא יצא בגלל בעיה בחשבון אצל ספק ה-SMS (יתרה, הרשאה "
                            "או תוכן ההודעה) — לא בגלל מספר הלקוח. כדאי לבדוק את חשבון הספק."),
                "blocked": ("sms_undelivered", "ה-SMS נחסם אצל הנמען או אצל המפעיל (חסימה לפי בקשה)."),
            }.get(category or "", ("sms_undelivered", "ה-SMS לא נמסר ללקוח (דוח מסירה מהספק). "
                                   "כדאי לבדוק את המספר בחשבונית ירוקה."))
            # מנהל 522: הכרטיס מצביע על ההודעה (payload) ⇒ «נמסר» מאוחר סוגר בדיוק אותו כרטיס
            card = json.dumps({"dlr_message": row["id"], "category": category or "recipient"})
            self.db.x("INSERT INTO messages(customer_id,direction,channel,body,intent,needs_owner,"
                      "payload,created_at) VALUES(?,'system','sms',?, ?, 1, ?, ?)",
                      (row["customer_id"], text, intent, card, now))
            log_sms.info("dlr %s via %s (message %s)", intent, provider, row["id"])
            self.audit("system", intent, {"message": row["id"], "provider": self._sms_role(provider),
                                          "category": category or "recipient"})
        return {"matched": True, "status": status}

    def _late_delivered(self, row, provider: str) -> dict:
        """מנהל 522: «delivered» אחרי «failed» ⇒ ההודעה הגיעה. הסטטוס מתעדכן, וכרטיס «לא נמסר»/«בעיה בחשבון» של
        ההודעה הזאת (אם עוד פתוח) נסגר. כרטיס חסימה (blocked) — נשאר: ההסרה כבר בוצעה ובעל העסק צריך לדעת."""
        now = _iso(self.clock())
        self.db.x("UPDATE messages SET delivery_status='delivered', delivery_at=?, delivery_category=NULL "
                  "WHERE id=?", (now, row["id"]))
        closed = 0
        for c in self.db.q("SELECT id, payload FROM messages WHERE direction='system' AND needs_owner=1 AND "
                           "customer_id IS ? AND intent IN (?,?)", (row["customer_id"], *self.DLR_CARD_INTENTS)):
            try:
                p = jsonsafe.loads(c["payload"] or "{}")
            except ValueError:
                continue
            if isinstance(p, dict) and p.get("dlr_message") == row["id"] and p.get("category") != "blocked":
                closed += self.db.update("UPDATE messages SET needs_owner=0 WHERE id=? AND needs_owner=1", (c["id"],))
        self.audit("system", "sms_late_delivered", {"message": row["id"], "provider": self._sms_role(provider),
                                                    "cards_closed": closed})
        return {"matched": True, "status": "delivered", "late": True, "cards_closed": closed}

    def _store_pending_dlr(self, provider: str, provider_id: str, status: str, category: str | None,
                           blacklist: bool) -> None:
        now = self.clock()
        self.db.x("DELETE FROM dlr_pending WHERE at<?", (_iso(now - timedelta(hours=self.DLR_PENDING_HOURS)),))
        prev = self.db.one("SELECT status, category FROM dlr_pending WHERE provider=? AND provider_id=?",
                           (provider, provider_id))
        if prev is None:
            if self.db.one("SELECT COUNT(*) n FROM dlr_pending")["n"] >= self.DLR_PENDING_MAX:
                return
        elif prev["status"] == "delivered":     # כמו ברשומה: «נמסר» גובר — failed מאוחר לא דורס אותו
            return
        elif (prev["status"] == "failed" and prev["category"] != "transient"
              and status == "failed" and category == "transient"):
            return                              # מנהל 766: כשל זמני שהגיע אחרי כשל סופי לא מוחק את הסופי
        self.db.x("INSERT OR REPLACE INTO dlr_pending(provider, provider_id, status, category, blacklist, at) "
                  "VALUES(?,?,?,?,?,?)", (provider, provider_id, status, category, int(blacklist), _iso(now)))

    def _apply_pending_dlr(self, provider: str | None, provider_id: str) -> None:
        """רשומת שליחה נכתבה ⇒ DLR שחיכה לה (אם יש ולא פג) ממומש עכשיו, כמו שהיה ממומש אילו הגיע אחריה."""
        if not provider:
            return
        p = self.db.one("SELECT * FROM dlr_pending WHERE provider=? AND provider_id=?", (provider, provider_id))
        if p is None:
            return
        self.db.x("DELETE FROM dlr_pending WHERE provider=? AND provider_id=?", (provider, provider_id))
        if p["at"] < _iso(self.clock() - timedelta(hours=self.DLR_PENDING_HOURS)):
            return
        res = self.delivery_report(provider, provider_id, p["status"], category=p["category"])
        if p["blacklist"] and provider in ("019", "inforu") and res.get("matched"):
            self._dlr_019_blacklist(provider_id, provider)   # inforu נשמר עם blacklist רק כשהדגל דלוק (1334)
        self.audit("system", "dlr_pending_applied", {"provider": self._sms_role(provider), "status": p["status"]})

    def _sms_role(self, provider: str) -> str:
        """הכרעת ראש צוות 8.12: ב-audit (גלוי לבעל העסק) — תפקיד הספק, לא שמו. השם — ב-log_sms בלבד."""
        return SMS_PRIMARY_LABEL if provider == self.s.sms_provider else SMS_BACKUP_LABEL

    def _actor_is_owner(self, actor: str) -> bool:
        """מבקר 195 + מנהל 586: «user:N» ⇒ התפקיד הנוכחי בטבלת users (עובד/ת פעיל/ה בתפקיד owner); כל שחקן אחר
        (הטוקן המשותף «owner», cli, מערכת) ⇒ בעל העסק. = request.state.is_owner ב-main.
        מנהל 587: הגדרה **יחידה**. 586 הוסיף הגדרה שנייה בלי למחוק את של 195 ⇒ פייתון השתמש בשקט רק באחרונה,
        גם ב-`accept_mass_close`/`_OWNER_ONLY_NOTICES`. ההתנהגות בפועל = זו (fail-closed: מזהה פגום / אין טבלת
        users ⇒ לא בעלים; בהגדרה הישנה «user:abc» ⇒ חריג נבלע ⇒ «בעלים»). ננעל ב-test_no_duplicate_defs."""
        if not actor.startswith("user:"):
            return True
        try:
            uid = int(actor.split(":", 1)[1])
        except ValueError:
            return False
        r = self.db.one("SELECT role, active FROM users WHERE id=?", (uid,)) if self._table_exists("users") else None
        return r is not None and bool(r["active"]) and r["role"] == "owner"

    def credit_hold_live(self, customer_id: int | None) -> bool:
        """מנהל 757: האם «בדקתי — חדש תזכורות» על כרטיס בדיקת הזיכוי עוד רלוונטי — הלקוח מושהה **רק** בגלל
        credit_review (אותו תנאי ש-resume_customer(expect_reason=…) בודק). חי בקריאה, לא מה-payload של הכרטיס."""
        if customer_id is None:
            return False
        c = self.db.one("SELECT paused_reason, disputed FROM customers WHERE id=?", (customer_id,))
        return bool(c and c["paused_reason"] == self.CREDIT_REVIEW and not c["disputed"])

    def resume_credit_review(self, mid: int, actor: str = "owner") -> dict:
        """מנהל 756: «בדקתי — חדש תזכורות» ישירות על כרטיס בדיקת הזיכוי. עד עכשיו הכרטיס שלח את בעל העסק לכרטיס
        הלקוח («חידוש») ואז חזרה לכאן («טופל») — שתי תחנות להכרעה אחת. כאן: חידוש ללקוח של הכרטיס **רק** כשההשהיה
        שלו היא עדיין credit_review (לא מחלוקת / הסרה / השהיית-בעלים שנרשמה בינתיים), וכל כרטיסי בדיקת הזיכוי
        הפתוחים שלו יורדים. לא נוגע ב-open_reviewed_at: קבלה על חשבונית פתוחה עדיין דורשת «עדיין פתוח» / «כבר שולם»."""
        row = self.db.one("SELECT customer_id FROM messages WHERE id=? AND needs_owner=1 AND intent=?",
                          (mid, self.CREDIT_REVIEW))
        if not row:
            raise KeyError(mid)
        if row["customer_id"] is None:
            raise ValueError("הזיכוי בכרטיס הזה לא שויך ללקוח — אין תזכורות לחדש. אפשר לסמן «טופל».")
        c = self.db.one("SELECT paused_reason, disputed FROM customers WHERE id=?", (row["customer_id"],))
        if c and not c["paused_reason"] and not c["disputed"]:
            raise ValueError("התזכורות ללקוח כבר חודשו — אפשר לסמן «טופל».")
        self.resume_customer(row["customer_id"], actor, expect_reason=self.CREDIT_REVIEW)
        closed = self.db.update("UPDATE messages SET needs_owner=0 WHERE customer_id=? AND intent=? AND needs_owner=1",
                                (row["customer_id"], self.CREDIT_REVIEW))
        self.audit(actor, "credit_review_resumed", {"customer": row["customer_id"], "message": mid,
                                                    "cards_closed": closed})
        return {"id": mid, "done": True, "resumed": True, "customer": row["customer_id"]}

    def resume_customer(self, customer_id: int, actor: str = "owner", expect_reason: str | None = None) -> dict:
        """בעל העסק בדק: התשלום לא התקבל ⇒ חידוש תזכורות ללקוח."""
        c = self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,))
        if not c:
            raise KeyError(customer_id)
        if expect_reason is not None and (c["paused_reason"] != expect_reason or c["disputed"]):
            # מנהל 756: חידוש מכרטיס ייעודי חל רק על ההשהיה שהכרטיס מדבר עליה — על **אותה קריאה** שה-CAS למטה
            # משתמש בה (כמו 586). השהיה אחרת / מחלוקת ⇒ ההכרעה בכרטיס הלקוח, שם רואים את המצב הנוכחי.
            raise ValueError("מצב הלקוח השתנה — ההשהיה כבר לא (רק) בגלל הקבלה/הזיכוי. בדקו בכרטיס הלקוח.")
        if not c["paused_reason"] and not c["disputed"]:
            raise ValueError("הלקוח לא מושהה")
        # מנהל 586 (מבקר 377 · VVVV): שער 191א נבדק גם כאן, על **אותה קריאה** שה-CAS למטה משתמש בה. השער ב-main
        # קרא מצב בקריאה נפרדת ⇒ בעל העסק שסימן «נפטר/ה» בין שתי הקריאות ⇒ «חידוש» של עובד/ת מחק את השהיית-הבעלים.
        from .policy import OWNER_RESUME_ONLY, OWNER_RESUME_ONLY_HE, SOFT_NO_CONTACT
        base = (c["paused_reason"] or "").split(":", 1)[0]
        if base in OWNER_RESUME_ONLY and not self._actor_is_owner(actor):   # מנהל 815: גם soft_no_contact (משפט §2)
            raise OwnerOnly(OWNER_RESUME_ONLY_HE if base == SOFT_NO_CONTACT else
                            "רק בעל העסק יכול לבטל השהיה שהוא סימן (קטין / פטירה / חדלות פירעון)")
        # critic סבב 66: מחלוקת מסמנת גם disputed=1, ושום מסלול לא ניקה אותו ⇒ «חודשו» ב-200 והלקוח נשאר חסום
        # לתמיד. «חידוש» = בעל העסק סגר את העניין ⇒ משחרר גם את המחלוקת.
        # מנהל 483 (המשך 482): השוואה-והחלפה מול המצב שנקרא — הלקוח כתב בינתיים «אני חולק» / «הסר» (מחלוקת או
        # השהיה חדשה) ⇒ «חידוש» שנלחץ על המצב הישן לא מוחק אותה; בעל העסק מקבל «המצב השתנה» ורואה את החדש.
        if not self.db.update("UPDATE customers SET paused_reason=NULL, disputed=0 WHERE id=? "
                              "AND paused_reason IS ? AND disputed=?",
                              (customer_id, c["paused_reason"], c["disputed"])):
            raise ValueError("מצב הלקוח השתנה בינתיים (הודעה חדשה מהלקוח) — רעננו את הכרטיס ובדקו שוב")
        self._ledger_hold(customer_id, actor, pause=None, disputed=False)   # «חידוש» גובר על השהיה קודמת ביומן
        # critic סבב 64: «חידוש תזכורות» = בעל העסק טיפל בעניין ⇒ הכרטיסים הפתוחים של הלקוח נסגרים (אחרת
        # AWAITING_OWNER היה ממשיך לעצור את התזכורות שהוא ביקש לחדש)
        if self._table_exists("drafts"):
            self.db.x("UPDATE drafts SET status='rejected', decided_by=?, decided_at=? WHERE customer_id=? "
                      "AND status IN ('pending_approval','needs_owner')",
                      (f"{actor}:resumed", _iso(self.clock()), customer_id))
        revived = self._revive_held_drafts(customer_id)
        self.audit(actor, "resume_customer", {"customer": customer_id, "was": c["paused_reason"],
                                              "was_disputed": bool(c["disputed"]), "drafts_revived": revived})
        return dict(self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,)))

    # ---------- dashboard ----------
    def _sent_channels(self, message_id: str | None) -> list[str]:
        """הערוצים שבהם תזכורת יצאה בפועל, לפי יומן היוצאים (לא לפי מה שתוכנן ב-payload)."""
        out: set[str] = set()
        for mid in (message_id or "").split(","):
            if mid:
                out.update(m["channel"] for m in self.db.q(
                    "SELECT DISTINCT channel FROM messages WHERE direction='out' AND message_id=?",
                    (mid,)) if m["channel"])
        return sorted(out)

    def _sent_channels_many(self, message_ids) -> dict[str, set[str]]:
        """הפעלה 177: אותו חישוב כמו `_sent_channels`, לכל המזהים בבת אחת — mid ⇒ ערוצי היוצאים שלו.
        ב-/dashboard היה שאילתה לכל שורה שיצאה: 5,000 חשבוניות שיצאו ⇒ 5,016 שאילתות. SQL קבוע (בלי בניית
        `IN (?,?,…)`, test_no_dynamic_sql): המזהים עוברים כפרמטר JSON יחיד ל-json_each."""
        mids = sorted({m for mid in message_ids for m in (mid or "").split(",") if m})
        out: dict[str, set[str]] = {}
        if not mids:
            return out
        for m in self.db.q("SELECT DISTINCT message_id, channel FROM messages WHERE direction='out' "
                           "AND message_id IN (SELECT value FROM json_each(?))", (json.dumps(mids),)):
            if m["channel"]:
                out.setdefault(m["message_id"], set()).add(m["channel"])
        return out

    # הפעלה 170: `/ui` מבקש את `/dashboard` המלא בכל רענון (2.46MB על 5,000 חשבוניות) ומשתמש רק בחלק מהשדות.
    # `view="list"` = אותם ערכים, רק השדות ש-`/ui` מציג: בלי email/source לחשבונית, ובתזכורת האחרונה רק
    # id/step/status/block_reason/amount_drift (בלי invoice_ids/template_key/sent_at), ובלי series/send_window.
    DASH_LIST_INVOICE = ("invoice_id", "number", "owner_marked_paid", "customer", "customer_id", "paused_reason",
                         "phone",
                         "amount_agorot", "currency", "due", "due_estimated", "status", "days_overdue",
                         "reminders_sent",
                         "last_sent", "last_reminder", "customer_block", "email_state",
                         "hold_with")   # סט #26 q26-10
    DASH_LIST_LAST = ("id", "step", "status", "block_reason", "amount_drift", "queued_reason",
                      "queued_since", "queued_days_left")
    DASH_LIST_LAST_OPTIONAL = ("send_not_sent",)   # מנהל 778: קיים רק כשנכון ⇒ מועתק רק כשקיים

    @staticmethod
    def _queued_age(rem, now: datetime) -> dict:
        """מנהל 449: גיל תזכורת מאושרת שבתור ⇒ מאז מתי, וכמה ימים שלמים נותרו עד approval_expired.
        העוגן זהה ל-dispatch: max(decided_at, scheduled_for); תקף APPROVAL_VALID_DAYS ממנו."""
        anchors = [d for d in (_dt(rem["decided_at"]), _dt(rem["scheduled_for"])) if d is not None]
        if not anchors:
            return {"queued_since": None, "queued_days_left": None}
        anchor = max(anchors)
        left = anchor + timedelta(days=APPROVAL_VALID_DAYS) - now
        # תקרה של ימים שלמים (גם 0.2 יום = «עוד יום»); עבר הזמן ⇒ 0 (יחזור לאישור בסבב הבא)
        days = max(0, -(-int(left.total_seconds()) // 86400))
        return {"queued_since": anchor.astimezone(TZ).date().isoformat(), "queued_days_left": days}

    def dashboard(self, view: str | None = None) -> dict:
        """תמונת מצב לבעל העסק: כל החובות הפתוחים + סטטוס התזכורת האחרונה לכל אחד.

        מנהל 831: כל הקריאה תחת ה-lock של ה-DB (RLock) ⇒ תמונה עקבית אחת. הדשבורד נבנה מ-~15 שאילתות, וה-lock
        נלקח לכל אחת לחוד: ייבוא CSV / סנכרון ב-thread אחר הוסיף לקוח + חשבונית בין מפת החסימות לשאילתת
        החשבוניות ⇒ `blocks[customer_id]` ⇒ KeyError ⇒ 500 מיד אחרי ייבוא (CI על 1bdae6e5, app-csv-fresh)."""
        with self.db.lock:
            return self._dashboard(view)

    def _dashboard(self, view: str | None = None) -> dict:
        if view == "list":
            full = self._dashboard()
            inv = [{k: x[k] for k in self.DASH_LIST_INVOICE} for x in full["invoices"]]
            for x in inv:
                if x["last_reminder"]:
                    lr = x["last_reminder"]
                    x["last_reminder"] = {k: lr[k] for k in self.DASH_LIST_LAST} | {
                        k: lr[k] for k in self.DASH_LIST_LAST_OPTIONAL if k in lr}
            # critic סבב 150: /ui לא ראה את פקיעת לוח החגים (send_window הושמט) — שני שדות בלבד
            sw = full["send_window"]
            return {"today": full["today"], "trial": full["trial"], "totals": full["totals"], "invoices": inv,
                    "holidays": {"until": sw["holidays_until"], "expiring": sw["holidays_expiring"]},
                    "restore_hold": full["restore_hold"], "csv_freshness": full["csv_freshness"],
                    "sms_outage": full["sms_outage"]}
        today = self.clock().date()
        rows = []
        # הפעלה 175: היו 3 שאילתות לכל חשבונית (תזכורת אחרונה / ספירת יוצאות / אחרונה שיצאה) + שאילתות
        # חסימה לכל חשבונית. עכשיו: שאילתה אחת לכל קישורי התזכורות, ובחירה בפייתון באותו סדר בדיוק
        # (step DESC, id DESC — step NOT NULL); חסימה ו-invoice_ids מחושבים פעם אחת ללקוח/לתזכורת.
        by_inv: dict[int, list] = {}
        members: dict[int, list[int]] = {}
        for x in self.db.q("SELECT x.invoice_id xiid, r.* FROM reminders r JOIN reminder_invoices x "
                           "ON x.reminder_id=r.id"):
            by_inv.setdefault(x["xiid"], []).append(x)
            members.setdefault(x["id"], []).append(x["xiid"])
        # אותו סדר כמו reminder_invoice_ids: `ORDER BY i.due, i.id` (due ריק ראשון, כמו ב-SQLite)
        due_of = {i["id"]: i["due"] for i in self.db.q("SELECT id, due FROM invoices")}

        def _order(iid: int) -> tuple:
            d = due_of[iid]
            return (d is not None, d or "", iid)
        rids = {rid: sorted((i for i in ids if i in due_of), key=_order) for rid, ids in members.items()}
        blocks = self._customer_blocks()
        holds = self.shared_hold_names() if SHARED_CONTACT_HOLD in blocks.values() else {}   # q26-10
        # הפעלה 177: ערוצי היוצאים של כל תזכורת שיצאה — בשאילתה אחת (לכל 500 מזהים), לא שורה-שורה
        chans = self._sent_channels_many(x["message_id"] for xs in by_inv.values() for x in xs
                                         if x["status"] in ("sent_dry_run", "send_unknown"))

        def _channels(message_id: str | None) -> list[str]:
            return sorted({c for m in (message_id or "").split(",") if m for c in chans.get(m, ())})
        estate = self.email_states()           # גבי עיצוב: מצב המייל — שתי שאילתות לכל הטבלה
        # מנהל 448 (מבקר 274ℹ️): תזכורת שאושרה ונשארה בתור (שירות עצור / שבת-לילה / עצירת שחזור) — למה לא יצאה.
        # אותו dispatch_hold כמו /dispatch → held (444). פעם אחת לכל הטבלה.
        held = self.dispatch_hold()
        now_dt = self.clock()
        # מנהל 778: תזכורת שנקטעה והספק סירב לה ⇒ «לא יצאה» (לא «לא ידוע אם יצאה»). שאילתה אחת לכל הטבלה.
        cut_refused = self.send_cut_not_sent(f"sendunk:{x['id']}" for xs in by_inv.values() for x in xs
                                             if x["status"] == "send_unknown")
        for r in self.db.q("SELECT i.*, c.name cname, c.phone cphone, c.email cemail, "
                           "c.opted_out, c.disputed, c.paused_reason FROM invoices i "
                           "JOIN customers c ON c.id=i.customer_id ORDER BY i.due, i.id"):
            # תזכורת מאוחדת נספרת בכל חשבונית שהיא כוללת (reminder_invoices)
            mine = by_inv.get(r["id"], [])
            last = max(mine, key=_step_id, default=None)
            # critic סבב 41: send_unknown נספרת כמו בתקרה (אולי יצאה)
            went = [m for m in mine if m["status"] in ("sent_dry_run", "send_unknown")]
            sent = len(went)
            # הפעלה 137: התזכורת האחרונה ש*יצאה* (last למעלה הוא השלב הגבוה, גם טיוטה בתור)
            # critic סבב 53: הניסיון האחרון (שלב גבוה), גם כשהוא send_unknown בלי sent_at. קודם
            # `ORDER BY sent_at IS NULL` דחף אותו לסוף ⇒ הוצג מועד של תזכורת ישנה ⇒ חשש לפנייה ידנית כפולה
            ls = max(went, key=_step_id, default=None)
            due = date.fromisoformat(r["due"]) if r["due"] else None
            block = blocks[r["customer_id"]]
            rows.append({
                "invoice_id": r["id"], "number": r["number"], "customer": r["cname"],
                "customer_id": r["customer_id"], "paused_reason": r["paused_reason"],
                "hold_with": holds.get(r["customer_id"]) if block == SHARED_CONTACT_HOLD else None,   # q26-10
                "phone": r["cphone"], "email": r["cemail"], "amount_agorot": r["amount_agorot"],
                "currency": r["currency"], "due": r["due"], "status": r["status"],
                # מנהל 570 (DDDD): נסגרה ב«שולם» ידני (ולא הותממה) ⇒ כפתור «בטל סימון» לבעל העסק
                "owner_marked_paid": r["status"] == "closed" and bool(r["owner_paid_at"]) and not r["purged_at"],
                # הכרעת רכז: מועד מוערך (הנפקה+30) גלוי ⇒ תג «מועד מוערך» בממשק
                "due_estimated": bool(r["due_estimated"]),
                # web: חשבונית CSV ⇒ תיבת «הסכום עדיין פתוח» לפני אישור (confirm_open)
                "source": r["source"],
                "days_overdue": (today - due).days if due and r["status"] == "open" else 0,
                "reminders_sent": sent,
                "last_sent": None if not ls else {
                    "sent_at": ls["sent_at"], "channels": _channels(ls["message_id"]),
                    "unknown": ls["status"] == "send_unknown",
                    # מנהל 778: השדה קיים רק כשנכון (שאר השורות — בלי שינוי)
                    **({"not_sent": True} if f"sendunk:{ls['id']}" in cut_refused else {})},
                "last_reminder": None if not last else {
                    "id": last["id"], "step": last["step"], "status": last["status"],
                    **({"send_not_sent": True} if f"sendunk:{last['id']}" in cut_refused else {}),   # מנהל 778
                    "invoice_ids": list(rids[last["id"]]),
                    "template_key": last["template_key"], "sent_at": last["sent_at"],
                    "block_reason": last["block_reason"],
                    # הפעלה 159: טבלת החובות הציגה «מאושרת» לתזכורת שהסכום שלה השתנה במקור, בזמן שהתור
                    # (157) כבר סימן אותה כמי שתחזור לאישור. אותו חישוב כמו ב-/preview וב-/reminders.
                    "amount_drift": self.reminder_amount_drift(last),
                    "queued_reason": (q := held if last["status"] == "approved" and not last["block_reason"]
                                      and r["status"] == "open" else None),
                    # מנהל 449 (STATUS 448 «הבא» עיצוב): «בתור מאז <תאריך> · עוד N ימים עד שתחזור לאישור».
                    # אותו עוגן כמו dispatch (המאוחר מבין האישור והמועד) — כך הספירה לאחור = הפקיעה בפועל.
                    **(self._queued_age(last, now_dt) if q else {"queued_since": None, "queued_days_left": None})},
                "customer_block": block,
                # גבי עיצוב: «המייל חזר» / «סימן ספאם» בטבלה + פעולת תיקון (רק מצב, בלי הכתובת ב-view=list)
                "email_state": estate(r["cemail"])})
        open_rows = [x for x in rows if x["status"] == "open"]
        outbox = self.sender.sent
        closed_all = self.db.q("SELECT amount_agorot, paid_before_agorot, currency, closed_at, close_reason "
                               "FROM invoices "
                               "WHERE status='closed'")
        # הפעלה 131: הסכומים ב-KPI הם שקלים בלבד. $500 ו-1,200 ₪ חוברו ל-«1,700 ₪»; מטבע אחר
        # מוחזר בנפרד ב-other_currency (סכום לכל מטבע, בלי המרה — אין לנו שער).
        closed = [r for r in closed_all if _cur(r) == "ILS"]
        ils_open = [x for x in open_rows if _cur(x) == "ILS"]
        collected = sum(collected_of(r) for r in closed)
        open_amt = sum(x["amount_agorot"] for x in ils_open)
        late = [x["days_overdue"] for x in open_rows if x["days_overdue"] > 0]
        messaged = {r["customer_id"] for r in self.db.q(
            "SELECT DISTINCT customer_id FROM messages WHERE direction='out' AND customer_id IS NOT NULL")}
        replied = {r["customer_id"] for r in self.db.q(
            "SELECT DISTINCT customer_id FROM messages WHERE direction='in' AND customer_id IS NOT NULL")}
        replied &= messaged
        rich = {
            "collected_agorot": collected,
            "recovery_rate_pct": ratio_half_up(collected, collected + open_amt, 100),
            "avg_days_overdue": ratio_half_up(sum(late), len(late)),
            "at_risk_agorot": sum(x["amount_agorot"] for x in ils_open if x["days_overdue"] > 60),
            "other_currency": _other_currency(open_rows, closed_all),
            # QA 21.12 (621c423a, R6): גם `sent` (שליחה אמיתית) ו-`send_unknown` (נקטעה — ייתכן שיצאה), כמו בטבלת
            # החשבוניות וב-beta_metrics. היה: רק sent_dry_run ⇒ «שום דבר לא נשלח» נשאר אחרי שליחה שאולי יצאה. נקטעה
            # והספק סירב (מנהל 777: «לא יצאה») ⇒ לא נספרת.
            "reminders_sent": self.db.one(
                "SELECT COUNT(*) n FROM reminders r WHERE r.status IN ('sent_dry_run','sent','send_unknown') "
                "AND NOT (r.status='send_unknown' AND EXISTS (SELECT 1 FROM messages m WHERE "
                "m.intent='send_unknown' AND m.payload=? AND m.message_id='sendunk:'||r.id))",
                (self.SEND_CUT_NOT_SENT_PAYLOAD,))["n"],
            "customers_messaged": len(messaged),
            "reply_rate_pct": ratio_half_up(len(replied), len(messaged), 100),
        }
        now = self.clock()
        closed_why = self.policy.reason_closed(now)
        try:
            next_ok: str | None = _iso(self.policy.next_allowed(now))
        except ValueError:   # לוח החגים פג (fail-closed) ⇒ אין חלון; הדשבורד לא קורס
            next_ok = None
        hold = restore_guard.active(self.db)
        return {
            # critic סבב 177א: עצירת שליחה אחרי שחזור — באנר קבוע + טופס שחרור (/app/ ו-/ui) עד שבעל העסק משחרר
            "restore_hold": None if hold is None else {
                "restored_at": hold["restored_at"], "ledger_applied": hold["ledger_applied"]},
            "series": self._collection_series(today, closed_all),
            # גבי עיצוב (b050cc8, ממצא חיבורים §3): עסק CSV — אין סנכרון; הרשימה טרייה רק כמו הקובץ. ייבוא אחרון מעל 24
            # שעות ⇒ תזכורות על חשבוניות CSV לא ייצאו (ר-4) ⇒ באנר «העלו קובץ עדכני». אותו חישוב כמו סיכום הבוקר
            "csv_freshness": self._csv_freshness(),
            # מבקר 422: באנר «ה-SMS לא יוצאים» — רק מעבר לסף (שעה). None ⇒ אין השבתה / עדיין מתחת לסף
            "sms_outage": (lambda o: o if o and o["over_threshold"] else None)(self.sms_outage()),
            "today": today.isoformat(),
            "trial": self.trial(),
            # critic 2.3.2: בשבת/בלילה/בחג «לא נשלח כלום» נראה כמו תקלה. מציגים מתי מותר ולמה
            "send_window": {"open_now": closed_why is None, "closed_reason": closed_why,
                            "next_allowed": next_ok,
                            # critic סבב 119: הלוח המובנה נגמר ⇒ השליחה נסגרת. אזהרה 120 יום מראש, לא רק אחרי שעצר
                            "holidays_until": max(self.policy.builtin) if self.policy.builtin else None,
                            "holidays_expiring": bool(self.policy.builtin) and (
                                date.fromisoformat(max(self.policy.builtin)) - today).days < 120},
            "totals": {
                "open_invoices": len(open_rows),
                "open_agorot": open_amt,
                "overdue_agorot": sum(x["amount_agorot"] for x in ils_open
                                      if x["days_overdue"] > 0),
                "closed_invoices": len(rows) - len(open_rows),
                "pending_approval": self.db.one("SELECT COUNT(*) n FROM reminders WHERE "
                                                "status='pending_approval'")["n"],
                "sent_sms": _sent_count(outbox, "sms"),
                "sent_email": _sent_count(outbox, "email"),
                # הפעלה 206: הודעות לבעל העסק (audience='owner') — מונה נפרד ותוספתי; לא נוגע במוני הלקוחות
                "sent_owner": _owner_sent_count(outbox),
                "owner_inbox": self.db.one("SELECT COUNT(*) n FROM messages WHERE "
                                           "needs_owner=1")["n"],
                # review חור 7: חשבוניות CSV פתוחות שלא הופיעו בייבוא האחרון (אולי שולמו)
                "csv_unverified": self._csv_unverified(),
                # critic סבב 79: חשבוניות פתוחות שממתינות לאישור בעל העסק (שער רשימת הפתוחות) — בלי זה
                # בעל העסק לא יודע שגבי לא יתזכר עליהן
                "open_unreviewed": (self.db.one("SELECT COUNT(*) n FROM invoices WHERE status='open' "
                                                "AND open_reviewed_at IS NULL")["n"]
                                    if self.s.open_review else 0), **rich},
            "invoices": rows}

    def _collection_series(self, today: date, closed) -> list[dict]:
        """גבייה לפי שבוע, 8 השבועות האחרונים (ראשון–שבת), מ-closed_at. שבוע בלי גבייה = 0.

        `collected_agorot` ו-`count` הם ₪ בלבד. גבייה במטבע אחר באותו שבוע ⇒ `other` (ממוין לפי קוד
        מטבע), בלי המרה: הגרף לא מצייר אותה, והממשק כותב לידו «ועוד $500, לא בגרף» (הפעלה 134).
        המפתח `other` קיים רק בשבוע שיש בו גבייה כזו ⇒ עסק בשקלים בלבד מקבל את אותה תשובה כמו קודם."""
        start = today - timedelta(days=(today.weekday() + 1) % 7)   # ראשון של השבוע הנוכחי
        weeks = [start - timedelta(weeks=i) for i in range(7, -1, -1)]
        out = [{"week": w.isoformat(), "collected_agorot": 0, "count": 0} for w in weeks]
        other: list[dict[str, int]] = [{} for _ in weeks]
        for r in closed:
            if not r["closed_at"] or is_cancelled_close(r):   # מנהל 496: בוטלה במקור ⇒ לא גבייה בגרף
                continue
            try:   # מנהל 611 (KKKKK): closed_at פגום (שחזור ישן/עריכה ידנית) ⇒ מדלגים, לא מפילים את מסך הבית
                d = datetime.fromisoformat(r["closed_at"]).date()
            except (TypeError, ValueError):
                continue
            idx = (d - weeks[0]).days // 7
            if 0 <= idx < len(out):
                if _cur(r) == "ILS":
                    out[idx]["collected_agorot"] += collected_of(r)
                    out[idx]["count"] += 1
                else:
                    other[idx][_cur(r)] = other[idx].get(_cur(r), 0) + collected_of(r)
        for point, by in zip(out, other, strict=True):
            if by:
                point["other"] = [{"currency": c, "collected_agorot": by[c]} for c in sorted(by)]
        return out

    # ---------- עמוד החייב (/pay/{code}) — ציבורי, מינימום מידע ----------
    # review חור 4: היו כפתורי Bit/Apple Pay/כרטיס עם לוגואים וצבעי מותג, על הדומיין שלנו, ו«דרך
    # חשבונית ירוקה» קשיח — שימוש בסימני מסחר בלי הסכם, הבטחה לאמצעים שהעסק אולי לא מקבל, ונראה
    # כמו דף פישינג. עכשיו: כפתור ניטרלי אחד לעמוד התשלום של העסק + הדומיין המדויק של היעד.
    PAY_METHODS = ("page",)
    _PROVIDERS = {"greeninvoice.co.il": "חשבונית ירוקה", "morning.co": "morning",
                  "meshulam.co.il": "משולם", "grow.link": "Grow (משולם)", "bitpay.co.il": "ביט"}

    @classmethod
    def pay_destination(cls, url: str) -> tuple[str, str]:
        """(דומיין, שם ספק לתצוגה) — נגזר מהקישור בפועל, לא קשיח."""
        from urllib.parse import urlparse
        host = (urlparse(url).hostname or "").lower()
        name = next((v for d, v in cls._PROVIDERS.items() if host == d or host.endswith("." + d)),
                    host)
        return host, name

    def payer_view(self, code: str) -> dict:
        """רק מה שהחייב צריך: שם העסק, מספר, סכום, מועד, מצב. בלי טלפון/מייל/טוקן הסרה."""
        info = self.landing(code)
        inv = self.db.one("SELECT amount_agorot, currency FROM invoices WHERE short_code=?", (code,)) \
            or self._moved_back_invoice(code)   # מבקר 527: קוד ישן של נמען שהחשבונית חזרה אליו
        return {"code": code, "business": info["business"], "number": info["number"],
                "amount": info["amount"], "amount_agorot": info.get("amount_agorot", 0),
                # מבקר 527: קישור שעבר (חד-כיווני) — אין חשבונית בקוד; היה TypeError ⇒ 500 בעמוד ציבורי
                "currency": inv["currency"] if inv else info.get("_currency", "ILS"),
                "due": info["due"], "open": info["open"],
                "opted_out": info["opted_out"], "can_pay": bool(info["pay_url"]),
                "invoices": info["invoices"], "count": info["count"],
                "total": info["total"], "total_agorot": info["total_agorot"],
                "pay_shared": info["pay_shared"],
                "methods": list(self.PAY_METHODS) if info["pay_url"] else [],
                "pay_host": self.pay_destination(info["pay_url"])[0] if info["pay_url"] else "",
                "pay_provider": self.pay_destination(info["pay_url"])[1] if info["pay_url"] else "",
                "held": info["held"],
                "plan_options": [] if info["held"] else [2, 3, 4, 6], "dry_run": True}

    def payer_go(self, code: str, method: str) -> str:
        """⇒ עמוד התשלום של העסק (אמצעי התשלום נקבעים שם, לא אצלנו). יעד מאומת מול רשימת
        הדומיינים; גבי לא נוגע בפרטי תשלום."""
        if method not in self.PAY_METHODS:
            raise ValueError("אמצעי תשלום לא מוכר")
        info = self.landing(code)
        if not info["pay_url"]:
            raise ValueError("אין קישור תשלום זמין")
        self.audit("customer", "pay_click", {"invoice": info["number"], "method": method})
        return info["pay_url"]

    # ---------- plans ----------
    def open_debt(self, customer_id: int) -> tuple[list, int]:
        """מבקר §4.6: הסדר נבנה על **כל** החוב הפתוח של הלקוח, לא על החשבונית הוותיקה בלבד.
        ⇒ (החשבוניות הפתוחות לפי מועד, סה״כ באגורות). כמה מטבעות ⇒ סה״כ 0 (אין חיבור שקל+דולר)."""
        invs = self.db.q("SELECT * FROM invoices WHERE customer_id=? AND status='open' "
                         "ORDER BY due, id", (customer_id,))
        if len({r["currency"] for r in invs}) > 1:
            return invs, 0
        return invs, sum(r["amount_agorot"] for r in invs)

    def _owner_hold(self, customer_id) -> str | None:
        """מנהל 628: סימון ר-6 הפעיל של הלקוח (minor/deceased/insolvency) או None."""
        row = self.db.one("SELECT paused_reason FROM customers WHERE id=?", (customer_id,))
        base = ((row["paused_reason"] if row else "") or "").split(":", 1)[0]
        return base if base in OWNER_HOLDS else None

    def _refuse_plan_on_hold(self, customer_id, plan_id: int | None, actor: str) -> None:
        """מנהל 628 (מבקר 408 · AAAAAA 🔴): כל הגנות ר-6 של 621–626 ישבו ב-`inbox.approve_draft`, אבל הצעת פריסה
        נשלחת מ-/plans (`approve_plan`) ⇒ «3 תשלומים של 400 ₪» יצא לקטין/ה, למשפחת נפטר/ת, למי שבהליך — בלי
        confirm_hold ובלי ⛔. הצעת הסדר היא גבייה — תחת סימון ר-6 אין אישור (גם לא «מפורש»); רק «חידוש»."""
        hold = self._owner_hold(customer_id)
        if not hold:
            return
        self.audit(actor, "plan_refused_owner_hold", {"customer": customer_id, "plan": plan_id, "hold": hold})
        raise ValueError(f"הלקוח מסומן ({HOLD_HE[hold]}), ולכן לא נשלחת אליו הצעת הסדר (זו גבייה). "
                         "אם הסימון שגוי — «חידוש» בכרטיס הלקוח")

    def propose_plan(self, customer_id: int, installments: int | None = None) -> int | None:
        self._refuse_plan_on_hold(customer_id, None, "owner")   # מנהל 628
        invs, total = self.open_debt(customer_id)
        if not invs or total <= 0:
            return None
        items = plans.propose(total, self.clock().date() + timedelta(days=7), installments)
        data = [{"n": i.n, "due": i.due.isoformat(), "amount_agorot": i.amount_agorot}
                for i in items]
        # invoice_id = החשבונית הוותיקה (עוגן, לתאימות); invoice_ids = כל מה שנכלל בהסדר
        pid = self.db.x("INSERT INTO plans(customer_id,invoice_id,installments,status,created_at,"
                        "invoice_ids) VALUES(?,?,?, 'proposed', ?, ?)",
                        (customer_id, invs[0]["id"], json.dumps(data), _iso(self.clock()),
                         json.dumps([r["id"] for r in invs])))
        self.audit("system", "plan_proposed", {"plan": pid, "invoices": len(invs)})
        return pid

    def approve_plan(self, plan_id: int, actor: str = "owner", *, confirm_amount: bool = False) -> dict:
        p0 = self.db.one("SELECT customer_id, status FROM plans WHERE id=?", (plan_id,))
        if p0 and p0["status"] != "proposed":
            # הפעלה 147: אישור חוזר (התשובה אבדה ברשת) ⇒ «כבר אושרה», לפני בדיקת הסכום החריג
            raise _plan_not_proposed(p0["status"])
        if p0:
            self._refuse_plan_on_hold(p0["customer_id"], plan_id, actor)   # מנהל 628 (AAAAAA)
        if p0 and not confirm_amount and self._amount_outliers(self.db.q(
                "SELECT * FROM invoices WHERE customer_id=? AND status='open'", (p0["customer_id"],))):
            # critic סבב 48: הצעת פריסה על סכום חריג (פי 50) — אותו כלל של הפעלה 123
            raise ValueError("סכום חריג מאוד מהרגיל ללקוח (אולי נקודה עשרונית במקום הלא נכון?) — "
                             "יש לאשר במפורש שהסכום נכון (confirm_amount)")
        # critic סבב 40: תפיסה אטומית proposed ⇒ approving. שני אישורים במקביל (לחיצה כפולה / שתי
        # לשוניות) עברו שניהם את הבדיקה ⇒ שתי טיוטות ⇒ שני אישורי הסדר ללקוח.
        if self.db.update("UPDATE plans SET status='approving', claimed_at=? WHERE id=? AND status='proposed'",
                          (_iso(self.clock()), plan_id)) != 1:
            # מרוץ: מישהו תפס/הכריע בין הבדיקה לתפיסה ⇒ הנוסח לפי המצב העדכני
            now = self.db.one("SELECT status FROM plans WHERE id=?", (plan_id,))
            raise _plan_not_proposed(now["status"]) if now else ValueError("הסדר לא קיים או כבר הוכרע")
        try:
            return self._approve_plan_claimed(plan_id, actor)
        finally:   # כל יציאה שלא קבעה מצב סופי (שגיאת רענון וכד׳) ⇒ חוזר להצעה
            self.db.x("UPDATE plans SET status='proposed' WHERE id=? AND status='approving'", (plan_id,))

    def _approve_plan_claimed(self, plan_id: int, actor: str) -> dict:
        p = self.db.one("SELECT * FROM plans WHERE id=?", (plan_id,))
        cust = self.db.one("SELECT * FROM customers WHERE id=?", (p["customer_id"],))
        # מנהל 628: סימון שנקבע בין הבדיקה לתפיסה ⇒ לא שולחים (ה-finally מחזיר ל-proposed)
        self._refuse_plan_on_hold(p["customer_id"], plan_id, actor)
        # ר-4 (מבקר סבב 3 🔴): הצעה של 3×400 נשלחה על חוב של 300 ⇒ רענון והשוואה לפני הכול
        if not self.refresh_customer(cust["id"]):
            raise ValueError("לא ניתן לאמת את הסכום מול המקור כרגע — ההסדר לא נשלח. נסו שוב")
        items = self._plan_items(p)
        if not items:
            # מנהל 603: לוח תשלומים פגום/ריק ⇒ ההצעה לא נשלחת ללקוח (היה KeyError/ValueError גולמי ⇒ 500/409 באנגלית)
            self._supersede_claimed_plan(p, corrupt=True)   # מנהל 617
            self.audit("system", "plan_corrupt", {"plan": plan_id})
            raise ValueError("נתוני ההסדר פגומים — ההצעה לא נשלחה. נדרשת הצעה חדשה")
        if any(date.fromisoformat(i["due"][:10]) < self.clock().date() for i in items):
            # critic סבב 30: הצעה ישנה ⇒ אישור ללקוח עם תאריכי תשלום שכבר עברו
            self._supersede_claimed_plan(p)   # מנהל 617
            self.audit("system", "plan_dates_passed", {"plan": plan_id})
            raise ValueError("תאריכי התשלום בהצעה כבר עברו — נדרשת הצעה חדשה")
        total = sum(i["amount_agorot"] for i in items)
        if p["invoice_ids"]:
            # מבקר §4.6: ההסדר על כלל החוב ⇒ אותן חשבוניות פתוחות ואותו סה״כ, אחרת הצעה חדשה
            invs, now_total = self.open_debt(cust["id"])
            changed = (sorted(r["id"] for r in invs) != sorted(self._plan_invoice_ids(p))
                       or now_total != total)
        else:   # הסדר ישן (לפני invoice_ids) — על חשבונית אחת, כמו קודם
            invs = [self._invoice(p["invoice_id"])]
            now_total = invs[0]["amount_agorot"]
            changed = invs[0]["status"] != "open" or now_total != total
        if changed:
            self._supersede_claimed_plan(p)   # מנהל 617
            self.audit("system", "plan_amount_changed", {"plan": plan_id, "plan_total": total,
                                                         "now": now_total})
            raise ValueError("היתרה השתנתה מאז שההסדר הוצע — נדרשת הצעה חדשה")
        cur = self.plan_currency(p)   # מבקר 185 🔴: $500 יצא ללקוח כ-«250 ₪»
        what = (f"לחשבונית {invs[0]['number']}" if len(invs) == 1 else
                f"ל-{len(invs)} חשבוניות פתוחות ({', '.join(r['number'] for r in invs)}, "
                f"סה״כ {templates.fmt_amount(total, cur)})")
        # ב-SMS בלי רשימת מספרים (אורך): רק כמה חשבוניות והסה״כ
        what_sms = what if len(invs) == 1 else \
            f"ל-{len(invs)} חשבוניות פתוחות (סה״כ {templates.fmt_amount(total, cur)})"
        lines = "\n".join(f"{i['n']}. {i['due']} — {templates.fmt_amount(i['amount_agorot'], cur)}"
                          for i in items)
        text = (f"שלום {cust['name']}, הצעת פריסה {what} ללא תוספת:\n{lines}\n"
                "השיבו \"מאשר\" ובעל העסק יאשר סופית.")
        channel = "sms" if is_il_mobile(normalize_il_phone(cust["phone"])) else "email"
        unsub = self.unsub_url(self.new_unsub_token(cust["id"], channel))
        if channel == "sms":
            # מבקר סבב 3 (🔴): לוח מלא של 6 תשלומים = 4+ חלקי SMS ⇒ קריסה. ב-SMS נוסח מקוצר
            first, rest = items[0]["amount_agorot"], items[-1]["amount_agorot"]
            sched = (f"{len(items)} תשלומים של {templates.fmt_amount(rest, cur)}" if first == rest else
                     f"{len(items)} תשלומים: {templates.fmt_amount(first, cur)} ואז {templates.fmt_amount(rest, cur)}")
            body = (f"{self.s.business_name}: הצעת פריסה {what_sms} ללא תוספת: {sched}, "
                    f"החל מ-{items[0]['due']}. להסרה: {unsub}")
        else:
            body = f"{text}\n\nלהסרה מתזכורות: {unsub}"
        # ר-1 על כל טקסט יוצא (מבקר סבב 3 🟠): גם הצעת הפריסה עוברת במסנן
        bad = compliance.violations(body, compliance.Rules(
            business=self.s.business_name if channel == "sms" else "", unsubscribe_url=unsub,
            channel=channel, max_sms_chars=templates.SMS_HARD_MAX, own_name=self.s.business_name))
        if bad:
            raise ValueError(f"נוסח ההצעה נחסם במסנן הניסוח: {', '.join(bad)}")
        self._supersede_plan_drafts(plan_id)
        self._claim_queued_plan_offer(plan_id)   # מנהל 462
        did = self.db.x(
            "INSERT INTO drafts(customer_id,channel,to_addr,body,intent,status,escalate,"
            "owner_summary,owner_actions,plan_id,created_at,decided_at,decided_by,total_agorot) "
            "VALUES(?,?,?,?, 'plan_offer', 'approved', 'none', ?, '[]', ?, ?, ?, ?, ?)",
            (cust["id"], channel, self.inbox._addr(cust, channel), body,
             "הצעת פריסה שאושרה", plan_id, _iso(self.clock()), _iso(self.clock()), actor,
             self.inbox._open_total(cust["id"])))
        if self.db.update("UPDATE plans SET status='approved' WHERE id=? AND status='approving'", (plan_id,)) != 1:
            # מנהל 477: התפיסה פגה בינתיים (_recover_stuck_plans / אישור אחר) ⇒ לא שולחים את הטיוטה שנוצרה כאן
            self.db.x("UPDATE drafts SET status='superseded', decided_by='system:plan_claim_lost' "
                      "WHERE id=? AND status='approved'", (did,))
            now_st = self.db.one("SELECT status FROM plans WHERE id=?", (plan_id,))
            self.audit("system", "plan_claim_lost", {"plan": plan_id, "draft": did,
                                                     "status": now_st["status"] if now_st else None})
            raise _plan_not_proposed(now_st["status"]) if now_st else ValueError("הסדר לא קיים או כבר הוכרע")
        sent = self.inbox._try_send(did)
        dr = self.db.one("SELECT status, message_id FROM drafts WHERE id=?", (did,))
        if dr["status"] == "rejected":            # לא יצא (שגיאת ספק/כתובת) ⇒ ההסדר לא נעול
            self.db.x("UPDATE plans SET status='proposed' WHERE id=? AND status='approved'", (plan_id,))
        else:
            # מנהל 264: הצעה מעודכנת (הלקוח ביקש להזיז מועד/לשנות סכום אחרי שהסדר אושר) מחליפה את ההסדר
            # הקודם. היה: שני הסדרים 'approved' לאותו לקוח ⇒ ברשימת ההסדרים לא ברור איזה לוח בתוקף.
            old = [r["id"] for r in self.db.q("SELECT id FROM plans WHERE customer_id=? AND status='approved' "
                                              "AND id!=?", (cust["id"], plan_id))]
            if old:
                self.db.x("UPDATE plans SET status='superseded' WHERE customer_id=? AND status='approved' "
                          "AND id!=?", (cust["id"], plan_id))
                self.audit("system", "plan_replaced", {"plan": plan_id, "replaced": old})
            if sent:
                # מנהל 446 (מבקר 272א🟠): השיחה «הציעה» רק מה שיצא בפועל. היה: גם כשההצעה נשארה בתור (עצירה/חלון/
                # שחזור) ⇒ «מאשר» של הלקוח לפני שקיבל אותה = plan_accept על תנאים שלא נשלחו. בתור ⇒ inbox._try_send
                # מסמן כשתצא.
                self._mark_plan_offered(cust["id"], items)
        self.audit(actor, "plan_approved", {"plan": plan_id, "draft": did,
                                            "message_id": dr["message_id"]})
        queued = not sent and dr["status"] == "approved"
        out = {"plan_id": plan_id, "message_id": dr["message_id"], "channel": channel,
               "text": text, "queued": queued, "draft_status": dr["status"]}
        if queued:   # מנהל 444 (מבקר 271🟡): למה ההצעה לא יצאה — כמו תשובות (443), שהממשק לא יגיד «נשלחה»
            out["queued_reason"] = self.inbox._with_queue_reason(
                dict(self.db.one("SELECT * FROM drafts WHERE id=?", (did,))))["queued_reason"]
        return out

    def _supersede_claimed_plan(self, p, *, corrupt: bool = False) -> None:
        """מנהל 617 (STATUS 616 «הבא» 4): `_approve_plan_claimed` דוחה הסדר (לוח פגום / תאריכים שעברו / היתרה השתנתה)
        ⇒ `superseded` — אבל כמו 612/613: טיוטת ההצעה מתור «תשובות ללקוחות» נשארה `pending_approval` (כרטיס רפאים
        על הסדר שלא קיים), והשיחה נשארה `awaiting_plan_reply` ⇒ «מאשר» של הלקוח = plan_accept: השהיה חוזרת + טיוטה
        «ההסדר הועבר לאישור סופי». עכשיו: רק אם המעבר approving⇒superseded הצליח (UPDATE מותנה) — הטיוטות הממתינות
        נסגרות (`system:plan_superseded`) וההצעה בשיחה יורדת (לוח תקין ⇒ רק אם היא הלוח של ההסדר; פגום ⇒ רק אם אין
        הסדר חי אחר). ההשהיה נשארת — בעל העסק רואה את השגיאה «נדרשת הצעה חדשה» ומכריע."""
        if self.db.update("UPDATE plans SET status='superseded' WHERE id=? AND status='approving'", (p["id"],)) != 1:
            return
        self._supersede_plan_drafts(p["id"], by="system:plan_superseded")
        if corrupt:
            self._clear_corrupt_plan_offer(p)
        else:
            self._clear_plan_offer(p)

    def _mark_plan_offered(self, cid: int, items: list[dict]) -> None:
        """מבקר 202🟠: הצעה שנשלחה מהדשבורד (/plans → אישור) אומרת ללקוח «השיבו "מאשר"», אבל השיחה לא ידעה
        שנשלחה הצעה ⇒ «מאשר» = unknown + «לא זיהיתי», ו«מאשר את הפריסה» = הצעה שנייה. עכשיו כמו המסלול שבתור:
        השיחה עוברת ל«הצעת פריסה נשלחה» עם הלוח שיצא (ההשהיה ומונה התורות נשמרים)."""
        if not self._table_exists("conversations"):
            return
        sent = [{"n": i["n"], "due": i["due"], "amount_agorot": i["amount_agorot"]} for i in items]
        conv = self.db.one("SELECT offered_plan FROM conversations WHERE customer_id=?", (cid,))
        if conv and conv["offered_plan"] and _stored_json(conv["offered_plan"]) == sent:   # פגום ⇒ נדרס בהצעה
            # ההצעה נוסחה בשיחה עצמה (תור התשובות) ⇒ השיחה כבר יודעת עליה, ומצבה (למשל הלקוח כבר אישר
            # והיא ממתינה לבעל העסק) נשמר כמו שהוא
            return
        self.db.x(
            "INSERT INTO conversations(customer_id,state,offered_plan,bot_turns,pause_until,updated_at)"
            " VALUES(?, 'awaiting_plan_reply', ?, 0, NULL, ?) ON CONFLICT(customer_id) DO UPDATE SET "
            "state=excluded.state, offered_plan=excluded.offered_plan, updated_at=excluded.updated_at",
            (cid, json.dumps(sent), _iso(self.clock())))

    def _clear_plan_offer(self, plan) -> None:
        """מבקר 204🟠 (רגרסיה של 202): `_mark_plan_offered` משאיר את השיחה ב«הצעת פריסה נשלחה» — וכשההסדר נסגר
        (`completed`/`missed`) המצב נשאר ⇒ «מאשר» (למשל «מאשר שקיבלתי») = plan_accept על הסדר שלא קיים, ללקוח ששילם
        הכול «ההסדר הועבר לאישור סופי… התשלום הראשון». עכשיו: ההסדר נסגר ⇒ השיחה חוזרת ל-idle — רק אם ההצעה
        שבשיחה היא **הלוח של ההסדר הזה** (הצעה חדשה שכבר נוסחה בשיחה לא נמחקת). ההשהיה ומונה התורות נשמרים."""
        if not self._table_exists("conversations"):
            return
        conv = self.db.one("SELECT state, offered_plan FROM conversations WHERE customer_id=?", (plan["customer_id"],))
        # מנהל 620: גם `awaiting_owner` — השיחה אצל בעל העסק (למשל הלקוח כתב שאלה בזמן שההצעה חיכתה בתור) וההצעה
        # בוטלה/נסגרה ⇒ offered_plan נשאר ⇒ «אין לי כסף» = «כותב/ת שוב על קושי (ההסדר שהוצע…)» בלי הצעה חדשה,
        # ובקשת שינוי = «שינוי בהסדר שהוצע» — על הסדר שלא קיים (ובביטול-כישנה: שמעולם לא נשלח). שם המצב נשמר
        # (הכרטיס פתוח אצל בעל העסק) — רק ההצעה יורדת.
        if not conv or conv["state"] not in ("awaiting_plan_reply", "plan_pending_owner", "awaiting_owner") \
                or not conv["offered_plan"]:
            return
        # מנהל 603: offered_plan פגום (או הסדר פגום) הפיל את התכנון היומי באמצע — אחרי שההסדר כבר סומן completed/missed.
        # פגום ⇒ לא נוגעים בשיחה (601: _context ממילא מתייחס להצעה פגומה כאילו לא הוצעה).
        items, raw = self._plan_items(plan), _stored_json(conv["offered_plan"])
        if items is None or not isinstance(raw, list) or not all(isinstance(i, dict) for i in raw):
            return
        mine = [{"n": i.get("n"), "due": i["due"], "amount_agorot": i["amount_agorot"]} for i in items]
        offered = [{"n": i.get("n"), "due": i.get("due"), "amount_agorot": i.get("amount_agorot")} for i in raw]
        if offered != mine:
            return
        if conv["state"] == "awaiting_owner":
            if self.db.update("UPDATE conversations SET offered_plan=NULL, updated_at=? WHERE customer_id=? "
                              "AND state='awaiting_owner'", (_iso(self.clock()), plan["customer_id"])) != 1:
                return
        else:
            self.db.x("UPDATE conversations SET state='idle', offered_plan=NULL, updated_at=? WHERE customer_id=?",
                      (_iso(self.clock()), plan["customer_id"]))
        self.audit("system", "plan_offer_cleared", {"plan": plan["id"], "was": conv["state"]})

    def _claim_queued_plan_offer(self, plan_id: int) -> None:
        """מנהל 462 (check-then-update האחרון: ביטול הסדר ‖ אישור). הצעת פריסה מתור התשובות שבעל העסק אישר והיא
        מחכה (חלון/סוף ניסיון/שחזור) — ההסדר עדיין 'proposed', ולכן /plans → «אישור» עבר: יצאה ללקוח הצעה מ-/plans,
        **וגם** הטיוטה שבתור יצאה ב-flush הבא (הלקוח קיבל את ההצעה פעמיים); ואם הטיוטה התיישנה בינתיים,
        `_withdraw_if_stale` דחה את ההסדר **שכבר יצא** וכתב לבעל העסק «לא נשלחה».
        עכשיו: לפני שההצעה מ-/plans נוצרת, טיוטה ממתינה לאותו הסדר נתפסת (approved ⇒ superseded, מותנה — אם flush
        כבר תפס אותה, אין שורה). טיוטה שכבר נשלחת/נשלחה ⇒ 409 ולא נשלחת הצעה שנייה."""
        try:
            n = self.db.update("UPDATE drafts SET status='superseded', decided_by='system:plan_approved' "
                               "WHERE plan_id=? AND status='approved'", (plan_id,))
            live = self.db.one("SELECT status FROM drafts WHERE plan_id=? AND status IN "
                               "('sending','sent_dry_run','send_unknown') ORDER BY id DESC LIMIT 1", (plan_id,))
        except self.db.OperationalError:   # טבלת הטיוטות נוצרת רק עם מנוע השיחה
            return
        if n:
            self.audit("system", "plan_queued_offer_superseded", {"plan": plan_id, "drafts": n})
        if live:
            if live["status"] == "sent_dry_run":   # כבר יצאה ⇒ ההסדר אושר (לא חוזר ל«מוצע» ב-finally)
                self.db.x("UPDATE plans SET status='approved' WHERE id=? AND status='approving'", (plan_id,))
            self.audit("system", "plan_approve_blocked_inflight", {"plan": plan_id, "draft_status": live["status"]})
            raise ValueError("הצעת הפריסה הזו כבר יוצאת ללקוח מתור «תשובות ללקוחות» — לא נשלחה הצעה שנייה. "
                             "אפשר לראות אותה ב«יומן יוצאים».")

    def _supersede_plan_drafts(self, plan_id: int, by: str = "system:plan_approved") -> None:
        """אישור הפריסה ב-/plans שולח את ההצעה ללקוח, ולכן טיוטת plan_request המקבילה
        (תור «תשובות לקוחות») נסגרת — אחרת בעל העסק יכול לאשר אותה ולשלוח הצעה פעמיים."""
        try:
            self.db.x("UPDATE drafts SET status='superseded', decided_by=? "
                      "WHERE plan_id=? AND status IN ('pending_approval','needs_owner')",
                      (by, plan_id))
        except self.db.OperationalError:   # טבלת הטיוטות נוצרת רק עם מנוע השיחה
            return
        self.audit("system", "plan_drafts_superseded", {"plan": plan_id, "by": by})

    # ---------- helpers ----------
    def _reminder(self, rid: int):
        r = self.db.one("SELECT * FROM reminders WHERE id=?", (rid,))
        if not r:
            raise KeyError(rid)
        return r

    def _invoice(self, iid: int):
        return self.db.one("SELECT * FROM invoices WHERE id=?", (iid,))

    def _customer_block(self, cid: int) -> str | None:
        c = self.db.one("SELECT opted_out, disputed, paused_reason FROM customers WHERE id=?",
                        (cid,))
        plan = self.db.one("SELECT 1 FROM plans WHERE customer_id=? AND status IN "
                           "('proposed','approved')", (cid,))
        block = customer_blocked(opted_out=bool(c["opted_out"]), disputed=bool(c["disputed"]),
                                 plan_active=bool(plan), paused=c["paused_reason"])
        if block == "opted_out" and self._inherited_optout(cid):   # מבקר 263
            block = INHERITED_OPTOUT
        # critic סבב 64: הלקוח כתב והודעתו ממתינה לבעל העסק (טיוטה/כרטיס) ⇒ אין תזכורת חדשה, ומאושרת לא יוצאת.
        # היה: «קיבלתי, בודקת עם רואה החשבון ואחזור אליכם» ⇒ שבוע אחרי כן «חשבונית … פתוחה» יצאה בלי שאיש ענה.
        # משתחרר מעצמו כשבעל העסק ענה/סגר (אין השהיה שצריך לזכור לשחרר).
        if block is None:
            ids, contacts = self._waiting_owner()
            if cid in ids:
                return AWAITING_OWNER
            me = self.db.one("SELECT phone, email FROM customers WHERE id=?", (cid,))
            if me and self._contacts_of(me) & contacts:   # critic סבב 65: אותה כתובת ⇒ אותה החזקה
                return SHARED_CONTACT_HOLD   # q26-10: לא «הלקוח כתב לכם» — הכותב/ת הוא/היא לקוח אחר
        return block

    @staticmethod
    def _contacts_of(c) -> set[tuple[str, str]]:
        out = set()
        p = normalize_il_phone(c["phone"] or "")
        if p:
            out.add(("sms", p))
        e = (c["email"] or "").strip().lower()
        if e:
            out.add(("email", e))
        return out

    def _waiting_owner(self) -> tuple[set[int], set[tuple[str, str]]]:
        """critic סבב 64–65: לקוחות שהודעה שלהם ממתינה לבעל העסק, וגם הכתובות שלהם (טלפון/מייל משותף ⇒ אותו אדם
        או משק בית, כמו בכלל ההסרה). הבטחה («אשלם ביום חמישי») לא נכללת: היא כבר משהה עד מועד ומשתחררת לבד."""
        if not self._table_exists("drafts"):
            return set(), set()
        rows = self.db.q("SELECT DISTINCT c.id, c.phone, c.email FROM drafts d JOIN customers c ON c.id=d.customer_id "
                         "WHERE d.status IN ('pending_approval','needs_owner') AND d.intent != 'promise'")
        contacts: set[tuple[str, str]] = set()
        for r in rows:
            contacts |= self._contacts_of(r)
        return {r["id"] for r in rows}, contacts

    def shared_hold_names(self) -> dict[int, str]:
        """q26-10: לכל לקוח שמוחזק בגלל כתובת משותפת — שמות הלקוחות שהודעתם ממתינה לבעל העסק על אותה כתובת."""
        if not self._table_exists("drafts"):
            return {}
        rows = self.db.q("SELECT DISTINCT c.id, c.name, c.phone, c.email FROM drafts d JOIN customers c "
                         "ON c.id=d.customer_id WHERE d.status IN ('pending_approval','needs_owner') "
                         "AND d.intent != 'promise'")
        if not rows:
            return {}
        writers = [(r["id"], r["name"] or "לקוח אחר", self._contacts_of(r)) for r in rows]
        out: dict[int, str] = {}
        for c in self.db.q("SELECT id, phone, email FROM customers"):
            mine = self._contacts_of(c)
            names = [n for wid, n, cs in writers if wid != c["id"] and cs & mine]
            if names:
                out[c["id"]] = ", ".join(dict.fromkeys(names))
        return out

    def _customer_blocks(self) -> dict[int, str | None]:
        """הפעלה 175: `_customer_block` לכל הלקוחות בבת אחת (ל-/dashboard) — אותם כללים, 3–4 שאילתות במקום
        3 לכל לקוח. מוגן בבדיקת זהות מול `_customer_block` (tests/test_dashboard_batched.py)."""
        plans = {r["customer_id"] for r in self.db.q(
            "SELECT DISTINCT customer_id FROM plans WHERE status IN ('proposed','approved')")}
        waiting, contacts = self._waiting_owner()
        out: dict[int, str | None] = {}
        for c in self.db.q("SELECT id, opted_out, disputed, paused_reason, phone, email FROM customers"):
            block = customer_blocked(opted_out=bool(c["opted_out"]), disputed=bool(c["disputed"]),
                                     plan_active=c["id"] in plans, paused=c["paused_reason"])
            if block == "opted_out" and self._inherited_optout(c["id"]):   # מבקר 263
                block = INHERITED_OPTOUT
            if block is None and c["id"] in waiting:
                block = AWAITING_OWNER
            elif block is None and contacts and self._contacts_of(c) & contacts:
                block = SHARED_CONTACT_HOLD   # q26-10
            out[c["id"]] = block
        return out

    def _cancel_invoice(self, iid: int, reason: str) -> None:
        """כל תזכורת פעילה **שכוללת** את החשבונית (גם מאוחדת) מבוטלת — הנוסח שלה כבר לא נכון.
        התכנון הבא בונה הודעה על מה שנשאר פתוח, לאישור מחדש."""
        self.db.x("UPDATE reminders SET status='cancelled', block_reason=? WHERE status IN (?,?) "
                  "AND (invoice_id=? OR id IN (SELECT reminder_id FROM reminder_invoices "
                  "WHERE invoice_id=?))", (reason, *ACTIVE, iid, iid))


# מנהל 792 · מבקר 528 WWWWWWWWWW: סיומות ציבוריות דו-חלקיות — «co.il» אינו דומיין-אב של אף שולח
_PUBLIC_2LD = frozenset({"co.il", "org.il", "net.il", "ac.il", "gov.il", "muni.il", "k12.il", "idf.il",
                         "co.uk", "org.uk", "ac.uk", "com.au", "co.nz", "co.za", "com.br", "co.jp", "co.in"})
_AUTH_DOMAIN = {"spf": ("smtp.mailfrom", "smtp.helo"), "dkim": ("header.d", "header.i")}
_AUTH_RESULT = re.compile(r"(spf|dkim|dmarc)(?:/[0-9]+)?=([a-z]+)")
# מנהל 795: מילה שמתחילה כמו תוצאה אבל אינה תקינה (`dmarc=pass2`, `dmarc=fail/1`, `spf=`) — תוצאה «invalid»,
# לא מילה שמדלגים עליה
_AUTH_RESULT_ANY = re.compile(r"(spf|dkim|dmarc)(?:/[^=]*)?=.*")
_AUTH_FIELD = re.compile(r"[ \t]*([a-z0-9-]+)[ \t]*:")     # שם שדה בתחילת שורה, כשהספק מעביר כותרות גולמיות
_AUTH_PROP = re.compile(r"((?:smtp|header)\.[a-z]+)=(.*)")
# מנהל 794: רווח שאינו רווח/טאב/שורה חדשה (NBSP, U+2028, \x0b, \x1c…) ותווי בקרה — אין להם מקום בכותרת
_AUTH_BAD_CHAR = re.compile(r"[^\S \t\r\n]|[\x00-\x08\x0e-\x1f\x7f-\x9f]")
_AUTH_PLAIN = re.compile(r"[a-z0-9.@_+-]+")
_AUTH_OPEN = re.compile(r"[a-z.]+(?:/[0-9]+)?=")     # «שם=» בלי ערך: הערך במילה הבאה (לא `header.b=ab==`)
_AUTH_OPAQUE = "\x00"     # ערך במירכאות שאינו כתובת/דומיין פשוטים: «יש ערך, אבל הוא לא מתאים לאף דומיין»


def _auth_aligned(domain: str, from_domain: str) -> bool:
    """relaxed alignment: אותו דומיין, תת-דומיין של השולח, או דומיין-אב אמיתי שלו (לא סיומת ציבורית).
    מנהל 794: ערך ריק או אטום (מירכאות שלא נפתחו לכתובת פשוטה) אינו מתאים לאף דומיין."""
    d, f = domain.strip(".\"'<>"), from_domain.strip(".")
    if not d or _AUTH_OPAQUE in d:
        return False
    if d == f or d.endswith("." + f):
        return True
    return f.endswith("." + d) and "." in d and d not in _PUBLIC_2LD


def _auth_results(header: str) -> list[tuple[str, str, dict[str, str]]] | None:
    """מנהל 793: פירוק **מבני** של Authentication-Results ⇒ [(שיטה, תוצאה, מאפיינים)], או None לכותרת שבורה.
    חיפוש `dmarc=pass` בכל מקום בכותרת נתן לתוקף לכתוב את התוצאה בעצמו: כתובת המעטפה שלו מועתקת לכותרת
    (`smtp.mailfrom=dmarc=pass@attacker.example` — «=» חוקי בחלק המקומי), וכך גם מחרוזת במירכאות והערה בסוגריים.
    כאן: הערות מוסרות, ותוצאה נספרת רק כשהיא **מילה שלמה** (`spf=pass`) — ערך של מאפיין מתחיל תמיד בשם
    המאפיין ואינו יכול להכיל רווח, ולכן אינו יכול להיראות כתוצאה. מירכאות/סוגריים לא סגורים ⇒ None
    (לא מנחשים איפה הערך נגמר).
    מנהל 794 (תקיפה עצמית של 793) — שלושה מעקפים נסגרו:
    (א) `str.split()` מפצל גם על NBSP / U+2028 / \x1c, שחוקיים בכתובת SMTPUTF8 ⇒ `a<NBSP>dmarc=pass<NBSP>@…`
        נהיה מילה `dmarc=pass`. תו כזה, או תו בקרה, ⇒ None.
    (ב) ערך במירכאות (`smtp.mailfrom="x@attacker.example"` — חוקי לפי RFC 8601) נמחק, המאפיין נעלם, והתוצאה
        נספרה כ«pass בלי דומיין» ⇒ מאומת. עכשיו: תוכן פשוט (אותיות/ספרות/`.@_+-`) נפתח ונבדק כרגיל; כל תוכן אחר
        נשאר ערך אטום שאינו מתאים לאף דומיין. מאפיין עם ערך ריק (`smtp.mailfrom=` / ערך שכולו הערה) נשמר כריק.
    (ג) רווח אחרי «=» בלע את המילה הבאה — גם כשהיא תוצאה (`smtp.mailfrom="…" dmarc=fail` הסתיר את ה-fail).
        עכשיו «=» בסוף מילה מתחבר למילה הבאה רק כשהיא אינה «;» ואינה תוצאה."""
    h = _auth_clean(header)
    if h is None:
        return None
    out: list[tuple[str, str, dict[str, str]]] = []
    for _, results in _auth_segments(h):
        out.extend(results)
    return out


def _auth_segments(clean: str) -> list[tuple[str, list[tuple[str, str, dict[str, str]]]]]:
    """מנהל 794 (מבקר 530): הטקסט הנקי של `_auth_results` ⇒ [(authserv-id, תוצאות)] — פריט לכל כותרת.
    כותרת חדשה = שורה שלא מתחילה ברווח (שורת המשך של כותרת מקופלת מתחילה ברווח/טאב).
    מנהל 795 (תקיפה עצמית של 794):
    (א) ספק שמעביר כותרות **גולמיות** (`Authentication-Results: mx…`): שם השדה נקרא כ-authserv-id, ולכן שתי
        כותרות משני שרתים נראו כשרת אחד (אין `ambiguous`) ו-`ARC-Authentication-Results` שהשולח צירף נספרה.
        עכשיו שם השדה מוסר, ושורה של שדה אחר (ARC, Received-SPF…) אינה נספרת.
    (ב) מילה חשופה (בלי «=») באמצע כותרת אינה חוקית ב-RFC 8601 — כך נראית כותרת שנייה שחוברה לראשונה בלי
        שורה חדשה (רווח / פסיק / שורת המשך). היא פותחת פריט חדש עם authserv-id משלה.
    (ג) כותרת בלי תוצאות (`mx.example.net; none`) נשמרת כפריט ריק — היא עדיין «שרת נוסף» לעניין `ambiguous`.
    (ד) גרסת שיטה (`dmarc/1=fail`, חוקי ב-RFC 8601) נקראת; מילה שמתחילה בשם שיטה ואינה תקינה ⇒ תוצאה `invalid`."""
    segments: list[tuple[str, list[tuple[str, str, dict[str, str]]]]] = []
    for part in re.split(r"[\r\n]+(?=[^ \t\r\n])", clean):
        field = _AUTH_FIELD.match(part)
        if field:
            if field.group(1) != "authentication-results":
                continue
            part = part[field.end():]
        words: list[str] = []
        for word in re.sub(r"\s*/\s*(?=[0-9]+\s*=)", "/", re.sub(r"\s+=", "=", part.replace(";", " ; "))).split():
            prev = words[-1] if words else ""
            if _AUTH_OPEN.fullmatch(prev) and word != ";" and not _AUTH_RESULT_ANY.fullmatch(word):
                words[-1] = prev + word
            else:
                words.append(word)
        server, has_server = "", False
        results: list[tuple[str, str, dict[str, str]]] = []
        current: dict[str, str] | None = None
        for i, word in enumerate(words):
            if _AUTH_RESULT_ANY.fullmatch(word):
                m = _AUTH_RESULT.fullmatch(word)
                current = {}
                results.append((m.group(1), m.group(2), current) if m
                               else (word.split("=", 1)[0].split("/", 1)[0], "invalid", current))
            elif word == ";":
                current = None
            elif "=" in word:
                if current is not None and (p := _AUTH_PROP.fullmatch(word)):
                    current.setdefault(p.group(1), p.group(2))
            elif i == 0:
                server, has_server = word.rstrip("."), True
            elif (word.isdigit() and i == 1 and has_server) or (word == "none" and words[i - 1] == ";"):
                continue     # גרסת authserv (`mx 1;`) / «none» = לא בוצע אימות
            else:
                if results or has_server:
                    segments.append((server, results))
                server, has_server, results, current = word.rstrip(".,"), True, [], None
        if results or has_server:
            segments.append((server, results))
    return segments


def _auth_clean(header: str) -> str | None:
    """הכותרת באותיות קטנות, בלי הערות, עם מירכאות פתוחות/אטומות; None = שבורה (ראו `_auth_results`).
    מנהל 795: קריאה **לפי הסדר** (כמו ב-RFC 5322) במקום «קודם כל המירכאות, אחר כך הסוגריים»: מירכאה בתוך הערה
    היא תו רגיל. לפני כן שתי הערות עם מירכאה בודדת בכל אחת (`(a " b) … dmarc=fail (c " d)`) נקראו כמחרוזת אחת
    במירכאות, וכל מה שביניהן — כולל `dmarc=fail` אמיתי — נעלם."""
    h = (header or "").lower()
    if _AUTH_BAD_CHAR.search(h):
        return None
    out: list[str] = []
    i, n = 0, len(h)
    while i < n:
        c = h[i]
        if c == '"':
            j = i + 1
            while j < n and h[j] != '"':
                j += 2 if h[j] == "\\" else 1
            if j >= n:
                return None
            inner = h[i + 1:j]
            out.append(inner if _AUTH_PLAIN.fullmatch(inner) else _AUTH_OPAQUE)
            i = j + 1
        elif c == "(":
            depth, j = 1, i + 1
            while j < n and depth:
                if h[j] == "\\":
                    j += 1
                elif h[j] == "(":
                    depth += 1
                elif h[j] == ")":
                    depth -= 1
                j += 1
            if depth:
                return None
            out.append(" ")
            i = j
        elif c == ")":
            return None
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _auth_pass_counts(results: list, kind: str, from_domain: str) -> bool:
    """האם יש תוצאת pass של spf/dkim שנחשבת לאימות **של השולח**. תוצאה שמציינת דומיין אחר ⇒ לא; תוצאה בלי
    דומיין, או קריאה בלי from_domain ⇒ כמו לפני 528 (לא מחמירים בלי מידע).
    מנהל 794 (מבקר 530): תוצאה סותרת מבטלת — תוצאה שאינה pass על דומיין השולח (או בלי דומיין) לצד pass,
    או שתי תוצאות SPF עם כתובות מעטפה מדומיינים שונים (למייל יש מעטפה אחת)."""
    mine = [(result, next((props[k] for k in _AUTH_DOMAIN[kind] if k in props), None), props)
            for method, result, props in results if method == kind]
    if not from_domain:
        # מנהל 795: בלי דומיין שולח (מסלול ה-bounce) — `spf=pass; spf=fail` אינו «עבר» (למייל יש מעטפה אחת)
        if kind == "spf" and any(result in ("fail", "softfail", "invalid") for result, _, _ in mine):
            return False
        return any(result == "pass" for result, _, _ in mine)

    def relevant(domain: str | None) -> bool:
        return domain is None or _auth_aligned(domain.rsplit("@", 1)[-1], from_domain)

    if any(result != "pass" and relevant(domain) for result, domain, _ in mine):
        return False
    envelopes = {props["smtp.mailfrom"].rsplit("@", 1)[-1].strip(".") for _, _, props in mine
                 if "smtp.mailfrom" in props}
    if len(envelopes) > 1:
        return False
    return any(result == "pass" and relevant(domain) for result, domain, _ in mine)


def email_auth_verdict(header: str, from_domain: str = "", authserv_id: str = "", *, multi_each: bool = False) -> dict:
    """טהור. Authentication-Results ⇒ {spf, dkim, dmarc, verified}. verified רק כש-DMARC עבר, או
    (בלי DMARC) SPF או DKIM עברו **על דומיין שתואם לדומיין השולח** (מבקר 528: DMARC הוא בדיקת ההתאמה —
    כשהוא חסר, pass של `smtp.mailfrom=attacker.example` אינו אימות של `From: c1@example.com`).
    כותרת חסרה ⇒ לא מאומת (לא מניחים שעבר).
    מנהל 793: התוצאות נקראות מפירוק מבני (`_auth_results`) ולא מחיפוש בטקסט; DMARC שעבר עם `header.from=`
    של דומיין אחר אינו אימות של השולח; כמה תוצאות DMARC (כותרת כפולה) ⇒ מספיק שאחת אינה pass כדי לא לאמת.
    מנהל 794 (מבקר 530 YYYYYYYYYY): כותרת שנייה שהשולח צירף בעצמו (`mx.attacker.example; dmarc=pass …`) גברה
    על האמיתית. עכשיו: (1) `authserv_id` (ההגדרה INBOUND_AUTHSERV_ID) ⇒ נספרות רק כותרות של השרת הזה;
    (2) בלי ההגדרה, כותרות מכמה שרתים שונים ⇒ לא מאומת (`ambiguous`) — אי אפשר לדעת איזו אמיתית;
    (3) `dmarc=none` לצד `dmarc=pass` ⇒ לא מאומת; (4) SPF/DKIM סותרים ⇒ ראו `_auth_pass_counts`.
    מנהל 796 (מבקר 531): כמה כותרות שונות **מאותו שרת** ⇒ גם `ambiguous` (ראו בגוף הפונקציה)."""
    clean = _auth_clean(header)
    if clean is None:
        return {"spf": "none", "dkim": "none", "dmarc": "none", "verified": False, "malformed": True}
    segments = _auth_segments(clean)
    want = (authserv_id or "").lower().strip().rstrip(".")
    if want:
        segments = [(server, rs) for server, rs in segments if server == want]
    # מנהל 796 (מבקר 531 ZZZZZZZZZZ): ה-authserv-id ציבורי — המתחזה מצרף כותרת **בשם השרת האמיתי** שמשלימה
    # שיטה שהאמיתית לא דיווחה (`dkim=pass header.d=…` כשאין `dkim=` אמיתי) ⇒ אין סתירה, וה-pass נספר.
    # לכן כותרות לא מאחדים: יותר מכותרת אחת (אחרי הסינון לפי השרת) ⇒ `ambiguous`, לא מאומת. לא «רק הראשונה»:
    # סדר הכותרות אצל ספק ה-inbound אינו מובטח. עותק זהה של אותה כותרת אינו מוסיף מידע ואינו נספר.
    distinct: list = []
    for seg in segments:
        if seg not in distinct:
            distinct.append(seg)
    results = [r for _, rs in distinct for r in rs]
    # מנהל 795: מדווחים את התוצאה הגרועה ולא את הראשונה — `spf=pass` שהשולח צירף לפני `spf=fail` האמיתי
    # הסתיר את ה-fail ממסלול ה-bounce (שם fail = «החזק לבדיקה» ולא «חסום כתובת»)
    res = {k: "fail" if any(m == k and r == "fail" for m, r, _ in results)
           else next((r for m, r, _ in results if m == k), "none") for k in ("spf", "dkim")}
    fd = (from_domain or "").lower().strip()
    every = [(r, props) for m, r, props in results if m == "dmarc"]
    dmarc = [(r, props) for r, props in every if r != "none"]
    bad = next((r for r, _ in dmarc if r != "pass"), None)
    res["dmarc"] = bad or ("pass" if dmarc else "none")
    if len(distinct) > 1:
        # BACKLOG 1268 (מנהל 796, ממתין לבחירת ספק): שרת אמיתי שכותב כמה כותרות באותו authserv-id. מאחורי דגל
        # (`INBOUND_AUTH_MULTI_EACH`, רק עם INBOUND_AUTHSERV_ID): מאומת רק אם **כל** כותרת מאמתת בעצמה — כותרת מזויפת
        # שמשלימה שיטה לא משדרגת כותרת אמיתית שנכשלה / חסרה (היא עצמה לא עוברת ⇒ הכול לא מאומת). שמרני: שרת שמפצל
        # שיטות (SPF בכותרת אחת, DKIM בשנייה) ונכשל באחת ⇒ עדיין לא מאומת.
        if multi_each and want:
            each = all(_auth_verified(rs, fd) for _, rs in distinct)
            return {**res, "verified": each, "ambiguous": not each, **({"multi_each": True} if each else {})}
        return {**res, "verified": False, "ambiguous": True}
    return {**res, "verified": _auth_verified(results, fd)}


def _auth_verified(results: list, fd: str) -> bool:
    """אותו כלל אימות כמו בסוף `email_auth_verdict`, על רשימת תוצאות אחת (כותרת אחת / איחוד)."""
    every = [(r, props) for m, r, props in results if m == "dmarc"]
    dmarc = [(r, props) for r, props in every if r != "none"]
    bad = next((r for r, _ in dmarc if r != "pass"), None)
    if dmarc:
        ok = bad is None and len(dmarc) == len(every) and all(
            not fd or "header.from" not in props or _auth_aligned(props["header.from"].rsplit("@", 1)[-1], fd)
            for _, props in dmarc)
    else:
        ok = _auth_pass_counts(results, "spf", fd) or _auth_pass_counts(results, "dkim", fd)
    return ok


class _CreditHeld(Exception):  # noqa: N818
    """רענון גילה זיכוי חדש שלא ניתן לשייך ⇒ הלקוח הושהה (credit_review). פנימי לשירות."""


def _sent_count(outbox, channel: str) -> int:
    """הפעלה 182: מהמונה לכל חיי התהליך (SentLog.by_channel) — היומן עצמו בתקרה. sender מותאם
    שמחזיק רשימה רגילה ⇒ ספירה כמו קודם. הפעלה 203: הודעות לבעל העסק (audience='owner') לא נספרות —
    המונה בדשבורד = הודעות ללקוחות."""
    by = getattr(outbox, "by_channel", None)
    if by is not None:
        return by.get(channel, 0) - getattr(outbox, "owner_by_channel", {}).get(channel, 0)
    return sum(m["channel"] == channel and m.get("audience") != "owner" for m in outbox)


def _owner_sent_count(outbox) -> int:
    """הפעלה 206: כמה הודעות יצאו לבעל העסק (כל הערוצים) לכל חיי התהליך — מ-SentLog.owner_by_channel,
    כך שנשאר מדויק גם אחרי תקרת היומן. sender מותאם עם רשימה רגילה ⇒ ספירת audience='owner'."""
    owner = getattr(outbox, "owner_by_channel", None)
    if owner is not None:
        return sum(owner.values())
    return sum(isinstance(m, dict) and m.get("audience") == "owner" for m in outbox)


def _rebuild_keep_log(old: DryRunSender, s: Settings) -> DryRunSender:
    new = build_dry_sender(s)
    new.sent = old.sent          # יומן ה-dry-run נשמר
    return new


def _orbit_join(t: dict) -> str:
    """עסק שמשלם דרך אורביט: ההצטרפות היא שם, לא בגבי."""
    if t.get("source") != "orbit":
        return ""
    url = t.get("billing_url")
    return f" ההצטרפות והתשלום — דרך אורביט: {url}" if url else " ההצטרפות והתשלום — דרך אורביט."


def _in_days(n: int) -> str:
    """עברית תקינה: מחר / בעוד יומיים / בעוד N ימים (לא "בעוד 1 ימים")."""
    return {1: "מחר", 2: "בעוד יומיים"}.get(n, f"בעוד {n} ימים")


_UNSUB_TOKEN = re.compile(r"(/u/)[A-Za-z0-9_-]{16,}")


def redact_tokens(text):
    """critic סבב 6 (R3 של QA לא הושלם): טוקן ההסרה נשמר כ-hash ב-link_tokens, אבל הגלוי נשאר
    בעותקים של ההודעות שנשלחו (messages.body/payload, reminders.payload). מי שקורא את ה-DB יכול
    להסיר כל לקוח. אחרי השליחה שומרים רק מסווה. הקישור עצמו ממשיך לעבוד דרך ה-hash."""
    return _UNSUB_TOKEN.sub(r"\1[redacted]", text) if text else text


def _redact_rows(rows: list[dict]) -> list[dict]:
    """מנהל 553 (PPP): מסווה טוקני הסרה חיים בכל שדה טקסט של שורות ייצוא (לא נוגע ב-DB)."""
    return [{k: (redact_tokens(v) if isinstance(v, str) else v) for k, v in r.items()} for r in rows]


def _estimated(row) -> bool:
    """המועד חושב (אין dueDate במקור) ולא תוקן/אושר ע״י בעל העסק ⇒ לא מוצג לחייב."""
    try:
        return bool(row["due_estimated"])
    except (IndexError, KeyError):
        return False


def _sha(payload: str) -> str:
    return hashlib.sha256((payload or "").encode()).hexdigest()


__all__ = ["CollectService", "build_dry_sender", "message_from_json"]
