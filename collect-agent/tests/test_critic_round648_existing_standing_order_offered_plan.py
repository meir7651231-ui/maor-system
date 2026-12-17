"""מבקר 648 (SSSSSSSSSSSSSSS 🟠): לקוח שמודיע שיש כבר הוראת קבע מקבל הצעת פריסה.
חוב 1,200 ₪. «הוראת קבע אמורה לרדת», «יש לכם הוראת קבע שלי», «זה יורד בהוראת קבע», «זה ירד בהוראת קבע ב-10
לחודש» ⇒ PLAN_REQUEST (המילה «הוראת קבע» ברשימת בקשות הפריסה), והלקוח מקבל «בשמחה. הצעה לפריסת 1,200 ₪ בלי תוספת:
3 תשלומים…» — הצעה שלא ביקש, על חוב שלדבריו כבר נגבה אוטומטית; ובעל העסק רואה «בקשת פריסה» במקום «לבדוק את
הוראת הקבע». (באותו נושא בלי המילה: «החיוב יורד אוטומטית כל חודש» ⇒ UNKNOWN — לא מציע פריסה.)
בקרות: «אפשר בהוראת קבע?» ⇒ PLAN_REQUEST (test_engine_round3, בקשה אמיתית); «אפשר לפרוס לתשלומים?» ⇒ PLAN_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSS: הוראת קבע קיימת ⇒ PLAN_REQUEST + הצעת פריסה")
@pytest.mark.parametrize("text", ["הוראת קבע אמורה לרדת", "יש לכם הוראת קבע שלי", "זה יורד בהוראת קבע",
                                  "זה ירד בהוראת קבע ב-10 לחודש"])
def test_existing_standing_order_not_plan_request(text):
    assert _d(text).intent != Intent.PLAN_REQUEST


@pytest.mark.parametrize("text", ["אפשר בהוראת קבע?", "אפשר לפרוס לתשלומים?"])
def test_control_real_plan_request(text):
    assert _d(text).intent == Intent.PLAN_REQUEST


def test_control_auto_charge_no_plan():
    assert _d("החיוב יורד אוטומטית כל חודש").intent != Intent.PLAN_REQUEST


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSS: מקצה לקצה — «הצעה לפריסת» ללקוח עם הוראת קבע")
def test_end_to_end_standing_order(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "יש לכם הוראת קבע שלי")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "הצעה לפריסת" not in (row["body"] or "")


def test_control_end_to_end_plan_request(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אפשר לפרוס לתשלומים?")
    assert "הצעה לפריסת" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
