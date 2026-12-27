"""מנהל 1049 (מבקר 859 · WWWWWWWWWWWWWWWWWWWWWWW 🟠): סכום אחרי הקצב ⇒ הטיוטה בסכום שהלקוח/ה ביקש/ה (היה: 3 × 400).

«אשלם כל חודש 300» / «בתשלומים חודשיים של 300» / «בתשלומים של 200» / «כל חודש 300 החל מיום שישי» ⇒ «של 300 / 200 ₪».
בקרות: יום בחודש («כל חודש ב-10»), מספר תשלומים («כל חודש 3 תשלומים»), דו-ספרתי בלי מטבע, אחוז, תאריך — לא סכום.
"""
import pytest

from app.conversation import Intent, _monthly_after_cadence_1049, normalize, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "n", "amt"), [
    ("אשלם כל חודש 300", 4, "300"),
    ("אשלם כל חודש 200", 6, "200"),
    ("אשלם בכל חודש 300", 4, "300"),
    ("אשלם בתשלומים חודשיים של 300", 4, "300"),
    ("אשלם בתשלומים של 200", 6, "200"),
    ("אפשר בתשלומים של 200?", 6, "200"),
    ('אשלם כל חודש 300 ש"ח', 4, "300"),
])
def test_stated_amount(text, n, amt):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST
    assert f"{n} תשלומים חודשיים של {amt} ₪" in d.owner_summary, d.owner_summary[:120]


def test_start_date_kept():
    d = _d("אשלם כל חודש 300 החל מיום שישי")
    assert "4 תשלומים חודשיים של 300 ₪, החל מ-13.11" in d.owner_summary, d.owner_summary[:120]


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם כל חודש 300", 30000),
    ("אשלם כל חודש 300,50", 30050),
    ("אשלם בתשלומים של 1,200", 120000),
    ("אשלם כל חודש 50 שקל", 5000),
    ("אשלם כל חודש ₪300", 30000),
    ("אשלם בתשלומים בסך 250", 25000),
])
def test_extractor(text, want):
    assert _monthly_after_cadence_1049(normalize(text)) == want


@pytest.mark.parametrize("text", [
    "אני משלמת כל חודש ב-10",
    "אשלם כל חודש 3 תשלומים",
    "אשלם כל חודש 50",
    "אשלם כל חודש 100 אחוז",
    "אשלם כל חודש 12.11",
    "אשלם כל חודשיים 300",
    "אשלם 300 כל חודש",
])
def test_extractor_none(text):
    assert _monthly_after_cadence_1049(normalize(text)) is None


@pytest.mark.parametrize("text", ["אשלם כל חודש 3 תשלומים", "אשלם כל חודש 50"])
def test_default_plan_unchanged(text):
    assert "3 תשלומים חודשיים של 400 ₪" in _d(text).owner_summary


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש", "אשלם 4 תשלומים של 300"])
def test_before_cadence_unchanged(text):
    assert "4 תשלומים חודשיים של 300 ₪" in _d(text).owner_summary
