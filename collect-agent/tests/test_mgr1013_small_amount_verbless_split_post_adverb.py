"""מנהל 1013 · מבקר 828 + QA46 T2 + QA46 R4 (שלושתם 🟠).

(1) 828: סכום דו-ספרתי **אחרי** המועד — «אשלם לך מחר 50» ⇒ partial_promise (היה: הבטחה כאילו על כל היתרה);
    «אשלח לך מחר 80» ⇒ הבטחה (היה UNKNOWN). 10–31 בלי מטבע ו-«ביום שישי 13» נשארים בלי סימון (יום בחודש / שעה).
(2) QA46 T2: שני מועדים בלי פועל — «חצי ביום שני וחצי ביום חמישי» ⇒ הבטחה + rest_promised (היה UNKNOWN).
(3) QA46 R4: תואר אחרי הפועל — «היא מסרבת בתוקף לשלם לכם» ⇒ DISPUTE (היה UNKNOWN).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


# ---------- (1) 828 ----------
@pytest.mark.parametrize("text", [
    "אשלם לך מחר 50", "אעביר לך מחר 50", "אשלם לך מחר 99", "אשלם לך מחר 50 שקל", "אשלם לך מחרתיים 45",
    "אשלם לך ביום שישי 13 שקל", "אשלם לך מחר 15 ₪", "אשלח לך מחר 80", "אשלח מחר 80", "נשלח לכם היום 75.",
    "אשלם לך מחר 300.",
])
def test_small_amount_after_date_is_partial(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None, (d.intent, d.tags)
    assert "partial_promise" in d.tags, d.tags


@pytest.mark.parametrize("text", [
    "אשלם לך מחר 15", "אשלם לך ביום שישי 13", "אשלם לך ביום שישי 50", "אשלם לך מחר 1,200"])
def test_date_like_number_or_full_amount_not_partial(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "partial_promise" not in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלח לך מחר 15", "אשלח לך מחר 80 חולצות", "אשלח לך מחר 80?", "לא אשלח לך מחר 80"])
def test_send_small_not_promise(text):
    assert _d(text).intent is not Intent.PROMISE


# ---------- (2) QA46 T2 ----------
@pytest.mark.parametrize("text", [
    "חצי ביום שני וחצי ביום חמישי", "חצי מחר וחצי ביום שישי", "600 מחר ו-600 ביום שישי", "600 מחר, 600 ביום שישי",
    "400 מחר והשאר ב-20 לחודש", "300 ₪ מחר והיתרה ביום שישי.", "half on Monday and half on Thursday",
    "600 tomorrow and the rest on Friday", "300 tomorrow and 900 on Friday",
])
def test_verbless_split_is_promise_with_rest_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None, (d.intent, d.tags)
    # התג verbless_split_promise לא נדרש: חלק מהניסוחים נתפסים קודם בשער של גבי מנוע (5b50aaad), שמוזג במקביל
    assert {"partial_promise", "rest_promised"} <= set(d.tags), d.tags
    assert text.rstrip(".")[:20] in (d.owner_summary or ""), d.owner_summary


@pytest.mark.parametrize("text", [
    "600 מחר ו-500 ביום שישי",            # לא משלים ליתרה
    "חצי מחר וחצי אולי ביום שישי",        # היסוס
    "חצי מחר וחצי ביום שישי?",            # שאלה
    "חצי ביום שישי וחצי מחר",             # המועד השני לא מאוחר מהראשון
    "600 מחר ו-600",                      # בלי מועד שני
    "חצי מחר",                            # חלק אחד
    "600 tomorrow and 500 on Friday",
    "600 מחר ו-600 ביום שישי, החשבונית שגויה",
])
def test_verbless_split_untouched(text):
    d = _d(text)
    assert "verbless_split_promise" not in d.tags and d.intent is not Intent.PROMISE, (d.intent, d.tags)


def test_verbless_half_odd_debt_untouched():
    assert "verbless_split_promise" not in _d("חצי מחר וחצי ביום שישי", total=120001).tags


# ---------- (3) QA46 R4 ----------
@pytest.mark.parametrize("text", [
    "היא מסרבת בתוקף לשלם לכם", "היא מסרבת בתוקף לשלם", "בעלי מסרב לחלוטין לשלם", "הוא מסרב בכל תוקף לשלם על זה",
    "he refuses flatly to pay", "she refuses absolutely to pay for it",
])
def test_refusal_with_adverb_after_verb(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and "third_person_refusal" in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["היא לא מסרבת בתוקף לשלם", "היא מסרבת בתוקף לשלם?", "היא מסרבת בתוקף לשלם עד שתתקנו"])
def test_refusal_post_adverb_untouched(text):
    assert "third_person_refusal" not in _d(text).tags
