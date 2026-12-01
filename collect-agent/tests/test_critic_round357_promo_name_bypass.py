"""מבקר סבב 357: תקיפת מנהל 556 (RRR — שם עסק לגיטימי עם «חדש»/«מבצע»/«הנחה»/FREE).

נבדק [מאומת]:
  ✓ 556: «דור חדש בע"מ», «בית חדש שיפוצים», «מבצע אריזות», «הנחה פלוס», «FREE Spirit», «חדש בעיר», «מבצע שמש»,
    «סטודיו חדש», «IKEA ישראל» ⇒ מתקבלים. ההגנה נשמרת עם ספרה/«!»/מילת קריאה: «מבצע! 50% הנחה», «חדש!!! מבצע»,
    «קופון 20%», «50% הנחה», «חינם! מבצע», «SALE 50%», «מבצע: 1+1», «הירשמו עכשיו», «הנחה של 30 אחוז»,
    «קופונים בע"מ» ⇒ נחסמים.
  🟡 SSS (רגרסיה מ-556) · app/settings_api.py → _name / app/compliance.py (ההגנה הממוקדת על שם-הצעה): צירוף של שתי
    מילות פרסום בלי ספרה/«!» עובר כשם העסק — «מבצע הנחה», «מבצע - הנחה», «הנחה מיוחדת», «מבצע מיוחד», «מבצע חדש»,
    «חדש ומבצע», «מבצעי סוף שנה», «קנו עכשיו». שם העסק פותח כל SMS ⇒ «מבצע הנחה: שלום דנה, חשבונית 1001…» = תזכורת
    שנראית כפרסומת (חוק התקשורת §30א). לפני 556 כולם נחסמו.
"""
from __future__ import annotations

import pytest


def _ok(svc, name):
    try:
        svc.update_settings({"business_name": name}, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


@pytest.mark.parametrize("name", ["דור חדש בע\"מ", "מבצע אריזות", "הנחה פלוס", "FREE Spirit", "סטודיו חדש"])
def test_556_legit_accepted(svc, name):
    assert _ok(svc, name)


@pytest.mark.parametrize("name", ["מבצע! 50% הנחה", "חדש!!! מבצע", "קופון 20%", "SALE 50%", "הירשמו עכשיו"])
def test_556_promo_still_blocked(svc, name):
    assert not _ok(svc, name)


@pytest.mark.xfail(strict=True, reason="SSS: שתי מילות פרסום בלי ספרה/«!» עוברות כשם העסק (רגרסיה מ-556)")
@pytest.mark.parametrize("name", ["מבצע הנחה", "הנחה מיוחדת", "מבצע מיוחד", "מבצע חדש", "חדש ומבצע", "קנו עכשיו"])
def test_promo_phrase_name_blocked(svc, name):
    assert not _ok(svc, name)


# ── 🟡 TTT (רגרסיה מ-555) · web/e2e/ui-messages.mjs:78 — אחרי QQQ (טוקן ההסרה מוסווה ב-drafts.body אחרי שליחה) המסע
#   משווה `sA.body === edited`; הגוף השמור הוא «…/u/[redacted] תודה רבה!» ⇒ «השרת: {…}» — המסע נכשל 2/2 (נכשל גם לבד).
#   צריך להשוות לגוף עם הסוואה / ליומן היוצאים. מסע מ-20 אדום על collect-agent.
@pytest.mark.xfail(strict=True, reason="TTT: e2e/ui-messages משווה גוף טיוטה שנשלחה לנוסח הגלוי (אחרי 555 מוסווה)")
def test_ui_messages_e2e_tolerates_redacted_draft():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "web" / "e2e" / "ui-messages.mjs").read_text(encoding="utf-8")
    assert "sA.body === edited" not in src
