"""מבקר 791 · FFFFFFFFFFFFFFFFFFFFF 🟠: רגרסיה מ-20686641 — «אין סיכוי שאשלם היום, מחר בטוח» ⇒ 🔴 DISPUTE.

תיקון 789 (מנהל 970) הפך «אין סיכוי שאשלם מחר» למחלוקת, אבל גם כשהסירוב הוא רק להיום ומיד אחריו הבטחה בלי פועל:
«אין סיכוי שאשלם היום אבל מחר בטוח» / «…, מחר בטוח» / «…, רק מחר» / «no chance I'll pay today, tomorrow for sure» ⇒
«🔴 חולק/ת על החוב», בלי promise_date. לפני (worktree 20686641^) ⇒ PROMISE.
עם פועל-שני («…היום, אשלם מחר») ⇒ PROMISE 9.11
(עמד). בקרה: «אין סיכוי שאשלם מחר» ⇒ DISPUTE (789).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY_NO = ["אין סיכוי שאשלם היום אבל מחר בטוח", "אין סיכוי שאשלם היום, מחר בטוח", "אין סיכוי שאשלם היום, רק מחר",
            "no chance I'll pay today, tomorrow for sure"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFFFFF: «אין סיכוי שאשלם היום, מחר בטוח» ⇒ DISPUTE")
@pytest.mark.parametrize("text", TODAY_NO)
def test_no_today_but_tomorrow_is_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.promise_date)


def test_control_second_verb_promise():
    d = _d("אין סיכוי שאשלם היום, אשלם מחר")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"


@pytest.mark.parametrize("text", ["אין סיכוי שאשלם מחר", "בחיים לא אשלם"])
def test_control_refusal_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
