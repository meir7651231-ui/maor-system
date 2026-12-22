"""מבקר 759 · ZZZZZZZZZZZZZZZZZZZ 🟡: «end of month» / «month end» / «בעשירי» ⇒ הבטחה «בלי תאריך», השהיה ל-3 ימים.

«I'll pay at the end of the month» / «will pay end of the month» / «אשלם בסוף החודש» ⇒ promise_over_limit + כרטיס
«לאשר את יום שני 30.11?». אבל בלי «the» — «I'll pay end of month», «I'll pay by month end», «I'll pay at month's end» —
⇒ PROMISE «אמר/ה שישלם/תשלם (בלי תאריך). שאלתי עד מתי; הושהה ל-3 ימים»: הלקוח/ה נשאל/ת שוב עד מתי (כבר ענה/תה),
ובעל העסק לא רואה בקשת-אישור ל-30.11. כנ״ל «אשלם בעשירי» (בלי «לחודש») ⇒ בלי תאריך, בעוד «אשלם בעשירי לחודש» /
«I'll pay on the tenth» ⇒ 10.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

LOST = ["I'll pay end of month", "I'll pay by month end", "I'll pay at month's end", "אשלם בעשירי"]
CONTROLS = ["I'll pay at the end of the month", "will pay end of the month", "אשלם בסוף החודש", "אשלם בעשירי לחודש",
            "I'll pay on the tenth"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _dated(d):
    return d.promise_date is not None or "promise_over_limit" in d.tags


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZZ: «end of month» / «בעשירי» ⇒ בלי תאריך")
@pytest.mark.parametrize("text", LOST)
def test_month_end_variant_dated(text):
    d = _d(text)
    assert _dated(d), (d.intent, d.tags, d.owner_summary)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_dated(text):
    assert _dated(_d(text))
