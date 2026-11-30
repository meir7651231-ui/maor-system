"""מבקר סבב 336 · ממצא LL — חלון השליחה בממשק מחושב לפי אזור-הזמן של הדפדפן, לא לפי שעון ישראל.

web/src/lib/policy.ts → canSendAt/nextAllowed/fmtWhen משתמשים ב-getHours/getDay המקומיים.
בעל עסק שהדפדפן שלו בניו-יורק (נסיעה/VPN/מחשב מוגדר אחרת), ביום שלישי 21:00 שעון ישראל:
canSendAt ⇒ true ו-MessagePreview מציג «🕘 יישלח: מיד עם האישור» — אבל השרת (app/policy.py, שעון ישראל)
ידחה לרביעי 08:00. במצב live זה מוצג בזמן הטעינה/כשל-תצוגה (fallback), ובמצב דמו — תמיד.
fmtWhenIL באותו קובץ כבר עושה זאת נכון (Intl עם timeZone 'Asia/Jerusalem').
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "web" / "src" / "lib" / "policy.ts"
SCRIPT = """
const m = await import(process.argv[1]);
const now = new Date('2026-12-01T21:00:00+02:00');
const w = m.nextAllowed(now);
console.log(JSON.stringify({ can: m.canSendAt(now), when: m.fmtWhen(w) }));
"""


def _run(tz: str) -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("node לא מותקן")
    out = subprocess.run(  # noqa: S603
        [node, "--experimental-strip-types", "--input-type=module", "-e", SCRIPT, str(POLICY)],
        capture_output=True, text=True, timeout=60, env={**os.environ, "TZ": tz}, check=True,
    )
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_israel_browser_baseline():
    r = _run("Asia/Jerusalem")
    assert r == {"can": False, "when": "יום רביעי 08:00"}


@pytest.mark.xfail(strict=True, reason="LL: חלון-השליחה בממשק לפי שעון הדפדפן ולא לפי שעון ישראל")
def test_new_york_browser_same_answer_as_israel():
    assert _run("America/New_York") == _run("Asia/Jerusalem")
