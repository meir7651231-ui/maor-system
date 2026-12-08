"""הכרעת Grok 8.12 (משפט 8.12 §3ב): לקוח שכותב באנגלית מקבל תשובה באנגלית **רק מתבנית מאושרת מתורגמת**;
כל טיוטה אחרת ⇒ לבעל העסק (`auto_send=False`, תג `en_free_text`, פעולה «לתרגם/לערוך ולשלוח ידנית»).

לפני: «how can I pay?» / «who is this?» / «stop texting me» באנגלית ב-safe_auto ⇒ טיוטה בעברית יצאה לבד ללקוח
שלא קורא עברית. אין עדיין תבניות אנגליות מאושרות (`EN_APPROVED_TEMPLATES` ריק) ⇒ הכול באישור. ההסרה עצמה
(stop=permanent) לא נדחית — רק אישור הנוסח. ער״ן לא מושפעת. עברית / הודעה מעורבת ⇒ ביט-זהה. בלי העלאת הסלמה."""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

import app.conversation as conv
from app.conversation import (
    CRISIS_TAG,
    EN_APPROVED_TEMPLATES,
    EN_FREE_TEXT_TAG,
    Context,
    Intent,
    OwnerPolicy,
    Stop,
    respond,
    writes_english,
)

AUTO = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
               payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"))
EN = ["how can I pay?", "who is this?", "stop texting me", "send me the invoice again please", "I will pay tomorrow"]


def test_no_unapproved_templates_ship():
    assert EN_APPROVED_TEMPLATES == {}  # תבנית נכנסת רק אחרי אישור נוסח (משפט/הודעות)


@pytest.mark.parametrize("text", EN)
def test_english_draft_needs_owner(text):
    d = respond(text, AUTO)
    assert d.reply and d.auto_send is False and EN_FREE_TEXT_TAG in d.tags
    assert any("באנגלית" in a for a in d.owner_actions)


def test_english_was_auto_before_for_safe_intents():
    # הבקרה שמוכיחה שהשער הוא שמשנה: אותה כוונה בעברית עדיין יוצאת לבד ב-safe_auto
    assert respond("איך משלמים?", AUTO).auto_send is True
    assert respond("how can I pay?", AUTO).auto_send is False


def test_opt_out_still_immediate():
    d = respond("stop texting me", AUTO)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT


def test_crisis_untouched():
    d = respond("I want to die", AUTO)
    assert CRISIS_TAG in d.tags and EN_FREE_TEXT_TAG not in d.tags


@pytest.mark.parametrize("text", ["איך משלמים?", "אשלם מחר", "how much? כמה זה", "ok", "👍"])
def test_hebrew_mixed_and_short_untouched(text):
    assert EN_FREE_TEXT_TAG not in respond(text, AUTO).tags


def test_writes_english():
    assert writes_english("Who is this?") and not writes_english("מי זה? who") and not writes_english("123")


def test_approved_template_is_used_and_keeps_auto(monkeypatch):
    monkeypatch.setitem(conv.EN_APPROVED_TEMPLATES, Intent.HOW_TO_PAY, "You can pay here: LINK")
    d = respond("how can I pay?", AUTO)
    assert d.reply == "סטודיו נוגה: You can pay here: LINK" and d.auto_send is True and EN_FREE_TEXT_TAG not in d.tags


def test_contact_name_answer_needs_owner():
    # משימה 2 (Grok 8.12): «מי זה <שם>?» מול Context.contact_name — תשובה עם השם, תמיד באישור (משפט §3ד)
    ctx = replace(AUTO, doc_contacts=("דני כהן",))
    assert ctx.contact_name == "דני כהן"
    d = respond("מי זה דני?", ctx)
    assert "השם דני מופיע כאיש הקשר בחשבונית" in (d.reply or "") and d.auto_send is False
