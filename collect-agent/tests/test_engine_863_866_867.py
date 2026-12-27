"""גבי מנוע 27.12 · מבקר 863 (פריסה שמתחילה היום) · 866 (קצב חודשי מעוגן ⇒ פריסה) · 867 (סכום אחרי צירוף-יום)."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אשלם 4 תשלומים של 300 החל מהיום", "אשלם 300 כל חודש החל מעכשיו",
                                  "I'll pay 300 a month from today"])
def test_863_more_start_today(text):
    s = _d(text).owner_summary
    assert "טיוטת הצעה" in s and "החל מ-8.11" in s


def test_863_tomorrow_unchanged():
    assert "החל מ-9.11" in _d("אשלם 300 כל חודש החל ממחר").owner_summary


@pytest.mark.parametrize(("text", "asked"), [("אשלם 300 כל ראש חודש", "1.12"), ("אשלם 300 כל תחילת חודש", "1.12"),
                                             ("I'll pay 300 at the start of every month", "1.12")])
def test_866_far_anchor_is_plan_card_with_date(text, asked):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and f"המועד שהתבקש: {asked}" in d.owner_summary


def test_866_near_anchor_is_plan_draft():
    s = _d("אשלם 300 בכל 10 לחודש").owner_summary
    assert "טיוטת הצעה" in s and "החל מ-10.11" in s


@pytest.mark.parametrize("text", ["אשלם 300 בראש חודש", "אשלם 300 בסוף החודש"])
def test_866_one_off_anchor_stays_promise(text):
    assert _d(text).intent is Intent.PROMISE


@pytest.mark.parametrize("text", ["אשלם אחרי החגים 400", "אשלם ביום שישי בערב 300", "אשלם במוצאי שבת 250 שקל"])
def test_867_more_day_phrases(text):
    assert "partial_promise" in _d(text).tags


@pytest.mark.parametrize("text", ["אשלם מחר בערב 8", "אשלם ביום שישי בבוקר 10", "אשלם אחרי 300"])
def test_867_clock_or_bare_not_amount(text):
    assert "partial_promise" not in _d(text).tags
