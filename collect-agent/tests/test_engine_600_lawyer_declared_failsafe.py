"""גבי מנוע (מבקר 600 · WWWWWWWWWWWWW 🟡, הכרעה טכנית של Grok 15.12): אחרי הצהרת עו״ד — fail-safe השהיה.

הבאג: רשימת שאלות-היתרה של 585 סגורה. «יש לי עורך דין, תגידו לי כמה זה יוצא» / «… מה הסכום המדויק?» ⇒ ה-LEGAL
נמחק (כלל «עו"ד שממליץ לשלם») ⇒ HOW_TO_PAY ⇒ כרטיס בלי השהיה ⇒ התזכורות ממשיכות למי שהודיע שהוא מיוצג.
עכשיו: הצהרת ייצוג (יש לי עו״ד / עורך הדין שלי / מיוצג / I have a lawyer) ⇒ כל פנייה באותה הודעה משהה, בהשהיית
«legal» קשה (disputed, בלי שחרור במועד הבטחה). הכוונה המקורית נשמרת לכרטיס. בלי הצהרה ⇒ ביט-זהה.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from app.conversation import Context, Escalation, Intent, Stop, lawyer_declared, respond
from app.policy import TZ

CTX = Context(today=date(2026, 12, 15), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x")

# ניסוחי סכום/שאלה/הבטחה שאינם ב-_BALANCE_Q_585 — בכולם התזכורות חייבות להיעצר
DECLARED = [
    "יש לי עורך דין, מה הסכום המדויק?",
    "יש לי עורך דין. תגידו לי כמה זה יוצא",
    "יש לי עו\"ד. על כמה מדובר בדיוק? תשלחו פירוט",
    "יש לי עורך דין, אשלם מחר",
    "עורך הדין שלי ביקש שתשלחו לי את הסכום הכולל",
    "אני מיוצגת. מה המספר הסופי?",
    "יש לנו עורכת דין. תשלחו קישור ונראה",
]


@pytest.mark.parametrize("text", DECLARED)
def test_lawyer_declared_always_pauses(text):
    d = respond(text, CTX)
    assert lawyer_declared(text.lower()) or "lawyer_declared" in d.tags or Intent.LEGAL in d.all_intents
    assert d.stop is not Stop.NONE, (d.intent, d.tags)
    assert Intent.LEGAL in d.all_intents                    # ⇒ disputed=1 + השהיית legal ב-inbox
    assert d.auto_send is False and d.escalate is not Escalation.NONE


def test_represented_gets_legal_path_no_payment_link():
    # LEGAL נשאר הכוונה הראשית (כמו «כמה אני חייב?» — בקרת 585): בלי טיוטת קישור-תשלום למיוצג, השאלה נשמרת כמשנית
    d = respond("יש לי עורך דין. תגידו לי כמה זה יוצא", CTX)
    assert d.intent is Intent.LEGAL and Intent.HOW_TO_PAY in d.secondary
    assert d.escalate is Escalation.URGENT and not (d.reply and "pay.example" in d.reply)


def test_backstop_gate_when_legal_not_detected():
    # ניסוח ייצוג שהמסווג לא מזהה כ-LEGAL כלל ⇒ השער האחרון משהה ומוסיף LEGAL
    d = respond("יש לי ייצוג משפטי. תשלחו פירוט של הסכום", CTX)
    assert d.stop is not Stop.NONE and Intent.LEGAL in d.all_intents and d.auto_send is False


def test_opt_out_with_lawyer_stays_permanent():
    assert respond("יש לי עורך דין, תפסיקו לשלוח לי הודעות", CTX).stop is Stop.PERMANENT


# בלי הצהרת ייצוג — ביט-זהה (שאלה רגילה ממשיכה; «יש לי עוד שאלה» אינו «עו״ד»)
@pytest.mark.parametrize("text", ["תגידו לי כמה זה יוצא", "איך משלמים?", "יש לי עוד שאלה, כמה זה?",
                                  "what's the total?", "I have another question, how much is it?"])
def test_no_declaration_unchanged(text):
    d = respond(text, CTX)
    assert "lawyer_declared" not in d.tags and Intent.LEGAL not in d.all_intents


@pytest.mark.parametrize("text", ["I have a lawyer", "my attorney", "we are represented", "יש לי עורך דין",
                                  "עורך הדין שלי", "אני מיוצג", "דרך עורך הדין", "יש לי ייצוג משפטי"])
def test_declaration_detector(text):
    from app.conversation import normalize
    assert lawyer_declared(normalize(text))


@pytest.mark.parametrize("text", ["יש לי עוד שאלה", "I have a question", "my account", "מייצג את החברה? לא"])
def test_declaration_detector_negative(text):
    from app.conversation import normalize
    assert not lawyer_declared(normalize(text))


def _ready(svc):
    svc.sync()
    for rid in svc.plan():
        try:
            svc.approve(rid, confirm_open=True)
        except (ValueError, PermissionError):
            pass
    svc.dispatch()


@pytest.mark.parametrize("text", ["יש לי עורך דין. תגידו לי כמה זה יוצא", "יש לי עורך דין, אשלם מחר"])
def test_e2e_reminders_stop_and_do_not_resume(svc, clock, text):
    _ready(svc)
    clock.now = datetime(2026, 11, 16, 10, 0, tzinfo=TZ)
    svc.inbound("sms", "0501234567", text)
    row = svc.db.one("SELECT paused_reason, disputed FROM customers WHERE id=1")
    assert (row["paused_reason"] or "").split(":", 1)[0] == "legal" and row["disputed"] == 1
    clock.now = clock.now + timedelta(days=21)               # הרבה אחרי מועד ההבטחה — לא משתחרר לבד
    svc.inbox.release_expired_pauses()
    assert (svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] or "").startswith("legal")
    ids = svc.plan()
    rows = [svc.db.one("SELECT i.customer_id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE r.id=?",
                       (rid,)) for rid in ids]
    assert all(r["customer_id"] != 1 for r in rows)


# חריג מכוון (הכרעות קודמות נעולות ב-evals): עו״ד שממליץ לשלם / אישר את הסכום ⇒ לא יריבות ⇒ השער לא משהה
@pytest.mark.parametrize("text", ["עורך הדין שלי אמר שכדאי לי פשוט לשלם, איך משלמים?",
                                  "עו״ד שלי אמר שהכל בסדר, משלם עכשיו",
                                  "my lawyer said the invoice is fine, paying now",
                                  "Our lawyer reviewed the contract and confirmed the amount is correct. "
                                  "Payment will go out Thursday."])
def test_lawyer_advised_paying_not_gated(text):
    d = respond(text, CTX)
    assert "lawyer_declared" not in d.tags and Intent.LEGAL not in d.all_intents


def test_advice_exemption_does_not_swallow_amount_question():
    # «יש לי עו״ד» + שאלת סכום בלי עצה לשלם ⇒ עדיין משהה
    d = respond("יש לי עורך דין, הוא אמר לי לבדוק כמה זה יוצא בדיוק", CTX)
    assert d.stop is not Stop.NONE and Intent.LEGAL in d.all_intents
