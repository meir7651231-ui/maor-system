"""מנהל 909 (מבקר 685 · DDDDDDDDDDDDDDDDD 🔴, שארית 907): מחסור / שארית אישיים אינם יתרת החוב.
(א) «חסר לי 300 לשלם את השכירות» / «I'm 300 short to pay the rent» — «לשלם» עם מושא שאינו החוב.
(ב) «נשאר לי 300 לחגים / לקניות / לסוף החודש / בכיס» — הכסף שנשאר ללקוח.
הכלל של 907 נשמר: כשלא ברור — יתרה. דחייה בזמן אחרי «נשאר לי 300» («לחודש הבא», «עד יום ראשון») = יתרה.
"""
import pytest

from app.conversation import normalize, remainder_declared_899, respond, stated_remainder_905
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


PERSONAL = [
    "שילמתי, חסר לי 300 לשלם את השכירות", "שילמתי, חסר לי 300 לשלם את החשמל", "שילמתי, חסר לי 300 לשלם על הגן",
    "שילמתי, חסר לי 300 לשלם את חשבון החשמל", "שילמתי, חסרים לי 300 ש\"ח לשלם את הארנונה",
    "שילמתי, חסר לנו 300 לשלם גם את המשכנתא", "שילמתי, חסר לי 300 לכסות את המינוס",
    "I paid, I'm 300 short to pay the rent", "I paid, now I'm 300 short to pay my bills",
    "I paid, I'm 300 short to pay rent",
    "I paid, we're 300 short to cover the mortgage", "I paid, I'm 300 short to pay for the groceries",
    "שילמתי, נשאר לי 300 לחגים", "שילמתי, נשאר לי 300 לקניות", "שילמתי, נשארו לי 300 לסוף החודש",
    "שילמתי, נותרו לנו 300 ש\"ח לאוכל", "שילמתי, נשאר לי רק 300 לשכר דירה", "שילמתי, נשאר לי 300 בכיס",
    "שילמתי, נשאר לי 300 בחשבון הבנק", "שילמתי, נשאר לי בקושי 300 לחיות", "שילמתי, נשאר לי 300 לשלם את השכירות",
    "שילמתי, נשארו לי 300 ₪ בארנק",
]

REMAINDER = [
    "שילמתי, חסר לי 300 לשלם", "שילמתי, חסר לי 300 לשלם את החוב", "שילמתי, חסר לי 300 לשלם את החשבונית",
    "שילמתי, חסר לי 300 לשלם את היתרה", "שילמתי, חסר לי 300 לשלם את החשבון",
    "שילמתי, חסר לי 300 לשלם על הטיפול", "שילמתי, חסר לי 300 לשלם את השאר", "שילמתי, חסר לי 300 לשלם לכם",
    "שילמתי, חסר לי 300 לשלם את זה", "שילמתי, חסר לי 300 לשלם את מה שנשאר", "שילמתי, חסר 300 לשלם את השכירות",
    "I paid, I'm 300 short to pay the bill", "I paid, I'm 300 short to pay the invoice",
    "I paid, I'm 300 short to pay you",
    "I paid, I'm 300 short to pay it off", "I paid, I'm 300 short to pay the rest",
    "I paid, I'm 300 short to cover the balance",
    "I paid, I'm 300 short to pay for the treatment",
    "שילמתי, נשאר לי 300", "שילמתי, נשאר 300 לחגים", "שילמתי, נשאר לי לשלם 300", "שילמתי, נשאר לי 300 לשלם",
    "שילמתי, נשאר לי 300 לחודש הבא", "שילמתי, נשאר לי 300 לשבוע הבא", "שילמתי, נשאר לי 300 למחר",
    "שילמתי, נשאר לי 300 ליום ראשון", "שילמתי, נשאר לי 300 ל-10 בחודש", "שילמתי, נשאר לי 300 עד יום ראשון",
    "שילמתי, נשאר לי 300 לכם", "שילמתי, נשאר לי 300 לסגירת החוב", "שילמתי, נשאר לי 300 לתשלום",
    "שילמתי, נשאר לי 300 בחשבון אצלכם", "שילמתי, נשאר לי עוד 300 לשלם את החשבונית", "שילמתי אבל נשאר עוד 300",
    "שילמתי, נשארו לי 300 לתחילת החודש",
]


@pytest.mark.parametrize("text", PERSONAL)
def test_personal_is_full_claim(text):
    d = _d(text)
    assert "partial" not in d.tags and "שולמו כ-" not in _pre(d) and "חלק מתוך" not in _pre(d), (d.tags, _pre(d))
    assert "1,200" in _pre(d)


@pytest.mark.parametrize("text", REMAINDER)
def test_debt_remainder_stays_partial(text):
    d = _d(text)
    assert "partial" in d.tags, (d.tags, _pre(d))


@pytest.mark.parametrize("text", ["נשאר לי 300 לחגים", "נשארו לי 300 לסוף החודש", "חסר לי 300 לשלם את השכירות"])
def test_units_personal(text):
    assert stated_remainder_905(normalize(text)) is None
    assert not remainder_declared_899(normalize(text))


@pytest.mark.parametrize("text", ["נשאר לי 300 לחודש הבא", "נשאר לי 300", "חסר לי 300 לשלם את החוב"])
def test_units_remainder(text):
    assert stated_remainder_905(normalize(text)) == 30000


def test_mixed_clause_real_remainder_wins():
    # שארית אישית ויתרת חוב באותה הודעה ⇒ יתרת החוב קובעת
    d = _d("שילמתי, נשאר לי 300 לחגים, ונשאר עוד 200 לשלם")
    assert "partial" in d.tags


def test_end_to_end_left_for_holidays(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 לחגים")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_end_to_end_deferral_stays_partial(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 לחודש הבא")
    assert "חלק מתוך" in (out.get("owner_summary") or "").split("ההודעה:")[0]
