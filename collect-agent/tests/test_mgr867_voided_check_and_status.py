"""מנהל 867 — מבקר 652 (WWWWWWWWWWWWWWW 🟠) + מבקר 651 (VVVVVVVVVVVVVVV 🟡) + שארית 866 (א).

652: צ'ק (דחוי) שהלקוח כותב שבוטל / חזר קיבל כרטיס «📅 נמסר צ'ק דחוי» והשהיה עד אחרי מועד הצ'ק, או «טוען/ת
ששילם/ה» + «תודה שעדכנתם». עכשיו: תשלום שלא עבר (payment_failed + check_voided), כרטיס ⚠️, טיוטת קישור לאישור,
בלי השהיה.
651: הודעות-מצב שעקפו את 864 — «זה בהוראת קבע» (⇒ כרטיס 🔁 של 864), «ההוראת קבע בוטלה» (⇒ כרטיס ייעודי, בלי
השהיה), «נתתי לכם 3 צ'קים דחויים» (⇒ כרטיס 📅, בלי הצעת פריסה).
חוב 1,200 ₪, היום 8.11.2026.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ───────── 652: צ'ק שבוטל / חזר ─────────
VOIDED = [
    "נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו",
    "נתתי צ'ק דחוי ל-1.12 וביטלתי אותו בבנק",
    "נתתי צ'ק ל-1.12 אבל עשיתי עליו ביטול",
    "נתתי צ'ק דחוי אבל ביטלתי אותו",
    "נתתי צ'ק דחוי ל-1.12 והוא חזר",
    "נתתי צ'ק דחוי ל-1.12 והוא בוטל",
    "נתתי צ'ק ועשיתי עליו ביטול",
    "שילמתי בצ'ק וביטלתי אותו",
    "שילמתי בצ'ק שביטלתי",
    "נתתי לכם צ'ק דחוי ל-1.12 אבל ביטלתי את הצ'ק",
]


@pytest.mark.parametrize("text", VOIDED)
def test_voided_check_is_failed_payment_not_pause(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY, (d.intent, d.tags)
    assert d.stop is Stop.NONE and d.pause_until is None
    assert "check_voided" in d.tags and "payment_failed" in d.tags and "postdated_check" not in d.tags
    assert d.auto_send is False
    assert "תודה שעדכנתם" not in (d.reply or "")
    head = d.owner_summary.split("ההודעה:")[0]
    assert "בוטל / חזר" in head and "נמסר צ'ק דחוי" not in head and "התזכורות לא הושהו" in head
    assert "טוען/ת ששילם/ה" not in head and "📅" not in head


def test_voided_card_mentions_check_date_when_known():
    dated = _d("נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו").owner_summary
    assert "שהצ'ק הדחוי (מועד: יום שלישי 1.12) שמסר/ה בוטל / חזר" in dated
    assert "שהצ'ק שמסר/ה בוטל / חזר" in _d("נתתי צ'ק ועשיתי עליו ביטול").owner_summary
    assert "שהצ'ק הדחוי שמסר/ה בוטל / חזר" in _d("נתתי צ'ק דחוי אבל ביטלתי אותו").owner_summary


def test_voided_card_draft_is_payment_link_for_approval():
    d = _d("נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו")
    assert d.reply and "אפשר לשלם" in d.reply and "טיוטת קישור תשלום מחכה לאישור" in d.owner_summary


@pytest.mark.parametrize("text", [
    "נתתי צ'ק דחוי ל-1.12",
    "נתתי צ'ק דחוי ל-1.12, לא ביטלתי אותו",
    "נתתי צ'ק דחוי ל-1.12 ולא אבטל אותו",
    "שלחתי צ'ק דחוי לתאריך 15.12",
])
def test_not_voided_stays_postdated(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "postdated_check" in d.tags and "check_voided" not in d.tags
    assert str(d.pause_until) >= "2026-12-02"


@pytest.mark.parametrize("text", [
    "נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו והעברתי בביט",
    "נתתי צ'ק ועשיתי עליו ביטול אז שילמתי בהעברה",
])
def test_voided_then_paid_again_is_plain_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.tags == () and d.stop is Stop.PAUSE
    assert "טוען/ת ששילם/ה" in d.owner_summary


@pytest.mark.parametrize("text", ["נתתי לכם צ'ק", "שילמתי בצ'ק", "שילמתי בצ'ק ב-1.11", "שילמתי"])
def test_plain_paid_claims_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "check_voided" not in d.tags and "payment_failed" not in d.tags


def test_cancel_alone_unchanged():
    d = _d("ביטלתי את הצ'ק")
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.NONE and d.tags == ()


def test_voided_with_opt_out_still_opts_out():
    d = _d("נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו, תפסיקו לשלוח")
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT


def test_existing_bounced_check_path_unchanged():
    d = _d("נתתי צ'ק והוא חזר")
    assert d.intent is Intent.HOW_TO_PAY and d.tags == ("payment_failed",)


def test_end_to_end_voided_check_no_pause(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי צ'ק דחוי ל-1.12 אבל ביטלתי אותו")
    row = svc.db.one("SELECT owner_summary, body, status FROM drafts LIMIT 1")
    assert "בוטל / חזר" in row["owner_summary"] and "אפשר לשלם" in row["body"]
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] is None
    assert svc.db.one("SELECT COUNT(*) c FROM messages WHERE direction='out' AND body LIKE '%אפשר לשלם%'")["c"] == 0


# ───────── 651: הודעות-מצב על הוראת קבע / צ'קים שכבר נמסרו ─────────
@pytest.mark.parametrize("text", ["זה בהוראת קבע", "החשבון כבר בהוראת קבע אצלכם", "התשלום בהוראת קבע",
                                  "הכל מסודר בהוראת קבע"])
def test_state_statement_is_standing_order_claim(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and "standing_order_claim" in d.tags
    assert d.reply is None and d.plan == () and d.stop is Stop.PAUSE


@pytest.mark.parametrize("text", ["ההוראת קבע בוטלה", "הוראת קבע בוטלה.", "הוראת קבע שלי בוטלה"])
def test_cancelled_standing_order_is_not_plan_request(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.tags == ("standing_order_cancelled",)
    assert d.reply is None and d.plan == () and d.stop is Stop.NONE and d.pause_until is None
    assert "הוראת הקבע בוטלה" in d.owner_summary and "לא הוצעה פריסה" in d.owner_summary
    assert "התזכורות לא הושהו" in d.owner_summary


@pytest.mark.parametrize("text", [
    "אפשר בהוראת קבע?", "תעשו לי הוראת קבע", "אני רוצה לעבור להוראת קבע", "הוראת קבע", "זה בהוראת קבע?",
    "הוראת הקבע בוטלה, אשלם ב-3 תשלומים", "אפשר שזה יהיה בהוראת קבע", "אפשר לשלם ב-3 צ'קים?", "3 צ'קים",
    "אתן לכם 3 צ'קים דחויים", "אפשר 3 צ'קים דחויים?", "נתתי 3 צ'קים, אפשר לפרוס את היתרה?",
])
def test_real_requests_stay_plan_request(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and d.plan, (d.intent, d.tags)


@pytest.mark.parametrize("text,frag", [
    ("נתתי לכם 3 צ'קים דחויים", "נמסרו 3 צ'קים דחויים"),
    ("מסרתי 3 צ'קים", "נמסרו 3 צ'קים —"),
    ("כבר נתתי לכם 2 צ'קים דחויים", "נמסרו 2 צ'קים דחויים"),
])
def test_checks_already_given_is_not_plan_request(text, frag):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and d.tags == ("postdated_check",)
    assert d.reply is None and d.plan == () and d.stop is Stop.PAUSE and d.paid_agorot is None
    assert frag in d.owner_summary and "לא הוצעה פריסה" in d.owner_summary


def test_end_to_end_checks_given_no_offer_and_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נתתי לכם 3 צ'קים דחויים")
    row = svc.db.one("SELECT owner_summary, body FROM drafts LIMIT 1")
    assert "הצעה לפריסת" not in (row["body"] or "") and "נמסרו 3 צ'קים דחויים" in row["owner_summary"]
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] == "paid_claim"


def test_end_to_end_cancelled_standing_order_no_offer(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "ההוראת קבע בוטלה")
    row = svc.db.one("SELECT owner_summary, body FROM drafts LIMIT 1")
    assert "הצעה לפריסת" not in (row["body"] or "") and "הוראת הקבע בוטלה" in row["owner_summary"]
