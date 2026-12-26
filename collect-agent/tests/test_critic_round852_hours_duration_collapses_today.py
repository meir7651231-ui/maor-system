"""מבקר 852 · PPPPPPPPPPPPPPPPPPPPPPP 🟡: משך בשעות מעל 24 («תוך 48 שעות», «בעוד 30 שעות») ⇒ היום (8.11).

«אשלם תוך 48 שעות» / «I'll pay within 48 hours» ⇒ 8.11 במקום 10.11; «אשלם תוך 72 שעות» ⇒ 8.11 במקום 11.11; «אשלם בעוד 30
שעות» ⇒ 8.11 במקום 9.11 — המועד שנרשם מוקדם ביומיים-שלושה ממה שהלקוח ביקש, והתזכורת למחרת תגיע לפני שהזמן שהובטח עבר.
«אשלם בעוד 8 שעות» / «תוך 24 שעות» ⇒ 8.11 (תקין).
בקרות: «אשלם בעוד 8 שעות» ⇒ 8.11; «אשלם בעוד יומיים» ⇒ 10.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם תוך 48 שעות", "2026-11-10"), ("I'll pay within 48 hours", "2026-11-10"),
         ("אשלם תוך 72 שעות", "2026-11-11"), ("אשלם בעוד 30 שעות", "2026-11-09")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPPPPPPPP: «אשלם תוך 48 שעות» ⇒ 8.11")
@pytest.mark.parametrize(("text", "want"), CASES)
def test_hours_over_a_day(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.promise_date,)


@pytest.mark.parametrize(("text", "want"), [("אשלם בעוד 8 שעות", "2026-11-08"), ("אשלם בעוד יומיים", "2026-11-10")])
def test_control(text, want):
    assert str(_d(text).promise_date) == want
