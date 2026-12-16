"""טיפוסים ומעקות משותפים לכל ה-adapters. טהור, בלי רשת."""
from __future__ import annotations

import base64
import json
import re
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any
from urllib.parse import parse_qsl
from zoneinfo import ZoneInfo

import httpx

from ..config import SafetyError

SECRET_HEADERS = {"authorization", "x-api-key", "api-key", "x-auth-token"}
SECRET_KEYS = re.compile(r"^(sid|pass)$|secret|token|password|api_?key", re.IGNORECASE)
REDACTED = "***"


def jstr(v: Any, *, strip: bool = False) -> str:
    """ערך מ-JSON/CSV חיצוני ⇒ מחרוזת, כש-null ⇒ "" (לא "None").
    הפעלות 107/108: `str(None)` יצר מפתחות משותפים ("None", "rivhit:None:1:None") ⇒ מיזוג לקוחות
    ומסמכים. נאכף ב-tests/test_no_bare_str_get.py: אסור `str(x.get(...))` חשוף."""
    if v is None:
        return ""
    s = str(v)
    return s.strip() if strip else s


_THOUSANDS = re.compile(r"^[+-]?\d{1,3}(,\d{3})+(\.\d+)?$")
_INVISIBLE = ("\u20aa", " ", "\u00a0", "\u202f", "\u200f", "\u200e")


_NO_ID = ("", "0", "0.0", "none", "null", "-")


_TRUE_FLAGS = ("1", "true", "yes", "y", "t", "on")


def flag_true(v: Any) -> bool:
    """מבקרים 565/566: דגל מספק (bool / 0/1 / "0"/"1" / "false"/"true") — "0" / "false" אינם אמת (PHP)."""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v == 1
    return isinstance(v, str) and v.strip().lower() in _TRUE_FLAGS


def ext_id(v: Any) -> str:
    """מבקר 567 PPPPPPPPPPPP: מזהה לקוח מהמקור ⇒ מחרוזת, או "" כשאין מזהה אמיתי. 0 / "0" / "0.0" / ריק / null
    = «לקוח מזדמן» בהנהלת חשבונות — **אין** מזהה (אחרת כל הלקוחות המזדמנים מתמזגים ל-`<prefix>0`: שמות נדרסים
    ותזכורת מאוחדת חושפת חוב של אחד לשני). bool ⇒ אין מזהה."""
    if v is None or isinstance(v, bool):
        return ""
    s = jstr(v, strip=True)
    return "" if s.lower() in _NO_ID else s


def parse_amount_agorot(v: Any, *, max_agorot: int = 10_000_000_000) -> int:
    """סכום מקלט חיצוני (JSON של מערכת החשבוניות / תא CSV) ⇒ אגורות, עיגול חצי-למעלה, בלי float.
    מקור יחיד לשני הנתיבים (הפעלה 111). פסיק מותר **רק** כמפריד אלפים תקין ("1,200" / "12,345.67");
    פסיק כנקודה עשרונית ("1200,50", "12,5"), פורמט אירופאי ("1.200,50"), קבוצות שגויות ("1,2,3"),
    NaN/Infinity, טקסט, או מעל התקרה ⇒ ValueError. לא מנחשים: סכום שגוי בתזכורת גרוע מדילוג."""
    from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

    if isinstance(v, bool):
        raise ValueError(f"סכום לא תקין: {v!r}")
    t = str(v if v is not None else 0)
    for ch in _INVISIBLE:
        t = t.replace(ch, "")
    t = t.strip()
    if "," in t:
        if not _THOUSANDS.match(t):
            raise ValueError(f"סכום לא תקין: {v!r}")
        t = t.replace(",", "")
    t = t or "0"
    try:
        d = Decimal(t)
    except InvalidOperation:
        raise ValueError(f"סכום לא תקין: {v!r}") from None
    if not d.is_finite():
        raise ValueError(f"סכום לא תקין: {v!r}")
    # מבקר 454 (OOOOOOOO): מעריך ענק («1e400», «1E+999999999» — Excel / הקלדה) עובר את Decimal() ואת is_finite, אבל
    # quantize זורק InvalidOperation (ArithmeticError, לא ValueError) ⇒ כל ייבוא ה-CSV נפל ב-500 במקום שהשורה תידחה.
    try:
        out = int((d * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except ArithmeticError:
        raise ValueError(f"סכום לא סביר: {v!r}") from None
    if abs(out) > max_agorot:
        raise ValueError(f"סכום לא סביר: {v!r}")
    return out


_CURRENCY_ALIASES = {
    "ILS": "ILS", "NIS": "ILS", "₪": "ILS", "ש\"ח": "ILS", "ש״ח": "ILS", "שח": "ILS", "שקל": "ILS",
    "שקלים": "ILS", "ש'ח": "ILS", "ש׳ח": "ILS",
    "USD": "USD", "$": "USD", "US$": "USD", "דולר": "USD", "דולרים": "USD",
    "EUR": "EUR", "€": "EUR", "אירו": "EUR", "יורו": "EUR",
    "GBP": "GBP", "£": "GBP", "ליש\"ט": "GBP",
}
_ISO_CODE = re.compile(r"^[A-Z]{3}$")
# מנהל 568 (מבקר 364 · BBBB): «XYZ» מה-API התאים לתבנית 3 האותיות ⇒ «ע"ס XYZ 1,200» ב-SMS לחייב.
# עכשיו רק קודי ISO 4217 פעילים (מטבעות מדינה). קודי X (מתכות, XTS בדיקה, XXX «אין מטבע») ושאר
# 3 אותיות שאינן מטבע ⇒ ValueError (CSV: שורה נדחית · API: מסמך פגום + כרטיס לבעל העסק).
_ISO_4217 = frozenset("""
AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BHD BIF BMD BND BOB BRL BSD BTN BWP BYN BZD
CAD CDF CHF CLP CNY COP CRC CUP CVE CZK DJF DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD
GNF GTQ GYD HKD HNL HTG HUF IDR ILS INR IQD IRR ISK JMD JOD JPY KES KGS KHR KMF KPW KRW KWD KYD KZT
LAK LBP LKR LRD LSL LYD MAD MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK MXN MYR MZN NAD NGN NIO NOK NPR
NZD OMR PAB PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP
STN SVC SYP SZL THB TJS TMT TND TOP TRY TTD TWD TZS UAH UGX USD UYU UZS VES VND VUV WST XAF XCD XOF
XPF YER ZAR ZMW ZWL
""".split())


def parse_currency(v: Any) -> str:
    """מטבע מקלט חיצוני (JSON / תא CSV) ⇒ קוד ISO אחד. ריק/null ⇒ ILS (ברירת המחדל של כל המקורות).
    הפעלה 113: ה-CSV שמר את התא כמו שהוא (`.upper()`), ו-GI/iCount בלי נרמול בכלל. לכן
    'ש"ח'/'NIS'/'ils'/'₪' נשמרו כמטבעות **שונים** מ-ILS: התזכורת הציגה 'ש"ח 1,200' / 'NIS 1,200'
    במקום '1,200 ₪', ושתי חשבוניות של אותו לקוח (ILS + 'ש"ח') נחשבו «מטבעות מעורבים» ⇒ אין תזכורת
    מאוחדת. וגם: טקסט חופשי (קישור, שורה חדשה) נכנס כמו שהוא לגוף ה-SMS. עכשיו: כינוי מוכר ⇒ קוד,
    קוד ISO 4217 פעיל ⇒ כמו שהוא (568), וכל השאר ⇒ ValueError (CSV: שורה נדחית · API: מסמך פגום)."""
    if v is None:
        return "ILS"
    if not isinstance(v, str):
        raise ValueError(f"מטבע לא תקין: {v!r}")
    t = v
    for ch in (" ", "\u00a0", "\u202f", "\u200f", "\u200e"):
        t = t.replace(ch, "")
    if not t:
        return "ILS"
    code = _CURRENCY_ALIASES.get(t) or _CURRENCY_ALIASES.get(t.upper())
    if code:
        return code
    if _ISO_CODE.match(t.upper()) and t.isascii() and t.upper() in _ISO_4217:
        return t.upper()
    raise ValueError(f"מטבע לא מוכר: {v!r}")


# הפעלה 118 — תאריך מקלט חיצוני (GI/iCount/EZcount/רווחית) לפני חישוב מועד התזכורת.
# באג שנמצא: מועד תשלום אמיתי בפורמט שלא זוהה ("15-10-2026", epoch, RLM מוביל, "2026/10/15", "1/10/26")
# נפל ל-None בשקט ⇒ מועד "מוערך" = הנפקה+30 ⇒ «טרם שולמה» לפני המועד האמיתי (או אחרי, באיחור).
_DATE_JUNK = re.compile("[\x00-\x1f\x7f\u00a0\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
_D_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:$|[ T])")
_D_YMD = re.compile(r"^(\d{4})[/.](\d{1,2})[/.](\d{1,2})(?:$|[ T])")
_D_DMY = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?:$|[ T])")
_D_COMPACT = re.compile(r"^(\d{4})(\d{2})(\d{2})$")
_D_EPOCH = re.compile(r"^(\d{9,10}|\d{12,13})(?:\.0+)?$")
_D_DOTNET = re.compile(r"^/Date\((\d{12,13})(?:[+-]\d{4})?\)/$")
_D_TZ_TAIL = re.compile(r"(?:Z|[+-]\d{2}(?::?\d{2})?)$")
DATE_MIN_YEAR, DATE_MAX_YEAR = 2000, 2099


_IL_TZ = ZoneInfo("Asia/Jerusalem")


def _il_date_of_epoch(sec: float) -> date:
    return datetime.fromtimestamp(sec, _IL_TZ).date()


def parse_ext_date(v: Any) -> date | None:
    """תאריך ממערכת הנהלת חשבונות ⇒ `date` לפי שעון ישראל, או None (לא ידוע ⇒ הקורא מעריך הנפקה+30).
    נתמך: ISO (גם עם שעה; עם אזור-זמן ⇒ מומר לשעון ישראל) · YYYY/MM/DD · DD/MM/YYYY ו-DD.MM.YYYY
    ו-DD-MM-YYYY (גם שנה בשתי ספרות ⇒ 20YY, גם עם שעה) · YYYYMMDD · epoch בשניות/מילישניות
    (מספר או מחרוזת) · /Date(ms)/. תווי כיווניות/רוחב-אפס/רווחים מוסרים. ממלא-מקום ("0000-00-00",
    "None", "-", 0), תאריך לא קיים (31/02), או שנה מחוץ ל-2000–2099 ⇒ None."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, datetime):
        d = v.date() if v.tzinfo is None else _il_date_of_epoch(v.timestamp())
        return d if DATE_MIN_YEAR <= d.year <= DATE_MAX_YEAR else None
    if isinstance(v, date):
        return v if DATE_MIN_YEAR <= v.year <= DATE_MAX_YEAR else None
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")) or not v.is_integer():
            return None
        v = int(v)
    s = _DATE_JUNK.sub("", str(v)).strip()
    if not s:
        return None
    try:
        d: date | None = None
        m = _D_EPOCH.match(s) or _D_DOTNET.match(s)
        if m:
            n = int(m.group(1))
            d = _il_date_of_epoch(n / 1000 if len(m.group(1)) >= 12 else n)
        elif m := _D_COMPACT.match(s):
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        elif m := _D_ISO.match(s):
            rest = s[m.end():].strip() if s[m.end() - 1:m.end()] in (" ", "T") else ""
            if rest and _D_TZ_TAIL.search(rest):
                dt = datetime.fromisoformat(s.replace(" ", "T", 1).replace("Z", "+00:00"))
                d = _il_date_of_epoch(dt.timestamp())
            else:
                d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        elif m := _D_YMD.match(s):
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        elif m := _D_DMY.match(s):
            y = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
            d = date(y, int(m.group(2)), int(m.group(1)))
    except (ValueError, OverflowError, OSError):
        return None
    if d is None:
        return None
    return d if DATE_MIN_YEAR <= d.year <= DATE_MAX_YEAR else None


# מנהל 752 (מבקר 496 · EEEEEEEEEE): המונה על אובייקט הספק משותף לכל הסנכרונים שרצים במקביל (webhook ב-threadpool,
# «סנכרון עכשיו») — סנכרון שמתחיל מאפס אותו לסנכרון שכבר משך. כל סנכרון פותח רשימה משלו ב-ContextVar (לכל
# thread / משימה ערך נפרד) וקורא רק אותה. המונה על הספק נשאר לתאימות, אבל ההחלטה «לא סוגרים» לא נשענת עליו.
MALFORMED_RUN: ContextVar[list | None] = ContextVar("gabi_malformed_run", default=None)


def safe_map(owner: Any, fn: Any, *args: Any) -> Any:
    """critic סבב 44: מיפוי מסמך אחד שנכשל (סכום/תאריך לא תקין) לא מפיל את כל הסנכרון. ⇒ None, ונספר
    ב-`owner.malformed`. השירות לא סוגר חשבוניות בסנכרון שבו היה מסמך פגום (אולי זה הוא), ומתריע."""
    try:
        return fn(*args)
    except (ValueError, ArithmeticError, TypeError, KeyError) as e:
        owner.__dict__["malformed"] = owner.__dict__.get("malformed", 0) + 1
        # מבקר 365 · CCCC: הכרטיס לבעל העסק אמר תמיד «סכום או תאריך» — גם כשהמסמך נדחה בגלל מטבע (568),
        # ובלי מספר מסמך. נרשמים הסיבה ומספר המסמך (אם קריא) כדי שהכרטיס יצביע על הבעיה האמיתית.
        info = (malformed_reason(e), _doc_number_of(args[0] if args else None))
        owner.__dict__.setdefault("malformed_info", []).append(info)
        run = MALFORMED_RUN.get()
        if run is not None:   # מנהל 752 (מבקר 496 · EEEEEEEEEE): הספירה של הריצה הזו בלבד
            run.append(info)
        return None


_DOC_NUMBER_KEYS = ("number", "documentNumber", "docnum", "doc_number", "document_number", "docNumber")
_SAFE_DOC_NUMBER = re.compile(r"^[A-Za-z0-9\u0590-\u05FF/_.-]{1,20}$")


def malformed_reason(e: BaseException) -> str:
    """סיבת דחייה קריאה לבעל העסק: «מטבע» (parse_currency) או «סכום או תאריך» (כל השאר — ביט-זהה לניסוח הקודם)."""
    msg = str(e.args[0]) if getattr(e, "args", None) and isinstance(e.args[0], str) else ""
    return "מטבע" if msg.startswith("מטבע") else "סכום או תאריך"


def _doc_number_of(doc: Any) -> str | None:
    """מספר המסמך ממסמך גולמי של הספק — רק ערך קצר ונקי (לא טקסט חופשי לכרטיס)."""
    if not isinstance(doc, dict):
        return None
    for k in _DOC_NUMBER_KEYS:
        v = doc.get(k)
        if isinstance(v, (int, str)) and not isinstance(v, bool):
            t = str(v).strip()
            if _SAFE_DOC_NUMBER.match(t):
                return t
    return None


class IntegrationError(RuntimeError):
    """תקלה בקונפיגורציה או בקלט (לא תלויה בספק)."""

    # מבקר 422: True ⇒ כל ספקי ה-SMS שנוסו נכשלו בתקלה זמנית (השבתה), לא דחייה של הנמען (DryRunSender.send)
    sms_provider_outage: bool = False
    # מבקר 424 HHHHHHH: True ⇒ לפחות ספק אחד דחה ברמת **החשבון** (הרשאה/יתרה/שם שולח) — לא תלוי בנמען
    sms_account_blocked: bool = False
    # הכרעת ראש צוות 8.12: str(e) יוצא לבעל העסק בלי שמות ספקים; הנוסח עם השמות — ליומן הפנימי בלבד
    internal_detail: str = ""


class ProviderError(IntegrationError):
    """הספק החזיר שגיאה. retryable=True ⇒ שווה לנסות שוב / לעבור לספק גיבוי."""

    def __init__(self, provider: str, message: str, *, status: int | None = None,
                 retryable: bool = False, account: bool = False) -> None:
        super().__init__(f"{provider}: {message}")
        self.provider = provider
        self.status = status
        self.retryable = retryable
        # מבקר 424 HHHHHHH: תקלה ברמת החשבון אצל הספק (401/403, יתרה, שם שולח) — כל נמען ייכשל באותו אופן.
        # לא «retryable» (ניסיון חוזר אצל אותו ספק לא יעזור), אבל כן שווה לעבור לספק הגיבוי ולהתריע מיד.
        self.account = account


@dataclass(frozen=True)
class SmsMessage:
    to: str                 # כל פורמט ישראלי — מנורמל ב-adapter
    text: str
    idempotency_key: str = ""   # למשל reminder:123 — מונע שליחה כפולה


@dataclass(frozen=True)
class EmailMessageOut:
    to: str
    subject: str
    text: str
    html: str = ""
    reply_to: str = ""
    idempotency_key: str = ""
    unsubscribe_url: str = ""   # ⇒ List-Unsubscribe


@dataclass
class SendResult:
    ok: bool
    provider: str
    channel: str                       # sms / email
    dry_run: bool
    message_id: str = ""
    error: str = ""
    retryable: bool = False
    account: bool = False              # מבקר 424 HHHHHHH: דחייה ברמת החשבון (ProviderError.account)
    duplicate: bool = False
    preview: dict[str, Any] = field(default_factory=dict)  # הבקשה המדויקת, מצונזרת
    # מנהל 825 · VVVVVVVVVVVVV (מבקר 599): הבקשה אולי הגיעה לספק ורק התשובה אבדה. נקבע לפי סוג החריגה / שלב
    # השליחה ב-adapter (ראו `transport_maybe_sent`), לא לפי המחרוזת "Timeout" בטקסט השגיאה.
    maybe_sent: bool = False


# חריגות httpx שבהן הבקשה ודאי לא יצאה: החיבור לא נוצר (TCP / TLS / proxy) או שלא התפנה חיבור מהמאגר.
_NEVER_SENT_825 = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout, httpx.ProxyError,
                   httpx.UnsupportedProtocol)


def transport_maybe_sent(exc: BaseException) -> bool:
    """מנהל 825: כשל תעבורה ⇒ האם ייתכן שהספק קיבל את הבקשה. רק כשל שקדם לכתיבת הבקשה הוא «ודאי לא נשלח»;
    כל השאר (ReadTimeout, WriteTimeout, ReadError, WriteError, RemoteProtocolError, CloseError, סוג לא מוכר)
    עמום ⇒ True. ברירת המחדל לסוג חדש היא True: עדיף «ייתכן שיצאה» משליחה כפולה.

    הכרעה (המשך 825, גבי חיבורים 16.12): WriteError / WriteTimeout / LocalProtocolError נשארים «ייתכן שיצאה».
    WriteTimeout/WriteError יכולים לקרות בכתיבת הנתח האחרון, אחרי שכל הבקשה כבר במאגר ה-TCP של השרת (או
    כשהשרת ענה וסגר מוקדם); LocalProtocolError של h11 נזרק גם באמצע הגוף (אי-התאמת Content-Length), אחרי
    שהכותרות יצאו. הסיווג ההפוך היה גורם לגיבוי לשלוח שוב ⇒ SMS כפול לחייב — גרוע מעיכוב + כרטיס לבעלים."""
    return not isinstance(exc, _NEVER_SENT_825)


# ---------------------------------------------------------------- מעקות רשת
def guard_transport(transport: httpx.BaseTransport | None) -> httpx.BaseTransport | None:
    """שלב 1: None (dry-run) או MockTransport בלבד. כל דבר אחר = רשת אמיתית ⇒ סירוב."""
    if transport is None or isinstance(transport, httpx.MockTransport):
        return transport
    raise SafetyError("שלב 1: שליחה אמיתית חסומה — רק dry-run או httpx.MockTransport")


def redact_headers(headers: httpx.Headers | dict[str, str]) -> dict[str, str]:
    return {k: (REDACTED if k.lower() in SECRET_HEADERS else v) for k, v in dict(headers).items()}


def _redact_obj(o: Any) -> Any:
    if isinstance(o, dict):
        return {k: (REDACTED if isinstance(k, str) and SECRET_KEYS.search(k)
                    and not isinstance(v, (dict, list)) else _redact_obj(v))
                for k, v in o.items()}
    if isinstance(o, list):
        return [_redact_obj(x) for x in o]
    return o


def request_preview(req: httpx.Request, *, secrets: tuple[str, ...] = ()) -> dict[str, Any]:
    """תצוגת הבקשה כפי שהייתה נשלחת — בלי סודות (גם לא בתוך ה-URL או הגוף)."""
    ctype = req.headers.get("content-type", "")
    raw = req.content.decode("utf-8") if req.content else ""
    body: Any = raw
    if "json" in ctype and raw:
        body = _redact_obj(json.loads(raw))
    elif "x-www-form-urlencoded" in ctype and raw:
        body = _redact_obj(dict(parse_qsl(raw)))
    url = str(req.url)
    for s in secrets:
        if s:
            url = url.replace(s, REDACTED)
            if isinstance(body, str):
                body = body.replace(s, REDACTED)
    return {"method": req.method, "url": url, "headers": redact_headers(req.headers),
            "body": body}


def basic_auth(user: str, password: str) -> str:
    return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()


def classify_status(provider: str, r: httpx.Response) -> ProviderError:
    retry = r.status_code == 429 or r.status_code >= 500
    return ProviderError(provider, f"HTTP {r.status_code}", status=r.status_code, retryable=retry,
                         account=r.status_code in (401, 402, 403))


def require_https(url: str, what: str) -> str:
    if not url.lower().startswith("https://"):
        raise IntegrationError(f"{what}: מותר רק https")
    return url
