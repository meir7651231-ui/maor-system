"""מבקר סבב 451 · GGGGGGGG/HHHHHHHH/JJJJJJJJ ✓ (מנהל 696) — תקיפת תיקון JJJJJJJJ
(`EN_LEGAL_BLACKLIST` → court/lien רק בהקשר):
KKKKKKKK — **רגרסיה:** «this may become court-ordered» / «Court ordered payment will follow» נחסמו לפני 696
(`\\bcourts?\\b` תפס «court» לפני מקף/רווח)
ועכשיו עוברים נקי — אין «court» אחרי מילת-הקשר ואין «ordered» ברשימת הסיומות (רק «order(s)»).
באותה משפחה (פער ישן, לא רגרסיה): «courtroom», «courthouse», «liened».
בעלים: גבי מנוע · `app/compliance.py` → `EN_LEGAL_BLACKLIST` (court: רשימת הסיומות
`courts?\\s+(?:orders?|…)` + court-/courtroom/courthouse; seizure: «liened»).
בקרות: «Court, please pay invoice 12» / «Hi Lien, …» נקיים (התיקון של 696 עומד);
«we will go to court» / «place a lien» נחסמים.
"""
import pytest

from app import compliance

B = "Studio Meir"
LINK = "https://pay.example/x"


def _v(text: str) -> list[str]:
    return compliance.violations(f"{B}: {text}", compliance.Rules(business=B, payment_link=LINK))


@pytest.mark.xfail(strict=True, reason="KKKKKKKK: רגרסיה של 696 — court-ordered / Court ordered לא נחסמים")
@pytest.mark.parametrize("text", ["this may become court-ordered", "Court ordered payment will follow"])
def test_court_ordered_blocked(text):
    assert "court" in _v(text)


@pytest.mark.xfail(strict=True, reason="KKKKKKKK: courtroom/courthouse/liened לא נחסמים")
@pytest.mark.parametrize("text", ["we will see you in the courtroom", "the courthouse will contact you",
                                  "your property may be liened"])
def test_court_lien_word_forms_blocked(text):
    assert _v(text)


@pytest.mark.parametrize("text", ["Court, please pay invoice 12", "Hi Lien, invoice 12 is open"])
def test_control_names_clean(text):
    assert _v(text) == []


@pytest.mark.parametrize("text,kind", [("we will go to court", "court"), ("we will get a court order", "court"),
                                       ("we will place a lien on your property", "seizure")])
def test_control_threats_blocked(text, kind):
    assert kind in _v(text)
