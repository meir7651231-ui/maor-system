"""מבקר 810 · YYYYYYYYYYYYYYYYYYYYY 🟠: שארית df0389dd (מנהל 990) — קושי + הבטחה בלי «אבל» / הבטחה חלקית ⇒ המועד אבד.

990 תיקן «אין לי כסף החודש אבל אשלם מחר» ⇒ PROMISE 9.11 (hardship_then_promise), אבל רק עם «אבל/but»: בפסיק —
«אין לי כסף, אשלם מחר» / «I'm broke, I'll pay Friday» ⇒ CANT_PAY, promise_date=None, הצעת פריסה. והבטחה חלקית עם
מועד — «אין לי כסף אבל אשלם 200 מחר» / «I lost my job but I'll pay half on Friday» ⇒ CANT_PAY בלי מועד (התשלום החלקי
לא נעקב). בקרות: «אין לי כסף החודש אבל אשלם מחר» ⇒ 9.11; «I'm broke, I'll pay when I can» / «אין לי כסף, אולי אשלם
מחר» ⇒ CANT_PAY (בלי התחייבות — תקין).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = [("אין לי כסף, אשלם מחר", "2026-11-09"), ("I'm broke, I'll pay Friday", "2026-11-13"),
         ("אין לי כסף אבל אשלם 200 מחר", "2026-11-09"), ("I lost my job but I'll pay half on Friday", "2026-11-13")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYYYYY: «אין לי כסף, אשלם מחר» ⇒ המועד אבד")
@pytest.mark.parametrize(("text", "when"), CASES)
def test_hardship_promise_variants_keep_date(text, when):
    d = _d(text)
    assert str(d.promise_date) == when, (d.intent, d.promise_date)


def test_control_but_form():
    assert str(_d("אין לי כסף החודש אבל אשלם מחר").promise_date) == "2026-11-09"


@pytest.mark.parametrize("text", ["I'm broke, I'll pay when I can", "אין לי כסף, אולי אשלם מחר"])
def test_control_no_commitment(text):
    assert _d(text).intent is Intent.CANT_PAY
