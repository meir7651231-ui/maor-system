"""מנהל 910 (מבקר 686 · EEEEEEEEEEEEEEEEE): «still owe <נושה אחר>» / «חוב לחברת החשמל» / «נשאר לי חוב לבנק»
אינם יתרת החוב.
נועל את שני הצדדים: נושה אחר ⇒ לא חלקי; כל מה שאינו ברור ⇒ נשאר יתרה (הכלל של 907).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _tags(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"})).tags


THIRD = [
    "I paid, I still owe the bank 300", "I paid, we still owe our landlord",
    "I paid, I still owe the tax authority 300",
    "I paid, I still owe the insurance company 300", "I paid, I still owe my brother 300",
    "I paid, I still owe the credit card company", "שילמתי, יש לי עוד חוב לחברת הביטוח",
    "שילמתי, נשאר לי חוב לעירייה",
    "שילמתי, נותר לי חוב לאמא שלי", "שילמתי, נשאר לי עוד חוב לביטוח לאומי", "שילמתי, יש לי עוד חוב לבעל הבית",
    "שילמתי, יש עוד חוב לוועד הבית", "שילמתי, יש לי עוד חוב לועד הבית",
]
REMAINDER = [
    "I paid, I still owe you 300", "I paid, I still owe 300", "I paid, I still owe the company 300",
    "I paid, I still owe the clinic 300", "I paid, I still owe my share", "I paid, I still owe my last payment",
    "I paid, I still owe the rest", "I paid, I still owe a bit", "I paid but I still owe my balance",
    "I paid, I still owe my part of the bill", "I paid, I still owe the bank transfer fee",
    "I paid, I still owe my landlord 300 and I still owe you 300", "I paid, I still owe the bank 300 with you",
    "שילמתי, נשאר לי חוב", "שילמתי, נשאר לי חוב לכם", "שילמתי, נשאר חוב לעסק", "שילמתי, יש עוד חוב לחברה",
    "שילמתי, נשאר לי חוב של 300", "שילמתי, יש לי עוד חוב לחברת הניקיון", "שילמתי, נשאר לי חוב לשלם",
    "שילמתי, נשאר לי חוב לבנק ונשאר לי 300 לשלם לכם",
]


@pytest.mark.parametrize("text", THIRD)
def test_third_party_creditor_is_not_remainder(text):
    assert "partial" not in _tags(text)


@pytest.mark.parametrize("text", REMAINDER)
def test_unclear_or_business_stays_remainder(text):
    assert "partial" in _tags(text)
