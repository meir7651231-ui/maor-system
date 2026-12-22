"""מבקר 760 · AAAAAAAAAAAAAAAAAAAA 🟡: הבטחה על סכום חלקי ⇒ כרטיס «התחייב/ה לשלם עד 8.11» בלי הסכום.

היתרה 1,200 ₪. «אשלם 500 היום», «I'll pay 500 today», «אוכל לשלם 500 היום», «אני יכולה לשלם רק 1000 עכשיו» ⇒
PROMISE 8.11 ולבעלים «דנה כהן התחייב/ה לשלם עד יום ראשון 8.11» — כאילו הובטח כל החוב; הסכום החלקי (500 / 1,000)
מופיע רק בציטוט ההודעה (לא בשורת-הסטטוס ולא כתג `partial`), ובעל העסק מצפה ל-1,200 ₪.
ו-«אני יכולה לשלם רק 500» / «I can only pay 500» / «I can pay 500 today»
⇒ UNKNOWN בלי השהיה. שונה מ-595 (פיצול מפורש «…ואת השאר בחודש הבא») ומ-757 (פשרה «ונסגור»/«total»).
בקרות: «שילמתי 1000 כבר» ⇒ PAID_CLAIM partial «חלק (1,000 ₪) מתוך 1,200 ₪»; «אשלם היום» ⇒ 8.11.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

PARTIAL = [("אשלם 500 היום", "500"), ("I'll pay 500 today", "500"), ("אוכל לשלם 500 היום", "500"),
           ("אני יכולה לשלם רק 1000 עכשיו", "1,000"), ("אני יכולה לשלם רק 500", "500"),
           ("I can only pay 500", "500"), ("I can pay 500 today", "500")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAAAA: «אשלם 500 היום» ⇒ «התחייב/ה לשלם עד 8.11» בלי הסכום")
@pytest.mark.parametrize("text,amount", PARTIAL)
def test_partial_amount_in_owner_summary(text, amount):
    d = _d(text)
    head = (d.owner_summary or "").split("ההודעה:")[0].split('"')[0]
    assert d.intent is not Intent.UNKNOWN and ("partial" in d.tags or amount in head), (d.intent, d.tags, head)


def test_control_partial_paid_claim():
    d = _d("שילמתי 1000 כבר")
    assert d.intent is Intent.PAID_CLAIM and "1,000" in d.owner_summary


def test_control_plain_promise_today():
    assert str(_d("אשלם היום").promise_date) == "2026-11-08"
