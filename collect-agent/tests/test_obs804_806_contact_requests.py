"""תצפיות מנהל 804/806 (BACKLOG) — שלושה פערים שנותרו פתוחים במנוע:

804 (ב): «למה לא התקשרתם אליי» ⇒ היה «לא ברור», בעוד «why didn't you call me» כבר callback.
806 (ג): «don't call me at work» / «אל תתקשרו אליי בלילה» ⇒ היה «לא ברור» **בלי השהיה** (רק «don't call me» לבדו השהה).
806 (ד): «אל תטרידו אותי, שילמתי כבר» ⇒ היה רק טענת תשלום — בקשת ההסרה לא נרשמה (בעוד «הסר אותי, שילמתי כבר»
          = הסרה + טענת תשלום).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["למה לא התקשרתם אליי", "למה לא התקשרתם אליי?", "למה לא חזרתם אליי?",
                                  "למה אף אחד לא התקשר אליי", "מדוע לא חזרתם אלינו", "למה עדיין לא התקשרתם אליי"])
def test_804b_why_didnt_you_call_is_callback(text):
    assert _d(text).intent == Intent.CALLBACK


@pytest.mark.parametrize("text", ["למה לא התקשרתם לאמא שלי", "למה לא התקשרתם אליו", "התקשרתם אליי אתמול, תודה"])
def test_804b_controls_not_callback(text):
    assert _d(text).intent != Intent.CALLBACK


@pytest.mark.parametrize("text", ["don't call me at work", "please don't call me at work", "don't call me at night",
                                  "do not call me during work hours", "don't call me in the morning",
                                  "אל תתקשרו אליי בעבודה", "אל תתקשרו אליי בלילה בבקשה", "אל תתקשרו אליי בשבת",
                                  "אל תתקשרו אליי בשעות העבודה"])
def test_806c_qualified_no_call_pauses_with_card(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "no_call" in d.tags and not d.auto_send, (d.stop, d.tags)
    assert any("בזמן / מקום מסוים" in a for a in d.owner_actions), d.owner_actions


@pytest.mark.parametrize("text", ["don't call me", "אל תתקשרו אליי"])
def test_806c_plain_no_call_unchanged(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "no_call" in d.tags
    assert not any("בזמן / מקום מסוים" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", ["don't call me at work, text me", "don't call me at work, I'll pay friday"])
def test_806c_extra_content_not_no_call(text):
    assert "no_call" not in _d(text).tags


@pytest.mark.parametrize("text", ["אל תטרידו אותי, שילמתי כבר", "אל תטרידו אותי. כבר שילמתי",
                                  "אל תציקו לי, שילמתי", "בבקשה אל תטרידו אותי, אני כבר שילמתי"])
def test_806d_harass_plus_paid_is_opt_out_and_paid_claim(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and Intent.PAID_CLAIM in d.secondary and d.stop == Stop.PERMANENT, \
        (d.intent, d.secondary, d.stop)


@pytest.mark.parametrize("text,intent", [("אל תציקו לי אני אשלם", Intent.PROMISE),
                                         ("אל תטרידו את אמא שלי, שילמתי", Intent.PAID_CLAIM)])
def test_806d_controls(text, intent):
    d = _d(text)
    assert d.intent == intent and d.stop != Stop.PERMANENT


def test_806d_situational_still_complaint():
    d = _d("אל תטרידו אותי בעבודה")
    assert d.intent == Intent.UNKNOWN and d.stop == Stop.PAUSE and "harass_complaint" in d.tags
