"""מבקר 898 · kkkkkkkkkkkkkkkkkkkkkkkk 🟠: «לא אוכל לשלם עד שתתקנו את הטעות» ⇒ UNKNOWN / CANT_PAY + פריסה — לא מחלוקת.

«לא אשלם עד שתתקנו את הטעות» / «לא אשלם עד שתחזירו לי את הכסף» / «לא אוכל לשלם עד שתבטלו את החיוב הכפול» /
«I can't pay until you refund me» ⇒ DISPUTE (תקין). אבל אותה טענה נגד העסק בניסוח «לא אוכל / לא יכול»: «לא אוכל
לשלם עד שתתקנו את הטעות» / «לא אוכל לשלם עד שתחזירו לי את הכסף» ⇒ UNKNOWN; «לא יכול לשלם עד שתורידו את הקנס» /
«I can't pay until you fix the mistake» ⇒ CANT_PAY עם טיוטת 3 תשלומים — הסוכן מציע פריסה ללקוח שטוען לטעות בחיוב.
בקרות: «לא אשלם עד שתתקנו את הטעות» / «I can't pay until you refund me» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אוכל לשלם עד שתתקנו את הטעות", "לא אוכל לשלם עד שתחזירו לי את הכסף", "לא יכול לשלם עד שתורידו את הקנס",
         "I can't pay until you fix the mistake"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="kkkkkkkkkkkkkkkkkkkkkkkk: «לא אוכל לשלם עד שתתקנו את הטעות» ⇒ לא DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_cant_until_you_fix(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["לא אשלם עד שתתקנו את הטעות", "I can't pay until you refund me"])
def test_control(text):
    assert _d(text).intent == Intent.DISPUTE
