"""מנהל 1050 · ⚖️ משפט 27.12 §25.1 + §25.3 + §26 (`team/legal-rulings-2026-12-27.md`).

§26: «היא תשלם ביום שישי» / «הוא ישלם מחר» היו UNKNOWN בלי השהיה; «she'll pay Friday» נרשם «דנה התחייב/ה לשלם» עם
«תודה דנה!» + קישור תשלום. עכשיו: השהיה עד הכרעת בעל העסק, בלי מענה, בלי הבטחה רשומה, כרטיס «צד שלישי כתב/ה ש…».
§25.1: «היא לא תשלם אם לא תשלחו חשבונית» ⇒ היה COPY_REQUEST בלי השהיה + «נשלח לכם שוב את חשבונית 1001».
§25.3: הכרטיס לא «ייתכן שכבר שילם/ה» / «חולק/ת על החוב» על סירוב מותנה בגוף שלישי.
"""
import re

import pytest

from app.conversation import (
    COPY_IN_REFUSAL_TAG_1043,
    THIRD_PROMISE_TAG_1050,
    THIRD_REFUSAL_TAG_1008,
    Intent,
    State,
    Stop,
    respond,
)
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(text, name="דנה כהן"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


@pytest.mark.parametrize(("text", "when"), [
    ("היא תשלם ביום שישי", "13.11"),
    ("הוא ישלם מחר", "9.11"),
    ("הם ישלמו בשבוע הבא", "19.11"),
    ("היי, היא תשלם מחר", "9.11"),
    ("הוא ישלם 300 מחר", "9.11"),
    ("she'll pay Friday", "13.11"),
    ("he will pay tomorrow", "9.11"),
    ("they are going to pay on Monday", "9.11"),
])
def test_s26_third_person_date_pauses_without_promise(text, when):
    d = _d(text)
    assert d.stop is Stop.PAUSE and d.pause_until is None and not d.auto_send, (d.intent, d.stop, d.pause_until)
    assert d.intent is Intent.UNKNOWN and d.promise_date is None and d.promised_agorot is None
    assert d.next_state is State.AWAITING_OWNER and THIRD_PROMISE_TAG_1050 in d.tags
    assert d.reply is None   # אין «תודה דנה!» ואין קישור / סכום לכותב/ת
    s = d.owner_summary
    assert s.startswith("צד שלישי כתב/ה שדנה כהן ישלם/תשלם עד ") and when in s, s
    assert "התחייב" not in s and "לא נרשמה הבטחה" in s and text in s


def test_s26_latin_name_gets_hyphen():
    assert "ש-Dana Cohen ישלם/תשלם" in _d("she'll pay Friday", name="Dana Cohen").owner_summary


@pytest.mark.parametrize("text", [
    "אשתי תשלם ביום שישי",            # קרוב/ה בגוף ראשון ⇒ הבטחה (§26, §21 (ב))
    "בעלי ישלם מחר",
    "my husband will pay Friday",
    "אשלם ביום שישי",
    "I'll pay Friday",
])
def test_s26_first_person_stays_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None and THIRD_PROMISE_TAG_1050 not in d.tags


@pytest.mark.parametrize("text", [
    "הוא ישלם לי מחר",                # «לי» — הכותב/ת מדבר/ת על מי שחייב/ת לו/לה
    "היא תשלם מחר?",                  # שאלה
    "היא תשלם",                       # בלי מועד (שארית 1050 א)
    "הוא ישלם מחר בבוקר ואז אני אעביר",
    "היא לא תשלם",                    # סירוב — מסלול §23
])
def test_s26_out_of_frame_untouched(text):
    assert THIRD_PROMISE_TAG_1050 not in _d(text).tags


@pytest.mark.parametrize("text", [
    "היא לא תשלם אם לא תשלחו חשבונית",
    "הוא לא ישלם אם לא תשלחו פירוט",
    "she won't pay if you don't send an invoice",
    "he won't pay if you do not send a new invoice",
])
def test_s25_1_if_not_condition_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send, (d.intent, d.stop)
    assert THIRD_REFUSAL_TAG_1008 in d.tags
    assert "1001" not in (d.reply or "") and not DEBT_DETAILS.search((d.reply or "").split(":", 1)[-1]), d.reply
    assert "צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם" in d.owner_summary


def test_s25_1_hebrew_copy_tag():
    assert COPY_IN_REFUSAL_TAG_1043 in _d("היא לא תשלם אם לא תשלחו חשבונית").tags


@pytest.mark.parametrize("text", ["תשלחו לי שוב את החשבונית", "אם לא תשלחו חשבונית לא אשלם"])
def test_s25_first_person_not_third_party(text):
    assert THIRD_REFUSAL_TAG_1008 not in _d(text).tags


def test_s25_3_receipt_card_and_reply():
    d = _d("הם לא ישלמו עד שתשלחו קבלה")
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.PAUSE and "receipt_request" in d.tags   # נעילת 1043
    s = d.owner_summary
    assert "ייתכן שכבר שילם" not in s and s.startswith("צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם עד שתישלח קבלה"), s
    assert "התזכורות הושהו" in s
    assert "קבלה" not in (d.reply or "") and "נבדוק את התשלום" not in (d.reply or ""), d.reply


@pytest.mark.parametrize("text", ["שילמתי, תשלחו קבלה", "אפשר קבלה בבקשה"])
def test_s25_3_ordinary_receipt_request_unchanged(text):
    d = _d(text)
    assert THIRD_REFUSAL_TAG_1008 not in d.tags and "צד שלישי" not in d.owner_summary


@pytest.mark.parametrize("text", [
    "they won't pay until you send a detailed invoice",
    "she will never pay unless you fix the invoice",
])
def test_s25_3_english_card_is_third_party_not_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE
    assert "חולק/ת על החוב" not in d.owner_summary and "צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם" in d.owner_summary
