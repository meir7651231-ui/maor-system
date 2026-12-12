"""מנהל 732 (ℹ️ של 731): רשימת הדומיינים המאושרים לקישור תשלום (PAYMENT_DOMAINS) נבדקת בעצמה.

נמדד לפני התיקון: «co.il» / «il» ברשימה ⇒ https://evil.co.il אושר כקישור תשלום;
«https://greeninvoice.co.il», «*.greeninvoice.co.il», «.co.il», נקודה בסוף, נתיב, `;` ⇒ נטען בלי
שגיאה ואף קישור לא התאים ⇒ כל התזכורות נחסמות ב-no_payment_link בלי הסבר.
"""
import dataclasses

import pytest

from app import paylinks
from app.config import PAYMENT_PROVIDERS, SafetyError, Settings, load_settings

BAD = [
    "co.il", "org.il", "net.il", "ac.il", "gov.il", "muni.il", "co.uk", "com.au", "org.uk",   # סיומות ציבוריות
    "il", "com", "example",                                                                  # תווית אחת
    "web.app", "github.io", "herokuapp.com", "pages.dev", "wixsite.com",                      # אירוח
    ".co.il", ".greeninvoice.co.il", "*.greeninvoice.co.il", "greeninvoice.co.il.",           # נקודה / כוכבית
    "https://greeninvoice.co.il", "http://morning.co", "greeninvoice.co.il/pay", "//morning.co",
    "greeninvoice.co.il;morning.co", "greeninvoice.co.il morning.co", "גבי.co.il",
    "green_invoice.co.il", "greeninvoice.co.il:443", "user@morning.co", "-bad.co.il", "a..co.il",
]
GOOD = ["greeninvoice.co.il", "morning.co", "pay.example", "meshulam.co.il", "bitpay.co.il",
        "pay.my-business.co.il", "xn--4dbrk0ce.co.il", "secure.payments.example.com", "bit.ly"]


@pytest.mark.parametrize("entry", BAD)
def test_bad_entry_fails_loudly_at_load(entry):
    with pytest.raises(SafetyError) as e:
        load_settings({"PAYMENT_DOMAINS": entry})
    assert "PAYMENT_DOMAINS" in str(e.value)


@pytest.mark.parametrize("entry", BAD)
def test_bad_entry_never_allows_a_link_even_if_it_bypassed_load(entry):
    for url in ("https://evil.co.il/pay", "https://evil.web.app/", "https://app.greeninvoice.co.il/p",
                "https://x.github.io/", "https://evil.co.uk/", "https://a.example/"):
        assert paylinks.domain_allowed(url, (entry,)) is False


@pytest.mark.parametrize("entry", GOOD)
def test_good_entry_loads_and_matches_itself_and_subdomains(entry):
    s = load_settings({"PAYMENT_DOMAINS": entry})
    assert s.allowed_payment_domains == (entry,)
    assert paylinks.domain_allowed(f"https://{entry}/pay", (entry,))
    assert paylinks.domain_allowed(f"https://app.{entry}/pay", (entry,))
    assert not paylinks.domain_allowed(f"https://evil-{entry}/pay", (entry,))


def test_one_bad_entry_among_good_ones_still_stops_the_load():
    with pytest.raises(SafetyError) as e:
        load_settings({"PAYMENT_DOMAINS": "greeninvoice.co.il, co.il"})
    assert "'co.il'" in str(e.value)


def test_env_value_is_normalised_case_spaces_and_empty_items():
    s = load_settings({"PAYMENT_DOMAINS": " Greeninvoice.CO.IL , ,Morning.co,"})
    assert s.payment_domains == ("greeninvoice.co.il", "morning.co")


def test_empty_list_falls_back_to_provider_defaults_unchanged():
    s = load_settings({})
    assert s.payment_domains == ()
    assert s.allowed_payment_domains == PAYMENT_PROVIDERS["greeninvoice"]["domains"]


def test_every_built_in_provider_domain_is_valid():
    for key, p in PAYMENT_PROVIDERS.items():
        for d in p["domains"]:
            assert paylinks.domain_entry_error(d) is None, (key, d)
    for d in paylinks.DEFAULT_ALLOWED:
        assert paylinks.domain_entry_error(d) is None


def test_direct_construction_and_replace_are_validated_too():
    with pytest.raises(SafetyError):
        Settings(payment_domains=("co.il",))
    with pytest.raises(SafetyError):                       # אותיות גדולות לא ישוו לעולם ל-host
        Settings(payment_domains=("Greeninvoice.co.il",))
    with pytest.raises(SafetyError):
        dataclasses.replace(load_settings({}), payment_domains=("https://morning.co",))


@pytest.mark.parametrize("entry", [None, 7, b"morning.co", ("morning.co",), ""])
def test_non_string_entry_is_an_error_not_an_exception(entry):
    assert paylinks.domain_entry_error(entry)
    assert paylinks.domain_allowed("https://morning.co/x", (entry,)) is False


def test_public_suffix_is_narrow_real_two_letter_tld_domains_pass():
    for d in ("morning.co", "bit.ly", "example.io", "pay.co.il", "shop.org.il"):
        assert not paylinks.is_public_suffix(d), d
    for d in ("co.il", "com.br", "web.app", "il"):
        assert paylinks.is_public_suffix(d), d
