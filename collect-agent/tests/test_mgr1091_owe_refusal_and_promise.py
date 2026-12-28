"""מנהל 1091 (שארית 1089 ג + א): טענת-חוב-הפוכה יחד עם סירוב, ויחד עם הבטחה.

(ג) «אתם חייבים לי, אז אני לא משלם» / «אני לא משלם כי אתם חייבים לי» יצאו «לא זיהיתי» והתזכורות המשיכו, אף שכל חלק
    לבדו כבר מחלוקת. עכשיו מחלוקת: השהיה, כרטיס 🔴 עם ציטוט ההודעה, בלי הצעת פריסה.
(א) «אתם חייבים לי כסף ואשלם מחר» — ההבטחה נרשמת כמו קודם, ועכשיו לבעל העסק שורה מפורשת על הטענה + תג.
"""
import pytest

from app.conversation import COUNTER_CLAIM_PROMISE_TAG_1091, Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ── (ג) טענה בלי מושא + סירוב ⇒ מחלוקת ──
@pytest.mark.parametrize("text", [
    "אתם חייבים לי, אז אני לא משלם", "אתם חייבים לי אז אני לא משלם", "אני לא משלם, אתם חייבים לי",
    "אני לא משלם כי אתם חייבים לי", "אתם חייבים לי. לא משלם",
])
def test_counter_claim_plus_refusal_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert d.escalate is Escalation.URGENT and not d.plan and d.promise_date is None
    assert "תשלומים" not in (d.reply or "")
    assert text[:40] in d.owner_summary


# בקרות: מושא שאינו כסף / שלילה / החלק השני אינו סירוב ⇒ לא מחלוקת דרך הכלל הזה
@pytest.mark.parametrize("text", ["אתם חייבים לי תשובה, אז אני לא משלם", "אתם לא חייבים לי, אז אני משלם",
                                  "אתם חייבים לי, תודה", "אתם חייבים לי, אז אשלם מחר"])
def test_refusal_rule_stays_narrow(text):
    assert _d(text).intent is not Intent.DISPUTE


# ── (א) טענה + הבטחה ⇒ ההבטחה נשארת, הטענה מסומנת ──
@pytest.mark.parametrize("text", [
    "אתם חייבים לי כסף ואשלם מחר", "אשלם מחר אבל אתם חייבים לי כסף", "אתם חייבים לי 300 שקל ואשלם מחר",
    "you owe me money and I will pay tomorrow", "the company owes me $50 but I'll pay friday",
])
def test_promise_with_counter_claim_is_flagged(text):
    d, plain = _d(text), _d("אשלם מחר")
    assert d.intent is Intent.PROMISE and d.promise_date is not None and not d.plan
    assert COUNTER_CLAIM_PROMISE_TAG_1091 in d.tags
    assert "העסק חייב לו/לה כסף" in d.owner_summary and text[:40] in d.owner_summary
    assert any("חייב לו/לה כסף" in a for a in d.owner_actions)
    # אותו מענה ואותה הסלמה כמו הבטחה רגילה — רק הכרטיס משתנה
    assert d.escalate is plain.escalate and d.stop is plain.stop and d.auto_send is plain.auto_send


def test_promise_without_date_is_flagged_too():
    d = _d("אתם חייבים לי כסף אבל אשלם")
    assert d.intent is Intent.PROMISE and COUNTER_CLAIM_PROMISE_TAG_1091 in d.tags


# בקרות: תנאי, שאלה, שלילה, מושא שאינו כסף, צד שלישי, הבטחה רגילה ⇒ בלי התג
@pytest.mark.parametrize("text", [
    "אם אתם חייבים לי כסף אשלם מחר", "if you owe me money I will pay tomorrow", "אתם חייבים לי כסף ואשלם מחר?",
    "you don't owe me money, I will pay tomorrow", "אתם חייבים לי תשובה ואשלם מחר", "הבוס חייב לי כסף ואשלם מחר",
    "הם חייבים לי כסף ואשלם מחר", "אשלם מחר", "I will pay tomorrow",
])
def test_no_flag_when_not_a_counter_claim(text):
    d = _d(text)
    assert COUNTER_CLAIM_PROMISE_TAG_1091 not in d.tags
    assert "העסק חייב לו/לה כסף" not in d.owner_summary
