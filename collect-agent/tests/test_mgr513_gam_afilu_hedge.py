"""מנהל 513 (מבקר 325🟠 CC + 🟡): «גם/אפילו» בין השלילה לביטוי הזמן, והסתייגות «אולי אף פעם».

CC: «לא אוכל לשלם גם מחר» ⇒ 26.3, «…גם בחודש הבא» ⇒ 10.4, «…גם/אפילו אחרי פסח» ⇒ «אחרי פסח (5.5)» — המועד שנשלל נרשם.
תיקון: «גמ/אפילו» נוספו למילות-המילוי של הלקסיקון האחד (_NEG_NOW_FILL_HE), ו-«even/also» ל-_NEG_FILL_EN ⇒ כל
התבניות (עכשיו / לפני / אחרי / אחרי-חג) מכסות אותם. שער: fuzz «גם/אפילו» × 8 ביטויים (הרחבת שער 322).
🟡: «אשלם מחר, אולי אף פעם» / «…, maybe never» ⇒ הבטחה מבוטלת (UNKNOWN + כרטיס, בלי מועד).
"""
from __future__ import annotations

import re
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2027, 3, 25)


def _r(text, state="awaiting_date"):
    return respond(text, replace(build_ctx({"state": state}), today=TODAY))


def _d(text, state="awaiting_date"):
    r = _r(text, state)
    return r.requested_date or r.promise_date


EXPRS = ("מחר", "ב-15", "בשבוע הבא", "בחודש הבא", "אחרי פסח", "לפני פסח", "ביום ראשון", "בעוד שבוע")
PRE = ("לא אוכל לשלם גם {e}", "לא אוכל לשלם אפילו {e}", "לא אוכל גם {e}", "אני לא יכולה גם {e}",
       "לא יהיה לי כסף גם {e}", "לא אצליח אפילו {e}", "אין סיכוי גם {e}")


@pytest.mark.parametrize("state", ["awaiting_date", "idle"])
def test_gam_afilu_fuzz_grid(state):
    bad = []
    for e in EXPRS:
        pos = _d(f"אשלם {e}", state)
        bad += [t for t in (tp.format(e=e) for tp in PRE) if (got := _d(t, state)) is not None and got == pos]
    assert bad == [], f"{len(bad)}/{len(EXPRS) * len(PRE)}: {bad[:8]}"


EXPRS_EN = ("tomorrow", "next week", "next month", "on Sunday")


def test_even_also_en_grid():
    bad = []
    for e in EXPRS_EN:
        pos = _d(f"I'll pay {e}")
        for tp in ("I can't pay even {e}", "I won't manage even {e}", "I can't pay also {e}"):
            t = tp.format(e=e)
            if (got := _d(t)) is not None and got == pos:
                bad.append(t)
    assert bad == [], bad


@pytest.mark.parametrize(("text", "expected"), [
    ("אשלם גם מחר", date(2027, 3, 26)), ("גם מחר אשלם", date(2027, 3, 26)), ("אין בעיה גם מחר", date(2027, 3, 26)),
    ("לא אוכל היום, גם מחר אשלם", date(2027, 3, 26)), ("לא אוכל היום אבל גם מחר בסדר", date(2027, 3, 26)),
    ("I'll also pay tomorrow", date(2027, 3, 26)), ("no problem, also tomorrow", date(2027, 3, 26)),
    # השלול נמחק ⇒ החלופה גוברת (בבסיס: 28.3 = יום ראשון השלול)
    ("אני לא יכולה גם ביום ראשון, רק בשני", date(2027, 3, 29)),
])
def test_positive_gam_untouched(text, expected):
    assert _d(text) == expected


@pytest.mark.parametrize("text", ["אשלם מחר, אולי אף פעם", "I can't pay until after Passover, maybe never",
                                  "אשלם ב-15 ואולי בכלל לא", "I'll pay next week, perhaps never"])
@pytest.mark.parametrize("state", ["awaiting_date", "idle", "promised"])
def test_never_hedge_cancels_promise(text, state):
    r = _r(text, state)
    assert r.promise_date is None and r.requested_date is None and r.pause_until is None
    assert r.intent == Intent.UNKNOWN and Intent.PROMISE in r.secondary
    assert "promise_never_hedge" in r.tags and not r.auto_send and r.reply is None


@pytest.mark.parametrize(("text", "expected"), [
    ("אשלם מחר, לא אשכח אף פעם", date(2027, 3, 26)), ("אשלם מחר, אף פעם לא איחרתי", date(2027, 3, 26)),
    ("I'll pay tomorrow, I'm never late", date(2027, 3, 26)),
    ("I'll pay tomorrow, maybe never late again", date(2027, 3, 26)),
    ("אשלם מחר, אולי אף פעם לא אאחר", date(2027, 3, 26)),
    # «אשלם מחר אולי» הוצא במנהל 1060 (מבקר 868): «אולי» בסוף ⇒ hedged_promise, לא הבטחה עם מועד
])
def test_never_without_hedge_untouched(text, expected):
    assert _d(text) == expected


def test_source_lexicon_has_gam_afilu():
    src = Path(__file__).resolve().parents[1].joinpath("app", "conversation.py").read_text(encoding="utf-8")
    fill = re.search(r"_NEG_NOW_FILL_HE = \((.*?)\)\n", src, re.S).group(1)
    assert "|גמ|" in fill + "|" and "אפילו" in fill
    assert "|even|also)" in src and "_NEVER_HEDGE" in src
