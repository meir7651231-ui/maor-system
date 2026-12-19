"""מנהל 918 (שארית 911 (ב)): הלקוח נקב גם בסכום ששילם וגם בסכום שנשאר, והשניים לא מסתכמים לחוב.
«שילמתי 900, חסר עוד 1500» בחוב של 1,200 ⇒ קודם הכרטיס הציג «חלק (900 ₪)» בלי זכר לסתירה. עכשיו: אות לבעל העסק
(`remainder_mismatch`) + שני הסכומים. הסיווג (חלקי / מלא + השהיה) והתשובה ללקוח לא משתנים.
"""
import pytest

from app.conversation import REMAINDER_MISMATCH_TAG, respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text,rem", [
    ("שילמתי 900, חסר עוד 1500", "1,500 ₪"), ("שילמתי 900, נשארו 500", "500 ₪"),
    ("I paid 900, 1500 still missing", "1,500 ₪"), ("שילמתי 900, חסר עוד 1,500 ₪", "1,500 ₪"),
])
def test_partial_with_conflicting_remainder_is_flagged(text, rem):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and REMAINDER_MISMATCH_TAG in d.tags
    assert "חלק (900 ₪)" in pre and f"נשארו {rem}" in pre and "לא מסתכם" in pre


@pytest.mark.parametrize("text", ["שילמתי 1200, חסר עוד 300", "שילמתי 600 ועוד 600, נשארו 300"])
def test_full_amount_with_declared_remainder_is_flagged_but_stays_full(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" not in d.tags and FULL in pre   # «הסכום ששולם גובר» (911) — הסיווג לא השתנה
    assert REMAINDER_MISMATCH_TAG in d.tags and "נשארו 300 ₪" in pre


@pytest.mark.parametrize("text", [
    "שילמתי 900, חסר עוד 300", "שילמתי 900 מתוך 1200, חסר 300", "שילמתי 900", "שילמתי 1200",
    "שילמתי 900, אם חסר 500 תגידו", "שילמתי 900, לא חסר 500", "שילמתי 900, חסר 500?",
    "שילמתי 900, חסר עוד 50", "שילמתי 900, נשאר לי 500 לחגים", "שילמתי 900, נשארו 2 תשלומים",
    "שילמתי 900 ועוד 300 אשלם מחר", "שילמתי, חסר עוד 300", "שילמתי, חסר עוד 1500",
])
def test_no_flag_when_consistent_or_not_declared(text):
    d = _d(text)
    assert REMAINDER_MISMATCH_TAG not in d.tags and "לא מסתכם" not in _pre(d)


def test_overpaid_claim_keeps_its_own_signal():
    d = _d("שילמתי 2400, חסר 300")
    assert "overpaid_claim" in d.tags and REMAINDER_MISMATCH_TAG not in d.tags


def test_reply_to_customer_unchanged():
    assert _d("שילמתי 900, חסר עוד 1500").reply == _d("שילמתי 900").reply
    assert "1,500" not in _d("שילמתי 900, חסר עוד 1500").reply
