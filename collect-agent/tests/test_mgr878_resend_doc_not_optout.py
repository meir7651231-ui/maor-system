"""מנהל 878 (שארית 877 (א) 🔴): «אל תשלחו שוב את החשבונית» / «אם לא תשלחו שוב את החשבונית לא אשלם» ⇒ היה הסרה לצמיתות.

באג: חוק ההסרה הוותיק «(אל|לא) תשלחו … (יותר|שוב)» קרא «שוב» כמילת תמידיות גם כשהמושא הוא מסמך ⇒ לקוח שדורש
חשבונית («אם לא תשלחו שוב את החשבונית לא אשלם») או שמודיע שהיא כבר אצלו («החשבונית אצלי, אל תשלחו אותה שוב»)
הוסר מהתזכורות לצמיתות וקיבל «לא יישלחו אליכם עוד תזכורות». עכשיו: ההסרה נשארת רק אם היא קיימת גם בלי הקטע
«לא לשלוח שוב את המסמך». בלי מסמך / עם מילת תמידיות אמיתית — הסרה כמו קודם (הצד השמרני, §30א).
"""
from __future__ import annotations

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אל תשלחו שוב את החשבונית", "אל תשלחו לי שוב את החשבונית", "אל תשלחו לי את החשבונית שוב",
    "אל תשלחו שוב את הקישור, יש לי", "קיבלתי קבלה, לא לשלוח שוב את הקבלה",
    "החשבונית אצלי, אל תשלחו אותה שוב", "הקישור אצלי, אל תשלחו אותו שוב",        # כינוי + מסמך קודם
    "אם לא תשלחו שוב את הקישור לא אוכל לשלם",
])
def test_do_not_resend_document_is_not_permanent_removal(text):
    d = _d(text)
    assert d.intent.value != "opt_out"
    assert d.stop is not Stop.PERMANENT
    assert "לא יישלחו" not in (d.reply or "")
    assert d.escalate.name != "NONE"           # בעל העסק רואה כרטיס


@pytest.mark.parametrize("text", [
    "אם לא תשלחו שוב את החשבונית לא אשלם", "אם לא תשלחו שוב את החשבונית אני לא משלם",
    "עד שלא תשלחו שוב את החשבונית אני לא משלם",
])
def test_conditional_demand_for_invoice_is_not_removal(text):
    d = _d(text)
    assert d.intent.value in ("copy_request", "dispute")     # «לא אשלם» ⇒ מחלוקת (ישן); «אני לא משלם» ⇒ בקשת העתק
    assert d.stop is not Stop.PERMANENT
    assert "לא יישלחו" not in (d.reply or "")
    assert d.escalate.name != "NONE"


def test_bare_do_not_resend_between_document_and_positive_request():
    d = _d("קיבלתי חשבונית. אל תשלחו שוב. תשלחו פירוט של העבודה")
    assert d.intent.value == "copy_request"
    assert d.stop is not Stop.PERMANENT


@pytest.mark.parametrize("text", [
    "אל תשלחו שוב", "אל תשלחו לי שוב", "אל תשלחו לי שוב הודעות", "אל תשלחו יותר",       # בלי מסמך
    "אל תשלחו אותו שוב", "אל תשלחו לי את זה שוב",                                      # כינוי בלי מסמך קודם
    "קיבלתי את החשבונית, אל תשלחו שוב",                                              # חשוף, בלי בקשה חיובית (דו-משמעי)
    "אל תשלחו לי יותר את החשבונית שוב",                                              # מילת תמידיות (877 (ד))
    "אל תשלחו לי שוב הודעות על החשבונית",                                            # המושא הוא ההודעות
    "החשבונית אצלי, אל תשלחו אותה שוב ואל תשלחו לי יותר הודעות",                        # הסרה אמיתית לצד הקטע
    "אל תשלחו שוב את החשבונית, תפסיקו לשלוח",
    "אם לא תשלחו שוב את החשבונית לא אשלם. ותפסיקו להטריד אותי",
])
def test_real_removal_requests_unchanged(text):
    d = _d(text)
    assert d.intent.value == "opt_out"
    assert d.stop is Stop.PERMANENT
