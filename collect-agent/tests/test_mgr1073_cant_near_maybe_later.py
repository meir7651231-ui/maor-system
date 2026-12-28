"""מנהל 1073 · מבקר 880 (rrrrrrrrrrrrrrrrrrrrrrr 🟠): «לא אצליח / נצליח / נוכל / מצליח לשלם השבוע, אולי בשבוע הבא».

הכלל של 1067 («לא אוכל לשלם היום, אולי מחר» ⇒ כרטיס ⏳ דחייה בלי התחייבות) רץ רק כשהקריאה הרגילה הייתה PROMISE.
עם «אצליח / נצליח / נוכל» הקריאה הרגילה יצאה «❓ לא זיהיתי» נקי, והכלל דילג. עכשיו גם UNKNOWN נקי נכנס, ו«מצליח/ה/ים»
נוסף לרשימת הפועל. שאר התנאים לא השתנו.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "לא אצליח לשלם השבוע, אולי בשבוע הבא", "לא נצליח לשלם השבוע, אולי בשבוע הבא", "לא אצליח לשלם היום, אולי מחר",
    "לא אצליח לשלם החודש, אולי בחודש הבא", "לא נוכל לשלם השבוע, אולי בשבוע הבא", "לא מצליח לשלם השבוע, אולי בשבוע הבא",
    "לא מצליחה לשלם היום, מחר נדבר", "אני לא אצליח לשלם היום, אולי מחר",
])
def test_deferral_card(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and "deferral_no_commitment" in d.tags, (d.intent, d.tags)
    assert d.reply is None and not d.auto_send and d.stop is Stop.NONE and d.pause_until is None
    assert d.promise_date is None
    assert text in (d.owner_summary or "")   # הכרטיס מצטט את ההודעה כפי שנכתבה, לא את הקריאה המקבילה


@pytest.mark.parametrize("text,intent", [
    ("לא אצליח לשלם השבוע", Intent.CANT_PAY),
    ("לא נוכל לשלם החודש", Intent.CANT_PAY),
    ("לא אצליח לשלם השבוע, פיטרו אותי", Intent.CANT_PAY),
    ("לא יכול לשלם השבוע, אולי בשבוע הבא", Intent.CANT_PAY),
    ("לא אצליח לשלם השבוע, אשלם בשבוע הבא", Intent.PROMISE),
    ("לא אצליח לשלם היום, מחר", Intent.PROMISE),
    ("לא מצליח לשלם היום, הקישור לא עובד", Intent.HOW_TO_PAY),
    ("לא אצליח לשלם היום, אולי תשלחו שוב את הקישור", Intent.HOW_TO_PAY),
])
def test_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent and "deferral_no_commitment" not in d.tags, (d.intent, d.tags)


@pytest.mark.xfail(strict=True, reason="שארית 1073 (א): «…, אולי … אם יהיה לי» / «…, אולי בכלל לא» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["לא אצליח לשלם השבוע, אולי בשבוע הבא אם יהיה לי",
                                  "לא אצליח לשלם השבוע, אולי בכלל לא"])
def test_conditional_tail(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY or "deferral_no_commitment" in d.tags


@pytest.mark.xfail(strict=True, reason="שארית 1073 (ב): «לא מצליח לשלם היום» לבד ⇒ UNKNOWN — ממתין להכרעת מוצר (730)")
def test_matsliach_alone():
    assert _d("לא מצליח לשלם היום").intent is not Intent.UNKNOWN
