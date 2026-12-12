"""מנהל 746: שער העלייה לשליחה אמיתית בודק **אילו** בדיקות חוזה עברו ו**מתי** הדוח רץ.

הבאג (ℹ️ של 745): PASS יחיד על בדיקה שולית שחרר את השער גם כשבדיקת הליבה (שליחה ל-019 / חיפוש מסמכים
בחשבונית ירוקה) דולגה, חסרה או יצאה GAP; ודוח מלפני חצי שנה שחרר כמו דוח מהבוקר, אף שספק יכול לשנות
API בינתיים. מעכשיו: כל בדיקת-חובה מופיעה בדוח וכל המופעים שלה PASS, ולדוח תוקף של 30 יום.
"""
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app import config, golive
from app.golive import REQUIRED_019_CHECKS, REQUIRED_GI_CHECKS, _report_blocker

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 10, 12, 0, 0)
T = "019 האמיתי"
FMT = "%Y-%m-%d %H:%M:%S"
NOW_S = NOW.strftime(FMT)


def _b(tmp_path, checks, *, started=NOW_S, required=("send", "dlr"), max_age=30, extra=None):
    rep = {"target": T, "checks": checks, **(extra or {})}
    if started is not None:
        rep["started"] = started
    p = tmp_path / "rep.json"
    p.write_text(json.dumps(rep, ensure_ascii=False), "utf-8")
    return _report_blocker(str(p), name="019", want_target=T, how="להריץ שוב", required=required,
                           max_age_days=max_age, now=NOW)


def _ok(*ids):
    return [{"id": i, "status": "PASS"} for i in ids]


def test_all_required_pass_and_fresh_releases(tmp_path):
    assert _b(tmp_path, _ok("send", "dlr") + [{"id": "x", "status": "GAP"}, {"id": "y", "status": "SKIP"}]) is None


@pytest.mark.parametrize("checks", [
    _ok("marginal"),                                                    # הבאג המקורי: PASS שולי בלבד
    _ok("marginal", "send"),                                            # חובה אחת חסרה
    _ok("marginal", "send") + [{"id": "dlr", "status": "SKIP"}],
    _ok("marginal", "send") + [{"id": "dlr", "status": "GAP"}],
    _ok("send", "dlr") + [{"id": "dlr", "status": "SKIP"}],             # מזהה כפול: מופע אחד לא עבר
    _ok("send") + [{"id": " dlr", "status": "PASS"}],                   # מזהה דומה אינו המזהה
    _ok("send") + [{"id": "DLR", "status": "PASS"}],
    _ok("send") + [{"status": "PASS"}],                                 # בלי מזהה
], ids=["marginal-only", "missing", "skip", "gap", "dup-skip", "space-id", "case-id", "no-id"])
def test_required_check_not_passed_blocks(tmp_path, checks):
    b = _b(tmp_path, checks)
    assert b and "בדיקות חובה" in b and "dlr" in b and "להריץ שוב" in b, b


def test_blocker_names_only_the_missing_required(tmp_path):
    b = _b(tmp_path, _ok("send", "other"))
    assert b and "dlr" in b and "send" not in b.split("בדיקות חובה")[1]


def test_required_fail_still_reported_as_fail(tmp_path):
    b = _b(tmp_path, _ok("send") + [{"id": "dlr", "status": "FAIL"}])
    assert b and "FAIL" in b and "dlr" in b


def test_no_required_keeps_745_behaviour(tmp_path):
    assert _b(tmp_path, _ok("marginal"), required=(), max_age=None, started=None) is None


# ── תוקף הדוח ──
@pytest.mark.parametrize("days,blocked", [(0, False), (29, False), (30, False), (31, True), (200, True)])
def test_report_age(tmp_path, days, blocked):
    b = _b(tmp_path, _ok("send", "dlr"), started=(NOW - timedelta(days=days)).strftime(FMT))
    assert bool(b) is blocked, b
    if blocked:
        assert "ישן מדי" in b and str(days) in b and "להריץ שוב" in b


@pytest.mark.parametrize("started", [None, "", "אתמול", "2026-12-10", "2026-13-45 10:00:00", 1765368000,
                                     ["2026-12-10 10:00:00"], "2026-12-10T10:00:00Z"])
def test_report_without_readable_started_blocks(tmp_path, started):
    extra = {} if started is None else {"started": started}
    b = _b(tmp_path, _ok("send", "dlr"), started=None, extra=extra)
    assert b and "started" in b, b


def test_report_from_the_future_blocks_but_clock_slack_allowed(tmp_path):
    assert _b(tmp_path, _ok("send", "dlr"), started=(NOW + timedelta(hours=20)).strftime(FMT)) is None
    b = _b(tmp_path, _ok("send", "dlr"), started=(NOW + timedelta(days=3)).strftime(FMT))
    assert b and "בעתיד" in b


def test_age_not_checked_when_structure_is_bad(tmp_path):
    """סדר החסמים: מבנה / FAIL קודמים לתוקף — ההודעה מצביעה על הבעיה האמיתית."""
    b = _b(tmp_path, _ok("send") + [{"id": "dlr", "status": "FAIL"}], started="2020-01-01 00:00:00")
    assert b and "FAIL" in b and "ישן" not in b


# ── מקצה לקצה דרך real_send_blockers ──
def _write(tmp_path, name, target, ids, started):
    p = tmp_path / name
    # מנהל 761: השער דורש גם טביעת קוד זהה לקוד שעל הדיסק
    from app import codemark
    code = codemark.code_mark("gi" if target == "sandbox" else "019")
    p.write_text(json.dumps({"target": target, "started": started, "code": code, "checks": _ok(*ids)},
                            ensure_ascii=False), "utf-8")
    return str(p)


def _contract_blockers(tmp_path, gi_ids, sms_ids, started=NOW_S):
    out = golive.real_send_blockers(
        config.Settings(), now=NOW,
        gi_report=_write(tmp_path, "gi.json", "sandbox", gi_ids, started),
        sms_report=_write(tmp_path, "sms.json", "019 האמיתי — /api/test", sms_ids, started))
    return [b for b in out if "דוח" in b or "בדיקות חובה" in b]


def test_gate_releases_contract_blockers_only_on_full_fresh_reports(tmp_path):
    assert _contract_blockers(tmp_path, REQUIRED_GI_CHECKS, REQUIRED_019_CHECKS) == []


def test_gate_blocks_marginal_pass_and_stale_reports(tmp_path):
    out = _contract_blockers(tmp_path, ("me",), ("real_bad_token",))
    assert len(out) == 2 and "token_ok" in out[0] and "real_test_ok" in out[1], out
    assert "real_bad_token" not in out[1].split("בדיקות חובה")[1]
    old = (NOW - timedelta(days=180)).strftime(FMT)
    out = _contract_blockers(tmp_path, REQUIRED_GI_CHECKS, REQUIRED_019_CHECKS, started=old)
    assert len(out) == 2 and all("ישן מדי" in b for b in out), out
    for b in out:
        assert golive.blocker_owner(b)[0] == "מאיר"


# ── מגני מקור: מזהי החובה קיימים בסקריפטים, והסקריפטים כותבים started ──
def _ids(script):
    src = (ROOT / "scripts" / script).read_text("utf-8")
    return set(re.findall(r'@check\("([a-z_0-9]+)"', src)) | set(re.findall(r'\(\("?([a-z_]+)", "', src)) | \
        set(re.findall(r'\("(real_[a-z_]+)"', src))


def test_required_ids_exist_in_the_scripts():
    assert set(REQUIRED_GI_CHECKS) <= _ids("gi_contract_check.py")
    assert set(REQUIRED_019_CHECKS) <= _ids("sms019_contract_check.py")


def test_scripts_emit_started_that_the_gate_parses():
    import importlib.util
    import sys
    for name in ("sms019_contract_check", "gi_contract_check"):
        spec = importlib.util.spec_from_file_location(f"_m746_{name}", ROOT / "scripts" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        rep = mod.Report("x") if name.startswith("sms") else mod.Report("x", started=__import__("time").strftime(FMT))
        assert golive._parse_started(rep.started) is not None, name


def test_real_019_run_report_shape_satisfies_gate_ids(tmp_path):
    """דוח mock של 019 מכיל started; הוא נחסם על היעד (mock), לא על מבנה."""
    import subprocess
    import sys
    out = tmp_path / "r.json"
    r = subprocess.run([sys.executable,  # noqa: S603 — סקריפט מהריפו, בלי קלט חיצוני
                        str(ROOT / "scripts" / "sms019_contract_check.py"), "--json", str(out)],
                       capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode == 0, r.stdout[-500:] + r.stderr[-500:]
    rep = json.loads(out.read_text("utf-8"))
    assert golive._parse_started(rep["started"]) is not None
    b = _report_blocker(str(out), name="019", want_target=T, how="x", required=REQUIRED_019_CHECKS,
                        max_age_days=30)
    assert b and "לא מול" in b
