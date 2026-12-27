"""גבי מנוע 27.12 · מבקר 863 (פריסה שמתחילה היום) · 866 (חד-פעמי בלבד; נסגר במנהל 1058) · 867 (סכום אחרי צירוף-יום)."""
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


@pytest.mark.parametrize("text", ["אשלם 300 בראש חודש", "אשלם 300 בסוף החודש"])
def test_866_one_off_anchor_stays_promise(text):
    # 866 עצמו נסגר ע״י מנהל 1058; כאן רק נעילת החד-פעמי
    assert _d(text).intent is Intent.PROMISE


@pytest.mark.parametrize("text", ["אשלם אחרי החגים 400", "אשלם ביום שישי בערב 300", "אשלם במוצאי שבת 250 שקל"])
def test_867_more_day_phrases(text):
    assert "partial_promise" in _d(text).tags


@pytest.mark.parametrize("text", ["אשלם מחר בערב 8", "אשלם ביום שישי בבוקר 10", "אשלם אחרי 300"])
def test_867_clock_or_bare_not_amount(text):
    assert "partial_promise" not in _d(text).tags


@pytest.mark.parametrize("text", ['אשלם בתחילת השבוע הבא 300 ש"ח', "I'll pay tomorrow evening 400",
                                  "I'll pay Friday 400", "I'll pay tomorrow 50 shekels", "I'll pay next week 500"])
def test_qa54_amount_after_when_he_en(text):
    assert "partial_promise" in _d(text).tags


@pytest.mark.parametrize("text", ["I'll pay tomorrow evening 8", "I'll pay tomorrow at 8"])
def test_qa54_en_clock_not_amount(text):
    assert "partial_promise" not in _d(text).tags


def test_qa54_en_monthly_still_plan():
    assert _d("I'll pay tomorrow 300 a month").intent is Intent.PLAN_REQUEST
