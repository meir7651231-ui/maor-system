"""מנהל 1055 · שארית 1050 (א) + (ג) — ⚖️ משפט 27.12 §26 + §25.3 (`team/legal-rulings-2026-12-27.md`).

(א) «היא תשלם» / «הוא ישלם» / «דנה תשלם» **בלי מועד** היו UNKNOWN בלי השהיה; «she'll pay» / «Dana will pay» נרשמו
«דנה אמר/ה שישלם/תשלם» + «תודה דנה! … עד איזה תאריך…?» לכותב/ת. עכשיו: השהיה עד הכרעת בעל העסק, בלי מענה, כרטיס
«צד שלישי כתב/ה ש… ישלם/תשלם (בלי מועד)».
(ג) «הם מסרבים לשלם, תשלחו קבלה» (בלי «עד ש») ⇒ הכרטיס אמר «ייתכן שכבר שילם/ה» והמענה הבטיח קבלה. עכשיו: «צד שלישי
כתב/ה ש… לא ישלם/תשלם, וביקש/ה קבלה — לא נכתב שכבר שולם» + המענה הניטרלי של סירוב.
"""
import re

import pytest

from app.conversation import THIRD_PROMISE_TAG_1050, THIRD_REFUSAL_TAG_1008, Intent, State, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(text, name="דנה כהן"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


@pytest.mark.parametrize("text", [
    "היא תשלם",
    "הוא ישלם.",
    "הם ישלמו",
    "היא תשלם בקרוב",
    "היא תשלם, אל תדאגו",
    "היי, הוא ישלם",
    "הוא ישלם 300",
    "דנה תשלם",                       # שם החייב/ת כנושא (1053 / §24)
    "היא תעביר",
    "היא תעביר לכם את הכסף",
    "she'll pay",
    "he will pay",
    "they will pay soon",
    "she is going to pay",
    "Dana will pay",
])
def test_third_person_will_pay_without_date_pauses(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.PAUSE and d.pause_until is None and not d.auto_send
    assert d.promise_date is None and d.promised_agorot is None and d.next_state is State.AWAITING_OWNER
    assert THIRD_PROMISE_TAG_1050 in d.tags and "vague_date" not in d.tags
    assert d.reply is None            # בלי «תודה דנה!» ובלי שאלת «עד מתי?» לכותב/ת
    s = d.owner_summary
    assert s.startswith("צד שלישי כתב/ה שדנה כהן ישלם/תשלם (בלי מועד): ") and text in s, s
    assert "התחייב" not in s and "אמר/ה ש" not in s and "לא נרשמה הבטחה" in s and "התזכורות הושהו" in s
    assert any("לברר מועד" in a for a in d.owner_actions)


def test_latin_name_gets_hyphen():
    assert "ש-Dana Cohen ישלם/תשלם (בלי מועד)" in _d("she'll pay", name="Dana Cohen").owner_summary


def test_dated_card_unchanged():
    d = _d("היא תשלם ביום שישי")
    assert d.owner_summary == ('צד שלישי כתב/ה שדנה כהן ישלם/תשלם עד יום שישי 13.11: "היא תשלם ביום שישי". '
                               "לא נרשמה הבטחה של החייב/ת. התזכורות הושהו עד שתחליטו, ולא נשלח מענה.")
    assert d.owner_actions[1] == "אם זה החייב/ת: לרשום את המועד ידנית ולחדש את התזכורות"


@pytest.mark.parametrize("text", ["אשלם", "I'll pay", "אשלם בקרוב", "אשתי תשלם", "בעלי ישלם", "my husband will pay"])
def test_first_person_stays_dateless_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.next_state is State.AWAITING_DATE and THIRD_PROMISE_TAG_1050 not in d.tags
    assert d.reply and "תאריך" in d.reply


@pytest.mark.parametrize("text", [
    "הוא ישלם לי",                    # מילת גוף ראשון
    "היא תשלם?",                      # שאלה
    "will she pay",
    "היא תעביר את המסמך",             # העברת מסמך, לא תשלום
    "she will transfer the documents",
    "רונית תשלם",                     # שם שאינו שם החייב/ת
    "היא לא תשלם",                    # סירוב — §23
    "היא שילמה",
])
def test_out_of_frame_untouched(text):
    assert THIRD_PROMISE_TAG_1050 not in _d(text).tags


@pytest.mark.parametrize("text", [
    "הם מסרבים לשלם, תשלחו קבלה",
    "הוא מסרב לשלם תשלחו קבלה",
    "היא מסרבת לשלם. שלחו קבלה",
    "he refuses to pay, send a receipt",
])
def test_refusal_plus_receipt_card_is_accurate(text):
    d = _d(text)
    assert d.intent is Intent.COPY_REQUEST and d.stop is Stop.PAUSE and not d.auto_send and "receipt_request" in d.tags
    assert THIRD_REFUSAL_TAG_1008 in d.tags
    s = d.owner_summary
    assert s.startswith("צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם, וביקש/ה קבלה — לא נכתב שכבר שולם."), s
    assert "ייתכן שכבר שילם" not in s and "התזכורות הושהו" in s and text in s
    r = d.reply or ""
    assert "קבלה" not in r and "נבדוק את התשלום" not in r and not DEBT_DETAILS.search(r.split(":", 1)[-1]), r


@pytest.mark.parametrize("text", [
    "אפשר קבלה בבקשה",
    "תשלחו קבלה",
    "אני מסרב לשלם, תשלחו קבלה",      # גוף ראשון
    "הוא מסרב לשלם, תשלחו לי קבלה",   # «לי» — בחירת מוצר (§25), לא נוגעים
])
def test_plain_receipt_request_untouched(text):
    d = _d(text)
    assert THIRD_REFUSAL_TAG_1008 not in d.tags
    if d.intent is Intent.COPY_REQUEST:
        assert "ייתכן שכבר שילם/ה" in d.owner_summary


def test_conditional_receipt_card_unchanged():
    s = _d("הם לא ישלמו עד שתשלחו קבלה").owner_summary
    assert s.startswith("צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם עד שתישלח קבלה — לא נכתב שכבר שולם.")
