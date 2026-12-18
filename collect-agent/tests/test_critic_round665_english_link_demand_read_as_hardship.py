"""מבקר 665 (JJJJJJJJJJJJJJJJ 🟠): דרישה לקישור באנגלית ⇒ «קושי» + הצעת פריסה, בלי קישור.
«if you don't send me the link I can't pay» / «unless you send me the link I can't pay» ⇒ CANT_PAY, השהיה,
והטיוטה: «תודה ששיתפתם, אנחנו מבינים. אפשר לפרוס את 1,200 ₪… 3 תשלומים» — ובעל העסק מקבל «סיפר/ה על קושי».
הלקוח לא בקושי — הוא מבקש את קישור התשלום. בעברית אותו משפט («אם לא תשלחו לי את הקישור לא אוכל לשלם») מקבל
את הקישור (מנהל 880: «תנאי = דרישה לקישור»). 882 נעל את הסיווג cant_pay באנגלית בלי לבדוק את התשובה.
בקרות: הגרסה העברית ⇒ קישור; «send me the link again» ⇒ קישור; «I can't pay right now» ⇒ cant_pay + פריסה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJ: «if you don't send me the link I can't pay» ⇒ פריסה")
@pytest.mark.parametrize("text", ["if you don't send me the link I can't pay",
                                  "if you dont send me the link i cant pay",
                                  "unless you send me the link I can't pay"])
def test_english_conditional_link_demand_gets_link_not_plan(text):
    r = _d(text).reply or ""
    assert "https://" in r and "לפרוס" not in r, r


@pytest.mark.parametrize("text", ["אם לא תשלחו לי את הקישור לא אוכל לשלם", "send me the link again"])
def test_control_link_demand_gets_link(text):
    assert "https://" in (_d(text).reply or "")


def test_control_real_hardship_gets_plan():
    d = _d("I can't pay right now")
    assert d.intent.value == "cant_pay" and "לפרוס" in (d.reply or "")


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJ: טיוטת פריסה + «סיפר/ה על קושי» לבעל העסק")
def test_end_to_end_conditional_link_demand(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "if you don't send me the link I can't pay")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "לפרוס" not in body


def test_control_end_to_end_hebrew_conditional(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אם לא תשלחו לי את הקישור לא אוכל לשלם")
    assert "לפרוס" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
