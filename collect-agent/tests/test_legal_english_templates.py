"""גבי משפט · הבודק האוטומטי לצ'קליסט התבניות האנגליות (team/legal-checklist-english-templates.md, פריטי [א]).

רץ על **כל** סט תבניות אנגלי ב-`app/templates.py` (tuple של Step/MultiStep שהנוסח שלו באנגלית). כל עוד אין סט כזה —
נבדק רק שהעברית קיימת (הבודק מוכן); ברגע שהמנוע מוסיף סט אנגלי, כל הכללים חלים עליו בלי לגעת בקובץ הזה.
"""
import re

import pytest

from app import compliance, templates
from app.templates import MultiStep, Step

_HEB = re.compile(r"[֐-׿]")
_FIELD = re.compile(r"\{(\w+)\}")
BIZ = "Studio Meir"


def _texts(step):
    return [getattr(step, f) for f in step.__dataclass_fields__ if f != "key"]


def _is_english(steps) -> bool:
    return all(not _HEB.search(t) for s in steps for t in _texts(s))


def _sets():
    out = []
    for name in dir(templates):
        v = getattr(templates, name)
        if isinstance(v, tuple) and v and all(isinstance(s, (Step, MultiStep)) for s in v):
            out.append((name, v))
    return out


def _english_sets():
    return [(n, v) for n, v in _sets() if _is_english(v)]


def _hebrew_twin(steps):
    kind = type(steps[0])
    return templates.STEPS if kind is Step else templates.STEPS_MULTI


SAMPLE = dict(biz=BIZ, first="Dana", name="Dana Cohen", num="1001", amount="₪1,200",
              short="https://g.example/s/Ab3", link="https://pay.example/x", unsub="https://g.example/u/x",
              stop="Reply STOP to opt out", plan_cta="To arrange", count="2", nums="1001, 1002",
              lines="1001 — ₪600\n1002 — ₪600")


def _cases():
    sets = _english_sets()
    return [(n, s) for n, v in sets for s in v] or [pytest.param(None, None, id="no-english-set-yet")]


def test_checker_finds_hebrew_sets():
    """הבודק עצמו תקין: הוא מוצא את הסטים העבריים (ולכן ימצא גם אנגלי כשיתווסף)."""
    names = [n for n, _ in _sets()]
    assert "STEPS" in names and "STEPS_MULTI" in names


@pytest.mark.parametrize("name,step", _cases())
def test_english_template_legal_checklist(name, step):
    if step is None:
        return
    steps = dict(_sets())[name]
    twin = {s.key: s for s in _hebrew_twin(steps)}
    # §2: אותם שלבים, אותם שדות כמו העברית
    assert [s.key for s in steps] == [s.key for s in _hebrew_twin(steps)], name
    he = twin[step.key]
    for field in step.__dataclass_fields__:
        if field == "key":
            continue
        en_f, he_f = set(_FIELD.findall(getattr(step, field))), set(_FIELD.findall(getattr(he, field)))
        assert en_f == he_f, (name, step.key, field)
    # §1: SMS מתחיל בשם העסק; מייל — שם העסק בנושא ובחתימה
    sms_fields = [f for f in step.__dataclass_fields__ if f.startswith("sms")]
    for f in sms_fields:
        assert getattr(step, f).startswith("{biz}"), (name, step.key, f)
        assert "{stop}" in getattr(step, f), (name, step.key, f)          # §3: הסרה בכל SMS
    assert "{biz}" in step.subject and step.email.rstrip().endswith("{biz}")
    # §4: מסנן הניסוח — אחרי מילוי, אותם Rules כמו השירות (service.build_messages); «debt» אסורה בשני הראשונים
    debt_ok = templates.debt_word_allowed(step.key)
    sms_rules = compliance.Rules(business=BIZ, payment_link=SAMPLE["short"], doc_numbers=("1001", "1002"),
                                 max_sms_chars=templates.SMS_HARD_MAX, allow_debt_word=debt_ok)
    mail_rules = compliance.Rules(business="", payment_link=SAMPLE["link"], unsubscribe_url=SAMPLE["unsub"],
                                  channel="email", doc_numbers=("1001", "1002"), own_name=BIZ,
                                  allow_debt_word=debt_ok)
    checks = [(getattr(step, f).format(**SAMPLE), sms_rules) for f in sms_fields]
    checks.append((step.subject.format(**SAMPLE) + "\n" + step.email.format(**SAMPLE), mail_rules))
    for text, rules in checks:
        assert compliance.violations(text, rules) == [], (name, step.key, text)
        if not debt_ok:
            assert not re.search(r"\bdebts?\b", text, re.I), (name, step.key, text)
    # §5: אורך SMS
    for f in sms_fields:
        assert compliance.sms_units(getattr(step, f).format(**SAMPLE)) <= templates.SMS_HARD_MAX, (name, step.key, f)


def test_template_version_covers_english_sets():
    """§6 (ר-12): שינוי בתבנית אנגלית ⇒ גרסה חדשה ⇒ אישורים קודמים בטלים."""
    sets = _english_sets()
    if not sets:
        return
    before = templates.template_version()
    name, steps = sets[0]
    s0 = steps[0]
    patched = (type(s0)(**{**{f: getattr(s0, f) for f in s0.__dataclass_fields__}, "sms": s0.sms + " x"}), *steps[1:])
    orig = getattr(templates, name)
    try:
        setattr(templates, name, patched)
        assert templates.template_version() != before, f"{name} לא נכלל בטביעת הנוסחים"
    finally:
        setattr(templates, name, orig)


# ═══ תשובות שיחה באנגלית — `conversation.EN_APPROVED_TEMPLATES` (כוונה ⇒ גוף; frame מוסיף את שם העסק) ═══
# צ'קליסט §7. ריק עד אישור משפטי ⇒ הבדיקות ריקות-מוצדקות; ברגע שנכנסת תבנית — כולן חלות עליה.
from app import conversation as conv  # noqa: E402
from evals.harness import build_ctx  # noqa: E402

_NO_TEMPLATE = {conv.Intent.MINOR}     # לא מנהלים שיחה עם קטין (ר-6) — אין תשובה, גם לא באנגלית
_MONEY = re.compile(r"[₪$€]|\b(?:ILS|NIS|USD)\b|\d[\d,.]{2,}", re.I)


def _reply_cases():
    items = sorted(conv.EN_APPROVED_TEMPLATES.items(), key=lambda kv: kv[0].value)
    return items or [pytest.param(None, None, id="no-approved-english-reply-yet")]


@pytest.mark.parametrize("intent,body", _reply_cases())
def test_english_reply_template_legal_checklist(intent, body):
    if intent is None:
        return
    assert intent not in _NO_TEMPLATE, intent
    assert not _HEB.search(body), (intent, body)                       # תבנית אנגלית = אנגלית
    assert "http" not in body.lower(), (intent, body)                  # קישור רק מההקשר, לא קבוע בנוסח
    assert not _MONEY.search(body.replace("1201", "").replace("101", "").replace("100", "")), (intent, body)
    if intent == conv.Intent.OPT_OUT:                                  # אישור הסרה בלי בקשת תשלום (§30א)
        assert not re.search(r"\bpay", body, re.I), body
    for channel in ("sms", "email"):
        ctx = build_ctx({"business": BIZ, "channel": channel})
        framed = conv.frame(body, ctx)
        assert framed.startswith(BIZ)                                  # §1: זיהוי המלווה
        assert conv.check_reply(framed, ctx, intent) == [], (intent, channel, framed)
