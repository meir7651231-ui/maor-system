"""גבי עיצוב 26.12 · ⚖️ משפט 25.12 §17 (786f0c73) + שאריות 1014 (ב) / 1015 (ב).

§17: «היא מסרבת לשלם כי אין לה כסף» (צד שלישי) ⇒ ההחלטה נשארת DISPUTE + השהיה
(נעול ב-test_legal_third_party_no_money_1010),
אבל הכרטיס תיעד «🔴 דנה כהן חולק/ת על החוב» — לא מדויק. עכשיו: «🔴 צד שלישי כתב/ה שדנה כהן לא יכול/ה לשלם כרגע (אין
כסף)». רק כינוי גוף שלישי + פסוקית סיבה של «אין כסף»; כל השאר — הנוסח הקיים.
1014 (ב) / 1015 (ב): התגים promise_foreign_currency / promise_over_balance מגיעים לכרטיס (_CARD_TAGS ⇒ צ׳יפ).
"""
import pytest
from fastapi.testclient import TestClient

from app.conversation import Intent, respond, third_party_no_money_head_17
from app.inbox import _CARD_TAGS
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})
NEW = "🔴 צד שלישי כתב/ה שדנה כהן לא יכול/ה לשלם כרגע (אין כסף):"


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


@pytest.mark.parametrize("text", ["היא מסרבת לשלם כי אין לה כסף", "she refuses to pay because she has no money",
                                  "היא עדיין מסרבת לשלם כי אין לה כסף", "הוא מסרב לשלם כי אין לו כסף",
                                  "she refuses to pay since she doesn't have the money"])
def test_third_party_no_money_head(text):
    d = respond(text, CTX)
    assert d.intent is Intent.DISPUTE and "third_person_refusal" in d.tags, d
    assert d.owner_summary.startswith(NEW) and "חולק/ת" not in d.owner_summary, d.owner_summary
    assert "התזכורות הושהו" in d.owner_summary and text[:20] in d.owner_summary


@pytest.mark.parametrize("text", ["היא מסרבת לשלם", "היא מסרבת לשלם כי העבודה גרועה", "בעלי מסרב לשלם כי אין כסף",
                                  "she refuses to pay because the work was bad"])
def test_other_refusals_keep_wording(text):
    d = respond(text, CTX)
    assert d.intent is Intent.DISPUTE and d.owner_summary.startswith("🔴 דנה כהן חולק/ת על החוב:"), d.owner_summary


def test_first_person_unchanged():
    d = respond("אני מסרבת לשלם כי אין לי כסף", CTX)
    assert d.intent is Intent.CANT_PAY and "צד שלישי" not in d.owner_summary


def test_foreign_name_gets_hyphen():
    assert third_party_no_money_head_17('🔴 Dana Cohen חולק/ת על החוב: "x".') == \
        '🔴 צד שלישי כתב/ה ש-Dana Cohen לא יכול/ה לשלם כרגע (אין כסף): "x".'
    assert third_party_no_money_head_17("משהו אחר") == "משהו אחר"


def test_card_shows_new_head(client):
    _inbound(client, "היא מסרבת לשלם כי אין לה כסף")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert "צד שלישי כתב/ה ש" in c["owner_summary"] and "חולק/ת על החוב" not in c["owner_summary"], c


@pytest.mark.parametrize(("text", "tag"), [("אשלם 2000 מחר", "promise_over_balance"),
                                          ("אשלם 300 דולר מחר", "promise_foreign_currency")])
def test_promise_amount_chips_reach_card(client, text, tag):
    assert tag in _CARD_TAGS
    _inbound(client, text)
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert tag in c["tags"], c
