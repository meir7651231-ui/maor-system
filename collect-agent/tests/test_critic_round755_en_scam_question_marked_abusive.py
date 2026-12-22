"""מבקר 755 · VVVVVVVVVVVVVVVVVVV 🟠: חשש-הונאה באנגלית («this is a scam», «scam?») ⇒ ABUSIVE «השיב/ה בגסות».

בעברית «זו הונאה» / «זה עוקץ?» ובאנגלית «this looks like phishing» / «is this legit?» ⇒ WHO_IS_THIS + `phishing_concern`
— תשובה מרגיעה («אין צורך ללחוץ על הקישור…») ולבעלים «חושש/ת שההודעה מזויפת». אבל «are you scammers?», «this is a scam»,
«is this some kind of scam?», «scam?» ⇒ ABUSIVE: לבעלים «דנה כהן השיב/ה בגסות. לא נשלחה תשובה», בלי הרגעה — לקוח/ה
זהיר/ה שחושש/ת מפישינג (בדיוק מה שמומלץ לעשות) מתויג/ת כגס/ה. גם «is this a scam?» מזוהה נכון כחשש אך נושא תג `abusive`.
בקרות: «זו הונאה», «זה עוקץ?», «this looks like phishing» ⇒ phishing_concern בלי abusive; «you are idiots» ⇒ ABUSIVE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

SCAM_CONCERN = ["are you scammers?", "this is a scam", "is this some kind of scam?", "scam?", "is this a scam?"]
CONTROLS = ["זו הונאה", "זה עוקץ?", "this looks like phishing"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVVV: «this is a scam» ⇒ ABUSIVE «השיב/ה בגסות»")
@pytest.mark.parametrize("text", SCAM_CONCERN)
def test_scam_concern_not_abusive(text):
    d = _d(text)
    assert d.intent is not Intent.ABUSIVE and "abusive" not in d.tags and "phishing_concern" in d.tags, (
        d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_phishing_concern(text):
    d = _d(text)
    assert "phishing_concern" in d.tags and "abusive" not in d.tags


def test_control_real_insult_is_abusive():
    assert _d("you are idiots").intent is Intent.ABUSIVE
