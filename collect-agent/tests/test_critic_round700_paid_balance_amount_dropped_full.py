"""מבקר 700 (SSSSSSSSSSSSSSSSS 🟠): «שילמתי היום היתרה, 300» / «I paid the remaining balance: 300» ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. «שילמתי את היתרה: 300», «שילמתי את היתרה - 300», «I paid the balance, 300», «העברתי את יתרת החוב - 300 ₪»
⇒ partial עם 300 ₪ ששולמו. אבל אותה הודעה בניסוח קרוב — «שילמתי היום היתרה, 300», «העברתי היום את היתרה, 300 ש"ח»,
«I paid the remaining balance: 300», «העברתי את יתרת החוב 300» ⇒ PAID_CLAIM מלא: «טוען/ת ששילם/ה 1,200 ₪. התזכורות
הושהו» — הסכום שהלקוח כתב (300) נעלם, ובכל קריאה (שולמו 300 / נשארו 300) — 1,200 מלא שגוי.
בקרות: «שילמתי את היתרה: 300» / «I paid the balance, 300» / «העברתי את יתרת החוב - 300 ₪» ⇒ partial; «שילמתי את כל
היתרה, 300 ש"ח» ⇒ מלא (כל היתרה).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSS: סכום היתרה ששולמה נעלם ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["שילמתי היום היתרה, 300", 'העברתי היום את היתרה, 300 ש"ח',
                                  "I paid the remaining balance: 300", "העברתי את יתרת החוב 300"])
def test_paid_balance_amount_not_dropped(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי את היתרה: 300", "I paid the balance, 300", "העברתי את יתרת החוב - 300 ₪"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_all_balance_full():
    assert "partial" not in _d('שילמתי את כל היתרה, 300 ש"ח').tags


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSS: מקצה לקצה")
def test_end_to_end_paid_balance_comma(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי היום היתרה, 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_paid_balance_colon(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי את היתרה: 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
