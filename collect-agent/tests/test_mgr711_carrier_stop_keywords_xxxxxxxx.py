"""מנהל 711 · מבקר 463 XXXXXXXX 🟠 (§30א): מילות ההסרה התקניות של ספקי SMS כהודעה שלמה («END» / «QUIT» / «CANCEL» /
«STOPALL» / «REVOKE») והסרה בחסר («cancel the reminders», «בלי הודעות בבקשה», «חסמתי אתכם») היו UNKNOWN בלי עצירה —
הספק כבר חוסם את המספר, והמנוע המשיך לשלוח / לספור תזכורות. עכשיו ⇒ opt_out + עצירה קבועה.
צר בכוונה: המילה התקנית רק כשהיא **כל** ההודעה; «cancel» עם מושא שאינו ההודעות, תנאי, שלילה ו«בטעות» — לא הסרה.
"""
from datetime import date

import pytest

from app.conversation import Context, Intent, OwnerPolicy, Stop, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

OPT_OUT = [
    "END", "end", "End.", "QUIT", "quit!", " quit ", "CANCEL", "Cancel.", "STOPALL", "REVOKE", "REVOKE!",
    "cancel the reminders", "cancel reminders", "cancel messages", "cancel these texts", "cancel all texts",
    "cancel your reminders, I'll pay friday", "please cancel the notifications",
    "בלי הודעות בבקשה", "בלי תזכורות יותר בבקשה", "בלי סמסים תודה", "בלי הודעות מכם",
    "חסמתי אתכם", "חסמתי את המספר", "חסמתי את המספר שלכם", "חסמנו אתכם", "אני חוסם אתכם", "חוסמת אתכם",
    "blocked you", "I blocked you", "i've blocked you", "I have already blocked you",
]

NOT_OPT_OUT = [
    "end of month i'll pay", "I'll pay at the end", "in the end I paid", "the end", "END?",
    "I quit my job, can't pay", "quit it", "cancel?",
    "cancel my order", "cancel the invoice", "cancel the late fee", "please cancel my subscription",
    "don't cancel the reminders", "cancel the reminders when I pay", "cancel the message I sent",
    "בלי הודעות עד שאשלם", "בלי הודעות בבקשה עד יום ראשון",
    "חסמתי את הכרטיס", "חסמתי את כרטיס האשראי", "לא חסמתי אתכם, אשלם מחר", "חסמתי אתכם בטעות, שלחו שוב את הקישור",
    "I blocked you by mistake", "I never blocked you", "you blocked my card",
]


@pytest.mark.parametrize("text", OPT_OUT)
def test_opts_out_and_stops_permanently(text):
    d = respond(text, CTX)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT


@pytest.mark.parametrize("text", NOT_OPT_OUT)
def test_not_opt_out(text):
    assert respond(text, CTX).intent is not Intent.OPT_OUT


@pytest.mark.parametrize("text", ["END", "CANCEL", "חסמתי אתכם", "cancel the reminders"])
def test_no_payment_link_after_opt_out(text):
    assert "pay.example" not in (respond(text, CTX).reply or "")


@pytest.mark.parametrize("text,intent", [
    ("end of month i'll pay", Intent.PROMISE), ("לא חסמתי אתכם, אשלם מחר", Intent.PROMISE),
    ("בלי הודעות עד שאשלם", Intent.PROMISE), ("I quit my job, can't pay", Intent.CANT_PAY),
])
def test_other_intent_kept(text, intent):
    assert respond(text, CTX).intent is intent
