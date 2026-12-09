"""טיוטת התבניות האנגליות (Grok 9.12) עוברת את הבודק האוטומטי של legal **לפני** הפעלה, ואינה פעילה.

מריצים את אותן פונקציות-בדיקה של `tests/test_legal_english_templates.py` (צ'קליסט §1–§7) על `app/templates_en_draft.py`,
דרך הזרקה זמנית ל-`templates` / `EN_APPROVED_TEMPLATES` — בלי לשנות את הנוסח החי, את `template_version()` או את
התשובות בפועל."""
from __future__ import annotations

import re
from datetime import date

import pytest

from app import conversation as conv
from app import templates
from app import templates_en_draft as draft
from tests import test_legal_english_templates as legal

_HEB = re.compile(r"[֐-׿]")


@pytest.fixture
def injected(monkeypatch):
    monkeypatch.setattr(templates, "STEPS_EN", draft.STEPS_EN, raising=False)
    monkeypatch.setattr(templates, "STEPS_MULTI_EN", draft.STEPS_MULTI_EN, raising=False)


@pytest.mark.parametrize("name,steps", [("STEPS_EN", draft.STEPS_EN), ("STEPS_MULTI_EN", draft.STEPS_MULTI_EN)])
def test_reminder_drafts_pass_legal_checker(injected, name, steps):
    assert [s.key for s in steps] == ["friendly", "plan_offer", "final"]
    for step in steps:
        legal.test_english_template_legal_checklist(name, step)


def test_reminder_drafts_are_english_and_mirror_wording():
    for steps in (draft.STEPS_EN, draft.STEPS_MULTI_EN):
        friendly, plan, final = steps
        assert all(not _HEB.search(t) for s in steps for t in legal._texts(s))
        assert "not been marked as paid" in friendly.sms and "ignore this message" in friendly.email   # §2
        assert "no extra cost" in plan.email                                                         # §2
        assert "last automatic reminder" in final.sms and "contact you personally" in final.email    # §2


@pytest.mark.parametrize("intent,body", sorted(draft.EN_REPLY_DRAFTS.items(), key=lambda kv: kv[0].value))
def test_reply_drafts_pass_legal_checker(intent, body):
    legal.test_english_reply_template_legal_checklist(intent, body)


def test_drafts_inactive():
    """טיוטה ⇒ לא פעילה: אין סט אנגלי ב-templates, EN_APPROVED_TEMPLATES ריק, הגרסה לא זזה, ואנגלית ⇒ כרטיס."""
    assert not hasattr(templates, "STEPS_EN") and not hasattr(templates, "STEPS_MULTI_EN")
    assert conv.EN_APPROVED_TEMPLATES == {}
    ctx = conv.Context(today=date(2026, 12, 7), business="Studio", customer_name="Dana", payment_link="https://p.x/1")
    d = conv.respond("STOP", ctx)
    assert conv.EN_FREE_TEXT_TAG in d.tags and not d.auto_send


def test_template_version_includes_english_once_activated(injected, monkeypatch):
    """תזכורת להפעלה (צ'קליסט §6): היום template_version מגבבת רק את העברית — בהפעלה חייבים להכליל את האנגלית."""
    before = templates.template_version()
    patched = (draft.STEPS_EN[0].__class__(**{**draft.STEPS_EN[0].__dict__, "sms": draft.STEPS_EN[0].sms + " x"}),
               *draft.STEPS_EN[1:])
    monkeypatch.setattr(templates, "STEPS_EN", patched, raising=False)
    assert templates.template_version() == before      # הטיוטה לא משנה גרסה — ההכללה היא שלב-הפעלה
