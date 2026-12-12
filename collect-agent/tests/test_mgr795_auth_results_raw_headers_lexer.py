"""מנהל 795 (🟠, תקיפה עצמית של 794): שישה מעקפים נוספים של אימות השולח במייל נכנס.

[מאומת לפני התיקון — 21 מ-23 הצורות ב-FORGED החזירו `verified: True` על הקוד של 794 (931c55e2);
 השתיים האחרות (אינדקס 2, 5) הן שומרות]
  (א) כותרות גולמיות. ספק שמעביר `Authentication-Results: mx…` עם שם השדה: השם נקרא כ-authserv-id, ולכן שתי
      כותרות משני שרתים נראו כשרת אחד — בלי `ambiguous` — ו-`dkim=pass` מזויף בכותרת השנייה אימת את השולח.
  (ב) `ARC-Authentication-Results` שהשולח צירף בעצמו נספרה כתוצאת אימות.
  (ג) מירכאה בתוך הערה. `(a " b) … dmarc=fail (c " d)` נקרא כמחרוזת אחת במירכאות וה-fail האמיתי נעלם.
  (ד) כותרת שנייה שחוברה בלי שורה חדשה (שורת המשך / רווח / פסיק) נקראה כהמשך של הראשונה.
  (ה) `mx.real; none` (שרת שלא ביצע אימות) לא נספר כשרת ⇒ כותרת מזויפת לצידו לא הייתה `ambiguous`.
  (ו) `dmarc/1=fail` (חוקי ב-RFC 8601) ו-`dmarc=pass2` דולגו ⇒ fail אמיתי נעלם לצד pass של DKIM.
ובמסלול ה-bounce: `spf=pass` שהשולח צירף לפני `spf=fail` האמיתי הסתיר את ה-fail (הדיווח היה «התוצאה הראשונה»).
רכיב: app/service.py → _auth_clean, _auth_segments, _auth_pass_counts, email_auth_verdict.
"""
from __future__ import annotations

import time

import pytest

from app.service import email_auth_verdict

FROM = "example.com"
REAL = "mx.real.example; spf=none smtp.mailfrom=attacker.example"
FAKE_DKIM = "mx.attacker.example; dkim=pass header.d=example.com"
FAKE_DMARC = "mx.attacker.example; dmarc=pass header.from=example.com"

FORGED = [
    # (א) כותרות גולמיות עם שם השדה
    f"Authentication-Results: {REAL}\nAuthentication-Results: {FAKE_DKIM}",
    f"Authentication-Results: {FAKE_DKIM}\r\nAuthentication-Results: {REAL}",
    f"authentication-results:{REAL}\nAUTHENTICATION-RESULTS : {FAKE_DKIM}",
    # (ב) ARC
    f"ARC-Authentication-Results: i=1; {FAKE_DMARC[len('mx.attacker.example; '):]}",
    "ARC-Authentication-Results: i=1; mx.attacker.example; dkim=pass header.d=example.com",
    f"Authentication-Results: {REAL}\nARC-Authentication-Results: i=1; mx.real.example; dkim=pass header.d=example.com",
    "Received-SPF: pass\n spf=pass smtp.mailfrom=example.com",
    # (ג) מירכאה בתוך הערה מסתירה fail
    'mx.real.example; spf=pass (a " b) smtp.mailfrom=attacker.example; dmarc=fail (c " d) header.from=example.com;'
    " dkim=pass header.d=example.com",
    'mx.real.example; dkim=pass (x ") header.d=example.com; dkim=fail (" y) header.d=example.com',
    # (ד) כותרת שנייה בלי שורה חדשה
    f"{REAL}\n\t{FAKE_DKIM}",
    f"{REAL}\n {FAKE_DKIM}",
    f"{REAL} {FAKE_DKIM}",
    f"{REAL}, {FAKE_DKIM}",
    f"{REAL}; {FAKE_DKIM}",
    # (ה) שרת שלא ביצע אימות עדיין נספר כשרת
    f"mx.real.example; none\n{FAKE_DMARC}",
    f"mx.real.example 1; none\n{FAKE_DKIM}",
    f"{FAKE_DMARC}\nmx.real.example; none",
    # (ו) גרסת שיטה / תוצאה לא תקינה אינן מדולגות
    "mx.real.example; dmarc/1=fail header.from=example.com; dkim=pass header.d=example.com",
    "mx.real.example; dmarc / 1 = fail header.from=example.com; dkim=pass header.d=example.com",
    "mx.real.example; dmarc=fail/1 header.from=example.com; dkim=pass header.d=example.com",
    "mx.real.example; dmarc=pass2 header.from=example.com; dkim=pass header.d=example.com",
    "mx.real.example; dkim/1=fail header.d=example.com; dkim=pass header.d=example.com",
    "mx.real.example; spf/2=fail smtp.mailfrom=example.com; spf=pass smtp.mailfrom=example.com",
]


@pytest.mark.parametrize("hdr", FORGED)
def test_forged_shapes_are_not_verified(hdr):
    assert email_auth_verdict(hdr, FROM)["verified"] is False


LEGIT = [
    # שם השדה מוסר והכותרת נקראת כרגיל
    "Authentication-Results: mx.real.example; dmarc=pass header.from=example.com",
    "Authentication-Results: mx.real.example;\r\n\tdkim=pass header.d=example.com;\r\n"
    "\tspf=pass smtp.mailfrom=example.com",
    # שדות אחרים לצד הכותרת האמיתית לא מפריעים
    "Received-SPF: pass (ok)\nAuthentication-Results: mx.real.example; dmarc=pass header.from=example.com\n"
    "ARC-Authentication-Results: i=1; mx.other.example; dmarc=fail header.from=example.com",
    # גרסאות (RFC 8601)
    "mx.real.example 1; dmarc/1=pass header.from=example.com",
    "mx.real.example; dkim/1=pass header.d=example.com",
    # מירכאה בתוך הערה היא תו רגיל; סוגריים בתוך מירכאות — גם
    'mx.real.example; dmarc=pass (policy "none") header.from=example.com',
    'mx.real.example; dkim=pass reason="good (really)" header.d=example.com',
    "mx.real.example; dmarc=pass (nested (comment) here) header.from=example.com",
    # צורות אמיתיות (Gmail / Microsoft — בלי authserv-id / none לצד תוצאות)
    "mx.google.com; dkim=pass header.i=@example.com header.s=s1 header.b=abc/d+e=; spf=pass (google.com: domain of "
    "a@example.com designates 1.2.3.4 as permitted sender) smtp.mailfrom=a@example.com; dmarc=pass (p=NONE sp=NONE "
    "dis=NONE) header.from=example.com",
    "spf=pass (sender IP is 40.107.1.1) smtp.mailfrom=example.com; dkim=pass (signature was verified) "
    "header.d=example.com;dmarc=pass action=none header.from=example.com;compauth=pass reason=100",
    "mx.real.example.; dmarc=pass header.from=example.com",
]


@pytest.mark.parametrize("hdr", LEGIT)
def test_legit_shapes_still_verify(hdr):
    out = email_auth_verdict(hdr, FROM)
    assert out["verified"] is True and "ambiguous" not in out and "malformed" not in out


def test_raw_field_name_works_with_the_authserv_setting():
    """לפני התיקון: עם INBOUND_AUTHSERV_ID וכותרות גולמיות שום מייל לא אומת (שם השדה נקרא כ-authserv-id)."""
    raw = ("Authentication-Results: mx.real.example; dmarc=pass header.from=example.com\n"
           f"Authentication-Results: {FAKE_DKIM}")
    assert email_auth_verdict(raw, FROM, "mx.real.example")["verified"] is True
    assert email_auth_verdict(raw, FROM)["ambiguous"] is True
    forged = f"Authentication-Results: {REAL}\nAuthentication-Results: {FAKE_DKIM}"
    assert email_auth_verdict(forged, FROM, "mx.real.example")["verified"] is False


@pytest.mark.parametrize("setting,header_id", [
    ("mx.real.example.", "mx.real.example"), ("mx.real.example", "mx.real.example."),
    ("MX.Real.Example", "mx.real.example 1"),
])
def test_authserv_id_trailing_dot_and_version_match(setting, header_id):
    out = email_auth_verdict(f"{header_id}; dmarc=pass header.from=example.com", FROM, setting)
    assert out["verified"] is True


def test_concatenated_header_is_resolved_by_the_setting():
    """כותרת שחוברה בלי שורה חדשה נחתכת במילה החשופה ⇒ ההגדרה בוחרת רק את של השרת שלנו."""
    joined = f"{FAKE_DMARC} mx.real.example; dmarc=fail header.from=example.com"
    out = email_auth_verdict(joined, FROM, "mx.real.example")
    assert out["verified"] is False and out["dmarc"] == "fail"
    joined_ok = f"{FAKE_DKIM}, mx.real.example; dmarc=pass header.from=example.com"
    assert email_auth_verdict(joined_ok, FROM, "mx.real.example")["verified"] is True


@pytest.mark.parametrize("hdr,bad", [
    ("mx.real.example; dmarc=pass (a \\) header.from=example.com", "malformed"),   # «\)» אינו סוגר הערה
    ("mx.real.example; dmarc=pass ) header.from=example.com", "malformed"),
    ('mx.real.example; dmarc=pass "abc', "malformed"),
    ('mx.real.example; dmarc=pass "abc\\"', "malformed"),
])
def test_unbalanced_is_malformed(hdr, bad):
    out = email_auth_verdict(hdr, FROM)
    assert out["verified"] is False and out.get(bad) is True


def test_invalid_result_is_reported_not_skipped():
    out = email_auth_verdict("mx.real.example; dmarc=pass2; spf=", FROM)
    assert out["dmarc"] == "invalid" and out["spf"] == "invalid" and out["verified"] is False


# ═══ מסלול ה-bounce (בלי דומיין שולח): fail לא מוסתר על ידי pass שהשולח צירף ═══
@pytest.mark.parametrize("hdr", [
    "mx.attacker.example; spf=pass; dkim=pass\nmx.real.example; spf=fail smtp.mailfrom=x@attacker.example",
    "mx.real.example; spf=pass; spf=fail",
    "spf=pass smtp.mailfrom=a.example mx.real.example; spf=fail smtp.mailfrom=b.example",
])
def test_worst_result_is_reported_without_from_domain(hdr):
    out = email_auth_verdict(hdr)
    assert out["spf"] == "fail" and out["verified"] is False


def test_single_pass_without_from_domain_is_unchanged():
    assert email_auth_verdict("mx.real.example; spf=pass smtp.mailfrom=x.example")["verified"] is True
    two = "mx.real.example; dkim=pass header.d=x.example; dkim=fail header.d=y.example"
    assert email_auth_verdict(two)["verified"] is True


def test_runtime_is_bounded_on_worst_case_header():
    worst = ["(" * 4000, "(\\" * 2000, '"\\' * 2000, "a b " * 1000, "x: " * 1333, "dmarc/" * 660, "/ 1 =" * 800,
             "(" * 2000 + '"' + ")" * 1999]
    t = time.perf_counter()
    for hdr in worst:
        email_auth_verdict(hdr, FROM)
        email_auth_verdict(hdr, FROM, "mx.real.example")
    assert time.perf_counter() - t < 2


# ═══ דרך ה-webhook ═══
@pytest.mark.parametrize("hdr", [FORGED[0], FORGED[4], FORGED[7], FORGED[9], FORGED[14], FORGED[17]])
def test_forged_paid_claim_is_flagged_and_keeps_bounce_marks(svc, hdr):
    svc.sync()
    h = svc.addr_hash("email", "c1@example.com")
    svc.db.x("INSERT INTO email_bounces(hash, created_at) VALUES(?, '2026-12-01T00:00:00')", (h,))
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=hdr)
    assert out["email_verified"] is False
    summary = svc.db.one("SELECT owner_summary FROM drafts WHERE id=?", (out["draft_id"],))["owner_summary"] or ""
    assert "לא עבר אימות" in summary
    assert svc.db.one("SELECT 1 FROM email_bounces WHERE hash=?", (h,))


def test_raw_named_header_still_clears_bounce_marks(svc):
    svc.sync()
    h = svc.addr_hash("email", "c1@example.com")
    svc.db.x("INSERT INTO email_bounces(hash, created_at) VALUES(?, '2026-12-01T00:00:00')", (h,))
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=LEGIT[2])
    assert out["email_verified"] is True
    assert not svc.db.one("SELECT 1 FROM email_bounces WHERE hash=?", (h,))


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


@pytest.mark.parametrize("auth", [
    "mx.attacker.example; spf=pass; dkim=pass\nmx.real.example; spf=fail smtp.mailfrom=x@evil.example",
    "mx.real.example; spf=pass; spf=fail smtp.mailfrom=x@evil.example",
    'mx.real.example; spf=none (a " b); dmarc=fail (c " d) header.from=evil.example',
    "mx.real.example; dmarc/1=fail header.from=evil.example",
])
def test_forged_bounce_with_hidden_fail_does_not_block(svc, clock, auth):
    mid = _send_first(svc, clock)
    out = svc.email_webhook(
        "MAILER-DAEMON@evil.example",
        f"Final-Recipient: rfc822; c1@example.com\nStatus: 5.1.1\nOriginal-Message-ID: <{mid}>\n", "hb795",
        subject="Undelivered Mail Returned to Sender", auth_results=auth)
    assert out["bounce"] == "unverified" and out["reason"] == "auth_failed"
    assert not svc.email_bounce_confirmed("c1@example.com")
