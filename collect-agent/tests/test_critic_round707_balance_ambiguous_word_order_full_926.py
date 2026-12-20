"""מבקר 707 (ZZZZZZZZZZZZZZZZZ 🟠, שארית 926/934): העמימות «היתרה 300» תלויה בסדר-מילים ⇒ 1,200 מלא בלי צ׳יפ.
חוב 1,200 ₪. 926 קבע ש-«שילמתי היום היתרה 300» עמום (שולם או נשאר?) ⇒ partial + `balance_ambiguous`, ו-934 מציג
עליו צ׳יפ ❔ «לא ברור» בכרטיס. אבל אותו משפט בסדר אחר או בלי ה«ה» נקרא כתשלום מלא ודאי: «שילמתי היתרה היום 300»,
«שילמתי היתרה אתמול 300», «שילמתי היום יתרה 300», «העברתי אתמול יתרה 300», «שילמתי אתמול יתרה של 300» ⇒
«ששילם/ה 1,200 ₪. התזכורות הושהו», בלי צ׳יפ — העמימות נעלמת ותזכורות על 900 ₪ מושהות.
בקרות: «שילמתי היום היתרה 300» / «העברתי היום היתרה 300» ⇒ balance_ambiguous; «שילמתי את כל היתרה, 300» ⇒ מלא.
"""
import pytest

from app.conversation import BALANCE_AMBIGUOUS_TAG, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZ: סדר-מילים / בלי ה׳ ⇒ 1,200 מלא בלי עמימות")
@pytest.mark.parametrize("text", ["שילמתי היתרה היום 300", "שילמתי היתרה אתמול 300", "שילמתי היום יתרה 300",
                                  "העברתי אתמול יתרה 300", "שילמתי אתמול יתרה של 300"])
def test_reordered_balance_not_silent_full(text):
    d = _d(text)
    assert BALANCE_AMBIGUOUS_TAG in d.tags or "partial" in d.tags or "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי היום היתרה 300", "העברתי היום היתרה 300"])
def test_control_ambiguous(text):
    assert BALANCE_AMBIGUOUS_TAG in _d(text).tags


def test_control_whole_balance_full():
    d = _d("שילמתי את כל היתרה, 300")
    assert "partial" not in d.tags and BALANCE_AMBIGUOUS_TAG not in d.tags


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZ: מקצה לקצה — הכרטיס בלי צ׳יפ")
def test_end_to_end_reordered(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי היתרה היום 300")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert BALANCE_AMBIGUOUS_TAG in (out.get("tags") or []) or "1,200 ₪. התזכורות הושהו" not in pre
