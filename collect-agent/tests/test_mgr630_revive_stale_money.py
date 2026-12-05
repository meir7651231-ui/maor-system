"""מנהל 630 (מבקר 409 · CCCCCC): «חידוש» אחרי ר-6 לא מחזיר לתור תשובת גבייה שנוסחה על יתרה שהשתנתה בזמן
ההשהיה (שולם/נסגר/עודכן). לפני 630: הטיוטה «אפשר לשלם (1,200 ₪)…» חזרה לאישור בלי סימון, ואישורה נדחה
(amount_changed) — רעש ובלבול. יתרה ללא שינוי ⇒ ביט-זהה ל-619 (חוזרת עם הערת ⏸)."""
from dataclasses import replace
from datetime import timedelta

import pytest


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _held(svc, text="איך משלמים?"):
    assert svc.inbox is not None
    svc.sync()
    _trial(svc)
    did = svc.inbound("sms", "050-1234567", text)["draft_id"]
    svc.set_hold(1, "minor")
    return did


def _ids(svc):
    return {x["id"] for x in svc.inbox.drafts()}


def test_closed_debt_money_draft_not_revived(svc, fake_gi):
    did = _held(svc)
    svc.mark_paid_outside(1)
    svc.resume_customer(1)
    assert did not in _ids(svc)
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("superseded", "system:held_amount_changed")
    assert svc.db.q("SELECT id FROM audit WHERE action='held_draft_not_revived'")
    with pytest.raises(ValueError, match="השתנתה בזמן ההשהיה"):
        svc.inbox.approve_draft(did)
    assert not svc.db.q("SELECT id FROM messages WHERE customer_id=1 AND direction='out'")


def test_unchanged_balance_revived_bit_identical(svc, fake_gi):
    did = _held(svc)
    svc.resume_customer(1)
    card = next(x for x in svc.inbox.drafts() if x["id"] == did)
    assert "⏸" in (card["owner_summary"] or "")
    assert not svc.db.q("SELECT id FROM audit WHERE action='held_draft_not_revived'")


def test_second_resume_does_not_revive(svc, fake_gi):
    did = _held(svc)
    svc.mark_paid_outside(1)
    svc.resume_customer(1)
    svc.set_hold(1, "minor")
    svc.resume_customer(1)
    assert did not in _ids(svc)


def test_source_guard():
    import inspect

    from app.service import CollectService
    src = inspect.getsource(CollectService._revive_held_drafts)
    assert "held_amount_changed" in src and "open_total" in src
