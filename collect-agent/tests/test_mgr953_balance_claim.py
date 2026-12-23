"""מנהל 953 · מבקר 774 (OOOOOOOOOOOOOOOOOOOO 🟡) — טענת יתרה בעברית / בלי פועל תשלום.

(א) «שילמתי הכל חוץ מ-200» ⇒ כמו «I paid everything except 200»: partial + «נשארו 200 ₪ — כלומר שולמו כ-1,000 ₪».
(ב) טענת יתרה בלי «שילמתי», כשהיא כל ההודעה («נשאר רק 200», «I owe only 200 now») ⇒ כבר לא «הודעה שלא זיהיתי»:
    כרטיס לבעל העסק עם שני הסכומים, השהיה, **בלי מענה אוטומטי ובלי paid_agorot** — לא מנחשים אם שולם חלק או שהסכום
    שנוי במחלוקת.
הבקרות נועלות את מה שבמכוון לא השתנה: הכסף של הלקוח («נשארו לי 200»), כיס / נושה אחר, שאלה, שלילה, סכום שאינו
קטן מהחוב, מספר שאינו סכום.
"""
import pytest

from app.conversation import BALANCE_CLAIM_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _head(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי הכל חוץ מ-200", "שילמתי הכל חוץ מ 200 שקל", "שילמתי את הכול מלבד 200", "שילמתי הכל פרט ל-200 ₪",
    "העברתי כמעט הכל חוץ מ200",
])
def test_he_all_but_reports_remaining(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "partial" in d.tags
    assert "נשארו 200 ₪" in _head(d) and "1,000 ₪" in _head(d)
    assert d.paid_agorot is None


@pytest.mark.parametrize("text", [
    "נשארו לי 200 לשלם", "נשאר לנו רק 200 לתשלום", "נשאר רק 200", "נשאר עוד 200 ₪", "נותרו רק 200 שקל בלבד",
    "נשארו 200 לתשלום", "אני חייבת רק 200", "חייב לכם עוד 200", "אנחנו חייבים רק 200 בלבד.",
    "I owe only 200 now", "I still owe 200", "we only owe you 200", "I owe just 200",
    "only 200 left to pay", "there's just 200 remaining to pay", "200 to go", "200 still owed",
])
def test_bare_balance_claim_is_a_card_without_auto_reply(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and BALANCE_CLAIM_TAG in d.tags and "partial" in d.tags
    assert d.reply is None and d.auto_send is False and d.paid_agorot is None
    assert d.stop is Stop.PAUSE
    head = _head(d)
    assert "200 ₪" in head and "1,000 ₪" in head and "1,200 ₪" in head and "שנוי במחלוקת" in head
    assert text.strip() in d.owner_summary


def test_amount_with_thousands_and_agorot():
    d = _d("נשאר רק 1,500.50", total=400000)
    assert BALANCE_CLAIM_TAG in d.tags and "1,500.50 ₪" in _head(d) and "2,499.50 ₪" in _head(d)


@pytest.mark.parametrize("text", [
    "נשארו לי 200",                       # הכסף של הלקוח/ה, לא יתרת החוב
    "נשאר רק 200 בבנק", "נשארו לי 200 בחשבון",
    "אני חייבת רק 200 לחברת החשמל", "I owe only 200 to the bank",
    "נשאר רק 200?", "do I owe only 200 now?",
    "לא נשאר רק 200", "I don't owe only 200",
    "נשאר רק 1200", "נשאר רק 5000",       # לא קטן מהחוב
    "נשאר רק 2", "only 2 days left", "נשאר רק שבוע",
    "I owe 200",                          # בלי only / still / now — לא נגענו
    "only 200 left",                      # בלי «to pay» — עמום (הכסף שלי?)
])
def test_controls_stay_out_of_the_gate(text):
    assert BALANCE_CLAIM_TAG not in _d(text).tags


def test_controls_keep_their_route():
    # מנהל 955 (מבקר 776): ספירת תשלומים אינה טענת יתרה (953) — וגם לא בקשת פריסה: כרטיס installments_left_claim
    d = _d("נשארו רק 2 תשלומים")
    assert BALANCE_CLAIM_TAG not in d.tags and "installments_left_claim" in d.tags
    assert d.intent is not Intent.PLAN_REQUEST
    d = _d("I paid everything except 200")
    assert d.intent is Intent.PAID_CLAIM and BALANCE_CLAIM_TAG not in d.tags and "1,000" in _head(d)
    d = _d("שילמתי, נשאר רק 200")        # עם פועל תשלום — המסלול הרגיל, עם מענה
    assert d.intent is Intent.PAID_CLAIM and BALANCE_CLAIM_TAG not in d.tags and d.reply
    assert BALANCE_CLAIM_TAG not in _d("שילמתי הכל חוץ מהריבית").tags
    assert _d("הכל בסדר חוץ מ-200").intent is Intent.UNKNOWN
