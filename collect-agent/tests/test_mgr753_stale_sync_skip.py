"""מנהל 753 · מבקר 497 FFFFFFFFFF: ריצת סנכרון ישנה (משיכתה התחילה לפני ריצה שכבר נקלטה) לא נקלטת בכלל.

עד 752 היא נקלטה עם `full=False`: לא סגרה, אבל פתחה מחדש חשבונית שהריצה החדשה סגרה כשולמה (+ כרטיס
«נפתחה שוב» כוזב). עכשיו היא מדלגת על הקליטה; הסנכרון הבא קולט כרגיל.
"""
from __future__ import annotations

import json
import threading

from tests.conftest import gi_doc


def _status(svc) -> dict[str, str]:
    return {r["number"]: r["status"] for r in svc.db.q("SELECT number, status FROM invoices")}


def _race(svc, fake_gi, monkeypatch, change):
    """סנכרון A מושך; לפני שהוא קולט — `change` משנה את המקור וסנכרון B רץ עד הסוף. מחזיר את התוצאה של A."""
    orig, done = svc.adopt_source_business_name, []

    def adopt(*a, **k):
        if not done:
            done.append(1)
            change()
            t = threading.Thread(target=svc.sync)
            t.start()
            t.join(10)
            assert not t.is_alive()
        return orig(*a, **k)

    monkeypatch.setattr(svc, "adopt_source_business_name", adopt)
    return svc.sync()


def test_stale_run_does_not_reopen_and_reports_current_open(svc, fake_gi, monkeypatch):
    svc.sync()
    before = sum(1 for s in _status(svc).values() if s == "open")
    out = _race(svc, fake_gi, monkeypatch,
                lambda: fake_gi.docs.__setitem__(slice(None), [d for d in fake_gi.docs if d["id"] != "doc1"]))
    assert _status(svc)["1001"] == "closed"
    assert out == {"open": before - 1, "closed": 0}
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='api_invoice_reopened'")
    row = svc.db.one("SELECT detail FROM audit WHERE action='sync_stale_snapshot'")
    assert json.loads(row["detail"])["skipped"] == before


def test_stale_run_does_not_add_what_newer_run_did_not_see(svc, fake_gi, monkeypatch):
    """התמונה הישנה לא נקלטת בכלל — גם לא שורות שלה; הכול מגיע מהריצה החדשה."""
    svc.sync()
    n = svc.db.one("SELECT COUNT(*) n FROM invoices")["n"]
    _race(svc, fake_gi, monkeypatch, lambda: fake_gi.docs.append(gi_doc(4, phone="054-1112233", name="רות לוי")))
    st = _status(svc)
    assert st["1004"] == "open" and len(st) == n + 1


def test_real_reopen_after_stale_run_is_still_detected(svc, fake_gi, monkeypatch):
    """אחרי ריצה ישנה שדולגה, פתיחה-מחדש אמיתית במקור (קבלה שבוטלה) נקלטת בסנכרון הבא."""
    svc.sync()
    doc1 = next(d for d in fake_gi.docs if d["id"] == "doc1")
    _race(svc, fake_gi, monkeypatch, lambda: fake_gi.docs.remove(doc1))
    assert _status(svc)["1001"] == "closed"
    fake_gi.docs.append(doc1)
    svc.sync()
    assert _status(svc)["1001"] == "open"
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='sync_stale_snapshot'")["n"] == 1
