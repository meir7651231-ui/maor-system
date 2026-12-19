"""מנהל 919 (מבקר 693 · LLLLLLLLLLLLLLLLL 🔴): חוסר שנכתב כאחוז / שבר עם פועל-חוסר ⇒ חלקי, לא תשלום מלא.
«שילמתי, חסר עוד 50%» / «חסרים עוד 30 אחוז» / «חסר עוד רבע» / «I paid, 50% still missing» — קודם נרשמו 1,200 מלא
והתזכורות הושהו. האחוז לא מומר לסכום. שאלה / תנאי / שלילה / 0% / מחסור אישי / יחידה אחרת — כמו קודם.
"""
import pytest

from app.conversation import respond, shortfall_fraction_919
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, חסר עוד 50%", "שילמתי, חסרים עוד 30 אחוז", "שילמתי, חסרים עוד שלושים אחוז", "שילמתי, חסר עוד רבע",
    "שילמתי, חסרה עוד מחצית", "שילמתי, חסר שליש", "שילמתי, חסר עוד 100%", "שילמתי, חסר 50% ואם תרצו אשלים מחר",
    "I paid, 50% still missing", "I paid, 25 percent still missing", "I paid, a quarter still missing",
    "I paid, still missing 25%", "I paid, 30% unpaid", "I paid, one third is still outstanding",
])
def test_percent_or_fraction_shortfall_is_partial_without_amount(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and FULL not in pre
    assert "חלק מתוך 1,200 ₪" in pre and "נשארו" not in pre   # לא ממירים אחוז לסכום


@pytest.mark.parametrize("text", [
    "שילמתי, לא חסר 50%", "שילמתי, חסר 50%?", "שילמתי, אם חסר 50% תגידו", "שילמתי, חסר עוד 0%",
    "שילמתי, חסר לי 50% מהמשכורת", "שילמתי, קיבלתי 10% הנחה", "שילמתי 100%", "שילמתי, חסר רבע שעה",
    "שילמתי, נשאר רבע שעה עד שזה יעבור", "I paid, nothing is missing", "I paid, 50% is not missing",
    "I paid in full, 0% left", "I paid, battery 20% left", "שילמתי הכל, לא נשאר אחוז",
])
def test_not_a_declared_shortfall_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags and FULL in _pre(d)


@pytest.mark.parametrize("text", [
    "שילמתי, נשארו עוד 50%", "I paid, 50% left to pay", "שילמתי, חסר עוד חצי", "שילמתי 50%",
])
def test_previously_partial_unchanged(text):
    assert "partial" in _d(text).tags


def test_unit():
    assert shortfall_fraction_919("שילמתי, חסרים עוד 30 אחוזים")
    assert not shortfall_fraction_919("שילמתי, חסר עוד 0%")
    assert not shortfall_fraction_919("שילמתי 50%")
