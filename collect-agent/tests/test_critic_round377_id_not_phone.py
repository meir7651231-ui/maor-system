"""גבי מבקר סבב 377 · UUUU 🟡 — תקיפת 584 בכיוון ההפוך (חיובי-שגוי).

TTTT ✓ (584): מקפי Unicode/קו תחתון/לוכסן נתפסים; תאריכים («3/12/2026») ו«12_500» לא ✓.
אבל `_phone_candidates` נשען על `app/contact.py` → `normalize_il_phone`, שמקבל **כל** 9 ספרות שמתחילות
ב-0 ⇒ ת״ז ישראלית שמתחילה ב-0 («012345678»), 9 ספרות עם קידומת נייד («054777777» — נייד דורש 10)
ו-IBAN («IL62-0108-0000-0009-9999-999») נחשבים «טלפון זר». ההודעה **של הלקוחה עצמה** מעבר לפער
7 הימים מוחלפת ב«פרטים של צד שלישי», ו-`review.pop` מוציא אותה גם מ-`review_before_handover`
⇒ בעלת העסק לא יודעת שחסר משהו בעיון (הכיוון של OOOO).
"""
import pytest

from app.service import CollectService as C

OWN: set[str] = set()


@pytest.mark.parametrize("body", ["שילמתי ב-3/12/2026", "שילמתי 12_500 ש״ח", "כרטיס 4580-0547-7777-7712"])
def test_584_dates_amounts_not_phones(body):
    assert not C._has_foreign_contact(body, OWN)


@pytest.mark.xfail(strict=True, reason="UUUU: ת״ז/9 ספרות-נייד/IBAN נחשבים טלפון זר")
def test_own_id_and_iban_not_foreign_phone():
    wrong = [b for b in ("ת.ז שלי 012345678", "ת.ז 054777777", "IBAN IL62-0108-0000-0009-9999-999")
             if C._has_foreign_contact(b, OWN)]
    assert wrong == []
