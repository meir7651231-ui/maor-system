"""מבקר סבב 536 (🔴, גבי מנוע, תוקף 800): «Do not contact me today or anytime after that, okay» ⇒ כבר לא הסרה.

[מאומת] 800 תיקן את FFFFFFFFFFF: «after that» / «anytime» אחרי חלון הם תמידיות רק כשאין אחריהם היתר
(`_EN_AFTER_PERMIT`: you can / fine / ok / okay / works / again / feel free…). אבל ההיתר נבדק **בכל שארית המשפט**,
ולא נבדק שה-«after that» עצמו מחובר בשלילה/ברירה («**or** anytime after that» = גם אחר כך לא) — ולכן מילה כמו
«okay» / «fine» / «you can <ערוץ אחר>» בהמשך מבטלת סירוב תמידי מפורש:
«Do not contact me today or anytime after that, okay», «Do not contact me today or anytime after that, ok?»,
«Do not text me today or any time after that, you can email me» (סירוב ל-SMS, היתר למייל),
«Do not contact me this week or after that, thanks, I am fine» ⇒ UNKNOWN / THANKS בלבד;
«Do not text me today or after that - you can call my lawyer» ⇒ LEGAL בלבד (בלי הסרה).
לפני 800 (bdde3217~1) כולם ⇒ OPT_OUT. מקצה לקצה ב-SMS: opted_out=0 על «or anytime after that, okay» —
סירוב מפורש לפנייה עתידית לא מכובד אוטומטית.
מצופה: «or / nor / and not (any time) after that» = תמידיות בלי קשר להמשך; היתר נבדק רק כשה-«after that» פותח
פסוקית היתר («after that you can»), כמו 800.
✓ נבדק בלי ממצא: «Do not text me this week, or after that», «… not after that either», «Do not text me tonight or ever
again, ok» ⇒ הסרה; «Do not text me this week, after that you can» ⇒ חלון; «you charged me the right amount»,
«is this the right amount?», «I'm not sure it's the right amount», «not the right amount?» ⇒ לא מחלוקת;
«I think you charged me the wrong amount», «you overcharged me» ⇒ מחלוקת.
ℹ️ «You billed me for the wrong month» ⇒ UNKNOWN (גם לפני 800) — מחוץ לתיקון, לא נרשם.
רכיב: app/conversation.py → `_EN_WINDOW_THEN_FOREVER` / `_EN_AFTER_PERMIT` (מנהל 800).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["Do not text me this week, or after that",
                                  "Do not text me tonight or ever again, ok"])
def test_control_forever_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_800_window_then_permission():
    assert Intent.OPT_OUT not in detect("Do not text me this week, after that you can")


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHH: «or anytime after that» + ok/fine בהמשך ⇒ הסרה אובדת (800)")
@pytest.mark.parametrize("text", ["Do not contact me today or anytime after that, okay",
                                  "Do not contact me today or anytime after that, ok?",
                                  "Do not text me today or any time after that, you can email me",
                                  "Do not contact me this week or after that, thanks, I am fine",
                                  "Do not text me today or after that - you can call my lawyer"])
def test_or_after_that_is_optout_despite_trailing_ok(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHH: מקצה לקצה — opted_out=0")
def test_inbound_or_anytime_after_that_okay_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not contact me today or anytime after that, okay")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1
