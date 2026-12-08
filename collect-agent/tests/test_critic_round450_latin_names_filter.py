"""מבקר סבב 450 · תקיפת מנהל 695 (`compliance.EN_LEGAL_BLACKLIST` הורחב; «Sue» צומצם לפועל כי «שלום Sue» נחסם):
JJJJJJJJ — אותה מחלקה בשמות לטיניים אחרים: «Lien» (שם פרטי נפוץ, וייטנאמי) ⇒ seizure; «Court» ⇒ court;
«Tribunal»/«Fines» ⇒ court/fees. לא חסימה (מנהל 543 משמיט שם שנתפס ⇒ «שלום,»), אבל הלקוחה «Lien Nguyen» מקבלת
פנייה בלי שם ובעל העסק רואה «השם הושמט» על שם תמים — בדיוק מה ש-695 תיקן ל-Sue.
בעלים: גבי מנוע · `app/compliance.py` → `EN_LEGAL_BLACKLIST` (seizure: `liens?` · court: `courts?`).
הצעה: «lien/court» רק בהקשר («a lien», «place a lien», «in court», «to court»), כמו sue.
בקרות: «a lien will be placed» / «see you in court» נחסמים; «Sue»/«Courtney» לא; התכנון שולח «שלום,» ולא חוסם.
"""
import pytest

from app import compliance

B = "סטודיו מאיר"
LINK = "https://pay.example/x"


def _v(text: str) -> list[str]:
    return compliance.violations(f"{B}: {text}", compliance.Rules(business=B, payment_link=LINK))


def _hello(name: str) -> str:
    return f'שלום {name}, חשבונית 1002 ע"ס 1,200 ₪ טרם סומנה כשולמה. לתשלום: {LINK} להפסקה: בקישור'


@pytest.mark.xfail(strict=True, reason="JJJJJJJJ: שם לטיני תמים נתפס במסנן האנגלי")
@pytest.mark.parametrize("name", ["Lien", "Court"])
def test_latin_first_name_not_flagged(name):
    assert _v(_hello(name)) == []


@pytest.mark.parametrize("name", ["Sue", "Courtney", "Dr. Fine"])
def test_control_names_fixed_by_695(name):
    assert _v(_hello(name)) == []


@pytest.mark.parametrize("text,kind", [("a lien will be placed", "seizure"), ("see you in court", "court")])
def test_control_threats_still_blocked(text, kind):
    assert kind in _v(text)


def test_control_name_omitted_not_blocked(svc):
    svc.sync()
    svc.db.update("UPDATE customers SET name=? WHERE id=1", ("Lien Nguyen",))
    bodies = [svc.db.one("SELECT body FROM reminders WHERE id=?", (i,))["body"] for i in svc.plan()]
    assert any(b.startswith(f"{svc.s.business_name}: שלום,") for b in bodies)
