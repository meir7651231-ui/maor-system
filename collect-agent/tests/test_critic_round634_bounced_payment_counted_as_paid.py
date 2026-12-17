"""מבקר 634 (EEEEEEEEEEEEEEE 🟠, תקיפת מנהל 846/632): תשלום שנכשל («צ'ק שחזר», «כרטיס שנדחה») נספר כשולם.
חוב 1,200 ₪.
(א) בחלוקה: «שילמתי 600 בביט ו-600 בצ'ק שחזר», «שילמתי 600 בביט ו-600 בכרטיס שנדחה», «שילמתי 600 בביט ו-600
בהעברה שעוד לא יצאה» ⇒ 1,200 בלי תג (סיכום 846 בולע את החלק שנכשל). מנגד «600 בביט ו-600 נדחה» / «600 במזומן ו-600
בצ'ק דחוי» ⇒ partial 600 (תקין).
(ב) יחיד: «שילמתי 1200 בצ'ק שחזר» / «שילמתי 1200 בכרטיס שנדחה» ⇒ PAID_CLAIM רגיל בלי תג: הלקוח מקבל «תודה שעדכנתם…
עצרנו את התזכורות», התזכורות מושהות, והכרטיס «טוען/ת ששילם/ה 1,200 ₪» — בלי מילה על כך שהתשלום נכשל.
בקרות: «שילמתי 600 בביט ו-600 בהעברה» ⇒ 120000; «שילמתי 600 בביט ו-600 נדחה» ⇒ partial; «שילמתי 1200 בצ'ק» בלי תג.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

FAILED_SPLIT = [
    "שילמתי 600 בביט ו-600 בצ'ק שחזר",
    "שילמתי 600 בביט ו-600 בכרטיס שנדחה",
    "שילמתי 600 בביט ו-600 בהעברה שעוד לא יצאה",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEE: החלק שנכשל נספר ⇒ 1,200 בלי תג")
@pytest.mark.parametrize("text", FAILED_SPLIT)
def test_failed_part_not_counted(text):
    d = _d(text)
    assert d.paid_agorot != 120000 or d.tags, (d.paid_agorot, d.tags)


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEE: תשלום שנכשל ⇒ PAID_CLAIM רגיל + תודה")
@pytest.mark.parametrize("text", ["שילמתי 1200 בצ'ק שחזר", "שילמתי 1200 בכרטיס שנדחה"])
def test_failed_payment_not_plain_paid(text):
    d = _d(text)
    assert d.intent != Intent.PAID_CLAIM or d.tags, (d.intent, d.tags, d.owner_summary)


def test_control_method_split_full():
    assert _d("שילמתי 600 בביט ו-600 בהעברה").paid_agorot == 120000


@pytest.mark.parametrize("text", ["שילמתי 600 בביט ו-600 נדחה", "שילמתי 600 במזומן ו-600 בצ'ק דחוי"])
def test_control_rejected_part_partial(text):
    assert "partial" in _d(text).tags


def test_control_plain_check():
    d = _d("שילמתי 1200 בצ'ק")
    assert d.intent == Intent.PAID_CLAIM and d.tags == ()


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEE: מקצה לקצה — הכרטיס «טוען/ת ששילם/ה 1,200»")
def test_end_to_end_bounced_check(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 בביט ו-600 בצ'ק שחזר")
    card = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"].split("ההודעה:")[0]
    assert "1,200 ₪." not in card.split("מתוך")[0], card
