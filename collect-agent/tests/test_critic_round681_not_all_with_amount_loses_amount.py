"""מבקר 681 (ZZZZZZZZZZZZZZZZ 🟠): «לא הכול, רק 900» ⇒ partial אבל הסכום ששולם נבלע (paid_agorot=None).
מנהלים 901/903 סגרו את «לא הכול» ⇒ partial. אבל כשהלקוח מוסיף כמה שילם — «שילמתי, לא הכל, רק 900»,
«I paid, not everything, only 900» — בעל העסק רואה «שילם/ה חלק מתוך 1,200 ₪» בלי 900, בעוד «שילמתי רק 900» /
«שילמתי חלק, 900» / «I paid 900» ⇒ «חלק (900 ₪) מתוך 1,200 ₪». וכשהלקוח אומר כמה חסר: «שילמתי, לא הכל — חסר 300»,
«שילמתי חלק, נשאר 300» ⇒ גם בלי סכום (1,200−300=900 לא נגזר, ו-300 לא מוצג).
בקרות: «שילמתי רק 900» / «שילמתי חלק, 900» / «I paid 900» ⇒ 90000; «שילמתי, לא הכל» ⇒ partial בלי סכום (נכון).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZ — הסכום ששולם נבלע אחרי «לא הכול»")
@pytest.mark.parametrize("text", ["שילמתי, לא הכל, רק 900", "I paid, not everything, only 900"])
def test_not_all_with_paid_amount_keeps_amount(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot == 90000, (d.tags, d.paid_agorot, _pre(d))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZ — סכום החסר לא מגיע לבעל העסק")
@pytest.mark.parametrize("text", ["שילמתי, לא הכל — חסר 300", "שילמתי חלק, נשאר 300"])
def test_stated_remainder_reaches_owner(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and ("900" in pre or "300" in pre), (d.tags, d.paid_agorot, pre)


@pytest.mark.parametrize("text", ["שילמתי רק 900", "שילמתי חלק, 900", "I paid 900"])
def test_control_amount_kept(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot == 90000


def test_control_not_all_no_amount():
    d = _d("שילמתי, לא הכל")
    assert "partial" in d.tags and d.paid_agorot is None


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZ — מקצה לקצה")
def test_end_to_end_not_all_only_900(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, לא הכל, רק 900")
    assert "900" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_only_900(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי רק 900")
    assert "900" in (out.get("owner_summary") or "").split("ההודעה:")[0]
