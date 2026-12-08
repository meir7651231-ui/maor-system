"""משפט 8.12 §3ג (מנהל 680 · עמדת גבי מנוע): כשרצפת ההגנה עולה (השהיה + כרטיס) — `auto_send=False`.

לפני: «מי זה? לא מכיר» ב-safe_auto ⇒ protective_floor + השהיה + כרטיס, אבל תשובת הזיהוי («ההודעה נשלחה בנוגע
לחשבונית…») יצאה לבד — אישור לזר שיש קשר בין המספר לעסק ולחוב (גילוי לצד שלישי, הגנת הפרטיות). «בספק — המגן
מנצח». חריג יחיד שנשאר אוטומטי: הודעת ער״ן (הכרעת 5.12) — בקרות למטה. בקרות: בלי רצפה ⇒ ביט-זהה."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import CRISIS_REPLY, CRISIS_TAG, Context, Intent, OwnerPolicy, respond

AUTO = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
               policy=OwnerPolicy(approval_mode="safe_auto"))

FLOOR = ["מי זה? לא מכיר", "מי זה דני? לא מכיר"]


@pytest.mark.parametrize("text", FLOOR)
def test_floor_blocks_autosend(text):
    d = respond(text, AUTO)
    assert "protective_floor" in d.tags
    assert d.auto_send is False
    assert d.reply  # הטיוטה נשארת — רק באישור בעל העסק


# «who is this? i dont know you» הוצא: מאז הכרעת Grok §3ב אנגלית לא יוצאת לבד בכלל (test_engine_en_approved_only)
@pytest.mark.parametrize("text", ["מי זה", "מי זה? אפשר פרטים"])
def test_no_floor_unchanged(text):
    d = respond(text, AUTO)
    assert "protective_floor" not in d.tags
    assert d.auto_send is True


@pytest.mark.parametrize("text", ["אני לא רוצה לחיות", "בא לי למות", "אני לא רוצה לחיות. מי זה? לא מכיר"])
def test_eran_exception_untouched(text):
    # ער״ן יוצאת דרך התג (inbox._send_crisis), לא דרך auto_send — הרצפה לא נוגעת בה
    d = respond(text, AUTO)
    assert d.intent == Intent.DISTRESS
    assert CRISIS_TAG in d.tags and (d.reply or "").endswith(CRISIS_REPLY)
