"""מבקר 837 · AAAAAAAAAAAAAAAAAAAAAAA 🟡: «ב-» לפני «משך אחרי <תאריך>» ⇒ התאריך עצמו (מוקדם), המשך נבלע.

«אשלם שבוע אחרי יום שישי» ⇒ 20.11 ו-«אשלם יום אחרי יום שישי» ⇒ 14.11 (תקין). עם «ב-»: «אשלם בשבוע אחרי יום שישי» ⇒
13.11; «אשלם ביום שאחרי יום שישי» ⇒ 13.11; «אשלם ביומיים אחרי ה-10» ⇒ בלי תאריך — המועד שנרשם מוקדם בשבוע מזה שהובטח,
והתזכורות חוזרות לפני הזמן. גם «אשלם בשבוע, אחרי החג» (פסיק) ⇒ 15.11, אף ש-«אשלם בשבוע אחרי החג» ⇒ vague (שארית 1021).
בקרות: «אשלם שבוע אחרי יום שישי» ⇒ 20.11; «I'll pay the day after Friday» ⇒ 14.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם בשבוע אחרי יום שישי", "2026-11-20"), ("אשלם ביום שאחרי יום שישי", "2026-11-14"),
         ("אשלם ביומיים אחרי ה-10", "2026-11-12"), ("אשלם בשבוע, אחרי החג", "None")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAAAAAAA: «אשלם בשבוע אחרי יום שישי» ⇒ 13.11")
@pytest.mark.parametrize(("text", "want"), CASES)
def test_bet_duration_after_date(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "want"), [("אשלם שבוע אחרי יום שישי", "2026-11-20"),
                                            ("I'll pay the day after Friday", "2026-11-14")])
def test_control(text, want):
    assert str(_d(text).promise_date) == want
