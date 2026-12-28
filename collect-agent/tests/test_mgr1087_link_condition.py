"""מנהל 1087 (שארית 1086 ז): «התנאי» הוא רק הקישור / פרטי התשלום — גבי שולח אותו לבד, זה לא תנאי-לעסק.

היה לא אחיד: «אשלם אם תשלחו לי את הקישור» ⇒ הבטחה מותנית («העברנו את הבקשה לבעל העסק», בלי קישור);
«I will pay tomorrow if you send me the payment details» ⇒ מותנית, בלי מועד; «I'll pay once you send me the bank
details» ⇒ 🔴 מחלוקת. עכשיו: בלי מועד ⇒ קישור תשלום; עם מועד ⇒ הבטחה עם מועד + קישור.
"""
from dataclasses import replace as _r

import pytest

import app.conversation as conv
from app.conversation import Escalation, Intent, State, respond
from evals.harness import build_ctx


def _d(text, **kw):
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    return respond(text, _r(ctx, **kw) if kw else ctx)


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


NO_DATE = ["אשלם אם תשלחו לי את הקישור", "I'll pay once you send me the bank details", "אשלם ברגע שתשלחו לי את הפרטים",
           "I will pay once you send me the link", "אשלם אחרי שתשלחו לי פרטי בנק", "אם תשלחו לי את הקישור אשלם",
           "כשתשלחו את פרטי התשלום אשלם", "if you send me the payment details I will pay",
           "I will pay as soon as you send over the payment link", "היי, אשלם אם תשלחו לי את הלינק בבקשה",
           "when you send me the details, then I'll pay it"]


@pytest.mark.parametrize("text", NO_DATE)
def test_link_as_condition_gets_the_link(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and not _cond(d), (d.intent, d.tags)
    assert d.escalate is Escalation.NONE and d.promise_date is None
    assert "https://" in d.reply and "בעל העסק" not in d.reply
    assert "נשלח קישור" in d.owner_summary


@pytest.mark.parametrize("text,day", [
    ("I will pay tomorrow if you send me the payment details", "2026-11-09"),
    ("if you send me the payment details I will pay tomorrow", "2026-11-09"),
    ("אשלם מחר כשתשלחו את פרטי החשבון", "2026-11-09"),
    ("אם תשלחו לי את הקישור אשלם עד יום חמישי", "2026-11-12"),
    ("when you send the details I'll pay on Friday", "2026-11-13"),
    ("I will pay tomorrow once you send me the bank details", "2026-11-09"),
    ("אשלם מחר אם תשלחו לי את הקישור", "2026-11-09"),                 # נעול מ-976 — ללא שינוי
    ("I will pay tomorrow if you send me the link", "2026-11-09"),
])
def test_link_condition_with_date_is_a_dated_promise(text, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE and not _cond(d), (d.intent, d.tags)
    assert d.promise_date is not None and d.promise_date.isoformat() == day
    assert d.escalate is Escalation.NONE
    assert "https://" in d.reply and "בעל העסק" not in d.reply
    assert "התחייב" in d.owner_summary and "רק בתנאי" not in d.owner_summary


def test_card_quotes_original_message():
    assert "I will pay tomorrow if you send me the payment details" in \
        _d("I will pay tomorrow if you send me the payment details").owner_summary
    assert "אשלם אם תשלחו לי את הקישור" in _d("אשלם אם תשלחו לי את הקישור").owner_summary


# ── לא חל: תנאי אמיתי לעסק, שלילה, שאלה, סכום ──
@pytest.mark.parametrize("text", ["אשלם אם תשלחו לי את החשבונית", "אשלם אם תתקשרו אליי", "I will pay if you call me",
                                  "אם תתקשרו אליי אשלם מחר", "I will pay tomorrow if you call me"])
def test_real_business_condition_stays_conditional(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags and d.promise_date is None


@pytest.mark.parametrize("text", ["אשלם אם לא תשלחו לי את הקישור", "אשלם אם תשלחו לי את הקישור?",
                                  "אשלם 500 אם תשלחו לי את הקישור", "אשלם חצי אם תשלחו לי את הקישור",
                                  "אני לא אשלם אם תשלחו לי את הקישור", "I won't pay if you send me the link"])
def test_rule_does_not_fire(text, monkeypatch):
    got = _d(text)
    monkeypatch.setattr(conv, "_link_condition_1087", lambda text, ctx, llm, drafter, d: d)
    assert got == _d(text)                                        # זהה לתוצאה בלי הכלל
    assert got.intent is not Intent.HOW_TO_PAY or "לא" not in text


def test_far_date_keeps_over_limit_escalation():
    d = _d("אשלם בסוף החודש אם תשלחו לי את הקישור")
    assert d.intent is Intent.PROMISE and "promise_over_limit" in d.tags and d.escalate is not Escalation.NONE


def test_opted_out_untouched():
    d = _d("אשלם אם תשלחו לי את הקישור", state=State.OPTED_OUT)
    assert "https://" not in (d.reply or "")
