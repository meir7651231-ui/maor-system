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

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import OWNER_TOKEN
from tests.test_critic_round239_inherited_optout import DANA, MICHAL, _row, _sent_to_dana

XF = pytest.mark.xfail(strict=True, reason="527: קישור הנמען המקורי מת אחרי מעבר-חזרה ב-CSV")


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


@XF
def test_moved_back_landing_shows_open_debt(svc, clock):
    _, code, _ = _moved_back(svc, clock)
    info = svc.landing(code)
    assert info["open"] is True and not info.get("moved")


@XF
def test_moved_back_paid_claim_is_not_moved_card(svc, clock):
    api, code, dana = _moved_back(svc, clock)
    api.post(f"/p/{code}/paid", data={}, follow_redirects=False)
    api.post(f"/p/{code}/paid", data={}, follow_redirects=False)
    assert not svc.db.q("SELECT 1 FROM messages WHERE intent='landing_moved' AND customer_id=?", (dana,))
