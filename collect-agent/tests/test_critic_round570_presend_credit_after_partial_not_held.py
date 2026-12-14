"""מבקר סבב 570 · SSSSSSSSSSSS 🟡 «גבי חיבורים» — זיכוי על חשבונית «נסגרה חלקית» ברענון שלפני שליחה מקוזז בעיוורון.

בסנכרון, `net_credits` שמרני: זיכוי מקושר לחוב שהיתרה שלו כבר ירדה (`amount < gross`) ⇒ `credit_after_partial`
⇒ review ללקוח — «אולי הזיכוי כבר בתוך היתרה». ברענון שלפני שליחה (`_fresh_doc`) הכלל הזה חסר: `credits_on_doc`
סופר כל זיכוי שמקושר רק למסמך ומחסר אותו מהיתרה. iCount deal-3002 (900, יתרה 400) ⇒ זיכוי 300 אחרי הסנכרון ⇒
התזכורת עוברת ל«ממתין לאישור» על 100 ₪ בלי השהיה — ובסנכרון הבא אותו זיכוי בדיוק ⇒ review. אם ה-300 כבר
נכלל בירידה ל-400, בעל העסק מאשר תזכורת שמקטינה את החוב פי 4.

רכיב: app/integrations/sources.py → `credits_on_doc` (אין בדיקת `doc.gross_agorot`/`amount < gross`) + app/service.py
→ `_fresh_doc`. תיקון מוצע: אותו כלל כמו `net_credits` — זיכוי מקושר כשהיתרה כבר ירדה ⇒ `CreditAmbiguous`
(`credit_after_partial`) ⇒ השהיה לבדיקה.
"""
import pytest

from tests.test_credit_all_sources import _cid, _icount


def _approved_deal(clock):
    svc, m = _icount(clock)
    svc.sync()
    cid = _cid(svc, "icount:deal-3002")
    inv = svc.db.one("SELECT id FROM invoices WHERE external_id='icount:deal-3002'")["id"]
    rid = next(r for r in svc.plan() if svc._reminder(r)["invoice_id"] == inv)
    svc.approve(rid)
    return svc, m, cid, rid


def test_control_no_credit_sends_balance(clock):
    svc, _, cid, rid = _approved_deal(clock)
    svc.dispatch()
    r = svc._reminder(rid)
    assert r["status"] == "sent_dry_run" and r["amount_agorot"] == 40_000


def test_control_sync_holds_same_credit(clock):
    svc, m, cid, _ = _approved_deal(clock)
    m.credit("deal", 3002, 300, links=[("deal", 3002)])
    assert svc.sync().get("review") == 1
    assert svc._customer_block(cid) == "credit_review"


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSS: רענון לפני שליחה מקזז זיכוי על חוב «נסגר חלקית» בלי review")
def test_presend_credit_after_partial_holds_like_sync(clock):
    svc, m, cid, rid = _approved_deal(clock)
    m.credit("deal", 3002, 300, links=[("deal", 3002)])
    svc.dispatch()
    r = svc._reminder(rid)
    assert svc._customer_block(cid) == "credit_review" and r["amount_agorot"] != 10_000
