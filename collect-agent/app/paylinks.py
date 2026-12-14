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


# מנהל 732 (ℹ️ של 731): הרשימה עצמה (PAYMENT_DOMAINS) לא נבדקה. «co.il» / «il» ברשימה ⇒ כל אתר
# בסיומת co.il מאושר כקישור תשלום (נמדד); ערך עם סכמת https בתחילתו, «*.greeninvoice.co.il»,
# «.co.il», דומיין עם נקודה בסוף / נתיב / `;` ⇒ אף קישור לא מתאים ⇒ כל התזכורות נחסמות בלי הסבר.
# סיומת ציבורית = שם שכל אחד יכול לרשום תחתיו אתר. אין כאן רשימת PSL מלאה (אין תלות חדשה) —
# רק הדפוסים הנפוצים: רמה שנייה של מדינה (co.il, org.il, co.uk, com.au …) ופלטפורמות אירוח.
_IL_SECOND_LEVEL = frozenset({"co", "org", "net", "ac", "gov", "muni", "k12", "idf"})
_CC_SECOND_LEVEL = frozenset({"co", "com", "org", "net", "ac", "gov", "edu", "mil", "or", "ne", "go"})
_HOSTING_SUFFIXES = frozenset({
    "github.io", "gitlab.io", "herokuapp.com", "web.app", "firebaseapp.com", "pages.dev",
    "workers.dev", "vercel.app", "netlify.app", "blogspot.com", "wixsite.com", "appspot.com",
    "azurewebsites.net", "cloudfront.net", "amazonaws.com", "onrender.com", "glitch.me",
    "ngrok.io", "ngrok.app", "ngrok-free.app", "replit.app", "repl.co", "surge.sh", "weebly.com",
    "wordpress.com", "sites.google.com", "godaddysites.com", "square.site", "myshopify.com",
})


def is_public_suffix(domain: str) -> bool:
    """שם שאסור לאשר כדומיין תשלום כי אינו שייך לספק אחד (לא ממצה — ראו ההערה למעלה)."""
    labels = domain.split(".")
    if len(labels) < 2 or domain in _HOSTING_SUFFIXES:
        return True
    if len(labels) == 2 and len(labels[1]) == 2:      # xx.il / xx.uk …
        return labels[0] in (_IL_SECOND_LEVEL if labels[1] == "il" else _CC_SECOND_LEVEL)
    return False


def domain_entry_error(entry: object) -> str | None:
    """למה ערך ברשימת הדומיינים המאושרים פסול; None ⇒ תקין. הערך חייב להיות שם דומיין בלבד,
    באותיות קטנות, בדיוק כפי שהשער משווה אותו (`host == d or host.endswith("." + d)`)."""
    if not isinstance(entry, str) or not entry:
        return "ערך ריק / לא מחרוזת"
    if "://" in entry or "/" in entry:
        return "רק שם דומיין, בלי https:// ובלי נתיב"
    if entry.startswith(("*", ".")) or entry.endswith("."):
        return "בלי כוכבית ובלי נקודה בהתחלה / בסוף — תת-דומיינים מאושרים ממילא"
    if not _HOST_RX.match(entry):
        return "שם דומיין לא תקין (אותיות לטיניות קטנות, ספרות, מקף ונקודה; פסיק מפריד בין ערכים)"
    if is_public_suffix(entry):
        return "סיומת ציבורית — מאשרת כל אתר שנרשם תחתיה; צריך את הדומיין של ספק התשלום עצמו"
    return None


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
    # מנהל 732: ערך פסול ברשימה (סיומת ציבורית וכד') לא מאשר כלום גם אם עקף את הבדיקה בטעינה
    return any(domain_entry_error(d) is None and (host == d or host.endswith("." + d))
               for d in allowed)


def with_invoice_param(url: str, number: str) -> str:
    # critic סבב 47: מספר ריק (נוקה בהפעלה 116) ⇒ בלי `invoice=` ריק — העמוד הכללי של העסק
    # מבקר 571 (TTTTTTTTTTTT): `invoice=` קבוע שהועתק לקישור העסק (מעמוד של חשבונית אחת) ⇒ היה נשמר לכל לקוח
    # (setdefault) ⇒ הלקוח הגיע למסמך של לקוח אחר. עכשיו: `invoice` הקיים מוסר תמיד ומוחלף במספר של הלקוח (או לא
    # מוחלף כשהמספר מוסתר); שאר הפרמטרים של העסק נשמרים כמו שהם — כולל כפולים וריקים (היה: dict ⇒ נמחקו).
    u = urlparse(url)
    pairs = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if k.lower() != "invoice"]
    if len(pairs) == len(parse_qsl(u.query, keep_blank_values=True)) and not (number or "").strip():
        return url
    if (number or "").strip():
        pairs.append(("invoice", number))
    return urlunparse(u._replace(query=urlencode(pairs)))


def resolve(*, doc_link: str, static_link: str, number: str,
            allowed: tuple[str, ...]) -> str | None:
    if doc_link and domain_allowed(doc_link, allowed):
        return doc_link
    if static_link and domain_allowed(static_link, allowed):
        return with_invoice_param(static_link, number)
    return None
