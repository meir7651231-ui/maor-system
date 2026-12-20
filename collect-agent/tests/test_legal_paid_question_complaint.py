"""משפט 20.12 §2 · «שילמתי? למה שולחים?» = טענת תשלום (השהיה), לא שאלה בלבד.

פסיקה: `team/legal-rulings-2026-12-20.md` §2. שאלה שמצורפת אליה התנגדות לשליחה («למה שולחים», «why are you sending»)
היא טענה שהחוב שולם בניסוח רטורי. המשך דרישת תשלום ממי שאומר ששילם, לפני שבעל העסק בדק = לחץ (הגנת הצרכן §3) והטעיה
אפשרית (§2). עלות הטעות בכיוון השני (השהיה + כרטיס) נמוכה. «שילמתי?» לבד — לא נעול כאן (מותר כשאלה, §2)."""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

CLAIM_WITH_OBJECTION = ["שילמתי? למה שולחים?", "שילמתי? למה אתם שולחים לי?", "שילמתי, למה שולחים?",
                        "למה שולחים? שילמתי", "I paid? why are you sending this?", "why are you texting me, I paid?"]


@pytest.mark.parametrize("text", CLAIM_WITH_OBJECTION)
def test_paid_question_with_objection_pauses(text):
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))
    assert (d.intent, d.stop) == (Intent.PAID_CLAIM, Stop.PAUSE), (text, d.intent, d.stop)
    assert "₪" not in (d.reply or "") and "/p/" not in (d.reply or "")   # אישור העצירה בלי סכום וקישור תשלום
