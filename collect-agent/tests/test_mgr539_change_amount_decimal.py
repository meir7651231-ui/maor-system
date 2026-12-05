"""מנהל 539 · אגורות בנתיב «ל-» של שינוי סכום חודשי (הבא של מנוע מ-538).
היה: «אפשר להוריד את התשלום החודשי ל-250,50?» / «lower the monthly payment to 250.50» ⇒ plan_change_amount = 250 ₪
(האגורות אבדו); «ל-1.200» (נקודת-אלפים) ⇒ None. צפוי: 250.50 ₪ / 1,200 ₪.
ביט-זהה: «ל-200», «ל-1,200», «ל-12,500», «ל-200,5» (ספרה אחת), «ל-15.11» (צורת תאריך ⇒ 15 כמו קודם), «ולא ל-…»."""
import pytest

from app.conversation import Intent, normalize, plan_change_amount, respond
from evals.harness import build_ctx


@pytest.mark.parametrize("t,exp", [
    ("להוריד את התשלום החודשי ל-250,50", 25050), ("להוריד את התשלום החודשי ל-250.50", 25050),
    ("lower the monthly payment to 250.50", 25050), ("להוריד את ההחזר ל-1.200,50", 120050),
    ("להוריד את התשלום ל-1.200", 120000), ("להוריד ל-99.90 ש\"ח", 9990),
    # ביט-זהה לקודם
    ("להוריד את התשלום החודשי ל-200", 20000), ("להוריד ל-1,200", 120000), ("להוריד ל-12,500", 1250000),
    ("להוריד ל-200,5", 20000), ("להוריד ל-15.11", 1500), ("להוריד ל-200 ולא ל-300", 20000),
    ("להוריד ל-5", None),
])
def test_change_amount_decimal(t, exp):
    assert plan_change_amount(normalize(t)) == exp, t
    assert plan_change_amount(t) == exp, t


@pytest.mark.parametrize("st", ["awaiting_plan_reply"])
@pytest.mark.parametrize("t", [
    "אפשר להוריד את התשלום החודשי ל-250,50?", "can you lower the monthly payment to 250.50?"])
def test_decimal_change_builds_plan(t, st):
    c = build_ctx({"channel": "sms", "state": st, "offered_n": 3})
    d = respond(t, c)
    assert d.intent == Intent.PLAN_REQUEST, (t, d.intent)
    if d.plan:   # לוח מחושב ⇒ מספר התשלומים נגזר מ-250.50, לא מ-250
        assert len(d.plan) == min(-(-c.total_agorot // 25050), c.policy.max_installments)
        assert sum(i.amount_agorot for i in d.plan) == c.total_agorot
