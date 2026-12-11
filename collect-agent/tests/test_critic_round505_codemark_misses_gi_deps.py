"""מבקר 505 · JJJJJJJJJJ: טביעת הקוד של 761 לא מכסה את המודולים שהמיפוי של חשבונית ירוקה נשען עליהם.

`app/codemark.py` → `CONTRACT_CODE["gi"]` = greeninvoice.py + integrations/base.py + הסקריפט. אבל `app/greeninvoice.py`
ממפה כל מסמך דרך `security.clean_doc_number` (מספר המסמך), `contact.clean_email` (מייל הלקוח) ו-`jsonsafe.loads_obj`
(פענוח התשובה). שינוי באחד מהם אחרי ריצת דוח החוזה (למשל ניקוי מספר מסמך שמוחק אפסים מובילים — ראו YYYYYYYYY,
או פענוח JSON אחר) משנה את מה שנקלט מה-API — והטביעה לא זזה ⇒ `golive` מקבל את הדוח הישן כנקי. זה בדיוק החור
ש-761 בא לסגור («תיקן אחר כך את ה-client, והגיש לשער את הדוח הישן — עבר»). מצופה: הטביעה כוללת גם את מודולי
האפליקציה שהמיפוי מייבא (או נגזרת אוטומטית מה-imports של greeninvoice.py).
"""
from __future__ import annotations

import shutil

import pytest

from app import codemark

DEPS = ("app/security.py", "app/contact.py", "app/jsonsafe.py")   # מיובאים ב-app/greeninvoice.py למיפוי מסמך


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJ: שינוי במודול שהמיפוי של GI מייבא לא משנה את טביעת הקוד")
@pytest.mark.parametrize("dep", DEPS)
def test_gi_code_mark_changes_when_mapping_dependency_changes(tmp_path, dep):
    for rel in (*codemark.CONTRACT_CODE["gi"], *DEPS):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(codemark.ROOT / rel, dst)
    before = codemark.code_mark("gi", root=tmp_path)
    assert before

    with open(tmp_path / dep, "a", encoding="utf-8") as f:   # שינוי התנהגות במודול שהמיפוי נשען עליו
        f.write("\n_CRITIC_505_CHANGED = True\n")

    assert codemark.code_mark("gi", root=tmp_path) != before, \
        f"{dep} השתנה אחרי דוח החוזה — והטביעה זהה, השער יקבל את הדוח הישן"
