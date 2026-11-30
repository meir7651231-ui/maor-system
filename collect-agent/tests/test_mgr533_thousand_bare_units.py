"""מנהל 533 — מבקר 338 · PP: אלף + יחידות בלי ו׳ החיבור.

הבאג: «שילמתי אלף 500» / «2 אלף 300» (חוב 5,000) ⇒ «שילם/ה חלק (1,000 ₪ / 2,000 ₪)» — היחידות אבדו.
עכשיו: 3 ספרות (100–999) מיד אחרי «אלף/אלפים/אלפיים/thousand», על אלפים שלמים, בלי פסיק ובלי מילת-דילוג
אחריהן (נשאר/אשלם/תשלומים/…) ⇒ נספרות. «2 אלף 3 תשלומים» / «2 אלף 15/11» / «אלף, 500 נשאר» ⇒ כמו קודם.
וגם (נמצא תוך כדי, קיים מלפני): «שילמתי חמש מאות 300» ⇒ «500 300» נקרא כמפריד-אלפים ברווח ⇒ 500,300 ₪.
מספר שהומר ממילים לא מתמזג עם הספרות שאחריו ⇒ 500.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.conversation import OpenInvoice, extract_paid_amount, normalize, respond
from evals.harness import build_ctx


def _p(t):
    return extract_paid_amount(normalize(t))


@pytest.mark.parametrize(("text", "ag"), [
    ("שילמתי אלף 500", 150000), ("שילמתי 2 אלף 300", 230000), ("שילמתי אלפיים 300", 230000),
    ("שילמתי 3 אלפים 250", 325000), ("שילמתי 2 אלף 300 ש\"ח", 230000), ("I paid 2 thousand 300", 230000),
    ("העברתי 2 אלף 300 בביט", 230000),
])
def test_bare_units_after_thousand_counted(text, ag):
    assert _p(text) == ag


@pytest.mark.parametrize(("text", "ag"), [
    ("שילמתי אלף 500 נשאר", 100000), ("שילמתי 2 אלף 300 אשלם מחר", 200000), ("שילמתי 2 אלף 3 תשלומים", 200000),
    ("שילמתי 2 אלף 15/11", 200000), ("שילמתי אלף, 500 נשאר", 100000), ("שילמתי 1.5 אלף 300", 150000),
    ("שילמתי 2 אלף 20:30", 200000), ("שילמתי 2 אלף 50", 200000), ("שילמתי 2 אלף 3000", 200000),
    ("שילמתי אלף", 100000), ("שילמתי 2 אלף ו-500", 250000),
])
def test_guards_unchanged(text, ag):
    assert _p(text) == ag


@pytest.mark.parametrize(("text", "ag"), [("שילמתי חמש מאות 300", 50000), ("שילמתי מאה 300", 10000),
                                          ("I paid five hundred 300", 50000), ("שילמתי 1 200", 120000),
                                          ("שילמתי שש מאות", 60000)])
def test_words_number_not_merged_with_following_digits(text, ag):
    assert _p(text) == ag


def test_owner_and_customer_text_show_full_amount():
    ctx = replace(build_ctx({}), invoices=(OpenInvoice("1", 500000, "ILS"),))
    r = respond("שילמתי אלף 500", ctx)
    assert r.paid_agorot == 150000 and "1,500 ₪" in r.owner_summary and "1,500 ₪" in r.reply
    assert "ההודעה: \"שילמתי אלף 500\"" in r.owner_summary   # הציטוט = המקור, לא הטקסט המנורמל
