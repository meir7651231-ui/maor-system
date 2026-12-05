"""הכרעת Grok 5.12: שם השולח = העסק (הנושה), לא הפלטפורמה. בדיקה משפטית (team/legal-findings.md):
החייב צריך לדעת מי הנושה (הגנת הצרכן §2 — הטעיה לגבי זהות העוסק; טיוטות «התראת תשלום» דורשות שם העוסק),
וגבי היא כלי, לא «גוף גובה» (ע״א 5502/16). שם שולח אלפאנומרי מוגבל ל-11 תווים לטיניים ⇒ השם העברי של העסק
חייב להופיע גם **בגוף** ההודעה (מסנן הניסוח: no_business_first)."""
from __future__ import annotations

import pytest

from app import compliance, golive
from app.config import load_settings
from app.settings_api import SettingsIn


@pytest.mark.parametrize("sid", ["Gabi", "GABI", "GabiApp", "gabipay", "Gabi SMS"])
def test_platform_name_refused_as_sender(sid):
    assert "platform_sender" in compliance.sender_id_violations(sid)
    with pytest.raises(ValueError):
        SettingsIn(sms_sender_id=sid.replace(" ", ""))


@pytest.mark.parametrize("sid", ["StudioMeir", "GabiCafe", "Gabriel", "Shaked"])
def test_business_names_allowed(sid):
    assert compliance.sender_id_violations(sid) == []


@pytest.mark.parametrize("sid,why", [("", "empty"), ("Gabi", "platform_sender"), ("BankLeumi", "brand_sender")])
def test_go_live_requires_business_sender(sid, why):
    b = golive.real_send_blockers(load_settings({"SMS_SENDER_ID": sid} if sid else {}))
    assert any("שם השולח" in x and why in x for x in b), b


def test_go_live_accepts_business_sender():
    b = golive.real_send_blockers(load_settings({"SMS_SENDER_ID": "StudioMeir"}))
    assert not any("שם השולח" in x for x in b)


def test_every_sms_and_email_identifies_the_business(svc):
    """הבקאנד: SMS מתחיל בשם העסק (העברי); מייל — שם התצוגה של השולח = העסק, ושם העסק בגוף."""
    svc.sync()
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()
    biz = svc.s.business_name
    sms = [m for m in svc.sender.sent if m["channel"] == "sms"]
    mails = [m for m in svc.sender.sent if m["channel"] == "email"]
    assert sms and mails
    assert all(m["body"].startswith(biz) for m in sms), [m["body"][:40] for m in sms]
    for m in mails:
        hdr = m["request"]["headers"]
        assert hdr["From"].startswith(biz + " <"), hdr["From"]          # שם התצוגה = הנושה
        assert biz in hdr["Subject"] and biz in m["body"]
        assert "gabi" not in hdr["From"].split("<")[0].lower()           # לא «גבי» כשם השולח
