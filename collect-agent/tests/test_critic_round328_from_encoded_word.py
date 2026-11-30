"""מבקר סבב 328 (גבי חיבורים): תקיפת 516 (From = שם העסק).

נבדק [מאומת, בקשת ה-SMTP ב-dry-run]:
  ✓ `סטודיו "מאיר" & בנים 🎉` ⇒ From `"סטודיו \\"מאיר\\" & בנים 🎉" <no-reply@…>` (מרכאות מוגנות); CRLF בשם
    («Evil\\r\\nBcc: victim@…») ⇒ נשמר כרווח, אין כותרת Bcc; פסיקים/«<x@y>», 120 תווים, U+202E ⇒ נדחים בהגדרות.
  ✓ 515 בדפדפן 390px: /u/ ⇒ «הוסרתם» ⇒ חזרה אחורה ⇒ «הוסרתם» (לא הטופס), `opt_out` אחד ביומן.
  ℹ️ (בקרה בלבד, לא xfail) שם עסק שהוא encoded-word (`=?utf-8?b?ZXZpbA==?=`) נשמר כמו שהוא ויוצא גולמי ב-From ⇒ תוכנת
    הדואר של הלקוחה מציגה «evil» — שונה ממה שבעל העסק רואה בהגדרות. שינוי השם = בעל העסק בלבד ⇒ סיכון נמוך.
  ℹ️ תזכורת שתוכננה לפני שינוי שם העסק יוצאת עם From החדש אבל נושא/גוף בשם הישן (הנוסח שאושר) — עקבי עם «מה שאושר יוצא».
"""
from __future__ import annotations

from app.channels import sent_mark, sent_since


def _send_with_name(svc, name):
    svc.update_design_settings({"business_name": name}, "owner", True)
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders WHERE status='pending_approval'"):
        svc.approve(r["id"])
    m = sent_mark(svc.sender.sent)
    svc.dispatch()
    return next(s["request"]["headers"] for s in sent_since(svc.sender.sent, m) if s["channel"] == "email")


def test_crlf_in_business_name_does_not_inject_headers(svc):
    h = _send_with_name(svc, "Evil\r\nBcc: victim@example.com")
    assert "Bcc" not in h and "\n" not in h["From"] and h["From"].endswith("<no-reply@example.com>")


def test_quotes_and_emoji_quoted_in_from(svc):
    h = _send_with_name(svc, 'סטודיו "מאיר" & בנים 🎉')
    assert h["From"].startswith('"סטודיו \\"מאיר\\"') and "🎉" in h["From"]
