"""גבי בדיקות 21.12 — אימות עיוור למבקר 333 (חלק העיצוב, `fff3630a`): אות «💔 הבטחה שנשברה» (`promise_lapsed`).

נמצא: ההבטחה (13.11) נשברה על חשבונית 1001; החוב **שולם במלואו** (נסגר במקור) לפני שיצאה תזכורת אחרי הפקיעה.
חודשיים אחר כך נפתחה ללקוחה חשבונית חדשה (1099) ⇒ התזכורת עליה נושאת `promise_lapsed=2026-11-13`: בעל העסק רואה
«הבטיחה ולא עמדה» על חוב שבו היא לא הבטיחה דבר. הצפוי: האות רק לאפיזודת החוב הנוכחית (`customers.episode_since`),
או כל עוד חשבונית ההבטחה פתוחה. בקרה: האות עצמו מופיע על החוב שבו ההבטחה נשברה."""
from __future__ import annotations

from datetime import timedelta

from tests.conftest import gi_doc
from tests.test_design_promise_lapsed_signal import _lapsed, _promise_then_lapse, api  # noqa: F401


def test_control_signal_on_the_broken_promise_debt(api, svc, clock):  # noqa: F811
    rid = _promise_then_lapse(api, svc, clock)
    assert _lapsed(api)["summary"][rid] == "2026-11-13"


def test_paid_debt_lapse_does_not_flag_a_new_debt(api, svc, clock, fake_gi):  # noqa: F811
    _promise_then_lapse(api, svc, clock)
    client = fake_gi.docs[0]["client"]
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["client"]["id"] != client["id"]]   # החוב הישן שולם
    api.post("/sync")
    assert svc.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed"
    clock.now += timedelta(days=60)
    new = gi_doc(99, client_id=client["id"], name=client["name"])
    new["client"]["phone"] = client.get("phone")
    fake_gi.docs.append(new)
    api.post("/sync")
    clock.now += timedelta(days=45)
    created = api.post("/plan").json()["created"]
    assert created
    lapsed = _lapsed(api)
    for view in ("summary", "list"):
        assert all(lapsed[view].get(i) is None for i in created), (view, lapsed[view])


def test_new_invoice_while_broken_debt_still_open_keeps_signal(api, svc, clock, fake_gi):  # noqa: F811
    """גבי עיצוב 21.12 (תיקון ל-c72b7dc5): בקרה הפוכה — חשבונית חדשה מצטרפת כשהחוב שעליו הובטח **עדיין פתוח** ⇒
    ההבטחה עדיין שבורה והאות נשאר (התיקון מבחין בחוב ששולם, לא בכל חשבונית חדשה)."""
    rid = _promise_then_lapse(api, svc, clock)
    client = fake_gi.docs[0]["client"]
    new = gi_doc(98, client_id=client["id"], name=client["name"])
    new["client"]["phone"] = client.get("phone")
    fake_gi.docs.append(new)
    api.post("/sync")
    assert svc.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "open"
    rows = _lapsed(api)
    assert rows["summary"][rid] == "2026-11-13" and rows["list"][rid] == "2026-11-13"
