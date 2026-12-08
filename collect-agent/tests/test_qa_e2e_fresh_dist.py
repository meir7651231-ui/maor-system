"""גבי בדיקות (8.12, מבקר 261 — ראש צוות אישר שלבים 1+2): e2e מקומי לא מדווח «✓» על web/dist ישן.

ב-429 דווח «e2e ✓» על app-staff-settings מול dist ישן; ה-e2e נשבר באמת רק אחרי build טרי. ב-CI אין פער (build על
checkout נקי), הפער בהרצה מקומית. שלב 1: spawnServer (web/e2e/lib.mjs) קורא ל-assertFreshDist (web/e2e/fresh.mjs)
⇒ אותו מבחן כמו `WEB_BUILD=check scripts/web_build.sh`, ב-fs בלבד (ב-e2e/ אסור תהליך-בן חוסם — מנהל 693;
השקילות לסקריפט ננעלת כאן) ⇒ ישן נכשל מיד, לפני שהשרת עולה (נמדד: שנייה אחת). שלב 2: `npm run build`
כותב dist/build-id.txt, וכל e2e מדפיס `🧱 e2e dist=<id> src=<id>` לציטוט בדיווח; dist≠src ⇒ ישן גם כשה-mtime מטעה.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
FRESH = WEB / "e2e" / "fresh.mjs"
LIB = WEB / "e2e" / "lib.mjs"
NODE = shutil.which("node")


def test_src_paths_match_web_build_sh():
    sh = (ROOT / "scripts" / "web_build.sh").read_text(encoding="utf-8")
    sh_paths = re.search(r"^SRC_PATHS='([^']+)'", sh, re.M).group(1).split()
    js_list = re.search(r"SRC_PATHS = \[([^\]]+)\]", FRESH.read_text(encoding="utf-8")).group(1)
    js_paths = re.findall(r"'([^']+)'", js_list)
    assert js_paths == sh_paths


def test_build_writes_build_id():
    build = json.loads((WEB / "package.json").read_text(encoding="utf-8"))["scripts"]["build"]
    assert build.endswith("vite build && node e2e/fresh.mjs write"), build


def test_every_ui_server_goes_through_the_guard():
    lib = LIB.read_text(encoding="utf-8")
    body = lib[lib.index("export function spawnServer("):]
    body = body[:body.index("\n}\n")]
    assert "if (!args.includes('app.gi_mock')) assertFreshDist();" in body
    # e2e שמעלה את השרת של גבי עם spawn ישיר (לא spawnServer) היה עוקף את השומר
    bypass = [f.name for f in sorted((WEB / "e2e").glob("*.mjs"))
              if "uvicorn" in (t := f.read_text(encoding="utf-8")) and "spawnServer(" not in t]
    assert not bypass, bypass


@pytest.fixture
def web(tmp_path):
    if NODE is None or shutil.which("bash") is None:
        pytest.skip("אין node/bash")
    w = tmp_path / "web"
    (w / "src").mkdir(parents=True)
    (w / "dist").mkdir()
    (w / "src" / "a.ts").write_text("export const a = 1;\n", encoding="utf-8")
    (w / "package.json").write_text("{}\n", encoding="utf-8")
    old = time.time() - 100
    for f in (w / "src" / "a.ts", w / "package.json"):
        os.utime(f, (old, old))
    (w / "dist" / "index.html").write_text("<html></html>\n", encoding="utf-8")
    return w


def _node(*args, env_extra=None):
    env = {k: v for k, v in os.environ.items() if k != "E2E_ALLOW_STALE"}   # רק מה שהבדיקה מבקשת
    env.update(env_extra or {})
    return subprocess.run([NODE, *args], capture_output=True, text=True, encoding="utf-8", env=env, check=False)  # noqa: S603


def test_fresh_dist_passes_and_prints_matching_ids(web):
    w = _node(str(FRESH), "write", str(web))
    assert w.returncode == 0, w.stderr
    r = _node(str(FRESH), "check", str(web))
    assert r.returncode == 0, r.stderr
    m = re.search(r"🧱 e2e dist=([0-9a-f]{12}) src=([0-9a-f]{12})", r.stdout)
    assert m and m.group(1) == m.group(2)


def test_source_newer_than_dist_fails_with_the_file(web):
    _node(str(FRESH), "write", str(web))
    (web / "src" / "a.ts").write_text("export const a = 2;\n", encoding="utf-8")   # mtime עכשיו > dist
    r = _node(str(FRESH), "check", str(web))
    assert r.returncode == 1
    assert "src/a.ts" in r.stderr


def test_content_mismatch_fails_even_with_old_mtime(web):
    _node(str(FRESH), "write", str(web))
    a = web / "src" / "a.ts"
    a.write_text("export const a = 3;\n", encoding="utf-8")
    old = time.time() - 50
    os.utime(a, (old, old))   # חותמת זמן ישנה מה-dist — בדיקת ה-mtime לבדה הייתה מפספסת
    r = _node(str(FRESH), "check", str(web))
    assert r.returncode == 1
    assert "ממקור אחר" in r.stderr


def test_assert_throws_unless_allow_stale(web):
    (web / "src" / "a.ts").write_text("export const a = 4;\n", encoding="utf-8")
    js = f"import('{FRESH.as_uri()}').then(m => m.assertFreshDist({json.dumps(str(web))}))"
    r = _node("--input-type=module", "-e", js)
    assert r.returncode != 0 and "web/dist ישן" in r.stderr and "web_build.sh" in r.stderr
    r2 = _node("--input-type=module", "-e", js, env_extra={"E2E_ALLOW_STALE": "1"})
    assert r2.returncode == 0, r2.stderr
    assert "E2E_ALLOW_STALE=1" in r2.stderr and "🧱 e2e dist=" in r2.stdout


WEB_BUILD_SH = ROOT / "scripts" / "web_build.sh"


@pytest.mark.parametrize("case", ["fresh", "src_newer", "pkg_newer", "dist_missing"])
def test_js_stale_verdict_matches_web_build_sh(web, case):
    """fresh.mjs מחליף את הקריאה לסקריפט — חייב לתת אותה הכרעה ישן/עדכני כמו WEB_BUILD=check web_build.sh."""
    if case == "src_newer":
        (web / "src" / "a.ts").write_text("export const a = 5;\n", encoding="utf-8")
    elif case == "pkg_newer":
        (web / "package.json").write_text('{"x":1}\n', encoding="utf-8")
    elif case == "dist_missing":
        (web / "dist" / "index.html").unlink()
    sh = subprocess.run(["bash", str(WEB_BUILD_SH), str(web)], capture_output=True, text=True,  # noqa: S603,S607
                        env={**os.environ, "WEB_BUILD": "check"}, check=False)
    call = f"JSON.stringify(m.staleReason({json.dumps(str(web))}))"
    js = _node("--input-type=module", "-e", f"import('{FRESH.as_uri()}').then(m => console.log({call}))")
    assert js.returncode == 0, js.stderr
    reason = json.loads(js.stdout)
    assert sh.returncode in (0, 3), sh.stdout + sh.stderr
    assert (sh.returncode == 3) == (reason is not None), (case, sh.stdout, reason)
    if reason not in (None, "missing"):
        assert reason in sh.stdout + sh.stderr
