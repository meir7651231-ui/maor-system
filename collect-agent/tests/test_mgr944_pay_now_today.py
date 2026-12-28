"""מנהל 944 (מבקר 766 · GGGGGGGGGGGGGGGGGGGG 🟠) — «I'll pay now» נשאל «עד איזה תאריך בערך יהיה נוח לכם?».

הבאג: «עכשיו / מיד / בעוד שעה» באנגלית (ו-«עוד שעה» בעברית) לא מופה להיום ⇒ הבטחה בלי תאריך, השהיה של 3 ימים,
ותשובה אוטומטית ששואלת לקוח/ה שמשלם/ת ברגע זה עד מתי ישלם/תשלם. «I'm paying it right now» ⇒ «לא זיהיתי».
הכלל: פועל תשלום + מושא סגור + ביטוי מיידי **צמוד** ⇒ היום. מה שלא צמוד / שלילה / תנאי / שאלה / פריסה ⇒ ללא שינוי.
ועוד: scripts/smoke_server.sh ממתין עד 30 שניות לעליית השרת (CI אדום פעמיים בעומס, בלי באג).
"""
from pathlib import Path

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = "2026-11-08"

NOW_EN = [
    "I'll pay now", "i will pay now", "paying now", "paying it now", "sending it now", "I'll transfer it now",
    "I'll pay right away", "I'll pay straight away", "I'll pay immediately", "I'll pay it right now",
    "I'm paying it right now", "I'm paying right now", "I'll pay in a minute", "I'll pay in an hour",
    "I'll pay in 10 minutes", "I'll pay in a few minutes", "I'll pay within the hour", "I'll pay in half an hour",
    "I'll send the money now", "transferring the payment now", "Paying now, thanks!",
]
NOW_HE = ["אשלם עוד שעה", "אשלם בעוד שעה", "אשלם תוך חצי שעה", "אשלם עוד כמה דקות", "אשלם בעוד 10 דקות",
          "אשלם עוד שעתיים", "אעביר תוך שעה", "אשלם בעוד שלוש שעות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", NOW_EN + NOW_HE)
def test_immediate_payment_is_promise_for_today(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.reply)
    assert str(d.promise_date) == TODAY
    assert "עד איזה תאריך" not in (d.reply or "")


# לא היום: «now» שאינו צמוד לפועל התשלום, שלילה, תנאי, שאלה, פריסה, ומועד מפורש אחר
@pytest.mark.parametrize("text", [
    "I'm at work now, will pay",            # למה לא עכשיו (כמו מנהל 260)
    "I can't pay now",
    "I'm not paying now",
    "I won't pay now, maybe next week",
    "should I pay now?",
    "do I have to pay now?",
    "if I pay now do I get a discount",
    "I'll pay half now and half next month",
    "I don't have to pay now",
    "not now",
    "תתקשרו עוד שעה",
])
def test_not_dated_today(text):
    assert _d(text).promise_date is None


@pytest.mark.parametrize("text,expected", [
    ("I'll pay now and the rest on Friday", "2026-11-13"),   # «and» אחרי now ⇒ הכלל לא חל, המועד המפורש נשאר
    ("I'll pay in 2 days", "2026-11-10"),
    ("I'll pay in a week", "2026-11-15"),
    ("אשלם עוד שבוע", "2026-11-15"),
    ("אשלם בעוד 3 ימים", "2026-11-11"),
    ("I'll pay tomorrow", "2026-11-09"),
    ("I can't pay now, I'll pay on Friday", "2026-11-13"),
])
def test_explicit_dates_unchanged(text, expected):
    assert str(_d(text).promise_date) == expected


@pytest.mark.parametrize("text,intent", [
    ("I can't pay now", Intent.CANT_PAY),
    ("I want to pay now", Intent.HOW_TO_PAY),
    ("I'll pay half now and half next month", Intent.PLAN_REQUEST),
    # מנהל 1064 (מבקר 873): דחייה עם «now» + «maybe» ⇒ deferral_no_commitment (היה DISPUTE)
    ("I won't pay now, maybe next week", Intent.UNKNOWN),
])
def test_intents_unchanged(text, intent):
    assert _d(text).intent == intent


def test_smoke_server_waits_30s_under_load():
    src = (Path(__file__).resolve().parents[1] / "scripts" / "smoke_server.sh").read_text("utf-8")
    assert "for _ in $(seq 1 150); do" in src and "תוך 30 שניות" in src
    assert "תוך 10 שניות" not in src
    # שרת שקרס עדיין נכשל מיד, לא אחרי 30 שניות
    assert 'kill -0 "$PID" 2>/dev/null || { cat "$TMP/server.log"; fail "השרת יצא לפני שעלה' in src
