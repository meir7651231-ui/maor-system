"""מנהל 1059 · 🔴 QA53 (סט עיוור #53) — ⚖️ משפט 27.12 §26 + §24 (`team/legal-rulings-2026-12-27.md`).

§26 זוהה בקרוב/ה בודד/ת בכינוי שייכות + «ישלם / pay / transfer».
«her husband will send 300 tomorrow» / «someone from her family will pay on her behalf tomorrow» /
«הבת של רונית תעביר מחר» נרשמו «התחייב/ה» + «תודה רונית!» + קישור תשלום לכותב/ת;
«הילדים שלה יסדרו את זה ביום ראשון» / «רונית לא סירבה, היא פשוט תשלם ביום שלישי» היו UNKNOWN בלי השהיה;
«הם ישלמו לכם בסוף החודש» ⇒ «התחייב/ה».
עכשיו: השהיה עד הכרעת בעל העסק, בלי מענה, כרטיס «צד שלישי כתב/ה ש…».
"""
import re

import pytest

from app.conversation import THIRD_PROMISE_TAG_1050, Intent, State, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|תשלומים|installments?|https?://|/p/", re.I)


def _d(text, name="רונית לוי"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


def _assert_third(d):
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.PAUSE and d.pause_until is None and not d.auto_send
    assert d.promise_date is None and d.promised_agorot is None and d.next_state is State.AWAITING_OWNER
    assert THIRD_PROMISE_TAG_1050 in d.tags
    assert d.reply is None            # בלי «תודה רונית!» ובלי קישור תשלום לכותב/ת
    assert "צד שלישי כתב/ה ש" in d.owner_summary and "התחייב/ה" not in d.owner_summary


@pytest.mark.parametrize("text", [
    "her husband will send 300 tomorrow",                          # QA53 A2
    "someone from her family will pay on her behalf tomorrow",     # QA53 A7
    "הבת של רונית תעביר מחר",                                       # QA53 A10
    "הילדים שלה יסדרו את זה ביום ראשון",                            # QA53 A6
    "בעלה ישלח 300 מחר",
    "אמא שלה תשלח 300 ש\"ח ביום חמישי",
    "הילדים שלה ישלמו ביום ראשון",
    "האחים שלו יעבירו מחר",
    "מישהו מהמשפחה שלה ישלם מחר",
    "קרוב משפחה שלה ישלם ביום שלישי",
    "הבעל של רונית ישלם מחר",
    "אמא של רונית לוי תעביר ביום רביעי",
    "הבן של גברת לוי ישלם מחר",
    "Ronit's husband will pay tomorrow",
    "Ronit's kids will transfer it on Friday",
    "her kids will pay on Monday",
    "her children are going to pay tomorrow",
    "a relative of hers will pay tomorrow",
    "one of her kids will pay on Friday",
    "her company will pay on Thursday",
    "his brother will just pay tomorrow",
    "הבעל שלה פשוט ישלם מחר",
])
def test_wider_kin_subject_with_date_pauses(text):
    d = _d(text)
    _assert_third(d)
    assert "שקרוב/ה של רונית לוי ישלם/תשלם עד " in d.owner_summary
    assert not DEBT_DETAILS.search(d.owner_summary.split('"')[0])   # הסכום שנמסר לא נרשם כהתחייבות חלקית


@pytest.mark.parametrize("text", ["הילדים שלה ישלמו", "her kids will pay", "הבת של רונית תשלם.",
                                  "Ronit's husband will pay"])
def test_wider_kin_subject_without_date_pauses(text):
    d = _d(text)
    _assert_third(d)
    assert "שקרוב/ה של רונית לוי ישלם/תשלם (בלי מועד)" in d.owner_summary


@pytest.mark.parametrize("text", [
    "רונית לא סירבה, היא פשוט תשלם ביום שלישי",      # QA53 A8
    "רונית לא סירבה, היא תשלם ביום שלישי",
    "היא פשוט תשלם ביום שלישי",
    "הוא רק ישלם מחר",
    "she will just pay on Friday",
    "she'll definitely pay tomorrow",
    "Ronit didn't say no, she'll pay Friday",
])
def test_adverb_and_late_clause_about_debtor_pauses(text):
    d = _d(text)
    _assert_third(d)
    assert "שרונית לוי ישלם/תשלם עד " in d.owner_summary


def test_over_limit_date_is_the_stated_date_not_the_capped_one():
    d = _d("הם ישלמו לכם בסוף החודש")      # QA53 A5 — «הם» עמום; §24 ספק ⇒ כיוון המגן
    _assert_third(d)
    assert "30.11" in d.owner_summary and "22.11" not in d.owner_summary and "promise_over_limit" not in d.tags


@pytest.mark.parametrize("text", [
    "הבת של דנה תעביר מחר",                 # שם שאינו שם החייב/ת ⇒ לא נוגעים (כמו קודם)
    "Dana's husband will pay tomorrow",
])
def test_other_name_is_untouched(text):
    assert THIRD_PROMISE_TAG_1050 not in _d(text).tags


@pytest.mark.parametrize("text", [
    "היא תשלח את המסמך מחר",
    "הילדים שלה יסדרו את המסמכים ביום ראשון",
    "her husband will send the documents tomorrow",
    "הילדים שלה ישלמו ביום ראשון?",
])
def test_documents_and_questions_are_not_payment_cards(text):
    d = _d(text)
    assert THIRD_PROMISE_TAG_1050 not in d.tags and d.intent is not Intent.PROMISE


@pytest.mark.parametrize("text", [
    "הילדים שלי ישלמו ביום ראשון", "my kids will pay on Monday", "אני פשוט אשלם ביום שלישי", "I'll just pay tomorrow",
    "הבת שלי תעביר מחר", "אשלח 300 מחר", "I'll send 300 tomorrow", "אסדר את זה ביום ראשון",
    "someone from my family will pay tomorrow",
])
def test_first_person_is_untouched(text):
    assert THIRD_PROMISE_TAG_1050 not in _d(text).tags
