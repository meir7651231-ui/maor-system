"""מבקר סבב 589 · LLLLLLLLLLLLL 🟡 (גבי מנוע) — העדפת ערוץ **חיובית** («רק במייל») + שאלה ⇒ how_to_pay נקי ב-SMS.

כלל העדפת הערוץ (conversation.py ~7272, סבב 10 / critic 91) דורש שלילה: «(רק) ב<ערוץ>» נתפס רק כשיש גם «לא/אל» בהודעה
(`_s(r"(?:לא|אל)\\s", t)`). ניסוח חיובי — «תשלחו לי רק במייל», «תכתבו לי רק במייל», «מעכשיו רק בוואטסאפ בבקשה» — לא
מזוהה: לבדו ⇒ unknown + כרטיס (בעל העסק רואה), אבל עם שאלה («איך משלמים?» / «כמה אני חייבת?») ⇒ intent=how_to_pay,
tags=[], needs_owner=0, paused_reason=None, וטיוטת קישור-תשלום **ב-SMS** — הערוץ שהלקוחה ביקשה לא לקבל בו (אומת מקצה
לקצה). התזכורות ממשיכות ב-SMS ובעל העסק לא יודע על הבקשה.
ביקורת: «אני לא רוצה לקבל SMS, רק מייל. כמה אני חייבת?» ⇒ channel_pref + paused_reason=channel_pref + כרטיס.
רכיב: app/conversation.py → בלוק «סבב 10: העדפת ערוץ» — «רק ב<ערוץ>» אחרי פועל פנייה (תשלחו/תכתבו/תפנו) או «מעכשיו/מהיום
רק ב<ערוץ>» ⇒ channel_pref גם בלי שלילה.
"""
from __future__ import annotations

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

_POSITIVE = ["תשלחו לי רק במייל. איך משלמים?", "תכתבו לי רק במייל, כמה אני חייבת?",
             "מעכשיו רק בוואטסאפ בבקשה. כמה אני חייבת?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_control_negative_form_is_channel_pref():
    d = _d("אני לא רוצה לקבל SMS, רק מייל. כמה אני חייבת?")
    assert "channel_pref" in d.tags and d.stop == Stop.PAUSE


def test_control_positive_alone_goes_to_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "תשלחו לי רק במייל")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLL: «רק במייל» חיובי + שאלה ⇒ בלי channel_pref ובלי השהיה")
@pytest.mark.parametrize("text", _POSITIVE)
def test_positive_channel_pref_with_question(text):
    d = _d(text)
    assert "channel_pref" in d.tags and d.stop != Stop.NONE, (d.intent, d.tags, d.stop)


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLL: מקצה לקצה — לא מושהה, טיוטת SMS בלי כרטיס")
def test_inbound_positive_channel_pref_paused(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "תשלחו לי רק במייל. איך משלמים?")
    c = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert c["paused_reason"] == "channel_pref", c["paused_reason"]
