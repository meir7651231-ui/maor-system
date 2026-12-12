"""מבקר סבב 533ב (🟡, גבי מנוע): תקיפת 797 (AAAAAAAAAAA) — בקשה **זמנית** במילים מלאות ⇒ הסרה לצמיתות.

[מאומת] 797 הרחיב את חוק ההסרה ל«do not / never + פועל פנייה + me». לפני 797 «do not contact me before Sunday» היה
UNKNOWN (בעל העסק רואה ומחליט); אחרי 797 ⇒ OPT_OUT — הסרה **לצמיתות** (opted_out + חסימת הכתובת), על בקשה שאומרת
במפורש «רק לא עכשיו»:
  «do not contact me before Sunday», «Do not contact me until next week», «Never text me on Shabbat».
החוק העברי המקביל (סבב 7) נבנה בדיוק על ההבחנה הזו — «אל תפנו… יותר/שוב/אף פעם/בכלל/בשום/לעולם» בלבד, «רק עם
מילת-תמידיות (לא "לפני ראשון"/"בשבת")» — ו«אל תפנו אליי לפני ראשון» נשאר UNKNOWN גם היום. אותה בקשה באנגלית ⇒
הלקוח מוסר ולא יקבל עוד שום תזכורת, גם לא ביום ראשון שביקש.
מצופה: «do not / never … me» עם הגבלת זמן מפורשת (before/until/till/on <day>/this week/today/tonight) ⇒ לא OPT_OUT
(כמו העברית: UNKNOWN / בקשת תזמון לבעל העסק); בלי הגבלה («Do not contact me», «Never contact me again») ⇒ OPT_OUT.
✓ 797 מחזיק: «Do not contact me / text me / email me», «Never contact me again», «Do not send me messages»,
  «I do not want to be contacted» ⇒ OPT_OUT; «do not call me, text me instead» ⇒ callback. ℹ️ «Do not stop» / «I do not
  want you to stop» ⇒ OPT_OUT — קיים גם לפני 797 (החוק הישן של stop), ו-797 עצמו רשם את המשפחה הזו כ-ℹ️ — לא נרשם.
רכיב: app/conversation.py → PATTERNS[Intent.OPT_OUT] (החוק החדש של 797, «do not / never + contact verb + me»).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

XF = pytest.mark.xfail(strict=True, reason="533ב: «do not contact me before Sunday» ⇒ הסרה לצמיתות (797)")


@pytest.mark.parametrize("text", ["Do not contact me", "Never contact me again", "Do not send me messages"])
def test_control_797_permanent_requests_opt_out(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_hebrew_time_window_is_not_optout():
    assert Intent.OPT_OUT not in detect("אל תפנו אליי לפני ראשון")


@XF
@pytest.mark.parametrize("text", ["do not contact me before Sunday", "Do not contact me until next week",
                                  "Never text me on Shabbat"])
def test_time_window_request_is_not_permanent_optout(text):
    assert Intent.OPT_OUT not in detect(text)
