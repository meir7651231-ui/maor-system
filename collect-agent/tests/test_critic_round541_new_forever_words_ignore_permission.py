"""מבקר סבב 541 (🔴, גבי מנוע, תוקף 805): «stop texting me tonight, beyond that you can» ⇒ הסרה לצמיתות.

[מאומת] 805 סגר את LLLLLLLLLLL והוסיף ל-`_EN_WINDOW_THEN_FOREVER` מילות-תמידיות חדשות: always / from now on /
beyond / onwards / every day|week… / all future … / for the rest of — וגם מילת-תמידיות בפסוקית נפרדת אחרי «.» / «-».
אבל המילים החדשות לא עוברות את בדיקת ההיתר של 800 (`_EN_AFTER_PERMIT`, שחלה רק על after that / anytime), ו«always» /
«beyond» / «every day» משמשות בדיוק לניסוח **היתר** אחרי חלון:
«stop texting me tonight, beyond that I'm fine», «… beyond that you can», «do not contact me this week, beyond Sunday
you can», «Do not text me today, every day after that is fine», «stop texting me this week, every week after is ok»,
«stop texting me today, onwards from tomorrow is fine», «do not contact me today, from now on only after 5pm»,
«do not contact me today - always available tomorrow», «stop texting me this week. Always happy to talk next week»,
«stop texting me tonight. Always ok in the morning» ⇒ [OPT_OUT]. לפני 805 (e8cfc08b~1) כולם ⇒ UNKNOWN (השהיה + כרטיס).
מקצה לקצה ב-SMS: «stop texting me tonight, beyond that you can» ⇒ opted_out=1 — הסרה לצמיתות בשקט של מי שכתב במפורש
שמותר לפנות אליו אחר כך. אותה רגרסיה שסגר 800 ל-«after that» (FFFFFFFFFFF), חוזרת במילים החדשות.
מצופה: היתר אחרי מילת-התמידיות (you can / fine / ok / available / happy to / only after …) ⇒ חלון, כמו ב-800;
«always / every day» שמתארים מתי **כן** אפשר לפנות אינם תמידיות של סירוב.
✓ נבדק בלי ממצא (805): «stop texting me today, I always pay», «… I'm always asleep by 10», «… I work every day until 7»,
«… my salary comes every month on the 10th», «stop texting me today and from now on text my husband», «Do not contact me
until Sunday, from then on it's fine» ⇒ לא הסרה. ℹ️ «stop texting me this week, every day I get 5 reminders» ⇒ הסרה
(תלונה, דו-משמעי) — לא נרשם.
רכיב: app/conversation.py → `_EN_WINDOW_THEN_FOREVER` (תוספת 805) / `_EN_AFTER_PERMIT` (800).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["stop texting me today and always", "stop texting me today. and forever."])
def test_control_805_forever_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["stop texting me today, I always pay",
                                  "Do not contact me until Sunday, from then on it's fine"])
def test_control_805_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMM: מילות-התמידיות של 805 בלי בדיקת היתר ⇒ היתר מפורש ⇒ הסרה")
@pytest.mark.parametrize("text", ["stop texting me tonight, beyond that I'm fine",
                                  "stop texting me tonight, beyond that you can",
                                  "do not contact me this week, beyond Sunday you can",
                                  "Do not text me today, every day after that is fine",
                                  "stop texting me this week, every week after is ok",
                                  "stop texting me today, onwards from tomorrow is fine",
                                  "do not contact me today, from now on only after 5pm",
                                  "do not contact me today - always available tomorrow",
                                  "stop texting me this week. Always happy to talk next week",
                                  "stop texting me tonight. Always ok in the morning"])
def test_window_then_permission_with_new_words_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMM: מקצה לקצה — opted_out=1 על היתר מפורש")
def test_inbound_beyond_that_you_can_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me tonight, beyond that you can")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 0
