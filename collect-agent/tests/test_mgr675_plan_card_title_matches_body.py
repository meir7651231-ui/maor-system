"""מנהל 675 — כותרת כרטיסי ההסדר ב-/app/ לא סותרת את הגוף.

הממצא (נתפס ב-e2e החדש `web/e2e/app-plan-corrupt-card.mjs`): הכותרות של `plan_corrupt` ושל `plan_missed` ב-
`web/src/lib/notices.ts` הבטיחו «התזכורות חוזרות לאישורכם» — תמיד. כשללקוח יש השהיה נוספת (מחלוקת / «שילמתי») או
השהיית בעל העסק (ר-6), גוף הכרטיס מהשרת אומר שהתזכורות **לא** חוזרות ⇒ כותרת וגוף סותרים באותו כרטיס.
עכשיו הכותרת אומרת רק מה קרה להסדר; מה קורה לתזכורות — בגוף בלבד (נוסח השרת)."""
import re
from pathlib import Path

import pytest

from app.service import plan_corrupt_text, plan_missed_text

ROOT = Path(__file__).resolve().parents[1]
NOTICES = (ROOT / "web/src/lib/notices.ts").read_text(encoding="utf-8")


def _title(intent: str) -> str:
    m = re.search(rf"^\s*{intent}: \{{[^\n]*?title: '([^']+)'", NOTICES, re.M)
    assert m, intent
    return m.group(1)


@pytest.mark.parametrize("intent", ["plan_corrupt", "plan_missed"])
def test_title_makes_no_promise_about_reminders(intent):
    t = _title(intent)
    assert "תזכורות" not in t and "חוזר" not in t, t


def test_bodies_really_differ_so_title_cannot_promise():
    # הגוף של השרת אומר דברים הפוכים לפי מצב הלקוח — לכן כותרת קבועה לא יכולה להבטיח אף אחד מהם
    assert "חוזרות לאישורכם" in plan_corrupt_text("דנה", "approved")
    held = plan_corrupt_text("דנה", "proposed", still_paused=True)
    assert "לא חוזרות" in held and "חוזרות לאישורכם" not in held
    assert "חוזרות לאישורכם" in plan_missed_text("דנה", 1, 3, 10000, "2026-12-01", 30000)
    held = plan_missed_text("דנה", 1, 3, 10000, "2026-12-01", 30000, still_paused=True)
    assert "לא חוזרות" in held and "חוזרות לאישורכם" not in held


def test_e2e_is_wired_in_ci():
    wf = (ROOT.parent / ".github/workflows/collect-agent.yml").read_text(encoding="utf-8")
    assert "node e2e/app-plan-corrupt-card.mjs" in wf
    src = (ROOT / "web/e2e/app-plan-corrupt-card.mjs").read_text(encoding="utf-8")
    assert "route(" not in src   # בלי יירוט — שרת אמיתי על DB פגום
