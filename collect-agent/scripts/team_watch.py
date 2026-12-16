"""בדיקת המקשר (כל שעתיים): מי מעובדי גבי עבד מאז הבדיקה הקודמת, ומי צריך להעיר.

python3 -I scripts/team_watch.py [--since ISO] [--state FILE] [--ci-runs FILE]
פלט JSON: לכל עובד — commits מאז, האחרון, wall, ו-wake=true אם יש לו שורה פתוחה ב-BACKLOG,
הוא לא מול קיר, ואין לו commit מאז. all_walled=true ⇒ לכבות את הבדיקה ולדווח למאיר.
קורא רק git (בלי רשת מעבר ל-fetch שהמקשר מריץ לפני). לא שולח כלום בעצמו.

התראת CI אדום (מנהל 823): הסקריפט עצמו לא פונה לרשת. המקשר מביא את הריצות ומעביר קובץ:
  gh api 'repos/OWNER/REPO/actions/runs?branch=collect-agent&per_page=30' > runs.json
  python3 -I scripts/team_watch.py --ci-runs runs.json
הפלט מקבל `ci` (red / latest / failed_since) ו-`ci_red` ברמה העליונה. בלי --ci-runs ⇒ ci.checked=false
(לא «ירוק»): מי שקורא את הפלט רואה שה-CI לא נבדק.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess  # nosec B404 — git בלבד, ארגומנטים קבועים
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT_TIMEOUT = 60  # שניות. git תקוע (נעילה, דיסק) לא תוקע את המקשר לנצח


CI_WORKFLOW = "collect-agent tests"
CI_BRANCH = "collect-agent"
CI_BAD = frozenset({"failure", "timed_out", "startup_failure", "action_required"})
# cancelled / skipped / neutral / stale אינם הכרעה: concurrency מבטל ריצה ישנה בכל push


class GitError(RuntimeError):
    """git נכשל או נתקע. בלי זה פלט ריק נקרא כ«אין commits» ⇒ כולם «להעיר» והחלון אובד."""


def open_rows(backlog: str, worker: str) -> int:
    m = re.search(rf"^## {re.escape(worker)}\n(.*?)(?=^## |\Z)", backlog, re.S | re.M)
    return len(re.findall(r"^- \[ \]", m.group(1), re.M)) if m else 0


def commits_since(session: str, since: str) -> list[dict]:
    git = shutil.which("git") or "git"
    # ארגומנטים קבועים בלבד (since מעוצב כ-ISO ע"י המקשר); בלי shell
    try:
        out = subprocess.run([git, "log", "--all", f"--since={since}",  # noqa: S603  # nosec B603
                              "--format=%h|%cI|%s|%b%x00", "--", "collect-agent/"],
                             cwd=ROOT.parent, capture_output=True, text=True,
                             check=True, timeout=GIT_TIMEOUT).stdout
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        err = getattr(e, "stderr", None) or ""
        raise GitError(f"git log נכשל: {type(e).__name__} {str(err).strip()[:200]}") from e
    rows = []
    for e in out.split("\0"):
        if session in e:
            h, t, s, _ = (e.strip().split("|", 3) + ["", "", "", ""])[:4]
            if not s.startswith(("Merge", "מיזוג")):
                rows.append({"hash": h, "at": t, "subject": s[:90]})
    return rows


def _ts(v: object) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(v))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=UTC)


def _run_row(r: dict) -> dict:
    return {"sha": str(r.get("head_sha") or "")[:8], "conclusion": r.get("conclusion"),
            "at": r.get("created_at"), "url": r.get("html_url")}


def ci_status(runs: object, since: str, branch: str = CI_BRANCH, workflow: str = CI_WORKFLOW) -> dict:
    """מצב ה-CI מתוך תשובת `actions/runs` של GitHub (dict עם workflow_runs, או רשימה).

    red=True ⇒ הריצה האחרונה שהוכרעה (הצלחה או כישלון) על הענף נכשלה. failed_since ⇒ כל כישלון מאז
    הבדיקה הקודמת, גם אם commit מאוחר יותר כבר ירוק (כדי שכישלון רעוע לא ייעלם בין שתי בדיקות).
    קלט לא צפוי ⇒ checked=False עם error; לעולם לא «ירוק» בשתיקה.
    """
    if isinstance(runs, dict):
        runs = runs.get("workflow_runs")
    if not isinstance(runs, list):
        return {"checked": False, "red": None, "error": "אין רשימת workflow_runs בקלט"}
    mine = [r for r in runs if isinstance(r, dict) and r.get("head_branch") == branch
            and r.get("name") == workflow and _ts(r.get("created_at"))]
    if not mine:
        return {"checked": False, "red": None, "error": f"אין ריצות של «{workflow}» על {branch} בקלט"}
    mine.sort(key=lambda r: _ts(r["created_at"]), reverse=True)
    decided = [r for r in mine if r.get("status") == "completed"
               and (r.get("conclusion") == "success" or r.get("conclusion") in CI_BAD)]
    since_t = _ts(since)
    failed = [_run_row(r) for r in decided if r["conclusion"] in CI_BAD
              and (since_t is None or _ts(r["created_at"]) >= since_t)]
    latest = decided[0] if decided else None
    return {"checked": True,
            "red": bool(latest and latest["conclusion"] in CI_BAD) if latest else None,
            "latest": _run_row(latest) if latest else None,
            "pending": sum(1 for r in mine if r.get("status") != "completed"),
            "failed_since": failed}


def ci_from_file(path: str | None, since: str) -> dict:
    if not path:
        return {"checked": False, "red": None, "error": "לא הועבר --ci-runs"}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return {"checked": False, "red": None, "error": f"קובץ הריצות לא נקרא: {type(e).__name__}"}
    return ci_status(data, since)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since")
    ap.add_argument("--ci-runs", help="קובץ JSON של actions/runs (המקשר מביא עם gh api)")
    ap.add_argument("--state", default=str(Path.home() / ".gabi_team_watch.json"))
    a = ap.parse_args()
    state = Path(a.state)
    since = a.since or (json.loads(state.read_text())["last"] if state.exists()
                        else (datetime.now(UTC) - timedelta(hours=2)).isoformat())
    workers = json.loads((ROOT / "team/workers.json").read_text(encoding="utf-8"))["workers"]
    backlog = (ROOT / "team/BACKLOG.md").read_text(encoding="utf-8")
    report, wake = {}, []
    try:
        commits = {name: commits_since(w["session"], since) for name, w in workers.items()}
    except GitError as e:
        # לא כותבים state: החלון נשאר, והבדיקה הבאה תכסה אותו
        print(json.dumps({"error": str(e), "since": since}, ensure_ascii=False))
        raise SystemExit(2) from e
    for name, w in workers.items():
        c = commits[name]
        rows = open_rows(backlog, name)
        need = bool(rows) and not w.get("wall") and not c
        report[name] = {"commits": len(c), "last": c[0] if c else None, "open_rows": rows,
                        "wall": w.get("wall", False), "wake": need}
        if need:
            wake.append(name)
    all_walled = all(r["wall"] or r["open_rows"] == 0 for r in report.values())
    ci = ci_from_file(a.ci_runs, since)
    now = datetime.now(UTC).isoformat()
    state.write_text(json.dumps({"last": now}))
    # ci_red=True גם כשכישלון מאז הבדיקה הקודמת כבר כוסה ב-commit ירוק: מישהו צריך לדעת שהיה אדום
    print(json.dumps({"since": since, "now": now, "wake": wake, "all_walled": all_walled,
                      "ci_red": bool(ci.get("red") or ci.get("failed_since")), "ci": ci,
                      "workers": report}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
