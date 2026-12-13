"""מבקר סבב 544 (🔴, גבי מנוע, תוקף 809): היתר שמופנה לאדם אחר / «במקום SMS» מבטל הסרה — רגרסיה מ-809.

[מאומת] 809 הוסיף שני מעקפים:
(1) עברית — `_HE_WINDOW_ONCE_PERMIT`: «אל תשלחו לי הודעות <חלון חד-פעמי>» + מילת היתר כלשהי בהמשך המשפט
(אפשר / בסדר / תשלחו / תפנו / תכתבו) ⇒ ההסרה נמחקת. אבל מילת ההיתר נבדקת בלי יעד: «… כרגע, תכתבו לבעלי»,
«… היום, תפנו לבעלי», «… עכשיו, תשלחו לבן שלי», «… היום, אפשר לשלוח לאשתי» (= אליי לא, לאדם אחר כן), וגם
«… כרגע, בסדר?» (תג-שאלה, לא היתר) ⇒ לא הסרה. לפני 809 — כולם הסרה.
(2) אנגלית — `_EN_SMS_TOO_809`: היתר לערוץ אחר נפסל רק אם **שארית המשפט** לא מזכירה text/message/anything/both
⇒ «stop texting me tonight, beyond that you can email me instead of texting» / «… rather than text» /
«… email me the invoice and anything else» ⇒ חלון (לא הסרה); לפני 809 — הסרה. «instead of texting» הוא בדיוק
היפוך ההיתר.
מקצה לקצה ב-SMS: «אל תשלחו לי הודעות כרגע, תכתבו לבעלי» ⇒ opted_out=0 (לפני 809: 1) — הלקוחה ביקשה לא לקבל
הודעות, והתזכורות ממשיכות אליה.
מצופה: היתר שמופנה לנמען אחר (ל<אדם>) או שאלה («בסדר?») אינו היתר; «instead of / rather than <text>» ⇒ שלילה.
✓ נבדק בלי ממצא (809): «אל תשלחו לי הודעות» / «… היום» (בלי היתר) ⇒ הסרה; «… עכשיו, אפשר להוריד אותי מהרשימה?»
⇒ הסרה; «stop texting me tonight, beyond that you can email me» ⇒ הסרה; «… you can email me, no texts» ⇒ הסרה.
רכיב: app/conversation.py → `_HE_WINDOW_ONCE_PERMIT` / `_detect` (מנהל 809) ; `_EN_SMS_TOO_809` / `_EN_YOU_CAN_805`.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות היום, מחר אפשר",
                                  "stop texting me tonight, beyond that you can email or text me"])
def test_control_809_window_kept(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות היום",
                                  "אל תשלחו לי הודעות עכשיו, אפשר להוריד אותי מהרשימה?",
                                  "stop texting me tonight, beyond that you can email me"])
def test_control_optout_kept(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRR: permit to another person / tag question cancels opt-out (809)")
@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות כרגע, תכתבו לבעלי",
                                  "אל תשלחו לי הודעות היום, תפנו לבעלי",
                                  "אל תשלחו לי הודעות עכשיו, תשלחו לבן שלי",
                                  "אל תשלחו לי הודעות היום, אפשר לשלוח לאשתי",
                                  "אל תשלחו לי הודעות כרגע, בסדר?"])
def test_hebrew_redirect_permit_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRR: «instead of texting» counted as SMS permit (809)")
@pytest.mark.parametrize("text", ["stop texting me tonight, beyond that you can email me instead of texting",
                                  "stop texting me tonight, beyond that you can email me rather than text",
                                  "stop texting me tonight, beyond that you can email me the invoice and anything"])
def test_english_instead_of_text_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRR: E2E opted_out=0 (809)")
def test_inbound_write_to_husband_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אל תשלחו לי הודעות כרגע, תכתבו לבעלי")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 1
