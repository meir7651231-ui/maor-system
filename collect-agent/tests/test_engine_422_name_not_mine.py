"""גבי מנוע · מבקר 422 BBBBBBB — «<מסמך> של <שם הלקוחה>, לא שלי» ⇒ מספר שגוי; הלקוחה עצמה במחלוקת ⇒ נשארת מחלוקת."""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _intent(t):
    return respond(t, build_ctx({})).intent.value


@pytest.mark.parametrize("text", ["החשבונית של דנה, לא שלי — היא בחו״ל", "זה החוב של דנה, לא שלי",
                                  "ההודעה הזאת של דנה. לא שלי"])
def test_customer_name_attributed_and_denied_is_wrong_person(text):
    assert _intent(text) == "wrong_person"


@pytest.mark.parametrize("text", ["החיוב הזה לא שלי, טעות", "זה לא שלי, דנה כהן פה, הסכום שגוי",
                                  "החשבונית של יוסי, לא שלי"])
def test_own_dispute_or_other_name_not_wrong_person(text):
    assert _intent(text) != "wrong_person"
