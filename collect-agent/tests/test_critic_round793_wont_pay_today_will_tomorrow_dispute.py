"""מבקר 793 · HHHHHHHHHHHHHHHHHHHHH 🟠: «לא אשלם היום, אשלם מחר» ⇒ 🔴 DISPUTE — דחייה ביום נקראת כסירוב.

972 סגר את «אין סיכוי שאשלם היום, מחר בטוח» ⇒ PROMISE, אבל השלילה הפשוטה «לא אשלם» לא כוסתה: «לא אשלם היום, אשלם
מחר» (גם עם פועל-שני!), «לא אשלם היום, מחר בטוח», «היום לא אשלם, מחר כן», «I won't pay today, I'll pay tomorrow»,
«I won't pay today, tomorrow for sure» ⇒ «🔴 חולק/ת על החוב», בלי promise_date. קיים לפני 970 (worktree 20686641^).
בקרות: «לא אוכל לשלם היום, מחר בטוח» / «I can't pay today, tomorrow for sure» ⇒ PROMISE 9.11; «לא אשלם היום וגם לא מחר»
⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

WONT_TODAY = ["לא אשלם היום, אשלם מחר", "היום לא אשלם, מחר כן", "I won't pay today, I'll pay tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHHHHHH: «לא אשלם היום, אשלם מחר» ⇒ DISPUTE")
@pytest.mark.parametrize("text", WONT_TODAY)
def test_wont_today_will_tomorrow_is_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09", (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["לא אוכל לשלם היום, מחר בטוח", "I can't pay today, tomorrow for sure",
                                  "לא אשלם היום, מחר בטוח"])  # האחרון נסגר אגב 4447995b
def test_control_cant_today_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"


def test_control_neither_day_dispute():
    assert _d("לא אשלם היום וגם לא מחר").intent is Intent.DISPUTE
