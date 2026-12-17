"""מנהל 865 (מבקר 649 TTTTTTTTTTTTTTT 🟠): תקלה באפליקציית תשלום («ביט לא עובד לי», «הפייבוקס לא עובד») נקראה כמחלוקת
על החוב — כרטיס «🔴 חולק/ת על החוב» ו«עצרנו את התזכורות» ללקוח שמנסה לשלם ונתקע. עכשיו: how_to_pay + תג payment_failed
+ כרטיס 💳, טיוטה מחכה לאישור (כמו «הקישור לתשלום לא עובד», מנהל 730). טענה אמיתית נגד החוב נשארת מחלוקת.
"""
import pytest

from app.conversation import PAYMENT_FAILED_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "ביט לא עובד לי", "הביט לא עובד", "הפייבוקס לא עובד", "פייבוקס לא נפתח לי", "הביט שלי תקוע",
    "paybox לא עובד", "ביט כרגע לא עובד אצלי", "אפליקציית התשלום לא עובדת", "האפליקציה של הבנק לא עובדת",
    "ביט לא עובד לי, איך עוד אפשר לשלם?",
])
def test_app_failure_is_payment_failed(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert PAYMENT_FAILED_TAG in d.tags
    assert d.auto_send is False                      # קישור לא נשלח לבד למי שכבר נתקע
    assert d.stop is Stop.NONE                       # תקלה טכנית אינה סיבה לעצור גבייה
    assert "💳" in d.owner_summary and "חולק/ת" not in d.owner_summary.split('"')[0]
    assert "עצרנו את התזכורות" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "הביט שלי לא עובד, אני לא משלמת על זה", "ביט לא עובד לי והשירות היה גרוע", "המוצר לא עובד",
    "החוב לא נכון, לא הזמנתי כלום", "המזגן שהתקנתם לא עובד",
])
def test_real_dispute_stays(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["אפשר לשלם בביט?", "אשלם בביט מחר", "אני לא עובד בביט"])
def test_no_failure_no_tag(text):
    d = _d(text)
    assert PAYMENT_FAILED_TAG not in d.tags and d.intent is not Intent.DISPUTE


def test_end_to_end_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "הפייבוקס לא עובד")
    row = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")
    assert "ניסה/תה לשלם" in row["owner_summary"]
