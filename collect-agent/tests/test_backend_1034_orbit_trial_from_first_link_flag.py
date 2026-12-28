"""BACKLOG מבקר 269ℹ️ (1034): עסק שהמנוי שלו בארגון-אורביט A בוטל, מנתק ומקשר לארגון B ⇒ אורביט שולח `trial`
עם trial_start=היום ⇒ עוד 14 יום חינם, אף שגבי יודע (`orbit_first_linked_at`) שהעסק קושר לפני 20 יום.

ההכרעה = מדיניות (מאיר/אורביט מחייב) ⇒ נבנה מאחורי דגל `ORBIT_TRIAL_FROM_FIRST_LINK` (**כבוי כברירת מחדל**):
  · כבוי ⇒ בדיוק כמו היום (trial_start של אורביט קובע).
  · דלוק ⇒ הניסיון נספר מ-min(trial_start, הקישור הראשון); `trial_start` בתשובה נשאר של אורביט,
    `trial_counted_from` = הקישור הראשון. קישור ראשון מאוחר / חסר / לא תקין ⇒ כמו היום.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import date

import pytest

from app import orbit_entitlement as oe
from app.config import load_settings
from app.service import ORBIT_FIRST_LINK
from tests.test_orbit_entitlement import _ent, _ingest, _link, keys  # noqa: F401 — fixture

TODAY = date(2026, 11, 21)
ENT = {"plan": "monthly", "status": "trial", "trial_start": "2026-11-20", "paid_until": "",
       "billing_url": "", "received_at": None}


def _ev(first=None):
    return oe.evaluate(ENT, TODAY, trial_days=14, price_ils_month=49, first_linked=first)


def test_without_first_link_unchanged():
    t = _ev()
    assert t["active"] and t["ends"] == "2026-12-04" and "trial_counted_from" not in t


def test_earlier_first_link_counts_from_it():
    t = _ev("2026-11-01")   # קושר לפני 20 יום ⇒ 14 יום מ-1.11 כבר עברו
    assert not t["active"] and t["state"] == "trial_expired" and t["ends"] == "2026-11-15"
    assert t["trial_start"] == "2026-11-20" and t["trial_counted_from"] == "2026-11-01"


def test_first_link_inside_window_shortens_but_stays_active():
    t = _ev("2026-11-15")
    assert t["active"] and t["ends"] == "2026-11-29" and t["days_left"] == 8


@pytest.mark.parametrize("first", ["2026-11-25", "2026-11-20", "", "garbage", "2026-13-40", None, 20261101])
def test_later_same_or_invalid_first_link_unchanged(first):
    t = _ev(first)
    assert t["ends"] == "2026-12-04" and "trial_counted_from" not in t


def test_active_subscription_ignores_first_link():
    ent = {**ENT, "status": "active", "paid_until": "2026-12-20"}
    t = oe.evaluate(ent, TODAY, trial_days=14, price_ils_month=49, first_linked="2026-01-01")
    assert t["state"] == "active" and "trial_counted_from" not in t


def test_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("ORBIT_TRIAL_FROM_FIRST_LINK", raising=False)
    assert load_settings().orbit_trial_from_first_link is False
    monkeypatch.setenv("ORBIT_TRIAL_FROM_FIRST_LINK", "1")
    assert load_settings().orbit_trial_from_first_link is True


def _relinked_trial(svc):
    _link(svc)
    svc.db.x("INSERT OR REPLACE INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
             (ORBIT_FIRST_LINK, json.dumps("2026-10-01"), "t"))
    today = svc.clock().date().isoformat()
    _ingest(svc, _ent(svc, status="trial", trial_start=today, paid_until=""))


def test_service_flag_off_keeps_orbit_trial(svc):
    _relinked_trial(svc)
    t = svc.trial()
    assert t["source"] == "orbit" and t["active"] and "trial_counted_from" not in t


def test_service_flag_on_counts_from_first_link(svc):
    _relinked_trial(svc)
    svc.s = replace(svc.s, orbit_trial_from_first_link=True)
    t = svc.trial()
    assert t["trial_counted_from"] == "2026-10-01" and t["state"] == "trial_expired" and not t["active"]


def test_service_flag_on_corrupt_setting_is_safe(svc):
    _relinked_trial(svc)
    svc.db.x("UPDATE business_settings SET value='{bad' WHERE key=?", (ORBIT_FIRST_LINK,))
    svc.s = replace(svc.s, orbit_trial_from_first_link=True)
    t = svc.trial()
    assert t["active"] and "trial_counted_from" not in t
