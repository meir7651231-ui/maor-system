"""מבקר 742 · IIIIIIIIIIIIIIIIIII: תקיפת 35f3a480 (736) — התאמת «שלד-עיצורים» מכלילה שמות אחרים.

התיקון ל-736 בודק שם באנגלית מול הכרטיס דרך שלד-עיצורים (Dana≡דנה), ושם תואם ⇒ deceased. אבל השלד D-N מתאים
גם לשמות אחרים לגמרי: «Dan passed away», «Dan died last week», «Danny passed away», «Dina passed away», «Dean died»,
«Donna passed away» ⇒ deceased לחייבת «דנה כהן» (השהיה paused_reason=deceased, «החוב מול העיזבון») — בעוד
בעברית «דן נפטר» / «דינה נפטרה» נכון לא deceased (השם נבדק במלואו). בקרה: «Dana passed away» ⇒ deceased.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

OTHER_NAMES = [
    "Dan passed away",
    "Dan died last week",
    "Danny passed away",
    "Dina passed away",
    "Dean died",
    "Donna passed away",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIIII: שלד-עיצורים D-N ⇒ deceased לשם אחר")
@pytest.mark.parametrize("text", OTHER_NAMES)
def test_other_name_not_debtor_deceased(text):
    d = _d(text)
    assert "deceased" not in d.tags, (text, d.tags)


@pytest.mark.parametrize("text", ["Dana passed away", "unfortunately Dana passed away", "she passed away"])
def test_controls_debtor_deceased(text):
    assert "deceased" in _d(text).tags


@pytest.mark.parametrize("text", ["דן נפטר", "דינה נפטרה", "John died last week, so I'll be late with the payment"])
def test_controls_other_person_not_deceased(text):
    assert "deceased" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIIII: end-to-end ⇒ paused_reason=deceased")
def test_e2e_other_name_not_paused_deceased(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Dan passed away")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert r["paused_reason"] != "deceased"


def test_e2e_control(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Dana passed away")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert r["paused_reason"] == "deceased"
