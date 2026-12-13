"""מבקר סבב 543 (🟡, גבי מנוע, תוקף 804ג): «אל תשלחו לי הודעות היום, מחר אפשר» ⇒ הסרה לצמיתות.

[מאומת] 804 (ג) הוסיף את `_HE_WINDOW_CLAUSE` — «אל תפנו אליי לפני ראשון» ⇒ השהיה + כרטיס time_window (כמו «do not
contact me before Sunday» של 798). אבל ההשהיה חלה רק כש-`d.stop == Stop.NONE` (`respond`), ו«אל תשלחו לי הודעות»
כבר נתפס בדפוס ההסרה הבסיסי ⇒ החלון לא נבדק בכלל. התוצאה — אותה בקשה זמנית, עם **היתר מפורש** להמשך:
«אל תשלחו לי הודעות היום, מחר אפשר», «אל תשלחו לי הודעות היום, תשלחו מחר», «אל תשלחו לי הודעות לפני ראשון, אחר כך
אפשר», «אל תשלחו לי הודעות עד יום ראשון, אחרי זה בסדר גמור», «אל תשלחו לי הודעות השבוע, בשבוע הבא תשלחו»,
«אל תשלחו לי הודעות היום, אחרי זה אפשר» ⇒ [OPT_OUT]; ואילו «אל תפנו אליי היום, אחרי זה אפשר» / «אל תכתבו לי השבוע,
אחר כך בסדר» ⇒ חלון, וגם באנגלית «do not contact me before Sunday, after that is ok» ⇒ חלון (800).
מקצה לקצה ב-SMS: «אל תשלחו לי הודעות היום, מחר אפשר» ⇒ opted_out=1 — הלקוח מוסר לצמיתות בשקט אף שכתב שמחר מותר.
⚖️ ההכרעה הפתוחה של 798 (804: «אל תשלחו לי הודעות בשבת» נשאר הסרה) נוגעת לחלון **חוזר** (בשבת / בלילה) — כאן חלון
חד-פעמי עם היתר מפורש, שבאנגלית ובפועלי «תפנו/תכתבו» כבר מטופל כהשהיה.
מצופה: «אל תשלחו לי הודעות <חלון חד-פעמי>» + היתר (אפשר / בסדר / תשלחו מחר) ⇒ השהיה + כרטיס, כמו «אל תפנו אליי …».
✓ נבדק בלי ממצא (804): «אל תשלחו לי הודעות היום ותמיד / ולתמיד / ולעולם / - לתמיד / . לתמיד.», «… היום ואף פעם»,
«… היום, לא מחר ולא אף פעם», «… השבוע ומעכשיו בכלל», «נא לא לפנות אליי היום ולעולם», «אל תפנו אליי היום ובכלל» ⇒ הסרה;
«אל תפנו אליי לפני ראשון, אחרי זה אפשר» ⇒ חלון. ℹ️ «אל תפנו אליי היום. בכלל.» / «אל תכתבו לי השבוע וגם בשבועות הבאים» /
«אל תפנו אליי מחר ובכל יום אחר» ⇒ UNKNOWN (תמידיות שלא זוהתה, גם לפני 804) — לא נרשם כאן.
רכיב: app/conversation.py → `respond` (ענף `_HE_WINDOW_CLAUSE`, רק כש-stop=NONE) /
PATTERNS[Intent.OPT_OUT] («אל תשלחו»).
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", ["אל תפנו אליי היום, אחרי זה אפשר", "אל תכתבו לי השבוע, אחר כך בסדר",
                                  "do not contact me before Sunday, after that is ok"])
def test_control_window_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות היום ולתמיד", "אל תשלחו לי הודעות היום ואף פעם"])
def test_control_forever_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOO: «אל תשלחו לי הודעות <חלון>, <היתר>» ⇒ הסרה לצמיתות")
@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות היום, מחר אפשר",
                                  "אל תשלחו לי הודעות היום, תשלחו מחר",
                                  "אל תשלחו לי הודעות לפני ראשון, אחר כך אפשר",
                                  "אל תשלחו לי הודעות עד יום ראשון, אחרי זה בסדר גמור",
                                  "אל תשלחו לי הודעות השבוע, בשבוע הבא תשלחו",
                                  "אל תשלחו לי הודעות היום, אחרי זה אפשר"])
def test_hebrew_send_messages_window_with_permission_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOO: מקצה לקצה — opted_out=1 על «מחר אפשר»")
def test_inbound_tomorrow_ok_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אל תשלחו לי הודעות היום, מחר אפשר")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == 0
