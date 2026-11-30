"""מבקר סבב 337 (גבי מנוע): סכומים בתשובות לקוח — «אלף» אחרי ספרה, ומטבע לפני המספר.

נבדק [מאומת], חוב 1,200 ₪ (build_ctx ברירת מחדל):
  ✓ 336 LL (מנהל 528): fuzz 9 אזורי דפדפן × 2,304 רגעים (מעברי שעון 2026–2028, ערבי חג, ימי שקט) מול
    app/policy.Policy.next_allowed/can_send_at — 0 פערים.
  ✓ «שילמתי 1,500» / «1.500» / «1 500 ₪» / «1,500.50 ₪» / «99.99» / «אלף וחמש מאות» / «אלפיים»
    / «paid 1.5k» / «I paid ₪750».
  🟠 MM · app/conversation.py → extract_paid_amount (_PAID_AMOUNT_RX/_PAID_AMOUNT_EN_RX): ספרה + «אלף/אלפים/thousand»
    נקראת כשקלים — «שילמתי 2 אלף» ⇒ 2 ₪, «3 אלפים» ⇒ 3 ₪, «1.5 אלף»/«1.2 אלף ש"ח» ⇒ 1.50/1.20 ₪,
    «I paid 1 thousand» ⇒ 1 ₪.
    התשובה ללקוח: «רשמנו שהעברתם חלק מהסכום (2 ₪)» ובעל העסק: «שילם/ה חלק (2 ₪) מתוך 1,200 ₪».
    (המכפיל k כבר קיים: _k_mult.)
  🟡 NN · אותה פונקציה: מטבע לפני המספר בעברית — «שילמתי ₪750» / «שילמתי ₪ 750» / «שילמתי ש"ח 750» ⇒ אין סכום ⇒
    «טוען/ת ששילם/ה 1,200 ₪» (מלוא החוב, בלי «חלק») — תשלום חלקי מוצג כמלא. באנגלית «I paid ₪750» כבר נכון (750).
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _paid(text):
    return respond(text, build_ctx({})).paid_agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 1,500", 150000), ("שילמתי 1.500", 150000), ("שילמתי 750 ₪", 75000), ("שילמתי 99.99", 9999),
    ("שילמתי אלפיים", 200000), ("I paid ₪750", 75000), ("paid 1.5k", 150000), ("שילמתי 1,500.50 ₪", 150050),
])
def test_amount_controls(text, agorot):
    assert _paid(text) == agorot


@pytest.mark.xfail(strict=True, reason="MM: ספרה + «אלף» נקראת כשקלים (2 אלף ⇒ 2 ₪)")
@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 2 אלף", 200000), ("שילמתי 3 אלפים", 300000), ("שילמתי 1.5 אלף", 150000),
    ("שילמתי 1.2 אלף ש\"ח", 120000), ("העברתי 1 אלף", 100000), ("I paid 1 thousand", 100000),
])
def test_digit_thousand(text, agorot):
    assert _paid(text) == agorot


@pytest.mark.xfail(strict=True, reason="MM: התשובה ללקוח «חלק מהסכום (2 ₪)»")
def test_digit_thousand_customer_reply():
    r = respond("שילמתי 2 אלף", build_ctx({}))
    assert "(2 ₪)" not in r.reply and "(2 ₪)" not in r.owner_summary


@pytest.mark.xfail(strict=True, reason="NN: מטבע לפני המספר בעברית ⇒ סכום אובד ⇒ מוצג כמלוא החוב")
@pytest.mark.parametrize("text", ["שילמתי ₪750", "שילמתי ₪ 750", "שילמתי ש\"ח 750"])
def test_currency_prefix_hebrew(text):
    assert _paid(text) == 75000
