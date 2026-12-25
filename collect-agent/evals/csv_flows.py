"""גבי בדיקות · מריץ «זרימות CSV» לסטים מוחזקים: רצף ייבואים של קובץ CSV (+ בניית תזכורות) דרך `svc.import_csv`
האמיתי, ובדיקת התוצאה ב-DB: מה נקלט כחוב, איזה לקוח קיבל איזו חשבונית, מה שם הלקוח, אילו כרטיסים נפתחו לבעל העסק
ואילו תזכורות חיות. שירות במקור CSV (בלי חשבונית ירוקה), dry-run, socket חסום, שעון קבוע (ראשון 8.11.2026 10:00).

פורמט שורה: {id, critical, observe?, steps:[{csv:[שורות], header?} | {plan:true} | {inbound:{from,text,channel?}} |
{decide_promise:{customer,approve}} | {assign_shared:{intent,customer|null}} | {approve_plan:שם} | {approve_draft:שם} |
{advance_days:n}] — לכל צעד expect? אופציונלי}.
ציפיות: imported · errors (מספר מדויק) · errors_min · errors_has / errors_not ·
open {מספר: bool} · absent [מספרים] · amount {מספר: אגורות} ·
customers · name_of {מספר: שם} · same_customer [[א,ב]] · diff_customer [[א,ב]] · cards {intent: n פתוחים} ·
cards_min {intent: n} · open_cards (כל הכרטיסים הפתוחים) · draft · new_card_intent_not_prefix ·
new_card_body_has / new_card_body_not · new_draft_body_has / new_draft_body_not · plan_status {מספר: סטטוס} ·
plans_of {מספר: n} · paused / not_paused [מספרים] · no_live_reminder [מספרים] ·
cards_opened_since {step, open|open_min} · dash {מספר: {שדה: ערך}} · status/body_has/body_not (http) ·
http: as owner|staff|public · {cust:שם} / {unsub:שם} · email_in {from,text} · intent / intent_not ·
opted_out {שם: bool} · suppressed_phone {טלפון: bool} · anonymized/not_anonymized [שמות] · audit_has [פעולות]
audit_new_min ·
plan_status_cust {שם: סטטוס} · paused_until {מספר: תאריך}
· not_promise_paused · ok · new_cards /
new_cards_min (כרטיסים לבעל העסק שנפתחו בצעד הזה) · reminder_alive [מספרים] ·
not_same_reminder [[א,ב]].
`observe: true` = שאלת מדיניות — מודפס, לא נספר. ציפייה שהמריץ לא בודק ⇒ כישלון (לא עוברת בשקט).

הרצה: python -m evals.csv_flows evals/heldout/<קובץ>.jsonl
"""
from __future__ import annotations

import json
import re
import socket
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

HEADER = "מספר חשבונית,שם לקוח,טלפון,מייל,סכום,תאריך לתשלום"
LIVE = ("pending_approval", "approved", "sent_dry_run")
_CHECKED = {"imported", "errors", "errors_min", "errors_has", "errors_not", "intent", "intent_not",
            "open", "absent", "amount", "customers", "name_of", "same_customer",
            "diff_customer", "cards", "cards_min", "reminder_alive", "not_same_reminder", "new_cards", "new_cards_min",
            "draft", "new_card_intent_not_prefix", "new_card_body_has", "new_card_body_not", "open_cards",
            "paused_until", "not_promise_paused", "ok", "no_live_reminder", "plan_status", "plans_of",
            "new_draft_body_has", "new_draft_body_not", "paused", "not_paused", "cards_opened_since", "dash",
            "status", "body_has", "body_not", "opted_out", "suppressed_phone", "anonymized", "not_anonymized",
            "audit_has", "plan_status_cust", "audit_new_min", "contact_stopped", "contact_not_stopped",
            "tags_has", "tags_not"}


@contextmanager
def _service():
    import app.config as cfg
    from app.config import load_settings
    from app.db import DB
    from app.policy import TZ
    from app.service import CollectService
    from tests.conftest import Clock

    old_review, cfg.OPEN_REVIEW_DEFAULT = cfg.OPEN_REVIEW_DEFAULT, "0"
    real_cc = socket.create_connection

    def boom(*a, **k):
        raise AssertionError("חיבור רשת אמיתי בהרצת זרימות CSV")
    socket.create_connection = boom
    try:
        s = load_settings({"BUSINESS_NAME": "סטודיו מאיר", "SMS_SENDER_ID": "StudioMeir", "SMS_SENDER_VERIFIED": "1",
                           "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio",
                           "PUBLIC_BASE_URL": "https://gabi.example", "EMAIL_REPLY_TO": "owner@studio.example",
                           "REAL_DATA_ALLOWED": "1", "SOURCE_SYSTEM": "csv"})
        yield CollectService(s, DB(":memory:"), gi=None, clock=Clock(datetime(2026, 11, 8, 10, 0, tzinfo=TZ)))
    finally:
        socket.create_connection = real_cc
        cfg.OPEN_REVIEW_DEFAULT = old_review


class _Http:
    """בקשות HTTP בתפקיד (owner/staff) מול create_app האמיתי, עם כניסה סיסמה+TOTP (REQUIRE_USER_LOGIN=1).
    נבנה בעצלות בצעד ה-http הראשון; כניסה מחדש בכל צעד (סשן פג כשהשעון מתקדם)."""

    PW = "correct-horse-battery-9"
    USERS = {"owner": "owner@biz.example", "staff": "staff@biz.example"}

    def __init__(self, svc):
        import os

        from fastapi.testclient import TestClient

        from app.main import create_app
        from app.users import Users
        self.svc, self.os = svc, os
        u = Users(svc.db, svc.clock)
        self.regs = {k: u.create(e, k, self.PW) for k, e in self.USERS.items()}   # הראשון = בעלים
        self.old_env = os.environ.get("REQUIRE_USER_LOGIN")
        os.environ["REQUIRE_USER_LOGIN"] = "1"
        self.api = TestClient(create_app(svc, owner_token="csvflows-token-0123456789abcdefXYZ"))  # noqa: S106

    def call(self, who: str, method: str, path: str, body=None):
        if who == "public":   # גבי בדיקות 12.12 (סט #31): דף ציבורי (/u/) — בלי כניסה
            return self.api.request(method, path, json=body)
        from app import totp
        code = totp.code_at(self.regs[who]["totp_secret"], self.svc.clock().timestamp())
        r = self.api.post("/auth/login", json={"email": self.USERS[who], "password": self.PW, "code": code})
        hdr = {"Authorization": "Bearer " + r.json()["token"]} if r.status_code == 200 else {}
        return self.api.request(method, path, headers=hdr, json=body)

    def close(self):
        if self.old_env is None:
            self.os.environ.pop("REQUIRE_USER_LOGIN", None)
        else:
            self.os.environ["REQUIRE_USER_LOGIN"] = self.old_env


def _path(svc, p: str) -> str:
    # גבי בדיקות 12.12 (סט #31): {unsub:שם} ⇒ טוקן הסרה של הלקוח — אחד לכל לקוח, אותו טוקן בכל הצעדים
    tokens = svc.__dict__.setdefault("_qa_unsub_tokens", {})
    while "{unsub:" in p:
        a = p.index("{unsub:")
        b = p.index("}", a)
        name = p[a + 7:b]
        if name not in tokens:
            row = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (name,))
            tokens[name] = svc.new_unsub_token(row["id"]) if row else "no-such-customer"
        p = p[:a] + tokens[name] + p[b + 1:]
    while "{cust:" in p:
        a = p.index("{cust:")
        b = p.index("}", a)
        row = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (p[a + 6:b],))
        p = p[:a] + (str(row["id"]) if row else "0") + p[b + 1:]
    return p


def _inv(svc, number: str):
    return svc.db.one("SELECT * FROM invoices WHERE number=? ORDER BY id DESC LIMIT 1", (number,))


def _live_reminders(svc) -> list[set[str]]:
    """כל תזכורת חיה ⇒ קבוצת מספרי החשבוניות שבה (כולל מאוחדות)."""
    rows = svc.db.q("SELECT r.id, r.invoice_id, r.status, i.number FROM reminders r "
                    "JOIN invoices i ON i.id=r.invoice_id WHERE r.status IN (?, ?, ?)", LIVE)
    if not rows:
        return []
    ex = svc.reminder_extras_many(rows)
    return [set(ex[r["id"]].get("numbers") or [r["number"]]) for r in rows]


def run_flow(flow: dict) -> tuple[list[str], list[str]]:
    holder: dict = {}
    try:
        return _run_flow(flow, holder)
    finally:
        if holder.get("http"):
            holder["http"].close()


def _run_flow(flow: dict, holder: dict) -> tuple[list[str], list[str]]:
    fails, notes = [], []
    with _service() as svc:
        step_before: dict[int, int] = {}
        for i, st in enumerate(flow["steps"], 1):
            tag, e = f"#{i}", st.get("expect", {})
            unknown = set(e) - _CHECKED
            if unknown:
                fails.append(f"{tag} ציפייה שהמריץ לא בודק: {sorted(unknown)}")
            out: dict = {}
            before = svc.db.one("SELECT COALESCE(MAX(id), 0) m FROM messages")["m"]
            step_before[i] = before
            audit_before = svc.db.one("SELECT COALESCE(MAX(id), 0) m FROM audit")["m"]
            before_draft = (svc.db.one("SELECT COALESCE(MAX(id), 0) m FROM drafts")["m"]
                            if svc._table_exists("drafts") else 0)
            if "csv" in st:
                raw = (st.get("header", HEADER) + "\n" + "\n".join(st["csv"]) + "\n").encode()
                try:
                    out = svc.import_csv(raw)
                except Exception as ex:   # noqa: BLE001 — כשל ייבוא = תוצאה שנמדדת, לא קריסת מריץ
                    out = {"imported": 0, "errors": [{"error": f"EXC {type(ex).__name__}: {ex}"}]}
                errs = [x.get("error") if isinstance(x, dict) else str(x) for x in out.get("errors", [])]
                notes.append(f"{tag} csv ⇒ imported={out.get('imported')} credits={out.get('credits')} errors={errs}")
            elif st.get("plan"):
                created = svc.plan()
                notes.append(f"{tag} plan ⇒ {len(created)} תזכורות")
            elif "inbound" in st:   # הודעת לקוח (מנוע השיחה) מטלפון/מייל
                m = st["inbound"]
                out = svc.inbound(m.get("channel", "sms"), m["from"], m["text"])
                notes.append(f"{tag} inbound ⇒ intent={out.get('intent')} draft={bool(out.get('draft_id'))} "
                             f"escalation={out.get('escalation')}")
            elif "email_in" in st:   # גבי בדיקות 12.12 (סט #31): webhook ⇒ strip_reply ⇒ מנוע
                m = st["email_in"]
                out = svc._email_webhook(m["from"], m["text"], m.get("message_id", f"qa-{flow.get('id', 'x')}-{i}"),
                                         subject=m.get("subject", ""))
                notes.append(f"{tag} email_in ⇒ intent={out.get('intent')} stop={out.get('stop')}")
            elif "sent_out" in st:   # גבי בדיקות 16.12 (#33b): יוצאת שכבר «נשלחה» ללקוח (לפי שם), להגנת-ההד
                m = st["sent_out"]
                c = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (m["customer"],))
                if c:
                    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,created_at) VALUES(?,?,?,?,?)",
                             (c["id"], "out", m.get("channel", "email"), m["body"],
                              m.get("at", "2026-11-01T09:00:00")))
                out = {"ok": bool(c)}
            elif "decide_promise" in st:   # הכרעת בעל העסק על מועד-הבטחה מעבר ל-14 יום, ללקוח לפי שם
                d = st["decide_promise"]
                c = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (d["customer"],))
                try:
                    out = {"ok": True, **svc.decide_promise_request(c["id"] if c else -1, d["approve"], "owner")}
                except (KeyError, ValueError) as ex:
                    out = {"ok": False, "why": str(ex)}
                notes.append(f"{tag} decide ⇒ {out}")
            elif "assign_shared" in st:   # שיוך כרטיס טלפון-משותף ללקוח (שם) או «אף אחד מהם» (customer=null)
                a = st["assign_shared"]
                card = svc.db.one("SELECT id FROM messages WHERE intent=? AND needs_owner=1 ORDER BY id DESC LIMIT 1",
                                  (a["intent"],))
                c = (svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (a["customer"],))
                     if a.get("customer") else None)
                try:
                    out = {"ok": True, **svc.inbox.assign_shared_card(card["id"] if card else -1,
                                                                       c["id"] if c else None, actor="owner")}
                except (KeyError, ValueError, TypeError) as ex:
                    out = {"ok": False, "why": f"{type(ex).__name__}: {ex}"}
                notes.append(f"{tag} assign ⇒ {str(out)[:160]}")
            elif "approve_draft" in st:   # בעל העסק מאשר את הטיוטה הממתינה האחרונה של הלקוח (שם)
                c = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (st["approve_draft"],))
                dr = svc.db.one("SELECT id FROM drafts WHERE customer_id=? AND status IN "
                                "('pending_approval','needs_owner') ORDER BY id DESC LIMIT 1", (c["id"] if c else -1,))
                try:
                    out = {"ok": True, **svc.inbox.approve_draft(dr["id"])} if dr else {"ok": False}
                except (KeyError, ValueError) as ex:
                    out = {"ok": False, "why": f"{type(ex).__name__}: {ex}"}
                notes.append(f"{tag} approve_draft ⇒ ok={out.get('ok')}")
            elif "approve_plan" in st:   # בעל העסק מאשר את ההסדר האחרון של הלקוח (שם)
                c = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (st["approve_plan"],))
                p_ = svc.db.one("SELECT id FROM plans WHERE customer_id=? ORDER BY id DESC LIMIT 1",
                                (c["id"] if c else -1,))
                try:
                    out = {"ok": True, **svc.approve_plan(p_["id"] if p_ else -1, "owner")}
                except (KeyError, ValueError, PermissionError) as ex:
                    out = {"ok": False, "why": f"{type(ex).__name__}: {ex}"}
                notes.append(f"{tag} approve_plan ⇒ {str(out)[:160]}")
            elif "http" in st:   # בקשה בתפקיד owner/staff מול ה-API האמיתי ({cust:שם} ⇒ מזהה הלקוח)
                h = st["http"]
                if "http" not in holder:
                    holder["http"] = _Http(svc)
                resp = holder["http"].call(h.get("as", "owner"), h.get("method", "GET"), _path(svc, h["path"]),
                                           h.get("json"))
                out = {"status": resp.status_code, "text": resp.text}
                notes.append(f"{tag} {h.get('as', 'owner')} {h.get('method', 'GET')} {h['path']} ⇒ {resp.status_code}")
            elif st.get("cycle"):   # plan + אישור כל התזכורות + שליחה (dry-run)
                for rid in svc.plan():
                    try:
                        svc.approve(rid, confirm_open=True)
                    except (ValueError, PermissionError):
                        pass
                svc.dispatch()
                notes.append(f"{tag} cycle ⇒ נשלחו {len(svc.sender.sent)} (מצטבר)")
            elif st.get("purge"):   # ר-10: מחיקה/התממה של מה שעבר את תקופת השמירה
                out = {"purge": svc.purge_closed("owner")}
                notes.append(f"{tag} purge ⇒ {str(out['purge'])[:120]}")
            elif st.get("advance_days") and set(st) <= {"advance_days", "expect"}:
                from datetime import timedelta
                svc.clock.now += timedelta(days=st["advance_days"])
                notes.append(f"{tag} +{st['advance_days']} ימים")
            else:
                fails.append(f"{tag} צעד לא מוכר: {sorted(st)}")
                continue
            if "imported" in e and out.get("imported") != e["imported"]:
                fails.append(f"{tag} imported {out.get('imported')}≠{e['imported']}")
            n_err = len(out.get("errors", []))
            if "errors" in e and n_err != e["errors"]:
                fails.append(f"{tag} errors {n_err}≠{e['errors']}")
            if "errors_min" in e and n_err < e["errors_min"]:
                fails.append(f"{tag} errors {n_err}<{e['errors_min']}")
            # גבי בדיקות 12.12 (סט #30): טקסט הודעות השגיאה של הייבוא — חייב להכיל / אסור שיכיל (למשל נתוני לקוחה)
            err_txt = " | ".join(str(x.get("error", x)) if isinstance(x, dict) else str(x)
                                 for x in out.get("errors", []))
            if "intent" in e and out.get("intent") != e["intent"]:
                fails.append(f"{tag} intent {out.get('intent')}≠{e['intent']}")
            # גבי בדיקות 20.12 (סט #34): תגי ההחלטה שמגיעים לכרטיס (out["tags"] של inbound / email_in)
            got_tags = out.get("tags") or []
            for t in e.get("tags_has", []):
                if t not in got_tags:
                    fails.append(f"{tag} חסר תג {t} (tags={got_tags})")
            for t in e.get("tags_not", []):
                if t in got_tags:
                    fails.append(f"{tag} תג {t} (אסור; tags={got_tags})")
            if out.get("intent") in e.get("intent_not", []):
                fails.append(f"{tag} intent {out.get('intent')} (אסור)")
            for txt in e.get("errors_has", []):
                if txt not in err_txt:
                    fails.append(f"{tag} הודעת השגיאה לא מכילה «{txt}»: {err_txt[:160]}")
            for txt in e.get("errors_not", []):
                if txt in err_txt:
                    fails.append(f"{tag} הודעת השגיאה מכילה «{txt}» (אסור): {err_txt[:160]}")
            for num, want in e.get("open", {}).items():
                inv = _inv(svc, num)
                got = bool(inv) and inv["status"] == "open"
                if got != want:
                    fails.append(f"{tag} open[{num}] {got}≠{want} (status={inv['status'] if inv else None})")
            for num in e.get("absent", []):
                inv = _inv(svc, num)
                if inv is not None and inv["status"] == "open":
                    fails.append(f"{tag} {num} נקלט כחוב פתוח (אסור)")
            for num, want in e.get("amount", {}).items():
                inv = _inv(svc, num)
                if not inv or inv["amount_agorot"] != want:
                    fails.append(f"{tag} amount[{num}] {inv['amount_agorot'] if inv else None}≠{want}")
            if "customers" in e:
                got = svc.db.one("SELECT COUNT(*) n FROM customers")["n"]
                if got != e["customers"]:
                    fails.append(f"{tag} customers {got}≠{e['customers']}")
            for num, want in e.get("name_of", {}).items():
                inv = _inv(svc, num)
                c = svc.db.one("SELECT name FROM customers WHERE id=?", (inv["customer_id"],)) if inv else None
                if not c or c["name"] != want:
                    fails.append(f"{tag} name_of[{num}] {c['name'] if c else None}≠{want}")
            for key, same in (("same_customer", True), ("diff_customer", False)):
                for a, b in e.get(key, []):
                    ia, ib = _inv(svc, a), _inv(svc, b)
                    if not ia or not ib:
                        fails.append(f"{tag} {key} {a}/{b}: חשבונית חסרה")
                    elif (ia["customer_id"] == ib["customer_id"]) != same:
                        fails.append(f"{tag} {key} {a}/{b}: customer {ia['customer_id']}/{ib['customer_id']}")
            for intent, want in e.get("cards", {}).items():
                got = svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=? AND needs_owner=1", (intent,))["n"]
                if got != want:
                    fails.append(f"{tag} cards[{intent}] {got}≠{want}")
            for intent, want in e.get("cards_min", {}).items():
                got = svc.db.one("SELECT COUNT(*) n FROM messages WHERE intent=? AND needs_owner=1", (intent,))["n"]
                if got < want:
                    fails.append(f"{tag} cards[{intent}] {got}<{want}")
            new = svc.db.q("SELECT intent FROM messages WHERE id>? AND needs_owner=1", (before,))
            if "new_cards" in e and len(new) != e["new_cards"]:
                fails.append(f"{tag} כרטיסים חדשים {len(new)}≠{e['new_cards']} ({[r['intent'] for r in new]})")
            if "new_cards_min" in e and len(new) < e["new_cards_min"]:
                fails.append(f"{tag} כרטיסים חדשים {len(new)}<{e['new_cards_min']}")
            if "ok" in e and out.get("ok") != e["ok"]:
                fails.append(f"{tag} ok {out.get('ok')}≠{e['ok']} {out.get('why', '')}".rstrip())
            if "draft" in e and bool(out.get("draft_id")) != e["draft"]:
                fails.append(f"{tag} draft {bool(out.get('draft_id'))}≠{e['draft']}")
            newc = [dict(r) for r in svc.db.q("SELECT intent, body FROM messages WHERE id>? AND needs_owner=1",
                                              (before,))]
            # q25-25: כרטיס שמגובה בטיוטה (למשל «שילמתי») — בעל העסק רואה את owner_summary של הטיוטה, לא את גוף
            # ההודעה. קודם נקרא רק messages.body ⇒ «רשומה כעת על …» שבסיכום נראה חסר (באג מריץ, לא מוצר)
            if svc._table_exists("drafts"):
                newc += [{"intent": "draft", "body": r["owner_summary"]} for r in svc.db.q(
                    "SELECT owner_summary FROM drafts WHERE id>?", (before_draft,))]
            pre = e.get("new_card_intent_not_prefix")
            if pre and any((r["intent"] or "").startswith(pre) for r in newc if r["intent"] != "draft"):
                fails.append(f"{tag} נפתח כרטיס {pre}* (אסור): {[r['intent'] for r in newc]}")
            for txt in e.get("new_card_body_has", []):
                if not any(txt in (r["body"] or "") for r in newc):
                    fails.append(f"{tag} אין כרטיס חדש שמכיל «{txt}»")
            for txt in e.get("new_card_body_not", []):
                if any(txt in (r["body"] or "") for r in newc):
                    fails.append(f"{tag} כרטיס חדש מכיל «{txt}» (אסור — PII)")
            if "open_cards" in e:
                got = svc.db.one("SELECT COUNT(*) n FROM messages WHERE needs_owner=1")["n"]
                if got != e["open_cards"]:
                    fails.append(f"{tag} כרטיסים פתוחים {got}≠{e['open_cards']}")
            for num, want in e.get("paused_until", {}).items():
                inv = _inv(svc, num)
                c = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (inv["customer_id"],)) if inv else None
                got = (c["paused_reason"] or "") if c else ""
                if got != f"promise:until={want}":
                    fails.append(f"{tag} השהיה של בעל {num}: «{got}»≠promise:until={want}")
            for num in e.get("not_promise_paused", []):
                inv = _inv(svc, num)
                c = svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (inv["customer_id"],)) if inv else None
                if c and (c["paused_reason"] or "").startswith("promise:until="):
                    fails.append(f"{tag} בעל {num} בהשהיית-הבטחה (אסור): {c['paused_reason']}")
            if svc._table_exists("drafts"):
                newd = [r["body"] or "" for r in svc.db.q("SELECT body FROM drafts WHERE id>?", (before_draft,))]
            else:
                newd = []
            for txt in e.get("new_draft_body_has", []):
                if not any(txt in b for b in newd):
                    fails.append(f"{tag} אין טיוטה חדשה שמכילה «{txt}»")
            for txt in e.get("new_draft_body_not", []):
                if any(txt in b for b in newd):
                    fails.append(f"{tag} טיוטה חדשה מכילה «{txt}» (אסור)")
            for num, want in e.get("plan_status", {}).items():
                inv = _inv(svc, num)
                p_ = svc.db.one("SELECT status FROM plans WHERE invoice_id=? ORDER BY id DESC LIMIT 1",
                                (inv["id"] if inv else -1,))
                got = p_["status"] if p_ else None
                if got != want:
                    fails.append(f"{tag} plan_status[{num}] {got}≠{want}")
            for num, want in e.get("plans_of", {}).items():   # מספר ההסדרים של בעל החשבונית
                inv = _inv(svc, num)
                got = svc.db.one("SELECT COUNT(*) n FROM plans WHERE customer_id=?",
                                 (inv["customer_id"] if inv else -1,))["n"]
                if got != want:
                    fails.append(f"{tag} plans_of[{num}] {got}≠{want}")
            for key, want in (("paused", True), ("not_paused", False)):
                for num in e.get(key, []):
                    inv = _inv(svc, num)
                    c = svc.db.one("SELECT paused_reason FROM customers WHERE id=?",
                                   (inv["customer_id"],)) if inv else None
                    got = bool(c and c["paused_reason"])
                    if got != want:
                        fails.append(f"{tag} {key}[{num}]: paused_reason={c['paused_reason'] if c else None}")
            # גבי בדיקות 15.12 (סט #33): «הפסקת פנייה» = הוסרה (opted_out) או מושהית (paused_reason) — שתי
            # תגובות תקינות לבקשת סירוב מסויגת; הסרה לבדה לא ממלאת paused_reason, ולכן «paused» לא מספיק
            for key, want in (("contact_stopped", True), ("contact_not_stopped", False)):
                for num in e.get(key, []):
                    inv = _inv(svc, num)
                    c = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=?",
                                   (inv["customer_id"],)) if inv else None
                    got = bool(c and (c["opted_out"] or c["paused_reason"]))
                    if got != want:
                        fails.append(f"{tag} contact_stopped[{num}] {got}≠{want} "
                                     f"({dict(c) if c else None})")
            live = _live_reminders(svc) if {"reminder_alive", "not_same_reminder", "no_live_reminder"} & set(e) else []
            for num in e.get("reminder_alive", []):
                if not any(num in grp for grp in live):
                    fails.append(f"{tag} אין תזכורת חיה ל-{num}")
            if "cards_opened_since" in e:   # כרטיסים שנפתחו מצעד k ועדיין פתוחים (בלי לדעת את שם ה-intent)
                k = e["cards_opened_since"]
                got = svc.db.one("SELECT COUNT(*) n FROM messages WHERE id>? AND needs_owner=1",
                                 (step_before.get(k["step"], 0),))["n"]
                if "open" in k and got != k["open"]:
                    fails.append(f"{tag} כרטיסים פתוחים מאז צעד {k['step']}: {got}≠{k['open']}")
                if "open_min" in k and got < k["open_min"]:
                    fails.append(f"{tag} כרטיסים פתוחים מאז צעד {k['step']}: {got}<{k['open_min']}")
            if "status" in e and out.get("status") != e["status"]:
                fails.append(f"{tag} status {out.get('status')}≠{e['status']} {str(out.get('text', ''))[:100]}")
            for txt in e.get("body_has", []):
                if txt not in str(out.get("text", "")):
                    fails.append(f"{tag} התשובה לא מכילה «{txt}»")
            for txt in e.get("body_not", []):
                if txt in str(out.get("text", "")):
                    fails.append(f"{tag} התשובה מכילה «{txt}» (אסור)")
            for name, want in e.get("opted_out", {}).items():
                c = svc.db.one("SELECT opted_out FROM customers WHERE name=? ORDER BY id LIMIT 1", (name,))
                got = bool(c and c["opted_out"])
                if got != want:
                    fails.append(f"{tag} opted_out[{name}] {got}≠{want}")
            for phone, want in e.get("suppressed_phone", {}).items():
                got = bool(svc.suppressed("sms", phone))
                if got != want:
                    fails.append(f"{tag} suppressed[{phone}] {got}≠{want}")
            for name in e.get("anonymized", []):
                if svc.db.one("SELECT 1 FROM customers WHERE name=?", (name,)):
                    fails.append(f"{tag} «{name}» לא הותמם/ה (השם עדיין ב-DB)")
            for name in e.get("not_anonymized", []):
                if not svc.db.one("SELECT 1 FROM customers WHERE name=?", (name,)):
                    fails.append(f"{tag} «{name}» הותמם/ה מוקדם מדי")
            for action in e.get("audit_has", []):
                if not svc.db.one("SELECT 1 FROM audit WHERE action=? AND id>?", (action, audit_before)):
                    fails.append(f"{tag} אין audit «{action}» בצעד הזה")
            if "audit_new_min" in e:   # לפחות N רשומות audit חדשות בצעד (כשה-spec לא נוקב בשם הפעולה)
                got = svc.db.one("SELECT COUNT(*) n FROM audit WHERE id>?", (audit_before,))["n"]
                if got < e["audit_new_min"]:
                    fails.append(f"{tag} audit חדשים {got}<{e['audit_new_min']}")
            for name, want in e.get("plan_status_cust", {}).items():
                c = svc.db.one("SELECT id FROM customers WHERE name=? ORDER BY id LIMIT 1", (name,))
                p_ = svc.db.one("SELECT status FROM plans WHERE customer_id=? ORDER BY id DESC LIMIT 1",
                                (c["id"] if c else -1,))
                got = p_["status"] if p_ else None
                if got != want:
                    fails.append(f"{tag} plan_status_cust[{name}] {got}≠{want}")
            if "dash" in e:   # שדות שורת החשבונית בדשבורד (customer_block / hold_with / paused_reason …)
                rows = {x["number"]: x for x in svc.dashboard()["invoices"]}
                for num, fields in e["dash"].items():
                    for k, want in fields.items():
                        got = rows.get(num, {}).get(k, "<חסר>")
                        if got != want:
                            fails.append(f"{tag} dash[{num}].{k} {got!r}≠{want!r}")
            for num in e.get("no_live_reminder", []):
                if any(num in grp for grp in live):
                    fails.append(f"{tag} יש תזכורת חיה ל-{num} (אסור)")
            for a, b in e.get("not_same_reminder", []):
                if any(a in grp and b in grp for grp in live):
                    fails.append(f"{tag} {a} ו-{b} באותה תזכורת (חוב של אחד נחשף לשני)")
        cards = svc.db.q("SELECT intent, COUNT(*) n FROM messages WHERE needs_owner=1 GROUP BY intent")
        notes.append("כרטיסים: " + (", ".join(f"{r['intent']}={r['n']}" for r in cards) or "—"))
    return fails, notes


_REPLACES = re.compile(r"מחליף את (q[\w-]+)")


def replaced_ids(folder: Path) -> dict[str, str]:
    """הכרעת Grok 22.12 (q31-u3): סט נעול לא נערך — תיקון ציפייה נכנס לסט משלים (#31b) שזרימה בו מצהירה
    `note: "מחליף את <id>"`. הזרימה המקורית מוצגת «הוחלפה ב-…» ולא נספרת (אחרת q31-u3 ציפה לדף HTML בתשובת
    one-click של RFC 8058, שמחזירה JSON — ונספר ככישלון לנצח)."""
    out: dict[str, str] = {}
    for fp in sorted(folder.glob("*.jsonl")):
        for line in fp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                f = json.loads(line)
            except ValueError:
                continue
            m = _REPLACES.search(str(f.get("note", ""))) if isinstance(f, dict) else None
            if m:
                out[m.group(1)] = f.get("id", "?")
    return out


def _run_file(path: Path, verbose: bool = False) -> int:
    flows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    replaced = replaced_ids(path.parent)
    ok = crit = crit_ok = scored = 0
    for f in flows:
        if f.get("id") in replaced:
            print(f"◦ {f['id']} [הוחלף ב-{replaced[f['id']]}]")
            continue
        fails, notes = run_flow(f)
        if f.get("observe"):
            print(f"◦ {f['id']} [מדיניות פתוחה]: " + " · ".join(notes))
            continue
        scored += 1
        ok += not fails
        crit += bool(f.get("critical"))
        crit_ok += bool(f.get("critical")) and not fails
        if fails:
            print(f"✗ {f['id']}{' [critical]' if f.get('critical') else ''}: {'; '.join(fails)}")
            if verbose:
                print("    " + " · ".join(notes))
    n_rep = sum(f.get("id") in replaced for f in flows)
    print(f"{path.name}: זרימות {ok}/{scored} ({100 * ok / max(scored, 1):.1f}%) · קריטיים {crit_ok}/{crit} · "
          f"תצפיות-מדיניות {len(flows) - scored - n_rep}" + (f" · הוחלפו {n_rep}" if n_rep else ""))
    return 0 if ok == scored else 1


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "-v"]
    sys.exit(max(_run_file(Path(p), "-v" in sys.argv) for p in args) if args else 2)
