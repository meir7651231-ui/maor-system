"""QA 21.12 (621c423a, אימות 71062639): «⛔ הסרה» מכרטיס «אל תפנו אליי» סגר **כל** הודעה `intent=unknown` — גם שאלה
אמיתית («יש לי שאלה על החשבונית 1001»). עכשיו נסגרת רק בקשת ה-soft עצמה (או חזרה עליה: «באמת, עדיף שלא תפנו»).
"""
import pytest

from tests.test_qa_n1_paid_claim_survives_opt_out import SOFT, _run

QS = ["יש לי שאלה על החשבונית 1001", "מה זה החיוב הזה בדיוק?", "can you explain this invoice?"]


@pytest.mark.parametrize("q", QS)
@pytest.mark.parametrize("order", ["after", "before"])
def test_real_question_survives(svc, q, order):
    inbox = _run(svc, [SOFT, q] if order == "after" else [q, SOFT])
    ins = [r for r in inbox if r["direction"] == "in"]
    bodies = [r["body"] for r in ins]
    assert any(q in b for b in bodies), inbox
    assert not any(SOFT in b for b in bodies), inbox   # בקשת ה-soft עצמה — נסגרת


def test_echo_closed(svc):
    assert _run(svc, [SOFT, "באמת, עדיף שלא תפנו"]) == []
