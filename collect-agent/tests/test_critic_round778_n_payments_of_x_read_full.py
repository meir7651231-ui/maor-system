"""מבקר 778 · SSSSSSSSSSSSSSSSSSSS 🟠: «שילמתי 2 תשלומים של 400» (=800 ₪) ⇒ טענת תשלום מלא 1,200 ₪.

יתרה 1,200 ₪. «שילמתי פעמיים 300» / «I paid 300 twice» / «שילמתי 2×300» ⇒ partial 600 ₪ (מוכפל — תקין), אבל
«שילמתי 2 תשלומים של 400», «I paid 2 payments of 400» ⇒ PAID_CLAIM בלי paid_agorot ובלי partial, ולבעלים «טוען/ת
ששילם/ה 1,200 ₪» — 800 ₪ נקראים כמלא; «I made two payments of 300» ⇒ installment_count_claim בלי הסכום 600.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("שילמתי 2 תשלומים של 400", 80000), ("I paid 2 payments of 400", 80000), ("I made two payments of 300", 60000)]
CONTROLS = [("שילמתי פעמיים 300", 60000), ("I paid 300 twice", 60000)]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSSSSS: «2 תשלומים של 400» ⇒ כרטיס 1,200")
@pytest.mark.parametrize(("text", "agorot"), CASES)
def test_n_payments_of_x_multiplied(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot, (d.paid_agorot, d.tags, d.owner_summary)


@pytest.mark.parametrize(("text", "agorot"), CONTROLS)
def test_control_twice_multiplied(text, agorot):
    assert _d(text).paid_agorot == agorot
