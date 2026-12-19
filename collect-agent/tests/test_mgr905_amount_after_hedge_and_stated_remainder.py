"""מנהל 905 (מבקר 681 · ZZZZZZZZZZZZZZZZ 🟠): (א) הסכום ששולם בא אחרי הסתייגות / פסיק («שילמתי, לא הכל, רק 900»,
«שילמתי, רק 900») ⇒ נרשם הסכום, לא «חלק» בלי סכום ולא מלוא החוב. (ב) הלקוח נוקב כמה נשאר («חסר 300») ⇒ חלקי,
הסכום מוצג לבעל העסק בסיכום, ו-paid_agorot נשאר None (לא גוזרים סכום ששולם, ולא מאשרים אותו ללקוח).
"""
import pytest

from app.conversation import extract_paid_amount, respond, stated_remainder_905
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, לא הכל, רק 900", "שילמתי, רק 900", "שילמתי אבל לא הכול, רק 900 ש\"ח", "העברתי, לא את כל הסכום, רק 900",
    "שילמתי, לא הכל, סה\"כ 900", "I paid, not everything, only 900", "I paid, not the full amount, just 900 nis",
    "I paid - only 900",
])
def test_amount_after_hedge_is_recorded(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot == 90000, (d.tags, d.paid_agorot, _pre(d))
    assert "900" in _pre(d) and "900" in (d.reply or "")


@pytest.mark.parametrize("text", [
    "שילמתי, רק 3 ימים אחרי",          # מספר קטן בלי מטבע
    "I paid, just 2 days ago",
    "שילמתי, החוב היה רק 900",          # המספר מתאר את החוב
    "שילמתי, נשאר רק 300",              # יתרה, לא ששולם
    "שילמתי, רק 900 נשאר",
    "שילמתי, אשלם רק 900 מחר",          # עתיד
    "I paid, the invoice was only 900",
    "I paid, only 900 left",
    "I paid. only 900",                   # משפט אחר
    "I paid, only 900 dollars",           # מטבע זר — לא ממירים
    "לא שילמתי, רק 900 יש לי",          # הפועל נשלל
])
def test_not_a_paid_amount(text):
    assert extract_paid_amount(text.translate(str.maketrans("ךםןףץ", "כמנפצ")).lower(), "ILS") is None


@pytest.mark.parametrize("text", [
    "שילמתי, לא הכל — חסר 300", "שילמתי חלק, נשאר 300", "שילמתי, חסר 300", "שילמתי, נשאר רק 300 ש\"ח",
    "שילמתי אבל נשאר עוד 300", "שילמתי, נותרו לי 300 שקל", "I paid, 300 is still missing", "I paid but still owe 300",
    "I paid part, 300 nis left",
])
def test_stated_remainder_shown_to_owner_not_to_customer(text):
    d = _d(text)
    pre = _pre(d)
    assert "partial" in d.tags and d.paid_agorot is None, (d.tags, d.paid_agorot)
    assert "נשארו 300 ₪" in pre and "כ-900 ₪" in pre and "לא אושר ללקוח" in pre, pre
    assert "300" not in (d.reply or "") and "900" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "שילמתי, נשארו 2 תשלומים",   # יחידה שאינה כסף
    "שילמתי, נשאר 1500",          # יותר מהחוב — לא מציגים חשבון שלילי
    "שילמתי, נשאר 1200",          # שווה לחוב
    "שילמתי, נשאר 50",            # קטן מ-100 בלי מטבע
    "שילמתי, נשאר 300 דולר",     # מטבע שאינו מטבע החוב
    "שילמתי, נשארו 3 ימים",
])
def test_no_remainder_note(text):
    assert "נשארו" not in _pre(_d(text)).replace("נשארו 2 תשלומים", "").replace("נשארו 3 ימים", "")


@pytest.mark.parametrize("text", [
    "שילמתי, לא נשאר 300", "שילמתי הכל, לא חסר כלום", "I paid, nothing is left", "שילמתי הכל",
])
def test_negated_remainder_is_not_partial(text):
    d = _d(text)
    assert "partial" not in d.tags and "לדבריו/ה נשארו" not in _pre(d)


def test_explicit_paid_amount_wins_over_remainder():
    d = _d("שילמתי 900, נשאר 300")
    assert d.paid_agorot == 90000 and "לדבריו/ה נשארו" not in _pre(d)


@pytest.mark.parametrize("text,expect", [
    ("נשאר 300", 30000), ("חסרימ 300.50 ₪", 30050), ("נשאר 50 ₪", 5000), ("300 nis left", 30000),
    ("still owe 1,300", 130000), ("נשאר 50", None), ("נשארו 2 תשלומימ", None), ("לא נשאר 300", None),
    ("נשאר 300 דולר", None), ("300 days left", None),
])
def test_stated_remainder_unit(text, expect):
    assert stated_remainder_905(text, "ILS") == expect


def test_dollar_debt_remainder():
    assert stated_remainder_905("נשאר 300 דולר", "USD") == 30000
    assert stated_remainder_905("נשאר 300 ₪", "USD") is None


def test_end_to_end_remainder_note(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, לא הכל — חסר 300")
    assert "לדבריו/ה נשארו 300 ₪" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_end_to_end_only_900(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, רק 900")
    assert "900" in (out.get("owner_summary") or "").split("ההודעה:")[0]
