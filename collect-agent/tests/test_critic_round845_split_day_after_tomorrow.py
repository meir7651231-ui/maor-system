"""מבקר 845 · IIIIIIIIIIIIIIIIIIIIIII 🟠: שארית 0db9e61d — פיצול כשהמועד השני «מחרתיים» / «היום … מחר».

«אשלם 300 מחר ו-300 ביום שישי» ⇒ 300 + «ועוד 300 עד 13.11» (תקין). אבל «אשלם 100 מחר ו-100 מחרתיים» / «אשלם 300 מחר
והשאר מחרתיים» ⇒ promise_date 10.11 (מחרתיים) ו-«היתרה נשארת פתוחה» — התשלום של מחר נבלע והמועד הראשון נדחה ליום;
«אשלם חצי מחר וחצי מחרתיים» ⇒ PROMISE בלי תגיות עד 10.11; «אשלם 100 היום ו-100 מחר» ⇒ 9.11 בלבד; «I'll pay 100
tomorrow and 100 the day after» / «אשלם 300 מחר ו-300 ב-20 לחודש» ⇒ החלק השני אובד.
בקרות: «אשלם 300 מחר ו-300 ביום שישי» / «אשלם 300 מחר ו-300 בעוד שבוע» ⇒ second_partial_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 100 מחר ו-100 מחרתיים", "אשלם 300 מחר והשאר מחרתיים", "אשלם חצי מחר וחצי מחרתיים",
         "אשלם 100 היום ו-100 מחר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIIIIIIIIIII: «100 מחר ו-100 מחרתיים» ⇒ 10.11 בלבד")
@pytest.mark.parametrize("text", CASES)
def test_split_keeps_both_dates(text):
    d = _d(text)
    first = "2026-11-08" if "היום" in text else "2026-11-09"
    assert str(d.promise_date) == first and ({"second_partial_promised", "rest_promised"} & set(d.tags)), (d.tags,)


@pytest.mark.parametrize("text", ["אשלם 300 מחר ו-300 ביום שישי", "אשלם 300 מחר ו-300 בעוד שבוע"])
def test_control(text):
    assert "second_partial_promised" in _d(text).tags
