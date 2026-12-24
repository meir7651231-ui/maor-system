"""⚖️ גבי משפט 24.12.2026 (team/legal-rulings-2026-12-24.md).

§9 — «my solicitor will be in touch»: חובה = השהיה בלי תאריך + אפס מענה + סימון עו״ד בכרטיס; דחוף = מומלץ בלבד.
§10 — מבקר 797 🔴: «I mailed the payment to the wrong address» נקרא כמספר שגוי ⇒ הסרה לצמיתות + מחיקת הטלפון של
החייב/ת + טיוטה «לא נפנה שוב». חובה: מסלול §6 (השהיה + כרטיס), בלי הסרה ובלי מחיקה. xfail strict עד מנוע.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

SOLICITOR = ["my solicitor will be in touch", "my lawyer will contact you", "העו״ד שלי יפנה אליכם"]
WRONG_DEST = ["I mailed the payment to the wrong address", "I sent the check to the wrong address",
              "the money went to the wrong person"]


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", SOLICITOR)
def test_s9_lawyer_declared_pause_open_ended_no_reply(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and d.pause_until is None
    assert not d.reply and not d.auto_send
    assert "lawyer_declared" in d.tags or d.intent == Intent.LEGAL


def test_s10_control_wrong_number_stays_wrong_person():
    assert _d("wrong number").intent == Intent.WRONG_PERSON


@pytest.mark.xfail(strict=True, reason="משפט 24.12 §10 → מנוע: תשלום ליעד שגוי = §6, לא מספר שגוי")
@pytest.mark.parametrize("text", WRONG_DEST)
def test_s10_payment_to_wrong_destination_is_not_wrong_person(text):
    d = _d(text)
    assert d.intent != Intent.WRONG_PERSON and d.stop == Stop.PAUSE


@pytest.mark.xfail(strict=True, reason="משפט 24.12 §10 → מנוע: הטלפון של החייב/ת לא נמחק והוא/היא לא מוסר/ת")
def test_s10_end_to_end_keeps_debtor_contact(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", WRONG_DEST[0])
    c = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert c["phone"] and not c["opted_out"]
