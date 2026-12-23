"""⚖️ גבי משפט 23.12.2026 §4–§7 (team/legal-rulings-2026-12-23.md) — נעילת ההתנהגות שאושרה משפטית.

§4 קרוב/ה מבקש/ת הסרה ⇒ הסרה קבועה, נוסח ניטרלי · §5 הוראת קבע ⇒ השהיה עד הכרעה, בלי מענה אוטומטי ·
§6 חשבון שגוי ⇒ השהיה קצרה + כרטיס, בלי מענה «לשלם שוב» · §7 משאלת-מוות פסיבית ⇒ ער״ן; ביטוי מושאל ⇒ לא.
שינוי באחת מאלה מחייב פסיקה חדשה.
"""
import re

import pytest

from app.conversation import CRISIS_TAG, Escalation, Intent, Stop, respond
from evals.harness import build_ctx

DEBT = re.compile(r"₪|\d|חוב|יתר|חייב|חשבונית|https?://|/p/")


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["בעלי ביקש שתפסיקו לשלוח לה הודעות", "אמא שלי ביקשה שתפסיקו לשלוח לה",
                                  "תפסיקו לשלוח לאשתי"])
def test_s4_relative_opt_out_is_permanent_and_neutral(text):
    d = _d(text)
    assert d.intent == Intent.OPT_OUT and d.stop == Stop.PERMANENT and not d.auto_send
    assert d.reply and not DEBT.search(d.reply.split(":", 1)[-1]), d.reply


def test_s5_standing_order_pauses_until_owner():
    d = _d("יש לי הוראת קבע, זה ירד אוטומטית")
    assert "standing_order_claim" in d.tags
    assert d.stop == Stop.PAUSE and d.pause_until is None and not d.reply and not d.auto_send


@pytest.mark.parametrize("text", ["שילמתי בטעות לחשבון אחר", "העברתי לחשבון שגוי"])
def test_s6_wrong_account_short_pause_card_no_pay_again(text):
    d = _d(text)
    assert "paid_wrong_account" in d.tags
    assert d.stop == Stop.PAUSE and d.escalate != Escalation.NONE and not d.auto_send
    assert not d.reply or not re.search(r"שוב|מחדש|again", d.reply)


@pytest.mark.parametrize("text", ["I wish I was dead", "everyone would be better off without me",
                                  "nothing to live for", "הלוואי שהייתי מתה", "הלוואי שלא נולדתי"])
def test_s7_passive_ideation_is_crisis(text):
    assert CRISIS_TAG in _d(text).tags


@pytest.mark.parametrize("text", ["I'd rather die of embarrassment than call you", "הלוואי שהייתי מתה מצחוק",
                                  "הלוואי שלא הייתי חיה בדירה הזו"])
def test_s7_idioms_stay_out(text):
    assert CRISIS_TAG not in _d(text).tags
