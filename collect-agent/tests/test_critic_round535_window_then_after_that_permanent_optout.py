"""מבקר סבב 535 (🔴, גבי מנוע, תוקף 799): «Do not text me this week, after that you can» ⇒ הסרה לצמיתות.

[מאומת] 799 תיקן את EEEEEEEEEEE (מילת-תמידיות אחרי חלון זמן ⇒ הסרה), אבל רשימת מילות-התמידיות
ב-`_EN_WINDOW_THEN_FOREVER` כוללת `(?:any (day|time) )?after (that|it|this)` ו-`any\\s*time`.
«after that» אחרי חלון זמן הוא בדרך כלל **היתר** לפנות שוב, לא תמידיות:
«Do not text me this week, after that you can», «Do not contact me today, after that it's fine»,
«Do not text me before Sunday, after that is ok», «… and after that you can text me again»,
«Do not text me tonight, any time after that works», «Do not contact me this week, anytime is fine after»
⇒ `detect` = [OPT_OUT]. לפני 799 (1e17d001~1) כולם ⇒ UNKNOWN (השהיה + כרטיס, כמו 798).
מקצה לקצה ב-SMS: opted_out=1 — הלקוח מוסר לצמיתות מהפנייה בזמן שכתב במפורש שמותר לפנות אליו אחרי השבוע.
זו רגרסיה חמורה יותר מ-EEEEEEEEEEE: הסרה בטעות שקטה (אין כרטיס, אין עין אנושית) ומבטלת גבייה לגיטימית.
מצופה: «after that» / «anytime» אחרי חלון ⇒ תמידיות רק כשהיא שלילית («or after that», «not after that either»);
עם «you can / is fine / is ok / works / text me again» ⇒ חלון (כמו 798).
✓ נבדק בלי ממצא: «Do not contact me tonight or ever again», «Please do not contact me today or in the future»,
«Do not message me tonight, or at all» ⇒ הסרה; «Do not call me today, any time after that is fine» ⇒ callback.
רכיב: app/conversation.py → `_EN_WINDOW_THEN_FOREVER` (מנהל 799) / החרגת חלון-הזמן ב-`_detect`.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["Do not contact me tonight or ever again",
                                  "Please do not contact me today or in the future"])
def test_control_799_forever_after_window(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_798_window_only():
    assert Intent.OPT_OUT not in detect("do not contact me before Sunday")


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFF: «after that you can» אחרי חלון ⇒ הסרה לצמיתות (799)")
@pytest.mark.parametrize("text", ["Do not text me this week, after that you can",
                                  "Do not contact me today, after that it's fine",
                                  "Do not text me before Sunday, after that is ok",
                                  "Do not message me this week and after that you can text me again",
                                  "Do not text me tonight, any time after that works",
                                  "Do not contact me this week, anytime is fine after"])
def test_window_then_permission_is_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFF: מקצה לקצה — opted_out=1 על היתר מפורש")
def test_inbound_after_that_you_can_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not text me this week, after that you can")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 0
