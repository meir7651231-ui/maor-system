"""מבקר 744 · KKKKKKKKKKKKKKKKKKK 🟠: תאריך-אלכסון באנגלית בסדר אמריקאי (חודש/יום) — נקרא הפוך או נזרק.

היום (בהקשר הבדיקה) = יום ראשון 8.11.2026. המנוע קורא כל «N/M» כיום/חודש בלבד:
- «I'll pay on 11/20» / «I'll pay on 11/20/2026» — 20 אינו חודש, הקריאה היחידה האפשרית היא 20.11 — אבל המנוע
  רושם «בלי תאריך», שואל «עד איזה תאריך בערך יהיה נוח לכם?» (אחרי שהלקוח/ה נתן/ה תאריך) ומשהה ל-11.11 בלבד.
- «I'll pay on 11/9» (מחר, 9.11) ⇒ «רשמנו שהתשלום צפוי עד יום שבת 11.9.2027» + `promise_over_limit` ובקשת אישור
  מבעל העסק — הבטחה של עשרה חודשים שהלקוח/ה לא נתן/ה, בעוד שהקריאה הסבירה (מחר) בתוך הטווח.
בקרות: «I'll pay on 20/11» ⇒ 20.11; «I'll pay on November 20» ⇒ 20.11; «אשלם ב-20.11» ⇒ 20.11 — תקין.
גבולי ולא נרשם: «I'll pay on 12/1» ⇒ 12.1 (דו-משמעי באמת; קריאת יום/חודש סבירה בישראל).
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

US_ONLY = ["I'll pay on 11/20", "I'll pay on 11/20/2026", "I will pay 11/20"]
CONTROLS = ["I'll pay on 20/11", "I'll pay on November 20", "אשלם ב-20.11"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKKK: «I'll pay on 11/20» ⇒ בלי תאריך + «עד איזה תאריך?»")
@pytest.mark.parametrize("text", US_ONLY)
def test_us_only_slash_date_is_read(text):
    d = _d(text)
    assert d.promise_date == date(2026, 11, 20), (d.promise_date, d.tags)


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKKK: «I'll pay on 11/9» ⇒ «צפוי עד 11.9.2027» + over_limit")
def test_us_order_tomorrow_not_read_as_ten_months_out():
    d = _d("I'll pay on 11/9")
    assert "promise_over_limit" not in d.tags and "2027" not in (d.reply or ""), (d.tags, d.reply)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_day_month_and_named_month(text):
    assert _d(text).promise_date == date(2026, 11, 20)
