"""מנהל 524 (מבקר 333ℹ️ — pytest מלא ~590 שנ׳, קרוב למגבלת 600): סימולציות 60 היום היו ~125 שנ׳ מהריצה.

פרופיל: ~95% מהזמן היה TestClient בלי `with` — event loop חדש בחוט חדש לכל אחת מ-3,060 הבקשות
(העבודה עצמה ב-/dispatch: ~0.15ms מול ~2.6ms לבקשה). תיקון בבדיקות בלבד:
  1. `with api:` סביב לולאות הסימולציה (test_e2e, test_beta_lifecycle) — portal אחד לכל הריצה.
  2. `_run` של הבטא ממוטמן (`functools.cache`) — test_all_outgoing_are_dry_run הריץ את garage שוב.
כאן: (א) שקילות — אותה סימולציה קצרה עם/בלי `with` ⇒ אותן הודעות בדיוק (האפליקציה בלי lifespan);
(ב) הגנת-מקור — שני התיקונים לא נעלמים בשקט.
"""
from __future__ import annotations

import inspect
import re
from datetime import timedelta

from app.beta_seeds import beta_docs
from tests import test_beta_lifecycle as beta
from tests import test_e2e as e2e

DAYS = 4
_RANDOM = re.compile(r"(gabi\.example/[a-z]+/)[A-Za-z0-9_-]+")  # קוד קישור אקראי לכל ריצה


def _short_sim(hold_open: bool):
    api, svc, _fake, clock = e2e.build(beta_docs("garage"), beta.START)

    def loop():
        for _ in range(DAYS):
            day0 = clock.now.replace(hour=8, minute=0)
            clock.now = day0
            api.post("/sync")
            api.post("/plan")
            for r in api.get("/reminders", params={"status": "pending_approval"}).json():
                if not r["block_reason"]:
                    api.post(f"/reminders/{r['id']}/approve")
            clock.now = clock.now.replace(hour=0, minute=0)
            end = clock.now + timedelta(days=1)
            while clock.now < end:
                api.post("/dispatch")
                clock.now += timedelta(hours=2)
            clock.now = day0 + timedelta(days=1)

    if hold_open:
        with api:
            loop()
    else:
        loop()
    rows = svc.db.q("SELECT id, invoice_id, status, approved_by, template_key FROM reminders "
                    "ORDER BY id")
    return ([(m["channel"], m["to"], _RANDOM.sub(r"\1<code>", m["body"])) for m in svc.sender.sent],
            [tuple(r) for r in rows])


def test_held_open_client_is_equivalent():
    sent_a, rows_a = _short_sim(hold_open=False)
    sent_b, rows_b = _short_sim(hold_open=True)
    assert sent_a, "הסימולציה הקצרה לא שלחה כלום — השקילות לא בודקת דבר"
    assert sent_a == sent_b
    assert rows_a == rows_b


def test_app_has_no_lifespan_hooks():
    """`with api:` מריץ startup/shutdown. היום אין — אם יתווספו, השקילות למעלה צריכה לכסות אותם."""
    api, *_ = e2e.build([], beta.START)
    assert not api.app.router.on_startup and not api.app.router.on_shutdown


def test_source_guard_simulations_hold_one_portal():
    assert "    with api:\n" in inspect.getsource(e2e.test_60_day_simulation_invariants)
    assert "    with api:\n" in inspect.getsource(beta._run.__wrapped__)
    assert hasattr(beta._run, "cache_info"), "_run של הבטא לא ממוטמן — garage ירוץ פעמיים"
