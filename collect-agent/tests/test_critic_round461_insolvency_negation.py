"""מבקר סבב 461 · TTTTTTTT ✓ (מנהל 707: הוכרזתי / פשטתי את הרגל / מונה לי נאמן / צו הפטר / בפירוק / בכינוס — מתויגים;
צד שלישי «הספק שלי הוכרז…», «הלקוח שלי בפירוק», «פירוק המטבח» — לא). UUUUUUUU עדיין פתוח (פטירה).
תקיפת התיקון — שלילה:
VVVVVVVV — הכחשה מפורשת של חדלות פירעון + הבטחה ⇒ insolvency + דחוף + השהיית-בעלים (ר-6), ההבטחה אובדת והלקוח
שאמר «אשלם מחר» נתקע עד שבעל העסק ישחרר: «לא הוכרזתי פושט רגל, אשלם מחר», «מעולם לא הוכרזתי פושט רגל»,
«לא מונה לי נאמן, אשלם מחר», «לא קיבלתי הפטר, אשלם מחר», «אני לא בהליך פשיטת רגל, אשלם מחר», «לא פשטתי רגל…»
(הצורה הישנה של 285 — אותו פער). מנגד «אני לא פושט רגל, אשלם מחר» / «החברה שלי לא בפירוק…» ⇒ promise (תקין).
בעלים: גבי מנוע · `app/conversation.py` → `_INSOLVENT_ME` (+ `_INSOLVENCY_TAG` — «בהליך פשיטת רגל» בלי שלילה).
הצעה: «לא / מעולם לא / אף פעם לא» צמוד לפועל ⇒ לא insolvency (הכוונה האחרת — promise — נשארת).
"""
from datetime import date

import pytest

from app.conversation import Context, Intent, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

NEGATED = ["לא הוכרזתי פושט רגל, אשלם מחר", "מעולם לא הוכרזתי פושט רגל, אשלם מחר", "לא מונה לי נאמן, אשלם מחר",
           "לא קיבלתי הפטר, אשלם מחר", "אני לא בהליך פשיטת רגל, אשלם מחר", "לא פשטתי רגל, אשלם מחר"]


@pytest.mark.xfail(strict=True, reason="VVVVVVVV: הכחשת חדלות פירעון מתויגת insolvency ⇒ ההבטחה אובדת")
@pytest.mark.parametrize("text", NEGATED)
def test_negated_insolvency_keeps_promise(text):
    d = respond(text, CTX)
    assert "insolvency" not in d.tags and d.intent is Intent.PROMISE


@pytest.mark.parametrize("text", ["אני לא פושט רגל, אשלם מחר", "החברה שלי לא בפירוק, אשלם מחר"])
def test_control_negations_already_ok(text):
    d = respond(text, CTX)
    assert "insolvency" not in d.tags and d.intent is Intent.PROMISE


@pytest.mark.parametrize("text", ["הוכרזתי פושט רגל", "מונה לי נאמן", "החברה שלי בפירוק"])
def test_control_707_positive_forms(text):
    assert "insolvency" in respond(text, CTX).tags
