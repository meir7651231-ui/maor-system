"""מבקר סבב 325 (גבי מנוע): «לא אוכל לשלם גם/אפילו X» ⇒ X נרשם כהבטחה.

נבדק [מאומת], 25.3.2027, «עד מתי?»:
  ✓ אימות 323 BB (מנהל 511): «אין בעיה ב-15», «לא, ב-15», «ב-15 בטוח», «אצליח ב-15», «בטוח, ב-15» ⇒ 15.4; מספרים שאינם
    יום — «אין בעיה, 15 ש"ח בחודש», «ב-15 אחוז הנחה בסדר», «קומה 15 אין בעיה», «בטוח, 15 שקל» ⇒ לא מועד; «15 תשלומים זה
    בסדר» ⇒ בקשת פריסה; «ב-15 לא, אין בעיה ב-20» ⇒ 20.4; «ב-15 שילמתי, אין בעיה» ⇒ טענת תשלום. fuzz 322 — 0/208.
  ✓ מנהל 512: «I can't pay until after Passover» / «לא אוכל לשלם עד אחרי פסח» ⇒ אחרי פסח (5.5); «not even after
    Passover» / «אין לי כסף, גם אחרי פסח לא» ⇒ קושי כלכלי (לא מועד).
  🟠 CC · app/conversation.py (לקסיקון השלילה של 509/512): «גם»/«אפילו» בין פועל השלילה לביטוי הזמן שוברים את החלון —
    «לא אוכל לשלם גם מחר» ⇒ 26.3, «לא אוכל לשלם גם בחודש הבא» ⇒ 10.4, «לא אוכל לשלם גם אחרי פסח» / «…אפילו אחרי פסח»
    ⇒ «רשמנו שהתשלום צפוי אחרי פסח (עד 5.5)» — ההפך. (בסדר הפוך «גם מחר לא אוכל» ⇒ תקין; באנגלית «not even after» תקין.)
  🟡 «I can't pay until after Passover, maybe never» / «אשלם מחר, אולי אף פעם» ⇒ הבטחה — הסתייגות שמבטלת את ההבטחה.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _d(text):
    r = respond(text, replace(build_ctx({"state": "awaiting_date"}), today=TODAY))
    return r.requested_date or r.promise_date


def test_512_and_reverse_order_control():
    assert _d("לא אוכל לשלם עד אחרי פסח") == date(2027, 5, 5)
    assert _d("גם מחר לא אוכל") is None and _d("I can't pay, not even after Passover") is None


@pytest.mark.xfail(strict=True, reason="סבב 325 CC: «לא אוכל לשלם גם/אפילו X» ⇒ X נרשם")
@pytest.mark.parametrize(("text", "negated"), [
    ("לא אוכל לשלם גם מחר", date(2027, 3, 26)), ("לא אוכל לשלם גם בחודש הבא", date(2027, 4, 10)),
    ("לא אוכל לשלם גם אחרי פסח", date(2027, 5, 5)), ("לא אוכל לשלם אפילו אחרי פסח", date(2027, 5, 5)),
])
def test_gam_afilu_negation(text, negated):
    assert _d(text) != negated


@pytest.mark.xfail(strict=True, reason="סבב 325: «…, maybe never» / «אולי אף פעם» ⇒ עדיין הבטחה")
@pytest.mark.parametrize("text", ["I can't pay until after Passover, maybe never", "אשלם מחר, אולי אף פעם"])
def test_hedge_cancels_promise(text):
    assert _d(text) is None
