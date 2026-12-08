"""מבקר סבב 453 · תקיפת מנהל 698 (שורת הסרה אנגלית בתשובה אנגלית, משפט 8.12 §5 תנאי 3):
MMMMMMMM — בעל העסק מתרגם את הטיוטה לאנגלית וחותם בשם העסק («…Thank you! סטודיו מאיר», «…\\n- סטודיו מאיר») או משאיר
את שם הלקוח בעברית («Hi דנה, you can pay…») ⇒ «מעורב» ⇒ שורת ההסרה יוצאת **בעברית** («להפסקה: …») ללקוח שכתב באנגלית
— בדיוק מה ש-698 בא למנוע. `_english_reply` מסיר את שם העסק רק כשהוא **בראש** הגוף; חתימה בסוף / שם הלקוח לא מוסרים.
בעלים: גבי מנוע · `app/inbox.py` → `_english_reply` (ושורש משותף עם LLLLLLLL: `conversation.writes_english`).
הצעה: להסיר את שם העסק בכל מקום ואת שם הלקוח לפני ההכרעה (או שפה שולטת).
בקרות: גוף אנגלי נקי ⇒ «To opt out:»; גוף עברי ⇒ «להפסקה:».
"""
import pytest

from tests.test_mgr698_english_reply_footer import _card, _send

EN_A = "You can pay with the link we sent you. Thank you!"


@pytest.mark.xfail(strict=True, reason="MMMMMMMM: חתימה עברית / שם לקוח עברי ⇒ שורת הסרה עברית לתשובה אנגלית")
@pytest.mark.parametrize("body", [EN_A + " סטודיו מאיר", EN_A + "\n- סטודיו מאיר",
                                  "Hi דנה, you can pay with the link we sent you. Thanks!"])
def test_english_reply_with_hebrew_signoff_gets_english_optout(svc, fake_gi, body):
    r, _ = _card(svc, fake_gi)
    sent = _send(svc, r["draft_id"], body)
    assert "To opt out:" in sent and "להפסקה" not in sent


def test_control_clean_english(svc, fake_gi):
    r, _ = _card(svc, fake_gi)
    assert "\nTo opt out: " in _send(svc, r["draft_id"], EN_A)


def test_control_hebrew(svc, fake_gi):
    r, _ = _card(svc, fake_gi)
    assert "\nלהפסקה: " in _send(svc, r["draft_id"], "אפשר לשלם בקישור ששלחנו. תודה!")
