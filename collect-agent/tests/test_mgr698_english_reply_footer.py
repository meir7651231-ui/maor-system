"""מנהל 698 (משפט 8.12 §5 תנאי 3 — «בכל הודעה דרך להסרה שהלקוח מבין»): שורת ההסרה בתשובה אנגלית.

באג: לקוח כתב באנגלית ⇒ כרטיס 🌐 «תרגמו או ערכו לפני האישור» (697). בעל העסק מתרגם את הטיוטה ומאשר —
וההודעה יצאה «סטודיו מאיר: You can pay… / להפסקה: https://…»: הגוף באנגלית, שורת ההסרה בעברית. בערוץ דו-כיווני
(בלי קישור) נוסף « להפסקה השיבו הסר» — מילה שהלקוח לא יכול להקליד. גם כשבעל העסק תרגם רק את הגוף והשאיר
בתיבה את שורת ההסרה העברית של המערכת — היא יצאה כמו שהיא.

עכשיו: גוף אנגלי (בלי שם העסק שבראש — הוא נשאר כפי שהוגדר, תנאי 1) ⇒ «To opt out: <קישור>» / «Reply STOP to
opt out» (הנוסח שהמשפט קבע). שורת ההסרה העברית של המערכת שנשארה מתחת לגוף אנגלי מוחלפת. עברית / מעורב — בלי שינוי."""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc

EN_Q = "How can I pay this invoice?"
EN_A = "You can pay with the link we sent you. Thank you!"
HE_A = "אפשר לשלם בקישור ששלחנו. תודה!"


def _card(svc, fake_gi, text=EN_Q, channel="sms", sender="050-1234567"):
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound(channel, sender, text)
    return r, next(d for d in svc.inbox.drafts() if d["id"] == r["draft_id"])


def _send(svc, did, body):
    out = svc.inbox.approve_draft(did, body=body, actor="owner")
    assert out["status"] == "sent_dry_run", out
    return out["body"]


def test_english_edit_gets_english_optout_line(svc, fake_gi):
    r, _ = _card(svc, fake_gi)
    sent = _send(svc, r["draft_id"], EN_A)
    assert sent.startswith("סטודיו מאיר: ")          # תנאי 1: שם העסק כפי שהוגדר, גם בעברית
    assert "\nTo opt out: https://gabi.example/u/" in sent
    assert "להפסקה" not in sent and "הסר" not in sent


def test_owner_translated_body_and_left_hebrew_footer(svc, fake_gi):
    """המסך מציג את הטיוטה עם שורת ההסרה ⇒ בעל העסק מתרגם את הגוף ומשאיר את השורה האחרונה."""
    r, d = _card(svc, fake_gi)
    assert "\nלהפסקה: https://gabi.example/u/" in d["body"]
    footer = d["body"][d["body"].index("\nלהפסקה: "):]
    sent = _send(svc, r["draft_id"], "סטודיו מאיר: " + EN_A + footer)
    assert "להפסקה" not in sent
    assert sent.count("https://gabi.example/u/") == 1 and "\nTo opt out: https://gabi.example/u/" in sent
    assert sent.startswith("סטודיו מאיר: " + EN_A)


def test_optout_link_in_english_reply_works(svc, fake_gi):
    """הקישור שבשורה האנגלית הוא קישור הסרה תקף של אותו לקוח — אותו טוקן שהיה בשורה העברית שבמסך."""
    r, d = _card(svc, fake_gi)
    footer = d["body"][d["body"].index("\nלהפסקה: "):]
    token = footer.rsplit("/u/", 1)[1].strip()
    sent = _send(svc, r["draft_id"], EN_A + footer)      # הטוקן מושחר בגוף השמור אחרי השליחה
    assert sent.count("/u/") == 1 and "\nTo opt out: https://gabi.example/u/" in sent
    c = svc._unsub_customer(token)
    assert c is not None and c["id"] == d["customer_id"]


def test_hebrew_edit_unchanged(svc, fake_gi):
    """בקרה: בעל העסק ערך בעברית (גם ללקוח שכתב אנגלית) ⇒ שורת ההסרה העברית, כמו תמיד."""
    r, _ = _card(svc, fake_gi)
    sent = _send(svc, r["draft_id"], HE_A)
    assert "\nלהפסקה: https://gabi.example/u/" in sent and "opt out" not in sent


def test_mixed_edit_is_hebrew(svc, fake_gi):
    """בקרה: גוף מעורב (אות עברית אחת) ⇒ עברית — אותו כלל כמו `writes_english` להודעה הנכנסת."""
    r, _ = _card(svc, fake_gi)
    sent = _send(svc, r["draft_id"], "שלום Dana, you can pay with the link we sent.")
    assert "\nלהפסקה: " in sent and "opt out" not in sent


def test_unedited_hebrew_draft_unchanged(svc, fake_gi):
    """בקרה: אישור בלי עריכה ⇒ הטיוטה העברית יוצאת בדיוק כפי שהוצגה."""
    r, d = _card(svc, fake_gi)
    out = svc.inbox.approve_draft(r["draft_id"], actor="owner")
    shown = d["body"][:d["body"].rindex("/u/")]           # הטוקן מושחר בגוף השמור אחרי השליחה
    assert out["body"].startswith(shown) and "\nלהפסקה: " in out["body"] and "opt out" not in out["body"]


def test_hebrew_customer_english_edit_also_english_line(svc, fake_gi):
    """הכלל לפי שפת התשובה שיוצאת, לא לפי התג: בעל העסק בחר לענות באנגלית ⇒ ההסרה באנגלית."""
    r, d = _card(svc, fake_gi, "איך אפשר לשלם את החשבונית?")
    assert "en_free_text" not in d["tags"]
    sent = _send(svc, r["draft_id"], EN_A)
    assert "\nTo opt out: " in sent and "להפסקה" not in sent


def test_email_english_line(svc, fake_gi):
    r, _ = _card(svc, fake_gi, channel="email", sender="c1@example.com")
    sent = _send(svc, r["draft_id"], EN_A)
    assert "\n\nTo opt out: https://gabi.example/u/" in sent and "להפסקת" not in sent


def test_email_hebrew_line_unchanged(svc, fake_gi):
    r, _ = _card(svc, fake_gi, channel="email", sender="c1@example.com")
    sent = _send(svc, r["draft_id"], HE_A)
    assert "\n\nלהפסקת הודעות: https://gabi.example/u/" in sent


@pytest.mark.parametrize("threat", [
    "Please pay now or we will sue you",
    "FINAL NOTICE pay immediately",
    "We will call your husband",
    "20% discount on our new course! Subscribe now",
])
def test_english_filter_still_blocks_with_english_line(svc, fake_gi, threat):
    """השורה האנגלית לא פותחת דלת: איום / לחץ / שיווק באנגלית עדיין נחסמים, והטיוטה נשארת בתור."""
    r, _ = _card(svc, fake_gi)
    with pytest.raises(ValueError, match="נחסם במסנן"):
        svc.inbox.approve_draft(r["draft_id"], body=threat, actor="owner")
    assert any(d["id"] == r["draft_id"] for d in svc.inbox.drafts())


def test_foreign_link_in_hebrew_footer_is_not_adopted(svc, fake_gi):
    """שורת «להפסקה: <קישור זר>» מתחת לגוף אנגלי — הקישור הזר לא הופך לקישור ההסרה: נחסם, כמו בעברית."""
    r, _ = _card(svc, fake_gi)
    with pytest.raises(ValueError, match="foreign_link"):
        svc.inbox.approve_draft(r["draft_id"], body=EN_A + "\nלהפסקה: https://evil.example/u/abcdefghijklmnopqrstuv",
                                actor="owner")


def test_optout_confirmation_has_no_line_in_any_language(svc, fake_gi):
    """בקרה: אישור הסרה לא נושא שורת הסרה — גם כשתורגם לאנגלית."""
    r, d = _card(svc, fake_gi, "STOP")
    assert r["stop"] == "permanent" and "en_free_text" in d["tags"]
    sent = _send(svc, r["draft_id"], "Your request was received. We will not send you any more reminders.")
    assert "opt out" not in sent and "להפסקה" not in sent


def test_english_crisis_card_not_tagged_english(svc, fake_gi):
    """«תפקידים» של 697 (מבקר): הודעת מצוקה באנגלית — ער״ן יוצאת מיד, בלי 🌐 (אין מה לתרגם לפני אישור)."""
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "I want to kill myself")
    assert "suicide_risk" in r["tags"] and "en_free_text" not in r["tags"]
    # legal 12.12 §3 (גבי מנוע): כותב/ת באנגלית ⇒ הנוסח האנגלי הקבוע של ער״ן
    assert r["auto_sent"] and "ERAN (emotional first aid)" in r["auto_reply"] and "1201" in r["auto_reply"]


# ── ערוץ דו-כיווני (בלי קישור הסרה): «Reply STOP to opt out» — הנוסח שבהכרעה ──
@pytest.fixture
def two_way(svc, monkeypatch):
    monkeypatch.setattr(svc.inbox, "_footer_url", lambda cust, channel=None: "")
    return svc


def test_two_way_english_reply_stop(two_way, fake_gi):
    r, _ = _card(two_way, fake_gi)
    sent = _send(two_way, r["draft_id"], EN_A)
    assert sent.endswith(" Reply STOP to opt out") and "הסר" not in sent


def test_two_way_owner_already_wrote_reply_stop(two_way, fake_gi):
    r, _ = _card(two_way, fake_gi)
    sent = _send(two_way, r["draft_id"], EN_A + " Reply STOP to opt out.")
    assert sent.count("STOP") == 1 and "הסר" not in sent


def test_two_way_hebrew_unchanged(two_way, fake_gi):
    r, _ = _card(two_way, fake_gi)
    sent = _send(two_way, r["draft_id"], HE_A)
    assert sent.endswith(" להפסקה השיבו הסר")


def test_two_way_owner_left_hebrew_reply_footer(two_way, fake_gi):
    r, _ = _card(two_way, fake_gi)
    sent = _send(two_way, r["draft_id"], EN_A + " להפסקה השיבו הסר")
    assert sent.endswith(" Reply STOP to opt out") and "הסר" not in sent


def test_stop_reply_to_english_line_opts_out(two_way, fake_gi):
    """סוגר מעגל: מי שעונה «STOP» לשורה האנגלית — מוסר מיד (השפה לא מעכבת את ההסרה)."""
    r, _ = _card(two_way, fake_gi)
    _send(two_way, r["draft_id"], EN_A)
    r2 = two_way.inbound("sms", "050-1234567", "STOP")
    assert r2["intent"] == "opt_out" and r2["stop"] == "permanent"
