"""BACKLOG (מנהל 805 ℹ️, `app/channels.py` → `drop_echoed`) — נבדק ונמצא באג אמיתי, לא רק תצפית.

(א) קישור ארוך שתוכנת הדואר שברה באמצע שורה, ו-(ב) ציטוט מגרסת ה-HTML שבו הקישור הוא טקסט-עוגן («לחצו כאן» /
«לתשלום») או נמחק: שורות הקישור שלנו («אפשר לשלם בקישור: …», «להסרה מתזכורות: …») נשארו בטקסט המסווג ⇒ «תודה רבה»
מעל הציטוט נקרא «איך משלמים» ונרשם **כהבטחה** (6/6 וריאציות). (ג) שם עסק עם מילת כוונה («סטודיו שילמתי», «STOP
Studio») — נבדק: לא משנה סיווג (נעול כאן).
התיקון: השוואה רופפת למשפטים שלנו שיש בהם קישור — רק אחרי שנמצא משפט שלנו בהתאמה מלאה (בתוך הציטוט).
"""
from __future__ import annotations

import re

import pytest

from app.channels import drop_echoed
from tests.test_mgr805_echo_guard_wrapped_links import OURS, PAY, UNSUB, _reply, _sent


def _break(s, n=30, left="", right=""):
    return re.sub(r"(https?://\S+)", lambda m: f"{left}{m.group(1)[:n]}\n{m.group(1)[n:]}{right}", s)


VARIANTS = {
    "break30": lambda s: _break(s, 30),
    "break20": lambda s: _break(s, 20),
    "break_wrapped": lambda s: _break(s, 30, "<", ">"),
    "anchor_click": lambda s: re.sub(r"https?://\S+", "לחצו כאן", s),
    "anchor_pay": lambda s: re.sub(r"https?://\S+", "לתשלום", s),
    "anchor_en": lambda s: re.sub(r"https?://\S+", "click here", s),
    "link_removed": lambda s: re.sub(r":?\s*https?://\S+", "", s),
}


@pytest.mark.parametrize("k", list(VARIANTS))
def test_unit_broken_or_anchor_link_lines_dropped(k):
    out = drop_echoed(f"תודה רבה\n\n{VARIANTS[k](OURS)}", [OURS])
    assert PAY.rstrip(":") not in out and UNSUB.rstrip(":") not in out and out.startswith("תודה רבה"), out


@pytest.mark.parametrize("mine", ["אפשר לשלם בקישור: לחצו כאן", "אפשר לשלם בקישור", "להסרה מתזכורות: לחצו כאן",
                                  "אפשר לשלם בקישור? הוא לא נפתח"])
def test_unit_customer_text_before_quote_or_without_quote_is_kept(mine):
    assert drop_echoed(mine, [OURS]) == mine                       # בלי ציטוט מוכח — לא נוגעים
    assert drop_echoed(f"{mine}\n\n{VARIANTS['anchor_click'](OURS)}", [OURS]).startswith(mine)   # מעל הציטוט


def test_unit_customer_bottom_post_after_quote_is_kept():
    out = drop_echoed(f"{VARIANTS['anchor_click'](OURS)}\n\nהקישור לא עובד לי, אשלם בהעברה מחר", [OURS])
    assert "הקישור לא עובד לי, אשלם בהעברה מחר" in out


@pytest.mark.parametrize("k", list(VARIANTS))
def test_e2e_thanks_above_broken_or_anchor_quote_is_only_thanks(svc, k):
    c, ints = _reply(svc, "תודה רבה", VARIANTS[k](_sent(svc)), k)
    assert c["paused_reason"] is None and not c["opted_out"] and ints == {"thanks"}, (dict(c), ints)


def test_e2e_remove_above_anchor_quote_still_removes(svc):
    c, _ = _reply(svc, "הסר", VARIANTS["anchor_click"](_sent(svc)), "rm")
    assert c["opted_out"] == 1


def test_e2e_paid_claim_above_broken_quote_still_classified(svc):
    _c, ints = _reply(svc, "שילמתי אתמול בהעברה בנקאית", VARIANTS["break30"](_sent(svc)), "paid")
    assert "paid_claim" in ints, ints


@pytest.mark.parametrize("biz", ["סטודיו שילמתי", "תשלום מהיר בע\"מ", "הסר נקודות", "Paid Studio", "STOP Studio"])
def test_e2e_business_name_with_intent_word_does_not_change_thanks(svc, biz):
    object.__setattr__(svc.s, "business_name", biz)
    c, ints = _reply(svc, "תודה רבה", _sent(svc), "biz")
    assert c["paused_reason"] is None and not c["opted_out"] and ints == {"thanks"}, (biz, ints)

