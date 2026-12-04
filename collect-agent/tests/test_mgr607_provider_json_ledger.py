"""מנהל 607 · «הבא (4)» של 606 — המשך סריקת JSON: תשובות ספקים, יומן ההסרות, הודעה שמורה.

הבאגים:
- 🔴 שליחת SMS/מייל: ספק שענה 200 עם גוף JSON שאינו אובייקט (`[]`, `"ok"`, `null`, מספר) ⇒ `.get` על לא-dict ⇒
  AttributeError שבורח מ-`HttpAdapter._execute` (שתופס רק ValueError/KeyError) ⇒ נופלת כל ריצת השליחה במקום
  SendResult(ok=False, «תשובה לא צפויה»). גוף מקונן-עמוק ⇒ RecursionError (3.11) / רשימה (3.13) — אותו דבר.
- 🟠 iCount/EZcount/רווחית/חשבונית ירוקה: אותו גוף ⇒ AttributeError/TypeError במקום שגיאת ספק עם הסבר.
- 🟠 יומן ההסרות (OPTOUT_LEDGER) בשחזור: שורה מקוננת-עמוק ⇒ RecursionError (לא ValueError) ⇒ `ledger_read` נופל;
  שורה עם `reason`/`at` שאינם מחרוזת (dict/list) ⇒ sqlite InterfaceError ב-`ledger_apply` ⇒ השחזור נופל.
  וכנ"ל יומן השלילות (`revocations_read`).
- 🟡 `message_from_json`: זבל ⇒ TypeError/AttributeError/RecursionError לפי הסוג; עכשיו ValueError אחיד.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3

import httpx
import pytest

from app import jsonsafe
from app.channels import Message, message_from_json, message_to_json
from app.greeninvoice import GreenInvoiceClient, GreenInvoiceError
from app.integrations.base import EmailMessageOut, IntegrationError, SmsMessage
from app.integrations.email import ResendEmail
from app.integrations.ezcount import EZcountClient
from app.integrations.icount import ICountClient
from app.integrations.rivhit import RivhitClient
from app.integrations.sms import InforUSms, Sms019
from app.restore_guard import ledger_apply, ledger_read, revocations_read

DEEP = "[" * 5000 + "]" * 5000
NON_OBJECTS = ["[]", '"ok"', "null", "7", "true", "[{\"StatusId\": 1}]", DEEP]


def _mock(body: str, status: int = 200):
    return httpx.MockTransport(lambda r: httpx.Response(status, content=body.encode(),
                                                        headers={"content-type": "application/json"}))


# ---------- jsonsafe.loads_obj ----------
def test_loads_obj_dict_bit_identical():
    s = '{"a": 1, "b": [1, 2, {"c": "ד"}]}'
    assert jsonsafe.loads_obj(s) == json.loads(s)
    assert jsonsafe.loads_obj(s.encode()) == json.loads(s)


@pytest.mark.parametrize("s", NON_OBJECTS)
def test_loads_obj_rejects_non_object(s):
    with pytest.raises(ValueError):
        jsonsafe.loads_obj(s)


# ---------- SMS / מייל: שליחה לא נופלת ----------
@pytest.mark.parametrize("body", NON_OBJECTS)
def test_inforu_non_object_body_is_failed_result(body):
    a = InforUSms("u", "t", "Gabi", transport=_mock(body))
    r = a.send(SmsMessage("0501234567", "שלום", "k1"))
    assert r.ok is False and "תשובה לא צפויה" in r.error and not r.retryable


@pytest.mark.parametrize("body", NON_OBJECTS)
def test_019_json_non_object_body_is_failed_result(body):
    a = Sms019("u", "t", "Gabi", transport=_mock(body))
    r = a.send(SmsMessage("0501234567", "שלום", "k2"))
    assert r.ok is False and "תשובה לא צפויה" in r.error


@pytest.mark.parametrize("body", NON_OBJECTS)
def test_resend_non_object_body_is_failed_result(body):
    a = ResendEmail("re_x", "o@s.co", transport=_mock(body))
    r = a.send(EmailMessageOut(to="a@b.co", subject="s", text="t", idempotency_key="k3"))
    assert r.ok is False and "תשובה לא צפויה" in r.error


def test_providers_valid_bodies_bit_identical():
    assert InforUSms("u", "t", "Gabi", transport=_mock('{"StatusId": 1, "Data": {"MessageId": 42}}')).send(
        SmsMessage("0501234567", "x", "a")).message_id == "42"
    assert Sms019("u", "t", "Gabi", transport=_mock('{"status": 0, "shipment_id": "S9"}')).send(
        SmsMessage("0501234567", "x", "b")).message_id == "S9"
    assert ResendEmail("re_x", "o@s.co", transport=_mock('{"id": "m-1"}')).send(
        EmailMessageOut(to="a@b.co", subject="s", text="t", idempotency_key="c")).message_id == "m-1"
    r = InforUSms("u", "t", "Gabi", transport=_mock('{"StatusId": -2, "StatusDescription": "bad"}')).send(
        SmsMessage("0501234567", "x", "d"))
    assert r.ok is False and "StatusId=-2" in r.error


# ---------- מערכות הנה״ח: שגיאת ספק מוסברת ----------
@pytest.mark.parametrize("body", NON_OBJECTS)
def test_icount_non_object_is_provider_error(body):
    c = ICountClient(api_token="t", transport=_mock(body))
    with pytest.raises(IntegrationError, match="תשובה לא צפויה"):
        c._call("/doc/search", {})


@pytest.mark.parametrize("body", NON_OBJECTS)
def test_ezcount_non_object_is_provider_error(body):
    c = EZcountClient(api_key="k", developer_email="d@x.co", transport=_mock(body))
    with pytest.raises(IntegrationError, match="תשובה לא צפויה"):
        c._call({})


@pytest.mark.parametrize("body", NON_OBJECTS)
def test_rivhit_non_object_is_provider_error(body):
    c = RivhitClient(api_token="t", transport=_mock(body))
    with pytest.raises(IntegrationError, match="תשובה לא צפויה"):
        c._call("Document.List", {})


def _gi(token_body: str, doc_body: str = '{"items": []}'):
    def h(req: httpx.Request):
        body = token_body if req.url.path.endswith("/account/token") else doc_body
        return httpx.Response(200, content=body.encode())
    return GreenInvoiceClient("https://sandbox.d.greeninvoice.co.il/api/v1", "id", "sec",
                              transport=httpx.MockTransport(h))


@pytest.mark.parametrize("body", NON_OBJECTS + ['{"token": 5}', '{"token": ""}', "{}"])
def test_greeninvoice_bad_token_body(body):
    with pytest.raises(GreenInvoiceError):
        _gi(body).search_documents()


@pytest.mark.parametrize("body", NON_OBJECTS)
def test_greeninvoice_bad_search_and_get_body(body):
    c = _gi('{"token": "T", "expires": 9999999999}', body)
    with pytest.raises(GreenInvoiceError, match="תשובה לא צפויה"):
        c.search_documents()
    with pytest.raises(GreenInvoiceError, match="תשובה לא צפויה"):
        c.get_me() if hasattr(c, "get_me") else c._request("GET", "/users/me", what="users/me")


def test_greeninvoice_valid_bit_identical():
    c = _gi('{"token": "T", "expires": 9999999999}', '{"items": [], "total": 0}')
    assert c.search_documents() == {"items": [], "total": 0}


# ---------- יומן ההסרות / השלילות ----------
def _conn():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE suppressions(hash TEXT PRIMARY KEY, channel TEXT, reason TEXT, created_at TEXT)")
    c.execute("CREATE TABLE customers(id INTEGER PRIMARY KEY, phone TEXT, email TEXT, opted_out INTEGER DEFAULT 0)")
    return c


def test_ledger_read_skips_deep_line(tmp_path: pathlib.Path):
    p = tmp_path / "optout.jsonl"
    good = {"hash": "h1", "channel": "sms", "reason": "stop", "at": "2026-12-01"}
    p.write_text(DEEP + "\n" + json.dumps(good) + "\n" + '{"hash": ' + "[" * 4000 + "\n", encoding="utf-8")
    assert ledger_read(p) == [good]


@pytest.mark.parametrize("bad", [{"x": 1}, [1, 2], 7, True])
def test_ledger_apply_non_string_reason_at(tmp_path: pathlib.Path, bad):
    p = tmp_path / "optout.jsonl"
    p.write_text(json.dumps({"hash": "h2", "channel": "email", "reason": bad, "at": bad}) + "\n", encoding="utf-8")
    c = _conn()
    assert ledger_apply(c, ledger_read(p)) == 1
    assert c.execute("SELECT reason, created_at FROM suppressions").fetchone() == ("ledger", "")


def test_ledger_apply_valid_bit_identical(tmp_path: pathlib.Path):
    c = _conn()
    ledger_apply(c, [{"hash": "h3", "channel": "sms", "reason": "stop", "at": "2026-12-01T10:00:00"}])
    assert c.execute("SELECT reason, created_at FROM suppressions").fetchone() == ("stop", "2026-12-01T10:00:00")


def test_revocations_read_skips_deep_line(tmp_path: pathlib.Path):
    p = tmp_path / "rev.jsonl"
    good = {"kind": "ent_iat", "key": "k", "iat": 5}
    p.write_text(DEEP + "\n" + json.dumps(good) + "\n", encoding="utf-8")
    assert revocations_read({"REVOCATION_LEDGER": str(p)}) == [good]


# ---------- message_from_json ----------
def test_message_roundtrip_bit_identical():
    m = Message("email", "a@b.co", "גוף", subject="נ", html="<p>x</p>", unsubscribe_url="https://u")
    assert message_from_json(message_to_json(m)) == m
    assert message_from_json('{"channel": "sms", "to": "972501234567", "body": "x"}') == \
        Message("sms", "972501234567", "x")


@pytest.mark.parametrize("s", NON_OBJECTS + [
    '{"channel": "sms", "to": "1"}',                              # חסר body
    '{"channel": "sms", "to": "1", "body": "x", "evil": 1}',      # שדה לא מוכר
    '{"channel": "sms", "to": 972501234567, "body": "x"}',        # לא מחרוזת
    '{"channel": "sms", "to": "1", "body": ["x"]}',
])
def test_message_from_json_garbage_is_value_error(s):
    with pytest.raises(ValueError):
        message_from_json(s)


# ---------- ratchet-מקור ----------
@pytest.mark.parametrize("mod", ["integrations/sms.py", "integrations/email.py", "integrations/icount.py",
                                 "integrations/ezcount.py", "integrations/rivhit.py", "greeninvoice.py",
                                 "restore_guard.py", "channels.py"])
def test_no_bare_json_loads_or_response_json(mod):
    src = (pathlib.Path(__file__).resolve().parents[1] / "app" / mod).read_text(encoding="utf-8")
    assert "json.loads(" not in src and "r.json()" not in src, mod
