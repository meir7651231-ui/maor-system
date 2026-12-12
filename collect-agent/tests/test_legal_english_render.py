"""גבי משפט · חוסמי הפעלה לתבניות האנגליות (team/legal-decision-en-templates-2026-12-12.md §3).

הנוסח האנגלי (app/templates_en_draft.py) מאושר — אבל מה שהלקוח מקבל נקבע ב**רינדור**: `templates.fields` ממלא
`{stop}`/`{plan_cta}`/שם-חסר בעברית, ו-`render_email` מוסיף שורת הסרה ופוטר בעברית. הבדיקות כאן על הפלט המרונדר:
xfail strict עד שהמנוע יוסיף רינדור לפי שפה (ואז strict יכריח להסיר את הסימון ולחבר את הסט החי).
"""
import re

import pytest

from app import templates
from app import templates_en_draft as draft

_HEB = re.compile(r"[א-ת]")
BIZ = "Studio Meir"


def _fields(**kw):
    base = dict(biz=BIZ, name="Dana Cohen", num="1001", amount_agorot=120000, currency="ILS",
                link="https://pay.example/x", unsub="https://g.example/u/x", short="https://g.example/s/A")
    base.update(kw)
    # כשהמנוע יוסיף פרמטר שפה ל-fields, הוא יתקבל כאן
    try:
        return templates.fields(**base, lang="en")
    except TypeError:
        return templates.fields(**base)


def _no_hebrew(text: str) -> bool:
    return not _HEB.search(text.replace(BIZ, ""))


def test_draft_wording_itself_is_english():
    """הנוסח עצמו (לפני רינדור) — אנגלית בלבד. עובר היום."""
    for steps in (draft.STEPS_EN, draft.STEPS_MULTI_EN):
        for s in steps:
            for f in s.__dataclass_fields__:
                if f != "key":
                    assert _no_hebrew(getattr(s, f)), (s.key, f)


@pytest.mark.xfail(strict=True, reason="חוסם A/C (§3): {stop}/{plan_cta}/שם-חסר ממולאים בעברית")
@pytest.mark.parametrize("two_way", [True, False])
@pytest.mark.parametrize("name", ["Dana Cohen", ""])
def test_rendered_english_sms_has_no_hebrew(two_way, name):
    f = _fields(two_way=two_way, name=name)
    for step in draft.STEPS_EN:
        sms = templates.render_sms(step, f)
        assert _no_hebrew(sms), sms
        assert re.search(r"(?i)\bstop\b|opt out|unsubscribe", sms), sms        # §30א: הוראת הסרה באנגלית


@pytest.mark.xfail(strict=True, reason="חוסם B (§3): render_email מוסיף שורת הסרה/פוטר/כפתור בעברית ו-dir=rtl")
def test_rendered_english_email_has_no_hebrew():
    f = _fields(two_way=True)
    for step in draft.STEPS_EN:
        subject, text, html = templates.render_email(step, f)
        assert _no_hebrew(subject) and _no_hebrew(text), text
        assert _no_hebrew(re.sub(r"<[^>]+>", " ", html)), html
        assert 'dir="rtl"' not in html
        assert re.search(r"(?i)unsubscribe", text)                            # §30א: קישור הסרה מוסבר באנגלית
