"""מנהל 625 (מבקר 406 · WWWWW 🟡): מסנן-הסכום תחת ר-6 דלף שלוש פעמים ברצף (621 ⇒ UUUUU ⇒ 622 ⇒ WWWWW) —
«היתרה היא 1200», «אלף ומאתיים שקל», «1.2K», «1,200.00» נשלחו לקטין/ה. תיקון מבני: ללקוח מסומן ר-6 **כל** נוסח
שבעל העסק כתב/ערך דורש `confirm_hold` מפורש («בדקתי שאין בו גבייה»); בנוסף ספרות שמתאימות לחשבונית פתוחה / ליתרה
הכוללת = סכום ⇒ חסימה מלאה גם עם confirm_hold. נוסח המנוע שלא נערך / הסרה / «מספר שגוי» — ללא שינוי."""
from pathlib import Path

import pytest

from app.inbox import _numbers_agorot

PHONE = "050-1234567"
ROOT = Path(__file__).resolve().parents[1]


def _held(svc, reason="minor", text="איך אפשר לשלם?"):
    svc.sync()
    svc.set_hold(1, reason, "", "owner")
    return svc.inbound("sms", PHONE, text)["draft_id"]


def _open_amount(svc):
    r = svc.db.one("SELECT amount_agorot FROM invoices WHERE customer_id=1 AND status='open' ORDER BY id")
    return int(r["amount_agorot"])


@pytest.mark.parametrize("body", ["היתרה אלף ומאתיים שקל", "נשמח שתסדירו את החוב", "משתתפים בצערכם"])
def test_edited_reply_needs_confirm_hold(svc, body):
    did = _held(svc)
    with pytest.raises(ValueError, match="confirm_hold"):
        svc.inbox.approve_draft(did, body=body)
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "needs_owner"


def test_confirm_hold_sends_non_money(svc):
    did = _held(svc, "deceased")
    out = svc.inbox.approve_draft(did, body="משתתפים בצערכם. נחזור אליכם בהמשך.", confirm_hold=True)
    assert out["status"] in ("approved", "sent_dry_run", "sent")


def test_balance_digits_blocked_even_with_confirm(svc):
    did = _held(svc)
    a = _open_amount(svc) // 100
    for body in (f"היתרה היא {a}, נשמח שתסדירו", f"היתרה {a:,}.00"):
        with pytest.raises(ValueError, match="מסומן"):
            svc.inbox.approve_draft(did, body=body, confirm_hold=True)


def test_currency_still_hard_blocked_with_confirm(svc):
    did = _held(svc)
    with pytest.raises(ValueError, match="לא נשלחת אליו תשובת גבייה"):
        svc.inbox.approve_draft(did, body="סה\"כ לתשלום 77 ש״ח", confirm_hold=True)


def test_no_hold_no_confirm_needed(svc):
    svc.sync()
    did = svc.inbound("sms", PHONE, "אפשר עותק של החשבונית?")["draft_id"]
    out = svc.inbox.approve_draft(did, body="שלחנו לכם עותק במייל.")
    assert out["status"] in ("approved", "sent_dry_run", "sent")


def test_after_release_no_confirm_needed(svc):
    _held(svc)
    svc.resume_customer(1, "owner")
    did = svc.inbound("sms", PHONE, "אפשר עותק של החשבונית?")["draft_id"]
    out = svc.inbox.approve_draft(did, body="שלום, נחזור אליכם.")
    assert out["status"] in ("approved", "sent_dry_run", "sent")


def test_drafts_queue_exposes_hold_check(svc):
    did = _held(svc, "insolvency")
    card = next(d for d in svc.inbox.drafts() if d["id"] == did)
    assert card["hold_check"] == "הליך חדלות פירעון"
    svc.sync()
    other = [d for d in svc.inbox.drafts() if d["customer_id"] != 1]
    assert all(d["hold_check"] is None for d in other)


def test_api_passes_confirm_hold():
    src = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert "confirm_hold: bool = False" in src and "confirm_hold=bool(e and e.confirm_hold)" in src


@pytest.mark.parametrize("text,want", [("היתרה היא 1200, נשמח", 120000), ("1,200.00", 120000),
                                       ("נשארו 1.2K לתשלום", 120000), ("1.2 אלף", 120000),
                                       ("350.5", 35050)])
def test_numbers_agorot(text, want):
    assert want in _numbers_agorot(text)


def test_ui_surfaces_confirm_hold():
    tsx = (ROOT / "web" / "src" / "pages" / "Inbox.tsx").read_text(encoding="utf-8")
    api = (ROOT / "web" / "src" / "api.ts").read_text(encoding="utf-8")
    ui = (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    assert 'data-testid="draft-confirm-hold"' in tsx and "hold_check" in api and "confirm_hold: true" in api
    assert "data-hold" in ui and "confirm_hold:true" in ui
