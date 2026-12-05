"""מנהל 640 · «הבא» 5 של 639 — פתיח סגור לפני **שאר** התבניות המעוגנות («^…$») של הסרה/קטין/מספר-שגוי.

639 תיקן רק את מילת ההסרה הבסיסית («שלום, הסר»). נשארו מעוגנות בלי פתיח: «נא להסיר», «עזוב אותי», «תשכחו ממני»,
«נמאס», «חלאס», «אל תכתבו לי», «לא מעוניין», «unsub», «delete me», «תמחקו אותו», «די להודעות», «בן 15», «לא אני, טעות».
ניסוח עם «שלום»/«היי»/«תודה» לפניהן ⇒ היה unknown/thanks: הלקוח לא הוסר (חוק התקשורת §30א), קטין/ה המשיך/ה לקבל
תזכורות גבייה, ומספר שגוי לא כובד. תוקן: `_ANCHOR_LEAD` (= «תודה» אופציונלי + `_OPTOUT_LEAD` הסגור של 637–639).
"""
from __future__ import annotations

import pytest

from app import conversation as conv
from app.conversation import detect


def _i(t):
    return [x.value for x in detect(t)]


OPTOUT = ["תודה, נא להסיר", "שלום, עזוב אותי", "תודה, תשכחו ממני", "שלום תשכחו ממני", "היי נמאס", "שלום, נמאס לי",
          "תודה, אל תכתבו לי", "היי לא מעוניין", "תודה, לא מעוניינת", "תודה, חלאס", "שלום, לא מעניין אותי",
          "שלום, unsub", "hi, unsub", "hi, delete me", "שלום, תמחקו אותו", "תודה, הסר בבקשה", "שלום, די להודעות",
          "בוקר טוב, די תפסיקו"]


@pytest.mark.parametrize("t", OPTOUT)
def test_greeting_before_anchored_optout(t):
    assert "opt_out" in _i(t), t


@pytest.mark.parametrize("t", ["שלום, בן 15", "היי בת 16", "תודה, בת 15"])
def test_greeting_before_anchored_minor(t):
    assert "minor" in _i(t), t


@pytest.mark.parametrize("t", ["שלום, לא אני, טעות", "תודה, לא אני טעות"])
def test_greeting_before_anchored_wrong_person(t):
    assert "wrong_person" in _i(t), t


def test_greeting_before_anchored_dispute():
    assert "dispute" in _i("היי, אני לא משלם")


@pytest.mark.parametrize("t", ["היי, לא מעוניין בפריסה", "תודה, לא מעוניין בהסדר", "שלום, בן כמה אתה?",
                               "שלום, נמאס לי מהחוב הזה אבל אשלם", "תודה, זה בסדר", "זה בן 15",
                               "שלום, לא אני שילמתי, אשתי", "שלום, להסיר את החיוב?"])
def test_no_overreach(t):
    got = _i(t)
    assert not ({"opt_out", "minor", "wrong_person"} & set(got)), (t, got)


@pytest.mark.parametrize("t", ["עזוב אותי", "בן 15", "לא אני, טעות", "unsub", "לא מעוניין"])
def test_bare_forms_unchanged(t):
    assert _i(t) != ["unknown"], t


def test_source_guard_anchor_lead():
    # פתיח סגור (בלי «\w+» חופשי), ואף תבנית הסרה/קטין מעוגנת לא נשארה בלי הפתיח
    assert r"\w+" not in conv._ANCHOR_LEAD and conv._ANCHOR_LEAD.endswith(conv._OPTOUT_LEAD)
    src = open(conv.__file__, encoding="utf-8").read()
    for frag in ['^\\W*unsub', '^\\W*(?:עזוב|עזבי', '^\\W*נמאס(?:', '^\\W*(?:בנ|בת)\\s+(?:1[0-7]',
                 '^\\W*(?:נא|בבקשה|אנא)\\W+(?:להסיר', '^\\W*לא אני\\W+']:
        assert 'r"' + frag not in src, frag
