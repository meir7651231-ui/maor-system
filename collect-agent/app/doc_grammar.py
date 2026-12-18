"""דקדוק אחד ל«מסמך אחרי תשלום» — מנהל 896 (שארית 895 ד).

הלקוח כותב ששילם, ובאותה הודעה מתייחס למסמך: קבלה / חשבונית / אישור תשלום. שלושה יחסים אפשריים:

* REQUEST — מבקש את המסמך («תשלחו קבלה», «אשמח לחשבונית», «where is my receipt?»).
* ABSENT  — המסמך לא אצלו («הקבלה לא הגיעה», «עדיין אין חשבונית», «the receipt never arrived»).
* WRONG   — המסמך שקיבל שגוי («הקבלה שגויה»).

עד 895 אלה היו ארבעה מנגנונים (892 קבלה · 893 חשבונית / אישור · 894 סדר מילים · 895 «לא אצלי»), כל אחד רשימת
ניסוחים לסוג מסמך אחד — וכל סבב מבקר מצא את הצירוף (מסמך × ניסוח) שחסר ברשימה. כאן: כל תבנית נכתבת פעם אחת,
ומורכבת עם כל סוג מסמך. ההבדלים בין המסמכים הם נתונים מפורשים (`Doc`), לא רשימות נפרדות:

* `debt_doc` — «חשבונית» היא גם שם החוב עצמו («שילמתי את החשבונית», «שלחו לי חשבונית ושילמתי»), ולכן ציווי
  בצורת עבר («שלחו») ו«invoice, please» אינם בקשה.
* `proof` — קבלה ואישור תשלום הם גם אסמכתא שהלקוח עצמו מחזיק («I'll send the receipt»), ולכן באנגלית send בלי
  me / us אינו בקשה.
* `bare_absence` — «אין לי קבלה» בלי סמן המתנה נקרא כהעדר (הכרעת 894); «אין לי אישור תשלום» — לא (אין אסמכתא).

התבניות כתובות באותיות לא-סופיות; `classify` מנרמל את הקלט בעצמו (ך→כ וכו'), כך שטקסט גולמי לא נופל בשקט.
מודול טהור: בלי מצב, בלי תלות בשאר האפליקציה.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

REQUEST, ABSENT, WRONG = "request", "absent", "wrong"
_FINALS = str.maketrans("ךםןףץ", "כמנפצ")


@dataclass(frozen=True)
class Doc:
    label: str          # השם שמוצג לבעל העסק
    he: str             # שם העצם העירום (regex, אחרי נרמול סופיות)
    he_def: str         # הצורה המיודעת
    en: str
    debt_doc: bool = False
    proof: bool = False
    bare_absence: bool = True
    past_imperative: bool = False   # «שלחו / שלחי» נקרא כציווי (892, נעול בבדיקות) — רק לקבלה


_KBL = r"(?<!מס\s)קבלה"          # «חשבונית מס קבלה» היא חשבונית, לא קבלה
_HSB = r"חשבונית(?:\s+מס(?:\s+קבלה)?)?"
_ISR = r"אישור\s+(?:על\s+)?ה?תשלומ"

DOCS: tuple[Doc, ...] = (
    Doc("קבלה", _KBL, "ה" + _KBL, r"receipt", proof=True, past_imperative=True),
    Doc("חשבונית", _HSB, "ה" + _HSB, r"(?:tax\s+)?invoice", debt_doc=True),
    Doc("אישור תשלום", _ISR, "ה?" + _ISR,
        r"(?:payment\s+confirmation|confirmation\s+of\s+payment|proof\s+of\s+payment)",
        proof=True, bare_absence=False),
)

_W = r"(?<![\w])ו?"              # תחילת מילה, עם ו' החיבור
_E = r"(?![\w])"                 # סוף מילה
_ME = r"(?:לי\s+|לנו\s+|אליי\s+|אלינו\s+)?"
_DET = r"(?:an?|the|my|our)"
_Q = r"['’]"
_NOT_PROOF = r"(?!\s+(?:להראות|להציג|לשלוח|לצרפ|להביא|להעביר))"     # «אין לי קבלה להראות» = אין אסמכתא
_NOT_OTHERS_HE = r"(?!\s+(?:אליכמ|לכמ|אצלכמ|לבנק|מהבנק|בבנק))"       # נמען שאינו הלקוח
_NOT_OTHERS_EN = r"(?!\s+(?:by\b|(?:to|from|at)\s+(?:you|your|the\s+bank)\b))"
_NOT_FIELD_EN = r"(?!\s+(?:number|no\b|#|link|amount|total|date))"   # «where is the invoice number?»
_CHANNEL = r"(?:\s+[לב](?:מייל|אימייל|מיל|וואטסאפ|ווטסאפ)(?:\s+שלי)?)?"


def _request(d: Doc) -> re.Pattern[str]:
    obj = r"(?:את\s+)?ה?" + d.he + _E
    imperative = r"תשלחו|תשלח|תשלחי|תוציאו|תוציא|תנפיקו|תעבירו" + (r"|שלחו|שלחי" if d.past_imperative else "")
    en_me = r"(?:me|us)\s+" if d.proof else r"(?:me\s+|us\s+)?"
    en = d.en
    enb = en + r"\b" + _NOT_FIELD_EN      # «need the invoice number» — לא בקשה למסמך
    parts = [
        # --- עברית ---
        _W + r"(?:איפה|היכנ)\s+" + d.he_def + _E,
        _W + r"מתי\s+(?:אני\s+|אנחנו\s+)?(?:אקבל|נקבל|מקבל|מקבלת|מקבלימ|תגיע|יגיע|תישלח|יישלח|תשלחו|תשלח|תוציאו"
             r"|תנפיקו)\s+(?:לי\s+|לנו\s+)?" + obj,
        _W + r"אפשר\s+(?:בבקשה\s+)?(?:לקבל\s+(?:בבקשה\s+)?|לשלוח\s+(?:לי|לנו)\s+(?:בבקשה\s+)?)?" + obj,
        _W + r"(?:(?:עדיינ|עוד)\s+)?לא\s+(?:הגיעה|הגיע|קיבלתי|קבלתי|קיבלנו|נשלחה|נשלח|שלחת|שלחתמ|ראיתי)\s+"
           + _ME + r"(?:שומ\s+)?" + obj,
        r"(?<!אל\s)(?<!לא\s)(?<![\w])(?:" + imperative + r")\s+(?:לי\s+|לנו\s+)?(?:בבקשה\s+)?(?:לי\s+|לנו\s+)?" + obj,
        _W + r"(?:אשמח|נשמח)\s+(?:לקבל\s+(?:את\s+)?ה?|ל)" + d.he + _E,
        r"(?<!לא\s)" + _W + r"(?:מבקש|מבקשת|מבקשימ|צריכ|צריכה|צריכימ|רוצה|רוצימ)\s+(?:לקבל\s+)?" + obj,
        _W + r"(?:מחכה|מחכימ|מחכות|ממתינ|ממתינה|ממתינימ|ממתינות)\s+(?:עדיינ\s+)?ל" + d.he + _E,
        r"(?<![\w])ה?" + d.he + _CHANNEL + r"\s+בבקשה" + _E,
        r"(?<![\w])יש\s+לכמ\s+" + d.he + r"(?:\s+(?:בשבילי|עבורי|בשבילנו|עבורנו))?\s*\?",
        # --- אנגלית ---
        r"\bwhere(?:" + _Q + r"s|\s+is)\s+(?:my|the|our)\s+" + enb,
        r"(?<!n't\s)(?<!n’t\s)(?<!not\s)\b(?:send|email|e-mail|mail|text|give|issue)\s+" + en_me + _DET + r"\s+" + enb,
        r"\b(?:can|could|may)\s+(?:i|we|you)\s+(?:please\s+)?(?:get|have|send\s+(?:me|us))\s+" + _DET + r"\s+" + enb,
        r"(?<!n't\s)(?<!n’t\s)(?<!not\s)\b(?:need|want|would\s+like|" + _Q + r"d\s+like)\s+" + _DET + r"\s+" + enb,
        r"\b(?:haven" + _Q + r"?t|didn" + _Q + r"?t|have\s+not|did\s+not|never)\s+"
        r"(?:got|gotten|get|received|receive)\s+(?:an?|the|my|our|any)\s+" + enb,
        r"\bwaiting\s+(?:for|on)\s+" + _DET + r"\s+" + enb,
        r"\bwhen\s+(?:will|do|can)\s+(?:i|we)\s+(?:get|receive|have)\s+" + _DET + r"\s+" + enb,
        r"\bno\s+" + en + r"\s+yet\b",
    ]
    if not d.debt_doc:   # «I paid the invoice, please confirm» — לא בקשה
        parts.append(r"\b" + en + r",?\s+please\b(?!,?\s+\w)")
    return re.compile("|".join(parts), re.I)


def _absent(d: Doc) -> re.Pattern[str]:
    en = d.en
    waiting = r"(?:עדיינ|עוד)\s+אינ\s+(?:לי\s+|לנו\s+)?"
    if d.bare_absence:
        waiting += r"|אינ\s+(?:לי|לנו)\s+(?:עדיינ\s+)?"
    have_not = (r"(?:do\s+not|don" + _Q + r"?t|have\s+not|haven" + _Q + r"?t)\s+(?:have|got)\s+"
                r"(?:the|a|an|my|our|any)\s+")
    parts = [
        # שם המסמך + שלילה + פועל הגעה
        _W + r"ה?" + d.he + r"(?:\s+שלי|\s+שלנו)?\s+(?:(?:עדיינ|עוד|בכלל)\s+)?לא\s+"
           r"(?:הגיעה|הגיע|התקבלה|התקבל|נשלחה|נשלח|אצלי|אצלנו)" + _E + _NOT_OTHERS_HE,
        # העדר («עדיין אין קבלה» / «אין לי קבלה»)
        _W + r"(?:" + waiting + r")(?:שומ\s+)?" + d.he + _E + _NOT_PROOF,
        r"\b" + en + r"(?:,\s+it)?\s+(?:still\s+)?(?:(?:has|have|did|was|is)(?:n" + _Q + r"?t|\s+not)|never|not)\s+"
        r"(?:yet\s+)?(?:been\s+)?(?:arrived?|came|come|show(?:n|ed)?\s+up|turned\s+up|received|sent|issued|"
        r"reached\s+(?:me|us)|here)\b" + _NOT_OTHERS_EN,
        r"\b(?:i|we)\s+still\s+" + have_not + en + r"\b(?!\s+(?:to\s|number|no\b|#))",
        r"\b" + have_not + en + r"\s+yet\b",
    ]
    return re.compile("|".join(parts), re.I)


# «הקבלה שגויה» — תלונה על מסמך שכבר נשלח. רק לקבלה: «החשבונית שגויה» היא מחלוקת על החוב עצמו.
_WRONG_RX = re.compile(
    r"(?<![\w])ה" + _KBL + r"(?:\s+שלי|\s+ש(?:קיבלתי|קיבלנו|שלחתמ|הגיעה))?\s+"
    r"(?:לא\s+(?:נכונה|תקינה|מדויקת)|שגויה|עמ\s+טעות)" + _E)

_RULES: tuple[tuple[Doc, re.Pattern[str], re.Pattern[str]], ...] = tuple((d, _request(d), _absent(d)) for d in DOCS)


def classify(t: str) -> tuple[str, str]:
    """(שם המסמך, היחס) להודעה `t` (גולמית או מנורמלת); ("", "") כשאין התייחסות למסמך.

    סדר: מסמך שגוי ⇒ ואז לפי סדר `DOCS` (קבלה, חשבונית, אישור תשלום), בקשה לפני העדר.
    """
    n = t.translate(_FINALS)
    if _WRONG_RX.search(n):
        return DOCS[0].label, WRONG
    for d, req, absent in _RULES:
        if req.search(n):
            return d.label, REQUEST
        if absent.search(n):
            return d.label, ABSENT
    return "", ""
