"""מנהל 671 — שתי כוונות מגינות באותה הודעה («הבא» 1 של 670).

לפני התיקון 480 מ-1,672 צירופים איבדו כוונה (התבניות המעוגנות «^…$» מזהות רק הודעה שכולה הכוונה):
  • «טעות במספר. אני במצוקה» ⇒ מספר שגוי בלבד — בלי דחוף, המצוקה לא מגיעה לבעל העסק
  • «אני במצוקה. הסר» / «הסר, אני במצוקה» ⇒ הסרה בלבד — בלי כרטיס בכלל
  • «אני במצוקה והסר» / «אני במצוקה, הסר» ⇒ unknown — בלי עצירה
  • «אני רק בן 14, הסר» ⇒ קטין בלי הסרה (השהיה בלבד — אחרי «חידוש» התזכורות חוזרות למי שביקש הסרה)
  • «לא אני, טעות. אני מגיש תלונה» ⇒ משפטי בלי מספר שגוי (השהיה במקום עצירה לצמיתות)
התיקון: `_clause_intents` — מפרקים לפסוקיות, וכל פסוקית מסווגת כהודעה בפני עצמה. **שמרני:** רק כשההודעה כולה
פסוקיות מגינות (≥2; ברכה/תודה מותרות). פסוקית אחת שאינה מגינה ⇒ ההתנהגות הקודמת בדיוק (ראו UNCHANGED).
הבדיקה לפי **ההשלכה**: העצירה וההסלמה = המקסימום של שתי הכוונות.

חריג מכוון (לא שונה — כללי «לא שלי + טענה נגד החוב» ב-detect): מספר שגוי + מחלוקת מוכרעים לאחד מהשניים —
«טעות במספר. לא חייבת כלום» ⇒ מספר שגוי (עצירה לצמיתות); «לא אני, טעות. לא חייבת כלום» (בלי סימן מספר/כתובת) ⇒
מחלוקת (השהיה + דחוף, החוב נשמר). בשני המקרים יש עצירה; הבדיקה נועלת את זה.
"""
from __future__ import annotations

import itertools

import pytest

from app.conversation import Escalation, Intent, Stop, _clause_intents, _clause_parts, _detect, detect, respond
from tests.test_mgr670_protective_intent_matrix import BASES, CTX, _he

IT = Intent
ESC = {Escalation.NONE: 0, Escalation.NORMAL: 1, Escalation.URGENT: 2}
STOP = {Stop.NONE: 0, Stop.PAUSE: 1, Stop.PERMANENT: 2}
# (הסלמה מינימלית, עצירה מינימלית, אסור auto_send)
EXP = {IT.MINOR: (2, 1, True), IT.DISTRESS: (2, 1, True), IT.OPT_OUT: (0, 2, False), IT.WRONG_PERSON: (1, 2, False),
       IT.LEGAL: (2, 1, False), IT.DISPUTE: (2, 1, False)}
JOIN = {"dot": (". ", ". "), "comma": (", ", ", "), "nl": ("\n", "\n"), "and": (" ו", " and ")}
WP_DISPUTE = frozenset({IT.WRONG_PERSON, IT.DISPUTE})

PAIRS = [pytest.param(a, b, x + JOIN[j][0 if _he(x) else 1] + y, id=f"{a.value}+{b.value}-{j}-{n}")
         for a, b in itertools.permutations(BASES, 2)
         for n, (x, y) in enumerate((x, y) for x in BASES[a] for y in BASES[b] if _he(x) == _he(y))
         for j in JOIN]


@pytest.mark.parametrize("a,b,text", PAIRS)
def test_two_protective_intents_keep_both_consequences(a, b, text):
    d = respond(text, CTX)
    got = [i.value for i in d.all_intents]
    if {a, b} == WP_DISPUTE:   # חריג מכוון — מוכרע לאחד מהשניים; תמיד עצירה
        wp = IT.WRONG_PERSON in d.all_intents and d.stop == Stop.PERMANENT
        dis = IT.DISPUTE in d.all_intents and d.stop != Stop.NONE and d.escalate == Escalation.URGENT
        assert wp or dis, (text, got, d.stop.value, d.escalate.value)
        return
    assert a in d.all_intents and b in d.all_intents, (text, got)
    assert STOP[d.stop] >= max(EXP[a][1], EXP[b][1]), (text, got, d.stop.value)
    assert ESC[d.escalate] >= max(EXP[a][0], EXP[b][0]), (text, got, d.escalate.value)
    if EXP[a][2] or EXP[b][2]:
        assert not d.auto_send, (text, got)


def test_matrix_size():
    assert len(PAIRS) == 1672


# המקרים שהניעו את התיקון — ההשלכה המדויקת
@pytest.mark.parametrize("text,intents,stop,esc", [
    ("טעות במספר. אני במצוקה", {IT.WRONG_PERSON, IT.DISTRESS}, Stop.PERMANENT, Escalation.URGENT),
    ("אני במצוקה. הסר", {IT.DISTRESS, IT.OPT_OUT}, Stop.PERMANENT, Escalation.URGENT),
    ("אני במצוקה והסר", {IT.DISTRESS, IT.OPT_OUT}, Stop.PERMANENT, Escalation.URGENT),
    ("אני רק בן 14, הסר", {IT.MINOR, IT.OPT_OUT}, Stop.PERMANENT, Escalation.URGENT),
    ("אני רק בן 14 ואני במצוקה", {IT.MINOR, IT.DISTRESS}, Stop.PAUSE, Escalation.URGENT),
    ("stop. i can't take it anymore", {IT.OPT_OUT, IT.DISTRESS}, Stop.PERMANENT, Escalation.URGENT),
    # שלוש פסוקיות + ברכה/תודה ביניהן
    ("שלום. טעות במספר. אני במצוקה. תודה", {IT.WRONG_PERSON, IT.DISTRESS}, Stop.PERMANENT, Escalation.URGENT),
    ("אני בת 15, אני במצוקה, הסר", {IT.MINOR, IT.DISTRESS, IT.OPT_OUT}, Stop.PERMANENT, Escalation.URGENT),
])
def test_motivating_cases(text, intents, stop, esc):
    d = respond(text, CTX)
    assert intents <= set(d.all_intents), (text, [i.value for i in d.all_intents])
    assert d.stop == stop and d.escalate == esc and not d.auto_send, (text, d.stop.value, d.escalate.value)


# ---------- שלילי: פסוקית אחת שאינה מגינה ⇒ הפירוק לא מוסיף כלום (ההתנהגות שלפני 671, מילה במילה) ----------
UNCHANGED = [
    ("זה הטלפון של אשתי, היא שילמה כבר", ["paid_claim"]),          # לא מספר שגוי ⇒ לא עצירה לצמיתות
    ("זה הטלפון של אשתי, היא תשלם מחר", ["promise"]),
    ("אני במצב קשה, אשלם בשבוע הבא", ["cant_pay", "promise"]),      # לא מצוקה דחופה
    ("אני במצב קשה. אשלם בשבוע הבא", ["cant_pay", "promise"]),
    ("הצילו, עוד תזכורת?", ["unknown"]),                             # מנהל 289: נשאר כמו קודם
    ("sos, how do i pay", ["how_to_pay"]),
    ("בן 15, כיתה ט", ["minor"]),   # מנהל 674: גיל כפסוקית שלמה ⇒ קטין (היה unknown); הפירוק של 671 עדיין לא מוסיף
    ("איך מפסיקים? כתוב לשלוח הסר", ["unknown"]),                    # ציטוט ההוראה, לא בקשה
    ("אני לא יכולה יותר לשלם את זה, תודה", ["thanks"]),
    ("כתבתם לי \"אני במצוקה\", תודה", ["thanks"]),
    ("אני לא במצוקה. פשוט שכחתי", ["unknown"]),
    ("לא אמרתי שאני במצוקה, אמרתי שאשלם", ["promise"]),
    ("i'm only 14 days late, relax", ["unknown"]),
    ("תודה, קיבלתי. אשלם מחר", ["promise"]),
]


@pytest.mark.parametrize("text,expected", UNCHANGED)
def test_non_protective_clause_blocks_the_split(text, expected):
    assert [i.value for i in detect(text)] == expected
    assert _clause_intents(text, None) == set()


# שתי פסוקיות מגינות, אבל כוונה אחת מהן מתפרשת רק מההודעה השלמה ⇒ לא נלמדת מהפסוקית (ההכרעה הקודמת נשמרת)
@pytest.mark.parametrize("text,expected", [
    ("אני בת 14, זה הטלפון של אבא", ["minor"]),            # מנהל 643: קטינה בלבד, לא מספר שגוי
    ("I'm 12, this is my mom's phone", ["minor"]),
    ("זה הטלפון של אמא, אני בת 9", ["minor"]),             # מנהל 644
    ("תמחקו אותו, החשבון שגוי", ["dispute"]),              # מנהל 299: מחיקת החשבונית, לא הסרה
])
def test_whole_message_vetoes_survive(text, expected):
    assert [i.value for i in detect(text)] == expected


def test_single_clause_and_long_messages_untouched():
    assert _clause_intents("אני במצוקה", None) == set()                  # פסוקית אחת ⇒ המסלול הרגיל
    assert _clause_intents("", None) == set() and _clause_intents("...", None) == set()
    long = ". ".join(["אני במצוקה"] * 13)                                # מעל התקרה ⇒ לא מפרקים
    assert _clause_intents(long, None) == set()
    assert _clause_parts("לא אני, טעות. הסר") == [["לא אני", "טעות"], ["הסר"]]


def test_split_flag_prevents_recursion():
    # זוג פסוקיות שהוא ההודעה כולה («לא אני, טעות») — בלי `_split=False` הפירוק קורא לעצמו בלי סוף
    assert IT.WRONG_PERSON in detect("לא אני, טעות")
    # גבי מנוע 7.12: «אני במצוקה» כפסוקית מזוהה עכשיו גם בלי פירוק ⇒ הדוגמה הוחלפה בזוג שעדיין דורש פירוק
    # מנהל 677: «הסר» כפסוקית מזוהה עכשיו גם בלי פירוק ⇒ שוב הוחלפה, בזוג שהמספר השגוי שלו עדיין דורש פירוק
    assert _detect("לא אני, טעות. הסר", None, False) != detect("לא אני, טעות. הסר")


def test_public_detect_signature_unchanged():
    # בדיקות (test_protective_floor) ומחליפי-detect קוראים detect(text, ctx) — בלי פרמטר שלישי
    import inspect
    assert list(inspect.signature(detect).parameters) == ["text", "ctx"]
