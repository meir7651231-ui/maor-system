"""מבקר 460 · UUUUUUUU 🔴 — ניסוחי פטירה נפוצים ⇒ unknown רגיל ⇒ תזכורות וקישור תשלום למשפחה האבלה.

עכשיו (`_DECEASED_MORE` ב-`_deceased_holder`, משותף לזיהוי ולתיוג): cant_pay + deceased + sensitive + דחוף + השהיה.
בקרות: ביטויים שאינם פטירה של אדם («אני מת עליכם», «מת מצחוק», «מת לשלם», «the battery has died», «sadly the deal
died», «נפטרה מהחוב», «המחיר נפל», «I am a widow» — הלקוחה עצמה, לא פטירת בעל החשבון) — בלי deceased."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Escalation, Intent, Stop, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x")

DECEASED = ["ניפטר", "ניפטרה לפני שבועיים", "Sadly David has died", "Sadly, my husband passed last week",
            "I am his widow", "I'm her widower", "הוא כבר לא בחיים", "היא כבר אינה בחיים", "האיש הזה מת",
            "בעלי מת בחודש שעבר", "מת לפני חודש", "מתה אתמול", "נפל במלחמה", "הבן שלי נפל בקרב",
            "Sarah has passed away"]
NOT = ["אני מת עליכם", "הוא מת על השיעורים", "מת מצחוק", "הוא מת לשלם לכם", "the battery has died",
       "sadly my phone has died", "sadly the deal died", "היא ניפטרה מהחוב", "המחיר נפל", "הוא עדיין בחיים",
       "I am a widow", "the deal has died", "my phone died, will pay tomorrow"]


@pytest.mark.parametrize("text", DECEASED)
def test_deceased_paused_urgent_no_link(text):
    d = respond(text, CTX)
    assert d.intent == Intent.CANT_PAY and "deceased" in d.tags and "sensitive" in d.tags
    assert d.escalate is Escalation.URGENT and d.stop != Stop.NONE
    assert "pay.example" not in (d.reply or "")


@pytest.mark.parametrize("text", NOT)
def test_not_a_death(text):
    assert "deceased" not in respond(text, CTX).tags


# אחרי מיזוג עם מנהל 708: «passed» בלי away (+זמן) ושם בלי sadly — ובקרות-אנגלית שלא ייתפסו
@pytest.mark.parametrize("text", ["sadly the deadline passed yesterday", "sadly the bill passed in the house",
                                  "the payment has passed",
                                  "I passed the exam last week", "sadly I passed on the offer",
                                  "Sadly we passed on it last week"])
def test_en_passed_not_death(text):
    assert "deceased" not in respond(text, CTX).tags
