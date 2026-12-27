"""מנהל 974 · מבקר 793 (🟠).

הבאג שתוקן: לקוח שדוחה את התשלום ביום — «לא אשלם היום, אשלם מחר», «היום לא אשלם, מחר כן», «I won't pay today, I'll
pay tomorrow» — נרשם כ«🔴 חולק/ת על החוב» בלי מועד, והתזכורות נעצרו. 973 סגר רק את ההמשך בלי פועל («…, מחר בטוח»).
עכשיו: (א) המשך שנפתח בפועל תשלום בגוף ראשון נקרא כמו שהוא; (ב) המועד שנשלל יכול לבוא לפני הפועל («היום לא אשלם»).
מתקבל רק כשיוצאת הבטחה עם מועד ששונה מהמועד שנשלל, ובהמשך אין שלילה / ספק / תנאי / סימן שאלה.
היום בהקשר הבדיקה: 8.11.2026 (ראשון).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "date"), [
    ("לא אשלם היום, אשלם מחר", "2026-11-09"), ("לא אשלם היום, אשלם ביום שישי", "2026-11-13"),
    ("לא אשלם היום. אשלם ב-15.11", "2026-11-15"), ("לא אשלם היום, נעביר מחר", "2026-11-09"),
    ("לא אשלם מחר, אשלם היום", "2026-11-08"),
    ("I won't pay today, I'll pay tomorrow", "2026-11-09"), ("I won't pay today, ill pay tomorrow", "2026-11-09"),
    ("we will not pay today, we'll pay Friday", "2026-11-13"),
])
def test_refusal_for_a_day_then_own_verb_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)
    assert text[:20] in (d.owner_summary or "")   # הציטוט לבעל העסק במילים של הלקוח


@pytest.mark.parametrize(("text", "date"), [
    ("היום לא אשלם, מחר כן", "2026-11-09"), ("היום לא אשלם, מחר בטוח", "2026-11-09"),
    ("היום לא אשלם, אשלם מחר", "2026-11-09"), ("מחר לא אשלם, ביום שישי", "2026-11-13"),
    ("today I won't pay, tomorrow for sure", "2026-11-09"), ("today I won't pay, I'll pay tomorrow", "2026-11-09"),
])
def test_fronted_day_refusal_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    # «…, אשלם מחר אם יהיה לי» / «…tomorrow if I can» הוצאו במנהל 1064 (מבקר 873) ⇒ hedged_promise
    "לא אשלם היום וגם לא מחר",
    # «…, אשלם מתישהו / כשיהיה לי / when I get paid» הוצאו במנהל 1066 (מבקר 874) ⇒ הבטחה עם מועד עמום (vague_date)
    "לא אשלם היום, אשלם מחר?",
    "לא אשלם היום, אשלם היום בערב",   # אותו מועד שנשלל
    "לא אשלם לכם, אשלם מחר לעורך דין",   # הפסוקית שנשללה אינה מועד
    "היום לא אשלם", "היום לא אשלם, מחר גם לא", "היום לא אשלם לכם, מחר כן",
    "I won't pay today, I won't pay tomorrow",
    "I won't pay today, I'll pay you never",
    "today I won't pay", "today I won't pay, tomorrow neither",
])
def test_still_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.promise_date is None, (d.intent, d.promise_date)


def test_hedged_own_verb_is_deferral_not_promise_985():
    # מנהל 985 (מבקר 795): היה ב«נשאר מחלוקת». העיקר של 974 נשמר — זו לא הבטחה ואין מועד; וזו גם לא מחלוקת.
    d = _d("לא אשלם היום, אולי אשלם מחר")
    assert d.intent is Intent.UNKNOWN and d.promise_date is None and "deferral_no_commitment" in d.tags


def test_legal_threat_still_wins():
    assert _d("I won't pay today, I'll sue you tomorrow").intent is Intent.LEGAL


# שארית 974 — נעול כ-xfail עד שייסגר
@pytest.mark.xfail(strict=True, reason="שארית 974: «tomorrow yes» / «today I'm not paying, …» עדיין לא הבטחה")
@pytest.mark.parametrize("text", ["I won't pay today, tomorrow yes", "today I'm not paying, tomorrow for sure"])
def test_remainder_974(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"
