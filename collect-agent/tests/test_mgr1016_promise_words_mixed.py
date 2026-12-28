"""מנהל 1016: שארית 1015 (ה) + שארית 1014 (א).

(ה) סכום במילים אחרי פועל ההבטחה — «אשלם אלפיים מחר» על חוב של 1,200 ₪ — היה בלי שום סימון
(ה-RX של 760 / 1011 / 1014 קוראים רק ספרות). עכשיו נקרא כמו בספרות: מעל היתרה ⇒ ⚠️ promise_over_balance,
מתחת ליתרה ⇒ partial_promise, מטבע אחר ⇒ 💱 promise_foreign_currency.

(א) מטבע החוב + מטבע זר באותה הבטחה — «אשלם 300 דולר ו-500 שקל מחר» — היה בלי סימון, ובסדר ההפוך
partial «היתרה 700 ₪ נשארת פתוחה» שמתעלם מה-$300. עכשיו: 💱 עם שני הסכומים, בלי המרה ובלי partial.

הסיווג, המועד, ההשהיה והטיוטה ללקוח לא משתנים.
"""
import pytest

from app.conversation import Intent, _promise_words_to_digits_1016, _promised_mixed_currency_1016, respond
from evals.harness import build_ctx

OVER, PARTIAL, FX = "promise_over_balance", "partial_promise", "promise_foreign_currency"


def _d(text, total=120000, **kw):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,shown", [
    ("אשלם אלפיים מחר", "2,000 ₪"),
    ("אשלם מחר אלפיים", "2,000 ₪"),
    ("אעביר לך מחר אלפיים שקל", "2,000 ₪"),
    ("אשלם אלף וחמש מאות ביום שישי", "1,500 ₪"),
    ("אשלם שלושת אלפים מחר", "3,000 ₪"),
    ("אשלם אלפיים וחמש מאות שקל עד יום ראשון", "2,500 ₪"),
    ("אשלם אלפיים", "2,000 ₪"),                       # בלי מועד
    ("I'll pay two thousand tomorrow", "2,000 ₪"),
    ("I will pay fifteen hundred on friday", "1,500 ₪"),
])
def test_words_over_balance_flagged(text, shown):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert OVER in d.tags and PARTIAL not in d.tags
    assert d.promised_agorot is None
    assert d.owner_summary.startswith("⚠️ ") and shown in d.owner_summary
    assert "יותר מיתרת החוב (1,200 ₪)" in d.owner_summary
    assert any("גבוה מיתרת החוב" in a for a in d.owner_actions)


@pytest.mark.parametrize("text,agorot", [
    ("אשלם אלף מחר", 100000),
    ("אשלם שלוש מאות מחר", 30000),
    ("אשלם מאה מחר", 10000),
    ("אשלם ביום שני אלף", 100000),
    ("אשלם חמישים שקל מחר", 5000),                    # מתחת ל-100 — רק עם מטבע מפורש
    ("I'll pay three hundred tomorrow", 30000),
])
def test_words_partial(text, agorot):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert PARTIAL in d.tags and OVER not in d.tags
    assert d.promised_agorot == agorot
    assert "נשארת פתוחה" in d.owner_summary


def test_words_rest_promised_like_digits():
    a, b = _d("אשלם שלוש מאות מחר והשאר ביום שישי"), _d("אשלם 300 מחר והשאר ביום שישי")
    assert (a.tags, a.promised_agorot, a.promise_date) == (b.tags, b.promised_agorot, b.promise_date)
    assert "rest_promised" in a.tags


def test_words_foreign_currency():
    d = _d("אשלם אלפיים דולר מחר")
    assert FX in d.tags and OVER not in d.tags and PARTIAL not in d.tags
    assert d.owner_summary.startswith("💱 ") and "$2,000" in d.owner_summary


@pytest.mark.parametrize("text,ref", [
    ("אשלם אלפיים מחר", "אשלם מחר"),
    ("אשלם אלף מחר", "אשלם מחר"),
    ("אשלם 300 דולר ו-500 שקל מחר", "אשלם מחר"),
])
def test_date_pause_and_reply_unchanged(text, ref):
    a, b = _d(text), _d(ref)
    assert (a.intent, a.promise_date, a.pause_until, a.stop, a.reply) == (
        b.intent, b.promise_date, b.pause_until, b.stop, b.reply)


@pytest.mark.parametrize("text", [
    "אשלם מחר",
    "אשלם אלף ומאתיים מחר",              # בדיוק היתרה
    "אשלם אלף מאתיים מחר",
    "אשלם חמישים מחר",                   # מתחת ל-100 בלי מטבע — אולי לא סכום
    "אשלם מאה אחוז מחר",
    "אשלם אלף פעמים",
    "אשלם עד אלפיים מחר",                # תקרה — כמו «עד 2000»
    "אשלם ביום שני",
    "אשלם ביום שלישי",
    "I'll pay a hundred percent tomorrow",
    "I'll pay one day",
    "I'll pay a bit tomorrow",
])
def test_words_not_flagged(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert not {OVER, PARTIAL, FX} & set(d.tags) and d.promised_agorot is None


@pytest.mark.parametrize("text,intent", [
    ("אשלם אלפיים בחודש", Intent.PLAN_REQUEST),
    ("לא אשלם אלפיים", Intent.DISPUTE),
])
def test_words_other_intents_untouched(text, intent):
    d = _d(text)
    assert d.intent == intent and not {OVER, PARTIAL, FX} & set(d.tags)


def test_words_exact_balance_on_other_total():
    assert OVER not in _d("אשלם אלפיים מחר", total=200000).tags
    assert PARTIAL in _d("אשלם אלפיים מחר", total=500000).tags
    assert OVER in _d("אשלם אלף מחר", total=80000).tags


@pytest.mark.parametrize("text,shown", [
    ("אשלם 300 דולר ו-500 שקל מחר", "$300 + 500 ₪"),
    ("אשלם 500 שקל ו-300 דולר מחר", "500 ₪ + $300"),       # היה: partial 500 ₪ «היתרה 700 ₪ נשארת פתוחה»
    ("אשלם 300 דולר מחר ו-500 שקל ביום שישי", "$300 + 500 ₪"),
    ("I'll pay $300 and 500 nis tomorrow", "$300 + 500 ₪"),
    ("אשלם שלוש מאות דולר ו-500 שקל מחר", "$300 + 500 ₪"),
])
def test_mixed_currency_flagged(text, shown):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert FX in d.tags and PARTIAL not in d.tags and OVER not in d.tags
    assert d.promised_agorot is None
    assert d.owner_summary.startswith("💱 ") and shown in d.owner_summary
    assert "לא בוצעה המרה" in d.owner_summary
    assert any("במטבע החוב" in a for a in d.owner_actions)
    assert d.tags.count(FX) == 1


@pytest.mark.parametrize("text,tag", [
    ("אשלם 500 שקל מחר, הדולר עלה", PARTIAL),          # אין סכום בדולר
    ("אשלם 500 שקל מחר", PARTIAL),
    ("אשלם 300 מחר", PARTIAL),
    ("אשלם 300 דולר מחר", FX),                         # 1014 — נוסח הסיכום הישן
])
def test_mixed_does_not_steal(text, tag):
    d = _d(text)
    assert tag in d.tags and "חלק מהסכום במטבע" not in d.owner_summary


def test_mixed_helper_units():
    f = _promised_mixed_currency_1016
    assert f("אשלמ 300 דולר ו-500 שקל מחר") == "$300 + 500 ₪"
    assert f("אשלמ 300 דולר ו-500 שקל מחר", "USD") == "$300 + 500 ₪"   # חוב בדולר: השקל הוא המטבע הזר
    assert f("אשלמ 300 דולר ו-200 יורו מחר") is None                   # אין סכום במטבע החוב ⇒ המסלול של 1014
    assert f("אשלמ 300 שקל ו-500 שקל מחר") is None
    assert f("אשלמ 300 דולר ו-500 שקל בחודש") is None                  # פריסה
    assert f("300 דולר ו-500 שקל") is None                             # בלי פועל הבטחה
    assert f("") is None and f(None) is None


def test_words_helper_units():
    g = _promise_words_to_digits_1016
    assert g("אשלמ אלפיימ מחר") == "אשלמ 2000 מחר"
    assert g("אעביר לכ מחר אלפ וחמש מאות שקל") == "אעביר לכ מחר 1500 שקל"
    assert g("i'll pay two thousand tomorrow") == "i'll pay 2000 tomorrow"
    assert g("אשלמ חמישימ מחר") == "אשלמ חמישימ מחר"
    assert g("אשלמ מאה אחוז") == "אשלמ מאה אחוז"
    assert g("שילמתי אלפיימ") == "שילמתי אלפיימ"                        # לא פועל הבטחה — המסלול של 273
    assert g("") == "" and g(None) == ""
