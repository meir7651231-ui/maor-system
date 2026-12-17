"""מבקר 635 (FFFFFFFFFFFFFFF 🟡, תקיפת 839/848): עודף שהוחזר לא מנוכה ⇒ אזהרת תשלום-יתר שגויה.
חוב 1,200 ₪. «שילמתי 1300 וקיבלתי עודף 100», «שילמתי 1500 במזומן וקיבלתי 300 עודף», «שילמתי 1300 והחזירו לי 100»,
«שילמתי 1300, קיבלתי 100 בחזרה», «I paid 1300 and got 100 back in change» ⇒ paid 1,300/1,500 + overpaid_claim
וכרטיס «⚠️ … יותר מהחוב הפתוח … ייתכן תשלום-יתר» — אבל נטו שולם בדיוק 1,200 (תשלום מלא רגיל).
בקרות: «שילמתי 1300» ⇒ overpaid_claim; «שילמתי 1300 ועוד לא קיבלתי עודף של 100» ⇒ overpaid_claim (העודף עוד מגיע);
«שילמתי 1200» בלי תג.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CHANGE = [
    "שילמתי 1300 וקיבלתי עודף 100",
    "שילמתי 1500 במזומן וקיבלתי 300 עודף",
    "שילמתי 1300 והחזירו לי 100",
    "שילמתי 1300, קיבלתי 100 בחזרה",
    "I paid 1300 and got 100 back in change",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFF: עודף שהוחזר ⇒ overpaid_claim שגוי")
@pytest.mark.parametrize("text", CHANGE)
def test_change_returned_is_exact(text):
    d = _d(text)
    assert "overpaid_claim" not in d.tags, (d.paid_agorot, d.tags)


def test_control_plain_overpaid():
    assert "overpaid_claim" in _d("שילמתי 1300").tags


def test_control_change_still_owed():
    assert "overpaid_claim" in _d("שילמתי 1300 ועוד לא קיבלתי עודף של 100").tags


def test_control_exact():
    assert _d("שילמתי 1200").tags == ()


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFF: מקצה לקצה — כרטיס «⚠️ … ייתכן תשלום-יתר»")
def test_end_to_end_change(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1300 וקיבלתי עודף 100")
    assert "תשלום-יתר" not in svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]


def test_control_end_to_end_overpaid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1300")
    assert "תשלום-יתר" in svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
