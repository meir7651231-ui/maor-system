"""מנהל 840 (מבקר 626 · WWWWWWWWWWWWWW 🟠, פרטיות): מספר ממוחזר בניסוח עצמאי — משך / מועד קבלת המספר בלי
«לא המספר של…» — הוא מספר שגוי: עצירה לצמיתות, כדי שתזכורות על חוב של מישהי אחרת לא ימשיכו לאדם זר.
ננעל גם הצד השני: דיבור על מספר חשבונית, על החוב, או על הרישום אצל העסק אינו מספר שגוי (הסרה לצמיתות של לקוח אמיתי).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


RECYCLED = [
    "קיבלתי את המספר הזה לפני חודש", "קיבלתי את המספר לפני חודש", "קיבלתי את המספר הזה לפני כמה חודשים",
    "קיבלתי את המספר הזה רק לפני שבועיים", "קיבלתי את המספר הזה לפני 3 שבועות", "קניתי את המספר הזה השנה",
    "קנו לי את הטלפון הזה השנה", "המספר הזה שלי כבר שנתיים", "המספר שלי כבר שנה", "המספר הזה אצלי רק חודשיים",
    "יש לי את המספר הזה רק חצי שנה", "יש לי את המספר כבר 5 שנים",
    "I've had this number for 2 years", "I have had this number since 2019", "ive had this number since last year",
    "I've only had this number for a few months", "I had this phone number for about a year",
    "this number is new to me", "This number is brand new to me", "this is a new number for me",
]

NOT_RECYCLED = [
    "המספר שלי כבר שנה אצלכם במערכת", "המספר שלי כבר שנה רשום אצלכם, תשלחו קישור",
    "המספר שלי כבר שנה לא השתנה, מה אתם רוצים", "המספר שלי מסתיים ב-55", "המספר שלי כבר לא בשימוש",
    "קיבלתי את מספר החשבונית לפני חודש", "קיבלתי את החשבונית לפני חודש", "קיבלתי את ההודעה לפני חודש",
    "יש לי את המספר של החשבונית כבר שבוע", "יש לי חוב כבר שנה", "שילמתי לפני חודש",
    "I had this number for the invoice", "I've had this invoice for 2 months", "I've had this debt for 2 years",
    "I've had this number for you to call", "my new number is 0501234567", "this is new to me",
]


@pytest.mark.parametrize("text", RECYCLED)
def test_number_tenure_is_wrong_person(text):
    d = _d(text)
    assert d.intent == Intent.WRONG_PERSON and d.stop == Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", NOT_RECYCLED)
def test_other_numbers_and_registration_are_not_wrong_person(text):
    d = _d(text)
    assert d.intent != Intent.WRONG_PERSON and d.stop != Stop.PERMANENT, (d.intent, d.stop)


def test_end_to_end_recycled_number_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "המספר הזה שלי כבר שנתיים")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1


def test_end_to_end_invoice_number_keeps_customer(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "קיבלתי את מספר החשבונית לפני חודש")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 0
