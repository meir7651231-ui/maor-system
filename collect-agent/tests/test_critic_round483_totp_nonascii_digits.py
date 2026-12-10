"""מבקר סבב 483: תקיפת 735 (RRRRRRRRR) + שער ההתחברות (TOTP) מול ספרות שאינן ASCII.

נבדק [מאומת]:
  ✓ 735 RRRRRRRRR: מספר מסמך «pay.page» / «inv-7.club» / «INV.live» / «ORD.US» / «INV.mobi» ⇒ לא מוצג (SMS, /p, שיחה —
    הכול דרך `customer_doc_number`). בלי חסימת-שווא: «2026.12», «A-12.5», «INV-2026.001», «SO.123», «PO.77»,
    «INV.2026» נשמרים; «1001.0» מ-Excel ⇒ «1001». המפתח ב-DB (`clean_doc_number`) לא השתנה ⇒ איחוד CSV↔API ביט-זהה.
  ✓ מדיניות שליחה: 3 חשבוניות פתוחות של אותו לקוח ⇒ תזכורת אחת מאוחדת, לא 3. `plans.propose` — סכום מדויק
    לאגורה, תאריכים נחתכים לסוף חודש (31.1 ⇒ 28.2 / 29.2 בשנה מעוברת).
  🟠 SSSSSSSSS · app/totp.py → verify (`code.isdigit()` ⇒ `hmac.compare_digest` על str לא-ASCII):
    `str.isdigit` מקבל ספרות ערביות-הודיות «١٢٣٤٥٦», פרסיות «۱۲۳۴۵۶», מלאות-רוחב «１２３４５６» ו-«²»;
    `hmac.compare_digest` על מחרוזת לא-ASCII זורק TypeError. ⇒ ב-`Users.login` / `reauth`, רק **כשהסיסמה נכונה**
    (`verify` רץ רק אחרי `check_pw`) הבקשה קורסת: POST /auth/login ⇒ 500 במקום 401, וכשלון לא נספר
    (`fails` / נעילת IP לא עולים). ⇒ אורקל-סיסמה: 500 = «הסיסמה נכונה» בלי קוד 2FA ובלי לשרוף ניסיון; ועובד/ת עם
    מקלדת ערבית/פרסית מקבל/ת שגיאת שרת. צפוי: ספרות לא-ASCII ⇒ None (או נרמול ל-ASCII), אותו 401 כמו קוד שגוי.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.secretbox import generate_key
from app.users import Users
from tests.conftest import OWNER_TOKEN

PW = "correct-horse-battery-9"
NON_ASCII = ["١٢٣٤٥٦", "۱۲۳۴۵۶", "１２３４５６"]


def _api(svc, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    Users(svc.db, svc.clock).create("staff@s.example", "עובד", PW)
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)


def test_wrong_ascii_code_is_401(svc, monkeypatch):
    api = _api(svc, monkeypatch)
    r = api.post("/auth/login", json={"email": "staff@s.example", "password": PW, "code": "000000"})
    assert r.status_code == 401


@pytest.mark.xfail(strict=True, reason="מבקר 483 SSSSSSSSS — סיסמה נכונה + ספרות לא-ASCII ⇒ 500 (אורקל)")
@pytest.mark.parametrize("code", NON_ASCII)
def test_login_non_ascii_code_same_as_wrong_code(svc, monkeypatch, code):
    api = _api(svc, monkeypatch)
    good_pw = api.post("/auth/login", json={"email": "staff@s.example", "password": PW, "code": code})
    bad_pw = api.post("/auth/login", json={"email": "staff@s.example", "password": PW + "x", "code": code})
    assert good_pw.status_code == bad_pw.status_code == 401
