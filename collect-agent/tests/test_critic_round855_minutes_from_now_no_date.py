"""מבקר 855 · SSSSSSSSSSSSSSSSSSSSSSS 🟡: שארית 03c7224a (1042) — דקות / «שעה» במילים + «מעכשיו» ⇒ בלי תאריך.

1042 תיקן «48 שעות מהיום» / «8 שעות מעכשיו» ⇒ היום + שעות // 24 (תקין). אבל «אשלם 30 דקות מעכשיו» / «אשלם חצי שעה
מעכשיו» / «אשלם שעתיים מעכשיו» / «I'll pay 30 minutes from now» / «אשלם בשעה הקרובה» ⇒ PROMISE בלי תאריך — «שאלתי עד
מתי», השהיה 3 ימים, אף שהלקוח אמר בעוד דקות. מנגד «אשלם בעוד 30 דקות» / «in the next hour» ⇒ 8.11 (תקין).
בקרות: «אשלם בעוד 30 דקות» ⇒ 8.11; «אשלם 8 שעות מעכשיו» ⇒ 8.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 30 דקות מעכשיו", "אשלם חצי שעה מעכשיו", "אשלם שעתיים מעכשיו", "I'll pay 30 minutes from now"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSSSSSSSS: «30 דקות מעכשיו» בלי תאריך")
@pytest.mark.parametrize("text", CASES)
def test_minutes_from_now(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08", (d.promise_date,)


@pytest.mark.parametrize("text", ["אשלם בעוד 30 דקות", "אשלם 8 שעות מעכשיו"])
def test_control(text):
    assert str(_d(text).promise_date) == "2026-11-08"
