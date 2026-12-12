"""גבי עיצוב 9.12: עמוד ההסרה `/u/` דו-לשוני.

לפני: לקוח שכתב באנגלית מקבל תשובה עם «To opt out: <קישור>» (מנהל 698) — ונוחת על עמוד בעברית בלבד: לא מבין
מה הכפתור עושה, ועלול לא להסיר (או להסיר בלי להבין). אחרי: אחרי העברית קטע אנגלי (lang="en" dir="ltr") בכל
שלושת העמודים — הסרה, «הוסרתם», קישור לא תקף — והכפתור נושא גם «Yes, unsubscribe me». העברית לא השתנתה."""
from __future__ import annotations

import dataclasses
import re

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN

HTML = {"accept": "text/html"}
EN = re.compile(r'<section class="en" lang="en" dir="ltr"><h2>(.*?)</h2>(.*?)</section>', re.S)


def _setup(svc):
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    svc.sync()
    return pub, svc.new_unsub_token(1)


def test_unsubscribe_page_hebrew_then_english_one_form(svc):
    pub, tok = _setup(svc)
    page = pub.get(f"/u/{tok}").text
    assert "כן, הסירו אותי" in page and "הפסקת תזכורות" in page                    # העברית במקומה
    [(title, text)] = EN.findall(page)
    assert title == "<bdi>סטודיו מאיר</bdi> — Stop reminders"   # <bdi>: שם עברי בתוך שורה אנגלית (משפט §4.1)
    assert "SMS and email" in text and "not deleted" in text
    assert page.index("הפסקת תזכורות") < page.index('lang="en"') < page.index("<form")  # עברית ⇒ אנגלית ⇒ כפתור
    assert page.count("<form") == 1 and 'lang="en" dir="ltr"' in page.split("<form", 1)[1].split("</form>")[0]
    assert "Yes, unsubscribe me" in page
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=1")["opted_out"] == 0   # GET לא מסיר


def test_done_and_invalid_pages_have_english(svc):
    pub, tok = _setup(svc)
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    done = pub.get(f"/u/{tok}/done").text
    assert "הוסרתם" in done
    [(title, text)] = EN.findall(done)
    assert title == "You've been unsubscribed"
    assert text == ("<p>You will no longer receive automatic reminders from <bdi>סטודיו מאיר</bdi>. "
                    "The business owner may contact you if needed.</p>")
    assert "Yes, unsubscribe me" not in done and "כן, הסירו אותי" not in done
    bad = pub.get("/u/" + "x" * 24)
    assert bad.status_code == 404 and "<h1>הקישור אינו תקף</h1>" in bad.text
    [(title, text)] = EN.findall(bad.text)
    assert title == "This link is not valid" and "reply STOP" in text


def test_business_name_escaped_in_english(svc):
    svc.s = dataclasses.replace(svc.s, business_name='<script>alert(1)</script> & Co')
    pub, tok = _setup(svc)
    page = pub.get(f"/u/{tok}").text
    assert "<script>alert(1)" not in page
    assert "<bdi>&lt;script&gt;alert(1)&lt;/script&gt; &amp; Co</bdi> — Stop reminders" in page
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    assert "<script>alert(1)" not in pub.get(f"/u/{tok}/done").text
