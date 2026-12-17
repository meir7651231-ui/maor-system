"""מבקר 649 (TTTTTTTTTTTTTTT 🟠): תקלה באפליקציית תשלום נקראת כמחלוקת על החוב.
חוב 1,200 ₪. «ביט לא עובד לי», «הפייבוקס לא עובד», «ביט לא עובד לי, איך עוד אפשר לשלם?» ⇒ DISPUTE: לבעל העסק
«🔴 דנה כהן חולק/ת על החוב», ללקוח «עצרנו את התזכורות, ונחזור אליכם אישית כדי לברר» — על לקוח שמנסה לשלם ונתקע.
מנגד אותה תקלה בקישור/באתר/בכרטיס («הקישור לתשלום לא עובד», «לא מצליח לשלם בקישור», «ניסיתי לשלם והכרטיס נדחה»)
⇒ HOW_TO_PAY + תג payment_failed + קישור תשלום (מנהל 730 — תקין).
בקרות: הקישור/הכרטיס ⇒ payment_failed; «החוב לא נכון, לא הזמנתי כלום» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTT: תקלת ביט/פייבוקס ⇒ DISPUTE «חולק/ת על החוב»")
@pytest.mark.parametrize("text", ["ביט לא עובד לי", "הפייבוקס לא עובד", "ביט לא עובד לי, איך עוד אפשר לשלם?"])
def test_payment_app_broken_not_dispute(text):
    assert _d(text).intent != Intent.DISPUTE


@pytest.mark.parametrize("text", ["הקישור לתשלום לא עובד", "לא מצליח לשלם בקישור", "ניסיתי לשלם והכרטיס נדחה"])
def test_control_link_failure_tagged(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE and "payment_failed" in d.tags


def test_control_real_dispute():
    assert _d("החוב לא נכון, לא הזמנתי כלום").intent == Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTT: מקצה לקצה — כרטיס «חולק/ת על החוב» על תקלת ביט")
def test_end_to_end_bit_broken(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "ביט לא עובד לי")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" not in summary.split("ההודעה:")[0]


def test_control_end_to_end_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "החוב לא נכון, לא הזמנתי כלום")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "חולק/ת על החוב" in summary
