"""מבקר סבב 543ב (🔴, גבי מנוע, תוקף 808): «stop texting me tonight, beyond that you can email or text me»
⇒ הסרה לצמיתות.

[מאומת] 808 סגר את NNNNNNNNNNN עם `_EN_OTHER_CHANNEL`: היתר לערוץ אחר («you can email me») אינו היתר לחזור ל-SMS.
אבל הבדיקה מסתכלת רק על **המילה הראשונה** אחרי «you can» — כשהלקוח מתיר כמה ערוצים וה-SMS אינו ראשון ברשימה, ההיתר
נמחק כולו: «… beyond that you can email or text me», «… beyond that you can call or text», «Do not text me today, every
day after that you can email me or text me», «… beyond Sunday you can phone or message me»,
«… beyond that you can email, text, whatever» ⇒ [OPT_OUT];
«… beyond that you can call me anytime» ⇒ [OPT_OUT, CALLBACK]. לפני 808 (df19c1a8~1)
כולם ⇒ UNKNOWN (חלון: השהיה + כרטיס). ואילו «… beyond that you can text or email me» (SMS ראשון) ⇒ חלון.
מקצה לקצה ב-SMS: «stop texting me tonight, beyond that you can email or text me» ⇒ opted_out=1 — הסרה לצמיתות בשקט
של מי שכתב במפורש שמותר לשלוח לו SMS אחרי הלילה (סדר המילים קובע את ההסרה).
מצופה: היתר שכולל text / message / sms בכל מקום ברשימה ⇒ חלון; רק היתר **שכולו** ערוץ אחר ⇒ הסרה (כמו 808).
✓ נבדק בלי ממצא (808): «stop texting me today and every day, you can email me» ⇒ הסרה;
«stop texting me tonight, beyond that you can» / «… you can text or email me» ⇒ חלון.
רכיב: app/conversation.py → `_EN_YOU_CAN_805` / `_EN_OTHER_CHANNEL` (808) ב-`_EN_AFTER_PERMIT`.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


def test_control_808_other_channel_only_optout():
    assert Intent.OPT_OUT in detect("stop texting me today and every day, you can email me")


@pytest.mark.parametrize("text", ["stop texting me tonight, beyond that you can",
                                  "stop texting me tonight, beyond that you can text or email me"])
def test_control_808_window(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPP: ערוץ אחר ראשון ואז text ⇒ ההיתר נמחק ⇒ הסרה (808)")
@pytest.mark.parametrize("text", ["stop texting me tonight, beyond that you can email or text me",
                                  "stop texting me tonight, beyond that you can call or text",
                                  "Do not text me today, every day after that you can email me or text me",
                                  "stop texting me this week, beyond Sunday you can phone or message me",
                                  "stop texting me tonight, beyond that you can email, text, whatever",
                                  "stop texting me tonight, beyond that you can call me anytime"])
def test_permit_listing_text_after_other_channel_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPP: מקצה לקצה — opted_out=1")
def test_inbound_email_or_text_me_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "stop texting me tonight, beyond that you can email or text me")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 0
