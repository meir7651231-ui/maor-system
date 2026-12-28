"""מנהל 490 (מבקר 307🟡 L + 🟡 M).

L: פעולות לבעל העסק אמרו «בחשבונית ירוקה» קבוע — גם בעסק CSV/iCount/רווחית/EZcount. עכשיו `inbox.drafts` ממפה
   בקריאה לשם המקור של העסק (`source_wording`), וגם הודעת שער «email_bounced». חשבונית ירוקה ⇒ ביט-זהה.
M: ב-/app/ החי לא היה «שולם» (רק במוק). עכשיו כפתור «שולם» בחי ⇒ POST /invoices/{iid}/mark-paid (חימוש דו-שלבי).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.inbox import _GATE_HE, source_wording
from tests.test_morning import CSV

WEB = Path(__file__).resolve().parents[1] / "web" / "src"


def _biz(svc, system):
    object.__setattr__(svc.s, "source_system", system)
    svc.import_csv(CSV.encode())
    return svc.db.one("SELECT phone FROM customers ORDER BY id")["phone"]


def _actions(svc):
    return [a for d in svc.inbox.drafts(None) for a in d["owner_actions"]]


@pytest.mark.parametrize(("system", "want"), [("csv", "במערכת החשבוניות שלכם"), ("icount", "ב-iCount"),
                                              ("rivhit", "ברווחית"), ("ezcount", "ב-EZcount")])
def test_paid_claim_action_names_business_source(svc, system, want):
    ph = _biz(svc, system)
    svc.inbound("sms", ph, "שילמתי אתמול בהעברה בנקאית")
    acts = _actions(svc)
    assert any(want in a for a in acts)
    assert not any("חשבונית ירוקה" in a for a in acts)


def test_greeninvoice_unchanged(svc):
    ph = _biz(svc, "greeninvoice")
    svc.inbound("sms", ph, "שילמתי אתמול בהעברה בנקאית")
    assert any("ולסמן בחשבונית ירוקה" in a for a in _actions(svc))


def test_source_wording_pure():
    assert source_wording("לשלוח העתק חשבונית מחשבונית ירוקה", "rivhit") == "לשלוח העתק חשבונית מרווחית"
    assert source_wording("לתקן בחשבונית ירוקה", "csv") == "לתקן במערכת החשבוניות שלכם"
    assert source_wording("לתקן בחשבונית ירוקה", "greeninvoice") == "לתקן בחשבונית ירוקה"
    assert source_wording("לתקן בחשבונית ירוקה", None) == "לתקן בחשבונית ירוקה"
    assert source_wording("", "csv") == ""
    assert "חשבונית ירוקה" not in source_wording(_GATE_HE["email_bounced"], "icount")


def test_stored_actions_untouched_mapping_on_read(svc):
    """המיפוי בקריאה: עסק שעבר מחשבונית ירוקה ל-CSV רואה את שם המקור הנוכחי גם בכרטיס ישן."""
    ph = _biz(svc, "greeninvoice")
    svc.inbound("sms", ph, "שילמתי אתמול בהעברה בנקאית")
    object.__setattr__(svc.s, "source_system", "csv")
    assert not any("חשבונית ירוקה" in a for a in _actions(svc))
    raw = svc.db.one("SELECT owner_actions FROM drafts ORDER BY id DESC")["owner_actions"]
    assert "חשבונית ירוקה" in raw


def test_live_mark_paid_wired_source():
    api = (WEB / "api.ts").read_text(encoding="utf-8")
    store = (WEB / "store.tsx").read_text(encoding="utf-8")
    inv = (WEB / "pages" / "Invoices.tsx").read_text(encoding="utf-8")
    # גבי עיצוב 26.12 (905 ג): הממשק שולח confirm_full (false = בקשת בדיקה; true אחרי אישור סגירה מלאה)
    assert "/mark-paid`" in api and "markPaid: (iid: number, confirmFull = false)" in api
    assert "confirm_full: confirmFull" in api
    assert "api.markPaid(Number(id), confirmFull)" in store and "failPrefix('לא סומן כשולם'" in store
    assert 'data-testid="mark-paid"' in inv and "armOrPay(i.id)" in inv
    assert "{!live && <Button" not in inv.split("data-testid=\"mark-paid\"")[0].rsplit("\n", 3)[-1]


def test_mark_paid_second_click_refused(svc):
    """לחיצה שנייה / מכשיר אחר ⇒ ValueError (ב-API: guard ⇒ 400 «כבר לא פתוחה») ⇒ הממשק מציג כשל, לא «סומן»."""
    _biz(svc, "csv")
    iid = svc.db.one("SELECT id FROM invoices WHERE status='open'")["id"]
    svc.mark_paid_outside(iid)
    with pytest.raises(ValueError):
        svc.mark_paid_outside(iid)
