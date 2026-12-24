"""מנהל 972 · שארית 971 (ב) (🔴) + מבקר 791 (🟠).

(א) ספק נקרא כהתחייבות: «I'm not sure I'm paying tomorrow», «לא בטוח שאשלם מחר», «I doubt I'll pay tomorrow»,
    «לא יודע אם אשלם מחר» ⇒ נרשמו כהבטחה ל-9.11 + השהיית תזכורות. עכשיו ⇒ «הודעה שלא זיהיתי», בלי מועד ובלי השהיה
    (כמו «לא אמרתי שאשלם מחר»); המשך מזוהה אחרי הפסוקית הוא התשובה.
(ב) רגרסיה מ-970: «אין סיכוי שאשלם היום, מחר בטוח» ⇒ נקרא כמחלוקת. המשך קצר של מילות מועד / ודאות בלבד נקרא
    כהשלמה של פועל התשלום ⇒ הבטחה עם מועד. המשך עם שלילה / ספק / פועל אחר / אותו מועד שנשלל — נשאר סירוב.
"""
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


DOUBT = [
    "I'm not sure I'm paying tomorrow", "I'm not sure I'll pay tomorrow", "I am not sure that I'll pay tomorrow",
    "not sure I'll pay tomorrow", "I'm not sure if I'll pay tomorrow", "I doubt I'll pay tomorrow",
    "I don't think I'll pay tomorrow", "I dont think I'll pay tomorrow", "I don't know if I'll pay tomorrow",
    "we're not sure we'll pay tomorrow", "I'm not sure I'll be able to pay tomorrow", "I'm not sure I'll pay",
    "I’m not sure I’ll pay tomorrow",
    "לא בטוח שאשלם מחר", "אני לא בטוח שאשלם מחר", "לא בטוחה שאני אשלם מחר", "אני לא בטוח שאני אשלם מחר",
    "אנחנו לא בטוחים שנשלם מחר", "אני לא חושב שאשלם מחר", "לא יודע אם אשלם מחר", "לא יודעת אם אני אשלם מחר",
    "ספק אם אשלם מחר", "יש ספק אם אשלם מחר", "לא נראה לי שאשלם מחר", "לא בטוח שאשלם לפני יום שישי",
    "לא בטוח שאצליח לשלם מחר", "לא בטוח שאשלם",
]


@pytest.mark.parametrize("text", DOUBT)
def test_doubt_is_not_a_promise(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.promise_date is None, (d.intent, d.promise_date)


@pytest.mark.parametrize("text,intent,when", [
    ("לא בטוח שאשלם מחר, אשלם ביום שישי", Intent.PROMISE, date(2026, 11, 13)),
    ("לא בטוח שאשלם מחר, ביום שישי בטוח", Intent.PROMISE, date(2026, 11, 13)),
    ("not sure i can pay tomorrow, i'll pay friday", Intent.PROMISE, date(2026, 11, 13)),
    ("not sure ill pay tomorrow, ill pay on friday", Intent.PROMISE, date(2026, 11, 13)),
    ("לא בטוח שאשלם מחר, כבר שילמתי", Intent.PAID_CLAIM, None),
])
def test_doubt_with_recognized_continuation(text, intent, when):
    d = _d(text)
    assert d.intent is intent and d.promise_date == when, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["אני בטוח שאשלם מחר", "I'm sure I'll pay tomorrow", "לא בטוח, אשלם מחר",
                                  "אשלם מחר בטוח", "I'll pay tomorrow for sure"])
def test_certainty_still_promise_tomorrow(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == date(2026, 11, 9), (d.intent, d.promise_date)


@pytest.mark.parametrize("text,when", [
    ("אין סיכוי שאשלם היום אבל מחר בטוח", date(2026, 11, 9)),
    ("אין סיכוי שאשלם היום, מחר בטוח", date(2026, 11, 9)),
    ("אין סיכוי שאשלם היום, רק מחר", date(2026, 11, 9)),
    ("אין סיכוי שאשלם היום. מחר", date(2026, 11, 9)),
    ("אין סיכוי שאשלם היום, ביום שישי בטוח", date(2026, 11, 13)),
    ("אין סיכוי שאשלם היום, ב-15.11", date(2026, 11, 15)),
    ("no chance I'll pay today, tomorrow for sure", date(2026, 11, 9)),
    ("no chance I'll pay today, but tomorrow", date(2026, 11, 9)),
    ("no way I'm paying today, by Friday for sure", date(2026, 11, 13)),
    ("I'm not paying today, tomorrow for sure", date(2026, 11, 9)),
    ("I'm not paying today but tomorrow", date(2026, 11, 9)),
])
def test_refusal_for_today_with_bare_date_is_promise(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == when, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "אין סיכוי שאשלם מחר", "אין סיכוי שאשלם היום, מחר גם לא", "אין סיכוי שאשלם מחר, אולי בשבוע הבא",
    "אין סיכוי שאשלם היום, מחר אולי", "אין סיכוי שאשלם מחר! מחר שבת", "אין סיכוי שאשלם מחר, מחר",
    "אין סיכוי שאשלם היום, תתקשרו מחר", "אין סיכוי שאשלם היום, נדבר מחר", "אין סיכוי שאשלם מחר, תשכחו מזה",
    "no chance I'll pay today, maybe tomorrow", "no chance I'll pay today, not tomorrow either",
    "I'm not paying tomorrow", "I'm not paying tomorrow, salary comes Friday",
])
def test_refusal_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.promise_date is None, (d.intent, d.promise_date)


def test_threat_after_refusal_is_not_promise():
    assert _d("אין סיכוי שאשלם היום, מחר בבוקר תקבלו תביעה").intent is Intent.LEGAL


def test_owner_summary_quotes_customer_words():
    d = _d("אין סיכוי שאשלם היום, מחר בטוח")
    assert "אין סיכוי שאשלם היום" in (d.owner_summary or "")


@pytest.mark.xfail(strict=True, reason="שארית 972 (ב): «אולי ביום שישי» לבדו נקרא במנוע כהבטחה — לא טופל")
def test_residue_doubt_then_maybe_date():
    assert _d("לא בטוח שאשלם מחר, אולי ביום שישי").intent is not Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="שארית 972 (ג): «לא אשלם היום, מחר בטוח» ⇒ מחלוקת (קיים לפני 970) — לא טופל")
def test_residue_plain_refusal_today_then_bare_date():
    assert _d("לא אשלם היום, מחר בטוח").intent is Intent.PROMISE
