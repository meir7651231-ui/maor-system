"""מנהל 694 · מבקר 448 FFFFFFFF — השלילה הגורפת של 692 הייתה רחבה מדי: דחייה קצובה («ולא בעתיד הקרוב»,
«וגם לא אחר כך החודש») והיסטוריית תשלום («not ever late», «never will be late») נספרו כהכחשת החוב ⇒
השהיה + כרטיס דחוף על לקוח שמבטיח לשלם. עכשיו: «בעתיד הקרוב» / «אחר כך + תקופה» / «ever late» אינם שלילה גורפת.
בקרות: השלילה הגורפת עצמה («ולא בעתיד», «וגם לא אחר כך», «or ever», «never will») נשארת מחלוקת —
גם כשאחריה פסיק ומשפט נוסף, וגם «ולא בעתיד הקרוב ולא בעתיד הרחוק».
"""
import pytest

from app.conversation import Intent, detect

HE_HEADS = ["אני לא חייבת אותה", "אני לא חייב את זה", "אנחנו לא חייבים את הסכום הזה"]
HE_WHEN = ["עכשיו", "היום", "כרגע", "עדיין"]
HE_NEAR = ["ולא בעתיד הקרוב", "וגם לא בעתיד הקרוב, רק בחודש הבא", "וגם לא אחר כך החודש",
           "ולא אחר כך השבוע, רק בסוף החודש", ", לא אחרי זה בחודש הזה", "ולא אחר כך היום",
           "ולא בעתיד הקרוב, אשלם בינואר"]
HE_NEVER = ["ולא בעתיד", "ולא בעתיד, תפסיקו לשלוח", "וגם לא אחר כך", "וגם לא אחר כך, זה סופי", "ולא אחרי זה",
            "ולא בעתיד הקרוב ולא בעתיד הרחוק", "ולא בעתיד הקרוב כי היא שגויה", "ולא בעתיד הרחוק"]
EN_HEADS = ["I don't owe this", "I do not owe it", "we don't owe this invoice"]
EN_WHEN = ["now", "yet", "right now", "today"]
EN_NEAR = ["— not ever late, will pay the 10th", ", not ever been late", "and never will be late",
           "and won't ever be late", ", not ever behind on payments", "and will not ever miss a payment"]
EN_NEVER = ["or ever", "and never will", "and never will be yours to collect", ", not ever, stop", "and won't ever",
            "or ever, and I was not ever late either", ", not ever late and it is wrong"]


def _join(h, w, tail):
    return f"{h} {w}{tail}" if tail.startswith(",") else f"{h} {w} {tail}"


@pytest.mark.parametrize("text", [_join(h, w, n) for h in HE_HEADS for w in HE_WHEN for n in HE_NEAR]
                         + [_join(h, w, n) for h in EN_HEADS for w in EN_WHEN for n in EN_NEAR])
def test_bounded_deferral_or_history_is_not_dispute(text):
    assert Intent.DISPUTE not in detect(text), text


@pytest.mark.parametrize("text", [_join(h, w, n) for h in HE_HEADS for w in HE_WHEN for n in HE_NEVER]
                         + [_join(h, w, n) for h in EN_HEADS for w in EN_WHEN for n in EN_NEVER])
def test_blanket_denial_still_dispute(text):
    assert Intent.DISPUTE in detect(text), text
