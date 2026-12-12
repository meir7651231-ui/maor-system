"""מבקר סבב 529 (🟠, גבייה סוכן): תקיפת 792 (WWWWWWWWWW) — שני מעקפים ל«מאומת» במייל מזויף מלקוחה.

[מאומת] `email_auth_verdict` (792) בודק התאמה לדומיין השולח, אבל:
  (א) **תוצאות בתוך הערת ARC נספרות.** Gmail/Microsoft מעתיקים לתוך `arc=pass (i=1 spf=pass spfdomain=… dkim=pass
      dkdomain=… dmarc=pass fromdomain=…)` את מה שכתוב ב-ARC-Authentication-Results של **השרת הקודם** — והמתחזה
      הוא השרת הקודם: הוא חותם ARC במפתח של הדומיין שלו (arc=pass אומר רק שהשרשרת שלמה, לא שהחותם אמין) וכותב
      בתוכו `dmarc=pass fromdomain=example.com`. `re.search(r"\\bdmarc=…")` לוקח את ההופעה **הראשונה** — זו שבתוך
      ההערה ⇒ dmarc="pass" ⇒ verified, גם כשהתוצאה האמיתית של השרת המקבל היא `dmarc=none` ו-SPF עבר על attacker.
      גם `_auth_pass_counts`: הקטע של arc מכיל «spf=pass» בלי `smtp.mailfrom` ⇒ «בלי דומיין ⇒ נחשב» ⇒ True.
  (ב) **SPF על HELO.** `spf=pass smtp.helo=attacker.example` (MAIL FROM ריק — בדיקת SPF על שם ה-HELO, שהשולח
      בוחר) — אין `smtp.mailfrom` ⇒ «בלי דומיין ⇒ כמו לפני 528» ⇒ verified. הדומיין **כן** מצוין, רק במפתח אחר.
מצופה: תוצאות בתוך סוגריים (הערות, RFC 8601) לא נספרות; `smtp.helo=` נבדק להתאמה כמו `smtp.mailfrom=`.
✓ נבדק בלי ממצא (792 מחזיק): `smtp.mailfrom=attacker` / `header.d=attacker` ⇒ לא מאומת; `header.i=@attacker` ⇒ לא;
  תת-דומיין ודומיין-אב אמיתי ⇒ מאומת; «co.il» כדומיין-אב ⇒ לא; תוצאה בלי דומיין בכלל — כמו לפני 528 (3.6.7).
רכיב: app/service.py → email_auth_verdict (+ _auth_pass_counts / _AUTH_DOMAIN).
"""
from __future__ import annotations

import pytest

from app.service import email_auth_verdict

XF = pytest.mark.xfail(strict=True, reason="529: הערת ARC ו-smtp.helo עוקפים את בדיקת ההתאמה של 792")
ARC = ("mx.google.com; arc=pass (i=1 spf=pass spfdomain=example.com dkim=pass dkdomain=example.com "
       "dmarc=pass fromdomain=example.com); spf=pass smtp.mailfrom=attacker.example; dkim=none; "
       "dmarc=none header.from=example.com")
ARC_NO_DMARC = ("mx.google.com; arc=pass (i=1 spf=pass spfdomain=example.com); "
                "spf=pass smtp.mailfrom=attacker.example; dkim=none")
HELO = "mx.example; spf=pass smtp.helo=attacker.example; dkim=none"


@pytest.mark.parametrize("hdr, ok", [
    ("mx.example; spf=pass smtp.mailfrom=attacker.example; dkim=none", False),
    ("mx.example; spf=pass smtp.helo=mail.example.com; dkim=none", True),
    ("mx.example; spf=pass smtp.mailfrom=bounce.example.com; dkim=none", True),
])
def test_control_792_holds(hdr, ok):
    assert email_auth_verdict(hdr, "example.com")["verified"] is ok


@XF
@pytest.mark.parametrize("hdr", [ARC, ARC_NO_DMARC, HELO])
def test_arc_comment_or_helo_not_verified(hdr):
    assert email_auth_verdict(hdr, "example.com")["verified"] is False


@XF
def test_webhook_arc_forged_paid_claim_flagged(svc):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=ARC)
    assert out["email_verified"] is False
