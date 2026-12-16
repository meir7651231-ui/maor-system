"""מבקר 630 (AAAAAAAAAAAAAAA 🟠, תקיפת מנהל 842/628): תיקון «פעמיים» ו-«X ו-Y» — שני חורים.
חוב 1,200 ₪.
(א) תוצאה חיובית שגויה: «שילמתי פעמיים 600» ⇒ paid 1,200 (נכון) אבל overpaid_claim + כרטיס «טוען/ת ששילם/ה פעמיים…»,
למרות שפעמיים 600 = בדיוק החוב. «שילמתי 600 פעמיים» (סדר הפוך) ⇒ 1,200 בלי תג (תקין) — אותו תוכן, שני כרטיסים.
(ב) חלוקה עם ימים: «שילמתי 600 ביום ראשון ו-600 ביום שני» ⇒ partial 600, והלקוח מקבל «חלק מהסכום (600 ₪)»
על תשלום מלא; «300 ביום ראשון ו-300 ביום שני» ⇒ 300 במקום 600. «600 ו-600» (בלי ימים) ⇒ 1,200 (תקין, 842).
בקרות: «שילמתי 600 פעמיים» בלי תג; «שילמתי פעמיים» ⇒ overpaid_claim; «שילמתי 600 ו-600» ⇒ 120000 בלי תג.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAA: «פעמיים 600» = החוב ⇒ overpaid_claim שגוי")
def test_twice_half_is_full_not_overpaid():
    d = _d("שילמתי פעמיים 600")
    assert d.paid_agorot == 120000 and "overpaid_claim" not in d.tags, (d.tags, d.owner_summary)


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAA: ימים בין הסכומים ⇒ נספר רק הראשון")
@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 600 ביום ראשון ו-600 ביום שני", 120000),
    ("שילמתי 300 ביום ראשון ו-300 ביום שני", 60000),
])
def test_dayed_split_summed(text, agorot):
    assert _d(text).paid_agorot == agorot


def test_control_reverse_order():
    d = _d("שילמתי 600 פעמיים")
    assert d.paid_agorot == 120000 and d.tags == ()


def test_control_bare_twice_flagged():
    assert "overpaid_claim" in _d("שילמתי פעמיים").tags


def test_control_plain_split():
    d = _d("שילמתי 600 ו-600")
    assert d.paid_agorot == 120000 and d.tags == ()


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAA: מקצה לקצה — הלקוח מקבל «חלק מהסכום»")
def test_end_to_end_dayed_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ביום ראשון ו-600 ביום שני")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_plain_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ו-600")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
