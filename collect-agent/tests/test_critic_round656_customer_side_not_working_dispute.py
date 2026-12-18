"""מבקר 656 (AAAAAAAAAAAAAAAA 🟠, תקיפת מנהל 870): «לא עובד» בצד של הלקוח עדיין מחלוקת.
חוב 1,200 ₪. «הבנק לא עובד היום», «החשבון שלי בבנק לא עובד», «הכרטיס החדש עוד לא עובד», «הטלפון שלי לא עובד» ⇒
DISPUTE: כרטיס «🔴 חולק/ת על החוב» + עצירת תזכורות — על תקלה אצל הלקוח, לא טענה נגד החוב. ארבעה סבבים
(649→653→654→655) הוסיפו שמות אמצעי תשלום; השורש — «לא עובד» ⇒ מחלוקת — נשאר לכל מה שאינו אמצעי תשלום בשמו.
מנגד «המחשב לא עובד, אשלם מחר» ⇒ PROMISE (תקין).
בקרות: «כרטיס מקס לא עובד» ⇒ payment_failed (870); «המוצר לא עובד» / «האתר שבניתם לא עובד» ⇒ DISPUTE (מוצר העסק).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAA: תקלה בצד הלקוח ⇒ DISPUTE")
@pytest.mark.parametrize("text", ["הבנק לא עובד היום", "החשבון שלי בבנק לא עובד", "הכרטיס החדש עוד לא עובד",
                                  "הטלפון שלי לא עובד"])
def test_customer_side_failure_not_dispute(text):
    assert _d(text).intent != Intent.DISPUTE


def test_control_card_brand():
    assert "payment_failed" in _d("כרטיס מקס לא עובד").tags


@pytest.mark.parametrize("text", ["המוצר לא עובד", "האתר שבניתם לא עובד"])
def test_control_product_dispute(text):
    assert _d(text).intent == Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAA: מקצה לקצה — «חולק/ת על החוב» על «הטלפון שלי לא עובד»")
def test_end_to_end_phone(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "הטלפון שלי לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_product(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "המוצר לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" in summary
