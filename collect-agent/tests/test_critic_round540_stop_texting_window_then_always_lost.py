"""מבקר סבב 540 (🔴, גבי מנוע, תוקף 804): «stop texting me today and always» ⇒ כבר לא הסרה.

[מאומת] 804 הוסיף ל-`_EN_WINDOW_CLAUSE` את «stop <פועל>ing me <חלון>» (⇒ השהיה + כרטיס במקום הסרה). ההחרגה נבלמת
רק כש-`_EN_WINDOW_THEN_FOREVER` (799/800/801) מוצא מילת-תמידיות — והרשימה שלו נבנתה ל-«do not contact me …»:
ever / never / any other day / at all / forever / for good / permanently / in the future. בפועל «stop texting me»
מגיע עם ניסוחי-תמידיות אחרים, ו**כל אלה היו הסרה לפני 804** (4e20935c~1) ועכשיו ⇒ UNKNOWN:
«stop texting me today and always», «… and from now on», «… tonight and beyond», «stop messaging me today and every
day», «… this week and every week after», «… this week and onwards», «… today and henceforth», «… for now and for
always», «… tonight, tomorrow, always», וגם כשמילת-התמידיות בפסוקית נפרדת: «stop texting me today. and forever.»,
«stop texting me today! Forever!», «stop texting me tonight - forever».
מקצה לקצה ב-SMS: «stop texting me today and always» ⇒ opted_out=0 (לפני 804 ⇒ 1) — סירוב תמידי מפורש הופך
להשהיה עם כרטיס, והתזכורות חוזרות אחרי החלון.
מצופה: רשימת התמידיות כוללת always / from now on / beyond / onwards / henceforth / every (day|week) (after)? /
all future …; ומילת-תמידיות בפסוקית הבאה («today. and forever.») עדיין גוברת על החלון.
✓ נבדק בלי ממצא (804): «stop texting me tonight or ever», «… for good», «… now and for the rest of time»,
«Stop texting me today and never again», «stop texting me today, not tomorrow, not ever» ⇒ הסרה;
«don't call me, text me» ⇒ לא callback;
«Don't call me ever again» / «אל תתקשרו אליי יותר» ⇒ הסרה; בעברית «אל תשלחו לי הודעות היום ולא אף פעם», «… לעולם, גם לא
מחר» ⇒ הסרה. ℹ️ «אל תפנו אליי מעכשיו» / «מהיום והלאה» ⇒ UNKNOWN — גם לפני 804; לא נרשם כאן.
רכיב: app/conversation.py → `_EN_WINDOW_CLAUSE` (תוספת 804 «stop <פועל>ing me <חלון>») / `_EN_WINDOW_THEN_FOREVER`.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["stop texting me tonight or ever", "stop texting me for good",
                                  "Stop texting me today and never again"])
def test_control_804_forever_kept(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_804_window_only_not_optout():
    assert Intent.OPT_OUT not in detect("please stop messaging me until Sunday")


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLL: «stop texting me <חלון> and always/every day» ⇒ UNKNOWN (804)")
@pytest.mark.parametrize("text", ["stop texting me today and always", "stop texting me today and from now on",
                                  "stop texting me tonight and beyond", "stop messaging me today and every day",
                                  "stop texting me this week and every week after",
                                  "stop texting me this week and onwards",
                                  "stop texting me today and henceforth", "stop texting me for now and for always",
                                  "stop texting me tonight, tomorrow, always", "stop texting me today. and forever.",
                                  "stop texting me today! Forever!", "stop texting me tonight - forever"])
def test_stop_texting_window_then_always_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLL: מקצה לקצה — opted_out=0 (לפני 804: 1)")
def test_inbound_stop_texting_today_and_always_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me today and always")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1
