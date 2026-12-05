"""מנהל 655 · מבקר 424 IIIIIII 🟠 — «<מסמך> של דנה, לא שלי … אני דנה»: הלקוחה מזדהה בעצמה ומערערת ⇒ מחלוקת,
לא מספר שגוי (תיקון BBBBBBB מחק לה את הטלפון וסימן הסרה). בקרות: BBBBBBB (זר בלי הזדהות) נשאר wrong_person;
«אני לא דנה» / «אני אחותה של דנה» — לא נחשבים הזדהות."""
from __future__ import annotations

import pytest

from app.conversation import respond
from evals.harness import build_ctx
from tests.test_critic_round422_sms_outage import _send


def _intent(t):
    return respond(t, build_ctx({})).intent.value


@pytest.mark.parametrize("text", [
    "הסכום בחשבונית של דנה, לא שלי, אלא של החברה שלי — אני דנה",
    "אני דנה. החשבונית של דנה לא שלי, זה של העסק",
    "כאן דנה, החוב של דנה לא שלי — זה של בעלי לשעבר",
    "זאת דנה. החשבונית של דנה? לא שלי הסכום הזה",
])
def test_self_identified_denial_is_dispute(text):
    assert _intent(text) == "dispute"


@pytest.mark.parametrize("text", [
    "החשבונית של דנה, לא שלי — היא בחו״ל",          # BBBBBBB — זר
    "החשבונית של דנה לא שלי, אני לא דנה",            # 649 — מכריז שאינו הלקוחה
    "החשבונית של דנה לא שלי, אני אחותה",             # 651 — קרבה
])
def test_stranger_controls_still_wrong_person(text):
    assert _intent(text) == "wrong_person"


def test_self_identified_keeps_channel(svc, fake_gi):
    r = _send(svc, "הסכום בחשבונית של דנה, לא שלי, אלא של החברה שלי — אני דנה")
    assert r["phone"] and not r["opted_out"] and r["disputed"]
