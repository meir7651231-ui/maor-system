"""מבקר 623 (TTTTTTTTTTTTTT 🟠): בקשת הסרה בשגיאת הקלדה, כמילה בודדת, לא מכובדת.
סבלנות-השגיאות של «לולאה 17.11» (stpo/sotp/stopp) חלה רק כשבא אחריה פועל («stopp texting»); «הסר» עברי בלי סבלנות כלל.
«STOPP», «SOTP», «ST0P», «5TOP», «un-subscribe», «הסרר», «היסר», «הסרו», «הסרהה» ⇒ UNKNOWN + NORMAL + Stop.NONE.
מקצה לקצה: needs_owner=1 אבל opted_out=0 — הגבייה ממשיכה לפנות למי שביקש להפסיק (חוק התקשורת §30א).
בקרות: «STOP», «הסר», «S T O P», «STΟP» (אומיקרון), «unsubscibe», «stopp texting» = OPT_OUT; «stop worrying» לא הסרה.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

TYPOS = ["STOPP", "SOTP", "ST0P", "5TOP", "un-subscribe", "הסרר", "היסר", "הסרו", "הסרהה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTT: שגיאת הקלדה בהסרה כמילה בודדת ⇒ UNKNOWN בלי עצירה")
@pytest.mark.parametrize("text", TYPOS)
def test_bare_optout_typo_stops(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["STOP", "הסר", "S T O P", "STΟP", "unsubscibe", "stopp texting", "הסרה בבקשה"])
def test_control_recognized_optout(text):
    assert _d(text).intent == Intent.OPT_OUT


def test_control_stop_worrying_not_optout():
    assert _d("stop worrying").intent != Intent.OPT_OUT


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTT: מקצה לקצה — opted_out=0")
@pytest.mark.parametrize("text", ["STOPP", "הסרר"])
def test_end_to_end_optout_typo(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1


def test_control_end_to_end_stop(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "STOP")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1
