"""גבי מנוע · מבקר 827 (נסגר ע״י מנהל 1012 — כאן בדיקות-שימור + חלוקה חשופה QA46-T2)

וגם: משפט §15 (כרטיס/טיוטה לספק בתשלום) · שארית 1009 (א)."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["I'll pay 300 tomorrow and 900 on Friday", "אשלם 300 עכשיו והשאר ביום שישי",
                                  "אשלם מחר 300 ועוד 900 ביום שישי", "אשלם חצי מחר וחצי ביום שישי"])
def test_827_second_date_recorded(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "rest_promised" in d.tags and "13.11" in d.owner_summary
    # ההשהיה נשארת לפי המועד הראשון — עיצוב מנהל 1012 (הכרעת מוצר פתוחה: שארית 1012 ו)
    assert "נשארת פתוחה" not in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם 300 מחר", "אשלם מחר ואעדכן ביום שישי"])
def test_827_controls(text):
    assert "rest_promised" not in _d(text).tags


@pytest.mark.parametrize("text", ["העברתי לך את הכסף? לא זוכרת", "שילמתי? לא זוכרת", "שילמתי כבר?",
                                  "נדמה לי ששילמתי, אבל אני לא זוכרת", "ייתכן שבעלי כבר שילם, לא בטוחה",
                                  "העברתי לך את הכסף? לא זוכרת. תבדוק",
                                  "did I already pay you? I can't remember. can you check?"])
def test_s15_doubt_card_and_neutral_draft(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM and "payment_doubt" in d.tags and not d.auto_send
    assert "שאל/ה אם כבר שילם/ה (לא בטוח/ה)" in d.owner_summary and "טוען/ת ששילם/ה" not in d.owner_summary
    assert d.reply and ("נבדוק ברישומים ונעדכן" in d.reply or "check our records" in d.reply)
    assert "לא שילמת" not in d.reply and "₪" not in d.reply and "http" not in d.reply


@pytest.mark.parametrize("text", ["שלחתי לך 1200 אתמול", "שלחתי לך 1200 אתמול, תבדוק", "העברתי לך את הכסף?"])
def test_s15_real_claims_unchanged(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text,other", [("אשלח לך 1200", "אעביר לך 1200"), ("אשלח לך בביט", "אעביר לך בביט")])
def test_1009a_will_send_without_date_like_transfer(text, other):
    d, o = _d(text), _d(other)
    assert d.intent is o.intent is Intent.PROMISE and d.promise_date is None and d.stop is o.stop is Stop.PAUSE


@pytest.mark.parametrize("text", ["אשלח לך את המסמך", "לא אשלח לך 1200", "אשלח לך 1200 אם תתקנו את החשבונית",
                                  "אשלח לך 1200 חולצות"])
def test_1009a_closed_frame_kept(text):
    assert _d(text).intent is not Intent.PROMISE


@pytest.mark.parametrize(("text", "second"), [("אעביר 400 מחר ואת היתר ב-20 לחודש", "20.11"),
                                              ("חצי ביום שני וחצי ביום חמישי", "12.11"),
                                              ("300 מחר ו-900 ביום שישי", "13.11"),
                                              ("600 מחר ו-600 ביום שישי", "13.11")])
def test_qa46_split_variants(text, second):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "rest_promised" in d.tags and second in d.owner_summary


def test_qa46_bare_half_alone_untouched():
    assert _d("חצי ביום שני").intent is Intent.UNKNOWN


def test_qa46_refuses_with_adverb_after_verb():
    d = _d("היא מסרבת בתוקף לשלם לכם")
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE
