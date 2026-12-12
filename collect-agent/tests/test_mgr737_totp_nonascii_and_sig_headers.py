"""מנהל 737 (מבקר 483 SSSSSSSSS): קוד TOTP בספרות שאינן ASCII — לא 500, לא אורקל-סיסמה, והכשלון נספר.

הבאג: `str.isdigit` קיבל «١٢٣٤٥٦» / «۱۲۳۴۵۶» / «１２３４５６» / «²», ו-`hmac.compare_digest` על str לא-ASCII זרק
TypeError ⇒ סיסמה נכונה + קוד כזה ⇒ 500 (סיסמה שגויה ⇒ 401), בלי ספירת כשלון. התיקון: ספרה עשרונית (Nd) מנורמלת
ל-ASCII; כל השאר ⇒ None. אותה משפחה נסגרה ב-`security.verify_webhook` / `verify_twilio` (כותרת חתימה לא-ASCII)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import security, totp
from app.main import create_app
from app.secretbox import generate_key
from app.users import Users
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"
SECRET = "JBSWY3DPEHPK3PXP"
TS = 1_800_000_000.0
SCRIPTS = {"arabic": 0x0660, "persian": 0x06F0, "fullwidth": 0xFF10, "devanagari": 0x0966}


def _in_script(code: str, base: int) -> str:
    return "".join(chr(base + int(ch)) for ch in code)


@pytest.mark.parametrize("base", SCRIPTS.values(), ids=SCRIPTS.keys())
def test_correct_code_in_other_script_is_accepted(base):
    good = totp.code_at(SECRET, TS)
    assert totp.verify(SECRET, _in_script(good, base), TS) == int(TS // totp.STEP)


@pytest.mark.parametrize("base", SCRIPTS.values(), ids=SCRIPTS.keys())
def test_wrong_code_in_other_script_is_none(base):
    good = totp.code_at(SECRET, TS)
    wrong = f"{(int(good) + 1) % 10**6:06d}"
    if wrong in {totp.code_at(SECRET, TS + d) for d in (-30, 0, 30)}:
        pytest.skip("התנגשות נדירה בחלון")
    assert totp.verify(SECRET, _in_script(wrong, base), TS) is None


@pytest.mark.parametrize("code", ["²²²²²²", "12345²", "①②③④⑤⑥", "12345", "1234567", "12345a", "12 34 5",
                                  "", "½12345", "12345٠٠", "-12345", "+12345", "1e5000"])
def test_non_decimal_or_wrong_length_is_none_not_error(code):
    assert totp.verify(SECRET, code, TS) is None


@pytest.mark.parametrize("code", [None, 123456, 12.5, b"123456", ["1"], {"a": 1}])
def test_non_string_code_is_none_not_error(code):
    assert totp.verify(SECRET, code, TS) is None


def test_spaces_still_tolerated_and_replay_still_rejected():
    good = totp.code_at(SECRET, TS)
    c = totp.verify(SECRET, f" {good[:3]} {good[3:]} ", TS)
    assert c == int(TS // totp.STEP)
    assert totp.verify(SECRET, _in_script(good, 0x0660), TS, last_counter=c) is None


def test_mixed_scripts_normalize_to_same_code():
    good = totp.code_at(SECRET, TS)
    mixed = good[:3] + _in_script(good[3:], 0x06F0)
    assert totp.verify(SECRET, mixed, TS) == int(TS // totp.STEP)


def _users(svc, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    us = Users(svc.db, svc.clock)
    made = us.create("staff@s.example", "עובד", PW)
    return us, made["totp_secret"]


def test_failed_non_ascii_code_is_counted_and_locks(svc, monkeypatch):
    us, _ = _users(svc, monkeypatch)
    for _ in range(3):
        assert us.login("staff@s.example", PW, "١٢٣٤٥٦", ip="1.2.3.4") is None
    assert svc.db.one("SELECT fails FROM users WHERE email=?", ("staff@s.example",))["fails"] == 3
    ll = svc.db.one("SELECT * FROM login_locks WHERE ip=?", ("1.2.3.4",))
    assert ll is not None and ll["fails"] == 3


def test_login_with_correct_code_in_arabic_digits_succeeds(svc, monkeypatch):
    us, sec = _users(svc, monkeypatch)
    good = totp.code_at(sec, us._now().timestamp())
    tok = us.login("staff@s.example", PW, _in_script(good, 0x0660), ip="1.2.3.4")
    assert tok and us.actor(tok) is not None
    # אותו קוד (בכתב אחר) לא נכנס שוב — חד-פעמי
    assert us.login("staff@s.example", PW, _in_script(good, 0xFF10), ip="1.2.3.4") is None


def test_reauth_non_ascii_wrong_code_is_false_not_error(svc, monkeypatch):
    us, sec = _users(svc, monkeypatch)
    tok = us.login("staff@s.example", PW, totp.code_at(sec, us._now().timestamp()), ip="1.2.3.4")
    assert tok
    assert us.reauth(tok, PW, "۱۲۳۴۵۶", ip="1.2.3.4") is False
    assert svc.db.one("SELECT fails FROM users WHERE email=?", ("staff@s.example",))["fails"] == 1


@pytest.mark.parametrize("code", ["١٢٣٤٥٦", "²²²²²²", "①②③④⑤⑥"])
def test_http_login_same_status_for_right_and_wrong_password(svc, monkeypatch, code):
    _users(svc, monkeypatch)
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    good = api.post("/auth/login", json={"email": "staff@s.example", "password": PW, "code": code})
    bad = api.post("/auth/login", json={"email": "staff@s.example", "password": PW + "x", "code": code})
    assert good.status_code == bad.status_code == 401
    assert good.json() == bad.json()


@pytest.mark.parametrize("sig", ["é", "חתימה", "abcÿ", "١٢٣"])
def test_webhook_signature_non_ascii_is_rejected_not_error(sig):
    assert security.verify_webhook("s" * 32, "1000", sig, b"{}", now=1000.0) is False
    assert security.verify_twilio("tok", "https://x.example/sms", {"a": "b"}, sig) is False


def test_webhook_signature_valid_still_passes():
    good = security.sign_webhook("s" * 32, 1000, b"{}")
    assert security.verify_webhook("s" * 32, "1000", f" {good} ", b"{}", now=1000.0) is True
    tw = security.twilio_signature("tok", "https://x.example/sms", {"a": "b"})
    assert security.verify_twilio("tok", "https://x.example/sms", {"a": "b"}, tw) is True
