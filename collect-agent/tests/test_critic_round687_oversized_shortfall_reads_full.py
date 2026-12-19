"""מבקר 687 (FFFFFFFFFFFFFFFFF 🔴): טענת תשלום + «חסר עוד X» כש-X ≥ החוב ⇒ נרשם 1,200 מלא, התזכורות מושהות.
חוב 1,200 ₪. 906 קבע (`test_implausible_or_foreign_balance_no_amount_line`): «שילמתי, יש עוד 1500 לשלם» / «יש עוד 1200
לשלם» ⇒ partial בלי שורת סכום. אבל אותו דבר עם «חסר» / «still missing» — «שילמתי, חסר עוד 1500», «שילמתי, חסר עוד
1200», «I paid, 2000 still missing» ⇒ PAID_CLAIM מלא בלי partial: בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» —
הלקוח עצמו אמר שחסר סכום שווה לחוב או גדול ממנו. (905 תופס «חסר עוד 300».)
בקרות: «שילמתי, יש עוד 1500 לשלם» / «שילמתי, נשאר עוד 1500» / «I paid, 1500 left to pay» ⇒ partial;
«שילמתי, חסר עוד 300» ⇒ partial; «שילמתי, חסר עוד 0» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFF — «חסר עוד X» כש-X ≥ החוב ⇒ תשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 1500", "שילמתי, חסר עוד 1200", "I paid, 2000 still missing"])
def test_oversized_shortfall_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, יש עוד 1500 לשלם", "שילמתי, נשאר עוד 1500", "I paid, 1500 left to pay",
                                  "שילמתי, חסר עוד 300"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


def test_control_zero_missing():
    assert "partial" not in _d("שילמתי, חסר עוד 0").tags


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFF — מקצה לקצה")
def test_end_to_end_missing_1500(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד 1500")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_left_1500(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר עוד 1500")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
