"""⚖️ גבי משפט 23.12.2026 §3 (team/legal-rulings-2026-12-23.md) — שארית 861: «אל תפנו אליי» מנייד משותף (דנה + אבי).

שיוך לדנה ⇒ אבי מוחזק דינמית (`shared_contact_hold`) כל עוד דנה מושהית ✅ (הטענה ב-BACKLOG לא משתחזרת — נעול).
«אף אחד מהם» ⇒ היום כולם משתחררים מיד; הכרעה: מי שביקש הוא צד שלישי על הכתובת ⇒ הכתובת עצורה לכל המקושרים
(§30א(ד) + פרטיות, 22.12 §2) — xfail strict עד backend.
"""
from datetime import timedelta

import pytest

from tests.conftest import gi_doc
from tests.test_paid_never_reminded import _approve_all


def _out(svc, cid):
    return svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out' AND customer_id=?", (cid,))["n"]


def _card(svc, fake_gi):
    fake_gi.docs.append(gi_doc(8, name="אבי כהן", client_id="cl8"))     # אותו נייד כמו דנה (לקוח 1)
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "אני מעדיפה שלא תפנו אליי")
    assert r["intent"] == "shared_contact_urgent" and r["detected"] == "soft_no_contact"
    return r["card_id"], r["linked_customers"]


def _days(svc, clock, ids, n=10):
    n0 = {c: _out(svc, c) for c in ids}
    for _ in range(n):
        clock.now += timedelta(days=1)
        svc.sync()
        _approve_all(svc, svc.plan())
        svc.dispatch()
    return {c: _out(svc, c) - n0[c] for c in ids}


def test_assign_to_requester_holds_other_on_same_phone(svc, clock, fake_gi):
    card, ids = _card(svc, fake_gi)
    svc.inbox.assign_shared_card(card, 1)
    assert _days(svc, clock, ids) == {c: 0 for c in ids}


@pytest.mark.xfail(strict=True, reason="משפט 23.12 §3 → backend: «אף אחד מהם» לא משחרר — הכתובת נשארת עצורה")
def test_nobody_keeps_shared_address_stopped(svc, clock, fake_gi):
    card, ids = _card(svc, fake_gi)
    svc.inbox.assign_shared_card(card, None)
    assert _days(svc, clock, ids) == {c: 0 for c in ids}
