"""מנהל 823: התראת CI אדום ב-scripts/team_watch.py.

הבאג: הריצה על 6545f4e8 נכשלה (בדיקת תזמון רעועה, Python 3.11) ואיש לא קיבל התראה — המנהל מצא אותה ידנית
בהפעלה 822. בדיקת המקשר ראתה רק commits ו-BACKLOG. עכשיו המקשר מעביר את תשובת `actions/runs` והפלט מסמן אדום.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tw823", ROOT / "scripts/team_watch.py")
tw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tw)

SINCE = "2026-12-16T01:00:00+00:00"


def run(sha, conclusion, at, status="completed", branch="collect-agent", name="collect-agent tests"):
    return {"head_sha": sha * 5, "conclusion": conclusion, "status": status, "created_at": at,
            "head_branch": branch, "name": name, "html_url": f"https://example.invalid/{sha}"}


# הריצות האמיתיות של 16.12 (הפעלה 822): כישלון ב-6545f4e8, אחריו שני ירוקים
REAL = [run("a61fc232", "success", "2026-12-16T02:37:44Z"),
        run("6f67f6bd", "success", "2026-12-16T02:16:05Z"),
        run("6545f4e8", "failure", "2026-12-16T01:35:33Z"),
        run("d09f6597", "success", "2026-12-16T01:13:26Z")]


def test_head_red():
    ci = tw.ci_status({"workflow_runs": REAL[2:]}, SINCE)
    assert ci["checked"] is True and ci["red"] is True
    assert ci["latest"]["sha"] == "6545f4e8" and ci["latest"]["conclusion"] == "failure"
    assert [f["sha"] for f in ci["failed_since"]] == ["6545f4e8"]


def test_failure_since_last_check_reported_even_when_head_is_green_again():
    ci = tw.ci_status({"workflow_runs": REAL}, SINCE)
    assert ci["red"] is False and ci["latest"]["sha"] == "a61fc232"
    assert [f["sha"] for f in ci["failed_since"]] == ["6545f4e8"]


def test_failure_before_window_not_repeated():
    ci = tw.ci_status(REAL, "2026-12-16T02:00:00+00:00")   # גם רשימה חשופה מתקבלת
    assert ci["red"] is False and ci["failed_since"] == []


def test_all_green():
    ci = tw.ci_status([REAL[0], REAL[1], REAL[3]], SINCE)
    assert ci == {"checked": True, "red": False, "pending": 0, "failed_since": [],
                  "latest": {"sha": "a61fc232", "conclusion": "success", "at": "2026-12-16T02:37:44Z",
                             "url": "https://example.invalid/a61fc232"}}


def test_cancelled_and_in_progress_are_not_a_verdict():
    """concurrency מבטל ריצה ישנה בכל push ⇒ cancelled אינו אדום, ואינו מסתיר את האדום שלפניו."""
    runs = [run("ccccccc1", None, "2026-12-16T03:10:00Z", status="in_progress"),
            run("ccccccc2", "cancelled", "2026-12-16T03:00:00Z"),
            run("ccccccc3", "skipped", "2026-12-16T02:50:00Z")] + REAL[2:]
    ci = tw.ci_status(runs, SINCE)
    assert ci["red"] is True and ci["latest"]["sha"] == "6545f4e8" and ci["pending"] == 1


def test_timed_out_and_startup_failure_are_red():
    for bad in ("timed_out", "startup_failure", "action_required"):
        assert tw.ci_status([run("bbbbbbbb", bad, "2026-12-16T03:00:00Z")], SINCE)["red"] is True, bad


def test_other_branch_and_other_workflow_ignored():
    runs = [run("eeeeeee1", "failure", "2026-12-16T03:00:00Z", branch="main"),
            run("eeeeeee2", "failure", "2026-12-16T03:00:00Z", name="CI"),
            REAL[0]]
    ci = tw.ci_status(runs, SINCE)
    assert ci["red"] is False and ci["failed_since"] == []


def test_only_undecided_runs_is_unknown_not_green():
    ci = tw.ci_status([run("ddddddd1", None, "2026-12-16T03:00:00Z", status="queued")], SINCE)
    assert ci["checked"] is True and ci["red"] is None and ci["pending"] == 1


def test_bad_input_is_never_silently_green():
    for bad in (None, {}, {"workflow_runs": None}, {"message": "Bad credentials"}, "x", [], [{"name": 1}],
                [run("ffffffff", "success", "not-a-date")]):
        ci = tw.ci_status(bad, SINCE)
        assert ci["checked"] is False and ci["red"] is None and ci["error"], bad


def test_ci_from_file_missing_or_corrupt(tmp_path):
    assert tw.ci_from_file(None, SINCE)["checked"] is False
    assert tw.ci_from_file(str(tmp_path / "none.json"), SINCE)["checked"] is False
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    ci = tw.ci_from_file(str(bad), SINCE)
    assert ci["checked"] is False and "bad.json" not in ci["error"]


def _cli(tmp_path, *extra):
    p = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/team_watch.py"), "--since", SINCE,  # noqa: S603
                        "--state", str(tmp_path / "state.json"), *extra],
                       capture_output=True, text=True, timeout=120, check=True)
    return json.loads(p.stdout)


def test_cli_flags_red_and_without_runs_says_unchecked(tmp_path):
    f = tmp_path / "runs.json"
    f.write_text(json.dumps({"workflow_runs": REAL}), encoding="utf-8")
    out = _cli(tmp_path, "--ci-runs", str(f))
    assert out["ci_red"] is True and out["ci"]["red"] is False   # הראש ירוק, אבל היה כישלון בחלון
    assert out["ci"]["failed_since"][0]["sha"] == "6545f4e8" and "workers" in out
    out = _cli(tmp_path)
    assert out["ci_red"] is False and out["ci"]["checked"] is False and out["ci"]["error"]
