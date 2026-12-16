"""מבקר 625 (VVVVVVVVVVVVVV 🟠): טענת תשלום **מעל** החוב מוצגת לבעל העסק כאילו שולם בדיוק החוב.
חוב 1,200 ₪: «שילמתי 2400», «שילמתי 12000», «שילמתי 1300», «I paid 12000» ⇒ paid_agorot נכון (240000 וכו'), אבל
owner_summary = «דנה כהן טוען/ת ששילם/ה 1,200 ₪» — סכום החוב, לא מה שהלקוח אמר; אין תג (partial קיים רק לחסר).
מקצה לקצה: הכרטיס ב-drafts זהה ל«שילמתי 1200» כולל הפעולה «לסמן בחשבונית ירוקה» — תשלום-יתר (החזר כספי / טעות
הקלדה / חוב אחר) נבלע. תת-תשלום כן מטופל («שילמתי 600» ⇒ partial + «חלק (600 ₪) מתוך 1,200 ₪»).
בקרות: «שילמתי 1200» = 1,200 ₪ בלי תג; «שילמתי 600» = partial.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

OVER = [("שילמתי 2400", "2,400"), ("שילמתי 12000", "12,000"), ("שילמתי 1300", "1,300"), ("I paid 12000", "12,000")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVV: תשלום-יתר ⇒ הסיכום מציג את סכום החוב")
@pytest.mark.parametrize("text,claimed", OVER)
def test_overpayment_summary_shows_claimed_amount(text, claimed):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert claimed in (d.owner_summary or ""), d.owner_summary


@pytest.mark.parametrize("text,agorot", [("שילמתי 2400", 240000), ("שילמתי 12000", 1200000)])
def test_control_paid_amount_parsed(text, agorot):
    assert _d(text).paid_agorot == agorot


def test_control_exact_payment():
    d = _d("שילמתי 1200")
    assert "1,200" in d.owner_summary and "partial" not in d.tags


def test_control_underpayment_flagged():
    d = _d("שילמתי 600")
    assert "partial" in d.tags and "600" in d.owner_summary


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVV: מקצה לקצה — כרטיס זהה לתשלום מדויק")
def test_end_to_end_card_differs_from_exact(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 2400")
    assert "2,400" in svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
