"""מנהל 954 · מבקר 775 (PPPPPPPPPPPPPPPPPPPP 🟠) — «איך / בטעות / עד מתי» בין פועל התשלום לסכום כבר לא מעלים את הסכום.

חוב 1,200 ₪. «שילמתי במזומן 600» נרשם «טוען/ת ששילם/ה 1,200 ₪» (טענת-חלק כטענת-מלא), ו«שילמתי בטעות 2400» איבד את
טענת-היתר. הבקרות נועלות את מה שבמכוון לא השתנה: «בערך / כמעט», נמען, מספר שאינו סכום, סיומת כרטיס, שלילה / עתיד,
וצ'ק שחזר (נשאר כרטיס `check_voided`, לא «שילם/ה חלק»).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי במזומן 600", 60000), ("שילמתי כבר במזומן 600", 60000), ("שילמתי אתמול במזומן 600", 60000),
    ("שילמתי לכם במזומן 600", 60000), ('העברתי במזומן 600 ש"ח', 60000), ("שילמתי בצ'ק 600", 60000),
    ("שילמתי באשראי 600", 60000), ("שילמתי בכרטיס 600", 60000), ("שילמתי בהעברה בנקאית 600", 60000),
    ("שילמתי בפייפאל 600", 60000), ("שילמתי בבנק 600", 60000), ("שילמתי בטעות 600", 60000),
    ("שילמתי בדיוק 600", 60000), ("שילמתי עד עכשיו 600", 60000), ("שילמתי עד היום 600", 60000),
    ("שילמתי עד כה 600", 60000), ("שילמתי בחודש שעבר 600", 60000), ("שילמתי בשבוע שעבר 600", 60000),
    ("שילמתי במזומן שש מאות", 60000), ("שילמתי במזומן 600 שקל ועוד 300 בביט", 90000),
    ("I paid in cash 600", 60000), ("I paid cash 600", 60000), ("I paid by mistake 600", 60000),
    ("I paid so far 600", 60000), ("I paid in total 600", 60000), ("I paid in cash six hundred", 60000),
])
def test_partial_amount_kept(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == agorot and "partial" in d.tags, (d.tags, d.owner_summary)
    assert "1,200 ₪. התזכורות" not in d.owner_summary


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי בטעות 2400", 240000), ('שילמתי בטעות 2,400 ש"ח', 240000), ("שילמתי בטעות אלפיים ארבע מאות", 240000),
    ("I paid mistakenly 2400", 240000), ('שילמתי בכרטיס 4580 ש"ח', 458000),
])
def test_overpaid_amount_kept(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == agorot and "overpaid_claim" in d.tags


@pytest.mark.parametrize("text", [
    "שילמתי במזומן 1200", "שילמתי בדיוק 1200", "שילמתי בטעות 1200", "I paid exactly 1200",
])
def test_full_amount_is_full(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == 120000 and not {"partial", "overpaid_claim"} & set(d.tags)


@pytest.mark.parametrize("text", [
    "שילמתי במזומן 3 תשלומים", "שילמתי במזומן לפני 3 ימים", "שילמתי במזומן 15 בחודש", "I paid cash 3 times",
    "שילמתי לו 600", "שילמתי לדני 600", "שילמתי לפחות 600", "שילמתי בסניף 600",
    "שילמתי בכרטיס 4580",                      # 4 ספרות בלי מטבע אחרי «בכרטיס» — כנראה סיומת הכרטיס
])
def test_control_not_an_amount(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot is None


@pytest.mark.parametrize("text", ["שילמתי בערך 600", "שילמתי כמעט 600"])
def test_control_approx_stays_partial_without_amount(text):
    d = _d(text)
    assert d.paid_agorot is None and "partial" in d.tags


def test_control_not_a_paid_claim():
    assert _d("אשלם במזומן 600").intent is Intent.PROMISE
    assert _d("לא שילמתי במזומן 600").intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", [
    "שילמתי בצ'ק 600 אבל הוא חזר", "שילמתי בצ'ק שש מאות אבל הוא חזר", "שילמתי בצ'ק 2400 והוא חזר",
])
def test_bounced_check_with_amount_stays_voided(text):
    """רגרסיה שנתפסה תוך כדי 954: הסכום שאחרי «בצ'ק» תייג partial ⇒ שער 867 דילג ⇒ «שילם/ה חלק (600 ₪)» על צ'ק שחזר."""
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and {"payment_failed", "check_voided"} <= set(d.tags) and d.paid_agorot is None
    assert not d.auto_send


def test_bounced_check_then_paid_again_is_regular_claim():
    d = _d("שילמתי בצ'ק 600 אבל הוא חזר אז העברתי בביט")
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot == 60000 and d.tags == ("partial",)
