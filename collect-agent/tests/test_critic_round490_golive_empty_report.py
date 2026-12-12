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


# ── מנהל 745: ZZZZZZZZZ נסגר — ה-xfail הוסר; השער משחרר רק דוח-אובייקט עם PASS אחד לפחות ואפס FAIL / לא-מוכר ──
def _b(tmp_path, rep, raw=None):
    p = tmp_path / "rep.json"
    p.write_text(raw if raw is not None else json.dumps(rep, ensure_ascii=False), "utf-8")
    return _report_blocker(str(p), name="019", want_target=T, how="להריץ את בדיקת החוזה")


@pytest.mark.parametrize("checks", [
    [{"id": "send", "status": "PASS"}],
    [{"id": "send", "status": "PASS"}, {"id": "dlr", "status": "SKIP"}],
    [{"id": "send", "status": "PASS"}, {"id": "shape", "status": "GAP"}],   # GAP לא חסם גם קודם — ללא שינוי
    [{"id": "send", "status": " pass "}],
], ids=["pass", "pass+skip", "pass+gap", "pass-lower-spaces"])
def test_mgr745_report_with_real_pass_still_releases(tmp_path, checks):
    assert _b(tmp_path, {"target": T, "checks": checks}) is None


@pytest.mark.parametrize("status", ["FAIL", "fail", "Fail", " FAIL "])
def test_mgr745_fail_any_case_blocks_even_next_to_pass(tmp_path, status):
    b = _b(tmp_path, {"target": T, "checks": [{"id": "ok", "status": "PASS"}, {"id": "send", "status": status}]})
    assert b and "FAIL" in b and "send" in b and "ok" not in b.split("FAIL")[-1]


@pytest.mark.parametrize("checks", [
    [{"id": "a", "status": "GAP"}],
    [{"id": "a", "status": "GAP"}, {"id": "b", "status": "SKIP"}],
], ids=["gap-only", "gap+skip"])
def test_mgr745_no_real_pass_blocks(tmp_path, checks):
    b = _b(tmp_path, {"target": T, "checks": checks})
    assert b and "לא עברה בפועל" in b and "להריץ את בדיקת החוזה" in b


@pytest.mark.parametrize("bad", [
    {"id": "x", "status": "OK"}, {"id": "x", "status": "PASSED"}, {"id": "x", "status": ""},
    {"id": "x"}, {"id": "x", "status": None}, {"id": "x", "status": True}, {"id": "x", "status": 1},
    "PASS", None, ["PASS"],
], ids=["OK", "PASSED", "empty", "missing", "null", "true", "int", "str-item", "null-item", "list-item"])
def test_mgr745_unknown_status_or_malformed_check_blocks_next_to_pass(tmp_path, bad):
    b = _b(tmp_path, {"target": T, "checks": [{"id": "ok", "status": "PASS"}, bad]})
    assert b and "סטטוס מוכר" in b


@pytest.mark.parametrize("checks", [None, {}, {"send": "PASS"}, "PASS", 3],
                         ids=["null", "dict", "dict-pass", "str", "int"])
def test_mgr745_checks_not_a_list_blocks(tmp_path, checks):
    b = _b(tmp_path, {"target": T, "checks": checks})
    assert b and "אין בדוח אף בדיקה" in b


@pytest.mark.parametrize("raw", ["null", "7", '"x"', "[]", "true"])
def test_mgr745_non_object_json_blocks_without_crash(tmp_path, raw):
    b = _b(tmp_path, None, raw=raw)
    assert b and "מבנה הצפוי" in b


def test_mgr745_wrong_target_message_unchanged_and_wins(tmp_path):
    b = _b(tmp_path, {"target": "mock", "checks": [{"id": "send", "status": "PASS"}]})
    assert b and "לא מול" in b
    assert _b(tmp_path, {"checks": [{"id": "send", "status": "PASS"}]})   # בלי target ⇒ חסם


def test_mgr745_real_send_blockers_keeps_blocking_on_skip_only_reports(tmp_path, monkeypatch):
    """מקצה לקצה דרך השער עצמו: שני דוחות «הכול דולג» ⇒ שני חסמי חוזה ברשימה."""
    from app import config, golive
    gi = tmp_path / "gi.json"
    gi.write_text(json.dumps({"target": "sandbox", "checks": [{"id": "a", "status": "SKIP"}]}), "utf-8")
    sm = tmp_path / "sms.json"
    sm.write_text(json.dumps({"target": T, "checks": []}, ensure_ascii=False), "utf-8")
    out = golive.real_send_blockers(config.Settings(), gi_report=str(gi), sms_report=str(sm))
    assert any(b.startswith("חשבונית ירוקה:") and "לא עברה בפועל" in b for b in out), out
    assert any(b.startswith("019:") and "אין בדוח אף בדיקה" in b for b in out), out
