"""מבקר סבב 530 (🟠, גבייה סוכן): תקיפת 793 (XXXXXXXXXX) — כותרת Authentication-Results **שנייה, מזויפת**, גוברת.

[מאומת] 793 קבע במפורש: «כמה תוצאות DMARC (כותרת כפולה) ⇒ מספיק שאחת אינה pass כדי לא לאמת». אבל:
  (א) `dmarc = [... if m == "dmarc" and r != "none"]` — **none מסונן החוצה**. השרת המקבל כותב `dmarc=none` (לדומיין של
      הלקוחה אין מדיניות — רוב העסקים הקטנים) ו-SPF עבר על attacker; המתחזה מוסיף למייל כותרת משלו
      `Authentication-Results: mx.attacker.example; dmarc=pass header.from=example.com` (כותרת שהשולח כתב — כל ספק
      inbound-parse שמעביר את כל הכותרות מחבר אותן לשדה אחד) ⇒ הרשימה = [pass] ⇒ verified=True. בלי הכותרת
      המזויפת — אותו מייל לא מאומת (792/793). הסדר לא משנה.
  (ב) SPF/DKIM: `_auth_pass_counts` — **כל** pass מספיק. אמיתי `spf=fail smtp.mailfrom=example.com` + מזויף
      `spf=pass smtp.mailfrom=example.com` ⇒ verified=True, בזמן ש-`res["spf"]` עצמו מדווח "fail".
אין בדיקה של authserv-id (השם בראש הכותרת — מי כתב אותה), ואין כלל «סתירה ⇒ לא מאומת» מעבר ל-DMARC שאינו none.
מצופה: תוצאות סותרות לאותה שיטה (pass מול none/fail) ⇒ לא מאומת (או: נספרת רק כותרת של השרת המקבל — authserv-id
מוגדר). כותרת אחת — כמו היום.
✓ נבדק בלי ממצא (793 מחזיק): `dmarc=fail` אמיתי + `dmarc=pass` מזויף ⇒ לא מאומת; תוצאה בתוך כתובת המעטפה /
  מירכאות / הערה ⇒ לא נספרת; סוגריים לא סגורים ⇒ malformed ולא מאומת; `smtp.helo=attacker` ⇒ לא.
רכיב: app/service.py → email_auth_verdict (סינון `r != "none"`) + _auth_pass_counts (כל pass מספיק).
"""
from __future__ import annotations

import pytest

from app.service import email_auth_verdict

XF = pytest.mark.xfail(strict=True, reason="530: כותרת A-R שנייה ומזויפת עם pass גוברת על התוצאה האמיתית")
REAL_NONE = "mx.gabi.example; spf=pass smtp.mailfrom=attacker.example; dkim=none; dmarc=none header.from=example.com"
FORGED_DMARC = "mx.attacker.example; dmarc=pass header.from=example.com"
REAL_SPF_FAIL = "mx.gabi.example; spf=fail smtp.mailfrom=example.com; dkim=none"
FORGED_SPF = "mx.attacker.example; spf=pass smtp.mailfrom=example.com"


@pytest.mark.parametrize("hdr", [
    REAL_NONE,
    REAL_SPF_FAIL,
    "mx.gabi.example; dmarc=fail header.from=example.com\n" + FORGED_DMARC,
])
def test_control_793_holds(hdr):
    assert email_auth_verdict(hdr, "example.com")["verified"] is False


@XF
@pytest.mark.parametrize("hdr", [
    REAL_NONE + "\n" + FORGED_DMARC,
    FORGED_DMARC + "\n" + REAL_NONE,
    REAL_SPF_FAIL + "\n" + FORGED_SPF,
])
def test_forged_second_header_not_verified(hdr):
    assert email_auth_verdict(hdr, "example.com")["verified"] is False


@XF
def test_webhook_forged_header_paid_claim_flagged(svc):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=REAL_NONE + "\n" + FORGED_DMARC)
    assert out["email_verified"] is False
