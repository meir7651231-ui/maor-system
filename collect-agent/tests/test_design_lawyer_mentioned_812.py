"""גבי עיצוב 24.12 (משפט 23.12 §8, «מומלץ — מנוע/עיצוב»): «התייעצתי עם עו״ד, מה הסכום?» ⇒ טיוטה עם הסכום (מותר,
רק באישור) + תג `lawyer_mentioned` ⇒ צ׳יפ «⚖️ הזכיר/ה עו״ד» בכרטיס, כדי שבעל העסק ישקול לפני האישור.
ייצוג מפורש ⇒ `legal` (השהיה, דחוף) כמו קודם, בלי התג (הכרטיס כבר אומר «הזכיר/ה עו"ד»). בלי עו״ד ⇒ בלי.
"""
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.conversation import LAWYER_MENTIONED_TAG, Intent, respond
from app.inbox import _CARD_TAGS
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_legal_s4_s6_owner import _inbound


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _ctxs():
    c = build_ctx({"total": 120000, "name": "דנה כהן"})
    return c, replace(c, policy=replace(c.policy, approval_mode="safe_auto"))


@pytest.mark.parametrize("text", ["התייעצתי עם עו״ד, מה הסכום?", "התייעצתי עם עו״ד, איך משלמים?",
                                  "I talked to a lawyer, how much is it?"])
def test_consult_tagged_draft_only(text):
    for c in _ctxs():
        d = respond(text, c)
        assert LAWYER_MENTIONED_TAG in d.tags and not d.auto_send, d.tags


@pytest.mark.parametrize("text", ["אני מיוצגת ע״י עו״ד, מה הסכום?", "העו״ד שלי יפנה אליכם"])
def test_representation_unchanged(text):
    d = respond(text, _ctxs()[0])
    assert d.intent == Intent.LEGAL and LAWYER_MENTIONED_TAG not in d.tags


@pytest.mark.parametrize("text", ["מה הסכום?", "איך משלמים?", "הסכום לא נכון"])
def test_no_lawyer_no_tag(text):
    assert LAWYER_MENTIONED_TAG not in respond(text, _ctxs()[0]).tags


def test_card(client):
    assert LAWYER_MENTIONED_TAG in _CARD_TAGS
    _inbound(client, "התייעצתי עם עו״ד, מה הסכום?")
    card = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert LAWYER_MENTIONED_TAG in card["tags"] and card["status"] != "sent_dry_run", card
