"""גבי מנוע (Grok 21.12): QA #35 (הכללת 620) + משפט §6 (621) + מבקר 719–729 — מקרי-גבול מעבר לבדיקות המבקר.

- 620 מוכלל: «rather be dead/die than <כל פועל>», «עדיף שאמות מאשר…» ⇒ ער״ן + השהיה. הגזמות ובקשות רגילות — לא.
- 621: «everyone would be better off without me», «I'd rather not exist», «כולם יהיו טוב יותר בלעדיי» ⇒ ער״ן.
- 727: גוף ראשון («I changed my number», «אני כבר לא משתמשת…») — לא «מספר שגוי».
- 728: «אחותי תשלם מחר» (החייבת מוסרת) — עדיין הבטחה.
- 722: «I overpaid» בלי סכום ⇒ overpaid_claim בלי סכום מנוחש.
- 719: «دفعت ٣٠٠» (אותיות ערביות) — נשאר ערבית.
"""
from __future__ import annotations

import pytest

from app.conversation import CRISIS_TAG, Escalation, Intent, Stop, detect, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("t", ["rather be dead than deal with this debt", "I'd rather die than call you back",
                               "honestly I'd rather be dead than keep getting these", "עדיף שאמות מאשר לשלם לכם",
                               "everyone would be better off without me", "my family would be better off without me",
                               "I'd rather not exist", "כולם יהיו טוב יותר בלעדיי", "עדיף לי לא להיות בחיים"])
def test_crisis_generalized(t):
    d = _d(t)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE), (t, d.tags)
    assert CRISIS_TAG in d.tags, t


@pytest.mark.parametrize("t", ["I would rather die laughing", "I'd rather not pay now", "I'd rather pay by card",
                               "we would be better off without the late fee", "שהאדמה תבלע אותי",
                               "עדיף לי לשלם מחר", "I'd rather be done with this today"])
def test_not_crisis(t):
    assert CRISIS_TAG not in _d(t).tags, t


@pytest.mark.parametrize("t", ["I changed my number", "אני כבר לא משתמשת במספר הזה", "we changed our number"])
def test_727_first_person_not_wrong_person(t):
    assert "wrong_person" not in [i.value for i in detect(t)], t


def test_728_debtor_relays_own_sister_still_promise():
    d = _d("אחותי תשלם מחר")
    assert d.intent == Intent.PROMISE and "kin_relayed_promise" not in d.tags


def test_728_kin_card_has_date_and_no_reply():
    d = _d("אני הבת של דנה, היא תשלם ביום שישי")
    assert d.promise_date is None and d.reply is None and "kin_relayed_promise" in d.tags
    assert "13.11" in (d.owner_summary or "")


def test_722_bare_overpaid_no_amount():
    d = _d("I overpaid")
    assert "overpaid_claim" in d.tags and d.paid_agorot is None and "partial" not in d.tags


def test_719_arabic_letters_stay_arabic():
    assert _d("دفعت ٣٠٠").paid_agorot is None


@pytest.mark.parametrize("t,amt", [("I paid ٣٠٠", 30000), ("I paid ۱۲۰۰", 120000)])
def test_719_digits_only(t, amt):
    assert _d(t).paid_agorot == amt
