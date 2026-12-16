"""מנהל 834 — המשך 831: שאר הקוראים הרב-שאילתיים לא קורסים (500) כשכתיבה נוחתת באמצע הקריאה.

831 תיקן את `/dashboard` (KeyError כשייבוא CSV כתב לקוח בין שתי שאילתות) ורשם ב-BACKLOG שאותו דפוס «כנראה» קיים
בקוראים אחרים — בלי לבדוק. כאן המיפוי, כבדיקה קבועה: לכל קורא (GET) מריצים את הקריאה שוב ושוב, ובכל הרצה
thread אחר מבצע כתיבה אמיתית מיד אחרי השאילתה ה-k של הקורא (ייבוא CSV של לקוח חדש + אישור רשימה + plan ·
הודעה נכנסת מלקוח · אישור תזכורת + שליחה · הוספת לקוח וחשבונית). אף קורא לא מחזיר 500.

הממצא בהפעלה 834: אפס קריסות — אף קורא מלבד הדשבורד לא מאנדקס מילון לפי מזהה שהגיע משאילתה מאוחרת יותר.
לכן לא נוסף lock (לא נועלים בלי כשל מוכח: lock ארוך חוסם webhook / סנכרון). הבדיקה נועלת את זה קדימה:
קורא חדש שיניח עקביות בין שאילתות ייפול כאן, לא ב-CI תלוי-תזמון.

מה הבדיקה **לא** מוכיחה: עקביות התוכן (קורא יכול להחזיר תמונה «תפורה» משני רגעים בלי לקרוס), וכתיבות שלא
נוסו כאן (סנכרון API עם שינויי סכום, מחיקה לפי שמירה). נקודות ההזרקה הן גבולות `db.q` / `db.one` בלבד.
"""
from __future__ import annotations

import itertools
import threading

import pytest
from fastapi.testclient import TestClient

from app import morning
from app.demo import build_demo_service, run_csv_scenario
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

_CSV_HEAD = "מספר מסמך,שם לקוח,טלפון,מייל,יתרה לתשלום,מטבע,תאריך,תאריך לתשלום\r\n"
_INBOUND = ["כבר שילמתי", "אפשר בתשלומים?", "אני רוצה לשלם", "זה לא החוב שלי", "אשלם ביום ראשון"]


class _Rig:
    """שירות דמו (מקור CSV) + לקוח HTTP + הזרקת כתיבה אחרי השאילתה ה-k של ה-thread הקורא."""

    def __init__(self, monkeypatch):
        monkeypatch.setenv("SOURCE_SYSTEM", "csv")
        self.svc, _, _ = build_demo_service()
        run_csv_scenario(self.svc, out=lambda s: None)
        for i, text in enumerate(_INBOUND):   # שיחות + טיוטות + הסדר מוצע ⇒ /plans ו-/conversation/drafts לא ריקים
            self.svc.inbox.handle("sms", self._phones()[i % len(self._phones())], text)
        self.api = TestClient(create_app(self.svc, owner_token=OWNER_TOKEN), headers=AUTH,
                              raise_server_exceptions=False)
        self.n = itertools.count(1)
        self.count, self.fire_at, self.writer, self.thread = 0, None, None, None
        self.writer_errors: list[str] = []
        self.landed = 0            # כמה כתיבות הסתיימו בזמן שהקורא עוד באמצע (לא נחסמו ב-lock)
        real_q = self.svc.db.q

        def q(sql, args=()):
            out = real_q(sql, args)
            if not getattr(threading.current_thread(), "_gabi_writer", False):
                self.count += 1
                if self.count == self.fire_at:
                    t = threading.Thread(target=self._run_writer, daemon=True)
                    t._gabi_writer = True
                    self.thread = t
                    t.start()
                    t.join(2)
                    self.landed += not t.is_alive()
            return out

        monkeypatch.setattr(self.svc.db, "q", q)

    def _phones(self) -> list[str]:
        return [r["phone"] for r in self.svc.db.q("SELECT phone FROM customers WHERE phone!='' ORDER BY id")]

    def _run_writer(self):
        try:
            self.writer()
        except Exception as e:   # noqa: BLE001 — כתיבה שנדחתה (למשל אין מה לאשר) אינה נושא הבדיקה; נספרת
            self.writer_errors.append(repr(e)[:160])

    # ---- הכותבים (כולם דרך הקוד האמיתי, מלבד w_raw שמדמה batch של סנכרון) ----
    def w_raw(self):
        k = next(self.n)
        with self.svc.db.batch():
            cid = self.svc.db.x("INSERT INTO customers(external_id,name,phone,email) VALUES(?,?,?,?)",
                                (f"race-c{k}", f"לקוחה {k}", f"05{k % 10}-0000{100 + k % 900}", f"n{k}@example.com"))
            self.svc.db.x("INSERT INTO invoices(external_id,number,doc_type,amount_agorot,currency,issued,due,"
                          "customer_id,status,source) VALUES(?,?,305,50000,'ILS','2026-10-01','2026-10-15',?,"
                          "'open','csv')", (f"race-i{k}", str(9000 + k), cid))

    def w_csv(self):
        k = next(self.n)
        phone = f"05{k % 10}-0000{100 + k % 900}"
        row = f'{8000 + k},"חדשה {k}",{phone},m{k}@example.com,500.00,ILS,2026-10-01,2026-10-15\r\n'
        r = self.svc.import_csv((_CSV_HEAD + row).encode("cp1255"), actor="owner:race")
        assert r["imported"] == 1, r
        pending = [x["id"] for x in self.svc.open_list()["pending"]]
        if pending:
            self.svc.confirm_open_list(pending, [], actor="owner:race")
        self.svc.plan()

    def w_inbound(self):
        k = next(self.n)
        phones = self._phones()
        self.svc.inbox.handle("sms", phones[k % len(phones)], _INBOUND[k % len(_INBOUND)])

    def w_approve_send(self):
        r = self.svc.db.one("SELECT id FROM reminders WHERE status='pending_approval' AND block_reason IS NULL "
                            "ORDER BY id LIMIT 1")
        if r:
            self.svc.approve(r["id"], "owner:race", confirm_open=True, confirm_amount=True)
        self.svc.dispatch()

    def read(self, reader, fire_at=None):
        self.count, self.fire_at, self.thread = 0, fire_at, None
        out = reader(self)
        if self.thread:
            self.thread.join(10)
            assert not self.thread.is_alive(), "הכותב נשאר תקוע"
        return out


def _get(path):
    def reader(rig):
        r = rig.api.get(path.format(rid=rig.svc.db.one("SELECT MIN(id) i FROM reminders")["i"],
                                    cid=rig.svc.db.one("SELECT MIN(id) i FROM customers")["i"]))
        assert r.status_code == 200, f"{path} ⇒ {r.status_code}: {r.text[:300]}"
    return reader


def _morning_summary(rig):
    morning._summary(rig.svc)


READERS = {
    "/reminders": _get("/reminders"),
    "/reminders?view=list": _get("/reminders?view=list"),
    "/reminders?view=summary": _get("/reminders?view=summary"),
    "/reminders/{rid}/preview": _get("/reminders/{rid}/preview"),
    "/open-list": _get("/open-list"),
    "/customers": _get("/customers"),
    "/customers/{cid}/data": _get("/customers/{cid}/data"),
    "/dsr": _get("/dsr"),
    "/outbox": _get("/outbox"),
    "/owner/inbox": _get("/owner/inbox"),
    "/plans": _get("/plans"),
    "/audit": _get("/audit"),
    "/export": _get("/export"),
    "/conversation/drafts": _get("/conversation/drafts"),
    "/conversation/drafts?status=all": _get("/conversation/drafts?status=all"),
    "morning._summary": _morning_summary,
}
WRITERS = ("w_csv", "w_inbound", "w_approve_send", "w_raw")


def _fire_points(n: int) -> list[int]:
    """כל גבול שאילתה עד 12; מעבר לזה — דגימה (קוראים של מאות שאילתות), תמיד כולל הגבול האחרון."""
    pts = list(range(1, min(n, 12) + 1)) + list(range(19, n, max(7, n // 12)))
    return sorted({*pts, n} - {0})


@pytest.fixture
def rig(monkeypatch):
    return _Rig(monkeypatch)


@pytest.mark.open_review
@pytest.mark.parametrize("name", list(READERS))
def test_reader_never_500_when_write_lands_mid_read(rig, name):
    reader = READERS[name]
    rig.read(reader)
    base = rig.count
    assert base >= 1, "הקורא לא ביצע אף שאילתה — ההזרקה לא בודקת כלום"
    fired = 0
    for w in WRITERS:
        rig.writer = getattr(rig, w)
        for k in _fire_points(base):
            rig.read(reader, fire_at=k)            # הקורא עצמו מוודא 200 / בלי חריגה
            fired += rig.thread is not None
    assert fired >= len(WRITERS), "הכתיבה לא הוזרקה"
    assert rig.landed, "אף כתיבה לא נחתה באמצע הקריאה — הבדיקה לא בדקה את החלון"
    # הכותבים באמת כתבו (אחרת «לא קרס» ריק מתוכן): לקוחות חדשים מהייבוא ומה-batch
    assert rig.svc.db.one("SELECT COUNT(*) n FROM customers WHERE external_id LIKE 'race-c%'")["n"] >= 1
    assert rig.svc.db.one("SELECT COUNT(*) n FROM invoices WHERE number LIKE '80%'")["n"] >= 1, rig.writer_errors[:3]


@pytest.mark.open_review
def test_control_injection_catches_the_831_bug(rig, monkeypatch):
    """בקרה: אותה הזרקה כן תופסת את הבאג של 831 — הדשבורד בלי ה-lock קורס כשלקוח נכתב באמצע."""
    monkeypatch.setattr(rig.svc, "dashboard", rig.svc._dashboard)   # הגוף שלפני 831
    rig.read(lambda r: r.svc.dashboard())
    base = rig.count
    rig.writer = rig.w_raw
    crashed = 0
    for k in range(1, base + 1):
        try:
            rig.read(lambda r: r.svc.dashboard(), fire_at=k)
        except KeyError:
            crashed += 1
    assert crashed, "ההזרקה לא שחזרה את KeyError של 831 — הרתמה עיוורת"


def test_control_dashboard_blocks_the_writer(rig):
    """הדשבורד (831) הוא היחיד שנועל: הכותב ממתין עד סוף הקריאה, ולכן לא «נוחת» באמצע."""
    rig.read(lambda r: r.svc.dashboard())
    rig.writer = rig.w_raw
    rig.landed = 0
    real_join = threading.Thread.join
    try:
        threading.Thread.join = lambda self, timeout=None: real_join(self, 0.2 if timeout == 2 else timeout)
        rig.read(lambda r: r.svc.dashboard(), fire_at=3)
    finally:
        threading.Thread.join = real_join
    assert rig.thread is not None and rig.landed == 0
