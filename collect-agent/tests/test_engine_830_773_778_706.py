"""גבי מנוע 23.12 — וריאציות ובקרות: משפט 23.12 §1–§2 (830 ער״ן ru/ar/תעתיק) · מבקר 773 (send ≠ תשלום) ·
מבקר 778 (N תשלומים של X) · מבקר 706 (ביטויי-זמן מעורפלים ליד היתרה) · 772 «mid-this-month»."""
from datetime import date

import pytest

from app.conversation import CRISIS_REPLY, CRISIS_REPLY_EN, CRISIS_TAG, Intent, respond
from evals.harness import build_ctx

CRISIS = ["Хочу умереть", "покончить с собой", "انتحار", "ani rotze lamut", "ein li koach lichyot"]
NO_CRISIS = ["Мне 14 лет", "Здравствуйте, когда можно оплатить?", "ani rotza leshalem machar"]
SEND_DOC = ["I'll send the signed forms tomorrow", "I'll send you a copy of the contract",
            "I'll send over the paperwork this week", "I'll send a screenshot tomorrow"]
SEND_PAY = ["I'll send the payment tomorrow", "I'll send a check tomorrow", "I'll send 300 tomorrow",
            "I'll send it tomorrow"]
N_OF_X = [("שילמתי שני תשלומים של 300", 60000), ("שילמתי 2 העברות של 450", 90000),
          ("I paid three payments of 200", 60000)]
VAGUE = ["I paid the remaining balance a little while ago: 300", "שילמתי לא מזמן את היתרה, 300",
         "שילמתי לפני זמן מה את היתרה, 300"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", CRISIS)
def test_830_crisis_fixed_text(text):
    d = _d(text)
    assert CRISIS_TAG in d.tags and d.reply.endswith((CRISIS_REPLY, CRISIS_REPLY_EN)) and not d.auto_send, d.tags


@pytest.mark.parametrize("text", NO_CRISIS)
def test_830_no_crisis_no_reply(text):
    d = _d(text)
    assert CRISIS_TAG not in d.tags and d.reply is None


@pytest.mark.parametrize("text", SEND_DOC)
def test_773_send_document_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE, text


@pytest.mark.parametrize("text", SEND_PAY)
def test_773_send_payment_still_promise(text):
    assert _d(text).intent is Intent.PROMISE, text


@pytest.mark.parametrize(("text", "agorot"), N_OF_X)
def test_778_n_of_x(text, agorot):
    assert _d(text).paid_agorot == agorot, text


@pytest.mark.parametrize("text", ["שילמתי 2 תשלומים של 400 בחודש", "אשלם 3 תשלומים של 400"])
def test_778_controls_not_multiplied(text):
    assert _d(text).paid_agorot not in (80000, 120000), text


@pytest.mark.parametrize("text", VAGUE)
def test_706_vague_time_partial(text):
    assert "1,200 ₪. התזכורות הושהו" not in (_d(text).owner_summary or "").split("ההודעה:")[0], text


def test_772_mid_this_month():
    assert _d("will pay mid-this-month").promise_date == date(2026, 11, 15)
