"""מבקר 448 · FFFFFFFF — הכרעת Grok 8.12: «מחלוקת רק כשיש שלילת חוב מוחלטת בלי מועד עתידי».

לפני: אחרי 692 כל «ולא בעתיד / אחר כך / not ever» נספר כהכחשה גורפת — גם «ולא בעתיד הקרוב», «אחר כך החודש»,
«not ever late», וגם כשבהמשך מופיע מועד («…, רק בחודש הבא» / «I'll pay the 10th»). בקרות (כלל הצמצום): שלילה
מוחלטת בלי מועד נשארת מחלוקת, וגם סיבות מחלוקת מפורשות («שגויה», «לא שלי») גוברות על מועד."""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

TIMING = ["אני לא חייבת את זה עכשיו ולא בעתיד, רק בחודש הבא",
          "אני לא חייבת אותה עכשיו וגם לא אחר כך, אשלם ב-10",
          "אני לא חייבת את זה עכשיו ולא בעתיד הקרובה",
          "אני לא חייבת אותה עכשיו וגם לא אחר כך השבוע",
          "I don't owe this now or ever late, I'll pay on the 10th",
          "I don't owe it now and never will be late, I will pay next month",
          "I don't owe this yet, not ever behind"]
DISPUTE = ["אני לא חייבת את זה עכשיו ולא בעתיד", "אני לא חייבת אותה עכשיו ולא לעולם",
           "אני לא חייבת את זה עכשיו וגם לא אחר כך", "אני לא חייבת אותה עכשיו ולא אהיה חייבת",
           "אני לא חייבת אותה עכשיו, היא שגויה, אשלם רק בחודש הבא", "I don't owe this now or ever",
           "I don't owe this now and never will", "I don't owe it now, not later, not ever",
           "I don't owe this now, it's wrong, I'll pay the 10th"]


@pytest.mark.parametrize("text", TIMING)
def test_future_date_is_timing(text):
    assert Intent.DISPUTE not in detect(text)


@pytest.mark.parametrize("text", DISPUTE)
def test_absolute_denial_still_dispute(text):
    assert Intent.DISPUTE in detect(text)
