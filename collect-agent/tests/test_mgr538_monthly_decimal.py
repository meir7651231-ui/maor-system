"""מנהל 538 · אגורות בסכום החודשי (הבא של מנוע מ-537).
היה: «אוכל לשלם 300,50 לחודש» / «300.50 לחודש» / «I can pay 300.50 a month» ⇒ extract_monthly_amount = ₪50
(הספרות שאחרי המפריד נקראו כסכום ⇒ 24 תשלומים במקום 4), והסיווג ⇒ «לא ברור».
צפוי: 300.50 ₪ לחודש ⇒ 30050 אגורות, פריסה ל-4; «1.200»/«1,200»/«12,500» = אלפים כמו קודם;
«250,5» (ספרה אחת) ⇒ כמו קודם."""
import pytest

from app.conversation import Intent, extract_monthly_amount, plan_counter_amount, respond
from evals.harness import build_ctx


@pytest.mark.parametrize("t,exp", [
    ("אוכל לשלם 300,50 לחודש", 30050), ("אוכל לשלם 300.50 לחודש", 30050),
    ("I can pay 300.50 a month", 30050), ("I can pay $1,200.50 per month", 120050),
    ("אשלם 1.200,50 לחודש", 120050), ("אשלם 300,50 ש\"ח בכל חודש", 30050), ("אשלם 99.90 בחודש", 9990),
    # ביט-זהה לקודם
    ("אשלם 1,200 לחודש", 120000), ("אשלם 1.200 לחודש", 120000), ("אשלם 1 200 בחודש", 120000),
    ("אשלם 12,500 לחודש", 1250000), ("אשלם 1.000 לחודש", 100000), ("אשלם 300 לחודש", 30000),
    ("אשלם 300 ש\"ח לחודש", 30000), ("אפשר ב-20 לחודש", None), ("אשלם 250,5 לחודש", None),
])
def test_extract_monthly_decimal(t, exp):
    assert extract_monthly_amount(t) == exp, t


@pytest.mark.parametrize("t,exp", [
    ("300 בחודש זה הרבה, אולי 250,50?", 25050), ("אולי 200.75 לחודש?", 20075),
    ("אולי 1,200 לחודש", 120000), ("אולי 200 לחודש?", 20000), ("what about 150.50 per month?", 15050),
])
def test_counter_decimal(t, exp):
    assert plan_counter_amount(t, 30000) == exp, t


@pytest.mark.parametrize("t,n", [
    ("אוכל לשלם 300,50 לחודש", 4), ("I can pay 300.50 a month", 4), ("אשלם 250.75 ש\"ח בכל חודש", 5),
])
@pytest.mark.parametrize("st", ["idle", "awaiting_plan_reply"])
def test_decimal_monthly_is_plan_request(t, n, st):
    d = respond(t, build_ctx({"channel": "sms", "state": st, "offered_n": 3}))
    assert d.intent == Intent.PLAN_REQUEST, (t, d.intent)
    assert f"פריסה ל-{n} תשלומים" in (d.owner_summary or ""), d.owner_summary
