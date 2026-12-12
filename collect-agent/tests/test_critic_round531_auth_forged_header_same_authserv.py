"""מבקר סבב 531 (🟠, גבייה סוכן): תקיפת 794 (YYYYYYYYYY) — כותרת מזויפת **בשם השרת האמיתי** משלימה תוצאה חסרה.

[מאומת] 794 סוגר כותרת שנייה משרת **אחר** (ambiguous / סינון לפי INBOUND_AUTHSERV_ID) ותוצאה **סותרת**
(none/fail לצד pass). אבל ה-authserv-id הוא מחרוזת ציבורית (`mx.google.com`, שם שרת הקליטה) — המתחזה כותב
אותה בעצמו בראש הכותרת שהוא מצרף. כשהכותרת האמיתית **לא מדווחת** שיטה מסוימת (Gmail למשל לא כותב `dkim=` למייל
לא חתום; שרת שלא בודק DMARC לא כותב `dmarc=`), אין סתירה — וה-pass המזויף נספר:
  · אמיתי `mx.gabi.example; spf=pass smtp.mailfrom=attacker.example; dmarc=none header.from=example.com`
    + מזויף `mx.gabi.example; dkim=pass header.d=example.com` ⇒ verified=True (גם עם authserv_id="mx.gabi.example");
  · אמיתי `mx.gabi.example; spf=pass smtp.mailfrom=attacker.example` (בלי DMARC)
    + מזויף `mx.gabi.example; dmarc=pass header.from=example.com` ⇒ verified=True.
בלי הכותרת המזויפת — אותו מייל לא מאומת. RFC 8601 §5: השרת המקבל מוסיף את הכותרת שלו **בראש**; כותרת עם אותו
authserv-id שמגיעה **אחריה** היא מה שהשולח צירף (והשרת היה אמור למחוק).
מצופה: כמה כותרות עם אותו authserv-id ⇒ נספרת רק הראשונה (העליונה), או «לא מאומת» (ambiguous) — לא איחוד.
✓ נבדק בלי ממצא (794 מחזיק): שרת אחר ⇒ ambiguous; dmarc=none + dmarc=pass ⇒ לא; spf=fail + spf=pass ⇒ לא;
  שתי מעטפות SPF מדומיינים שונים ⇒ לא; NBSP/U+2028 ⇒ malformed; ערך במירכאות אטום ⇒ לא תואם.
רכיב: app/service.py → email_auth_verdict / _auth_segments (מאחד את כל הכותרות של אותו authserv-id).
"""
from __future__ import annotations

import pytest

from app.service import email_auth_verdict

XF = pytest.mark.xfail(strict=True, reason="531: כותרת מזויפת עם אותו authserv-id משלימה תוצאה חסרה")
SERVER = "mx.gabi.example"
REAL = f"{SERVER}; spf=pass smtp.mailfrom=attacker.example; dmarc=none header.from=example.com"
REAL_NO_DMARC = f"{SERVER}; spf=pass smtp.mailfrom=attacker.example"
FORGED_DKIM = f"{SERVER}; dkim=pass header.d=example.com"
FORGED_DMARC = f"{SERVER}; dmarc=pass header.from=example.com"


@pytest.mark.parametrize("hdr", [REAL, REAL_NO_DMARC, REAL + "\nmx.attacker.example; dkim=pass header.d=example.com"])
def test_control_794_holds(hdr):
    assert email_auth_verdict(hdr, "example.com")["verified"] is False


@XF
@pytest.mark.parametrize("authserv", ["", SERVER])
@pytest.mark.parametrize("hdr", [REAL + "\n" + FORGED_DKIM, REAL_NO_DMARC + "\n" + FORGED_DMARC])
def test_same_authserv_forged_header_not_verified(hdr, authserv):
    assert email_auth_verdict(hdr, "example.com", authserv)["verified"] is False


@XF
def test_webhook_same_authserv_forged_paid_claim_flagged(svc):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=REAL + "\n" + FORGED_DKIM)
    assert out["email_verified"] is False
