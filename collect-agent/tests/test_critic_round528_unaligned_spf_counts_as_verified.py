"""מבקר סבב 528 (🟠, גבייה סוכן): SPF/DKIM שעברו על **דומיין של מישהו אחר** נחשבים «מאומת» למייל מהלקוחה.

[מאומת] `email_auth_verdict` (טהור) מחזיר verified=True כשאין DMARC ו-SPF או DKIM עברו — בלי לבדוק **על איזה
דומיין** הם עברו. מתחזה ששולח מהשרת שלו (`smtp.mailfrom=attacker.example`, SPF של attacker עובר) עם
`From: c1@example.com` (דומיין בלי מדיניות DMARC — רוב העסקים הקטנים בישראל) ⇒ `email_verified: true`:
  · הטיוטה/הכרטיס בלי «⚠️ המייל לא עבר אימות שולח» (169/317) — «שילמתי» מזויף נראה אמין לבעל העסק;
  · סימוני ה-bounce של הכתובת נמחקים (188: «מייל מאומת מהכתובת = היא חיה») — על סמך מייל שלא הגיע ממנה.
ב-Authentication-Results הדומיין שעליו עבר האימות מופיע ליד התוצאה (`smtp.mailfrom=` ל-SPF, `header.d=` ל-DKIM);
DMARC הוא בדיוק בדיקת ההתאמה (alignment) ביניהם לבין דומיין ה-From — כשהוא חסר, הבדיקה לא נעשתה בכלל.
מצופה: בלי DMARC — SPF/DKIM נחשבים רק כשהדומיין שלהם תואם (או תת-דומיין, relaxed) לדומיין של השולח; דומיין שונה
מפורש ⇒ לא מאומת. תוצאה בלי דומיין («spf=pass;») — כמו היום (3.6.7, לא נוגעים).
✓ נבדק בלי ממצא: dmarc=fail גובר על spf/dkim=pass; כותרת חסרה ⇒ לא מאומת; bounce מזויף לא מוחק (190).
תוקן במנהל 792 (`_auth_pass_counts` + דומיין השולח מ-`_email_webhook`) — ה-xfail הוסרו.
רכיב: app/service.py → email_auth_verdict (+ הקריאה ב-_email_webhook, שלא מעבירה את דומיין השולח).
"""
from __future__ import annotations

import pytest

SPOOF = "mx.example; spf=pass smtp.mailfrom=attacker.example; dkim=none"
SPOOF_DKIM = "mx.example; spf=softfail smtp.mailfrom=attacker.example; dkim=pass header.d=attacker.example"
ALIGNED = "mx.example; spf=pass smtp.mailfrom=bounce.example.com; dkim=none"


def test_aligned_subdomain_still_verified(svc):
    """שומר: SPF על תת-דומיין של השולח (relaxed) ⇒ מאומת, בלי סימון."""
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=ALIGNED)
    assert out["email_verified"] is True


@pytest.mark.parametrize("hdr", [SPOOF, SPOOF_DKIM])
def test_unaligned_pass_not_verified(svc, hdr):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=hdr)
    assert out["email_verified"] is False


def test_unaligned_paid_claim_draft_is_flagged(svc):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=SPOOF)
    summary = svc.db.one("SELECT owner_summary FROM drafts WHERE id=?", (out["draft_id"],))["owner_summary"] or ""
    assert "לא עבר אימות" in summary


# ═══ מנהל 792 — נעילות על ההתאמה (טהור) ═══
from app.service import email_auth_verdict  # noqa: E402


@pytest.mark.parametrize("hdr,frm,ok", [
    ("mx; spf=pass smtp.mailfrom=example.com", "example.com", True),
    ("mx; spf=pass smtp.mailfrom=user@example.com", "example.com", True),              # mailfrom ככתובת
    ("mx; spf=pass smtp.mailfrom=bounce.example.com", "example.com", True),            # תת-דומיין של השולח
    ("mx; spf=pass smtp.mailfrom=example.com", "mail.example.com", True),              # דומיין-אב של השולח
    ("mx; spf=pass smtp.mailfrom=co.il", "dana.co.il", False),                         # סיומת ציבורית אינה אב
    ("mx; spf=pass smtp.mailfrom=il", "dana.co.il", False),
    ("mx; spf=pass smtp.mailfrom=notexample.com", "example.com", False),               # סיומת מחרוזת ≠ תת-דומיין
    ("mx; spf=pass smtp.mailfrom=example.com.attacker.net", "example.com", False),
    ("mx; dkim=pass header.d=attacker.example; dkim=pass header.d=example.com", "example.com", True),  # חתימה שנייה
    ("mx; dkim=pass header.i=@example.com", "example.com", True),
    ("mx; spf=fail smtp.mailfrom=example.com; dkim=pass header.d=attacker.example", "example.com", False),
    ("mx; spf=pass; dkim=none", "example.com", True),                                  # בלי דומיין ⇒ כמו קודם
    ("mx; spf=pass smtp.mailfrom=attacker.example", "", True),                         # בלי דומיין שולח ⇒ כמו קודם
    ("mx; dmarc=pass; spf=pass smtp.mailfrom=attacker.example", "example.com", True),  # DMARC עבר ⇒ הוא הקובע
    ("mx; dmarc=fail; spf=pass smtp.mailfrom=example.com", "example.com", False),      # DMARC נכשל גובר
    ("", "example.com", False),
])
def test_alignment_matrix(hdr, frm, ok):
    assert email_auth_verdict(hdr, frm)["verified"] is ok


def test_unaligned_pass_keeps_bounce_marks(svc):
    """188: סימון bounce נמחק רק על מייל מאומת **מהכתובת** — לא על pass של דומיין אחר."""
    svc.sync()
    h = svc.addr_hash("email", "c1@example.com")
    svc.db.x("INSERT INTO email_bounces(hash, created_at) VALUES(?, '2026-12-01T00:00:00')", (h,))
    svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=SPOOF)
    assert svc.db.one("SELECT 1 FROM email_bounces WHERE hash=?", (h,))
    svc.email_webhook("c1@example.com", "שילמתי שוב", "", auth_results=ALIGNED)     # בקרה: מאומת ⇒ נמחק
    assert svc.db.one("SELECT 1 FROM email_bounces WHERE hash=?", (h,)) is None
