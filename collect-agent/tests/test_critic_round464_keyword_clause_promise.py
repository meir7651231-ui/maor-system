"""מבקר סבב 464 · WWWWWWWW ✓ (מנהל 710: כיתה בשתי אותיות / במילה / שכבה / חטיבת ביניים / high school student ⇒ minor;
הורה «הבת שלי בכיתה יא», מורה «אני מלמד כיתה יא», «שנה ב׳ באוניברסיטה», «year 9 of my mortgage» — לא; עומד).
XXXXXXXX ✓ (מנהל 711: END / QUIT / CANCEL / STOPALL כהודעה שלמה, «cancel the reminders», «בלי הודעות בבקשה»,
«חסמתי אתכם» ⇒ opt_out; «cancel my order», «end of month I'll pay», «I quit my job», «חסמתי את הכרטיס» — לא; עומד).
תקיפת 711 — מילה תקנית כפסוקית לפני הבטחה:
ZZZZZZZZ — «END. I'll pay friday», «QUIT, paying tomorrow», «stopall, will pay friday», «cancel. paying friday»,
«בלי הודעות בבקשה, אשלם מחר» ⇒ promise + השהיה עד המועד ⇒ ההסרה אובדת והתזכורות חוזרות אחרי המועד (§30א) — בזמן
ש«STOP, I'll pay friday», «הסר, אשלם מחר», «תורידו אותי מהרשימה, אשלם מחר», «אשלם מחר. בלי הודעות בבקשה» ⇒ opt_out.
אותו דפוס ש-685 סגר ל-«ok stop, i'll pay next week».
בעלים: גבי מנוע · `app/conversation.py` → מילות 711 (ההודעה השלמה) מול `_OPTOUT_CLAUSE` / `_OPTOUT_CLAUSE_EN`.
הצעה: מילה תקנית כ**פסוקית שלמה** (בין תחילת ההודעה / פיסוק לפיסוק) ⇒ opt_out, כמו STOP.
"""
from datetime import date

import pytest

from app.conversation import Context, Intent, OwnerPolicy, Stop, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MISSED = ["END. I'll pay friday", "QUIT, paying tomorrow", "stopall, will pay friday", "cancel. paying friday",
          "בלי הודעות בבקשה, אשלם מחר"]


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZ: מילת הסרה תקנית לפני הבטחה ⇒ promise, ההסרה אובדת")
@pytest.mark.parametrize("text", MISSED)
def test_keyword_clause_before_promise_opts_out(text):
    d = respond(text, CTX)
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT


@pytest.mark.parametrize("text", ["STOP, I'll pay friday", "הסר, אשלם מחר", "אשלם מחר. בלי הודעות בבקשה", "END"])
def test_control_opt_out_with_promise_ok(text):
    assert respond(text, CTX).stop is Stop.PERMANENT


@pytest.mark.parametrize("text", ["end of month I'll pay", "I quit my job, will pay when I can", "cancel my order"])
def test_control_not_opt_out(text):
    assert respond(text, CTX).intent is not Intent.OPT_OUT
