"""מבקר 651 (VVVVVVVVVVVVVVV 🟡, תקיפת מנהל 864 / standing_order_claim): הודעות-מצב עוקפות את התיקון ומקבלות הצעת פריסה.
חוב 1,200 ₪. «זה בהוראת קבע» (קביעה — «זה משולם בהוראת קבע»), «ההוראת קבע בוטלה» (עדכון — לא בקשה), «נתתי לכם
3 צ'קים דחויים» (כבר מסר צ'קים) ⇒ PLAN_REQUEST, והלקוח מקבל «בשמחה. הצעה לפריסת 1,200 ₪ בלי תוספת: 3 תשלומים…»
ובעל העסק «בקשת פריסה». 864 תפס רק «יש לי הוראת קבע אצלכם» / «כבר ירד בהוראת קבע» / «…תבדקו» (תג standing_order_claim).
בקרות: «אפשר בהוראת קבע?» / «תעשו לי הוראת קבע» / «אני רוצה לעבור להוראת קבע» ⇒ PLAN_REQUEST (בקשה אמיתית);
«כבר ירד בהוראת קבע» ⇒ תג standing_order_claim (864).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVV: הודעת-מצב על הוראת קבע/צ'קים ⇒ PLAN_REQUEST + הצעת פריסה")
@pytest.mark.parametrize("text", ["זה בהוראת קבע", "ההוראת קבע בוטלה", "נתתי לכם 3 צ'קים דחויים"])
def test_status_message_not_plan_request(text):
    assert _d(text).intent != Intent.PLAN_REQUEST


@pytest.mark.parametrize("text", ["אפשר בהוראת קבע?", "תעשו לי הוראת קבע", "אני רוצה לעבור להוראת קבע"])
def test_control_real_request(text):
    assert _d(text).intent == Intent.PLAN_REQUEST


def test_control_864_claim():
    assert "standing_order_claim" in _d("כבר ירד בהוראת קבע").tags


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVV: מקצה לקצה — «הצעה לפריסת» ללקוח שכבר מסר צ'קים")
def test_end_to_end_checks_given(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי לכם 3 צ'קים דחויים")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "הצעה לפריסת" not in (row["body"] or "")


def test_control_end_to_end_request(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אפשר בהוראת קבע?")
    assert "הצעה לפריסת" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
