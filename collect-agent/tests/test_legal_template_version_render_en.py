"""חוסם משפט D (legal-decision-en-templates-2026-12-12 · Grok 15.12): טביעת הגרסה של התבניות (`template_version`, ר-12)
חייבת לכלול גם את התבניות באנגלית — לא רק STEPS_EN/STEPS_MULTI_EN עצמם, אלא גם מה שהמנוע מוסיף סביבם ברינדור
האנגלי: הוראת ההסרה ב-SMS (Reply STOP / To opt out: use the link), ברירת המחדל לשם חסר («Dear customer»), ושורת
ההסרה/כפתור/פוטר במייל. לפני התיקון שינוי באחת המחרוזות האלה **לא** שינה את הגרסה ⇒ אישור שניתן לנוסח הישן נשאר בתוקף
לנוסח חדש. אותו דבר לעברית (STOP_REPLY/STOP_LINK, פוטר). מוטציה: כל patch כאן ⇒ גרסה אחרת.
"""
from __future__ import annotations

import pytest

from app import templates


def test_version_is_deterministic():
    assert templates.template_version() == templates.template_version()


@pytest.mark.parametrize("const,new", [
    ("STOP_REPLY_EN", "Reply STOP to unsubscribe"),
    ("STOP_LINK_EN", "Opt out at the link"),
    ("NAME_DEFAULT_EN", "Valued customer"),
    ("STOP_REPLY", "להסרה השיבו הסרה"),
    ("STOP_LINK", "להסרה: בקישור"),
])
def test_render_constants_change_the_version(monkeypatch, const, new):
    before = templates.template_version()
    monkeypatch.setattr(templates, const, new)
    assert templates.template_version() != before, f"{const} לא נכלל בטביעת הנוסחים"


@pytest.mark.parametrize("lang_fn", ["_render_email_en", "render_email"])
def test_email_footer_wording_changes_the_version(monkeypatch, lang_fn):
    before = templates.template_version()
    orig = getattr(templates, lang_fn)

    def patched(step, f):
        subj, text, html = orig(step, f)
        if lang_fn == "_render_email_en" or f.get("lang") != "en":
            text = text.replace("unsubscribe", "opt out").replace("להסרה", "להפסקה")
        return subj, text, html
    monkeypatch.setattr(templates, lang_fn, patched)
    assert templates.template_version() != before, lang_fn


def test_english_step_wording_still_changes_the_version(monkeypatch):
    before = templates.template_version()
    s0 = templates.STEPS_EN[0]
    patched = type(s0)(**{**{f: getattr(s0, f) for f in s0.__dataclass_fields__}, "email": s0.email + " "})
    monkeypatch.setattr(templates, "STEPS_EN", (patched, *templates.STEPS_EN[1:]))
    assert templates.template_version() != before
