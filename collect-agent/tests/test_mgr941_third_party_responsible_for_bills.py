"""מנהל 941 · מבקר 763 (DDDDDDDDDDDDDDDDDDDD) — משלם/ת-צד-ג׳ בניסוח אחריות כללית, ומוסד משלם.

לפני: «בעלי אחראי על החשבונות», «my husband handles the bills», «my accountant handles payments»,
«the school pays for it» ⇒ UNKNOWN «לא זיהיתי» בלי השהיה — התזכורות המשיכו לצאת ללקוח/ה שאמר/ה שמישהו
אחר מטפל בתשלומים, בעוד הניסוח השכן («אמא שלי מטפלת בתשלום הזה», מנהל 939) משהה.
אחרי: הבטחה + השהיה + כרטיס לבעל העסק, כמו 939. החוב נשאר פתוח.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

THIRD_PARTY = [
    # ארבעת המשפטים של המבקר
    "בעלי אחראי על החשבונות", "my husband handles the bills", "my accountant handles payments",
    "the school pays for it",
    # אותו מבנה במילים אחרות
    "אשתי מטפלת בתשלומים", "רואה החשבון שלי מנהל את הכספים", "אמא שלי אחראית על זה",
    "ההורים שלי אחראים על התשלומים", "בית הספר משלם על זה", "הקיבוץ מכסה את זה", "העירייה מממנת את זה",
    "my wife takes care of the bills", "my parents handle the finances",
    "my husband is in charge of all the bills", "my partner is responsible for the payments",
    "our accountant deals with invoices", "the company is paying for it", "the university covers this",
    # «מממנ…»: normalize מכווץ «מממ» ל«ממ» — הכללים של 749 / 939 כתבו «מממנ» ולא תפסו אף פעם
    "אמא שלי מממנת את זה", "הביטוח שלי מממן את החוב",
]
# תפקיד / תשלומים של מקום אחר, שלילה, עבר, שאלה, דובר/ת עצמו/ה — אסור שישהו כהבטחה
NOT_THIRD_PARTY = [
    "בעלי לא אחראי על החשבונות", "my husband doesn't handle the bills",
    "my husband handled the bills", "בעלי היה אחראי על החשבונות",
    "בעלי אחראי על החשבונות בעבודה שלו", "my husband handles the bills at his work",
    "my wife handles accounts for a law firm", "אמא שלי מטפלת בחשבון של אחי",
    "אני אחראי על החשבונות", "who handles the bills?",
    "בעלי אחראי על הילדים", "my husband handles the kids",
    "does the school pay for it?", "the school doesn't pay for it", "בית הספר לא משלם על זה",
    # «pays the bills» = ביטוי של הכנסה (נעול ב-939) — הכלל החדש לא פותח אותו
    "my job pays the bills", "my work pays the bills", "my husband pays his bills",
    # תשלומים אחרים; «ממנו» אינו «מממן»
    "אמא שלי מטפלת בתשלום אחר", "אשתי מטפלת בתשלומים אחרים", "אמא שלי קיבלה ממנו את זה",
    # הפניה עם פרטי קשר נשארת במסלול ההפניה לצד שלישי (QA32: כרטיס עם הפרטים, לא הבטחה)
    "My husband takes care of the bills - please email him at moshe@example.net",
    "בעלי אחראי על החשבונות, תתקשרו אליו 052-1234567",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", THIRD_PARTY)
def test_third_party_responsible_pauses(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (text, d.intent)
    assert d.stop is Stop.PAUSE, (text, d.stop)
    assert d.promise_date is None, (text, d.promise_date)


@pytest.mark.parametrize("text", NOT_THIRD_PARTY)
def test_not_third_party_is_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE, (text, d.intent)


def test_institution_paid_in_past_stays_paid_claim():
    assert _d("the company paid for it").intent is Intent.PAID_CLAIM
