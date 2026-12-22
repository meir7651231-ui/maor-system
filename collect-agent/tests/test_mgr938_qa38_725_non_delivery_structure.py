"""מנהל 938 · QA38-725 (הכללה מבנית) — טענת אי-אספקה מהכיוון של הלקוח/ה.

לפני: «הסרטון מהאירוע עוד לא הגיע אליי», «you never sent me the report», «the furniture never arrived»,
«עדיין לא קיבלתי את התוכניות שהזמנתי» ⇒ UNKNOWN «לא זיהיתי» בלי השהיה — התזכורות המשיכו לצאת ללקוח/ה שאומר/ת שלא
קיבל/ה את מה ששילמו עליו, ובעל העסק לא ראה מחלוקת. התיקונים הקודמים (מבקר 725, QA #36 / #37) היו רשימות של
שמות-עצם ופעלים בסביל; כאן הכלל מבני: כל תוצר + «לא הגיע אליי» / «לא קיבלתי את ה…» / «you never sent me the…» /
«the … never arrived». מה שאינו תוצר — מסמכי-תשלום, הודעות, כסף, משכורת — נשאר כמו שהיה (בקשת עותק / קושי לשלם).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

NON_DELIVERY = [
    # ארבע הזרימות של סט #38
    "הסרטון מהאירוע עוד לא הגיע אליי", "you never sent me the report", "the furniture never arrived",
    "עדיין לא קיבלתי את התוכניות שהזמנתי",
    # אותו מבנה במילים אחרות
    "השמלה מעולם לא הגיעה אליי", "הציוד אף פעם לא הגיע אלינו", "ההזמנה אף פעם לא הגיעה",
    "לא קיבלנו עדיין את הרהיטים", "the photos never arrived", "our sofa still hasn't arrived",
    "you haven't sent us the drawings", "you didn't give me the keys",
]
# לא תוצר: מסמך-תשלום / הודעה / כסף / משכורת / ביטוי-זמן — אסור שיהפכו למחלוקת
NOT_DISPUTE = [
    "לא קיבלתי את החשבונית", "החשבונית לא הגיעה אליי", "הקישור לא הגיע אליי", "לא קיבלתי את ההודעה",
    "לא קיבלתי את המשכורת", "המשכורת עוד לא הגיעה אליי", "לא קיבלתי את הכסף עדיין", "התור שלי עוד לא הגיע",
    "the invoice never arrived", "you never sent me the invoice", "you never sent me the new invoice",
    "you never sent me the link", "you never sent me the payment link", "you never gave me the bank details",
    "my salary never arrived", "the money never arrived", "the bank transfer never arrived",
    "my tax refund hasn't arrived", "the email never arrived", "the reminder never came", "the time never came",
    # רגרסיות שנתפסו בסוויטה המלאה: אדם שלא הגיע (שגרת חוג, מבקר 137) והנחה שלא ניתנה (מנהל 890) אינם תוצר
    "the teacher didnt show up today, is class tomorrow?", "the teacher never came", "my son never came to class",
    "לא קיבלתי את ההנחה", "the discount never arrived",
]
# וטו 134 נשאר בתוקף: מי שמבטיח/ה לשלם אינו/ה במחלוקת דחופה
PROMISE = ["the couch hasn't arrived but I'll pay tomorrow", "you never sent me the photos, I'll pay when they arrive"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", NON_DELIVERY)
def test_non_delivery_is_dispute_and_pauses(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (text, d.intent)
    assert d.stop is Stop.PAUSE, (text, d.stop)


@pytest.mark.parametrize("text", NOT_DISPUTE)
def test_payment_docs_and_money_are_not_dispute(text):
    assert _d(text).intent is not Intent.DISPUTE, text


@pytest.mark.parametrize("text", PROMISE)
def test_promise_to_pay_still_wins(text):
    assert _d(text).intent is Intent.PROMISE, text


def test_e2e_non_delivery_pauses_reminders(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "הסרטון מהאירוע עוד לא הגיע אליי")
    row = dict(svc.db.one("SELECT opted_out FROM customers WHERE id=1"))
    assert row["opted_out"] == 0          # מחלוקת משהה, לא מסירה
