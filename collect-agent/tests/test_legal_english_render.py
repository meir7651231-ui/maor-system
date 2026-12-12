"""גבי משפט · חוסמי הפעלה לתבניות האנגליות (team/legal-decision-en-templates-2026-12-12.md §3).

הנוסח האנגלי (app/templates_en_draft.py) מאושר — אבל מה שהלקוח מקבל נקבע ב**רינדור**: `templates.fields` ממלא
`{stop}`/`{plan_cta}`/שם-חסר בעברית, ו-`render_email` מוסיף שורת הסרה ופוטר בעברית. הבדיקות כאן על הפלט המרונדר:
מנהל 792: `fields(..., lang="en")` + רינדור לפי שפה — ה-xfail הוסרו. הסט עדיין לא מחובר לשליחה.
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
    return templates.fields(**base, lang="en")


def _no_hebrew(text: str) -> bool:
    return not _HEB.search(text.replace(BIZ, ""))


def test_draft_wording_itself_is_english():
    """הנוסח עצמו (לפני רינדור) — אנגלית בלבד. עובר היום."""
    for steps in (draft.STEPS_EN, draft.STEPS_MULTI_EN):
        for s in steps:
            for f in s.__dataclass_fields__:
                if f != "key":
                    assert _no_hebrew(getattr(s, f)), (s.key, f)


@pytest.mark.parametrize("two_way", [True, False])
@pytest.mark.parametrize("name", ["Dana Cohen", ""])
def test_rendered_english_sms_has_no_hebrew(two_way, name):
    f = _fields(two_way=two_way, name=name)
    for step in draft.STEPS_EN:
        sms = templates.render_sms(step, f)
        assert _no_hebrew(sms), sms
        assert re.search(r"(?i)\bstop\b|opt out|unsubscribe", sms), sms        # §30א: הוראת הסרה באנגלית


def test_rendered_english_email_has_no_hebrew():
    f = _fields(two_way=True)
    for step in draft.STEPS_EN:
        subject, text, html = templates.render_email(step, f)
        assert _no_hebrew(subject) and _no_hebrew(text), text
        assert _no_hebrew(re.sub(r"<[^>]+>", " ", html)), html
        assert 'dir="rtl"' not in html
        assert re.search(r"(?i)unsubscribe", text)                            # §30א: קישור הסרה מוסבר באנגלית


# ═══ מנהל 792 — נעילות נוספות על הרינדור לפי שפה ═══
def test_hebrew_default_is_unchanged():
    """ברירת המחדל (בלי lang) ביט-זהה: אותם שדות, בלי מפתח lang, אותה הוראת הסרה עברית."""
    base = dict(biz=BIZ, name="", num="1001", amount_agorot=120000, currency="ILS",
                link="https://pay.example/x", unsub="https://g.example/u/x", two_way=True)
    f = templates.fields(**base)
    assert "lang" not in f and f["stop"] == templates.STOP_REPLY and f["first"] == "שלום"
    assert f == templates.fields(**base, lang="he")
    _, text, html = templates.render_email(templates.STEPS[0], f)
    assert "להסרה מתזכורות" in text and 'dir="rtl"' in html


def test_unknown_lang_is_rejected():
    with pytest.raises(ValueError):
        _fields_raw(lang="fr")


def _fields_raw(**kw):
    return templates.fields(biz=BIZ, name="Dana", num="1", amount_agorot=100, currency="ILS",
                            link="https://pay.example/x", unsub="https://g.example/u/x", **kw)


@pytest.mark.parametrize("two_way,expect", [(True, "Reply STOP to opt out"), (False, "To opt out: use the link")])
def test_english_stop_instruction_matches_sender_type(two_way, expect):
    """חוסם A: 2-way ⇒ «Reply STOP»; שם שולח אלפאנומרי ⇒ הפניה לקישור (אי אפשר להשיב)."""
    f = _fields(two_way=two_way)
    for step in draft.STEPS_EN:
        assert templates.render_sms(step, f).endswith(expect)


def test_english_missing_name_has_no_dangling_greeting():
    """חוסם C: שם חסר ⇒ «Hi,» / בלי פנייה, ובמייל «Dear customer,» — לא «Hi ,» / «: , » / «Hello Dear customer»."""
    f = _fields(name="")
    for step in (*draft.STEPS_EN, *draft.STEPS_MULTI_EN):
        fm = f if step in draft.STEPS_EN else templates.fields_multi(
            biz=BIZ, name="", invoices=[("1001", 5000), ("1002", 7000)], currency="ILS",
            link="https://pay.example/x", unsub="https://g.example/u/x", lang="en")
        sms = templates.render_sms(step, fm)
        assert " ," not in sms and ": ," not in sms and "  " not in sms, sms
        assert sms.startswith(f"{BIZ}: "), sms
        _, text, html = templates.render_email(step, fm)
        assert text.startswith("Dear customer,\n"), text
        assert "Hello Dear" not in html


def test_english_name_placeholder_in_business_name_is_not_rewritten():
    """ההשמטה נעשית על הנוסח, לא על הפלט: שם עסק שמכיל «{first}, » / «Hi ,» נשאר כמו שהוא."""
    f = templates.fields(biz="Hi , Ltd", name="", num="1", amount_agorot=100, currency="ILS",
                         link="https://pay.example/x", unsub="https://g.example/u/x", lang="en")
    assert templates.render_sms(draft.STEPS_EN[0], f).startswith("Hi , Ltd: Hi, invoice 1 ")


def test_english_multi_lines_and_count_fallback():
    invoices = [(str(1000 + i), 10000) for i in range(12)]
    f = templates.fields_multi(biz=BIZ, name="Dana Cohen", invoices=invoices, currency="ILS",
                               link="https://pay.example/x", unsub="https://g.example/u/x", two_way=True, lang="en")
    assert f["lines"].startswith("• Invoice 1000 — ") and _no_hebrew(f["lines"])
    for step in draft.STEPS_MULTI_EN:
        sms = templates.render_sms(step, f)
        assert "12 invoices" in sms and "1005" not in sms and _no_hebrew(sms)     # רשימה ארוכה ⇒ נוסח הספירה
        assert len(sms) <= templates.SMS_HARD_MAX
        _, text, html = templates.render_email(step, f)
        assert _no_hebrew(text) and "Unsubscribe from reminders" in html


def test_english_email_html_escapes_and_is_ltr():
    f = templates.fields(biz='A<b>&"Co', name="Dana <script>", num="1", amount_agorot=100, currency="ILS",
                         link="https://pay.example/x?a=1&b=2", unsub="https://g.example/u/x", lang="en")
    _, _, html = templates.render_email(draft.STEPS_EN[0], f)
    assert "<script>" not in html and "<b>" not in html
    assert html.startswith('<div dir="ltr" lang="en"') and ">Pay</a>" in html


def test_english_sms_length_within_legal_cap():
    f = _fields(two_way=True, name="Maximilian Cohen", num="INV-2026-000123", amount_agorot=123456789)
    for step in draft.STEPS_EN:
        assert len(templates.render_sms(step, f)) <= templates.SMS_HARD_MAX


def test_service_does_not_send_english_yet():
    """ההפעלה עצמה (חיבור לשפת הלקוח) = שלב נפרד: השירות לא מעביר lang לרינדור."""
    import pathlib
    src = pathlib.Path(templates.__file__).with_name("service.py").read_text(encoding="utf-8")
    assert 'lang="en"' not in src and "STEPS_EN" not in src
