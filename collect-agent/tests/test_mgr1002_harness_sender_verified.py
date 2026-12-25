"""מנהל 1002 · CI אדום מאז 33af809a (R5/H3 — «שם השולח ב-SMS אומת», ברירת מחדל: לא מאומת ⇒ אין SMS).

`python -m evals.sequences` (צעד CI) בונה שירות משלו בלי `SMS_SENDER_VERIFIED` ⇒ אישור פריסה לא שלח את ההצעה ⇒
71 רצפים נכשלו («plan_status proposed≠approved»). pytest נשאר ירוק כי conftest פותח את השער לכל בדיקה — לכן
הבדיקות כאן מסומנות `sender_unverified` (הכלל האמיתי, כמו בצעד ה-CI). אותו דבר ל-`scripts/demo_dry_run.py`
(README), שנפל גם על שער הבטא (REAL_DATA_ALLOWED) ושער אישור הרשימה (OPEN_REVIEW).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.sender_unverified
def test_sequence_harness_approves_plan_under_real_sender_rule():
    from evals.sequences import run_seq
    line = (ROOT / "evals/seq/regress-mgr256.jsonl").read_text(encoding="utf-8").splitlines()[0]
    assert run_seq(json.loads(line)) == []


@pytest.mark.parametrize("rel", ["evals/sequences.py", "evals/flows.py", "evals/csv_flows.py",
                                 "scripts/demo_dry_run.py"])
def test_harness_settings_mark_sender_verified(rel):
    assert '"SMS_SENDER_VERIFIED": "1"' in (ROOT / rel).read_text(encoding="utf-8")


def test_demo_dry_run_script_exits_zero():
    r = subprocess.run([sys.executable, "-I", "scripts/demo_dry_run.py"], cwd=ROOT, capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    assert "בעל העסק מאשר פריסה" in r.stdout and "outbox" in r.stdout
