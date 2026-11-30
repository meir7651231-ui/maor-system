"""מנהל 517 — מבקר 328ℹ️: שם עסק שהוא encoded-word (RFC 2047, «=?utf-8?b?ZXZpbA==?=») נשמר ויצא גולמי ב-From
⇒ תוכנת הדואר של הלקוחה פענחה והציגה «evil» — שונה ממה שבעל העסק רואה בהגדרות.

תיקון: (1) ההגדרות דוחות «=?» בשם העסק; (2) `build_adapters` מנטרל «=?» ⇒ «= ?» (שם שהגיע מ-env/BUSINESS_NAME
עוקף את ולידציית ההגדרות) ⇒ ה-From לעולם לא מתפענח לשם אחר.
"""
from __future__ import annotations

from email.header import decode_header, make_header
from pathlib import Path

import pytest

from app.channels import build_adapters, sent_mark, sent_since
from app.config import load_settings
from app.db import DB
from app.service import CollectService

APP = Path(__file__).resolve().parent.parent / "app"


@pytest.mark.parametrize("name", ["=?utf-8?b?ZXZpbA==?=", "סטודיו =?utf-8?q?evil?=", "abc=?def"])
def test_settings_reject_encoded_word(svc, name):
    with pytest.raises(ValueError, match=r"=\?"):
        svc.update_design_settings({"business_name": name}, "owner", True)


def test_settings_still_accept_normal_names(svc):
    svc.update_design_settings({"business_name": "סטודיו מאיר = איכות?"}, "owner", True)
    assert svc.s.business_name == "סטודיו מאיר = איכות?"


def _from_name(name: str) -> str:
    _, email = build_adapters(email_from_name=name)
    return email.from_name


def test_adapter_neutralizes_encoded_word_from_env():
    n = _from_name("=?utf-8?b?ZXZpbA==?=")
    assert "=?" not in n and "evil" not in str(make_header(decode_header(n)))


def test_adapter_plain_name_unchanged():
    assert _from_name("סטודיו מאיר") == "סטודיו מאיר"


def test_from_header_shows_literal_not_decoded(gi_client, clock):
    # שם מ-env (BUSINESS_NAME — עוקף את ולידציית ההגדרות) ⇒ ה-From המפוענח עדיין לא «evil»
    s = load_settings({"BUSINESS_NAME": "=?utf-8?b?ZXZpbA==?=", "SMS_SENDER_ID": "StudioMeir",
                       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio",
                       "PUBLIC_BASE_URL": "https://gabi.example", "EMAIL_REPLY_TO": "owner@studio.example",
                       "REAL_DATA_ALLOWED": "1"})
    svc = CollectService(s, DB(":memory:"), gi=gi_client, clock=clock)
    svc.sync()
    svc.plan()
    for r in svc.db.q("SELECT id FROM reminders WHERE status='pending_approval'"):
        svc.approve(r["id"])
    m = sent_mark(svc.sender.sent)
    svc.dispatch()
    froms = [x["request"]["headers"]["From"] for x in sent_since(svc.sender.sent, m) if x["channel"] == "email"]
    assert froms
    for frm in froms:
        shown = str(make_header(decode_header(frm)))
        assert "evil" not in shown and shown.endswith("<no-reply@example.com>")


def test_source_guard():
    assert '"=?" in v' in (APP / "settings_api.py").read_text(encoding="utf-8")
    assert 'replace("=?", "= ?")' in (APP / "channels.py").read_text(encoding="utf-8")
