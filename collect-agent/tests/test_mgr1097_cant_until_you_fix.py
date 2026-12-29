"""מנהל 1097 (מבקר 898 · kkkkkkkkkkkkkkkkkkkkkkkk 🟠): «לא אוכל לשלם עד שתתקנו את הטעות» ⇒ מחלוקת, לא פריסה.

«לא אשלם עד שתתקנו את הטעות» כבר מחלוקת. אותה טענה נגד העסק בניסוח «לא אוכל / לא יכול» יצאה «❓ לא זיהיתי», או קושי +
טיוטת 3 תשלומים — גבי הציע פריסה ללקוח שטוען לטעות בחיוב. עכשיו אותה קריאה. 4 המקרים ו-2 הבקרות של המבקר כאן.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,ref", [
    ("לא אוכל לשלם עד שתתקנו את הטעות", "לא אשלם עד שתתקנו את הטעות"),                 # מבקר 898
    ("לא אוכל לשלם עד שתחזירו לי את הכסף", "לא אשלם עד שתחזירו לי את הכסף"),           # מבקר 898
    ("לא יכול לשלם עד שתורידו את הקנס", "לא אשלם עד שתורידו את הקנס"),                 # מבקר 898
    ("I can't pay until you fix the mistake", "I won't pay until you fix the mistake"),   # מבקר 898
    ("לא נוכל לשלם עד שתתקנו את הטעות", "לא אשלם עד שתתקנו את הטעות"),
    ("לא יכולה לשלם עד שתתקנו את החשבונית", "לא אשלם עד שתתקנו את החשבונית"),
    ("לא יכול לשלם עד שתזכו אותי", "לא אשלם עד שתזכו אותי"),
    ("היי, לא אוכל לשלם עד שתתקנו את הטעות.", "לא אשלם עד שתתקנו את הטעות"),
    ("I can't pay until you remove the late fee", "I won't pay until you remove the late fee"),
    ("we cannot pay until you fix the mistake", "I won't pay until you fix the mistake"),
])
def test_cant_until_you_fix_is_dispute(text, ref):
    d, r = _d(text), _d(ref)
    assert d.intent is Intent.DISPUTE and not d.secondary and not d.plan, (d.intent, d.tags)
    assert d.escalate is Escalation.URGENT
    assert (d.reply, d.stop, d.pause_until, d.tags) == (r.reply, r.stop, r.pause_until, r.tags)
    assert text[:40] in d.owner_summary and "טיוטת הצעה" not in d.owner_summary
    assert ref not in d.owner_summary                      # הניסוח הפנימי לא דולף לכרטיס


@pytest.mark.parametrize("text", ["לא אשלם עד שתתקנו את הטעות", "I can't pay until you refund me"])
def test_critic_controls(text):
    assert _d(text).intent is Intent.DISPUTE


# לא חל: קושי אמיתי, תלות שאינה תיקון של העסק, שאלה — הקריאה הקיימת נשארת
@pytest.mark.parametrize("text,intent", [
    ("לא יכול לשלם", Intent.CANT_PAY),
    ("לא יכול לשלם עד שאקבל משכורת", Intent.CANT_PAY),
    ("לא אוכל לשלם עד שאקבל משכורת", Intent.CANT_PAY),
    ("לא יכול לשלם עד שתשלחו חשבונית", Intent.COPY_REQUEST),      # מנהל 1099 (מבקר 900)
    ("לא יכול לשלם עד שתתקשרו אליי", Intent.CALLBACK),            # מנהל 1099
    ("לא אוכל לשלם עד שתשלחו חשבונית", Intent.COPY_REQUEST),
    ("לא אוכל לשלם עד שתתקשרו אליי", Intent.CALLBACK),
    ("לא אוכל לשלם עד שתתקנו את הטעות?", Intent.UNKNOWN),
    ("לא אוכל לשלם עד שתחזירו לי תשובה", Intent.UNKNOWN),
    ("I can't pay until you send me an invoice", Intent.COPY_REQUEST),   # מנהל 1099
])
def test_not_applied(text, intent):
    assert _d(text).intent is intent


def test_opted_out_unchanged():
    from dataclasses import replace

    from app.conversation import State
    ctx = replace(build_ctx({"total": 120000, "name": "דנה כהן"}), state=State.OPTED_OUT)
    assert respond("לא יכול לשלם עד שתורידו את הקנס", ctx).intent is not Intent.DISPUTE
