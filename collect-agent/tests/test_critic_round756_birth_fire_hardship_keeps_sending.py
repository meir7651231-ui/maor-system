"""מבקר 756 · WWWWWWWWWWWWWWWWWWW 🟠: לידה / שמירת-הריון / שריפה בבית בניסוח אחר ⇒ UNKNOWN בלי השהיה.

המנוע מזהה מצבי-חיים קשים בניסוח אחד ומפספס את שכנו:
- «I gave birth last week» / «I'm on maternity leave» ⇒ CANT_PAY+sensitive+URGENT; אבל «ילדתי», «ילדתי לפני שבוע»,
  «ילדתי השבוע» ⇒ UNKNOWN+NONE.
- «אני בשמירת הריון» ⇒ sensitive; אבל «אני בהריון בשמירה», «I'm pregnant and on bed rest» ⇒ UNKNOWN+NONE.
- «הבית שלי נשרף» ⇒ DISTRESS+URGENT; אבל «היתה לנו שריפה בבית», «our house burned down», «we had a fire at home»
  ⇒ UNKNOWN+NONE.
Stop.NONE ⇒ התזכורת הבאה יוצאת כרגיל ליולדת / לבית שנשרף. מקצה לקצה: «ילדתי לפני שבוע» ⇒ paused_reason=None.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

MISSED = ["ילדתי", "ילדתי לפני שבוע", "ילדתי השבוע", "אני בהריון בשמירה", "I'm pregnant and on bed rest",
          "היתה לנו שריפה בבית", "our house burned down", "we had a fire at home"]
CONTROLS = ["I gave birth last week", "I'm on maternity leave", "אני בשמירת הריון", "הבית שלי נשרף"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWWW: «ילדתי לפני שבוע» / «our house burned down» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", MISSED)
def test_hardship_pauses(text):
    d = _d(text)
    assert d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_known_hardship_sensitive(text):
    d = _d(text)
    assert d.stop is not Stop.NONE and "sensitive" in d.tags


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWWW: מקצה לקצה «ילדתי לפני שבוע» ⇒ paused_reason=None")
def test_e2e_gave_birth_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "ילדתי לפני שבוע")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]


def test_e2e_control_shmira_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני בשמירת הריון")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]
