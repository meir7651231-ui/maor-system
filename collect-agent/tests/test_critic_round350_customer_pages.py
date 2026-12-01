"""מבקר סבב 350 (אבן דרך): מנהל 546/547 + עמודי הלקוח (/p/ תשלום, /u/ הסרה). אין ממצא חדש.

נבדק [מאומת]:
  ✓ 546 (348ℹ️): טבלת החשבוניות ב-360px וב-320px — עמודת הסכום גלויה במלואה (₪1,200 / 24.90 / 29.90).
  ✓ /u/: POST פעמיים ⇒ 303 ל-done (אידמפוטנטי); GET אחרי ההסרה ⇒ 303 ל-done (לא מציע שוב «הסירו אותי»);
    טוקן מפוברק (22 תווים) ⇒ 404.
  ✓ /p/: קוד באותיות גדולות / קוד+תו / 500 תווים / %00 ⇒ 404 (בלי 5xx); פעולה לא מוכרת ⇒ 400; כל POST ⇒ 303 (PRG);
    «done?a=stop» מוצג רק כשהלקוח באמת הוסר; לקוח שהוסר עדיין יכול לשלם (302 לעמוד התשלום) ולדווח «שילמתי».
  ✓ קודים: /p/ 7 תווים [a-z0-9] (~7.8×10¹⁰), /u/ 22 תווים; הגבלת קצב public_link 60/דקה ל-IP (IPv6 ⇒ /64).
  ℹ️ /p/{code}/plan עם n=999 / n=-1 (שדה מוסתר שנערך) ⇒ כרטיס «פריסה ב-999 תשלומים» לבעל העסק; ההצעה עצמה מוגבלת
    ע״י max_installments של המנוע.
"""
from __future__ import annotations

import re

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN


def _links(svc):
    svc.sync()
    svc.plan()
    text = "\n".join(m["body"] for r in svc.db.q("SELECT id FROM reminders") for m in svc.preview(r["id"])["messages"])
    codes = sorted(set(re.findall(r"/p/([A-Za-z0-9_-]+)", text)))
    toks = sorted(set(re.findall(r"/u/([A-Za-z0-9_-]{16,64})", text)))
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False, follow_redirects=False)
    return api, codes, toks


def test_unsubscribe_idempotent_and_settled(svc, fake_gi):
    api, _, toks = _links(svc)
    h = {"Accept": "text/html"}
    assert [api.post(f"/u/{toks[0]}", headers=h).status_code for _ in range(2)] == [303, 303]
    r = api.get(f"/u/{toks[0]}")
    assert r.status_code == 303 and r.headers["location"].endswith("/done")
    assert api.get("/u/" + "A" * 22).status_code == 404


def test_paylink_garbage_codes_never_500(svc, fake_gi):
    api, codes, _ = _links(svc)
    c = codes[0]
    for path in (f"/p/{c.upper()}", f"/p/{c}x", "/p/" + "a" * 500, "/p/%00"):
        assert api.get(path).status_code == 404
    assert api.post(f"/p/{c}/zzz").status_code == 400
    assert api.post(f"/p/{c.upper()}/paid").status_code == 404


def test_opted_out_customer_can_still_pay(svc, fake_gi):
    api, codes, toks = _links(svc)
    api.post(f"/u/{toks[0]}", headers={"Accept": "text/html"})
    cid = svc.db.one("SELECT id FROM customers WHERE opted_out=1")["id"]
    code = svc.db.one("SELECT short_code FROM invoices WHERE customer_id=? AND short_code IS NOT NULL",
                      (cid,))["short_code"]
    assert api.get(f"/p/{code}/pay").status_code == 302
    assert api.post(f"/p/{code}/paid").status_code == 303
