"""מנהל 1052 · מבקר 861 + 862: מועד-התחלה של פריסה בלי «החל» («מה-20», «מהחודש הבא», «from the 20th»).

היה: «אשלם 300 כל חודש מה-20» ⇒ «החל מ-15.11» (ברירת המחדל) — המועד שהלקוח נקב נזרק. עכשיו אותו דין של «החל מ…»:
בתוך הדחייה המותרת (14 יום) ⇒ בטיוטה; רחוק / לא מפוענח ⇒ כרטיס 🗓. «מ» שאינו מועד (מקור הכסף, סכום, שעה) ⇒ בלי שינוי.
היום בבדיקות: 8.11.2026 (יום ראשון).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CARD = "מועד התחלה שלא ניתן לאשר אוטומטית"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "start"), [
    ("אשלם 300 כל חודש מה-20", "20.11"),
    ("אשלם 300 כל חודש מה-20 לחודש", "20.11"),
    ("אשלם 300 כל חודש מ-18.11", "18.11"),
    ("אשלם 300 כל חודש מיום רביעי", "11.11"),
    ("אשלם 300 כל חודש מהשבוע הבא", "19.11"),
    ("I'll pay 300 a month from the 20th", "20.11"),
    ("I'll pay 300 a month from Wednesday", "11.11"),
])
def test_near_start_in_draft(text, start):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST
    assert f"החל מ-{start}" in d.owner_summary, d.owner_summary[:120]
    assert CARD not in d.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם כל חודש 300 מהחודש הבא",
    "אשלם 300 כל חודש מדצמבר",
    "אשלם 300 כל חודש מינואר",
    "אשלם 300 כל חודש מ-1.12",
    "אשלם 300 כל חודש מה-1 לחודש",
    "אשלם 300 כל חודש מה-10 לחודש הבא",
    "אשלם 300 כל חודש מסוף החודש",
    "אשלם 300 כל חודש מ-5",          # 5.12 — מעבר ל-14 יום
    # «אשלם 300 כל חודש מ-8.11» (היום) הוצא: מבקר 863 — היום בתוך הדחייה המותרת ⇒ «החל מ-8.11» (גבי מנוע 27.12)
    "I'll pay 300 a month from December",
])
def test_far_or_unresolved_start_is_card(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST
    assert CARD in d.owner_summary, d.owner_summary[:120]
    assert "החל מ-" not in d.owner_summary.split('"')[0]


@pytest.mark.parametrize("text", [
    "אשלם 300 כל חודש",
    "אשלם 300 כל חודש מהמשכורת",
    "אשלם 300 כל חודש מהחשבון של אשתי",
    "אשלם 300 כל חודש מ-1200",
    "אשלם 300 כל חודש מ-2 החשבוניות",
    "אשלם 300 כל חודש מ-10 בבוקר",
    "I'll pay 300 a month from my salary",
])
def test_not_a_start_date_keeps_default(text):
    d = _d(text)
    assert "החל מ-15.11" in d.owner_summary, d.owner_summary[:120]


@pytest.mark.parametrize(("text", "expect"), [
    ("אשלם 300 כל חודש החל מה-20", "החל מ-20.11"),
    ("אשלם 300 כל חודש ב-20 לחודש", "החל מ-20.11"),
    ("אשלם 300 כל חודש החל ממחר", "החל מ-9.11"),
    ("אשלם 300 כל חודש החל מהחודש הבא", CARD),
])
def test_existing_hachel_paths_unchanged(text, expect):
    assert expect in _d(text).owner_summary


def test_start_today_is_draft_863():
    # מבקר 863 (גבי מנוע 27.12): היום = מועד-התחלה תקין, לא כרטיס
    assert "החל מ-8.11" in _d("אשלם 300 כל חודש מ-8.11").owner_summary
