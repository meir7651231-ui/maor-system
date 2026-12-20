"""מבקר 717 (JJJJJJJJJJJJJJJJJJ 🔴): «I paid two fifty» (=250) ⇒ מלא 1,200 ₪, ועם מטבע ⇒ 52 ₪.
130 טיפל ב-«two fifty a month» בהצעת הסדר בלבד. בטענת תשלום (חוב 1,200 ₪): «I paid two fifty», «I paid two-fifty»,
«I paid three fifty», «I paid four twenty», «I paid nine ninety» ⇒ בלי סכום ובלי partial — בעל העסק מקבל
«טוען/ת ששילם/ה 1,200 ₪». ועם מטבע: «I paid two fifty shekels» ⇒ 52 ₪, «I paid three fifty shekels» ⇒ 53 ₪,
«I paid nine ninety nis» ⇒ 99 ₪, «I paid two-fifty ILS» ⇒ 52 ₪ (המספרים נצמדו כאחדות).
בקרות: «I paid two hundred fifty» ⇒ 25000; «I paid three hundred» ⇒ 30000; «I paid eleven hundred» ⇒ 110000;
«I paid twelve hundred» ⇒ 120000 מלא.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJ: «two fifty» בטענת תשלום נקרא מלא")
@pytest.mark.parametrize("text", ["I paid two fifty", "I paid two-fifty", "I paid three fifty",
                                  "I paid four twenty", "I paid nine ninety"])
def test_bare_colloquial_not_full(text):
    d = _d(text)
    assert "partial" in d.tags and "ששילם/ה 1,200" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJ: «two fifty shekels» נקרא 52")
@pytest.mark.parametrize("text,amt", [("I paid two fifty shekels", 25000), ("I paid three fifty shekels", 35000),
                                      ("I paid nine ninety nis", 99000), ("I paid two-fifty ILS", 25000)])
def test_colloquial_with_currency_amount(text, amt):
    assert _d(text).paid_agorot == amt


@pytest.mark.parametrize("text,amt", [("I paid two hundred fifty", 25000), ("I paid three hundred", 30000),
                                      ("I paid eleven hundred", 110000), ("I paid twelve hundred", 120000)])
def test_control_hundreds(text, amt):
    assert _d(text).paid_agorot == amt


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJ")
def test_end_to_end_two_fifty(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid two fifty")
    assert "ששילם/ה 1,200" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_two_hundred_fifty(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid two hundred fifty")
    assert "חלק (250" in (out.get("owner_summary") or "").split("ההודעה:")[0]
