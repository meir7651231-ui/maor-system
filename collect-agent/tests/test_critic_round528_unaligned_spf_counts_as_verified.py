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
רכיב: app/service.py → email_auth_verdict (+ הקריאה ב-_email_webhook, שלא מעבירה את דומיין השולח).
"""
from __future__ import annotations

import pytest

XF = pytest.mark.xfail(strict=True, reason="528: SPF/DKIM על דומיין אחר נחשבים אימות של השולח")
SPOOF = "mx.example; spf=pass smtp.mailfrom=attacker.example; dkim=none"
SPOOF_DKIM = "mx.example; spf=softfail smtp.mailfrom=attacker.example; dkim=pass header.d=attacker.example"
ALIGNED = "mx.example; spf=pass smtp.mailfrom=bounce.example.com; dkim=none"


def test_aligned_subdomain_still_verified(svc):
    """שומר: SPF על תת-דומיין של השולח (relaxed) ⇒ מאומת, בלי סימון."""
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=ALIGNED)
    assert out["email_verified"] is True


@XF
@pytest.mark.parametrize("hdr", [SPOOF, SPOOF_DKIM])
def test_unaligned_pass_not_verified(svc, hdr):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=hdr)
    assert out["email_verified"] is False


@XF
def test_unaligned_paid_claim_draft_is_flagged(svc):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=SPOOF)
    summary = svc.db.one("SELECT owner_summary FROM drafts WHERE id=?", (out["draft_id"],))["owner_summary"] or ""
    assert "לא עבר אימות" in summary
