"""מבקר סבב 371: תקיפת מנהל 576 (JJJJ + KKKK) + ייצוא הלקוח כשמי שענה הוא זר («מספר שגוי»).

נבדק [מאומת]:
  ✓ 576 JJJJ: worktree אמיתי — `bad:collect-agent` + `good:claude/y` ⇒ rc=1 (בדיקה אחת, נעצר על bad);
    good-then-bad ⇒ rc=1 (2 בדיקות); good בלבד ⇒ rc=0; אין worktree זמני שנשאר.
  ✓ 576 KKKK: `conversations` בייצוא העסקי (state/offered_plan/pause_until) ובייצוא הלקוח (רק השורה שלו);
    התממה (_purge_rows) מאפסת offered_plan.
  🟡 LLLL · app/service.py → customer_data_export (שורת `conversation` מ-576 + הודעות נכנסות לפני «מספר שגוי»):
    זר במספר של דנה שאל «אפשר בשלושה תשלומים?» ⇒ הוצע הסדר 3×400 ₪ ⇒ אחר כך ענה «זה מספר שגוי». בייצוא העיון של דנה:
    `conversation.offered_plan` = ההסדר שהוצע **לזר**, state=opted_out (פעולה של הזר), וההודעה «אפשר בשלושה תשלומים?»
    בתוכן מלא — בעוד שטיוטת התשובה לזר מוחרגת ו«מספר שגוי» מוצג בלי תוכן (critic 164: התכתבות עם זר = מידע על
    צד שלישי, לא על הלקוח). (ההודעה הנכנסת המוקדמת — קיים לפני 576; שורת השיחה — חדש ב-576.)
"""
from __future__ import annotations

import pytest


def _stranger(svc):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אפשר בשלושה תשלומים?")
    svc.inbound("sms", "050-1234567", "זה מספר שגוי, אני לא דנה")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    return svc.customer_data_export(cid)


def test_576_promise_in_customer_export(svc, fake_gi):
    svc.sync()
    for r in svc.plan():
        svc.approve(r, confirm_open=True)
    svc.dispatch()
    svc.inbound("sms", "050-1234567", "אשלם ב-20 לחודש")
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    conv = svc.customer_data_export(cid)["conversation"]
    assert conv["state"] == "promised" and conv["pause_until"]
    assert "customer_id" not in conv
    assert svc.business_export()["conversations"]


def test_stranger_drafts_excluded(svc, fake_gi):
    assert _stranger(svc)["drafts"] == []


@pytest.mark.xfail(strict=True, reason="LLLL: ההסדר שהוצע לזר מופיע בשורת השיחה בייצוא של הלקוחה")
def test_stranger_plan_not_in_customer_conversation(svc, fake_gi):
    conv = _stranger(svc)["conversation"]
    assert conv is None or conv["offered_plan"] is None


@pytest.mark.xfail(strict=True, reason="LLLL: הודעת הזר לפני «מספר שגוי» מיוצאת בתוכן מלא")
def test_stranger_earlier_message_content_withheld(svc, fake_gi):
    assert not any("שלושה תשלומים" in (m.get("body") or "") for m in _stranger(svc)["messages"])
