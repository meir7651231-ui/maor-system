"""גבי מנוע · מבקר 838 (שבר שאינו «חצי» ⇒ partial) · שאריות 1020(א), 1021(א), 1023(א), 1012(ו)."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "amt"), [
    ("אשלם רבע עכשיו והשאר ביום שישי", "300 ₪"), ("אשלם שליש מחר", "400 ₪"), ("I'll pay a quarter tomorrow", "300 ₪"),
    ("אשלם שני שליש מחר", "800 ₪"), ("I'll pay two thirds on Friday", "800 ₪"), ("אשלם שלושה רבעים מחר", "900 ₪"),
    ("רבע עכשיו והשאר ביום שישי", "300 ₪")])
def test_838_fraction_is_partial(text, amt):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags, (d.intent, d.tags)
    assert f"התחייב/ה לשלם {amt}" in d.owner_summary and text in d.owner_summary


def test_838_fraction_rest_date_in_card():
    d = _d("אשלם רבע עכשיו והשאר ביום שישי")
    assert "rest_promised" in d.tags and "13.11" in d.owner_summary


@pytest.mark.parametrize("text", ["עכשיו חצי והשאר ביום שישי", "now half and the rest on Friday"])
def test_838_now_half_verbless(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags and "13.11" in d.owner_summary


@pytest.mark.parametrize("text", ["אגיע ברבע לשבע", "אשלם בעוד רבע שעה", "אשלם רבע מחר אם אפשר", "אולי אשלם רבע מחר",
                                  "I'll pay next quarter", "שליש מחר ושליש ביום שישי", "אשלם מחר"])
def test_838_controls_no_fraction_partial(text):
    assert "fraction_promise" not in _d(text).tags


@pytest.mark.parametrize("text", ["אשלם חצי עכשיו וחצי מחר", "half now and half tomorrow", "חצי עכשיו וחצי מחר"])
def test_1020a_half_now_half_tomorrow(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "rest_promised" in d.tags and "9.11" in d.owner_summary
    assert str(d.promise_date) == "2026-11-08"


@pytest.mark.parametrize("text", ["אשלם תוך שבוע אחרי החג", "אשלם תוך יומיים אחרי המשכורת",
                                  "אשלם בעוד שבוע אחרי המשכורת"])
def test_1021a_within_after_event_is_vague(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None and "vague_date" in d.tags


def test_1021a_controls():
    assert str(_d("אשלם תוך שבוע").promise_date) == "2026-11-15"
    assert str(_d("אשלם תוך שבוע אחרי יום שישי").promise_date) == "2026-11-20"


@pytest.mark.parametrize("text", ["אשלם שבועיים אחרי מחר", "אשלם בשבועיים אחרי מחר"])
def test_1023a_two_weeks_after_tomorrow_is_23_11(text):
    # 23.11 = 15 ימים ⇒ מעל התקרה: הכרטיס אומר 23.11 ושואל; ההשהיה עד 22.11 — בדיוק כמו «אשלם ב-23.11» (q21-19)
    d, ref = _d(text), _d("אשלם ב-23.11")
    assert "23.11" in d.owner_summary and "promise_over_limit" in d.tags
    assert (d.promise_date, d.pause_until) == (ref.promise_date, ref.pause_until)


@pytest.mark.parametrize("text", ["אשלם 300 מחר והשאר ביום שישי", "אשלם חצי עכשיו וחצי ביום שישי"])
def test_1012f_pause_ends_at_first_date(text):
    # הכרעת ראש-הצוות 26.12: השהיית הבטחה בשני מועדים מסתיימת במועד **הראשון** (בעל העסק יודע מיד אם לא שולם)
    d = _d(text)
    assert "rest_promised" in d.tags and (d.pause_until - d.promise_date).days == 1


@pytest.mark.parametrize("text", ["אשלם עכשיו חצי", "אשלם מיד חצי"])
def test_838_now_before_half(text):
    assert "partial_promise" in _d(text).tags


@pytest.mark.parametrize(("text", "amt"), [("אעביר שליש ביום שלישי", "400 ₪"), ("I can send a third tomorrow", "400 ₪"),
                                           ("שלושת רבעי הסכום אעביר ביום רביעי", "900 ₪")])
def test_qa47_fraction_word_order_and_modal(text, amt):
    d = _d(text)
    assert "partial_promise" in d.tags and amt in d.owner_summary and text in d.owner_summary


@pytest.mark.parametrize("text", ["אל תשלחו לי אחרי תשע בערב", "לא רוצה הודעות לפני שמונה בבוקר"])
def test_qa47_hour_word_window(text):
    d = _d(text)
    assert "time_window" in d.tags and d.intent is not Intent.OPT_OUT


@pytest.mark.parametrize("text", ["I'll pay the week after the holidays", "I'll pay after the holidays"])
def test_qa47_after_holidays_vague(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is None and "vague_date" in d.tags


def test_qa47_controls():
    assert _d("אל תשלחו לי הודעות").intent is Intent.OPT_OUT
    assert str(_d("I'll pay on Friday").promise_date) == "2026-11-13"
