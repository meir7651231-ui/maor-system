"""מנהל 761 (ℹ️ של 746): דוח חוזה קשור לקוד שעליו רץ.

הבעיה: דוח נקי מול ה-sandbox שחרר את השער גם אחרי שה-client שונה — הקוד החדש לא נבדק מול הספק.
התיקון: הסקריפטים כותבים `code` (טביעת קובצי החיבור, app/codemark.py) ו-`commit` (לקריאה); השער משווה `code`.
"""
import ast
import importlib.util
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from app import codemark, config, golive
from app.golive import REQUIRED_019_CHECKS, REQUIRED_GI_CHECKS, _report_blocker

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 11, 9, 0, 0)
NOW_S = NOW.strftime("%Y-%m-%d %H:%M:%S")
HOW = "מריצים שוב"


def _tree(tmp_path: Path) -> Path:
    """העתק של קובצי החיבור בלבד — כדי לשנות אותם בלי לגעת במאגר."""
    for rels in codemark.CONTRACT_CODE.values():
        for rel in rels:
            dst = tmp_path / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dst)
    return tmp_path


def _b(tmp_path, *, mark, extra=None, name="r.json"):
    rep = {"target": "sandbox", "started": NOW_S, "checks": [{"id": "a", "status": "PASS"}]}
    rep.update(extra or {})
    p = tmp_path / name
    p.write_text(json.dumps(rep, ensure_ascii=False), "utf-8")
    return _report_blocker(str(p), name="חשבונית ירוקה", want_target="sandbox", how=HOW, code_mark=mark)


# ── הטביעה ──
@pytest.mark.parametrize("kind", ["gi", "019"])
def test_mark_is_stable_hex_and_differs_between_kinds(kind):
    m = codemark.code_mark(kind)
    assert len(m) == 64 and int(m, 16) >= 0
    assert m == codemark.code_mark(kind)
    assert codemark.code_mark("gi") != codemark.code_mark("019")


@pytest.mark.parametrize("kind", ["gi", "019"])
def test_mark_changes_when_any_listed_file_changes(tmp_path, kind):
    root = _tree(tmp_path)
    for rel in codemark.CONTRACT_CODE[kind]:
        before = codemark.code_mark(kind, root)
        with (root / rel).open("ab") as f:
            f.write(b"\n# x\n")
        assert codemark.code_mark(kind, root) != before, rel


def test_mark_ignores_unlisted_files_and_line_endings(tmp_path):
    root = _tree(tmp_path)
    before = codemark.code_mark("gi", root)
    (root / "app" / "other.py").write_text("x = 1\n")
    (root / "STATUS.md").write_text("מסמך")
    assert codemark.code_mark("gi", root) == before
    f = root / "app/greeninvoice.py"
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
    assert codemark.code_mark("gi", root) == before


def test_flipping_the_golive_switch_keeps_the_019_mark(tmp_path):
    """הופכים את CONTRACT_VERIFIED_019 *אחרי* דוח נקי; ההיפוך לא פוסל את הדוח שהתיר אותו."""
    root = _tree(tmp_path)
    before = codemark.code_mark("019", root)
    f = root / "app/integrations/sms.py"
    src = f.read_text("utf-8")
    assert "\nCONTRACT_VERIFIED_019 = False\n" in src       # מגן מקור: המתג בשורה משלו
    f.write_text(src.replace("\nCONTRACT_VERIFIED_019 = False\n", "\nCONTRACT_VERIFIED_019 = True\n"), "utf-8")
    assert codemark.code_mark("019", root) == before
    f.write_text(f.read_text("utf-8").replace("class Sms019", "class Sms019x"), "utf-8")
    assert codemark.code_mark("019", root) != before         # שינוי אמיתי באותו קובץ עדיין נתפס


def test_moving_content_between_files_changes_the_mark(tmp_path):
    root = _tree(tmp_path)
    before = codemark.code_mark("gi", root)
    a, b = root / "app/greeninvoice.py", root / "app/integrations/base.py"
    da, db_ = a.read_bytes(), b.read_bytes()
    a.write_bytes(da + db_[:10])
    b.write_bytes(db_[10:])
    assert codemark.code_mark("gi", root) != before


def test_missing_or_unreadable_file_gives_empty_mark(tmp_path):
    root = _tree(tmp_path)
    (root / "app/greeninvoice.py").unlink()
    assert codemark.code_mark("gi", root) == ""
    (root / "app/greeninvoice.py").mkdir()                   # תיקייה במקום קובץ
    assert codemark.code_mark("gi", root) == ""
    assert codemark.code_mark("019", root) != ""


def test_unknown_kind_raises():
    with pytest.raises(KeyError):
        codemark.code_mark("inforu")


# ── commit: לקריאה בלבד ──
def test_git_commit_matches_head_or_is_empty():
    got = codemark.git_commit()
    if shutil.which("git") and (ROOT.parent / ".git").exists():
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,  # noqa: S603, S607
                              check=False).stdout.strip()
        assert got == head
    else:
        assert got == ""


def test_git_commit_outside_a_repo_or_without_git_is_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert codemark.git_commit(tmp_path) == ""
    assert codemark.git_commit(tmp_path / "אין-תיקייה") == ""
    monkeypatch.setenv("PATH", str(tmp_path))
    assert codemark.git_commit() == ""

    def boom(*a, **k):
        raise subprocess.TimeoutExpired("git", 5)
    monkeypatch.setattr(subprocess, "run", boom)
    assert codemark.git_commit() == ""


# ── השער ──
MARK = "ab" * 32


def test_matching_mark_releases(tmp_path):
    assert _b(tmp_path, mark=MARK, extra={"code": MARK}) is None
    assert _b(tmp_path, mark=MARK, extra={"code": f"  {MARK.upper()}\n"}) is None


def test_no_mark_argument_keeps_746_behaviour(tmp_path):
    assert _b(tmp_path, mark=None) is None
    assert _b(tmp_path, mark=None, extra={"code": "אחר"}) is None


@pytest.mark.parametrize("code", [None, "", "   ", 123, ["ab"], {"sha": MARK}, True])
def test_report_without_readable_code_blocks(tmp_path, code):
    b = _b(tmp_path, mark=MARK, extra={} if code is None else {"code": code})
    assert b and "אין בדוח טביעת קוד" in b and HOW in b, b


@pytest.mark.parametrize("code", ["cd" * 32, MARK[:-1], MARK + "0", "ab" * 31 + "aB" + "x"])
def test_different_code_blocks(tmp_path, code):
    b = _b(tmp_path, mark=MARK, extra={"code": code})
    assert b and "קוד החיבור השתנה" in b and HOW in b, b


def test_empty_local_mark_blocks_even_when_report_has_empty_code(tmp_path):
    """קובץ חיבור חסר מקומית ⇒ טביעה ריקה; דוח עם code ריק לא «מתאים» לה."""
    for extra in ({"code": ""}, {"code": MARK}, {}):
        b = _b(tmp_path, mark="", extra=extra)
        assert b and "טביעת הקוד המקומי" in b, b


def test_commit_shown_only_when_it_looks_like_a_sha(tmp_path):
    sha = "0123456789abcdef0123456789abcdef01234567"
    b = _b(tmp_path, mark=MARK, extra={"code": "cd" * 32, "commit": sha})
    assert "commit 0123456789ab)" in b and sha not in b
    for bad in ("", None, 7, "main", "abc", "x" * 40, "0123abc\n; rm -rf /",
                chr(0x202e) + "0123abcd", "<b>0123abcd</b>"):
        b = _b(tmp_path, mark=MARK, extra={"code": "cd" * 32, "commit": bad})
        assert b and "commit" not in b, (bad, b)


def test_commit_is_never_compared(tmp_path):
    assert _b(tmp_path, mark=MARK, extra={"code": MARK, "commit": "f" * 40}) is None
    assert _b(tmp_path, mark=MARK, extra={"code": MARK}) is None


def test_code_checked_last_so_real_problem_is_named_first(tmp_path):
    b = _b(tmp_path, mark=MARK, extra={"code": "cd" * 32, "checks": [{"id": "a", "status": "FAIL"}]})
    assert b and "FAIL" in b and "קוד החיבור" not in b
    p = tmp_path / "old.json"
    p.write_text(json.dumps({"target": "sandbox", "started": "2020-01-01 00:00:00", "code": "cd" * 32,
                             "checks": [{"id": "a", "status": "PASS"}]}), "utf-8")
    b = _report_blocker(str(p), name="x", want_target="sandbox", how=HOW, max_age_days=30, now=NOW, code_mark=MARK)
    assert b and "ישן מדי" in b


# ── מקצה לקצה דרך real_send_blockers ──
def _write(tmp_path, name, target, ids, code):
    rep = {"target": target, "started": NOW_S, "checks": [{"id": i, "status": "PASS"} for i in ids]}
    if code is not None:
        rep["code"] = code
    p = tmp_path / name
    p.write_text(json.dumps(rep, ensure_ascii=False), "utf-8")
    return str(p)


def _contract(tmp_path, gi_code, sms_code, **kw):
    out = golive.real_send_blockers(
        config.Settings(), now=NOW,
        gi_report=_write(tmp_path, "gi.json", "sandbox", REQUIRED_GI_CHECKS, gi_code),
        sms_report=_write(tmp_path, "sms.json", "019 האמיתי — /api/test", REQUIRED_019_CHECKS, sms_code), **kw)
    return [b for b in out if "דוח" in b or "טביעת" in b]


def test_gate_uses_the_code_on_disk_by_default(tmp_path):
    gi, s019 = codemark.code_mark("gi"), codemark.code_mark("019")
    assert _contract(tmp_path, gi, s019) == []
    out = _contract(tmp_path, s019, gi)                      # הדוחות הוחלפו ביניהם
    assert len(out) == 2 and all("קוד החיבור השתנה" in b for b in out), out
    out = _contract(tmp_path, None, s019)
    assert len(out) == 1 and out[0].startswith("חשבונית ירוקה: אין בדוח טביעת קוד"), out
    for b in out:
        assert golive.blocker_owner(b)[0] == "מאיר"


def test_gate_with_injected_marks(tmp_path):
    assert _contract(tmp_path, "aa", "bb", code_marks={"gi": "aa", "019": "bb"}) == []
    out = _contract(tmp_path, "aa", "bb", code_marks={"gi": "aa"})   # טביעה חסרה ⇒ חסם, לא שחרור
    assert len(out) == 1 and out[0].startswith("019:") and "טביעת הקוד המקומי" in out[0], out


def test_code_change_after_the_report_closes_the_gate(tmp_path):
    """התרחיש עצמו: דוח נקי ⇒ מתקנים את ה-client ⇒ אותו דוח כבר לא משחרר."""
    root = _tree(tmp_path / "tree")
    at_report = {k: codemark.code_mark(k, root) for k in codemark.CONTRACT_CODE}
    assert _contract(tmp_path, at_report["gi"], at_report["019"], code_marks=at_report) == []
    with (root / "app/greeninvoice.py").open("a", encoding="utf-8") as f:
        f.write("\n# תיקון אחרי הדוח\n")
    now_marks = {k: codemark.code_mark(k, root) for k in codemark.CONTRACT_CODE}
    out = _contract(tmp_path, at_report["gi"], at_report["019"], code_marks=now_marks)
    assert len(out) == 1 and out[0].startswith("חשבונית ירוקה: קוד החיבור השתנה"), out


# ── הסקריפטים כותבים את השדות, והשער קורא אותם ──
def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(("script", "kind"), [("gi_contract_check", "gi"), ("sms019_contract_check", "019")])
def test_script_report_carries_code_and_commit(tmp_path, capsys, script, kind):
    mod = _load(script)
    out = tmp_path / "rep.json"
    assert mod.main(["--json", str(out)]) == 0
    rep = json.loads(out.read_text("utf-8"))
    assert rep["code"] == codemark.code_mark(kind)
    assert rep["commit"] == codemark.git_commit()
    assert f"קוד: {rep['code'][:12]}" in capsys.readouterr().out
    # דוח mock נחסם על היעד, לא על הטביעה; אותו דוח עם יעד אמיתי עובר את בדיקת הטביעה
    b = _report_blocker(str(out), name="x", want_target="אין-יעד-כזה", how=HOW, code_mark=codemark.code_mark(kind))
    assert b and "רץ מול" in b
    b = _report_blocker(str(out), name="x", want_target=rep["target"], how=HOW, code_mark=codemark.code_mark(kind))
    assert b is None, b


# ── מגן מקור: הרשימה מכסה את מה שהסקריפט מייבא ──
# מודולים שהסקריפט מייבא ואינם קוד החיבור: mock / נתוני דמו (לא רצים מול הספק), config (רק SafetyError,
# ומשתנה ביום העלייה עצמו), codemark, notifier (שכבת ניתוב, לא מדבר עם הספק), greeninvoice ב-019 (רק is_loopback_url).
_NOT_CONTRACT = {"gi": {"app/codemark.py", "app/demo_data.py", "app/gi_mock.py"},
                 "019": {"app/codemark.py", "app/config.py", "app/sms019_mock.py", "app/greeninvoice.py",
                         "app/integrations/notifier.py"}}


@pytest.mark.parametrize(("script", "kind"), [("gi_contract_check", "gi"), ("sms019_contract_check", "019")])
def test_listed_files_cover_the_script_imports(script, kind):
    tree = ast.parse((ROOT / "scripts" / f"{script}.py").read_text("utf-8"))
    imported = {n.module.replace(".", "/") + ".py" for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("app.")}
    listed = set(codemark.CONTRACT_CODE[kind])
    assert f"scripts/{script}.py" in listed
    assert imported - listed - _NOT_CONTRACT[kind] == set(), "import חדש בסקריפט: להוסיף ל-CONTRACT_CODE או לחריגים"
    for rel in listed:
        assert (ROOT / rel).is_file(), rel


def test_codemark_has_no_network_or_db():
    src = (ROOT / "app" / "codemark.py").read_text("utf-8")
    for banned in ("httpx", "sqlite", "socket", "urllib", "shell=True"):
        assert banned not in src, banned
