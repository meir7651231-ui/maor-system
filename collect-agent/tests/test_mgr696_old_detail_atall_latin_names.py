"""מנהל 696 · שלושת ממצאי המבקר הפתוחים (449 GGGGGGGG · 449 HHHHHHHH · 450 JJJJJJJJ).

GGGGGGGG — «תמחקו את הכתובת **הישנה** שלי» היה OPT_OUT קבוע (לקוח בהסדר מוסר לצמיתות, בעל העסק רואה «הוסר/ה»).
           עכשיו: תיקון פרט (כרטיס ✏️, בלי השהיה ובלי הסרה) — רק כש«הישן / הקודם» צמוד לפרט, ורק אם אין הסרה אחרת.
HHHHHHHH — «אני לא חייבת את זה עכשיו ולא בכלל» היה UNKNOWN (בלי השהיה) ⇒ מחלוקת.
JJJJJJJJ — «Lien» / «Court» כשם לקוח נתפסו במסנן האנגלי ⇒ השם הושמט. עכשיו רק בהקשר («a lien», «in court»).
"""
import pytest

from app import compliance
from app.conversation import Intent, detect

VERBS = ["תמחקו", "מחקו", "תסירו", "תורידו", "נא למחוק", "אפשר להסיר"]
DETAILS = ["את הכתובת הישנה שלי", "את המייל הישן שלי", "את הטלפון הישן שלי", "את המספר הקודם שלי",
           "את כתובת המייל הישנה שלי", "את האימייל הקודם שלי"]


@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("detail", DETAILS)
@pytest.mark.parametrize("tail", ["", ", יש לי חדש", " בבקשה"])
def test_delete_old_detail_is_not_opt_out(verb, detail, tail):
    assert Intent.OPT_OUT not in detect(f"{verb} {detail}{tail}")


@pytest.mark.parametrize("text", [
    "תמחקו את המייל הישן שלי ותפסיקו לשלוח לי",          # הסרה אמיתית לצד הפרט
    "תמחקו את הטלפון הישן שלי ואותי מהרשימה",
    "תמחקו את הכתובת הישנה שלי. הסר",
    "תמחקו את המייל שלי",                                  # בלי «הישן» — הסרה מהערוץ, כמו קודם
    "תמחקו את הכתובת שלי",
    "תסירו את המייל",
    "תמחקו את הפרטים שלי",
    "תמחקו את כל הפרטים הישנים שלי",                      # «כל הפרטים» = מחיקה מלאה, לא פרט אחד
    "תמחקו אותי מהרשימה",
    "תמחקו את המספר שלי",
    "תסירו אותי",
])
def test_real_opt_out_kept(text):
    assert Intent.OPT_OUT in detect(text)


def test_old_detail_with_dispute_stays_dispute():
    assert Intent.DISPUTE in detect("תמחקו את הכתובת הישנה שלי, אני לא חייבת כלום")


@pytest.mark.parametrize("text", ["תמחקו את הכתובת הישנה שלי", "תמחקו את המייל הישן שלי, יש לי חדש"])
def test_inbound_card_and_dsr_without_stop(svc, text):
    """לקוח שמבקש להחליף פרט ישן: לא מוסר, לא מושהה, כרטיס ✏️ ובקשת תיקון במרשם (§14)."""
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", text)
    assert res["stop"] == "none" and "detail_correction" in res["tags"] and res["auto_reply"] is None
    assert "לתקן פרט אישי" in res["owner_summary"]
    assert not svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"]
    assert [r["kind"] for r in svc.db.q("SELECT kind FROM dsr WHERE customer_id=1 AND status='open'")] == ["correction"]


# ---------- HHHHHHHH ----------
@pytest.mark.parametrize("head", ["אני לא חייבת את זה", "אני לא חייב את הסכום הזה", "לא חייבת אותה"])
@pytest.mark.parametrize("tail", ["עכשיו ולא בכלל", "עכשיו וגם לא בכלל", "היום ולא בכלל",
                                  "עכשיו ולא בעתיד הקרוב ולא בכלל", "עדיין ולא בכלל, תפסיקו"])
def test_not_at_all_is_dispute(head, tail):
    assert Intent.DISPUTE in detect(f"{head} {tail}")


@pytest.mark.parametrize("text", [
    "אני לא חייבת את זה עכשיו ולא בעתיד הקרוב, רק בחודש הבא",
    "אני לא חייבת את זה עכשיו, אשלם בסוף החודש",
    "אני לא חייבת את זה עכשיו ולא בכלל, אשלם בינואר",   # הכרעת Grok: מועד תשלום בהמשך ⇒ עיתוי
    "אני לא חייבת את זה עכשיו כי בכלל אין לי כסף",       # «בכלל» בלי «ולא» = קושי
])
def test_timing_stays_timing(text):
    assert Intent.DISPUTE not in detect(text)


# ---------- JJJJJJJJ ----------
B, LINK = "סטודיו מאיר", "https://pay.example/x"


def _v(text):
    return compliance.violations(f"{B}: {text}", compliance.Rules(business=B, payment_link=LINK))


@pytest.mark.parametrize("name", ["Lien", "Lien Nguyen", "Court", "Court Smith", "Sue", "Courtney", "Mr. Lien"])
def test_latin_customer_name_clean(name):
    assert _v(f'שלום {name}, חשבונית 1002 ע"ס 1,200 ₪ טרם סומנה כשולמה. לתשלום: {LINK} להפסקה: בקישור') == []


@pytest.mark.parametrize("text,kind", [
    ("a lien will be placed", "seizure"), ("we will place a lien on your property", "seizure"),
    ("lien on your car", "seizure"), ("tax liens", "seizure"), ("we hold a property lien", "seizure"),
    ("see you in court", "court"), ("we will take this to court", "court"), ("small claims court", "court"),
    ("a court order will follow", "court"), ("court proceedings", "court"), ("the court will decide", "court"),
    ("COURT DATE is set", "court"), ("before the courts", "court"), ("district court", "court"),
])
def test_threats_still_blocked(text, kind):
    assert kind in _v(text)
