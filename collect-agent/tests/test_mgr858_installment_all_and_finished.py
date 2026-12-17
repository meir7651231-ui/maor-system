"""מנהל 858 (מבקר 643, NNNNNNNNNNNNNNN 🟠): ספירת תשלומים — עקביות.
לפני התיקון (חוב 1,200 ₪): «שילמתי את 3 התשלומים» ⇒ «חלק מהסכום (3 ₪)»; «3 תשלומים מתוך 3» ו«התשלום השלישי והאחרון»
⇒ חלקי; «סיימתי לשלם את כל התשלומים» ⇒ הצעת פריסה; «סיימתי לשלם» ⇒ לא ברור.
"""
import pytest

from app.conversation import INSTALLMENT_COUNT_TAG, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי את 3 התשלומים", "שילמתי את כל 3 התשלומים", "שילמתי את ה-3 התשלומים", "העברתי את 12 התשלומים",
    "I paid all 3 payments", "I paid all three installments", "I paid the 3 payments",
])
def test_definite_count_is_full_claim_not_amount(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert d.paid_agorot is None
    assert "partial" not in d.tags
    assert INSTALLMENT_COUNT_TAG in d.tags
    assert "עצרנו" in (d.reply or "")


@pytest.mark.parametrize("text", ["שילמתי 3 תשלומים מתוך 3", "שילמתי שלושה תשלומים מתוך שלושה"])
def test_reversed_all_of_all_is_full(text):
    d = _d(text)
    assert "partial" not in d.tags and d.paid_agorot is None


@pytest.mark.parametrize("text", [
    "שילמתי את התשלום השלישי והאחרון", "שילמתי את התשלום השני והאחרון", "שילמתי את התשלום השלישי, האחרון",
    "שילמתי את התשלום השלישי מתוך שלושה", "שילמתי את התשלום השלישי מתוך 3",
    "I paid the third and final payment", "I paid the second and last installment",
])
def test_ordinal_that_is_last_is_full(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" not in d.tags


@pytest.mark.parametrize("text", [
    "סיימתי לשלם את כל התשלומים", "סיימתי לשלם", "גמרתי לשלם את התשלומים", "סיימנו לשלם", "סיימתי את כל התשלומים",
    "I finished paying all the installments", "I've finished paying", "we're done paying all the installments",
])
def test_finished_paying_is_paid_claim(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert "partial" not in d.tags


# ─── מה במכוון לא השתנה ───

@pytest.mark.parametrize("text", [
    "שילמתי 2 תשלומים מתוך 3", "שילמתי את התשלום השלישי", "שילמתי את התשלום השני מתוך שלושה",
    "שילמתי את 2 התשלומים הראשונים", "שילמתי את כל 3 התשלומים חוץ מהאחרון",
])
def test_still_partial(text):
    assert "partial" in _d(text).tags


@pytest.mark.parametrize("text", ["עוד לא סיימתי לשלם", "לא סיימתי לשלם את כל התשלומים", "כשאסיים לשלם אעדכן",
                                  "I haven't finished paying"])
def test_not_finished_is_not_paid_claim(text):
    assert _d(text).intent != Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["אפשר לסיים לשלם בתשלומים?", "רוצה לשלם את כל התשלומים בבת אחת", "אפשר ב-3 תשלומים?"])
def test_plan_request_untouched(text):
    assert _d(text).intent == Intent.PLAN_REQUEST


def test_amount_with_noun_stays_amount():
    assert _d("שילמתי 1200").paid_agorot == 120000
    assert _d("שילמתי 600").paid_agorot == 60000


def test_end_to_end_finished(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "סיימתי לשלם את כל התשלומים")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "עצרנו" in body and "תשלומים של" not in body
