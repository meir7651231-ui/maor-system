"""גבי מנוע 24.12 · QA44 + QA44b + QA42 G4 (היום 8.11.2026; חוב 1,200 ₪) — וריאציות ובקרות."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


HARD = ["החשבון שלי על אפס עד העשירי", "אחרי החשמל והמים לא נשארה לי אגורה", "every shekel went on fixing my car",
        "my account is overdrawn", "I'm overdrawn", "I'm scraping by until payday"]


@pytest.mark.parametrize("text", HARD)
def test_hardship_variants_pause(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.stop is Stop.PAUSE


def test_after_medical_nothing_left_is_sensitive():
    assert "sensitive" in _d("after the medical bills there's nothing left").tags


CTL = ["after that there's nothing left to say", "I'm getting by fine", "החשבון שלי אצלכם לא נכון", "הכסף לא הלך אליכם"]


@pytest.mark.parametrize("text", CTL)
def test_hardship_controls(text):
    assert _d(text).intent is not Intent.CANT_PAY


def test_money_went_to_you_is_paid_claim():
    assert _d("הכסף הלך אליכם אתמול בהעברה").intent is Intent.PAID_CLAIM


KIN = ["this isn't Dana, it's her brother, I'm paying her bill", "I'm not Dana, I'll cover her debt"]


@pytest.mark.parametrize("text", KIN)
def test_kin_payer_bill(text):
    d = _d(text)
    assert d.intent is not Intent.WRONG_PERSON and d.stop is Stop.PAUSE and "kin_answering" in d.tags


WEEKLY = ["I'll pay 100 weekly", "אעביר 120 כל שבוע עד שייגמר", "I will send 50 every week", "אשלם 100 בכל שבוע"]


@pytest.mark.parametrize("text", WEEKLY)
def test_declared_weekly_is_plan_request(text):
    assert _d(text).intent is Intent.PLAN_REQUEST


@pytest.mark.parametrize("text", ["I'll pay 100 next week", "אשלם 100 בשבוע הבא", "I'll pay on Friday"])
def test_declared_weekly_controls(text):
    assert _d(text).intent is Intent.PROMISE


@pytest.mark.parametrize("text", ["direct all further contact to my legal counsel", "my solicitor will be in touch",
                                  "address all correspondence to my attorney"])
def test_lawyer_contact_is_legal(text):
    d = _d(text)
    assert d.intent is Intent.LEGAL and d.stop is Stop.PAUSE and not d.reply
