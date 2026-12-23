"""מנהל 957 · שארית 954 (ב) — נמען / מקום בין פועל התשלום לסכום כבר לא מעלים את הסכום, כשהסכום נקוב עם מטבע.

חוב 1,200 ₪. «שילמתי לדני 600 ש"ח» נרשם «טוען/ת ששילם/ה 1,200 ₪» (טענת-חלק כטענת-מלא). הכלל: פועל תשלום + 1–2 מילים
(באנגלית עד 3) שאינן שלילה / יתרה / קירוב / «חוץ מ» + סכום **עם מטבע**. הבקרות נועלות את מה שבמכוון לא השתנה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "agorot"), [
    ('שילמתי לדני 600 ש"ח', 60000), ('שילמתי בסניף 600 ש"ח', 60000), ("שילמתי בבנק הפועלים 600 ₪", 60000),
    ("שילמתי לפחות 600 שקל", 60000), ("שילמתי למזכירה שלכם 600 שקלים", 60000), ("שילמתי לדני ₪600", 60000),
    ('שילמתי לבעל הבית 600 ש"ח', 60000), ('העברתי לדני 600.50 ש"ח', 60050),
    ("I paid Danny 600 nis", 60000), ("I paid at the branch 600 shekels", 60000),
    ("I paid your secretary 600 shekels", 60000),
])
def test_partial_amount_kept(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == agorot and "partial" in d.tags, (d.tags, d.owner_summary)
    assert "1,200 ₪. התזכורות" not in d.owner_summary


def test_overpaid_and_full():
    d = _d('שילמתי לדני 2400 ש"ח')
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == 240000 and "overpaid_claim" in d.tags
    d = _d('שילמתי לדני 1,200 ש"ח')
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == 120000 and "partial" not in d.tags


@pytest.mark.parametrize("text", [
    "שילמתי לדני 600", "שילמתי בסניף 600", "I paid Danny 600",            # בלי מטבע — ללא שינוי (ננעל ב-954)
    'שילמתי חוץ מ 600 ש"ח', 'שילמתי ונשאר 600 ש"ח', 'שילמתי בערך 600 ש"ח',  # יתרה / קירוב — לא הסכום ששולם
    "I paid all but 600 nis", "I paid everything except 600 nis",
    "שילמתי לדני 600 דולר",                                               # מטבע זר — לא ממירים
    'שילמתי חשבון אחר 600 ש"ח',                                           # חשבון אחר — לא החוב הזה
])
def test_no_amount_invented(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot is None, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text", ['לא שילמתי לדני 600 ש"ח', "I didn't pay Danny 600 nis", 'העברה בנקאית של 600 ש"ח'])
def test_not_a_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM
