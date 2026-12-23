"""מנהל 955 (מבקר 776 · QQQQQQQQQQQQQQQQQQQQ): «נשארו 2 תשלומים» בלי «שילמתי» — דיווח על הסדר קיים, לא בקשת פריסה.

קודם: PLAN_REQUEST + טיוטת «הצעה לפריסת 1,200 ₪…» על כל החוב. עכשיו (כשההודעה כולה היא ההצהרה): בלי מענה אוטומטי,
בלי הצעת פריסה, השהיה כמו טענת תשלום וכרטיס 🔢 installments_left_claim שמצטט את הניסוח. בקשה / שאלה / כל תוספת
שאינה מילת מילוי ⇒ ללא שינוי.
"""
import pytest

from app.conversation import INSTALLMENTS_LEFT_TAG, Intent, Stop, respond
from evals.harness import build_ctx

REPORTS = ["נשארו 2 תשלומים", "נשארו לי עוד 2 תשלומים", "נשארו 3 תשלומים לסיום", "נותרו שני תשלומים",
           "חסרים עוד 2 תשלומים", "יש לי עוד 2 תשלומים", "נשארו רק 2 תשלומים.", "only 2 payments left",
           "I have 2 installments left", "I still have 2 payments left", "2 payments left to go",
           "Just 3 installments remaining!"]
UNCHANGED_PLAN = ["I can do 200 a month", "אפשר לפרוס ל-3 תשלומים?", "נשארו 2 תשלומים?", "אפשר 2 תשלומים",
                  "רוצה לשלם ב-2 תשלומים", "נשארו 2 תשלומים, אפשר לדחות אותם?", "נשארו 2 תשלומים ואין לי כסף",
                  "נשארו 2 תשלומים אשלם מחר", "2 payments left, can we split them?", "נשארו לי 200 שקל לחודש"]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text", REPORTS)
def test_report_is_not_a_plan_request(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.stop is Stop.PAUSE, (d.intent, d.stop)
    assert "partial" in d.tags and INSTALLMENTS_LEFT_TAG in d.tags
    assert d.reply is None and not d.auto_send and not d.plan and d.paid_agorot is None
    assert "לא בקשת פריסה" in d.owner_summary and "ביקש/ה פריסה" not in d.owner_summary
    assert "לא רשום הסדר" in d.owner_summary and d.owner_actions


def test_card_quotes_the_wording():
    assert "«נשארו לי עוד 2 תשלומים»" in _d("נשארו לי עוד 2 תשלומים").owner_summary
    assert "installments left" in _d("I have 2 installments left").owner_summary


@pytest.mark.parametrize("text", UNCHANGED_PLAN)
def test_requests_stay_plan_requests(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and INSTALLMENTS_LEFT_TAG not in d.tags


def test_other_creditor_untouched():
    d = _d("נשארו 2 תשלומים למשכנתא")
    assert d.intent is Intent.UNKNOWN and INSTALLMENTS_LEFT_TAG not in d.tags


def test_with_paid_verb_unchanged():
    d = _d("שילמתי, נשארו 2 תשלומים")
    assert d.intent is Intent.PAID_CLAIM and d.reply and INSTALLMENTS_LEFT_TAG in d.tags
