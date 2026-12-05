"""הפעלה 479 (תשתית/CI): סריקת הסודות לא נופלת על מרוץ בין רסיסים ב-node_modules.

הבאג: `test_no_secrets_committed` עבר ב-rglob גם על `web/node_modules`; רסיס מקביל (או `npm ci`) שמחק קובץ שם
בין הרשימה לקריאה ⇒ FileNotFoundError ⇒ CI אדום בלי שום סוד. עכשיו node_modules נגזם וקובץ שנעלם מדולג —
ועדיין כל סוד בקוד שלנו נתפס.
"""
from __future__ import annotations

from pathlib import Path

from tests import secret_scan
from tests.test_security import SECRET_PATTERNS

FAKE_KEY = "sk-ant-" + "A" * 30  # מורכב בזמן ריצה — לא מופיע כרצף בקוד


def _tree(tmp_path: Path) -> Path:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "ok.py").write_text("x = 1\n")
    (tmp_path / "web" / "node_modules" / "pkg").mkdir(parents=True)
    (tmp_path / "web" / "node_modules" / "pkg" / "index.js").write_text(f"k='{FAKE_KEY}'\n")
    return tmp_path


def test_node_modules_is_pruned(tmp_path):
    root = _tree(tmp_path)
    files = {p.relative_to(root).as_posix() for p in secret_scan.iter_scan_files(root)}
    assert files == {"app/ok.py"}
    assert secret_scan.scan_secrets(root, SECRET_PATTERNS) == []


def test_secret_in_our_code_is_still_caught(tmp_path):
    root = _tree(tmp_path)
    (root / "app" / "leak.py").write_text(f"KEY = '{FAKE_KEY}'\n")
    assert secret_scan.scan_secrets(root, SECRET_PATTERNS) == ["app/leak.py: Anthropic key"]


def test_file_vanishing_mid_scan_is_skipped(tmp_path, monkeypatch):
    """מדמה רסיס מקביל: הקובץ נמחק אחרי שהופיע ברשימה ולפני הקריאה."""
    root = _tree(tmp_path)
    (root / "app" / "tmp.txt").write_text("temp\n")
    real = secret_scan.iter_scan_files

    def racing(r):
        for p in real(r):
            if p.name == "tmp.txt":
                p.unlink()
            yield p

    monkeypatch.setattr(secret_scan, "iter_scan_files", racing)
    assert secret_scan.scan_secrets(root, SECRET_PATTERNS) == []


def test_security_test_uses_shared_scanner():
    src = (Path(__file__).parent / "test_security.py").read_text(encoding="utf-8")
    body = src[src.index("def test_no_secrets_committed"):]
    body = body[:body.index("\ndef ", 1)]
    assert "scan_secrets(ROOT, SECRET_PATTERNS)" in body and "rglob" not in body
