"""גבי עיצוב 12.12: דף ההסרה `/u/` מול הנוסח האנגלי המחייב של משפט
(`team/legal-decision-en-templates-2026-12-12.md` §4).

לפני: הקטע האנגלי נכתב בעיצוב (9.12) לפני שמשפט קבע נוסח — כותרת «Stop payment reminders from …», בלי «למה קיבלתם»
באנגלית, בלי הפניה לפרטיות, ו«You have been unsubscribed» בנוסח אחר. אחרי: כל סעיף בודק את הנוסח המחייב מילה במילה."""
from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app import legal
from app.main import create_app
from tests.conftest import OWNER_TOKEN

HTML = {"accept": "text/html"}
BIZ = "<bdi>סטודיו מאיר</bdi>"


def _page(svc):
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN))
    svc.sync()
    tok = svc.new_unsub_token(1)
    return pub, tok, pub.get(f"/u/{tok}").text


def _en(page: str) -> str:
    [sec] = re.findall(r'<section class="en" lang="en" dir="ltr">(.*?)</section>', page, re.S)
    return sec


def test_s1_title_business_first(svc):
    _, _, page = _page(svc)
    assert f"<h2>{BIZ} — Stop reminders</h2>" in _en(page)


def test_s2_why_you_got_this_translated_same_content(svc):
    _, _, page = _page(svc)
    en = _en(page)
    assert legal.why_you_got_this_en("סטודיו מאיר") in en
    assert "open invoice in your name" in en and "after the business owner approved it" in en
    assert "It is not an advertisement." in en
    assert legal.why_you_got_this("סטודיו מאיר") in page          # העברית במקומה, לא הוחלפה


def test_s3_body_exact(svc):
    _, _, page = _page(svc)
    assert ("<p>Stop receiving automatic reminders about invoices? This applies to all channels (SMS and email). "
            "The invoice itself is not deleted, and the business owner may contact you personally.</p>") in _en(page)


def test_s4_single_button_no_dark_patterns(svc):
    _, _, page = _page(svc)
    assert page.count("<form") == 1 and page.count("<button") == 1
    form = page.split("<form", 1)[1].split("</form>")[0]
    assert 'method="post"' in page.split("<form", 1)[1][:30]
    assert "כן, הסירו אותי" in form and "Yes, unsubscribe me" in form     # אותו POST בשתי השפות (§4.8)
    low = page.lower()
    for bad in ("are you sure", "you may miss", "keep me subscribed", "checked", "reason"):
        assert bad not in low, bad


def test_s5_done_exact(svc):
    pub, tok, _ = _page(svc)
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    en = _en(pub.get(f"/u/{tok}/done").text)
    assert en == ("<h2>You've been unsubscribed</h2><p>You will no longer receive automatic reminders from "
                  f"{BIZ}. The business owner may contact you if needed.</p>")


def test_s6_privacy_link_points_to_hebrew_notice(svc):
    _, _, page = _page(svc)
    assert '<a href="#privacy">Privacy notice (Hebrew)</a>' in _en(page)
    assert ".en a{display:inline-flex;align-items:center;min-height:44px;color:var(--brand)}" in page   # 44px + AA
    assert 'id="privacy"' in page                                     # היעד קיים


def test_s7_s8_ltr_block_before_button_both_visible(svc):
    _, _, page = _page(svc)
    assert page.index("הפסקת תזכורות") < page.index('lang="en" dir="ltr"') < page.index("<form")
    assert "hidden" not in _en(page) and "display:none" not in _en(page)


def test_source_marks_legal_sections():
    src = Path(__file__).resolve().parents[1].joinpath("app/main.py").read_text(encoding="utf-8")
    for sec in ("§4.1", "§4.2", "§4.3", "§4.5", "§4.6"):
        assert sec in src, sec


def test_g1_personal_link_warning_in_english_after_hebrew_all_pages(svc):
    """משפט 12.12 G1: «הקישור אישי — אל תעבירו אותו» היה בעברית בלבד. עכשיו בכל עמודי /u (הסרה, הוסרתם, לא תקף),
    אחרי הפוטר העברי, בנוסח המדויק של משפט; ובכותרת הלשונית גם «Stop reminders» (N1). /p לא השתנה."""
    pub, tok, page = _page(svc)
    pub.post(f"/u/{tok}", headers=HTML, follow_redirects=False)
    en = ('<p class="f" lang="en" dir="ltr" style="margin-top:4px">Automated message on behalf of the business. '
          "This link is personal — do not forward it.</p></main>")
    for p in (page, pub.get(f"/u/{tok}/done").text, pub.get("/u/" + "x" * 24).text):
        assert p.count(en) == 1
        assert p.index("הקישור אישי — אל תעבירו אותו") < p.index("This link is personal")
        assert "<title>הפסקת תזכורות · Stop reminders</title>" in p
    p_page = pub.get("/p/" + "x" * 24).text
    assert "This link is personal" not in p_page and "Stop reminders" not in p_page
