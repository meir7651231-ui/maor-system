"""התבניות האנגליות (Grok 9.12; הועברו ל-templates ב-12.12) עוברות את הבודק האוטומטי של legal ואינן מחוברות לשליחה.

סט התזכורות האנגלי יושב ב-`app/templates.py` (STEPS_EN / STEPS_MULTI_EN) ונכלל ב-`template_version()` (צ'קליסט §6);
`tests/test_legal_english_templates.py` רץ עליו ישירות. תשובות השיחה עדיין טיוטה (`EN_REPLY_DRAFTS`)."""
from __future__ import annotations

import re
from datetime import date

import pytest

from app import conversation as conv
from app import templates
from app import templates_en_draft as draft
from tests import test_legal_english_templates as legal

_HEB = re.compile(r"[֐-׿]")


@pytest.mark.parametrize("name,steps", [("STEPS_EN", draft.STEPS_EN), ("STEPS_MULTI_EN", draft.STEPS_MULTI_EN)])
def test_reminder_drafts_pass_legal_checker(name, steps):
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


def test_english_sets_live_in_templates_and_legal_checker_sees_them():
    assert draft.STEPS_EN is templates.STEPS_EN and draft.STEPS_MULTI_EN is templates.STEPS_MULTI_EN
    assert {n for n, _ in legal._english_sets()} == {"STEPS_EN", "STEPS_MULTI_EN"}


def test_final_subject_is_last_automatic_reminder():
    """legal (675f2bf4) §2: נושא התזכורת האחרונה באנגלית = «Last automatic reminder» (בלי «automatic» ⇒ warning_letter).
    שם העסק חייב להופיע בנושא (§1), ולכן הנוסח הוא «Last automatic reminder: …»."""
    for steps in (templates.STEPS_EN, templates.STEPS_MULTI_EN):
        final = {s.key: s for s in steps}["final"]
        assert final.subject.split(":")[0] == "Last automatic reminder", final.subject
        assert "{biz}" in final.subject


def test_english_sets_not_wired_to_sending():
    """עדיין לא פעיל: השירות שולח רק מ-STEPS / STEPS_MULTI; EN_APPROVED_TEMPLATES ריק; אנגלית ⇒ כרטיס."""
    import inspect

    from app import service
    assert "STEPS_EN" not in inspect.getsource(service) and "STEPS_MULTI_EN" not in inspect.getsource(service)
    assert conv.EN_APPROVED_TEMPLATES == {}
    ctx = conv.Context(today=date(2026, 12, 7), business="Studio", customer_name="Dana", payment_link="https://p.x/1")
    d = conv.respond("STOP", ctx)
    assert conv.EN_FREE_TEXT_TAG in d.tags and not d.auto_send


def test_template_version_includes_english(monkeypatch):
    """צ'קליסט §6 (ר-12): שינוי בנוסח אנגלי ⇒ גרסה חדשה (גם הסט המרובה)."""
    for name in ("STEPS_EN", "STEPS_MULTI_EN"):
        steps = getattr(templates, name)
        before = templates.template_version()
        patched = (steps[0].__class__(**{**steps[0].__dict__, "sms": steps[0].sms + " x"}), *steps[1:])
        monkeypatch.setattr(templates, name, patched)
        assert templates.template_version() != before, name
        monkeypatch.undo()
