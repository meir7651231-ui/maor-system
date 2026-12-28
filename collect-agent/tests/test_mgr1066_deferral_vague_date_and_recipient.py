"""מנהל 1066 · מבקר 874 (lllllllllllllllllllllll 🔴): דחייה למועד עמום / עם מושא-נמען נרשמה «🔴 חולק/ת על החוב».

(א) «לא אשלם עכשיו, אשלם אחרי המשכורת / אחרי החגים / כשאחזור לארץ» — ההמשך לבדו הוא הבטחה עם מועד עמום (vague_date,
    «עד איזה תאריך?», השהיה ל-3 ימים). עכשיו אותה קריאה גם אחרי «לא אשלם עכשיו / היום».
(ב) «לא אשלם לך היום, אשלם מחר» / «לא אשלם לכם עכשיו, אשלם בשבוע הבא» — הנמען לפני מילת המועד הוא מושא עקיף, לא סירוב
    כלפי העסק. «לא אשלם לכם, אשלם מחר» (בלי מועד בפסוקית שנשללה) נשאר מחלוקת.
היום בהקשר הבדיקה: 8.11.2026.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


VAGUE = ["לא אשלם עכשיו, אשלם אחרי המשכורת", "לא אשלם עכשיו, אשלם אחרי החגים", "לא אשלם עכשיו, אשלם כשאחזור לארץ",
         "לא אשלם היום, אשלם אחרי המשכורת", "לא אשלם לכם עכשיו, אשלם אחרי החגים",
         "I won't pay now, I'll pay after payday",
         # היו נעולים כמחלוקת ב-test_mgr974 (לפני מבקר 874) — אותה קריאה שההמשך מקבל לבדו
         "לא אשלם היום, אשלם מתישהו", "לא אשלם היום, אשלם כשיהיה לי", "I won't pay today, I'll pay when I get paid"]


@pytest.mark.parametrize("text", VAGUE)
def test_vague_date_deferral_is_a_promise_without_date(text):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.PROMISE and "vague_date" in d.tags and d.promise_date is None
    assert "חולק" not in head and "בלי תאריך" in head and d.stop is not Stop.PERMANENT
    assert text[:20] in d.owner_summary or "ההודעה" not in d.owner_summary


RECIPIENT = [("לא אשלם לך היום, אשלם מחר", "9.11"), ("לא אשלם לכם עכשיו, אשלם בשבוע הבא", "19.11"),
             ("לא אשלם לכם עכשיו, אשלם מחר", "9.11"), ("I won't pay you today, I'll pay tomorrow", "9.11")]


@pytest.mark.parametrize(("text", "when"), RECIPIENT)
def test_recipient_before_time_word_is_a_dated_promise(text, when):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.PROMISE and d.promise_date is not None and "חולק" not in head
    assert "התחייב/ה לשלם עד" in head and when in head


def test_recipient_then_soft_continuations():
    assert "deferral_no_commitment" in _d("לא אשלם לכם היום, אולי מחר").tags
    assert "hedged_promise" in _d("לא אשלם לך היום, אשלם מחר אם אוכל").tags


STILL_DISPUTE = [
    "לא אשלם לכם, אשלם מחר", "לא אשלם לכם היום", "לא אשלם לכם כלום עכשיו, אשלם מחר",
    "לא אשלם לכם עכשיו כי החשבון שגוי", "לא אשלם לכם עכשיו ולא אף פעם", "לא אשלם לכם היום, גנבים, אשלם מחר",
    "לא אשלם עכשיו, אשלם אחרי שתתקנו את החשבון", "לא אשלם עכשיו, אשלם אחרי המשכורת אם בכלל",
    "לא אשלם עכשיו, אשלם אחרי שאקבל את הסחורה", "לא אשלם עכשיו, אשלם אחרי המשפט",
    "לא אשלם באשראי, אשלם אחרי המשכורת", "לא אשלם עכשיו, אשלם", "לא אשלם עכשיו, אשלם אחר כך",
]


@pytest.mark.parametrize("text", STILL_DISPUTE)
def test_still_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


def test_opt_out_in_continuation_untouched():
    assert _d("לא אשלם עכשיו, אשלם כשתפסיקו להציק").intent is Intent.OPT_OUT
