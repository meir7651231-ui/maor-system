"""מנהל 871 (מבקר 656 AAAAAAAAAAAAAAAA 🟠): «לא עובד» בצד של הלקוח נקרא כמחלוקת על החוב.
חוב 1,200 ₪. לפני התיקון «הבנק לא עובד היום», «החשבון שלי בבנק לא עובד», «הכרטיס החדש עוד לא עובד», «הטלפון שלי לא
עובד» ⇒ DISPUTE: כרטיס «🔴 חולק/ת על החוב» + עצירת תזכורות. עכשיו:
* בנק / חשבון בנק / כרטיס חדש ⇒ המסלול של 865–870: how_to_pay + payment_failed + כרטיס 💳, בלי עצירה.
* מכשיר / חיבור עם שייכות מפורשת (שלי / שלנו / אצלי) ⇒ «לא זיהיתי» עם כרטיס 🔧 ניטרלי, בלי מענה ובלי עצירה.
* תקלת אמצעי תשלום לצד הבטחה / בקשת פריסה ⇒ ההבטחה / הבקשה עם הערת 💳 (היה: מחלוקת; סוגר גם את שארית 870 א).
ננעל גם מה שלא השתנה: בלי שייכות, עם פנייה לעסק, או עם טענה נגד החוב ⇒ מחלוקת.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _head(d):
    return d.owner_summary.split(chr(34))[0]


@pytest.mark.parametrize("text", [
    "הבנק לא עובד היום", "הבנק שלי לא עובד", "החשבון שלי בבנק לא עובד", "חשבון הבנק שלי לא עובד",
    "הכרטיס החדש עוד לא עובד", "הכרטיס החדש שלי עדיין לא עובד", "כרטיס האשראי החדש לא עובד", "ביט עוד לא עובד",
])
def test_bank_and_new_card_are_payment_failed(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "payment_failed" in d.tags
    assert d.stop is Stop.NONE
    assert d.auto_send is False
    assert "💳" in d.owner_summary and "חולק/ת על החוב" not in _head(d)


@pytest.mark.parametrize("text", [
    "הטלפון שלי לא עובד", "המחשב שלי לא עובד", "האינטרנט אצלי לא עובד", "האינטרנט שלנו לא עובד כבר שבוע",
    "הטלפון שלי נשבר", "הנייד שלי התקלקל", "הטלפון שלי לא עובד היום", "המייל שלי לא עובד",
])
def test_own_device_is_neutral_card(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN
    assert d.tags == ("customer_side_issue",)
    assert d.stop is Stop.NONE            # התזכורות לא נעצרות
    assert d.reply is None and d.auto_send is False
    assert "🔧" in d.owner_summary and "חולק/ת על החוב" not in _head(d)
    assert any("מחלוקת" in a for a in d.owner_actions)   # לבעל העסק נשארת הדרך לסמן מחלוקת


@pytest.mark.parametrize("text", [
    "הטלפון לא עובד", "המחשב לא עובד", "החשבון שלי לא עובד", "בנק הפועלים לא עובד",
    "הטלפון שלי לא עובד מאז שתיקנתם אותו", "המחשב שלי לא עובד אחרי התיקון שלכם", "הטלפון שקניתי אצלכם לא עובד",
    "המחשב שלי שתיקנתם לא עובד", "הטלפון שלי לא עובד, אני לא משלם על זה", "המחשב שלי לא עובד והשירות היה גרוע",
    "הטלפון שלי לא עובד ואני לא מבין על מה החוב", "הבנק לא עובד, הסכום מוגזם",
    "הבנק שלי לא עובד ואני גם לא מבין על מה החוב", "המוצר לא עובד", "האתר שבניתם לא עובד", "כרטיס המועדון לא עובד",
    "המסופון לא עובד", "זה לא עובד",
])
def test_still_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", [
    "ביט לא עובד, אשלם מחר", "כרטיס מקס לא עובד, אשלם מחר בהעברה", "הכרטיס שלי לא עובד, אשלם מחר",
    "הבנק לא עובד היום, אשלם מחר",
])
def test_means_failure_with_promise_is_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and not d.secondary
    assert d.promise_date is not None
    assert "💳" in d.owner_summary and "חולק/ת על החוב" not in _head(d)
    assert text in d.owner_summary        # הציטוט לבעל העסק הוא ההודעה המלאה, לא השארית


@pytest.mark.parametrize("text", [
    "הוראת הקבע לא עובדת, אפשר לפרוס ל-3 תשלומים?", "ביט לא עובד, אפשר לשלם בתשלומים?",
])
def test_means_failure_with_plan_request_is_plan_request(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST
    assert "💳" in d.owner_summary and "חולק/ת על החוב" not in _head(d)


@pytest.mark.parametrize("text", [
    "ביט לא עובד, אשלם מחר אבל הסכום לא נכון", "ביט לא עובד, אשלם מחר, אני לא משלם על המשלוח",
])
def test_means_failure_promise_and_real_claim_stays_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_own_device_with_promise_unchanged():
    assert _d("הטלפון שלי לא עובד, אשלם מחר").intent is Intent.PROMISE


def test_end_to_end_phone_no_pause(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "הטלפון שלי לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "🔧" in summary and "חולק/ת על החוב" not in summary.split("ההודעה:")[0]
