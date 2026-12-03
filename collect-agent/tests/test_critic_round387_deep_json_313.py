"""מבקר סבב 387 · CCCCC 🟠 (נסגר ב-605: jsonsafe + מטפל RequestValidationError; xfail ⇒ רגילה, 393).

598 מניח ש-JSON מקונן עמוק מעלה RecursionError — נכון רק ב-Python 3.11.

ב-3.12/3.13 (‏CI: ‏test (3.13) ו-sqlcipher (3.13) אדומים על c4b260df; שער ה-push המקומי רץ ב-3.13) `json.loads`
מפענח `[`×5000 בלי חריגה ⇒
  - `/api/pay/{code}/{action}` (ציבורי): FastAPI מחזיר 422 עם `input` = הרשימה המקוננת, ו-`jsonable_encoder`
    רקורסיבי עליה ⇒ RecursionError ⇒ **500**;
  - `/webhooks/source/icount` עם `{"a":`×2000 ⇒ 200 (מפוענח תקין), לא 400 כפי ש-598 מצפה.
"""
from __future__ import annotations

from tests.test_critic_round350_customer_pages import _links

DEEP = b"[" * 5000 + b"]" * 5000


def test_pay_api_deep_list_not_500(svc, fake_gi):
    api, codes, _ = _links(svc)
    r = api.post(f"/api/pay/{codes[0]}/plan", content=DEEP, headers={"content-type": "application/json"})
    assert r.status_code < 500
