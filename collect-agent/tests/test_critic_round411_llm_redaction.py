"""מבקר סבב 411 — LLM בחו״ל (ר-9 מזעור) · תקיפת 632 (DDDDDD ✓ · EEEEEE ✓) ו-631.

632: אישור ללקוח מסומן ר-6 = בעלים בלבד (403 + יומן `owner_hold_send_refused`), overrides ביומן —
410 הפך לרגיל ע״י המנהל.
631: עמוד החייב בלי סכום/מועד לר-6/מצוקה.

LLM: `respond` שולח ל-`llm.classify` רק כשהכללים לא זיהו כוונה (UNKNOWN), אחרי `redact_for_llm`. בקרה: טלפון/כרטיס אשראי
⇒ [טלפון]; שם הלקוח כמילה עצמאית ⇒ [שם]; «הבת שלי בת 15» (minor) / מצוקה — מזוהים בכללים ולא יוצאים ל-LLM.

FFFFFF 🟡 · `app/conversation.py` → `redact_for_llm`: (א) שם הלקוח עם אות-שימוש — «תגידו **לדנה**», «זה **מכהן**»,
«**ודנה**» — לא מוסר (`(?<![\\w])` לא מתאים אחרי ל/מ/ו/ב/ה/ש/כ); גם תעתיק לטיני «Dana» עובר. (ב) כתובת מגורים
(«ברחוב הרצל 12 בחולון, דירה 4») יוצאת כמו שהיא. הצעה: לאפשר אות-שימוש אחת לפני השם (`(?<![\\w])[ובהלמשכ]?`),
ובמקרה ספק — לא לשלוח ל-LLM טקסט עם רחוב/מספר בית (או להסיר תבנית «רחוב/רח׳ X מספר»).

GGGGGG 🟡 · `app/conversation.py` → `respond` + `app/inbox.py` → `handle_customer` (קונטקסט ללא hold): לקוח שבעל העסק
סימן **קטין/ה** (ר-6) — כל הודעה לא-מזוהה שלו/שלה («שלום, זה הבן של דנה, אני לא יודע מה לעשות») נשלחת ל-LLM בחו״ל. מזעור
לגבי קטין/ה = לא לעבד בחו״ל בכלל. הצעה: תחת ר-6 (לפחות minor) — בלי LLM; UNKNOWN ⇒ כרטיס לבעל העסק כרגיל."""
from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.conversation import Context, OpenInvoice, redact_for_llm


class _Rec:
    def __init__(self):
        self.seen: list[str] = []

    def classify(self, text: str) -> str:
        self.seen.append(text)
        return "unknown"


def _ctx():
    return Context(today=date(2026, 12, 5), business="סטודיו מאיר", customer_name="דנה כהן",
                   invoices=(OpenInvoice("1001", 120000),))


def test_redaction_basics_control():
    out = redact_for_llm("דנה כהן כאן, 050-1234567, כרטיס 4580-1234-5678-9012, חשבונית 1001", _ctx())
    assert "דנה" not in out and "כהן" not in out and "050" not in out and "4580" not in out and "1001" not in out


@pytest.mark.parametrize("text,leak", [("תגידו לדנה שתחזור אליכם", "דנה"), ("שלום זה מכהן, בעניין השיעור", "כהן"),
                                       ("Dana here, about the lesson", "Dana"),
                                       ("אני גר ברחוב הרצל 12 בחולון, דירה 4", "הרצל 12")])
def test_redaction_prefixed_name_and_address(text, leak):
    assert leak not in redact_for_llm(text, _ctx())


def _held_unknown(svc, hold):
    rec = _Rec()
    svc.sync()
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbox.llm = rec
    if hold:
        svc.set_hold(1, hold)
    svc.inbound("sms", "050-1234567", "שלום, אני לא יודע מה לעשות עם זה")
    return rec.seen


def test_unheld_unknown_goes_to_llm_control(svc, fake_gi):
    assert _held_unknown(svc, None)


def test_minor_text_not_sent_to_llm(svc, fake_gi):
    assert _held_unknown(svc, "minor") == []


@pytest.mark.parametrize("text", ["I can't pay, I'm done", "please call me back about the dance class"])
def test_mgr633_latin_no_overredaction(text):
    """מנהל 633: התעתיק לא מוחק מילים אנגליות רגילות («can't» ≠ כהן, «done» ≠ דנה) — היה פוגע בסיווג."""
    assert redact_for_llm(text, _ctx()) == text
