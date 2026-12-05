"""מנהל 544: סגירת ממצאי מבקר 347 (KKK/III/JJJ/HHH) + בקרות חיובי-שווא — שמות לגיטימיים לא נחסמים."""
from __future__ import annotations

import pytest

from app import compliance
from tests.conftest import gi_doc


def _set(svc, **kw):
    try:
        svc.update_settings(kw, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


@pytest.mark.parametrize("sid", ["Amex", "Gov", "BTL", "Mishtara", "Bit1", "MasterCard", "GovIL", "TaxIL"])
def test_kkk_more_impersonations_blocked(sid):
    assert compliance.sender_id_violations(sid) == ["brand_sender"]


# GabiPay הוצא: הכרעת Grok 5.12 — שם השולח = העסק, לא הפלטפורמה
# (platform_sender; tests/test_legal_sender_is_creditor.py)
@pytest.mark.parametrize("sid", ["TaxiTLV", "KidFit", "Visage", "Govinda", "MaorStudio", "GabiCafe", "Studio", "Max"])
def test_kkk_legit_senders_pass(sid):
    assert compliance.sender_id_violations(sid) == []


@pytest.mark.parametrize("biz", ["ד.ח.ו.ף", "ת-ב-י-ע-ה", "B.D.I", "סטודיו gabi.co.il", "עיצוב x.io"])
def test_iii_jjj_evasions_rejected(svc, biz):
    assert not _set(svc, business_name=biz)


@pytest.mark.parametrize("biz", ["בית-ספר דנה", "א.ב. שיפוצים", "ש.ל.ה בע\"מ", "דנה כהן - עיצוב", "Dr.Cohen",
                                 "סטודיו מאור", "עו-ד שיפוצים"])
def test_iii_jjj_legit_names_accepted(svc, biz):
    assert _set(svc, business_name=biz)


def _preview(svc, fake_gi, name):
    fake_gi.docs[:] = [gi_doc(1, client_id="c1", name=name, phone="050-1234500")]
    svc.sync()
    svc.plan()
    return svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])


@pytest.mark.parametrize("name", ["רחל לוי 03-5551234", "0501234567 דנה", "דנה (050) 999 9999"])
def test_hhh_phone_in_name_dropped_and_signalled(svc, fake_gi, name):
    pv = _preview(svc, fake_gi, name)
    assert pv["block_reason"] is None and pv["messages"]
    assert not any("555" in m["body"] or "999 9999" in m["body"] or "0501234567" in m["body"] for m in pv["messages"])
    assert pv.get("name_omitted") is True


@pytest.mark.parametrize("name", ["רחל לוי", "משה כהן 2", "דירה 12 בניין 3"])
def test_hhh_short_digits_keep_name(svc, fake_gi, name):
    pv = _preview(svc, fake_gi, name)
    sms = [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0]
    assert ": שלום, חשבונית" not in sms
