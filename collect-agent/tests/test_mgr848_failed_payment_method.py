"""מנהל 848 (מבקר 634 EEEEEEEEEEEEEEE): תשלום שנכשל («בצ'ק שחזר», «בכרטיס שנדחה», «בהעברה שעוד לא יצאה») לא נספר כשולם.
חלק מחלוקה שנכשל ⇒ partial + paid_part_failed + הערה בכרטיס (לפני ציטוט ההודעה); תשלום יחיד שנכשל ⇒ כרטיס 💳
payment_failed, בלי «תודה שעדכנתם» ובלי השהיה. שומרים: שילם שוב אחרי הכישלון, «ולא התקבל אישור», שלילה («לא נדחה»).
"""
import pytest

from app.conversation import PAID_PART_FAILED_TAG, PAYMENT_FAILED_TAG, Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי 600 בביט ו-600 בצ'ק שחזר",
    "שילמתי 600 בביט ו-600 בכרטיס שנדחה",
    "שילמתי 600 בביט ו-600 בהעברה שעוד לא יצאה",
    "שילמתי 600 בצ'ק שחזר ו-600 בביט",
    "I paid 600 by bit and 600 by card which was declined",
])
def test_failed_part_of_split(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == 60000
    assert "partial" in d.tags and PAID_PART_FAILED_TAG in d.tags
    card = d.owner_summary
    assert "חלק מהתשלום לא עבר" in card
    if " ההודעה:" in card:
        assert card.index("חלק מהתשלום לא עבר") < card.index(" ההודעה:")
    assert any("חלופי" in a for a in d.owner_actions)
    assert "חלק מהסכום" in d.reply


@pytest.mark.parametrize("text", [
    "שילמתי 1200 בצ'ק שחזר",
    "שילמתי 1200 בכרטיס שנדחה",
    "שילמתי 1200 בצ'ק והוא חזר",
    "שילמתי 1200 בכרטיס ולא עבר",
    "שילמתי בהעברה שעוד לא יצאה",
    "I paid 1200 by check that bounced",
])
def test_single_failed_payment_is_failure_card(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and PAYMENT_FAILED_TAG in d.tags
    assert d.pause_until is None and not d.auto_send
    assert "תודה שעדכנתם" not in (d.reply or "")
    assert d.owner_summary.startswith("💳") and "טוען/ת ששילם/ה" not in d.owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי 1200 בצ'ק",
    "שילמתי 1200 בכרטיס, לא נדחה",
    "שילמתי 1200 בהעברה, חזרתי הביתה",
    "שילמתי 1200 בהעברה ולא התקבל אישור",
    "שילמתי 1200 בהעברה ולא קיבלתי קבלה",
    "שילמתי 1200 בצ'ק שחזר, אז העברתי בביט",
    "שילמתי 1200 בביט וביטלתי את הוראת הקבע",
])
def test_controls_stay_plain_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == 120000
    assert PAYMENT_FAILED_TAG not in d.tags and PAID_PART_FAILED_TAG not in d.tags and "partial" not in d.tags


def test_control_split_full_still_summed():
    d = _d("שילמתי 600 בביט ו-600 בהעברה")
    assert d.paid_agorot == 120000 and d.tags == ()


def test_end_to_end_bounced_single_keeps_reminders(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1200 בצ'ק שחזר")
    row = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")
    assert row["owner_summary"].startswith("💳")
