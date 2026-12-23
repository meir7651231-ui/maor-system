"""מבקר 775 · PPPPPPPPPPPPPPPPPPPP 🟠: מילה בין «שילמתי» לסכום מעלימה את הסכום ⇒ הכרטיס מדווח תשלום מלא.

יתרה 1,200 ₪. «שילמתי אתמול 600» / «שילמתי בביט 600» / «שילמתי בהעברה 600» / «שילמתי רק 600» ⇒ partial 600 ₪ (תקין);
אבל «שילמתי במזומן 600», «שילמתי בטעות 600», «שילמתי עד עכשיו 600», «שילמתי בטעות 2400», «שילמתי בטעות 2,400 ש"ח»
⇒ PAID_CLAIM בלי paid ובלי תג partial/overpaid, ולבעלים «טוען/ת ששילם/ה 1,200 ₪» — טענת-חלק נקראת כטענת-מלא (ו-2,400
טענת-יתר נעלמת). «שילמתי 2400 בטעות» / «בטעות שילמתי 2400» ⇒ overpaid_claim 2,400 (תקין).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = [("שילמתי במזומן 600", 60000), ("שילמתי בטעות 600", 60000), ("שילמתי עד עכשיו 600", 60000),
         ("שילמתי בטעות 2400", 240000), ('שילמתי בטעות 2,400 ש"ח', 240000)]
CONTROLS = [("שילמתי בביט 600", 60000), ("שילמתי אתמול 600", 60000), ("שילמתי 2400 בטעות", 240000)]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _paid(d):
    return d.paid_agorot


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPPP: «שילמתי במזומן 600» ⇒ סכום נעלם, כרטיס 1,200")
@pytest.mark.parametrize(("text", "agorot"), CASES)
def test_amount_after_interposed_word_kept(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and _paid(d) == agorot, (d.tags, d.owner_summary)


@pytest.mark.parametrize(("text", "agorot"), CONTROLS)
def test_control_amount_kept(text, agorot):
    assert _paid(_d(text)) == agorot
