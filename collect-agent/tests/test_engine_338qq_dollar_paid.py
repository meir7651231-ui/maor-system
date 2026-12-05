"""גבי מנוע · מבקר 338 QQ: «שילמתי N דולר» לא נרשם כ-N ₪ (לא ממירים מטבע), ושקלים מפורשים לא נפגעים."""
from __future__ import annotations

import pytest

from app.conversation import extract_paid_amount, normalize, respond
from evals.harness import build_ctx


@pytest.mark.parametrize("text", ["שילמתי 750 דולר", "שילמתי 2 אלף דולר", "I paid 2 thousand dollars",
                                  "העברתי $750", "I paid USD 300", "שילמתי 500$"])
def test_dollars_not_extracted(text):
    assert extract_paid_amount(normalize(text)) is None
    assert respond(text, build_ctx({})).paid_agorot is None


@pytest.mark.parametrize(("text", "agorot"), [
    ("שילמתי 750 שקל", 75000), ("שילמתי 750", 75000), ("שילמתי ₪750", 75000), ("שילמתי 2 אלף שקלים", 200000),
    ("שילמתי 700 ש\"ח (לא דולר)", 70000), ("I paid 750 NIS", 75000),
])
def test_shekels_still_extracted(text, agorot):
    assert respond(text, build_ctx({})).paid_agorot == agorot
