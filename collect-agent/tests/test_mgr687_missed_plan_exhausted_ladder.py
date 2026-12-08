"""מנהל 687 (מבקר 442 · XXXXXXX): הסדר שהוחמץ אחרי שכל התזכורות על החוב כבר נשלחו (הסולם מוצה).
כרטיס `plan_missed` אמר «התזכורות הרגילות חוזרות לאישורכם» ושורת ההסדר ב-/plans הייתה בלי `reminders_held` —
אבל `_plan_customer` עוצר ב-`max_reminders` ולא יוצר אף תזכורת ⇒ בעל העסק מחכה לתזכורות שלא יבואו.
עכשיו: `reminders_held == "exhausted"` (גובר על promise/paused — שניהם מבטיחים חזרה; לא על הסרה), הכרטיס אומר
שלא יישלחו נוספות, ושני המסכים מציגים רמז רביעי."""
from __future__ import annotations

import re
from datetime import timedelta

from app.policy import MAX_REMINDERS_PER_INVOICE
from app.service import plan_missed_text
from tests.test_critic_round442_missed_plan_exhausted import _exhaust_then_miss
from tests.test_mgr686_missed_plan_reminders_held import PLANS_TS, UI, _approved, _card, _miss, _row, api  # noqa: F401

N = MAX_REMINDERS_PER_INVOICE


def test_row_and_card_agree_when_ladder_is_exhausted(svc, api, clock):  # noqa: F811
    pid = _exhaust_then_miss(svc, clock)
    assert _row(api, pid)["reminders_held"] == "exhausted"
    body = _card(svc, pid)
    assert f"{N} התזכורות על החוב הזה כבר נשלחו" in body and "לא ישלח תזכורות נוספות" in body
    assert "חוזרות לאישורכם" not in body and "עד שתבדקו ותחדשו" not in body
    assert "הסדר חדש" in body                                # עדיין יש מה לעשות


def test_control_partial_ladder_still_promises_reminders(svc, api, clock):  # noqa: F811
    """תזכורת אחת נשלחה (לא מוצה) ⇒ ההתנהגות של 686 בלי שינוי, והתזכורות באמת חוזרות."""
    svc.sync()
    for r in svc.plan():
        svc.approve(r)
    svc.dispatch()
    assert 0 < len(svc.episode_sent(1)) < N
    pid = svc.propose_plan(1, 2)
    svc.approve_plan(pid, confirm_amount=True)
    _miss(svc, clock)
    assert "reminders_held" not in _row(api, pid)
    assert "חוזרות לאישורכם" in _card(svc, pid)


def test_exhausted_beats_promise_and_pause_but_not_opt_out(svc, api, clock):  # noqa: F811
    pid = _exhaust_then_miss(svc, clock)
    svc.db.x("UPDATE customers SET paused_reason='promise:until=2099-01-01' WHERE id=1")
    assert _row(api, pid)["reminders_held"] == "exhausted"    # «ואז חוזרות לאישורכם» היה שקר
    svc.db.x("UPDATE customers SET paused_reason='dispute' WHERE id=1")
    assert _row(api, pid)["reminders_held"] == "exhausted"    # «עד שתחדשו» — חידוש לא יחזיר אותן
    svc.db.x("UPDATE customers SET paused_reason=NULL, opted_out=1 WHERE id=1")
    assert _row(api, pid)["reminders_held"] == "opted_out"


def test_flag_drops_when_the_debt_is_paid(svc, api, clock):  # noqa: F811
    """הדגל חי: אין חשבונית פתוחה ואפיזודה חדשה ⇒ אין סולם מוצה."""
    pid = _exhaust_then_miss(svc, clock)
    svc.db.x("UPDATE invoices SET status='paid' WHERE customer_id=1")
    svc.db.x("UPDATE customers SET episode_since=? WHERE id=1", ((clock.now + timedelta(days=1)).isoformat(),))
    assert "reminders_held" not in _row(api, pid)


def test_card_text_variants():
    base = ("דנה", 1, 3, 10000, "2026-12-01", 30000)
    ex = plan_missed_text(*base, exhausted=True)
    assert "חוזרות לאישורכם" not in ex and "לא ישלח תזכורות נוספות" in ex
    both = plan_missed_text(*base, still_paused=True, exhausted=True)
    assert "השהיה נוספת" in both and "גם אחרי חידוש" in both and "עד שתבדקו ותחדשו" not in both
    hold = plan_missed_text(*base, owner_hold="minor", exhausted=True)
    assert hold == plan_missed_text(*base, owner_hold="minor")     # ר-6 גובר, בלי שינוי
    assert plan_missed_text(*base) == plan_missed_text(*base, exhausted=False)
    assert "050" not in ex and "@" not in ex                       # בלי פרטי קשר


def test_both_dashboards_carry_the_exhausted_hint():
    ts = re.search(r"exhausted: '([^']+)'", PLANS_TS).group(1)
    assert f'exhausted:"{ts}"' in UI
    assert "חזרו" not in ts and "חוזרות" not in ts and "הסדר חדש" in ts
