"""מנהל 659 · מבקר 428 LLLLLLL 🟠 + MMMMMMM 🟡.

LLLLLLL: הודעה שכולה תווית של הוכחת תשלום («אסמכתא העברה בנקאית», «אישור העברה», «קבלה על התשלום») — בעיקר נושא מייל
עם קובץ מצורף וגוף ריק ⇒ היה «לא ברור»/בקשת עותק חשבונית, התזכורות המשיכו. עכשיו paid_claim + השהיה, והתשובה לא מבקשת
ממנה שוב אסמכתא. בקרות: בקשת קבלה («שלחו לי קבלה», «אפשר קבלה על התשלום?»), שלילה («אין לי אסמכתא»), שאלה.

MMMMMMM: מייל מלקוחה מוכרת בלי טקסט ובלי נושא ⇒ היה נבלע בשקט. עכשיו כרטיס בעלים אחד (`email_no_text`), בלי השהיה.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.conversation import Intent, detect, respond
from tests.test_critic_round125_email_subject import _post, api  # noqa: F401 — fixture
from tests.test_engine_round10 import build_ctx
from tests.test_flow import first_cycle

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("text", ["אסמכתא העברה בנקאית", "קבלה על התשלום", "אישור העברה", "צילום העברה",
                                  "אסמכתא", "אישור תשלום - חשבונית 1043", "אסמכתא לחשבונית 1043",
                                  "קבלה על התשלום מצורפת", "אישור העברה בנקאית."])
def test_proof_label_is_paid_claim(text):
    assert detect(text)[0] == Intent.PAID_CLAIM, text
    assert "תודה על האסמכתא" in respond(text, build_ctx({})).reply


@pytest.mark.parametrize("text,intent", [("שלחו לי קבלה", Intent.COPY_REQUEST),
                                         ("אפשר קבלה על התשלום", Intent.COPY_REQUEST),
                                         ("קבלה על התשלום?", Intent.COPY_REQUEST), ("אין לי אסמכתא", Intent.UNKNOWN),
                                         ("איפה האסמכתא?", Intent.UNKNOWN), ("אישור העברה?", Intent.UNKNOWN),
                                         ("אני צריכה אישור העברה", Intent.UNKNOWN)])
def test_controls_not_paid_claim(text, intent):
    assert detect(text)[0] == intent, text


def test_plain_paid_claim_still_asks_for_proof():
    assert "אם יש אסמכתא" in respond("שילמתי", build_ctx({})).reply


def _cust(svc):
    return svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")


def _cards(svc):
    return svc.db.q("SELECT customer_id, body FROM messages WHERE intent='email_no_text' AND needs_owner=1")


def test_no_text_email_card_once_no_pause(api, svc):  # noqa: F811
    first_cycle(api)
    before = dict(_cust(svc))
    assert _post(api, "").get("ignored")
    assert _post(api, "", mid="<s2@mail>").get("ignored")       # עוד מייל כזה לפני «טופל» ⇒ לא כרטיס נוסף
    cards = _cards(svc)
    assert len(cards) == 1 and cards[0]["customer_id"] == 1
    assert "בדקו בתיבת הדואר" in cards[0]["body"] and "@" not in cards[0]["body"]   # בלי PII בגוף
    assert dict(_cust(svc)) == before                                              # בלי השהיה/הסרה


def test_no_text_email_unknown_sender_still_ignored(api, svc):  # noqa: F811
    first_cycle(api)
    r = api.post("/webhooks/email?k=ewk-test", json={"sender": "x@nowhere.example", "message_id": "<z@m>",
                                                     "text": "", "subject": ""}).json()
    assert r.get("ignored") and not _cards(svc)


def test_duplicate_webhook_no_second_card(api, svc):  # noqa: F811
    first_cycle(api)
    _post(api, "")
    assert _post(api, "").get("duplicate")
    assert len(_cards(svc)) == 1


def test_web_label():
    assert "email_no_text:" in (ROOT / "web/src/lib/notices.ts").read_text(encoding="utf-8")
