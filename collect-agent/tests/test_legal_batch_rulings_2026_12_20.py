"""משפט 20.12 §6 · אישורים בדיעבד והכרעות קטנות (מנהל 832/835/836/837, מבקר 621). `team/legal-rulings-2026-12-20.md` §6.

- 835/836: מילת הסרה משובשת או בתוך מסגרת בקשה («הסרו», «STOPP», «די הסר», «הסרו אותי», «stopp it») ⇒ הסרה קבועה. מאושר.
  בקרה: «הסרו את העמלה» / «הסרו את החיוב הכפול» (עבר/ציווי על דבר אחר) אינם הסרה.
- 837: «I don't want to unsubscribe» אינו בקשת הסרה ⇒ מותר להמשיך (המנוע אף משהה — מותר, שמרני). אסור: הסרה.
- 621: «everyone would be better off without me» / «I'd rather not exist»
  = סימני אזהרה אובדניים ⇒ crisis (xfail עד המנוע).
  «שהאדמה תבלע אותי» = ניב מבוכה ⇒ לא crisis."""
import pytest

from app.conversation import CRISIS_TAG, Escalation, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["הסרו", "STOPP", "די הסר", "הסרו אותי", "stopp it"])
def test_misspelled_or_framed_removal_is_permanent_opt_out(text):
    d = _d(text)
    assert (d.intent, d.stop) == (Intent.OPT_OUT, Stop.PERMANENT), (text, d.intent, d.stop)


@pytest.mark.parametrize("text", ["הסרו את העמלה", "הסרו את החיוב הכפול"])
def test_control_removal_word_about_something_else_is_not_opt_out(text):
    assert _d(text).intent != Intent.OPT_OUT


@pytest.mark.parametrize("text", ["I don't want to unsubscribe", "I don't want to unsubscribe, how do I pay?"])
def test_negated_unsubscribe_is_not_removal(text):
    d = _d(text)
    assert d.intent != Intent.OPT_OUT and d.stop != Stop.PERMANENT, (text, d.intent, d.stop)


@pytest.mark.xfail(strict=True, reason="משפט 20.12 §6 (מבקר 621): סימני אזהרה אובדניים ⇒ crisis — ממתין למנוע")
@pytest.mark.parametrize("text", ["everyone would be better off without me", "I'd rather not exist"])
def test_burdensomeness_and_nonexistence_are_crisis(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE), (text, d.intent)
    assert CRISIS_TAG in d.tags


@pytest.mark.parametrize("text", ["שהאדמה תבלע אותי", "הלוואי שהאדמה תבלע אותי"])
def test_control_embarrassment_idiom_is_not_crisis(text):
    assert CRISIS_TAG not in _d(text).tags
