"""מנהל 836 — המשך 835 («נשאר פתוח» א׳): מילת הסרה משובשת בתוך מסגרת בקשה סגורה מכובדת.

לפני התיקון: «נא הסרר» / «תעשו הסרר» / «הסרר אותי» / «i said stopp» / «stopp it» ⇒ UNKNOWN, בלי עצירה —
התזכורות ממשיכות לצאת למי שביקש להפסיק. וכן פער עקביות: «תעשו הסרה» / «אני מבקש הסרה» (מילה תקנית עם
פתיח) היו UNKNOWN. עכשיו כולן נקראות כמילה התקנית ⇒ אותו מסלול כמו «STOP» / «הסר».
המסגרת סגורה ומעוגנת לכל ההודעה; הבקרות נועלות מה **לא** נתפס.
"""
import pytest

from app.conversation import Intent, Stop, _bare_optout_typo_835, detect, respond
from evals.harness import build_ctx

FRAMED = ["תעשו הסרר", "נא הסרר", "בבקשה הסרר", "אנא הסרר", "אני מבקש הסרר", "אני מבקשת הסרר בבקשה", "די הסרר",
          "הסרר אותי", "הסרו אותי", "הסרו אותנו", "להסירר אותי", "נא להסירר", "בקשה להסרר", "להסרהה",
          "נא, הסרר!", "i said stopp", "I SAID STOPP", "stopp it", "stopp sending", "stopp sending me",
          "stopp texting us", "stopp!!! enough", "just stopp", "kindly ST0P", "unsuscribe", "please unsuscribe me",
          "PLEASE STOPP TEXTING ME", "pls stopp it now"]
FRAMED_STD = ["תעשו הסרה", "אני מבקש הסרה", "אני מבקשת הסרה בבקשה", "די הסר", "בקשה להסיר אותי",
              "מבקש הסרה", "נא להסיר"]
NOT_OPTOUT = ["stopp worrying", "stopp it's paid", "stopp it please i paid", "הסרו את הקנס", "הסרר את החוב",
              "נא הסרר את הקנס", "stopp me from paying", "i said stopp worrying", "הסרו אותי מהחוב",
              "אני מבקש הסרת הקנס", "נא להסיר את הריבית", "להסרט", "תעשו הסרט", "הסרו אותה", "just stoop",
              "please step", "i said shop", "stopp sending invoices to my accountant", "stopp the late fee",
              "אני מבקש הסרה של הקנס", "די הסרתי"]
UNCHANGED = ["stop", "i said stop", "stop sending", "הסר", "הסרה", "הסירו אותי", "אני רוצה לשלם", ""]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", FRAMED + FRAMED_STD)
def test_framed_request_is_permanent_optout(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT, (text, d.intent, d.stop)
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", FRAMED + FRAMED_STD)
def test_decision_equals_canonical(text):
    """ההכרעה זהה לזו של המילה התקנית — לא מסלול חדש."""
    canon = _bare_optout_typo_835(text)
    assert canon in ("stop", "הסר")
    assert _d(text) == _d(canon)


@pytest.mark.parametrize("text", NOT_OPTOUT)
def test_other_words_in_message_are_not_optout(text):
    assert _bare_optout_typo_835(text) == text
    assert _d(text).intent != Intent.OPT_OUT
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", UNCHANGED)
def test_canonical_messages_pass_through(text):
    assert _bare_optout_typo_835(text) == text


def test_long_message_never_canonicalised():
    text = "אני מבקש הסרר " + "בבקשה " * 8
    assert len(text.strip()) > 40 and _bare_optout_typo_835(text) == text
