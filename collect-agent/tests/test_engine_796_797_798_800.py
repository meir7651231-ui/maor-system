"""גבי מנוע 24.12 · מבקר 797 🔴 · 800 · 798 · 796 (היום 8.11.2026; חוב 1,200 ₪) — וריאציות ובקרות מעבר לבדיקות המבקר.
797: תשלום שנשלח לכתובת / לאדם שגוי ⇒ paid_wrong_account (לא WRONG_PERSON + הסרה קבועה); חשבונית / מכתב לכתובת שגויה,
«you have the wrong address» ⇒ ללא שינוי. 800: תנאי על חפץ / הזמנה של הלקוח/ה («שהזמנתי», «I ordered») ⇒ לא תנאי-עסק;
«שהזמנתי מכם» / «with you» ⇒ תנאי-עסק. 798: «should have received», «היה אמור להגיע אליכם» ⇒ טענת תשלום; עתיד ⇒ הבטחה.
796: קצב שבועי / דו-שבועי ⇒ בקשת פריסה + הערה בכרטיס; «בשבוע הבא» / «השבוע» ⇒ ללא שינוי."""
import pytest

from app.conversation import ADDRESS_UPDATE_TAG, PAID_WRONG_ACCOUNT_TAG, WEEKLY_PACE_NOTE_796, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["I sent the check to the wrong address", "the payment went to the wrong address",
                                  "שלחתי את הצ'ק לכתובת לא נכונה", "שלחתי בדואר את הצ'ק לכתובת שגויה"])
def test_797_missent(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and PAID_WRONG_ACCOUNT_TAG in d.tags and d.stop is not Stop.PERMANENT
    assert d.reply is None


C797 = ["you have the wrong address", "you sent it to the wrong address", "שלחתם לכתובת שגויה",
        "the invoice went to the wrong address", "החשבונית נשלחה לחברה הלא נכונה"]
ADDR = ["you sent the invoice to the wrong address", "the invoice went to the wrong address",
        "שלחתם את החשבונית לכתובת לא נכונה"]


@pytest.mark.parametrize("text", C797)
def test_797_controls(text):
    assert PAID_WRONG_ACCOUNT_TAG not in _d(text).tags


OWN800 = ["אשלם מחר כשהחלק שהזמנתי לאוטו יגיע", "I will pay tomorrow when the order I placed with my supplier arrives"]


@pytest.mark.parametrize("text", OWN800)
def test_800_own_condition(text):
    d = _d(text)
    assert "conditional_promise" not in d.tags and str(d.promise_date) == "2026-11-09"


@pytest.mark.parametrize("text", ["אשלם כשהחלק שהזמנתי מכם יגיע", "I'll pay when the order I placed with you arrives",
                                  "אשלם כשהטכנאי שלכם יסיים"])
def test_800_business_condition_kept(text):
    assert "conditional_promise" in _d(text).tags


S798 = ["the payment should have arrived by now, did it?", "you should have the money by now"]


@pytest.mark.parametrize("text", S798)
def test_798_should_have(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["you should have received my letter", "הכסף אמור להגיע מחר"])
def test_798_controls(text):
    assert _d(text).intent is not Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["can I pay 50 a week?", "אפשר לשלם 100 בשבוע?", "אפשר לשלם כל שבועיים?"])
def test_796_weekly_note(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and WEEKLY_PACE_NOTE_796 in d.owner_summary


def test_796_controls():
    assert _d("אפשר לשלם בשבוע הבא?").intent is not Intent.PLAN_REQUEST
    assert WEEKLY_PACE_NOTE_796 not in _d("can I pay 300 a month?").owner_summary


@pytest.mark.parametrize("text", ADDR)
def test_l10_document_to_wrong_address_is_address_update(text):
    # משפט 24.12 §10: מסמך לכתובת שגויה ⇒ ✏️ עדכון כתובת — לא WRONG_PERSON, לא הסרה
    d = _d(text)
    assert ADDRESS_UPDATE_TAG in d.tags and d.intent is not Intent.WRONG_PERSON
    assert d.stop is Stop.NONE and d.reply is None


@pytest.mark.parametrize("text", ["you have the wrong address", "wrong number", "זה לא המספר שלי"])
def test_l10_real_wrong_person_kept(text):
    assert _d(text).intent is Intent.WRONG_PERSON


@pytest.mark.parametrize("text", [ADDR[0], "I sent the check to the wrong address"])
def test_l10_end_to_end_phone_kept(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    c = svc.db.one("SELECT phone, opted_out FROM customers WHERE id=1")
    assert c["phone"] and not c["opted_out"]
