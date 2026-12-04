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


def loads_obj(s, **kw) -> dict:
    """`loads` + חייב להיות אובייקט JSON. אחרת ⇒ `NotObjectJSON` (ValueError) — לא AttributeError על `.get`
    שבורח מכל `except ValueError`. לתשובות ספקים (SMS/מייל/הנה״ח) ולשורות יומן שמורות."""
    v = loads(s, **kw)
    if not isinstance(v, dict):
        raise NotObjectJSON(f"expected JSON object, got {type(v).__name__}")
    return v
