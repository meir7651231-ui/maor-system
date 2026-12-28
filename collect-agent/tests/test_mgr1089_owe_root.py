"""מנהל 1089 (שארית 1088 ה + א): שורש הקריאה «חייבים לי כסף» ⇒ קושי, ו«אתם חייבים לי» בלי מושא.

השורש: תבנית הקושי «(חייבים|חייב) לי כסף» (צד שלישי חייב ללקוח — «הבוס חייב לי כסף») תפסה גם כשהנושא הוא העסק
(«אתם חייבים לי כסף»), ו-1088 רק עקף את זה בדיעבד. עכשיו התבנית עצמה לא חלה כשהנושא הוא העסק, ולכן גם בתוך משפט
ארוך («אמרתם שאתם חייבים לי כסף», «אני חושבת שאתם חייבים לי כסף מהפעם הקודמת») אין יותר טיוטת פריסה.
(א): «אתם חייבים לי» / «you owe me» כהודעה שלמה, בלי מושא ⇒ מחלוקת (היה «לא זיהיתי», התזכורות המשיכו).
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אתם חייבים לי", "אתה חייב לי", "אתם חייבים לנו", "אתם עדיין חייבים לי", "העסק חייב לי", "אתם חייבים לי?",
    "you owe me", "you owe me!", "you still owe us", "the company owes me",
    # בתוך משפט ארוך — היה קושי + טיוטת פריסה
    "אמרתם שאתם חייבים לי כסף", "אני חושבת שאתם חייבים לי כסף מהפעם הקודמת", "אין לי כסף, כשאתם חייבים לי כסף",
])
def test_business_owes_me_is_dispute_no_plan(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert d.escalate is Escalation.URGENT and not d.plan
    assert "תשלומים" not in d.reply and "לפרוס" not in d.reply
    assert text[:40] in d.owner_summary


@pytest.mark.parametrize("text", ["אתם חייבים לי כסף", "אתם חייבים לי כסף ואשלם מחר", "החברה חייבת לי כסף",
                                  "אמרתם שאתם חייבים לי כסף", "את חייבת לי כסף"])
def test_root_never_offers_plan_when_business_is_the_debtor(text):
    d = _d(text)
    assert d.intent is not Intent.CANT_PAY and not d.plan
    assert "תשלומים" not in d.reply


# ── צד שלישי / סתמי חייב ללקוח — נשאר קושי (כמו קודם), כולל צורת הנקבה שלא נתפסה ──
@pytest.mark.parametrize("text", ["חייבים לי כסף", "הם חייבים לי כסף", "הבוס חייב לי כסף",
                                  "לקוחות חייבים לי כסף, אשלם כשיעבירו", "אמא שלי חייבת לי כסף",
                                  "החברה שלי חייבת לי כסף"])
def test_third_party_owes_me_stays_hardship(text):
    assert _d(text).intent is Intent.CANT_PAY


# ── לא מחלוקת: מושא שאינו כסף, שלילה, ניב, שאלה באנגלית, הלקוח הוא החייב ──
@pytest.mark.parametrize("text", ["אתם חייבים לי תשובה", "you owe me an explanation", "you owe me one",
                                  "you owe me big time", "you owe me nothing", "אתם לא חייבים לי", "you don't owe me",
                                  "do you owe me?", "אני חייב לכם", "חייבים לי"])
def test_not_a_counter_claim(text):
    assert _d(text).intent is not Intent.DISPUTE
