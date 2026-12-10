"""מבקר 490 · ZZZZZZZZZ: שער העלייה לשליחה אמיתית מקבל דוח-חוזה ריק כ«עבר».

`golive._report_blocker` חוסם רק כשיש בדוח בדיקה בסטטוס «FAIL» מדויק. דוח בלי `checks`, עם רשימה ריקה,
שכל הבדיקות בו SKIP (הסקריפט מדלג «רק מול mock»), או עם «fail» באותיות קטנות ⇒ None ⇒ אין חסם ⇒
`real_send_blockers` מאשר שליחה אמיתית בלי שאף בדיקת חוזה מול 019 / חשבונית ירוקה עברה בפועל (fail-open).
דוח שהוא JSON תקין אך לא אובייקט (רשימה) ⇒ AttributeError שמפיל את `python -m app.golive` במקום חסם.
מצופה: רק דוח עם בדיקה אחת לפחות ב-PASS ואפס FAIL (בכל רישיות) משחרר; כל השאר — חסם עם הסבר.
"""
import json

import pytest

from app.golive import _report_blocker

T = "019 האמיתי"


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZ: דוח-חוזה ריק / SKIP בלבד משחרר את שער העלייה")
@pytest.mark.parametrize("rep", [
    {"target": T},
    {"target": T, "checks": []},
    {"target": T, "checks": [{"id": "send", "status": "SKIP"}, {"id": "dlr", "status": "SKIP"}]},
    {"target": T, "checks": [{"id": "send", "status": "fail"}]},
    [{"target": T}],
], ids=["no-checks", "empty-checks", "all-skip", "lowercase-fail", "not-object"])
def test_report_without_passing_checks_blocks(tmp_path, rep):
    p = tmp_path / "rep.json"
    p.write_text(json.dumps(rep, ensure_ascii=False), "utf-8")
    try:
        b = _report_blocker(str(p), name="019", want_target=T, how="להריץ את בדיקת החוזה")
    except AttributeError:
        b = None   # קריסת ה-CLI — גם היא לא חסם
    assert b, rep
