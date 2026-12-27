"""מנהל 1058 · מבקר 866 (ddddddddddddddddddddddd 🟠): קצב חודשי מעוגן ⇒ בקשת פריסה, לא הבטחה חלקית חד-פעמית.

הבאג: «אשלם 300 כל ראש חודש» / «בסוף כל חודש» / «בכל 10 לחודש» / «at the start of every month» ⇒ PROMISE חלקי «ישלם 300
₪ (היתרה 900 פתוחה) בלי תאריך» — בלי טיוטת פריסה, והבעלים לא רואה שהלקוח/ה ביקש/ה תשלומים חודשיים.
עכשיו: PLAN_REQUEST עם טיוטה «4 תשלומים חודשיים של 300 ₪» — כמו «אשלם 300 כל חודש».
תוך כדי: «בכל 10 לחודש» נקרא כ-₪10 לחודש («ביקש/ה 120 תשלומים») — היום בחודש אינו סכום.
"""
import pytest

from app.conversation import Intent, extract_monthly_amount, normalize, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


PLAN = [
    "אשלם 300 כל ראש חודש", "אשלם 300 כל תחילת חודש", "אשלם 300 כל סוף חודש", "אשלם 300 בכל ראש חודש",
    "אשלם 300 בתחילת כל חודש", "אשלם 300 בסוף כל חודש", "אשלם 300 בראש כל חודש",
    "אשלם 300 בכל 10 לחודש", "אשלם 300 כל 10 לחודש", "אשלם 300 כל 1 לחודש", "אשלם 300 בכל ה-10 לחודש",
    "אשלם 300 כל 20 בחודש", "אשלם כל סוף חודש 300", "אעביר כל ראש חודש 300 ש\"ח", "אשלם 300 ש\"ח כל ראש חודש",
    "אפשר לשלם 300 כל תחילת חודש?", "אשלם 300 כל ראש חודש עד שייגמר",
    "I'll pay 300 at the start of every month", "I'll pay 300 at the end of each month",
    "I can pay 300 on the 10th of every month", "we will pay 300 at the beginning of every month",
]


@pytest.mark.parametrize("text", PLAN)
def test_monthly_anchor_is_plan_with_named_amount(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST, (d.intent, d.tags)
    assert "partial_promise" not in d.tags
    assert d.plan and len(d.plan) == 4 and all(i.amount_agorot == 30000 for i in d.plan), d.plan
    assert "4 תשלומים חודשיים של 300 ₪" in d.owner_summary
    assert d.promised_agorot is None and d.pause_until is None


@pytest.mark.parametrize("text", ["אשלם 300 בכל 10 לחודש", "אשלם 300 כל 10 לחודש", "אשלם 300 בכל ה-10 לחודש"])
def test_day_of_month_is_not_monthly_amount(text):
    """היה: «10 לחודש» ⇒ ₪10 לחודש ⇒ «ביקש/ה 120 תשלומים — מעל התקרה»."""
    assert extract_monthly_amount(normalize(text)) == 30000
    assert "120" not in _d(text).owner_summary


@pytest.mark.parametrize("text", [
    "אשלם 300 בראש חודש", "אשלם 300 ב-10 לחודש", "אשלם 300 בסוף החודש", "אשלם 300 כל ראש חודש הבא",
    "I'll pay 300 at the end of the month", "I'll pay 300 on the 10th of the month",
])
def test_single_point_in_month_stays_one_time_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.tags)
    assert "partial_promise" in d.tags and d.promised_agorot == 30000


def test_negated_is_dispute():
    assert _d("לא אשלם 300 כל ראש חודש").intent == Intent.DISPUTE


def test_no_amount_is_not_caught():
    """בלי סכום — לא נתפס בדפוס הזה (שארית 1058)."""
    assert extract_monthly_amount(normalize("אשלם כל ראש חודש")) is None


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש", "אשלם 300 כל חודש ב-20 לחודש", "אשלם כל חודש 300"])
def test_controls_unchanged(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST
    assert all(i.amount_agorot == 30000 for i in d.plan)


def test_full_amount_every_month_same_as_plain_monthly():
    a, b = _d("אשלם 1200 כל ראש חודש"), _d("אשלם 1200 כל חודש")
    assert (a.intent, a.next_state, a.plan) == (b.intent, b.next_state, b.plan)
