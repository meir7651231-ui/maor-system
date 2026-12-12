"""גבי משפט · שומר לדף ההסרה הדו-לשוני (/u) מול team/legal-decision-en-templates-2026-12-12.md §4 (8 סעיפים).

נבדק 12.12 על המימוש והצילומים של design — team/legal-review-u-bilingual-2026-12-12.md. 7/8 ✓; פער אחד (G1):
שורת «הקישור אישי — אל תעבירו אותו» בעברית בלבד ⇒ xfail strict עד התיקון.
"""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN

HTML = {"accept": "text/html"}
EN = re.compile(r'<section class="en" lang="en" dir="ltr">(.*?)</section>', re.S)


def _page(svc):
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    svc.sync()
    tok = svc.new_unsub_token(1)
    return pub, tok, pub.get(f"/u/{tok}").text


def test_s4_points_1_to_5_and_8(svc):
    pub, tok, page = _page(svc)
    [en] = EN.findall(page)
    assert "<bdi>" in en and "— Stop reminders" in en                                     # 1: שם העסק ראשון, מבודד
    assert "open invoice in your name" in en and "not an advertisement" in en             # 2: למה קיבלתם
    assert "all channels (SMS and email)" in en and "not deleted" in en and "personally" in en   # 3
    form = page.split("<form", 1)[1].split("</form>")[0]
    assert page.count("<form") == 1 and 'method="post"' in page.split("<form", 1)[1][:30]  # 4: כפתור יחיד, POST
    assert form.count("<button") == 1 and "Yes, unsubscribe me" in form and "כן, הסירו אותי" in form
    assert not re.search(r"(?i)are you sure|keep me|stay subscribed|you may miss|reason", page)   # 4: בלי לחץ/תנאי
    assert "<input" not in form                                                            # 4: בלי סימון מראש/סיבה
    assert page.index("הפסקת תזכורות") < page.index('lang="en"') < page.index("<form")    # 8: שתיהן גלויות
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    [done] = EN.findall(pub.get(f"/u/{tok}/done").text)                                  # 5
    assert "You've been unsubscribed" in done and "no longer receive automatic reminders" in done
    assert "<bdi>" in done                                                                 # 7: שם עברי בשורה אנגלית


def test_s4_point6_privacy_link_targets_privacy_section(svc):
    _, _, page = _page(svc)
    assert '<a href="#privacy">Privacy notice (Hebrew)</a>' in page and 'id="privacy"' in page



@pytest.mark.xfail(strict=True, reason="G1: «הקישור אישי — אל תעבירו אותו» בעברית בלבד (app/main.py:1820-1821)")
def test_s4_point6_personal_link_warning_also_in_english(svc):
    _, _, page = _page(svc)
    assert re.search(r"(?i)personal.{0,40}(?:do not|don't) forward", page)
