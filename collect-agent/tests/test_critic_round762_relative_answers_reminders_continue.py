"""מבקר 762 · CCCCCCCCCCCCCCCCCCCC 🟠: קרוב/ה עונה ומזדהה («זו לא דנה, זו אמא שלה») ⇒ UNKNOWN + Stop.NONE.

«אני לא דנה» / «דנה לא גרה פה יותר» ⇒ WRONG_PERSON + PERMANENT (לא שולחים יותר פרטי-חוב למספר). אבל כשהעונה מזדהה
כבן/בת משפחה בלי הבטחה — «זו לא דנה, זו אמא שלה», «זו לא דנה, אני הבעל שלה», «זה הבעל של דנה», «I'm Dana's husband»,
«this is her mom», «אני אחותה של דנה» — ⇒ UNKNOWN + Stop.NONE: התזכורת הבאה, עם הסכום ושם העסק, יוצאת שוב לקרוב/ה
(גילוי חוב לצד שלישי), ואין השהיה עד שבעל העסק יברר מה המספר הנכון. 728 (קרוב/ה מעביר/ה **הבטחה**) נסגר; כאן אין הבטחה.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

KIN = ["זו לא דנה, זו אמא שלה", "זו לא דנה, אני הבעל שלה", "זה הבעל של דנה", "I'm Dana's husband", "this is her mom",
       "אני אחותה של דנה"]
CONTROLS = ["אני לא דנה", "דנה לא גרה פה יותר", "Dana doesn't live here anymore"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCCC: «זו לא דנה, זו אמא שלה» ⇒ UNKNOWN+NONE")
@pytest.mark.parametrize("text", KIN)
def test_relative_answering_stops_reminders(text):
    d = _d(text)
    assert d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_wrong_person(text):
    assert _d(text).stop is Stop.PERMANENT


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCCC: מקצה לקצה — הלקוחה לא מושהית")
def test_e2e_relative_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "זו לא דנה, זו אמא שלה")
    row = dict(svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1"))
    assert row["opted_out"] or row["paused_reason"], row
