"""מבקר סבב 534ב (🟡, גבי מנוע): תקיפת 798 (CCCCCCCCCCC) — «today **or ever**» / «tonight or ever again» ⇒ כבר לא הסרה.

[מאומת] 798: «do not contact me before Sunday» (חלון זמן) ⇒ לא הסרה לצמיתות — נכון. אבל ההחרגה תופסת כל מילת זמן,
גם כשהבקשה **תמידית במפורש**: «Do not contact me tonight or ever again», «Do not text me today or ever», «Do not
contact me today, tomorrow or ever», «Do not text me on Shabbat or any other day» ⇒ `detect` = [UNKNOWN] (לפני 798 —
OPT_OUT דרך 797). מקצה לקצה ב-SMS: opted_out=0, paused_reason='unknown', כרטיס גולמי — הסירוב לא מכובד אוטומטית
(§30א), ומי שכתב «ever again» תלוי בכך שבעל העסק יקרא ויסיר ידנית. «not even before Sunday» / «not this week and not
ever» כן נתפסים — הכלל תלוי בסדר המילים, לא בתוכן.
מצופה: מילת-תמידיות (ever / ever again / any other day / never) גוברת על מילת הזמן ⇒ OPT_OUT; חלון זמן לבדו ⇒ כמו 798.
✓ 798 מחזיק: «do not contact me before Sunday» ⇒ לא הסרה; «Do not contact me ever again», «never contact me again, not
  even on Sunday» ⇒ הסרה; «Payment completed» / «check sent» ⇒ טענת תשלום; «Payment not completed», «payment failed»,
  «was the payment made?», «check bounced» ⇒ לא טענת תשלום. ℹ️ «payment sent back» ⇒ paid_claim (דו-משמעי: «שלחתי
  בחזרה» מול «הוחזר») — צד ההשהיה, בעל העסק בודק — לא נרשם. ℹ️ «אל תפנו אליי היום ואף פעם» ⇒ UNKNOWN גם בעברית
  (חוק סבב 7 לא מכיר «ואף פעם» עם ו׳) — לידיעה.
רכיב: app/conversation.py → PATTERNS[Intent.OPT_OUT] / החרגת חלון-הזמן של 798.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

XF = pytest.mark.xfail(strict=True, reason="534ב: «tonight or ever again» — מילת זמן מבטלת מילת-תמידיות (798)")


@pytest.mark.parametrize("text", ["Do not contact me ever again", "never contact me again, not even on Sunday"])
def test_control_798_permanent(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_798_time_window_only():
    assert Intent.OPT_OUT not in detect("do not contact me before Sunday")


@XF
@pytest.mark.parametrize("text", ["Do not contact me tonight or ever again", "Do not text me today or ever",
                                  "Do not contact me today, tomorrow or ever",
                                  "Do not text me on Shabbat or any other day"])
def test_time_word_with_ever_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@XF
def test_inbound_tonight_or_ever_again_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not contact me tonight or ever again")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1
