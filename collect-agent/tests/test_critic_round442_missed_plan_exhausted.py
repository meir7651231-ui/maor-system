"""מבקר סבב 442 · XXXXXXX — הסדר שהוחמץ אחרי שכבר נשלחו ללקוח 3 תזכורות (הסולם מוצה): כרטיס `plan_missed` אומר
«התזכורות הרגילות חוזרות לאישורכם» ושורת ההסדר ב-/plans בלי `reminders_held` (מנהל 686 בודק השהיה/הסרה/הבטחה
בלבד) — אבל התכנון לא יוצר אף תזכורת (`max_reminders`), ולצד זה כרטיס «מוצו 3 התזכורות». שני משפטים סותרים,
ובעל העסק מחכה לתזכורות שלא יבואו.
בעלים: גבייה סוכן · `app/main.py` → `/plans` → `held` + `app/service.py` → נוסח כרטיס `plan_missed`.
"""
from datetime import timedelta

import pytest

from tests.test_mgr686_missed_plan_reminders_held import _card, _row, api  # noqa: F401


def _exhaust_then_miss(svc, clock):
    svc.sync()
    for _ in range(40):
        if len(svc.episode_sent(1)) >= 3:
            break
        svc.sync()
        for r in svc.plan():
            svc.approve(r)
        svc.dispatch()
        clock.now += timedelta(days=1)
    assert len(svc.episode_sent(1)) == 3
    pid = svc.propose_plan(1, 2)
    svc.approve_plan(pid, confirm_amount=True)
    clock.now += timedelta(days=20)
    svc.sync()
    svc.plan()
    return pid


def test_control_no_reminders_after_exhausted_missed_plan(svc, api, clock):  # noqa: F811
    _exhaust_then_miss(svc, clock)
    for _ in range(5):
        clock.now += timedelta(days=2)
        svc.sync()
        assert svc.plan() == []


@pytest.mark.xfail(strict=True, reason="XXXXXXX: לוח ההסדרים אומר שהתזכורות חוזרות למרות שהסולם מוצה")
def test_missed_plan_row_flags_exhausted_ladder(svc, api, clock):  # noqa: F811
    pid = _exhaust_then_miss(svc, clock)
    assert _row(api, pid)["reminders_held"]


@pytest.mark.xfail(strict=True, reason="XXXXXXX: כרטיס plan_missed מבטיח תזכורות שלא יצאו (הסולם מוצה)")
def test_missed_plan_card_not_promising_reminders(svc, api, clock):  # noqa: F811
    pid = _exhaust_then_miss(svc, clock)
    assert "חוזרות לאישורכם" not in _card(svc, pid)
