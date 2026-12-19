"""מנהל 917 (מבקר 692 · KKKKKKKKKKKKKKKKK 🔴, רגרסיה של 915): מילת תנאי / ציטוט מבטלת רק את מה שבא אחריה.
«שילמתי, חסר 300 ואם תרצו אשלים מחר» — ההצהרה «חסר 300» באה לפני «אם» ⇒ חלקי + 300, כמו לפני 915.
«שילמתי, אם חסר 300 תגידו» / «כתוב שחסר 300» / «חסר 300?» / «לא חסר 300» — כמו ב-915 (מלא, בלי «נשארו 300 ₪»).
"""
import pytest

from app.conversation import _declared_only_911, respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, חסר 300 ואם תרצו אשלים מחר", "שילמתי, נשארו עוד 300 ואם תרצו אשלים מחר",
    "שילמתי, חסר 300 — כתוב לי בחשבונית", "שילמתי, חסר 300 כתוב בהודעה שלכם",
    "I paid, 300 still missing if you want I can pay tomorrow",
])
def test_declaration_before_skip_word_is_partial_with_amount(text):
    d = _d(text)
    assert "partial" in d.tags and FULL not in _pre(d)
    assert "נשארו 300 ₪" in _pre(d)


@pytest.mark.parametrize("text", [
    "שילמתי, יש עוד 2 תשלומים ואם אפשר אשלם מחר", "I paid, 2 installments left if that is ok",
])
def test_installments_before_skip_word_is_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", [
    "שילמתי, אם חסר 300 תגידו", "שילמתי, כתוב שחסר 300", "שילמתי, חסר 300?", "שילמתי, לא חסר 300",
    "שילמתי, למה חסר 300", "I paid, it says 300 missing", "I paid, 300 is not missing", "שילמתי, חסר 300 למה?",
])
def test_915_unchanged(text):
    pre = _pre(_d(text))
    assert "נשארו 300 ₪" not in pre


@pytest.mark.parametrize("src,kept,gone", [
    ("חסר 300 ואמ תרצו אשלימ מחר", "חסר 300", "אשלימ"), ("אמ חסר 300 תגידו", "", "300"),
    ("כתוב שחסר 300", "", "300"), ("לא חסר 300", "", "300"), ("חסר 300", "חסר 300", "\0"),
])
def test_declared_only_unit(src, kept, gone):
    out = _declared_only_911(src)
    assert kept in out and gone not in out
