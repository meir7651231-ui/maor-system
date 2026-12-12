"""מבקר סבב 527 (🟡, גבי חיבורים): חשבונית שעברה ב-CSV ללקוח אחר וחזרה ⇒ הקישור /p/ של הלקוח המקורי «מת».

[מאומת] תזכורת על 9001 יצאה לדנה עם `/p/<code>`. קובץ CSV עם טלפון שגוי (מיכל) מעביר את 9001 למיכל ⇒ הקוד
של דנה מסובב והגיבוב שלו נרשם ב-audit `csv_contact_changed` (280). בעל העסק מתקן ומעלה שוב את הקובץ עם הטלפון
של דנה ⇒ 9001 חוזרת לדנה (מעבר שני, audit חדש). דנה לוחצת בקישור שבהודעה שקיבלה — החוב רשום שוב **על שמה**:
  · `/p/<code>` ⇒ `_moved_landing` (הקוד כבר לא על אף חשבונית) ⇒ "open": False, בלי סכום לתשלום;
  · `/p/<code>/pay` ⇒ 409 «אין קישור תשלום זמין» — הלקוחה שרוצה לשלם לא יכולה;
  · «שילמתי» ⇒ כרטיס `landing_moved` לבעל העסק: «…לפני שהחשבונית עברה ללקוח/ה אחר/ת. שום דבר לא שונה» —
    שקר: החשבונית אצל דנה, וטענת התשלום שלה לא משהה אותה (התזכורות ממשיכות).
`_moved_landing` מחפש רק את ה-audit האחרון שה-old_code_sha שלו תואם, ולא בודק אם החשבונית חזרה בינתיים ל-`from`.
מצופה: החשבונית שוב אצל הנמען המקורי (`inv.customer_id == from`) ⇒ העמוד מתנהג כקישור רגיל שלו (תשלום/«שילמתי»).
✓ נבדק בלי ממצא: מעבר חד-כיווני (280) — עדיין תקין; הלקוח השני (מיכל) לא מקבל דבר מהקישור של דנה.
רכיב: app/service.py → _moved_landing (אין בדיקת `inv.customer_id == from` אחרי מעבר-חזרה).
"""
from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import OWNER_TOKEN
from tests.test_critic_round239_inherited_optout import DANA, MICHAL, _row, _sent_to_dana


def _moved_back(svc, clock):
    _sent_to_dana(svc, clock)
    code = svc.db.one("SELECT short_code FROM invoices WHERE number='9001'")["short_code"]
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("מיכל לוי", MICHAL))
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("דנה כהן", DANA))
    dana = svc.db.one("SELECT id FROM customers WHERE phone=?", (DANA,))["id"]
    assert svc.db.one("SELECT customer_id FROM invoices WHERE number='9001'")["customer_id"] == dana
    assert svc.db.one("SELECT status FROM invoices WHERE number='9001'")["status"] == "open"
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})))
    return api, code, dana


def test_one_way_move_still_dead_link(svc, clock):
    """שומר (280): מעבר חד-כיווני ⇒ הקישור הישן לא מציע תשלום."""
    _sent_to_dana(svc, clock)
    code = svc.db.one("SELECT short_code FROM invoices WHERE number='9001'")["short_code"]
    svc.import_csv(_row("מיכל לוי", MICHAL))
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})))
    assert api.get(f"/p/{code}/pay", follow_redirects=False).status_code == 409


def test_moved_back_landing_shows_open_debt(svc, clock):
    _, code, _ = _moved_back(svc, clock)
    info = svc.landing(code)
    assert info["open"] is True and not info.get("moved")


def test_moved_back_paid_claim_is_not_moved_card(svc, clock):
    api, code, dana = _moved_back(svc, clock)
    api.post(f"/p/{code}/paid", data={}, follow_redirects=False)
    api.post(f"/p/{code}/paid", data={}, follow_redirects=False)
    assert not svc.db.q("SELECT 1 FROM messages WHERE intent='landing_moved' AND customer_id=?", (dana,))


# ---- הכרעת ראש צוות 8.12 (גבי backend): הקישור הישן של הנמען המקורי חי; הלקוח שבאמצע לא רואה דבר ----

def test_moved_back_pay_link_works(svc, clock):
    api, code, _ = _moved_back(svc, clock)
    assert api.get(f"/p/{code}/pay", follow_redirects=False).status_code == 302
    view = api.get(f"/api/pay/{code}").json()
    assert view["open"] is True and view["can_pay"] is True and view["currency"] == "ILS"


def test_moved_back_paid_claim_reaches_dana(svc, clock):
    api, code, dana = _moved_back(svc, clock)
    assert api.post(f"/p/{code}/paid", data={}, follow_redirects=False).status_code == 303
    assert svc.db.q("SELECT 1 FROM messages WHERE customer_id=? AND body LIKE '%שילמתי%'", (dana,))


def test_middle_customer_link_dead_after_move_back(svc, clock):
    """מיכל קיבלה קישור בזמן שהחשבונית הייתה אצלה ⇒ אחרי החזרה לדנה הקישור שלה לא מציע תשלום ולא מראה חוב."""
    _sent_to_dana(svc, clock)
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("מיכל לוי", MICHAL))
    inv = svc.db.one("SELECT * FROM invoices WHERE number='9001'")
    m_code = svc._short_code(inv)
    clock.now += timedelta(hours=1)
    svc.import_csv(_row("דנה כהן", DANA))
    info = svc.landing(m_code)
    assert info["open"] is False and info.get("moved") and info["pay_url"] is None
    assert info["_cust"]["phone"] == MICHAL
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})))
    assert api.get(f"/p/{m_code}/pay", follow_redirects=False).status_code == 409


def test_revoked_codes_not_revived(svc, clock):
    """ביטול קודים לנמען אחרי המעבר (163 — כתובת שגויה, זר מחזיק בקוד) ⇒ הקוד הישן לא קם לתחייה."""
    _, code, dana = _moved_back(svc, clock)
    svc.db.x("UPDATE invoices SET short_code='ZZnew01' WHERE number='9001'")
    assert svc.revoke_short_codes(dana, "test") == 1
    info = svc.landing(code)
    assert info["open"] is False and info.get("moved")


def test_one_way_moved_api_pay_no_500(svc, clock):
    _sent_to_dana(svc, clock)
    code = svc.db.one("SELECT short_code FROM invoices WHERE number='9001'")["short_code"]
    svc.import_csv(_row("מיכל לוי", MICHAL))
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})),
                     raise_server_exceptions=False)
    assert api.get(f"/api/pay/{code}").status_code != 500
