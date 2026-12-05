"""מנהל 648 (מבקר 419).

WWWWWW 🟡 · `app/morning.py` → `_summary`: «הסר» ⇒ טיוטת אישור-הסרה ממתינה — הסיכום היה needs_owner=0 /
pending_approval=0 ⇒ «אין מה לעשות». עכשיו: `replies_to_approve` (טיוטות פתוחות) + `urgent` (אותו קריטריון של
המייל הדחוף, `_open_urgent_count`). המפתחות הקיימים לא שינו משמעות (pending_approval = תזכורות בלבד).

VVVVVV 🟡 · `app/conversation.py` → `_DECEASED_EUPH`: «חנות אבי ז״ל — שילמתי» ⇒ deceased ללקוחה חיה. קרוב/ה ז״ל
בסמיכות לשם-עסק/הנצחה (רשימה סגורה) ⇒ לא פטירת בעל/ת הקו. פטירה אמיתית עדיין deceased.
"""
from __future__ import annotations

import pytest

from app.morning import _summary
from tests.test_critic_round419_morning_summary import _send


def test_optout_draft_counted_not_urgent(svc, fake_gi):
    _send(svc, "הסר")
    s = _summary(svc)
    assert s["replies_to_approve"] == 1
    assert s["pending_approval"] == 0          # תזכורות בלבד — משמעות לא השתנתה
    assert s["urgent"] == svc._open_urgent_count()


@pytest.mark.parametrize("text", ["אני במצוקה", "אני בן 15", "היא נפטרה מסרטן"])
def test_urgent_counted(svc, fake_gi, text):
    _send(svc, text)
    s = _summary(svc)
    assert s["urgent"] >= 1 and s["replies_to_approve"] >= s["urgent"]


def test_empty_summary_has_zero_new_keys(svc, fake_gi):
    s = _summary(svc)
    assert s["replies_to_approve"] == 0 and s["urgent"] == 0


@pytest.mark.parametrize("text", ["חנות אבי ז״ל — שילמתי",
                                  "שילמתי אתמול, מסעדת אמי ז\"ל",
                                  "המאפייה נקראת על שם אבי ז״ל, שילמתי",
                                  "כמו שאמר אבי ז״ל, משלמים בזמן. שילמתי",
                                  "העברתי מחשבון חברת אבא שלי ז״ל"])
def test_zl_business_or_memorial_not_death(svc, fake_gi, text):
    assert _send(svc, text) != "deceased"


@pytest.mark.parametrize("text", ["זה הטלפון של אבי ז״ל",
                                  "זה הטלפון של אבא ז״ל",
                                  "אמי ז״ל, זה היה המספר שלה",
                                  "זה הטלפון של המנוח"])
def test_real_mourning_still_deceased(svc, fake_gi, text):
    assert _send(svc, text) == "deceased"
