"""כתובות ה-push של ספקי ה-SMS (019 + InforU) — מקור אחד לשירות ולכלי של יום ההשקה (scripts/sms_push_setup.py).

019 מגדירים push_url **לכל סוג בנפרד**, ובגוף אין type ⇒ הסוג יושב ב-URL (`&type=dlr|incoming_sms|blacklist`).
InforU שולח DLR רק לכתובת שבבקשה (`DeliveryNotificationUrl`), והיא נבנית כאן.
המפתח מקודד ב-URL: מפתח עם `+`/`&`/`#` היה שובר את הכתובת בשקט ⇒ כל ה-push-ים נדחים ב-403 (גבי חיבורים).
טהור: בלי רשת, בלי DB.
"""
from __future__ import annotations

from urllib.parse import urlencode, urlsplit

TYPES_019 = ("dlr", "incoming_sms", "blacklist")
MIN_KEY_LEN = 24
_PLACEHOLDER_HOSTS = ("gabi.example", "example.com", "example.org", "localhost", "127.0.0.1")


def _q(**params: str) -> str:
    return urlencode(params, safe="")


def push_urls_019(base: str, key: str) -> dict[str, str]:
    """URL לכל סוג push של 019 (להדבקה בממשק 019 / ב-push_url של ה-API)."""
    b = base.rstrip("/")
    return {t: f"{b}/webhooks/sms/019?{_q(k=key, type=t)}" for t in TYPES_019}


def inforu_dlr_url(base: str, key: str) -> str:
    """DeliveryNotificationUrl ל-InforU; ריק בלי מפתח (ה-webhook סגור ⇒ אין טעם לשלוח כתובת)."""
    return f"{base.rstrip('/')}/webhooks/sms/inforu?{_q(k=key)}" if key else ""


def mask(url: str, key: str) -> str:
    """אותו URL עם המפתח מוסתר — להדפסה ליומן/צילום מסך."""
    if not key:
        return url
    from urllib.parse import quote
    return url.replace(quote(key, safe=""), "***")


def check(base: str, key: str) -> list[str]:
    """בעיות שימנעו מה-push להגיע בפועל (ריק = תקין). בעברית, לבעל העסק/למאיר."""
    out: list[str] = []
    u = urlsplit(base or "")
    if u.scheme != "https":
        out.append("PUBLIC_BASE_URL חייב להתחיל ב-https:// (הספקים לא שולחים לכתובת לא מוצפנת)")
    host = (u.hostname or "").lower()
    if not host or any(host == h or host.endswith("." + h) for h in _PLACEHOLDER_HOSTS):
        out.append(f"PUBLIC_BASE_URL הוא כתובת דוגמה/מקומית ({host or 'ריק'}) — הספק לא יגיע אליה")
    if u.query or u.fragment:
        out.append("PUBLIC_BASE_URL בלי ? או # (רק כתובת בסיס)")
    if not key:
        out.append("SMS_WEBHOOK_KEY ריק ⇒ ה-webhook סגור (403) ואין DLR מ-InforU")
    elif len(key) < MIN_KEY_LEN:
        out.append(f"SMS_WEBHOOK_KEY קצר מ-{MIN_KEY_LEN} תווים — קל לנחש")
    return out
