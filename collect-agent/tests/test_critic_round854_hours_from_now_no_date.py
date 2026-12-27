"""מבקר 854 · RRRRRRRRRRRRRRRRRRRRRRR 🟡: שארית 4e01e886 (1041) — «X שעות מהיום / מעכשיו» ⇒ בלי תאריך.

1041 תיקן «48 שעות אחרי המשכורת» ⇒ משך, לא סכום (תקין). אבל «אשלם 48 שעות מהיום» / «אשלם 72 שעות מעכשיו» / «אשלם 24
שעות מעכשיו» / «אשלם 8 שעות מעכשיו» / «I'll pay 48 hours from now» ⇒ PROMISE בלי תאריך — «שאלתי עד מתי», השהיה 3 ימים.
מנגד «אשלם 3 ימים מעכשיו» ⇒ 11.11, «יומיים מהיום» ⇒ 10.11, «תוך 48 שעות» ⇒ 10.11 (תקין) — רק יחידת «שעות» עם
«מהיום / מעכשיו / from now» נשמטת.
בקרות: «אשלם 3 ימים מעכשיו» ⇒ 11.11; «אשלם תוך 48 שעות» ⇒ 10.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם 48 שעות מהיום", "2026-11-10"), ("אשלם 72 שעות מעכשיו", "2026-11-11"),
         ("אשלם 8 שעות מעכשיו", "2026-11-08"), ("I'll pay 48 hours from now", "2026-11-10")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRRRRRRR: «48 שעות מהיום» בלי תאריך")
@pytest.mark.parametrize(("text", "want"), CASES)
def test_hours_from_now(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.promise_date,)


@pytest.mark.parametrize(("text", "want"), [("אשלם 3 ימים מעכשיו", "2026-11-11"), ("אשלם תוך 48 שעות", "2026-11-10")])
def test_control(text, want):
    assert str(_d(text).promise_date) == want
