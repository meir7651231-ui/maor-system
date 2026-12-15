"""מבקר סבב 594 · QQQQQQQQQQQQQ 🟡 (גבי מנוע) — «X ישלם, תפנו אליו <טלפון>» ⇒ promise של הלקוחה; הבקשה והמספר נבלעים.

«בעלי ישלם מחר» ⇒ promise — נכון (critic 105, בלי בקשת פנייה). אבל כשהלקוחה מבקשת במפורש **לפנות לצד שלישי** ונותנת
מספר — «אבא שלי ישלם, תפנו אליו 052-7654321», «בעלי ישלם, תתקשרו אליו 0541234567», «my husband will pay, text him at
0527654321» ⇒ intent=promise (בלי תאריך), escalate=none. מקצה לקצה (אומת, SMS): needs_owner=0, השהיה 3 ימים, טיוטה
«עד איזה תאריך בערך יהיה נוח לכם?» **ללקוחה**, ותקציר «דנה כהן אמר/ה שישלם/תשלם (בלי תאריך)» — בלי המספר ובלי שמישהו
אחר אמור לשלם. אחרי 3 ימים התזכורות חוזרות לדנה; בעל העסק לא יודע שיש משלם אחר ומספר שהלקוחה הסכימה שיפנו אליו (פנייה
לצד שלישי בענייני חוב = החלטה של בעל העסק, לא של הבוט — אבל צריך לדעת עליה).
ביקורת: «בעלי ישלם מחר» ⇒ promise; «זה לא הטלפון שלי יותר, המספר החדש …» ⇒ wrong_person (מזוהה).
רכיב: app/conversation.py → ענף ההבטחה (`Intent.PROMISE`):
פועל-פנייה («תפנו/תתקשרו/תכתבו/text/call him/her») + מספר טלפון
של צד שלישי ⇒ escalate + כרטיס «הלקוחה ביקשה לפנות ל<מספר>», לא הבטחה נקייה.
"""
from __future__ import annotations

import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

_REDIRECT = ["אבא שלי ישלם, תפנו אליו 052-7654321", "בעלי ישלם, תתקשרו אליו 0541234567",
             "my husband will pay, text him at 0527654321"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_control_third_party_promise_without_redirect():
    assert _d("בעלי ישלם מחר").intent == Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQ: בקשת פנייה לצד שלישי עם מספר ⇒ promise נקי, escalate=none")
@pytest.mark.parametrize("text", _REDIRECT)
def test_redirect_with_number_escalates(text):
    d = _d(text)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate)


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQ: מקצה לקצה — needs_owner=0, המספר לא בתקציר")
def test_inbound_redirect_reaches_owner_with_number(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אבא שלי ישלם, תפנו אליו 052-7654321")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "promise", (dict(row), out["intent"])
