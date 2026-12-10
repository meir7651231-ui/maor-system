"""מבקר סבב 486: תקיפת 739 (UUUUUUUUU) + surrogate בודד שמגיע מהמקור (חשבונית ירוקה) ולא מהמשתמש.

נבדק [מאומת]:
  ✓ 739 UUUUUUUUU: surrogate בודד בגוף JSON ⇒ 422 (string_unicode) בכל נתיב עם מודל — /auth/login, /customers/{cid}/dsr,
    /inbound, /conversation/inbound; /webhooks/email ⇒ 403 (מפתח). גם הנתיבים שקוראים JSON גולמי (PUT /settings,
    /api/settings — business_name / email_reply_to / sms_sender_id) ⇒ 422. בלי 500, בלי החזרת הקלט.
  ℹ️ PUT /api/settings עם extra_holidays «2026-12-25\\ud800» ⇒ 422 עם הודעת פייתון גולמית
    («'utf-8' codec can't encode…»).
  🟠 VVVVVVVVV · app/service.py → sync (כתיבת `customers` / `clean_client_name`), דרך app/greeninvoice.py:
    שם לקוח מחשבונית ירוקה עם surrogate בודד — escape חוקי ב-JSON, ונוצר בפועל כשמערכת חיצונית חותכת אימוג׳י
    באמצע זוג UTF-16 («דנה 😀» ⇒ «דנה \\ud83d») ⇒ ה-INSERT ל-SQLite זורק UnicodeEncodeError ⇒ **כל הסנכרון נכשל**:
    POST /sync ⇒ 409 עם הודעת קודק גולמית, ו-0 לקוחות / 0 חשבוניות נקלטים — גם שני הלקוחות התקינים לפני ואחרי.
    מסמך פגום אחד במקור עוצר את כל הגבייה של העסק עד שמישהו מתקן אותו בחשבונית ירוקה. צפוי: הניקוי
    (`clean_client_name` / `sanitize_field`) מסיר / מחליף surrogate בודד, או שהמסמך הבודד מדולג עם דיווח — והשאר נקלט.
"""
from __future__ import annotations

import json as _json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN, gi_doc

CUT_EMOJI = "דנה " + "\ud83d"   # «דנה 😀» שנחתך באמצע זוג UTF-16


@pytest.fixture
def escaped_json(monkeypatch):
    """ה-API האמיתי מחזיר JSON עם escapes (\\ud83d); ה-mock של httpx מקודד UTF-8 ונופל לפני האפליקציה."""
    orig = httpx.Response.__init__

    def init(self, status_code, *a, json=None, **k):
        if json is not None:
            k["content"] = _json.dumps(json).encode()
            k.setdefault("headers", {"content-type": "application/json"})
        orig(self, status_code, *a, **k)
    monkeypatch.setattr(httpx.Response, "__init__", init)


def _sync(svc, fake_gi, middle_name):
    fake_gi.docs[:] = [gi_doc(1, client_id="c1", name="רחל לוי", phone="050-1234501"),
                       gi_doc(2, client_id="c2", name=middle_name, phone="050-1234502"),
                       gi_doc(3, client_id="c3", name="משה כהן", phone="050-1234503")]
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    r = api.post("/sync", headers={"authorization": f"Bearer {OWNER_TOKEN}"})
    names = {x["name"] for x in svc.db.q("SELECT name FROM customers")}
    return r, names


def test_clean_source_syncs_all(svc, fake_gi, escaped_json):
    r, names = _sync(svc, fake_gi, "דנה כהן")
    assert r.status_code == 200 and {"רחל לוי", "משה כהן", "דנה כהן"} <= names


@pytest.mark.xfail(strict=True, reason="מבקר 486 VVVVVVVVV — surrogate בודד בשם מהמקור מפיל את כל הסנכרון")
def test_cut_emoji_name_does_not_block_sync(svc, fake_gi, escaped_json):
    _r, names = _sync(svc, fake_gi, CUT_EMOJI)
    assert {"רחל לוי", "משה כהן"} <= names
