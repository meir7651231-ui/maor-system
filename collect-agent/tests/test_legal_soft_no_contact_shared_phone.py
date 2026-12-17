"""משפט 17.12 · אימות פסיקה 9d7dacf7 §2 — «אל תפנו אליי» מסויג מטלפון **משותף** לשני לקוחות לא עוצר אף אחד.

נמצא באימות של d315f081/01aac497: כשהטלפון שייך ללקוח אחד, «אני מעדיפה שלא תפנו אליי» ⇒ `soft_no_contact`
(השהיה + כרטיס) ✅. אבל כשאותו נייד רשום לשני לקוחות (משק בית / לקוח כפול) ⇒ `shared_contact_ambiguous`, כרטיס
**בלי השהיה**, ותוך 10 ימים יצאו 4 תזכורות (SMS+מייל) **לכל אחד** מהשניים — כולל מי שביקש/ה. בניסוח מפורש
(«אל תפנו אליי יותר» / «הסר») אותו מצב כבר עוצר את שניהם (`shared_contact_urgent`). §30א(ד): הסירוב חל על הכתובת,
לא על רשומת הלקוח ⇒ צפוי: השהיה מיידית של כל הלקוחות על הכתובת עד הכרעת בעל העסק (כמו urgent), חידוש = בעלים.
xfail(strict=True); בקרות ירוקות."""
from datetime import timedelta

import pytest

from tests.conftest import gi_doc
from tests.test_paid_never_reminded import _approve_all


def _out(svc, cid):
    return svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='out' AND customer_id=?", (cid,))["n"]


def _run(svc, clock, fake_gi, text):
    fake_gi.docs.append(gi_doc(8, name="אבי כהן", client_id="cl8"))     # אותו נייד 050-1234567 כמו דנה (לקוח 1)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    n0 = {c: _out(svc, c) for c in (1, 3)}
    for _ in range(10):
        clock.now += timedelta(days=1)
        svc.sync()
        _approve_all(svc, svc.plan())                                    # גם אם בעל העסק מאשר הכול
        svc.dispatch()
    return {c: _out(svc, c) - n0[c] for c in (1, 3)}


@pytest.mark.xfail(strict=True, reason="משפט 17.12: מסויג + טלפון משותף ⇒ ambiguous בלי השהיה — ממתין למנוע")
@pytest.mark.parametrize("text", ["אני מעדיפה שלא תפנו אליי", "I'd rather not be contacted by you at all"])
def test_soft_no_contact_shared_phone_stops_all(svc, clock, fake_gi, text):
    assert _run(svc, clock, fake_gi, text) == {1: 0, 3: 0}


@pytest.mark.parametrize("text", ["אל תפנו אליי יותר", "הסר"])
def test_control_explicit_shared_phone_stops_all(svc, clock, fake_gi, text):
    assert _run(svc, clock, fake_gi, text) == {1: 0, 3: 0}


def test_control_single_phone_soft_stops(svc, clock):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני מעדיפה שלא תפנו אליי")
    n0 = _out(svc, 1)
    for _ in range(10):
        clock.now += timedelta(days=1)
        svc.sync()
        _approve_all(svc, svc.plan())
        svc.dispatch()
    assert _out(svc, 1) == n0
