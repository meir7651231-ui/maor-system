"""מבקר סבב 593 · PPPPPPPPPPPPP 🟡 (גבי מנוע) — הבטחה **מותנית בהנחה** ⇒ promise רגיל: התנאי נבלע, בעל העסק לא שומע.

«תעשו לי הנחה» לבדה ⇒ unknown + כרטיס («לא זיהיתי»). אבל כשהבקשה מוצמדת למועד — «אם תורידו ל-1000 אשלם מחר», «אשלם
היום אם תוותרו על 200», «תעשו לי הנחה ואשלם היום», «אני אשלם מחר בתנאי שתורידו את הריבית», «I'll pay today if you give
me a discount», «give me 20% off and I'll pay tomorrow» ⇒ intent=promise, escalate=none. מקצה לקצה (אומת, SMS): «אם
תורידו ל-1000 אשלם מחר» ⇒ needs_owner=0, paused_reason=promise:until=2026-11-10, תקציר לבעל העסק «התחייב/ה לשלם עד
יום שני 9.11» (בלי התנאי), וטיוטה «תודה דנה! רשמנו שהתשלום צפוי עד יום שני 9.11…» — אישורה נקרא אצל הלקוחה כהסכמה
להצעה הנגדית (1,000 במקום 1,200), ובעל העסק לא ידע שהייתה הצעה. אחרי 9.11 התזכורות חוזרות על 1,200 ⇒ «אבל הסכמתם».
ביקורת: «אשלם מחר» ⇒ promise (נכון); «תעשו לי הנחה» ⇒ כרטיס.
רכיב: app/conversation.py → זיהוי הבטחה (`Intent.PROMISE`) — תנאי («אם/בתנאי ש/if») + בקשת הנחה/הורדה/ויתור באותה הודעה
⇒ לא promise נקי: escalate + כרטיס «הצעה נגדית», בלי אישור מועד ללקוח.
"""
from __future__ import annotations

import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

_CONDITIONAL = ["אם תורידו ל-1000 אשלם מחר", "אשלם היום אם תוותרו על 200", "תעשו לי הנחה ואשלם היום",
                "אני אשלם מחר בתנאי שתורידו את הריבית", "I'll pay today if you give me a discount",
                "give me 20% off and I'll pay tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_control_plain_promise():
    assert _d("אשלם מחר").intent == Intent.PROMISE


def test_control_discount_alone_goes_to_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "תעשו לי הנחה")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPP: הבטחה מותנית בהנחה ⇒ promise נקי, escalate=none")
@pytest.mark.parametrize("text", _CONDITIONAL)
def test_conditional_discount_promise_escalates(text):
    d = _d(text)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate)


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPP: מקצה לקצה — needs_owner=0, תקציר «התחייב/ה» בלי התנאי")
def test_inbound_counter_offer_reaches_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אם תורידו ל-1000 אשלם מחר")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
