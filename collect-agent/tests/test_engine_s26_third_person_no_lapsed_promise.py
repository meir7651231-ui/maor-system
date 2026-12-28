"""גבי מנוע 27.12 · ⚖️ משפט §26 (3) — מקצה לקצה: מועד מפי צד שלישי («היא תשלם ביום שישי», «he'll pay Friday») לא
נרשם כהבטחה בשירות — אין השהיית `promise:until`, אין audit `promise_said` ⇒ התזכורת שאחרי המועד לא תאמר «הבטחת».
הצד של המנוע (השהיה + כרטיס בלי «התחייב/ה») נסגר ע״י מנהל 1050; כאן נעילת השירות. בקרה: קרוב בגוף ראשון = הבטחה."""
import pytest


@pytest.mark.parametrize("text", ["היא תשלם ביום שישי", "he'll pay Friday"])
def test_third_person_date_no_promise_in_service(svc, text):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", text)
    assert out["intent"] != "promise"
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='promise_said'")["n"] == 0
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1
    paused = [r["paused_reason"] for r in svc.db.q("SELECT paused_reason FROM customers") if r["paused_reason"]]
    assert not any(str(p).startswith("promise:") for p in paused), paused


def test_kin_first_person_still_promise_in_service(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשתי תשלם ביום שישי")
    assert out["intent"] == "promise"
