"""מנהל 793 (🔴, תקיפה עצמית של 528-WWWWWWWWWW): תוצאת אימות שהתוקף כותב בעצמו בתוך Authentication-Results.

[מאומת לפני התיקון] `email_auth_verdict` חיפש `dmarc=pass` / `spf=pass` **בכל מקום** בכותרת. חלקים מהכותרת
מועתקים מהמייל עצמו, ולכן בשליטת השולח:
  · כתובת המעטפה — `smtp.mailfrom=dmarc=pass@attacker.example` («=» חוקי בחלק המקומי של כתובת). החיפוש מצא
    את ה-`dmarc=pass` הזה **לפני** ה-`dmarc=fail` האמיתי ⇒ `verified: True`;
  · חלק מקומי במירכאות — `smtp.mailfrom="a; dmarc=pass"@attacker.example`;
  · הערה בסוגריים — `spf=fail (dmarc=pass) …`;
  · זהות DKIM — `dkim=pass header.i=spf=pass@attacker.example` נספר גם כ-SPF שעבר בלי דומיין;
  · `dmarc=pass header.from=attacker.example` — DMARC של דומיין אחר נחשב אימות של `c1@example.com`.
התוצאה זהה ל-528: «שילמתי» מזויף בלי «⚠️ המייל לא עבר אימות שולח», וסימוני ה-bounce של הכתובת נמחקים.
התיקון: פירוק מבני (`_auth_results`) — מירכאות והערות מוסרות, ותוצאה נספרת רק כמילה שלמה.
רכיב: app/service.py → _auth_results, email_auth_verdict, _email_bounce (כותרת שבורה = נכשל).
"""
from __future__ import annotations

import pytest

from app.service import _auth_results, email_auth_verdict

FROM = "example.com"
INJECTED = [
    # כתובת המעטפה נושאת את התוצאה; ה-DMARC האמיתי נכשל / חסר
    "mx.example; spf=pass smtp.mailfrom=dmarc=pass@attacker.example; dkim=none; dmarc=fail header.from=example.com",
    "mx.example; spf=pass smtp.mailfrom=dmarc=pass@attacker.example; dkim=none",
    'mx.example; spf=pass smtp.mailfrom="a; dmarc=pass"@attacker.example; dmarc=fail header.from=example.com',
    'mx.example; spf=pass smtp.mailfrom="a; dmarc=pass"@attacker.example',
    'mx.example; spf=pass smtp.mailfrom="a\\"; dmarc=pass; x=\\""@attacker.example',     # מירכאות עם escape
    "mx.example; spf=fail (dmarc=pass) smtp.mailfrom=attacker.example; dmarc=fail",
    "mx.example; spf=fail (sender said (dmarc=pass) nested) smtp.mailfrom=attacker.example",
    "mx.example; dkim=pass header.i=spf=pass@attacker.example; spf=fail smtp.mailfrom=attacker.example",
    "mx.example; spf=fail smtp.mailfrom=attacker.example smtp.helo=dkim=pass",
    # DMARC שעבר — על דומיין אחר
    "mx.example; dmarc=pass header.from=attacker.example",
    "mx.example; dmarc=pass (p=none) header.from=attacker.example; spf=pass smtp.mailfrom=attacker.example",
    # כותרת כפולה: אחת נכשלה ⇒ לא מאומת, בכל סדר
    "mx.example; dmarc=fail header.from=example.com\nmx2.example; dmarc=pass header.from=example.com",
    "mx2.example; dmarc=pass header.from=example.com\nmx.example; dmarc=fail header.from=example.com",
    "mx.example; dmarc=pass; dmarc=temperror",
    # כותרת שבורה: לא מנחשים
    'mx.example; spf=pass smtp.mailfrom="a; dmarc=pass',
    "mx.example; spf=pass (unclosed; dmarc=pass",
    "mx.example; dmarc=pass ) (",
]


@pytest.mark.parametrize("hdr", INJECTED)
def test_injected_result_is_not_verified(hdr):
    assert email_auth_verdict(hdr, FROM)["verified"] is False


@pytest.mark.parametrize("hdr,ok", [
    ("mx.example; spf=pass; dkim=pass; dmarc=pass", True),                               # הנוסח שבכל הבדיקות הקיימות
    ("dmarc=pass", True),
    ("mx.example; dmarc=pass (p=REJECT sp=NONE dis=NONE) header.from=example.com", True),
    ("mx.example; dmarc=pass header.from=EXAMPLE.COM.", True),                           # אותיות גדולות + נקודה בסוף
    ("mx.example; dmarc=pass header.from=example.com", True),
    ("mx.example;\r\n\tdkim=pass header.i=@example.com header.s=s1 header.b=AbC=;\r\n\tspf=none", True),  # מקופלת
    ("mx.example; DKIM=PASS header.d=EXAMPLE.COM.", True),
    ("mx.example; spf = pass smtp.mailfrom = c1@example.com", True),                     # רווחים סביב «=»
    ("mx.example; spf=pass (google.com: domain of c1@example.com designates 1.2.3.4 as permitted sender)"
     " smtp.mailfrom=c1@example.com", True),
    ("mx.example; dmarc=none; spf=pass smtp.mailfrom=example.com", True),                # dmarc=none ⇒ לפי SPF/DKIM
    ("mx.example; dmarc=pass; dmarc=none", False),     # מנהל 794 (מבקר 530): none לצד pass = סתירה (היה True)
    ("mx.example; spf=pass dkim=pass dmarc=pass", True),                                 # בלי «;» בין התוצאות
    ("mx.example; dmarc=bestguesspass header.from=example.com", False),                  # לא pass ⇒ לא מאומת
    ("mx.example; reason=dmarc=pass; spf=none", False),
])
def test_legit_shapes(hdr, ok):
    assert email_auth_verdict(hdr, FROM)["verified"] is ok


def test_reported_values_come_from_structure():
    """ה-audit (`email_auth`) מציג את התוצאה האמיתית, לא את מה שהתוקף כתב בכתובת."""
    v = email_auth_verdict(INJECTED[0], FROM)
    assert (v["spf"], v["dkim"], v["dmarc"]) == ("pass", "none", "fail")
    v = email_auth_verdict("mx; dkim=pass header.i=spf=pass@attacker.example; spf=fail", FROM)
    assert (v["spf"], v["dkim"]) == ("fail", "pass")


def test_property_belongs_to_its_own_result():
    """`header.d` של תוצאה אחת לא נדבק לתוצאה שאחריה / שלפניה."""
    res = _auth_results("mx; dkim=pass header.d=attacker.example; spf=pass; dkim=fail header.d=example.com")
    assert res == [("dkim", "pass", {"header.d": "attacker.example"}), ("spf", "pass", {}),
                   ("dkim", "fail", {"header.d": "example.com"})]
    assert email_auth_verdict("mx; dkim=pass header.d=attacker.example; dkim=fail header.d=example.com",
                              FROM)["verified"] is False


def test_malformed_is_flagged_and_missing_is_not():
    assert email_auth_verdict('mx; spf=pass "', FROM).get("malformed") is True
    assert "malformed" not in email_auth_verdict("", FROM)
    assert "malformed" not in email_auth_verdict("mx; spf=pass", FROM)


# ═══ דרך ה-webhook ═══
@pytest.mark.parametrize("hdr", [INJECTED[0], INJECTED[2], INJECTED[9]])
def test_forged_paid_claim_is_flagged_and_keeps_bounce_marks(svc, hdr):
    svc.sync()
    h = svc.addr_hash("email", "c1@example.com")
    svc.db.x("INSERT INTO email_bounces(hash, created_at) VALUES(?, '2026-12-01T00:00:00')", (h,))
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=hdr)
    assert out["email_verified"] is False
    summary = svc.db.one("SELECT owner_summary FROM drafts WHERE id=?", (out["draft_id"],))["owner_summary"] or ""
    assert "לא עבר אימות" in summary
    assert svc.db.one("SELECT 1 FROM email_bounces WHERE hash=?", (h,))


def test_source_no_free_text_search_for_results():
    """הגנת-מקור: התוצאה לא נקראת שוב בחיפוש חופשי בכותרת."""
    import inspect

    from app import service
    src = inspect.getsource(service.email_auth_verdict) + inspect.getsource(service._auth_pass_counts)
    # מנהל 794: הפירוק עבר ל-`_auth_segments` (פריט לכל כותרת); `_auth_results` הוא השיטוח שלו
    assert "re.search" not in src and "_auth_segments(" in inspect.getsource(service.email_auth_verdict)
    assert "_auth_segments(" in inspect.getsource(service._auth_results)


# ═══ מסלול ה-bounce: DSN מזויף שמצביע על מייל אמיתי שלנו ═══
def _send_first(svc, clock):
    from datetime import timedelta
    svc.sync()
    clock.now += timedelta(days=3)
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()
    return [m for m in svc.sender.sent if m["to"] == "c1@example.com"][0]["provider_message_id"]


def _dsn(svc, mid, key, auth):
    return svc.email_webhook(
        "MAILER-DAEMON@evil.example",
        f"Final-Recipient: rfc822; c1@example.com\nStatus: 5.1.1\nOriginal-Message-ID: <{mid}>\n", key,
        subject="Undelivered Mail Returned to Sender", auth_results=auth)


@pytest.mark.parametrize("auth", [
    "mx.example; spf=none smtp.mailfrom=dmarc=none@evil.example; dkim=none; dmarc=fail",   # fail מוסתר מאחורי כתובת
    'mx.example; spf=fail smtp.mailfrom="x',                                               # כותרת שבורה
])
def test_bounce_with_hidden_or_broken_auth_does_not_block(svc, clock, auth):
    mid = _send_first(svc, clock)
    out = _dsn(svc, mid, "hb1", auth)
    assert out["bounce"] == "unverified" and out["reason"] == "auth_failed"
    assert not svc.email_bounce_confirmed("c1@example.com")      # מוחזק לבדיקת בעל העסק, לא נחסם


def test_bounce_control_without_header_still_blocks(svc, clock):
    """שומר: DSN על מייל שלנו בלי כותרת אימות בכלל ⇒ כמו קודם (נקלט, auth_missing)."""
    mid = _send_first(svc, clock)
    assert _dsn(svc, mid, "hb2", "")["bounce"] == "failed"
    assert svc.email_bounce_confirmed("c1@example.com")


@pytest.mark.parametrize("hdr,ok", [
    ("mx; spf=pass smtp.helo=attacker.example", False),                                  # מבקר 529 (ב)
    ("mx; spf=pass smtp.helo=attacker.example smtp.mailfrom=c1@example.com", True),      # MAIL FROM קובע כשקיים
    ("mx; spf=pass smtp.mailfrom=attacker.example smtp.helo=mail.example.com", False),
])
def test_helo_is_checked_only_without_mailfrom(hdr, ok):
    assert email_auth_verdict(hdr, FROM)["verified"] is ok
