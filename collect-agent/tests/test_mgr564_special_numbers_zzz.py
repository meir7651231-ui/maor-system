"""מנהל 564 · ZZZ (מבקר 362): מספרים מיוחדים במספר החשבונית / בשם הלקוח לא מגיעים לחייב.

הבאג: «1-900-123-456» (תעריף פרימיום), «1-800-800-800», «1700-500-500», «1001 חייגו *6789» כמספר חשבונית ⇒ SMS
«חשבונית 1-900-123-456 ע"ס…» — בדרישת תשלום זו הונאת «חייגו לסידור החוב». «*6789» בשם הלקוח עבר (סף 7 ספרות).
התיקון: `security._SPECIAL_IN_DOCNUM` (קידומת 1+5XX/700/80X/90X עם מפריד · כוכבית) + `_CALL_VERB_NUM` (פועל-חיוג+ספרה)
ב-`customer_doc_number`; כוכבית גם ב-`service._PHONE_IN_NAME`. המפתח ב-DB (`clean_doc_number`) ביט-זהה.
"""
from __future__ import annotations

import pytest

from app import security
from app.service import _PHONE_IN_NAME
from tests.conftest import gi_doc

HIDDEN = ["1-900-123-456", "1900-123-456", "1-800-800-800", "1800-800-800", "1-700-500-500", "1700-500-500",
          "1-801-223-344", "1599-123-456", "*6789", "*2626", "1001 חייגו *6789",
          "1001 התקשרו 1-800-800-800", "1001 התקשרו 1800123456", "1001 call 1800123456", "1001 טל' 6789",
          "1001 Dial *2626", "INV 1001 (טלפון: 6789)", "A1700-500-500"]
KEPT = ["1001", "2026-0012", "INV-050-123", "12/2026", "0501", "SO-2026-000123", "9999999", "100-200-300",
        "1800123456", "1900", "1-800", "INV*1234", "18000-123-456", "1800-2026-0001",
        "קריאת שירות 1001", "Tel-Aviv branch", "1500012345"]


@pytest.mark.parametrize("num", HIDDEN)
def test_special_hidden_from_customer_key_kept(num):
    assert security.customer_doc_number(num) == ""
    assert security.clean_doc_number(num) != ""          # המפתח ב-DB נשמר (איחוד CSV↔API)


@pytest.mark.parametrize("num", KEPT)
def test_legit_numbers_bit_identical(num):
    assert security.customer_doc_number(num) == security.clean_doc_number(num) == num


def _sms(svc, fake_gi, num):
    d = gi_doc(1)
    d["number"] = num
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    pv = svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])
    return pv["messages"]


@pytest.mark.parametrize("num", ["1-900-123-456", "1001 חייגו *6789", "1001 התקשרו 1800123456"])
def test_end_to_end_sms_and_email_clean(svc, fake_gi, num):
    for m in _sms(svc, fake_gi, num):
        body = m["body"]
        assert "900-123" not in body and "*6789" not in body and "1800123456" not in body
        assert "  " not in body.split("\n")[0]


def test_1001_unchanged_end_to_end(svc, fake_gi):
    sms = [m["body"] for m in _sms(svc, fake_gi, "1001") if m["channel"] == "sms"][0]
    assert "חשבונית 1001 " in sms


@pytest.mark.parametrize("name", ["דנה *6789", "*2626 שירות", "חנות 1-900-123-456"])
def test_star_and_special_in_customer_name(name):
    assert _PHONE_IN_NAME.search(name)


@pytest.mark.parametrize("name", ["דנה כהן", "מוסך 24/7", "A*B בע\"מ", "חנות 2026", "Studio*54"])
def test_legit_names_not_flagged(name):
    assert not _PHONE_IN_NAME.search(name)
