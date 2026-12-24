"""מבקר 789 · DDDDDDDDDDDDDDDDDDDDD 🔴: «אין סיכוי שאשלם מחר» ⇒ PROMISE מחר + השהיית תזכורות — סירוב נקרא כהתחייבות.

«אין סיכוי» / «אין מצב» הם שלילה מוחלטת, אבל המנוע רואה רק «שאשלם מחר»: «אין סיכוי שאשלם מחר» ⇒ PROMISE 9.11 +
pause_until 10.11; «אין מצב שאשלם ביום שישי» ⇒ PROMISE 13.11; «אין סיכוי שאשלם» / «…השבוע» ⇒ PROMISE + השהיה;
«there's no chance I'll pay tomorrow» ⇒ PROMISE 9.11. הבעלים רואה/ה «התחייב/ה לשלם עד…», התזכורות מושהות — על הודעה
שאומרת במפורש שלא ישולם. בקרות: «בחיים לא אשלם עד יום שישי» ⇒ DISPUTE, «no way I'm paying by Friday» ⇒ לא PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

REFUSALS = ["אין סיכוי שאשלם מחר", "אין מצב שאשלם ביום שישי", "אין סיכוי שאשלם", "there's no chance I'll pay tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDDDDD: «אין סיכוי שאשלם מחר» ⇒ PROMISE")
@pytest.mark.parametrize("text", REFUSALS)
def test_no_chance_is_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE, (d.intent, d.promise_date, d.pause_until)


@pytest.mark.parametrize("text", ["בחיים לא אשלם עד יום שישי", "no way I'm paying by Friday"])
def test_control_refusal_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE


def test_control_real_promise():
    d = _d("אשלם מחר")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"
