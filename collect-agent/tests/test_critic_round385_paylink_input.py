"""מבקר סבב 385: עמוד התשלום הציבורי (/p/{code}, /pay, /api/pay). ממצא BBBBB 🟡.

נבדק [מאומת]:
  ✓ קוד שבוטל (`revoke_short_codes`) ⇒ 404 אחיד בכל הנתיבים (/p, /p/pay, /p/done, /pay, /pay/go, /api/pay,
    POST paid/stop) — אותו עמוד כמו קוד שלא קיים (1902 בתים), בלי שם/סכום/מספר חשבונית.
  ✓ ניחוש: 62⁷ קודים + public_link 60/דקה ל-IP (IPv6 ⇒ /64) — לא מעשי.
  ✓ «שילמתי» כפול ⇒ דדופ 30 דק׳ תחת נעילה; PRG 303; קוד של לקוח אחר שהחשבונית עברה אליו ⇒ _moved_landing
    (כרטיס לבעל העסק, הלקוח הנוכחי לא נגעת). CSRF: הקוד הוא הסוד — טופס חיצוני צריך לדעת אותו.
  ✓ 595: סשנים שפגו נמחקים בכל כניסה (השוואה ב-fromisoformat).
BBBBB 🟡 `app/main.py` → `paylink_post` / `pay_action`: קלט לא תקין בנתיב ציבורי ולא מאומת:
  - גוף שאינו UTF-8 ⇒ 500 (`.decode()` בלי errors);
  - n=«²» (isdigit אמת, int נכשל) / 5000 ספרות ⇒ 400 עם הודעת החריגה של Python לחייב
    («invalid literal for int()…», «Exceeds the limit (4300 digits)…»).
"""
from __future__ import annotations

import pytest

from tests.test_critic_round350_customer_pages import _links

FORM = {"content-type": "application/x-www-form-urlencoded"}


def test_revoked_code_is_uniform_404(svc, fake_gi):
    api, codes, _ = _links(svc)
    c = codes[0]
    cid = svc.db.one("SELECT customer_id FROM invoices WHERE short_code=?", (c,))["customer_id"]
    assert svc.revoke_short_codes(cid, "test") >= 1
    nx = api.get("/p/zzzzzzz")
    for p in (f"/p/{c}", f"/pay/{c}", f"/p/{c}/done?a=paid"):
        r = api.get(p)
        assert r.status_code == 404 and r.text == nx.text
    for p in (f"/p/{c}/pay", f"/api/pay/{c}", f"/pay/{c}/go"):
        assert api.get(p).status_code == 404
    assert api.post(f"/p/{c}/paid").status_code == 404
    assert api.post(f"/api/pay/{c}/stop").status_code == 404


@pytest.mark.xfail(strict=True, reason="BBBBB: גוף שאינו UTF-8 ⇒ 500 בנתיב ציבורי")
def test_non_utf8_form_body_not_500(svc, fake_gi):
    api, codes, _ = _links(svc)
    r = api.post(f"/p/{codes[0]}/plan", content=b"n=\xff\xfe", headers=FORM)
    assert r.status_code < 500


@pytest.mark.xfail(strict=True, reason="BBBBB: הודעת חריגה של Python מוצגת לחייב")
def test_bad_installments_no_python_error_text(svc, fake_gi):
    api, codes, _ = _links(svc)
    c = codes[0]
    bodies = [
        api.post(f"/p/{c}/plan", content="n=²".encode(), headers=FORM).text,
        api.post(f"/p/{c}/plan", content=b"n=" + b"9" * 5000, headers=FORM).text,
        api.post(f"/api/pay/{c}/plan", json={"installments": "²"}).text,
    ]
    for t in bodies:
        assert "int()" not in t and "digits" not in t
