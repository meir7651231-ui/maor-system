"""מנהל 939 · QA38-749 (הכללה מבנית) — משלם/ת-צד-ג׳ בהווה, בלי מועד.

לפני: «אמא שלי מטפלת בתשלום הזה», «my employer covers this invoice», «my insurer is handling the payment»
⇒ UNKNOWN «לא זיהיתי» בלי השהיה — התזכורות המשיכו לצאת ללקוח/ה שאמר/ה שמישהו אחר משלם, ובעל העסק לא ידע
שצריך אולי לפנות לגורם אחר. הכלל של מבקר 749 הכיר רק «is paying this / it» ו«… שלי משלמת / מכסה».
כאן הכלל מבני: משלם/ת-צד-ג׳ + פועל טיפול / כיסוי בהווה + מושא-תשלום.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

THIRD_PARTY = [
    # ארבע הזרימות של סט #38
    "הביטוח מכסה את זה", "אמא שלי מטפלת בתשלום הזה", "my employer covers this invoice",
    "my insurer is handling the payment",
    # אותו מבנה במילים אחרות
    "בעלי מטפל בזה", "אבא שלי משלם את החשבון הזה", "בעלי משלם את זה", "אשתי מטפלת בתשלום",
    "חברת הביטוח מטפלת בתשלום", "רואה החשבון שלי מטפל בזה", "ההורים שלי דואגים לתשלום",
    "אמא שלי משלמת את החשבון שלי",
    "my company pays this invoice", "my insurance company is covering this bill",
    "my parents are taking care of the payment", "my dad pays for this", "my wife is dealing with this invoice",
    "my accountant is sorting out the payment", "the insurance covers this", "my insurance will cover the bill",
    "my boss handles the payments, ask him", "our parents cover this",
]
# מה שאינו «מישהו אחר משלם את החוב הזה» — אסור שישהה כהבטחה
NOT_THIRD_PARTY = [
    # מושא שאינו תשלום
    "אמא שלי מטפלת בי", "my mom is paying attention", "my employer covers health insurance",
    "my employer covers nothing", "my company is handling the project", "my mom is handling my wedding",
    # תשלום אחר / של מישהו אחר
    "אמא שלי מטפלת בתשלום אחר", "אמא שלי משלמת את החשבון שלה", "my husband pays his bills",
    "my mom is paying my brother's bill",
    # «pays the bills» = ביטוי של הכנסה
    "my job pays the bills but not this month", "my job barely pays the bills", "my work pays the bills",
    # שאלה / שלילה
    "does my insurance cover this?", "is my insurance covering this?", "my insurance doesn't cover this",
    "הביטוח לא מכסה את זה",
]
# שלילה מפורשת של משלם-צד-ג׳ נשארת מחלוקת; עבר נשאר טענת תשלום
DISPUTE = ["אמא שלי לא משלמת את זה", "my husband is not paying this", "אבא שלי כבר לא משלם את זה"]
PAID = ["בעלי כבר שילם", "my husband paid this", "אמא שלי שילמה את זה אתמול"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", THIRD_PARTY)
def test_third_party_payer_present_pauses(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (text, d.intent)
    assert d.stop is Stop.PAUSE, (text, d.stop)


@pytest.mark.parametrize("text", NOT_THIRD_PARTY)
def test_not_third_party_payer_is_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE, (text, d.intent)


@pytest.mark.parametrize("text", DISPUTE)
def test_negated_third_party_stays_dispute(text):
    assert _d(text).intent is Intent.DISPUTE, text


@pytest.mark.parametrize("text", PAID)
def test_past_third_party_stays_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM, text


@pytest.mark.parametrize("text", ["אמא שלי מטפלת בתשלום הזה", "my insurer is handling the payment"])
def test_e2e_third_party_payer_pauses_and_debt_stays_open(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))
    assert row["paused_reason"], text
