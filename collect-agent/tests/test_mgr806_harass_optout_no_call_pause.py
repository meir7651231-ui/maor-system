"""מנהל 806 — שתי תצפיות שנשארו פתוחות ב-BACKLOG מ-804 (שורת «נצפה ולא תוקן»).

(א) «אל תטרידו אותי» / «אל תציקו לי» בלי חלון זמן ⇒ היה «לא ברור» **בלי השהיה**: התזכורות המשיכו למי שביקש שיניחו
    לו, בעוד «תפסיקו להטריד אותי», «עזבו אותי», «don't bother me» כבר היו הסרה. עכשיו אותו דין.
(ב) «don't call me» / «אל תתקשרו אליי» לבדו ⇒ היה כרטיס בלי השהיה (ועם «thanks» — בלי כרטיס בכלל). הכרעה: גבי לא
    מתקשר, ולכן לא ברור למה הלקוח מתכוון ⇒ השהיה + כרטיס, אדם מכריע. לא הסרה לצמיתות על ניחוש.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, Stop, detect, respond

CTX = Context(today=date(2026, 12, 13), business="סטודיו")

HARASS_OPTOUT = [
    "אל תטרידו אותי", "אל תציקו לי", "אל תטרידו", "אל תציקו", "אל תטריד אותי בבקשה", "בבקשה אל תטרידו אותי",
    "אל תטרידו אותי יותר", "אל תציקו לי יותר!!", "אל תטרידו אותנו אף פעם", "תודה, אל תטרידו אותי", "אל תנדנדו לי",
    "נא לא להטריד", "לא להציק לי יותר", "אל תטרידו אותי שוב.", "אל תטרידו אותי היום ואף פעם",
    # אותו פער בפועלי הפנייה: «בבקשה» / «תודה» בזנב
    "אל תכתבו לי בבקשה", "אל תפנו אליי תודה",
]
HARASS_NOT_OPTOUT = [
    # תצפית 806 (ד) · גבי backend 23.12: «אל תטרידו אותי, שילמתי כבר» עבר להסרה + טענת תשלום
    # (tests/test_obs804_806_contact_requests.py) — כמו «הסר אותי, שילמתי כבר»
    "אל תציקו לי אני אשלם", "אל תציקו, אשלם מחר", "אל תטרידו אותי אני אשלם ביום ראשון",
    "אל תטרידו אותי היום", "אל תטרידו אותי בשבת", "אל תטרידו אותי לפני ראשון",
    "אל תטרידו את אמא שלי", "אל תטרידו אותי בעבודה", "אל תטרידו אותי עם זה, אני יודע", "למה אתם מטרידים אותי",
    "אני לא רוצה שתחשבו שאני אומר אל תטרידו אותי",
]


@pytest.mark.parametrize("text", HARASS_OPTOUT)
def test_harass_request_is_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", HARASS_NOT_OPTOUT)
def test_harass_boundaries_are_not_optout(text):
    assert Intent.OPT_OUT not in detect(text)


def test_harass_with_paid_claim_keeps_both():
    assert set(detect("אל תטרידו אותי יותר, שילמתי")) >= {Intent.OPT_OUT, Intent.PAID_CLAIM}


def test_harass_end_to_end_removes_permanently():
    d = respond("אל תטרידו אותי", CTX)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT


@pytest.mark.parametrize("text", ["אל תטרידו אותי היום", "אל תטרידו אותי לפני ראשון"])
def test_harass_with_window_stays_pause_not_removal(text):
    d = respond(text, CTX)
    assert d.stop == Stop.PAUSE and "time_window" in d.tags


@pytest.mark.parametrize("text", ["אל תציקו לי אני אשלם מחר"])   # תצפית 806 (ד): «…, שילמתי כבר» ⇒ הסרה
def test_harass_with_payment_content_is_not_removed(text):
    assert respond(text, CTX).stop != Stop.PERMANENT


NO_CALL_ONLY = [
    "don't call me", "Please don't call me!", "do not call this number", "do not call this number, thanks",
    "אל תתקשרו אליי", "בבקשה אל תתקשרו אליי, תודה", "נא לא להתקשר אליי",
]


@pytest.mark.parametrize("text", NO_CALL_ONLY)
def test_bare_no_call_pauses_with_card(text):
    d = respond(text, CTX)
    assert d.stop == Stop.PAUSE and "no_call" in d.tags and not d.auto_send
    assert any("שלא יתקשרו" in a for a in d.owner_actions)
    assert Intent.OPT_OUT not in d.all_intents


# תצפית 806 (ג): «don't call me at work» (זנב מקום/זמן בלבד) עבר להשהיה + no_call
# (tests/test_obs804_806_contact_requests.py)
@pytest.mark.parametrize("text", ["don't call me, text me", "אל תתקשרו אליי, תשלחו מייל",
                                  "don't call me at work, text me"])
def test_no_call_with_other_content_is_unchanged(text):
    d = respond(text, CTX)
    assert d.stop == Stop.NONE and "no_call" not in d.tags


@pytest.mark.parametrize("text,intent,stop", [
    ("don't call me again", Intent.OPT_OUT, Stop.PERMANENT),
    ("אל תתקשרו אליי יותר", Intent.OPT_OUT, Stop.PERMANENT),
    ("don't call me, I paid", Intent.PAID_CLAIM, Stop.PAUSE),
    ("please call me", Intent.CALLBACK, Stop.NONE),
    ("don't call me before 9am, call me after", Intent.CALLBACK, Stop.NONE),
])
def test_no_call_neighbours_keep_their_meaning(text, intent, stop):
    d = respond(text, CTX)
    assert d.intent == intent and d.stop == stop and "no_call" not in d.tags


# ═══ מבקר 541 · MMMMMMMMMMM (רגרסיה מ-805): מילות-התמידיות של 805 + היתר באותו משפט ⇒ חלון, לא הסרה ═══
@pytest.mark.parametrize("text", [
    "stop texting me tonight, beyond that it's ok", "do not text me today, from now on only before 9am",
    "stop texting me this week, every week after that works", "don't text me today - always fine tomorrow",
    "stop texting me tonight, beyond that feel free",
])
def test_805_words_followed_by_permission_are_window(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", [
    "stop texting me today and always", "stop texting me today and always, ok?", "stop texting me today and beyond",
    "stop texting me tonight, beyond that you can't", "stop texting me today and every day, it is not ok",
    "stop texting me today and from now on please", "stop texting me today. and forever.",
    "do not text me tonight. Always.", "stop contacting me tonight and for the rest of my life",
    "stop texting me today - forever, ok?",
])
def test_805_permanence_without_real_permission_stays_optout(text):
    assert Intent.OPT_OUT in detect(text)
