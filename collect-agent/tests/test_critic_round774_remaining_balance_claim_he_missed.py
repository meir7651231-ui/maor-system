"""מבקר 774 · OOOOOOOOOOOOOOOOOOOO 🟡: טענת «נשארה יתרה של X» — באנגלית מחושבת, בעברית לא.

«I paid everything except 200» / «I paid all but 200» ⇒ PAID_CLAIM + partial, ובכרטיס «(לדבריו/ה נשארו 200 ₪ לתשלום —
כלומר שולמו כ-1,000 ₪)». המקבילה העברית «שילמתי הכל חוץ מ-200» / «…חוץ מ 200 שקל»
⇒ partial בלי הסכום (רק «חלק מתוך 1,200 ₪»),
וניסוחי-יתרה בלי «שילמתי» — «נשארו לי 200 לשלם», «נשאר רק 200», «אני חייבת רק 200», «I owe only 200 now»,
«only 200 left to pay» ⇒ UNKNOWN («הודעה שלא זיהיתי»), אף שכולם טענה ששולמו כ-1,000 ₪.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

HE_ALL_BUT = ["שילמתי הכל חוץ מ-200", "שילמתי הכל חוץ מ 200 שקל"]
REMAINING = ["נשארו לי 200 לשלם", "נשאר רק 200", "אני חייבת רק 200", "I owe only 200 now", "only 200 left to pay"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _head(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOOO: «שילמתי הכל חוץ מ-200» ⇒ בלי היתרה בכרטיס")
@pytest.mark.parametrize("text", HE_ALL_BUT)
def test_he_all_but_reports_remaining(text):
    assert "1,000" in _head(_d(text)), _d(text).owner_summary


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOOO: «נשארו לי 200 לשלם» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", REMAINING)
def test_remaining_balance_claim_recognized(text):
    assert _d(text).intent is not Intent.UNKNOWN


def test_control_en_all_but_reports_remaining():
    d = _d("I paid everything except 200")
    assert d.intent is Intent.PAID_CLAIM and "1,000" in _head(d)
