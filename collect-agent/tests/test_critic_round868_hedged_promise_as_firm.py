"""מבקר 868 · fffffffffffffffffffffff 🟠: הבטחה מסויגת («אולי», «אם אקבל משכורת») ⇒ «התחייב/ה» לבעלים.

«אני אנסה לשלם מחר» / «אשתדל» / «I might pay tomorrow» ⇒ UNKNOWN (לפחות לא «התחייב/ה»). אבל «אולי אשלם מחר» / «אולי
אשלם 300 מחר» / «אשלם מחר אם אקבל משכורת» / «אשלם מחר, אם יהיה לי» ⇒ PROMISE «דנה כהן התחייב/ה לשלם עד 9.11» — הבעלים
רואה התחייבות מוצקה, התזכורות מושהות, ובפועל הלקוח לא התחייב. (§15 טיפל בטענת-תשלום רכה — paid_hedged; הבטחה רכה נשארה
מחוץ.)
בקרות: «אשלם מחר» / «אשלם מחר בעזרת השם» ⇒ «התחייב/ה».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אולי אשלם מחר", "אולי אשלם 300 מחר", "אשלם מחר אם אקבל משכורת", "אשלם מחר, אם יהיה לי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="fffffffffffffffffffffff: «אולי אשלם מחר» ⇒ «התחייב/ה»")
@pytest.mark.parametrize("text", CASES)
def test_hedged_not_firm(text):
    head = _d(text).owner_summary.split("ההודעה")[0]
    assert "התחייב" not in head, head[:90]


@pytest.mark.parametrize("text", ["אשלם מחר", "אשלם מחר בעזרת השם"])
def test_control(text):
    assert "התחייב" in _d(text).owner_summary.split("ההודעה")[0]
