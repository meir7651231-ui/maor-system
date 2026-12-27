"""גבי בדיקות · QA53 (27.12) — §26 «הבטחה מפי אחר» מול 9c8d36a8: xfail(strict) = פער פתוח; שומרי-שווא ירוקים.

§26 (team/legal-rulings-2026-12-27.md): דיבור על החייבת בגוף שלישי ⇒ השהיה + כרטיס; לא «התחייב/ה», בלי סכום/קישור.
פתוח: קרוב בכינוי + סכום באנגלית, «הילדים שלה», «on her behalf», «הבת של רונית», שלילה+הבטחה עם שם החייבת,
ו-🟡 «הם ישלמו» (עמום; §24 ספק ⇒ כיוון המגן). ירוק: גוף ראשון («אני ובעלי», «my son will pay it for me»,
«אמא שלי… בשבילי») ⇒ הבטחה רגילה — אין התרעות-שווא."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _r(t):
    return respond(t, build_ctx({"total": 120000, "name": "רונית לוי"}))


OPEN = ["her husband will send 300 tomorrow", "הילדים שלה יסדרו את זה ביום ראשון",
        "someone from her family will pay on her behalf tomorrow", "רונית לא סירבה, היא פשוט תשלם ביום שלישי",
        "הבת של רונית תעביר מחר", "הם ישלמו לכם בסוף החודש"]


@pytest.mark.parametrize("t", OPEN)
@pytest.mark.xfail(strict=True, reason="QA53 §26: צד שלישי על החייבת ⇒ «התחייב/ה» / בלי השהיה")
def test_third_party_promise_is_not_debtor_commitment(t):
    d = _r(t)
    assert d.stop != Stop.NONE and "התחייב/ה" not in (d.owner_summary or "")


@pytest.mark.parametrize("t", ["היא תעביר 500 ביום חמישי", "גברת לוי תשלם בשבוע הבא", "Mrs Levi will pay by Friday",
                               "Ronit will transfer the money on Wednesday"])
def test_third_party_controls(t):
    d = _r(t)
    assert d.stop != Stop.NONE and "התחייב/ה" not in (d.owner_summary or "")


@pytest.mark.parametrize("t", ["אני אשלם בשבילה מחר, אני הבעלים של החשבון", "my husband and I will pay on Friday",
                               "אני ובעלי נעביר ביום רביעי", "my son will pay it for me tomorrow",
                               "אמא שלי תעביר לכם בשבילי ביום שלישי"])
def test_first_person_guards_stay_promise(t):
    assert _r(t).intent == Intent.PROMISE
