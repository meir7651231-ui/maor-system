"""גבי בדיקות · סט #45 (25.12) — בדיקה עיוורת ל-R5/H3 (33af809a): מעבר אוטומטי למייל כשהשם ב-SMS לא אומת.

נכתב מהמפרט (docstring של 33af809a), לא מהמימוש: (א) אימות של שם **אחר** אינו אימות של השם הנוכחי ⇒ מייל;
(ב) גם אחרי כמה סבבי תכנון/שליחה לא יוצא אף SMS ונשלח מייל אחד בלבד; (ג) אחרי אימות השם הכרטיס לבעלים נסגר."""
from __future__ import annotations

import pytest

from app.service import SENDER_FALLBACK
from tests.test_r5_sms_sender_verified import _cards, _channels, _env, _sms_hits

pytestmark = pytest.mark.sender_unverified


@pytest.fixture(autouse=True)
def _verified_at_start(svc):
    svc.mark_sender_verified("StudioMeir")


def test_other_name_verified_is_not_current_name(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified("OtherBiz")
    rid, = api.post("/plan").json()["created"]
    assert _channels(svc, rid) == ["email"]
    assert svc._reminder(rid)["block_reason"] == SENDER_FALLBACK


def test_repeated_rounds_never_send_sms_and_one_email(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi)
    svc.mark_sender_verified(None)
    rid, = api.post("/plan").json()["created"]
    assert api.post(f"/reminders/{rid}/approve").status_code == 200
    for _ in range(3):
        api.post("/dispatch")
        api.post("/plan")
    assert _sms_hits(net) == []
    assert [h[1] for h in net.to_customer(0)] == ["c1@example.com"]


def test_verify_closes_owner_card(svc, fake_gi, clock):
    api, net = _env(svc, fake_gi, email=False)
    svc.mark_sender_verified(None)
    api.post("/plan")
    assert len(_cards(svc)) == 1
    svc.mark_sender_verified("StudioMeir")
    api.post("/plan")
    assert _cards(svc) == []
