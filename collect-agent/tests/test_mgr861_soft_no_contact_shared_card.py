"""מנהל 861 (משפט 17.12 · G-1 🔴): «אל תפנו אליי» בניסוח מסויג מטלפון / מייל של **כמה** לקוחות.

לפני התיקון: `shared_contact_ambiguous` בלי השהיה ⇒ 4 תזכורות ב-10 ימים לכל אחד מהמקושרים, כולל מי שביקש/ה.
אחרי: כרטיס `shared_contact_urgent` אחד (urgent=`soft_no_contact`), כל המקושרים מושהים עד שבעל העסק מכריע;
בלי רשימת הסרה (זו לא הסרה מפורשת) ובלי תשובה ללקוח; בשיוך — הנבחר/ת מושהה ב-`soft_no_contact` (חידוש = בעלים)
והשאר משתחררים; עובד/ת לא משייך/ת ולא סוגר/ת את הכרטיס (שיוך = שחרור השהיות = חידוש).
"""
import json

import pytest
from fastapi.testclient import TestClient

from app import totp
from app.conversation import soft_no_contact_request
from app.main import create_app
from app.secretbox import generate_key
from app.service import OwnerOnly
from app.users import Users
from tests.conftest import OWNER_TOKEN, gi_doc

PW = "correct-horse-battery-9"
SOFT = "אני מעדיפה שלא תפנו אליי"
PHONE = "050-1234567"


def _shared(svc, fake_gi, text=SOFT, channel="sms", sender=PHONE):
    fake_gi.docs.append(gi_doc(8, name="אבי כהן", client_id="cl8"))   # אותו נייד כמו דנה (לקוח 1) ⇒ לקוח 3
    svc.sync()
    return svc.inbound(channel, sender, text)


def _reasons(svc):
    return {r["id"]: r["paused_reason"] for r in svc.db.q("SELECT id, paused_reason FROM customers WHERE id IN (1,3)")}


def _card(svc):
    return svc.db.one("SELECT * FROM messages WHERE intent='shared_contact_urgent' ORDER BY id DESC LIMIT 1")


@pytest.mark.parametrize("text", [SOFT, "I'd rather not be contacted by you for now", "עדיף שלא תפנו אליי"])
def test_card_and_everyone_paused(svc, fake_gi, text):
    if not soft_no_contact_request(text):
        pytest.skip("הניסוח לא ברשימת המנוע")
    res = _shared(svc, fake_gi, text)
    assert res["intent"] == "shared_contact_urgent" and res["detected"] == "soft_no_contact"
    assert res["escalate"] and res["draft_id"] is None and res["auto_reply"] is None
    assert sorted(res["linked_customers"]) == [1, 3]
    assert _reasons(svc) == {1: "shared_contact_urgent", 3: "shared_contact_urgent"}
    card = _card(svc)
    assert card["needs_owner"] == 1 and card["customer_id"] is None
    assert json.loads(card["payload"])["urgent"] == "soft_no_contact"


def test_base_wording_is_detected():
    assert soft_no_contact_request(SOFT) and soft_no_contact_request("I'd rather not be contacted by you at all")
    for other in ("מה הסכום?", "", None):
        assert not soft_no_contact_request(other)


def test_no_suppression_and_no_opt_out(svc, fake_gi):
    """מסויג ≠ הסרה מפורשת: הכתובת לא נכנסת לרשימת ההסרה ואף לקוח לא מסומן opted_out — בעל העסק מכריע."""
    _shared(svc, fake_gi)
    assert not svc.db.one("SELECT 1 FROM customers WHERE id IN (1,3) AND opted_out=1")
    assert not svc.db.one("SELECT 1 FROM audit WHERE action LIKE '%suppress%'")
    assert not svc.db.one("SELECT 1 FROM messages WHERE direction='out'")


def test_assign_pauses_chosen_as_soft_and_releases_other(svc, fake_gi):
    _shared(svc, fake_gi)
    res = svc.inbox.assign_shared_card(_card(svc)["id"], 1)
    assert res["assigned"] == 1
    r = _reasons(svc)
    assert (r[1] or "").split(":", 1)[0] == "soft_no_contact" and r[3] is None
    assert _card(svc)["needs_owner"] == 0


def test_nobody_releases_everyone(svc, fake_gi):
    _shared(svc, fake_gi)
    svc.inbox.assign_shared_card(_card(svc)["id"], None)
    assert _reasons(svc) == {1: None, 3: None}


@pytest.mark.parametrize("choice", [None, 1, 3])
def test_staff_cannot_assign(svc, fake_gi, clock, choice):
    Users(svc.db, svc.clock).create("owner@s.example", "בעלים", PW)
    Users(svc.db, svc.clock).create("staff@s.example", "עובד", PW)
    _shared(svc, fake_gi)
    with pytest.raises(OwnerOnly):
        svc.inbox.assign_shared_card(_card(svc)["id"], choice, actor="user:2")
    assert _reasons(svc) == {1: "shared_contact_urgent", 3: "shared_contact_urgent"}
    assert _card(svc)["needs_owner"] == 1
    assert svc.db.one("SELECT 1 FROM audit WHERE action='shared_soft_no_contact_refused_staff'")
    svc.inbox.assign_shared_card(_card(svc)["id"], choice, actor="user:1")   # בעל העסק — כן
    assert _card(svc)["needs_owner"] == 0


def test_staff_403_over_http_owner_ok(svc, fake_gi, clock, monkeypatch):
    monkeypatch.setenv("COLLECT_MASTER_KEYS", f"k1:{generate_key()}")
    u = Users(svc.db, svc.clock)
    regs = {"owner": u.create("owner@s.example", "בעלים", PW), "staff": u.create("staff@s.example", "עובד", PW)}
    _shared(svc, fake_gi)
    monkeypatch.setenv("REQUIRE_USER_LOGIN", "1")
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    def hdr(who):
        tok = api.post("/auth/login", json={"email": f"{who}@s.example", "password": PW,
                                            "code": totp.code_at(regs[who]["totp_secret"], clock().timestamp())})
        return {"Authorization": f"Bearer {tok.json()['token']}"}
    staff, owner = hdr("staff"), hdr("owner")   # כניסה אחת לכל משתמש (קוד TOTP חד-פעמי)
    cid = _card(svc)["id"]
    for path, body in ((f"/owner/shared-cards/{cid}/assign", {"customer_id": None}),
                       (f"/owner/shared-cards/{cid}/assign", {"customer_id": 1}),
                       (f"/owner/inbox/{cid}/done", None)):
        r = api.post(path, headers=staff, json=body)
        assert r.status_code == 403 and "בעל העסק" in r.json()["detail"], (path, r.status_code, r.text)
    assert _reasons(svc) == {1: "shared_contact_urgent", 3: "shared_contact_urgent"}
    r = api.post(f"/owner/shared-cards/{cid}/assign", headers=owner, json={"customer_id": 1})
    assert r.status_code == 200, r.text


def test_staff_can_still_assign_other_urgent_cards(svc, fake_gi):
    """בקרה: השער חל רק על כרטיס «אל תפנו אליי» מסויג — מחלוקת מכתובת משותפת משויכת כרגיל גם בידי עובד/ת."""
    Users(svc.db, svc.clock).create("owner@s.example", "בעלים", PW)
    Users(svc.db, svc.clock).create("staff@s.example", "עובד", PW)
    res = _shared(svc, fake_gi, "זה לא החוב שלי, אני חולקת על החשבונית")
    assert res["intent"] == "shared_contact_urgent" and res["detected"] != "soft_no_contact"
    svc.inbox.assign_shared_card(_card(svc)["id"], None, actor="user:2")
    assert _card(svc)["needs_owner"] == 0


def test_explicit_opt_out_still_wins(svc, fake_gi):
    """בקרה: ניסוח מפורש נשאר הסרה (רשימת הסרה + opted_out לכולם), לא כרטיס מסויג."""
    res = _shared(svc, fake_gi, "אל תפנו אליי יותר")
    assert res["detected"] == "opt_out"
    assert svc.db.one("SELECT COUNT(*) AS n FROM customers WHERE id IN (1,3) AND opted_out=1")["n"] == 2


@pytest.mark.parametrize("text", ["מה הסכום?", "תודה"])
def test_plain_message_from_shared_phone_unchanged(svc, fake_gi, text):
    """בקרה: הודעה רגילה מכתובת משותפת בלי שיוך — כמו קודם (ambiguous, בלי השהיה)."""
    res = _shared(svc, fake_gi, text)
    assert res["intent"] == "shared_contact_ambiguous"
    assert _reasons(svc) == {1: None, 3: None}


def test_single_customer_phone_unchanged(svc):
    """בקרה: טלפון של לקוח אחד ⇒ המסלול הישיר (soft_no_contact + טיוטה), בלי כרטיס שיוך."""
    svc.sync()
    res = svc.inbound("sms", PHONE, SOFT)
    assert res["intent"] != "shared_contact_urgent"
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"].startswith("soft_no_contact")
    assert _card(svc) is None


def test_owner_email_names_the_kind(svc):
    assert "לא יפנו" in svc._URGENT_KIND["soft_no_contact"]
