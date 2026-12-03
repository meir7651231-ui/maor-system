"""מבקר סבב 386: הסרה (/u/{token}, STOP) מול שליחה. אין ממצא חדש.

נבדק [מאומת]:
  ✓ 597 (BBBBB): גוף לא-UTF-8 / n=«²»/«٣»/5000 ספרות ⇒ בלי 500 ובלי טקסט חריגה של Python.
  ✓ מרוץ dispatch × הסרה: «הסר» שנכנס אחרי שורת הלקוח נקראה ולפני התפיסה ⇒ gate קורא suppressions טרי ⇒
    0 הודעות, התזכורת cancelled/opted_out. בין ה-SMS למייל — _midsend_block (277).
  ✓ הסרה כפולה ⇒ audit opt_out אחד (515, אידמפוטנטי). טוקן של לקוח שהותמם ⇒ link_tokens נמחקו ⇒ 404.
  ✓ «הצטרפות מחדש»: אין ביטול להסרה אמיתית (§30א). רק ירושה (`lift_inherited_optout`), בעלים בלבד (403 לעובדת
    + audit), מותנה ב-UPDATE בלי opt_out על שמו ובלי כתובת ברשימת ההסרה.
"""
from __future__ import annotations

import re

import pytest

from app.channels import sent_mark, sent_since


def _tok(svc, rid):
    text = "\n".join(m["body"] for m in svc.preview(rid)["messages"])
    return re.findall(r"/u/([A-Za-z0-9_-]{16,64})", text)[0]


def test_unsubscribe_just_before_claim_sends_nothing(svc, fake_gi):
    svc.sync()
    ids = svc.plan()
    for i in ids:
        svc.approve(i)
    rid = ids[0]
    tok = _tok(svc, rid)
    real, fired = svc._claim_reminder, []

    def claim(r):
        if r == rid and not fired:
            fired.append(svc.unsubscribe(tok))
        return real(r)

    svc._claim_reminder = claim
    cid = svc._invoice(svc._reminder(rid)["invoice_id"])["customer_id"]
    c = svc.db.one("SELECT phone, email FROM customers WHERE id=?", (cid,))
    before = sent_mark(svc.sender.sent)
    svc.dispatch()
    assert fired == [True]
    tail = {m["to"] for m in sent_since(svc.sender.sent, before)}
    assert c["email"] not in tail and not any(c["phone"][-7:] in t for t in tail)
    assert svc._reminder(rid)["status"] == "cancelled"


def test_double_unsubscribe_single_audit_and_no_lift(svc, fake_gi):
    svc.sync()
    ids = svc.plan()
    tok = _tok(svc, ids[0])
    assert svc.unsubscribe(tok) and svc.unsubscribe(tok)
    rows = svc.db.q("SELECT detail FROM audit WHERE action='opt_out'")
    assert len(rows) == 1
    cid = svc._invoice(svc._reminder(ids[0])["invoice_id"])["customer_id"]
    with pytest.raises(ValueError):
        svc.lift_inherited_optout(cid)
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cid,))["opted_out"] == 1
