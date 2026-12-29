"""מבקר 906 · ssssssssssssssssssssssss 🟠: «I won't pay online» / «לא אשלם באינטרנט» ⇒ DISPUTE «🔴 חולק/ת על החוב».

תיקון 904 (7fb10fab): «not paying online, can I pay cash?» / «לא אשלם באינטרנט, אפשר במזומן?» ⇒ HOW_TO_PAY +
refused_online + offline_method_question ונשלחת תשובה «נשלח לכם פרטי תשלום» (תקין). אבל אותה דחיית-אונליין בלי שאלה
מפורשת: «I won't pay online» / «לא אשלם באינטרנט» / «I won't pay online, send me your bank details» ⇒ DISPUTE «חולק/ת
על החוב»; «אני לא משלם בקישורים» ⇒ UNKNOWN (וגם «I don't pay online», «I won't click links», «לא לוחץ על קישורים»).
הלקוח לא חולק על החוב — הוא רק לא סומך על קישור; הבעלים מקבל מחלוקת אדומה או «לא זיהיתי».
בקרות: «not paying online, can I pay cash?» / «לא אשלם באינטרנט, אפשר במזומן?» ⇒ לא DISPUTE ולא UNKNOWN.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I won't pay online", "לא אשלם באינטרנט", "I won't pay online, send me your bank details",
         "אני לא משלם בקישורים"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ssssssssssssssssssssssss: «I won't pay online» ⇒ DISPUTE / UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_refuse_online_no_question(text):
    d = _d(text)
    assert d.intent not in (Intent.DISPUTE, Intent.UNKNOWN), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["not paying online, can I pay cash?", "לא אשלם באינטרנט, אפשר במזומן?"])
def test_control(text):
    assert _d(text).intent not in (Intent.DISPUTE, Intent.UNKNOWN)
