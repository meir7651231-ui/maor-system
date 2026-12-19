"""מנהל 913 (מבקר 689 · HHHHHHHHHHHHHHHHH 🔴): «שילמתי, אני חייב לכם עוד 300» נרשם כתשלום מלא.
חוב 1,200 ₪. לפני התיקון: «אני חייב לכם עוד 300» / «אני עדיין חייב לכם 300» / «אני חייבת לכם עוד 80» ⇒ «טוען/ת
ששילם/ה 1,200 ₪. התזכורות הושהו» — בעוד «I paid, I still owe you 300» ⇒ חלקי. עכשיו «חייב/ת/ים/ות» + סכום, עם נמען
(«לכם / לך / לעסק») או «עוד / עדיין», מתנהג בדיוק כמו «נשאר עוד <סכום>» (`_owe_you_to_rem_913`).
"""
import re

import pytest

from app.conversation import _owe_you_to_rem_913, respond, stated_remainder_905
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"
_FIN = str.maketrans("ךםןףץ", "כמנפצ")


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text,left,paid", [
    ("שילמתי, אני חייב לכם עוד 300", "300", "900"), ("שילמתי, אני עדיין חייב לכם 300", "300", "900"),
    ("שילמתי אבל אני חייב לכם עוד 300", "300", "900"), ("שילמתי, אני חייבת לך עוד 250 ש\"ח", "250", "950"),
    ("שילמתי, אנחנו חייבים לכם עוד 400", "400", "800"), ("שילמתי, אני חייב עוד 300", "300", "900"),
    ("שילמתי, אני עוד חייב לעסק 500", "500", "700"), ("שילמתי, אני חייב לכם רק 100", "100", "1,100"),
    ("שילמתי, אני חייב לכם עוד שלוש מאות", "300", "900"), ("שילמתי, אני חייב לכם עוד 80 שקל", "80", "1,120"),
])
def test_owe_you_is_partial_with_amount(text, left, paid):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and d.paid_agorot is None, (d.tags, pre)
    assert f"נשארו {left} ₪" in pre and f"כ-{paid} ₪" in pre and FULL not in pre, pre
    assert left not in (d.reply or "")   # הסכום לא מאושר ללקוח


@pytest.mark.parametrize("text", [
    "שילמתי, אני חייבת לכם עוד 80",          # קטן מ-100 בלי מטבע — לא מציגים סכום, אבל חסר כסף
    "שילמתי, אני חייב לכם עוד 1500",         # ≥ החוב (911)
    "שילמתי, אני חייב לכם עוד 300 דולר",     # מטבע אחר (912)
])
def test_owe_you_is_partial_without_amount(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and FULL not in pre and "נשארו" not in pre, (d.tags, pre)


@pytest.mark.parametrize("text", [
    "שילמתי, אני חייב עוד 300 לבעל הבית", "שילמתי, אני חייב לבנק עוד 300", "שילמתי, אני חייב עוד 300 לחברת החשמל",
    "שילמתי, הייתי חייב לכם עוד 300", "שילמתי את מה שאני חייב לכם 300", "שילמתי, אתם חייבים לי עוד 300",
    "שילמתי, אתם עוד חייבים 300", "שילמתי, אני חייב 300", "שילמתי, אני חייב לכם תודה", "שילמתי, אני חייב ללכת",
    "שילמתי הכל, אני לא חייב עוד כלום",
])
def test_not_a_remainder_stays_full(text):
    d = _d(text)
    assert "partial" not in d.tags and FULL in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["שילמתי, אני לא חייב לכם עוד 300", "שילמתי, אני כבר לא חייב לכם עוד 300"])
def test_negated_is_not_rewritten(text):
    t = text.translate(_FIN)
    assert _owe_you_to_rem_913(t) == t and stated_remainder_905(t) is None
    assert "partial" not in _d(text).tags


@pytest.mark.parametrize("owe,rem", [
    ("שילמתי, אני חייב לכם עוד 300?", "שילמתי, נשאר עוד 300?"),
    ("שילמתי, אם אני חייב לכם עוד 300 תגידו", "שילמתי, אם נשאר עוד 300 תגידו"),
    ("שילמתי, אני חייב לכם עוד 2 תשלומים", "שילמתי, נשאר עוד 2 תשלומים"),
    ("שילמתי, אני חייב לכם עוד 1200", "שילמתי, נשאר עוד 1200"),
])
def test_same_as_nishar(owe, rem):
    a, b = _d(owe), _d(rem)
    assert ("partial" in a.tags) == ("partial" in b.tags)
    # מנהל 920: הכרטיס מצטט את ניסוח הלקוח כלשונו («חייב לכם עוד 2 תשלומים» / «נשאר עוד 2 תשלומים») ⇒ משווים בלי הציטוט
    assert re.sub(r"«[^»]*»", "«»", _pre(a)) == re.sub(r"«[^»]*»", "«»", _pre(b))


def test_owe_only_is_not_paid_amount():
    """«חייב רק 100» נקרא קודם כ«שילמתי רק 100» (`_PAID_ONLY_905` — «owe» נחסם שם, «חייב» לא)."""
    for text in ("שילמתי, אני חייב רק 100", "שילמתי, אני חייב לכם רק 100"):
        d = _d(text)
        assert d.paid_agorot is None and "נשארו 100 ₪" in _pre(d), _pre(d)


def test_rewrite_unit():
    assert _owe_you_to_rem_913("אני חייב לכמ עוד 300") == "אני נשאר עוד 300"
    assert _owe_you_to_rem_913("אני עדיינ חייב לכמ 300") == "אני נשאר עוד 300"
    assert _owe_you_to_rem_913("אני חייב 300") == "אני חייב 300"
    assert _owe_you_to_rem_913("i paid") == "i paid"
    assert stated_remainder_905("שילמתי, אני חייב לכמ עוד 300") == 30000


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, אני חייב לכם עוד 300")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and "נשארו 300 ₪" in pre and FULL not in pre, pre
