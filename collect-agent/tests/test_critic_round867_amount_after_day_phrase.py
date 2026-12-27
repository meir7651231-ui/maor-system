"""מבקר 867 · eeeeeeeeeeeeeeeeeeeeeee 🟠: סכום אחרי צירוף-יום («במוצאי שבת 300 ש"ח», «מחר בערב 300») ⇒ partial נבלע.

«אשלם ביום שישי 300» / «הערב 300» / «בשבוע הבא 300 ש"ח» ⇒ partial (תקין). אבל «אשלם במוצאי שבת 300 ש"ח» / «בסוף השבוע
300 ש"ח» / «אחרי שבת 300 ש"ח» / «מחר בערב 300» ⇒ PROMISE בלי partial — לבעלים «התחייב/ה לשלם עד 14.11» כאילו יגיעו כל
1,200 ₪. אותה משפחה כמו 856 (סכום אחרי משך), אך כאן אחרי צירוף-יום רב-מילי.
בקרות: «אשלם ביום שישי 300» ⇒ partial; «אשלם הערב 300» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ['אשלם במוצאי שבת 300 ש"ח', 'אשלם בסוף השבוע 300 ש"ח', 'אשלם אחרי שבת 300 ש"ח', "אשלם מחר בערב 300"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason='eeeeeeeeeeeeeeeeeeeeeee: «במוצאי שבת 300 ש"ח» בלי partial')
@pytest.mark.parametrize("text", CASES)
def test_amount_after_day_phrase(text):
    d = _d(text)
    assert "partial_promise" in d.tags, (d.tags, d.promise_date)


@pytest.mark.parametrize("text", ["אשלם ביום שישי 300", "אשלם הערב 300"])
def test_control(text):
    assert "partial_promise" in _d(text).tags
