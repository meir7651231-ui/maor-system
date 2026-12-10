"""מנהל 733 (מבקר 480, PPPPPPPPP): דומיין חשוף בשם העסק מזוהה לפי כל סיומות IANA, לא לפי רשימה חלקית.

נמדד לפני התיקון: «פיצה noga.live» / «.club» / «.pro» / «pay.page» / «.vip» / «.tech» / «.space» / «.ws»
התקבלו כשם העסק — השם פותח כל SMS, והטלפון הופך אותו לקישור לחיץ זר בתזכורת.
"""
import pytest

from app import compliance
from app.settings_api import SettingsIn
from app.tlds import IANA_TLDS, IANA_VERSION

BLOCKED = [
    "פיצה noga.live", "noga.club", "סטודיו noga.pro", "pay.page", "noga.vip", "noga.tech", "noga.space",
    "noga.ws", "NOGA.LIVE", "Noga.Studio", "shop.noga.agency", "noga.live.foo", "24.photos",
    "my-shop.boutique", "(noga.fit)", "noga.live!", "נועה - noga.yoga", "noga.com", "noga.co.il", "x.co",
    # צורה שנראית כמו ראשי תיבות אבל הטלפון קורא כדומיין (group / design / art הן סיומות IANA)
    "A.B.Group", "Y.M.Design", "Dr.Art",
]
ALLOWED = [
    "סטודיו נועה", "א.ב. שירותים", "י.מ. עיצובים בע\"מ", "Dr.Cohen", "St.Tropez", "Mr.Fix", "J.R. Design",
    "A.B. Group", "Studio 2.0", "קפה 24.7", "Cafe No.1", "U.S.A", "v1.2.3", "3.14", "Noga Live",
    "Noga Studio", "e.g. shop", "נועה@", "ד\"ר כהן - מרפאת שיניים",
]


@pytest.mark.parametrize("name", BLOCKED)
def test_bare_domain_with_any_iana_suffix_is_a_foreign_link(name):
    assert "foreign_link" in compliance.business_name_evasions(name)
    with pytest.raises(ValueError):
        SettingsIn(business_name=name)


@pytest.mark.parametrize("name", ALLOWED)
def test_ordinary_names_with_dots_are_not_domains(name):
    assert "foreign_link" not in compliance.business_name_evasions(name)


def test_iana_list_is_sane():
    assert IANA_VERSION.isdigit() and len(IANA_VERSION) == 10
    assert 1200 < len(IANA_TLDS) < 1600
    assert {"com", "il", "live", "club", "pro", "page", "vip", "tech", "space", "ws", "top"} <= IANA_TLDS
    assert all(t == t.lower() and t.isascii() and not t.startswith("xn--") for t in IANA_TLDS)
    assert not {"cohen", "tropez", "fix", "example", "local", "localhost"} & IANA_TLDS


def test_every_suffix_of_the_old_closed_list_is_still_caught():
    for tld in ("co.il", "org.il", "com", "net", "org", "info", "io", "me", "ly", "il", "co", "biz", "app",
                "xyz", "link", "site", "online", "shop", "store", "to", "gl", "cc", "tv", "ai", "dev", "us",
                "uk", "ru", "de"):
        assert compliance.has_bare_domain(f"noga.{tld}"), tld


def test_has_bare_domain_handles_empty_and_email_like_text():
    assert not compliance.has_bare_domain("")
    assert not compliance.has_bare_domain(None)
    assert not compliance.has_bare_domain("a@noga.live")      # כתובת מייל — נבדקת במקום אחר, לא כאן
