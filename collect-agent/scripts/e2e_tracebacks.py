"""חילוץ שגיאות-שרת מלוגי ה-e2e ב-CI (גבי בדיקות, 8.12 · מנהל 363).

רקע: 500 נדיר ב-`GET /dashboard` (e2e/app-plan-offer-accept.mjs, 2 מ-~130) נשאר בלי traceback. ב-CI הלוג נשמר
(E2E_LOG_DIR ⇒ artifact web-e2e-shots), אבל צעד ההדפסה בכישלון מציג רק 200 שורות אחרונות לכל קובץ — ו-traceback
אחד של /dashboard הוא ~230 שורות. 500 באמצע הריצה ⇒ נחתך מפלט ה-CI, וצריך להוריד את ה-artifact כדי לראות אותו.

כאן: לכל *.log בתיקייה — כל שורת בקשה עם 5xx, וכל בלוק Traceback במלואו (עד השורה הראשונה שלא שייכת אליו),
עם שם הקובץ ומספר השורה. יוצא 0 תמיד (כלי אבחון; הכישלון כבר נרשם בצעד שנכשל).

    python3 -I scripts/e2e_tracebacks.py "$E2E_LOG_DIR"
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REQ_5XX = re.compile(r'"[A-Z]+ [^"]*HTTP/[\d.]+" 5\d\d')
TB_START = re.compile(r"^\s*(\+\s*)?(Exception Group )?Traceback \(most recent call last\):")
# שורות שעדיין שייכות ל-traceback: הזחה, מסגרות «|» של ExceptionGroup, «+-+-» ו«The above exception…»
TB_CONT = re.compile(r"^(\s|\||\+|During handling|The above exception)|^[A-Za-z_][\w.]*(Error|Exception|Group)\b")


def extract(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, list[str]]]]:
    lines = text.splitlines()
    reqs = [(i + 1, ln) for i, ln in enumerate(lines) if REQ_5XX.search(ln)]
    blocks: list[tuple[int, list[str]]] = []
    i = 0
    while i < len(lines):
        if TB_START.match(lines[i]):
            start, block = i, [lines[i]]
            i += 1
            while i < len(lines) and lines[i].strip() and TB_CONT.match(lines[i]) and not TB_START.match(lines[i]) \
                    and not REQ_5XX.search(lines[i]):
                block.append(lines[i])
                i += 1
            blocks.append((start + 1, block))
            continue
        i += 1
    return reqs, blocks


def main(argv: list[str]) -> int:
    d = Path(argv[1]) if len(argv) > 1 else Path(".")
    logs = sorted(d.glob("*.log"))
    if not logs:
        print(f"אין קובצי לוג ב-{d} (E2E_LOG_DIR לא הוגדר / אף שרת לא עלה)")
        return 0
    total = 0
    for f in logs:
        reqs, blocks = extract(f.read_text(encoding="utf-8", errors="replace"))
        if not reqs and not blocks:
            continue
        total += len(reqs) + len(blocks)
        print(f"=== {f.name}: {len(reqs)} תשובות 5xx · {len(blocks)} tracebacks")
        for n, ln in reqs:
            print(f"  {f.name}:{n}: {ln.strip()}")
        for n, block in blocks:
            print(f"--- traceback {f.name}:{n} ({len(block)} שורות)")
            print("\n".join(block))
    if not total:
        print(f"אין 5xx ואין traceback ב-{len(logs)} לוגים")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
