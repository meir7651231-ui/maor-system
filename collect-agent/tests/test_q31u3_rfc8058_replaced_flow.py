"""הכרעת Grok 22.12 (q31-u3): POST /u/{token} בלי `Accept: text/html` = one-click לפי RFC 8058 ⇒ JSON
{"unsubscribed": true}; עם `Accept: text/html` (כפתור הדף בדפדפן) ⇒ 303 לדף «הוסרתם». הסט הנעול #31 לא נערך — הציפייה
המתוקנת היא q31b-u3, והמריץ (`evals/csv_flows.py`) מציג את q31-u3 «הוחלף ב-q31b-u3» ולא סופר אותו ככישלון."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from evals.csv_flows import replaced_ids
from tests.conftest import OWNER_TOKEN

HELDOUT = Path(__file__).resolve().parent.parent / "evals" / "heldout"


def _token(svc):
    svc.sync()
    cid = svc.db.one("SELECT id, email FROM customers WHERE email IS NOT NULL AND email<>'' ORDER BY id")
    return svc.new_unsub_token(cid["id"], "email", cid["email"]), cid["id"]


def test_rfc8058_one_click_json(svc):
    tok, cid = _token(svc)
    r = TestClient(create_app(svc, owner_token=OWNER_TOKEN)).post(f"/u/{tok}")
    assert r.status_code == 200 and r.json() == {"unsubscribed": True}
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cid,))["opted_out"] == 1


def test_browser_gets_html_redirect(svc):
    tok, _ = _token(svc)
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    r = c.post(f"/u/{tok}", headers={"Accept": "text/html"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith("/done")
    assert "text/html" in c.get(r.headers["location"]).headers["content-type"]


def test_runner_marks_q31_u3_replaced():
    rep = replaced_ids(HELDOUT)
    assert rep.get("q31-u3") == "q31b-u3" and rep.get("q31-b-5") == "q31b-b-5"
