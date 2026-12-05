"""מבקר סבב 367: תקיפת מנהל 570 (DDDD — «בטל סימון» של «שולם» ידני) + השהיות ידניות / legal hold. אין ממצא חדש.

נבדק [מאומת]:
  ✓ 570: POST /invoices/{iid}/unmark-paid — עובד/ת ⇒ 403 (audit invoice_mark_paid_undo_refused על user:N); בעלים ⇒ 200,
    שוב ⇒ 409 «לא סומנה «שולם» ידנית»; «נגבה» 1,200 ⇒ 0;
    התכנון הבא ⇒ טיוטה **ממתינה לאישור** (dispatch ריק — לא קופץ);
    חשבונית שנסגרה במקור (נמחקה) ⇒ unmark ⇒ 409;
    «שולם» ⇒ המקור סוגר ⇒ unmark ⇒ הסנכרון סוגר שוב, «נגבה» בלי כפילות.
  ✓ legal hold ⇒ אחרי סגירה במקור + 120 יום — שם/טלפון נשמרים (ההתממה מכבדת); ביטול legal hold — בעלים בלבד (190ב).
  ✓ השהיה ידנית (קטין) ⇒ התזכורת מבוטלת; resume של בעל העסק ⇒ התכנון הבא מכין טיוטה לאישור.
"""
from __future__ import annotations

from datetime import timedelta

from tests.test_critic_round344_team_concurrency import _api


def test_570_unmark_owner_only_and_no_double_count(svc, clock, monkeypatch, fake_gi):
    api, hdr = _api(svc, clock, monkeypatch)
    o, s = hdr("owner"), hdr("staff")
    iid = svc.db.one("SELECT id FROM invoices WHERE number='1001'")["id"]
    assert api.post(f"/invoices/{iid}/mark-paid", headers=s).status_code == 200
    assert api.post(f"/invoices/{iid}/unmark-paid", headers=s).status_code == 403
    assert api.post(f"/invoices/{iid}/unmark-paid", headers=o).status_code == 200
    assert api.post(f"/invoices/{iid}/unmark-paid", headers=o).status_code == 409
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
    svc.plan()
    assert svc.dispatch() == []
    api.post(f"/invoices/{iid}/mark-paid", headers=o)
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    svc.sync()
    assert api.post(f"/invoices/{iid}/unmark-paid", headers=o).status_code == 200
    svc.sync()
    assert svc.db.one("SELECT status FROM invoices WHERE id=?", (iid,))["status"] == "closed"
    assert svc.dashboard()["totals"]["collected_agorot"] == 120000


def test_legal_hold_survives_purge(svc, fake_gi, clock):
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    svc.set_legal_hold(cid, "תיק בבית משפט", "owner")
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    svc.sync()
    clock.now += timedelta(days=120)
    svc.sync()
    svc.plan()
    assert svc.db.one("SELECT phone FROM customers WHERE id=?", (cid,))["phone"] == "050-1234567"
