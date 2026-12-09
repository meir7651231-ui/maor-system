"""טיוטה – לבדיקת עו״ד. תבניות אנגליות 1:1 מול העבריות המאושרות (הכרעת Grok 9.12; צ'קליסט:
team/legal-checklist-english-templates.md).

**לא פעיל.** שום קוד בזמן ריצה לא מייבא את הקובץ הזה: תזכורות יוצאות רק מ-`templates.STEPS` / `STEPS_MULTI`, ותשובות
שיחה באנגלית רק מ-`conversation.EN_APPROVED_TEMPLATES` (ריק). הפעלה = אחרי אישור legal בלבד:
  1. להעביר את `STEPS_EN` / `STEPS_MULTI_EN` ל-`app/templates.py` ולהכליל אותם ב-`template_version()` (ר-12 — שינוי
     הגרסה מבטל אישורים קודמים, ולכן לא עכשיו, כשזו רק טיוטה).
  2. להעתיק את הכוונות המאושרות מ-`EN_REPLY_DRAFTS` ל-`conversation.EN_APPROVED_TEMPLATES`.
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

from app.conversation import Intent
from app.templates import MultiStep, Step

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
    #  שעה בטלפון 1201.» (מצוקה בלי סיכון אובדני; ער״ן הוא קו עברי — לשאלת העו״ד אם להוסיף קו באנגלית)
    Intent.DISTRESS: "We're very sorry to hear that. The payment can wait — we've stopped all reminders. If things "
                     "are hard at the moment, Eran emotional support is available 24/7 at 1201.",
}
