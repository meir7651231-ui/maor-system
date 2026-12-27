"""גבי מנוע 27.12 · QA49 A1/B2/R4 · מבקר 859 (סכום אחרי הקצב) · הכרעת ראש-הצוות «בשמונה בערב» = חלון ·
משפט §23/§24 (מומלץ)."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, name="דנה כהן"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות בשמונה בערב", "אל תשלחו לי הודעות ב-8 בערב",
                                  "לא רוצה הודעות בשמונה בערב", "אל תשלחו לי בשמונה בערב"])
def test_clock_hour_window_not_removal(text):
    d = _d(text)
    assert d.intent is not Intent.OPT_OUT and d.stop is Stop.PAUSE and "time_window" in d.tags


@pytest.mark.parametrize("text", ["אל תשלחו לי הודעות בשמונה בערב ובכלל", "אל תשלחו לי הודעות"])
def test_clock_hour_window_controls_removal(text):
    assert _d(text).intent is Intent.OPT_OUT


@pytest.mark.parametrize("text", ["חצי מהסכום היום והחצי השני מחר", "אשלם חצי מהסכום היום והחצי השני מחר",
                                  "חצי היום והחצי השני מחר"])
def test_qa49_a1_second_half(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "rest_promised" in d.tags
    assert "8.11" in d.owner_summary and "9.11" in d.owner_summary


def test_qa49_a1_hedge_untouched():
    assert _d("חצי מהסכום היום והחצי השני אולי מחר").intent is Intent.UNKNOWN


@pytest.mark.parametrize("text", ["I'll pay Thursday the same way I paid before",
                                  "I'll pay Thursday the same way as I paid last time"])
def test_qa49_b2_same_way_as_before(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "12.11" in d.owner_summary and "promise_like_before" in d.tags


def test_qa49_b2_control_paid_claim():
    assert _d("I paid the same way I paid before").intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["אפשר 60 בכל שבוע?", "אפשר 300 לחודש?"])
def test_qa49_r4_amount_cadence_question(text):
    assert _d(text).intent is Intent.PLAN_REQUEST


@pytest.mark.parametrize(("text", "amt"), [("אשלם חודשי 300", "300"), ("I'll pay every month 300", "300"),
                                           ("אשלם כל חודש 200", "200")])
def test_859_extras_plan_with_amount(text, amt):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and f"של {amt} ₪" in d.owner_summary


def test_859_weekly_after_cadence_is_plan():
    assert _d("אשלם כל שבוע 100").intent is Intent.PLAN_REQUEST


@pytest.mark.parametrize("text", ["אשלם כל חודש 15 לחודש", "אשלם כל חודש ב-10 לחודש"])
def test_859_day_of_month_not_amount(text):
    s = _d(text).owner_summary
    assert "80 תשלומים" not in s and "של 15 ₪" not in s and "של 10 ₪" not in s


def test_s23_en_kin_never_pay_like_hebrew():
    d = _d("my husband will never pay this")
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send


@pytest.mark.parametrize("text,name", [("יוסי לא יכול לשלם", "יוסי"), ("Yossi can't afford it", "Yossi")])
def test_s24_other_name_card_note(text, name):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.plan
    assert f"הזכיר/ה את \"{name}\" — לוודא מי משלם לפני אישור" in d.owner_summary


def test_s24_debtor_name_still_third_party():
    d = _d("יוסי לא יכול לשלם", name="יוסף לוי")
    assert "third_party_cant_pay" in d.tags and "לוודא מי משלם" not in (d.owner_summary or "")


def test_s24_first_person_no_note():
    assert "לוודא מי משלם" not in _d("אני לא יכולה לשלם").owner_summary


def test_qa50_a1_number_word_duration_amount():
    d = _d("אשלם בעוד ארבעה ימים 250 שקל")
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags and "250" in d.owner_summary


@pytest.mark.parametrize("text", ["גילו לי גידול בשבוע שעבר", "מצאו לי גידול"])
def test_qa50_s5_found_tumor_alone_pauses(text):
    d = _d(text)
    assert "sensitive" in d.tags and d.stop is Stop.PAUSE and not d.auto_send
