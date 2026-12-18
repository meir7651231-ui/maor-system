"""מבקר 677 (VVVVVVVVVVVVVVVV 🔴): «I paid but …» באנגלית ⇒ חלקיות התשלום מתהפכת לשני הכיוונים.
(א) «I paid but the invoice didn't come», «I paid, but the receipt didn't come», «I paid in full but the invoice didn't
come», «I paid everything but the invoice didn't come», «I paid but the bank didn't send anything» ⇒ tag partial:
לבעל העסק «טוען/ת ששילם/ה חלק מתוך 1,200 ₪. לבדוק ולעדכן יתרה», ללקוח «רשמנו שהעברתם חלק מהסכום… לגבי היתרה»
— אף שהלקוח טען לתשלום מלא (ואפילו «in full» / «everything»). כנראה «but … didn't» נקרא כ«but not all».
(ב) הכיוון ההפוך: «I paid but not the full amount» ⇒ paid_agorot=120000 בלי partial, בעל העסק רואה «ששילם/ה 1,200 ₪».
בקרות: «I paid, the invoice didn't come» / «I paid 1200 but the invoice didn't come» / «שילמתי אבל החשבונית לא הגיעה»
⇒ בלי partial; «I paid but not all of it» / «I paid half» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVV — «I paid but X didn't …» נקרא כתשלום חלקי")
@pytest.mark.parametrize("text", ["I paid but the invoice didn't come", "I paid, but the receipt didn't come",
                                  "I paid in full but the invoice didn't come",
                                  "I paid everything but the invoice didn't come",
                                  "I paid but the bank didn't send anything"])
def test_full_claim_with_but_clause_not_partial(text):
    d = _d(text)
    assert "partial" not in d.tags and "חלק" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVV — «not the full amount» נרשם כמלא")
def test_not_the_full_amount_is_partial():
    d = _d("I paid but not the full amount")
    assert "partial" in d.tags and d.paid_agorot != 120000, (d.tags, d.paid_agorot, _pre(d))


@pytest.mark.parametrize("text", ["I paid, the invoice didn't come", "I paid 1200 but the invoice didn't come",
                                  "שילמתי אבל החשבונית לא הגיעה"])
def test_control_no_partial(text):
    assert "partial" not in _d(text).tags


@pytest.mark.parametrize("text", ["I paid but not all of it", "I paid half"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVV — מקצה לקצה")
def test_end_to_end_in_full_not_partial(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid in full but the invoice didn't come")
    assert "חלק" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_comma_form(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, the invoice didn't come")
    assert "חלק" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
