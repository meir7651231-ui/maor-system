"""מבקר סבב 387: הודעות נכנסות — קלט קיצוני ומענה אוטומטי. אין ממצא חדש.

נבדק [מאומת]:
  ✓ 598: JSON מקונן עמוק (RecursionError) ⇒ 400 ב-webhooks וב-orbit, `_BAD_JSON` ב-11 נקודות פענוח.
  ✓ «אני מחוץ למשרד עד 10.12. אחזור אליכם» ⇒ unknown בלי הסלמה ובלי הבטחה (`_ABSENT_UNTIL` מסנן את התאריך).
  ✓ SMS ריק / רק אימוג׳י / 20K תווים ⇒ כרטיס needs_owner, בלי שליחה אוטומטית, בלי 500.
  ✓ «שילמתי» עטוף ב-RLO/PDF ⇒ paid_claim — תווי bidi מנוקים לפני הזיהוי (`conversation._INVIS`).
  ✓ טלפון משותף: מי שקיבל את ההודעה האחרונה; אף אחד ⇒ ללא שיוך + כרטיס (סבבים 26–27, 392).
  ℹ️ מענה אוטומטי של ארגון («קיבלנו את פנייתך בנושא התשלום, נחזור אליך עד 15.12») ⇒ callback + טיוטת «נחזור אליכם
    בטלפון» לאישור בעל העסק. אין שליחה בלי אישור ⇒ לא ממצא; אין זיהוי Auto-Submitted (EmailIn בלי כותרות).
"""
from __future__ import annotations

import pytest


@pytest.fixture
def cust(svc, fake_gi):
    svc.sync()
    for i in svc.plan():
        svc.approve(i)
    svc.dispatch()
    return svc.db.one("SELECT * FROM customers WHERE phone IS NOT NULL AND last_sent_at IS NOT NULL")


def test_out_of_office_is_not_a_promise(svc, cust):
    r = svc.inbound("sms", cust["phone"], "אני מחוץ למשרד עד 10.12. אחזור אליכם בהקדם.")
    assert r["intent"] == "unknown" and not r["plan_id"]
    c = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cust["id"],))
    assert not (c["paused_reason"] or "").startswith("promise")


@pytest.mark.parametrize("text", ["", "😀😀😀", "א" * 20000])
def test_odd_bodies_go_to_owner(svc, cust, text):
    r = svc.inbound("sms", cust["phone"], text)
    assert r["escalate"] and r["auto_reply"] is None


def test_rlo_wrapped_paid_claim_detected(svc, cust):
    r = svc.inbound("sms", cust["phone"], "שילמתי")
    assert r["intent"] == "paid_claim"
