"""קישורי תשלום. כל תזכורת חייבת לכלול קישור — ורק מדומיין מזוהה (סכנת פישינג ב-SMS).

סדר עדיפויות: קישור תשלום של המסמך מחשבונית ירוקה (אם הוחזר/נוצר) ⇒ קישור קבוע של העסק
עם פרמטר חשבונית ⇒ אין קישור ⇒ התזכורת נחסמת (`no_payment_link`) עד שבעל העסק מגדיר.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

DEFAULT_ALLOWED = ("greeninvoice.co.il", "morning.co")


# מבקר 479 (OOOOOOOOO): `urlparse` ודפדפן (WHATWG URL) לא מסכימים על כל כתובת.
# «evil.example\.greeninvoice.co.il» (אחרי https) ⇒ ב-urlparse ה-`\` נשאר בתוך ה-hostname
# (⇒ «מסתיים ב-.greeninvoice.co.il»), בדפדפן הוא מפריד-נתיב ⇒ host = evil.example.
# לכן השער מחמיר: רק כתובת ששני המנתחים קוראים אותו דבר — בלי `\`, בלי רווחים / תווי בקרה
# (דפדפן מסיר tab / שורה חדשה מאמצע הכתובת), ו-hostname של תוויות ASCII רגילות בלבד.
_UNSAFE_URL_CHARS = re.compile(r"[\\\x00-\x20\x7f-\x9f\u2028\u2029]")
_HOST_RX = re.compile(r"(?=.{1,253}\Z)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
                      r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+\Z")


def domain_allowed(url: str, allowed: tuple[str, ...]) -> bool:
    if not isinstance(url, str) or _UNSAFE_URL_CHARS.search(url):
        return False
    try:
        u = urlparse(url)
        _ = u.port                   # פורט לא תקין ⇒ ValueError
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or u.username or u.password:
        return False
    if not _HOST_RX.match(host):
        return False
    return any(host == d or host.endswith("." + d) for d in allowed)


def with_invoice_param(url: str, number: str) -> str:
    # critic סבב 47: מספר ריק (נוקה בהפעלה 116) ⇒ בלי `invoice=` ריק — העמוד הכללי של העסק
    if not (number or "").strip():
        return url
    u = urlparse(url)
    q = dict(parse_qsl(u.query))
    q.setdefault("invoice", number)
    return urlunparse(u._replace(query=urlencode(q)))


def resolve(*, doc_link: str, static_link: str, number: str,
            allowed: tuple[str, ...]) -> str | None:
    if doc_link and domain_allowed(doc_link, allowed):
        return doc_link
    if static_link and domain_allowed(static_link, allowed):
        return with_invoice_param(static_link, number)
    return None
