"""גבי בדיקות · QA48 / QA48b — הפערים שנותרו פתוחים מול 153ffacd (26.12). xfail(strict) = פער פתוח; בקרות ירוקות.

נסגרו מאז הרישום: S4 «200 tomorrow and another 200 on Friday» (second_partial_promised, 13.11 בכרטיס) ו-S1 במהות
(«שליש מחר ושני שלישים בשבוע הבא» ⇒ 400 ₪ ל-9.11 + «היתרה 800 ₪ הובטחה עד 19.11»; הסט ציפה 15.11 — שאלת כיול של
«בשבוע הבא», לא פער)."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _r(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_he_split_adjacent_dates_closed_1033():
    # מנהל 1034: QA48b M2 «חצי מחר ואת השאר מחרתיים» נסגר במנהל 1033 (פיצול במועדים צמודים) — היה xfail מול 153ffacd.
    assert _r("חצי מחר ואת השאר מחרתיים").intent == Intent.PROMISE


@pytest.mark.parametrize("t", ["רבע עכשיו ושלושה רבעים ב-20 לחודש", "300 מחר ועוד 300 ביום חמישי"])
@pytest.mark.xfail(strict=True, reason="QA48 S2/S3: פיצול בעברית ⇒ UNKNOWN")
def test_he_split_recognized(t):
    assert _r(t).intent == Intent.PROMISE


@pytest.mark.parametrize("t", ["מחצית הסכום אעביר ביום רביעי", "I can do half of it on Friday"])
@pytest.mark.xfail(strict=True, reason="QA48 F1/F2: «מחצית» / «half of it» ⇒ לא חלקי")
def test_half_variants_partial(t):
    assert "partial_promise" in _r(t).tags


@pytest.mark.xfail(strict=True, reason="QA48 W1: «רק לא בשבת ובחגים» ⇒ UNKNOWN")
def test_shabbat_holidays_window():
    assert "time_window" in _r("רק לא בשבת ובחגים בבקשה").tags


@pytest.mark.xfail(strict=True, reason="QA48b T2: צד שלישי «בעלי לא ישלם, אין לו כסף» ⇒ UNKNOWN בלי השהיה")
def test_he_third_party_no_money_paused():
    assert _r("בעלי לא ישלם, אין לו כסף בכלל").intent != Intent.UNKNOWN


@pytest.mark.xfail(strict=True, reason="QA48b U2: «I might have paid» ⇒ «טוען/ת ששילם/ה» (נגד §18)")
def test_en_might_have_paid_not_claim():
    assert "טוען/ת ששילם/ה" not in (_r("I might have paid already, can you check?").owner_summary or "")


@pytest.mark.parametrize("t,tag", [("אשלם חצי מחר", "partial_promise"), ("אל תשלחו לי בלילה", "time_window"),
                                   ("I'll send 200 tomorrow and another 200 on Friday", "second_partial_promised")])
def test_controls(t, tag):
    assert tag in _r(t).tags


def test_control_he_maybe_paid_card():
    assert "לא בטוח" in (_r("אולי כבר שילמתי, תבדקו").owner_summary or "")
