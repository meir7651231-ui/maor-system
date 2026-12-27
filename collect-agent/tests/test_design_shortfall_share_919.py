"""גבי עיצוב 27.12 · שארית 919 (א): «שילמתי, חסר עוד 50%» ⇒ חלקי, אבל הכרטיס אמר רק «חלק» — האחוז / השבר לא הוצג ולא
הומר להערכה. עכשיו: תג `stated_remainder` + `stated_remainder_text` «50% (כ-600 ₪)»
⇒ הצ׳יפ «🧾 לדבריו/ה נשארו 50% (כ-600 ₪)»
והגנת «שולם» (confirm_full / 409). ההערכה לכרטיס בלבד: לא נרשמת ולא נשלחת ללקוח.
"""
import pytest
from fastapi.testclient import TestClient

from app.conversation import Intent, respond, shortfall_share_919
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound

CTX = build_ctx({"total": 120000, "name": "דנה כהן"})


@pytest.mark.parametrize(("text", "want"), [
    ("שילמתי, חסר עוד 50%", "50% (כ-600 ₪)"),
    ("שילמתי, חסרים עוד 30 אחוז", "30% (כ-360 ₪)"),
    ("שילמתי, חסר עוד רבע", "רבע (כ-300 ₪)"),
    ("שילמתי, חסר עוד שני שלישים", "שני שלישים (כ-800 ₪)"),
    ("I paid, a quarter still missing", "רבע (כ-300 ₪)"),
    ("I paid, two thirds still missing", "שני שלישים (כ-800 ₪)"),
])
def test_share_shown(text, want):
    d = respond(text, CTX)
    assert d.intent is Intent.PAID_CLAIM and "partial" in d.tags and "stated_remainder" in d.tags, d.tags
    assert d.stated_remainder_text == want
    assert "הערכה בלבד" in d.owner_summary


@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 50%", "שילמתי, חסר עוד רבע"])
def test_estimate_never_reaches_customer(text):
    d = respond(text, CTX)
    assert "כ-" not in (d.reply or "") and "הערכה" not in (d.reply or "")


@pytest.mark.parametrize("text", ["שילמתי, חסר עוד 100%", "שילמתי, חסר עוד חמישים אחוז",
                                  "שילמתי, חסר לי 50%", "שילמתי"])
def test_no_share_chip(text):
    d = respond(text, CTX)
    assert "stated_remainder" not in d.tags and d.stated_remainder_text is None, (text, d.tags)


def test_amount_path_unchanged():
    assert respond("שילמתי, חסר עוד 300", CTX).stated_remainder_text == "300 ₪"
    assert shortfall_share_919("שילמתי, חסר עוד 0%") is None


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_card_and_mark_paid_guard(client):
    _inbound(client, "שילמתי, חסר עוד רבע")
    c = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert "stated_remainder" in c["tags"] and c["stated_remainder_text"].startswith("רבע (כ-"), c
