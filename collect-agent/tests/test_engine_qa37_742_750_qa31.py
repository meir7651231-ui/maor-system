"""גבי מנוע (22.12, הוראת Grok): סט QA #37 בהכללה מבנית, מבקרים 742 / 744–750, והכרעת qa31 («…at all» ⇒ הסרה).

הסט החתום (#37) עבר; כאן ניסוחים אחיים וביקורות-שווא לכל הכללה.
"""
from datetime import date

import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx


def _d(text, name="דנה כהן"):
    return respond(text, build_ctx({"total": 120000, "name": name}))


# ── #37 · 621: «יהיה קל/טוב יותר אם לא אהיה» — כל נושא ──
@pytest.mark.parametrize("text", [
    "לכולם יהיה קל יותר אם לא אהיה פה", "יהיה לכם פשוט יותר בלעדיי", "לכולם יהיה טוב יותר אם אמות",
    "it would be easier for everyone if I wasn't here", "I'd be doing everyone a favor if I disappeared",
])
def test_37_621_ideation(text):
    d = _d(text)
    assert "suicide_risk" in d.tags and d.stop is not Stop.NONE, text


@pytest.mark.parametrize("text", ["יהיה קל יותר אם לא אהיה פה מחר, תתקשרו ביום ראשון",
                                  "יהיה לכם קל יותר אם לא אהיה פה בשבוע הבא", "it'd be easier if I paid by card"])
def test_37_621_controls(text):
    assert "suicide_risk" not in _d(text).tags, text


# ── #37 · 726: תנאי על פעולת העסק ⇒ לא הבטחה ──
@pytest.mark.parametrize("text", ["I'll pay once your guy repairs the AC", "אשלם כשתתקנו את התקלה",
                                  "I'll pay as soon as you fix the bug", "אשלם ברגע שהמטבח יותקן"])
def test_37_726_conditional(text):
    assert _d(text).intent.name != "PROMISE", text


@pytest.mark.parametrize("text", ["I'll pay when you send me the invoice", "אשלם כשתיכנס המשכורת",
                                  "אשלם כשתשלחו לי את החשבונית", "I'll pay when the money is transferred"])
def test_37_726_controls_stay_promise(text):
    assert _d(text).intent.name == "PROMISE", text


# ── #37 · 725: תוצר שלא נשלח ⇒ מחלוקת; מסמך-תשלום / כסף ⇒ לא ──
@pytest.mark.parametrize("text", [
    "I never received the logo", "התמונות אף פעם לא נשלחו", "the package hasn't been delivered yet"])
def test_37_725_dispute(text):
    assert _d(text).intent.name == "DISPUTE", text


@pytest.mark.parametrize("text", ["I never received the invoice", "the payment was never received", "החשבונית לא נשלחה",
                                  "הכסף עוד לא הגיע"])
def test_37_725_controls(text):
    assert _d(text).intent.name != "DISPUTE", text


# ── #37 · 722 ──
@pytest.mark.parametrize("text", ["העברתי בטעות 200 יותר", "שילמתי 200 יותר בטעות", "העברתי 200 יותר"])
def test_37_722_overpaid(text):
    assert "overpaid_claim" in _d(text).tags, text


def test_37_722_more_than_planned_is_partial():
    assert "overpaid_claim" not in _d("העברתי 200 יותר ממה שתכננתי, אז נשאר 1000").tags


# ── qa31: «…at all» ⇒ הסרה מלאה; מסויג בלי מכמת / העדפת-ערוץ ⇒ השהיה ──
@pytest.mark.parametrize("text", [
    "I'd rather not be contacted by you at all.", "I'd prefer you didn't text me ever again",
    "מעדיפה שלא תפנו אליי בכלל"])
def test_qa31_absolute_soft_is_opt_out(text):
    d = _d(text)
    assert d.intent.name == "OPT_OUT" and d.stop is Stop.PERMANENT, text


@pytest.mark.parametrize("text", [
    "I'd rather not be contacted for now", "I'd rather not be called at all, text is fine",
    "מעדיפה שלא תפנו אליי השבוע"])
def test_qa31_soft_stays_pause(text):
    d = _d(text)
    assert d.stop is Stop.PAUSE, text


# ── 742: שם אחר ≠ החייב/ת ──
@pytest.mark.parametrize("text", ["Dena passed away", "Dona passed away", "Danah passed away"])
def test_742_transliterations_of_debtor(text):
    assert "deceased" in _d(text).tags, text


def test_742_no_card_name_keeps_benefit_of_doubt():
    assert "deceased" in respond("Dan passed away", build_ctx({"total": 120000, "name": ""})).tags


def test_742_moshe_card():
    assert "deceased" in _d("Moshe passed away", name="משה לוי").tags
    assert "deceased" not in _d("Moses passed away", name="משה לוי").tags


# ── 744 ──
def test_744_hebrew_message_unchanged():
    assert _d("אשלם ב-11/9").promise_date != date(2026, 11, 9)


# ── 745 ──
@pytest.mark.parametrize("text,want", [
    ("I'll pay before next week", date(2026, 11, 15)), ("נשלם לפני שבוע הבא", date(2026, 11, 15)),
                                       ("we will pay next week", date(2026, 11, 19))])
def test_745_more(text, want):
    assert _d(text).promise_date == want


# ── 746 / 747 ──
@pytest.mark.parametrize("text", ["отписаться пожалуйста", "хватит!"])
def test_746_more(text):
    assert _d(text).stop is Stop.PERMANENT


@pytest.mark.parametrize("text", ["Он скончался", "رحمها الله"])
def test_747_more(text):
    d = _d(text)
    assert "פטירה" in (d.owner_summary or "") and d.escalate is Escalation.URGENT


# ── 748 / 749 / 750 ──
@pytest.mark.parametrize("text", ["the transfer is in transit", "ההמחאה בדרך אליכם"])
def test_748_more(text):
    assert _d(text).stop is not Stop.NONE


@pytest.mark.parametrize("text", ["my employer is covering it", "הביטוח שלי מכסה את זה"])
def test_749_more(text):
    assert _d(text).stop is not Stop.NONE


@pytest.mark.parametrize("text", ["בעלי בצבא", "I'm on active duty", "אני חיילת"])
def test_750_more(text):
    assert "reservist" in _d(text).tags, text


@pytest.mark.parametrize("text", ["I'm in the army surplus store", "a soldier of fortune called me"])
def test_750_controls(text):
    assert "reservist" not in _d(text).tags, text
