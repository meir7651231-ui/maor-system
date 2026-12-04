"""מנהל 620 (STATUS 619 «הבא» 2 — המשך סריקת מעברי-הסדר: `_withdraw_stale_claimed`): הצעת פריסה שבעל העסק אישר
חיכתה בתור, ובינתיים הלקוח כתב שאלה ⇒ השיחה `awaiting_owner`. אחרי 4+ ימים ההצעה בוטלה כישנה (ההסדר `rejected`,
**לא נשלחה מעולם**) — אבל `_clear_plan_offer` ניקה רק `awaiting_plan_reply`/`plan_pending_owner`, ו-offered_plan
נשאר בשיחה. שוחזר לפני התיקון:
 (א) «אין לי כסף לשלם» ⇒ «💬 כותב/ת **שוב** על קושי (ההסדר שהוצע: 3×400, החל מ-15.11 — עבר)… לא נשלחה הצעה
     חדשה» — הלקוח שמעולם לא קיבל הצעה לא מקבל אחת;
 (ב) «אפשר להזיז את התשלום הראשון ל-20?» ⇒ «🔁 מבקש/ת שינוי בהסדר שהוצע» — על הסדר שנדחה.
עכשיו: ב-`awaiting_owner` ההצעה יורדת (offered_plan=NULL, המצב נשמר — הכרטיס פתוח אצל בעל העסק) + יומן
`plan_offer_cleared`. הצעה אחרת בשיחה (לא הלוח של ההסדר) לא נוגעת."""
from __future__ import annotations

import json
from datetime import timedelta

from tests.test_mgr462_plan_cancel_vs_approve import _plan, _queued

PHONE = "050-1234567"


def _conv(svc, cid):
    return svc.db.one("SELECT state, offered_plan FROM conversations WHERE customer_id=?", (cid,))


def _withdrawn_while_owner(svc, clock):
    d = _queued(svc, clock)
    svc.inbound("sms", PHONE, "אז מתי זה יתחיל?")   # ⇒ awaiting_owner, ההצעה עדיין בשיחה
    assert _conv(svc, d["customer_id"])["state"] == "awaiting_owner"
    assert _conv(svc, d["customer_id"])["offered_plan"]
    clock.now += timedelta(days=20)
    svc.dispatch()
    assert _plan(svc, d["plan_id"]) == "rejected"
    return d


def test_offer_cleared_state_kept(svc, fake_gi, clock):
    d = _withdrawn_while_owner(svc, clock)
    st = _conv(svc, d["customer_id"])
    assert st["state"] == "awaiting_owner" and st["offered_plan"] is None
    rows = [json.loads(r["detail"]) for r in svc.db.q("SELECT detail FROM audit WHERE action='plan_offer_cleared'")]
    assert any(r.get("plan") == d["plan_id"] and r.get("was") == "awaiting_owner" for r in rows)


def test_cant_pay_after_withdraw_gets_fresh_offer(svc, fake_gi, clock):
    d = _withdrawn_while_owner(svc, clock)
    r = svc.inbound("sms", PHONE, "אין לי כסף לשלם עכשיו")
    assert "plan_hardship" not in r["tags"]
    assert "כותב/ת שוב על קושי" not in r["owner_summary"]
    assert "15.11" not in r["owner_summary"]           # מועד ההצעה שבוטלה (עבר)
    assert r["plan_id"] and r["plan_id"] != d["plan_id"]


def test_change_request_not_against_rejected_plan(svc, fake_gi, clock):
    _withdrawn_while_owner(svc, clock)
    r = svc.inbound("sms", PHONE, "אפשר להזיז את התשלום הראשון ל-20?")
    assert "plan_change" not in r["tags"]
    assert "בהסדר שהוצע" not in r["owner_summary"]


def test_other_offer_in_awaiting_owner_untouched(svc, fake_gi, clock):
    """ההצעה בשיחה אינה הלוח של ההסדר שבוטל ⇒ לא נוגעים (כמו ב-awaiting_plan_reply)."""
    d = _queued(svc, clock)
    other = json.dumps([{"n": 1, "due": "2027-06-01", "amount_agorot": 120000}])
    svc.db.x("UPDATE conversations SET state='awaiting_owner', offered_plan=? WHERE customer_id=?",
             (other, d["customer_id"]))
    clock.now += timedelta(days=20)
    svc.dispatch()
    assert _plan(svc, d["plan_id"]) == "rejected"
    st = _conv(svc, d["customer_id"])
    assert st["state"] == "awaiting_owner" and "2027-06-01" in st["offered_plan"]


def test_awaiting_plan_reply_path_unchanged(svc, fake_gi, clock):
    """בלי הודעה באמצע — המסלול הקיים (446): idle + offered_plan=NULL."""
    d = _queued(svc, clock)
    clock.now += timedelta(days=20)
    svc.dispatch()
    st = _conv(svc, d["customer_id"])
    assert st["state"] == "idle" and st["offered_plan"] is None


def test_completed_plan_clears_offer_in_awaiting_owner(svc, fake_gi, clock):
    """אותו helper משמש את סגירת ההסדר (completed/missed) — הסדר שנסגר כשהשיחה אצל בעל העסק לא נשאר «בתוקף»."""
    d = _queued(svc, clock)
    prow = svc.db.one("SELECT * FROM plans WHERE id=?", (d["plan_id"],))
    svc.db.x("UPDATE conversations SET state='awaiting_owner' WHERE customer_id=?", (d["customer_id"],))
    svc._clear_plan_offer(prow)
    st = _conv(svc, d["customer_id"])
    assert st["state"] == "awaiting_owner" and st["offered_plan"] is None


def test_plan_status_sites_ratchet():
    """הגנת-מקור (מבקר 400 — נתיב מעבר מרכזי): מספר אתרי `UPDATE plans SET status` ב-app/ קפוא. אתר חדש = להחליט
    במודע מה קורה לשיחה (offered_plan), לטיוטות ההסדר ולכרטיסים — ולעדכן את המספר כאן."""
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parents[1] / "app"
    pat = re.compile(r"UPDATE\s+plans\s+SET\s+status")
    n = sum(len(pat.findall(p.read_text(encoding="utf-8"))) for p in root.rglob("*.py"))
    assert n == 19, f"{n} אתרי מעבר-הסדר (היה 19) — לבדוק ניקוי שיחה/טיוטות/כרטיסים ולעדכן"
