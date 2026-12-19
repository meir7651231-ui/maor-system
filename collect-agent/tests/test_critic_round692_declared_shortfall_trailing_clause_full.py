"""מבקר 692 (KKKKKKKKKKKKKKKKK 🔴, רגרסיה של 915): חוסר מוצהר + פסוקית נפרדת «ואם…» / «כתוב…» ⇒ נרשם 1,200 מלא.
חוב 1,200 ₪. 915 (_undeclared_915) קבע ש-«אם חסר 300 תגידו» / «כתוב שחסר 300» אינם הצהרה. אבל ההחרגה תופסת גם
הצהרה רגילה שאחריה פסוקית נפרדת: «שילמתי, חסר 300 ואם תרצו אשלים מחר», «שילמתי, נשארו עוד 300 ואם תרצו אשלים
מחר», «שילמתי, חסר 300 — כתוב לי בחשבונית», «שילמתי, חסר 300 כתוב בהודעה שלכם» ⇒ PAID_CLAIM מלא: «טוען/ת
ששילם/ה 1,200 ₪. התזכורות הושהו». לפני 915 (75ed789d~1) כולן ⇒ partial + «נשארו 300 ₪».
בקרות: «שילמתי, חסר 300» / «חסר 300, אשלים אם צריך» / «חסר 300. אם אפשר לחלק לשניים» / «I paid, 300 still
missing, if you want I can pay tomorrow» ⇒ partial; «שילמתי, לא חסר 300» / «אם חסר 300 תגידו» ⇒ מלא (915).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKK: פסוקית «ואם…» / «כתוב…» מבטלת הצהרת חוסר")
@pytest.mark.parametrize("text", ["שילמתי, חסר 300 ואם תרצו אשלים מחר", "שילמתי, נשארו עוד 300 ואם תרצו אשלים מחר",
                                  "שילמתי, חסר 300 — כתוב לי בחשבונית", "שילמתי, חסר 300 כתוב בהודעה שלכם"])
def test_declared_shortfall_with_trailing_clause_not_full(text):
    d = _d(text)
    assert "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, חסר 300", "שילמתי, חסר 300, אשלים אם צריך",
                                  "שילמתי, חסר 300. אם אפשר לחלק לשניים",
                                  "I paid, 300 still missing, if you want I can pay tomorrow"])
def test_control_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי, לא חסר 300", "שילמתי, אם חסר 300 תגידו"])
def test_control_915_full(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKK: מקצה לקצה")
def test_end_to_end_trailing_if(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר 300 ואם תרצו אשלים מחר")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_plain(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
