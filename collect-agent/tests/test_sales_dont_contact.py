"""חומרי המכירה והבטא מול פסיקת legal 15.12 («אל תפנו אליי») ושורות ההבטחה הנעולות של השיווק (8cee1621).

פסיקה (team/legal-rulings-2026-12-15.md): בקשת «לא לפנות», בכל דרך, עוצרת את כל התזכורות האוטומטיות בכל
הערוצים. רק בעל העסק מחדש, ורק בבקשה מפורשת של הלקוח. אין «אישור» ב-SMS/מייל כשהבקשה הגיעה בערוץ אחר.
החוב לא נמחק. מוכר שאומר «זו תזכורת חוב, אז מותר להמשיך» או «העובד יכול לחדש» מבטיח דבר שהמוצר אוסר.

נועל: (1) כל קובץ מכירות נקי מהניסוחים האסורים (מחוץ לרשימות «אסור לומר»). (2) התסריט, דף מאיר והחבילה
עונים על «אל תפנו אליי», והחבילה מצביעה על שתי בדיקות ה-legal. (3) כל שורה בחומרי המכירה שמכילה ניסוח
הבטחה נעול של השיווק רצה מול אותה פונקציית בדיקה בקוד (CLAIMS ב-test_promise_lists).
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SALES = ROOT / "sales"
FILES = sorted([*SALES.glob("*.md"), *SALES.glob("print/*.html")])

FORBIDDEN = (
    "זו תזכורת חוב, אז מותר",
    "ההשהיה מסתיימת לבד",
    "ההשהיה נגמרת לבד",
    "עובד יכול לחדש",
    "העובד יכול לחדש",
    "ההסרה מוחקת את החוב",
    "נשלח לו אישור הסרה",
    "'הסר' עוצר מיד",
)


def _without_forbidden_sections(text: str) -> str:
    """רשימות «אסור לומר» מצטטות את הניסוחים האסורים כדי לאסור אותם — לא סופרים אותן."""
    text = re.sub(r"### מה \*\*אסור\*\* לטעון.*?(?=\n## )", "", text, flags=re.S)
    text = re.sub(r"## 6\. ❌ אסור לומר.*?(?=\n## )", "", text, flags=re.S)
    text = re.sub(r"^\*\*לא לומר:\*\*.*$", "", text, flags=re.M)
    return re.sub(r"^- לא «משפרים».*$", "", text, flags=re.M)


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_no_wording_against_the_dont_contact_ruling(path):
    text = _without_forbidden_sections(path.read_text(encoding="utf-8"))
    for bad in FORBIDDEN:
        assert bad not in text, f"{path.name}: «{bad}» סותר את פסיקת 15.12"


def test_forbidden_sections_still_name_the_bad_wording():
    """בקרה: הסינון של «אסור לומר» לא מוחק את כל הקובץ, והאיסורים עצמם כתובים."""
    pkg = (SALES / "PACKAGE.md").read_text(encoding="utf-8")
    assert "ההסרה מוחקת את החוב" in pkg and "## 4." in _without_forbidden_sections(pkg)
    assert "ההסרה מוחקת את החוב" not in _without_forbidden_sections(pkg)


def test_script_brief_and_package_answer_dont_contact():
    script = (SALES / "call-script.md").read_text(encoding="utf-8")
    row = next(ln for ln in script.splitlines() if ln.startswith("| \"ומה אם לקוח אומר 'אל תפנו אליי'?\""))
    for must in ("כל התזכורות", "ב-SMS ובמייל", "לא שולח לו אפילו הודעת אישור", "רק אתה יכול לחדש",
                 "רק אם הוא ביקש", "החוב עצמו נשאר", "אישית"):
        assert must in row, must
    brief = (SALES / "MEIR-5MIN.md").read_text(encoding="utf-8")
    assert "«ומה אם לקוח אומר 'אל תפנו אליי'?»" in brief and "רק אתה מחדש" in brief
    pkg = (SALES / "PACKAGE.md").read_text(encoding="utf-8")
    assert "`tests/test_legal_dont_contact_ticket.py::test_owner_ticket_opt_out_full_stop_and_silent`" in pkg
    assert "`tests/test_legal_soft_no_contact_resume.py::test_staff_cannot_resume_soft_no_contact`" in pkg
    assert "team/legal-rulings-2026-12-15.md" in pkg
    beta = (SALES / "beta-success.md").read_text(encoding="utf-8")
    assert "נשאר מוסר" in beta and "בקשה מפורשת" in beta


def _promise_mod():
    spec = importlib.util.spec_from_file_location("test_promise_lists", ROOT / "tests/test_promise_lists.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _promise_claims():
    return _promise_mod().CLAIMS


@pytest.mark.parametrize("path", [*FILES, ROOT / "team/beta-kit.md"], ids=lambda p: p.name)
def test_marketing_forbidden_promises_absent_from_sales_too(path):
    """אותם ביטויים שהשיווק אוסר (חידוש אוטומטי אחרי הסרה, הסרה בערוץ אחד, טיפול אוטומטי בתשלום-יתר)."""
    t = _without_forbidden_sections(path.read_text(encoding="utf-8"))
    rules = dict(_promise_mod().FORBIDDEN)
    if path.name == "partner-terms-draft.md":   # «מקזז» שם = קיזוז עמלת הרו״ח (2.4), לא תשלום-יתר של לקוח
        rules.pop("טיפול אוטומטי בתשלום-יתר")
    bad = [f"{k}: «{m.group(0)}»" for k, rx in rules.items() for m in re.finditer(rx, t)]
    assert not bad, f"{path.name}: {bad}"


def test_beta_kit_states_the_dont_contact_rule():
    kit = (ROOT / "team/beta-kit.md").read_text(encoding="utf-8")
    for must in ("«אל תפנו אליי» (פסיקת legal 15.12)", "בכל דרך", "לא שולחים לו «אישור»",
                 "בפעולה של בעל העסק, לא של עובד", "ההסרה לא מוחקת את החוב"):
        assert must in kit, must


def _sales_lines():
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".html":
            text = re.sub(r"<[^>]+>", " ", re.sub(r"<!--.*?-->", "", text, flags=re.S))
        for ln in text.splitlines():
            yield path.name, ln


def test_sales_lines_with_a_locked_promise_run_against_code():
    claims = _promise_claims()
    hits = [(f, k) for f, ln in _sales_lines() for k in claims if k in ln]
    keys = {k for _, k in hits}
    # הניסוחים שהמכירות מאמצות במכוון מרשימות ההבטחה של השיווק
    assert {"אפשרות הסרה, והיא נכבדת מיד, ב-SMS ובמייל", "רק ללקוחות קיימים", "כולל מע״מ ככל שחל"} <= keys, keys
    for k in sorted(keys):
        assert claims[k](), f"«{k}» כתוב בחומרי המכירה אבל כבר לא נכון בקוד"
