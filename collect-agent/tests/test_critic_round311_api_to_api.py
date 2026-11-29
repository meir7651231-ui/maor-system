"""מבקר סבב 311 (גבי חיבורים): מעבר בין שני ספקי API — חשבונית ירוקה ⇒ iCount.

נבדק [מאומת]:
  ✓ אימות 310 Q (מנהל 494): תשלום חלקי ⇒ «נגבה» סופר את כל מה ששולם (1,200+1,200 = 2,400 ₪ בסגירה); «שולם» ידני ו
    «כבר שולם» ברשימת הפתוחות נספרים; גרף הגבייה השבועי והמטבע הזר (USD בנפרד) תקינים. 🟡 R (ביטול במקור = «נגבה»)
    — עדיין פתוח (xfail ב-test_critic_round310).
  ✓ אחרי המעבר: iCount מסונכרן, החשבוניות שלו נכנסות, ואין שליחה על חשבוניות של הספק הקודם.
  🟡 S · app/service.py → _switch_source / sync (_closable_by — «ה-API סוגר רק את שלו», 493): החשבוניות הפתוחות מחשבונית
    ירוקה נשארות יתומות אחרי מעבר ל-iCount — «פתוחות» לתמיד (נספרות ב«פתוח לגבייה», 4 במקום 2), אף סנכרון לא יסגור אותן,
    והתזכורות המאושרות עליהן תקועות «מאושרת, ממתינה… ננסה שוב אוטומטית» (refresh_failed) — לתמיד. אותו פער של 308 N
    שתוקן רק למעבר ל-CSV (`_adopt_for_csv`). צפוי: במעבר בין ספקים — סימון «מהמקור הקודם» + פעולה (לאשר מחדש/שולם/
    להעביר), וסיבה ניתנת-לפעולה בתזכורת.
"""
from __future__ import annotations

import pytest

from app.demo_data import demo_source_factory


def _gi_then_icount(svc):
    factory, _ = demo_source_factory()
    svc._source_factory = factory
    svc.sync()
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.plan()
    for x in svc.db.q("SELECT id FROM reminders"):
        svc.approve(x["id"])
    svc.update_design_settings({"source": {"system": "icount"}}, "owner", True)
    svc.sync()


def test_icount_synced_and_nothing_sent_for_old_provider_control(svc):
    _gi_then_icount(svc)
    assert svc.db.one("SELECT count(*) n FROM invoices WHERE external_id LIKE 'icount:%'")["n"] == 2
    assert svc.dispatch() == []


@pytest.mark.xfail(strict=True, reason="סבב 311 S: מעבר GI⇒iCount — תזכורות על חשבוניות GI תקועות ב«ננסה שוב» לתמיד")
def test_old_provider_reminders_get_actionable_reason(svc):
    _gi_then_icount(svc)
    svc.dispatch()
    reasons = {r["block_reason"] for r in svc.db.q("SELECT block_reason FROM reminders r JOIN invoices i "
                                                     "ON i.id=r.invoice_id WHERE i.external_id LIKE 'doc%'")}
    assert reasons and "refresh_failed" not in reasons
