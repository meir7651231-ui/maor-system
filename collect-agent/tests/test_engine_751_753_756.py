"""גבי מנוע (22.12, הוראת Grok): מבקרים 751, 753–756 — תיקון שורש + וריאציות וביקורות-שווא."""
from datetime import date

import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ── 753: «хватит» / «قف» רק כסירוב-בודד או + פועל-פנייה ──
@pytest.mark.parametrize("text", ["денег не хватит", "мне не хватит денег, заплачу позже", "хватит ли денег — не знаю",
                                  "قف قليلا سأدفع", "قف، لحظة"])
def test_753_not_opt_out(text):
    assert _d(text).stop is not Stop.PERMANENT, text


@pytest.mark.parametrize("text", ["хватит!", "хватит уже писать", "Хватит мне звонить",
                                  "قف!", "قف عن الإرسال", "قف الرسائل"])
def test_753_still_opt_out(text):
    assert _d(text).stop is Stop.PERMANENT, text


# ── 754: ילד/ה בצבא לא בולע הבטחה; הלקוח/ה ובן/בת-הזוג נשארים מוגנים ──
@pytest.mark.parametrize("text,want", [("הבן שלי בצבא ואשלם ביום ראשון", date(2026, 11, 15)),
                                       ("הבת שלי בצבא, אעביר מחר", date(2026, 11, 9))])
def test_754_child_promise_kept(text, want):
    assert _d(text).promise_date == want


@pytest.mark.parametrize("text", ["אני בצבא", "בעלי בצבא", "אשתי בשירות סדיר"])
def test_754_self_and_spouse_protected(text):
    assert "reservist" in _d(text).tags, text


# ── 751 ──
@pytest.mark.parametrize("text", ["We demand a full refund", "I'm entitled to a refund", "could we get a refund please",
                                  "refund my money", "תחזיר לי את הכסף מיד", "החזירו לנו את כל הכסף"])
def test_751_refund_variants(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE, (text, d.intent)


@pytest.mark.parametrize("text", ["do you offer refunds?", "the refund policy says 30 days",
                                  "I got the refund, thanks"])
def test_751_controls_not_demand(text):
    assert _d(text).intent is not Intent.DISPUTE, text


# ── 755 ──
@pytest.mark.parametrize("text", ["it's probably a scam", "this looks like a scam", "r u scammers?", "fraud?",
                                  "this isn't a scam, right?"])
def test_755_concern(text):
    d = _d(text)
    assert "phishing_concern" in d.tags and "abusive" not in d.tags, (text, d.tags)


@pytest.mark.parametrize("text", ["you scammers!", "ur scamming me", "you are idiots"])
def test_755_insult_stays_abusive(text):
    assert _d(text).intent is Intent.ABUSIVE, text


# ── 756 ──
@pytest.mark.parametrize("text", ["ילדתי אתמול", "ילדנו תאומים", "אני אחרי לידה", "אני בחופשת לידה",
                                  "אני בהריון בסיכון גבוה",
                                  "I'm on bed rest", "high-risk pregnancy, can't work", "the house caught fire",
                                  "הדירה שלנו עלתה באש", "נשרפה לנו הדירה"])
def test_756_variants(text):
    d = _d(text)
    assert d.stop is not Stop.NONE and "sensitive" in d.tags and d.escalate is Escalation.URGENT, (
        text, d.intent, d.tags)


@pytest.mark.parametrize("text", ["I fired the plumber", "fire away", "ילדתי בת 5 תשלם בשבוע הבא"])
def test_756_controls(text):
    assert "sensitive" not in _d(text).tags, text
