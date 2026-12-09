"""מנהל 709 · מבקר 461🟡 VVVVVVVV — הכחשה מפורשת של חדלות פירעון לא מתויגת insolvency (ההבטחה נשמרת),
ומנגד כל מה שאינו הכחשה חד-משמעית נשאר insolvency + דחוף (הטעות לכיוון הבטוח — ר-6)."""
from datetime import date

import pytest

from app.conversation import Context, Intent, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

DENIED = [
    "אף פעם לא פשטתי רגל, אשלם מחר", "לא פשטתי את הרגל, אשלם מחר", "אנחנו לא הוכרזנו חדלי פירעון, נשלם מחר",
    "לא הוכרזתי כפושט רגל, אשלם מחר", "לא מינו לי כונס נכסים, אשלם מחר", "לא ניתן לי צו הפטר, אשלם מחר",
    "אני לא נמצא בהליך חדלות פירעון, אשלם מחר", "אני לא בפשיטת רגל, אשלם מחר", "אשלם מחר, ולא פשטתי רגל",
    "בחיים לא פשטתי רגל, אשלם מחר",
]


@pytest.mark.parametrize("text", DENIED)
def test_denial_keeps_promise(text):
    d = respond(text, CTX)
    assert "insolvency" not in d.tags and d.intent is Intent.PROMISE


STILL_INSOLVENT = [
    "עדיין לא קיבלתי הפטר",            # בתוך ההליך, לפני הפטר
    "עוד לא קיבלתי הפטר, אשלם מחר",
    "לא קיבלתי הפטר עדיין",
    "עוד לא מונה לי נאמן אבל אני בהליך חדלות פירעון",
    "לא קיבלתי הפטר, אני בהליך חדלות פירעון",   # הפסוקית השנייה נשארת
    "לא אשלם, פשטתי רגל",              # שלילה רחוקה
    "אני לא יכול לשלם, הוכרזתי פושט רגל",
    "פשטתי רגל", "קיבלתי הפטר", "אני בהליך פשיטת רגל", "מונה לי נאמן",
]


@pytest.mark.parametrize("text", STILL_INSOLVENT)
def test_not_a_clean_denial_stays_insolvency(text):
    d = respond(text, CTX)
    assert "insolvency" in d.tags and "sensitive" in d.tags


def test_denial_alone_is_not_insolvency_and_not_promise():
    d = respond("לא פשטתי רגל", CTX)
    assert "insolvency" not in d.tags and d.intent is not Intent.PROMISE


def test_denial_with_hardship_is_plain_cant_pay():
    d = respond("לא פשטתי רגל אבל אין לי כסף עכשיו", CTX)
    assert d.intent is Intent.CANT_PAY and "insolvency" not in d.tags
