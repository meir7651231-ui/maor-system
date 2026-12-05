"""מנהל 636 · מבקר 412 🟡 KKKKKK — הערות פנימיות של בעל העסק (סימון ר-6 / עצירת מחיקה) בייצוא העיון (סעיף 13).

היה: `hold_note` («אחות המנוחה ביקשה שלא נפנה, הבן מסוכסך») ו-`customers.legal_hold` (סיבת עצירת המחיקה) נמסרו כמו
שהם בקובץ שמגיע למבקש/ת. עכשיו: השורה נשארת בלי התוכן, נכנסת ל-`review_before_handover` עם `owner_note: true`,
וסיבת העצירה מוחלפת בהודעה קבועה. הודעות רגילות של הלקוח/ה — ביט-זהה.
"""
import json
from pathlib import Path

from app.service import CollectService

WEB = Path(__file__).resolve().parents[1] / "web" / "src"


def _handed(ex):
    return json.dumps({k: v for k, v in ex.items() if k != "review_before_handover"}, ensure_ascii=False)


def test_hold_note_hidden_and_flagged(svc, fake_gi):
    svc.sync()
    svc.inbound("sms", "050-1234567", "איך משלמים?")
    svc.set_hold(1, "deceased", "אחות המנוחה ביקשה שלא נפנה, הבן מסוכסך עם המשפחה")
    ex = svc.customer_data_export(1, "owner")
    assert "מסוכסך" not in _handed(ex) and "אחות" not in json.dumps(ex, ensure_ascii=False)
    notes = [m for m in ex["messages"] if m["direction"] == "note"]
    assert len(notes) == 1 and notes[0]["body"] == CollectService._EXPORT_OWNER_NOTE
    rv = [r for r in ex["review_before_handover"] if r.get("owner_note")]
    assert len(rv) == 1 and rv[0]["message_id"] == notes[0]["id"] and rv[0]["hidden"] is True
    # הודעת הלקוח עצמה נמסרת כרגיל ולא נכנסת לבדיקה
    assert any(m["direction"] == "in" and m["body"] == "איך משלמים?" for m in ex["messages"])
    assert all(r.get("owner_note") for r in ex["review_before_handover"])


def test_legal_hold_reason_not_handed(svc, fake_gi):
    svc.sync()
    svc.set_legal_hold(1, "בקשת עו״ד של הגרוש בתיק 1234/26")
    ex = svc.customer_data_export(1, "owner")
    assert "הגרוש" not in json.dumps(ex, ensure_ascii=False)
    assert ex["customer"]["legal_hold"] == CollectService._EXPORT_OWNER_NOTE   # העובדה נמסרת
    assert len([r for r in ex["review_before_handover"] if r.get("owner_note")]) == 1
    # ה-DB לא משתנה
    assert svc.db.one("SELECT legal_hold FROM customers WHERE id=1")["legal_hold"].startswith("בקשת עו״ד")


def test_no_notes_bit_identical(svc, fake_gi):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי אתמול")
    ex = svc.customer_data_export(1, "owner")
    assert ex["review_before_handover"] == [] and ex["customer"]["legal_hold"] is None
    assert [m["body"] for m in ex["messages"] if m["direction"] == "in"] == ["שילמתי אתמול"]


def test_web_shows_owner_note_review():
    lib = (WEB / "lib" / "dataExport.ts").read_text(encoding="utf-8")
    page = (WEB / "pages" / "Invoices.tsx").read_text(encoding="utf-8")
    assert "owner_note" in lib and "ownerNote" in page
