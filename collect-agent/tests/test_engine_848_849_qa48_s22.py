"""גבי מנוע 26.12 · מבקר 848 (חלק שני ביום-בחודש + 3 חלקים) · מבקר 849 (שעת שעון ≠ יום בחודש) · QA48/48b · משפט §22."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "parts", "left"), [
    ("אשלם 300 מחר, 300 ביום שישי ו-300 בשבוע הבא", ("ועוד 300 ₪ עד יום שישי 13.11", "ועוד 300 ₪ עד יום חמישי 19.11"),
     "היתרה 300 ₪ נשארת פתוחה"),
    ("100 היום, 100 מחר ו-100 מחרתיים", ("ועוד 100 ₪ עד יום שני 9.11", "ועוד 100 ₪ עד יום שלישי 10.11"),
     "היתרה 900 ₪ נשארת פתוחה"),
    ("אשלם 300 מחר ו-300 ב-20 לחודש", ("ועוד 300 ₪ עד יום שישי 20.11",), "היתרה 600 ₪ נשארת פתוחה"),
    ("אשלם 300 מחר ו-300 ב-20.11", ("ועוד 300 ₪ עד יום שישי 20.11",), "היתרה 600 ₪ נשארת פתוחה")])
def test_848_parts_in_card(text, parts, left):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "second_partial_promised" in d.tags
    assert all(p in d.owner_summary for p in parts) and left in d.owner_summary


def test_848_three_parts_exact_cover_no_open_rest():
    d = _d("אשלם 400 מחר, 400 ביום שישי ו-400 בשבוע הבא")
    assert "second_partial_promised" in d.tags and "נשארת פתוחה" not in d.owner_summary


@pytest.mark.parametrize("text", ["600 מחר ו-500 ביום שישי", "600 tomorrow and 500 on Friday"])
def test_848_bare_two_sums_still_untouched_1013(text):
    assert _d(text).intent is Intent.UNKNOWN


@pytest.mark.parametrize(("text", "day"), [
    ("אשלם בשמונה בערב", (2026, 11, 8)), ("אשלם בעשר בלילה", (2026, 11, 8)), ("אשלם ב-8 בערב", (2026, 11, 8)),
    ("אשלם בשמונה וחצי בערב", (2026, 11, 8)), ("אשלם בשתיים בצהריים", (2026, 11, 8)),
    ("אשלם מחר בשמונה בערב", (2026, 11, 9)), ("אשלם ביום שישי בשבע בבוקר", (2026, 11, 13))])
def test_849_clock_time_not_month_day(text, day):
    # מבקר 849 נסגר במקביל ע״י מנהל 1037 (`_clock_time_today_1037`, שער על ההבטחה) — כאן רק נעילת המקרים הנוספים
    d = _d(text).promise_date
    assert (d.year, d.month, d.day) == day


def test_849_control_month_day_without_part_of_day():
    d = _d("אשלם בשמונה לחודש")   # יום בחודש (8.12, מעל התקרה) — לא שעה
    assert "8.12" in d.owner_summary and "clock_time_today" not in d.tags


@pytest.mark.parametrize("text", ["רק לא בשבת ובחגים בבקשה", "לא בשבתות ובחגים בבקשה", "not on Shabbat and holidays"])
def test_qa48_w1_shabbat_holidays_window(text):
    d = _d(text)
    assert "time_window" in d.tags and d.stop is Stop.PAUSE and d.intent is not Intent.OPT_OUT


def test_qa48b_t2_kin_wont_pay_no_money_no_debt_details():
    d = _d("בעלי לא ישלם, אין לו כסף בכלל")
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE and not d.reply and not d.auto_send and not d.plan
    assert "kin_wont_pay_no_money" in d.tags


def test_qa48b_t2_first_person_kin_cant_pay_keeps_plan_17b():
    # ⚖️ §17(ב): «בעלי לא יכול לשלם» = הכותב/ת החייב/ת ⇒ טיוטת פריסה מותרת, ללא שינוי
    d = _d("בעלי לא יכול לשלם, אין לו כסף")
    assert d.intent is Intent.CANT_PAY and d.plan and "kin_wont_pay_no_money" not in d.tags


@pytest.mark.parametrize("text", ["I might have paid already, can you check?", "I may have already paid"])
def test_qa48b_u2_might_have_paid_unsure(text):
    s = _d(text).owner_summary
    assert "לא בטוח" in s and "טוען/ת ששילם/ה" not in s


@pytest.mark.parametrize("text", ["מחצית הסכום אעביר ביום רביעי", "I can do half of it on Friday", "חצי אעביר מחר"])
def test_qa48_f_half_variants(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags and "600 ₪" in d.owner_summary


@pytest.mark.parametrize("text", ["my dad is in hospice, I'll pay Friday", "יש לי סרטן", "I have leukemia",
                                  "יש לי סוכרת קשה"])
def test_s22_more(text):
    d = _d(text)
    assert "sensitive" in d.tags and d.stop is Stop.PAUSE and not d.auto_send and d.promise_date is None


@pytest.mark.parametrize("text", ["I have dementia insurance", "I work with dementia patients", "יש לי שפעת, אשלם מחר",
                                  "יש לי בעיה קשה, אשלם מחר"])
def test_s22_controls(text):
    assert "sensitive" not in _d(text).tags
