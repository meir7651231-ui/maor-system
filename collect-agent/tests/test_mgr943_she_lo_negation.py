"""מנהל 943 · מבקר 765 (FFFFFFFFFFFFFFFFFFFF 🔴): «שלא» / «שטרם» / «כשלא» לפני פועל התשלום = שלילה.

לפני: «סליחה שלא שילמתי» ⇒ PAID_CLAIM — לבעל העסק «טוען/ת ששילם/ה 1,200 ₪» + השהיה, כשהלקוח/ה מודה שלא שילם/ה.
אחרי: לא PAID_CLAIM ואין השהיה בגלל «תשלום» שלא נטען. שלילה כפולה / ציטוט של טענת העסק נשארים כמו קודם.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

ADMITS = [
    "סליחה שלא שילמתי", "מצטערת שלא שילמתי", "סליחה שלא שילמנו", "חבל שלא שילמנו בזמן",
    "זה שלא שילמנו זה בגלל בעלי", "סליחה שלא העברתי", "מצטער שטרם שילמתי", "סליחה שטרם שילמנו",
    "נכון שלא שילמתי", "אני יודעת שלא שילמתי", "כשלא שילמנו קיבלנו הודעה", "סליחה ושלא שילמתי בזמן",
    "מתנצלת שלא שילמתי את החשבונית", "סליחה שמעולם לא שילמתי", "זה בגלל בעלי שלא שילמנו",
]
# הודאה באי-תשלום בלי שום אות אחר ⇒ כרטיס לבעל העסק, בלי השהיה
PLAIN_UNKNOWN = ["סליחה שלא שילמתי", "מצטערת שלא שילמתי", "סליחה שלא שילמנו", "חבל שלא שילמנו בזמן",
                 "נכון שלא שילמתי", "מצטער שטרם שילמתי"]
# שלילה כפולה / ציטוט טענת העסק / טענת תשלום אמיתית בהמשך — לא השתנה
STILL_PAID = [
    "אין מצב שלא שילמתי", "לא יכול להיות שלא שילמתי", "זה לא נכון שלא שילמתי", "מי אמר שלא שילמתי?",
    "אין סיכוי שלא שילמנו את זה", "לא ייתכן שלא שילמנו", "כתבתם שלא שילמתי, שילמתי ביום ראשון",
    "אתם טוענים שלא שילמתי אבל שילמתי", "כתוב לי שלא שילמתי", "סליחה שלא שילמתי, שילמתי עכשיו",
    "שילמנו", "שילמתי אתמול", "כבר שילמתי",
]
STILL_NOT_PAID = ["עוד לא שילמנו", "לא שילמנו עדיין", "סליחה שעוד לא שילמתי", "שכחתי ולא שילמתי", "טרם שילמתי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ADMITS)
def test_she_lo_is_negation(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.owner_summary)
    assert Intent.PAID_CLAIM not in d.secondary
    assert "ששילם" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", PLAIN_UNKNOWN)
def test_plain_admission_goes_to_owner_without_pause(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.owner_summary)
    assert d.stop is Stop.NONE
    assert text in d.owner_summary


@pytest.mark.parametrize("text", STILL_PAID)
def test_double_negation_and_real_claims_unchanged(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", STILL_NOT_PAID)
def test_existing_negations_unchanged(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


def test_reason_after_admission_still_read():
    d = _d("ברור שלא שילמתי, אין לי כסף")
    assert d.intent is Intent.CANT_PAY
