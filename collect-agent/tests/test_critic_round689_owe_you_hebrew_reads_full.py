"""מבקר 689 (HHHHHHHHHHHHHHHHH 🔴): «שילמתי, אני חייב לכם עוד 300» (יתרה לעסק עצמו, בעברית) ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. 905/910 קבעו ש-«I paid, I still owe you 300» ⇒ partial עם שורת 300 (חוב לעסק = יתרה), ושחוב לנושה
אחר («לבעל הבית» / «לבנק») נשאר מלא. אבל המקבילה העברית לחוב לעסק — «שילמתי, אני חייב לכם עוד 300», «שילמתי, אני
עדיין חייב לכם 300», «שילמתי אבל אני חייב לכם עוד 300», «שילמתי, אני חייבת לכם עוד 80» ⇒ PAID_CLAIM מלא בלי
partial: בעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח עצמו אמר שהוא עוד חייב לעסק.
בקרות: «I paid, I still owe you 300» / «שילמתי חלק, אני חייב לכם עוד 300» / «שילמתי, חסר עוד 300» ⇒ partial;
«שילמתי, אני חייב עוד 300 לבעל הבית» / «שילמתי, יש לי עוד חוב לבנק» ⇒ מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHH: «אני חייב לכם עוד 300» נקרא כתשלום מלא")
@pytest.mark.parametrize("text", ["שילמתי, אני חייב לכם עוד 300", "שילמתי, אני עדיין חייב לכם 300",
                                  "שילמתי אבל אני חייב לכם עוד 300", "שילמתי, אני חייבת לכם עוד 80"])
def test_owe_you_hebrew_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["I paid, I still owe you 300", "שילמתי חלק, אני חייב לכם עוד 300",
                                  "שילמתי, חסר עוד 300"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי, אני חייב עוד 300 לבעל הבית", "שילמתי, יש לי עוד חוב לבנק"])
def test_control_third_party_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHH: מקצה לקצה")
def test_end_to_end_owe_you(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, אני חייב לכם עוד 300")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_owe_you_en(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, I still owe you 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
