"""מבקר סבב 553 (🔴, גבי מנוע): מייל HTML שאין בו div/p/br ⇒ לא מזוהה כ-HTML ⇒ תגים וישויות נשארים ⇒ הסרה/מחלוקת נבלעות.

[מאומת] `_HTML_HINT` (סבבים 128/129) מזהה HTML רק לפי רשימת תגים סגורה (br|div|p|blockquote|html|body|span|b|i|hr|table
|font) או ישויות **בשם** (gt|lt|amp|quot|nbsp). גוף HTML שבנוי מתגים נפוצים אחרים — strong / em / u / center / h1 /
ul+li / td — ובישויות **מספריות** (&#39; &#8217; &#160; &#1492;…) או &rsquo; / &apos; לא מזוהה ⇒ `_html_to_text`
לא רץ ⇒ הטקסט הגולמי עם התגים והישויות מגיע ל-`detect`:
«<strong>Please don&#39;t contact me again</strong>» ⇒ unknown (בתוך <div> ⇒ opt_out),
«<em>don&rsquo;t contact me again</em>», «<strong>don&apos;t contact me</strong>»,
«<center>don&#39;t contact me</center>»
⇒ unknown; «<ul><li>stop</li></ul>» / «<h1>STOP</h1>» ⇒ unknown (STOP לבד ⇒ opt_out);
«<strong>&#1492;&#1505;&#1512; &#1488;&#1493;&#1514;&#1497;</strong>» (= «הסר אותי» בישויות)
⇒ unknown (בתוך <div> ⇒ opt_out);
«<strong>I don&#8217;t owe you anything</strong>» ⇒ unknown (בתוך <p> ⇒ dispute).
מקצה לקצה במייל: «<strong>Please don&#39;t contact me again</strong>» ⇒ opted_out=0 (התזכורות ממשיכות) מול <div> ⇒ 1.
מצופה: זיהוי HTML לפי כל תג HTML מוכר (כולל strong/em/u/center/h1-6/ul/ol/li/td/tr) ולפי ישות מספרית &#NNN; / &#xHH;
ו-&rsquo;/&apos; ⇒ `_html_to_text` + unescape ⇒ אותו סיווג כמו הטקסט הנקי.
✓ נבדק בלי ממצא: <div>/<span>/<font>/<table><tr><td> + &#39; / &#1492; ⇒ מזוהה ומפוענח; «<a href>unsubscribe</a>» ⇒
opt_out; «<u>שילמתי אתמול</u>» ⇒ paid_claim (התג לא מפריע לעברית בלי ישויות).
רכיב: app/channels.py → `_HTML_HINT` (שער `_html_to_text` ב-`_strip_top` / `_below_quote`, דרך `strip_reply`).
"""
from __future__ import annotations

import pytest

from app.channels import strip_reply
from app.conversation import Intent, detect

_HE = "&#1492;&#1505;&#1512; &#1488;&#1493;&#1514;&#1497;"


@pytest.mark.parametrize("body,intent", [("<div>Please don&#39;t contact me again</div>", Intent.OPT_OUT),
                                         ("<span>don&#39;t contact me</span>", Intent.OPT_OUT),
                                         (f"<div>{_HE}</div>", Intent.OPT_OUT),
                                         ("<p>I don&#8217;t owe you anything</p>", Intent.DISPUTE),
                                         ("<a href='x'>unsubscribe</a>", Intent.OPT_OUT)])
def test_control_recognized_html_decoded(body, intent):
    assert intent in detect(strip_reply(body))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCC: תג/ישות שאינם ב-_HTML_HINT ⇒ טקסט גולמי ⇒ הכוונה נבלעת")
@pytest.mark.parametrize("body,intent", [("<strong>Please don&#39;t contact me again</strong>", Intent.OPT_OUT),
                                         ("<em>don&rsquo;t contact me again</em>", Intent.OPT_OUT),
                                         ("<strong>don&apos;t contact me</strong>", Intent.OPT_OUT),
                                         ("<center>don&#39;t contact me</center>", Intent.OPT_OUT),
                                         ("<ul><li>stop</li></ul>", Intent.OPT_OUT),
                                         ("<h1>STOP</h1>", Intent.OPT_OUT),
                                         (f"<strong>{_HE}</strong>", Intent.OPT_OUT),
                                         ("<strong>I don&#8217;t owe you anything</strong>", Intent.DISPUTE)])
def test_unhinted_html_decoded(body, intent):
    assert intent in detect(strip_reply(body))


def test_control_inbound_div_optout(svc):
    svc.sync()
    svc.email_webhook("c1@example.com", "<div>Please don&#39;t contact me again</div>", "mid-c", subject="Re: reminder")
    assert svc.db.one("SELECT opted_out FROM customers WHERE email='c1@example.com'")["opted_out"] == 1


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCC: <strong> + &#39; ⇒ unknown, לא הסרה")
def test_inbound_strong_numeric_entity_optout(svc):
    svc.sync()
    svc.email_webhook("c1@example.com", "<strong>Please don&#39;t contact me again</strong>", "mid-x",
                      subject="Re: reminder")
    assert svc.db.one("SELECT opted_out FROM customers WHERE email='c1@example.com'")["opted_out"] == 1
