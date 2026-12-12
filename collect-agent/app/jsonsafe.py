"""מנהל 605: פענוח JSON עם תקרת-קינון אחידה בכל גרסאות פייתון.

עד 3.12, `json.loads` על JSON מקונן-עמוק (`[[[[…` ~5K) זרק RecursionError — וכל נתיבי ה-fail-safe (מנהל 598–604)
נשענו על כך. מ-3.13 המפענח עמיד לקינון ⇒ אותו קלט **מתפענח בהצלחה** והזבל זורם הלאה (webhook מקבל 200 במקום 400,
/api/pay מגיע ל-RecursionError במקום אחר ⇒ 500, עזרי JSON-שמור מחזירים רשימה מקוננת במקום None) ⇒ CI אדום ב-3.13 בלבד.
כאן: קינון מעל `MAX_DEPTH` ⇒ `DeepJSONError` (תת-מחלקה של ValueError) — לפני הפענוח, באותו אופן בכל גרסה.
קלט רגיל ⇒ ביט-זהה ל-`json.loads`."""
from __future__ import annotations

import json
import re

MAX_DEPTH = 256   # הודעות ספקים / payload-ים שמורים רדודים (<10); הרבה מתחת לתקרת הרקורסיה של 3.11/3.12

_STR_RE = re.compile(r'"(?:[^"\\]|\\.)*"', re.S)
_BR_RE = re.compile(r"[\[\]{}]")


class DeepJSONError(ValueError):
    """JSON מקונן מעבר לתקרה — נתפס בכל `except ValueError` הקיים."""


def depth_exceeds(s, limit: int = MAX_DEPTH) -> bool:
    """האם מבנה ה-JSON מקונן מעבר ל-`limit` (מחרוזות מדולגות). מחרוזת/בייטים בלבד; אחר ⇒ False."""
    if isinstance(s, (bytes, bytearray)):
        s = bytes(s).decode("utf-8", "replace")
    if not isinstance(s, str):
        return False
    if s.count("[") + s.count("{") <= limit:   # מסלול מהיר: אי אפשר לעבור את התקרה
        return False
    depth = 0
    for m in _BR_RE.finditer(_STR_RE.sub("", s)):
        if m.group() in "[{":
            depth += 1
            if depth > limit:
                return True
        else:
            depth -= 1
    return False


def loads(s, **kw):
    """`json.loads` עם תקרת-קינון. סוגים שאינם מחרוזת/בייטים ⇒ אותה TypeError של json.loads."""
    if depth_exceeds(s):
        raise DeepJSONError("JSON nested too deeply")
    return json.loads(s, **kw)


class NotObjectJSON(ValueError):
    """מנהל 607: JSON תקין שאינו אובייקט (רשימה/מחרוזת/מספר/null) במקום שבו מצפים ל-dict."""


# מנהל 740 (מבקר 486 VVVVVVVVV): escape של surrogate בודד («\\ud83d» — אימוג׳י שנחתך באמצע זוג UTF-16 במערכת
# חיצונית) הוא JSON חוקי, אבל המחרוזת שמתקבלת לא ניתנת לקידוד ב-UTF-8 ⇒ ה-INSERT ל-SQLite זרק UnicodeEncodeError
# ⇒ מסמך פגום אחד במקור הפיל את כל הסנכרון. בתשובות ספקים (`scrub=True`) כל surrogate בודד ⇒ U+FFFD — בדיוק מה
# שמפענח UTF-8 סלחני היה נותן. U+FFFD ולא מחיקה: מזהה «c\\ud83d» לא מתמזג עם הלקוח «c».
_SURR_RE = re.compile("[\ud800-\udfff]")
_SURR_ESC = re.compile(rb"\\u[dD][89a-fA-F]")
REPLACEMENT = "\ufffd"


def scrub_surrogates(v):
    """עותק של ערך JSON שבו כל surrogate בודד במחרוזת / במפתח ⇒ U+FFFD. ערך בלי surrogate חוזר כמות שהוא."""
    if isinstance(v, str):
        return _SURR_RE.sub(REPLACEMENT, v)
    if isinstance(v, list):
        return [scrub_surrogates(x) for x in v]
    if isinstance(v, dict):
        return {scrub_surrogates(k): scrub_surrogates(x) for k, x in v.items()}
    return v


def _may_have_surrogate(s) -> bool:
    """מסלול מהיר: surrogate יכול להיווצר רק מ-escape «\\uD8xx–\\uDFxx» (בייטים עוברים פענוח UTF-8 קפדני)."""
    if isinstance(s, str):
        return bool(_SURR_RE.search(s)) or bool(_SURR_ESC.search(s.encode("utf-8", "replace")))
    return bool(_SURR_ESC.search(bytes(s))) if isinstance(s, (bytes, bytearray)) else False


def loads_obj(s, *, scrub: bool = False, **kw) -> dict:
    """`loads` + חייב להיות אובייקט JSON. אחרת ⇒ `NotObjectJSON` (ValueError) — לא AttributeError על `.get`
    שבורח מכל `except ValueError`. לתשובות ספקים (SMS/מייל/הנה״ח) ולשורות יומן שמורות.
    `scrub=True` (תשובות ספקים): surrogate בודד ⇒ U+FFFD. קלט בלי surrogate ⇒ ביט-זהה."""
    v = loads(s, **kw)
    if scrub and _may_have_surrogate(s):
        v = scrub_surrogates(v)
    if not isinstance(v, dict):
        raise NotObjectJSON(f"expected JSON object, got {type(v).__name__}")
    return v
