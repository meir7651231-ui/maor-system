"""מנהל 751 · סגירת DDDDDDDDDD (מבקר 495): סנכרון מתוך webhook רץ ב-threadpool, עם מיזוג (coalescing).

- בקשה אחרת נענית בזמן שהסנכרון רץ (גם ב-webhook של מקור שאינו חשבונית ירוקה).
- פרץ webhooks ⇒ לכל היותר סנכרון אחד רץ ואחד ממתין; הממתין מתחיל אחרי שכל האירועים שהצטרפו אליו התקבלו.
- כשל בסנכרון ⇒ כל הממתינים מקבלים {"ok": false} ושורת audit, והסנכרון הבא עובד.
- אותו שירות דרך כמה event loops (TestClient בלי `with`) לא נתקע.
"""
from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import replace

import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN

GI = "/webhooks/greeninvoice?k=gwk-test"


def _app(svc, monkeypatch, sync):
    svc.s = replace(svc.s, gi_webhook_key="gwk-test")
    monkeypatch.setattr(svc, "sync", sync)
    return create_app(svc, owner_token=OWNER_TOKEN)


def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")


def test_sync_runs_off_the_event_loop_thread(svc, monkeypatch):
    seen = []
    app = _app(svc, monkeypatch, lambda: (seen.append(threading.get_ident()), {"open": 1})[1])

    async def run():
        async with _client(app) as c:
            r = await c.post(GI, json={"id": "d1"})
            return r, threading.get_ident()

    r, loop_thread = asyncio.run(run())
    assert r.status_code == 200 and r.json() == {"ok": True, "sync": {"open": 1}}
    assert seen and seen[0] != loop_thread


def test_burst_is_coalesced_to_running_plus_one(svc, monkeypatch):
    calls = []

    def sync():
        calls.append(time.monotonic())
        time.sleep(0.3)
        return {"n": len(calls)}

    app = _app(svc, monkeypatch, sync)

    async def run():
        async with _client(app) as c:
            first = asyncio.create_task(c.post(GI, json={"id": "d0"}))
            await asyncio.sleep(0.1)                     # הראשון כבר רץ
            t_burst = time.monotonic()
            rest = [asyncio.create_task(c.post(GI, json={"id": f"d{i}"})) for i in range(1, 5)]  # מגביל: 6 לדקה
            out = await asyncio.gather(first, *rest)
            return out, t_burst

    out, t_burst = asyncio.run(run())
    assert all(r.status_code == 200 and r.json()["ok"] for r in out)
    assert len(calls) == 2, f"ציפינו לשני סנכרונים, היו {len(calls)}"
    assert calls[1] >= t_burst                           # הסנכרון השני התחיל אחרי שהפרץ התקבל
    assert out[0].json()["sync"] == {"n": 1}
    assert {r.json()["sync"]["n"] for r in out[1:]} == {2}
    # כל אירוע נרשם ביומן, גם כשהסנכרון מוזג
    n = svc.db.conn.execute("SELECT COUNT(*) FROM audit WHERE action='gi_webhook'").fetchone()[0]
    assert n == 5


def test_webhook_after_idle_starts_a_fresh_sync(svc, monkeypatch):
    calls = []
    app = _app(svc, monkeypatch, lambda: (calls.append(1), {"n": len(calls)})[1])

    async def run():
        async with _client(app) as c:
            a = await c.post(GI, json={"id": "a"})
            b = await c.post(GI, json={"id": "b"})
            return a.json(), b.json()

    a, b = asyncio.run(run())
    assert a["sync"] == {"n": 1} and b["sync"] == {"n": 2}


def test_failure_reaches_all_waiters_and_next_sync_recovers(svc, monkeypatch):
    state = {"fail": True, "calls": 0}

    def sync():
        state["calls"] += 1
        time.sleep(0.2)
        if state["fail"]:
            raise RuntimeError("secret provider detail")
        return {"open": 0}

    app = _app(svc, monkeypatch, sync)

    async def run():
        async with _client(app) as c:
            first = asyncio.create_task(c.post(GI, json={"id": "x0"}))
            await asyncio.sleep(0.05)
            rest = [asyncio.create_task(c.post(GI, json={"id": f"x{i}"})) for i in (1, 2)]
            bad = await asyncio.gather(first, *rest)
            state["fail"] = False
            good = await c.post(GI, json={"id": "x9"})
            return bad, good

    bad, good = asyncio.run(run())
    assert [r.status_code for r in bad] == [200, 200, 200]
    assert all(r.json() == {"ok": False} for r in bad)
    assert all("secret" not in r.text for r in bad)
    assert good.json() == {"ok": True, "sync": {"open": 0}}
    assert state["calls"] == 3
    n = svc.db.conn.execute(
        "SELECT COUNT(*) FROM audit WHERE action='gi_webhook_sync_failed'").fetchone()[0]
    assert n == 3


def test_source_webhook_does_not_block_the_loop(svc, monkeypatch):
    # מנהל 842: היה סף שעון-קיר (took < 0.7 מול sync של שנייה) — נכשל ב-CI עמוס (0.77s, Python 3.11) בלי באג.
    # עכשיו מבני: ה-sync ממתין לאירוע שמשתחרר רק אחרי ש-/health נענה. לולאה חסומה ⇒ ההמתנה פוקעת ⇒ כישלון.
    release, state = threading.Event(), {"timed_out": False}

    def sync():
        if not release.wait(10.0):
            state["timed_out"] = True
        return {"open": 0}

    svc.s = replace(svc.s, source_webhook_key="swk-test", source_system="icount")
    monkeypatch.setattr(svc, "sync", sync)
    app = create_app(svc, owner_token=OWNER_TOKEN)

    async def run():
        async with _client(app) as c:
            hook = asyncio.create_task(c.post("/webhooks/source/icount?k=swk-test", json={"docnum": "7"}))
            await asyncio.sleep(0.1)
            h = await c.get("/health")
            pending = not hook.done()
            release.set()
            r = await hook
            return r, h.status_code, pending

    r, status, pending = asyncio.run(run())
    assert r.status_code == 200 and r.json()["ok"] is True, r.text
    assert status == 200 and pending and not state["timed_out"], "/health חיכה לסיום ה-sync"


def test_same_app_across_event_loops(svc, monkeypatch):
    calls = []
    app = _app(svc, monkeypatch, lambda: (calls.append(1), {"n": len(calls)})[1])
    c = TestClient(app)                                  # בלי `with` ⇒ event loop חדש לכל בקשה
    for i in range(3):
        r = c.post(GI, json={"id": f"l{i}"})
        assert r.status_code == 200 and r.json() == {"ok": True, "sync": {"n": i + 1}}

    async def run():
        async with _client(app) as ac:
            return (await ac.post(GI, json={"id": "l9"})).json()

    assert asyncio.run(run()) == {"ok": True, "sync": {"n": 4}}


def test_bad_key_or_body_never_starts_a_sync(svc, monkeypatch):
    calls = []
    app = _app(svc, monkeypatch, lambda: (calls.append(1), {})[1])
    c = TestClient(app)
    assert c.post("/webhooks/greeninvoice?k=wrong", json={"id": "d"}).status_code == 403
    assert c.post(GI, json={}).status_code == 400
    assert c.post(GI, content=b"{not json").status_code == 400
    assert calls == []
