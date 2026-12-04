"""מבקר סבב 407 — ערוץ מייל + כרטיס כתובת משותפת (👥) מול ההגנות של מנהל 621–623.

נבדק ומחזיק (בקרות): טיוטת מייל ללקוח מסומן ר-6 (קטין/ה, נפטר/ה) — אישור נחסם גם לסכום וגם לקישור תשלום בתוך
`<a href>`; מייל ממי שבהשהיה קשה (מצוקה) — `pause_check` + `customer_pause` בכרטיס ואישור בלי `confirm_pause` נחסם;
שיוך כרטיס 👥 (הבטחה/«שילמתי»/פריסה) ללקוח מסומן ר-6 ⇒ כרטיס needs_owner בלי טיוטת גבייה.

XXXXX 🟡 · `app/main.py` → `owner_inbox` (GET /owner/inbox) + `app/inbox.py` → `_shared_urgent_card` (payload
linked_customers = id+שם בלבד): כרטיס 👥 לא אומר שאחד הלקוחות המקושרים מסומן ר-6 / בהשהיה. 623 הוסיף
`customer_pause` לכל כרטיס בתור «תשובות לקוחות», אבל כרטיס הכתובת המשותפת (נכנסות בלי לקוח) נשאר בלי — בעל העסק
בוחר «של מי ההודעה» (ומסמן «שולם»/משייך הבטחה) בלי לדעת שדנה קטינה. הצעה: בקריאה (לא ב-payload השמור) —
לכל מקושר `hold`/`customer_pause` חיים, ובווב צ׳יפ ⛔/⚠ ליד השם.

YYYYY 🟢 · `app/conversation.py` → סיכום how_to_pay («נשלח קישור תשלום») + `app/inbox.py` → תוספת ⛔ של ר-6:
כרטיס הלקוח המסומן אומר «שאל/ה איך משלמים — נשלח קישור תשלום … ⛔ תשובת גבייה לא נוסחה» — סתירה בתוך אותה שורה;
מי שקורא רק את תחילת הסיכום חושב שקטין/ה קיבל/ה קישור. הצעה: תחת ר-6 הסיכום בלי «נשלח קישור תשלום».

ZZZZZ 🟡 (תקיפת 625 · WWWWW ✓) · `app/inbox.py` → `_hold_edit_check` (רק `edited`) + `app/conversation.py` → ענף
COPY_REQUEST: confirm_hold נדרש רק לנוסח ערוך. «אפשר העתק של החשבונית?» מלקוח מסומן (קטין/ה/נפטר/ה/חדלות פירעון) ⇒
טיוטת מערכת pending_approval «נשלח לכם שוב את חשבונית 1001 עם הפירוט» + פעולה «לשלוח העתק חשבונית» — «אישור» בלי
עריכה שולח ומנחה לשלוח מסמך-חוב לקטין/ה. הכרטיס כבר מציג `hold_check` אבל השרת לא דורש אותו כשאין עריכה. הצעה: תחת
ר-6 confirm_hold לכל אישור (לא רק ערוך), או copy_request ⇒ needs_owner בלי טיוטה כמו how_to_pay."""
import json
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _email_cust(svc):
    svc.sync()
    _trial(svc)
    return svc.db.one("SELECT * FROM customers WHERE email IS NOT NULL AND email!='' AND opted_out=0 ORDER BY id")


def _last_draft(svc, cid):
    return svc.db.one("SELECT * FROM drafts WHERE customer_id=? ORDER BY id DESC", (cid,))


@pytest.mark.parametrize("hold", ["minor", "deceased"])
def test_email_hold_blocks_amount_and_html_link_control(svc, fake_gi, hold):
    c = _email_cust(svc)
    svc.set_hold(c["id"], hold)
    svc.inbound("email", c["email"], "איך אפשר לשלם?")
    d = _last_draft(svc, c["id"])
    assert d["channel"] == "email" and d["status"] == "needs_owner" and not d["body"]
    link = svc.s.payment_link or "https://pay.example/x"
    for body in ("היתרה 1200 ש״ח", f'<a href="{link}">לתשלום</a>'):
        with pytest.raises(ValueError):
            svc.inbox.approve_draft(d["id"], body=body)


def test_email_hard_pause_flags_and_requires_confirm_control(svc, fake_gi):
    c = _email_cust(svc)
    svc.db.x("UPDATE customers SET paused_reason='distress' WHERE id=?", (c["id"],))
    svc.inbound("email", c["email"], "איך אפשר לשלם?")
    d = _last_draft(svc, c["id"])
    card = next(x for x in svc.inbox.drafts() if x["id"] == d["id"])
    assert card["pause_check"] and card["customer_pause"]
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(d["id"])


def _shared_promise_card(svc, fake_gi):
    fake_gi.docs[1]["client"]["phone"] = "050-1234567"      # דנה (1) ויוסי (2) על אותו טלפון
    svc.sync()
    _trial(svc)
    svc.set_hold(1, "minor")
    return svc.inbound("sms", "050-1234567", "אשלם ב-12")["card_id"]


def test_shared_assign_to_held_customer_no_money_draft_control(svc, fake_gi):
    card = _shared_promise_card(svc, fake_gi)
    res = svc.inbox.assign_shared_card(card, 1)
    d = svc.db.one("SELECT * FROM drafts WHERE id=?", (res["draft_id"],))
    assert d["status"] == "needs_owner" and not d["body"]


def _flag(v) -> bool:
    if isinstance(v, dict):
        return any((("hold" in k or "pause" in k) and bool(x)) or _flag(x) for k, x in v.items())
    if isinstance(v, list):
        return any(_flag(x) for x in v)
    return False


@pytest.mark.xfail(strict=True, reason="XXXXX: כרטיס 👥 לא מציג שלקוח מקושר מסומן ר-6/בהשהיה")
def test_shared_card_shows_linked_customer_hold(svc, fake_gi):
    card = _shared_promise_card(svc, fake_gi)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(r for r in api.get("/owner/inbox").json() if r["id"] == card)
    payload = json.loads(row.get("payload") or "{}")
    assert _flag({k: v for k, v in row.items() if k != "payload"}) or _flag(payload)


@pytest.mark.xfail(strict=True, reason="YYYYY: סיכום «נשלח קישור תשלום» ללקוח מסומן ר-6 שלא קיבל קישור")
def test_held_summary_does_not_claim_link_sent(svc, fake_gi):
    c = _email_cust(svc)
    svc.set_hold(c["id"], "minor")
    svc.inbound("email", c["email"], "איך אפשר לשלם?")
    assert "נשלח קישור תשלום" not in (_last_draft(svc, c["id"])["owner_summary"] or "")


@pytest.mark.parametrize("hold", ["minor", "deceased", "insolvency"])
@pytest.mark.xfail(strict=True, reason="ZZZZZ: טיוטת copy_request של המערכת ללקוח מסומן ר-6 נשלחת בלי confirm_hold")
def test_held_copy_request_system_draft_needs_confirm(svc, fake_gi, hold):
    svc.sync()
    _trial(svc)
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.set_hold(c["id"], hold)
    svc.inbound("sms", c["phone"], "אפשר העתק של החשבונית?")
    d = _last_draft(svc, c["id"])
    assert d["intent"] == "copy_request"
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(d["id"])
