"""מבקר סבב 327 (גבי חיבורים): מיילים ללקוח — שם השולח.

נבדק [מאומת, dry-run, בקשת ה-SMTP המלאה]:
  ✓ מנהל 514: פריסה שהלקוח החליף ⇒ `superseded` + `plan_replaced_by_customer` (ℹ️ 324 נסגר).
  ✓ נושא: «תזכורת ידידותית: חשבונית 1001 מ-סטודיו מאיר»; Reply-To = מייל בעל העסק;
    List-Unsubscribe + List-Unsubscribe-Post (RFC 8058 One-Click); multipart/alternative (טקסט + HTML);
    `dir="rtl"`; קישור הסרה בגוף ובכותרת.
  ✓ escaping: שם לקוח `דנה "הקטנה" <script>alert(1)</script> & Co 🎉 ABC-123` ⇒ ב-HTML `&quot;`/`&lt;`/`&amp;`,
    האימוג'י שלם; בטקסט כמו שהוא (נכון לטקסט).
  🟡 DD · app/channels.py → build_adapters (`SmtpEmail(smtp_host, 587, "", "", email_from)`) + app/config.py:
    `from_name` לא מועבר לעולם ואין הגדרה לו — כותרת From היא `no-reply@example.com` בלבד.
    בתיבת הדואר של הלקוחה השולח מוצג כ«no-reply» ולא כ«סטודיו מאיר» (העסק מזוהה רק בנושא ובחתימה)
    — פחות אמון, יותר סינון ספאם, וזיהוי חלש של המפרסם.
    ה-adapters (SmtpEmail/ResendEmail) כבר תומכים ב-`from_name` עם הגנת CRLF. צפוי: שם העסק (או הגדרה) כשם התצוגה.
"""
from __future__ import annotations

import pytest

from app.channels import sent_mark, sent_since


def _first_email_request(svc):
    svc.sync()
    svc.plan()
    m = sent_mark(svc.sender.sent)
    for r in svc.db.q("SELECT id FROM reminders"):
        svc.approve(r["id"])
    svc.dispatch()
    return next(s["request"] for s in sent_since(svc.sender.sent, m) if s["channel"] == "email")


def test_email_headers_control(svc):
    h = _first_email_request(svc)["headers"]
    assert h["Reply-To"] == "owner@studio.example" and h["List-Unsubscribe"].startswith("<https://")
    assert h["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click" and "סטודיו מאיר" in h["Subject"]


@pytest.mark.xfail(strict=True, reason="סבב 327 DD: From בלי שם תצוגה — «no-reply@…» במקום שם העסק")
def test_email_from_has_business_display_name(svc):
    frm = _first_email_request(svc)["headers"]["From"]
    assert "<" in frm and frm.split("<")[0].strip()
