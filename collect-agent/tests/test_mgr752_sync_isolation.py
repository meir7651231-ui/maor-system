"""מנהל 752 · מבקר 496 EEEEEEEEEE: סנכרונים מקבילים לא חולקים את מונה המסמכים הפגומים, ותמונה ישנה לא סוגרת.

(1) המסמכים הפגומים נספרים ברשימה של הריצה (`MALFORMED_RUN`, ContextVar) ולא במונה שעל אובייקט הספק.
(2) ריצה שמשיכתה התחילה לפני ריצה שכבר נקלטה מחזיקה תמונה ישנה ⇒ נקלטת עם full=False (לא סוגרת) + audit.
"""
from __future__ import annotations

import threading

import pytest

from app.integrations.base import MALFORMED_RUN, safe_map
from tests.conftest import gi_doc


def _status(svc) -> dict[str, str]:
    return {x["number"]: x["status"] for x in svc.db.q("SELECT number, status FROM invoices")}


def _audits(svc, action: str) -> int:
    return svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=?", (action,))["n"]


def _after_fetch(svc, monkeypatch, fn):
    """מריץ את fn פעם אחת, אחרי שהסנכרון הראשון סיים למשוך ולפני שהוא קולט."""
    orig, done = svc.adopt_source_business_name, []

    def adopt(*a, **k):
        if not done:
            done.append(1)
            fn()
        return orig(*a, **k)

    monkeypatch.setattr(svc, "adopt_source_business_name", adopt)


def test_shared_counter_reset_mid_sync_does_not_close(svc, fake_gi, monkeypatch):
    svc.sync()
    fake_gi.docs[1]["amount"] = "NaN"

    def reset():   # מה שסנכרון מקביל עושה בתחילתו
        svc.gi.__dict__["malformed"] = 0
        svc.gi.__dict__["malformed_info"] = []

    _after_fetch(svc, monkeypatch, reset)
    svc.sync()
    assert _status(svc)["1002"] == "open"
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent='doc_malformed'")["n"] == 1


def test_run_list_does_not_leak_to_next_sync(svc, fake_gi):
    svc.sync()
    fake_gi.docs[1]["amount"] = "NaN"
    svc.sync()
    assert _status(svc)["1002"] == "open"
    assert MALFORMED_RUN.get() is None
    del fake_gi.docs[1]          # המסמך שולם במקור; הסנכרון הבא נקי ⇒ סוגר כרגיל
    svc.sync()
    assert _status(svc)["1002"] == "closed"


def test_run_list_reset_when_fetch_fails(svc, monkeypatch):
    def boom():
        raise RuntimeError("provider down")

    monkeypatch.setattr(svc.gi, "open_debts", boom)
    with pytest.raises(RuntimeError):
        svc.sync()
    assert MALFORMED_RUN.get() is None


def test_safe_map_outside_sync_counts_on_owner_only():
    class Owner:
        pass

    o = Owner()

    def bad(_doc):
        raise ValueError("x")

    assert safe_map(o, bad, {"number": "77"}) is None
    assert o.__dict__["malformed"] == 1
    assert MALFORMED_RUN.get() is None


def test_run_list_is_per_thread():
    class Owner:
        pass

    o, seen = Owner(), {}

    def bad(_doc):
        raise ValueError("x")

    def other():
        seen["start"] = MALFORMED_RUN.get()
        safe_map(o, bad, {})

    mine: list = []
    tok = MALFORMED_RUN.set(mine)
    try:
        safe_map(o, bad, {})
        t = threading.Thread(target=other)
        t.start()
        t.join(10)
    finally:
        MALFORMED_RUN.reset(tok)
    assert seen["start"] is None
    assert len(mine) == 1 and o.__dict__["malformed"] == 2


def test_stale_snapshot_does_not_close_newer_invoice(svc, fake_gi, monkeypatch):
    svc.sync()
    box: dict = {}

    def newer_sync():            # אחרי ש-A משך: חשבונית חדשה במקור, וסנכרון B רץ עד הסוף
        fake_gi.docs.append(gi_doc(4, phone="054-1112233", name="רות לוי"))
        t = threading.Thread(target=lambda: box.setdefault("r", svc.sync()))
        t.start()
        t.join(10)
        assert not t.is_alive()

    _after_fetch(svc, monkeypatch, newer_sync)
    out = svc.sync()             # A: התמונה שלו בלי 1004
    assert box["r"]["open"] == 3
    st = _status(svc)
    assert st["1004"] == "open", "תמונה ישנה סגרה חשבונית שסנכרון מאוחר יותר קלט"
    assert out["closed"] == 0
    assert _audits(svc, "sync_stale_snapshot") == 1


def test_stale_snapshot_then_normal_sync_closes(svc, fake_gi, monkeypatch):
    svc.sync()

    def newer_sync():
        t = threading.Thread(target=svc.sync)
        t.start()
        t.join(10)

    _after_fetch(svc, monkeypatch, newer_sync)
    svc.sync()
    del fake_gi.docs[0]
    assert svc.sync()["closed"] == 1
    assert _status(svc)["1001"] == "closed"
    assert _audits(svc, "sync_stale_snapshot") == 1


def test_sequential_syncs_are_never_stale(svc, fake_gi):
    for _ in range(3):
        svc.sync()
    del fake_gi.docs[0]
    assert svc.sync()["closed"] == 1
    assert _audits(svc, "sync_stale_snapshot") == 0


def test_failed_sync_does_not_make_later_one_stale(svc, fake_gi, monkeypatch):
    svc.sync()
    orig = svc.gi.open_debts
    monkeypatch.setattr(svc.gi, "open_debts", lambda: (_ for _ in ()).throw(RuntimeError("down")))
    with pytest.raises(RuntimeError):
        svc.sync()
    monkeypatch.setattr(svc.gi, "open_debts", orig)
    del fake_gi.docs[0]
    assert svc.sync()["closed"] == 1
    assert _audits(svc, "sync_stale_snapshot") == 0
