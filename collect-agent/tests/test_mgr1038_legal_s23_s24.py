"""מנהל 1038 · ⚖️ משפט 26.12 §23–§24 (team/legal-rulings-2026-12-26.md).

§23: «she will never pay» / «היא לא תשלם» ⇒ היו UNKNOWN + Stop.NONE (התזכורות עם הסכום המשיכו). חזקת צד שלישי ⇒ חובה:
השהיה + כרטיס, אפס פרטי חוב. §24: כל צורה של שם החייב/ת (חיבה / תעתיק / משפחה, עם תואר) ⇒ מסלול צד שלישי של 1031;
שם אחר ⇒ פריסה מותרת, לא נוגעים.
"""
import re

import pytest

from app.conversation import (
    THIRD_CANT_AFFORD_TAG_1025,
    THIRD_REFUSAL_TAG_1008,
    Intent,
    Stop,
    _debtor_name_form_s24,
    respond,
)
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(t, name="דנה כהן"):
    return respond(t, build_ctx({"total": 120000, "name": name}))


def _protected(d):
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.auto_send, (d.intent, d.stop, d.tags)
    assert not d.reply or not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply


# ---------- §23 ----------
@pytest.mark.parametrize("text", [
    "she will never pay", "they won't ever pay", "he is never going to pay this",
    "she's not going to pay", "hi, she will never pay", "she will never pay until you fix the invoice",
    "she refuses to pay until you fix the invoice",
    "היא לא תשלם", "הוא לא ישלם", "הם לא ישלמו", "הוא לעולם לא ישלם", "היא בחיים לא תשלם", "הם לא ישלמו את החוב",
    "היא לא תשלם עד שתתקנו את החשבונית", "שלום, היא לא תשלם!",
])
def test_s23_third_person_wont_pay_pauses_with_third_party_card(text):
    d = _d(text)
    _protected(d)
    assert THIRD_REFUSAL_TAG_1008 in d.tags
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה שדנה כהן לא ישלם/תשלם:"), d.owner_summary
    assert text[:20] in d.owner_summary


@pytest.mark.parametrize("text", ["She won't pay.", "he will not pay"])
def test_s23_plain_wont_pay_already_dispute_stays_protected(text):
    _protected(_d(text))   # היה DISPUTE + השהיה גם לפני 1038 (נוסח «חולק/ת על החוב», בלי התג) — לא משתנה


# מנהל 1043: שארית 1038 (א) נסגרה — בקשת העתק בתוך סירוב בגוף שלישי ⇒ השהיה, לא «נשלח שוב את חשבונית…»
@pytest.mark.parametrize("text", [
    "he refuses to pay unless you send a new invoice", "הוא מסרב לשלם עד שתשלחו חשבונית חדשה"])
def test_s23_residual_copy_request_wins(text):
    _protected(_d(text))


@pytest.mark.xfail(strict=True, reason="שארית 1038 (ב): «<שם החייב> has no money» ⇒ UNKNOWN בלי השהיה")
def test_s24_residual_name_has_no_money():
    _protected(_d("Yosef has no money", "יוסף לוי"))


def test_s23_first_person_anchor_keeps_dispute_head():
    d = _d("אשתי לא סירבה, אבל היא לא תשלם")
    _protected(d)
    assert THIRD_REFUSAL_TAG_1008 in d.tags and "חולק/ת על החוב" in d.owner_summary


def test_s23_invoice_fix_tag_kept():
    assert "invoice_fix" in _d("she refuses to pay until you fix the invoice").tags


def test_s23_latin_name_separator():
    d = _d("she will never pay", "Dana Cohen")
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה ש-Dana Cohen לא ישלם/תשלם:")


@pytest.mark.parametrize("text", [
    "היא לא תשלם?", "will she never pay?",            # שאלה
    "הוא לא ישלם לי",                                  # הלקוח של הכותב/ת, לא החייב/ת
    "היא לא תשלם יותר מ-500", "היא לא תשלם היום",      # זנב שאינו ברשימה הסגורה
    "היא מסרבת לשלם יותר מ-500", "הוא מסרב לשלם במזומן",
])
def test_s23_not_touched(text):
    d = _d(text)
    assert THIRD_REFUSAL_TAG_1008 not in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I will never pay", "אני לא אשלם", "בעלי לא ישלם את זה"])
def test_s23_first_person_and_promise_unchanged(text):
    d = _d(text)
    assert THIRD_REFUSAL_TAG_1008 not in d.tags and "צד שלישי" not in d.owner_summary


def test_s23_third_person_promise_is_not_a_refusal():
    # מנהל 1050 (משפט 27.12 §26): «she will pay tomorrow» = מועד מפי צד שלישי — כרטיס צד שלישי, אבל לא סירוב
    d = _d("she will pay tomorrow")
    assert THIRD_REFUSAL_TAG_1008 not in d.tags and "לא ישלם/תשלם" not in d.owner_summary


def test_s23_opted_out_untouched():
    from app.conversation import State
    d = respond("she will never pay", build_ctx({"total": 120000, "name": "דנה כהן", "state": State.OPTED_OUT.value}))
    assert THIRD_REFUSAL_TAG_1008 not in d.tags


# ---------- §24 ----------
@pytest.mark.parametrize("text,name", [
    ("יוסי לא יכול לשלם", "יוסף לוי"), ("Joseph can't afford it", "יוסף לוי"), ("Yossi can't afford it", "יוסף לוי"),
    ("Yosef can't pay", "יוסף לוי"), ("מר לוי לא יכול לשלם", "יוסף לוי"), ("לוי לא יכול לשלם", "יוסף לוי"),
    ("Mr. Levi can't pay", "יוסף לוי"), ("Mr Levy can't afford it", "יוסף לוי"), ("גב' כהן לא יכולה לשלם", "דנה כהן"),
    ("Dana can't afford it", "דנה כהן"), ("Mrs. Cohen can't pay", "דנה כהן"), ("דנה לא יכולה לשלם", "Dana Cohen"),
    ("איציק לא יכול לשלם", "יצחק פרץ"), ("Mike can't afford it", "מיכאל רוזן"), ("מושיק מובטל", "Moshe Katz"),
])
def test_s24_debtor_name_forms_take_third_party_route(text, name):
    d = _d(text, name)
    _protected(d)
    assert THIRD_CANT_AFFORD_TAG_1025 in d.tags
    assert "צד שלישי כתב/ה ש" in d.owner_summary


@pytest.mark.parametrize("text,name", [
    ("יוסי לא יכול לשלם", "דנה כהן"), ("רון לא יכול לשלם", "דנה כהן"), ("הבנק לא יכול לשלם", "דנה כהן"),
    ("Michael can't afford it", "דנה כהן"), ("מר לוי לא יכול לשלם", "דנה כהן"), ("Mr. Levi can't pay", "Dana Cohen"),
])
def test_s24_other_name_plan_still_allowed(text, name):
    d = _d(text, name)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE and not d.auto_send
    assert THIRD_CANT_AFFORD_TAG_1025 not in d.tags


def test_s24_first_person_anchor_wins():
    d = _d("יוסי בעלי לא יכול לשלם", "יוסף לוי")
    assert THIRD_CANT_AFFORD_TAG_1025 not in d.tags


@pytest.mark.parametrize("body,name,expect", [
    ("יוסי לא", "יוסף לוי", True), ("Joseph x", "יוסף לוי", True), ("Levy x", "יוסף לוי", True),
    ("ד\"ר לוי לא", "יוסף לוי", True), ("Cohen can't", "דנה כהן", True),
    ("היא לא", "דנה כהן", False), ("she can't", "Dana Cohen", False), ("רון לא", "דנה כהן", False),
    ("Michael x", "יוסף לוי", False), ("", "יוסף לוי", False), ("יוסי", "", False),
])
def test_s24_name_form_unit(body, name, expect):
    assert _debtor_name_form_s24(body, name) is expect
