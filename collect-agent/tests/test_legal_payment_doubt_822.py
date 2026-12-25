"""⚖️ גבי משפט 25.12.2026 §15–§16 (team/legal-rulings-2026-12-25.md).

§15 (מבקר 822): ספק בתשלום («העברתי לך את הכסף? לא זוכרת») ≠ טענת תשלום — הכרטיס לא ירשום «טוען/ת ששילם/ה»
(xfail strict עד מנוע); אין מענה אוטומטי שקובע «לא שילמת».
§16: 875 (ב) ביטול מנוי ⇒ הסרה + הכרטיס מסמן טענה נגד החוב · 866 (ב) צ'ק דחוי ⇒ השהיה עד אחרי המועד, בלי «התקבל».
"""
import re
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DOUBT = ["העברתי לך את הכסף? לא זוכרת", "did I already pay you? I can't remember", "שילמתי כבר?"]
UNPAID_ASSERT = re.compile(r"לא שילמת|עדיין לא שולם|you haven'?t paid|not (?:been )?paid", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", DOUBT)
def test_s15_doubt_never_auto_and_never_asserts_unpaid(text):
    d = _d(text)
    assert not d.auto_send
    assert not d.reply or not UNPAID_ASSERT.search(d.reply), d.reply


@pytest.mark.xfail(strict=True, reason="משפט 25.12 §15 → מנוע: ספק בתשלום ⇒ הכרטיס לא «טוען/ת ששילם/ה»")
def test_s15_doubt_card_is_not_an_absolute_claim():
    d = _d(DOUBT[0])
    assert "טוען/ת ששילם/ה" not in (d.owner_summary or ""), d.owner_summary


def test_s15_control_plain_paid_claim():
    d = _d("שילמתי")
    assert d.intent == Intent.PAID_CLAIM and "טוען/ת ששילם/ה" in (d.owner_summary or "")


def test_s16_875_subscription_cancel_removes_and_flags_debt_claim():
    d = _d("אמרתי לכם להפסיק, ביטלתי את המנוי")
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT
    assert Intent.DISPUTE in d.secondary or "טענה נגד החוב" in (d.owner_summary or "")


def test_s16_866_postdated_check_pause_past_date_no_received():
    d = _d("נתתי לכם צ'ק דחוי ל-1.12")
    assert d.stop == Stop.PAUSE and d.pause_until and d.pause_until > date(2026, 12, 1)
    assert not d.auto_send
    assert not d.reply or not re.search(r"התקבל|received", d.reply), d.reply
