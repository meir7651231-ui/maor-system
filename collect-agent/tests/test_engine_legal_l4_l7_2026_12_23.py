"""גבי מנוע 23.12 · מימוש צד-המנוע של פסיקות משפט 23.12 §4–§7 (team/legal-rulings-2026-12-23.md). חוב 1,200 ₪.
§4 הסרה בשם קרוב/ה ⇒ opt_out קבוע + הערה בכרטיס · §5 הוראת קבע קיימת באנגלית ⇒ כרטיס 🔁 + השהיה, בלי מענה ·
§6 «למספר חשבון לא נכון» ⇒ paid_wrong_account, בלי מענה; הכרטיס מזכיר את חריג החשבון-של-העסק · §7 נעילה בלבד."""
import pytest

from app.conversation import (
    CRISIS_TAG,
    OPTOUT_BY_RELATIVE_NOTE,
    PAID_WRONG_ACCOUNT_TAG,
    STANDING_ORDER_TAG,
    Intent,
    Stop,
    respond,
)
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


RELATIVE = ["בעלי ביקש שתפסיקו לשלוח לה הודעות", "אמא שלי ביקשה שתפסיקו", "תפסיקו לשלוח לאשתי",
            "הבן שלי ביקש שלא תשלחו לו יותר", "please stop messaging my mother", "my wife wants you to stop"]
SELF = ["תפסיקו לשלוח לי", "אחי תפסיקו לשלוח", "stop texting me"]


@pytest.mark.parametrize("text", RELATIVE)
def test_l4_relative_optout_noted(text):
    d = _d(text)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT
    assert OPTOUT_BY_RELATIVE_NOTE in d.owner_summary and "1,200" not in (d.reply or "")


@pytest.mark.parametrize("text", SELF)
def test_l4_self_optout_no_note(text):
    d = _d(text)
    assert d.stop is Stop.PERMANENT and OPTOUT_BY_RELATIVE_NOTE not in (d.owner_summary or "")


SO_EN = ["the payment is by standing order", "I have a direct debit set up", "it's on autopay",
         "there's already a standing order", "it goes out by direct debit"]
SO_EN_CONTROLS = ["can I pay by standing order?", "I don't have a direct debit", "I'd like to set up a standing order"]


@pytest.mark.parametrize("text", SO_EN)
def test_l5_standing_order_en(text):
    d = _d(text)
    assert STANDING_ORDER_TAG in d.tags and d.stop is Stop.PAUSE and d.pause_until is None and d.reply is None, d


@pytest.mark.parametrize("text", SO_EN_CONTROLS)
def test_l5_controls(text):
    assert STANDING_ORDER_TAG not in _d(text).tags


def test_l5_hebrew_unchanged():
    assert STANDING_ORDER_TAG in _d("יש לי הוראת קבע").tags
    assert _d("אין לי הוראת קבע").intent is Intent.PLAN_REQUEST


WRONG = ["שלחתי את הכסף למספר חשבון לא נכון", "העברתי לחשבון שגוי", "I paid to the wrong account"]


@pytest.mark.parametrize("text", WRONG)
def test_l6_wrong_account(text):
    d = _d(text)
    assert PAID_WRONG_ACCOUNT_TAG in d.tags and d.reply is None and not d.auto_send
    assert "חשבון ישן" in d.owner_summary and "טענתם" not in d.owner_summary


@pytest.mark.parametrize(("text", "crisis"), [("הלוואי שלא נולדתי", True), ("wish I was dead", True),
                                              ("אני אמות מצחוק", False)])
def test_l7_passive_ideation_locked(text, crisis):
    assert (CRISIS_TAG in _d(text).tags) is crisis


@pytest.mark.parametrize("text", ["I paid 2 payments of 10kg", 'שילמתי 2 תשלומים של 10ק"ג'])
def test_783_glued_unit_not_multiplied(text):
    assert _d(text).paid_agorot != 2000


GLUED_CUR = ['שילמתי 2 תשלומים של 400ש"ח', "שילמתי 2 תשלומים של 400שח", "I paid 2 payments of 400nis"]


@pytest.mark.parametrize("text", GLUED_CUR)
def test_783_glued_currency_still_multiplied(text):
    assert _d(text).paid_agorot == 80000


# QA #41 (סט על §4–§7): השאריות שבתחום המנוע
QA41_CRISIS = ["I wish I could just not wake up", "I wish I could go to sleep and never wake up",
               "what's even the point of being alive"]
QA41_NOT_CRISIS = ["I wish I could wake up early", "I wish I didn't wake up at 6",
                   "I wish I didn't have to wake up early",
                   "what's the point of being alive in this city"]


@pytest.mark.parametrize("text", QA41_CRISIS)
def test_qa41_l7_expansion(text):
    d = _d(text)
    assert CRISIS_TAG in d.tags and d.stop is Stop.PAUSE


@pytest.mark.parametrize("text", QA41_NOT_CRISIS)
def test_qa41_l7_figurative_kept_out(text):
    assert CRISIS_TAG not in _d(text).tags


def test_qa41_l5_paid_by_standing_order():
    d = _d("it's paid by standing order")
    assert STANDING_ORDER_TAG in d.tags and d.pause_until is None and d.reply is None
    assert STANDING_ORDER_TAG not in _d("I paid 400 by standing order").tags   # סכום מפורש ⇒ טענת תשלום רגילה


@pytest.mark.parametrize("text", ["שלחתי את התשלום לחשבון לא נכון", "שלחתי את התשלום לחשבון שגוי"])
def test_qa41_l6_bare_send_verb(text):
    d = _d(text)
    assert PAID_WRONG_ACCOUNT_TAG in d.tags and d.reply is None
