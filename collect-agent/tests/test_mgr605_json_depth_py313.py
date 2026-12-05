"""מנהל 605 — CI אדום ב-3.13 בלבד (7 ריצות, מ-c4b260df): נתיבי ה-fail-safe של 598–604 נשענו על RecursionError
של `json.loads` בקינון עמוק; מ-3.13 המפענח עמיד ⇒ `[[[[…` (5K) מתפענח בהצלחה ⇒ webhook מקור 200 (צ׳׳ל 400),
/api/pay 500 (jsonable_encoder של FastAPI רקורסיבי על ה-input), עזרי JSON-שמור מחזירים רשימה מקוננת במקום None.
התיקון: `app/jsonsafe.loads` — תקרת קינון אחידה (DeepJSONError ⊂ ValueError) בכל גרסה, ומטפל-וולידציה שנופל
לגרסה בלי input כשהקידוד קורס. הבדיקות כאן רצות זהה ב-3.11 וב-3.13."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import jsonsafe
from app.main import create_app
from tests.conftest import OWNER_TOKEN

APP = Path(__file__).resolve().parent.parent / "app"


def test_shallow_identical_to_json_loads():
    for s in ('{"a":[1,{"b":"[[[["}]}', "[]", "1", '"x"', b'{"k":"\\"]]"}', "[" * 256 + "]" * 256):
        assert jsonsafe.loads(s) == json.loads(s)


@pytest.mark.parametrize("s", ["[" * 257 + "]" * 257, "[" * 5000 + "]" * 5000, '{"a":' * 2000 + "1" + "}" * 2000,
                               b"[" * 5000 + b"]" * 5000, "[" * 300])
def test_deep_raises_valueerror_every_version(s):
    with pytest.raises(ValueError):
        jsonsafe.loads(s)
    with pytest.raises(jsonsafe.DeepJSONError):
        jsonsafe.loads(s)


def test_brackets_inside_strings_ignored():
    s = json.dumps({"t": "[" * 5000, "u": 'a\\"[[[' * 400})
    assert jsonsafe.loads(s)["t"] == "[" * 5000


def test_non_string_same_typeerror():
    for v in (None, 5, [1]):
        with pytest.raises(TypeError):
            jsonsafe.loads(v)
    assert jsonsafe.depth_exceeds(None) is False


def test_no_bare_json_loads_in_failsafe_modules():
    """ratchet: המודולים שבהם RecursionError משמש כ-fail-safe מפענחים רק דרך jsonsafe (גם request.json())."""
    for name in ("main.py", "service.py", "inbox.py", "orbit_connect.py", "orbit_entitlement.py"):
        src = (APP / name).read_text(encoding="utf-8")
        assert not re.search(r"(?<![\w.])json\.loads\(", src), name
        assert "await request.json()" not in src, name


def test_deep_body_on_model_endpoint_is_4xx_not_500(svc):
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    h = {"authorization": f"Bearer {OWNER_TOKEN}", "content-type": "application/json"}
    for body in (b"[" * 5000 + b"]" * 5000, b'{"a":' * 2000 + b"1" + b"}" * 2000):
        r = c.post("/inbound", content=body, headers=h)
        assert r.status_code in (400, 422), r.status_code   # 3.11: FastAPI json_invalid ⇒ 400 · 3.13: מתפענח ⇒ 422
        assert "Traceback" not in r.text


def test_normal_validation_error_unchanged(svc):
    """קלט רגיל לא-תקין ⇒ המטפל המקורי של FastAPI (כולל input), לא הגרסה המקוצרת."""
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    h = {"authorization": f"Bearer {OWNER_TOKEN}", "content-type": "application/json"}
    r = c.post("/inbound", content=b'{"zzz":1}', headers=h)
    assert r.status_code == 422
    assert any("input" in e for e in r.json()["detail"])
