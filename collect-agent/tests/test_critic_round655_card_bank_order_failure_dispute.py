"""מבקר 655 (ZZZZZZZZZZZZZZZ 🟠, תקיפת מנהל 869 / כלל צורני «<מילה> פיי» + ארנקים): אמצעים שאינם «…פיי».
חוב 1,200 ₪. «כרטיס מקס לא עובד», «הכרטיס של מקס לא עובד», «דיינרס לא עובד», «הוראת הקבע לא עובדת», «ההעברה הבנקאית
לא עובדת», «המסופון לא עובד» ⇒ DISPUTE: כרטיס «🔴 חולק/ת על החוב» + עצירת תזכורות — על לקוח שמנסה לשלם. מנגד
«כרטיס האשראי לא עובד» / «ישראכרט לא עובר» / «פייפאל לא עובד» ⇒ payment_failed (תקין). שלוש סבבים (649→653→654)
של הרחבה פר-שם; הבאג עצמו — «<אמצעי תשלום> לא עובד» ⇒ מחלוקת — נשאר.
בקרות: «כרטיס האשראי לא עובד» ⇒ payment_failed; «המוצר לא עובד» / «האתר שבניתם לא עובד» ⇒ DISPUTE (מוצר העסק, 869).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZ: תקלת כרטיס/הו״ק/העברה ⇒ DISPUTE")
@pytest.mark.parametrize("text", ["כרטיס מקס לא עובד", "הכרטיס של מקס לא עובד", "דיינרס לא עובד",
                                  "הוראת הקבע לא עובדת", "ההעברה הבנקאית לא עובדת"])
def test_payment_means_failure_not_dispute(text):
    assert _d(text).intent != Intent.DISPUTE


@pytest.mark.parametrize("text", ["כרטיס האשראי לא עובד", "ישראכרט לא עובר", "פייפאל לא עובד"])
def test_control_payment_failed(text):
    assert "payment_failed" in _d(text).tags


@pytest.mark.parametrize("text", ["המוצר לא עובד", "האתר שבניתם לא עובד"])
def test_control_product_dispute(text):
    assert _d(text).intent == Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZ: מקצה לקצה — «חולק/ת על החוב» על «ההעברה הבנקאית לא עובדת»")
def test_end_to_end_bank_transfer(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "ההעברה הבנקאית לא עובדת")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_credit_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "כרטיס האשראי לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]
