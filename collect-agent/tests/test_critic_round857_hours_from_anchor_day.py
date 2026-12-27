"""מבקר 857 · UUUUUUUUUUUUUUUUUUUUUUU 🟡: «X שעות מ-מחר / מיום שישי» ⇒ בלי תאריך או בלי ההיסט.

«אשלם 48 שעות ממחר» / «24 / 72 שעות ממחר» / «48 שעות ממחרתיים» ⇒ PROMISE בלי תאריך — «שאלתי עד מתי»; «אשלם 48 שעות מיום
שישי» ⇒ 13.11 (ההיסט של יומיים נשמט — צריך 15.11); «I'll pay 48 hours from tomorrow» ⇒ 9.11 (צריך 11.11). מנגד «3 ימים
ממחר» ⇒ 12.11, «יומיים מיום שישי» ⇒ 15.11 (תקין) — רק יחידת «שעות» מעוגן-יום נשמטת.
בקרות: «אשלם 3 ימים ממחר» ⇒ 12.11; «אשלם יומיים מיום שישי» ⇒ 15.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם 48 שעות ממחר", "2026-11-11"), ("אשלם 72 שעות ממחר", "2026-11-12"),
         ("אשלם 48 שעות מיום שישי", "2026-11-15"), ("I'll pay 48 hours from tomorrow", "2026-11-11")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUUUUUUU: «48 שעות ממחר» בלי תאריך")
@pytest.mark.parametrize(("text", "want"), CASES)
def test_hours_from_anchor(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.promise_date,)


CONTROLS = [("אשלם 3 ימים ממחר", "2026-11-12"), ("אשלם יומיים מיום שישי", "2026-11-15")]


@pytest.mark.parametrize(("text", "want"), CONTROLS)
def test_control(text, want):
    assert str(_d(text).promise_date) == want
