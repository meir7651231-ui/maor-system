"""טיוטה – לבדיקת עו״ד. תבניות אנגליות 1:1 מול העבריות המאושרות (הכרעת Grok 9.12; צ'קליסט:
team/legal-checklist-english-templates.md).

**לא פעיל.** תזכורות יוצאות רק מ-`templates.STEPS` / `STEPS_MULTI`, ותשובות שיחה באנגלית רק מ-
`conversation.EN_APPROVED_TEMPLATES` (ריק).
  1. ✅ (Grok 12.12, צ'קליסט legal §6) `STEPS_EN` / `STEPS_MULTI_EN` עברו ל-`app/templates.py` ונכללים ב-
     `template_version()` — עדיין לא מחוברים לשליחה.
  2. אחרי אישור legal: להעתיק את הכוונות המאושרות מ-`EN_REPLY_DRAFTS` ל-`conversation.EN_APPROVED_TEMPLATES`.
הבודק האוטומטי של legal רץ על הטיוטה כבר עכשיו (`tests/test_engine_en_templates_draft.py`).

סטיות מהעברית (לשאלת העו״ד):
  • תשובות השיחה סטטיות (`frame` מוסיף רק את שם העסק) ⇒ **בלי שם הלקוח** («תודה שעדכנתם דנה» ⇒ «Thanks for letting us
    know»). לשם 1:1 צריך הרחבה של `frame` ל-`{first}` — החלטת מוצר.
  • **אין טיוטה** ל: PROMISE (התשובה העברית כוללת מועד דינמי / שאלת מועד — שתי תשובות שונות לאותה כוונה), HOW_TO_PAY
    (כוללת קישור מההקשר — אסור קישור קבוע בנוסח, §7), MINOR (ר-6), LEGAL / THANKS / UNKNOWN (אין תשובה גם בעברית),
    DISTRESS עם סיכון אובדני (ער״ן יוצא בנתיב נפרד, CRISIS_TAG).
  • SMS «Reply STOP to opt out» מגיע מ-`{stop}` כמו בעברית — לא חלק מהנוסח.
"""
from __future__ import annotations

from app import templates
from app.conversation import Intent

# ═══ תזכורות: הועברו ל-app/templates.py (STEPS_EN / STEPS_MULTI_EN, בתוך template_version) — Grok 12.12 ═══
STEPS_EN = templates.STEPS_EN
STEPS_MULTI_EN = templates.STEPS_MULTI_EN

# ═══ תשובות שיחה (כוונה ⇒ גוף; frame מוסיף את שם העסק). מקור עברי לכל שורה בהערה ═══
EN_REPLY_DRAFTS: dict[Intent, str] = {
    # «הבקשה התקבלה — לא יישלחו אליכם עוד תזכורות אוטומטיות.»
    Intent.OPT_OUT: "Your request has been received — you will not receive any more automatic reminders.",
    # «סליחה על ההטרדה! נעדכן את הפרטים אצלנו ולא נפנה שוב למספר הזה.»
    Intent.WRONG_PERSON: "Sorry for the disturbance! We'll update our records and won't contact this number again.",
    # «תודה שעדכנתם {first}. עצרנו את התזכורות, ונחזור אליכם אישית כדי לברר את העניין.»
    Intent.DISPUTE: "Thanks for letting us know. We've stopped the reminders and will get back to you personally "
                    "to look into it.",
    # «תודה שעדכנתם {first}! עצרנו את התזכורות ונבדוק את התשלום מול הרישומים שלנו. אם יש אסמכתא (צילום או מספר
    #  העברה) — אפשר לשלוח כאן, זה יזרז את הבדיקה.»
    Intent.PAID_CLAIM: "Thanks for letting us know! We've stopped the reminders and will check the payment against "
                       "our records. If you have a confirmation (a screenshot or transfer number), you can send it "
                       "here — it will speed things up.",
    # «{first}, תודה ששיתפתם. נחזור אליכם אישית כדי למצוא יחד פתרון שמתאים לכם.»
    Intent.CANT_PAY: "Thank you for sharing. We'll get back to you personally to find a solution that works for you.",
    Intent.PLAN_REQUEST: "Thank you for sharing. We'll get back to you personally to find a solution that works "
                         "for you.",
    # «שלום! ההודעה נשלחה בנוגע לחשבונית שהופקה עבורכם. אם יש שאלה — אפשר להשיב כאן.»
    Intent.WHO_IS_THIS: "Hello! This message was sent regarding an invoice issued to you. If you have a question, "
                        "you can reply here.",
    # «{first}, מצטערים מאוד לשמוע. התשלום יכול לחכות — עצרנו את כל התזכורות. אם קשה לכם עכשיו, ער"ן זמינים בכל
    #  שעה בטלפון 1201.» legal 12.12 §2.3 (מצוקה בלי סיכון אובדני; ער״ן הוא קו עברי — לשאלת העו״ד אם להוסיף קו באנגלית)
    Intent.DISTRESS: "We're very sorry to hear that. The payment can wait — we've stopped all reminders. If things "
                     "are hard at the moment, ERAN (emotional first aid) is available 24/7 at 1201.",
}
