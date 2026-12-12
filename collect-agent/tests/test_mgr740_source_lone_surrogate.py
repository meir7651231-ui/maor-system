"""מנהל 740 (מבקר 486 VVVVVVVVV): surrogate בודד בתשובת ספק (escape חוקי ב-JSON) לא מפיל את הסנכרון.

`jsonsafe.loads_obj(…, scrub=True)` מחליף surrogate בודד ב-U+FFFD בכל תשובות הספקים; `clean_client_name` מסיר
את תו-ההחלפה מהשם שמוצג לחייב. קלט בלי surrogate ⇒ ביט-זהה."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app import jsonsafe
from app.security import clean_client_name

APP = Path(__file__).resolve().parent.parent / "app"
LONE = "\ud83d"


def _raw(obj) -> bytes:
    return json.dumps(obj).encode()          # ensure_ascii ⇒ «\\ud83d» כ-escape, כמו ה-API האמיתי


def test_scrub_replaces_lone_surrogate_everywhere():
    out = jsonsafe.loads_obj(_raw({"a": "x" + LONE, "l": [LONE, {"k" + LONE: "\udc00y"}], "n": 5}), scrub=True)
    assert out == {"a": "x�", "l": ["�", {"k�": "�y"}], "n": 5}
    json.dumps(out, ensure_ascii=False).encode("utf-8")      # ניתן לקידוד ⇒ SQLite לא יזרוק


def test_valid_pair_and_plain_text_untouched():
    src = {"name": "דנה 😀", "id": "c1", "amount": 12.5, "items": [None, True]}
    assert jsonsafe.loads_obj(_raw(src), scrub=True) == src
    assert jsonsafe.loads_obj(json.dumps(src, ensure_ascii=False), scrub=True) == src


def test_default_is_unchanged_without_scrub():
    assert jsonsafe.loads_obj(_raw({"a": LONE}))["a"] == LONE


def test_str_input_with_escape_is_scrubbed():
    assert jsonsafe.loads_obj('{"a":"\\uDFFF"}', scrub=True) == {"a": "�"}


def test_id_with_surrogate_does_not_collapse_to_clean_id():
    out = jsonsafe.loads_obj(_raw({"id": "c" + LONE}), scrub=True)
    assert out["id"] != "c" and out["id"].startswith("c")


def test_not_object_still_raises_with_scrub():
    with pytest.raises(ValueError):
        jsonsafe.loads_obj(_raw([LONE]), scrub=True)


@pytest.mark.parametrize("raw,want", [("דנה �", "דנה"), ("דנה " + LONE, "דנה"), ("�רחל� לוי", "רחל לוי"),
                                      ("�", ""), ("דנה כהן", "דנה כהן")])
def test_client_name_drops_broken_char(raw, want):
    assert clean_client_name(raw) == want


@pytest.mark.parametrize("rel", ["greeninvoice.py", "integrations/ezcount.py", "integrations/icount.py",
                                 "integrations/rivhit.py", "integrations/email.py", "integrations/sms.py"])
def test_every_provider_response_is_scrubbed(rel):
    """הגנת-מקור: אין `loads_obj(` בקובצי הספקים בלי scrub=True."""
    src = (APP / rel).read_text(encoding="utf-8")
    calls = [ln for ln in src.splitlines() if "loads_obj(" in ln and "import" not in ln]
    assert calls and all("scrub=True" in ln for ln in calls), calls


def test_sync_keeps_the_broken_customer_with_clean_name(svc, fake_gi, monkeypatch):
    """מקצה לקצה: שלושת הלקוחות נקלטים, והשם הפגום נשמר נקי («דנה»), בלי surrogate ובלי תו-החלפה."""
    import httpx
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import OWNER_TOKEN, gi_doc
    orig = httpx.Response.__init__

    def init(self, status_code, *a, json=None, **k):
        if json is not None:
            k["content"] = _raw(json)
            k.setdefault("headers", {"content-type": "application/json"})
        orig(self, status_code, *a, **k)
    monkeypatch.setattr(httpx.Response, "__init__", init)
    fake_gi.docs[:] = [gi_doc(1, client_id="c1", name="רחל לוי", phone="050-1234501"),
                       gi_doc(2, client_id="c2", name="דנה " + LONE, phone="050-1234502"),
                       gi_doc(3, client_id="c3", name="משה כהן", phone="050-1234503")]
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    r = api.post("/sync", headers={"authorization": f"Bearer {OWNER_TOKEN}"})
    assert r.status_code == 200
    names = sorted(x["name"] for x in svc.db.q("SELECT name FROM customers"))
    assert names == sorted(["רחל לוי", "דנה", "משה כהן"])
    assert svc.db.q("SELECT COUNT(*) AS n FROM invoices")[0]["n"] == 3
