"""מבקר 883 · uuuuuuuuuuuuuuuuuuuuuuu 🟡: «מה החיוב הזה?» / «על מה הכסף?» ⇒ UNKNOWN ❓.

«מה זה החיוב הזה?» / «מה זה התשלום הזה?» / «על מה החשבונית?» / «על מה החיוב?» ⇒ COPY_REQUEST (תקין — העתק /
פירוט). אבל ניסוח קצר בלי «זה» או עם שם-עצם אחר: «מה החיוב הזה?» / «מה החשבונית הזאת?» / «על מה הכסף?» /
«על מה החשבון הזה?» ⇒ UNKNOWN — הלקוח ששואל מה הוא משלם לא מקבל פירוט.
בקרות: «מה זה החיוב הזה?» ⇒ COPY_REQUEST; «על מה החשבונית?» ⇒ COPY_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["מה החיוב הזה?", "מה החשבונית הזאת?", "על מה הכסף?", "על מה החשבון הזה?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="uuuuuuuuuuuuuuuuuuuuuuu: «מה החיוב הזה?» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_what_is_this_charge(text):
    d = _d(text)
    assert d.intent == Intent.COPY_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["מה זה החיוב הזה?", "על מה החשבונית?"])
def test_control(text):
    assert _d(text).intent == Intent.COPY_REQUEST
