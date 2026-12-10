"""מבקר 492 · BBBBBBBBBB: יומן השלילות מוגדר אבל הקובץ חסר ⇒ השחזור שותק, כאילו לא היו שלילות מאז הגיבוי.

`restore_guard.revocation_path` נגזר אוטומטית מ-`OPTOUT_LEDGER` (`<optout>.revocations`) או מ-`REVOCATION_LEDGER`.
`revocations_read` מחזיר [] כשהקובץ לא קיים ⇒ `restore_backup` מעביר dict של אפסים ⇒ `mark_restored` לא כותב
שום אזהרה (בלי יומן בכלל — יש «⚠️ אין יומן שלילות … בדקו ידנית»), וה-CLI מדפיס «0 השבתות … הוחזרו» ב-stdout.
שחזור בשרת חדש שאליו הועתק רק יומן ההסרות, או נתיב שגוי ⇒ עובדות שהושבתו חוזרות, השהיות קטין/פטירה/מחלוקת
ועצירות משפטיות נמחקות, וכרטיס העצירה לא אומר לבדוק. יומן ההסרות באותו מצב כן מזהיר (0 שורות ⇒ «⚠️ אין יומן»).
מצופה: נתיב מוגדר שהקובץ בו חסר ⇒ אזהרה מפורשת בכרטיס העצירה (כמו בלי יומן), לא שקט.
"""
from __future__ import annotations

import pytest

from app.backup import create_backup, restore_backup
from app.db import DB
from app.secretbox import SecretBox, generate_key


def _restore_card(svc, tmp_path, env):
    box = SecretBox.from_spec(f"k1:{generate_key()}")
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", box)
    out = DB(str(restore_backup(bk, tmp_path / "r.db", box, env=env, ledger="")))
    return " ".join(r["body"] for r in out.q("SELECT body FROM messages WHERE needs_owner=1"))


def test_no_ledger_configured_warns_control(svc, tmp_path):
    assert "REVOCATION_LEDGER" in _restore_card(svc, tmp_path, {})


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBB: יומן שלילות מוגדר שקובצו חסר — השחזור לא מזהיר")
def test_configured_but_missing_revocation_ledger_warns(svc, tmp_path):
    env = {"REVOCATION_LEDGER": str(tmp_path / "missing.revocations")}   # הקובץ לא הועתק לשרת החדש
    assert "REVOCATION_LEDGER" in _restore_card(svc, tmp_path, env)
