"""מבקר סבב 485: TTTTTTTTT עדיין פתוח + SSSSSSSSS ב-/auth/reauth + עמידות מטפל שגיאות הוולידציה.

נבדק [מאומת]:
  ✗ TTTTTTTTT (484) עדיין פתוח — אין commit תיקון.
  ✓ team: שינוי תפקיד / השבתה / הפעלה / איפוס-כניסה — בעלים בלבד + `_fresh_auth` (403 + X-Gabi-Reauth). wipe:
    כל טבלת `CREATE TABLE` באפליקציה נמחקת (מלבד suppressions / audit / access_log — במכוון, DPA §11).
    ratelimit: כל נתיבי `{code}` / `{token}` הציבוריים בקבוצת public_link. UI: `esc` מקודד `& < > " '`.
  🟡 UUUUUUUUU · app/main.py → `_validation_error` (מנהל 605 תפס רק RecursionError):
    מחרוזת JSON עם surrogate בודד («\\ud800» — escape חוקי ב-JSON) ⇒ pydantic דוחה (422), אבל המטפל של FastAPI
    מחזיר את ה-`input` בגוף התשובה ⇒ `JSONResponse.render` זורק UnicodeEncodeError («surrogates not allowed») ⇒ **500**.
    כל נתיב עם מודל: POST /auth/login (סיסמה), /webhooks/email (ציבורי, לפני בדיקת המפתח). הכשלון ב-login לא
    נספר (fails=0, בלי login_locks) — בלי אורקל (גם מייל לא-קיים ⇒ 500). צפוי: כמו 605 — נפילת קידוד ⇒ אותן
    שגיאות בלי input/ctx ⇒ 422.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN

LOGIN_SURR = '{"email":"staff@s.example","password":"abc\\ud800defghij","code":"000000"}'
EMAIL_SURR = '{"from_addr":"\\ud800@x.example","subject":"s","text":"t"}'


def _api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)


def test_plain_validation_error_is_422(svc):
    r = _api(svc).post("/auth/login", json={"email": "a@b.example", "password": "x" * 12, "code": 123456})
    assert r.status_code == 422


@pytest.mark.parametrize("path,body", [("/auth/login", LOGIN_SURR), ("/webhooks/email?k=x", EMAIL_SURR)])
def test_lone_surrogate_is_422_not_500(svc, path, body):
    r = _api(svc).post(path, content=body, headers={"content-type": "application/json"})
    assert r.status_code == 422


# --- מנהל 739: התיקון + אותה משפחה ---

KEY_SURR = '{"email":"staff@s.example","password":"abcdefghijkl","code":"000000","\\ud800":{"a":1}}'
BOTH_SURR = '{"email":"\\udfff","password":"\\ud800","code":"\\ud83d"}'
NAN_BODY = '{"email":"staff@s.example","password":NaN,"code":"000000"}'


@pytest.mark.parametrize("body", [LOGIN_SURR, KEY_SURR, BOTH_SURR, NAN_BODY])
def test_bad_login_bodies_never_500(svc, body):
    r = _api(svc).post("/auth/login", content=body, headers={"content-type": "application/json"})
    assert r.status_code in (401, 422)
    r.content.decode("utf-8")  # הגוף הוא UTF-8 תקין


def test_surrogate_fallback_body_has_no_input(svc):
    r = _api(svc).post("/auth/login", content=LOGIN_SURR, headers={"content-type": "application/json"})
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert detail and all(set(e) == {"type", "loc", "msg"} for e in detail)
    assert "abc" not in r.text  # הסיסמה שנשלחה לא חוזרת בגוף


def test_surrogate_in_field_name_of_webhook_is_422(svc):
    body = '{"\\ud800":"x","subject":"s","text":"t"}'
    r = _api(svc).post("/webhooks/email?k=x", content=body, headers={"content-type": "application/json"})
    assert r.status_code == 422
