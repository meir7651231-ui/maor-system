"""מבקר 713 (FFFFFFFFFFFFFFFFFF 🟠): «I paid, 300 still owed / due / unpaid / pending» ⇒ 1,200 מלא.
חוב 1,200 ₪. «I paid, I still owe 300», «I paid, still 300 to pay», «שילמתי, חייב עוד 300» ⇒ partial + «נשארו 300 ₪».
אבל כשהיתרה מתוארת בתואר אחרי הסכום — «I paid, 300 still owed», «I paid, 300 still due», «I paid, 300 unpaid», «I
paid, 300 pending», וכן «I paid, I owe you 300 more», «שילמתי, 300 עוד בחוב» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו» —
הלקוח אמר שנשאר חוב, והתזכורות מושהות על 300 ₪ שלא שולמו.
בקרות: «I paid, I still owe 300» / «I paid, still 300 to pay» / «שילמתי, חייב עוד 300» ⇒ «נשארו 300 ₪».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFF: owed / due / unpaid / pending ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["I paid, 300 still owed", "I paid, 300 still due", "I paid, 300 unpaid",
                                  "I paid, 300 pending", "I paid, I owe you 300 more", "שילמתי, 300 עוד בחוב"])
def test_owed_due_not_full(text):
    d = _d(text)
    assert "partial" in d.tags and "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid, I still owe 300", "I paid, still 300 to pay", "שילמתי, חייב עוד 300"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFF: מקצה לקצה")
def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, 300 still owed")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
