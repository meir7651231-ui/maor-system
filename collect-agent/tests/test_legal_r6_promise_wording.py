"""⚖️ גבי משפט 22.12.2026 (team/legal-rulings-2026-12-22.md): הבטחת R6 בכרטיס התצוגה המקדימה.

«שום דבר לא נשלח עד שתאשר/י» רחב מהאמת: הודעת ער״ן יוצאת מיד, בלי אישור (inbox._send_crisis).
ההבטחה צריכה להיות על *תזכורות* — «אף תזכורת לא נשלחת עד שתאשר/י אותה». עד שעיצוב מחליף ⇒ xfail strict.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "web" / "src" / "lib" / "firstPreview.ts"


def _promise() -> str:
    m = re.search(r"FIRST_PREVIEW_PROMISE\s*=\s*'([^']*)'", SRC.read_text(encoding="utf-8"))
    assert m, "FIRST_PREVIEW_PROMISE לא נמצא"
    return m.group(1)


@pytest.mark.xfail(strict=True, reason="משפט 22.12 → עיצוב: להחליף «שום דבר» בהבטחה על תזכורות")
def test_promise_is_about_reminders_not_everything():
    p = _promise()
    assert not re.search(r"שום דבר|אף הודעה|כלום", p), p
    assert "תזכור" in p, p


def test_crisis_reply_really_goes_out_without_approval():
    """הבסיס להכרעה: אם יום אחד ער״ן יעבור לאישור — ההכרעה נבחנת מחדש (לא הנוסח בלבד)."""
    src = (ROOT / "app" / "inbox.py").read_text(encoding="utf-8")
    assert "def _send_crisis" in src
    assert re.search(r"if draft_id and crisis:\s*\n\s*sent = self\._send_crisis", src)


def test_default_mode_needs_approval_for_replies():
    from app.conversation import OwnerPolicy
    assert OwnerPolicy().approval_mode == "all"
