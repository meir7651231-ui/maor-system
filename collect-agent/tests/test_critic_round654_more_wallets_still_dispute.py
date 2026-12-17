"""מבקר 654 (YYYYYYYYYYYYYYY 🟠, תקיפת מנהל 868 / payment_failed לגוגל-אפל פיי): רשימת שמות סגורה.
חוב 1,200 ₪. «פייפאל לא עובד», «סמסונג פיי לא עובד», «פפר לא עובד» ⇒ DISPUTE: כרטיס «🔴 חולק/ת על החוב» + עצירת
תזכורות — אותו באג של 649/653, שתוקן פעמיים בהוספת שמות (ביט/פייבוקס, ואז גוגל/אפל פיי). «הארנק הדיגיטלי לא
עובד» / «האשראי לא עובר» / «אפליקציית הבנק לא עובדת» כבר ⇒ payment_failed — כלומר המנוע מכיר את המשמעות, רק לא את השם.
בקרות: «גוגל פיי לא עובד» ⇒ payment_failed (868); «גוגל פיי לא עובד, הסכום מוגזם» ⇒ DISPUTE (מחלוקת אמיתית).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYY: פייפאל/סמסונג פיי/פפר ⇒ DISPUTE")
@pytest.mark.parametrize("text", ["פייפאל לא עובד", "סמסונג פיי לא עובד", "פפר לא עובד"])
def test_other_wallet_not_dispute(text):
    assert _d(text).intent != Intent.DISPUTE


@pytest.mark.parametrize("text", ["גוגל פיי לא עובד", "הארנק הדיגיטלי לא עובד", "האשראי לא עובר"])
def test_control_payment_failed(text):
    assert "payment_failed" in _d(text).tags


def test_control_real_dispute():
    assert _d("גוגל פיי לא עובד, הסכום מוגזם").intent == Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYY: מקצה לקצה — «חולק/ת על החוב» על תקלת פייפאל")
def test_end_to_end_paypal(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "פייפאל לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_google_pay(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "גוגל פיי לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]
