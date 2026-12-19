"""מנהל 906 (מבקר 682 · AAAAAAAAAAAAAAAAA 🔴, שארית 899): טענת תשלום + הצהרה שהיתרה **קיימת** נרשמה כתשלום מלא.

לפני התיקון (חוב 1,200 ₪): «שילמתי, יש עוד 300 לשלם» / «שילמתי, יש עוד יתרה» / «I paid, there's still a balance» /
«I paid, still a balance of 300» ⇒ לבעל העסק «טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו». 899 הכיר רק פועל-שארית
(«נשאר / נותר / still owe / left»), ו-905 הוסיף «חסר»; «יש עוד …» ו-«still a balance» לא היו אות.
התיקון: `_rem_exist_parts_906` — «יש עוד / עדיין» + שם-חוב או סכום + «לשלם», ו-«still a balance» — ⇒ חלקי; סכום
שננקב מוצג לבעל העסק כיתרה (אותה שורה של 905). שאלה, ציטוט של הצד השני, תנאי ושלילה אינם הצהרה ⇒ נשארים מלא.
"""
import pytest

from app.conversation import _rem_exist_parts_906, respond, stated_remainder_905
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, יש עוד יתרה", "שילמתי ויש עוד יתרה", "שילמתי אבל יש לי עדיין חוב", "שילמתי, יש עוד משהו לשלם",
    "העברתי, יש עדיין יתרה", "I paid, there's still a balance", "I paid but there is still an outstanding balance",
    "I paid, still some balance", "paid, there's a balance still open",
])
def test_balance_exists_is_partial_without_amount(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))
    assert "חלק מתוך 1,200" in _pre(d)
    assert "ששילם/ה 1,200" not in _pre(d)
    assert "לדבריו/ה נשארו" not in _pre(d)
    assert "1,200" not in (d.reply or "") or "חלק" in (d.reply or "")   # לא מאשרים ללקוח תשלום מלא


@pytest.mark.parametrize("text,rem,paid", [
    ("שילמתי, יש עוד 300 לשלם", "300 ₪", "900 ₪"),
    ("שילמתי, יש לי עוד 300 ₪ לתשלום", "300 ₪", "900 ₪"),
    ("שילמתי, יש עוד 1,000 ₪ לתשלום", "1,000 ₪", "200 ₪"),
    ("I paid, still a balance of 300", "300 ₪", "900 ₪"),
    ("I paid but there is a balance of 300.50 left", "300.50 ₪", "899.50 ₪"),
])
def test_stated_balance_reaches_owner(text, rem, paid):
    d = _d(text)
    assert "partial" in d.tags
    assert f"לדבריו/ה נשארו {rem} לתשלום — כלומר שולמו כ-{paid}" in _pre(d), _pre(d)
    assert d.paid_agorot is None            # לא גוזרים סכום ששולם מדברי הלקוח על היתרה
    assert rem not in (d.reply or "") and paid not in (d.reply or "")   # והסכום לא מאושר ללקוח


@pytest.mark.parametrize("text", [
    # שאלה — הלקוח תמה למה מופיעה יתרה, לא מצהיר שהיא קיימת
    "שילמתי, יש עוד יתרה?", "שילמתי, למה יש עוד יתרה?", "שילמתי, למה יש עוד יתרה", "שילמתי. האם יש עוד יתרה",
    "I paid, why is there still a balance?", "I paid, is there still a balance", "I paid. How is there still a balance",
    # ציטוט של הצד השני
    "שילמתי הכול, אתם אומרים שיש עוד יתרה", "שילמתי, כתוב שיש עוד יתרה", "שילמתי, לפי ההודעה יש עוד 300 לשלם",
    "I paid, the app says there's still a balance", "I paid, it shows there's still a balance of 300",
    # תנאי
    "שילמתי, אם יש עוד יתרה תגידו לי", "I paid, if there's still a balance let me know",
    # שלילה
    "שילמתי, אין עוד יתרה", "שילמתי, לא נכון שיש עוד יתרה", "I paid in full, there isn't still a balance",
    "I paid, there's no longer still a balance",
    # «יש עוד» שאינו על החוב
    "שילמתי, יש עוד שאלה", "שילמתי, יש עוד 300 חשבוניות לשלם", "שילמתי, יש עוד 3 ימים", "שילמתי, יש לי עוד עסק",
    # בקרות ישנות
    "שילמתי", "שילמתי הכול", "I paid the balance", "I paid everything",
])
def test_not_a_declaration_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags, (d.tags, _pre(d))
    assert "לדבריו/ה נשארו" not in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי, יש עוד 1500 לשלם", "שילמתי, יש עוד 1200 לשלם",
                                  "I paid, still a balance of 50", "I paid. there's still a balance of 300 dollars"])
def test_implausible_or_foreign_balance_no_amount_line(text):
    """יתרה מעל החוב / שווה לו / קטנה מ-100 בלי מטבע / במטבע זר ⇒ חלקי (היתרה הוצהרה) אבל בלי שורת סכום."""
    d = _d(text)
    assert "partial" in d.tags
    assert "לדבריו/ה נשארו" not in _pre(d)


def test_explicit_paid_amount_still_wins():
    d = _d("שילמתי 900, יש עוד 300 לשלם")
    assert d.paid_agorot == 90000 and "partial" in d.tags
    assert "חלק (900 ₪)" in _pre(d) and "לדבריו/ה נשארו" not in _pre(d)
    d = _d("I paid the balance of 300")      # «the balance» כמושא התשלום — 300 הוא מה ששולם, כמו קודם
    assert d.paid_agorot == 30000


def test_unit_helpers():
    assert _rem_exist_parts_906("שילמתי, יש עוד יתרה") and not _rem_exist_parts_906("שילמתי, יש עוד יתרה?")
    assert not _rem_exist_parts_906("שילמתי 1,200 ₪")
    assert stated_remainder_905("שילמתי, יש עוד 300 לשלמ") == 30000
    assert stated_remainder_905("i paid, still a balance of 300") == 30000
    assert stated_remainder_905("שילמתי, למה יש עוד 300 לשלמ") is None
    assert stated_remainder_905("שילמתי, יש עוד 300 דולר לשלמ") is None
    assert stated_remainder_905("i paid, still a balance of $300", "USD") == 30000


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יש עוד 300 לשלם")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and "נשארו 300 ₪" in pre


def test_end_to_end_question_stays_full(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, למה יש עוד יתרה?")
    assert "חלק" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
