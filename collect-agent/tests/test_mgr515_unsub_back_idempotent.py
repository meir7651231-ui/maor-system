"""מנהל 515 (מבקר 324ℹ️, QA): `/u/{token}` — «חזרה אחורה» בדפדפן אחרי ההסרה הציגה שוב «כן, הסירו אותי»,
ושליחה חוזרת כתבה שורת `opt_out` שנייה ביומן (ועוד שורה ביומן ההסרה החיצוני, ועוד סבב ביטול/עצירה).
אחרי: GET על טוקן שההסרה שלו כבר בוצעה במלואה ⇒ 303 לעמוד «הוסרתם»; POST חוזר ⇒ אידמפוטנטי (אותה תשובה, בלי
כתיבה). הסרה בירושה (239) או חלקית ⇒ המסלול הרגיל (שמרני). קישור לכתובת קודמת (457) — לחיצה שנייה לא כותבת
`optout_old_address` שני.
"""
from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import OWNER_TOKEN, gi_doc

HTML = {"accept": "text/html"}


def _pub(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN, limiter=RateLimiter(rules={})))


def _n(svc, action):
    return svc.db.one("SELECT COUNT(*) n FROM audit WHERE action=?", (action,))["n"]


def test_back_after_unsub_shows_done_not_form(svc):
    pub = _pub(svc)
    svc.sync()
    tok = svc.new_unsub_token(1)
    first = pub.get(f"/u/{tok}", follow_redirects=False)
    assert first.status_code == 200 and "כן, הסירו אותי" in first.text
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    back = pub.get(f"/u/{tok}", follow_redirects=False)       # «חזרה אחורה» ⇒ GET על עמוד הטופס
    assert back.status_code == 303 and back.headers["location"] == f"/u/{tok}/done"
    page = pub.get(f"/u/{tok}", headers=HTML)
    assert page.status_code == 200 and "הוסרתם" in page.text and "כן, הסירו אותי" not in page.text


def test_second_post_writes_nothing(svc):
    pub = _pub(svc)
    svc.sync()
    tok = svc.new_unsub_token(1)
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    assert _n(svc, "opt_out") == 1
    supp = svc.db.one("SELECT COUNT(*) n FROM suppressions")["n"]
    audit = svc.db.one("SELECT COUNT(*) n FROM audit")["n"]
    for hdr in (HTML, {}):                                    # דפדפן + RFC 8058
        r = pub.post(f"/u/{tok}", headers=hdr, follow_redirects=False)
        assert r.status_code in (200, 303)
    assert _n(svc, "opt_out") == 1
    assert svc.db.one("SELECT COUNT(*) n FROM suppressions")["n"] == supp
    assert svc.db.one("SELECT COUNT(*) n FROM audit")["n"] == audit
    assert pub.post(f"/u/{tok}", follow_redirects=False).json() == {"unsubscribed": True}


def test_owner_opt_out_then_link_no_duplicate(svc):
    """בעל העסק הסיר (כתובות חסומות) ⇒ הלקוח לוחץ על הקישור ⇒ «הוסרתם», בלי opt_out נוסף."""
    pub = _pub(svc)
    svc.sync()
    tok = svc.new_unsub_token(1)
    svc.owner_opt_out(1)
    n = _n(svc, "opt_out")
    assert pub.get(f"/u/{tok}", follow_redirects=False).status_code == 303
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    assert _n(svc, "opt_out") == n


def test_partial_opt_out_still_completes(svc):
    """opted_out=1 אבל הכתובת לא חסומה (הסרה בירושה / חלקית) ⇒ הטופס מוצג, והלחיצה חוסמת את הכתובת."""
    pub = _pub(svc)
    svc.sync()
    tok = svc.new_unsub_token(1)
    svc.db.x("UPDATE customers SET opted_out=1 WHERE id=1")
    assert not svc.unsub_settled(tok)
    assert pub.get(f"/u/{tok}", follow_redirects=False).status_code == 200
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    c = svc.db.one("SELECT phone, email FROM customers WHERE id=1")
    assert svc.suppressed("email", c["email"])
    assert svc.unsub_settled(tok)


def test_stale_link_second_click_no_second_card(svc, clock, fake_gi):
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    svc.dispatch()
    tok = re.findall(r"/u/([A-Za-z0-9_\-]{10,})", " ".join(str(m) for m in svc.sender.sent))[0]
    fake_gi.docs[0] = gi_doc(1, phone="050-7777777")
    fake_gi.docs[0]["client"]["emails"] = ["new@example.com"]
    clock.now += timedelta(hours=1)
    svc.sync()
    pub = _pub(svc)
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    assert _n(svc, "optout_old_address") == 1
    assert pub.get(f"/u/{tok}", follow_redirects=False).status_code == 303
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    assert _n(svc, "optout_old_address") == 1
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 0
    assert not svc.suppressed("email", "new@example.com")


def test_unknown_token_unchanged(svc):
    pub = _pub(svc)
    assert pub.get("/u/" + "x" * 24).status_code == 404
    assert pub.post("/u/" + "x" * 24, headers=HTML).status_code == 404
    assert svc.unsub_settled("x" * 24) is False


def test_source_guard():
    src = (Path(__file__).resolve().parents[1] / "app" / "service.py").read_text(encoding="utf-8")
    body = src.split("    def unsubscribe(self, token: str) -> bool:", 1)[1].split("\n    def ", 1)[0]
    assert "self._unsub_settled(c, cust)" in body
    main = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
    assert "svc.unsub_settled(token)" in main
