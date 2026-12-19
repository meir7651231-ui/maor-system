"""מנהל 911 (מבקר 687 · FFFFFFFFFFFFFFFFF 🔴): טענת תשלום + «חסר עוד X» כש-X שווה לחוב או גדול ממנו.
חוב 1,200 ₪. קודם: הסכום הלא-סביר נזרק יחד עם אות-החלקיות ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו», אף שהלקוח עצמו אמר
שחסר כסף. עכשיו: חלקי בלי שורת סכום («לבדוק ולעדכן יתרה»), כמו «יש עוד 1500 לשלם» ב-906.
שאלה / תנאי / ציטוט / שלילה אינם הצהרה ונשארים כמו לפני התיקון.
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
    "שילמתי, חסר עוד 1500", "שילמתי, חסר עוד 1200", "שילמתי, חסרים 5000", 'שילמתי, חסר 1500 ש"ח',
    "שילמתי. חסר עוד 1,500 ₪", "שילמתי אבל חסרים 1500", "שילמתי, חסר 1500.50",
    "I paid, 2000 still missing", "I paid but 1500 is still missing", "I paid, still missing 1500",
])
def test_oversized_shortfall_is_partial_without_amount(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags, (d.tags, pre)
    assert FULL not in pre
    assert "לדבריו/ה נשארו" not in pre and "שולמו כ-" not in pre   # הסכום הלא-סביר לא מוצג לבעל העסק


@pytest.mark.parametrize("text", [
    "שילמתי, חסר 1500?", "שילמתי, אם חסר 1500 תגידו", "שילמתי, לא חסר 1500", "שילמתי, לא חסרים 1500 שקל",
    "כתוב שחסר 1500 אבל שילמתי", "I paid, it says 1500 missing", "I paid, 1500 is not missing",
    "שילמתי, חסר עוד 0",   # «חסר עוד 1500 דולר» עבר ל-912: חוסר במטבע אחר ⇒ חלקי בלי סכום
    "שילמתי, חסר לי 1500 לשכר דירה", "I paid, I'm 1500 short for rent", "שילמתי, נשאר לי 1500 לחגים",
])
def test_not_a_declaration_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))
    assert FULL in _pre(d)


def test_plausible_shortfall_still_shows_amount():
    pre = _pre(_d("שילמתי, חסר עוד 300"))
    assert "נשארו 300 ₪" in pre and "900 ₪" in pre


def test_explicit_paid_amount_wins():
    d = _d("שילמתי 1200, חסר עוד 1500")
    assert "partial" not in d.tags and FULL in _pre(d)


def test_declared_only_drops_question_condition_negation():
    assert "1500" not in _declared_only_911("שילמתי, חסר 1500?")
    assert "1500" not in _declared_only_911("שילמתי, אמ חסר 1500 תגידו")
    assert "1500" not in _declared_only_911("שילמתי, לא חסר 1500")
    assert "1500" in _declared_only_911("שילמתי, חסר עוד 1500")
    assert "1,500" in _declared_only_911("שילמתי, חסר עוד 1,500")   # פסיק של אלפים אינו מפצל


def test_end_to_end_missing_1500_not_paused_as_full(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר עוד 1500")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and FULL not in pre
