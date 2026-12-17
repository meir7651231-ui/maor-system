"""מבקר 636 (GGGGGGGGGGGGGGG 🟠): אחוז ושבר בטענת תשלום נקראים לא נכון.
חוב 1,200 ₪.
(א) אחוז נקרא כשקלים: «שילמתי 100%» ⇒ partial 100 ₪ — הלקוח שטוען ששילם הכול מקבל «חלק מהסכום (100 ₪)»;
«שילמתי 50%» ⇒ 50 ₪ (צפוי 600), «שילמתי 75%» ⇒ 75 ₪ (צפוי 900).
(ב) שבר בלי סכום: «שילמתי שליש», «שילמתי רבע», «שילמתי 3/4» ⇒ PAID_CLAIM בלי partial, כרטיס «טוען/ת ששילם/ה 1,200 ₪»
(מול «שילמתי חצי» ⇒ partial — תקין).
בקרות: «שילמתי חצי» ⇒ partial; «שילמתי 1200» בלי תג; «שילמתי 600» ⇒ partial 60000.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGG: «100%» ⇒ partial 100 ₪")
def test_hundred_percent_is_full():
    d = _d("שילמתי 100%")
    assert "partial" not in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGG: אחוז נקרא כשקלים")
@pytest.mark.parametrize("text,agorot", [("שילמתי 50%", 60000), ("שילמתי 75%", 90000)])
def test_percent_of_debt(text, agorot):
    assert _d(text).paid_agorot in (agorot, None), _d(text).paid_agorot


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGG: שבר ⇒ בלי partial, «1,200 ₪» בכרטיס")
@pytest.mark.parametrize("text", ["שילמתי שליש", "שילמתי רבע", "שילמתי 3/4"])
def test_fraction_is_partial(text):
    assert "partial" in _d(text).tags, _d(text).owner_summary


def test_control_half():
    assert "partial" in _d("שילמתי חצי").tags


def test_control_exact():
    assert _d("שילמתי 1200").tags == ()


def test_control_plain_partial():
    d = _d("שילמתי 600")
    assert d.paid_agorot == 60000 and "partial" in d.tags


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGG: מקצה לקצה — «חלק מהסכום (100 ₪)» על 100%")
def test_end_to_end_hundred_percent(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 100%")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_full(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1200")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
