"""מנהל 1056 · 🔴 QA52 K1–K5 (סט עיוור #52) — ⚖️ משפט 27.12 §26 + §24 + §21 (`team/legal-rulings-2026-12-27.md`).

§26 זוהה רק ב«היא / הוא + פועל». «הבעל שלה ישלם לכם מחר» / «Ronit's going to pay you tomorrow» היו UNKNOWN בלי השהיה;
«her brother will pay on Friday» / «אמא שלה תעביר את הכסף ביום שלישי» / «they will settle it next week» נרשמו «התחייב/ה»
+ «תודה רונית!» + קישור תשלום לכותב/ת. עכשיו: השהיה עד הכרעת בעל העסק, בלי מענה, כרטיס «צד שלישי כתב/ה ש…».
"""
import re

import pytest

from app.conversation import THIRD_PROMISE_TAG_1050, Intent, State, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(text, name="רונית לוי"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


def _assert_third(d):
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.PAUSE and d.pause_until is None and not d.auto_send
    assert d.promise_date is None and d.promised_agorot is None and d.next_state is State.AWAITING_OWNER
    assert THIRD_PROMISE_TAG_1050 in d.tags
    assert d.reply is None            # בלי «תודה רונית!» ובלי קישור תשלום לכותב/ת
    assert "צד שלישי כתב/ה ש" in d.owner_summary and "התחייב/ה" not in d.owner_summary


@pytest.mark.parametrize("text", [
    "הבעל שלה ישלם לכם מחר",                 # QA52 K1
    "her brother will pay on Friday",        # QA52 K2
    "אמא שלה תעביר את הכסף ביום שלישי",      # QA52 K4
    "בעלה ישלם מחר",
    "אשתו תשלם ביום חמישי",
    "ההורים שלה ישלמו ביום ראשון",
    "אבא שלו יעביר מחר",
    "היי, אח שלה ישלם מחר",
    "his wife will pay tomorrow",
    "their parents will pay on Monday",
    "his boss will wire it on Thursday",
    "her husband is going to pay tomorrow",
])
def test_kin_of_debtor_with_date_pauses(text):
    d = _d(text)
    _assert_third(d)
    assert "שקרוב/ה של רונית לוי ישלם/תשלם עד " in d.owner_summary   # המשלם/ת הנטען/ת — קרוב/ה, לא החייב/ת
    assert "(בלי מועד)" not in d.owner_summary


@pytest.mark.parametrize("text", ["הבעל שלה ישלם", "אמא שלה תשלם.", "her brother will pay", "his wife will pay soon"])
def test_kin_of_debtor_without_date_pauses(text):
    d = _d(text)
    _assert_third(d)
    assert "שקרוב/ה של רונית לוי ישלם/תשלם (בלי מועד)" in d.owner_summary


@pytest.mark.parametrize("text", [
    "Ronit's going to pay you tomorrow",     # QA52 K3
    "Ronit's gonna pay Friday",
    "Ronit’s going to pay on Friday",
    "they will settle it next week",         # QA52 K5
    "she will settle the invoice next week",
    "he'll settle it tomorrow",
])
def test_debtor_name_going_and_settle_pause(text):
    d = _d(text)
    _assert_third(d)
    assert "שרונית לוי ישלם/תשלם עד " in d.owner_summary and "קרוב/ה" not in d.owner_summary


@pytest.mark.parametrize("text,day", [
    ("אחי ישלם לכם מחר", 9),                 # בקרת QA52: קרוב/ה בגוף ראשון ⇒ הבטחה (§21 (ב))
    ("my wife will pay on Friday", 13),
    ("בעלי ישלם מחר", 9),
    ("I'll settle it next week", 19),
])
def test_first_person_kin_still_promise(text, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None and d.promise_date.day == day
    assert THIRD_PROMISE_TAG_1050 not in d.tags


@pytest.mark.parametrize("text", [
    "her brother will pay?",                 # שאלה ⇒ המסגרת לא חלה
    "הבעל שלה ישלם?",
    "Dana's going to pay you tomorrow",      # שם שאינו שם החייב/ת (שארית 1053 (א))
    "הבעל שלה ישלם לי מחר",                  # מילת גוף ראשון
    "הבעל שלי ישלם מחר",                     # גוף ראשון — נשאר «לא זיהיתי» כמו קודם (שארית 1056 (ב))
    "Ronit's invoice is wrong",
    "her brother is nice",
])
def test_out_of_frame_untouched(text):
    assert THIRD_PROMISE_TAG_1050 not in _d(text).tags


@pytest.mark.parametrize("text", [
    "הבעל שלה ישלם לכם מחר", "her brother will pay on Friday", "they will settle it next week"])
def test_no_debt_details_leave(text):
    d = _d(text)
    assert d.reply is None and not d.plan and not d.auto_send
    for a in d.owner_actions:
        assert not DEBT_DETAILS.search(a)
