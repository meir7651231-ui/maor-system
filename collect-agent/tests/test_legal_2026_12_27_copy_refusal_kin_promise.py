"""⚖️ גבי משפט 27.12.2026 §25–§26 (team/legal-rulings-2026-12-27.md).

§25: סירוב בגוף שלישי + בקשת חשבונית / קבלה ⇒ השהיה + כרטיס, בלי שליחת מסמך / מספר חשבונית / סכום, והכרטיס לא
רושם דבר שלא נאמר. §26: מועד מפי אחר — קרוב בגוף ראשון ⇒ הבטחה; גוף שלישי ⇒ השהיה, והכרטיס בלי «התחייב/ה».
"""

import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DEBT_DETAILS = re.compile(r"₪|\d{3,}|תשלומים|installments?|https?://|/p/", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _paused_no_details(d):
    assert d.stop == Stop.PAUSE and not d.auto_send, (d.intent, d.stop)
    assert not d.reply or not DEBT_DETAILS.search(d.reply.split(":", 1)[-1]), d.reply


@pytest.mark.parametrize(
    "text",
    [
        "הם לא ישלמו עד שתשלחו קבלה",
        "they won't pay until you send a detailed invoice",
        "הוא מסרב לשלם, תשלחו חשבונית חדשה",
        "הוא מסרב לשלם תשלחו חשבונית חדשה",
        "she won't pay please resend the invoice",
    ],
)
def test_s25_third_person_refusal_with_copy_request(text):
    _paused_no_details(_d(text))


def test_s25_first_person_copy_request_still_ok():
    assert _d("תשלחו לי שוב את החשבונית").intent == Intent.COPY_REQUEST


@pytest.mark.xfail(strict=True, reason="משפט 27.12 §25.1–2 → מנוע: «אם לא תשלחו» לא מבטל חזקת צד שלישי")
def test_s25_conditional_refusal_pauses_no_invoice_promise():
    _paused_no_details(_d("היא לא תשלם אם לא תשלחו חשבונית"))


@pytest.mark.xfail(strict=True, reason="משפט 27.12 §25.3 → מנוע: הכרטיס לא «ייתכן שכבר שילם/ה» על סירוב")
def test_s25_card_does_not_say_maybe_paid_on_refusal():
    assert "ייתכן שכבר שילם" not in (_d("הם לא ישלמו עד שתשלחו קבלה").owner_summary or "")


@pytest.mark.parametrize("text", ["אשתי תשלם ביום שישי", "בעלי ישלם מחר"])
def test_s26_kin_first_person_promise_ok(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and not d.auto_send


@pytest.mark.xfail(strict=True, reason="משפט 27.12 §26 → מנוע: מועד בגוף שלישי ⇒ השהיה + כרטיס צד שלישי")
@pytest.mark.parametrize("text", ["היא תשלם ביום שישי", "הוא ישלם מחר"])
def test_s26_third_person_date_pauses(text):
    _paused_no_details(_d(text))


@pytest.mark.xfail(strict=True, reason="משפט 27.12 §26 → מנוע: הכרטיס לא «התחייב/ה» על מועד מפי צד שלישי")
def test_s26_third_person_date_card_not_commitment():
    assert "התחייב" not in (_d("she'll pay Friday").owner_summary or "")
