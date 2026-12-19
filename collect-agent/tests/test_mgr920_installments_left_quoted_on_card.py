"""מנהל 920 (שארית 916 (ג)): «שילמתי, יש עוד 2 תשלומים» ⇒ חלקי (916), אבל הכרטיס של בעל העסק אמר רק «חלק מתוך
1,200 ₪» — כמה תשלומים נשארו לדברי הלקוח נעלם. עכשיו הניסוח מצוטט בכרטיס כלשונו (לא מומר למספר ולא לסכום).
הסיווג, התשובה ללקוח, ומה שאינו הצהרה (שאלה / תנאי / שלילה / תשלומים למקום אחר) — בלי שינוי.
"""
import pytest

from app.conversation import INSTALLMENTS_LEFT_TAG, installments_remaining_quote_920, respond
from evals.harness import build_ctx

NOTE = "מספר התשלומים שנותרו לדבריו/ה, לא סכום"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text,quote", [
    ("שילמתי, יש עוד 2 תשלומים", "יש עוד 2 תשלומים"),
    ("שילמתי, נשארו עוד שני תשלומים", "נשארו עוד שני תשלומים"),
    ("שילמתי, חסרים עוד 2 תשלומים", "חסרים עוד 2 תשלומים"),
    ("שילמתי, נשאר תשלום אחרון", "נשאר תשלום אחרון"),
    ("שילמתי, יש עוד כמה תשלומים", "יש עוד כמה תשלומים"),
    ("שילמתי.  ונשארו   עוד 2 תשלומים, תודה", "ונשארו עוד 2 תשלומים"),
    ("שילמתי, אני חייב לכם עוד 2 תשלומים", "חייב לכם עוד 2 תשלומים"),     # חלקי דרך 913 — מצוטט כפי שנכתב
    ("I paid, 2 installments left", "2 installments left"),
    ("I paid, one more installment left", "one more installment left"),
    ("I paid, I still have 2 installments", "still have 2 installments"),
    ("I paid but 3 payments remaining", "3 payments remaining"),
])
def test_card_quotes_remaining_installments(text, quote):
    d = _d(text)
    assert "partial" in d.tags and INSTALLMENTS_LEFT_TAG in d.tags, (d.tags, _pre(d))
    assert f"«{quote}»" in _pre(d), _pre(d)
    assert NOTE in _pre(d)
    assert "חלק מתוך 1,200 ₪" in _pre(d)          # הסיווג והסכום לא השתנו
    assert "לא רשום הסדר תשלומים במערכת" in _pre(d)


@pytest.mark.parametrize("text", [
    "שילמתי, יש עוד 2 תשלומים", "I paid, 2 installments left",
])
def test_customer_reply_does_not_echo_the_count(text):
    d = _d(text)
    assert "2" not in d.reply and "installments" not in d.reply, d.reply
    assert "רשמנו שהעברתם חלק מהסכום" in d.reply


@pytest.mark.parametrize("text", [
    # לא הצהרה ⇒ מלא, בלי ציטוט
    "שילמתי, יש עוד 2 תשלומים?", "שילמתי, אם חסרים 2 תשלומים תגידו", "שילמתי, לא חסרים 2 תשלומים",
    "שילמתי, אין עוד תשלומים", "I paid, no installments left", "I paid, 2 payments left on my car",
    # חלקי מסיבה אחרת ⇒ בלי ציטוט תשלומים
    "שילמתי, חסר 300", "שילמתי, חסר עוד 50%", "שילמתי חלק", "שילמתי, נשארו 2 תשלומים למשכנתא",
    # סכום ששולם נאמר ⇒ הכרטיס מציג את הסכום, כמו קודם
    "שילמתי 400, יש עוד 2 תשלומים",
    # ספירת 856 כבר מצוטטת ⇒ לא מצטטים פעמיים
    "שילמתי 2 מתוך 3 תשלומים",
    "שילמתי",
])
def test_no_quote_elsewhere(text):
    d = _d(text)
    assert INSTALLMENTS_LEFT_TAG not in d.tags, (d.tags, _pre(d))
    assert NOTE not in _pre(d)


def test_question_part_is_not_quoted_only_the_declaration():
    d = _d("שילמתי, יש עוד 2 תשלומים. יש עוד 5 תשלומים?")
    assert "«יש עוד 2 תשלומים»" in _pre(d) and "5 תשלומים»" not in _pre(d)


def test_long_phrase_is_clipped():
    assert len(installments_remaining_quote_920("יש לי עוד 2 תשלומים")) <= 60


@pytest.mark.parametrize("text,expected", [
    ("יש עוד 2 תשלומימ", "יש עוד 2 תשלומים"), ("2 installments left", "2 installments left"),
    ("יש עוד 2 תשלומימ?", ""), ("אינ עוד תשלומימ", ""), ("שילמתי 2 תשלומימ", ""), ("", ""),
])
def test_helper(text, expected):
    assert installments_remaining_quote_920(text) == expected
