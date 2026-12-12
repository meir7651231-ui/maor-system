"""מבקר סבב 542 (🔴, גבי מנוע, תוקף 806): «stop texting me today and every day, you can email me» ⇒ כבר לא הסרה.

[מאומת] 806 סגר את MMMMMMMMMMM: מילות-התמידיות של 805 (always / every day / from now on / onwards …) עוברות עכשיו
את בדיקת ההיתר (`_EN_AFTER_PERMIT`) — אבל ההיתר נבדק בכל שארית המשפט, גם כשהמילה מחוברת ב-«and» (= גם בכל יום) וגם
כשההיתר הוא **לערוץ אחר** («you can email me», «feel free to email», «you can call my lawyer», «you can send a
letter», «email works»). זה בדיוק HHHHHHHHHHH (801) במילים החדשות — שם ה-«or/nor/not after that» הוחרג, כאן לא:
«stop texting me today and every day, you can email me», «… and from now on, you can email me instead», «Do not text
me today and every day after, you can send a letter», «… and every day, feel free to email», «stop texting me this week
and onwards, email works» ⇒ UNKNOWN; «stop texting me today and always - you can call my lawyer», «… and always, my
lawyer will be in touch, you can write to him» ⇒ LEGAL בלבד. לפני 806 (e155bdf7~1) כולם ⇒ OPT_OUT.
מקצה לקצה ב-SMS: «stop texting me today and every day, you can email me» ⇒ opted_out=0 — סירוב תמידי ל-SMS לא מכובד
אוטומטית, והתזכורות ב-SMS ממשיכות אחרי ההשהיה.
מצופה: «and always / and every day / and from now on» = תמידיות; היתר לערוץ אחר (email / letter / lawyer) לא מבטל
סירוב ל-SMS; היתר נבדק רק כשהוא מתייחס לאותה פנייה («beyond that you can [text me]»).
✓ נבדק בלי ממצא (806): «stop texting me today and always, ok?», «… and forever, thanks», «… today, always. Fine.»,
«beyond that you can't», «Do not text me today and every day after, ok», «… today and forever, you can email me»,
«… today or ever, you can email me» ⇒ הסרה; «always available» ⇒ לא; עברית (806) «אל תטרידו אותי» ⇒ הסרה;
«אל תטרידו אותי היום» ⇒ חלון; «אל תציקו לי, אני אשלם מחר» ⇒ הבטחה;
«אל תטרידו את אמא שלי» / «אל תטריד את עצמך, שילמתי» ⇒ לא הסרה.
רכיב: app/conversation.py → `_EN_WINDOW_THEN_FOREVER` (806) / `_EN_AFTER_PERMIT`.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["stop texting me today and forever, you can email me",
                                  "stop texting me today and always, ok?", "אל תטרידו אותי"])
def test_control_806_optout(text):
    assert Intent.OPT_OUT in detect(text)


def test_control_806_permission_window():
    assert Intent.OPT_OUT not in detect("stop texting me tonight, beyond that you can")


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNN: «and every day/always» + היתר לערוץ אחר ⇒ ההסרה אובדת (806)")
@pytest.mark.parametrize("text", ["stop texting me today and every day, you can email me",
                                  "stop texting me today and from now on, you can email me instead",
                                  "Do not text me today and every day after, you can send a letter",
                                  "stop texting me today and every day, feel free to email",
                                  "stop texting me this week and onwards, email works",
                                  "stop texting me today and always - you can call my lawyer",
                                  "stop texting me today and always, my lawyer will be in touch, you can write to him"])
def test_and_always_with_other_channel_permit_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNN: מקצה לקצה — opted_out=0 (לפני 806: 1)")
def test_inbound_and_every_day_email_me_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me today and every day, you can email me")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1
