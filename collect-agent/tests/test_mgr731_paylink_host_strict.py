"""מנהל 731 (מבקר 479 · OOOOOOOOO): שער הדומיינים של קישור התשלום מאשר רק כתובת ש-urlparse ודפדפן
(WHATWG URL) קוראים אותו דבר. `\\` / רווח / תו בקרה בכל מקום בכתובת, או hostname שאינו תוויות ASCII
רגילות ⇒ לא מאושר. כתובות רגילות של הספקים — ללא שינוי.
"""
from __future__ import annotations

import dataclasses

import pytest

from app import settings_api
from app.paylinks import DEFAULT_ALLOWED, domain_allowed, resolve

BAD = [
    "https://evil.com\\.greeninvoice.co.il/",
    "https://evil.com\\@pay.greeninvoice.co.il/x",
    "https://evil.com\\\\.morning.co/pay",
    "https:\\\\evil.com\\.greeninvoice.co.il",
    "https://evil.com\t.greeninvoice.co.il/",          # דפדפן מסיר tab ⇒ evil.com.greeninvoice… — לא מסתכנים
    "https://evil.com\n.greeninvoice.co.il/",
    "https://evil.com\r\n.greeninvoice.co.il/",
    "https://pay.greeninvoice.co.il/x\\..\\y",          # `\\` בנתיב — דפדפן הופך ל-/
    "https://pay.greeninvoice.co.il/a b",
    " https://pay.greeninvoice.co.il/x",
    "https://pay.greeninvoice.co.il/x\x00",
    "https://pay.greeninvoice.co.il/x\x7f",
    "https://pay.greeninvoice.co.il/x ",
    "https://evil.com%5c.greeninvoice.co.il/",          # % ב-host — דפדפן דוחה / מפענח
    "https://evil.com%2f.greeninvoice.co.il/",
    "https://evil.com_.greeninvoice.co.il/",
    "https://evil.com;.greeninvoice.co.il/",
    "https://evil.com,.greeninvoice.co.il/",
    "https://evil.com。greeninvoice.co.il/",        # נקודה אידיאוגרפית — דפדפן ממפה ל-«.»
    "https://еvil.greeninvoice.co.il/",            # е קירילית
    "https://-x.greeninvoice.co.il/",
    "https://x-.greeninvoice.co.il/",
    "https://.greeninvoice.co.il/",
    "https://a..greeninvoice.co.il/",
    "https://greeninvoice.co.il./",
    "https://[::1].greeninvoice.co.il/",
    "https://pay.greeninvoice.co.il:99999/x",
    "https://pay.greeninvoice.co.il:abc/x",
    "https://" + "a" * 64 + ".greeninvoice.co.il/",
    "https://" + ".".join(["a" * 60] * 5) + ".greeninvoice.co.il/",
]

GOOD = [
    "https://greeninvoice.co.il/pay",
    "https://pay.greeninvoice.co.il/x?y=1#z",
    "https://PAY.GreenInvoice.co.il/x",
    "https://mrng.to.morning.co/abc",
    "https://app-2.morning.co:443/pay/ABC_def-1.2~3?invoice=1001&a=%D7%90",
    "https://www.morning.co",
]


@pytest.mark.parametrize("url", BAD)
def test_url_browser_reads_differently_is_refused(url):
    assert not domain_allowed(url, DEFAULT_ALLOWED)
    assert resolve(doc_link=url, static_link="", number="1001", allowed=DEFAULT_ALLOWED) is None
    assert resolve(doc_link="", static_link=url, number="1001", allowed=DEFAULT_ALLOWED) is None


@pytest.mark.parametrize("url", GOOD)
def test_ordinary_provider_links_unchanged(url):
    assert domain_allowed(url, DEFAULT_ALLOWED)
    assert resolve(doc_link=url, static_link="", number="1001", allowed=DEFAULT_ALLOWED) == url


def test_non_string_is_refused_not_raised():
    for v in (None, 5, b"https://greeninvoice.co.il/"):
        assert not domain_allowed(v, DEFAULT_ALLOWED)


def test_bad_doc_link_falls_back_to_static():
    got = resolve(doc_link="https://evil.com\\.greeninvoice.co.il/", number="7",
                  static_link="https://pay.greeninvoice.co.il/b", allowed=DEFAULT_ALLOWED)
    assert got == "https://pay.greeninvoice.co.il/b?invoice=7"


def test_settings_save_refuses_backslash_link(svc):
    s = svc.s
    data = settings_api.SettingsIn(payment_link="https://evil.com\\.greeninvoice.co.il/")
    with pytest.raises(ValueError):
        settings_api.apply(s, data)
    ok = settings_api.SettingsIn(payment_link="https://pay.greeninvoice.co.il/biz")
    new, changed = settings_api.apply(dataclasses.replace(s), ok)
    assert new.payment_link == "https://pay.greeninvoice.co.il/biz" and "payment_link" in changed
