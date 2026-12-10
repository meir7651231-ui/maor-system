"""מבקר 496 · EEEEEEEEEE: שני סנכרונים במקביל חולקים את מונה המסמכים הפגומים ⇒ חשבונית פתוחה נסגרת כ«שולמה».

`CollectService.sync` מאפס `self.gi.__dict__["malformed"] = 0` בתחילתו, סופר בזמן המשיכה מהספק, וקורא את
המונה **אחרי** המשיכה כדי להחליט `full=not bad` (critic 44: מסמך פגום ⇒ לא סוגרים כלום בסנכרון הזה).
המונה יושב על אובייקט הספק המשותף ואין נעילה ברמת השירות. מאז 751 הסנכרון של ה-webhook רץ ב-threadpool,
במקביל ל-«סנכרון עכשיו» (POST /sync, גם הוא ב-threadpool) ולעבודת הבוקר; המיזוג של 751 מכסה רק webhooks.
סנכרון B שמתחיל אחרי ש-A סיים למשוך (למשל בזמן ש-A מושך את פרופיל העסק) מאפס את המונה ⇒ A קורא 0 ⇒
`full=True` ⇒ המסמך הפגום (חוב פתוח אמיתי) נסגר אצלנו כ«שולם», בלי התראה לבעל העסק — והתזכורות ללקוח
שעדיין חייב נעצרות. מצופה: נעילת-סנכרון אחת בשירות (`threading.Lock` סביב `sync`) או מונה מקומי לריצה.
"""
from __future__ import annotations

import threading

import pytest


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEE: מונה malformed משותף בין סנכרונים מקבילים")
def test_concurrent_sync_does_not_close_malformed_open_invoice(svc, fake_gi, monkeypatch):
    svc.sync()
    assert svc.db.one("SELECT COUNT(*) n FROM invoices WHERE status='open'")["n"] == 2
    fake_gi.docs[1]["amount"] = "NaN"            # 1002: חוב פתוח שהגיע פגום מהספק

    b_fetching, release = threading.Event(), threading.Event()
    box: dict = {}
    orig_handler = fake_gi.handler

    def handler(req):
        if box.get("b") is threading.current_thread() and req.url.path.endswith("/documents/search"):
            b_fetching.set()                     # B כבר איפס את המונה ועכשיו מושך מהספק
            release.wait(10)
        return orig_handler(req)

    monkeypatch.setattr(svc.gi._http._transport, "handler", handler)
    orig_adopt = svc.adopt_source_business_name

    def adopt(*a, **k):                          # A סיים למשוך; B («סנכרון עכשיו») מתחיל ברגע הזה
        if "b" not in box:
            box["b"] = t = threading.Thread(target=lambda: box.setdefault("rb", _safe(svc.sync)))
            t.start()
            assert b_fetching.wait(10)
        return orig_adopt(*a, **k)

    monkeypatch.setattr(svc, "adopt_source_business_name", adopt)
    try:
        svc.sync()                               # A (למשל ה-webhook ב-threadpool)
    finally:
        release.set()
        box["b"].join(10)

    st = {x["number"]: x["status"] for x in svc.db.q("SELECT number, status FROM invoices")}
    assert st["1002"] == "open", "חוב פתוח שהגיע פגום נסגר כ«שולם» בגלל סנכרון מקביל"


def _safe(fn):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        return e
