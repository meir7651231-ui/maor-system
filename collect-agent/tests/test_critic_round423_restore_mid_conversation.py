"""מבקר סבב 423 · בסיס `e796e9cf`.

אימות: BBBBBBB/CCCCCCC/DDDDDDD/EEEEEEE (סבב 422) — עדיין פתוחים (5 xfail).
✓ דומיין · שחזור גיבוי באמצע שיחה (עם OPTOUT_LEDGER): גיבוי ⇒ הלקוחה כותבת ⇒ שחזור ⇒ שחרור עצירה ⇒ plan למחרת.
מצוקה/קטין/פטירה/«שילמתי»/עורך דין/«הסר»/«לא המספר של דנה» ⇒ ההשהיה/ההסרה חוזרת מהיומן (מנהל 466/467), אין
תזכורת (בקרה).

FFFFFFF 🟠 [בעלים: backend] · `app/backup.py` → `restore_backup` / `app/restore_guard.py` → `holds_apply`: ההודעה
הנכנסת והכרטיס לבעלים שנוצרו אחרי הגיבוי **נמחקים** — «אני במצוקה» / «אני בן 15» / «הוא נפטר» ⇒ אחרי השחזור
`messages` נכנסות = 0, `urgent: 0`, `needs_owner: 0`. ההשהיה חוזרת מהיומן, אבל בלי כרטיס: הלקוחה מושהית לתמיד
ואף אחד לא מטפל בפנייה הרגישה (ר-6), בזמן שהמייל הדחוף כבר יצא לבעלים. הצעה: השהיה שהוחלה מהיומן ⇒ כרטיס
needs_owner «פנייה מ-<תאריך> אבדה בשחזור — בדקו» (בלי ציטוט ההודעה), ומניין בהודעת העצירה.

GGGGGGG 🟡 [בעלים: backend] · `app/service.py` → השהיית הבטחה אוטומטית ממנוע השיחה (`paused_reason='promise:until=…'`)
לא נכתבת ל-`_ledger_hold` (467 כיסה רק «אישור הבטחה» ע״י הבעלים): «אשלם ב-20 לחודש» ⇒ שחזור ⇒ ההשהיה נעלמת ⇒
תזכורת נבנית ללקוחה **לפני** המועד שהבטיחה (ℹ️ שנרשם ב-289 ולא נסגר). הצעה: `_ledger_hold(pause=…)` גם בהשהיה
האוטומטית.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app import restore_guard
from app.backup import create_backup, restore_backup
from app.db import DB
from app.morning import _summary
from app.secretbox import SecretBox, generate_key
from app.service import CollectService


def _restored_after(svc, clock, tmp_path, text):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(),
                    optout_ledger=str(tmp_path / "optout.ledger"))
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    svc.inbound("sms", "050-1234567", text)
    s2 = CollectService(svc.s, DB(str(restore_backup(bk, tmp_path / "r.db", box, ledger=svc.s.optout_ledger))),
                        gi=svc.gi, clock=clock)
    restore_guard.release(s2.db, actor="owner", note="בדקתי הסרות", at=clock().isoformat())
    clock.now += timedelta(days=1)
    s2.sync()
    s2.plan()
    return s2


def _reminders_to_1(s):
    return s.db.q("SELECT r.id FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=1")


@pytest.mark.parametrize("text", ["אני במצוקה", "אני בן 15", "הוא נפטר", "שילמתי אתמול", "עורך הדין שלי יפנה אליכם",
                                  "הסר", "זה לא המספר של דנה"])
def test_holds_survive_restore_control(svc, clock, tmp_path, text):
    s2 = _restored_after(svc, clock, tmp_path, text)
    r = s2.db.one("SELECT paused_reason, opted_out FROM customers WHERE id=1")
    assert (r["paused_reason"] or r["opted_out"]) and not _reminders_to_1(s2)


@pytest.mark.parametrize("text", ["אני במצוקה", "אני בן 15", "הוא נפטר"])
@pytest.mark.xfail(strict=True, reason="FFFFFFF — הכרטיס הרגיש נמחק בשחזור, ההשהיה נשארת בלי מטפל")
def test_sensitive_card_survives_restore(svc, clock, tmp_path, text):
    s2 = _restored_after(svc, clock, tmp_path, text)
    s = _summary(s2)
    assert s["needs_owner"] + s["urgent"] + s["replies_to_approve"] >= 1


@pytest.mark.xfail(strict=True, reason="GGGGGGG — השהיית הבטחה אוטומטית לא ביומן, נמחקת בשחזור")
def test_auto_promise_survives_restore(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, "אשלם ב-20 לחודש")
    assert not _reminders_to_1(s2)
