"""מנהל 964 · מבקר 784 (YYYYYYYYYYYYYYYYYYYY 🟠): «it's settled then, I'll pay Friday» ⇒ היה PAID_CLAIM בלי תאריך.

הכללים של 962 («it's settled», «the balance is cleared», «החוב סגור», «הסדרתי את זה») הפכו כל הודעה כזו לטענת
תשלום — גם כש-«settled» פירושו «סיכמנו» ואחריו הבטחה לשלם. בעל העסק קיבל כרטיס «טוען/ת ששילם/ה 1,200 ₪»,
בדק בבנק לשווא, וההבטחה (עם התאריך) אבדה. עכשיו: פועל תשלום בעתיד באותה הודעה ⇒ הכללים של 962 לא חלים.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PROMISES = [
    ("it's settled then, I'll pay Friday", "2026-11-13"),
    ("it’s settled then, I’ll pay Friday", "2026-11-13"),
    ("it's settled, I'll pay next week", "2026-11-19"),
    ("ok it's settled, I'll transfer tomorrow", "2026-11-09"),
    ("it's settled, gonna pay friday", "2026-11-13"),
    ("it's settled, I promise to pay Friday", "2026-11-13"),
    ("it's settled, I'll send the money tomorrow", "2026-11-09"),
    ("the balance is cleared, I'm going to pay the rest tomorrow", "2026-11-09"),
    ("החוב הוסדר, אשלם ביום שישי", "2026-11-13"),
    ("החוב סגור, אעביר מחר", "2026-11-09"),
    ("הסדרתי את זה, אשלם את השאר מחר", "2026-11-09"),
]


@pytest.mark.parametrize(("text", "date"), PROMISES)
def test_settled_then_future_payment_is_a_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


STILL_PAID = [
    "it's settled", "it's settled, thanks", "the balance is cleared", "I cleared the balance",
    "we cleared it, I'll send the receipt tomorrow", "we cleared it, I'll send you the confirmation",
    "I cleared the balance, I'll pay the next invoice on time", "it's settled, I'll pay on time from now on",
    "החוב סגור", "החוב נסגר אתמול", "הסדרתי את החוב", "הסדרתי את זה", "החוב סגור, אשלם בזמן בפעם הבאה",
]


@pytest.mark.parametrize("text", STILL_PAID)
def test_962_paid_claims_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (text, d.intent)


@pytest.mark.parametrize("text", ["החוב לא סגור", "the balance isn't cleared yet", "עדיין לא הסדרתי", "is it settled?"])
def test_negation_and_question_still_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM
