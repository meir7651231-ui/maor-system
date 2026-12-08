"""מנהל 692 · מבקר 446 EEEEEEEE 🟠 — עיתוי שאחריו שלילה גורפת = הכחשת החוב כולו ⇒ מחלוקת (השהיה + כרטיס).
«אני לא חייבת את זה עכשיו ולא בעתיד» היה UNKNOWN: התואר «עכשיו» נבלע כעיתוי והשלילה שאחריו לא נספרה כסיבה,
והתזכורות המשיכו ללקוח שמכחיש את החוב. בקרות: «אף פעם לא איחרתי» / «לא אהיה בבית» / «never been late»
אינן שלילת החוב ⇒ נשאר עיתוי.
"""
import pytest

from app.conversation import Intent, detect

HE_HEADS = ["אני לא חייבת אותה", "אני לא חייב את זה", "אנחנו לא חייבים את הסכום הזה", "אני לא חייבת את זה"]
HE_WHEN = ["עכשיו", "היום", "כרגע", "עדיין"]
HE_NEVER = ["ולא בעתיד", "וגם לא בעתיד", "וגם לא אחר כך", ", לא אחרי זה", "ולא אף פעם", "ולא לעולם",
            "ולא אהיה חייבת", "וגם לא נהיה חייבים", "ואף פעם לא אהיה חייב"]
HE_BENIGN = ["", ", אשלם בסוף החודש", ", אף פעם לא איחרתי", ", לא אהיה בבית עד יום ראשון", " כי אין לי כסף"]
EN_HEADS = ["I don't owe this", "I do not owe it", "we don't owe this invoice", "I dont owe the amount"]
EN_WHEN = ["now", "yet", "right now", "today"]
EN_NEVER = ["or ever", "and never will", ", not later, not ever", "and I will never owe it", "and won't ever",
            "nor ever"]
EN_BENIGN = ["", ", I'll pay on the 10th", ", I have never been late", ", it's due next week"]


@pytest.mark.parametrize("text", [f"{h} {w}{n}" if n.startswith(",") else f"{h} {w} {n}"
                                  for h in HE_HEADS for w in HE_WHEN for n in HE_NEVER]
                         + [f"{h} {w}{n}" if n.startswith(",") else f"{h} {w} {n}"
                            for h in EN_HEADS for w in EN_WHEN for n in EN_NEVER])
def test_timing_then_blanket_denial_is_dispute(text):
    assert Intent.DISPUTE in detect(text), text


@pytest.mark.parametrize("text", [f"{h} {w}{b}" for h in HE_HEADS for w in HE_WHEN for b in HE_BENIGN]
                         + [f"{h} {w}{b}" for h in EN_HEADS for w in EN_WHEN for b in EN_BENIGN])
def test_timing_without_denial_stays_timing(text):
    assert Intent.DISPUTE not in detect(text), text
