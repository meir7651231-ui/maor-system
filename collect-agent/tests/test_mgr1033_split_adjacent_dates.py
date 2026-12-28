"""מנהל 1033 (מבקר 845 · IIIIIIIIIIIIIIIIIIIIIII): פיצול לשני תשלומים במועדים צמודים — מועד ההבטחה הוא **הראשון**.

היה: «אשלם 100 מחר ו-100 מחרתיים» ⇒ promise_date 10.11 (מחרתיים), «היתרה נשארת פתוחה», התשלום של מחר נבלע;
«אשלם חצי מחר וחצי מחרתיים» ⇒ הבטחה בלי תגיות; «אשלם 100 היום ו-100 מחר» ⇒ 9.11 בלבד.
"""
from datetime import date, timedelta

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TODAY = date(2026, 11, 8)


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,first,tag,second_txt", [
    ("אשלם 100 מחר ו-100 מחרתיים", 1, "second_partial_promised", "ועוד 100 ₪ עד יום שלישי 10.11"),
    ("אשלם 100 היום ו-100 מחר", 0, "second_partial_promised", "ועוד 100 ₪ עד יום שני 9.11"),
    ("אשלם היום 100 ומחר 100", 0, "second_partial_promised", "ועוד 100 ₪ עד יום שני 9.11"),
    ("אשלם 100 מחר. מחרתיים 100", 1, "second_partial_promised", "ועוד 100 ₪ עד יום שלישי 10.11"),
    ("אשלם 300 מחר והשאר מחרתיים", 1, "rest_promised", "היתרה 900 ₪ הובטחה עד יום שלישי 10.11"),
    ("אשלם חצי מחר וחצי מחרתיים", 1, "rest_promised", "היתרה 600 ₪ הובטחה עד יום שלישי 10.11"),
])
def test_first_date_kept_and_second_on_card(text, first, tag, second_txt):
    d = _d(text)
    fd = TODAY + timedelta(days=first)
    assert d.intent is Intent.PROMISE and d.promise_date == fd, (d.intent, d.promise_date)
    assert d.pause_until == fd + timedelta(days=1)
    assert tag in d.tags and "partial_promise" in d.tags, d.tags
    assert second_txt in d.owner_summary, d.owner_summary
    # הטיוטה ללקוח נוקבת במועד הראשון — לא דוחה אותו ביום
    assert f"{fd.day}.{fd.month}" in d.reply, d.reply


@pytest.mark.parametrize("text,expect", [
    # בלי חלק-תשלום בשתי הפסוקיות / היסוס / שאלה / שלילה ⇒ כמו לפני 1033
    ("אשלם מחר או מחרתיים", date(2026, 11, 10)),
    ("אשלם 100 מחר ו-100 מחרתיים?", date(2026, 11, 10)),
    ("אשלם 100 מחר ואולי 100 מחרתיים", date(2026, 11, 9)),
    ("אשלם 100 מחר, מקסימום מחרתיים", date(2026, 11, 9)),
    ("אשלם 1200 מחר, לא מחרתיים", date(2026, 11, 9)),
    ("לא היום, אשלם 100 מחר", date(2026, 11, 9)),
])
def test_not_a_split_unchanged(text, expect):
    d = _d(text)
    assert d.promise_date == expect, d.promise_date
    assert not {"second_partial_promised", "rest_promised"} & set(d.tags), d.tags


def test_paid_part_and_rest_promised_unchanged():
    # עבר + הבטחה ליתרה — מסלול 847, לא נוגעים
    d = _d("שילמתי 100 היום ו-100 אשלם מחר")
    assert d.intent is Intent.PAID_CLAIM and d.promise_date == date(2026, 11, 9)


@pytest.mark.parametrize("text", ["אשלם 300 מחר ו-300 ביום שישי", "אשלם 300 מחר והשאר ביום שישי",
                                  "אשלם חצי מחר וחצי ביום שישי"])
def test_far_dates_unchanged(text):
    d = _d(text)
    assert d.promise_date == date(2026, 11, 9) and {"second_partial_promised", "rest_promised"} & set(d.tags)


@pytest.mark.parametrize("text", ["אשלם 600 היום והשאר מחר", "אשלם חצי היום וחצי מחר", "אשלם 600 עכשיו ו-600 מחרתיים",
                                  "אשלם 50% היום והשאר מחר"])
def test_today_covering_split_stays_on_1020_path(text):
    # «היום … והשאר מחר» שמשלים את היתרה — מסלול 1020 (now_split_promise), 1033 לא נוגע
    d = _d(text)
    assert d.promise_date == TODAY and {"rest_promised", "now_split_promise"} <= set(d.tags), d.tags


@pytest.mark.parametrize("text,expect", [
    ("אני בחופשה עד 15.11. אשלם ב-20 לחודש", date(2026, 11, 20)),
    ("המשכורת נכנסת ב-10 לחודש, אשלם ב-12", date(2026, 11, 12)),
])
def test_numeric_dates_are_not_payment_parts(text, expect):
    assert _d(text).promise_date == expect
