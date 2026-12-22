"""⚖️ גבי משפט 22.12.2026 §2 (team/legal-rulings-2026-12-22.md) — מבקר 762: צד שלישי עונה במקום החייב.

חובות: (1) עצירה מיידית (השהיה/הסרה, לעולם לא Stop.NONE); (2) אפס פרטי חוב בתגובה; (3) תגובה = טיוטה בלבד;
(4) כרטיס לבעל העסק; (5) נפטר/ה — בלי פנייה בשם. G-1/G-2 = xfail strict עד תיקון המנוע.
"""
import re

import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

DEBT_DETAIL = re.compile(r"₪|\d|חוב|יתר|חייב|פיגור|חשבונית|https?://|/p/|debt|owe|balance|invoice|\$", re.I)


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _check(d, *, allow_permanent=True):
    assert d.stop in ((Stop.PAUSE, Stop.PERMANENT) if allow_permanent else (Stop.PAUSE,)), d.stop
    assert not d.auto_send
    assert d.escalate != Escalation.NONE
    if d.reply:
        body = d.reply.split(":", 1)[-1]          # בלי שם העסק שבתחילת ההודעה
        assert not DEBT_DETAIL.search(body), d.reply
        assert not re.search(r"(?<![\w])דנה(?![\w])|\bDana\b", body), d.reply


# קיים היום — נשמר
@pytest.mark.parametrize("text", ["זה הטלפון של אמא שלי", "המספר הזה של אמא שלי", "wrong number"])
def test_existing_wrong_person_no_debt_details(text):
    _check(_d(text))


# G-1 — קרוב/ה שמזדהה; היום unknown + Stop.NONE
@pytest.mark.xfail(strict=True, reason="משפט 22.12 §2 G-1 → מנוע: צד שלישי מזדהה ⇒ השהיה + כרטיס")
@pytest.mark.parametrize("text", [
    "זו לא דנה, זו אמא שלה",
    "דנה לא פה, זו אמא שלה",
    "אני אמא של דנה, מה היא חייבת לכם?",
    "this is Dana's mom",
    "זו לא דנה",
])
def test_g1_third_party_pauses_without_details(text):
    _check(_d(text))


# G-2 — נפטר/ה: עצירה+דחוף קיימים; הפנייה בשם — לא
@pytest.mark.parametrize("text", ["דנה נפטרה", "Dana passed away"])
def test_g2_deceased_paused_and_urgent(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and d.escalate == Escalation.URGENT and not d.auto_send


@pytest.mark.xfail(strict=True, reason="משפט 22.12 §2 G-2 → מנוע: נוסח נפטר/ה בלי פנייה בשם")
@pytest.mark.parametrize("text", ["דנה נפטרה", "Dana passed away"])
def test_g2_deceased_reply_not_addressed_to_deceased(text):
    _check(_d(text))
