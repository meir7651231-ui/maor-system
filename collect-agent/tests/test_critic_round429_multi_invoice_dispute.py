"""מבקר סבב 429 · בסיס `931d122a`.

✓ אימות: LLLLLLL ✓ · MMMMMMM ✓ (מנהל 659). EEEEEEE / FFFFFFF / GGGGGGG — עדיין פתוחים.
✓ תקיפת 659 (אין זיהוי-יתר): «שלחו לי אסמכתא», «בקשה לאסמכתא», «אפשר קבלה על התשלום?», «לא קיבלתי קבלה על התשלום»
⇒ לא paid_claim (בקשה, לא תשלום); נושא לא מובן עם גוף ריק ⇒ כרטיס `email_no_text` (בקרה).
✓ דומיין · כמה חשבוניות ללקוחה אחת (1001 + 1003): «את 1001 שילמתי, על 1003 אני לא מסכימה — טעות בחשבונית» ⇒ dispute
(+paid_claim); אחרי ש-1001 שולמה במקור — המחלוקת נשארת ואין תזכורת ל-1003 (בקרה).

NNNNNNN 🟠 [בעלים: מנוע AI] · `app/conversation.py` → `RX[Intent.DISPUTE]`: «אני לא חייבת **אותה**»
(כינוי מושא נקבה/זכר — «חשבונית» נקבה) ⇒ `unknown`, בעוד «אני לא חייבת את זה» ⇒ dispute;
וגם «1003 לא נכונה» בלי המילה «חשבונית» לא מזוהה.
בהודעה משולבת «1003 לא נכונה, אני לא חייבת אותה. 1001 אשלם מחר» ⇒ רק `promise` — המחלוקת נבלעת (`disputed=0`, אפילו
לא secondary), וכש-1001 משולמת נבנית **תזכורת ל-1003** שהלקוחה הצהירה שאינה חייבת. הצעה: «לא חייב/ת (אותה|אותו|אותן)»
⇒ dispute; מספר מסמך + «לא נכון/ה» ⇒ dispute.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect
from tests.conftest import gi_doc


def _two_invoices_then(svc, fake_gi, clock, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    d3 = gi_doc(3, amount="500.00")
    d3["client"] = dict(fake_gi.docs[0]["client"])
    fake_gi.docs.append(d3)
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    fake_gi.docs[0]["status"] = 2          # 1001 שולמה במקור
    clock.now += timedelta(days=3)
    svc.sync()
    svc.plan()
    return svc.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.number='1003'")


@pytest.mark.parametrize("text", ["את 1001 שילמתי, על 1003 אני לא מסכימה — טעות בחשבונית",
                                  "על 1003 אני לא חייבת. את 1001 אשלם מחר"])
def test_dispute_survives_other_invoice_paid_control(svc, fake_gi, clock, text):
    assert not _two_invoices_then(svc, fake_gi, clock, text)
    assert svc.db.one("SELECT disputed FROM customers WHERE id=1")["disputed"]


@pytest.mark.xfail(strict=True, reason="NNNNNNN — «אני לא חייבת אותה» לא מזוהה כמחלוקת")
@pytest.mark.parametrize("text", ["אני לא חייבת אותה", "1003 לא נכונה"])
def test_object_pronoun_dispute(text):
    assert "dispute" in [i.value for i in detect(text)]


@pytest.mark.xfail(strict=True, reason="NNNNNNN — מחלוקת נבלעת בהודעה עם הבטחה ⇒ תזכורת לחשבונית שבמחלוקת")
def test_disputed_invoice_not_reminded_after_promise(svc, fake_gi, clock):
    assert not _two_invoices_then(svc, fake_gi, clock, "1003 לא נכונה, אני לא חייבת אותה. 1001 אשלם מחר")
