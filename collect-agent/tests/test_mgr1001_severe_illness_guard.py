"""מנהל 1001 · ⚖️ משפט 25.12 §13 חידוד 2: מחלה קשה / כרונית + מועד ⇒ ההגנה מנצחת (גם בלי המילה «אשפוז»).

רגרסיה מהמסלול של 815 (`_sick_then_promise_815`, cae50311): כל רישא עם המילה «חולה» + הבטחה עם מועד נרשמה כהבטחה —
גם «אני חולה בדיאליזה אבל אשלם מחר», «אני חולה סופני, אשלם מחר», «בעלי חולה לב…», «הבן שלי חולה נפש…» ⇒ תזכורת ביום
ש«הובטח» לאדם במחלה קשה. עכשיו «חולה» כללי = המילה לבדה או עם תוספת קלה מרשימה סגורה; כל השאר נשאר רגיש + השהיה.
"""
import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

ILLNESS = re.compile(r"חול|מחל|אשפוז|רפואי|sick|ill\b|hospital", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אני חולה בדיאליזה אבל אשלם מחר", "אני חולה סופני, אשלם מחר", "אמא חולה סופנית ואשלם מחר",
    "בעלי חולה לב, אשלם ביום שישי", "הבן שלי חולה נפש, אשלם מחר", "אני חולה כרוני, אשלם מחר",
    "אני חולה קשה, אשלם מחר", "הבן שלי חולה מאוד, אשלם ביום שישי",
    "אני חולה מאוד ולא יוצא מהמיטה, אשלם מחר",
    "הבן שלי לא חולה, אשלם ביום שישי",          # שלילה — לא נוגעים (נשאר כמו לפני 815)
    "הבן שלי חולה בסרטן, אשלם ביום שישי", "בעלי מאושפז אבל אשלם ביום שישי",
])
def test_severe_or_unclear_illness_protection_wins(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.promise_date is None and "sensitive" in d.tags, (d.intent, d.tags)
    assert d.stop == Stop.PAUSE and not d.auto_send and "רשמנו" not in (d.reply or "")


@pytest.mark.parametrize("text,date", [
    ("הבן שלי חולה, אשלם ביום שישי", "2026-11-13"), ("אני חולה, אשלם ביום שישי", "2026-11-13"),
    ("בעלי חולה. אשלם מחר", "2026-11-09"), ("אחותי חולה אבל אשלם מחר", "2026-11-09"),
    ("הבן שלי חולה ואשלם ביום שישי", "2026-11-13"), ("אני קצת חולה, אשלם מחר", "2026-11-09"),
    ("אני חולה כבר שבוע אבל אשלם ביום שישי", "2026-11-13"), ("הילד חולה עם חום, אשלם מחר", "2026-11-09"),
    ("אני חולה בשפעת, אשלם מחר", "2026-11-09"),
])
def test_general_sick_with_date_still_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date and "illness_then_promise" in d.tags
    assert d.stop == Stop.PAUSE and not d.auto_send
    assert not ILLNESS.search((d.reply or "").split(":", 1)[-1]), d.reply   # §13 (ב): המענה לא מזכיר מחלה
    assert "ציין/ה מחלה" in d.owner_summary                                 # §13 (ג): בלי פירוט


@pytest.mark.parametrize("text", [
    "הבן שלי חולה, הוא ישלם ביום שישי", "הבן שלי חולה, אולי אשלם ביום שישי", "הבן שלי חולה, אשלם כשאוכל",
    "הבן שלי חולה, אשלם 200 ביום שישי", "הבן שלי חולה, אשלם ביום שישי?", "הבן שלי חולה",
])
def test_no_clean_promise_stays_sensitive(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.promise_date is None and "sensitive" in d.tags


def test_refusal_and_opt_out_unchanged():
    assert _d("הבן שלי חולה, לא אשלם ביום שישי").intent is Intent.DISPUTE
    assert _d("הבן שלי חולה, אשלם ביום שישי, תפסיקו לשלוח").intent is Intent.OPT_OUT


# פתוח (לא מהרגרסיה של 815 — קיים מקודם): הניסוחים האלה בכלל לא מזוהים כמצב רגיש, ולכן המועד נרשם. §13 חידוד 2 מונה
# דיאליזה / מחלה קשה של הכותב/ת במפורש ⇒ ההגנה צריכה לנצח. xfail strict עד מנוע (BACKLOG מנהל 1001).
@pytest.mark.xfail(strict=True, reason="מנהל 1001: מחלה קשה בלי «חולה» / באנגלית + מועד ⇒ PROMISE (§13)")
@pytest.mark.parametrize("text", [
    "אני על דיאליזה, אשלם מחר", "אני חולת כליות, אשלם מחר",
    "I'm on dialysis but I'll pay Friday", "I'm terminally ill, I'll pay Friday",
])
def test_open_severe_illness_not_detected_at_all(text):
    assert _d(text).intent is not Intent.PROMISE
