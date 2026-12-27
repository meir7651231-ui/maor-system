"""מנהל 1064 (מבקר 873 · kkkkkkkkkkkkkkkkkkkkkkk 🔴): דחייה עם «עכשיו» או עם הבטחה מסויגת נרשמה «חולק/ת על החוב».

(א) «לא אשלם עכשיו / כרגע, אשלם בשבוע הבא» ⇒ הבטחה עם מועד; «לא אשלם עכשיו, אולי מחר» ⇒ deferral_no_commitment.
(ב) «לא אשלם היום, אשלם מחר אם אוכל» / «…, אם אקבל משכורת אשלם מחר» ⇒ hedged_promise (בלי עצירה, בלי מענה אוטומטי).
נשארים מחלוקת: סירוב בלי המשך, שלילה / שאלה בהמשך, תנאי שתלוי בעסק, פסוקית שנשללה שאינה מועד.
"""
import pytest

from app.conversation import DEFERRAL_NO_COMMITMENT_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,date", [
    ("לא אשלם עכשיו, אשלם בשבוע הבא", "2026-11-19"), ("לא אשלם עכשיו, אשלם מחר", "2026-11-09"),
    ("לא אשלם כרגע, אשלם מחר", "2026-11-09"), ("עכשיו לא אשלם, מחר כן", "2026-11-09"),
    ("לא אשלם עכשיו, מחר בטוח", "2026-11-09"),
    ("I won't pay now, I'll pay next week", "2026-11-19"), ("I won't pay right now, I'll pay tomorrow", "2026-11-09"),
    ("I won't pay yet, I'll pay on Friday", "2026-11-13"),
])
def test_now_refusal_then_dated_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date, d.tags)
    assert text in (d.owner_summary or "") and "חולק" not in (d.owner_summary or "")


def test_now_refusal_then_partial_amount():
    d = _d("לא אשלם עכשיו, אשלם מחר 300")
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags and str(d.promise_date) == "2026-11-09"


@pytest.mark.parametrize("text", [
    "לא אשלם עכשיו, אולי מחר", "לא אשלם כרגע, אולי בשבוע הבא", "I won't pay right now, maybe tomorrow",
])
def test_now_refusal_then_soft_deferral(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and DEFERRAL_NO_COMMITMENT_TAG in d.tags, (d.intent, d.tags)
    assert d.stop is Stop.NONE and d.pause_until is None and not d.auto_send and d.reply is None


@pytest.mark.parametrize("text", [
    "לא אשלם היום, אשלם מחר אם אוכל", "לא אשלם היום, אם אקבל משכורת אשלם מחר",
    "לא אשלם היום, אשלם מחר אם יהיה לי", "לא אשלם עכשיו, אשלם מחר אם אזכור",
    "היום לא אשלם, אשלם מחר אם אוכל", "לא אשלם היום, אשלם 300 מחר אם אוכל",
    "I won't pay today, I'll pay tomorrow if I can",
])
def test_time_refusal_then_hedged_promise(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and "hedged_promise" in d.tags, (d.intent, d.tags)
    assert d.stop is Stop.NONE and d.pause_until is None and d.promise_date is None
    assert not d.auto_send and d.reply is None
    assert text in (d.owner_summary or "") and "חולק" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "לא אשלם עכשיו", "לא אשלם כלום", "לא אשלם עכשיו ולא אף פעם", "לא אשלם עכשיו, אשלם מחר?",
    "לא אשלם עכשיו, תתקשרו מחר", "לא אשלם לכם עכשיו, אשלם מחר", "לא אשלם עכשיו כלום, אשלם מחר",
    "לא אשלם עכשיו, אשלם היום",                     # אותו מועד שנשלל
    "לא אשלם היום, אם תבטלו את הריבית אשלם מחר",    # תנאי שתלוי בעסק
    "לא אשלם היום, אשלם מחר אם תשלחו קישור",
    "לא אשלם היום, אשלם מחר אם לא תפסיקו להציק",    # שלילה בהמשך
    "לא אשלם היום, אשלם מחר אם אוכל?",              # שאלה
    "לא אשלם לכם, אשלם מחר אם אוכל",                # הפסוקית שנשללה אינה מועד
    "לא אשלם היום וגם לא מחר",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)


def test_hardship_path_unchanged():
    assert _d("לא אשלם עכשיו, אין לי כסף").intent is Intent.CANT_PAY
