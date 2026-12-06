"""מבקר סבב 427 · בסיס `0c392de1`.

אימות: JJJJJJJ ✓ (מנהל 656 — `iter_open_invoices` מסנן לפי `OPEN_DEBT_TYPES`; הזיכוי עצמו נקלט כחוב). EEEEEEE /
FFFFFFF / GGGGGGG / HHHHHHH / KKKKKKK — עדיין פתוחים.
✓ תקיפת 656: מסמכים 320 (חשבונית מס-קבלה), 400 (קבלה), 10 (הצעת מחיר), 200 (תעודת משלוח) בסטטוס פתוח ⇒ לא נקלטים
כחוב (allowlist, לא denylist) — בקרה.
✓ דומיין · ייבוא CSV חוזר באמצע שיחה (טיוטה «אפשר לשלם (1,200 ₪)» ממתינה): סכום חדש 700 / סכום 0 (שולם) / החשבונית
עברה ללקוחה אחרת ⇒ `system:amount_changed` + כרטיס, אין שליחה; אותו קובץ ⇒ נשלח (בקרה). שורה שחסרה בקובץ לא סוגרת —
לפי התכנון («ייבוא חלקי»), לא ממצא.
סבב נקי — אין ממצאים חדשים.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since
from tests.conftest import gi_doc

_H = "מספר חשבונית,שם לקוח,טלפון,אימייל,סכום,תאריך\n"
_R1 = "1001,דנה כהן,050-1234567,c1@example.com,{a},01/10/2026\n"
_R2 = "1002,יוסי לוי,052-7654321,c2@example.com,800,01/10/2026\n"


@pytest.mark.parametrize("doc_type", [320, 400, 10, 200])
def test_656_non_debt_types_not_imported_control(svc, fake_gi, doc_type):
    d = gi_doc(9, amount="500.00")
    d["type"] = doc_type
    fake_gi.docs.append(d)
    svc.sync()
    assert not svc.db.q("SELECT 1 FROM invoices WHERE external_id='doc9'")


_SECOND = {
    "amount_700": (_H + _R1.format(a=700) + _R2, False),
    "paid_zero": (_H + _R1.format(a=0) + _R2, False),
    "transferred": (_H + "1001,רונית לוי,053-2222222,r@example.com,1200,01/10/2026\n" + _R2, False),
    "same_file": (_H + _R1.format(a=1200) + _R2, True),
}


@pytest.mark.parametrize("case", list(_SECOND))
def test_csv_reimport_mid_conversation_control(svc, clock, case):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(), source_system="csv")
    svc.import_csv((_H + _R1.format(a=1200) + _R2).encode())
    svc.inbound("sms", "050-1234567", "איך משלמים?")
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]
    clock.now += timedelta(hours=1)
    body, sends = _SECOND[case]
    svc.import_csv(body.encode())
    mark = sent_mark(svc.sender.sent)
    svc.inbox.approve_draft(d)
    out = sent_since(svc.sender.sent, mark)
    if sends:
        assert len(out) == 1 and "1,200" in out[0]["body"]
    else:
        assert out == []
        assert svc.db.one("SELECT decided_by FROM drafts WHERE id=?", (d,))["decided_by"] == "system:amount_changed"
