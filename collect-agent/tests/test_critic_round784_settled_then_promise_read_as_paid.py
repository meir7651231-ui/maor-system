"""מבקר 784 · YYYYYYYYYYYYYYYYYYYY 🟠: רגרסיה מ-e4998bc5 — «it's settled, I'll pay Friday» ⇒ PAID_CLAIM במקום PROMISE.

e4998bc5 (סגירת 782) הפך «it's settled» לטענת-תשלום, אבל גם כש-«settled» פירושו «סיכמנו» ואחריו הבטחה עתידית:
«it's settled then, I'll pay Friday» / «it's settled, I'll pay next week» / «ok it's settled, I'll transfer tomorrow» ⇒
PAID_CLAIM («טוען/ת ששילם/ה 1,200 ₪»), בלי promise_date. לפני התיקון (worktree e4998bc5^)
⇒ PROMISE 13.11 / 19.11 / 9.11.
הבעלים מקבל/ת כרטיס «שילם/ה» ובודק/ת בבנק לשווא, וההבטחה אובדת. בעברית («הכל מסודר, אשלם ביום שישי») — עמד.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

REGRESSED = [("it's settled then, I'll pay Friday", "2026-11-13"), ("it's settled, I'll pay next week", "2026-11-19"),
             ("ok it's settled, I'll transfer tomorrow", "2026-11-09")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYYYY: «it's settled, I'll pay Friday» ⇒ PAID_CLAIM")
@pytest.mark.parametrize(("text", "date"), REGRESSED)
def test_settled_then_future_pay_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["it's settled", "the balance is cleared", "החוב סגור"])
def test_control_782_still_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["החוב לא סגור", "the balance isn't cleared yet", "עדיין לא הסדרתי"])
def test_control_negated_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


def test_control_hebrew_settled_then_promise():
    assert _d("הכל מסודר, אשלם ביום שישי").intent is Intent.PROMISE
