"""מנהל 975 · מבקר 794 (IIIIIIIIIIIIIIIIIIIII 🟠): הגעת תשלום בזמן עבר ⇒ טענת תשלום.

היה: «הצ'ק כבר אצלכם», «ההעברה כבר נכנסה», «the check already arrived», «you already got the check» ⇒ «הודעה שלא
זיהיתי», התזכורות ממשיכות ללקוח/ה שאומר/ת שהתשלום כבר הגיע. עכשיו: PAID_CLAIM + השהיה, כמו «הכסף כבר אצלכם».
ננעל שלא השתנה: שלילה, שאלה, תנאי, ומועד עתידי אחרי הפועל.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

PAID = [
    "הצ'ק כבר אצלכם", "הצ'ק כבר הגיע אליכם", "הצ'ק הגיע אליכם אתמול", "ההעברה כבר נכנסה", "ההעברה נכנסה אתמול",
    "ההעברה כבר אצלכם", "הכסף הגיע אליכם", "הכסף כבר נכנס", "הצ'ק ששלחתי כבר אצלכם", "השיק כבר אצלכם",
    "ההמחאה כבר הגיעה", "התשלום התקבל אצלכם",
    "the check already arrived", "the cheque already arrived", "the money already arrived",
    "the money already went through", "the check has cleared", "you already got the check",
    "you already got the money", "you've received my payment", "you already have the check",
    # QA סט #42 (F): ארבעת המקרים נסגרים באותו כלל
    "ההמחאה כבר אצלכם", "you've already received my payment", "the cheque reached you yesterday",
    "התשלום כבר אצלכם בחשבון",
]

UNCHANGED_NOT_PAID = [
    "הצ'ק לא הגיע אליכם", "הצ'ק עוד לא הגיע", "הצ'ק כבר הגיע אליכם?", "אם הצ'ק הגיע אליכם תעדכנו",
    "הכסף נכנס מחר", "הצ'ק לא יגיע מחר", "הצ'ק חזר", "החשבונית הגיעה אליי אתמול",
    "the check hasn't arrived", "the check never arrived", "did you get the check?",
    "if you got the check let me know", "you got the money?", "you won't get the check Friday", "the check bounced",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", PAID)
def test_payment_arrived_is_paid_claim_and_pauses(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM
    assert d.stop is Stop.PAUSE


@pytest.mark.parametrize("text", UNCHANGED_NOT_PAID)
def test_negated_question_conditional_future_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


def test_future_arrival_stays_promise():
    assert _d("הצ'ק אצלכם מחר").intent is Intent.PROMISE
    assert _d("הצ'ק יגיע אליכם מחר").intent is Intent.PROMISE


def test_pay_after_check_clears_stays_promise():
    assert _d("I'll pay when the check has cleared").intent is Intent.PROMISE


@pytest.mark.xfail(strict=True, reason="שארית 975 (א): «הצ'ק הגיע אליכם?» — שאלה, עדיין לא זוהה")
def test_residual_question_about_arrival_goes_to_owner():
    assert _d("הצ'ק הגיע אליכם?").intent is not Intent.UNKNOWN
