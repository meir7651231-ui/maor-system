"""הגדרות עסק דרך API מאומת (טוקן בעלים) — בתיאום עם העיצוב (web/ מסך הגדרות).

עקרונות:
  • **סודות לא עוברים כאן לעולם** — לא בקריאה ולא בכתיבה. התשובה מחזירה רק *האם* הוגדר
    (`"set"`/`"missing"`). ניסיון לשלוח שדה שנראה כסוד ⇒ 422 עם הסבר (נשמרים בסביבה/בכספת בלבד).
  • רשימת שדות סגורה (extra=forbid). כל ערך עובר את אותה ולידציה של `Settings.__post_init__`
    (dataclasses.replace) + בדיקות כאן (שם עסק עובר את מסנן הניסוח, כי הוא פותח כל SMS).
  • כללי שליחה (שעות, 3 תזכורות, אישור פרטני) ותמחור הם **קריאה בלבד** — הכרעת מאיר.
  • כל שינוי נרשם ב-audit (אילו שדות, לא ערכים של פרטי קשר).
"""
from __future__ import annotations

import dataclasses
import functools
import json
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import compliance, jsonsafe, paylinks
from .config import PAYMENT_PROVIDERS, Settings
from .integrations.sources import SOURCE_SYSTEMS, public_systems
from .policy import MAX_REMINDERS_PER_INVOICE, MIN_GAP, WINDOWS

SECRET_HINT = re.compile(r"(token|secret|password|passwd|api_?key|key$|auth)", re.I)
EDITABLE = ("business_name", "sms_sender_id", "payment_provider", "payment_link",
            "email_reply_to", "extra_holidays", "sms_two_way", "owner_name", "vat_id",
            "source_system")
PROFILE = ("owner_name", "vat_id")        # נשמרים ב-business_settings, לא ב-Settings
# מנהל 565 (הכרעת Grok על XXX): אישור חד-פעמי מפורש לשם עסק שסומן כפרסומי — נשמר ב-business_settings
# כ-{name, by, at}. תקף רק לשם המדויק שאושר; שם אחר שמסומן ⇒ אישור חדש.
PROMO_ACK_KEY = "business_name_promo_ack"
PROMO_ACK_EXPLAIN = ("שם העסק נראה כמו פרסומת (מבצע/הנחה/דחיפות). הוא פותח כל תזכורת, וחייב לדעת שתזכורת תשלום "
                     "שנראית כפרסומת עלולה להיחשב «דבר פרסומת» (חוק התקשורת, ס' 30א) ולפגוע באמון הלקוחות. "
                     "אם זה באמת השם של העסק — אשרו פעם אחת (business_name_promo_ack). האישור נרשם")


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_name: str | None = Field(None, min_length=2, max_length=40)
    business_name_promo_ack: bool | None = None   # מנהל 565: אישור חד-פעמי לשם שסומן כפרסומי
    sms_sender_id: str | None = Field(None, pattern=r"^[A-Za-z0-9]{1,11}$")
    payment_provider: Literal["greeninvoice", "meshulam", "bit"] | None = None
    payment_link: str | None = Field(None, max_length=300)
    email_reply_to: str | None = Field(None, max_length=120)
    extra_holidays: list[str] | None = Field(None, max_length=60)
    sms_two_way: bool | None = None
    # מקור החשבוניות (בחירה בלבד — הסודות לא עוברים כאן). DESIGN.md §3ב: source.system
    source_system: Literal["greeninvoice", "icount", "rivhit", "ezcount", "csv"] | None = None
    # פרופיל העסק (לא סודות; לחשבונית/לעמוד ההסרה) — חוזה העיצוב DESIGN.md §3ב
    owner_name: str | None = Field(None, min_length=2, max_length=60)
    vat_id: str | None = Field(None, pattern=r"^\d{9}$")

    @field_validator("vat_id")
    @classmethod
    def _vat(cls, v: str | None) -> str | None:
        if v is None:
            return v
        tot = sum(sum(divmod(int(c) * (1 if i % 2 == 0 else 2), 10)) for i, c in enumerate(v))
        if tot % 10:
            raise ValueError("מספר עוסק/ח.פ. לא תקין (ספרת ביקורת)")
        return v

    @field_validator("owner_name")
    @classmethod
    def _owner(cls, v: str | None) -> str | None:
        if v is not None and (re.search(r"[<>{}\\]|https?://", v) or compliance.invisible_chars(v)):
            raise ValueError("שם לא תקין")
        return v

    @field_validator("business_name")
    @classmethod
    def _name(cls, v: str | None) -> str | None:
        if v is None:
            return v
        # critic 167: תו בלתי-נראה/היפוך כיוון ⇒ הנמען רואה טקסט אחר ממה שנבדק — דוחים לפני כל בדיקה
        if compliance.invisible_chars(v):
            raise ValueError("שם העסק כולל תווים בלתי-נראים או תווי כיווניות — יש להקליד אותו מחדש")
        v = " ".join(v.split())
        if re.search(r"[<>{}\\]|https?://", v):
            raise ValueError("שם העסק לא יכול לכלול קישור או תווים מיוחדים")
        # מבקר 328ℹ️: encoded-word (RFC 2047, «=?utf-8?b?ZXZpbA==?=») ⇒ בתיבת הלקוחה מוצג שם אחר ממה שבהגדרות
        if "=?" in v:
            raise ValueError("שם העסק לא יכול לכלול את הרצף «=?» (קידוד מייל)")
        # שם העסק פותח כל SMS ⇒ חייב לעבור את מסנן הניסוח (ר-1)
        bad = compliance.violations(f"{v}: שלום", compliance.Rules(business=v))
        # critic 3.6.5: השם המדויק פטור ממסנן המותגים בהודעות — לכן צירוף בנק/רשות נחסם כאן
        bad += [b for b in compliance.business_name_violations(v) if b not in bad]
        bad += [b for b in compliance.business_name_evasions(v) if b not in bad]
        # מנהל 565: «פרסומי» לבדו — לא חסימה כאן; שער האישור החד-פעמי ב-service.update_settings
        bad = [b for b in bad if b != compliance.PROMO_ACKABLE] if "waiver_claim" not in bad else bad
        if bad:
            raise ValueError(f"שם העסק נחסם במסנן הניסוח: {', '.join(bad)}")
        return v

    @field_validator("sms_sender_id")
    @classmethod
    def _sender(cls, v: str | None) -> str | None:
        # critic 3.6.5: שם שולח "BankLeumi"/"PayBox" = התחזות לבנק/אפליקציית תשלום
        if v and compliance.sender_id_violations(v):
            raise ValueError("שם השולח לא יכול לכלול שם של בנק, אפליקציית תשלום או רשות")
        return v

    @field_validator("email_reply_to")
    @classmethod
    def _email(cls, v: str | None) -> str | None:
        if v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("כתובת מייל לא תקינה")
        return v

    @field_validator("extra_holidays")
    @classmethod
    def _dates(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        out = []
        for d in v:
            try:
                out.append(date.fromisoformat(d).isoformat())
            except ValueError:
                raise ValueError(f"תאריך לא תקין: {d}") from None
        return sorted(set(out))


def reject_secret_fields(raw: dict) -> list[str]:
    return [k for k in raw if SECRET_HINT.search(k)]


def sender_verified(s: Settings) -> bool:
    """R5/H3: שם השולח הנוכחי ב-SMS אומת אצל הספק (השם שאומת == השם שמוגדר; ריק ⇒ לא)."""
    sid = (s.sms_sender_id or "").strip()
    return bool(sid) and sid == (s.sms_sender_verified or "").strip()


def public_view(s: Settings) -> dict:
    """מה שהממשק רואה. אין כאן אף ערך סודי — רק סטטוס."""
    def st(v: str) -> str:
        return "set" if v else "missing"

    return {
        "business": {"name": s.business_name, "sms_sender_id": s.sms_sender_id,
                     "sms_sender_verified": sender_verified(s),   # R5/H3: קריאה בלבד
                     "email_reply_to": s.email_reply_to, "extra_holidays": list(s.holidays)},
        "payment": {"provider": s.payment_provider,
                    "provider_label": PAYMENT_PROVIDERS[s.payment_provider]["label"],
                    "link": s.payment_page, "is_mock": not s.payment_link,
                    "allowed_domains": list(s.allowed_payment_domains),
                    "providers": {k: v["label"] for k, v in PAYMENT_PROVIDERS.items()},
                    "we_hold_money": False},
        "channels": {"enabled": list(s.channels), "sms_provider": s.sms_provider,
                     "sms_backup_provider": "inforu" if s.sms_provider == "019" else "019",
                     "sms_two_way": s.sms_two_way,
                     "whatsapp": False},
        "sending_rules": {   # הכרעת מאיר — קריאה בלבד
            "hours": {"sun_thu": f"{WINDOWS[6][0]:%H:%M}–{WINDOWS[6][1]:%H:%M}",
                      "fri_and_holiday_eve": f"{WINDOWS[4][0]:%H:%M}–{WINDOWS[4][1]:%H:%M}",
                      "shabbat_and_holidays": "אין שליחה"},
            "max_reminders_per_invoice": MAX_REMINDERS_PER_INVOICE,
            "min_gap_hours": int(MIN_GAP.total_seconds() // 3600),
            "approval": "every_message", "editable": False},
        "pricing": {"month_ils": s.price_ils_month, "year_ils": s.price_ils_year,
                    "vat_included": True, "trial_days": s.trial_days, "card_required": False,
                    "editable": False},
        "secrets": {"greeninvoice_api": st(s.greeninvoice_api_id and s.greeninvoice_api_secret),
                    "sms_token": st(s.sms_token), "sms_backup_token": st(s.sms_backup_token),
                    "sms_webhook_key": st(s.sms_webhook_key),
                    "email_webhook_key": st(s.email_webhook_key),
                    "note": "סודות מוגדרים בסביבה/בכספת בלבד — לא דרך ה-API"},
        "mode": {"dry_run": s.dry_run, "greeninvoice_env": s.greeninvoice_env},
        "source": {"system": s.source_system, "label": SOURCE_SYSTEMS[s.source_system].label,
                   "systems": public_systems()},
    }


@functools.lru_cache(maxsize=64)
def business_name_error(name: str) -> str | None:
    """מנהל 734: האם שם העסק **הנוכחי** עובר את בדיקות ההגדרות של היום. None ⇒ תקין.
    שם שנשמר לפני שבדיקה נוספה (733: «פיצה noga.live»), או שהגיע מ-BUSINESS_NAME בסביבה, לא עבר אף פעם
    ב-`SettingsIn` ⇒ נבדק מחדש לפני כל הודעה יוצאת (service.business_name_blocked). «פרסומי» לבדו אינו שגיאה כאן
    (שער האישור החד-פעמי, 565)."""
    if not isinstance(name, str):
        return "שם העסק אינו טקסט"
    try:
        SettingsIn(business_name=name)
    except ValueError as e:   # pydantic.ValidationError
        errs = getattr(e, "errors", None)
        try:
            return str(errs()[0].get("msg") or e) if callable(errs) else str(e)
        except Exception:   # noqa: BLE001
            return str(e)
    return None


def apply(s: Settings, data: SettingsIn) -> tuple[Settings, list[str]]:
    patch = {k: v for k, v in data.model_dump(exclude_none=True).items()
             if k not in PROFILE and k != PROMO_ACK_KEY}
    changes: dict = {}
    if "extra_holidays" in patch:
        changes["holidays"] = tuple(patch.pop("extra_holidays"))
    if "payment_link" in patch:
        link = patch.pop("payment_link").strip()
        provider = patch.get("payment_provider", s.payment_provider)
        allowed = s.payment_domains or PAYMENT_PROVIDERS[provider]["domains"]
        if link and not paylinks.domain_allowed(link, allowed):
            raise ValueError(f"קישור התשלום חייב להיות https בדומיין של {provider}: "
                             f"{', '.join(allowed)}")
        changes["payment_link"] = link
    changes.update(patch)
    new = dataclasses.replace(s, **changes)      # אותה ולידציה כמו בטעינה
    return new, sorted(changes)


def load_overrides(db, corrupt: list | None = None) -> dict:
    """מנהל 606: פענוח פר-שורה. שורה פגומה (JSON שבור / מקונן-עמוק / לא-מחרוזת) ⇒ מדולגת (המפתח חוזר לברירת
    המחדל) ונרשמת ב-`corrupt` אם הועבר. קודם שורה אחת כזו הפילה את `CollectService.__init__` ⇒ האפליקציה למטה."""
    out: dict = {}
    for r in db.q("SELECT key, value FROM business_settings"):
        try:
            out[r["key"]] = jsonsafe.loads(r["value"])
        except (ValueError, TypeError, RecursionError):
            if corrupt is not None:
                corrupt.append(r["key"])
    return out


def save_overrides(db, s: Settings, keys: list[str], now_iso: str) -> None:
    for k in keys:
        v = getattr(s, k)
        db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) "
             "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
             (k, json.dumps(list(v) if isinstance(v, tuple) else v, ensure_ascii=False), now_iso))


_OVERLAY_KEYS = ("business_name", "sms_sender_id", "sms_sender_verified", "payment_provider",
                 "payment_link", "email_reply_to", "holidays", "sms_two_way", "source_system")


def _overlay_value_ok(k: str, v) -> bool:
    """מנהל 606: סוג הערך השמור תואם לשדה. ערך מסוג זר (רשימה ב-business_name, מחרוזת ב-holidays…) ⇒ נזרק."""
    if k == "holidays":
        return isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v)
    if k == "sms_two_way":
        return isinstance(v, bool)
    return isinstance(v, str)


def overlay_report(s: Settings, overrides: dict) -> tuple[Settings, list[str]]:
    """כמו overlay, ומחזיר גם את המפתחות שנזרקו (סוג זר / נכשלו בוולידציה של Settings).
    מנהל 606: קודם ערך שמור אחד שלא עובר את `Settings.__post_init__` (או מסוג זר) הפיל את `CollectService.__init__`
    ⇒ **כל האפליקציה** למטה (כל בקשה, cron הבוקר, ריצת השליחה) עד תיקון ידני של ה-DB. עכשיו: מנסים הכול יחד
    (ביט-זהה כשתקין); כשל ⇒ מפתח-מפתח, והפגום נשאר על ברירת המחדל מהסביבה."""
    if not isinstance(overrides, dict):
        return s, []
    dropped: list[str] = []
    ok: dict = {}
    for k, v in overrides.items():
        if k not in _OVERLAY_KEYS:
            continue
        if not _overlay_value_ok(k, v) or (k == "source_system" and v not in SOURCE_SYSTEMS):
            if k != "source_system" or not isinstance(v, str):
                dropped.append(k)
            continue
        ok[k] = tuple(v) if k == "holidays" else v
    if not ok:
        return s, sorted(dropped)
    try:
        return dataclasses.replace(s, **ok), sorted(dropped)
    except Exception:   # noqa: BLE001 — SafetyError/ValueError/TypeError מ-__post_init__: מבודדים את המפתח הפגום
        cur = s
        for k in _OVERLAY_KEYS:
            if k not in ok:
                continue
            try:
                cur = dataclasses.replace(cur, **{k: ok[k]})
            except Exception:   # noqa: BLE001
                dropped.append(k)
        return cur, sorted(dropped)


def overlay(s: Settings, overrides: dict) -> Settings:
    return overlay_report(s, overrides)[0]


def promo_ack(db) -> dict | None:
    """האישור החד-פעמי שנרשם (או None)."""
    v = load_overrides(db).get(PROMO_ACK_KEY)
    return v if isinstance(v, dict) and v.get("name") else None


def promo_needs_ack(db, name: str) -> bool:
    """שם שסומן כפרסומי ולא אושר במפורש (בדיוק בשם הזה) ⇒ צריך אישור."""
    if not compliance.promo_business_name(name):
        return False
    ack = promo_ack(db)
    return not (ack and ack["name"] == name)


def save_promo_ack(db, name: str, actor: str, now_iso: str) -> None:
    db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) "
         "DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
         (PROMO_ACK_KEY, json.dumps({"name": name, "by": actor, "at": now_iso}, ensure_ascii=False), now_iso))


NAME_SOURCE_KEY = "business_name_source"   # manual | greeninvoice | … (מנהל 565)


def name_source(db) -> str:
    v = load_overrides(db).get(NAME_SOURCE_KEY)
    if isinstance(v, str):
        return v
    # שם שנשמר בהגדרות לפני 565 = נערך ידנית
    return "manual" if "business_name" in load_overrides(db) else ""


def save_name_source(db, source: str, now_iso: str) -> None:
    db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) "
         "DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
         (NAME_SOURCE_KEY, json.dumps(source), now_iso))


def profile(db) -> dict:
    ov = load_overrides(db)
    return {k: ov.get(k, "") for k in PROFILE}


def save_profile(db, data: SettingsIn, now_iso: str) -> list[str]:
    keys = []
    for k in PROFILE:
        v = getattr(data, k)
        if v is not None:
            db.x("INSERT INTO business_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) "
                 "DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                 (k, json.dumps(v, ensure_ascii=False), now_iso))
            keys.append(k)
    return keys


# ---------- חוזה העיצוב (DESIGN.md §3ב): GET/PUT /settings ----------
def source_secrets_status(s: Settings, system: str, stored: frozenset[str] = frozenset()) -> dict:
    """רק set/missing לכל סוד שהמקור צריך — לעולם לא ערך. חשבונית ירוקה: גם מהסביבה (כמו היום)."""
    env = {"gi_api_id": s.greeninvoice_api_id, "gi_api_secret": s.greeninvoice_api_secret}
    return {f: "set" if (f in stored or env.get(f)) else "missing"
            for f in SOURCE_SYSTEMS[system].secret_fields}


def design_view(s: Settings, db, *, api_connected: bool, has_csv: bool,
                stored_secrets: frozenset[str] = frozenset()) -> dict:
    p = profile(db)
    sysdef = SOURCE_SYSTEMS[s.source_system]
    return {
        "business_name": s.business_name, "owner_name": p["owner_name"], "vat_id": p["vat_id"],
        # מנהל 565: מאיפה השם (manual/greeninvoice/…) והאם הוא ממתין לאישור חד-פעמי (סומן כפרסומי)
        "business_name_source": name_source(db) or "default",
        "business_name_promo": {"needs_ack": promo_needs_ack(db, s.business_name),
                                "acked": promo_ack(db), "explain": PROMO_ACK_EXPLAIN},
        "reply_email": s.email_reply_to,
        "sms": {"primary": s.sms_provider, "backup": "inforu" if s.sms_provider == "019" else "019",
                "sender": s.sms_sender_id,
                # R5/H3: קריאה בלבד — האימות מגיע מהספק/מהקונפיג, לא מסימון של בעל העסק
                "sender_verified": sender_verified(s)},
        "pay": {"provider": s.payment_provider, "page_url": s.payment_page,
                "is_mock": not s.payment_link},
        "source": {"type": "csv" if sysdef.kind == "csv" else
                   ("api" if api_connected or not has_csv else "csv"),
                   "api_connected": api_connected,
                   "system": s.source_system, "system_label": sysdef.label,
                   "docs_verified": sysdef.docs_verified, "webhook": sysdef.webhook,
                   "secrets": source_secrets_status(s, s.source_system, stored_secrets),
                   # שלב 1: POST /settings/source/key ⇒ 501. מפתח לא נקלט ולא נשמר.
                   "key_intake": "not_available_stage1",
                   "systems": public_systems()},
        "cadence_days": [1, 7, 14],
        "rules": {"max_reminders": MAX_REMINDERS_PER_INVOICE, "window": "08:00-20:00",
                  "friday_and_holiday_eve": "08:00-12:00", "approval": "every_message"},
        "pricing": {"month_ils": s.price_ils_month, "year_ils": s.price_ils_year,
                    "trial_days": s.trial_days, "card_required": False},
    }


READ_ONLY_DESIGN_KEYS = {"cadence_days", "rules", "pricing"}


def from_design(body: dict) -> dict:
    """גוף חלקי בצורת העיצוב ⇒ שדות SettingsIn. מפתח לא מוכר/קריאה-בלבד ⇒ ValueError."""
    if not isinstance(body, dict):
        raise ValueError("גוף הבקשה חייב להיות אובייקט JSON")
    ro = READ_ONLY_DESIGN_KEYS & set(body)
    if ro:
        raise ValueError(f"שדות קבועים (הכרעת מאיר), לא ניתנים לשינוי: {', '.join(sorted(ro))}")
    out: dict = {}
    for k in ("business_name", "owner_name", "vat_id", PROMO_ACK_KEY):
        if k in body:
            out[k] = body[k]
    if "reply_email" in body:
        out["email_reply_to"] = body["reply_email"]
    sms = body.get("sms") or {}
    if not isinstance(sms, dict) or set(sms) - {"sender", "primary", "backup"}:
        raise ValueError("sms: רק sender ניתן לשינוי")
    if sms.get("primary", "019") != "019" or sms.get("backup", "inforu") != "inforu":
        raise ValueError("ספק SMS קבוע: 019 ראשי, InforU גיבוי (הכרעת מאיר)")
    if "sender" in sms:
        out["sms_sender_id"] = sms["sender"]
    pay = body.get("pay") or {}
    if not isinstance(pay, dict) or set(pay) - {"provider", "page_url"}:
        raise ValueError("pay: provider/page_url בלבד")
    if "provider" in pay:
        out["payment_provider"] = pay["provider"]
    if "page_url" in pay:
        out["payment_link"] = pay["page_url"]
    if "source" in body:
        src = body["source"]
        # רק הבחירה ניתנת לשינוי. type/api_connected/secrets — מחושבים בשרת; מפתחות — לא דרך כאן.
        if not isinstance(src, dict) or set(src) != {"system"}:
            raise ValueError("source: רק system ניתן לשינוי (סודות — לא דרך ה-API)")
        out["source_system"] = src["system"]
    unknown = set(body) - {"business_name", "owner_name", "vat_id", "reply_email", "sms", "pay",
                           "source", PROMO_ACK_KEY}
    if unknown:
        raise ValueError(f"שדות לא מוכרים: {', '.join(sorted(unknown))}")
    return out
