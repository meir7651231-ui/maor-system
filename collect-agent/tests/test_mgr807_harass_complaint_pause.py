"""מנהל 807 — שורת 806 ב-BACKLOG: תלונת הטרדה שאינה בקשת הסרה נקייה.

«אל תטרידו אותי בעבודה», «למה אתם מטרידים אותי», «זו הטרדה» ⇒ היה «לא ברור» **בלי השהיה**: התזכורות המשיכו למי
שכתב שהן מטרידות אותו (באנגלית «why are you harassing me» כבר עוצר). עכשיו: השהיה + כרטיס (`harass_complaint`),
בלי תשובה אוטומטית ובלי הסרה לצמיתות — אדם מכריע.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, Stop, detect, respond

CTX = Context(today=date(2026, 12, 13), business="סטודיו")

COMPLAINT = [
    "אל תטרידו אותי בעבודה", "אל תטרידו אותי עם זה, אני יודע", "אל תציקו לי בשעות כאלה", "אל תנדנדו לי על זה",
    "למה אתם מטרידים אותי", "למה אתם מטרידים אותי?", "למה אתם מציקים לי", "אתם מטרידים אותי!", "אתם כל הזמן מנדנדים לי",
    "מטרידים אותי כבר שבוע", "תודה אבל אתם מנדנדים לי", "זו הטרדה", "זה כבר ממש הטרדה", "תפסיקו עם ההטרדות",
    "קיבלתי, אבל אתם מציקים לנו",
]
UNCHANGED_NO_PAUSE = [
    "אתם לא מטרידים אותי", "זו לא הטרדה", "אל תטרידו את אמא שלי", "הוא מטריד אותי", "הילדים מציקים לי אז שכחתי",
    "הם מטרידים אותי בעבודה", "סליחה על ההטרדה", "סליחה שאני מטריד אתכם", "תודה", "קיבלתי תודה",
]


@pytest.mark.parametrize("text", COMPLAINT)
def test_harass_complaint_pauses_with_card(text):
    d = respond(text, CTX)
    assert d.stop == Stop.PAUSE, (text, d.intent, d.stop)
    assert "harass_complaint" in d.tags
    assert d.auto_send is False and not d.reply
    assert any("מטרידות" in a for a in d.owner_actions)
    # לא הסרה לצמיתות על ניחוש
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", UNCHANGED_NO_PAUSE)
def test_not_a_complaint_about_us(text):
    d = respond(text, CTX)
    assert "harass_complaint" not in d.tags
    assert d.stop == Stop.NONE, (text, d.intent, d.stop)


@pytest.mark.parametrize("text,intent,stop", [
    ("אל תציקו לי אני אשלם", Intent.PROMISE, Stop.PAUSE),
    ("אל תטרידו אותי, שילמתי כבר", Intent.OPT_OUT, Stop.PERMANENT),   # תצפית 806 (ד): הסרה + טענת תשלום
    ("אל תטרידו אותי", Intent.OPT_OUT, Stop.PERMANENT),
    ("אל תטרידו אותי יותר", Intent.OPT_OUT, Stop.PERMANENT),
    ("תפסיקו להטריד אותי", Intent.OPT_OUT, Stop.PERMANENT),
])
def test_stronger_intent_wins(text, intent, stop):
    d = respond(text, CTX)
    assert (d.intent, d.stop) == (intent, stop)
    assert "harass_complaint" not in d.tags


def test_time_window_keeps_its_own_tag():
    d = respond("אל תטרידו אותי היום", CTX)
    assert d.stop == Stop.PAUSE and "time_window" in d.tags and "harass_complaint" not in d.tags
