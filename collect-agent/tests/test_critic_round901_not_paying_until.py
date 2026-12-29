"""מבקר 901 · nnnnnnnnnnnnnnnnnnnnnnnn 🟡: «not paying till next week» ⇒ UNKNOWN.

תיקון 899 (8f7837d3): «I won't pay until next week / the end of the month» ⇒ PROMISE (תקין); «I'm not paying until
tomorrow» ⇒ PROMISE (תקין). אבל ניסוחי-דחייה אנגליים אחרים לאותה כוונה: «not paying till next week» / «I'm not
going to pay until next week» / «not gonna pay until friday» / «im not paying till payday» (וגם «not paying until the
end of the month», «won't be paying until next week») ⇒ UNKNOWN «לא זיהיתי» — בלי השהיה ובלי שאלה עד מתי.
בקרות: «I won't pay until next week» / «I'm not paying until tomorrow» ⇒ לא UNKNOWN.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["not paying till next week", "I'm not going to pay until next week", "not gonna pay until friday",
         "im not paying till payday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="nnnnnnnnnnnnnnnnnnnnnnnn: «not paying till next week» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", CASES)
def test_not_paying_until(text):
    d = _d(text)
    assert d.intent != Intent.UNKNOWN, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I won't pay until next week", "I'm not paying until tomorrow"])
def test_control(text):
    assert _d(text).intent != Intent.UNKNOWN
