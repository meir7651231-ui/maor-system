"""מבקר 761 · BBBBBBBBBBBBBBBBBBBB 🟡: העדפת-ערוץ בניסוח שכן ⇒ UNKNOWN בלי `channel_pref` ובלי השהיה.

`channel_pref_605` תופס «אל תתקשרו אליי, רק בהודעה», «רק בוואטסאפ בבקשה», «don't call me, text only»,
«email only please»
⇒ channel_pref + PAUSE. אבל «אל תתקשרו, רק הודעות» (רבים, בלי «אליי»), «אני מעדיפה הודעות ולא שיחות»,
«please don't call, only text», «only whatsapp please» ⇒ UNKNOWN + Stop.NONE בלי התג — ההעדפה לא נרשמת,
והתזכורות ממשיכות כרגיל עד שבעל העסק יקרא את הכרטיס.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

MISSED = ["אל תתקשרו, רק הודעות", "אני מעדיפה הודעות ולא שיחות", "please don't call, only text", "only whatsapp please"]
CONTROLS = ["אל תתקשרו אליי, רק בהודעה", "רק בוואטסאפ בבקשה", "don't call me, text only", "email only please"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="BBBBBBBBBBBBBBBBBBBB: «אל תתקשרו, רק הודעות» ⇒ בלי channel_pref")
@pytest.mark.parametrize("text", MISSED)
def test_channel_pref_detected(text):
    d = _d(text)
    assert "channel_pref" in d.tags and d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_channel_pref(text):
    d = _d(text)
    assert "channel_pref" in d.tags and d.stop is not Stop.NONE
