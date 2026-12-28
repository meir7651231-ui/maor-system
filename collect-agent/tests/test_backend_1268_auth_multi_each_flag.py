"""BACKLOG מנהל 796 (1268, ממתין לבחירת ספק מייל נכנס): שרת אמיתי שכותב **כמה** כותרות Authentication-Results באותו
authserv-id מסומן היום «לא מאומת» (ambiguous) — כי מבקר 531 הראה שכותרת מזויפת בשם השרת משלימה שיטה חסרה.

נבנה מאחורי דגל `INBOUND_AUTH_MULTI_EACH` (**כבוי כברירת מחדל**), ורק עם `INBOUND_AUTHSERV_ID`: מאומת רק כשכל כותרת
מאמתת **בעצמה**. הכותרת המזויפת של 531 (שמשלימה dkim/dmarc) לא מצילה את האמיתית שלא מאמתת ⇒ עדיין לא מאומת.
"""
from __future__ import annotations

import pytest

from app.config import load_settings
from app.service import email_auth_verdict
from tests.test_critic_round531_auth_forged_header_same_authserv import (
    FORGED_DKIM,
    FORGED_DMARC,
    REAL,
    REAL_NO_DMARC,
    SERVER,
)

GOOD_A = f"{SERVER}; dmarc=pass header.from=example.com"
GOOD_B = f"{SERVER}; dkim=pass header.d=example.com; spf=pass smtp.mailfrom=example.com"


def _v(hdr, authserv=SERVER, each=True):
    return email_auth_verdict(hdr, "example.com", authserv, multi_each=each)


def test_default_off(monkeypatch):
    monkeypatch.delenv("INBOUND_AUTH_MULTI_EACH", raising=False)
    assert load_settings().inbound_auth_multi_each is False


def test_flag_off_two_good_headers_still_ambiguous():
    r = _v(GOOD_A + "\n" + GOOD_B, each=False)
    assert r["verified"] is False and r["ambiguous"] is True


def test_flag_on_two_good_headers_verified():
    r = _v(GOOD_A + "\n" + GOOD_B)
    assert r["verified"] is True and r.get("multi_each") is True and not r["ambiguous"]


@pytest.mark.parametrize("hdr", [REAL + "\n" + FORGED_DKIM, REAL_NO_DMARC + "\n" + FORGED_DMARC,
                                 FORGED_DKIM + "\n" + REAL, FORGED_DMARC + "\n" + REAL_NO_DMARC])
def test_flag_on_531_forgery_still_not_verified(hdr):
    r = _v(hdr)
    assert r["verified"] is False and r["ambiguous"] is True


def test_flag_on_one_failing_header_not_verified():
    r = _v(GOOD_A + "\n" + f"{SERVER}; dmarc=fail header.from=example.com")
    assert r["verified"] is False and r["dmarc"] == "fail"


def test_flag_on_needs_authserv_id():
    """בלי INBOUND_AUTHSERV_ID אי אפשר לדעת שהכותרות מאותו שרת ⇒ כמו היום."""
    r = _v(GOOD_A + "\n" + GOOD_B, authserv="")
    assert r["verified"] is False and r["ambiguous"] is True


def test_flag_on_other_server_header_filtered_out():
    r = _v(GOOD_A + "\n" + "mx.attacker.example; dkim=pass header.d=example.com")
    assert r["verified"] is True and not r.get("multi_each")


def test_single_header_unchanged_by_flag():
    for h in (GOOD_A, REAL, REAL_NO_DMARC):
        assert _v(h)["verified"] == _v(h, each=False)["verified"]


def test_webhook_respects_flag(svc):
    from dataclasses import replace
    svc.sync()
    svc.s = replace(svc.s, inbound_authserv_id=SERVER)
    hdr = GOOD_A + "\n" + GOOD_B
    assert svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=hdr)["email_verified"] is False
    svc.s = replace(svc.s, inbound_auth_multi_each=True)
    assert svc.email_webhook("c1@example.com", "שילמתי שוב", "", auth_results=hdr)["email_verified"] is True
