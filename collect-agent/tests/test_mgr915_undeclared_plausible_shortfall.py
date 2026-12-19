"""מנהל 915 (שארית 911 (א) 🟠): טענת תשלום + סכום-חוסר **סביר** שאינו הצהרה של הלקוח.
חוב 1,200 ₪. קודם: «שילמתי, לא חסר 300» / «חסר 300?» / «אם חסר 300 תגידו» / «כתוב שחסר 300 אבל שילמתי» ⇒ לבעל העסק
«טוען/ת ששילם/ה חלק … (לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪)» — דברים שהלקוח לא אמר.
עכשיו: אותו כלל של 911 לסכום לא-סביר — רק מה שהלקוח מצהיר בעצמו (`_declared_only_911`) נחשב; שאלה / תנאי / ציטוט /
שלילה ⇒ טענת תשלום רגילה (מלא, «התזכורות הושהו עד שתבדקו»), בלי סכום-יתרה מומצא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, לא חסר 300", "שילמתי, לא חסרים 300 שקל", "שילמתי, חסר 300?", "שילמתי. חסר עוד 300?",
    "שילמתי, אם חסר 300 תגידו", "כתוב שחסר 300 אבל שילמתי", "שילמתי, אמרו לי שחסר 300",
    "שילמתי, נשאר 300?", "שילמתי, אם נשאר 300 תגידו", "שילמתי, אני חייב לכם עוד 300?",
    "I paid, it says 300 missing", "I paid, is 300 still missing?", "I paid, if 300 is still missing let me know",
    "I paid, they told me 300 is missing",
])
def test_undeclared_plausible_shortfall_is_not_reported(text):
    d = _d(text)
    pre = _pre(d)
    assert "לדבריו/ה נשארו" not in pre and "שולמו כ-" not in pre, pre
    assert "partial" not in d.tags, (d.tags, pre)
    assert FULL in pre


@pytest.mark.parametrize("text", [
    "שילמתי, חסר עוד 300", "שילמתי אבל חסרים 300", 'שילמתי, חסר 300 ש"ח', "I paid but 300 is still missing",
    "שילמתי, חסר 300? כן חסר 300",          # שאלה ואחריה הצהרה — ההצהרה נחשבת
    "שילמתי, לא חסר כלום, חסר עוד 300",      # שלילה בחלק אחד, הצהרה בחלק אחר
])
def test_declared_plausible_shortfall_still_shows_amount(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags
    assert "נשארו 300 ₪" in pre and "900 ₪" in pre


def test_declared_amount_replaces_undeclared_one():
    # «חסר 300?» היא שאלה; «נשאר עוד 200» היא ההצהרה ⇒ היתרה המוצגת היא 200, לא 300
    pre = _pre(_d("שילמתי, חסר 300? נשאר עוד 200"))
    assert "נשארו 200 ₪" in pre and "נשארו 300 ₪" not in pre


def test_declared_remainder_without_amount_stays_partial():
    # «נשאר עוד קצת» היא הצהרה (899) ⇒ חלקי; הסכום שבשאלה לא מוצג
    d = _d("שילמתי, נשאר עוד קצת, חסר 300?")
    pre = _pre(d)
    assert "partial" in d.tags and "נשארו 300 ₪" not in pre


def test_undeclared_plausible_then_declared_oversized_is_partial_without_amount():
    # התנאי («אם חסר 300») לא נחשב; ההצהרה («חסר עוד 1500», יותר מהחוב) ⇒ חלקי בלי סכום, כמו 911
    d = _d("שילמתי, אם חסר 300 תגידו, אבל חסר עוד 1500")
    pre = _pre(d)
    assert "partial" in d.tags and FULL not in pre
    assert "לדבריו/ה נשארו" not in pre and "שולמו כ-" not in pre
