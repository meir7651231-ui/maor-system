"""BACKLOG מנהל 712 (1334): DLR «Blocked» של InforU נרשם ככישלון מסירה + כרטיס «נחסם» בלבד, בלי הסרה — בעוד
ש-019 (push `blacklist` / DLR 201 «נחסם לפי בקשה») מסירים את המספר. החוזה של InforU לא מאומת ⇒ נבנה מאחורי דגל
`INFORU_BLOCKED_SUPPRESS` (**כבוי כברירת מחדל** — היום לא משתנה):
  · דלוק + «Blocked» ⇒ אותו טיפול כמו 019 קוד 201 (`_dlr_019_blacklist`): המספר **שאליו נשלחה ההודעה** נחסם
    (suppression `carrier_blacklist`) והלקוח מוסר.
  · דלוק + «Failed» ⇒ בלי הסרה (רק «נחסם» מסיר).
  · DLR מוקדם (לפני רשומת השליחה) נשמר ב-dlr_pending עם blacklist ⇒ מוחל גם לספק inforu.
"""
from __future__ import annotations

from dataclasses import replace

from app.config import load_settings
from app.inforu_mock import InforUMock
from tests.test_inforu_dlr import URL, api, via_backup  # noqa: F401  (fixtures)


def _opted_out(svc, cid):
    return svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cid,))["opted_out"]


def _phone_suppressed(svc, row):
    import json
    to = json.loads(row["payload"])["to"]
    return svc.suppressed("sms", to)


def _on(svc):
    svc.s = replace(svc.s, inforu_blocked_suppress=True)


def test_default_off(monkeypatch):
    monkeypatch.delenv("INFORU_BLOCKED_SUPPRESS", raising=False)
    assert load_settings().inforu_blocked_suppress is False
    monkeypatch.setenv("INFORU_BLOCKED_SUPPRESS", "true")
    assert load_settings().inforu_blocked_suppress is True


def test_flag_off_blocked_is_not_opt_out(api, svc, via_backup):  # noqa: F811
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], "Blocked"))
    assert not _opted_out(svc, via_backup["customer_id"]) and not _phone_suppressed(svc, via_backup)
    cat = svc.db.one("SELECT delivery_category FROM messages WHERE id=?", (via_backup["id"],))[0]
    assert cat == "blocked"    # מבקר 569 נשמר


def test_flag_on_blocked_suppresses_like_019_201(api, svc, via_backup):  # noqa: F811
    _on(svc)
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], "Blocked"))
    assert _opted_out(svc, via_backup["customer_id"]) and _phone_suppressed(svc, via_backup)


def test_flag_on_failed_does_not_suppress(api, svc, via_backup):  # noqa: F811
    _on(svc)
    api.post(URL, content=InforUMock.dlr(via_backup["provider_id"], "Failed"))
    assert not _opted_out(svc, via_backup["customer_id"]) and not _phone_suppressed(svc, via_backup)


def test_flag_on_early_dlr_is_applied_when_send_is_logged(api, svc, via_backup):  # noqa: F811
    """DLR שמגיע לפני רשומת השליחה ⇒ dlr_pending (blacklist נשמר) ⇒ מוחל ב-_apply_pending_dlr גם ל-inforu."""
    _on(svc)
    pid = via_backup["provider_id"]
    svc.db.x("UPDATE messages SET provider_id='x-hidden' WHERE id=?", (via_backup["id"],))
    r = api.post(URL, content=InforUMock.dlr(pid, "Blocked")).json()
    assert r.get("pending") is True and not _opted_out(svc, via_backup["customer_id"])
    svc.db.x("UPDATE messages SET provider_id=? WHERE id=?", (pid, via_backup["id"]))
    svc._apply_pending_dlr("inforu", pid)
    assert _opted_out(svc, via_backup["customer_id"]) and _phone_suppressed(svc, via_backup)


def test_flag_on_customer_message_id_fallback(api, svc, via_backup):  # noqa: F811
    """התאמה לפי המזהה שלנו (CustomerMessageId) כשמזהה InforU לא תואם ⇒ גם אז מסיר."""
    _on(svc)
    body = InforUMock.dlr("nope-" + via_backup["provider_id"], "Blocked")
    import json
    f = json.loads(body)
    f["CustomerMessageId"] = via_backup["message_id"]
    api.post(URL, content=json.dumps(f).encode())
    assert _opted_out(svc, via_backup["customer_id"])
