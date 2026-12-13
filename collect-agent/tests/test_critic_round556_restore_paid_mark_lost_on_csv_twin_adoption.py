"""מבקר סבב 556 (🟡, גבייה סוכן): «שולם» ידני על חשבונית CSV שאומצה ל-API אחרי הגיבוי — אובד בשחזור ⇒ תזכורת שוב.

[מאומת] עסק שעבר מ-CSV לחשבונית ירוקה: בגיבוי החשבונית 1001 היא `csv:1001` (פתוחה). אחרי הגיבוי — מעבר ל-API וסנכרון
⇒ `_merge_csv_twin` מאמץ את השורה (external_id ⇒ `doc1`); בעל העסק מסמן «שולם מחוץ למערכת» ⇒ ביומן השלילות
`inv_paid` עם `invoice_key('doc1', …)`. שחזור: ב-DB המשוחזר השורה היא `csv:1001` ⇒ המפתח לא תואם ⇒
`paid_marks_apply` שומר ממתין (`restore_paid_pending`, paid_pending=1). אחרי שחרור העצירה, מעבר-מחדש ל-API וסנכרון ⇒
`_merge_csv_twin` שוב מאמץ את `csv:1001` ⇒ doc1 — אבל זו **לא** חשבונית חדשה (prev_cur קיים) ⇒
`_apply_pending_paid_mark` לא נקרא ⇒ 1001 פתוחה (owner_paid_at=None) ו-plan() מכין לה תזכורת גבייה —
על חשבונית שבעל העסק סימן ששולמה
(המקור עדיין מציג אותה פתוחה — לכן סומנה ידנית). הממתין נשאר בטבלה לתמיד.
מצופה: אימוץ-תאום (csv ⇒ API) צורך גם את הסימון הממתין לפי המזהה החדש (או paid_marks_apply מתאים לפי מספר+סוג
כשהמזהה התחלף) ⇒ 1001 נסגרת ואין תזכורת.
בקרה: גיבוי **אחרי** האימוץ ⇒ הסימון מוחל בשחזור (579).
✓ נבדק בלי ממצא (סבב 556): `_reapprove_queued` (מאושר/בשליחה ⇒ אישור מחדש), `_unverify_orbit` + `max_entitlement_iat`
(טוקן ישן נדחה; רצפה), `pending_paid_take` לחשבונית API חדשה (580), השהיות ממתינות ללקוח שנוצר אחרי הגיבוי (663).
רכיב: app/service.py → `_merge_csv_twin` / ingest (`_apply_pending_paid_mark` רק כש-prev_cur is None) ;
app/restore_guard.py → `paid_marks_apply` / `pending_paid_take`.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key
from app.service import CollectService

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n"


def _csv_business(svc, tmp_path):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    led = tmp_path / "optout.ledger"
    svc.s = replace(svc.s, optout_ledger=str(led))
    object.__setattr__(svc.s, "source_system", "csv")
    svc._switch_source("csv")
    svc.import_csv((H + "1001,דנה כהן,050-1234567,1200,2026-10-01\n").encode())
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    return box, led


def _to_api(s):
    s.update_design_settings({"source": {"system": "greeninvoice"}}, "owner", True)
    s.sync()


def _mark(s):
    s.mark_paid_outside(s.db.one("SELECT id FROM invoices WHERE number='1001'")["id"])


def _restore_and_resync(svc, clock, tmp_path, box, led, bk):
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=str(led)))), gi=svc.gi,
                        clock=clock)
    restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    clock.now += timedelta(days=1)
    _to_api(s2)
    s2.plan()
    return s2


def _state(s2):
    inv = s2.db.one("SELECT status FROM invoices WHERE number='1001'")
    rems = s2.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.number='1001' "
                   "AND r.status!='cancelled'")
    return inv["status"], len(rems)


def test_control_backup_after_adoption_keeps_mark(svc, clock, tmp_path):
    box, led = _csv_business(svc, tmp_path)
    _to_api(svc)
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    _mark(svc)
    assert _state(_restore_and_resync(svc, clock, tmp_path, box, led, bk)) == ("closed", 0)


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFF: אימוץ-תאום csv⇒API לא צורך את «שולם» הממתין ⇒ החשבונית נפתחת")
def test_paid_mark_after_adoption_survives_restore(svc, clock, tmp_path):
    box, led = _csv_business(svc, tmp_path)
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    _to_api(svc)
    _mark(svc)
    assert _state(_restore_and_resync(svc, clock, tmp_path, box, led, bk)) == ("closed", 0)
