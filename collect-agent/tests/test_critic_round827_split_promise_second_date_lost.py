"""מבקר 827 · PPPPPPPPPPPPPPPPPPPPPP 🟠: הבטחה בשני תשלומים עם שני מועדים ⇒ המועד השני אבד («היתרה נשארת פתוחה»).

«I'll pay 300 tomorrow and 900 on Friday» / «אשלם 300 עכשיו והשאר ביום שישי» ⇒ PROMISE partial עד 9.11 / 8.11 —
לבעלים «היתרה 900 ₪ נשארת פתוחה», אף שהלקוח/ה התחייב/ה ליתרה ביום שישי 13.11; «אשלם מחר 300 ועוד 900 ביום שישי» /
«אשלם חצי מחר וחצי ביום שישי» ⇒ PROMISE 9.11 בלי סימון חלקי; «600 מחר ו-600 ביום שישי» ⇒ UNKNOWN. המקבילה בתשלום
שכבר בוצע תקינה: «שילמתי 300 והשאר ביום שישי» ⇒ PAID_CLAIM partial + rest_promised (13.11).
בקרה: «שילמתי 300 והשאר ביום שישי» ⇒ rest_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["I'll pay 300 tomorrow and 900 on Friday", "אשלם 300 עכשיו והשאר ביום שישי",
         "אשלם מחר 300 ועוד 900 ביום שישי", "אשלם חצי מחר וחצי ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPPPPP: «I'll pay 300 tomorrow and 900 on Friday» ⇒ אבד")
@pytest.mark.parametrize("text", CASES)
def test_split_promise_keeps_second_date(text):
    d = _d(text)
    assert "rest_promised" in d.tags or "13.11" in d.owner_summary, (d.intent, d.tags, d.owner_summary[:120])


def test_control_paid_then_rest():
    assert "rest_promised" in _d("שילמתי 300 והשאר ביום שישי").tags
