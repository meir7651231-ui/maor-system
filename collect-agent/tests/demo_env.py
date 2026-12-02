"""מנהל 558 — סביבה מבודדת לבדיקות שמריצות את demo.sh האמיתי מתוך העץ.

בלי זה demo.sh משתמש ב-`collect-agent/.venv` של המפתח: בונה אותו מחדש (`rm -rf .venv`) כשהוא שבור/ישן,
מתקין בו תלויות (רשת!), או מתנגש בו בין רסיסי pytest מקבילים. `DEMO_NO_VENV=1` ⇒ demo.sh לא נוגע ב-.venv,
ו-python3 = המפרש של pytest (תיקייתו ראשונה ב-PATH, אלא אם הבדיקה בנתה PATH משלה).
"""
import os
import sys


def isolated_demo_env(env, *, keep_path=False):
    out = {**env, "DEMO_NO_VENV": "1"}
    if not keep_path:
        out["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    return out
