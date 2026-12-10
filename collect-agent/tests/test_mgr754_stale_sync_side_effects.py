"""מנהל 754: ריצת סנכרון ישנה (שמדולגת מ-753) לא משאירה תופעות לוואי.

עד 753 אימוץ שם העסק מהפרופיל (`adopt_source_business_name`) וכרטיס המסמכים הפגומים (`_notify_malformed`)
רצו **לפני** בדיקת הריצה הישנה ומחוץ לנעילת הקליטה: ריצה ישנה דרסה שם עסק שהריצה החדשה כבר אימצה, ופתחה
כרטיס «מסמכים פגומים» על מסמך שכבר תוקן במקור. עכשיו שניהם רצים רק בריצה שנקלטת, בתוך הנעילה.
"""
from __future__ import annotations

import threading


def _race(svc, monkeypatch, change):
    """סנכרון A מושך; לפני שהוא קולט — `change` משנה את המקור וסנכרון B רץ עד הסוף. מחזיר את התוצאה של A."""
    orig, done = svc._resolve_sync_page_cap, []

    def hook(*a, **k):
        if not done:
            done.append(1)
            change()
            t = threading.Thread(target=svc.sync)
            t.start()
            t.join(10)
            assert not t.is_alive()
        return orig(*a, **k)

    monkeypatch.setattr(svc, "_resolve_sync_page_cap", hook)
    return svc.sync()


def _audits(svc, action: str) -> int:
    return svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=?", (action,))["n"]


def test_stale_run_does_not_touch_business_name(svc, monkeypatch):
    """A (ישנה) לא קוראת לפרופיל ולא דורסת את השם ש-B (החדשה) אימצה."""
    calls: list[str] = []

    def profile():
        calls.append(threading.current_thread().name)
        return {"name": "נגריית הצפון", "tax_id": ""}

    monkeypatch.setattr(svc.gi, "business_profile", profile, raising=False)
    main = threading.current_thread().name
    _race(svc, monkeypatch, lambda: None)
    assert _audits(svc, "sync_stale_snapshot") == 1
    assert svc.s.business_name == "נגריית הצפון"
    assert calls and main not in calls            # רק B פנתה לפרופיל
    assert _audits(svc, "business_name_from_source") == 1


def test_stale_run_does_not_open_malformed_card(svc, fake_gi, monkeypatch):
    """A משכה מסמך פגום; עד ש-B רצה הוא תוקן במקור ⇒ אין כרטיס «מסמכים פגומים» ואין audit."""
    svc.sync()
    good = fake_gi.docs[1]["amount"]
    fake_gi.docs[1]["amount"] = "NaN"
    _race(svc, monkeypatch, lambda: fake_gi.docs[1].__setitem__("amount", good))
    assert _audits(svc, "sync_stale_snapshot") == 1
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='doc_malformed'")
    assert _audits(svc, "doc_malformed") == 0


def test_ingested_run_still_adopts_name_and_opens_malformed_card(svc, fake_gi, monkeypatch):
    """ריצה רגילה (לא ישנה): אותה התנהגות כמו לפני — השם מאומץ, והכרטיס נפתח ואף חשבונית לא נסגרת."""
    svc.sync()
    monkeypatch.setattr(svc.gi, "business_profile", lambda: {"name": "נגריית הצפון", "tax_id": ""}, raising=False)
    fake_gi.docs[1]["amount"] = "NaN"
    out = svc.sync()
    assert out["closed"] == 0
    assert svc.s.business_name == "נגריית הצפון"
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent='doc_malformed' AND needs_owner=1")["n"] == 1
    assert _audits(svc, "sync_stale_snapshot") == 0


def test_newer_run_malformed_card_survives_stale_run(svc, fake_gi, monkeypatch):
    """ההפך: A נקייה, B (החדשה) רואה מסמך פגום ⇒ הכרטיס של B נשאר, ו-A לא סוגרת כלום."""
    svc.sync()
    before = {r["number"]: r["status"] for r in svc.db.q("SELECT number, status FROM invoices")}
    _race(svc, monkeypatch, lambda: fake_gi.docs[1].__setitem__("amount", "NaN"))
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent='doc_malformed'")["n"] == 1
    assert {r["number"]: r["status"] for r in svc.db.q("SELECT number, status FROM invoices")} == before
