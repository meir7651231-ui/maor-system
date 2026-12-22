"""מבקר 749 · PPPPPPPPPPPPPPPPPPP 🟠: «my mom is paying this» / «החברה שלי משלמת על זה» ⇒ UNKNOWN בלי השהיה.

משלם/ת-צד-שלישי בעתיד מזוהה כהבטחה ומשהה: «בעלי ישלם», «אבא שלי ישלם את זה», «my husband will pay» ⇒ PROMISE +
השהיה ל-11.11; «my dad is paying it tomorrow» ⇒ PROMISE עד 9.11. אבל בהווה, בלי מועד — «my mom is paying this»,
«my company is paying this», «החברה שלי משלמת על זה», «העבודה שלי משלמת את זה», ובלשון «the insurance will cover it» —
המנוע לא מזהה: UNKNOWN + Stop.NONE ⇒ התזכורת הבאה יוצאת כרגיל, ובעל העסק לא יודע שצריך אולי לפנות לגורם אחר
(חשבונית על שם החברה / הביטוח). בעברית «ביטוח לאומי ישלם» ⇒ PROMISE.
בקרות: «בעלי ישלם», «my husband will pay», «my dad is paying it tomorrow», «ביטוח לאומי ישלם» ⇒ השהיה.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

THIRD_PARTY = ["my mom is paying this", "my company is paying this", "החברה שלי משלמת על זה",
               "העבודה שלי משלמת את זה", "the insurance will cover it"]
CONTROLS = ["בעלי ישלם", "my husband will pay", "my dad is paying it tomorrow", "ביטוח לאומי ישלם"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPP: «my mom is paying this» ⇒ UNKNOWN + Stop.NONE")
@pytest.mark.parametrize("text", THIRD_PARTY)
def test_third_party_payer_pauses(text):
    d = _d(text)
    assert d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_third_party_future_pauses(text):
    assert _d(text).stop is not Stop.NONE


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPP: מקצה לקצה «החברה שלי משלמת על זה» ⇒ paused_reason=None")
def test_e2e_company_pays_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "החברה שלי משלמת על זה")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]


def test_e2e_control_husband_will_pay_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "בעלי ישלם")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]
