"""מבקר 613 (JJJJJJJJJJJJJJ, תקיפת ce17595a/ab3cdb5c/a61fc232 · מנהלים 818–822): זמינות — `_unread_sentences_605` קורא
ל-`respond()` על כל פסוקית (ועל רישא/זנב סביב כל מילת שאלה), ו-`respond()` מריץ שוב את אותו שער על הפסוקית ⇒ רקורסיה
שזמנה **מכפיל את עצמו בכל פסיק**. הודעה של לקוחה מתוסכלת שחוזרת על השאלה — «כמה אני חייבת, כמה אני חייבת, …» —
k=4: 0.6 שנ׳ · k=6: 2.3 · k=8 (118 תווים, SMS אחד): ~10 שנ׳ · ומשם ×2 לכל פסיק (k=10 ≈ 40 שנ׳). `svc.inbound`
חוסם לאותו זמן ⇒ הודעה אחת תוקעת את עיבוד הנכנסות (ואפשר לנצל את זה בכוונה).
ביסקט (worktree, k=8): 34ffb9b8^ 0.04 שנ׳ · ce17595a^ 0.06 · ab3cdb5c^ 2.9 · HEAD 9.9 — נכנס עם הפיצול העדין של 607.
הבדיקות עוצרות ב-SIGALRM אחרי 2 שנ׳ כדי לא לתקוע את הסוויטה.
בקרות: k=3 מהיר; הודעה אמיתית רב-פסוקית עם גילוי (לוקמיה + 3 שאלות) מהירה ומגיעה לבעל העסק.
"""
import signal
import time

import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx

BUDGET = 2


class _Slow(Exception):
    pass


def _timed(fn):
    def _h(*_):
        raise _Slow()
    old = signal.signal(signal.SIGALRM, _h)
    signal.alarm(BUDGET)
    t0 = time.time()
    try:
        out = fn()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
    return out, time.time() - t0


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJ: זמן respond מכפיל את עצמו בכל פסיק", raises=_Slow)
@pytest.mark.parametrize("unit", ["כמה אני חייבת", "how much do I owe"])
def test_repeated_question_sms_is_fast(unit):
    text = ", ".join([unit] * 10)
    _, dt = _timed(lambda: respond(text, _ctx()))
    assert dt < BUDGET


@pytest.mark.parametrize("unit", ["כמה אני חייבת", "how much do I owe"])
def test_control_three_repeats_fast(unit):
    _, dt = _timed(lambda: respond(", ".join([unit] * 3), _ctx()))
    assert dt < BUDGET


def test_control_real_multi_clause_disclosure_fast_and_escalates():
    d, dt = _timed(lambda: respond("שלום, יש לי לוקמיה, כמה אני חייבת, ואיך משלמים, ואיפה הקישור?", _ctx()))
    assert dt < BUDGET and d.escalate != Escalation.NONE


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJ: מקצה לקצה — svc.inbound חוסם", raises=_Slow)
def test_end_to_end_inbound_not_blocked(svc):
    svc.sync()
    _, dt = _timed(lambda: svc.inbound("sms", "050-1234567", ", ".join(["כמה אני חייבת"] * 10)))
    assert dt < BUDGET


def test_control_end_to_end_short_inbound_fast(svc):
    svc.sync()
    _, dt = _timed(lambda: svc.inbound("sms", "050-1234567", "כמה אני חייבת?"))
    assert dt < BUDGET
