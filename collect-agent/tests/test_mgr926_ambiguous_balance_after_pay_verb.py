"""מנהל 926 (מבקר 698 · QQQQQQQQQQQQQQQQQ 🟠, רגרסיה של 924): «העברתי היום היתרה 300» — יתרה מיודעת בלי «את» ובלי
אוגד, מיד אחרי פועל-תשלום + תואר-זמן. לפני 924: «שילם/ה 1,200 ₪» (ניחוש: שולם הכול). אחרי 924: «נשארו 300 ₪ — כלומר
שולמו כ-900 ₪» (ניחוש הפוך). עכשיו: חלקי בלי סכום-יתרה + «לא ברור אם זו היתרה ששולמה או היתרה שעדיין פתוחה», והתשובה
ללקוח לא קובעת «חלק מהסכום». עם אוגד / מפריד («היתרה היא 300», «היתרה: 300») — נשאר «נשארו 300 ₪» (924).
"""
import pytest

from app.conversation import BALANCE_AMBIGUOUS_TAG, ambiguous_balance_926, normalize, respond
from evals.harness import build_ctx

FULL = "1,200 ₪. התזכורות הושהו"


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "העברתי היום היתרה 300", "שילמתי אתמול היתרה 300", "שילמתי היום היתרה של 300 שקל", "שילמתי היום היתרה 300",
    "שילמתי כבר היתרה 300 ₪", "שילמנו הבוקר יתרת החוב 300", "שילמתי היום היתרה של 300",
])
def test_bare_balance_after_pay_verb_is_flagged_not_guessed(text):
    d = _d(text)
    pre = _pre(d)
    assert BALANCE_AMBIGUOUS_TAG in d.tags and "partial" in d.tags, (d.tags, pre)
    assert "נשארו 300" not in pre and "שולמו כ-" not in pre      # לא מנחשים יתרה
    assert FULL not in pre                                        # ולא מנחשים תשלום מלא
    assert "לא ברור אם זו היתרה ששולמה" in pre and "300 ₪" in pre
    assert "לא ברור אם חלק או את כל היתרה" in pre
    assert "300" not in d.reply and "חלק מהסכום" not in d.reply  # הסכום לא מאושר ללקוח, ולא נקבע «חלק»
    assert "נבדוק את התשלום" in d.reply


@pytest.mark.parametrize("text", [
    "שילמתי היום היתרה היא 300", "כבר שילמתי היום היתרה: 300", "אני שילמתי אתמול היתרה עומדת על 300",
    "שילמתי היום, היתרה 300", "שילמתי היום והיתרה 300",
])
def test_copula_or_separator_is_still_a_stated_remainder(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG not in d.tags
    assert "נשארו 300 ₪ לתשלום" in _pre(d)


@pytest.mark.parametrize("text", [
    "שילמתי היתרה 300", "שילמתי בביט היתרה 300",     # מנהל 935: «שילמתי היום יתרה של 300» ⇒ test_mgr935
    "שילמתי היום היתרה 300 שולמה", "שילמתי היום היתרה 300?", "שילמתי היום היתרה 0",
    "שילמתי היום היתרה 1500", "שילמתי היום היתרה 1200",          # סכום שאינו קטן מהחוב ⇒ לא מסומן
    # מנהל 928: «שילמתי היום את היתרה 300» / «I paid today the balance of 300» ⇒ test_mgr928 (חלקי 300)
    "I paid today balance 300",
])
def test_unambiguous_forms_are_untouched(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "partial" not in d.tags, (d.tags, _pre(d))
    assert "לא ברור" not in _pre(d)


@pytest.mark.parametrize("text", ["אם שילמתי היום היתרה 300", "לא שילמתי היום היתרה 300"])
def test_condition_and_negation(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "partial" not in d.tags and FULL not in _pre(d)


def test_explicit_paid_amount_wins():
    d = _d("שילמתי היום 900 היתרה 300")
    assert BALANCE_AMBIGUOUS_TAG not in d.tags and "(900 ₪)" in _pre(d)


def test_helper():   # רץ על טקסט מנורמל, כמו במנוע
    assert ambiguous_balance_926(normalize("שילמתי היום היתרה 300")) == 30000
    assert ambiguous_balance_926(normalize("שילמתי היום היתרה היא 300")) is None   # חד-משמעי ⇒ stated_remainder_905
    assert ambiguous_balance_926(normalize("שילמתי את היתרה 300")) is None
    assert ambiguous_balance_926(normalize("שילמתי")) is None


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "העברתי היום היתרה 300")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "נשארו 300 ₪" not in pre and "לא ברור אם זו היתרה ששולמה" in pre
