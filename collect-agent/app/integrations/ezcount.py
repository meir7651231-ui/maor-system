"""EZcount — מקור חשבוניות, קריאה בלבד. **תיעוד הקריאה של EZcount לא פומבי** ⇒ adapter שמרני.

תיעוד ציבורי שנקרא (7.11.2026, בלי חשבון ובלי קריאה מאומתת):
  • https://documenter.getpostman.com/view/16363118/TzkyNLWB  — «EZcount documents API» v1.4.5
    (תיעוד *יצירת* מסמכים: createDoc + רשות המסים). ממנו נלקחו:
      - דומיינים: demo.ezcount.co.il (בדיקות) · api.ezcount.co.il (ייצור; מפתח שונה לכל דומיין)
      - אימות: `api_key` + `developer_email` בגוף ה-JSON, Content-Type application/json, SSL בלבד
      - קודי סוג: 300 חשבון עסקה · 305 חשבונית מס · 320 חשבונית מס קבלה · 330 זיכוי · 400 קבלה …
      - שמות שדות המסמך: doc_uuid, doc_number, type, date (DD/MM/YYYY), pay_until (DD/MM/YYYY),
        customer_name, customer_email, customer_phone, main_currency_iso, price_total; הצלחה = success:true
      - מגבלת קצב: 250 בקשות ל-10 שניות; 100 שגיאות לשעה
  • https://developers.hyp.co.il/documents-and-invoicing/overview — Hyp (חברת האם) מזכירה
    `inquireInvoice` לחשבוניות של עסקאות אשראי בלבד; לא כללי ⇒ לא בשימוש.

«לאמת» — כל צד הקריאה:
  • **נקודת החיפוש** (`SEARCH_PATH`) והפרמטרים שלה לא מופיעים בתיעוד הציבורי. השם כאן הוא
    placeholder שנבדק רק מול ה-mock. לפני חיבור אמיתי — לקבל מ-EZcount את החוזה ולעדכן את ה-mock.
  • שם שדה היתרה הפתוחה (balance / remaining). **בלי שדה יתרה ⇒ סכום 0 ⇒ לא מזכירים** (שמרני:
    לא מניחים ש-price_total עדיין פתוח).
  • סימון ביטול/סגירה (is_cancelled / cancelled / status). כל סימון אמת ⇒ לא חוב.
  • אין webhook מתועד לקריאה ⇒ סנכרון לפי סבב בלבד.
רק סוגים 300/305 נחשבים חוב (320 = חשבונית מס קבלה, שולמה מעצם הגדרתה).
**זיכויים (critic 2.16 / סבב 20):** סוג 330 = זיכוי (מתועד ב-createDoc). שם שדה הקישור לחשבונית
המקורית **לא מתועד** ⇒ קריאה סובלנית (`parent_uuid` · `parent` · `linked_docs` [uuid]), לאמת.
בלי קישור מזוהה ⇒ לא מקזזים ⇒ הלקוח מושהה לבדיקת בעל העסק (`credit_review`), כמו
`greeninvoice.net_credits`. חוב עם יתרה < price_total ועם זיכוי מקושר ⇒ review (אולי כבר נכלל).
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx

from ..config import SafetyError
from ..greeninvoice import TYPE_CREDIT, Invoice, Netting, _to_agorot, net_credits
from ..jsonsafe import loads_obj
from .base import (
    IntegrationError,
    ProviderError,
    classify_status,
    flag_true,
    guard_transport,
    jstr,
    parse_currency,
    safe_map,
)
from .sources import credits_on_doc, due_or_estimate, parse_il_date

EZCOUNT_DEMO_BASE = "https://demo.ezcount.co.il"
SEARCH_PATH = "/api/searchDocs"      # לאמת — לא מתועד בפומבי (placeholder, נבדק רק מול ה-mock)
DEBT_TYPES = (300, 305)
PREFIX = "ezcount:"
READ_API_DOCUMENTED = False


def _flag(d: dict[str, Any], *keys: str) -> bool:
    return any(flag_true(d.get(k)) for k in keys)


def _links(d: dict[str, Any]) -> tuple[str, ...]:
    """לאמת: שם שדה הקישור של זיכוי לא מתועד. כל צורה אחרת ⇒ אין קישור (⇒ review)."""
    raw = [d.get("parent_uuid"), d.get("parent")] + list(d.get("linked_docs") or [])
    return tuple(dict.fromkeys(f"{PREFIX}{x}" for x in raw if isinstance(x, str) and x))


def map_ezcount_doc(d: dict[str, Any]) -> Invoice:
    dtype = int(d.get("type") or 0)
    bal = next((d[k] for k in ("balance", "remaining", "amount_due") if d.get(k) not in (None, "")),
               None)
    if dtype == TYPE_CREDIT:      # בזיכוי: הסכום הוא סכום המסמך
        bal = abs(float(d.get("price_total") or 0))
    # מבקר 565 (NNNNNNNNNNNN): ביטול ⇒ 4 (cancelled — לא «נגבה»), נפרד מסגור/שולם ⇒ 1
    st = jstr(d.get("status")).lower()
    cancelled = _flag(d, "is_cancelled", "cancelled") or st in ("cancelled", "canceled", "void")
    closed = _flag(d, "is_closed", "closed") or st in ("closed", "paid")
    issued = parse_il_date(d.get("date"))
    due, estimated = due_or_estimate(parse_il_date(d.get("pay_until")), issued)
    return Invoice(
        external_id=f"{PREFIX}{d.get('doc_uuid') or ''}",
        number=str(d.get("doc_number") or ""),
        doc_type=dtype,
        amount_agorot=_to_agorot(bal) if bal is not None and dtype in (*DEBT_TYPES, TYPE_CREDIT)
        else 0,
        currency=parse_currency(d.get("main_currency_iso")),
        issued=issued,
        due=due,
        client_external_id="",       # אין מזהה לקוח בשדות המתועדים ⇒ השירות מזהה לפי מייל/טלפון
        client_name=str(d.get("customer_name") or ""),
        client_phone=str(d.get("customer_phone") or ""),
        client_email=str(d.get("customer_email") or ""),
        status=4 if cancelled else (1 if closed else 0),
        due_estimated=estimated,
        linked_ids=_links(d) if dtype == TYPE_CREDIT else (),
        gross_agorot=_to_agorot(d["price_total"]) if dtype in DEBT_TYPES and bal is not None
        and d.get("price_total") not in (None, "") else 0,
    )


class EZcountClient:
    """שלב 1: demo.ezcount.co.il בלבד, וחיבור רק דרך httpx.MockTransport (אחרת SafetyError)."""

    provider = "ezcount"

    def __init__(self, *, api_key: str, developer_email: str,
                 transport: httpx.BaseTransport | None = None, page_size: int = 100,
                 max_pages: int = 100) -> None:
        if not api_key or not developer_email:
            raise IntegrationError("EZcount: נדרשים api_key ו-developer_email")
        self._key, self._dev = api_key, developer_email
        self._transport = guard_transport(transport)
        self._http = httpx.Client(base_url=EZCOUNT_DEMO_BASE, transport=self._transport,
                                  timeout=35) if self._transport else None   # התיעוד: timeout > 30s
        self.page_size, self.max_pages = page_size, max_pages

    def _call(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self._http is None:
            raise SafetyError("שלב 1: חיבור אמיתי ל-EZcount חסום (אין sandbox) — רק MockTransport")
        r = self._http.post(SEARCH_PATH, json={"api_key": self._key,
                                               "developer_email": self._dev, **payload})
        if r.status_code >= 400:
            raise classify_status(self.provider, r)
        try:   # מנהל 607: גוף לא-אובייקט / מקונן-עמוק ⇒ שגיאת ספק (נתפסת בסנכרון), לא AttributeError
            b = loads_obj(r.content, scrub=True)
        except ValueError as e:
            raise ProviderError(self.provider, f"תשובה לא צפויה: {e}", retryable=False) from e
        if b.get("success") is not True:
            raise ProviderError(self.provider, str(b.get("errMsg") or b.get("error") or "success=false"))
        return b

    def iter_open_invoices(self) -> Iterator[Invoice]:
        for page in range(1, self.max_pages + 1):
            b = self._call({"types": list(DEBT_TYPES), "open_only": True,
                            "page": page, "page_size": self.page_size})
            rows = [r for r in (b.get("docs") or []) if isinstance(r, dict)]
            for d in rows:
                inv = safe_map(self, map_ezcount_doc, d)
                if inv is None:
                    continue
                if inv.amount_agorot > 0 and inv.status == 0 and d.get("doc_uuid"):
                    yield inv
            if len(rows) < self.page_size:
                return
        # מנהל 430: עמוד מלא אחרון ב-max_pages ⇒ עמוד בדיקה אחד. יש עוד ⇒ קודם עצירה שקטה ⇒ החובות שמעבר
        # «נעלמו» ⇒ הסנכרון סגר אותם כשולמו. עכשיו נכשל בלי לסגור כלום (fail-closed).
        probe = self._call({"types": list(DEBT_TYPES), "open_only": True,
                            "page": self.max_pages + 1, "page_size": self.page_size})
        if not [r for r in (probe.get("docs") or []) if isinstance(r, dict)]:
            return
        raise ProviderError(self.provider, f"page_cap: יותר מ-{self.max_pages * self.page_size:,} "
                            "חשבוניות פתוחות — הסנכרון נעצר ולא נסגר אף חוב")

    def iter_credits(self) -> Iterator[Invoice]:
        """זיכויים (330) שלא בוטלו. נקודת החיפוש עצמה «לאמת» (ראו למעלה)."""
        for page in range(1, self.max_pages + 1):
            b = self._call({"types": [TYPE_CREDIT], "page": page, "page_size": self.page_size})
            rows = [r for r in (b.get("docs") or []) if isinstance(r, dict)]
            for d in rows:
                inv = safe_map(self, map_ezcount_doc, d)
                if inv is None:
                    continue
                # מבקר 568 (QQQQQQQQQQQQ): זיכוי «סגור»/«שולם» עדיין זיכוי — מסננים רק ביטול (כמו iCount, סבב 21)
                if inv.status != 4 and inv.amount_agorot > 0 and d.get("doc_uuid"):
                    yield inv
            if len(rows) < self.page_size:
                return

    def open_debts(self) -> Netting:
        debts = list(self.iter_open_invoices())
        return net_credits(debts, list(self.iter_credits())) if debts else Netting([])

    def credits_for(self, external_id: str, since=None, doc: Invoice | None = None) -> int:
        if not external_id.startswith(PREFIX):
            raise IntegrationError(f"EZcount: מזהה של מקור אחר ({external_id[:20]})")
        return credits_on_doc(self.iter_credits(), doc if doc is not None else external_id)

    def get_document(self, external_id: str) -> Invoice:
        if not external_id.startswith(PREFIX):
            raise IntegrationError(f"EZcount: מזהה של מקור אחר ({external_id[:20]})")
        uuid = external_id[len(PREFIX):]
        rows = [r for r in (self._call({"doc_uuid": uuid}).get("docs") or [])
                if isinstance(r, dict) and r.get("doc_uuid") == uuid]
        if not rows:
            raise KeyError(external_id)
        return map_ezcount_doc(rows[0])
