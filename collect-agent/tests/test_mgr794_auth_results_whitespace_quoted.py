"""מנהל 794 (🔴, תקיפה עצמית של 793): שלושה מעקפים נוספים של אימות השולח במייל נכנס.

[מאומת לפני התיקון — כל אחת מהצורות שב-FORGED החזירה `verified: True` על הקוד של 793]
  (א) רווח שאינו רווח. `str.split()` מפצל גם על NBSP (U+00A0), U+2028, \\x0b, \\x1c. תו כזה חוקי בחלק המקומי
      של כתובת SMTPUTF8, ולכן `smtp.mailfrom=a<NBSP>dmarc=pass<NBSP>@attacker.example` התפרק למילה `dmarc=pass`.
  (ב) ערך במירכאות. RFC 8601 מתיר `smtp.mailfrom="x@attacker.example"`. המחרוזת נמחקה, המאפיין נעלם,
      וה-`spf=pass` נספר כ«pass בלי דומיין» ⇒ מאומת. אותו דבר ל-`header.d="…"`, ל-`header.from="…"`,
      לערך שכולו הערה (`smtp.mailfrom=(…)`) ולערך ריק בסוף הכותרת.
  (ג) רווח אחרי «=» בלע את המילה הבאה: `smtp.mailfrom="…" dmarc=fail` ⇒ ה-fail נעלם מהתוצאה (במסלול ה-bounce
      זה ההבדל בין «מוחזק לבדיקה» לבין חסימת כתובת של לקוח).
התיקון: תו רווח/בקרה חריג ⇒ כותרת שבורה · תוכן מירכאות פשוט נפתח, אחר נשאר ערך אטום שאינו מתאים לאף דומיין ·
ערך ריק נשמר כריק (לא «אין דומיין») · «שם=» מתחבר למילה הבאה רק כשאינה «;» ואינה תוצאה.
רכיב: app/service.py → _auth_results, _auth_aligned.
"""
from __future__ import annotations

import time

import pytest

from app.service import _auth_results, email_auth_verdict

FROM = "example.com"
ODD_SPACES = ["\xa0", " ", " ", "　", " ", "\x85", "\x0b", "\x0c", "\x1c", "\x1f"]
FORGED = [
    # (ב) ערך במירכאות / הערה / ריק — הדומיין של התוקף לא נעלם
    'mx.example; spf=pass smtp.mailfrom="x@attacker.example"',
    'mx.example; spf=pass smtp.mailfrom="x y@attacker.example"',
    'mx.example; dkim=pass header.d="attacker.example"',
    'mx.example; dkim=pass header.i="@attacker.example"',
    'mx.example; dmarc=pass header.from="attacker.example"',
    'mx.example; dmarc=pass header.from="a b"',
    "mx.example; spf=pass smtp.mailfrom=(x@attacker.example)",
    "mx.example; spf=pass smtp.mailfrom=",
    "mx.example; spf=pass smtp.mailfrom= ; dkim=none",
    'mx.example; spf=pass smtp.mailfrom=""',
    'mx.example; spf=pass smtp.mailfrom="x"@attacker.example',
    'mx.example; dkim=pass header.d="x y".example.com',            # ערך אטום אינו «תת-דומיין» של השולח
    # (ג) «=» בלי ערך לא בולע תוצאה
    'mx.example; spf=pass smtp.mailfrom="x y@example.com" dmarc=fail header.from=example.com',
    "mx.example; dkim=pass header.b=ab== header.d=attacker.example",
]


@pytest.mark.parametrize("sp", ODD_SPACES)
def test_odd_whitespace_cannot_split_a_result_out_of_an_address(sp):
    hdr = f"mx.example; spf=fail smtp.mailfrom=a{sp}dmarc=pass{sp}@attacker.example"
    v = email_auth_verdict(hdr, FROM)
    assert v["verified"] is False and v.get("malformed") is True
    assert _auth_results(hdr) is None


@pytest.mark.parametrize("hdr", FORGED)
def test_quoted_empty_or_swallowed_value_is_not_verified(hdr):
    assert email_auth_verdict(hdr, FROM)["verified"] is False


def test_fail_after_a_quoted_value_is_still_reported():
    v = email_auth_verdict('mx.example; spf=pass smtp.mailfrom="x y@example.com" dmarc=fail', FROM)
    assert v["dmarc"] == "fail" and v["verified"] is False
    v = email_auth_verdict("mx.example; spf=none smtp.mailfrom=(null) dmarc=fail", "")
    assert v["dmarc"] == "fail" and v["verified"] is False


@pytest.mark.parametrize("hdr,ok", [
    ('mx.example; spf=pass smtp.mailfrom="c1@example.com"', True),             # מירכאות סביב ערך תקין — נפתח
    ('mx.example; dkim=pass header.d="example.com"', True),
    ('mx.example; dmarc=pass header.from="example.com"', True),
    ('mx.example; spf=pass smtp.mailfrom="john doe"@example.com', True),       # חלק מקומי במירכאות, דומיין תקין
    ("mx.example; spf= pass smtp.mailfrom= c1@example.com", True),             # רווח אחרי «=»
    ("mx.example; spf =pass smtp.mailfrom =c1@example.com", True),
    ("mx.example; spf = pass\tsmtp.mailfrom\t=\tc1@example.com", True),
    ("mx.example;\r\n dkim=pass (2048-bit key) header.d=example.com header.b=ab==", True),
    ("mx.example; spf=pass", True),                                            # בלי מאפיין בכלל — כמו לפני 528
    ("mx.example; spf=pass smtp.mailfrom=c1@דוגמה.example", False),             # דומיין לא-ASCII: תקין, רק לא מתאים
    ("mx.example; dmarc=pass header.from=example.com reason=\"ok then\"", True),
])
def test_legit_shapes_still_work(hdr, ok):
    v = email_auth_verdict(hdr, FROM)
    assert v["verified"] is ok and "malformed" not in v


def test_without_from_domain_behaves_as_before():
    """מסלול ה-bounce קורא בלי דומיין שולח: pass נשאר pass (לא מחמירים בלי מידע)."""
    assert email_auth_verdict('mx.example; spf=pass smtp.mailfrom="x y@attacker.example"')["verified"] is True
    assert email_auth_verdict("mx.example; spf=pass smtp.mailfrom=")["verified"] is True


def test_runtime_is_bounded_on_worst_case_header():
    """השדה מוגבל ל-4000 תווים (EmailIn.auth_results); גם הצורות הגרועות נגמרות מיד."""
    worst = ["(" * 2000 + ")" * 2000, "(" * 4000, '"\\"' * 1333, '"a' * 2000, "= " * 2000, "a=" * 2000]
    t = time.perf_counter()
    for hdr in worst:
        email_auth_verdict(hdr, FROM)
    assert time.perf_counter() - t < 2


# ═══ דרך ה-webhook ═══
@pytest.mark.parametrize("hdr", [
    "mx.example; spf=fail smtp.mailfrom=a\xa0dmarc=pass\xa0@attacker.example",
    FORGED[0], FORGED[2], FORGED[4],
])
def test_forged_paid_claim_is_flagged_and_keeps_bounce_marks(svc, hdr):
    svc.sync()
    h = svc.addr_hash("email", "c1@example.com")
    svc.db.x("INSERT INTO email_bounces(hash, created_at) VALUES(?, '2026-12-01T00:00:00')", (h,))
    out = svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=hdr)
    assert out["email_verified"] is False
    summary = svc.db.one("SELECT owner_summary FROM drafts WHERE id=?", (out["draft_id"],))["owner_summary"] or ""
    assert "לא עבר אימות" in summary
    assert svc.db.one("SELECT 1 FROM email_bounces WHERE hash=?", (h,))


def test_quoted_plain_sender_still_clears_bounce_marks(svc):
    """שומר: הפתיחה של מירכאות פשוטות לא שברה את המסלול התקין."""
    svc.sync()
    h = svc.addr_hash("email", "c1@example.com")
    svc.db.x("INSERT INTO email_bounces(hash, created_at) VALUES(?, '2026-12-01T00:00:00')", (h,))
    out = svc.email_webhook("c1@example.com", "שילמתי", "",
                            auth_results='mx.example; spf=pass smtp.mailfrom="c1@example.com"')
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
    'mx.example; spf=none smtp.mailfrom="x y@evil.example" dmarc=fail',       # fail שנבלע בערך שלפניו
    "mx.example; spf=none smtp.mailfrom=a b@evil.example; dmarc=none",   # תו רווח חריג ⇒ שבורה
])
def test_forged_bounce_with_swallowed_fail_or_odd_space_does_not_block(svc, clock, auth):
    mid = _send_first(svc, clock)
    out = svc.email_webhook(
        "MAILER-DAEMON@evil.example",
        f"Final-Recipient: rfc822; c1@example.com\nStatus: 5.1.1\nOriginal-Message-ID: <{mid}>\n", "hb794",
        subject="Undelivered Mail Returned to Sender", auth_results=auth)
    assert out["bounce"] == "unverified" and out["reason"] == "auth_failed"
    assert not svc.email_bounce_confirmed("c1@example.com")


# ═══ מבקר 530 YYYYYYYYYY: כותרת שנייה שהשולח צירף בעצמו ═══
REAL = "mx.gabi.example; spf=pass smtp.mailfrom=attacker.example; dkim=none; dmarc=none header.from=example.com"
FAKE = "mx.attacker.example; dmarc=pass header.from=example.com"


@pytest.mark.parametrize("hdr", [
    REAL + "\n" + FAKE, FAKE + "\r\n" + REAL,
    # גם כשהספק מחבר את הכותרות בלי שורה חדשה — תוצאות סותרות מבטלות
    REAL + "; dmarc=pass header.from=example.com",
    "mx; spf=fail smtp.mailfrom=example.com; spf=pass smtp.mailfrom=example.com",
    "mx; spf=pass smtp.mailfrom=attacker.example; spf=pass smtp.mailfrom=example.com",   # שתי מעטפות
    "mx; spf=none; spf=pass smtp.mailfrom=example.com",
    "mx; dkim=none; dkim=pass header.d=example.com",
    "mx; dkim=fail header.d=example.com; dkim=pass header.d=example.com",
])
def test_second_or_conflicting_result_is_not_verified(hdr):
    assert email_auth_verdict(hdr, FROM)["verified"] is False


def test_two_servers_are_ambiguous_without_setting_and_resolved_with_it():
    good = "mx.gabi.example; dmarc=pass header.from=example.com"
    relay = "mx.relay.example; spf=fail smtp.mailfrom=example.com"
    both = good + "\n" + relay
    v = email_auth_verdict(both, FROM)
    assert v["verified"] is False and v["ambiguous"] is True
    assert email_auth_verdict(both, FROM, "MX.Gabi.Example")["verified"] is True      # רק הכותרת של השרת שלנו
    assert email_auth_verdict(REAL + "\n" + FAKE, FROM, "mx.gabi.example")["verified"] is False
    assert email_auth_verdict(FAKE, FROM, "mx.gabi.example")["verified"] is False      # אין כותרת של השרת שלנו
    assert email_auth_verdict(FAKE, FROM, "mx.gabi.example")["dmarc"] == "none"


@pytest.mark.parametrize("hdr", [
    "mx; dkim=pass header.d=example.com; dkim=fail header.d=mailer.other.example",   # שתי חתימות, אחת של ספק דיוור
    "mx; spf=pass smtp.helo=mail.host.example; spf=pass smtp.mailfrom=c1@example.com",
    "mx; spf=none; dkim=pass header.d=example.com",
    "mx; dmarc=none; spf=pass smtp.mailfrom=example.com",
    "mx;\r\n spf=pass smtp.mailfrom=example.com;\r\n\tdkim=none",                    # מקופלת = כותרת אחת
    "mx; dmarc=pass header.from=example.com\nmx; dkim=pass header.d=example.com",    # אותו שרת פעמיים
])
def test_legit_multi_result_headers_still_verify(hdr):
    v = email_auth_verdict(hdr, FROM)
    assert v["verified"] is True and "ambiguous" not in v


def test_setting_is_read_and_passed_to_the_webhook(svc, monkeypatch):
    assert svc.s.inbound_authserv_id == ""                       # ברירת מחדל: לא מוגדר
    svc.sync()
    good = "mx.gabi.example; dmarc=pass header.from=example.com\nmx.relay.example; spf=none"
    assert svc.email_webhook("c1@example.com", "שילמתי", "", auth_results=good)["email_verified"] is False
    monkeypatch.setattr(svc, "s", __import__("dataclasses").replace(svc.s, inbound_authserv_id="mx.gabi.example"))
    assert svc.email_webhook("c1@example.com", "שילמתי", "m2", auth_results=good)["email_verified"] is True


def test_setting_is_normalised_from_env():
    from app.config import load_settings
    assert load_settings({"INBOUND_AUTHSERV_ID": " MX.Gabi.Example "}).inbound_authserv_id == "mx.gabi.example"
    assert load_settings({}).inbound_authserv_id == ""
