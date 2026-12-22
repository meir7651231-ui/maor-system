"""מבקר 763 · DDDDDDDDDDDDDDDDDDDD 🟡 (תקיפת 372905ed): משלם/ת-צד-ג׳ בניסוח «אחראי/handles» ⇒ UNKNOWN בלי השהיה.

372905ed (QA38-749) סגר «אמא שלי מטפלת בתשלום הזה», «my employer covers this», «רואה החשבון שלי מטפל בזה»,
«הביטוח שלי מכסה את זה» ⇒ PROMISE + PAUSE (צד ג׳ משלם). אבל «בעלי אחראי על החשבונות», «my husband handles the bills»,
«my accountant handles payments», «the school pays for it» ⇒ UNKNOWN + Stop.NONE — התזכורות ממשיכות ללקוח/ה שאמר/ה
שמישהו אחר משלם, בעוד הניסוח השכן משהה.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

MISSED = ["בעלי אחראי על החשבונות", "my husband handles the bills", "my accountant handles payments",
          "the school pays for it"]
CONTROLS = ["אמא שלי מטפלת בתשלום הזה", "my employer covers this", "רואה החשבון שלי מטפל בזה", "הביטוח שלי מכסה את זה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDDDD: «my husband handles the bills» ⇒ UNKNOWN+NONE")
@pytest.mark.parametrize("text", MISSED)
def test_third_party_handles_pauses(text):
    d = _d(text)
    assert d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_third_party_pauses(text):
    assert _d(text).stop is not Stop.NONE
