"""מבקר סבב 465 · ZZZZZZZZ עדיין פתוח (מילת הסרה תקנית כפסוקית לפני הבטחה). עיצוב 36fd3599 (שמות ספקי SMS מחוץ לממשק
— ui.html, web/src, כרטיסים ישנים במאגר) נבדק: ה-SmsProvider נשאר רק כמזהה טכני בקבצי הטיפוס; עומד.
תחום חדש — שלמות קובץ העיון (סעיף 13):
AAAAAAAAA — `customer_data_export` לא כולל את **בקשות הפרטיות של הלקוח עצמו** (טבלת `dsr`: סוג, מתי התקבלה, מועד
אחרון, סטטוס, מתי טופלה). זה מידע עליו/ה (העסק רושם ומתזמן את בקשותיו/ה), והקובץ גם לא מזכיר שהוא הושמט
(ההערה מונה רק מפתחות גישה / כרטיסים משותפים / צד שלישי). לקוחה ששואלת «מה עשיתם עם הבקשה שלי» לא רואה אותה בעיון.
בעלים: גבייה סוכן · `app/service.py` → `customer_data_export` (+ `app/dsr.py`).
הצעה: מפתח `privacy_requests` (kind / received_at / due_at / status / done_at — בלי `note` הפנימית, כמו legal_hold).
בקרה: הייצוא עצמו עובד ומחזיר את הלקוחה.
"""
import pytest

from app import dsr


def _seed(svc):
    svc.db.x("INSERT INTO customers(name, phone) VALUES('דנה כהן', '050-1234567')")
    cid = svc.db.one("SELECT id FROM customers")["id"]
    dsr.open_request(svc, cid, "deletion", "owner", "התקשרה לעובדת", actor="owner")
    return cid


@pytest.mark.xfail(strict=True, reason="AAAAAAAAA: קובץ העיון לא כולל את בקשות הפרטיות של הלקוחה")
def test_access_export_lists_own_privacy_requests(svc):
    cid = _seed(svc)
    out = svc.customer_data_export(cid)
    reqs = out.get("privacy_requests") or out.get("dsr") or []
    assert [r["kind"] for r in reqs] == ["deletion"]
    assert all("note" not in r for r in reqs)


def test_control_export_works_and_request_exists(svc):
    cid = _seed(svc)
    assert svc.customer_data_export(cid)["customer"]["name"] == "דנה כהן"
    assert svc.db.one("SELECT COUNT(*) c FROM dsr WHERE customer_id=?", (cid,))["c"] == 1
