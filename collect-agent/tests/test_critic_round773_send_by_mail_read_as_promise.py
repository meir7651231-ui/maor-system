"""מבקר 773 · NNNNNNNNNNNNNNNNNNNN 🟠: «I'll send <משהו לא-כספי> by mail» ⇒ הבטחת תשלום.

היום ראשון 8.11. «I'll send the letter by mail tomorrow» ⇒ PROMISE 9.11 + תשובה אוטומטית «רשמנו שהתשלום צפוי עד יום שני
9.11», ו-«I'll send the documents by mail this week» ⇒ PROMISE + «עד איזה תאריך בערך?» — מכתב/מסמכים אינם תשלום;
ההשהיה עוצרת תזכורות על סמך הבטחה שלא ניתנה. מקבילות «I'll mail the forms this week» / «אשלח את המסמכים בדואר מחר»
⇒ UNKNOWN (נכון — כרטיס לבעלים). קיים גם לפני df5e22a8 (נבדק ב-worktree). בקרה: «I'll mail a check this week» ⇒ PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

NON_PAYMENT = ["I'll send the letter by mail tomorrow", "I'll send the documents by mail this week"]
CONTROLS = ["I'll mail a check this week", "אביא מזומן מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNNNN: «send the letter by mail» ⇒ PROMISE")
@pytest.mark.parametrize("text", NON_PAYMENT)
def test_mailing_documents_not_payment_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE, (d.intent, d.promise_date, d.reply)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_payment_delivery_promise(text):
    assert _d(text).intent is Intent.PROMISE


def test_control_mail_forms_unknown():
    assert _d("I'll mail the forms this week").intent is not Intent.PROMISE
