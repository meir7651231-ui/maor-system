"""מנהל 912 (מבקר 688 · GGGGGGGGGGGGGGGGG 🔴): טענת תשלום + חוסר שנכתב במילים / עם k / במטבע אחר נרשמה כתשלום מלא.
חוב 1,200 ₪. לפני התיקון: «שילמתי, חסר עוד שלוש מאות», «I paid, three hundred still missing», «I paid, 1k still
missing», «I paid, $300 still missing» ⇒ «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח עצמו אמר שחסר כסף.
עכשיו: מילים / k ⇒ אותה תוצאה כמו ספרות (חלקי + שורת הסכום כשהוא קטן מהחוב); מטבע אחר ⇒ חלקי בלי סכום.
"""
import pytest

from app.conversation import _rem_words_to_digits_912, respond, stated_remainder_905
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text,left,paid", [
    ("שילמתי, חסר עוד שלוש מאות", "300", "900"), ("שילמתי, נשארו עוד שלוש מאות", "300", "900"),
    ("שילמתי, נותרו מאתיים", "200", "1,000"), ("שילמתי, חסרים עוד חמש מאות וחמישים", "550", "650"),
    ("שילמתי, חסר עוד מאה שקל", "100", "1,100"), ("שילמתי, נשאר לי לשלם שלוש מאות", "300", "900"),
    ("שילמתי, חסר עוד אלף", "1,000", "200"),
    ("I paid, three hundred still missing", "300", "900"), ("I paid, two hundred and fifty left", "250", "950"),
    ("I paid, I still owe you three hundred", "300", "900"), ("I paid, still missing four hundred", "400", "800"),
    ("I paid, a hundred shekels still missing", "100", "1,100"),
    ("I paid, 1k still missing", "1,000", "200"), ("שילמתי, חסר עוד 1 אלף", "1,000", "200"),
])
def test_word_amount_shortfall_like_digits(text, left, paid):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and d.paid_agorot is None, (d.tags, pre)
    assert f"נשארו {left} ₪" in pre and f"כ-{paid} ₪" in pre and FULL not in pre, pre
    assert left not in (d.reply or "")   # הסכום לא מאושר ללקוח


@pytest.mark.parametrize("text", [
    "שילמתי, חסר עוד אלף וחמש מאות", "שילמתי, נשארו עוד אלפיים", "I paid, two thousand still missing",
    "I paid, 2k still missing", "I paid, 1.5k still missing", "שילמתי, חסר עוד 2 אלף", "שילמתי, חסר עוד אלף ומאתיים",
])
def test_word_amount_at_or_over_debt_is_partial_without_amount(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and FULL not in pre, (d.tags, pre)
    assert "לדבריו/ה נשארו" not in pre and "שולמו כ-" not in pre


@pytest.mark.parametrize("text", [
    "I paid, $300 still missing", "שילמתי, חסר עוד 300 דולר", "שילמתי, חסר עוד 1500 דולר", "I paid, 300 dollars left",
    "I paid, three hundred dollars still missing", "שילמתי, חסרים עוד 50 דולר",
])
def test_foreign_currency_shortfall_is_partial_without_amount(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and FULL not in pre, (d.tags, pre)
    assert "לדבריו/ה נשארו" not in pre and "שולמו כ-" not in pre   # לא ממירים מטבע


@pytest.mark.parametrize("text", [
    # לא הצהרה: שאלה / תנאי / ציטוט / שלילה — גם במטבע אחר וגם במילים מעל החוב
    "שילמתי, חסר 300 דולר?", "שילמתי, אם חסר 300 דולר תגידו", "כתוב שחסר 300 דולר אבל שילמתי",
    "שילמתי, לא חסר 300 דולר",
    "I paid, it says $300 missing", "I paid, $300 is not missing",
    "שילמתי, חסר אלפיים?", "שילמתי, אם חסר אלפיים תגידו", "שילמתי, לא חסר אלפיים",
    # מילת-מספר שאינה סכום: קטן מ-100 בלי מטבע, או יחידה שאינה כסף
    # מנהל 916 (מבקר 691): «נשארו שני תשלומים» / «three payments left» יצאו מכאן — הצהרה שנשארו תשלומים היא חלקי
    # (ננעל ב-test_mgr916_installments_remaining); הסכום עדיין לא מומר (test_conversion_unit למטה).
    "שילמתי, נשארו שלושה ימים", "שילמתי, חסר עוד אחד", "I paid, two left",
    "שילמתי, נשארו מאה ימים", "I paid, a hundred days left",
    # מחסור / שארית אישיים (907 / 909) — גם במילים
    "שילמתי, חסר לי שלוש מאות לשכר דירה", "שילמתי, נשאר לי שלוש מאות לחגים", "שילמתי, חסר לי 300 דולר לשכר דירה",
    # בלי סכום / אפס
    "שילמתי, חסר עוד 0",
])
def test_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))
    assert FULL in _pre(d)


def test_dollar_debt():
    # חוב דולרי: «$300 still missing» הוא מטבע החוב ⇒ סכום; חוסר בשקלים ⇒ רק עם any_currency
    assert stated_remainder_905("i paid, $300 still missing", "USD") == 30000
    assert stated_remainder_905("i paid, three hundred dollars still missing", "USD") == 30000
    assert stated_remainder_905("i paid, 300 shekels still missing", "USD") is None
    assert stated_remainder_905("i paid, 300 shekels still missing", "USD", any_currency=True) == 30000


@pytest.mark.parametrize("src,out", [
    ("חסר עוד שלוש מאות", "חסר עוד 300"), ("three hundred still missing", "300 still missing"),
    ("1k still missing", "1000 still missing"), ("1.5k left", "1500 left"), ("חסר עוד 2 אלפ", "חסר עוד 2000"),
    ("נשארו שני תשלומים", "נשארו שני תשלומים"), ("two left", "two left"), ("שילמתי שלוש מאות", "שילמתי שלוש מאות"),
    ("and a hundred emails left", "and a hundred emails left"),
])
def test_conversion_unit(src, out):
    assert _rem_words_to_digits_912(src.replace("ם", "מ")) == out.replace("ם", "מ")


def test_any_currency_flag_only_adds_foreign():
    assert stated_remainder_905("חסר עוד 300 דולר") is None
    assert stated_remainder_905("חסר עוד 300 דולר", any_currency=True) == 30000
    assert stated_remainder_905("נשארו 2 תשלומים", any_currency=True) is None


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד שלוש מאות")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and "נשארו 300 ₪" in pre and FULL not in pre
