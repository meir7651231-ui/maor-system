"""גבי מנוע 24.12 · מבקר 788 + 790 (היום 8.11.2026, ראשון; חוב 1,200 ₪).
788: «אשלם עד / בסוף השבוע (הזה)» ⇒ השבת הקרובה 14.11 (כמו «by the end of the week» ו«בסופ״ש»); «אחרי סוף השבוע»
⇒ ראשון 15.11. הנעילה הקודמת (מנוע 712, «בלי מועד») הייתה זהירות, לא פסיקה.
עבר / שלילה / «לא זמינה בסוף השבוע» ⇒ ללא שינוי.
790: שלילה כפולה = הבטחה («אין סיכוי שלא אשלם מחר», «there's no way I won't pay tomorrow»);
שלילה אחת / הסתייגות / שאלה / תנאי ⇒ ללא שינוי.
כולל «I'll definitely / surely pay tomorrow» (היה UNKNOWN); «probably» נשאר בחוץ."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "date"), [
    ("אשלם עד סוף השבוע", "2026-11-14"), ("אשלם בסוף השבוע", "2026-11-14"), ("אשלם עד סוף השבוע הזה", "2026-11-14"),
    ("תקבלו עד סוף השבוע", "2026-11-14"), ("אשלם אחרי סוף השבוע", "2026-11-15"), ("אשלם בסוף השבוע הבא", "2026-11-19"),
    ("בסוף השבוע אני לא זמינה, אשלם ביום שני", "2026-11-09")])
def test_788_he_end_of_week(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["שילמתי בסוף השבוע", "שילמתי בסוף השבוע שעבר", "אין לי כסף עד סוף השבוע",
                                  "לא אשלם עד סוף השבוע", "עד סוף השבוע", "אל תפנו אליי עד סוף השבוע"])
def test_788_neighbours_no_date(text):
    assert _d(text).promise_date is None


@pytest.mark.parametrize(("text", "date"), [
    ("אין סיכוי שלא אשלם מחר", "2026-11-09"), ("אין מצב שלא אשלם מחר", "2026-11-09"),
    ("אין סיכוי שלא אשלם ביום שישי", "2026-11-13"), ("לא יכול להיות שלא אשלם מחר", "2026-11-09"),
    ("אין סיכוי שלא תקבלו את הכסף מחר", "2026-11-09"), ("there's no way I won't pay tomorrow", "2026-11-09"),
    ("no chance I won't pay Friday", "2026-11-13"), ("I'll definitely pay tomorrow", "2026-11-09"),
    ("I will definitely pay tomorrow", "2026-11-09"), ("I'll surely pay tomorrow", "2026-11-09")])
def test_790_double_negation_and_certainty(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["אין סיכוי שאשלם מחר", "אין סיכוי שלא אשלם מחר, אולי מחרתיים", "אין סיכוי שלא אשלם?",
                                  "אין דרך שלא אשלם מחר אם תבוא המשכורת", "I definitely won't pay tomorrow",
                                  "there's no way I'll pay tomorrow", "I'll probably pay tomorrow"])
def test_790_controls_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE
