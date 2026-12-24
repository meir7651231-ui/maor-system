"""מנהל 804 — ארבע תצפיות שנשארו פתוחות ב-BACKLOG מ-797–800 (שורות «נצפה ולא תוקן»).

(א) «stop texting me <חלון>» הוסר לצמיתות, בעוד «do not text me <חלון>» ⇒ השהיה + כרטיס (798).
(ב) «please don't stop texting me» ⇒ הוסר לצמיתות לקוח שביקש להמשיך.
(ג) «don't call me» ⇒ `callback` («ביקש שיחזרו אליו») — ההפך; ועם «ever / again» זו בקשת הסרה שלא זוהתה.
(ד) עברית: «אל תפנו אליי לפני ראשון» ⇒ «לא ברור» בלי השהיה — התזכורות המשיכו בתוך החלון שהלקוח ביקש.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, Stop, detect, respond

CTX = Context(today=date(2026, 12, 13), business="סטודיו")

STOP_WINDOW = [
    "stop texting me today, after that ok", "stop texting me until Sunday", "please stop messaging me this week",
    "stop texting me for now", "Stop contacting me until next month",
    "just stop emailing me on Shabbat", "stop texting this number until Monday",
]
STOP_PERMANENT = [
    "stop texting me", "stop texting me today or ever", "stop texting me right now", "Stop. stop texting me this week",
    "unsubscribe. stop texting me this week", "stop texting me until you fix the invoice", "stop texting me forever",
    "stop texting me this week or after that", "stop sending reminders until Friday",
    "stop sending me reminders this week",
]


@pytest.mark.parametrize("text", STOP_WINDOW)
def test_stop_verb_with_window_pauses_instead_of_permanent_removal(text):
    assert Intent.OPT_OUT not in detect(text)
    d = respond(text, CTX)
    assert d.stop == Stop.PAUSE and not d.auto_send and "protective_floor" in d.tags


@pytest.mark.parametrize("text", STOP_PERMANENT)
def test_stop_verb_without_window_is_still_removal(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["please don't stop texting me", "feel free to never stop texting me",
                                  "do not stop sending me reminders", "never stop sending me reminders please",
                                  "Don't stop messaging me, I need the reminders"])
def test_negated_stop_is_not_removal_but_a_human_decides(text):
    assert Intent.OPT_OUT not in detect(text)
    d = respond(text, CTX)
    assert d.stop == Stop.PAUSE and not d.auto_send   # רצפת ההגנה: לא ממשיכים לבד, ולא מסירים לתמיד


@pytest.mark.parametrize("text", ["you never stop texting me", "why not stop texting me",
                                  "don't stop texting me. actually STOP", "don't delete my number, stop texting"])
def test_complaint_or_second_stop_is_still_removal(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["don't call me", "do not call me", "Do not call me.", "don't call me, text me",
                                  "don't call me, call my husband", "never phone me on Shabbat", "dont ring me",
                                  "אל תתקשרו אליי", "בבקשה אל תתקשרו אליי, תשלחו מייל", "נא לא להתקשר אליי"])
def test_negated_call_is_not_a_callback_request(text):
    got = detect(text)
    assert Intent.CALLBACK not in got and Intent.OPT_OUT not in got
    assert not respond(text, CTX).auto_send


@pytest.mark.parametrize("text", ["don't call me tonight or ever", "never call me again",
                                  "please don't call me anymore",
                                  "do not call this number ever again", "don't call me at all", "אל תתקשרו אליי יותר",
                                  "אל תתקשרו אליי אף פעם", "אל תתקשרו אלינו שוב"])
def test_negated_call_with_permanence_is_removal(text):
    got = detect(text)
    assert Intent.OPT_OUT in got and Intent.CALLBACK not in got


@pytest.mark.parametrize("text", ["please call me", "call me tomorrow", "you never call me back",
                                  "if you don't call me by Friday I'll go elsewhere",
                                  "don't call me before 9am, call me after", "give me a call",
                                  "תתקשרו אליי", "אל תתקשרו אליי היום, תתקשרו אליי מחר"])
def test_real_callback_requests_are_kept(text):
    assert Intent.CALLBACK in detect(text)


HE_WINDOW = [
    "אל תפנו אליי לפני ראשון", "אל תכתבו לי השבוע", "אל תכתבו לי עד סוף החודש", "אל תפנו אליי בשבת",
    "לא לפנות אליי עד יום שני בבקשה", "אל תכתבו לי בינתיים, אני בחו\"ל", "אל תפנו אלינו עד אחרי החגים",
    "אל תסמסו לי היום", "בבקשה אל תפנו אליי עד ה-15 לחודש",
]


@pytest.mark.parametrize("text", HE_WINDOW)
def test_hebrew_time_window_pauses_with_owner_card(text):
    assert Intent.OPT_OUT not in detect(text)
    d = respond(text, CTX)
    assert d.stop == Stop.PAUSE and not d.auto_send and "time_window" in d.tags
    assert any("להחליט מתי לחדש" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", ["אל תפנו אליי היום ואף פעם", "אל תכתבו לי השבוע ובכלל", "אל תפנו אליי בשבת או בכלל",
                                  "אל תפנו אליי", "אל תשלחו לי הודעות", "אל תשלחו לי הודעות בשבת ובכלל",
                                  "אל תפנו אליי יותר"])
def test_hebrew_permanence_or_no_window_is_removal(text):
    """גבי מנוע 24.12: «אל תשלחו לי הודעות בשבת» לבדו עבר להשהיה + כרטיס (משפט 21.12 §22 — ראו
    test_engine_recurring_window_798); עם «ובכלל» — הסרה."""
    assert Intent.OPT_OUT in detect(text)
    assert respond(text, CTX).stop == Stop.PERMANENT


@pytest.mark.parametrize("text", ["אל תשלחו לי את החשבונית היום", "אשלם עד יום ראשון", "לא שילמתי השבוע",
                                  "אל תדאגו, אשלם השבוע", "מה קורה היום"])
def test_hebrew_non_contact_sentences_do_not_get_window_pause(text):
    assert "time_window" not in respond(text, CTX).tags


@pytest.mark.parametrize("text,paused", [("אל תפנו אליי לפני ראשון", True), ("stop texting me until Sunday", True),
                                        ("please don't stop texting me", True)])
def test_end_to_end_paused_not_removed(svc, text, paused):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"]
    assert bool(row["paused_reason"]) is paused


def test_end_to_end_never_call_me_again_removes(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "never call me again")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"]
