"""מבקר סבב 412 — תקיפת 633 (FFFFFF ✓ · GGGGGG ✓) + ייצוא בקשת עיון ללקוח מסומן ר-6.

633: `redact_for_llm` מסיר שם עם עד 3 אותיות-שימוש («וכשדנה»), תעתיק לטיני («Dana», «DANA»), «רח׳ הרצל 12»; הודעת לקוח
מסומן ר-6 לא נשלחת ל-LLM — 411 הפך לרגיל ע״י המנהל.

HHHHHH 🟡 · `app/conversation.py` → `redact_for_llm` / `_ADDRESS_RX`: (א) שם עם ניקוד («דָּנָה») עובר כמו שהוא; (ב) כתובת
באנגלית («12 Herzl St, Holon») לא מזוהה. הצעה: להסיר ניקוד (U+0591–U+05C7) לפני ההתאמה;
תבנית `\\d+\\s+\\w+\\s+(St|Street|Rd|Ave)`.

IIIIII 🟡 · `app/conversation.py` → `respond` (שער ר-9 של 633 = `OWNER_HOLDS` בלבד): לקוח
**בהשהיית מצוקה** (distress — מידע בריאותי/נפשי) או מול עו״ד / במחלוקת —
הודעה לא-מזוהה שלו נשלחת ל-LLM בחו״ל. מצוקה היא המידע הרגיש ביותר במערכת. הצעה:
גם `_HARD_PAUSES` (לפחות distress) ⇒ בלי LLM.

JJJJJJ 🟢 · `redact_for_llm` (אותיות-שימוש `[ובכלמשה]{0,3}`): לקוח ששמו מילה רגילה («אור בן») ⇒ «הבן שלי ישלם» ⇒
«ה[שם] שלי ישלם», «את האור» ⇒ «את ה[שם]» — הסיווג מאבד את «הבן» (סימן לצד שלישי/קטין). הצעה: לא להסיר שם שהוא מילה
מילונית נפוצה אחרי ה׳ הידיעה, או רק כשהוא צמוד לשם המשפחה.

KKKKKK 🟡 · `app/service.py` → `customer_data_export` (messages עם `direction='note'` / intent `hold_note`): הערת-הבעלים
מהסימון («אחות המנוחה ביקשה שלא נפנה, הבן מסוכסך עם המשפחה») נמסרת **כמו שהיא** בייצוא העיון, בלי סימון ב-
`review_before_handover` — למרות שה-`note` של הייצוא מצהיר ש«פרטים של צד שלישי אינם כלולים». הערות פנימיות עם מידע על
אחרים (אחות, בן) יוצאות למבקש/ת. הצעה: הערות-בעלים ⇒ `review_before_handover` (בעל העסק מחליט מה למסור)."""
import json
from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.conversation import Context, OpenInvoice, redact_for_llm


def _ctx(name="דנה כהן"):
    return Context(today=date(2026, 12, 5), business="סטודיו מאיר", customer_name=name,
                   invoices=(OpenInvoice("1001", 120000),))


def test_redaction_633_holds_control():
    for text, leak in (("וכשדנה תגיע נשלם", "דנה"), ("DANA here", "DANA"), ("רח׳ הרצל 12 חולון", "הרצל 12")):
        assert leak not in redact_for_llm(text, _ctx())


@pytest.mark.parametrize("text,leak", [("דָּנָה פה, לגבי החשבון", "דָּנָה"), ("I live at 12 Herzl St, Holon", "Herzl")])
@pytest.mark.xfail(strict=True, reason="HHHHHH: שם עם ניקוד וכתובת באנגלית עוברים ל-LLM")
def test_redaction_niqqud_and_english_address(text, leak):
    assert leak not in redact_for_llm(text, _ctx())


@pytest.mark.xfail(strict=True, reason="JJJJJJ: שם שהוא מילה רגילה נמחק אחרי ה׳ הידיעה ומשבש את הסיווג")
def test_common_word_name_not_over_redacted():
    assert "הבן" in redact_for_llm("הבן שלי ישלם בשבוע הבא", _ctx("אור בן"))


class _Rec:
    def __init__(self):
        self.seen: list[str] = []

    def classify(self, text: str) -> str:
        self.seen.append(text)
        return "unknown"


def _llm_seen(svc, paused):
    rec = _Rec()
    svc.sync()
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbox.llm = rec
    if paused:
        svc.db.x("UPDATE customers SET paused_reason=? WHERE id=1", (paused,))
    svc.inbound("sms", "050-1234567", "שלום, אני לא יודע מה לעשות עם זה")
    return rec.seen


def test_minor_hold_not_sent_to_llm_control(svc, fake_gi):
    svc.sync()
    assert svc.inbox is not None
    svc.set_hold(1, "minor")
    assert _llm_seen(svc, None) == []


@pytest.mark.xfail(strict=True, reason="IIIIII: הודעה של לקוח בהשהיית מצוקה נשלחת ל-LLM בחו״ל")
def test_distress_not_sent_to_llm(svc, fake_gi):
    assert _llm_seen(svc, "distress") == []


def _export_with_note(svc):
    svc.sync()
    assert svc.inbox is not None
    svc.inbound("sms", "050-1234567", "איך משלמים?")
    svc.set_hold(1, "deceased", "אחות המנוחה ביקשה שלא נפנה, הבן מסוכסך עם המשפחה")
    return svc.customer_data_export(1, "owner")


def test_export_audited_control(svc, fake_gi):
    _export_with_note(svc)
    assert svc.db.one("SELECT 1 FROM audit WHERE action='customer_data_export'")


@pytest.mark.xfail(strict=True, reason="KKKKKK: הערת-בעלים עם מידע על צד שלישי נמסרת בייצוא העיון בלי סימון לבדיקה")
def test_owner_note_flagged_for_review_not_handed_over(svc, fake_gi):
    ex = _export_with_note(svc)
    handed = json.dumps({k: v for k, v in ex.items() if k != "review_before_handover"}, ensure_ascii=False)
    assert "מסוכסך" not in handed
