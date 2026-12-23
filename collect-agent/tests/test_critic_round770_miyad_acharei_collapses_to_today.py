"""מבקר 770 · KKKKKKKKKKKKKKKKKKKK 🟠: «אשלם מיד אחרי <מועד>» ⇒ promise_date=היום — «מיד» דורס את המועד.

היום ראשון 8.11. «אשלם אחרי שבת» / «אשלם ישר אחרי שבת» / «I'll pay right after Shabbat» ⇒ 15.11; אבל «אשלם מיד אחרי
שבת», «אשלם מיד אחרי השבת», «אשלם מיד במוצאי שבת», «אשלם מיד אחרי יום שלישי», «אשלם מיד אחרי שישי», «אשלם מיד אחרי החג»
⇒ promise_date=8.11 (היום): ההשהיה נגמרת מחר, ולבעלים «התחייב/ה לשלם עד יום ראשון 8.11» — הלקוח/ה מתויג/ת כמי שהפר/ה
הבטחה כבר מחר, ומקבל/ת תזכורת «ציינת שתוכל/י לשלם עד 8.11» לפני השבת שאחריה הבטיח/ה. קיים גם לפני 7a3d205b (נבדק).
"""
import datetime

import pytest

from app.conversation import respond
from evals.harness import build_ctx

TODAY = datetime.date(2026, 11, 8)
MIYAD = ["אשלם מיד אחרי שבת", "אשלם מיד אחרי השבת", "אשלם מיד במוצאי שבת", "אשלם מיד אחרי יום שלישי",
         "אשלם מיד אחרי שישי",
         "אשלם מיד אחרי החג"]
CONTROLS = ["אשלם אחרי שבת", "אשלם ישר אחרי שבת", "I'll pay right after Shabbat"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKKKK: «אשלם מיד אחרי שבת» ⇒ promise_date=היום")
@pytest.mark.parametrize("text", MIYAD)
def test_miyad_acharei_not_today(text):
    d = _d(text)
    assert d.promise_date != TODAY, (d.promise_date, d.owner_summary)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_after_shabbat_next_week(text):
    assert _d(text).promise_date == datetime.date(2026, 11, 15)


def test_control_bare_miyad_today():
    assert _d("אשלם מיד").promise_date == TODAY
