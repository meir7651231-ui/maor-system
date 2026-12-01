"""מבקר סבב 346: תקיפת 541 (FFF) + תוכן התזכורת — שם עסק ארוך, שמות לקוח חריגים, מסנן הניסוח.

נבדק [מאומת]:
  ✓ 541 FFF: «שילמתי 300 דולר ו-200 יורו» / «$300 ו-€200» / «I paid $300 and €200» על חוב שקלי ⇒ 💱 «$300 + €200».
    ℹ️ «…ו-100 שקל» בנוסף ⇒ «חלק (100 ₪)» (הזרים לא מוזכרים — מוקטן, בטוח).
  ✓ שם עסק 40 תווים (התקרה) ⇒ SMS 3 חלקים, הקישור וההסרה שלמים; 8 חשבוניות מאוחדות + שם ארוך ⇒ 128 תווים, 2 חלקים.
  ✓ שם לקוח: מספר / רווחים ⇒ «שלום,»; «ד"ר משה כהן» ⇒ «שלום משה»; «גב' שרה לוי» ⇒ «שרה»; «Mr. John Smith» ⇒ «John».
  🟠 GGG · app/service.py → build_messages (מסנן הניסוח app/compliance.py → LEGAL_BLACKLIST על הנוסח שכולל את שם הלקוח):
    שם לקוח לגיטימי שנתפס ברשימה ⇒ **אין תזכורת בכלל** (block_reason=compliance, בלי SMS ובלי מייל):
    «IKEA ישראל», «NVIDIA Israel» (4+ אותיות גדולות = «pressure»), «עו״ד רחל לוי» (לקוח/ה שהוא/היא עורך/ת דין),
    «משה פרקליט», «רחל עקל» (שמות משפחה), «BDI בע"מ». ואישור ⇒ «הנוסח נחסם… יש לתקן את שם העסק או את הנוסח» —
    מטעה: הבעיה בשם הלקוח, ובעל העסק לא יכול לתקן אותה בנוסח. (רו"ח / «Studio Gold LTD» ⇒ תקין.)
    הצעה: לבדוק את שם הלקוח בנפרד — שם שנתפס ⇒ פנייה בלי שם («שלום,», כמו שם שהוא מספר) או סיבה מפורשת
    «שם הלקוח מכיל…»; ההגנה המקורית (מבקר 3: שם עם «תביעה»/קישור זר לא נשלח ללקוח) נשמרת.
"""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx
from tests.conftest import gi_doc

BLOCKED = ["IKEA ישראל", "NVIDIA Israel", "עו״ד רחל לוי", "משה פרקליט", "רחל עקל"]


def _blocks(svc, fake_gi, names):
    fake_gi.docs[:] = [gi_doc(i + 1, client_id=f"c{i}", name=n, phone=f"050-12345{i:02d}") for i, n in enumerate(names)]
    svc.sync()
    svc.plan()
    rows = svc.db.q("SELECT r.id, c.name FROM reminders r JOIN invoices i ON i.id = r.invoice_id "
                    "JOIN customers c ON c.id = i.customer_id ORDER BY r.id")
    return {r["name"]: svc.preview(r["id"]) for r in rows}


def test_541_two_foreign_flagged():
    r = respond("שילמתי 300 דולר ו-200 יורו", build_ctx({}))
    assert "paid_foreign_currency" in r.tags


def test_ordinary_and_titled_names_get_reminders(svc, fake_gi):
    pvs = _blocks(svc, fake_gi, ["דנה כהן", "ד\"ר משה כהן", "רו\"ח דוד כהן", "Studio Gold LTD", "0521234567"])
    assert all(pv["block_reason"] is None and pv["messages"] for pv in pvs.values())
    sms = {n: [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0] for n, pv in pvs.items()}
    assert len(pvs) == 5 and "שלום משה," in sms["ד\"ר משה כהן"]
    assert sum(": שלום, חשבונית" in s for s in sms.values()) == 1   # השם שהוא מספר ⇒ «שלום,»


@pytest.mark.xfail(strict=True, reason="GGG: שם לקוח לגיטימי במסנן הניסוח ⇒ אין תזכורת, סיבה מטעה")
@pytest.mark.parametrize("name", BLOCKED)
def test_legit_customer_name_not_hard_blocked(svc, fake_gi, name):
    pv = _blocks(svc, fake_gi, [name])[name]
    assert pv["block_reason"] != "compliance" and pv["messages"]
