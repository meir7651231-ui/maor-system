"""מבקר סבב 444 · תקיפת YYYYYYY/ZZZZZZZ (מנוע + מנהל 688): «הכתובת שלי לא נכונה וגם הסכום» ⇒ מחלוקת + תיקון;
«המספר שלי שגוי, אני לא דנה» ⇒ wrong_person (לא תיקון) — עמדו.
AAAAAAAA — «I don't owe this» / «I do not owe this» / «I dont owe this money» / «I don't owe this amount» ⇒ UNKNOWN
(בלי השהיה) — בעוד «I don't owe you anything» / «I owe nothing» ⇒ מחלוקת. התזכורות ממשיכות ללקוח שחולק על החוב;
וב«my address is wrong and I don't owe this» הכרטיס מציג רק ✏️ תיקון פרט ומסתיר את המחלוקת.
בעלים: גבי מנוע · `app/conversation.py` → `RX[Intent.DISPUTE]`.
"""
import pytest

from app.conversation import Intent, detect


@pytest.mark.xfail(strict=True, reason="AAAAAAAA: «I don't owe this» לא מזוהה כמחלוקת")
@pytest.mark.parametrize("text", ["I don't owe this", "I do not owe this", "I dont owe this money",
                                  "I don't owe this amount", "my address is wrong and I don't owe this"])
def test_en_dont_owe_this_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.xfail(strict=True, reason="AAAAAAAA: תזכורות לא מושהות אחרי «I don't owe this»")
def test_en_dont_owe_this_pauses(svc):
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", "I don't owe this")
    assert res["stop"] == "pause"


@pytest.mark.parametrize("text", ["I don't owe you anything", "I owe nothing", "this isn't my debt",
                                  "הכתובת שלי אצלכם לא נכונה וגם הסכום לא נכון", "הסכום על החשבונית לא נכון"])
def test_control_dispute_detected(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", ["זה לא דנה, המספר שלי שגוי", "המספר שלי שגוי, אני לא דנה"])
def test_control_not_dana_is_wrong_person(svc, text):
    svc.sync()
    svc.plan()
    res = svc.inbound("sms", "972501234567", text)
    assert res["intent"] == "wrong_person"
    assert not svc.db.q("SELECT 1 FROM dsr")
