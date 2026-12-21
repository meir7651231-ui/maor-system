"""מבקר 737 · DDDDDDDDDDDDDDDDDDD: עדכון פרט אישי **עם הערך החדש** ⇒ UNKNOWN בלי detail_correction.

688 מזהה בקשה לתקן פרט («תעדכנו את המייל שלי», «please update my email address in your system», «המספר שלי לא
נכון») ⇒ תג detail_correction + רישום בקשה (§14, מועד 30 יום) + כרטיס «✏️ לתקן פרט אישי». אבל כשהלקוח/ה כבר נותן/ת
את הערך החדש — «תעדכנו את המספר שלי ל-052-7654321», «update my number to 052-7654321», «my new number is
052-7654321», «המספר החדש שלי 052-7654321», «my email is dana@ex.com», «המייל שלי dana@ex.com», «my email changed»
⇒ UNKNOWN בלי תג: הבקשה לא נרשמת, ובעל העסק מקבל «לא זיהיתי» במקום כרטיס עדכון-פרט.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

WITH_VALUE = [
    "תעדכנו את המספר שלי ל-052-7654321",
    "update my number to 052-7654321",
    "my new number is 052-7654321",
    "המספר החדש שלי 052-7654321",
    "my email is dana@ex.com",
    "המייל שלי dana@ex.com",
    "my email changed",
]
CONTROLS = ["תעדכנו את המייל שלי", "please update my email address in your system", "המספר שלי לא נכון",
            "you have my phone number wrong"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDDD: עדכון פרט עם ערך ⇒ בלי detail_correction")
@pytest.mark.parametrize("text", WITH_VALUE)
def test_detail_update_with_value_tagged(text):
    d = _d(text)
    assert "detail_correction" in d.tags, (text, d.intent.name, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_detail_correction(text):
    assert "detail_correction" in _d(text).tags


@pytest.mark.parametrize("text", ["לא צריך לעדכן את המייל שלי אצלכם", "שילמתי, המספר שלי 052-7654321 אם צריך"])
def test_controls_not_correction(text):
    assert "detail_correction" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDDD: end-to-end ⇒ «לא זיהיתי»")
def test_e2e_with_value_not_unknown(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "תעדכנו את המספר שלי ל-052-7654321")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")


def test_e2e_control(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "תעדכנו את המייל שלי")
    assert "לא זיהיתי" not in (out.get("owner_summary") or "")
