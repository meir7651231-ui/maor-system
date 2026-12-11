"""מנהל 767 · מבקר 508 MMMMMMMMMM: ltd/inc/llc מזהים ארגון רק כמילה עצמאית.

לפני: `_ORG` חיפש תת-מחרוזת ⇒ «Vincent Cohen» / «Prince» / «Lincoln» זוהו כארגון ⇒ «שלום Vincent Cohen,»
ובלי חיתוך FIRST_MAX. עכשיו: האות שלפני/אחרי אינה אות ⇒ «Acme Ltd.», «ACME,INC», «Foo-LLC», «Inc. Acme» נשארים ארגון.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app import templates

ROOT = Path(__file__).resolve().parents[1]

PERSONS = [("Vincent Cohen", "Vincent"), ("Prince Adebayo", "Prince"), ("Lincoln Shapiro", "Lincoln"),
           ("Quincy Levi", "Quincy"), ("Francine Mizrahi", "Francine"), ("Mr Vincent Cohen", "Vincent"),
           ("Dr. Lincoln", "Dr. Lincoln"), ("vincent", "vincent"), ("PRINCETON GOLD", "PRINCETON"),
           ("Zinc Supplies", "Zinc"), ("Altdorf Meir", "Altdorf"), ("Inca Garcia", "Inca"), ("Incze Peter", "Incze"),
           ("Llcoolj Smith", "Llcoolj")]
ORGS = ["IKEA Inc", "Acme Ltd.", "Foo LLC", "ACME,INC", "Foo-LLC", "Inc. Acme", "acme ltd", "Acme Ltd, Tel Aviv",
        "Bar (LTD)", "אקמה LTD", "Acme Inc.", 'כהן ושות׳ בע"מ', "חברת החשמל", "סטודיו נועה", "Vincent Cohen Ltd",
        "Acme_Inc", "Acme2 LLC", "אקמהinc"]


@pytest.mark.parametrize("name,first", PERSONS)
def test_person_with_org_substring_gets_first_name(name, first):
    assert templates.first_name(name) == first


@pytest.mark.parametrize("name", ORGS)
def test_org_keeps_full_name(name):
    assert templates.first_name(name) == name


def test_long_person_name_with_substring_is_cut_by_first_max():
    """העקיפה של FIRST_MAX: שם פרטי ארוך שמכיל «inc» חוזר ל-«שלום,» ולא לשם המלא."""
    long = "Vincent" + "x" * templates.FIRST_MAX
    assert templates.first_name(f"{long} Cohen") == ""


def test_sms_greets_by_first_name_only():
    f = templates.fields(biz="נועה עיצוב", name="Vincent Cohen", num="1001", amount_agorot=12000, currency="ILS",
                         link="https://x.example/p/abc1234", unsub="https://x.example/u/t")
    assert f["first"] == "Vincent"
    assert f["name"] == "Vincent Cohen"


def test_web_mirror_same_pattern_source_guard():
    """התצוגה המקדימה = מה שיישלח: גם ב-message.ts ltd/inc/llc מוקפים בבדיקת «לא אות»."""
    ts = (ROOT / "web/src/lib/message.ts").read_text(encoding="utf-8")
    line = re.search(r"^const ORG = (.*)$", ts, re.M).group(1)
    assert r"(?<!\p{L})(?:ltd|inc|llc)(?!\p{L})" in line and line.rstrip().endswith("/iu;")
    for word in re.findall(r"[א-ת]{3,}", templates._ORG.pattern):
        assert word in line


@pytest.mark.skipif(shutil.which("node") is None, reason="node לא מותקן")
def test_web_mirror_behaves_like_python():
    names = [n for n, _ in PERSONS] + ORGS
    code = ("import {firstName} from './web/src/lib/message.ts';"
            f"console.log(JSON.stringify({json.dumps(names, ensure_ascii=False)}.map(firstName)))")
    r = subprocess.run(["node", "--experimental-strip-types", "--input-type=module", "-e", code],  # noqa: S603, S607
                       cwd=ROOT, capture_output=True, text=True, timeout=60, check=False)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node ישן מדי ל-strip-types")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [templates.first_name(n) for n in names]
