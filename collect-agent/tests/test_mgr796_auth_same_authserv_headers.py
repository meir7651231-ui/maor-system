"""מנהל 796 (מבקר 531 ZZZZZZZZZZ): כותרות Authentication-Results לא מאחדים.

הבאג: ה-authserv-id ציבורי, ולכן המתחזה מצרף כותרת **בשם השרת האמיתי** שמשלימה שיטה שהאמיתית לא דיווחה
(`dkim=pass header.d=example.com` כשאין `dkim=` אמיתי). אין סתירה ⇒ ה-pass נספר ⇒ «מאומת».
התיקון: יותר מכותרת אחת (אחרי הסינון לפי INBOUND_AUTHSERV_ID) ⇒ `ambiguous`, לא מאומת — בכל סדר.
שינוי התנהגות ביודעין: שרת אמיתי שמוסיף שתי כותרות נפרדות (milter ל-DKIM ואחר ל-DMARC) יסומן «לא עבר אימות».
"""
from __future__ import annotations

import pytest

from app.service import email_auth_verdict

S = "mx.gabi.example"
REAL = f"{S}; spf=pass smtp.mailfrom=attacker.example; dmarc=none header.from=example.com"
FORGED = f"{S}; dkim=pass header.d=example.com"
GOOD = f"{S}; dmarc=pass header.from=example.com"


@pytest.mark.parametrize("authserv", ["", S, S.upper() + "."])
@pytest.mark.parametrize("hdr", [
    REAL + "\n" + FORGED,                                   # המזויפת מתחת (RFC 8601 §5)
    FORGED + "\n" + REAL,                                   # ספק שהופך את הסדר
    REAL + "\r\nAuthentication-Results: " + FORGED,         # כותרות גולמיות עם שם השדה
    "Authentication-Results: " + REAL + "\nAuthentication-Results: " + FORGED,
    REAL + " " + FORGED,                                    # חוברה בלי שורה חדשה
    REAL + ", " + FORGED,
    REAL + "\n " + FORGED,                                  # כשורת המשך
    f"{S}; none\n" + FORGED,                                # האמיתית לא ביצעה אימות
    f"{S} 1; spf=none\n" + FORGED,                          # גרסת authserv בכותרת האמיתית
    REAL + "\n" + FORGED + "\n" + FORGED,                   # עותק כפול של המזויפת
    GOOD + "\n" + FORGED,                                   # גם כשהאמיתית עוברת: לא מאחדים
])
def test_two_headers_same_server_not_verified(hdr, authserv):
    v = email_auth_verdict(hdr, "example.com", authserv)
    assert v["verified"] is False and v.get("ambiguous") is True


@pytest.mark.parametrize("authserv", ["", S])
@pytest.mark.parametrize("hdr", [
    GOOD,
    GOOD + "\n" + GOOD,                                     # עותק זהה של אותה כותרת אינו מוסיף מידע
    GOOD + "\r\nAuthentication-Results: " + GOOD,
    GOOD + "\nARC-Authentication-Results: i=1; " + FORGED,  # שדה אחר אינו נספר ככותרת
    f"{S}; spf=pass smtp.mailfrom=example.com; dkim=pass header.d=example.com",
])
def test_single_header_still_verifies(hdr, authserv):
    v = email_auth_verdict(hdr, "example.com", authserv)
    assert v["verified"] is True and "ambiguous" not in v


def test_other_server_filtered_by_setting_is_not_ambiguous():
    hdr = GOOD + "\nmx.attacker.example; dkim=pass header.d=example.com"
    assert email_auth_verdict(hdr, "example.com", S)["verified"] is True
    assert email_auth_verdict(hdr, "example.com")["ambiguous"] is True


def test_bounce_path_real_fail_still_reported_next_to_forged_pass():
    """מסלול ה-bounce (בלי דומיין שולח): spf=fail אמיתי לצד כותרת מזויפת מאותו שרת עדיין מדווח fail ⇒ מוחזק."""
    v = email_auth_verdict(f"{S}; spf=fail smtp.mailfrom=x.example\n{S}; spf=pass; dkim=pass", authserv_id=S)
    assert v["verified"] is False and v["spf"] == "fail"


def test_webhook_forged_header_on_top_flags_paid_claim(svc):
    svc.sync()
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=FORGED + "\n" + REAL)
    assert out["email_verified"] is False
