"""QA 21.12 (621c423a, אימות R6 cb39fa61): `totals.reminders_sent` (מזין את כרטיס R6 «שום דבר לא נשלח» ואת ה-KPI
«תזכורות שיצאו») ספר רק `sent_dry_run`. תזכורת שנקטעה (`send_unknown` — ייתכן שיצאה) ושליחה אמיתית (`sent`) לא נספרו.
עכשיו נספרות, כמו בטבלת החשבוניות וב-beta_metrics. נקטעה **והספק סירב** («לא יצאה», מנהל 777) ⇒ לא נספרת.
"""
from __future__ import annotations

from app.integrations.base import IntegrationError
from tests.test_mgr775_out_pending_before_provider_call import _approved
from tests.test_mgr777_cut_card_after_refusal import _slow_reminder


def _total(svc):
    return svc.dashboard()["totals"]["reminders_sent"]


def test_send_unknown_counted(svc, clock):
    rid = _approved(svc)
    svc.db.x("UPDATE reminders SET status='send_unknown' WHERE id=?", (rid,))
    assert _total(svc) == 1


def test_real_sent_counted(svc, clock):
    rid = _approved(svc)
    svc.db.x("UPDATE reminders SET status='sent' WHERE id=?", (rid,))
    assert _total(svc) == 1


def test_cut_and_refused_not_counted(svc, clock):
    rid, _ = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))
    assert svc._reminder(rid)["status"] == "send_unknown"
    assert _total(svc) == 0


def test_pending_not_counted(svc, clock):
    _approved(svc)
    assert _total(svc) == 0
