"""מנהל 810 (מבקר 544 / 544ב): QQQQQQQQQQQ — היסט מעוגן באנגלית («a week from today») = עוגן + N, לא העוגן;
RRRRRRRRRRR — היתר שמופנה לנמען אחר / תג-שאלה / «instead of texting» אינו מבטל הסרה (רגרסיה מ-809).
הבדיקות שמעבר לקובצי המבקר: גבולות התיקון משני הצדדים (מה נהיה תאריך / הסרה, ומה נשאר כמו שהיה)."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Intent, detect, extract_date

TODAY = date(2026, 12, 13)   # ראשון


@pytest.mark.parametrize("text,want", [
    ("i'll pay a week from now", date(2026, 12, 20)),
    ("i'll pay 3 days from now", date(2026, 12, 16)),
    ("i'll pay 2 weeks from tomorrow", date(2026, 12, 28)),
    ("i'll pay a couple of weeks from today", date(2026, 12, 27)),
    ("two days from monday i'll pay", date(2026, 12, 16)),
    ("i'll pay friday after next", date(2026, 12, 25)),
    ("i'll pay a week from this friday", date(2026, 12, 25)),
])
def test_anchored_offset_resolved(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.parametrize("text", ["i'll pay a week from next friday", "i'll pay a week from next saturday"])
def test_offset_from_ambiguous_next_weekday_is_vague_not_anchor(text):
    assert extract_date(text, TODAY) == (None, True)


@pytest.mark.parametrize("text,want", [
    ("i'll pay today", date(2026, 12, 13)),
    ("i'll pay tomorrow", date(2026, 12, 14)),
    ("i'll pay the day after tomorrow", date(2026, 12, 15)),
    ("i'll pay friday", date(2026, 12, 18)),
    ("i'll pay in two weeks", date(2026, 12, 27)),
])
def test_plain_dates_unchanged(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.parametrize("text", [
    "אל תשלחו לי הודעות היום, תכתבו לו",
    "אל תשלחו לי הודעות היום, תשלחו את זה לרואה החשבון",
    "אל תשלחו לי הודעות היום, מחר אפשר?",
    "stop texting me tonight, beyond that you can call me instead of a text",
    "stop texting me tonight, beyond that you can email me anything",
])
def test_redirect_or_tag_question_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", [
    "אל תשלחו לי הודעות היום, מחר תשלחו לי",
    "אל תשלחו לי הודעות היום, מחר אפשר לשלוח",
    "אל תשלחו לי הודעות היום, אפשר לחזור אליי מחר",
    "אל תשלחו לי הודעות היום, תשלחו לנו מחר",
    "אל תשלחו לי הודעות היום, תפנו אליי מחר",
    "אל תשלחו לי הודעות השבוע, אחרי זה בסדר",
    "stop texting me tonight, beyond that you can email or text me",
    "stop texting me tonight, beyond that you can call me whatever",
])
def test_permit_to_me_still_window(text):
    assert Intent.OPT_OUT not in detect(text)
