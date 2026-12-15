"""critic סבב 605 · BBBBBBBBBBBBBB 🟡 (גבי מנוע) — תקיפת 8923c0e7 (מנהל 813 / ZZZZZZZZZZZZZ): עדיין רשימה.

התיקון: מילת ערוץ + סמן העדפה **צמוד** (רק / מעדיפ / עדיף / ולא ל… / להעביר את התקשורת / only / prefer / instead).
ניסוח טבעי שהסמן לא צמוד או לא ברשימה + «איך משלמים?» ⇒ עדיין how_to_pay נקי: «מייל עדיף לי.», «וואטסאפ זה הכי נוח לי.»,
«במייל יותר נוח לי.», «תעברו למייל בבקשה.», «תשתמשו במייל מעכשיו.», «email works better for me.», «please use email from
now on.», «WhatsApp is easier for me.», «I'd like to get these by email.» (לבדם ⇒ unknown + כרטיס). מקצה לקצה (SMS, אומת
ל-2): needs_owner=0, בלי השהיה, טיוטת קישור ב-SMS, תקציר בלי ההעדפה. זהו השורש של 589/603/598: שאלה + משפט לא-מסווג ⇒
השאלה מוחקת את הכרטיס. הצעה מבנית (כמו UUUUUUUUUUUUU): משפט שלבדו = unknown לא נמחק ע״י שאלת-תשלום.
בקרה: «switch me to email please. איך משלמים?» / «contact me by email instead of texts?» ⇒ channel_pref + השהיה.
"""
import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

Q = " איך משלמים?"


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


PREF = ["מייל עדיף לי.", "וואטסאפ זה הכי נוח לי.", "במייל יותר נוח לי.", "תעברו למייל בבקשה.", "תשתמשו במייל מעכשיו.",
        "email works better for me.", "please use email from now on.", "WhatsApp is easier for me.",
        "I'd like to get these by email."]


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBB: העדפת ערוץ טבעית + שאלה ⇒ how_to_pay נקי")
@pytest.mark.parametrize("t", PREF)
def test_natural_channel_pref_with_question_not_clean(t):
    d = _d(t + Q)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBB: מקצה לקצה — needs_owner=0, קישור ב-SMS")
def test_inbound_email_better_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", PREF[0] + Q)
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1, (dict(row), out["intent"], out.get("owner_summary"))


def test_controls():
    d = _d("switch me to email please." + Q)
    assert "channel_pref" in d.tags and d.stop == Stop.PAUSE
    assert _d("מייל עדיף לי").escalate != Escalation.NONE
