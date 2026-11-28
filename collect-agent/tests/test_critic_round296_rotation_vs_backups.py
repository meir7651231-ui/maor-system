"""מבקר סבב 296 (🟡, גבי משפט + גבי מנוע): סיבוב מפתח שדלף — הרנבוק אומר להוציא את k1, ושוכח את הגיבויים.

✓ אימות 295 (46250cd8): עלייה עם מפתח חדש ראשון / `python -m app.secret_rotation` מצפינים מחדש את business_secrets
   (כולל סוד-המסירה) ואת סודות ה-TOTP; הוצאת k1 אחריה — כניסה עובדת (295 בלי xfail). שאר שימושי SecretBox: רק
   app/backup.py. ✓ פרסור COLLECT_MASTER_KEYS נכשל סגור עם הודעה: kid כפול, מפתח קצר/לא base64, ריק, בלי kid,
   kid עם רווח. ✓ מנהל 475 (כניסה בסיסמה מכתובת חסומה) — בדיקות הצוות.
[מאומת] גיבויי GBK1 מוצפנים ב-SecretBox (`backup:db`) במפתח שהיה פעיל ביום הגיבוי, ונשמרים עד 30 יום (MAX_AGE_DAYS).
`rotate_secretbox_tokens` לא נוגע בהם (ואין לאפליקציה תיקיית גיבויים). INCIDENT-RUNBOOK §2(ג): «רק כשאין failed — להוציא
את המפתח הישן» ⇒ `verify_backup(גיבוי מאתמול, k2)` = `SecretError: מפתח לא מוכר: k1` — כל 30 הגיבויים לא ניתנים לשחזור,
בדיוק באירוע שבו אולי צריך לשחזר. ולהפך: אם משאירים את k1, הגיבויים שנגנבו עם המפתח נשארים פתוחים לתוקף.
מצופה: הרנבוק מכריע (להצפין מחדש את הגיבויים ל-k2 בכלי, או לשמור k1 offline עד שיפוגו / למחוק אותם), והכלי קיים.
רכיב: legal/INCIDENT-RUNBOOK.md §2 · app/backup.py · app/secret_rotation.py.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.backup import create_backup, verify_backup
from app.secretbox import SecretBox, SecretError, generate_key

RUNBOOK = Path(__file__).resolve().parents[1] / "legal" / "INCIDENT-RUNBOOK.md"


def test_old_backup_unreadable_after_dropping_k1_control(svc, tmp_path):
    k1, k2 = generate_key(), generate_key()
    svc.sync()
    bk = create_backup(svc.db.conn, tmp_path / "b.gbk", SecretBox.from_spec(f"k1:{k1}"))
    assert verify_backup(bk, SecretBox.from_spec(f"k2:{k2},k1:{k1}"))
    with pytest.raises(SecretError):
        verify_backup(bk, SecretBox.from_spec(f"k2:{k2}"))


@pytest.mark.xfail(strict=True, reason="מבקר 296🟡: שלב הסיבוב ברנבוק לא מזכיר את הגיבויים המוצפנים במפתח הישן")
def test_runbook_rotation_step_addresses_backups():
    step = next(line for line in RUNBOOK.read_text(encoding="utf-8").splitlines() if "secret_rotation" in line)
    assert "גיבוי" in step or "gbk" in step.lower(), step
