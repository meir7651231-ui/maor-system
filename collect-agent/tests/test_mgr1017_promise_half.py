"""מנהל 1017: שארית 1012 (ב) — «אשלם חצי מחר» לבד.

היה: PROMISE בלי partial_promise — בכרטיס «התחייב/ה לשלם עד…», ובעל העסק ציפה לכל היתרה.
עכשיו: partial_promise עם חצי מהיתרה, «היתרה … נשארת פתוחה» ופעולה «לברר מתי תשולם היתרה».

הסיווג, המועד, ההשהיה והטיוטה ללקוח לא משתנים.
"""
from dataclasses import replace

import pytest

from app.conversation import Intent, OpenInvoice, _promised_half_1017, respond
from evals.harness import build_ctx

PARTIAL = "partial_promise"


def _d(text, total=120000, **kw):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text", [
    "אשלם חצי מחר",
    "אשלם מחר חצי",
    "אשלם את החצי מחר",
    "אשלם רק חצי מחר",
    "אשלם מחצית מחר",
    "אעביר חצי ביום שישי",
    "אעביר לך ביום שישי את החצי",
    "אשלם חצי מהסכום מחר",
    "נשלם חצי עד יום חמישי",
    "I'll pay half tomorrow",
    "I will send you half on friday",
])
def test_half_promise_is_partial(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert PARTIAL in d.tags
    assert d.promised_agorot == 60000
    assert "600 ₪ (חצי מתוך 1,200 ₪; היתרה 600 ₪ נשארת פתוחה)" in d.owner_summary
    assert "לברר מתי תשולם היתרה" in d.owner_actions


def test_half_without_date_still_partial():
    d = _d("אשלם חצי")
    assert d.intent == Intent.PROMISE and d.promise_date is None
    assert PARTIAL in d.tags and d.promised_agorot == 60000
    assert "אמר/ה שישלם/תשלם 600 ₪ (חצי מתוך 1,200 ₪" in d.owner_summary


def test_odd_agora_rounds_down():
    d = _d("אשלם חצי מחר", total=120051)
    assert d.promised_agorot == 60025
    assert "600.25 ₪" in d.owner_summary and "היתרה 600.26 ₪" in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם חצי מחר", "אשלם מחר חצי", "I'll pay half tomorrow", "אשלם חצי"])
def test_classification_date_pause_reply_unchanged(text):
    """רק הכרטיס משתנה: אותם intent / מועד / השהיה / טיוטה כמו ההודעה בלי «חצי»."""
    base = _d(text.replace(" חצי", "").replace(" half", ""))
    d = _d(text)
    assert (d.intent, d.promise_date, d.pause_until, d.stop, d.escalate, d.reply, d.auto_send) == \
           (base.intent, base.promise_date, base.pause_until, base.stop, base.escalate, base.reply, base.auto_send)


@pytest.mark.parametrize("text", [
    "אשלם תוך חצי שעה",                   # משך זמן
    "אשלם בעוד חצי שנה",
    "I'll pay half an hour from now",
    "אשלם לפחות חצי מחר",                 # הסכום לא ידוע
    "אשלם בערך חצי מחר",
    "אשלם חצי מחר וחצי אולי בשישי",       # שני חצאים, השני מהוסס — בעל העסק מכריע
    "אשלם חצי מחר או מחרתיים",
    "אשלם חצי מחר, בסדר?",                # שאלה
    # הוצא: מבקר 843 (גבי מנוע 26.12) — שני חלקים שאינם מכסים ⇒ partial + התשלום השני בכרטיס
    # (נבדק ב-test_engine_843_s19_leftovers)
    "אשלם מחר",
])
def test_not_flagged_as_half(text):
    d = _d(text)
    assert "חצי מתוך" not in d.owner_summary
    assert d.promised_agorot is None and PARTIAL not in d.tags


@pytest.mark.parametrize("text,agorot", [
    ("אשלם חצי אלף מחר", 50000),          # 716: «חצי אלף» = 500
    ("אשלם אלף וחצי מחר", None),
    ("אשלם 600 מחר", 60000),
])
def test_numeric_reading_wins(text, agorot):
    d = _d(text)
    assert "חצי מתוך" not in d.owner_summary
    if agorot is not None:
        assert d.promised_agorot == agorot and "(חלק מתוך 1,200 ₪" in d.owner_summary


def test_two_dated_halves_stay_1012():
    d = _d("אשלם חצי מחר וחצי ביום שישי")
    assert "rest_promised" in d.tags and d.promised_agorot == 60000
    assert "היתרה 600 ₪ הובטחה עד" in d.owner_summary and "נשארת פתוחה" not in d.owner_summary


@pytest.mark.parametrize("text,intent", [
    ("לא אשלם חצי מחר", Intent.DISPUTE),
    ("I can't pay half tomorrow", Intent.CANT_PAY),
    ("אשלם חצי מחר והשאר אחרי החג", Intent.PLAN_REQUEST),
])
def test_other_intents_untouched(text, intent):
    d = _d(text)
    assert d.intent == intent and PARTIAL not in d.tags and d.promised_agorot is None


def test_mixed_currency_debt_not_touched():
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    ctx = replace(ctx, invoices=(*ctx.invoices, OpenInvoice("1002", 20000, currency="USD")))
    assert ctx.mixed_currency
    d = respond("אשלם חצי מחר", ctx)
    assert PARTIAL not in d.tags and d.promised_agorot is None


@pytest.mark.parametrize("text,want", [
    ("אשלמ חצי מחר", True),
    ("אשלמ חצי וחצי", False),
    ("חצי מחר", False),                   # בלי פועל — של 1013 / גבי מנוע
    ("pay half price tomorrow", False),
    ("", False),
])
def test_detector(text, want):
    assert _promised_half_1017(text) is want
