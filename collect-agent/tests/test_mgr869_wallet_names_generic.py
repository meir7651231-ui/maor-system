"""מנהל 869 (מבקר 654 YYYYYYYYYYYYYYY 🟠): תקלת ארנק / אפליקציית תשלום אינה מחלוקת — גם בלי שהשם ברשימה.
לפני התיקון (חוב 1,200 ₪): «פייפאל לא עובד», «סמסונג פיי לא עובד», «פפר לא עובד» ⇒ DISPUTE («🔴 חולק/ת על החוב» +
עצירת תזכורות), כי 865 / 868 תיקנו לפי שמות (ביט, פייבוקס, גוגל פיי, אפל פיי). עכשיו כלל צורני: «<מילה> פיי» /
«<word> pay» + ארנקים בלי «פיי» בשם. מוצר של העסק שלא עובד («המזגן לא עובד») נשאר מחלוקת.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "פייפאל לא עובד", "סמסונג פיי לא עובד", "פפר לא עובד", "הפייפאל שלי לא עובד לי", "שופ פיי לא נפתח",
    "עלי פיי לא עובד", "גוגל וולט לא עובד", "הארנק של גוגל לא עובד", "הארנק האלקטרוני לא עובד",
    "ביט אצלי לא עובד", "samsung pay לא עובד", "paypal לא עובד לי", "אפליקציית פפר קורסת",
    "אפליקציית האשראי לא נפתחת", "פייפאל לא מתחבר", "כספיט לא עובד",
])
def test_wallet_failure_is_payment_failed(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "payment_failed" in d.tags
    assert d.stop is Stop.NONE          # התזכורות לא נעצרות
    assert d.auto_send is False         # קישור שכבר נכשל לא נשלח לבד
    assert "חולק/ת על החוב" not in (d.owner_summary or "").split("\"")[0]
    assert "💳" in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "פייפאל לא עובד, הסכום מוגזם", "סמסונג פיי לא עובד, אני לא משלם על זה", "פפר לא עובד והשירות היה גרוע",
    "פייפאל לא עובד, ואני גם לא מבין על מה החוב",
    # מוצר / שירות של העסק שלא עובד — מחלוקת אמיתית, לא תקלת תשלום
    "המזגן לא עובד", "המוצר לא עובד", "האפליקציה שבניתם לא עובדת", "השירות של פפר לא עובד",
    "גוגל פייר לא עובד", "המזגן של פיי לא עובד",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE
    assert "payment_failed" not in d.tags
    assert d.stop is Stop.PAUSE


def test_debt_unclear_note_on_new_wallet():
    assert "💳 לפי ההודעה גם אמצעי התשלום לא עבד" in _d("פייפאל לא עובד, ואני גם לא מבין על מה החוב").owner_summary


@pytest.mark.parametrize("text,intent", [
    ("שילמתי בפייפאל", Intent.PAID_CLAIM), ("אשלם בסמסונג פיי מחר", Intent.PROMISE),
    ("אפשר לשלם בפייפאל?", Intent.UNKNOWN), ("ביט לא עובד ואני לא מכיר אתכם", Intent.WRONG_PERSON),
])
def test_other_intents_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent
    assert "payment_failed" not in d.tags


def test_end_to_end_samsung_pay_keeps_reminders(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "סמסונג פיי לא עובד")
    row = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")
    head = row["owner_summary"].split("ההודעה:")[0]
    assert "חולק/ת על החוב" not in head and "💳" in row["owner_summary"]
