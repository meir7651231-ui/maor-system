"""מנהל 1031 (⚖️ משפט 26.12 §21 (א)+(ד), שארית 1025 (א)+(ב), 🔴): גוף שלישי על החייב/ת ⇒ אפס פרטי חוב בטיוטה.

לפני התיקון: «הוא לא יכול לשלם», «she can't afford it», «דנה לא יכולה לשלם», «she refuses to pay because she can't
afford it?» ⇒ CANT_PAY + «אפשר לפרוס את 1,200 ₪ … 3 תשלומים חודשיים של 400 ₪» — טיוטה שאישור שלה בלחיצה מגלה את
פרטי החוב למי שכנראה אינו החייב/ת. עכשיו: DISPUTE + השהיה עד הכרעה + מענה ניטרלי + כרטיס «צד שלישי כתב/ה ש…».
גוף ראשון (גם כשמוזכר קרוב: «בעלי לא יכול לשלם עכשיו») ⇒ לא נוגעים — פריסה לאישור מותרת (§21 (ב)).
"""

import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)

THIRD = [
    "הוא לא יכול לשלם",
    "היא לא יכולה לשלם כרגע",
    "הם לא יכולים לשלם",
    "הוא לא מסוגל לשלם",
    "היא מובטלת, אין לה כסף",
    "הוא לא יכול לשלם?",
    "she can't afford it",
    "She cannot afford it right now",
    "he can't afford to pay",
    "he can't pay",
    "they can't pay this month",
    "he is broke, he can't pay",
    "she refuses to pay because she can't afford it?",
    "דנה לא יכולה לשלם",
    "דנה כהן לא יכולה לשלם",
    "דנה לא יכולה לשלם?",
]
# (ב) גוף ראשון, או עוגן בגוף ראשון ⇒ החייב/ת עצמו/ה ⇒ טיוטת הפריסה נשארת
FIRST = [
    "בעלי לא יכול לשלם עכשיו",
    "אני לא יכולה לשלם",
    "לא יכול לשלם",
    "אין לי כסף",
    "I can't afford it",
    "can't afford it",
    "הם פיטרו אותי, אין לי כסף",
    "הוא פיטר אותי, אני לא יכולה לשלם",
    "they fired me, can't afford it",
    "he left me, I can't pay",
    "היא לקחה את הכסף שלי, אין לי כסף",
    "דנהלי לא יכולה לשלם",
]


def _d(t, name="דנה כהן"):
    return respond(t, build_ctx({"total": 120000, "name": name}))


@pytest.mark.parametrize("text", THIRD)
def test_third_person_no_debt_details(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and d.pause_until is None, (d.intent, d.stop)
    assert not d.auto_send and not d.plan
    assert "third_party_cant_pay" in d.tags
    assert d.reply and not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה שדנה כהן לא יכול/ה לשלם כרגע"), d.owner_summary
    assert "חולק/ת על החוב" not in d.owner_summary
    assert text[:60] in d.owner_summary
    assert not DEBT_DETAILS.search(d.owner_summary.replace(text, "")), d.owner_summary


@pytest.mark.parametrize("text", FIRST)
def test_first_person_keeps_installment_draft(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE and not d.auto_send, (d.intent, d.stop)
    assert "third_party_cant_pay" not in d.tags
    assert d.reply and "₪" in d.reply


def test_reason_not_invented():
    """«לא יכול לשלם» בלי «אין כסף» ⇒ הכרטיס לא מייחס סיבה שלא נכתבה; עם «אין לה כסף» ⇒ הסיבה מופיעה."""
    assert "(אין כסף)" not in _d("הוא לא יכול לשלם").owner_summary
    assert "(אין כסף)" in _d("היא מובטלת, אין לה כסף").owner_summary
    assert "(אין כסף)" in _d("she can't afford it").owner_summary


@pytest.mark.parametrize("text", ["היא לא יכולה לשלם, היא מאושפזת", "הוא נפטר, הוא לא יכול לשלם"])
def test_sensitive_untouched(text):
    """תגים רגישים (מחלה / פטירה) ⇒ המסלול הרגיש הקיים נשאר; גם בו אין פרטי חוב."""
    d = _d(text)
    assert "sensitive" in d.tags and "third_party_cant_pay" not in d.tags
    assert d.stop is Stop.PAUSE and not d.auto_send
    assert not DEBT_DETAILS.search((d.reply or "").split(":", 1)[-1])


def test_other_name_is_not_the_debtor():
    """שם שאינו שם החייב/ת הרשום/ה ⇒ לא נוגעים (שארית 1031 (א))."""
    assert _d("יוסי לא יכול לשלם").intent is Intent.CANT_PAY


def test_latin_name_subject():
    d = _d("Dana can't afford it", name="Dana Cohen")
    assert d.intent is Intent.DISPUTE and "third_party_cant_pay" in d.tags
    assert d.owner_summary.startswith("🔴 צד שלישי כתב/ה ש-Dana Cohen לא יכול/ה לשלם כרגע")
    assert not DEBT_DETAILS.search(d.reply.split(":", 1)[-1])
