"""מבקר 856 · TTTTTTTTTTTTTTTTTTTTTTT 🟠: סכום אחרי משך («בעוד 3 ימים 300 ש"ח») ⇒ partial נבלע.

«אשלם בעוד 3 ימים 300 ש"ח» / «אשלם בעוד יומיים 300 ש"ח» / «אשלם תוך 48 שעות 300 שקל» / «I'll pay in 3 days 300» ⇒
PROMISE בלי partial — לבעלים «התחייב/ה לשלם עד 11.11» כאילו יגיעו כל 1,200 ₪. מנגד «אשלם 300 בעוד 3 ימים» / «אשלם מחר
300» / «אשלם ביום שישי 300 ש"ח» ⇒ partial (תקין) — רק כשהסכום בא אחרי משך-ב«בעוד / תוך».
בקרות: «אשלם 300 בעוד 48 שעות» ⇒ partial; «אשלם מחר 300» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ['אשלם בעוד 3 ימים 300 ש"ח', 'אשלם בעוד יומיים 300 ש"ח', "אשלם תוך 48 שעות 300 שקל", "I'll pay in 3 days 300"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason='TTTTTTTTTTTTTTTTTTTTTTT: «בעוד 3 ימים 300 ש"ח» בלי partial')
@pytest.mark.parametrize("text", CASES)
def test_amount_after_duration(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.tags, d.promise_date)


@pytest.mark.parametrize("text", ["אשלם 300 בעוד 48 שעות", "אשלם מחר 300"])
def test_control(text):
    assert "partial_promise" in _d(text).tags
