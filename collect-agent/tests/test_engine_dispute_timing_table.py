"""גבי מנוע · טבלת בקרות אחת ל«לא חייב/ת אותה/ו + תואר-זמן + המשך»
(המלצת מבקר 435 אחרי NNNNNNN⇒PPPPPPP⇒SSSSSSS⇒TTTTTTT).

כל תיקון פר-ממצא ב-RX[Intent.DISPUTE] סביב «לא חייבת אותה» פתח זיהוי-יתר או חסר. הטבלה נועלת את כל הקטגוריות יחד:
  סיבה (שגויה/לא שלי/טעות בסכום/לא הזמנתי) ⇒ מחלוקת · הודאה («טעות שלי») · עיתוי («לא נכון לשלם לפני המועד»,
  «אשלם מחר») · קושי («כי אין לי כסף») ⇒ **לא** מחלוקת.
"""
import pytest

from app.conversation import Intent, detect

HEADS = ["אני לא חייבת אותה", "אני לא חייב אותו", "אנחנו לא חייבים אותה"]
TIMING = ["עכשיו", "עדיין", "כרגע", "היום", "השבוע"]

REASON = ["כי היא שגויה", ", היא בכלל לא שלי", "כי יש טעות בסכום", ", הסכום לא נכון", "כי לא הזמנתי את זה",
          ", זו טעות", "כי לא ביקשתי את השירות"]
NOT_DISPUTE = [
    ", טעות שלי, אשלם מחר",                      # הודאה
    ", הטעות מצדי",                              # הודאה
    ", לא נכון לשלם לפני שמגיע המועד",            # עיתוי
    ", זה לא נכון לי עכשיו",                     # נוחות
    ", אשלם בסוף החודש",                         # הבטחה
    "כי אין לי כסף",                             # קושי
    ", אין לי כסף לא קיבלתי משכורת",             # קושי
    "",                                          # עיתוי ערום
]


@pytest.mark.parametrize("head", HEADS)
@pytest.mark.parametrize("when", TIMING)
@pytest.mark.parametrize("tail", REASON)
def test_timing_then_reason_is_dispute(head, when, tail):
    t = f"{head} {when}{tail if tail.startswith(',') else ' ' + tail}"
    assert Intent.DISPUTE in detect(t), t


@pytest.mark.parametrize("head", HEADS)
@pytest.mark.parametrize("when", TIMING)
@pytest.mark.parametrize("tail", NOT_DISPUTE)
def test_timing_then_admission_timing_hardship_not_dispute(head, when, tail):
    t = f"{head} {when}{tail if (not tail or tail.startswith(',')) else ' ' + tail}"
    assert Intent.DISPUTE not in detect(t), t


@pytest.mark.parametrize("head", HEADS)
def test_bare_head_is_dispute(head):
    assert Intent.DISPUTE in detect(head)
