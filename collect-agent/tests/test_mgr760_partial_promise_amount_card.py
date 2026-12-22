"""מבקר 760 · AAAAAAAAAAAAAAAAAAAA: הבטחה על סכום חלקי — הסכום נשמר ומוצג לבעל העסק.
«אשלם 500 היום» (יתרה 1,200 ₪) ⇒ שורת-הסטטוס «התחייב/ה לשלם חלק (500 ₪) מתוך 1,200 ₪ … היתרה (700 ₪)», `promise_agorot`
ב-Decision ובתשובת /inbound, audit `partial_promise`, ובכרטיס ב-/owner/inbox. בלי מועד («אני יכולה לשלם רק 500») ⇒
כרטיס להכרעה + השהיה, בלי לאשר מועד. סכום שווה ליתרה / פשרה / מספר תשלומים / תאריך ⇒ לא חלקי."""
import pytest
from fastapi.testclient import TestClient

from app.conversation import Intent, Stop, respond
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אשלם 500 היום", "I'll pay 500 today", "אשלם 500 ביום חמישי"])
def test_dated_partial_keeps_promise_with_amount(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date and d.promise_agorot == 50000
    assert "חלק (500 ₪) מתוך 1,200 ₪" in d.owner_summary and "700 ₪" in d.owner_summary


@pytest.mark.parametrize("text", ["אני יכולה לשלם רק 500", "I can only pay 500"])
def test_undated_partial_goes_to_owner(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE and d.promise_date is None and d.pause_until is None
    assert d.promise_agorot == 50000 and "500 ₪ מתוך 1,200 ₪" in d.owner_summary and "העברנו" in d.reply


@pytest.mark.parametrize("text", ["אשלם 1200 היום", "אשלם היום", "אשלם 2 תשלומים", "אשלם 15.11", "אשלם 500 ונסגור",
                                  "אשלם 31 בנובמבר", "I'll pay 20th", "I'll pay 30 November", "אשלם 30 לחודש"])
def test_not_partial(text):
    d = _d(text)
    assert d.promise_agorot is None and "partial_promise" not in d.tags


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def test_end_to_end_saved_and_on_card(api, svc):
    first_cycle(api)
    r = api.post("/inbound", json={"sender": "0501234567", "text": "אשלם 500 היום"}).json()
    assert r["intent"] == "promise" and r["promise_agorot"] == 50000
    a = svc.db.one("SELECT json_extract(detail,'$.amount_agorot') n FROM audit WHERE action='partial_promise'")
    assert a and a["n"] == 50000
    drafts = api.get("/conversation/drafts").json()
    drafts = drafts.get("drafts", drafts) if isinstance(drafts, dict) else drafts
    mine = [x for x in drafts if x.get("intent") == "promise"]
    assert mine and "חלק (500 ₪) מתוך 1,200 ₪" in mine[0]["owner_summary"], mine
    assert "רשמנו שתשלום של 500 ₪ צפוי" in mine[0]["body"], mine[0]["body"]
