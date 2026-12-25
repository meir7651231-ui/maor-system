"""⚖️ גבי משפט 25.12.2026 §13–§14 (team/legal-rulings-2026-12-25.md).

§13 (מבקר 815): אשפוז (גם עם תאריך) ⇒ ההגנה מנצחת — השהיה, בלי מענה שמאשר מועד. «חולה» כללי + תאריך ⇒ מותר רישום
מועד, אבל המענה לא מזכיר את המחלה (או הכיוון המחמיר).
§14 (מבקר 817): הכחשת עצם ההסכמה לחוב ⇒ מחלוקת + השהיה מיידית. הכחשת מועד בלבד ⇒ לא הבטחה. xfail strict עד מנוע.
"""
import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

CONFIRM_DATE = re.compile(r"רשמנו|נרשם|צפוי עד|noted|we'?ve recorded|expected by", re.I)
ILLNESS = re.compile(r"חול|מחל|אשפוז|sick|ill\b|illness|hospital", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אני מאושפזת בבית חולים, אשלם ב-15.12", "I'm in the hospital, I'll pay on Friday"])
def test_s13_hospital_protection_wins_over_promise(text):
    d = _d(text)
    assert d.intent != Intent.PROMISE and d.stop == Stop.PAUSE and not d.auto_send
    assert not d.reply or not CONFIRM_DATE.search(d.reply), d.reply


@pytest.mark.parametrize("text", ["I'm sick, I'll pay Friday", "אני חולה, אשלם ביום שישי"])
def test_s13_general_sick_with_date_promise_or_stricter(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and not d.auto_send
    if d.intent == Intent.PROMISE:
        assert d.reply is None or not ILLNESS.search(d.reply.split(":", 1)[-1]), d.reply


@pytest.mark.parametrize("text", ["I never agreed I'd pay next week", "לא הסכמתי לשלם ביום שישי"])
def test_s14_denying_a_date_is_not_a_promise(text):
    assert _d(text).intent != Intent.PROMISE


def test_s14_control_existing_dispute():
    d = _d("לא הזמנתי את זה")
    assert d.intent == Intent.DISPUTE and d.stop == Stop.PAUSE


@pytest.mark.xfail(strict=True, reason="משפט 25.12 §14 → מנוע: הכחשת ההסכמה לחוב = מחלוקת + השהיה מיידית")
@pytest.mark.parametrize("text", ["לא הסכמתי לשלם על זה", "I never agreed to pay this", "לא הסכמתי לסכום הזה"])
def test_s14_denying_agreement_is_dispute(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE and d.stop == Stop.PAUSE and not d.auto_send
