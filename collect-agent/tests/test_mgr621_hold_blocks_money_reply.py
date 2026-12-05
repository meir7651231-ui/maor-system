"""מנהל 621 (מבקר 403 · SSSSS 🟠): מנהל 359 עצר תשובות שנוסחו *לפני* סימון ר-6 (קטין/פטירה/חדלות פירעון), אבל תשובת
גבייה שנוסחה *אחרי* הסימון («איך אפשר לשלם?» מקטין/ה) נוצרה pending_approval עם קישור תשלום ו«אישור» שלח מיד —
ההגנה תלתה בתזמון. עכשיו: תחת סימון ר-6 תשובת גבייה לא מנוסחת (כרטיס needs_owner + הסבר), ו-`approve_draft` חוסם
גם נוסח שבעל העסק כותב בעצמו עם קישור/סכום. תשובה בלי גבייה — מותרת. אחרי «חידוש» — הכול כרגיל."""
import pytest

PHONE = "050-1234567"


def _ask(svc, text="איך אפשר לשלם?"):
    svc.sync()
    return svc.inbound("sms", PHONE, text)


def _draft(svc, did):
    return svc.db.one("SELECT * FROM drafts WHERE id=?", (did,))


@pytest.mark.parametrize("reason,he", [("minor", "קטין/ה"), ("deceased", "נפטר/ה"),
                                       ("insolvency", "חדלות פירעון")])
def test_after_mark_card_not_payment_draft(svc, reason, he):
    svc.sync()
    svc.set_hold(1, reason, "", "owner")
    r = _ask(svc)
    dr = _draft(svc, r["draft_id"])
    assert dr["status"] == "needs_owner" and dr["body"] == ""
    assert "owner_hold_money" in r["tags"] and he in dr["owner_summary"]
    assert any("לא שולחים קישור תשלום" in a for a in r["owner_actions"])
    assert not r["auto_sent"]


def test_owner_written_payment_link_blocked(svc):
    svc.sync()
    svc.set_hold(1, "minor", "", "owner")
    did = _ask(svc)["draft_id"]
    link = svc.s.payment_link or svc.s.public_base_url + "/p/abc"
    for body in (f"אפשר לשלם כאן {link}", "היתרה היא 1,200 ₪"):
        with pytest.raises(ValueError, match="מסומן"):
            svc.inbox.approve_draft(did, body=body)
    assert _draft(svc, did)["status"] == "needs_owner"


def test_owner_written_non_money_reply_allowed(svc):
    svc.sync()
    svc.set_hold(1, "deceased", "", "owner")
    did = _ask(svc)["draft_id"]
    # מנהל 625 (WWWWW): נוסח ערוך ללקוח מסומן ⇒ confirm_hold מפורש (ההגנה לא תלויה בזיהוי סכום)
    out = svc.inbox.approve_draft(did, body="משתתפים בצערכם. נחזור אליכם בהמשך.", confirm_hold=True)
    assert out["status"] in ("approved", "sent_dry_run", "sent")


def test_before_mark_keeps_359_message(svc):
    did = _ask(svc)["draft_id"]
    svc.set_hold(1, "minor", "", "owner")
    with pytest.raises(ValueError, match="אחרי שהטיוטה נוסחה"):
        svc.inbox.approve_draft(did)


def test_after_resume_normal_payment_draft(svc):
    svc.sync()
    svc.set_hold(1, "insolvency", "", "owner")
    svc.resume_customer(1)
    r = _ask(svc)
    dr = _draft(svc, r["draft_id"])
    assert "owner_hold_money" not in r["tags"]
    assert dr["body"] and dr["status"] in ("pending_approval", "approved", "sent_dry_run", "sent")


def test_soft_pause_unaffected(svc):
    """השהיה רכה (הבטחה) אינה סימון ר-6 — «איך משלמים?» מנוסחת כרגיל."""
    svc.sync()
    svc.db.x("UPDATE customers SET paused_reason='promise:until=2099-01-01' WHERE id=1")
    r = _ask(svc)
    assert "owner_hold_money" not in r["tags"] and _draft(svc, r["draft_id"])["body"]


def test_opt_out_reply_under_hold_allowed(svc):
    """אישור הסרה לא נחסם גם תחת סימון — זכות ההסרה (30א) קודמת."""
    svc.sync()
    svc.set_hold(1, "minor", "", "owner")
    r = _ask(svc, "הסר")
    if r["draft_id"] is None:
        return
    dr = _draft(svc, r["draft_id"])
    assert "owner_hold_money" not in r["tags"]
    if dr["status"] == "pending_approval":
        svc.inbox.approve_draft(r["draft_id"])
