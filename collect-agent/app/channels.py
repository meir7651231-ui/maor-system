"""שכבת הערוצים של השירות: מודל ההודעה + שליחת dry-run, מעל `app/integrations/`.

**שכבה אחת לספקים:** כל בניית בקשה לספק (019 ראשי / InforU גיבוי / SMTP / Resend), צנזור סודות,
מניעת כפילויות וגיבוי בין ספקים — ב-`app/integrations/`. כאן נשאר רק מה שהשירות צריך:
`Message` (מה נשמר בתור), `DryRunSender` (מה *היה* יוצא, דרך ה-adapter האמיתי ב-dry-run),
עזרי פרטי קשר (`app/contact.py`) ופענוח מייל נכנס.

**אין וואטסאפ** — מדיניות Meta אוסרת debt collection.
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from typing import Any

from .contact import EMAIL_RE, clean_email, is_il_mobile, local_phone, normalize_il_phone, valid_email
from .integrations.base import EmailMessageOut, IntegrationError, SmsMessage, request_preview
from .integrations.email import SmtpEmail
from .integrations.notifier import Notification, Notifier
from .integrations.sms import SMS_PROVIDERS, Sms019
from .integrations.sms import sms_segments as _segments
from .jsonsafe import loads_obj

__all__ = ["EMAIL_RE", "SMS_ADAPTERS", "DryRunSender", "Message", "SmtpEmail", "build_adapters", "clean_email",
           "is_il_mobile", "local_phone", "message_from_json", "message_to_json",
           "normalize_il_phone", "parse_address", "parse_bounce", "parse_complaint", "sms_segments",
           "strip_reply", "valid_email"]

SMS_ADAPTERS = SMS_PROVIDERS   # 019 · inforu (Twilio יצא — לא נדרש ל-MVP)
UNSET = "UNSET"   # מפתח חסר בשלב 1 — ה-adapter נבנה לתצוגה בלבד; הסוד מצונזר בכל מקרה


def sms_segments(text: str) -> dict[str, Any]:
    """עברית ⇒ UCS-2: 70 תווים להודעה בודדת, 67 לכל חלק בהודעה משורשרת (מימוש יחיד: integrations)."""
    enc, parts = _segments(text)
    return {"chars": len(text), "encoding": enc, "segments": parts}


# ---------- הודעה ----------
@dataclass(frozen=True)
class Message:
    channel: str            # 'sms' | 'email'
    to: str                 # 972XXXXXXXXX / כתובת מייל
    body: str               # טקסט (SMS / גוף מייל טקסטואלי)
    subject: str = ""
    html: str = ""
    unsubscribe_url: str = ""


def build_adapters(*, provider: str = "019", username: str = "", token: str = "", sender: str = "",
                   backup_username: str = "", backup_token: str = "", inforu_dlr_url: str = "",
                   email_from: str = "no-reply@example.com", smtp_host: str = "smtp.example",
                   test_endpoint: bool = True, email_from_name: str = ""):
    """adapters של integrations במצב dry-run (בלי transport). מפתחות חסרים ⇒ UNSET (תצוגה בלבד).
    ⇒ (שרשרת SMS לפי סדר: הראשי ואחריו הגיבוי, מייל). 019 ראשי ⇒ InforU גיבוי, ולהפך."""
    sender = sender or "Gabi"
    backup = "inforu" if provider == "019" else "019"

    def mk(name: str, user: str, tok: str):
        if name == "019":
            return Sms019(user or UNSET, tok or UNSET, sender, test_endpoint=test_endpoint)
        return SMS_ADAPTERS[name](user or UNSET, tok or UNSET, sender, dlr_url=inforu_dlr_url)
    chain = [mk(provider, username, token), mk(backup, backup_username, backup_token)]
    # מבקר 327 DD: שם תצוגה ב-From (שם העסק) — בלי מעבר שורה/תווי בקרה (header injection), עד 78 תווים
    name = " ".join("".join(ch if ch.isprintable() else " " for ch in email_from_name).split())[:78]
    # מבקר 328ℹ️: «=?utf-8?b?…?=» בשם ⇒ תוכנת הדואר מפענחת ומציגה שם אחר ממה שבהגדרות. שם מ-env עוקף את
    # ולידציית ההגדרות ⇒ מנטרלים כאן: «=?» ⇒ «= ?» (כבר לא encoded-word; מוצג מילולית)
    name = name.replace("=?", "= ?")
    return chain, SmtpEmail(smtp_host, 587, "", "", email_from, from_name=name)


DRYRUN_LOG_MAX = 1000   # הפעלה 182: תקרת יומן ה-dry-run בזיכרון (5,000 שליחות ≈ 2.2MB, וגדל לכל חיי התהליך)


class SentLog(list):
    """יומן ה-dry-run: רשימה רגילה (השוואה ל-[], חיתוך, len) של N הרשומות האחרונות בלבד.
    `total`/`by_channel` = מונים לכל חיי התהליך — לא יורדים כשרשומה ישנה נדחקת, כך שספירות
    הדשבורד ו-`total` של /outbox נשארים מדויקים גם אחרי התקרה. מתחת לתקרה ⇒ ביט-זהה לרשימה."""

    def __init__(self, items=(), maxlen: int = DRYRUN_LOG_MAX) -> None:
        super().__init__()
        self.maxlen = maxlen
        self.total = 0
        self.by_channel: dict[str, int] = {}
        # הפעלה 203: הודעות לבעל העסק (audience='owner', למשל מייל «שינוי בהגדרות רגישות») נספרות בנפרד —
        # מונה «מיילים שנשלחו» בדשבורד = הודעות ללקוחות בלבד
        self.owner_by_channel: dict[str, int] = {}
        for it in items:
            self.append(it)

    def mark_owner(self, msg_id: str) -> None:
        """הפעלה 203: מסמן רשומה שכבר נרשמה כהודעה לבעל העסק (audience='owner') ומעדכן את המונה הנפרד.
        פעם אחת לכל רשומה; מזהה שלא נמצא (נדחק מהתקרה) ⇒ בלי שינוי."""
        for rec in reversed(self):
            if isinstance(rec, dict) and rec.get("id") == msg_id:
                if rec.get("audience") != "owner":
                    rec["audience"] = "owner"
                    ch = rec.get("channel", "")
                    self.owner_by_channel[ch] = self.owner_by_channel.get(ch, 0) + 1
                return

    def append(self, rec) -> None:  # type: ignore[override]
        super().append(rec)
        self.total += 1
        ch = rec.get("channel", "") if isinstance(rec, dict) else ""
        self.by_channel[ch] = self.by_channel.get(ch, 0) + 1
        if isinstance(rec, dict) and rec.get("audience") == "owner":
            self.owner_by_channel[ch] = self.owner_by_channel.get(ch, 0) + 1
        if len(self) > self.maxlen:
            del self[: len(self) - self.maxlen]


def sent_mark(log) -> int:
    """נקודת ייחוס ביומן ה-dry-run: מספר הרשומות שנרשמו אי-פעם (לא `len`, שנעצר בתקרה).
    לשימוש עם `sent_since` — כך שקריאת «מה נשלח מאז» נשארת נכונה גם אחרי שהיומן נקצץ.
    רשימה רגילה (sender מותאם) ⇒ `len`, כמו קודם."""
    return getattr(log, "total", len(log))


def sent_since(log, mark: int) -> list:
    """הרשומות שנרשמו אחרי `mark` (שהתקבל מ-`sent_mark`). אחרי תקרה מחזיר רק את מה שעדיין
    ביומן — לעולם לא רשומות ישנות שקדמו ל-mark (כמו ש-`log[mark:]` היה עושה אחרי קיצוץ)."""
    new = max(0, sent_mark(log) - mark)
    return list(log[max(0, len(log) - new):]) if new else []


@dataclass
class DryRunSender:
    """"שולחת" = בונה דרך ה-adapter של integrations את הבקשה המדויקת שהייתה יוצאת, ורושמת.
    לא נוגעת ברשת: ה-adapters נבנים בלי transport/factory (נאכף ב-integrations.base)."""

    sms: Any
    email: Any
    reply_to: str = ""
    sent: SentLog = field(default_factory=SentLog)
    mode: str = "dry_run"

    allow_mock_transport: bool = False   # בדיקות failover בלבד: adapters מול httpx.MockTransport
    provider_ids: dict[str, tuple[str, str]] = field(default_factory=dict)   # dryrun.* ⇒ (ספק, מזהה)

    def __post_init__(self) -> None:
        if not isinstance(self.sent, SentLog):
            self.sent = SentLog(self.sent)
        self.chain = list(self.sms) if isinstance(self.sms, (list, tuple)) else [self.sms]
        self.sms = self.chain[0] if self.chain else None   # הראשי — לתצוגה
        for a in (*self.chain, self.email):
            if a is not None and not getattr(a, "dry_run", False) and not self.allow_mock_transport:
                raise IntegrationError("DryRunSender: adapter שאינו dry-run")

    def _request(self, msg: Message) -> dict[str, Any]:
        if msg.channel == "sms":
            req = self.sms.build_request(SmsMessage(msg.to, msg.body))
            return request_preview(req, secrets=self.sms._secrets())
        m = self.email.build_message(EmailMessageOut(
            to=msg.to, subject=msg.subject, text=msg.body, html=msg.html,
            reply_to=self.reply_to, unsubscribe_url=msg.unsubscribe_url))
        return {"method": "SMTP", "headers": {k: str(v) for k, v in m.items()},
                "text": msg.body, "html": msg.html}

    def preview(self, msg: Message) -> dict[str, Any]:
        adapter = self.sms if msg.channel == "sms" else self.email
        out: dict[str, Any] = {"channel": msg.channel, "provider": adapter.provider, "to": msg.to,
                               "body": msg.body}
        try:
            out["request"] = self._request(msg)
        except IntegrationError as e:   # הודעה ארוכה/כתובת פסולה — מוצג, לא קורס
            out["request"], out["error"] = {}, str(e)
        if msg.channel == "sms":
            out["length"] = sms_segments(msg.body)
        else:
            out["subject"] = msg.subject
            out["html"] = msg.html
        return out

    def send_owner(self, msg: Message) -> str:
        """הפעלה 203: הודעה לבעל העסק (לא ללקוח). אותה שליחה בדיוק, והרשומה ביומן מסומנת
        audience='owner' ⇒ לא נספרת במונה «מיילים/SMS שנשלחו» של הדשבורד (שסופר פניות ללקוחות)."""
        mid = self.send(msg)
        mark = getattr(self.sent, "mark_owner", None)
        if mark is not None:
            mark(mid)
        else:   # רשימה רגילה (sender מותאם בבדיקות) ⇒ תיוג ישיר
            for rec in reversed(self.sent):
                if rec.get("id") == mid:
                    rec["audience"] = "owner"
                    break
        return mid

    def send(self, msg: Message) -> str:
        """דרך ה-adapter עצמו (Notifier): SMS ⇒ 019, ובכשל זמני ⇒ InforU. כשל בכל הספקים ⇒
        IntegrationError, והשירות לא מסמן "נשלח". המזהה הפנימי תמיד "dryrun.*"."""
        msg_id = f"dryrun.{uuid.uuid4().hex[:12]}"
        if msg.channel == "sms":
            rep = Notifier(self.chain).send(Notification(key=msg_id, phone=msg.to,
                                                         sms_text=msg.body))
        else:
            rep = Notifier([], self.email).send(Notification(
                key=msg_id, email=msg.to, email_subject=msg.subject, email_text=msg.body,
                email_html=msg.html, unsubscribe_url=msg.unsubscribe_url))
        rec = {"id": msg_id, **self.preview(msg), "delivery": rep.as_dict(),
               "provider_message_id": rep.final.message_id if rep.final else ""}
        if rep.final is not None:
            rec["provider"] = rep.final.provider
        if not rep.delivered:
            err = IntegrationError(f"שליחה נכשלה בכל הספקים: {_attempts_text(rep)}")
            err.internal_detail = f"שליחה נכשלה בכל הספקים: {_attempts_text(rep, internal=True)}"   # יומן בלבד
            # מבקר 422 (גבי חיבורים): כשל **ברמת הספק** (תקלה זמנית / timeout בכל מה שנוסה), לא דחייה של נמען
            # ספציפי (מספר לא נייד / הודעה ארוכה ⇒ לא retryable). השירות סופר את אלה כדי לזהות השבתה של 019+InforU.
            # מבקר 424 HHHHHHH: גם דחייה ברמת החשבון (401/403/יתרה/שם שולח) = השבתה — לא תלויה בנמען
            err.sms_provider_outage = (msg.channel == "sms" and bool(rep.attempts)
                                       and all(not a.ok and (a.retryable or getattr(a, "account", False))
                                               for a in rep.attempts))
            # (מנהל 825, המשך 599: בלי חיפוש "Timeout" בטקסט — כל כשל תעבורה כבר `retryable` ב-adapter, ומחרוזת
            # "Timeout" בגוף דחייה של ספק (400 לא-retryable) הייתה מסמנת השבתה בטעות.)
            err.sms_account_blocked = err.sms_provider_outage and any(getattr(a, "account", False)
                                                                      for a in rep.attempts)
            # מבקר 572 · UUUUUUUUUUUU: timeout = «ייתכן שנשלח» (רק התשובה אבדה) — לא כשל ודאי. השירות לא משחרר
            # ל-approved (אחרת הסבב הבא שולח שוב) אלא מסמן send_unknown + כרטיס לבעל העסק.
            # מנהל 825 · VVVVVVVVVVVVV (מבקר 599): הדגל בא מה-adapter לפי סוג החריגה / שלב השליחה — גם ניתוק אחרי
            # שהבקשה נכתבה (RemoteProtocolError / ReadError), ולא ConnectTimeout (החיבור לא נוצר ⇒ ודאי לא יצאה).
            err.maybe_sent = any(not a.ok and getattr(a, "maybe_sent", False) for a in rep.attempts)
            raise err
        self.sent.append(rec)
        # לקישור דוח מסירה (DLR) שיגיע מהספק אל ההודעה שלנו
        self.provider_ids[msg_id] = (rec["provider"], rec["provider_message_id"])
        # נקרא מיד אחרי השליחה (_log_out) ונשמר ב-messages ⇒ גם המפה בתקרה, הישנות ראשונות
        while len(self.provider_ids) > self.sent.maxlen:
            self.provider_ids.pop(next(iter(self.provider_ids)))
        return msg_id


def message_to_json(m: Message) -> str:
    return json.dumps(m.__dict__, ensure_ascii=False)


_MSG_FIELDS = ("channel", "to", "body", "subject", "html", "unsubscribe_url")


def message_from_json(s: str) -> Message:
    """מנהל 607: הודעה שמורה ⇒ Message. לא-אובייקט / שדה לא מוכר / ערך שאינו מחרוזת / חסר חובה ⇒ ValueError
    אחיד (לא TypeError/AttributeError/RecursionError לפי סוג הזבל)."""
    d = loads_obj(s)
    extra = set(d) - set(_MSG_FIELDS)
    if extra:
        raise ValueError(f"שדות לא מוכרים בהודעה שמורה: {sorted(extra)}")
    if any(k not in d for k in _MSG_FIELDS[:3]) or not all(isinstance(v, str) for v in d.values()):
        raise ValueError("הודעה שמורה פגומה (חסר שדה חובה או ערך שאינו מחרוזת)")
    return Message(**d)


# ---------- מייל נכנס ----------
_ADDR = re.compile(r"<([^<>@\s]+@[^<>\s]+)>|([^\s<>\"]+@[^\s<>\"]+)")
_QUOTE_HDR = re.compile(r"^(on .+ wrote:|ב?תאריך .+(כתב|נכתב).*:|-{2,}\s*original message|"
                        r"-{2,}\s*הודעה מקורית|from:\s|מאת:\s)", re.I)


# ---------- מייל שחזר (bounce / DSN, RFC 3464) ----------
_BOUNCE_SENDERS = ("mailer-daemon", "postmaster", "mail-daemon", "mailerdaemon")
_BOUNCE_SUBJECT = re.compile(
    r"undeliver|returned to sender|delivery status notification|mail delivery (failed|failure|subsystem)"
    r"|returned mail|delivery failure|failure notice|לא נמסר|החזרת דואר", re.IGNORECASE)
_DSN_RECIPIENT = re.compile(r"^(?:final|original)-recipient:\s*(?:rfc822;\s*)?<?([^\s<>;]+@[^\s<>;]+?)>?\s*$",
                            re.IGNORECASE | re.MULTILINE)
_DSN_STATUS = re.compile(r"^status:\s*([245])\.\d{1,3}\.\d{1,3}", re.IGNORECASE | re.MULTILINE)
_ARF_MSGID = re.compile(r"^message-id:\s*<*([^<>\s]+@[^<>\s]+?)>*\s*$", re.IGNORECASE | re.MULTILINE)
# Message-ID של ההודעה המקורית בתוך ה-DSN/ARF (בכותרות המוחזרות, או Original-Message-ID). מנורמל ל-<id>
_MSGID_RAW = re.compile(r"^(?:original-)?message-id:\s*<*([^<>\s]+@[^<>\s]+?)>*\s*$", re.IGNORECASE | re.MULTILINE)


class _MsgIds:
    @staticmethod
    def findall(text: str) -> list[str]:
        out: list[str] = []
        for m in _MSGID_RAW.findall(text or ""):
            v = f"<{m}>"
            if v not in out:
                out.append(v)
        return out


_MSGID = _MsgIds()
# NDR קריא בלבד (Exchange/Outlook; learn.microsoft.com «How to interpret an Exchange NDR»): בלי Status:/
# Final-Recipient: — הקוד מופיע בתוך שורת האבחון («#5.7.1 smtp;530 5.7.1 …») והנמען בשורה שאחרי הכותרת
_ENH_CODE = re.compile(r"(?<![\d.])([245])\.(\d{1,3})\.(\d{1,3})(?![\d.])")
_NDR_RCPT = re.compile(r"(?:delivery has failed to these recipients or groups:|"
                       r"your message (?:to|wasn't delivered to|couldn't be delivered to))\s*<?"
                       r"([^\s<>;:,]+@[^\s<>;:,]*[A-Za-z0-9])", re.IGNORECASE)
# כתובת שלא קיימת (לחסום מייל אליה) ≠ דחייה מסיבת מדיניות/אבטחה 5.7.x (הכתובת תקינה — לא לחסום)
_DEAD_DIAG = re.compile(r"user unknown|unknown user|no such (?:user|mailbox|recipient)|recipient not found|"
                        r"does not exist|doesn't exist|not a registered|invalid recipient|address rejected|"
                        r"mailbox (?:not found|unavailable)|account (?:that you tried to reach )?does not exist",
                        re.IGNORECASE)


def parse_bounce(sender: str, text: str, subject: str = "") -> dict[str, Any] | None:
    """הודעת החזרה של שרת דואר ⇒ {recipient, permanent, address_invalid, code, message_ids}; תשובה ⇒ None.

    זיהוי שמרני: שולח של מערכת דואר (MAILER-DAEMON/postmaster) **או** נושא של החזרה, **וגם** גוף של
    DSN (Final-Recipient/Status, RFC 3464) **או** NDR קריא עם קוד משופר (Exchange). לקוח שכותב
    «Status: 5.1.1» בתשובה רגילה ⇒ לא bounce (אין שולח/נושא של החזרה).
    permanent: 5.x.x ⇒ כן · 4.x.x ⇒ עיכוב. address_invalid (לחסום מייל לכתובת): 5.1.x / 5.2.1 / אבחון
    «user unknown»… — **לא** 5.7.x (מדיניות/אבטחה: הכתובת קיימת)."""
    local = parse_address(sender).split("@", 1)[0].lower()
    if not (local in _BOUNCE_SENDERS or _BOUNCE_SUBJECT.search(subject or "")):
        return None
    body = text or ""
    st = _DSN_STATUS.search(body)
    rec = _DSN_RECIPIENT.search(body)
    enh = None
    if st:
        enh = _ENH_CODE.search(body[st.start():])
    elif not rec:
        enh = _ENH_CODE.search(body)            # NDR קריא בלבד
        if not enh:
            return None
    else:
        enh = _ENH_CODE.search(body)
    code = ".".join(enh.groups()) if enh else ""
    cls = code.split(".")[0] if code else ("5" if rec else "")
    permanent = cls == "5"
    recipient = clean_email(rec.group(1)) if rec else ""
    if not recipient:
        m = _NDR_RCPT.search(body + " ")
        recipient = clean_email(m.group(1)) if m else ""
    subj = code.split(".")[1] if code else ""
    address_invalid = permanent and (subj == "1" or code == "5.2.1" or bool(_DEAD_DIAG.search(body)))
    if permanent and subj == "7":
        address_invalid = False                 # 5.7.x = מדיניות/אבטחה, לא כתובת מתה
    return {"recipient": recipient, "permanent": permanent, "address_invalid": address_invalid,
            "code": code, "message_ids": _MSGID.findall(body)}


# ---------- תלונת ספאם (ARF / feedback loop, RFC 5965) ----------
_ARF_TYPE = re.compile(r"^feedback-type:\s*(abuse|fraud|other|virus)\s*$", re.IGNORECASE | re.MULTILINE)
_ARF_RCPT = re.compile(r"^original-rcpt-to:\s*<?([^\s<>;]+@[^\s<>;]+?)>?\s*$", re.IGNORECASE | re.MULTILINE)


def parse_complaint(sender: str, text: str, subject: str = "") -> dict[str, Any] | None:
    """דוח ARF («סומן כספאם») ⇒ {recipient, message_ids, type}; כל דבר אחר ⇒ None.
    זיהוי לפי שדה Feedback-Type תקני בתחילת שורה (abuse/fraud/other/virus). not-spam ⇒ לא תלונה.
    לקוח שכותב «feedback» בתשובה רגילה ⇒ לא תלונה."""
    m = _ARF_TYPE.search(text or "")
    if not m:
        return None
    rec = _ARF_RCPT.search(text or "")
    # critic 189: ה-Message-ID של המייל המקורי הוא ההוכחה שהתלונה על מייל ששלחנו (השירות מאמת מול היומן) —
    # מנורמל ל-<id> גם כשהדוח כתב אותו בלי סוגריים או עם סוגריים כפולים
    ids = [f"<{x}>" for x in _ARF_MSGID.findall(text or "")]
    return {"recipient": clean_email(rec.group(1)) if rec else "",
            "message_ids": list(dict.fromkeys(ids)), "type": m.group(1).lower()}


def parse_address(raw: str) -> str:
    """'דנה <Dana@Example.com>' ⇒ 'dana@example.com'."""
    m = _ADDR.search(raw or "")
    return (m.group(1) or m.group(2)).strip().lower() if m else ""


# critic סבב 123: כותרת ציטוט של Gmail עברית («בתאריך … מאת שם <mail>:», עם תווי כיווניות, בלי «כתב»),
# Apple Mail עברית («ב-17 בנוב׳ 2026, בשעה 10:00, שם <mail> כתב/ה:») וכותרת שנשברה לשתי שורות — נשארו בגוף
# ההודעה: שם העסק («משרד עורכי דין») ⇒ legal, תאריך הכותרת ⇒ תאריך הבטחה. שורה של הלקוח שמסתיימת ב«כתב:» בלי
# מייל/שנה — נשמרת.
_BIDI = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")
_QUOTE_HDR_TAIL = re.compile(
    r"<\s*[^<>@\s]+@[^<>\s]+\s*>\s*(?:wrote|כתב(?:/ה|ה)?)?\s*:\s*$"
    r"|^(?:on|ב-?)\s.*\b(?:19|20)\d\d\b.*(?:wrote|כתב(?:/ה|ה)?)\s*:\s*$", re.I)


# מנהל 802 (מבקר 537 · IIIIIIIIIII 🔴): לקוחות דואר שמצטטים **בלי «>»** ועם כותרת שלא הכרנו ⇒ גוף התזכורת שלנו
# («… reply PAID. To stop reminders reply STOP.») נשאר בטקסט המסווג ⇒ «ok thanks» ⇒ הסרה לצמיתות בשקט, על מילה
# שכתבנו אנחנו. כותרות נוספות: «<תאריך/מייל> … написал(а): / escribió: / a écrit : / ha scritto: / escreveu: /
# schreef: / schrieb: / napisał(a): / skrev:» (נדרש תאריך או מייל בשורה — שורה של הלקוח בלי ספרה/מייל נשמרת),
# «X wrote on <תאריך>:», «Begin forwarded message:», «---------- Forwarded message ---------»,
# «----- Reply above this line -----» (מערכות פניות; גם «##- Please type your reply above this line -##»).
_QUOTE_VERB = (r"(?:написала?|написал\(а\)|пишет|escribi[óo]|a\s+[ée]crit|ha\s+scritto|escreveu|schreef|schrieb"
               r"|napisała?|napisał\(a\)|skrev|kirjoitti"
               # מנהל 803 (מבקר 538 · JJJJJJJJJJJ): אוקראינית / ערבית / טורקית / סינית / צ'כית / ועוד
               r"|пише|написав(?:ла|\(ла\)|\(-ла\))?|написала|كتبت?|yazdı|写道|寫道|napsala?|napsal\(a\)|napísala?|írta|a\s+scris|έγραψε)")
# מנהל 803: Outlook מתורגם — שדה «מאת» בשפה אחרת **עם כתובת מייל** בשורה (שורת לקוח «De: nada» נשמרת), ומפריד
# «הודעה מקורית» מתורגם.
_QUOTE_FROM_LOCALE = re.compile(
    r"^(?:от|de|von|da|van|od|från|fra|lähettäjä|kimden|gönderen|від|من|发件人|寄件者|差出人)\s*[:：]\s*"
    r".*[^\s<>@]+@[^\s<>]+", re.I)
_QUOTE_SEP_LOCALE = re.compile(
    r"^[-=_*\s]{2,}(?:исходное сообщение|пересылаемое сообщение|вихідне повідомлення"
    r"|оригінальне повідомлення|message d['’ʼ`]origine"
    r"|message transféré|mensaje original|mensaje reenviado|mensagem original|mensagem encaminhada"
    r"|ursprüngliche nachricht|weitergeleitete nachricht|messaggio originale|messaggio inoltrato"
    r"|oorspronkelijk bericht|wiadomość oryginalna|původní zpráva|orijinal (?:mesaj|ileti)|الرسالة الأصلية"
    r"|原始邮件|原始郵件|元のメッセージ)", re.I)
_QUOTE_HDR_LOCALE = re.compile(
    r"^(?=.*(?:\d|[^\s<>@]+@[^\s<>]+)).{0,300}(?<![^\W\d_])" + _QUOTE_VERB + r"\s*[:：]\s*$"
    r"|(?<![^\W\d_])(?<!\bi\s)(?<!\bwe\s)wrote\s+on\s.*\d.*:\s*$"   # «I wrote on 5/11 that I paid:» — של הלקוח
    r"|^begin forwarded message\s*:"
    r"|^[-=_*\s]{2,}(?:forwarded message|הודעה שהועברה)"
    r"|^[-=#*_\s]*(?:please\s+)?(?:reply|(?:type|write|enter)\s+your\s+reply)\s+above\s+this\s+line"
    r"|^[-=#*_\s]*(?:נא\s+)?(?:להשיב|השיבו|כתבו)\s+מעל\s+(?:ל)?(?:שורה|קו)\s+ז[וה]", re.I)
_QUOTE_WRAP_START = re.compile(r"^(?:el|le|il|em|op|am|den|w dniu|on|\d)\b", re.I)


# גבי מנוע (מבקר 538, השלמה ל-803): Outlook מתורגם בלי מייל בשורת «מאת» («От: Studio» / «De : Studio» / «Von: Studio»)
# ⇒ כותרת רק כשהשורה הבאה היא שדה «נשלח/תאריך/אל» מתורגם. «De: nada» בלי שורת שדה אחריה נשמרת.
_OUTLOOK_FROM_BARE = re.compile(
    r"^(?:от|від|de|von|da|van|od|från|fra|lähettäjä|kimden|gönderen|من|发件人|寄件者|差出人)\s*[:：]\s*\S", re.I)
_OUTLOOK_SENT = re.compile(
    r"^(?:отправлено|надіслано|дата|envoy[ée]|gesendet|datum|enviado|fecha|inviato|data|verzonden|odesláno|skickat"
    r"|sendt|lähetetty|gönderildi|tarih|تاريخ\s+الإرسال|التاريخ|发送时间|日期|кому|à|an|para|a|aan|komu|till|til|kime"
    r"|إلى|收件人)\s*[:：]", re.I)


def _outlook_bare_from(s: str, nxt: str) -> bool:
    return bool(_OUTLOOK_FROM_BARE.match(s) and _OUTLOOK_SENT.match(nxt))


def _is_quote_header(s: str) -> bool:
    return bool(s.startswith(">") or _QUOTE_HDR.match(s) or s == "--" or _QUOTE_HDR_TAIL.search(s)
                or _QUOTE_HDR_LOCALE.search(s) or _QUOTE_FROM_LOCALE.match(s) or _QUOTE_SEP_LOCALE.match(s))


# מנהל 803 (מבקר 538 · JJJJJJJJJJJ, החלק הכללי): רשימת כותרות ציטוט לעולם לא שלמה. ההגנה הכללית — משפט בגוף המייל
# הנכנס ש**זהה** (אחרי נרמול רווחים / «>» / תווי כיווניות / רישיות) למשפט ש**אנחנו שלחנו** לאותו לקוח אינו דברי
# הלקוח ⇒ לא מסווג. רק משפטים ארוכים (≥ 20 תווים ו-≥ 3 מילים): «STOP» / «הסר» / «שילמתי» של הלקוח עצמו לעולם לא
# נבלעים. פסקה שלא נמצא בה משפט שלנו נשארת כמות שהיא, תו בתו.
_ECHO_SPLIT = re.compile(r"(?<=[.!?。])\s+|\n")
_ECHO_MIN_CHARS, _ECHO_MIN_WORDS = 20, 3


# מנהל 805 (מבקר 539 · KKKKKKKKKKK): תוכנות דואר שמצטטות כטקסט פשוט (Apple Mail, Outlook, Thunderbird, המרת HTML⇒טקסט)
# עוטפות קישור — «<https://…>», «(https://…)», «[https://…]», «<mailto:…>» ⇒ המשפט שלנו כבר לא היה **זהה** למה
# ששלחנו ⇒ שורות הקישור («אפשר לשלם בקישור: …», «להסרה מתזכורות: …») נשארו בטקסט המסווג ⇒ «תודה רבה» נרשם כהבטחת
# תשלום והתזכורות הושהו. בהשוואה כל קישור, עם העטיפה שלו או בלעדיה, הוא אותו מציין. זה גם סוגר פער שהיה גם בלי
# עטיפה: קישור ההסרה נשמר אצלנו מושחר («…/u/[redacted]») ואצל הלקוח הוא מופיע עם הטוקן האמיתי.
_ECHO_URL = re.compile(r"[<(\[{«\"']*(?:https?://|mailto:)\S+", re.I)


def _echo_norm(s: str) -> str:
    return " ".join(_ECHO_URL.sub(" <url> ", _BIDI.sub("", s)).split()).casefold()


def _echo_segments(text: str) -> list[str]:
    return [seg.strip() for seg in _ECHO_SPLIT.split(text) if seg.strip()]


# גבי backend 25.12 (BACKLOG מנהל 805 ℹ️ (א)+(ב)): שתי צורות ציטוט שעוד לא זוהו, ושהשאירו בטקסט המסווג את שורות
# הקישור שלנו ⇒ «תודה רבה» מעל הציטוט נקרא «איך משלמים» ונרשם כהבטחה + השהיה:
#   (א) קישור ארוך שתוכנת הדואר שברה באמצע («…/u/[redact» ⇠ שורה ⇢ «ed]») ⇒ השבר השני נשאר מילה נוספת;
#   (ב) ציטוט מגרסת ה-HTML / המרת HTML⇒טקסט: הקישור הוא טקסט-עוגן («לחצו כאן», «לתשלום», «click here») או נמחק.
# השוואה «רופפת» למשפטים **שלנו שיש בהם קישור**: בלי הקישור, בלי המשך-קישור צמוד בלי עברית, ובלי טקסט-עוגן. היא חלה
# **רק אחרי** שנמצא בגוף משפט שלנו בהתאמה מלאה (כלומר: אנחנו כבר בתוך הציטוט) — מה שהלקוח/ה כתב/ה מעל הציטוט לא נבלע,
# וגם בלי ציטוט מוכח לא משתנה דבר.
_ECHO_ANCHOR = re.compile(r"(?:(?<=\s)|^)(?:לחצו|לחצי|לחץ|הקישו|click|tap)\s+(?:כאן|here)\b"
                          r"|(?:(?<=\s)|^)(?:כאן|here|לתשלום|pay\s+now|unsubscribe)(?=\s|$)", re.I)
_ECHO_URL_TAIL = re.compile(r"<url>(?:\s+[^\s\u0590-\u05FF]+)?")
_ECHO_LOOSE_MIN_CHARS, _ECHO_LOOSE_MIN_WORDS = 8, 2


def _echo_loose(n: str) -> str:
    n = _ECHO_ANCHOR.sub(" ", _ECHO_URL_TAIL.sub(" ", n))
    return " ".join(n.split()).strip(" :.,;-–—")


def drop_echoed(body: str, sent_bodies) -> str:
    """מסיר מ-`body` משפטים שזהים למשפטים מתוך ההודעות ששלחנו (`sent_bodies`). ראו ההערות למעלה."""
    ours, loose = set(), set()
    for sent in sent_bodies:
        for seg in _echo_segments(str(sent or "").replace("\r\n", "\n")):
            n = _echo_norm(seg)
            if len(n) >= _ECHO_MIN_CHARS and len(n.split()) >= _ECHO_MIN_WORDS:
                ours.add(n)
            if "<url>" in n:
                k = _echo_loose(n)
                if len(k) >= _ECHO_LOOSE_MIN_CHARS and len(k.split()) >= _ECHO_LOOSE_MIN_WORDS:
                    loose.add(k)
    if not ours or not body:
        return body
    parts = re.split(r"(\n[ \t]*\n)", body.replace("\r\n", "\n"))
    # ציטוט שנעטף מחדש (72 תווים) שובר משפט על פני שורות ⇒ משווים על הפסקה המאוחדת
    segmented = [None if not para.strip() else _echo_segments(
        " ".join(re.sub(r"^[>\s]+", "", _BIDI.sub("", ln)) for ln in para.split("\n"))) for para in parts]
    in_quote = False
    out, changed = [], False
    for para, segs in zip(parts, segmented, strict=True):
        if segs is None:
            out.append(para)
            continue
        kept = []
        for seg in segs:
            n = _echo_norm(seg)
            if n in ours:
                in_quote = True
            elif not (in_quote and loose and _echo_loose(n) in loose):
                kept.append(seg)
        if len(kept) == len(segs):
            out.append(para)
            continue
        changed = True
        out.append(" ".join(kept))
    return "".join(out).strip() if changed else body


# critic סבב 124: חתימת הלקוח עצמו נכנסה לסיווג — «שם | עורכת דין», «Name, Attorney at Law», «יעוץ משפטי», הודעת
# סודיות סטנדרטית ⇒ «קיבלתי תודה» סווג legal + השהיה + דחוף. חותכים משורת חתימה/סודיות (לא שורה ראשונה).
_SIG_DISCLAIMER = re.compile(
    r"(?:הודעה|הודעת|מייל|דוא\"?ל|דואר)\s+(?:\S+\s+){0,3}?(?:זו|זה|זאת)\s+(?:\S+\s+){0,4}?(?:חסוי|חסויה|חסויים|סודי|סודית)"
    # גבי מנוע (מבקר 616 · MMMMMMMMMMMMMM): הודעות-סודיות נפוצות באנגלית — «This e-mail message and any attachments are
    # confidential…», «The information in this email is confidential…»
    r"|\b(?:this|the)\s+(?:e-?mail|message|communication|information|transmission)\b[^.!?\n]{0,80}"
    r"\b(?:is|are|may\s+be)\s+(?:strictly\s+)?(?:confidential|privileged)\b"
    r"|\bintended\s+(?:solely|only|exclusively)\s+for\s+the\s+(?:addressee|recipient|use)"
    r"|מיועד\w*\s+(?:\S+\s+){0,2}?לנמען|\bconfidentiality\s+notice\b|\bprivileged\s+and\s+confidential\b"
    r"|\bif\s+you\s+(?:have\s+)?received\s+this\s+(?:e-?mail|message|communication)\s+in\s+error\b"
    # מבקר 552 (BBBBBBBBBBBB): הודעות-סודיות משפטיות סטנדרטיות
    r"|\battorney[\s-]+client\s+(?:privileged?|privilege|communication|relationship)\b"
    r"|\b(?:does\s+not|shall\s+not|nothing\s+in\s+this\s+\S+)\s+(?:\S+\s+){0,2}?constitutes?\s+legal\s+advice\b"
    # מנהל 827 (מבקר 616 MMMMMMMMMMMMMM): הודעות-סודיות אוטומטיות נפוצות שאינן משפטיות — «This e-mail message and any
    # attachments are confidential…», «The information in this email is confidential…», «If you are not the intended
    # recipient…». נשארו בגוף ⇒ שער «משפט שלא זוהה» פתח כרטיס (ולעיתים השהיה) על כל «איך משלמים?».
    r"|\b(?:this|the\s+information\s+(?:contained\s+)?in\s+this)\s+(?:e-?mail|message|communication|transmission)\b"
    r"[^.\n]{0,80}?\b(?:is|are)\s+(?:strictly\s+)?(?:confidential|privileged)\b"
    r"|\bif\s+you\s+are\s+not\s+the\s+intended\s+recipient\b"
    # גבי מנוע (QA 33b · g12): פוטר-סביבה אוטומטי «Please consider the environment before printing this e-mail» /
    # «אנא שקלו את הסביבה לפני הדפסת מייל זה»
    r"|\bconsider\s+the\s+environment\s+before\s+printing\b|\bthink\s+before\s+you\s+print\b"
    r"|(?:חשבו|שקלו|חשוב|שקול)\s+(?:\S+\s+){0,3}?לפני\s+(?:ש(?:את|אתה|אתם)\s+)?(?:הדפסת|מדפיס|מדפיסים|הדפסה)"
    r"|\bintended\s+(?:solely|only)\s+for\s+the\s+(?:addressee|named\s+recipient|use\s+of\s+the)", re.I)
# מבקר 552 (BBBBBBBBBBBB): תואר משפטי **בשורה משלו** מתחת לשורת שם («John Smith\nAttorney at Law», «דנה לוי\nעורכת דין»)
_SIG_TITLE_ALONE = re.compile(
    r"^(?:(?:senior|associate|managing|of)\s+)?(?:attorney(?:[\s-]+at[\s-]+law)?|lawyer|esq\.?|counsel(?:or)?)"
    r"(?:\s*(?:\||,|&|and)\s*(?:notary(?:\s+public)?|mediator|counsel(?:or)?))?\s*$"
    r"|^(?:עוה?[\"״'׳”“„″]?ד|עורכ[^\s-]*[\s-]+דינ?)(?:\s+ו\S+){0,2}(?:\s*(?:\||,)\s*\S+(?:\s+\S+)?)?\s*$", re.I)
_SIG_NAME_LINE = re.compile(r"^[^\W\d_][\w'’.\-״׳\"]*(?:\s+[^\W\d_][\w'’.\-״׳\"]*){0,3}$")
_SIG_TITLE = re.compile(
    # critic סבב 139: גם מקף רגיל עם רווחים («דנה לוי - משרד עורכי דין»)
    r"^[^.!?]{0,40}(?:\||–|\s-\s)\s*(?:עוה?[\"״'׳”“„″]?ד|עורכ[^\s-]*[\s-]+דינ?|משרד\s+עורכי[\s-]+דינ?|י?יעוצ\s+משפטי|יועצ\S*\s+משפטי\S*"
    r"|attorney(?:\s+at\s+law)?|esq\.?|lawyer|counsel(?:or)?|law\s+(?:office|firm))(?:\s+\S+){0,3}\s*$"
    r"|^[^.!?,]{0,40},\s*(?:עוה?[\"״'׳”“„″]?ד|attorney(?:\s+at\s+law)?|esq\.?|counsel(?:or)?)\s*$"
    # critic סבב 139: «דנה לוי, עו״ד ונוטריון/ומגשרת», «לוי ושות׳, עורכי דין», «עו״ד דנה לוי» (תואר לפני השם)
    r"|^[^.!?]{0,40},\s*(?:עוה?[\"״'׳”“„″]?ד|עורכי[\s-]+דינ?|משרד\s+עורכי[\s-]+דינ?)(?:\s+ו\S+){0,2}\s*$"
    r"|^עוה?[\"״'׳”“„″]?ד\s+[^\s\d.!?,]{2,}(?:\s+[^\s\d.!?,]{2,}){0,2}\s*$"
    # critic סבב 140: שורת שם-משרד בלי מפריד («לוי ושות׳ משרד עורכי דין», «Levi & Co. Law Offices»)
    r"|^[^.!?]{0,60}(?:משרד\s+עורכי[\s-]+דינ?|law\s+offices?|law\s+firm|attorneys\s+at\s+law)[^.!?]{0,30}$", re.I)
# מנהל 281: «| עו״ד» בגרשיים עבריים (״, מקלדת טלפון/Word) / ״ חכם לא זוהה ⇒ «קיבלתי תודה» סווג legal
# שורה שיש בה פעולה/שלילה/בעלות היא תוכן, לא חתימה («לא משלם | עורך דין», «עורך הדין שלי»)
_SIG_MINE = re.compile(r"(?<![\w])(?:שלי|שלנו|לא|אני|אתבע|נתבע|תביעה|אשלמ|משלמ\w*|יתקשר|יטפל|יטפלו|פונה|נתראה"
                       r"|בית משפט|בדרכ|אליכמ|לכמ|מעביר|מעבירה|יפנה|ישלח|מכתב|התראה"
                       r"|העברתי|העברנו|פניתי|פנינו|נפנה)(?![\w])"
                       r"|\b(?:my|our|not|will|sue|court|i)\b", re.I)


_SIG_FINALS = str.maketrans("ךםןףץ", "כמנפצ")


def _is_signature_line(s: str) -> bool:
    if _SIG_DISCLAIMER.search(s):
        return True
    s = s.translate(_SIG_FINALS)   # מנהל 280: כל האותיות הסופיות — ה-ך חסר ⇒ «| עורך דין» לא נחתך ⇒ legal
    return len(s) <= 70 and bool(_SIG_TITLE.search(s)) and not _SIG_MINE.search(s)


def _is_title_under_name(s: str, prev: list[str]) -> bool:
    """מבקר 552: שורה שכולה תואר משפטי, ומעליה (השורה הלא-ריקה האחרונה) שורת שם קצרה בלי פועל/בעלות."""
    name = next((_BIDI.sub("", x).strip() for x in reversed(prev) if x.strip()), "")
    t = s.translate(_SIG_FINALS)
    return (bool(name) and len(name) <= 40 and bool(_SIG_NAME_LINE.match(name)) and not _SIG_MINE.search(name)
            and bool(_SIG_TITLE_ALONE.match(t)) and not _SIG_MINE.search(t))


# critic סבב 128: ספק inbound שמעביר HTML (מייל HTML-only) — הציטוט שלנו ב-<blockquote>/«&gt;»/divRplyFwdMsg
# לא הוסר ⇒ «השיבו "פריסה"» מהתזכורת שלנו ⇒ «ok» סווג plan_request. מזהים HTML רק לפי תגים מוכרים.
# critic סבב 129: תג אמיתי = שם-תג ואחריו מיד «>» / «/>» או מאפיין (x=) — אחרת «אם a<b אז b>a» זוהה כ-HTML
# והטקסט שבין «<b» ל-«>» נמחק.
# מבקר 553 (CCCCCCCCCCCC): גם strong/em/u/center/h1-6/ul/ol/li/td/tr/a/img/section… וישויות מספריות (&#39; &#x2019;)
# ו-&rsquo;/&apos;/… — אחרת «<strong>don&#39;t contact me</strong>» סווג גולמי ⇒ ההסרה נבלעה.
_HTML_HINT = re.compile(r"</?\s*(?:br|div|p|blockquote|html|body|span|b|i|u|s|em|strong|small|big|sub|sup|hr|table"
                        r"|thead|tbody|tr|td|th|font|center|h[1-6]|ul|ol|li|dl|dt|dd|a|img|section|article|header"
                        r"|footer|pre|code|tt|mark|del|ins|strike|label|meta|title|head|o:p)(?:\s*/?>|\s+[a-z:-]+\s*=)"
                        r"|&(?:gt|lt|amp|quot|nbsp|apos|[lr][sd]quo|[sl]aquo|[nm]dash|hellip|shy|zwn?j|lrm|rlm"
                        r"|#\d{1,7}|#x[0-9a-f]{1,6});", re.I)
_HTML_QUOTE_START = re.compile(
    r"<blockquote\b|<div[^>]*\bclass=[\"']?[^\"'>]*\b(?:gmail_quote|yahoo_quoted|moz-cite-prefix)\b"
    r"|<div[^>]*\bid=[\"']?(?:divRplyFwdMsg|appendonsend|mail-editor-reference-message-container)\b"
    r"|<hr\b[^>]*>\s*(?=<div[^>]*\bid=[\"']?divRplyFwdMsg)", re.I)


def _is_device_signature_line(s: str, out: list[str]) -> bool:
    """מנהל 827 (מבקר 616): שורה שהיא **רק** חתימת מכשיר / תוכנת דואר («Sent from my iPhone», «נשלח מה-Galaxy שלי»,
    «Get Outlook for Android») ואינה השורה הראשונה. השורה מדולגת — לא חותכים את מה שאחריה. אותם כללים של מנהל 700/702
    (conversation): שורה עם תוכן («Sent from abroad: how can I pay?») אינה חתימה."""
    if not s or not any(o.strip() for o in out):
        return False
    from .conversation import _ANY_LETTER, _DEVICE_SIG, _is_device_sig_en

    if _is_device_sig_en(s):
        return True
    rest, n = _DEVICE_SIG.subn(" ", s)
    return n == 1 and not _ANY_LETTER.search(rest) and not re.search(r"[?!:,;]", rest)


def _html_to_text(t: str) -> str:
    import html as _html
    m = _HTML_QUOTE_START.search(t)
    if m:
        t = t[:m.start()]
    t = re.sub(r"(?is)<(?:script|style|head)\b.*?</(?:script|style|head)\s*>", " ", t)
    t = re.sub(r"(?i)<\s*br\s*/?\s*>|</\s*(?:div|p|li|tr|h\d)\s*>|<\s*hr\b[^>]*>", "\n", t)
    t = re.sub(r"<[^>]*>", "", t)
    return _html.unescape(t).replace("\xa0", " ")


# לולאת גבי מנוע 17.11 (המשך לסבב 128): לקוח שעונה **מתחת** לציטוט (bottom-posting — נפוץ בטלפונים ובמייל
# «מסורתי») ⇒ החיתוך בראש הציטוט השאיר גוף ריק ⇒ «הסר אותי» שנכתב מתחת ל-«> התזכורת שלנו» / ל-<blockquote> נבלע
# בשקט (ignored). גיבוי — רק כשהחיתוך הרגיל ריק: הטקסט שמחוץ לציטוט **המסומן** (שורות «>» / <blockquote>).
# מקור לא מסומן (Outlook: «From:», «-----Original Message-----», divRplyFwdMsg) ⇒ אין גיבוי: מה שאחריו הוא
# ההודעה שלנו בלי סימון (כולל שורת ההסרה), ואסור לסווג אותה כאילו הלקוח כתב.
_UNMARKED_ORIGINAL = re.compile(r"^(?:-{2,}\s*original message|-{2,}\s*הודעה מקורית|from:\s|מאת:\s)", re.I)
_HTML_UNMARKED = re.compile(
    r"<div[^>]*\bid=[\"']?(?:divRplyFwdMsg|appendonsend|mail-editor-reference-message-container)\b", re.I)


def _below_quote(text: str) -> str:
    if _HTML_HINT.search(text):
        if _HTML_UNMARKED.search(text):
            return ""
        import html as _html
        t = re.sub(r"(?is)<blockquote\b.*?</blockquote\s*>", "\n", text)
        t = re.sub(r"(?is)<(?:script|style|head)\b.*?</(?:script|style|head)\s*>", " ", t)
        t = re.sub(r"(?i)<\s*br\s*/?\s*>|</\s*(?:div|p|li|tr|h\d)\s*>|<\s*hr\b[^>]*>", "\n", t)
        text = _html.unescape(re.sub(r"<[^>]*>", "", t)).replace("\xa0", " ")
    out: list[str] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        s = _BIDI.sub("", line).strip()
        if _UNMARKED_ORIGINAL.match(s) or s == "--":
            break
        if s.startswith(">") or _is_quote_header(s) or _is_device_signature_line(s, out):
            continue
        if s and any(o.strip() for o in out) and (_is_signature_line(s) or _is_title_under_name(s, out)):
            break
        out.append(line)
    return "\n".join(out).strip()


def strip_reply(text: str) -> str:
    """רק מה שהלקוח כתב: בלי הציטוט של ההודעה שלנו ובלי חתימת '-- '."""
    top = _strip_top(text or "")
    return top or _below_quote(text or "")


# גבי מנוע (QA 32 · q32-a-noheader-okthanks): ציטוט תזכורת **בלי כותרת** («ok thanks» ומתחת, אחרי שורה ריקה, כל
# גוף התזכורת שלנו) — הסיווג קרא את «Reply STOP to opt out» מהציטוט והוציא את הלקוח לצמיתות. פסקה מאוחרת (לא
# הראשונה) שיש בה גם קישור וגם הפוטר-להסרה של התזכורת = ציטוט שלנו ⇒ נחתך ממנה והלאה. פסקה בלי קישור («STOP»
# שהלקוח כתב בעצמו) נשארת.
_REMINDER_URL = re.compile(r"https?://\S+", re.I)
_REMINDER_FOOTER = re.compile(
    r"\breply\s+stop\b|\bto\s+opt\s+out\b|\bopt\s+out\s*:|\bunsubscribe\b|להסרה\s+(?:השיבו|מתזכורות|שלחו|הקישו)"
    r"|השיבו\s+(?:הסר|STOP)\b", re.I)


# גבי מנוע (QA 33b · g7/g8): בלוק-חתימה שמתחיל בשורת-ברכת-סיום **לבדה** («בברכה,» / «תודה,» / «Best,» /
# «Regards,») ואחריה שם/טלפון/תפקיד ⇒ «איך משלמים?» ממייל עם חתימה רב-שורתית פתח כרטיס בגלל «מנהלת חשבונות | אלפא
# בע"מ». השורה חייבת להיות ברכה בלבד (לא «תודה, אשלם מחר»), ואחריה לפחות שורה אחת; שורות-תוכן שבהמשך נשמרות דרך
# _protective_tail (כמו בחתימה מזוהה).
_SIGN_OFF = re.compile(
    r"^(?:בברכה|בברכת\s+\S+|ברכה|תודה(?:\s+רבה)?|בתודה(?:\s+מראש)?|בכבוד\s+רב|בהוקרה|שלך|שלכם|להתראות|"
    r"best(?:\s+regards)?|kind\s+regards|regards|thanks|thank\s+you|many\s+thanks|cheers|sincerely|yours(?:\s+truly)?)"
    r"\s*[,.!]?$", re.I)


def _sign_off_block(lines: list[str], i: int) -> bool:
    s = _BIDI.sub("", lines[i]).strip()
    if not _SIGN_OFF.match(s):
        return False
    rest = [_BIDI.sub("", x).strip() for x in lines[i + 1:]]
    rest = [x for x in rest[:next((k for k, x in enumerate(rest) if _is_quote_header(x)), len(rest))] if x]
    return 1 <= len(rest) <= 6 and all(len(x) <= 70 and "?" not in x for x in rest)


def _quoted_reminder_para(lines: list[str], i: int) -> bool:
    if i == 0 or _BIDI.sub("", lines[i - 1]).strip():
        return False   # רק תחילת-פסקה
    para = []
    for line in lines[i:]:
        s = _BIDI.sub("", line).strip()
        if not s:
            break
        para.append(s)
    txt = " ".join(para)
    return bool(_REMINDER_URL.search(txt) and _REMINDER_FOOTER.search(txt))


def _strip_top(text: str) -> str:
    out = []
    if _HTML_HINT.search(text):
        text = _html_to_text(text)
    lines = text.replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        s = _BIDI.sub("", line).strip()
        nxt = _BIDI.sub("", lines[i + 1]).strip() if i + 1 < len(lines) else ""
        wrapped = bool(s and nxt and re.match(r"^(?:on\s|בתאריך\s|ב-?\d)", s, re.I)
                       and _QUOTE_HDR_TAIL.search(s + " " + nxt))   # כותרת שנשברה לשתי שורות
        if not wrapped and s and nxt and len(nxt) <= 80 and _QUOTE_WRAP_START.match(s):   # מנהל 802: כותרת זרה שבורה
            wrapped = bool(_QUOTE_HDR_LOCALE.match(s + " " + nxt) and not _QUOTE_HDR_LOCALE.search(s))
        if _is_quote_header(s) or wrapped or _outlook_bare_from(s, nxt):
            break
        if _is_device_signature_line(s, out):   # מנהל 827 (מבקר 616)
            continue
        if s and any(o.strip() for o in out) and _quoted_reminder_para(lines, i):
            break
        if s and any(o.strip() for o in out) and _sign_off_block(lines, i):
            out.extend(_protective_tail(lines[i + 1:]))
            break
        if s and any(o.strip() for o in out) and (_is_signature_line(s) or _is_title_under_name(s, out)):   # 124/552
            out.extend(_protective_tail(lines[i + 1:]))
            break
        out.append(line)
    return "\n".join(out).strip()


def _protective_tail(rest: list[str]) -> list[str]:
    """לולאה 18.11 (המשך לסבבים 124/139): אחרי חתימה מזוהה («עו״ד דנה כהן») נחתך הכול — גם «אל תשלחו יותר
    הודעות» / «I'm only 15» שנכתבו **אחרי** החתימה (נ.ב.). שאר השורות (עד הציטוט) נשמרות רק אם יש בהן כוונה
    מגינה; שורות חתימה/סודיות/פרטי קשר עצמן נשארות מחוץ לסיווג (ההכרעה של 124/139 נשמרת)."""
    from .conversation import _FLOOR_INTENTS, Intent, detect

    tail: list[str] = []
    for line in rest:
        s = _BIDI.sub("", line).strip()
        if _is_quote_header(s):
            break
        if s and not _is_signature_line(s):
            tail.append(line)
    text = "\n".join(tail).strip()
    # בלי LEGAL: שורות החתימה («משרד עורכי דין…», «ושות׳») הן בדיוק מקור ה-legal-שווא שסבבים 124/139 סגרו.
    # critic סבב 140: LEGAL כן — כשבשורה יש פועל/בעלות («נ.ב. אני פונה לעורך דין», «העו״ד שלי יתקשר»)
    found = set(detect(text)) if text else set()
    legal_threat = Intent.LEGAL in found and any(_SIG_MINE.search(x.translate(_SIG_FINALS)) for x in tail)
    return tail if text and (found & (set(_FLOOR_INTENTS) - {Intent.LEGAL}) or legal_threat) else []


# הכרעת ראש צוות (8.12): בהודעות לבעל העסק ובממשק אין שמות ספקים — רק «ספק ה-SMS» / «ערוץ הגיבוי».
# שמות הספקים נשארים ביומן הפנימי בלבד (audit: `internal_error`).
SMS_PRIMARY_LABEL = "ספק ה-SMS"
SMS_BACKUP_LABEL = "ערוץ הגיבוי"
_PROVIDER_NAME_RX = re.compile(r"(?i)(?<![\w\d])(?:019(?:\s*sms)?|inforu(?:\s*sms)?|אינפורו)(?![\w\d])")


def owner_safe(text: str) -> str:
    """טקסט שיוצא לבעל העסק (כרטיס/מייל/ממשק) ⇒ בלי שמות ספקי SMS. «019: HTTP 503» ⇒ «ספק ה-SMS: HTTP 503».
    ספרות של מספר טלפון (0191234…) לא נגעות — רק «019» כמילה עצמאית."""
    return _PROVIDER_NAME_RX.sub(SMS_PRIMARY_LABEL, text or "")


# גבי עיצוב 9.12 (Grok): כרטיסים שנשמרו במאגר **לפני** 03d3a268 נושאים את הנוסח הישן — «שני ספקי ה-SMS (019 והגיבוי
# InforU) נכשלים … כשהספקים יחזרו». עד היום כל לקוח (/app, /ui) החזיק טבלת ניקוי משלו ⇒ השמות ישבו בקוד הממשק.
# עכשיו הניקוי בקריאה, בשרת, פעם אחת: הנוסח הישן ⇒ הנוסח של היום, ואחריו owner_safe לכל שם שנשאר.
_LEGACY_OWNER_WORDING = (
    (re.compile(r"שני ספקי ה-SMS\s*\([^)]*\)\s*נכשלים"), "ספק ה-SMS וגם ערוץ הגיבוי נכשלים"),
    (re.compile(r"כשהספקים\s+יחזרו"), "כשהשירות יחזור"),
)


def owner_safe_card(body: str) -> str:
    """גוף כרטיס מערכת כפי שמוצג לבעל העסק (/owner/inbox): נוסח ישן מיושר + בלי שמות ספקי SMS."""
    for rx, to in _LEGACY_OWNER_WORDING:
        body = rx.sub(to, body or "")
    return owner_safe(body)


def internal_error(e: BaseException) -> str:
    """הנוסח ליומן הפנימי — עם שמות הספקים (כשיש), לאבחון."""
    return getattr(e, "internal_detail", "") or str(e)


def _attempts_text(rep: Any, *, internal: bool = False) -> str:
    """מבקר 297ℹ️: הכרטיס לבעל העסק הציג dump גולמי של מבנה Python («[{'provider': '019', …»).
    עכשיו: «ספק ה-SMS (SMS): הודעה ארוכה מדי…; ערוץ הגיבוי (SMS): …» — תפקיד, ערוץ והסיבה בלבד.
    internal=True ⇒ עם שמות הספקים (ליומן הפנימי בלבד)."""
    parts = []
    sms_seen = 0
    for a in rep.attempts:
        why = (a.error or "").strip() or "לא התקבל אישור מהספק"
        if internal:
            who = a.provider
        elif a.channel == "sms":
            who = SMS_PRIMARY_LABEL if sms_seen == 0 else SMS_BACKUP_LABEL
            sms_seen += 1
            why = owner_safe(re.sub(rf"^\s*{re.escape(a.provider)}\s*:\s*", "", why, flags=re.I))
        else:
            who = "ספק המייל"
            why = owner_safe(re.sub(rf"^\s*{re.escape(a.provider)}\s*:\s*", "", why, flags=re.I))
        parts.append(f"{who} ({a.channel.upper() if a.channel == 'sms' else 'מייל'}): {why}")
    return "; ".join(parts) or "לא הוגדר ספק לערוץ הזה"
