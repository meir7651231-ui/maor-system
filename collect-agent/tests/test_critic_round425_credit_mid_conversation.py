"""מבקר סבב 425 · בסיס `667f0dd5`.

אימות: EEEEEEE / FFFFFFF / GGGGGGG / HHHHHHH / IIIIIII — עדיין פתוחים (9 xfail).
✓ דומיין · חשבונית ירוקה באמצע שיחה: הלקוחה שואלת «איך משלמים?» ⇒ טיוטה «אפשר לשלם (1,200 ₪)…» ממתינה. זיכוי חלקי/מלא
או ביטול חשבונית שנוצרו **בין הניסוח לאישור, בלי סנכרון ביניהם** ⇒ הרענון שלפני השליחה תופס ⇒ `system:amount_changed`,
אף SMS לא יוצא (בקרה). חשבונית בדולר ⇒ «$1,200» בלי ₪ (בקרה).

JJJJJJJ 🔴 [בעלים: אינטגרציות] · `app/service.py` → `sync` (קיזוז זיכויי חשבונית ירוקה) מול
`refresh_customer`/`_fresh_doc` ← `app/inbox.py` → `_try_send`: אם **סנכרון** רץ אחרי שזיכוי 330 של 500 ₪
הונפק ולפני האישור — הסנכרון לא מקזז
(`_open_total` נשאר 1,200), ובאישור התשובה «אפשר לשלם (1,200 ₪)» **יוצאת** ללקוחה; מיד אחר כך החשבונית במערכת = 700 ₪.
אותו תרחיש בלי סנכרון ביניהם ⇒ נחסם. הודעת תשלום בסכום מנופח = הטעיה (ר-4, סעיף 2 לחוק הגנת הצרכן). הצעה: הסנכרון
מקזז זיכויים מקושרים כמו `_fresh_doc` (מקור אחד לנטו), ו-`_try_send` משווה לסכום **שבגוף הטיוטה** אחרי רענון.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since


def _credit(amount):
    return {"id": "cr1", "number": "9001", "type": 330, "status": 0, "amount": amount, "currency": "ILS",
            "documentDate": "2026-11-08", "linkedDocumentIds": ["doc1"],
            "client": {"id": "cl1", "name": "דנה כהן", "phone": "050-1234567"}}


def _ask_then(svc, fake_gi, clock, change, *, sync_between=False):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", "איך משלמים?")
    d = svc.db.one("SELECT id FROM drafts ORDER BY id DESC LIMIT 1")["id"]
    change(fake_gi)
    if sync_between:
        clock.now += timedelta(minutes=5)
        svc.sync()
    mark = sent_mark(svc.sender.sent)
    svc.inbox.approve_draft(d)
    return d, [m["body"] for m in sent_since(svc.sender.sent, mark)]


_CHANGES = {
    "credit_part": lambda g: g.docs.append(_credit("500.00")),
    "credit_full": lambda g: g.docs.append(_credit("1200.00")),
    "cancelled": lambda g: g.docs[0].update(status=4),
}


@pytest.mark.parametrize("kind", list(_CHANGES))
def test_change_before_approve_blocks_control(svc, fake_gi, clock, kind):
    d, out = _ask_then(svc, fake_gi, clock, _CHANGES[kind])
    assert out == []
    assert svc.db.one("SELECT decided_by FROM drafts WHERE id=?", (d,))["decided_by"] == "system:amount_changed"


def test_usd_invoice_no_shekel_control(svc, fake_gi, clock):
    fake_gi.docs[0]["currency"] = "USD"
    _, out = _ask_then(svc, fake_gi, clock, lambda g: None)
    assert out and "$1,200" in out[0] and "₪" not in out[0]


@pytest.mark.xfail(strict=True, reason="JJJJJJJ — זיכוי שנראה בסנכרון לפני האישור ⇒ «1,200 ₪» יוצא על יתרה 700")
def test_credit_seen_by_sync_blocks_stale_amount(svc, fake_gi, clock):
    _, out = _ask_then(svc, fake_gi, clock, _CHANGES["credit_part"], sync_between=True)
    assert not any("1,200" in b for b in out), out
