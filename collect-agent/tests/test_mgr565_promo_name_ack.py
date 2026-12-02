"""מנהל 565 · הכרעת Grok על XXX (מבקר 361 — סט מוחזק שלישי 20/30): מפסיקים את מרדף הכללים.

1) שם העסק שנשלח ללקוח — ברירת מחדל מפרופיל העסק במערכת החשבוניות (`GreenInvoiceClient.business_profile`,
   GET /businesses/me — לאמת), רק כשהשם לא נערך ידנית.
2) שם שנערך ידנית עובר את המסווג הקיים (מוקפא). מסומן כפרסומי ⇒ לא חסימה שקטה: `PromoNameNeedsAck` עם הסבר,
   ואישור חד-פעמי מפורש (`business_name_promo_ack`) של בעל העסק — נרשם ב-`business_settings` + audit.
3) טיוטה שנבנית כשהשם מסומן ולא אושר ⇒ `block_reason=business_name_ack` (אסור לאשר, עם הסבר); האישור משחרר.
   ויתור/מחילה על חוב בשם — לא ניתן לאישור.
"""
from __future__ import annotations

import pytest

from app import compliance, settings_api
from app.service import BIZ_NAME_ACK, HARD_BLOCKS, OwnerOnly, PromoNameNeedsAck

FLAGGED = "מבצע 50%"


def _drafts(svc):
    return svc.db.q("SELECT id, block_reason, body FROM reminders WHERE status='pending_approval'")


def test_flagged_name_needs_explicit_ack_not_silent_block(svc):
    with pytest.raises(PromoNameNeedsAck) as e:
        svc.update_settings({"business_name": FLAGGED}, "owner", True)
    assert "פרסומת" in str(e.value) and "business_name_promo_ack" in str(e.value)
    assert svc.s.business_name == "סטודיו מאיר"          # כלום לא נשמר בלי האישור
    assert settings_api.promo_ack(svc.db) is None


def test_ack_saves_name_and_records_who_when(svc, clock):
    svc.update_settings({"business_name": FLAGGED, "business_name_promo_ack": True}, "owner", True)
    ack = settings_api.promo_ack(svc.db)
    assert ack == {"name": FLAGGED, "by": "owner", "at": ack["at"]} and ack["at"].startswith("2026-11-08")
    assert svc.db.one("SELECT 1 FROM audit WHERE action='business_name_promo_ack'") is not None
    # חד-פעמי: שמירה חוזרת של אותו שם בלי הדגל — עוברת
    svc.update_settings({"business_name": FLAGGED}, "owner", True)
    # שם מסומן **אחר** ⇒ אישור חדש
    with pytest.raises(PromoNameNeedsAck):
        svc.update_settings({"business_name": "הנחה מיוחדת"}, "owner", True)


def test_staff_cannot_ack(svc):
    with pytest.raises(OwnerOnly):
        svc.update_settings({"business_name_promo_ack": True}, "staff@x", False)


def test_waiver_in_name_is_not_ackable(svc):
    with pytest.raises(ValueError) as e:
        svc.update_settings({"business_name": "מחילה על חובות", "business_name_promo_ack": True}, "owner", True)
    assert not isinstance(e.value, PromoNameNeedsAck) and "waiver_claim" in str(e.value)


def test_hard_blocks_unchanged(svc):
    for n in ("בנק לאומי", "x.co שירותים"):
        with pytest.raises(ValueError) as e:
            svc.update_settings({"business_name": n, "business_name_promo_ack": True}, "owner", True)
        assert not isinstance(e.value, PromoNameNeedsAck)


def test_unflagged_name_needs_nothing(svc):
    svc.update_settings({"business_name": "נגריית אבי"}, "owner", True)
    assert svc.s.business_name == "נגריית אבי" and not svc.business_name_needs_ack()


def test_draft_with_unacked_flagged_name_is_held_then_released(svc):
    # שם מסומן שלא אושר (למשל מהסביבה/מהפרופיל) ⇒ הטיוטה נבנית, אבל ממתינה לאישור השם
    from dataclasses import replace
    svc.s = replace(svc.s, business_name=FLAGGED)
    assert svc.business_name_needs_ack()
    svc.sync()
    ids = svc.plan()
    assert ids, "צפויה טיוטה"
    rows = _drafts(svc)
    assert rows and all(r["block_reason"] == BIZ_NAME_ACK for r in rows)
    assert BIZ_NAME_ACK in HARD_BLOCKS
    with pytest.raises(ValueError, match="אשרו אותו פעם אחת"):
        svc.approve(rows[0]["id"], confirm_amount=True)
    # האישור החד-פעמי (בלי לשנות שם) משחרר את כל הטיוטות
    svc.update_settings({"business_name_promo_ack": True}, "owner", True)
    assert all(r["block_reason"] is None for r in _drafts(svc))
    svc.approve(rows[0]["id"], confirm_amount=True)


def test_name_defaults_from_source_profile_when_not_edited(svc, monkeypatch):
    monkeypatch.setattr(svc.gi, "business_profile", lambda: {"name": "  נגריית   הצפון  ", "tax_id": ""},
                        raising=False)
    svc.sync()
    assert svc.s.business_name == "נגריית הצפון"
    assert settings_api.name_source(svc.db) == "greeninvoice"
    assert svc.design_settings()["business_name_source"] == "greeninvoice"
    # עריכה ידנית גוברת — סנכרון הבא לא דורס
    svc.update_settings({"business_name": "נגריית אבי"}, "owner", True)
    svc.sync()
    assert svc.s.business_name == "נגריית אבי" and settings_api.name_source(svc.db) == "manual"


def test_profile_name_failing_hard_checks_is_ignored(svc, monkeypatch):
    monkeypatch.setattr(svc.gi, "business_profile", lambda: {"name": "בנק לאומי", "tax_id": ""}, raising=False)
    svc.sync()
    assert svc.s.business_name == "סטודיו מאיר"


def test_profile_promo_name_is_adopted_but_drafts_wait_for_ack(svc, monkeypatch):
    monkeypatch.setattr(svc.gi, "business_profile", lambda: {"name": FLAGGED, "tax_id": ""}, raising=False)
    svc.sync()
    assert svc.s.business_name == FLAGGED and svc.business_name_needs_ack()
    svc.plan()
    assert all(r["block_reason"] == BIZ_NAME_ACK for r in _drafts(svc))


def test_profile_failure_never_breaks_sync(svc, monkeypatch):
    def boom():
        raise RuntimeError("404")
    monkeypatch.setattr(svc.gi, "business_profile", boom, raising=False)
    svc.sync()
    assert svc.s.business_name == "סטודיו מאיר"


def test_gi_mock_businesses_me():
    from app.gi_mock import GreenInvoiceMock
    m = GreenInvoiceMock(business_name="עסק דמו בע\"מ", tax_id="515555555")
    assert m.business_name == "עסק דמו בע\"מ"


def test_classifier_frozen_public_api():
    assert compliance.promo_business_name(FLAGGED) and not compliance.promo_business_name("נגריית אבי")
    assert compliance.PROMO_ACKABLE == "marketing"


def test_design_view_exposes_ack_state(svc):
    v = svc.design_settings()["business_name_promo"]
    assert v["needs_ack"] is False and v["acked"] is None and "פרסומת" in v["explain"]


def test_ui_labels_for_new_block():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    ui = (root / "app" / "ui.html").read_text(encoding="utf-8")
    api = (root / "web" / "src" / "api.ts").read_text(encoding="utf-8")
    assert '"business_name_ack"' in ui.split("const HARD=")[1].split("\n")[0]
    assert "business_name_ack:" in ui and "business_name_ack:" in api
