"""מנהל 868 (מבקר 653 XXXXXXXXXXXXXXX 🟠): (א) «גוגל פיי לא עובד» / «אפל פיי לא עובד לי» נקראו כמחלוקת על החוב —
הבאג של 649 תוקן ב-865 רק לביט / פייבוקס. עכשיו אותו מסלול: how_to_pay + payment_failed + כרטיס 💳, בלי עצירת תזכורות.
(ב) «ביט לא עובד, ואני גם לא מבין על מה החוב» — השאלה על עצם החוב נבלעה בכרטיס 💳 ובקישור התשלום. עכשיו נשאר מחלוקת
(בירור אישי, תזכורות מושהות), עם הערה בכרטיס שגם אמצעי התשלום לא עבד.
"""
import pytest

from app.conversation import PAYMENT_FAILED_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "גוגל פיי לא עובד", "אפל פיי לא עובד לי", "הגוגל פיי שלי לא נפתח", "Google Pay לא עובד לי", "apple pay לא עובד",
    "gpay לא עובד", "האפל פיי תקוע", "הארנק הדיגיטלי לא עובד", "גוגל פיי לא עובד, איך עוד אפשר לשלם?",
])
def test_wallet_failure_is_payment_failed(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert PAYMENT_FAILED_TAG in d.tags
    assert d.auto_send is False
    assert d.stop is Stop.NONE
    assert "💳" in d.owner_summary and "חולק/ת" not in d.owner_summary.split('"')[0]
    assert "עצרנו את התזכורות" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "גוגל פיי לא עובד, אני לא משלם על זה", "אפל פיי לא עובד והשירות היה גרוע", "אפל פיי לא עובד ובכלל החשבונית שגויה",
])
def test_wallet_with_real_dispute_stays(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["אפשר לשלם באפל פיי?", "אשלם בגוגל פיי מחר", "שילמתי באפל פיי", "אני לא עובד בגוגל"])
def test_wallet_mention_without_failure(text):
    d = _d(text)
    assert PAYMENT_FAILED_TAG not in d.tags and d.intent is not Intent.DISPUTE


@pytest.mark.parametrize("text", [
    "ביט לא עובד, ואני גם לא מבין על מה החוב", "הפייבוקס לא עובד ואני לא יודעת מה החוב הזה",
    "גוגל פיי לא עובד ואני לא זוכר על מה החוב",
])
def test_debt_question_not_swallowed(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE
    assert PAYMENT_FAILED_TAG not in d.tags
    assert d.auto_send is False
    assert "חולק/ת על החוב" in d.owner_summary and "גם אמצעי התשלום לא עבד" in d.owner_summary


@pytest.mark.parametrize("text", [
    "גוגל פיי לא עובד, ובכלל לא ברור לי על מה החשבונית", "ביט לא עובד ואני לא מכיר את החוב",
    "אפל פיי לא עובד, וגם לא ברור לי מה זה החיוב",
])
def test_debt_denial_stays_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["ביט לא עובד לי", "הפייבוקס לא עובד", "ביט לא עובד לי, איך עוד אפשר לשלם?"])
def test_plain_app_failure_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and PAYMENT_FAILED_TAG in d.tags
    assert "גם אמצעי התשלום" not in d.owner_summary


@pytest.mark.parametrize("text", ["לא מבין על מה החוב"])
def test_debt_question_alone_unchanged(text):
    # שארית 868: לבדה השאלה עדיין «לא זיהיתי» (בלי מענה אוטומטי) — הכרעת מוצר, לא שונה כאן.
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.auto_send is False


def test_debt_question_bare_is_detail_request_730():
    # מבקר 730 (21.12) מכריע במפורש: «על מה החוב?» לבדה = בקשת פירוט (COPY_REQUEST), לא «לא זיהיתי».
    d = _d("על מה החוב?")
    assert d.intent is Intent.COPY_REQUEST and d.auto_send is False


def test_end_to_end_wallet_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אפל פיי לא עובד לי")
    row = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")
    assert "ניסה/תה לשלם" in row["owner_summary"]
