"""מבקר 640 (KKKKKKKKKKKKKKK 🟡, תקיפת מנהל 853/639): fraction_split בולע חלק שנכשל וסכום-יתר מעורב.
חוב 1,200 ₪. «שילמתי חצי בביט וחצי במזומן» ⇒ fraction_split מלא (תקין, 853).
(א) «שילמתי חצי וחצי ממנו חזר» ⇒ fraction_split (מלא) — חצי חזר, כלומר לא שולם (מנגד «600 בביט ו-600 בצ'ק שחזר»
⇒ paid_part_failed, 848).
(ב) ערבוב אחוז+סכום מעל החוב: «שילמתי 50% ו-700» (=1,300) ⇒ partial במקום overpaid_claim (מנגד «50% ו-600» ⇒ מלא).
בקרות: «חצי בביט וחצי במזומן» ⇒ fraction_split; «600 בביט ו-600 בצ'ק שחזר» ⇒ paid_part_failed; «חצי ו-600» ⇒ מלא.
"""
from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def test_failed_half_not_full():
    d = _d("שילמתי חצי וחצי ממנו חזר")
    assert "fraction_split" not in d.tags, d.tags


def test_mixed_over_flagged():
    assert "overpaid_claim" in _d("שילמתי 50% ו-700").tags


def test_control_fraction_split():
    assert "fraction_split" in _d("שילמתי חצי בביט וחצי במזומן").tags


def test_control_failed_amount_split():
    assert "paid_part_failed" in _d("שילמתי 600 בביט ו-600 בצ'ק שחזר").tags


def test_control_half_and_amount():
    assert "partial" not in _d("שילמתי חצי ו-600").tags


def test_end_to_end_failed_half(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי וחצי ממנו חזר")
    assert "עצרנו את התזכורות" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_partial(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי")
    assert "עצרנו את התזכורות" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
