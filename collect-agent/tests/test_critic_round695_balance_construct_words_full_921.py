"""מבקר 695 (NNNNNNNNNNNNNNNNN 🔴, שארית 921): יתרה בסמיכות / במילים / עם נקודתיים ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. 921 קבע ש-«שילמתי, היתרה היא 300» / «יתרה של 300» / «יתרה לתשלום 300» / «I paid, remaining
balance of 300» ⇒ partial + «נשארו 300 ₪». אבל בסמיכות — «שילמתי, יתרת החוב 300», «יתרת החוב היא 300», «יתרת
התשלום 300», «יתרת חוב 300»; במילים — «שילמתי, היתרה היא שלוש מאות», «I paid, the balance is three hundred»; ועם
נקודתיים — «שילמתי, יתרה לתשלום: 300 ₪» ⇒ PAID_CLAIM מלא: «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו».
בקרות: «שילמתי, היתרה היא 300» / «יתרה לתשלום 300» / «I paid, balance due 300» / «נשארה יתרה של שלוש מאות» ⇒
partial; «שילמתי, היתרה היא 0» / «היתרה שלי בבנק היא 300» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNN: יתרה בסמיכות / במילים / עם נקודתיים נקראת כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, יתרת החוב 300", "שילמתי, יתרת החוב היא 300", "שילמתי, יתרת התשלום 300",
                                  "שילמתי, יתרת חוב 300", "שילמתי, היתרה היא שלוש מאות",
                                  "I paid, the balance is three hundred", "שילמתי, יתרה לתשלום: 300 ₪"])
def test_balance_variant_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, היתרה היא 300", "שילמתי, יתרה לתשלום 300", "I paid, balance due 300",
                                  "שילמתי, נשארה יתרה של שלוש מאות"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי, היתרה היא 0", "שילמתי, היתרה שלי בבנק היא 300"])
def test_control_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNN: מקצה לקצה")
def test_end_to_end_debt_balance(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יתרת החוב 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_balance_is(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, היתרה היא 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
