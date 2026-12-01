"""מנהל 554 (בדיקות, «הבא» 2 מ-553): `./demo.sh --check` מכסה גם הסדר שהוחמץ — לא רק pytest/e2e בדפדפן.
נועל: שרת הבדיקה עולה עם DEMO_CLOCK=1 ו-DEMO_TRIAL_START **קבוע** (לא `${…:-}` שיורש מהסביבה — ניסיון שנגמר באמצע
הזזת השעון ⇒ ריצת הבוקר לא רצה ⇒ ההסדר לא מוחמץ, נמצא בכתיבת השלב), השלב בודק בקרה ביום האחרון של החסד, התראה
אחת בלבד אחרי שתי ריצות, וההזזה מגיעה **אחרי** כניסת העובד ב-TOTP (שתלויה בתאריך הדמו). שרת אינטראקטיבי לא נוגע."""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "demo.sh").read_text(encoding="utf-8")


def test_check_server_has_clock_and_fixed_trial():
    line = next(ln for ln in SRC.splitlines() if ln.startswith("DEMO=1") and '>"$LOG"' in ln)
    assert "DEMO_CLOCK=1" in line and re.search(r"DEMO_TRIAL_START=\d{4}-\d{2}-\d{2} ", line), line


def test_interactive_server_unchanged():
    line = next(ln for ln in SRC.splitlines() if ln.strip().startswith("DEMO=1") and ln.rstrip().endswith("&")
                and '>"$LOG"' not in ln)
    assert "DEMO_CLOCK" not in line and "DEMO_TRIAL_START" not in line, line


def test_missed_step_asserts_control_once_and_order():
    i_totp, i_adv = SRC.index("totp.code_at"), SRC.index("/demo/advance")
    assert i_totp < i_adv, "השעון זז לפני כניסת ה-TOTP"
    blk = SRC[i_adv - 2000:]
    assert 'adv["trial_active"]' in blk
    assert 'pm["status"] == "approved" and not missed_notes()' in blk          # בקרה: היום האחרון של החסד
    assert 'pm["status"] == "missed"' in blk and "len(mn) == 1" in blk          # הוחמץ + התראה אחת
    assert blk.count('post("/plan", {}, AUTH)') >= 3                            # כולל ריצה שנייה באותו יום
