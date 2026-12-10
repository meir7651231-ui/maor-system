"""מבקר 479 · OOOOOOOOO — לוכסן-הפוך עוקף את רשימת הדומיינים של קישור התשלום.

`paylinks.domain_allowed` (שער האנטי-פישינג: «רק מדומיין מזוהה» — וגם `settings_api` בשמירת
payment_link) נשען על `urllib.parse.urlparse`, שרואה ב-«https://evil.com\\.greeninvoice.co.il/»
hostname = «evil.com\\.greeninvoice.co.il» ⇒ «מסתיים ב-.greeninvoice.co.il» ⇒ True.
דפדפן (WHATWG URL) מפרש את `\\` כמפריד-נתיב בסכמת https ⇒ host = evil.com,
path = /.greeninvoice.co.il/ — הקישור ב-SMS / בדף /p מוביל לאתר זר.
הצפוי: כתובת עם `\\` (או כל תו שדפדפן מפרש אחרת) ⇒ לא מאושרת.
"""

import pytest

from app.paylinks import DEFAULT_ALLOWED, domain_allowed, resolve


@pytest.mark.xfail(strict=True, reason="מבקר 479 OOOOOOOOO — \\ עוקף את רשימת הדומיינים")
@pytest.mark.parametrize(
    "url",
    [
        "https://evil.com\\.greeninvoice.co.il/",
        "https://evil.com\\.morning.co/pay",
    ],
)
def test_backslash_host_not_allowed(url):
    assert not domain_allowed(url, DEFAULT_ALLOWED)
    assert resolve(doc_link="", static_link=url, number="1001", allowed=DEFAULT_ALLOWED) is None
