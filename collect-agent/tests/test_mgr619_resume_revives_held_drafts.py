"""מנהל 619 (מבקר 402 · RRRRR 🟡): סימון ר-6 עוצר טיוטות תשובה ממתינות (`system:owner_hold`, מנהל 359) — אבל
«חידוש» לא החזיר אותן ⇒ «איך אפשר לשלם?» נשאר בלי תשובה ובלי כרטיס. עכשיו `resume_customer` ⇒
`_revive_held_drafts`: חזרה ל-`pending_approval` (גם מה שאושר לפני הסימון — אישור ישן לא יוצא בלי עין) + הערה
בכרטיס + `drafts_revived` ב-audit. לא חוזרות: הצעת פריסה, לקוח מותמם, אחרי הסרה (חוץ ממה שמותר), ישנה מ-180 יום."""
from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN


def _ask(svc, text="איך משלמים?"):
    svc.sync()
    return svc.inbound("sms", "050-1234567", text)["draft_id"]


def _row(svc, did):
    return svc.db.one("SELECT status, decided_by, decided_at, owner_summary FROM drafts WHERE id=?", (did,))


def test_resume_revives_pending_reply(svc):
    did = _ask(svc)
    svc.set_hold(1, "deceased", "המשפחה הודיעה", "owner")
    svc.resume_customer(1)
    r = _row(svc, did)
    assert (r["status"], r["decided_by"], r["decided_at"]) == ("pending_approval", None, None)
    assert "נעצרה בזמן ההשהיה" in r["owner_summary"]
    assert did in [d["id"] for d in svc.inbox.drafts()]
    a = svc.db.one("SELECT detail FROM audit WHERE action='resume_customer' ORDER BY id DESC LIMIT 1")
    assert '"drafts_revived": 1' in a["detail"]


def test_revived_reply_can_be_approved_and_sent(svc):
    did = _ask(svc)
    svc.set_hold(1, "minor", "הורה התקשר", "owner")
    svc.resume_customer(1)
    r = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH).post(
        f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code == 200, r.text


def test_approved_before_hold_returns_for_reapproval(svc):
    did = _ask(svc)
    svc.inbox.approve_draft(did)
    if _row(svc, did)["status"] != "approved":   # נשלחה מיד (בתוך החלון) — אין מה לעצור
        return
    svc.set_hold(1, "insolvency", "צו", "owner")
    svc.resume_customer(1)
    assert _row(svc, did)["status"] == "pending_approval"


def test_revive_idempotent(svc):
    did = _ask(svc)
    svc.set_hold(1, "deceased", "x", "owner")
    svc.resume_customer(1)
    assert svc._revive_held_drafts(1) == 0   # מותנה במצב ⇒ ריצה חוזרת לא נוגעת
    assert _row(svc, did)["owner_summary"].count("נעצרה בזמן ההשהיה") == 1


def test_old_held_draft_not_revived(svc, clock):
    did = _ask(svc)
    svc.set_hold(1, "deceased", "x", "owner")
    clock.now += timedelta(days=181)
    svc.resume_customer(1)
    assert _row(svc, did)["status"] == "superseded"


def test_corrupt_created_at_not_revived(svc):
    did = _ask(svc)
    svc.set_hold(1, "deceased", "x", "owner")
    svc.db.x("UPDATE drafts SET created_at='yesterday' WHERE id=?", (did,))
    svc.resume_customer(1)
    assert _row(svc, did)["status"] == "superseded"


def test_plan_offer_not_revived(svc):
    did = _ask(svc)
    svc.db.x("UPDATE drafts SET plan_id=999 WHERE id=?", (did,))
    svc.set_hold(1, "deceased", "x", "owner")
    svc.resume_customer(1)
    assert _row(svc, did)["status"] == "superseded"


def test_opted_out_only_allowed_intents(svc):
    did = _ask(svc, "אני רוצה לדבר עם מישהו על החשבונית, למה הסכום כזה")
    svc.set_hold(1, "deceased", "x", "owner")
    svc.db.x("UPDATE drafts SET intent='dispute' WHERE id=?", (did,))
    svc.db.x("UPDATE customers SET opted_out=1 WHERE id=1")
    svc.resume_customer(1)
    assert _row(svc, did)["status"] == "superseded"


def test_purged_customer_not_revived(svc):
    did = _ask(svc)
    svc.set_hold(1, "deceased", "x", "owner")
    svc.db.x("UPDATE customers SET purged_at='2026-11-01T00:00:00+02:00' WHERE id=1")
    svc.resume_customer(1)
    assert _row(svc, did)["status"] == "superseded"


def test_other_superseded_untouched(svc):
    did = _ask(svc)
    svc.db.x("UPDATE drafts SET status='superseded', decided_by='system:opted_out' WHERE id=?", (did,))
    svc.set_hold(1, "deceased", "x", "owner")
    svc.resume_customer(1)
    assert _row(svc, did)["decided_by"] == "system:opted_out"
