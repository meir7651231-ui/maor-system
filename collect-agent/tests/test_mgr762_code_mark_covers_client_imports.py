"""מנהל 762 · מבקר 505 JJJJJJJJJJ: טביעת הקוד מכסה גם את המודולים שה-client מייבא.

הטביעה של 761 כללה את ה-client, `integrations/base.py` והסקריפט. `app/greeninvoice.py` ממפה כל מסמך דרך
`security.clean_doc_number`, `contact.clean_email` ו-`jsonsafe.loads_obj`; `integrations/sms.py` בונה בקשה דרך
`contact.normalize_il_phone` ומפענח תשובה דרך `jsonsafe.loads_obj`. המגן מצא עוד אחד שהמבקר לא מנה:
`integrations/sources.credits_on_doc` (קיזוז זיכויים, מיובא בתוך פונקציה). שינוי באחד מהם אחרי דוח חוזה נקי לא הזיז
את הטביעה, והשער קיבל את הדוח הישן. מעכשיו הם ברשימה, ומגן מקור נועל: כל import פנימי של קובץ ברשימה נמצא
ברשימה או ב-`NOT_IN_MARK`.
"""
from __future__ import annotations

import ast
import json
import shutil
from datetime import datetime
from pathlib import Path

import pytest

from app import codemark
from app.golive import _report_blocker

ROOT = Path(__file__).resolve().parents[1]
NOW_S = datetime(2026, 12, 11, 9, 0, 0).strftime("%Y-%m-%d %H:%M:%S")

DEPS = {"gi": ("app/security.py", "app/contact.py", "app/jsonsafe.py", "app/integrations/sources.py"),
        "019": ("app/contact.py", "app/jsonsafe.py")}
CASES = [(k, d) for k, deps in DEPS.items() for d in deps]


def _tree(tmp_path: Path) -> Path:
    for rels in codemark.CONTRACT_CODE.values():
        for rel in rels:
            dst = tmp_path / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dst)
    return tmp_path


def _internal_imports(rel: str) -> set[str]:
    """הקבצים תחת app/ שהקובץ מייבא (יחסי או מוחלט), כנתיבים יחסיים לשורש."""
    path = ROOT / rel
    pkg = list(Path(rel).with_suffix("").parts[:-1])          # החבילה של הקובץ, למשל ["app", "integrations"]
    out: set[str] = set()
    for n in ast.walk(ast.parse(path.read_text("utf-8"))):
        if isinstance(n, ast.ImportFrom):
            if n.level:
                base = pkg[: len(pkg) - (n.level - 1)]
                mods = [base + n.module.split(".")] if n.module else [base + [a.name] for a in n.names]
            elif n.module and (n.module == "app" or n.module.startswith("app.")):
                mods = [n.module.split(".")] if n.module != "app" else [["app", a.name] for a in n.names]
            else:
                continue
        elif isinstance(n, ast.Import):
            mods = [a.name.split(".") for a in n.names if a.name.startswith("app.")]
        else:
            continue
        for m in mods:
            f = "/".join(m) + ".py"
            if (ROOT / f).is_file():
                out.add(f)
    return out


@pytest.mark.parametrize(("kind", "dep"), CASES)
def test_dependency_is_listed(kind, dep):
    assert dep in codemark.CONTRACT_CODE[kind]


@pytest.mark.parametrize(("kind", "dep"), CASES)
def test_mark_changes_when_a_client_dependency_changes(tmp_path, kind, dep):
    root = _tree(tmp_path)
    before = codemark.code_mark(kind, root)
    assert before
    with (root / dep).open("a", encoding="utf-8") as f:
        f.write("\n_CHANGED = True\n")
    assert codemark.code_mark(kind, root) != before


@pytest.mark.parametrize(("kind", "dep"), CASES)
def test_missing_dependency_gives_empty_mark(tmp_path, kind, dep):
    root = _tree(tmp_path)
    (root / dep).unlink()
    assert codemark.code_mark(kind, root) == ""


def test_security_change_does_not_touch_the_019_mark(tmp_path):
    """security.py לא מיובא במסלול ה-019; שינוי בו פוסל רק את דוח חשבונית ירוקה."""
    root = _tree(tmp_path)
    gi, sms = codemark.code_mark("gi", root), codemark.code_mark("019", root)
    with (root / "app/security.py").open("a", encoding="utf-8") as f:
        f.write("\n_CHANGED = True\n")
    assert codemark.code_mark("gi", root) != gi
    assert codemark.code_mark("019", root) == sms


def test_config_change_keeps_both_marks(tmp_path):
    """config בחריגים בכוונה: משתנה ביום העלייה עצמו."""
    root = _tree(tmp_path)
    before = {k: codemark.code_mark(k, root) for k in codemark.CONTRACT_CODE}
    (root / "app/config.py").write_text("X = 1\n", "utf-8")
    assert {k: codemark.code_mark(k, root) for k in codemark.CONTRACT_CODE} == before


@pytest.mark.parametrize("dep", DEPS["gi"])
def test_gate_blocks_old_report_after_dependency_change(tmp_path, dep):
    """מקצה לקצה: דוח נקי ⇒ שינוי במודול שהמיפוי מייבא ⇒ אותו דוח נחסם."""
    root = _tree(tmp_path)
    rep = tmp_path / "r.json"
    rep.write_text(json.dumps({"target": "sandbox", "started": NOW_S, "code": codemark.code_mark("gi", root),
                               "checks": [{"id": "a", "status": "PASS"}]}), "utf-8")

    def gate():
        return _report_blocker(str(rep), name="חשבונית ירוקה", want_target="sandbox", how="מריצים שוב",
                               code_mark=codemark.code_mark("gi", root))

    first = gate()
    assert first is None or "קוד החיבור" not in first
    with (root / dep).open("a", encoding="utf-8") as f:
        f.write("\n_CHANGED = True\n")
    after = gate()
    assert after and "קוד החיבור השתנה" in after


# ── מגן מקור ──
@pytest.mark.parametrize("kind", ["gi", "019"])
def test_every_internal_import_of_a_listed_file_is_listed_or_exempt(kind):
    listed = set(codemark.CONTRACT_CODE[kind])
    for rel in sorted(listed):
        if rel.startswith("scripts/"):
            continue                                   # ה-import-ים של הסקריפט נעולים ב-test_mgr761
        missing = _internal_imports(rel) - listed - codemark.NOT_IN_MARK
        assert missing == set(), f"{rel} מייבא {sorted(missing)}: להוסיף ל-CONTRACT_CODE או ל-NOT_IN_MARK"


def test_clean_doc_number_does_not_reach_the_exempt_security_imports(monkeypatch):
    """tlds / compliance בחריגים כי `clean_doc_number` לא מגיע אליהם. אם זה ישתנה — הבדיקה נופלת והם נכנסים לטביעה."""
    import builtins

    from app import security
    real = builtins.__import__

    def guard(name, globals=None, locals=None, fromlist=(), level=0):  # noqa: A002
        if level and (name in ("tlds", "compliance") or (not name and set(fromlist) & {"tlds", "compliance"})):
            raise AssertionError(f"clean_doc_number ייבא {name or fromlist}")
        return real(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", guard)
    for v in ("1234", "1234.0", "INV-7", "None", "http://x.co/1", "pay-now.live 5", "תביעה 5", "URGENT-12", 55, None):
        security.clean_doc_number(v)


def test_import_scanner_sees_the_known_imports():
    """הסורק עצמו: אם הוא מפסיק לזהות import-ים, המגן שלמעלה עובר על ריק."""
    assert _internal_imports("app/greeninvoice.py") >= {"app/contact.py", "app/jsonsafe.py", "app/security.py",
                                                        "app/integrations/base.py"}
    assert _internal_imports("app/integrations/sms.py") >= {"app/config.py", "app/contact.py", "app/jsonsafe.py",
                                                            "app/integrations/base.py", "app/integrations/http.py"}
    assert _internal_imports("app/integrations/base.py") == {"app/config.py"}


def test_exempt_list_is_exactly_the_six_decided_modules():
    """חריג חדש דורש החלטה מפורשת (ועדכון הבדיקה הזו)."""
    assert codemark.NOT_IN_MARK == frozenset({"app/config.py", "app/integrations/ezcount.py",
                                              "app/integrations/icount.py", "app/integrations/rivhit.py",
                                              "app/tlds.py", "app/compliance.py"})
    for rel in codemark.NOT_IN_MARK:
        assert (ROOT / rel).is_file(), rel
        assert all(rel not in rels for rels in codemark.CONTRACT_CODE.values())
