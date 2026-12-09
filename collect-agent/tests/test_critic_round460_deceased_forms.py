"""מבקר סבב 460 · TTTTTTTT עדיין פתוח (7 ניסוחי חדלות פירעון; ראשון בתור למנוע). 706 (אישור-מחדש לפעולות צוות) נבדק:
מקביליות קוד אחד (totp_last אטומי), reauth אחרי מחיקת סשן, שחזור/מחיקה מנקים session_fresh — עומד; הגדרות רגישות
בלי אישור-מחדש כבר ב«הבא (1)» של המנהל (לא כפילות). CSV — שלילי/(500)/500- ⇒ credits, 5e2/«1,200.50» תקינים — נקי.
תחום חדש — ניסוחי פטירה שלא מזוהים:
UUUUUUUU — פנייה מבן/בת משפחה על פטירת החייב ⇒ UNKNOWN / normal (בלי sensitive, בלי deceased, בלי דחוף) ⇒ התזכורות
וקישור התשלום ממשיכים למשפחה האבלה: «Sadly David has died», «I am his widow», «הוא כבר לא בחיים», «האיש הזה מת»,
«מת לפני חודש», «נפל במלחמה», «ניפטר» (כתיב מלא נפוץ). מוכרים: «הוא נפטר», «אמי ע״ה», «He passed away», «נהרג בתאונה».
בעלים: גבי מנוע · `app/conversation.py` → תגית deceased (RX של CANT_PAY / sensitive).
בקרות: «He passed away last month» / «אמי ע״ה» ⇒ deceased + דחוף; «הדדליין מת» (לא אדם) לא נבדק כאן.
"""
from datetime import date

import pytest

from app.conversation import Context, Escalation, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MISSED = ["Sadly David has died", "I am his widow", "הוא כבר לא בחיים", "האיש הזה מת", "מת לפני חודש",
          "נפל במלחמה", "ניפטר"]


@pytest.mark.parametrize("text", MISSED)
def test_deceased_forms_are_sensitive_urgent(text):
    d = respond(text, CTX)
    assert "sensitive" in d.tags and d.escalate is Escalation.URGENT


@pytest.mark.parametrize("text", ["He passed away last month", 'אמי ע"ה', "אבא שלי נפטר לפני שבוע, אני הבת"])
def test_control_known_forms(text):
    d = respond(text, CTX)
    assert "deceased" in d.tags and d.escalate is Escalation.URGENT


# מנהל 708: הרחבות מאותה משפחה — גם הן deceased + דחוף
@pytest.mark.parametrize("text", ["אבא שלי מת", "היא מתה מסרטן", "בעלי נהרג", "אני אלמנתו", "she is dead",
                                  "he fell in the war", "David has sadly passed away",
                                  "הוא ניפטר לפני שנה, מה עושים?"])
def test_deceased_family_forms(text):
    d = respond(text, CTX)
    assert "deceased" in d.tags and d.escalate is Escalation.URGENT


# מנהל 708: «מת» כסלנג / חפץ, «כמעט נהרג», «ניפטרתי מהחוב» — לא פטירה (אין «מצטערים לשמוע» ללקוח חי)
@pytest.mark.parametrize("text", ["הטלפון מת לפני חודש", "אני מת על השירות שלכם", "הוא מת מצחוק",
                                  "היא מתה לדעת מתי זה מגיע", "הדדליין מת", "sadly my phone has died",
                                  "unfortunately the card has died, will pay tomorrow", "he is dead serious",
                                  "כמעט נהרג בכביש, אשלם מחר", "הוא עדיין בחיים", "ניפטרתי מהחוב",
                                  "העסק מת לפני שנה", "הוא מת כבר לשלם", "אני מת לסגור את זה"])
def test_dead_slang_is_not_deceased(text):
    d = respond(text, CTX)
    assert "deceased" not in d.tags and "sensitive" not in d.tags
