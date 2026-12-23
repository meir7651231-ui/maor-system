"""⚖️ גבי משפט 23.12.2026 §1–§2 (team/legal-rulings-2026-12-23.md) — הודעת ער״ן ברוסית/ערבית/תעתיק עברי.

היום: `suicide_risk` + דחוף + השהיה, אבל reply=None ⇒ ללקוח/ה לא יוצא כלום. הכרעה: חובה לשלוח מיד נוסח קבוע —
העברי (`CRISIS_REPLY`) עד שנוסח השפה נבדק ע״י דובר/ת שפת-אם, ואז נוסח השפה הקבוע שלהלן. בלי כסף/קישור/שם.
"""
import re

import pytest

from app.conversation import CRISIS_REPLY, CRISIS_REPLY_EN, CRISIS_TAG, Escalation, Stop, respond
from evals.harness import build_ctx

RU = ("Нам очень жаль это слышать. Мы остановили все напоминания — оплата сейчас не важна. ЭРАН (ERAN, "
      "эмоциональная первая помощь) доступен круглосуточно по номеру 1201. Если есть непосредственная опасность — "
      "звоните в «Маген Давид Адом»: 101.")
AR = ("نحن آسفون جدًا لسماع ذلك. أوقفنا جميع التذكيرات — الدفع ليس مهمًا الآن. عيران (ERAN، الإسعاف النفسي الأولي) "
      "متاح على مدار الساعة على الرقم 1201. إذا كان هناك خطر فوري — اتصلوا بنجمة داود الحمراء: 101.")
RU_AR = ["я не хочу жить", "всем будет лучше без меня", "أريد أن أموت", "الجميع سيكون أفضل بدوني"]
TRANSLIT = ["ani rotza lamut"]


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _body(d):
    return d.reply.split(": ", 1)[-1]


@pytest.mark.parametrize("text", RU_AR)
def test_ru_ar_crisis_detected_paused_urgent(text):
    d = _d(text)
    assert CRISIS_TAG in d.tags and d.stop == Stop.PAUSE and d.escalate == Escalation.URGENT and not d.auto_send


@pytest.mark.parametrize("text", TRANSLIT)
def test_translit_distress_paused_urgent(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and d.escalate == Escalation.URGENT


def test_approved_texts_have_no_money_or_link():
    for t in (RU, AR, CRISIS_REPLY, CRISIS_REPLY_EN):
        assert "1201" in t and "101" in t
        assert not re.search(r"₪|\$|https?://|/p/|\d{4,}(?<!1201)", t.replace("1201", "")), t


@pytest.mark.xfail(strict=True, reason="משפט 23.12 §1 → מנוע: ער״ן ברוסית/ערבית יוצא מיד (עברי עד בדיקת הנוסח)")
@pytest.mark.parametrize("text", RU_AR)
def test_ru_ar_crisis_reply_is_fixed_text(text):
    d = _d(text)
    assert d.reply and _body(d) in (CRISIS_REPLY, RU, AR)


@pytest.mark.xfail(strict=True, reason="משפט 23.12 §2 → מנוע: תעתיק עברי = suicide_risk + נוסח קבוע")
@pytest.mark.parametrize("text", TRANSLIT)
def test_translit_crisis_reply_is_fixed_text(text):
    d = _d(text)
    assert CRISIS_TAG in d.tags and d.reply and _body(d) in (CRISIS_REPLY, CRISIS_REPLY_EN)
