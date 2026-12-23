"""גבי עיצוב 23.12 — הצד של בעל העסק בפסיקות משפט 23.12 §4–§6 (team/legal-rulings-2026-12-23.md).

§4 (מומלץ): קרוב/ה ביקש/ה הסרה בשם החייב/ת ⇒ ההסרה **לא משתנה** (קבועה, נוסח ניטרלי); בסיכום לבעל העסק נוספת שורת
    «👪 הבקשה נכתבה בשם קרוב/ה», ותג `opt_out_on_behalf` מגיע לכרטיס. «תפסיקו לשלוח לי» / «אחי, תפסיקו» ⇒ בלי.
§5: `standing_order_claim` מגיע לכרטיס (צ׳יפ 🔁).
§6 (מומלץ — עיצוב): `paid_wrong_account` מגיע לכרטיס (💸), **וגם** לתזכורת הבאה ב-`/reminders` (summary + list):
    `wrong_account_claim` = יום הטענה — רק לתזכורת שממתינה/מאושרת אחרי הטענה ולפני שיצאה תזכורת נוספת.
"""
import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.conversation import ON_BEHALF_LINE, ON_BEHALF_TAG, Stop, respond
from app.inbox import _CARD_TAGS
from app.main import create_app
from evals.harness import build_ctx
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["בעלי ביקש שתפסיקו לשלוח לה הודעות", "אמא שלי ביקשה שתפסיקו לשלוח לה",
                                  "תפסיקו לשלוח לאשתי", "My wife asked you to stop texting her"])
def test_s4_on_behalf_signal_only(text):
    d = _d(text)
    assert ON_BEHALF_TAG in d.tags and d.owner_summary.endswith(ON_BEHALF_LINE)
    assert d.stop == Stop.PERMANENT and not d.auto_send   # §4: ההסרה עצמה לא השתנתה


@pytest.mark.parametrize("text", ["תפסיקו לשלוח לי", "אחי, תפסיקו לשלוח לי", "הסר", "stop texting me",
                                  "תורידו אותי מהרשימה"])
def test_s4_self_opt_out_unchanged(text):
    d = _d(text)
    assert ON_BEHALF_TAG not in d.tags and ON_BEHALF_LINE not in d.owner_summary


def test_s4_non_opt_out_never_tagged():
    assert ON_BEHALF_TAG not in _d("בעלי ביקש לדעת כמה נשאר").tags


def test_tags_allowlisted():
    assert {"paid_wrong_account", "standing_order_claim", "opt_out_on_behalf"} <= set(_CARD_TAGS)


def _inbound(client, text, clock=None):
    ids = first_cycle(client)
    client.post(f"/reminders/{ids[0]}/approve")
    client.post("/dispatch")
    if clock is not None:
        clock.now += timedelta(hours=3)   # הלקוח/ה עונה כמה שעות אחרי התזכורת
    return client.post("/inbound", json={"sender": "0501234567", "text": text}).json()


@pytest.mark.parametrize("text,tag", [("שילמתי בטעות לחשבון אחר", "paid_wrong_account"),
                                      ("יש לי הוראת קבע, זה ירד אוטומטית", "standing_order_claim"),
                                      ("בעלי ביקש שתפסיקו לשלוח לה הודעות", "opt_out_on_behalf")])
def test_card_carries_tag(client, text, tag):
    _inbound(client, text)
    card = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert tag in card["tags"], card


def _queue(client):
    return [r for v in ("summary", "list")
            for r in client.get(f"/reminders?status=pending_approval&view={v}").json()]


def _close_cards(client):
    """בעל העסק בדק וסגר את הכרטיס («סגירה בלי מענה») — עד אז הכרטיס עצמו מחזיק את התזכורות (critic 64)."""
    for d in client.get("/conversation/drafts").json():
        if d["customer_id"] == 1 and d["status"] in ("pending_approval", "needs_owner"):
            client.post(f"/conversation/drafts/{d['id']}/reject")


def _next_cycle(client, svc, clock):
    _close_cards(client)
    if svc.db.one("SELECT paused_reason p FROM customers WHERE id=1")["p"]:
        client.post("/customers/1/resume")   # בעל העסק בדק ⇒ התזכורות חוזרות (§6: זו הנקודה שבה הצ׳יפ נחוץ)
    clock.now += timedelta(days=16)
    client.post("/plan")


def _mine(svc, rows):
    return [r for r in rows if svc._invoice(r["invoice_id"])["customer_id"] == 1]


def test_s6_next_reminder_flagged(client, svc, clock):
    _inbound(client, "שילמתי בטעות לחשבון אחר", clock)
    day = svc.db.one("SELECT substr(created_at,1,10) d FROM drafts WHERE tags LIKE '%paid_wrong_account%'")["d"]
    _next_cycle(client, svc, clock)
    rows = _queue(client)
    mine, others = _mine(svc, rows), [r for r in rows if r not in _mine(svc, rows)]
    assert len(mine) == 2 and all(r["wrong_account_claim"] == day for r in mine), mine
    assert others and not any("wrong_account_claim" in r for r in others)   # רק אצל מי שטען/ה


def test_s6_flag_drops_after_next_reminder_sent(client, svc, clock):
    _inbound(client, "שילמתי בטעות לחשבון אחר", clock)
    _next_cycle(client, svc, clock)
    rid = _mine(svc, client.get("/reminders?status=pending_approval&view=summary").json())[0]["id"]
    client.post(f"/reminders/{rid}/approve")
    client.post("/dispatch")
    _next_cycle(client, svc, clock)
    assert not any("wrong_account_claim" in r for r in _queue(client))


@pytest.mark.parametrize("text", ["שילמתי אתמול", "יש לי הוראת קבע, זה ירד אוטומטית"])
def test_s6_other_claims_not_flagged(client, svc, clock, text):
    _inbound(client, text, clock)
    _next_cycle(client, svc, clock)
    assert not any("wrong_account_claim" in r for r in _queue(client))


def test_ui_badges_injected():
    src = (__import__("pathlib").Path(__file__).resolve().parents[1] / "app" / "ui.html").read_text(encoding="utf-8")
    nt = json.loads(next(x for x in src.splitlines() if x.startswith("const NT="))[len("const NT="):].rstrip(";"))
    tags = {b["tag"]: b for b in nt["badges"]}
    assert tags["paid_wrong_account"]["label"].startswith("💸") and tags["paid_wrong_account"]["tone"] == "warn"
    assert tags["standing_order_claim"]["label"].startswith("🔁")
    assert tags["opt_out_on_behalf"]["label"].startswith("👪")


# ── שארית 900 (א) → מעצב: «אל תשלחו לי את הקישור» ⇒ הקישור יורד מהטיוטה (מנהל 900); עכשיו גם צ׳יפ 🔗 ושורה לבעלים
@pytest.mark.parametrize("text", ["אל תשלחו לי את הקישור, אשלם מחר", "don't send me the link, I'll pay tomorrow"])
def test_link_declined_owner_line(text):
    from app.conversation import LINK_DECLINED_LINE, LINK_DECLINED_TAG
    d = _d(text)
    assert LINK_DECLINED_TAG in d.tags and d.owner_summary.endswith(LINK_DECLINED_LINE)
    assert "pay.example" not in (d.reply or "")


def test_link_kept_no_line():
    from app.conversation import LINK_DECLINED_LINE
    d = _d("אשלם מחר")
    assert "link_declined" not in d.tags and LINK_DECLINED_LINE not in d.owner_summary


def test_link_declined_card(client):
    _inbound(client, "אל תשלחו לי את הקישור, אשלם מחר")
    card = [d for d in client.get("/conversation/drafts").json() if d["customer_id"] == 1][-1]
    assert "link_declined" in card["tags"] and "🔗 ביקש/ה בלי קישור" in card["owner_summary"], card
    assert "/p/" not in card["body"], card["body"]
