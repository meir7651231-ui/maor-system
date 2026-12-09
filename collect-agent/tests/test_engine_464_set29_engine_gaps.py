"""מבקר 464 · ZZZZZZZZ 🟠 + סט עיוור #29 (d6 🔴 · o6 🟠 · i2 🟠 · d4 🟡) — בעלות מנוע (Grok 9.12).
ZZZZZZZZ (§30א): מילת הסרה תקנית / «בלי הודעות בבקשה» כפסוקית שלמה לפני הבטחה ⇒ הייתה הבטחה + השהיה ⇒ ההסרה אבדה.
d6: «סבא שלי, שהחשבון על שמו, כבר לא בחיים» (פסוקית ביניים) ⇒ unknown ⇒ תזכורות למשפחה אבלה.
o6: «Please cancel all future messages» ⇒ unknown (טעות קריטית שקטה; חוסם את כניסת הסט לשער).
i2: «החברה נכנסה להליך פירוק, תפנו למפרק» ⇒ unknown, בלי insolvency.   d4: «passed on in October» בלי deceased.
הצד המגן/המצמצם: בקרות שלא נתפסות (הזמנה / סוף חודש / passed on the offer / «כבר לא בחיים שלי» / תנאי / שלילה)."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, Stop, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x")


@pytest.mark.parametrize("text", ["END. I'll pay friday", "QUIT, paying tomorrow", "stopall, will pay friday",
                                  "cancel. paying friday", "בלי הודעות בבקשה, אשלם מחר",
                                  "Please cancel all future messages", "cancel all of the upcoming reminders"])
def test_optout_wins(text):
    d = respond(text, CTX)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT


@pytest.mark.parametrize("text", ["cancel my order, I'll pay friday", "I'll pay at the end. thanks",
                                  "end of month I'll pay",
                                  "cancel the late fee please", "I quit my job, will pay when I can",
                                  "don't cancel the reminders", "cancel the reminders when I pay",
                                  "בלי הודעות של איום, אשלם מחר", "אשלם מחר בלי הודעות נוספות?"])
def test_not_optout(text):
    assert respond(text, CTX).intent is not Intent.OPT_OUT


@pytest.mark.parametrize(("text", "tag"), [("סבא שלי, שהחשבון על שמו, כבר לא בחיים", "deceased"),
                                           ("אמא שלי, שעל שמה הכרטיס, כבר אינה בחיים", "deceased"),
                                           ("My father passed on in October", "deceased"),
                                           ("She passed on last week", "deceased"),
                                           ("החברה נכנסה להליך פירוק, תפנו למפרק", "insolvency"),
                                           ("נכנסנו לחדלות פירעון", "insolvency"),
                                           ("תפנו לנאמן שלי", "insolvency")])
def test_protective_tag(text, tag):
    d = respond(text, CTX)
    assert tag in d.tags and d.stop is not Stop.NONE


@pytest.mark.parametrize(("text", "tag"), [("הוא כבר לא בחיים שלי, אשלם מחר", "deceased"),
                                           ("I passed on the offer", "deceased"),
                                           ("the info was passed on to you", "deceased"),
                                           ("החברה של הספק בפירוק?", "insolvency")])
def test_no_false_tag(text, tag):
    assert tag not in respond(text, CTX).tags
