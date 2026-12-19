"""מבקר 686 (EEEEEEEEEEEEEEEEE 🔴): שארית 908 — «I still owe <מישהו אחר>» / «חוב לחברת החשמל» ⇒ עדיין יתרת החוב.
908 (`_third_party_balance_908`) הפריד «יתרה בחשבון הבנק» / «חוב לביטוח לאומי» / «balance on the gift card» מהיתרה
לעסק. אבל הפועל האנגלי «owe» עם נמען אחר לא נתפס: «I paid, I still owe the bank 300», «I paid, I still owe my
landlord 300», «I paid, I still owe my mom 300», «I paid, I still owe the city 300», «I paid, I still owe the electric
company»; ובעברית «שילמתי, יש לי עוד חוב לחברת החשמל», «שילמתי, נשאר לי חוב לבנק» ⇒ partial: בעל העסק «שילם/ה
חלק מתוך 1,200 ₪. לבדוק ולעדכן יתרה» (חלקם גם «שולמו כ-900»).
בקרות: «I paid, I still owe you 300» / «שילמתי, יש עוד חוב לכם» ⇒ partial; «שילמתי, יש לי עוד חוב לבנק» /
«…לעירייה» / «…לאמא שלי» ⇒ מלא (908).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEE — חוב לצד שלישי נקרא כיתרת החוב")
@pytest.mark.parametrize("text", ["I paid, I still owe the bank 300", "I paid, I still owe my landlord 300",
                                  "I paid, I still owe my mom 300", "I paid, I still owe the city 300",
                                  "I paid, I still owe the electric company", "שילמתי, יש לי עוד חוב לחברת החשמל",
                                  "שילמתי, נשאר לי חוב לבנק"])
def test_owe_third_party_not_remainder(text):
    d = _d(text)
    assert "partial" not in d.tags and "חלק מתוך" not in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["I paid, I still owe you 300", "שילמתי, יש עוד חוב לכם"])
def test_control_owe_business_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי, יש לי עוד חוב לבנק", "שילמתי, יש לי עוד חוב לעירייה",
                                  "שילמתי, יש לי עוד חוב לאמא שלי"])
def test_control_908_third_party_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEE — מקצה לקצה")
def test_end_to_end_owe_landlord(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, I still owe my landlord 300")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_owe_you(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, I still owe you 300")
    assert "חלק" in (out.get("owner_summary") or "").split("ההודעה:")[0]
