"""כל «הוכחה» במסמכי השיווק מצביעה על בדיקה או קובץ שקיימים.

הבאג (8.12): `team/marketing.md` §10 תיאר את `app/landing.html` (לוגו טורקיז) והוכיח אותו ב-
`test_landing_draft_price_demo_link_and_no_whatsapp` — שניהם הוסרו ב-b4b48323 (6.11), והמסמך המשיך «להוכיח» בהם
חודש. גם SIGN-OFF הפנה ל-`tests/lib.check.ts` (הקובץ ב-`web/tests/`). טענה שהוכחתה לא קיימת = טענה לא מוכחת.
נועל: כל `test_…` וכל נתיב בגרש-הפוך במסמכי השיווק והמכירות קיים. שורה שאומרת במפורש «הוסר» = היסטוריה, פטורה.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["team/messaging.md", "team/beta-kit.md", "team/marketing.md", "marketing/SIGN-OFF.md",
        "marketing/emails-trial.md", "marketing/posts.md", "sales/call-script.md", "sales/PACKAGE.md",
        "sales/README.md"]
TEST_NAME = re.compile(r"`(test_[a-z0-9_]+)`")
PATH = re.compile(r"`((?:tests|web/e2e|web/tests|web/src|app|marketing|scripts|docs|legal)/"
                  r"[\w./-]+\.(?:py|mjs|ts|tsx|md|html|json))`")
_TESTS = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "tests").glob("*.py"))
_WEB = "\n".join(p.read_text(encoding="utf-8") for d in ("web/tests", "web/e2e") for p in (ROOT / d).glob("*.*"))


def _test_exists(name: str) -> bool:
    return f"def {name}(" in _TESTS or (ROOT / f"tests/{name}.py").is_file() or name in _WEB


@pytest.mark.parametrize("rel", DOCS)
def test_every_cited_test_and_file_exists(rel):
    missing = []
    for n, line in enumerate((ROOT / rel).read_text(encoding="utf-8").splitlines(), 1):
        if "הוסר" in line:
            continue
        missing += [f"{n}: {t}" for t in TEST_NAME.findall(line) if not _test_exists(t)]
        missing += [f"{n}: {p}" for p in PATH.findall(line) if not (ROOT / p).exists()]
    assert not missing, f"{rel} מצטט הוכחה שלא קיימת: {missing}"


def test_marketing_md_landing_section_is_current():
    t = (ROOT / "team/marketing.md").read_text(encoding="utf-8")
    sec = t[t.index("## 10. "):t.index("## 9. ")]
    assert "web/src/pages/Landing.tsx" in sec and "הפניה 307" in sec and "#10B981" in sec
    assert "--brand:#0f766e" not in sec
