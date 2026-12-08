"""מבקר סבב 447 · בקרות — CCCCCCCC ✓ (מנהל 691: מגן e2e ברשימת-היתר — רק `import { execFileSync } from
'node:child_process';` מותר) ודומיין ייבוא CSV ללקוח מסומן ר-6: סימון «נפטר/ה» עובר ללקוח החדש כשהטלפון משתנה
בייבוא חוזר (כולל חשבונית חדשה באותו קובץ), ואין תזכורת. EEEEEEEE עדיין פתוח (`test_critic_round446_now_or_ever.py`).
"""
import re
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

H = "מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון\n"
SRC = (Path(__file__).resolve().parents[1] / "web" / "tests" / "e2e-procs.check.ts").read_text(encoding="utf-8")
BLOCK = SRC[SRC.index("const DIRECT_SPAWN"):SRC.index("].join('|')")]
GUARD = re.compile("|".join(re.findall(r"String\.raw`([^`]*)`", BLOCK)))


def test_control_guard_allowlist():
    assert not GUARD.search("import { execFileSync } from 'node:child_process';")
    for line in ("import { execFile } from 'node:child_process';", "} from 'node:child_process';",
                 "const p = execFile('npx', ['vite', 'preview']);"):
        assert GUARD.search(line), line


def test_control_owner_hold_follows_phone_change(svc, clock):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat(), source_system="csv")
    svc.import_csv((H + "5001,דנה,050-1234567,1200,01/10/2026\n").encode())
    svc.set_hold(1, "deceased", "המשפחה הודיעה — לא לפנות")
    svc.import_csv((H + "5001,דנה,052-9999999,1200,01/10/2026\n5002,דנה,052-9999999,300,01/10/2026\n").encode())
    owners = {r["customer_id"] for r in svc.db.q("SELECT customer_id FROM invoices")}
    assert all(svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (c,))["paused_reason"] == "deceased"
               for c in owners)
    assert svc.plan() == []
