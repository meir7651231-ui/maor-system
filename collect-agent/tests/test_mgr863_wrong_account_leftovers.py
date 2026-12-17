"""מנהל 863 (שארית 862 → מנוע): שלושת המקרים שנשארו פתוחים אחרי תיקון «שילמתי לחשבון הלא נכון».
(א) «העברתי לחשבון שגוי» נקרא מחלוקת — כרטיס «חולק/ת על החוב» ו«נחזור אליכם אישית» — רק בגלל המילה «שגוי».
(ב) «(I) sent it to another account by mistake» נשאר «לא זיהיתי», בלי השהיה ובלי סימון.
(ג) «שילמתי 600 לחשבון הלא נכון ו-600 לחשבון שלכם» — הכרטיס אמר «הכסף לא הגיע אליכם» בלי לומר איזה חלק.
"""
import pytest

from app.conversation import PAID_WRONG_ACCOUNT_TAG, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


def _assert_wrong_account_card(d):
    assert d.intent is Intent.PAID_CLAIM and not d.secondary
    assert PAID_WRONG_ACCOUNT_TAG in d.tags
    assert d.reply is None and d.auto_send is False
    assert d.stop is Stop.PAUSE and d.pause_until is not None
    assert "לחשבון / לנמען שגוי" in d.owner_summary
    assert "חולק/ת על החוב" not in d.owner_summary and "לא זיהיתי" not in d.owner_summary
    assert any("לחשבון הנכון" in a for a in d.owner_actions)


# ── (א) «שגוי» / «מוטעה» אינם מחלוקת כשזה כל מה שנאמר ──
@pytest.mark.parametrize("text", [
    "העברתי לחשבון שגוי", "שילמתי לחשבון שגוי", "שילמתי 1,200 לחשבון שגוי", "העברנו את הכסף לחשבון בנק שגוי",
    "הפקדתי לחשבון שגוי, סליחה",
])
def test_shagui_destination_is_wrong_account_not_dispute(text):
    d = _d(text)
    _assert_wrong_account_card(d)
    assert f'"{text}"' in d.owner_summary and "הכסף לא הגיע אליכם" in d.owner_summary


@pytest.mark.parametrize("text", [
    "הסכום שגוי, העברתי לחשבון שגוי",      # יש מחלוקת אמיתית לצד הביטוי
    "החשבונית שגויה", "הסכום שגוי", "החשבון שגוי",
    "לא העברתי לחשבון שגוי",               # שלילה
    "העברתי 1200 לחשבון שגוי אבל כבר העברתי שוב",   # תשלום חוזר — נשאר כמו שהיה לפני 863
])
def test_real_dispute_untouched(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and PAID_WRONG_ACCOUNT_TAG not in d.tags
    assert "נחזור אליכם אישית" in (d.reply or "")


# ── (ב) אנגלית עם פועל העברה שהמנוע לא מכיר כתשלום ──
@pytest.mark.parametrize("text", [
    "sent it to another account by mistake", "I sent it to another account by mistake",
    "Sorry, wired it to someone else's account by mistake", "sent 1200 to the wrong company",
    "I accidentally sent it to another account",
])
def test_english_sent_to_wrong_account(text):
    d = _d(text)
    _assert_wrong_account_card(d)
    assert f'"{text}"' in d.owner_summary          # הציטוט הוא ההודעה המקורית, לא «I paid»
    assert d.paid_agorot is None or d.paid_agorot > 0


@pytest.mark.parametrize("text", [
    "you sent it to another account by mistake",   # לא הלקוח שילם
    "my bank sent it to the wrong account",
    "what if I sent it to the wrong account?", "did I send it to the wrong account",
    "if i sent it to the wrong account let me know",
    "send it to another account by mistake",        # ציווי, לא דיווח
])
def test_english_not_a_first_person_report(text):
    d = _d(text)
    assert PAID_WRONG_ACCOUNT_TAG not in d.tags and d.intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["sent to the wrong number", "you sent it to the wrong number"])
def test_english_wrong_number_still_removal(text):
    d = _d(text)
    assert d.intent is Intent.WRONG_PERSON and d.stop is Stop.PERMANENT


# ── (ג) חלוקה: הכרטיס אומר איזה חלק הלך ליעד השגוי ──
@pytest.mark.parametrize("text", [
    "שילמתי 600 לחשבון הלא נכון ו-600 לחשבון שלכם", "שילמתי 600 לחשבון שלכם ו-600 לחשבון הלא נכון",
    "שילמתי 600 בטעות לחשבון אחר ו-600 בביט",
])
def test_split_card_names_the_wrong_part(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and {"partial", PAID_WRONG_ACCOUNT_TAG} <= set(d.tags)
    assert d.reply is None and d.auto_send is False and d.pause_until is not None
    assert "חלק מהתשלום (600 ₪) הועבר לחשבון / לנמען שגוי" in d.owner_summary
    assert "יש לאמת מה התקבל בפועל" in d.owner_summary
    assert "הכסף לא הגיע אליכם" not in d.owner_summary       # חלק כן הגיע, לפי ההודעה
    assert f'"{text}"' in d.owner_summary


def test_split_large_amount_is_formatted():
    d = _d("שילמתי 1,500 לחשבון הלא נכון ו-500 לחשבון שלכם", total=200000)
    if "partial" in d.tags:
        assert "(1,500 ₪)" in d.owner_summary
    assert PAID_WRONG_ACCOUNT_TAG in d.tags and d.reply is None


@pytest.mark.parametrize("text", [
    "שילמתי 1200 לחשבון הלא נכון", "שילמתי 1200 אבל לחברה הלא נכונה", "שילמתי לחשבון הלא נכון",
])
def test_whole_payment_keeps_862_wording(text):
    d = _d(text)
    assert "כתב/ה שהתשלום הועבר לחשבון / לנמען שגוי — לפי ההודעה הכסף לא הגיע אליכם" in d.owner_summary
    assert "חלק מהתשלום" not in d.owner_summary
