"""מבקר סבב 299 (גבי מנוע): קצוות לוח — 29 בפברואר בשנה לא-מעוברת, ויום-בחודש שלא קיים בחודש הנוכחי.

נבדק [מאומת]:
  ✓ לוח החגים/ימי השקט (policy.HOLIDAYS/QUIET_DAYS) תואם חישוב pyluach כולל הדחיות: יום השואה/הזיכרון
    ראשון⇒שני (2028), יום הזיכרון חמישי⇒רביעי (2029), תשעה באב בשבת⇒ראשון (2029).
  ✓ פריסת תשלומים מ-31 בחודש: 31.1 ⇒ 28.2 ⇒ 31.3 (plans._add_months מחשב מתאריך ההתחלה, לא מצטבר).
  ✓ «ב-31» ביוני ⇒ 30.6 (נצמד לסוף החודש).
  🟡 A · app/conversation.py → _named_date: «אשלם ב-29 בפברואר» ב-10.2.2027 (שנה לא-מעוברת) ⇒ 29.2.2028.
    הלקוח מקבל «רשמנו שהתשלום צפוי עד יום שלישי 29.2.2028» ובעל העסק מתבקש לאשר מועד בעוד שנה.
    גם «February 29» / «the 29th of February» ⇒ אותו דבר; ואילו «ב-29.2» ⇒ «עד איזה תאריך?» (לא עקבי).
    צפוי: 28.2 של השנה (או שאלת הבהרה) — לא קפיצה של שנה.
  🟡 B · app/conversation.py → _month_day: יום שלא קיים בשארית החודש הנוכחי מתכווץ ל«היום».
    «אשלם ב-30 לחודש» ב-28.2.2027 ⇒ 28.2 — «רשמנו… עד יום ראשון 28.2, ולא נשלח תזכורות עד אז», כלומר אין
    שום דחייה והתזכורת יוצאת מחר, אף שהלקוח הבטיח ל-30 (= 30.3). כך גם «ב-31 לחודש» ב-30.4 ⇒ 30.4.
    צפוי: היום המבוקש בחודש הבא שבו הוא קיים (30.3 / 31.5) — מועד עתידי, לא היום.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from app.plans import _add_months
from app.policy import HOLIDAYS, QUIET_DAYS
from evals.harness import build_ctx


def _ask(text: str, today: date):
    return respond(text, replace(build_ctx({"state": "awaiting_date"}), today=today))


def _req(r):
    return r.requested_date or r.promise_date


def test_quiet_days_postponements_control():
    assert QUIET_DAYS["2028-04-24"] == "יום השואה" and QUIET_DAYS["2028-05-01"] == "יום הזיכרון"
    assert QUIET_DAYS["2029-04-18"] == "יום הזיכרון" and QUIET_DAYS["2029-07-22"] == "תשעה באב"
    assert HOLIDAYS["2026-09-26"] == "סוכות"  # חג שחל בשבת — נשאר חג


def test_month_end_installments_control():
    start = date(2027, 1, 31)
    assert [_add_months(start, i) for i in range(3)] == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)]


def test_day_31_in_30_day_month_control():
    assert _req(_ask("אשלם ב-31", date(2027, 6, 5))) == date(2027, 6, 30)


@pytest.mark.xfail(strict=True, reason="סבב 299 A: 29 בפברואר בשנה לא-מעוברת ⇒ 29.2 של השנה הבאה")
@pytest.mark.parametrize("text", ["אשלם ב-29 בפברואר", "February 29", "I will pay on the 29th of February"])
def test_feb29_non_leap_year_not_a_year_away(text):
    r = _ask(text, date(2027, 2, 10))
    assert "2028" not in r.reply
    d = _req(r)
    assert d is None or d <= date(2027, 3, 1)


@pytest.mark.xfail(strict=True, reason="סבב 299 B: יום-בחודש שלא קיים בשארית החודש ⇒ מתכווץ להיום")
@pytest.mark.parametrize(("text", "today", "want"), [
    ("אשלם ב-30 לחודש", date(2027, 2, 28), date(2027, 3, 30)),
    ("אשלם ב-31 לחודש", date(2027, 4, 30), date(2027, 5, 31)),
])
def test_missing_month_day_rolls_forward_not_today(text, today, want):
    r = _ask(text, today)
    assert _req(r) == want
