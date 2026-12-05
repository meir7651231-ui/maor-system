"""מנהל 639 · מבקר 414 MMMMMM 🔴 + NNNNNN 🟡.

MMMMMM: פתיח לפני «הסר» («שלום, הסר», «היי הסר», «תודה, הסר», «הסר הסר») ⇒ היה unknown/thanks — הלקוח לא מוסר
(חוק התקשורת §30א). תוקן: `_OPTOUT_LEAD` (אותה רשימה סגורה של 637) + «תודה» אופציונלי + חזרה על מילת ההסרה.
NNNNNN: מעצים («ממש») / סיומת סגורה («תעזרו לי», «בבקשה») / הצגה עצמית («זו דנה») / «I'm depressed» ⇒ מצוקה.
"""
from __future__ import annotations

import pytest

from app import conversation as conv
from app.conversation import detect


def _i(t):
    return [x.value for x in detect(t)]


@pytest.mark.parametrize("t", ["שלום, הסר", "היי הסר", "תודה, הסר", "הסר הסר", "בוקר טוב, הסירו אותי",
                               "hi stop", "hello, unsubscribe", "thanks, stop please", "שלום זו דנה, הסר",
                               "דחוף הסר הסר הסר", "תודה רבה, הסר בבקשה"])
def test_greeting_optout(t):
    assert "opt_out" in _i(t), t


@pytest.mark.parametrize("t", ["שלום, להסיר את החיוב?", "היי, אפשר להסיר את הקנס?", "hi, can you remove the fee",
                               "תודה, שילמתי", "שלום, מתי התשלום?", "hi, stop by tomorrow?"])
def test_optout_no_overreach(t):
    assert "opt_out" not in _i(t), t


@pytest.mark.parametrize("t", ["שלום אני ממש במצוקה", "אני במצוקה, תעזרו לי", "אני במצוקה בבקשה",
                               "שלום זו דנה, אני במצוקה", "I'm depressed", "hello, I'm depressed",
                               "אני כל כך בדיכאון, עזרה", "i am so depressed please"])
def test_distress_variants(t):
    assert "distress" in _i(t), t


@pytest.mark.parametrize("t", ["אני במצוקה כלכלית, אפשר הסדר?", "הצילו, עוד תזכורת?",
                               "i'm depressed that the app crashed",
                               "מי אמר אני במצוקה?", "דחוף, מתי התשלום?"])
def test_distress_no_overreach(t):
    assert "distress" not in _i(t), t


def test_source_guard_closed_lists():
    # הפתיח/הסיומת רשימות סגורות — בלי «\w+» חופשי שיבלע משפטים שלמים
    assert r"\w+" not in conv._DISTRESS_LEAD and r"\w+" not in conv._OPTOUT_LEAD
    assert conv._OPTOUT_LEAD.endswith("{0,2}")
    assert r"\S+" not in conv._DISTRESS_TAIL
