"""מנהל 965 · שארית 964 (ה)+(ג): עתיד בלי פועל תשלום בגוף ראשון אחרי «it's settled» / «החוב סגור».

964 החזיר למסלול ההבטחה רק הודעות עם «I'll pay / אשלם». «it's settled, you'll have it Friday», «החוב סגור, תקבלו
ביום שישי», «החוב הוסדר, הכסף יגיע מחר» נשארו «טוען/ת ששילם/ה 1,200 ₪» — בעל העסק בודק בבנק לשווא וההבטחה (עם
התאריך) אובדת; «it's settled, we'll bit you sunday» היה «הודעה שלא זיהיתי». עכשיו: הבטחה עם תאריך, גם בלי הפתיח.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PROMISES = [
    ("it's settled, you'll have it Friday", "2026-11-13"),
    ("it’s settled, you’ll have it Friday", "2026-11-13"),
    ("it's settled then, you will have it by Friday", "2026-11-13"),
    ("it's settled, you'll get the money tomorrow", "2026-11-09"),
    ("the balance is cleared, you'll receive it tomorrow", "2026-11-09"),
    ("it's settled, it'll be in your account Friday", "2026-11-13"),
    ("the debt is settled, the money will be in your account tomorrow", "2026-11-09"),
    ("it's settled, you'll have it next week", "2026-11-19"),
    ("it's settled, we'll bit you sunday", "2026-11-15"),
    ("it's settled, I'll bit you tomorrow", "2026-11-09"),
    ("it's settled, we'll paybox you tomorrow", "2026-11-09"),
    ("החוב סגור, תקבלו ביום שישי", "2026-11-13"),
    ("החוב סגור, תקבל את הכסף מחר", "2026-11-09"),
    ("הסדרתי את זה, תקבלו את זה ביום שישי", "2026-11-13"),
    ("החוב הוסדר, הכסף יגיע מחר", "2026-11-09"),
    ("החוב סגור, הכסף ייכנס ביום ראשון", "2026-11-15"),
    ("החוב סגור, ההעברה תגיע מחר", "2026-11-09"),
    # בלי הפתיח — היו «הודעה שלא זיהיתי»
    ("you'll have it Friday", "2026-11-13"),
    ("you'll have the money Friday", "2026-11-13"),
    ("you'll get it tomorrow", "2026-11-09"),
    ("we'll bit you sunday", "2026-11-15"),
    ("we'll paybox you tomorrow", "2026-11-09"),
    ("תקבלו ביום שישי", "2026-11-13"),
    ("תקבלי את התשלום ביום ראשון", "2026-11-15"),
]


@pytest.mark.parametrize(("text", "date"), PROMISES)
def test_future_delivery_is_a_promise_with_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


STILL_PAID = [
    "it's settled", "it's settled, thanks", "the balance is cleared", "החוב סגור", "הסדרתי את החוב",
    # קבלה / אסמכתא / «תראו בחשבון» אינם כסף שעוד יגיע
    "it's settled, you'll have the receipt Friday", "it's settled, you'll see it in your account",
    "it's settled, you'll have no more trouble from me",
    "החוב סגור, תקבלו קבלה מחר", "החוב סגור, תקבלו מחר את האסמכתא",
]


@pytest.mark.parametrize("text", STILL_PAID)
def test_paid_claims_unchanged(text):
    assert _d(text).intent is Intent.PAID_CLAIM, text


NOT_A_PROMISE = [
    "you'll never get it", "you won't get it tomorrow", "you'll get it when hell freezes over",
    "you'll have it in writing tomorrow", "לא תקבלו מחר", "לא תקבלו שקל",
    "תקבלו מכתב מעורך דין מחר", "תקבלו מחר מכתב מעורך דין", "it's settled, you'll hear from my lawyer Friday",
]


@pytest.mark.parametrize("text", NOT_A_PROMISE)
def test_refusal_threat_or_document_is_not_a_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE and d.intent is not Intent.PAID_CLAIM, (text, d.intent)
