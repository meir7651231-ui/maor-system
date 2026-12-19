"""מבקר 698 (QQQQQQQQQQQQQQQQQ 🟠, רגרסיה של 924): «העברתי היום היתרה 300» (שילמתי את היתרה) ⇒ «נשארו 300 ₪».
חוב 1,200 ₪. 924 קבע ש-«שילמתי היום היתרה 300» (בלי פסיק) הוא הצהרת יתרה, ושמושא עם «את» נשאר תשלום. אבל עכשיו
גם תשלום מפורש של היתרה עם תואר-זמן לפני המושא — «העברתי היום היתרה 300», «שילמתי אתמול היתרה 300», «שילמתי היום
היתרה של 300 שקל» ⇒ partial, ובעל העסק מקבל «לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪», כשהלקוח אמר
ששילם את היתרה. לפני 924 (d88acdce~1) — מלא, בלי שורת יתרה.
בקרות: «שילמתי היתרה 300» / «שילמתי בביט היתרה 300» / «שילמתי היום את היתרה 300» / «העברתי את היתרה 300» / «I paid
today the balance of 300» ⇒ בלי «נשארו 300 ₪»; «שילמתי, היתרה היא 300» ⇒ «נשארו 300 ₪».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQ: תשלום היתרה עם תואר-זמן נקרא כיתרה שנשארה")
@pytest.mark.parametrize("text", ["העברתי היום היתרה 300", "שילמתי אתמול היתרה 300", "שילמתי היום היתרה של 300 שקל"])
def test_paid_the_balance_not_remainder(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["שילמתי היתרה 300", "שילמתי בביט היתרה 300", "שילמתי היום את היתרה 300",
                                  "העברתי את היתרה 300", "I paid today the balance of 300"])
def test_control_paid_the_balance(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


def test_control_balance_is_remainder():
    assert "נשארו 300 ₪" in _pre(_d("שילמתי, היתרה היא 300"))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQ: מקצה לקצה")
def test_end_to_end_transferred_balance_today(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "העברתי היום היתרה 300")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_paid_balance(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי היתרה 300")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
