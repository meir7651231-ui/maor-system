"""מבקר 461 · VVVVVVVV — המקבילה האנגלית ל-709: הכחשה מפורשת של חדלות פירעון + הבטחה תויגה insolvency
(דחוף + השהיית-בעלים) וההבטחה אבדה. עכשיו: שלילה צמודה נמחקת בנרמול ⇒ promise. הצד המגן: חדלות אמיתית,
«not bankrupt yet», «haven't filed yet», וחדלות נוספת באותה הודעה — עדיין insolvency."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x")

DENIAL_PROMISE = ["I'm not bankrupt, will pay friday", "I am not bankrupt, I will pay on friday",
                  "I never filed for bankruptcy, will pay tomorrow", "we are not in bankruptcy, paying next week"]
STILL_INSOLVENT = ["I filed for bankruptcy", "not paying, I'm in bankruptcy", "I'm bankrupt",
                   "I haven't filed for bankruptcy yet", "I'm not bankrupt yet but I can't pay",
                   "I'm not bankrupt, I'm in insolvency proceedings", "we're under receivership"]


@pytest.mark.parametrize("text", DENIAL_PROMISE)
def test_denial_keeps_promise(text):
    d = respond(text, CTX)
    assert "insolvency" not in d.tags and d.intent == Intent.PROMISE


@pytest.mark.parametrize("text", STILL_INSOLVENT)
def test_real_insolvency_still_caught(text):
    assert "insolvency" in respond(text, CTX).tags
