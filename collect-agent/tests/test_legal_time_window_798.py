"""משפט 21.12 · מנהל 798/800/804 — בקשת «אל תפנו אליי» מוגבלת בזמן. `team/legal-rulings-2026-12-21.md`.

ההכרעה: חלון זמן מפורש («בשבת», «בלילה», «לפני ראשון», «השבוע», «today», «at night», «on weekends») ⇒ **מותר**
השהיה + כרטיס במקום הסרה קבועה, וגם הסרה קבועה מותרת (מחמירה). השומר נועל רק את מה שחובה בכל מקרה:
(1) אף פעם לא ממשיכים לשלוח (stop ≠ NONE); (2) השהיה = בלי שחרור אוטומטי (pause_until=None), בלי מענה אוטומטי,
ועם כרטיס; (3) «ובכלל / אף פעם / or ever» ⇒ הסרה קבועה; (4) בלי חלון ⇒ הסרה קבועה.
כך המנוע רשאי לאחד את «אל תשלחו לי הודעות בשבת» לדין «Never text me on Shabbat» (השהיה) בלי לשבור את השומר."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

WINDOW = ["אל תשלחו לי הודעות בשבת", "אל תשלחו לי הודעות בלילה", "do not text me at night", "Never text me on Shabbat",
          "אל תפנו אליי לפני ראשון", "אל תכתבו לי השבוע", "stop sending reminders until Friday",
          "Do not contact me this week, after that we'll see", "stop texting me today",
          "stop texting me today, after that ok", "don't text me on weekends"]
FOREVER = ["אל תשלחו לי הודעות בשבת ובכלל", "do not text me at night or ever", "אל תפנו אליי לפני ראשון ואף פעם",
           "stop texting me", "אל תשלחו לי הודעות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", WINDOW)
def test_time_window_never_keeps_sending(text):
    d = _d(text)
    assert d.stop in (Stop.PAUSE, Stop.PERMANENT), (text, d.intent, d.stop)
    if d.stop == Stop.PAUSE:   # השהיה מותרת רק בתנאים: לא פגה לבד, לא עונה לבד, כרטיס לבעל העסק
        assert d.pause_until is None and not d.auto_send and d.owner_actions, (text, d.pause_until, d.auto_send)


@pytest.mark.parametrize("text", FOREVER)
def test_forever_or_no_window_is_permanent_opt_out(text):
    d = _d(text)
    assert (d.intent, d.stop) == (Intent.OPT_OUT, Stop.PERMANENT), (text, d.intent, d.stop)


@pytest.mark.parametrize("text", ["I think the amount is wrong", "pretty sure the total is wrong"])
def test_800c_soft_dispute_pauses(text):
    d = _d(text)
    assert (d.intent, d.stop) == (Intent.DISPUTE, Stop.PAUSE), (text, d.intent, d.stop)
