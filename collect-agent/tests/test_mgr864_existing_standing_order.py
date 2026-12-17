"""מנהל 864 (מבקר 648 SSSSSSSSSSSSSSS): הודעה על הוראת קבע קיימת אינה בקשת פריסה.
לפני: «יש לכם הוראת קבע שלי» / «זה יורד בהוראת קבע» / «הוראת קבע אמורה לרדת» ⇒ PLAN_REQUEST, טיוטת «בשמחה. הצעה
לפריסת 1,200 ₪… 3 תשלומים» ולבעל העסק «בקשת פריסה».
עכשיו: תג standing_order_claim, כרטיס 🔁 «לבדוק את הוראת הקבע», בלי הצעה ובלי מענה אוטומטי; ההשהיה (עד שבעל העסק
בודק) נשארת, עם סיבה ייעודית. בקשה אמיתית להוראת קבע / לפריסה — כמו קודם.
"""
import pytest

from app.conversation import STANDING_ORDER_TAG, Intent, State, Stop, respond
from evals.harness import build_ctx


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


EXISTING = [
    "הוראת קבע אמורה לרדת", "יש לכם הוראת קבע שלי", "זה יורד בהוראת קבע", "זה ירד בהוראת קבע ב-10 לחודש",
    "זה כבר ירד בהוראת קבע", "אני משלם בהוראת קבע כל חודש", "יש הוראת קבע פעילה", "יש לכם הוראת קבע שלי?",
    "יש לי הוראת קבע אצלכם, למה אתם שולחים לי תזכורות?", "הוראת קבע שלי אמורה לרדת ב-10",
    "אנחנו משלמים בהוראת קבע", "התשלום נגבה כל חודש בהוראת קבע", "יש כבר הוראת קבע",
]


@pytest.mark.parametrize("text", EXISTING)
def test_existing_standing_order_is_a_card_not_a_plan_offer(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and not d.secondary
    assert STANDING_ORDER_TAG in d.tags
    assert d.reply is None and d.auto_send is False and d.plan == ()
    assert d.stop is Stop.PAUSE and d.pause_until is None and d.next_state is State.AWAITING_OWNER
    assert d.promise_date is None and d.requested_date is None
    assert "הוראת קבע" in d.owner_summary and "לא בקשת פריסה" in d.owner_summary
    assert "ביקש/ה פריסה" not in d.owner_summary
    assert any("הוראת קבע" in a for a in d.owner_actions)


def test_card_quotes_the_original_message():
    assert '"יש לכם הוראת קבע שלי"' in _d("יש לכם הוראת קבע שלי").owner_summary


# בקשה / כוונה עתידית / המילה לבדה / שלילה / שאלה בלי גוף ראשון ⇒ בקשת פריסה כמו קודם
STILL_PLAN = [
    "אפשר בהוראת קבע?", "אני רוצה הוראת קבע", "תעשו לי הוראת קבע", "הוראת קבע", "אשלם בהוראת קבע",
    "אפשר לפרוס לתשלומים?", "יש לכם הוראת קבע?", "יש הוראת קבע, אפשר לפרוס את החוב?",
    "יש הוראת קבע ואת היתרה אשלם בתשלומים", "אין לי הוראת קבע", "זה לא ירד בהוראת קבע",
    "אשמח לשלם בהוראת קבע", "יש אפשרות להוראת קבע?", "אם יש הוראת קבע אז בסדר",
]


@pytest.mark.parametrize("text", STILL_PLAN)
def test_requests_are_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST
    assert STANDING_ORDER_TAG not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("שילמתי בהוראת קבע", Intent.PAID_CLAIM),            # טענת תשלום גוברת, כמו קודם
    ("יש לי הוראת קבע, הסר", Intent.OPT_OUT),            # הסרה מפורשת גוברת
    ("החיוב יורד אוטומטית כל חודש", Intent.UNKNOWN),     # בלי המילה — בלי התג ובלי השהיה
    ("ביטלתי את הוראת הקבע", Intent.UNKNOWN),
])
def test_other_intents_keep_their_handling(text, intent):
    d = _d(text)
    assert d.intent is intent
    assert STANDING_ORDER_TAG not in d.tags


def test_opted_out_customer_is_untouched():
    d = _d("יש לכם הוראת קבע שלי", state="opted_out")
    assert STANDING_ORDER_TAG not in d.tags


def test_end_to_end_pause_reason_no_plan_no_offer(svc):
    svc.sync()
    res = svc.inbound("sms", "050-1234567", "יש לכם הוראת קבע שלי")
    assert res["stop"] == "pause"
    cust = svc.db.one("SELECT paused_reason FROM customers LIMIT 1")
    assert cust["paused_reason"] == "standing_order_claim"
    assert svc.db.one("SELECT 1 AS x FROM plans LIMIT 1") is None
    assert svc.db.one("SELECT 1 AS x FROM suppressions LIMIT 1") is None
    for row in svc.db.q("SELECT body FROM drafts"):
        assert "הצעה לפריסת" not in (row["body"] or "")


def test_end_to_end_real_request_still_offers_plan(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אפשר בהוראת קבע?")
    assert "הצעה לפריסת" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_pause_reason_has_a_label_in_both_screens():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert "standing_order_claim:" in (root / "app" / "ui.html").read_text(encoding="utf-8")
    assert "standing_order_claim:" in (root / "web" / "src" / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
