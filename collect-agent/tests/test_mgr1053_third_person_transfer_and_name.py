"""מנהל 1053 · 🔴 QA51 K1–K3 (סט עיוור #51, `team/qa-report-2026-12-27-set51.md`) + P2 · משפט §26 + §24.

היה: «היא תעביר לכם ביום רביעי» / «רונית תשלם בסוף השבוע» ⇒ UNKNOWN **בלי השהיה**; «she will transfer it on Thursday» /
«Ronit will pay Friday» ⇒ «התחייב/ה» + «תודה רונית!» + קישור תשלום לכותב/ת. 1050 הכיר רק כינוי גוף + «תשלם / pay».
עכשיו: גם פועל העברה בעתיד וגם שם החייב/ת (כל צורה, §24) כנושא ⇒ השהיה עד הכרעת בעל העסק, בלי מענה, כרטיס צד שלישי.
P2: מועד התחלה של פריסה שפוענח אבל רחוק מדי ⇒ המועד שהתבקש מופיע בכרטיס 🗓.
היום בבדיקות: 8.11.2026 (יום ראשון).
"""
import pytest

from app.conversation import THIRD_PROMISE_TAG_1050, Intent, State, Stop, respond
from evals.harness import build_ctx


def _d(text, name="רונית לוי"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


@pytest.mark.parametrize(("text", "when"), [
    ("היא תעביר לכם ביום רביעי", "11.11"),            # q51-K1
    ("she will transfer it on Thursday", "12.11"),      # q51-K2
    ("רונית תשלם בסוף השבוע", "14.11"),                # q51-K3
    ("היא תעביר מחר", "9.11"),                          # שארית 1050 (ו)
    ("הוא יעביר את הכסף ביום חמישי", "12.11"),
    ("היא תעביר בביט מחר", "9.11"),
    ("they will wire the money on Monday", "9.11"),
    ("רונית לוי תעביר 300 מחר", "9.11"),               # שארית 1050 (ב) — שם מלא
    ("רונית תשלם לכם 300 ביום שישי", "13.11"),
    ("Ronit will pay Friday", "13.11"),                 # תעתיק (§24)
    ("Ronit Levi will transfer 300 tomorrow", "9.11"),
    ("גב' לוי תשלם מחר", "9.11"),                       # תואר + שם משפחה (§24)
    ("היי, רונית תשלם מחר", "9.11"),
])
def test_third_person_transfer_or_name_pauses_without_promise(text, when):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.stop is Stop.PAUSE and d.pause_until is None, (d.intent, d.stop)
    assert d.promise_date is None and d.promised_agorot is None and not d.auto_send
    assert d.reply is None                               # אין «תודה רונית!», אין סכום ואין קישור לכותב/ת
    assert d.next_state is State.AWAITING_OWNER and THIRD_PROMISE_TAG_1050 in d.tags
    s = d.owner_summary
    assert s.startswith("צד שלישי כתב/ה שרונית לוי ישלם/תשלם עד ") and when in s, s
    assert "התחייב" not in s and "לא נרשמה הבטחה" in s and text in s


@pytest.mark.parametrize("text", [
    "אעביר לכם ביום רביעי",                 # גוף ראשון ⇒ הבטחה כמו קודם
    "I will transfer it on Thursday",
    "אשלם בסוף השבוע",
    "אשתי תעביר ביום רביעי",                # קרוב/ה בגוף ראשון (§21 (ב))
    "בעלי ישלם ביום רביעי",                  # q51-K-ctl
])
def test_first_person_stays_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None and THIRD_PROMISE_TAG_1050 not in d.tags


@pytest.mark.parametrize("text", [
    "דנה תשלם מחר",                          # שם אחר משם החייבת ⇒ לא נוגעים
    "רונית תשלם",                            # בלי מועד (שארית 1050 (א))
    "רונית תשלם לי מחר",                     # מילת גוף ראשון
    "היא תעביר לכם את המסמך ביום רביעי",    # העברת מסמך, לא תשלום
    "רונית תעביר את הטופס מחר",
    "רונית תשלם מחר?",                       # שאלה
])
def test_untouched(text):
    d = _d(text)
    assert THIRD_PROMISE_TAG_1050 not in d.tags and "צד שלישי" not in (d.owner_summary or "")


def test_en_document_transfer_no_longer_thanks_with_pay_link():
    """«she will transfer the documents on Thursday» היה «התחייב/ה» + קישור תשלום; עכשיו לפחות השהיה בלי מענה."""
    d = _d("she will transfer the documents on Thursday")
    assert d.reply is None and d.stop is Stop.PAUSE and d.promise_date is None


@pytest.mark.parametrize(("text", "asked"), [
    ("אשלם 200 כל חודש מה-25", "25.11"),               # q51-P2
    ("אשלם 300 כל חודש החל מה-25", "25.11"),
    ("אשלם 300 כל חודש מינואר", "1.1"),
])
def test_plan_card_shows_requested_start(text, asked):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and "plan_start_requested" in d.tags
    assert f"המועד שהתבקש: {asked}" in d.owner_summary, d.owner_summary
    assert "מועד התחלה שלא ניתן לאשר אוטומטית" in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש החל מהיום", "אשלם 300 כל חודש מ-8.11", "אשלם 300 כל חודשיים"])
def test_plan_card_without_resolved_future_start_unchanged(text):
    assert "המועד שהתבקש" not in (_d(text).owner_summary or "")


def test_near_start_still_in_draft():
    d = _d("אשלם 300 כל חודש מה-20")
    assert "החל מ-20.11" in d.owner_summary and "המועד שהתבקש" not in d.owner_summary
