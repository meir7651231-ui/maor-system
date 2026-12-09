"""מבקר סבב 463 · VVVVVVVV ✓ (מנהל 709: שלילה צמודה ⇒ בלי insolvency; «לא, הוכרזתי…», «לא רק ש…», «לא X אלא Y»,
«עוד לא קיבלתי הפטר, אני בהליך», «לא שילמתי כי פשטתי רגל» — נשארים insolvency; עומד). WWWWWWWW בעבודה (🔒 מנוע).
תחום חדש — מילות הסרה תקניות של ספקי SMS (STOP / STOPALL / UNSUBSCRIBE / CANCEL / END / QUIT) והסרה בעברית בחסר:
XXXXXXXX — הודעה שכולה «END» / «QUIT» / «CANCEL» / «STOPALL» (מילות ההסרה התקניות שספקי SMS מכבדים — הספק חוסם את
המספר, והמנוע ממשיך לחשוב שהלקוח פעיל), «cancel the reminders», «בלי הודעות בבקשה», «חסמתי אתכם» ⇒ UNKNOWN, בלי
עצירה ⇒ התזכורות ממשיכות (§30א). «STOP» / «UNSUB» / «Stop pls» ⇒ opt_out — תקין.
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.OPT_OUT]`
(+ `_OPTOUT_CLAUSE_EN`; 685 כיסה «opt out» / «quit texting»).
הצעה: מילה תקנית **כהודעה שלמה** (אחרי ניקוי פיסוק) ⇒ opt_out; «cancel (the) reminders/messages/texts» ⇒ opt_out.
"""
from datetime import date

import pytest

from app.conversation import Context, Intent, OwnerPolicy, Stop, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))

MISSED = ["END", "QUIT", "CANCEL", "STOPALL", "cancel the reminders", "בלי הודעות בבקשה", "חסמתי אתכם"]


@pytest.mark.xfail(strict=True, reason="XXXXXXXX: מילת הסרה תקנית / בחסר ⇒ UNKNOWN, התזכורות ממשיכות")
@pytest.mark.parametrize("text", MISSED)
def test_carrier_keyword_opts_out(text):
    d = respond(text, CTX)
    assert d.intent is Intent.OPT_OUT and d.stop is not Stop.NONE


@pytest.mark.parametrize("text", ["STOP", "UNSUB", "Stop pls", "הסר"])
def test_control_known_keywords(text):
    assert respond(text, CTX).intent is Intent.OPT_OUT
