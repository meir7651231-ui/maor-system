"""גבי מנוע · מבקר 843 (שני חלקים שאינם מכסים) · משפט §19 (נוסח כרטיס how_to_pay ב-protective_floor) · «בלילה ובכלל»
⇒ הסרה (§20) · שאריות 1022(ג/ד), 1020(ד), 1023(ב), שני שברים בלי פועל."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "first", "second", "left"), [
    ("אשלם 300 מחר ו-300 ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("I'll pay 300 tomorrow and 300 on Friday", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם רבע מחר ורבע ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם 25% מחר ו-25% ביום שישי", "300 ₪", "300 ₪", "600 ₪"),
    ("אשלם 300 מחר ועוד 500 ביום שישי", "300 ₪", "500 ₪", "400 ₪"),
    ("שליש מחר ושליש ביום שישי", "400 ₪", "400 ₪", "400 ₪"),
    ("רבע מחר ורבע ביום שישי", "300 ₪", "300 ₪", "600 ₪")])
def test_843_second_partial_in_card(text, first, second, left):
    d = _d(text)
    assert d.intent is Intent.PROMISE and {"partial_promise", "second_partial_promised"} <= set(d.tags)
    assert f"לשלם {first}" in d.owner_summary and f"ועוד {second} עד יום שישי 13.11" in d.owner_summary
    assert f"היתרה {left} נשארת פתוחה" in d.owner_summary
    assert str(d.promise_date) == "2026-11-09"   # ההשהיה / המעקב לפי המועד הראשון (1012 ו)


def test_843_over_balance_warns():
    d = _d("אשלם 800 מחר ו-800 ביום שישי")
    assert "second_partial_promised" in d.tags and "⚠️ יחד 1,600 ₪, יותר מהיתרה 1,200 ₪" in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם 300 מחר והשאר ביום שישי", "אשלם רבע מחר ושלושה רבעים ביום שישי"])
def test_843_exact_cover_stays_1012(text):
    d = _d(text)
    assert "rest_promised" in d.tags and "second_partial_promised" not in d.tags


@pytest.mark.parametrize("text", ["אשלם 300 מחר", "רבע שעה ורבע שעה", "אשלם 300 מחר ואולי 300 ביום שישי"])
def test_843_controls(text):
    assert "second_partial_promised" not in _d(text).tags


@pytest.mark.parametrize("text", ["התייעצתי עם עו״ד, מה הסכום?", "דיברתי עם עורך דין, איך משלמים?"])
def test_s19_protective_floor_card_says_draft(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and "protective_floor" in d.tags and not d.auto_send
    assert "הוכנה טיוטה עם קישור — ממתינה לאישורך" in d.owner_summary and "נשלח קישור תשלום" not in d.owner_summary


def test_s19_plain_how_to_pay_unchanged():
    assert "נשלח קישור תשלום" in _d("איך משלמים?").owner_summary


@pytest.mark.parametrize("text", ["אל תשלחו לי בלילה ובכלל", "אל תשלחו לי אחרי תשע בערב ובכלל",
                                  "אל תשלחו לי בשבת ובכלל"])
def test_s20_window_then_forever_is_removal(text):
    d = _d(text)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT


@pytest.mark.parametrize("text", ["אל תשלחו לי בלילה", "אל תשלחו לי אחרי תשע בערב"])
def test_s20_window_alone_stays_window(text):
    d = _d(text)
    assert d.intent is not Intent.OPT_OUT and "time_window" in d.tags


@pytest.mark.parametrize("text", ["דנה, אשלם חצי עכשיו והשאר בחודש הבא, תודה", "אפשר חצי עכשיו והשאר בחודש הבא?",
                                  "שלום, אשלם חצי עכשיו והשאר בחודש הבא"])
def test_1022cd_affix_and_question_card(text):
    d = _d(text)
    assert "half_now_rest_later" in d.tags and "15.11" not in (d.reply or "")   # בלי טיוטת פריסה מ-15.11


def test_1020d_vocative_courtesy():
    d = _d("דנה, אשלם חצי עכשיו וחצי ביום שישי, תודה")
    assert d.intent is Intent.PROMISE and "rest_promised" in d.tags and "13.11" in d.owner_summary


def test_1020c_question_still_plan_request():
    # הכרעת מוצר 1020 (ג) פתוחה — שאלה עם מועד קרוב לא מאושרת לבד
    assert _d("אפשר חצי עכשיו וחצי ביום שישי?").intent is Intent.PLAN_REQUEST


@pytest.mark.parametrize(("text", "card"), [("אשלם בחודש אחרי יום שישי", "13.12"),
                                           ("אשלם בחודשיים אחרי יום שישי", "13.1")])
def test_1023b_month_after_date(text, card):
    d = _d(text)
    assert "עד יום" in d.owner_summary and card in d.owner_summary and "promise_over_limit" in d.tags


def test_1023b_month_after_event_vague():
    assert "vague_date" in _d("אשלם בחודש אחרי החג").tags
