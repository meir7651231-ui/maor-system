"""לקוח Green Invoice (morning) — קריאה בלבד.

שלב 1 משתמש רק ב:
  POST /account/token     {id, secret, grant_type} -> {token, expires}
                           (grant_type="client_credentials" נדרש מ-2026 לפי הודעת morning
                            "עדכונים חשובים בתשתית ממשק ה-API"; לאמת ב-sandbox)
  POST /documents/search  פילטר סטטוס/סוג + עימוד

שמות שדות לפי התיעוד הציבורי; יש לאמת מול sandbox אמיתי לפני שימוש
(ראו docs/MVP-SPEC.md §6). המיפוי סובלני לשדות חסרים.
"""
from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from .contact import clean_email
from .integrations.base import jstr, parse_amount_agorot, parse_currency, parse_ext_date, safe_map
from .jsonsafe import loads_obj
from .security import clean_doc_number

# סוגי מסמכים שמייצגים חוב פתוח (לאמת): 300 חשבון עסקה, 305 חשבונית מס
OPEN_DEBT_TYPES = (300, 305)
STATUS_OPEN = 0
# ממצא מבקר 2.16: זיכוי (330) מקטין חוב, ו-300 שהומר ל-305/320 הוא אותו חוב פעמיים.
# הקישור בין מסמכים לפי linkedDocumentIds / linkedDocuments (לאמת שם-שדה ב-sandbox).
TYPE_PROFORMA, TYPE_TAX_INVOICE, TYPE_CREDIT = 300, 305, 330
CREDIT_TYPES = (TYPE_CREDIT,)
CREDIT_STATUSES = (0, 1, 2)          # לא 3/4: זיכוי שבוטל לא מקטין כלום
SUCCESSOR_TYPES = (305, 320)         # מה ש-300 יכול להפוך אליו (חשבונית מס · חשבונית מס/קבלה)
SUCCESSOR_CLOSED_STATUSES = (1, 2)   # ה-305 כבר שולם/נסגר, וה-300 נשאר «פתוח» אצל morning
# גבייה סוכן (15.11, יעד «אף לקוח ששילם לא מקבל תזכורת»): קבלה שהופקה על חשבונית שעדיין «פתוחה»
# (העסק לא סגר אותה/לא קישר) = כנראה שולם. לא מנחשים: הלקוח עוצר ל-review עד שבעל העסק בודק.
TYPE_RECEIPT = 400
RECEIPT_TYPES = (TYPE_RECEIPT,)
RECEIPT_STATUSES = (0, 1, 2)          # לא 3/4: קבלה שבוטלה לא מעידה על תשלום


def token_body(api_id: str, api_secret: str) -> dict[str, str]:
    """גוף בקשת הטוקן. מ-2026 morning דורשת גם grant_type (ראו team/market.md §1.4)."""
    return {"id": api_id, "secret": api_secret, "grant_type": "client_credentials"}


class GreenInvoiceError(RuntimeError):
    pass


def _body(r: httpx.Response, what: str) -> dict[str, Any]:
    """מנהל 607: גוף תשובה כ-dict. רשימה/מחרוזת/JSON שבור/מקונן-עמוק ⇒ GreenInvoiceError (המסלול שהסנכרון
    כבר מטפל בו), לא AttributeError/TypeError על `.get`/`[...]` בהמשך."""
    try:
        return loads_obj(r.content, scrub=True)
    except ValueError as e:
        raise GreenInvoiceError(f"{what}: תשובה לא צפויה ({e})") from e


class PageCapError(GreenInvoiceError):
    """מנהל 322: הסריקה הגיעה ל-max_pages והשרת מדווח על עוד עמודים (מבקר 170). נפרד מכשל רשת,
    כדי שבעל העסק יראה סיבה אמיתית («יותר מדי קבלות מאז תאריך החשבונית»), לא «המקור לא זמין»."""


def _has_more(body: dict[str, Any], page: int, page_size: int) -> bool:
    """מנהל 430: האם יש עמוד נוסף. `pages` חסר/לא תקין ⇒ קודם נחשב 1 ⇒ עצירה שקטה אחרי עמוד מלא (חובות
    מעבר לו «נעלמו» ⇒ נסגרו כשולמו). עכשיו: בלי `pages` ממשיכים כל עוד העמוד מלא (עמוד חלקי/ריק = הסוף)."""
    raw = body.get("pages")
    try:
        pages = int(raw) if raw is not None else None
    except (TypeError, ValueError):
        pages = None
    if pages is None or pages < 1:
        return len(body.get("items") or []) >= page_size
    return page < pages


def is_loopback_url(url: str) -> bool:
    from urllib.parse import urlparse

    u = urlparse(url)
    return u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost")


@dataclass(frozen=True)
class Invoice:
    external_id: str
    number: str
    doc_type: int
    amount_agorot: int
    currency: str
    issued: date | None
    due: date | None
    client_external_id: str
    client_name: str
    client_phone: str
    client_email: str
    payment_url: str = ""   # אם המסמך כבר מחזיר קישור תשלום (לאמת שם-שדה ב-sandbox)
    status: int = 0         # 0 פתוח · 1 סגור · 2 נסגר ידנית · 3 מבטל · 4 מבוטל
    due_estimated: bool = False   # אין dueDate במסמך ⇒ תאריך המסמך + DEFAULT_TERMS_DAYS
    linked_ids: tuple[str, ...] = ()   # מסמכים מקושרים (זיכוי ⇒ החשבונית; 305 ⇒ ה-300 שממנו הומר)
    gross_agorot: int = 0         # סכום המסמך המלא, כשיש גם amountDueVat (0 = לא ידוע)
    credit_agorot: int = 0        # זיכוי שקוזז מהיתרה (amount_agorot כבר נטו)
    # מנהל 673 (משימת מקשר): שם איש הקשר במסמך — הלקוח שואל «מי זה דני?» ⇒ המנוע צריך לדעת שדני הוא איש הקשר.
    # "" = אין במקור. GI: client.contactPerson (לאמת מול התיעוד). שאר ה-adapters: אין שדה מוכר עד מסמכי ה-API.
    contact_name: str = ""

    def __post_init__(self) -> None:
        # הפעלה 116: מספר המסמך מנוקה במקום אחד לכל המקורות (תצוגה לחייב + איחוד CSV↔API).
        object.__setattr__(self, "number", clean_doc_number(self.number))
        # הפעלה 117: גם המייל — כתובת אחת תקינה באותיות קטנות (נמען, מפתח לקוח, הסרה, חסימה) לכל המקורות.
        object.__setattr__(self, "client_email", clean_email(self.client_email))
        object.__setattr__(self, "contact_name", clean_contact_name(self.contact_name))


CONTACT_NAME_MAX = 60


def clean_contact_name(v: Any) -> str:
    """שם איש קשר מהמקור ⇒ שם להקשר של המנוע, או "". טהור.
    מקבל מחרוזת או {"name": …}; רווחים מאוחדים; תווי בקרה/כיווניות מוסרים; טלפון/מייל/קישור/מספר בלבד ⇒ ""
    (שדה שגוי במקור לא נכנס להקשר כ«שם»); ארוך מ-60 ⇒ "" (כנראה הערה, לא שם)."""
    if isinstance(v, dict):
        v = v.get("name") or v.get("fullName") or ""
    if not isinstance(v, str):
        return ""
    s = "".join(" " if c.isspace() else c for c in v)   # שורה חדשה/טאב בין שם לשם משפחה ⇒ רווח, לא הדבקה
    s = "".join(c for c in s if c.isprintable() and c not in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e")
    s = " ".join(s.split())
    if not s or len(s) > CONTACT_NAME_MAX or "@" in s or "://" in s or "www." in s.lower():
        return ""
    if not any(c.isalpha() for c in s) or sum(c.isdigit() for c in s) >= 3:
        return ""
    return s


def _parse_date(v: Any) -> date | None:
    """critic סבב 45: שנה מחוץ ל-2000–2099 ⇒ None. הפעלה 118: אותו מפענח לכל המקורות (`parse_ext_date`) —
    RLM מוביל, epoch, "2026/10/20" ו-UTC-בחצות-ישראל נפלו קודם ל-None/ליום הקודם ⇒ מועד "מוערך" שגוי."""
    return parse_ext_date(v)


MAX_AMOUNT_AGOROT = 10_000_000_000   # 100 מיליון ₪ — מעל זה = נתון שגוי (כמו התקרה ב-CSV)


def _to_agorot(v: Any) -> int:
    """עיגול חצי-למעלה על מחרוזת עשרונית — בלי שגיאות float.
    critic סבב 44: "1,200.50" / "₪1,200" / "1 200" נקראים. לא תקין ("NaN", "abc", "1.200,50" אירופאי,
    מעל 100 מיליון ₪) ⇒ ValueError — והמיפוי מסמן את המסמך כפגום (`safe_map`), לא מפיל את כל הסנכרון.
    הפעלה 111: הפסיק נקרא רק כמפריד אלפים תקין (קבוצות של 3). "1200,50" / "12,5" / "1,2,3" ⇒ ValueError
    (קודם: כל פסיק נמחק ⇒ "1200,50" הפך ל-120,050 ₪ — חוב מנופח פי 100 בתזכורת)."""
    return parse_amount_agorot(v, max_agorot=MAX_AMOUNT_AGOROT)


# ממצא מבקר 2.9: בלי dueDate, תאריך ההנפקה ≠ מועד תשלום ⇒ **הנפקה+30** (לא «שוטף+30»: לא מסוף החודש).
# מסומן due_estimated, גלוי לבעל העסק (/dashboard, /open-list, preview) וניתן לתיקון ברשימת הפתוחות.
DEFAULT_TERMS_DAYS = 30
MAX_TERMS_DAYS = 2 * 365  # הפעלה 120: מועד מעל שנתיים אחרי ההנפקה = טעות בשנה (2062 במקום 2026), לא תנאי תשלום


MAX_FUTURE_ISSUE_DAYS = 365  # הפעלה 121: הנפקה מעל שנה אחרי היום = טעות בשנה (2062 במקום 2026), לא חשבונית מוקדמת

# הפעלה 121: "היום" של חישוב המועד. השירות קובע אותו לפי השעון שלו בזמן סנכרון (דטרמיניסטי בבדיקות/הדגמה);
# בלי ערך ⇒ התאריך האמיתי בישראל.
AS_OF: ContextVar[date | None] = ContextVar("gabi_as_of", default=None)


def as_of() -> date:
    return AS_OF.get() or datetime.now(ZoneInfo("Asia/Jerusalem")).date()


def issued_in_far_future(issued: date | None, today: date | None = None) -> bool:
    """הפעלה 121: תאריך הנפקה מעל שנה אחרי היום ⇒ כמעט בוודאות טעות בשנה."""
    return issued is not None and (issued - (today or as_of())).days > MAX_FUTURE_ISSUE_DAYS


def due_or_estimate(due: date | None, issued: date | None, *,
                    inherited: bool = False, today: date | None = None) -> tuple[date | None, bool]:
    """מועד התשלום של מסמך מ-API. בלי מועד ⇒ הנפקה + 30, "מוערך" (ממצא מבקר 2.9).
    הפעלה 119: מועד **לפני** תאריך ההנפקה = נתון שגוי (עמודות הפוכות / הקלדה) ⇒ גם הוא "לא ידוע" ⇒ הנפקה+30.
    קודם התקבל כמו שהוא ⇒ החוב נראה באיחור כבר ביום ההנפקה ⇒ תזכורת «טרם שולמה» מיידית. מועד = יום ההנפקה
    (תשלום מיידי) תקין ונשמר. `inherited=True` = מסמך מקושר למסמך-מקור (חשבון עסקה 300 שהומר ל-305 שומר את
    מועד ה-300 המקורי, גם אם ההמרה מאוחרת לו) ⇒ המועד המוקדם אמיתי ונשמר כמו שהוא."""
    from datetime import timedelta

    # הפעלה 121: הנפקה רחוקה בעתיד (טעות בשנה) ⇒ ההנפקה "לא ידועה" לצורך החישוב. קודם: הנפקה+30 = 2062 ⇒ אין
    # תזכורת לעולם, ומועד אמיתי (1.10.2026) נמחק כ«מועד לפני ההנפקה» ⇒ אותו דבר. עכשיו מועד אמיתי נשמר, ובלי
    # מועד ⇒ אין מועד ⇒ התראה גלויה לבעל העסק (`_notify_no_due`) במקום שקט. מועד שגם הוא רחוק ⇒ גם הוא לא ידוע.
    if issued_in_far_future(issued, today):
        t = today or as_of()
        if due is not None and (due - t).days > MAX_TERMS_DAYS:
            due = None
        return due, False
    if due is not None and issued is not None and due < issued and not inherited:
        due = None
    # הפעלה 120: מועד רחוק מדי (טעות בשנה) ⇒ גם הוא "לא ידוע". קודם: החוב נחשב "טרם הגיע מועדו" עשרות שנים
    # ⇒ לא קיבל תזכורת לעולם, בשקט. גם במסמך מקושר — טעות בשנה היא טעות, לא מועד שעבר בירושה.
    # הפעלה 122: אבל רק כשהמועד עצמו רחוק בעתיד (מעל שנה מהיום). מועד קרוב להיום עם הנפקה ישנה מאוד = ההנפקה
    # היא הטעות (2024 במקום 2026) ⇒ המועד האמיתי נשמר. קודם נמחק ⇒ הוערך 2024+30 ⇒ תזכורת לפני המועד האמיתי.
    if (due is not None and issued is not None and (due - issued).days > MAX_TERMS_DAYS
            and (due - (today or as_of())).days > MAX_FUTURE_ISSUE_DAYS):
        due = None
    if due is None and issued is not None:
        return issued + timedelta(days=DEFAULT_TERMS_DAYS), True
    return due, False


def _s(v: Any) -> str:
    """null ב-JSON ⇒ "" (לא "None"). הפעלה 107: `str(None)` הפך לקוח בלי מזהה למפתח המשותף
    "None" ⇒ שני לקוחות שונים התמזגו והחוב של א' נשלח למייל של ב'."""
    return jstr(v)


def _linked_ids(doc: dict[str, Any]) -> tuple[str, ...]:
    """סובלני לשתי צורות (לאמת): linkedDocumentIds=[id] · linkedDocuments=[{id}|id]."""
    raw = list(doc.get("linkedDocumentIds") or []) + list(doc.get("linkedDocuments") or [])
    out = [_s(x.get("id")) if isinstance(x, dict) else _s(x) for x in raw]
    return tuple(dict.fromkeys(x for x in out if x))


def map_document(doc: dict[str, Any]) -> Invoice:
    client = doc.get("client") or {}
    emails = client.get("emails") or []
    issued = _parse_date(doc.get("documentDate"))
    linked = _linked_ids(doc)
    due, due_estimated = due_or_estimate(_parse_date(doc.get("dueDate")), issued, inherited=bool(linked))
    return Invoice(
        external_id=_s(doc.get("id")),
        number=_s(doc.get("number")),
        doc_type=int(doc.get("type", 0) or 0),
        amount_agorot=_to_agorot(doc.get("amountDueVat", doc.get("amount", 0))),
        currency=parse_currency(doc.get("currency")),
        issued=issued,
        due=due,
        client_external_id=_s(client.get("id")),
        client_name=_s(client.get("name")),
        client_phone=str(client.get("phone") or client.get("mobile") or ""),
        client_email=clean_email(emails),   # הפעלה 117: הראשונה התקינה, לא emails[0] העיוור
        payment_url=str(doc.get("paymentUrl") or doc.get("paymentLink") or ""),
        status=int(doc.get("status", 0) or 0),
        due_estimated=due_estimated,
        linked_ids=linked,
        gross_agorot=(_to_agorot(doc.get("amount")) if "amountDueVat" in doc and "amount" in doc
                      else 0),
        contact_name=client.get("contactPerson") or "",   # מנהל 673 — לאמת שם-שדה במסמך (בלקוח: מתועד)
    )


@dataclass(frozen=True)
class Netting:
    """תוצאת קיזוז: החוב הנטו + מה שלא ניתן לשייך בביטחון (⇒ בדיקת בעל העסק, לא ניחוש)."""
    invoices: list[Invoice]
    review: list[tuple[Invoice, str]] = field(default_factory=list)   # (מסמך הלקוח, סיבה)
    credited: list[str] = field(default_factory=list)   # מבקר 560: חובות שזוכו במלואם (external_id) — לא «נגבו»


def net_credits(debts: list[Invoice], credits: list[Invoice],
                successors: list[Invoice] = (), receipts: list[Invoice] = ()) -> Netting:
    """טהור. ממצא מבקר 2.16 — שמרני: מקזזים רק כשהשיוך חד-משמעי. כל ספק ⇒ review ללקוח
    (גבי לא מזכירה ללקוח הזה עד שבעל העסק בודק), ולעולם לא מקטינים חוב לפי ניחוש.

    1. 300 שיש 305/320 שמצביע עליו (פתוח או שכבר נסגר) ⇒ ה-300 יוצא (אותו חוב פעמיים).
       סכום שונה (הומר חלקית?) ⇒ גם review.
    2. זיכוי שמצביע על חוב פתוח אחד ⇒ היתרה יורדת בסכום הזיכוי; ≤0 ⇒ החוב יוצא.
       מצביע על כמה חובות · גדול מהיתרה · היתרה כבר הוקטנה (amountDueVat<amount, אולי הזיכוי
       כבר נכלל) ⇒ review. זיכוי בלי קישור ⇒ review ללקוח. זיכוי שמצביע רק על מסמכים שאינם
       פתוחים ⇒ אין מה לקזז (ואין גם תזכורת על המסמך הסגור)."""
    review: list[tuple[Invoice, str]] = []
    by_id = {d.external_id: d for d in debts}
    replaced: dict[str, str] = {}   # 300 ⇒ המסמך שהחליף אותו
    for succ in [d for d in debts if d.doc_type != TYPE_PROFORMA] + list(successors):
        for lid in succ.linked_ids:
            src = by_id.get(lid)
            if src is None or src.doc_type != TYPE_PROFORMA or lid in replaced:
                continue
            replaced[lid] = succ.external_id
            src_total = src.gross_agorot or src.amount_agorot
            if (succ.gross_agorot or succ.amount_agorot) != src_total:
                review.append((src, "conversion_amount_mismatch"))
    open_ids = {d.external_id for d in debts if d.external_id not in replaced}
    credit_on: dict[str, int] = {}
    for c in credits:
        if c.amount_agorot <= 0:
            continue
        if not c.linked_ids:
            review.append((c, "credit_unlinked"))
            continue
        targets = {replaced.get(lid, lid) for lid in c.linked_ids}
        hit = sorted(t for t in targets if t in open_ids)
        if not hit:
            continue
        if len(hit) > 1:
            review.append((c, "credit_multi_invoice"))
            continue
        d = by_id[hit[0]]
        if d.gross_agorot and d.amount_agorot < d.gross_agorot:
            review.append((c, "credit_after_partial"))   # מבקר 574 · WWWWWWWWWWWW: הזיכוי, לא החוב (מפתח ההתראה)
            continue
        credit_on[d.external_id] = credit_on.get(d.external_id, 0) + c.amount_agorot
    # קבלות: מקושרת לחוב פתוח ⇒ review (שולם, המסמך לא נסגר). לא מקושרת, אבל אותו לקוח ואותו
    # סכום בדיוק כמו חוב פתוח שהונפק לפניה ⇒ review. אף פעם לא סוגרים/מקטינים לפי ניחוש.
    for rc in receipts:
        if rc.amount_agorot <= 0:
            continue
        targets = {replaced.get(lid, lid) for lid in rc.linked_ids}
        hit = [by_id[t] for t in sorted(targets) if t in open_ids]
        if hit:
            review.extend((d, "receipt_linked_open") for d in hit)
            continue
        if rc.linked_ids:
            continue   # מקושרת למסמך שכבר סגור ⇒ אין על מה להזכיר ממילא
        for d in debts:
            if d.external_id in open_ids and rc.amount_agorot in (d.amount_agorot, d.gross_agorot) \
                    and _same_client(d, rc) and (not d.issued or not rc.issued or rc.issued >= d.issued):
                review.append((d, "receipt_unlinked_match"))
    out: list[Invoice] = []
    credited: list[str] = []
    for d in debts:
        if d.external_id in replaced:
            continue
        cr = credit_on.get(d.external_id, 0)
        if cr > d.amount_agorot:
            review.append((d, "credit_exceeds_balance"))   # העודף שייך אולי לחשבונית אחרת
        if cr:
            d = replace(d, amount_agorot=max(0, d.amount_agorot - cr), credit_agorot=cr)
        if d.amount_agorot > 0:
            out.append(d)
        elif cr:
            credited.append(d.external_id)   # מבקר 560 (JJJJJJJJJJJJ): זוכה במלואו ⇒ נסגר כ-cancelled, לא «נגבה»
    return Netting(out, review, credited)


def _same_client(a: Invoice, b: Invoice) -> bool:
    if a.client_external_id and b.client_external_id:
        return a.client_external_id == b.client_external_id
    ea, eb = (a.client_email or "").strip().lower(), (b.client_email or "").strip().lower()
    return bool(ea) and ea == eb


class GreenInvoiceClient:
    # מממש את InvoiceSource (app/integrations/sources.py): iter_open_invoices · get_document ·
    # credits_for · open_debts
    provider = "greeninvoice"

    def __init__(
        self,
        base_url: str,
        api_id: str,
        api_secret: str,
        *,
        transport: httpx.BaseTransport | None = None,
        clock=time.time,
    ) -> None:
        if "sandbox" not in base_url and not is_loopback_url(base_url):
            # מעקה כפול מעבר ל-config: שלב 1 = sandbox, או mock מקומי (app/gi_mock.py)
            raise GreenInvoiceError("שלב 1: רק כתובת sandbox (או mock מקומי) מותרת")
        self._http = httpx.Client(base_url=base_url, transport=transport, timeout=20)
        self._id = api_id
        self._secret = api_secret
        self._token: str | None = None
        self._token_exp = 0.0
        self._clock = clock

    def close(self) -> None:
        self._http.close()

    def _auth(self) -> str:
        if self._token and self._clock() < self._token_exp - 60:
            return self._token
        if not self._id or not self._secret:
            raise GreenInvoiceError("חסרים GREENINVOICE_API_ID/SECRET")
        r = self._http.post("/account/token", json=token_body(self._id, self._secret))
        if r.status_code != 200:
            raise GreenInvoiceError(f"token נכשל: {r.status_code}")
        body = _body(r, "token")
        if not isinstance(body.get("token"), str) or not body["token"]:
            raise GreenInvoiceError("token: אין token בתשובה")
        self._token = body["token"]
        exp = body.get("expires")
        self._token_exp = float(exp) if exp else self._clock() + 3600
        return self._token

    def post(self, path: str, payload: dict[str, Any], *, what: str = "") -> dict[str, Any]:
        """POST מאומת עם חידוש-טוקן חד-פעמי על 401."""
        what = what or path
        for attempt in range(2):
            r = self._http.post(path, json=payload,
                                headers={"Authorization": f"Bearer {self._auth()}"})
            if r.status_code == 401 and attempt == 0:
                self._token = None  # טוקן פג — לחדש פעם אחת
                continue
            if r.status_code != 200:
                raise GreenInvoiceError(f"{what} נכשל: {r.status_code}")
            return _body(r, what)
        raise GreenInvoiceError(f"{what} נכשל: 401 חוזר")

    def search_documents(self, *, page: int = 1, page_size: int = 50,
                         statuses=(STATUS_OPEN,), types=OPEN_DEBT_TYPES,
                         from_date: date | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"page": page, "pageSize": page_size,
                                   "status": list(statuses), "type": list(types)}
        if from_date is not None:
            payload["fromDate"] = from_date.isoformat()   # לאמת: שם השדה ב-sandbox
        return self.post("/documents/search", payload, what="search")

    def _request(self, method: str, path: str, payload: Any = None, *, what: str = "") -> Any:
        """GET/PUT/DELETE מאומת, אותו חידוש-טוקן כמו post()."""
        for attempt in range(2):
            r = self._http.request(method, path, json=payload,
                                   headers={"Authorization": f"Bearer {self._auth()}"})
            if r.status_code == 401 and attempt == 0:
                self._token = None
                continue
            if r.status_code == 404:
                raise KeyError(path)
            if r.status_code != 200:
                raise GreenInvoiceError(f"{what or path} נכשל: {r.status_code}")
            return _body(r, what or path)
        raise GreenInvoiceError(f"{what or path} נכשל: 401 חוזר")

    def get_document(self, doc_id: str) -> Invoice:
        """ר-4: רענון מסמך יחיד לפני שליחה. KeyError ⇒ המסמך לא קיים (נמחק)."""
        return map_document(self._enrich_client(
            self._request("GET", f"/documents/{doc_id}", what="documents/get")))

    # ---------- לקוחות ----------
    def get_client(self, client_id: str) -> dict[str, Any]:
        return self._request("GET", f"/clients/{client_id}", what="clients/get")

    def search_clients(self, *, name: str = "", active: bool | None = None, page: int = 1,
                       page_size: int = 50) -> dict[str, Any]:
        body: dict[str, Any] = {"page": page, "pageSize": page_size}
        if name:
            body["name"] = name
        if active is not None:
            body["active"] = active
        return self.post("/clients/search", body, what="clients/search")

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/users/me", what="users/me")

    def business_profile(self) -> dict[str, str]:
        """מנהל 565 (הכרעת Grok): שם העסק כפי שרשום בחשבונית ירוקה — ברירת המחדל לשם שנשלח ללקוח.
        GET /businesses/me ⇒ {name, taxId}. **לאמת** מול sandbox (נתיב ושמות שדות). קריאה בלבד."""
        b = self._request("GET", "/businesses/me", what="businesses/me")
        return {"name": str(b.get("name") or "").strip(), "tax_id": str(b.get("taxId") or "").strip()}

    def create_payment_form(self, inv: Invoice, *, notify_url: str = "") -> str:
        """**חסום.** POST /payments/form (type 400) יוצר בחשבונית ירוקה דף תשלום שמנפיק **קבלה** בשם העסק.
        הכרעת מאיר (6.11): לא יוצרים קבלות ולא כותבים ל-GI. «גבי רק קורא» (דף הנחיתה, ה-FAQ, התנאים).
        critic סבב 19: אף אחד כבר לא קרא לפונקציה, אבל היא נשארה מוכנה לכתיבה, ו-PR אחד היה מחזיר אותה.
        עכשיו נכשלת סגור, בלי שום קריאת רשת."""
        from .config import SafetyError
        raise SafetyError("create_payment_form חסום: גבי לא יוצר קבלות ולא כותב לחשבונית ירוקה "
                          "(הכרעת מאיר 6.11). קישור התשלום = PAYMENT_LINK של העסק")

    def _enrich_client(self, doc: dict[str, Any]) -> dict[str, Any]:
        """אם במסמך אין טלפון ואין מייל ללקוח (ייתכן ב-API האמיתי — לאמת), משלימים מ-/clients/{id}.
        מטמון לכל סנכרון, כדי לא לקרוא פעמיים לאותו לקוח."""
        cl = doc.get("client") or {}
        if cl.get("phone") or cl.get("mobile") or cl.get("emails") or not cl.get("id"):
            return doc
        cache = self.__dict__.setdefault("_client_cache", {})
        if cl["id"] not in cache:
            try:
                cache[cl["id"]] = self.get_client(str(cl["id"]))
            except (KeyError, GreenInvoiceError):
                cache[cl["id"]] = {}
        full = cache[cl["id"]]
        merged = {**cl, **{k: full[k] for k in ("phone", "mobile", "emails") if full.get(k)}}
        return {**doc, "client": merged}

    def _iter_docs(self, *, types, statuses, from_date: date | None, page_size: int,
                   max_pages: int, strict: bool = False) -> Iterator[Invoice]:
        """strict (מבקר סבב 170): הגעה ל-max_pages כשיש עוד עמודים ⇒ GreenInvoiceError, לא עצירה בשקט.
        ברענון שלפני שליחה (זיכויים/קבלות) רשימה קטועה = «אין» = תזכורת למי ששילם (fail-open)."""
        page = 1
        while page <= max_pages:
            body = self.search_documents(page=page, page_size=page_size, statuses=statuses,
                                         types=types, from_date=from_date)
            for doc in body.get("items", []):
                inv = safe_map(self, map_document, self._enrich_client(doc))
                if inv is None:
                    continue
                # סינון כפול בצד שלנו (כמו 2.10): לא סומכים על פילטר השרת
                if inv.doc_type not in types or inv.status not in statuses:
                    continue
                # בזיכוי היתרה לתשלום (amountDueVat) לא רלוונטית — סכום הזיכוי הוא סכום המסמך
                total = safe_map(self, _to_agorot, doc.get("amount", doc.get("total", 0)))
                if total is None:
                    continue
                yield replace(inv, amount_agorot=abs(total)) if inv.doc_type == TYPE_CREDIT else inv
            if not _has_more(body, page, page_size):
                return
            if strict and page >= max_pages:
                raise PageCapError(f"page_cap: more than {max_pages} pages (types={list(types)})")
            page += 1

    def credits_for(self, doc_id: str, since=None, doc: Invoice | None = None) -> int:
        """סך הזיכויים (330, לא מבוטלים) שמקושרים **רק** למסמך הזה, מתאריך המסמך. משמש ברענון שלפני
        שליחה (critic סבב 20: זיכוי שהונפק אחרי הסנכרון לא נראה). זיכוי שמקושר לכמה מסמכים, או
        זיכוי בלי קישור של אותו לקוח (כש-doc ידוע) ⇒ CreditAmbiguous — השירות משהה לבדיקה."""
        from .integrations.sources import credits_on_doc
        return credits_on_doc(self._iter_docs(types=CREDIT_TYPES, statuses=CREDIT_STATUSES,
                                              from_date=since, page_size=50, max_pages=200, strict=True),
                              doc if doc is not None else doc_id)

    def receipts_for(self, doc_id: str, since=None, doc: Invoice | None = None) -> dict[str, str]:
        """יעד «גבייה סוכן» (fuzz 19.11): קבלה שהונפקה **אחרי הסנכרון** על חשבונית שעדיין «פתוחה» לא נראתה
        ברענון שלפני שליחה (שבודק רק את המסמך והזיכויים) ⇒ תזכורת יצאה למי ששילם. אותם כללים כמו בסנכרון
        (`net_credits`): קבלה מקושרת למסמך, או לא מקושרת באותו לקוח ובאותו סכום ⇒ {מזהה: סיבה}. ריק ⇒ אין."""
        if doc is None:
            doc = self.get_document(doc_id)
        if doc.status != 0:
            return {}
        receipts = self._receipts_since(since)
        return {d.external_id: why for d, why in net_credits([doc], [], [], receipts).review
                if d.external_id == doc.external_id and why.startswith("receipt")}

    _BATCH_TTL = 60.0   # שניות — מטמון קבלות רק בתוך ריצת dispatch אחת, לא מעבר

    @contextmanager
    def receipt_batch(self):
        """מבקר סבב 170 (עלות): בלי מטמון כל רענון סרק את כל הקבלות בחשבון — N תזכורות ⇒ N×עמודים.
        בתוך ריצת dispatch אחת: שליפה אחת מהתאריך המוקדם, סינון מקומי לפי תאריך לכל חשבונית.
        מחוץ ל-batch אין מטמון (רענון טרי לכל קריאה, כמו קודם). גם כשל (page_cap) נשמר — לא חוזרים
        על 200 עמודים לכל תזכורת; כל רענון בריצה נכשל ⇒ אף תזכורת לא יוצאת."""
        prev = self.__dict__.get("_rcpt_batch")
        self.__dict__["_rcpt_batch"] = {}
        try:
            yield self
        finally:
            self.__dict__["_rcpt_batch"] = prev

    def _receipts_since(self, since) -> list[Invoice]:
        b = self.__dict__.get("_rcpt_batch")
        fresh = b is not None and "t" in b and time.monotonic() - b["t"] <= self._BATCH_TTL
        if fresh and (b["since"] is None or (since is not None and since >= b["since"])):
            if b.get("error"):
                raise b.get("error_cls", GreenInvoiceError)(b["error"])
            return [d for d in b["docs"] if since is None or d.issued is None or d.issued >= since]
        try:
            docs = list(self._iter_docs(types=RECEIPT_TYPES, statuses=RECEIPT_STATUSES, from_date=since,
                                        page_size=50, max_pages=200, strict=True))
        except GreenInvoiceError as e:
            if b is not None:
                b.clear()
                b.update(t=time.monotonic(), since=since, docs=[], error=str(e), error_cls=type(e))
            raise
        if b is not None:
            b.clear()
            b.update(t=time.monotonic(), since=since, docs=docs)
        return docs

    def open_debts(self, page_size: int = 50, max_pages: int = 200) -> Netting:
        """החוב הפתוח **אחרי קיזוז** (ממצא מבקר 2.16) — זה מה שהסנכרון קולט.
        זיכויים ומסמכי-המשך נשלפים רק מתאריך החוב הפתוח הוותיק (לא כל ההיסטוריה)."""
        debts = list(self.iter_open_invoices(page_size=page_size, max_pages=max_pages, strict=True))
        dates = [d.issued for d in debts if d.issued]
        if not debts:
            return Netting([])
        start = min(dates) if dates else None
        credits = list(self._iter_docs(types=CREDIT_TYPES, statuses=CREDIT_STATUSES,
                                       from_date=start, page_size=page_size, max_pages=max_pages))
        successors: list[Invoice] = []
        pro = [d.issued for d in debts if d.doc_type == TYPE_PROFORMA]
        if pro:
            pstart = min((x for x in pro if x), default=None)
            successors = list(self._iter_docs(
                types=SUCCESSOR_TYPES, statuses=SUCCESSOR_CLOSED_STATUSES, from_date=pstart,
                page_size=page_size, max_pages=max_pages))
        receipts = list(self._iter_docs(types=RECEIPT_TYPES, statuses=RECEIPT_STATUSES,
                                        from_date=start, page_size=page_size, max_pages=max_pages))
        return net_credits(debts, credits, successors, receipts)

    def iter_open_invoices(self, page_size: int = 50, max_pages: int = 200,
                           strict: bool = True) -> Iterator[Invoice]:
        """גולמי — **לפני** קיזוז זיכויים והמרות 300⇒305. הסנכרון משתמש ב-open_debts().

        מנהל 430 (strict): קודם הסריקה נעצרה בשקט אחרי max_pages (10,000 חובות) ⇒ החובות שמעבר «נעלמו» ⇒
        הסנכרון סגר אותם כשולמו (מתחת לסף api_mass_vanish). עכשיו: עוד עמודים מעבר לתקרה ⇒ PageCapError ⇒
        הסנכרון נכשל בלי לסגור כלום (fail-closed), עבודת הבוקר = sync_failed."""
        self.__dict__["_client_cache"] = {}
        page = 1
        while page <= max_pages:
            body = self.search_documents(page=page, page_size=page_size)
            for doc in body.get("items", []):
                doc = self._enrich_client(doc)
                inv = safe_map(self, map_document, doc)
                if inv is None:
                    continue
                # ממצא מבקר 2.10: רק מסמך בסטטוס «פתוח» הוא חוב, גם אם החיפוש החזיר אחר.
                # מבקר 425 (JJJJJJJ 🔴): וגם רק מסוג חוב (300/305) — זיכוי 330 / קבלה שהחיפוש החזיר
                # נקלטו כ«חוב פתוח» ⇒ יתרה מנופחת (700 + זיכוי 500 = «1,200 ₪») ואף תזכורת על הזיכוי עצמו.
                # סינון כפול בצד שלנו, כמו ב-_iter_docs: לא סומכים על פילטר השרת.
                if inv.amount_agorot > 0 and inv.status == STATUS_OPEN and inv.doc_type in OPEN_DEBT_TYPES:
                    yield inv
            if not _has_more(body, page, page_size):
                return
            if strict and page >= max_pages:
                raise PageCapError(f"page_cap: יותר מ-{max_pages * page_size:,} חשבוניות פתוחות במקור — "
                                   "הסנכרון נעצר ולא נסגר אף חוב (חשבוניות שמעבר לתקרה היו נראות «שולמו»)")
            page += 1
