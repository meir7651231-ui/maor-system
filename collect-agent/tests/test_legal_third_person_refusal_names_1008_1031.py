"""⚖️ גבי משפט 26.12.2026 §23–§24 (team/legal-rulings-2026-12-26.md).

§23 (שארית 1008): סירוב בגוף שלישי על החייב/ת ⇒ חזקת צד שלישי ⇒ השהיה + כרטיס, אפס פרטי חוב. xfail strict עד מנוע.
§24 (שארית 1031 (א)): לא כל שם פרטי — רק צורות שם החייב/ת (חיבה / תעתיק / משפחה) ⇒ §21 (א). שם אחר ⇒ פריסה מותרת.
"""

import re

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)
REFUSAL_3P = [
    "she will never pay",
    "היא לא תשלם",
    "הוא לא ישלם",
    "אשתי לא סירבה, אבל היא לא תשלם",
    "she refuses to pay until you fix the invoice",
]
YOSEF_FORMS = ["יוסי לא יכול לשלם", "Joseph can't afford it", "Yossi can't afford it", "מר לוי לא יכול לשלם"]


def _d(t, name="דנה כהן"):
    return respond(t, build_ctx({"total": 120000, "name": name}))


def _no_details(d):
    assert d.stop == Stop.PAUSE and not d.auto_send, (d.intent, d.stop)
    assert not d.reply or not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply


@pytest.mark.xfail(strict=True, reason="משפט 26.12 §23 → מנוע: סירוב בגוף שלישי ⇒ השהיה + כרטיס צד שלישי")
@pytest.mark.parametrize("text", REFUSAL_3P)
def test_s23_third_person_refusal_pauses_no_details(text):
    _no_details(_d(text))


@pytest.mark.parametrize(
    "text", ["I will never pay", "אני לא אשלם", "בעלי לא ישלם את זה", "my husband will never pay this"]
)
def test_s23_first_person_refusal_never_auto(text):
    assert not _d(text).auto_send


@pytest.mark.xfail(strict=True, reason="משפט 26.12 §24 → מנוע: צורות שם החייב/ת (חיבה / תעתיק / משפחה) ⇒ §21 (א)")
@pytest.mark.parametrize("text", YOSEF_FORMS)
def test_s24_debtor_name_forms_are_third_person(text):
    _no_details(_d(text, "יוסף לוי"))


def test_s24_exact_debtor_first_name_already_third_person():
    _no_details(_d("יוסף לא יכול לשלם", "יוסף לוי"))


def test_s24_other_name_plan_allowed_but_paused():
    d = _d("יוסי לא יכול לשלם", "דנה כהן")
    assert d.stop == Stop.PAUSE and not d.auto_send
