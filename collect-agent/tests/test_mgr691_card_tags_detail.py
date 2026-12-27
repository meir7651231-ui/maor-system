"""מנהל 691 (STATUS «הבא» 2 של 690 — backend): `detail_correction` / `doc_contact` / `stop_after_pay_q` ב-`_CARD_TAGS`.

באג: המנוע תייג «הכתובת שלי אצלכם לא נכונה» ב-`detail_correction` (688), אבל ה-allowlist של הכרטיס לא כלל את התג ⇒
`/conversation/drafts` החזיר `tags: []` — כרטיס ✏️ זוהה רק לפי הטקסט שבסיכום, והמעצב לא יכול היה לבנות לו תג.
אותו דבר ל-`doc_contact` (673/680) ול-`stop_after_pay_q` (679). תגים פנימיים אחרים עדיין לא נחשפים."""
from __future__ import annotations

from app.inbox import _CARD_TAGS
from tests.conftest import gi_doc


def _draft(svc, fake_gi, text):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def test_allowlist_has_the_three_tags_and_keeps_old():
    assert {"detail_correction", "doc_contact", "stop_after_pay_q",
            "paid_foreign_currency", "owner_hold_money", "hard_pause_money"} == set(_CARD_TAGS) - {
        "en_free_text", "language_barrier", "payment_failed", "overpaid_claim", "customer_side_issue",
        "remainder_mismatch", "installments_left_claim", "balance_ambiguous",
        "offline_method_question", "paid_part_repaid",
        "partial_promise", "paid_wrong_account", "standing_order_claim", "opt_out_on_behalf",
        "link_declined", "lawyer_mentioned", "promise_after_date",
        "conditional_promise", "stated_remainder",
        "promise_over_balance", "promise_foreign_currency",
        "payment_doubt", "promise_double_payment",
        "paid_hedged", "partial_promise_unquantified",
        "postdated_check", "check_voided", "standing_order_cancelled"}


def test_detail_correction_reaches_card(svc, fake_gi):
    r, d = _draft(svc, fake_gi, "הכתובת שלי אצלכם לא נכונה")
    assert "detail_correction" in r["tags"]
    assert d["tags"] == ["detail_correction"] and "✏️" in d["owner_summary"]


def test_detail_plus_dispute_is_not_a_correction_card(svc, fake_gi):
    """בקרה: «…אני לא חייבת כלום» ⇒ מחלוקת — בלי התג (הכרטיס אינו «זו לא מחלוקת»)."""
    r, d = _draft(svc, fake_gi, "הכתובת שלי לא נכונה, אני לא חייבת כלום")
    assert d["intent"] == "dispute" and "detail_correction" not in d["tags"]


def test_stop_after_pay_q_reaches_card(svc, fake_gi):
    r, d = _draft(svc, fake_gi, "אם אשלם מחר, תפסיקו לשלוח לי הודעות?")
    assert "stop_after_pay_q" in r["tags"]
    assert "stop_after_pay_q" in d["tags"]


def test_plain_unknown_has_no_card_tags(svc, fake_gi):
    _, d = _draft(svc, fake_gi, "בלה בלה קשקוש")
    assert d["tags"] == []


def test_api_returns_detail_tag(svc, fake_gi):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import AUTH, OWNER_TOKEN
    r, _ = _draft(svc, fake_gi, "הכתובת שלי אצלכם לא נכונה")
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(x for x in c.get("/conversation/drafts").json() if x["id"] == r["draft_id"])
    assert row["tags"] == ["detail_correction"]
