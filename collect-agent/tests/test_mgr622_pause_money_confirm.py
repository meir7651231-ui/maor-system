"""מנהל 622 (מבקר 404 · TTTTT 🟠 + UUUUU 🟡).
TTTTT: לקוח בהשהיה קשה שמנוע השיחה קבע — מצוקה / עו״ד / מחלוקת — כתב «איך אפשר לשלם?» ⇒ טיוטה עם קישור תשלום
נוצרה בלי סימון ו«אישור» שלח מיד. עכשיו: תג `hard_pause_money` + ⚠ בסיכום + escalate, `pause_check` בתור הטיוטות,
ו-`approve_draft` דורש `confirm_pause` — בלי קשר למתי הטיוטה נוסחה. לא חוסמים לגמרי (אדם במצוקה עשוי לרצות לשלם).
UUUUU: 621 זיהה סכום בנוסח רק לפי «₪» ⇒ «1,200 ש״ח» / «שקלים» / «NIS» עקפו את חסימת ר-6."""
import pytest

PHONE = "050-1234567"


def _pause(svc, reason, disputed=0):
    svc.db.x("UPDATE customers SET paused_reason=?, disputed=? WHERE id=1", (reason, disputed))


def _ask(svc, text="איך אפשר לשלם?"):
    return svc.inbound("sms", PHONE, text)


def _listed(svc, did):
    return next(d for d in svc.inbox.drafts() if d["id"] == did)


@pytest.mark.parametrize("reason,disputed,he", [("distress", 0, "מצוקה"), ("legal", 0, "עו״ד"),
                                                ("dispute", 1, "מחלוקת")])
def test_flagged_and_requires_confirm(svc, reason, disputed, he):
    svc.sync()
    _pause(svc, reason, disputed)
    r = _ask(svc)
    dr = svc.db.one("SELECT * FROM drafts WHERE id=?", (r["draft_id"],))
    assert dr["status"] == "pending_approval" and dr["body"]   # לא נחסם — רק מסומן
    assert "hard_pause_money" in r["tags"] and "⚠" in dr["owner_summary"] and he in dr["owner_summary"]
    assert dr["escalate"] in ("normal", "urgent") and not r["auto_sent"]
    assert he in _listed(svc, r["draft_id"])["pause_check"]
    with pytest.raises(ValueError, match="confirm_pause"):
        svc.inbox.approve_draft(r["draft_id"])
    assert svc.inbox.approve_draft(r["draft_id"], confirm_pause=True)["status"] == "sent_dry_run"


def test_disputed_flag_alone_counts(svc):
    svc.sync()
    _pause(svc, None, 1)
    r = _ask(svc)
    assert _listed(svc, r["draft_id"])["pause_check"] == "מחלוקת"


def test_drafted_before_pause_still_requires_confirm(svc):
    """הלקח של 621: ההגנה לא תלויה בתזמון."""
    svc.sync()
    did = _ask(svc)["draft_id"]
    _pause(svc, "legal")
    with pytest.raises(ValueError, match="confirm_pause"):
        svc.inbox.approve_draft(did)


def test_owner_rewrites_without_money_no_confirm(svc):
    svc.sync()
    _pause(svc, "distress")
    did = _ask(svc)["draft_id"]
    out = svc.inbox.approve_draft(did, body="שמענו, אנחנו כאן. נחזור אליכם בהמשך בלי לחץ.")
    assert out["status"] in ("approved", "sent_dry_run", "sent")


@pytest.mark.parametrize("body", ["היתרה 1,200 ש״ח", "1200 NIS בהעברה"])
def test_owner_rewrites_with_amount_needs_confirm(svc, body):
    svc.sync()
    _pause(svc, "distress")
    did = _ask(svc)["draft_id"]
    with pytest.raises(ValueError, match="confirm_pause"):
        svc.inbox.approve_draft(did, body=body)


def test_no_pause_no_check(svc):
    svc.sync()
    r = _ask(svc)
    assert _listed(svc, r["draft_id"])["pause_check"] is None
    assert "hard_pause_money" not in r["tags"]


def test_owner_hold_not_double_flagged(svc):
    """תחת ר-6 נשאר המסלול של 621 (כרטיס, חסימה מלאה) — לא confirm_pause."""
    svc.sync()
    svc.set_hold(1, "minor", "", "owner")
    r = _ask(svc)
    assert "owner_hold_money" in r["tags"] and "hard_pause_money" not in r["tags"]
    assert _listed(svc, r["draft_id"])["pause_check"] is None


@pytest.mark.parametrize("body", ["היתרה 1,200 ש״ח", 'היתרה 1,200 ש"ח', "1,200 שקלים", "1200 NIS", "NIS 1200"])
def test_r6_blocks_amount_without_shekel_sign(svc, body):
    svc.sync()
    svc.set_hold(1, "insolvency", "", "owner")
    did = _ask(svc)["draft_id"]
    with pytest.raises(ValueError, match="מסומן"):
        svc.inbox.approve_draft(did, body=body)


@pytest.mark.parametrize("text,want", [("שחר 12 שחקנים", False), ("חשבונית 1234", False), ("12 שחר", False),
                                       ("₪", True), ("1,200.50 ש׳ח", True), ("300 ils", True)])
def test_has_amount(text, want):
    from app.inbox import _has_amount
    assert _has_amount(text) is want


def test_api_passes_confirm_pause(svc):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    svc.sync()
    _pause(svc, "dispute", 1)
    did = _ask(svc)["draft_id"]
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    assert c.post(f"/conversation/drafts/{did}/approve", json={}).status_code == 409
    assert c.post(f"/conversation/drafts/{did}/approve", json={"confirm_pause": True}).status_code == 200
