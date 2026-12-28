"""מנהל 1029 — שני תיקונים בכרטיס ההבטחה.

(1) מבקר 842 · FFFFFFFFFFFFFFFFFFFFFFF: הבטחה באחוז מעל 100% («אשלם 150% מחר») הייתה PROMISE בלי תגים — «התחייב/ה לשלם
    עד 9.11» כאילו הכול בסדר, בזמן ש«אשלם 1500 מחר» מקבל ⚠️ מעל-היתרה (1015). עכשיו: `promise_over_balance` + ⚠️ בכרטיס,
    בלי לקבוע סכום (promised_agorot נשאר None, אין partial_promise). הסיווג, המועד וההשהיה לא משתנים.
(2) שארית 1028 (א): «אשלם 600 היום והשאר מחרתיים» נקרא כהבטחה למחרתיים — ההשהיה עד 10.11, התשלום של היום אבד והיתרה
    «נשארת פתוחה». עכשיו כמו «…היום והשאר מחר» (1020): מועד ראשון היום, היתרה הובטחה עד מחרתיים.
"""
from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000, today=None):
    ctx = build_ctx({"total": total, "name": "דנה כהן"})
    return respond(text, replace(ctx, today=today) if today else ctx)


OVER = [
    ("אשלם 150% מחר", "150%", "1,800 ₪"),
    ("אשלם 200% מחר", "200%", "2,400 ₪"),
    ("אשלם 101% מחר", "101%", "1,212 ₪"),
    ("אשלם 100.5% מחר", "100.5%", "1,206 ₪"),
    ("אשלם 120% ביום שישי", "120%", "1,440 ₪"),
    ("אשלם 150 אחוז מחר", "150%", "1,800 ₪"),
    ("אשלם מחר 150%", "150%", "1,800 ₪"),
    ("I'll pay 150% tomorrow", "150%", "1,800 ₪"),
    ("I will pay 200 percent on Friday", "200%", "2,400 ₪"),
]


@pytest.mark.parametrize("text,label,amount", OVER)
def test_percent_over_100_warns(text, label, amount):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert "promise_over_balance" in d.tags, d.tags
    assert "partial_promise" not in d.tags
    assert d.promised_agorot is None
    assert d.owner_summary.startswith("⚠️ ")
    assert f"{label} מהחוב ({amount})" in d.owner_summary
    assert "יותר מיתרת החוב (1,200 ₪)" in d.owner_summary
    assert any("גבוה מיתרת החוב" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", ["אשלם 150% מחר", "אשלם 120% ביום שישי", "I'll pay 150% tomorrow"])
def test_over_100_keeps_date_and_pause(text):
    """רק הכרטיס והתג — המועד וההשהיה זהים להבטחה בלי האחוז."""
    d, base = _d(text), _d(text.replace("150% ", "").replace("120% ", ""))
    assert (d.promise_date, d.pause_until, d.stop) == (base.promise_date, base.pause_until, base.stop)
    assert d.reply == base.reply


NOT_OVER = [
    "אשלם 100% מחר",             # הכול — לא מעל
    "אשלם מאה אחוז מחר",
    "אשלם 50% מחר",              # חלקי (1026)
    "אשלם 150% הנחה מחר",        # לא אחוז מהחוב
    "אשלם 110% מהריבית מחר",
    "I'll pay 150% of the interest tomorrow",
    "אולי אשלם 150% מחר",        # היסוס
    "אשלם 150% מחר?",            # שאלה
    "אשלם 150% מחר והשאר ביום שישי",   # «השאר» — רשימת הדילוג של 1017
    "אשלם 150% מחר ו-50% ביום שישי",   # שני אחוזים
]


@pytest.mark.parametrize("text", NOT_OVER)
def test_not_touched(text):
    assert "promise_over_balance" not in _d(text).tags


def test_partial_percent_unchanged():
    d = _d("אשלם 50% מחר")
    assert "partial_promise" in d.tags and d.promised_agorot == 60000


def test_amount_over_balance_unchanged():
    d = _d("אשלם 1500 מחר")
    assert "promise_over_balance" in d.tags and "1,500 ₪ — יותר מיתרת החוב (1,200 ₪)" in d.owner_summary


def test_paid_claim_over_100_unchanged():
    d = _d("שילמתי 150%")
    assert d.intent is Intent.PAID_CLAIM and "promise_over_balance" not in d.tags


# ---------- (2) «היום … מחרתיים» ----------
TODAY, DAY2 = date(2026, 11, 8), "יום שלישי 10.11"   # build_ctx: היום = יום ראשון 8.11.2026

MAHRATAYIM = [
    "אשלם 600 היום והשאר מחרתיים",
    "אשלם 600 עכשיו והשאר מחרתיים",
    "אשלם 600 עכשיו ו-600 מחרתיים",
    "אשלם חצי היום והשאר מחרתיים",
    "חצי עכשיו וחצי מחרתיים",
    "אשלם 50% היום והשאר מחרתיים",
    "אשלם 600 היום והשאר עד מחרתיים",
]


@pytest.mark.parametrize("text", MAHRATAYIM)
def test_today_and_rest_day_after_tomorrow(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert {"partial_promise", "rest_promised", "now_split_promise"} <= set(d.tags), d.tags
    assert d.promise_date == TODAY          # המועד הראשון היום — לא מחרתיים
    assert d.promised_agorot == 60000
    assert f"היתרה 600 ₪ הובטחה עד {DAY2}" in d.owner_summary
    assert "נשארת פתוחה" not in d.owner_summary
    assert text in d.owner_summary          # ההודעה המקורית בכרטיס, לא הצורה הקנונית


def test_same_as_tomorrow_variant_but_later_rest():
    a, b = _d("אשלם 600 היום והשאר מחר"), _d("אשלם 600 היום והשאר מחרתיים")
    assert (a.promise_date, a.pause_until, a.tags) == (b.promise_date, b.pause_until, b.tags)
    assert "עד יום שני 9.11" in a.owner_summary and f"עד {DAY2}" in b.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם 600 היום והשאר מחרתיים?",     # שאלה
    "אשלם 600 היום ו-500 מחרתיים",      # לא משלים ליתרה
    "אשלם 600 מחרתיים",                 # בלי פיצול
])
def test_mahratayim_not_touched(text):
    d = _d(text)
    assert "now_split_promise" not in d.tags and "rest_promised" not in d.tags


def test_day_after_tomorrow_is_saturday_not_touched():
    """היום חמישי ⇒ מחרתיים = שבת ⇒ לא מנרמלים (כמו «מחר = שבת» ב-1020)."""
    d = _d("אשלם 600 היום והשאר מחרתיים", today=date(2026, 11, 12))
    assert "now_split_promise" not in d.tags
