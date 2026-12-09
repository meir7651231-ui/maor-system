"""מנהל 530 (שארית מבקר 337): זנב אחרי «אלף» — «שילמתי 2 אלף ו-500» נקרא 2,000 ₪ (הזנב אבד).

ללקוח: «רשמנו שהעברתם חלק מהסכום (2,000 ₪)» ולבעל העסק «שילם/ה חלק (2,000 ₪)» — בעוד שהועברו 2,500.
תיקון: app/conversation.py → _k_scaled — אחרי מכפיל-אלפים קורא זנב «ו-500» / «ו 500» / «וחמש מאות» / «וחצי» /
«and 500» / «and five hundred» / «and a half»; רק < 1000, בלי פסיק לפני ה-ו׳, ובלי מילת-דילוג אחרי הזנב
(ימים/תשלומים/אשלם/נשאר) ⇒ אז נשאר הסכום העגול (כמו לפני התיקון).
"""
from __future__ import annotations

import inspect

import pytest

import app.conversation as c
from app.conversation import respond
from evals.harness import build_ctx


def _paid(text):
    return respond(text, build_ctx({})).paid_agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 2 אלף ו-500", 250000), ("שילמתי 2 אלף ו 500", 250000), ("שילמתי 2 אלף ו500", 250000),
    ("שילמתי 2 אלף וחמש מאות", 250000), ("שילמתי 2 אלף ו-500 ₪", 250000), ("העברתי 1 אלף ו-200 בביט", 120000),
    ("שילמתי 3 אלף וחצי", 350000), ("I paid 2 thousand and 500", 250000),
    ("I paid 2 thousand and five hundred", 250000), ("I paid 3 thousand and a half", 350000),
    ("paid 1.5k and 200", 170000),
])
def test_thousand_tail(text, agorot):
    assert _paid(text) == agorot


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 2 אלף", 200000),                       # בלי זנב — ללא שינוי (337)
    ("שילמתי 2 אלף, ו-500 אשלם מחר", 200000),        # פסיק ⇒ יתרה עתידית
    ("שילמתי 2 אלף ו-500 אשלם מחר", 200000),         # מילת-דילוג אחרי הזנב
    ("שילמתי 2 אלף ו-500 נשאר", 200000),
    ("שילמתי 2 אלף ו-5 ימים", 200000),
    ("שילמתי 2 אלף ו-3 תשלומים", 200000),
    ("שילמתי 2 אלף ו-1500", 200000),                 # זנב ≥ 1000 ⇒ לא מחברים
    ("שילמתי 2 אלף ושלום", 200000),
    ("שילמתי 1,500", 150000), ("שילמתי 750 ₪", 75000),
])
def test_thousand_tail_guards(text, agorot):
    assert _paid(text) == agorot


def test_customer_and_owner_see_full_amount():
    r = respond("שילמתי 2 אלף ו-500", build_ctx({"total": 500000}))   # חוב 5,000 ⇒ חלקי
    assert "2,500" in r.reply + r.owner_summary
    assert "(2,000 ₪)" not in r.reply and "(2,000 ₪)" not in r.owner_summary


def test_source_guard():
    src = inspect.getsource(c.extract_paid_amount)
    # מנהל 717: שני המסלולים (עברית / אנגלית) עוברים דרך summed(), והיא קוראת ל-_k_scaled — אותה הגנה, מקום אחד
    assert src.count("_k_scaled(") == 1 and "_k_mult(t, m.end())" not in src
    assert "summed(m, 1," in src and "summed(m, 2," in src
