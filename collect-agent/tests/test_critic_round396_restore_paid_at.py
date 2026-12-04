"""מבקר סבב 396 (KKKKK 🟠): `app/restore_guard.py` → `paid_marks_apply` כותב את `at` משורת `inv_paid` ביומן השלילות
ל-DB בלי בדיקת סוג (`at = st.get("at") or now`). 607 סגר בדיוק את הדפוס הזה ב-`ledger_apply` (`_txt`) — לא כאן.

- `at` שהוא אובייקט/רשימה (JSON תקין ⇒ עובר את `revocations_read`) ⇒ sqlite ProgrammingError ⇒ `restore_backup`
  מוחק את היעד ונכשל **כולו** (הודעה באנגלית) — גם סימוני «שולם» התקינים לא חוזרים; אין שחזור בכלל.
- `at` מספר/בוליאני ⇒ השחזור עובר אבל `closed_at='5'` ⇒ `dashboard()` ⇒ ValueError (`_collection_series`,
  fromisoformat) ⇒ מסך הבית נופל בכל טעינה אחרי השחזור.
בקרה: `at` מחרוזת ISO ⇒ תקין. הצעה: `at` רק מחרוזת ISO תקינה (אחרת עכשיו), כמו `_txt` ב-607."""
import json

import pytest

from app import restore_guard as rg
from tests.test_mgr579_restore_paid_marks import _iid, _restore


def _mark(svc, at, num="1002"):
    svc.sync()
    i = svc.db.one("SELECT id, external_id FROM invoices WHERE number=?", (num,))
    return rg.paid_marks_apply(svc.db.conn, [{"kind": "inv_paid", "key": rg.invoice_key(i["external_id"], i["id"]),
                                              "paid": True, "at": at}])


def test_control_iso_at(svc):
    assert _mark(svc, "2026-11-01T10:00:00")["paid_marks"] == 1
    svc.dashboard()


@pytest.mark.xfail(strict=True, reason="KKKKK: at מסוג שגוי ביומן ⇒ כל השחזור נכשל")
def test_restore_survives_bad_at_type(svc, clock, tmp_path):
    def after(s):
        s.mark_paid_outside(_iid(s))   # סימון תקין אחרי הגיבוי
        k = rg.invoice_key(s.db.one("SELECT external_id FROM invoices WHERE number='1002'")["external_id"],
                           _iid(s, "1002"))
        with open(rg.revocation_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "inv_paid", "key": k, "paid": True, "at": {"x": 1}}) + "\n")
    s2 = _restore(svc, clock, tmp_path, lambda s: None, after)
    assert s2.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed"


@pytest.mark.xfail(strict=True, reason="KKKKK: at מספרי ⇒ closed_at='5' ⇒ הדשבורד נופל")
@pytest.mark.parametrize("at", [5, 1.5, True])
def test_numeric_at_does_not_break_dashboard(svc, at):
    _mark(svc, at)
    svc.dashboard()
