from __future__ import annotations

import json
import re
from datetime import datetime

import httpx
import pytest

from app.config import load_settings
from app.db import DB
from app.greeninvoice import GreenInvoiceClient
from app.policy import TZ
from app.service import CollectService

SANDBOX = "https://sandbox.d.greeninvoice.co.il/api/v1"
OWNER_TOKEN = "test-owner-token-0123456789abcdefXYZ"  # רק לבדיקות
AUTH = {"Authorization": f"Bearer {OWNER_TOKEN}"}


def gi_doc(i: int, *, amount="1200.00", phone="050-1234567", due="2026-10-01",
           client_id=None, name="דנה כהן"):
    return {"id": f"doc{i}", "number": str(1000 + i), "type": 305, "status": 0,
            "amount": amount, "currency": "ILS", "documentDate": "2026-09-15", "dueDate": due,
            "client": {"id": client_id or f"cl{i}", "name": name, "phone": phone,
                       "emails": [f"c{i}@example.com"]}}


class FakeGreenInvoice:
    """שרת sandbox מדומה — סופר קריאות, מאמת Authorization."""

    def __init__(self, docs, page_size=2):
        self.docs = docs
        self.page_size = page_size
        self.token_calls = 0
        self.search_calls = 0
        self.expire_next = False
        self.forms = 0
        self.fail_forms = False
        self.fail_refresh = False
        self.refresh_calls = 0

    def handler(self, req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/account/token"):
            body = json.loads(req.content)
            # morning 2026: grant_type חובה. המוק דוחה גוף בלי השדה (מגן מפני רגרסיה)
            if body != {"id": "test-id", "secret": "test-secret",
                        "grant_type": "client_credentials"}:
                return httpx.Response(401, json={"errorMessage": "bad"})
            self.token_calls += 1
            return httpx.Response(200, json={"token": f"tok{self.token_calls}",
                                             "expires": 2_000_000_000})
        if req.url.path.endswith("/documents/search"):
            if not req.headers.get("authorization", "").startswith("Bearer tok"):
                return httpx.Response(401)
            if self.expire_next:
                self.expire_next = False
                return httpx.Response(401)
            self.search_calls += 1
            body = json.loads(req.content)
            if set(body["type"]) & {300, 305} and 330 not in body["type"] and \
                    set(body["status"]) == {0}:
                # חיפוש החוב הפתוח — כמו קודם, בלי סינון סוג (מלבד קבלות, שאינן חוב)
                docs = [d for d in self.docs if d.get("type") != 400]
            else:
                # ממצא 2.16: זיכויים (330) / מסמכי-המשך סגורים / קבלות (400, יעד «ששילם לא מקבל
                # תזכורת») — מסנן לפי סוג וסטטוס כמו השרת
                assert body["type"] in ([330], [305, 320], [400]), body
                docs = [d for d in self.docs if d.get("type") in body["type"]
                        and d.get("status", 0) in body["status"]]
            page = body["page"]
            ps = body["pageSize"]
            items = docs[(page - 1) * ps: page * ps]
            pages = max(1, -(-len(docs) // ps))
            return httpx.Response(200, json={"items": items, "page": page, "pages": pages,
                                             "total": len(docs), "pageSize": ps})
        if req.method == "GET" and "/documents/" in req.url.path:
            # ר-4: רענון מסמך יחיד לפני שליחה. fail_refresh ⇒ 500 (כשל רענון חוסם שליחה)
            if not req.headers.get("authorization", "").startswith("Bearer tok"):
                return httpx.Response(401)
            if self.fail_refresh:
                return httpx.Response(500)
            self.refresh_calls += 1
            doc_id = req.url.path.rsplit("/", 1)[1]
            doc = next((d for d in self.docs if d["id"] == doc_id), None)
            return httpx.Response(200, json=doc) if doc else httpx.Response(404)
        if req.url.path.endswith("/payments/form"):
            if self.fail_forms:
                return httpx.Response(500)
            body = json.loads(req.content)
            assert body["amount"] > 0 and body["custom"].startswith("doc")
            self.forms += 1
            self.last_form_amount = body["amount"]
            return httpx.Response(200, json={"errorCode": 0,
                                             "url": f"https://pay.greeninvoice.co.il/f/{body['custom']}"})
        return httpx.Response(404)


class Clock:
    def __init__(self, dt: datetime):
        self.now = dt

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock():
    # ראשון 8.11.2026 10:00 שעון ישראל
    return Clock(datetime(2026, 11, 8, 10, 0, tzinfo=TZ))


@pytest.fixture
def fake_gi():
    return FakeGreenInvoice([gi_doc(1), gi_doc(2, phone="+972-52-7654321", name="יוסי לוי"),
                             gi_doc(3, amount="0")])


@pytest.fixture
def gi_client(fake_gi):
    return GreenInvoiceClient(SANDBOX, "test-id", "test-secret",
                              transport=httpx.MockTransport(fake_gi.handler))


@pytest.fixture
def svc(gi_client, clock):
    s = load_settings({"BUSINESS_NAME": "סטודיו מאיר", "SMS_SENDER_ID": "StudioMeir",
                       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio",
                       "PUBLIC_BASE_URL": "https://gabi.example",
                       "SMS_WEBHOOK_KEY": "whk-test", "EMAIL_REPLY_TO": "owner@studio.example",
                       "EMAIL_WEBHOOK_KEY": "ewk-test",
                       "REAL_DATA_ALLOWED": "1"})   # בדיקות הלוגיקה; השער עצמו נבדק ב-test_real_data_gate
    return CollectService(s, DB(":memory:"), gi=gi_client, clock=clock)


@pytest.fixture(autouse=True)
def _revocation_ledger(monkeypatch, tmp_path_factory):
    """מבקר 288: יומן השלילות (מחוץ ל-DB) — כמו בפריסה אמיתית (נגזר מ-OPTOUT_LEDGER שחובה בנתונים אמיתיים).
    קובץ נפרד לכל בדיקה, בתיקייה משלו."""
    monkeypatch.setenv("REVOCATION_LEDGER", str(tmp_path_factory.mktemp("rev") / "revocations.jsonl"))


@pytest.fixture(scope="session")
def _gabi_keep_log_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("gabi-keep-log")


@pytest.fixture(autouse=True)
def _prepush_log_out_of_tmpdir(monkeypatch, _gabi_keep_log_dir):
    """מנהל 982: שער ה-push (24.12) שומר את הלוג המלא של pytest כשהוא נכשל — ברירת המחדל TMPDIR. בדיקות שמריצות את
    ה-hook האמיתי עם pytest מזויף אדום (573, 369, 370, …) השאירו `gabi-pytest-<sha>.log` ב-TMPDIR ⇒ שומר ה-TMPDIR
    ב-CI נפל בארבעה ג׳ובים (71ccfa6c). בבדיקות הלוג נשמר תחת basetemp של pytest."""
    monkeypatch.setenv("GABI_KEEP_LOG_DIR", str(_gabi_keep_log_dir))


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    """כל ניסיון לפתוח חיבור רשת אמיתי בבדיקות ⇒ כישלון."""
    import socket

    def boom(*a, **k):
        raise AssertionError("ניסיון חיבור רשת אמיתי בבדיקות!")

    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket.socket, "connect", boom)


@pytest.fixture(autouse=True)
def _open_review_off_by_default(monkeypatch, request):
    """שער «אישור רשימת הפתוחות» דלוק במוצר. הבדיקות הקיימות (לפניו) בונות תזכורות מיד אחרי sync ⇒
    כאן כבוי כברירת מחדל. בדיקה שמסומנת `@pytest.mark.open_review` רצה עם השער דלוק."""
    if request.node.get_closest_marker("open_review") is None:
        monkeypatch.setattr("app.config.OPEN_REVIEW_DEFAULT", "0")


@pytest.fixture(autouse=True)
def _sms_sender_verified_by_default(monkeypatch, request):
    """R5/H3: במוצר שם השולח לא מאומת עד אימות אצל הספק (אין SMS). הבדיקות הקיימות (לפני השער) שולחות SMS — גם בלי
    שם שולח ⇒ כאן השער פתוח. בדיקה שמסומנת `@pytest.mark.sender_unverified` רצה עם הכלל האמיתי."""
    if request.node.get_closest_marker("sender_unverified") is None:
        monkeypatch.setattr("app.settings_api.sender_verified", lambda s: True)


def customer_sent(svc) -> list:
    """מה שיצא **ללקוחות** (בלי התראות לבעל העסק, audience='owner' — למשל מייל על כרטיס דחוף, מבקר סבב 99)."""
    return [m for m in svc.sender.sent if m.get("audience") != "owner"]


_LINK_RE = re.compile(r"https?://\S+")


def no_links(body: str) -> str:
    """מנהל 684: גוף הודעה בלי הקישורים. הקוד הקצר (/p/…, 7 תווי base62) וטוקן ההסרה (/u/…, 22 תווים) אקראיים
    ⇒ בדיקת «המחרוזת הקצרה X לא מופיעה בגוף» נופלת במקרה כש-X יוצא בתוך הטוקן (הפעלה 119: "300"; 683: "555").
    בדיקות היעדר של מחרוזת קצרה (ספרות/אותיות לטיניות) בגוף הודעה — דרך הפונקציה הזו."""
    return _LINK_RE.sub("", body)
