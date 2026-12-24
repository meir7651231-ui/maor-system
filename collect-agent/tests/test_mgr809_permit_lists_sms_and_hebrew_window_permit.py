"""מנהל 809 — מבקר 543ב PPPPPPPPPPP 🔴 (רגרסיה מ-808) + מבקר 543 OOOOOOOOOOO 🟡 (תוקף 804ג).

PPPPPPPPPPP: 808 פסל היתר לערוץ אחר לפי המילה הראשונה אחרי «you can» ⇒ «you can email or text me» נמחק כהיתר ⇒ הסרה
לצמיתות של מי שהתיר SMS. עכשיו: היתר לערוץ אחר נפסל רק כששארית המשפט לא מזכירה SMS ולא היתר גורף.
OOOOOOOOOOO: «אל תשלחו לי הודעות היום, מחר אפשר» ⇒ הסרה לצמיתות, כי «אל תשלחו» נתפס בדפוס הבסיסי וענף החלון לא רץ.
עכשיו: חלון חד-פעמי + היתר מפורש בלי שלילה ⇒ לא הסרה ⇒ השהיה + כרטיס time_window.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", [
    "stop texting me today and always, feel free to email or text",
    "stop texting me tonight, beyond that you can email me or sms me",
    "stop texting me tonight, beyond that you may call or message",
    "stop texting me tonight, beyond that you can call me whatever",
    "אל תשלחו לי הודעות היום, מחר מותר",
    "אל תשלחו לי תזכורות השבוע, אני בחול, בשבוע הבא בסדר",
    "אל תשלח לי הודעות עד יום ראשון, אחרי זה אין בעיה",
    "נא לא לשלוח הודעות היום, מחר אפשר",
])
def test_window_with_permit_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", [
    # 808 נשמר: היתר שכולו ערוץ אחר
    "stop texting me today and every day, you can email me",
    "stop texting me today and always, feel free to email",
    "stop texting me tonight, beyond that you can call my lawyer",
    # שלילה של ה-SMS בתוך ההיתר
    "stop texting me today and always, you can email me but not text me",
    # עברית: שלילה / תמידיות / חלון חוזר (⚖️ 798 פתוח) / היתר לערוץ אחר / בלי חלון
    "אל תשלחו לי הודעות היום, מחר גם לא",
    "אל תשלחו לי הודעות היום, אי אפשר ככה",
    "אל תשלחו לי הודעות היום ולתמיד",
    # «אל תשלחו לי הודעות בשבת, אחרי זה אפשר» — עבר לחלון (משפט 21.12 §22, test_engine_recurring_window_798)
    "אל תשלחו לי הודעות עכשיו, אפשר במייל",
    "אל תשלחו לי הודעות היום, בטלפון בסדר",
    "אל תשלחו לי הודעות יותר, אפשר?",
    "אל תשלחו לי הודעות, בסדר?",
    # בקשת הסרה נוספת באותה הודעה גוברת
    "אל תשלחו לי הודעות היום, מחר אפשר. ובעצם תסירו אותי",
    "תסירו אותי. אל תשלחו לי הודעות היום, מחר אפשר",
])
def test_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


def test_inbound_hebrew_window_permit_pauses_with_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אל תשלחו לי הודעות היום, מחר אפשר")
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"]
    assert row["paused_reason"]
