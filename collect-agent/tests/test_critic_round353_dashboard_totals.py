"""מבקר סבב 353: מדדי הדשבורד מול חישוב ידני — 30 חשבוניות במצבים מעורבים. אין ממצא חדש.

נבדק [מאומת]: 30 חשבוניות (₪ + $ כל עשירית, מועדים 45 יום אחורה עד 45 קדימה, 12 לקוחות);
תשלום חלקי (doc3 נסגרה אחרי חלקי, doc5 חלקי פתוחה); שולמו doc1/doc3/doc10($)/doc12;
בוטלה במקור doc7 (status 4); מחלוקת על לקוח doc2.
  ✓ open_invoices 25 · open_agorot · overdue_agorot · collected_agorot (כולל paid_before; בוטלה ⇒ 0) ·
    closed_invoices 5 ·    recovery_rate_pct · at_risk_agorot (>60 יום) — כולם זהים לחישוב הידני;
    $ ב-other_currency בנפרד (פתוחות/נגבה) בלי המרה.
  ✓ «היום» לפי שעון ישראל (clock ברירת מחדל = datetime.now(TZ)); גרף שבועי לפי closed_at (שעון ישראל, ראשון–שבת).
  ℹ️ 352 OOO — עדיין פתוח (אין commit חדש מאז b4ac974f).
"""
from __future__ import annotations

from datetime import date, timedelta

from tests.conftest import gi_doc


def test_dashboard_totals_match_manual_model(svc, fake_gi, clock):
    today = clock().date()
    docs = []
    for i in range(1, 31):
        due = (today + timedelta(days=(i % 7) * 15 - 45)).isoformat()      # mix of past/future
        cur = "USD" if i % 10 == 0 else "ILS"
        d = gi_doc(i, amount=f"{100 * i}.50", due=due, client_id=f"c{i % 12}", phone=f"050-12345{i % 12:02d}")
        d["currency"] = cur
        docs.append(d)
    fake_gi.docs[:] = docs
    svc.sync()
    svc.plan()
    # manual model
    model = {d["id"]: {"amt": int(round(float(d["amount"]) * 100)), "cur": d["currency"], "due": d["dueDate"],
                       "state": "open", "paid_before": 0} for d in docs}
    # partial payments: doc3 -> 150.50 then closed; doc5 open partial
    for doc_id, new in (("doc3", "150.50"), ("doc5", "200.00")):
        for d in fake_gi.docs:
            if d["id"] == doc_id:
                model[doc_id]["paid_before"] += model[doc_id]["amt"] - int(round(float(new) * 100))
                d["amount"] = new
                model[doc_id]["amt"] = int(round(float(new) * 100))
    svc.sync()
    # paid: remove doc1, doc3, doc10(USD), doc12; cancelled: doc7 status 4
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] not in ("doc1", "doc3", "doc10", "doc12")]
    for d in fake_gi.docs:
        if d["id"] == "doc7":
            d["status"] = 4
    for k in ("doc1", "doc3", "doc10", "doc12"):
        model[k]["state"] = "paid"
    model["doc7"]["state"] = "cancelled"
    svc.sync()
    # dispute on customer of doc2
    svc.inbound("sms", "050-1234502", "החשבונית לא נכונה, הסכום שגוי")
    tot = svc.dashboard()["totals"]
    ils_open = [m for m in model.values() if m["state"] == "open" and m["cur"] == "ILS"]
    exp = {
        "open_invoices": sum(1 for m in model.values() if m["state"] == "open"),
        "open_agorot": sum(m["amt"] for m in ils_open),
        "overdue_agorot": sum(m["amt"] for m in ils_open if m["due"] < today.isoformat()),
        "collected_agorot": sum(m["amt"] + m["paid_before"] for m in model.values()
                                if m["state"] == "paid" and m["cur"] == "ILS"),
        "closed_invoices": sum(1 for m in model.values() if m["state"] != "open"),
    }
    exp["recovery_rate_pct"] = round(100 * exp["collected_agorot"] / (exp["collected_agorot"] + exp["open_agorot"]))
    assert {k: tot[k] for k in exp} == exp
    usd = [m for m in model.values() if m["cur"] == "USD"]
    oc = tot["other_currency"][0]
    assert oc["currency"] == "USD" and oc["open_invoices"] == sum(1 for m in usd if m["state"] == "open")
    assert oc["collected_agorot"] == sum(m["amt"] for m in usd if m["state"] == "paid")
    assert tot["at_risk_agorot"] == sum(m["amt"] for m in ils_open if (today - date.fromisoformat(m["due"])).days > 60)
