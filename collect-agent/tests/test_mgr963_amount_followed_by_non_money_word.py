"""מנהל 963 · מבקר 783 (XXXXXXXXXXXXXXXXXXXX, שארית 781): «N תשלומים של X» מוכפל רק כש-X סכום.

הבאג: «שילמתי 2 תשלומים של 10 ק"ג» ⇒ כרטיס «שילם/ה חלק (20 ₪)»; «…20 ליטר» ⇒ 40 ₪; «…15 מטר» ⇒ 30 ₪. הכלל של 961
היה רשימת-חסימה (רבים + כמה יחידות ביחיד). עכשיו רשימת-היתר: אחרי המספר — כלום, פיסוק, מטבע, מילת זמן / יחס / חיבור.
כל מילה אחרת היא יחידה ⇒ טענת תשלום בלי סכום. חוב 1,200 ₪.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


NOT_MONEY = ['שילמתי 2 תשלומים של 10 ק"ג', "שילמתי 2 תשלומים של 20 ליטר", "שילמתי 2 תשלומים של 15 מטר",
             "שילמתי 2 תשלומים של 100 גרם", "שילמתי 2 תשלומים של 30 איש", 'שילמתי 2 תשלומים של 20 מ"ר',
             "שילמתי 2 תשלומים של 50 קילו", "שילמתי 3 תשלומים של 12 עמוד", "העברתי 3 העברות של 40 טון",
             "שילמתי שני תשלומים של 25 כיסא", "שילמתי 2 תשלומים של 20 בקבוק", "שילמתי 2 תשלומים של 10 מנות",
             "I paid 2 payments of 10 kg", "I made two payments of 20 gb", "I paid 2 payments of 15 sqm",
             "I paid 3 payments of 100 gram", "I paid 2 payments of 20 litre"]

MONEY = [("שילמתי 2 תשלומים של 400", 80000), ('שילמתי 2 תשלומים של 400 ש"ח', 80000),
         ("שילמתי 2 תשלומים של 400 שקל", 80000), ("שילמתי 2 תשלומים של 400 ₪ כל אחד", 80000),
         ("שילמתי 2 תשלומים של 400 בביט", 80000), ("שילמתי 2 תשלומים של 400 במזומן", 80000),
         ("שילמתי 2 תשלומים של 400 לשליח", 80000), ("שילמתי שני תשלומים של 400 היום", 80000),
         ("שילמתי 2 תשלומים של 400, תבדקו", 80000), ("שילמתי 2 תשלומים של 400 תודה", 80000),
         ("שילמתי 2 תשלומים של 400 מהחשבון שלי", 80000), ("שילמתי 2 תשלומים של 50", 10000),
         ("I paid 2 payments of 400 nis each", 80000), ("I paid 2 payments of 400 by bit", 80000),
         ("I paid 2 payments of 400 already", 80000), ("I paid 2 payments of 400.", 80000)]


@pytest.mark.parametrize("text", NOT_MONEY)
def test_unit_word_after_number_is_not_multiplied(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.paid_agorot is None, (text, d.paid_agorot, d.owner_summary)
    assert "overpaid_claim" not in d.tags, (text, d.tags)


@pytest.mark.parametrize(("text", "agorot"), MONEY)
def test_real_amount_still_multiplied(text, agorot):
    assert _d(text).paid_agorot == agorot, text
