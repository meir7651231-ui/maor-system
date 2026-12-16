"""מנהל 759 (מ-751): התקרה על webhook של morning / מקור עברה מ*קריאות* ל*התחלות סנכרון*.

היה: `gi_webhook_global` = 6 קריאות מאומתות לדקה ⇒ בפרץ קבלות של סוף חודש ה-webhook השביעי נענה 429 (נשען על
ניסיון חוזר של הספק). מאז 751 הקריאות ממוזגות לסנכרון אחד רץ + אחד ממתין, כך שקריאה כבר אינה sync.
עכשיו: 600 קריאות מאומתות לדקה (הגנת עומס בלבד) · `gi_sync_start` = 6 התחלות סנכרון לדקה; מעבר לה הסנכרון נדחה
(לא מבוטל) וה-webhook נענה מיד `{"ok": true, "queued": true}`.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import replace
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import DEFAULT_RULES, RateLimiter, Rule
from tests.conftest import OWNER_TOKEN


async def _until(cond, timeout=10.0):
    """מנהל 823: המתנה-עד-תנאי במקום sleep קבוע — runner איטי מאריך את ההמתנה, לא מכשיל את הבדיקה."""
    end = time.monotonic() + timeout
    while not cond() and time.monotonic() < end:
        await asyncio.sleep(0.02)
    return cond()

GI = "/webhooks/greeninvoice?k=gwk-test"
SRC = "/webhooks/source/icount?k=swk-test"


def _app(svc, monkeypatch, sync, **rules):
    svc.s = replace(svc.s, gi_webhook_key="gwk-test", source_webhook_key="swk-test", source_system="icount")
    monkeypatch.setattr(svc, "sync", sync)
    rl = RateLimiter(rules={**DEFAULT_RULES, **rules})
    return create_app(svc, owner_token=OWNER_TOKEN, limiter=rl)


def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")


def _audit(svc, action):
    return svc.db.conn.execute("SELECT COUNT(*) FROM audit WHERE action=?", (action,)).fetchone()[0]


def test_default_rules():
    assert DEFAULT_RULES["gi_sync_start"] == Rule(6, 60)
    assert DEFAULT_RULES["gi_webhook_global"].limit >= 600


def test_month_end_burst_of_sequential_webhooks_is_never_429(svc, monkeypatch):
    """40 קבלות ברצף בדקה אחת, בכללי ברירת המחדל: אף 429; לכל היותר 6 סנכרונים; כל אירוע נרשם."""
    calls = []
    app = _app(svc, monkeypatch, lambda: calls.append(1) or {"open": 0})

    async def run():
        async with _client(app) as c:
            return [await c.post(GI, json={"id": f"d{i}"}) for i in range(40)]

    rs = asyncio.run(run())
    assert [r.status_code for r in rs] == [200] * 40
    assert all(r.json() == {"ok": True, "sync": {"open": 0}} for r in rs[:6])
    assert all(r.json() == {"ok": True, "queued": True} for r in rs[6:])
    assert len(calls) == 6
    assert _audit(svc, "gi_webhook") == 40


def test_deferred_sync_runs_once_budget_frees_and_covers_all_queued(svc, monkeypatch):
    calls = []
    app = _app(svc, monkeypatch, lambda: calls.append(time.monotonic()) or {"n": len(calls)},
               gi_sync_start=Rule(1, 3.0))   # מנהל 801 / 823: חלון רחב — בלי רעד תזמון ב-CI

    async def run():
        async with _client(app) as c:
            t0 = time.monotonic()
            first = await c.post(GI, json={"id": "a"})
            queued = [await c.post(GI, json={"id": f"q{i}"}) for i in range(5)]
            answered = time.monotonic() - t0
            n_before = len(calls)
            assert await _until(lambda: len(calls) >= 2)
            after = await c.post(GI, json={"id": "z"})
            return first, queued, answered, n_before, after

    first, queued, answered, n_before, after = asyncio.run(run())
    assert first.json() == {"ok": True, "sync": {"n": 1}}
    assert all(r.status_code == 200 and r.json() == {"ok": True, "queued": True} for r in queued)
    # מנהל 823: היה < 0.35 ש׳ מול חלון של 1 ש׳ — סף מוחלט צר ב-runner איטי. עכשיו חצי חלון (1.5 מתוך 3 ש׳).
    assert answered < 1.5, "הנדחים נענו מיד, בלי להחזיק חיבור עד שמתפנה מקום"
    assert n_before == 1
    # הסנכרון הנדחה רץ פעם אחת בלבד עבור חמשת הנדחים, ורק אחרי שהחלון התפנה
    assert len(calls) == 2 and calls[1] - calls[0] >= 2.9
    assert after.json() == {"ok": True, "queued": True}   # התקרה נצרכה ע״י הסנכרון הנדחה


def test_deferred_sync_starts_after_the_last_queued_event(svc, monkeypatch):
    """הסנכרון הנדחה מתחיל אחרי שהאירוע האחרון שהצטרף אליו התקבל ⇒ המצב שהוא קורא כולל אותו."""
    calls = []
    app = _app(svc, monkeypatch, lambda: calls.append(time.monotonic()) or {}, gi_sync_start=Rule(1, 2.0))

    async def run():
        async with _client(app) as c:
            await c.post(GI, json={"id": "a"})
            await c.post(GI, json={"id": "b"})
            await asyncio.sleep(0.15)
            r = await c.post(GI, json={"id": "c"})
            got = time.monotonic()
            assert await _until(lambda: len(calls) >= 2)
            return r, got

    r, got = asyncio.run(run())
    assert r.json() == {"ok": True, "queued": True}
    assert len(calls) == 2 and calls[1] > got


def test_waiter_behind_running_sync_gets_queued_when_budget_runs_out(svc, monkeypatch):
    """webhook שמחכה מאחורי סנכרון רץ: כשתורו מגיע והתקרה מלאה ⇒ נענה queued, והסנכרון רץ ברקע."""
    calls = []

    def sync():
        calls.append(1)
        time.sleep(0.2)
        return {"n": len(calls)}

    # מנהל 822: החלון היה 0.5 ש׳ מול סנכרון של 0.2 ש׳ ⇒ ב-runner איטי (CI, Python 3.11, 6545f4e8) החלון פג לפני
    # שהגיע תור הממתין, והוא הריץ סנכרון בעצמו במקום queued. חלון 2 ש׳ משאיר מרווח של ~1.8 ש׳; הלוגיקה לא השתנתה.
    app = _app(svc, monkeypatch, sync, gi_sync_start=Rule(1, 2.0))

    async def run():
        async with _client(app) as c:
            first = asyncio.create_task(c.post(GI, json={"id": "a"}))
            await asyncio.sleep(0.05)
            second = await c.post(GI, json={"id": "b"})
            n = len(calls)
            a = await first
            for _ in range(60):
                if len(calls) >= 2:
                    break
                await asyncio.sleep(0.1)
            return a, second, n

    a, second, n = asyncio.run(run())
    assert a.json() == {"ok": True, "sync": {"n": 1}}
    assert second.json() == {"ok": True, "queued": True} and n == 1
    assert len(calls) == 2


def test_deferred_failure_is_audited_and_next_sync_recovers(svc, monkeypatch):
    state = {"n": 0}

    def sync():
        state["n"] += 1
        if state["n"] == 2:
            raise RuntimeError("secret provider detail")
        return {"n": state["n"]}

    app = _app(svc, monkeypatch, sync, gi_sync_start=Rule(1, 0.3))

    async def run():
        async with _client(app) as c:
            await c.post(GI, json={"id": "a"})
            q = await c.post(GI, json={"id": "b"})
            assert await _until(lambda: state["n"] >= 2)   # הסנכרון הנדחה רץ ונכשל
            await asyncio.sleep(0.45)                       # החלון (0.3 ש׳) שהוא צרך מתפנה
            return q, await c.post(GI, json={"id": "c"})

    q, good = asyncio.run(run())
    assert q.json() == {"ok": True, "queued": True}
    row = svc.db.conn.execute("SELECT detail FROM audit WHERE action='webhook_sync_failed'").fetchall()
    assert len(row) == 1 and "RuntimeError" in row[0][0] and "secret" not in row[0][0]
    assert _audit(svc, "gi_webhook_sync_failed") == 0   # אף ממתין לא קיבל כשל — כולם כבר נענו queued
    assert good.json() == {"ok": True, "sync": {"n": 3}}


def test_gi_and_source_share_the_sync_budget(svc, monkeypatch):
    calls = []
    app = _app(svc, monkeypatch, lambda: calls.append(1) or {}, gi_sync_start=Rule(1, 60))

    async def run():
        async with _client(app) as c:
            return await c.post(GI, json={"id": "a"}), await c.post(SRC, json={"id": "b"})

    a, b = asyncio.run(run())
    assert a.json() == {"ok": True, "sync": {}}
    assert b.status_code == 200 and b.json() == {"ok": True, "queued": True}
    assert len(calls) == 1 and _audit(svc, "source_webhook") == 1


def test_rejected_requests_do_not_consume_the_sync_budget(svc, monkeypatch):
    calls = []
    app = _app(svc, monkeypatch, lambda: calls.append(1) or {}, gi_sync_start=Rule(1, 60))
    c = TestClient(app)
    assert c.post("/webhooks/greeninvoice?k=guess", json={"id": "x"}).status_code == 403
    assert c.post(GI, content=b"{not json").status_code == 400
    assert c.post(GI, json={"no": "id"}).status_code == 400
    assert c.post("/webhooks/source/rivhit?k=swk-test", json={"id": "x"}).status_code == 404
    assert c.post(GI, json={"id": "real"}).json() == {"ok": True, "sync": {}}
    assert len(calls) == 1


def test_request_cap_still_protects_against_flood_with_valid_key(svc, monkeypatch):
    app = _app(svc, monkeypatch, lambda: {}, gi_webhook_global=Rule(3, 60))
    c = TestClient(app)
    assert [c.post(GI, json={"id": f"d{i}"}).status_code for i in range(4)] == [200, 200, 200, 429]


def test_limiter_without_sync_rule_never_defers(svc, monkeypatch):
    """מגביל מותאם בלי הכלל gi_sync_start (בדיקות ישנות / פריסה מותאמת) ⇒ בלי דחייה, כמו לפני 759."""
    svc.s = replace(svc.s, gi_webhook_key="gwk-test")
    calls = []
    monkeypatch.setattr(svc, "sync", lambda: calls.append(1) or {})
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})))
    assert all(c.post(GI, json={"id": f"d{i}"}).json() == {"ok": True, "sync": {}} for i in range(10))
    assert len(calls) == 10


def test_source_guard():
    src = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    assert 'rl.check("gi_sync_start", "*")' in src
    body = src[src.index("async def _webhook_sync"):src.index('@app.post("/webhooks/greeninvoice")')]
    assert body.index('rl.check("gi_sync_start"') < body.index("run_in_threadpool(svc.sync)")
    assert src.count('return {"ok": True, "queued": True}') == 2
