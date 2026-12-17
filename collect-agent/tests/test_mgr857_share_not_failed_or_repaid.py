"""מנהל 857 (מבקר 642 · MMMMMMMMMMMMMMM): «חזר» בחלוקת שברים — שלילה ותשלום חוזר. חוב 1,200 ₪.
לפני: «שילמתי חצי וחצי ממנו לא חזר» / «חצי וחצי, לא חזר כלום» ⇒ «חלק מהסכום»; «חצי וחצי חזר אבל העברתי שוב» ⇒
partial + paid_part_failed. עכשיו שניהם טענת תשלום מלאה (fraction_split). הבקרות נועלות את מה שבמכוון לא השתנה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי ממנו לא חזר",
    "שילמתי חצי וחצי, לא חזר כלום",
    "שילמתי חצי בביט וחצי בצ'ק, שום דבר לא חזר",
    "שילמתי חצי בביט וחצי בצ'ק ולא נדחה",
    "שילמתי שליש ושני שליש, לא בוטל כלום",
    "I paid half and half, nothing bounced",
])
def test_negated_failure_is_full(text):
    d = _d(text)
    assert "fraction_split" in d.tags and "partial" not in d.tags and "paid_part_failed" not in d.tags, d.tags
    assert "עצרנו את התזכורות" in d.reply


@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי חזר אבל העברתי שוב",
    "שילמתי חצי וחצי שחזר אחר כך שילמתי שוב",
    "שילמתי חצי וחצי חזר אז שילמתי בביט",
    "שילמתי חצי בביט וחצי בכרטיס שנדחה ואז שילמתי שוב",
    "שילמתי חצי וחצי ממנו חזר, אבל כבר העברתי מחדש",
    "I paid half and half bounced but I paid again",
])
def test_repaid_after_failure_is_full(text):
    d = _d(text)
    assert "fraction_split" in d.tags and "partial" not in d.tags and "paid_part_failed" not in d.tags, d.tags


@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי ממנו חזר",
    "שילמתי חצי בביט וחצי בכרטיס שנדחה",
    "שילמתי חצי וחצי חזר אבל העברתי שוב 300",        # תשלום חוזר עם סכום אחר ⇒ לא מנחשים
    "שילמתי חצי וחצי חזר אבל העברתי שוב רק חצי",
    "שילמתי חצי וחצי חזר. העברתי שוב",                # משפט נפרד
])
def test_still_failed(text):
    d = _d(text)
    assert "partial" in d.tags and "paid_part_failed" in d.tags and "fraction_split" not in d.tags, d.tags
    assert "עצרנו את התזכורות" not in d.reply


@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי עוד לא חזר",
    "שילמתי חצי וחצי עדיין לא חזר",
    "שילמתי חצי וחצי חזר אבל לא העברתי שוב",
    "שילמתי חצי וחצי חזר אבל אעביר שוב",
    "שילמתי חצי וחצי ממנו לא עבר",
    "שילמתי חצי וחצי לא שילמתי",
    "שילמתי חצי וחצי ממנו לא חזר אבל השאר אשלם מחר",
    "שילמתי חצי וחצי אשלם מחר",
])
def test_still_partial(text):
    d = _d(text)
    assert "partial" in d.tags and "fraction_split" not in d.tags, d.tags
    assert "עצרנו את התזכורות" not in d.reply


def test_plain_split_unchanged():
    assert _d("שילמתי חצי בביט וחצי במזומן").tags == ("fraction_split",)


def test_end_to_end_repaid(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי וחצי חזר אבל העברתי שוב")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "חלק מהסכום" not in body and "עצרנו את התזכורות" in body
