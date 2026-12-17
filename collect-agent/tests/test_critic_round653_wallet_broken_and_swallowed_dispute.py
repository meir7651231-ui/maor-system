"""מבקר 653 (XXXXXXXXXXXXXXX 🟠, תקיפת מנהל 865 / payment_failed לביט-פייבוקס): ארנקים אחרים ומחלוקת שנבלעת.
חוב 1,200 ₪. (א) «גוגל פיי לא עובד», «אפל פיי לא עובד לי» ⇒ עדיין DISPUTE — כרטיס «🔴 חולק/ת על החוב» + «עצרנו את
התזכורות», בדיוק הבאג של 649 שתוקן רק לביט/פייבוקס. (ב) הכיוון ההפוך: «ביט לא עובד, ואני גם לא מבין על מה החוב» ⇒
HOW_TO_PAY + payment_failed בלבד — כרטיס «💳 ניסה/תה לשלם» וקישור תשלום, והטענה «לא מבין על מה החוב» נבלעת (מנגד
«ביט לא עובד ובכלל החשבונית שגויה» / «…וגם אני לא חייב לכם» ⇒ DISPUTE, תקין).
בקרות: «ביט לא עובד לי» ⇒ payment_failed (865); «החוב לא נכון, לא הזמנתי כלום» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXX: תקלת גוגל/אפל פיי ⇒ DISPUTE")
@pytest.mark.parametrize("text", ["גוגל פיי לא עובד", "אפל פיי לא עובד לי"])
def test_wallet_broken_not_dispute(text):
    assert _d(text).intent != Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXX: «לא מבין על מה החוב» נבלע ב-payment_failed")
def test_dispute_not_swallowed():
    d = _d("ביט לא עובד, ואני גם לא מבין על מה החוב")
    assert d.intent == Intent.DISPUTE or Intent.DISPUTE in d.secondary, (d.intent, d.secondary, d.tags)


def test_control_bit_payment_failed():
    assert "payment_failed" in _d("ביט לא עובד לי").tags


@pytest.mark.parametrize("text", ["החוב לא נכון, לא הזמנתי כלום", "ביט לא עובד ובכלל החשבונית שגויה"])
def test_control_real_dispute(text):
    assert _d(text).intent == Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXX: מקצה לקצה — «חולק/ת על החוב» על תקלת גוגל פיי")
def test_end_to_end_google_pay(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "גוגל פיי לא עובד")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_bit(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "ביט לא עובד לי")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]
