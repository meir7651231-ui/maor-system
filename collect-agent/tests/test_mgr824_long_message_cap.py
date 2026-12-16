"""מנהל 824 (נצפה ב-823): תקרת אורך למנוע השיחה.

הבאג: זמן הסיווג לינארי באורך ההודעה, ולמייל נכנס אין תקרת אורך ⇒ מייל של 30K תווים חסם worker כ-35 ש׳.
עכשיו: עד 4,000 תווים — ביט-זהה; מעל — קוראים רק התחלה + סוף (2 קריאות, בלי שער 605 ובלי LLM), ורק מחמירים:
כרטיס, שום דבר לא נשלח לבד, השהיה עד שבעל העסק קרא. הבדיקות סופרות קריאות ותווים (דטרמיניסטי), לא זמן.
"""
import re
from pathlib import Path

import pytest

import app.conversation as conv
from app.conversation import LONG_MESSAGE_CHARS_824 as CAP
from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

FILL = "קיבלתי את ההודעה שלכם לגבי החשבונית ורציתי לספר מה קרה אצלנו בחודש האחרון בעסק. "


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


def _long(n, head="", tail=""):
    body = (FILL * (n // len(FILL) + 1))[:n]
    return head + body + tail


@pytest.fixture
def calls(monkeypatch):
    seen = []
    orig = conv._respond_core

    def counted(*a, **k):
        seen.append((a[0], k))
        return orig(*a, **k)

    monkeypatch.setattr(conv, "_respond_core", counted)
    return seen


class _LLM:
    def __init__(self):
        self.n = 0

    def classify(self, text):
        self.n += 1
        return "unknown"


@pytest.mark.parametrize("n", [CAP + 1, 5000, 8001, 30_000, 300_000])
def test_work_is_bounded_for_any_length(calls, n):
    llm = _LLM()
    d = respond(_long(n), _ctx(), llm=llm)
    assert len(calls) <= 2, len(calls)
    assert sum(len(c[0]) for c in calls) <= 2 * CAP + 400
    assert all(c[1].get("llm") is None for c in calls) and llm.n == 0   # מזעור: מייל ארוך לא יוצא ל-LLM
    assert d.auto_send is False and d.escalate != Escalation.NONE
    assert d.stop == Stop.PAUSE and d.pause_until is None and d.next_state == State.AWAITING_OWNER
    assert {"partial_read", "long_message"} <= set(d.tags)
    assert any("ארוכה" in a and f"{n:,}" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", [
    "כמה אני חייבת?", "הסר", "אשלם ביום חמישי", "שילמתי אתמול בהעברה", FILL * 3,
    "איך משלמים? אני מאושפזת כרגע", _long(CAP - 1), _long(CAP - len("איך משלמים? "), head="איך משלמים? "),
])
def test_at_or_under_cap_is_unchanged(text, calls):
    assert len(text) <= CAP
    d = respond(text, _ctx())
    again = conv._unread_sentence_gate_605(text, _ctx(), conv._respond_gated_824(text, _ctx()))
    assert d == again
    assert "partial_read" not in d.tags and "long_message" not in d.tags


def test_exactly_cap_is_not_long(calls):
    d = respond(_long(CAP), _ctx())
    assert "partial_read" not in d.tags


@pytest.mark.parametrize("n", [CAP + 50, 6000, 8000, 30_000])
@pytest.mark.parametrize("stop_text", ["הסר", "תפסיקו לשלוח לי הודעות", "STOP"])
def test_opt_out_at_start_or_end_still_permanent(n, stop_text):
    for text in (_long(n, head=stop_text + ". "), _long(n, tail="\n" + stop_text)):
        d = respond(text, _ctx())
        assert d.stop == Stop.PERMANENT and Intent.OPT_OUT in d.all_intents, (d.intent, d.stop)
        assert d.next_state == State.OPTED_OUT and "long_message" not in d.tags and "partial_read" in d.tags


@pytest.mark.parametrize("n", [CAP + 50, 30_000])
@pytest.mark.parametrize("where", ["head", "tail"])
def test_hard_pause_is_kept_not_replaced(n, where):
    s = "העורך דין שלי יפנה אליכם"
    text = _long(n, head=s + ". ") if where == "head" else _long(n, tail="\n" + s)
    d = respond(text, _ctx())
    assert Intent.LEGAL in d.all_intents and d.stop != Stop.NONE
    assert "long_message" not in d.tags   # סיבת ההשהיה הקשה לא מוחלפת בסיבה רכה
    assert d.auto_send is False and "partial_read" in d.tags


@pytest.mark.parametrize("where", ["head", "tail"])
def test_promise_does_not_auto_release(where):
    s = "אשלם ביום חמישי"
    text = _long(9000, head=s + ". ") if where == "head" else _long(9000, tail="\n" + s)
    d = respond(text, _ctx())
    assert d.stop == Stop.PAUSE and d.pause_until is None and "long_message" in d.tags


def test_middle_is_not_read_but_reminders_are_held():
    """מה שבאמצע לא נקרא — ולכן ההשהיה: בעל העסק קורא לפני שתזכורת נוספת יוצאת."""
    text = _long(6000) + " הסר " + _long(6000)
    d = respond(text, _ctx())
    assert d.stop == Stop.PAUSE and d.next_state == State.AWAITING_OWNER and d.auto_send is False


def test_parts_cut_on_whitespace_and_cover_short_overflow():
    text = _long(CAP + 900)
    head, tail = conv._long_parts_824(text)
    assert head + tail == text            # עד 2×CAP: הכול נקרא, בשני חלקים
    assert text[len(head)].isspace()
    text = "א" * 50_000                    # בלי רווחים בכלל ⇒ חיתוך קשיח, בלי לולאה ארוכה
    head, tail = conv._long_parts_824(text)
    assert len(head) == CAP and len(tail) == CAP


def test_whitespace_only_long_message():
    d = respond(" " * 20_000, _ctx())
    assert d.auto_send is False and d.stop == Stop.PAUSE


# ═══ מקצה לקצה ═══
def _first_customer(svc):
    svc.sync()
    return svc.db.one("SELECT * FROM customers WHERE phone IS NOT NULL ORDER BY id LIMIT 1")


def test_e2e_long_sms_pauses_with_reason(svc, calls):
    cust = _first_customer(svc)
    svc.inbound("sms", cust["phone"], _long(30_000))
    assert len(calls) <= 4      # 2 להודעה; מסלולים פנימיים של התור לא מוסיפים קריאה על הטקסט המלא
    assert all(len(c[0]) <= CAP + 200 for c in calls)
    row = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cust["id"],))
    assert row["paused_reason"] == "long_message"


def test_e2e_long_message_keeps_hard_pause(svc):
    cust = _first_customer(svc)
    svc.inbound("sms", cust["phone"], "העורך דין שלי יפנה אליכם")
    before = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cust["id"],))["paused_reason"]
    svc.inbound("sms", cust["phone"], _long(9000))
    after = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cust["id"],))["paused_reason"]
    assert before in ("legal", "dispute") and after == before


def test_e2e_long_email_is_bounded_and_held(svc, calls):
    """המסלול שבו אין תקרת אורך בכניסה (`/webhooks/email`): 300K תווים ⇒ עדיין 2 קריאות קצרות + כרטיס + השהיה."""
    svc.sync()
    cust = svc.db.one("SELECT * FROM customers WHERE email IS NOT NULL AND email<>'' ORDER BY id LIMIT 1")
    out = svc.email_webhook(cust["email"], _long(300_000), "<long-824@example.com>")
    assert out["ok"] and not out.get("ignored")
    assert len(calls) <= 4 and all(len(c[0]) <= CAP + 200 for c in calls)
    row = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cust["id"],))
    assert row["paused_reason"] == "long_message"
    assert svc.db.one("SELECT COUNT(*) AS n FROM messages WHERE direction='in' AND needs_owner=1")["n"] >= 1


# ═══ הגנות מקור ═══
def test_source_guards():
    root = Path(__file__).resolve().parents[1]
    src = (root / "app/conversation.py").read_text(encoding="utf-8")
    body = src.split("def respond(", 1)[1].split("\ndef ", 1)[0]
    assert re.search(r"len\(text or \"\"\) > LONG_MESSAGE_CHARS_824", body)
    assert body.index("LONG_MESSAGE_CHARS_824") < body.index("_unread_sentence_gate_605")
    assert CAP == 4000                    # זהה ל-InboundIn.text (max_length) ב-app/main.py
    assert "text: str = Field(max_length=4000)" in (root / "app/main.py").read_text(encoding="utf-8")
    assert '"long_message"' in (root / "app/inbox.py").read_text(encoding="utf-8")
    assert "long_message:" in (root / "web/src/pages/Dashboard.tsx").read_text(encoding="utf-8")
