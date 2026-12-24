"""גבי מנוע 24.12 · QA43 D1 + E2 (היום 8.11.2026; חוב 1,200 ₪).
D1: הצעת קצב שבועי שאינה שאלה («I could do 75 per week», «how about 75 a week?», «אני יכולה 75 בשבוע») ⇒ היה «לא
זיהיתי» ⇒ בקשת פריסה + הערת-קצב בכרטיס. בלי סכום / שלילה / «next week» / «בשבוע הבא» ⇒ ללא שינוי.
E2: «שלחתי את הצ'ק (לכתובת הישנה שלכם)», «the cheque went to your old address» ⇒ היה «לא זיהיתי» ⇒ טענת תשלום (השהיה).
«לא שלחתי את הצ'ק» ⇒ לא."""
import pytest

from app.conversation import WEEKLY_PACE_NOTE_796, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "רונית לוי"}))


OFFERS = ["I could do 75 per week", "I can do 75 a week", "how about 75 a week?", "would 100 every two weeks work?",
          "I could manage 50 weekly", "אני יכולה 75 בשבוע", "מה דעתכם על 100 כל שבועיים?"]


@pytest.mark.parametrize("text", OFFERS)
def test_weekly_offer_is_plan_request_with_note(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and WEEKLY_PACE_NOTE_796 in d.owner_summary
    assert "בקישור המאובטח" not in (d.reply or "")


@pytest.mark.parametrize("text", ["I can't do 75 a week", "אני לא יכולה 75 בשבוע", "I can do it this week",
                                  "I can pay 75 next week", "אני יכולה 75 בשבוע הבא", "how about tomorrow?"])
def test_weekly_offer_controls(text):
    assert _d(text).intent is not Intent.PLAN_REQUEST


def test_monthly_offer_unchanged():
    d = _d("I can do 300 a month")
    assert d.intent is Intent.PLAN_REQUEST and WEEKLY_PACE_NOTE_796 not in d.owner_summary


@pytest.mark.parametrize("text", ["שלחתי את הצ'ק לכתובת הישנה שלכם", "שלחתי את הצ'ק", "שלחתי בדואר את ההמחאה",
                                  "the cheque went to your old address", "the check went to your office"])
def test_cheque_sent_is_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["לא שלחתי את הצ'ק", "עוד לא שלחתי את הצ'ק"])
def test_cheque_negated_controls(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["I posted the cheque to your old address", "שלחתי את הצ'ק לכתובת הישנה שלכם"])
def test_old_address_end_to_end_not_removed(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    c = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert c["phone"] and not c["opted_out"]
