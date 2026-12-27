"""מבקר 871 · iiiiiiiiiiiiiiiiiiiiiii 🟡: תנאי זיכרון/זמן/הגעה («אם אזכור», «אם אספיק») ⇒ עדיין «התחייב/ה».

תיקון 868 (b3d8f467) תופס «אולי» ותנאי-אמצעים: «אם אקבל משכורת» / «אם אוכל» / «אם אצליח» / «if I can» ⇒ hedged_promise
(⏳, לא «התחייב/ה»). אבל תנאי מאותו סוג על זיכרון/זמן/הגעה עובר כהתחייבות מוצקה: «אשלם מחר אם אזכור» / «אם אספיק» /
«אם אספיק אשלם מחר» / «אם אגיע לבנק» ⇒ «דנה כהן התחייב/ה לשלם עד 9.11», התזכורות מושהות.
בקרות: «אשלם מחר אם אוכל» ⇒ לא «התחייב/ה»; «אשלם מחר אם אפשר» (נימוס) ⇒ «התחייב/ה».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם מחר אם אזכור", "אשלם מחר אם אספיק", "אם אספיק אשלם מחר", "אשלם מחר אם אגיע לבנק"]


def _head(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"})).owner_summary.split("ההודעה")[0]


@pytest.mark.xfail(strict=True, reason="iiiiiiiiiiiiiiiiiiiiiii: «אשלם מחר אם אזכור» ⇒ «התחייב/ה»")
@pytest.mark.parametrize("text", CASES)
def test_memory_time_hedge(text):
    head = _head(text)
    assert "התחייב" not in head, head[:90]


def test_control_means_hedge():
    assert "התחייב" not in _head("אשלם מחר אם אוכל")


def test_control_polite_if():
    assert "התחייב" in _head("אשלם מחר אם אפשר")
