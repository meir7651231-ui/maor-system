"""מנהל 916 (מבקר 691 · JJJJJJJJJJJJJJJJJ 🔴): טענת תשלום + הצהרה שנשארו תשלומים ⇒ חלקי, לא «שילם/ה 1,200 ₪ + השהיה».
לפני התיקון רק «נשארו עוד 2 תשלומים» (פועל-שארית + ספרה) זוהה; «יש עוד 2 תשלומים», «חסרים עוד 2 תשלומים», «נשארו עוד
שני תשלומים», «2 installments left», «one more installment left», «2 more installments to go» נרשמו כתשלום מלא.
מה שאינו הצהרה (שאלה / תנאי / שלילה), ספירה של מה ששולם, ותשלומים למקום אחר — נשארים כמו קודם.
"""
import pytest

from app.conversation import installments_remaining_916, respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, יש עוד 2 תשלומים", "שילמתי, יש לי עוד 2 תשלומים", "שילמתי, יש עדיין 3 תשלומים",
    "שילמתי, חסרים עוד 2 תשלומים", "שילמתי, חסרים 2 תשלומים", "שילמתי, נשארו עוד שני תשלומים",
    "שילמתי, יש עוד שני תשלומים", "שילמתי, נותרו שלושה תשלומים", "שילמתי, נשאר תשלום אחרון",
    "שילמתי, יש עוד כמה תשלומים", "שילמתי אבל יש עוד 2 תשלומים",
    # שלושה שננעלו קודם כ«מלא» (912 / 914, כבקרת «לא סכום כסף») — מבקר 691 סימן אותם 🔴; עכשיו חלקי, בלי סכום
    "שילמתי, נשארו שני תשלומים", "שילמתי, חסרים 2 תשלומים", "I paid, three payments left",
    "I paid, 2 installments left", "I paid, two installments left", "I paid, one more installment left",
    "I paid, 2 installments still missing", "I paid, 2 payments left", "I paid, 2 more installments to go",
    "I paid, 3 instalments remaining", "I paid, a few installments are still outstanding",
    "I paid, I still have 2 installments", "I paid but 2 installments left",
])
def test_remaining_installments_is_partial(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))
    assert FULL not in _pre(d)
    assert "חלק" in _pre(d)


@pytest.mark.parametrize("text", [
    "שילמתי, יש עוד 2 תשלומים?", "שילמתי, אם חסרים 2 תשלומים תגידו", "שילמתי, לא חסרים 2 תשלומים",
    "שילמתי, אין עוד תשלומים", "שילמתי, לא נשארו תשלומים", "שילמתי, יש 3 תשלומים בהסדר",
    "שילמתי את 2 התשלומים", "שילמתי, חסרה עוד 1 קבלה", "שילמתי, חסר עוד 0",
    "I paid, no installments left", "I paid, are there 2 installments left?", "I paid all 3 installments, none left",
    "I paid, 2 payments left on my car", "I paid the last payment, nothing left",
])
def test_not_a_declaration_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))


@pytest.mark.parametrize("text,expected", [
    ("יש עוד 2 תשלומים", True), ("חסר עוד תשלום אחד", True), ("2 installments left", True),
    ("still owe you 2 payments", True), ("אין עוד תשלומים", False), ("יש עוד 2 תשלומים?", False),
    ("שילמתי 2 תשלומים", False), ("2 installments paid", False), ("0 installments left", False),
    ("", False),
])
def test_helper(text, expected):
    assert installments_remaining_916(text) is expected


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יש עוד 2 תשלומים")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and FULL not in pre
