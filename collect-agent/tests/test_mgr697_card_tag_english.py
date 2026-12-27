"""מנהל 697 (STATUS «הבא» 4 של 696 — backend למעצב): `en_free_text` ב-`_CARD_TAGS`.

באג: לקוח שכותב באנגלית ⇒ `_english_gate` מסמן `en_free_text` ועוצר שליחה אוטומטית (הכרעת Grok §3ב), אבל
ה-allowlist של הכרטיס לא כלל את התג ⇒ `/conversation/drafts` החזיר כרטיס בלי סימן — בעל העסק רואה טיוטה עברית
רגילה ומאשר אותה ללקוח שכתב אנגלית. ההנחיה הופיעה רק כשורה ב«מה לעשות»."""
from __future__ import annotations

from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlist_exact():
    assert set(_CARD_TAGS) == {"paid_foreign_currency", "owner_hold_money", "hard_pause_money",
                               "detail_correction", "doc_contact", "stop_after_pay_q", "en_free_text",
                               "language_barrier", "payment_failed", "overpaid_claim",
                               "customer_side_issue", "remainder_mismatch", "installments_left_claim",
                               "balance_ambiguous", "offline_method_question", "paid_part_repaid",
                               "partial_promise", "paid_wrong_account", "standing_order_claim", "opt_out_on_behalf",
        "link_declined", "lawyer_mentioned", "promise_after_date",
        "conditional_promise", "stated_remainder",
        "promise_over_balance", "promise_foreign_currency",
        "payment_doubt", "promise_double_payment",
        "paid_hedged", "partial_promise_unquantified",
        "postdated_check", "check_voided", "standing_order_cancelled"}


def test_english_message_card_carries_tag(svc, fake_gi):
    r, d = _draft(svc, fake_gi, "How can I pay this invoice?")
    assert "en_free_text" in r["tags"]
    assert "en_free_text" in d["tags"]
    assert any("אנגלית" in a for a in d["owner_actions"])


def test_hebrew_message_has_no_english_tag(svc, fake_gi):
    """בקרה: אותה שאלה בעברית — בלי התג."""
    _, d = _draft(svc, fake_gi, "איך אפשר לשלם את החשבונית?")
    assert "en_free_text" not in d["tags"]


def test_mixed_message_is_hebrew(svc, fake_gi):
    """בקרה: הודעה מעורבת (אות עברית אחת) ⇒ עברית, בלי התג."""
    _, d = _draft(svc, fake_gi, "איך משלמים? invoice 1")
    assert "en_free_text" not in d["tags"]


def test_api_returns_english_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "How can I pay this invoice?")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert "en_free_text" in row["tags"]
