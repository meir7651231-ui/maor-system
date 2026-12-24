"""גבי עיצוב 24.12 · QA43-עיצוב (BACKLOG): שורת המשימה של רצפת ההגנה («לבדוק: בהודעה יש סימן ל-legal…») הציגה לבעל
העסק את שם ה-intent הפנימי באנגלית. עכשיו בעברית — לכל כוונות הרצפה, בסדר קבוע.
"""
import re

import pytest

from app.conversation import _FLOOR_INTENTS, FLOOR_INTENT_HE, respond
from evals.harness import build_ctx

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})
ENGLISH_INTENT = re.compile(r"\b(?:" + "|".join(i.value for i in _FLOOR_INTENTS) + r")\b")


def test_every_floor_intent_has_hebrew_label():
    assert set(FLOOR_INTENT_HE) == set(_FLOOR_INTENTS)
    assert all(not re.search(r"[A-Za-z]", v) for v in FLOOR_INTENT_HE.values())


@pytest.mark.parametrize("text", ["התייעצתי עם עו״ד, מה הסכום?", "I talked to a lawyer, how much is it?"])
def test_lawyer_consult_line_hebrew(text):
    lines = [a for a in respond(text, CTX).owner_actions if a.startswith("לבדוק:")]
    assert lines == ["לבדוק: בהודעה יש סימן לעו״ד / משפטי שהמנוע לא אישר — להחליט אם לעצור"], lines


def test_no_english_intent_names_in_owner_actions():
    texts = ["התייעצתי עם עו״ד, מה הסכום?", "I talked to a lawyer, how much is it?", "הסכום לא נכון, איך משלמים?",
             "אשלם מחר, תפסיקו לשלוח", "דיברתי עם עורך דין", "אבא שלי ישלם"]
    for t in texts:
        for a in respond(t, CTX).owner_actions:
            assert not ENGLISH_INTENT.search(a), (t, a)
