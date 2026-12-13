"""מנהל 811 — מבקר 545 SSSSSSSSSSS + 545ב TTTTTTTTTTT: היסט מעוגן («שבוע מיום שישי», «a week after Friday», «a week from
the 15th») נרשם לעוגן לבדו ⇒ התזכורות חזרו לפני המועד שהלקוח נתן. עכשיו: עוגן + היסט, ומה שאינו עוגן — ללא שינוי."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import extract_date

TODAY = date(2026, 12, 13)   # ראשון


@pytest.mark.parametrize("text,want", [
    ("אשלם שבוע מהיום", date(2026, 12, 20)),
    ("אשלם שבועיים מהיום", date(2026, 12, 27)),
    ("אשלם שבוע ממחר", date(2026, 12, 21)),
    ("אשלם שבוע מעכשיו", date(2026, 12, 20)),
    ("אשלם שבוע מיום שישי", date(2026, 12, 25)),
    ("אשלם שבוע אחרי יום שישי", date(2026, 12, 25)),
    ("אשלם שבוע אחרי שישי", date(2026, 12, 25)),
    ("אשלם שבוע אחרי מחר", date(2026, 12, 21)),
    ("אשלם 3 ימים אחרי מחר", date(2026, 12, 17)),
    ("אשלם שלושה ימים אחרי יום שלישי", date(2026, 12, 18)),
    ("אשלם שבוע אחרי ה-15", date(2026, 12, 22)),
    ("אשלם 3 ימים אחרי ה-20.12", date(2026, 12, 23)),
    ("אשלם חודש מהיום", date(2027, 1, 13)),
    ("אשלם שבוע אחרי יום שני", date(2026, 12, 21)),
    ("אשלם שבוע אחרי שני", date(2026, 12, 21)),
    ("אשלם בשני שאחרי הבא", date(2026, 12, 21)),
    ("אשלם ביום חמישי שאחרי הבא", date(2026, 12, 24)),
    ("i'll pay a week after friday", date(2026, 12, 25)),
    ("i'll pay a week from the 15th", date(2026, 12, 22)),
    ("i'll pay 10 days from the 15th", date(2026, 12, 25)),
    ("i'll pay a week from monday the 21st", date(2026, 12, 28)),
    ("i'll pay two days after tomorrow", date(2026, 12, 16)),
    ("i'll pay a month from today", date(2027, 1, 13)),
    ("i'll pay 3 days after december 20", date(2026, 12, 23)),
    ("i'll pay two months from the 31st", date(2027, 2, 28)),   # יום שלא קיים ⇒ סוף החודש
])
def test_anchor_plus_offset(text, want):
    assert extract_date(text, TODAY) == (want, False)


@pytest.mark.parametrize("text", [
    "אשלם יומיים אחרי שישי הבא",      # «שישי הבא» ביום ראשון — שתי קריאות ⇒ שואלים
    "אשלם שבוע אחרי ה-40",
    "i'll pay a week after next friday",
])
def test_unresolved_anchor_is_vague_not_anchor(text):
    assert extract_date(text, TODAY) == (None, True)


@pytest.mark.parametrize("text,want", [
    # לא עוגן אחרי מילת היחס ⇒ ההתנהגות הקודמת
    ("אשלם תוך שבוע מיום קבלת החשבונית", (date(2026, 12, 20), False)),
    ("אשלם שבוע אחרי שאקבל משכורת", (None, True)),
    ("אשלם יום אחרי שני תשלומים", (None, False)),
    ("i'll pay a week after i get paid", (None, False)),
    ("i'll pay a week from yesterday", (None, False)),
    ("pay 2 weeks after the invoice", (None, False)),
    # בלי היסט ⇒ ללא שינוי
    ("אשלם ביום שישי", (date(2026, 12, 18), False)),
    ("אשלם מחר", (date(2026, 12, 14), False)),
    ("אשלם בעוד שבוע", (date(2026, 12, 20), False)),
    ("אשלם בעוד שבועיים", (date(2026, 12, 27), False)),
    ("i'll pay the day after tomorrow", (date(2026, 12, 15), False)),
    ("i'll pay a week from today", (date(2026, 12, 20), False)),
    ("i'll pay two weeks from monday", (date(2026, 12, 28), False)),
    ("i'll pay on friday", (date(2026, 12, 18), False)),
])
def test_boundaries_unchanged(text, want):
    assert extract_date(text, TODAY) == want
