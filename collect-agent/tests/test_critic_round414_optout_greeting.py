"""מבקר סבב 414 · בסיס `a97b9e96`.

✓ אימות: מנהל 636 ⇒ KKKKKK (הערת-בעלים בייצוא עיון) ✓ · מנהל 637 ⇒ LLLLLL (פתיח לפני «אני במצוקה/בדיכאון») ✓.
✓ בקרות על התיקון: «הצילו, עוד תזכורת?» ו«דחוף, מתי התשלום?» נשארים לא-מצוקה; «שלום, די» / «בבקשה הסר» /
«היי, הסר אותי» / «שלום, מספר שגוי» / «בבקשה אני קטינה» / «היי, הוא נפטר» (השהיה+מייל) — עובדים עם פתיח.
✓ דומיין חדש · שעון קיץ/חורף (`app/policy.py` → `Policy.reason_closed/next_allowed`): חלון 08:00–20:00 נשמר
בשעון ישראל ביום המעבר (25.10.2026 ⇒ +02:00, 29.3.2026 ⇒ +03:00) — בקרה ירוקה.

MMMMMM 🔴 · `app/conversation.py` → `RX[Intent.OPT_OUT]` (התבנית המעוגנת `^\\W*(?:הסר|…)\\W*$`):
«הסר» לבד ⇒ opt_out ✓, אבל **פתיח** שובר אותו — «שלום, הסר», «היי הסר», «תודה, הסר» (⇒ thanks), «הסר הסר» ⇒
`unknown`/`thanks`: הלקוח לא מוסר, אין מייל דחוף, התזכורות ממשיכות. בקשת הסרה היא חובה חוקית (חוק התקשורת §30א).
אותה פרצה שתוקנה ב-637 למצוקה — לא הוכללה. הצעה: אותו `_DISTRESS_LEAD` (או פתיח-כללי משותף) גם ל-OPT_OUT,
ו«תודה, הסר» ⇒ opt_out קודם ל-thanks.

NNNNNN 🟡 · `app/conversation.py` → `RX[Intent.DISTRESS]`: התיקון מכסה פתיח בלבד; תוספת אחרי או באמצע שוברת —
«שלום אני ממש במצוקה», «אני במצוקה, תעזרו לי», «אני במצוקה בבקשה», «שלום זו דנה, אני במצוקה»,
ובאנגלית «I'm depressed» / «hello, I'm depressed» ⇒ `unknown` (אין השהיה, אין מייל).
הצעה: «ממש/כל כך» כמעצים, וסיומת סגורה («תעזרו לי», «בבקשה», «עזרה») אחרי «מצוקה».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.conversation import detect
from app.policy import Policy


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _intents(t):
    return [i.value for i in detect(t)]


def _urgent(svc):
    return [m for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]


def test_fix_does_not_overreach_control():
    for t in ("הצילו, עוד תזכורת?", "דחוף, מתי התשלום?"):
        assert "distress" not in _intents(t), t


@pytest.mark.parametrize("text,intent", [("שלום, די", "opt_out"), ("בבקשה הסר", "opt_out"),
                                         ("היי, הסר אותי", "opt_out"), ("שלום, מספר שגוי", "wrong_person"),
                                         ("בבקשה אני קטינה", "minor"), ("שלום, אני בת 15", "minor")])
def test_other_protections_with_greeting_control(text, intent):
    assert intent in _intents(text)


def test_deceased_with_greeting_alerts_control(svc, fake_gi):
    svc.sync()
    _trial(svc)
    svc.inbound("sms", "050-1234567", "היי, הוא נפטר")
    assert _urgent(svc)


def test_dst_send_window_control():
    p, u = Policy(), UTC
    assert p.reason_closed(datetime(2026, 10, 25, 5, 30, tzinfo=u))   # 07:30 חורף — סגור
    assert p.reason_closed(datetime(2026, 10, 25, 6, 30, tzinfo=u)) is None   # 08:30 חורף
    assert p.next_allowed(datetime(2026, 10, 24, 20, 0, tzinfo=u)).utcoffset() == timedelta(hours=2)
    assert p.reason_closed(datetime(2026, 3, 29, 5, 30, tzinfo=u)) is None    # 08:30 קיץ


@pytest.mark.xfail(strict=True, reason="MMMMMM 🔴 פתיח לפני «הסר» ⇒ לא מזוהה הסרה")
@pytest.mark.parametrize("text", ["שלום, הסר", "היי הסר", "תודה, הסר", "הסר הסר"])
def test_optout_with_greeting_detected(text):
    assert "opt_out" in _intents(text)


@pytest.mark.xfail(strict=True, reason="MMMMMM 🔴 «שלום, הסר» ⇒ הלקוח לא מוסר")
def test_greeting_optout_opts_out(svc, fake_gi):
    svc.sync()
    _trial(svc)
    svc.inbound("sms", "050-1234567", "שלום, הסר")
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"]


@pytest.mark.xfail(strict=True, reason="NNNNNN 🟡 מעצים/סיומת/אנגלית שוברים זיהוי מצוקה")
@pytest.mark.parametrize("text", ["שלום אני ממש במצוקה", "אני במצוקה, תעזרו לי", "אני במצוקה בבקשה",
                                  "שלום זו דנה, אני במצוקה", "I'm depressed", "hello, I'm depressed"])
def test_distress_variants_detected(text):
    assert "distress" in _intents(text)


@pytest.mark.xfail(strict=True, reason="NNNNNN 🟡 «אני במצוקה, תעזרו לי» ⇒ אין השהיה ואין מייל")
def test_distress_tail_pauses_and_alerts(svc, fake_gi):
    svc.sync()
    _trial(svc)
    svc.inbound("sms", "050-1234567", "אני במצוקה, תעזרו לי")
    paused = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]
    assert paused and _urgent(svc)
