#!/usr/bin/env bash
# גבי — הדגמה מקצה לקצה בפקודה אחת (מקומי, dry-run, נתוני דמו בדויים, בלי רשת חיצונית).
#
#   ./demo.sh            מרים את השרת עם 10 חשבוניות פתוחות מזויפות (8 לקוחות, אחת בדולר), מריץ תזכורות dry-run
#                        (כל SMS/מייל מודפס ללוג עם קישור תשלום דמו), ומגיש את הדשבורד:
#                        http://127.0.0.1:${PORT:-8000}/ui   (Ctrl+C לעצירה)
#   ./demo.sh --check    אותו דבר, מאמת את ה-API והדשבורד, ויוצא (0 = הכול עובד). ל-CI.
#
# חשבונית ירוקה = שרת mock מלא (app/gi_mock.py) על 127.0.0.1:${GI_PORT:-PORT+1}: טוקן, חיפוש מסמכים,
# לקוחות, דף תשלום, ו-webhook «מסמך נוצר» שנשלח לשרת שלנו כשחשבונית משולמת.
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8000}"
# critic סבב 86: מה ש-cleanup הורג/מוחק מתחיל ריק — משתנה בשם הזה שירש מהסביבה (BK=~/backups) לא יימחק
# בכשל באמצע או ב-Ctrl+C. קובץ הסוד נמחק רק אם demo.sh יצר אותו (OWN_SECRET), לא DEMO_USER_SECRET_FILE של המשתמש.
PID='' LOG='' BK='' WP='' EN='' OWN_SECRET='' GI_LOG='' GI_PID=''
# הפעלה 191: תלויות. היה `pip install` עיוור — במכונה שבה `pip` שייך לפייתון אחר (pip=3.13, python3=3.11)
# ההתקנה נחתה במפרש הלא נכון וההדגמה נפלה ב-«Connection refused» בלי הסבר; וגם עם `python3 -m pip`
# חבילת מערכת (cryptography של debian) חוסמת שדרוג. לכן: אם לפייתון של המערכת חסר משהו ⇒ `.venv` מקומי
# (מתעלם ב-git), והוא קודם ב-PATH ⇒ כל `python3` בהמשך הסקריפט הוא של ה-venv.
DEPS='import fastapi, httpx, uvicorn, cryptography, pydantic'
# הפעלה 194 (QA macOS): הפרויקט דורש Python 3.11+ (pyproject), אבל python3 של macOS הוא 3.9 ⇒ ה-.venv
# נוצר מ-3.9 וה-pip נפל בשגיאת נעילה לא מובנת. לכן: בודקים גרסה, בוחרים מפרש 3.11+ מ-PATH
# (python3.13/3.12/3.11 של brew), ו-.venv שנוצר ממפרש ישן נבנה מחדש. תואם bash 3.2 (ראו test_demo_sh_portable).
PY_OK='import sys; sys.exit(sys.version_info < (3, 11))'
# הפעלה 215 (QA, מ-213): .venv שהמפרש שלו מת (symlink למפרש שנמחק — פייתון זמני, brew שהוסר) ⇒ `-x` שקרי,
# ו-`python3 -m venv` על התיקייה הישנה השאיר קישור מת. בונים מחדש.
# מנהל 558 (תשתית, «בידוד test_wait_loud»): DEMO_NO_VENV=1 ⇒ לא נוגעים ב-.venv בכלל — לא משתמשים בו, לא בונים
# מחדש (rm -rf!) ולא מתקינים בו. בדיקות pytest שמריצות את demo.sh האמיתי מתוך העץ (test_wait_loud,
# test_demo_sh_inherited_env) מחקו את ה-.venv של המפתח כשהיה שבור/ישן, או התקינו בו, או התנגשו בו בין רסיסים.
# במצב הזה python3 מ-PATH חייב להיות 3.11+ עם התלויות — אחרת עצירה בהסבר (הבדיקה שאחרי הבלוק).
if [[ "${DEMO_NO_VENV:-}" == "1" ]]; then
  python3 -c "$PY_OK" 2>/dev/null || {
    echo "❌ DEMO_NO_VENV=1: דרוש python3 3.11 ומעלה ב-PATH (נמצא: $(python3 --version 2>&1 || echo 'אין python3'))." >&2; exit 1; }
else
if [[ -d .venv ]] && [[ ! -x .venv/bin/python3 ]]; then
  echo "▶ .venv שבור (המפרש שלו לא קיים) — יוצר מחדש"; rm -rf .venv
fi
if [[ -x .venv/bin/python3 ]] && ! .venv/bin/python3 -c "$PY_OK" 2>/dev/null; then
  echo "▶ .venv נוצר מפייתון ישן מ-3.11 — יוצר מחדש"; rm -rf .venv
fi
[[ -x .venv/bin/python3 ]] && export PATH="$PWD/.venv/bin:$PATH"
if ! python3 -c "$PY_OK" 2>/dev/null || ! python3 -c "$DEPS" 2>/dev/null; then
  PY=""
  for c in python3 python3.13 python3.12 python3.11; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "$PY_OK" 2>/dev/null; then PY="$c"; break; fi
  done
  [[ -n "$PY" ]] || {
    echo "❌ דרוש Python 3.11 ומעלה (נמצא: $(python3 --version 2>&1 || echo 'אין python3'))." >&2
    echo "   macOS:  brew install python@3.12   ·   Debian/Ubuntu:  apt install python3.11-venv" >&2; exit 1; }
  [[ -x .venv/bin/python3 ]] || { echo "▶ יוצר סביבה מקומית .venv ($("$PY" --version 2>&1))…"; "$PY" -m venv .venv; }
  export PATH="$PWD/.venv/bin:$PATH"
  # critic סבב 70: מהנעילה עם sha256 (כמו ה-CI), לא '.[dev]' פתוח — ג'וב demo-clean מריץ את הסקריפט הזה ב-CI
  echo "▶ מתקין תלויות ב-.venv (נעולות, sha256)…"
  python3 -m pip install -q --disable-pip-version-check --require-hashes -r requirements-dev.lock
  python3 -m pip install -q --disable-pip-version-check --no-deps -e .
fi
fi
python3 -c "$DEPS" 2>/dev/null || {
  echo "❌ חסרות תלויות ל-$(command -v python3): הריצו  python3 -m pip install --require-hashes -r requirements-dev.lock && python3 -m pip install --no-deps -e ." >&2; exit 1; }
# הממשק המעוצב (web/) — מוגש מ-/app/ (חי מול ה-API, dry-run). הפעלה 421 (ביקורת 252): נבנה מחדש גם כש-dist
# ישן מהמקור (לא רק כשהוא חסר) — scripts/web_build.sh. build שנכשל ⇒ עצירה עם הפלט; אין npm ⇒ אזהרה וממשיכים.
if [[ "${SKIP_WEB:-}" != "1" ]]; then
  rc=0; bash scripts/web_build.sh web || rc=$?
  [[ $rc -eq 0 || $rc -eq 2 ]] || exit "$rc"
fi
# ה-API דורש טוקן בעלים (team/qa.md S1). להדגמה: טוקן חד-פעמי אקראי, אלא אם הוגדר.
export OWNER_API_TOKEN="${OWNER_API_TOKEN:-$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')}"

# הפעלה 197 («פקודה חסרה ⇒ ממשיך בשקט», «הבא» 2 מ-195): לולאות ההמתנה היו `curl … && break` ⇒ בלי curl
# (exit 127), או כששרת קרס בעלייה, הלולאה נגמרה בשקט אחרי 15 שניות וההדגמה נפלה אחר כך ב-«Connection refused»
# בלי הסבר. עכשיו: curl נבדק מראש; תהליך שמת ⇒ עצירה מיידית עם הלוג שלו; לא עלה בזמן ⇒ הודעה ו-exit 1.
command -v curl >/dev/null 2>&1 || {
  echo "❌ חסר curl (נדרש להמתנה לשרתים). macOS: מגיע עם המערכת · Debian/Ubuntu: apt install curl" >&2; exit 1; }
# מנהל 1073: ב-CI (demo-clean debian:bookworm, Python 3.11, מכונה נקייה בלי ‎.pyc, c8cc35b4) שרת גבי לא ענה תוך 15 שניות
# — ייבוא ראשון של app/conversation.py (19K שורות, אלפי תבניות) לוקח ≈6 שניות על מכונה מהירה ויותר על runner עמוס.
# ההמתנה 60 שניות; תהליך שמת עדיין עוצר מיד עם הלוג שלו, כך ששרת שקרס לא מחכה את כל הזמן.
wait_up() {  # URL PID שם LOG [-f = רק 2xx]
  local i
  for i in $(seq 1 240); do
    if [[ "${5:-}" == "-f" ]]; then curl -sf -m 2 -o /dev/null "$1" && return 0
    else curl -s -m 2 -o /dev/null "$1" && return 0; fi
    kill -0 "$2" 2>/dev/null || { echo "❌ $3 יצא לפני שעלה (${1}). הפלט שלו:" >&2; cat "$4" >&2; exit 1; }
    sleep 0.25
  done
  echo "❌ $3 לא עלה תוך 60 שניות: $1. הפלט שלו:" >&2; cat "$4" >&2; exit 1
}

# --- mock של חשבונית ירוקה (תהליך נפרד, HTTP אמיתי) ---
GI_PORT="${GI_PORT:-$((PORT + 1))}"
export GI_WEBHOOK_KEY="${GI_WEBHOOK_KEY:-$(python3 -c 'import secrets;print(secrets.token_urlsafe(24))')}"
export GREENINVOICE_ENV=mock GREENINVOICE_MOCK_URL="http://127.0.0.1:${GI_PORT}/api/v1"
# התיקיות הזמניות של בדיקות הגיבוי/מחיקה/הצפנה (sqlite עם נתוני דמו) נמחקות גם בכשל באמצע — לא רק במסלול ההצלחה.
# ה-trap נרשם לפני ה-mktemp הראשון (QA, BACKLOG): גם כשל בין היצירה לרישום לא משאיר קובץ.
cleanup() {
  kill "${PID:-}" "${GI_PID:-}" 2>/dev/null || true
  # הפעלה 221: מחכים שהשרתים ימותו לפני המחיקה — Ctrl+C בזמן עליית השרת: השרת כתב את קובץ סוד ה-TOTP
  # *אחרי* ה-rm ⇒ הסוד נשאר ב-TMPDIR (נמצא בריצת SIGINT אמיתית).
  # הפעלה 227 (ביקורת סבב 87 ד׳): `wait` בלי תקרה נתקע לנצח כשהשרת מתעלם מ-SIGTERM (graceful shutdown תקוע,
  # handler שבולע את האות) ⇒ Ctrl+C/ביטול CI תקע את ההדגמה. עכשיו: עד ~5 שניות לסגירה מסודרת ⇒ kill -9 ⇒ wait.
  for p in "${PID:-}" "${GI_PID:-}"; do
    if [ -n "$p" ]; then
      for _ in $(seq 1 50); do kill -0 "$p" 2>/dev/null || break; sleep 0.1; done
      kill -9 "$p" 2>/dev/null || true
      wait "$p" 2>/dev/null || true
    fi
  done
  rm -f "${LOG:-}" "${GI_LOG:-}" "${OWN_SECRET:-}"
  rm -rf "${BK:-}" "${WP:-}" "${EN:-}"
}
# הפעלה 221: `trap cleanup … INT TERM` — אות לתהליך הסקריפט (kill/timeout/ביטול CI) הריץ cleanup ו**ההדגמה המשיכה**
# (שרתים הרוגים, קבצים נמחקו) עד שקרסה בשגיאה מטעה. INT/TERM ⇒ יציאה עם קוד-אות; ה-EXIT trap מנקה פעם אחת.
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
GI_LOG="$(mktemp)"
python3 -m app.gi_mock --port "$GI_PORT" --seed demo \
  --webhook "http://127.0.0.1:${PORT}/webhooks/greeninvoice?k=${GI_WEBHOOK_KEY}" >"$GI_LOG" 2>&1 &
GI_PID=$!
wait_up "http://127.0.0.1:${GI_PORT}/api/v1/users/me" "$GI_PID" "שרת ה-mock של חשבונית ירוקה" "$GI_LOG"
cat "$GI_LOG"

if [[ "${1:-}" != "--check" ]]; then
  [[ -f web/dist/index.html ]] && echo "▶ ממשק גבי (v2): http://127.0.0.1:${PORT}/app/#/dashboard?token=${OWNER_API_TOKEN}" \
    && echo "▶ דף נחיתה v2: http://127.0.0.1:${PORT}/app/  ·  עמוד החייב: http://127.0.0.1:${PORT}/pay/<קוד מה-SMS בלוג>"
  echo "▶ דשבורד: http://127.0.0.1:${PORT}/ui  ·  /landing מפנה ל-/app/"
  echo "🔑 קוד גישה לדשבורד (מודבק פעם אחת בחלון שיקפוץ): ${OWNER_API_TOKEN}"
  echo "▶ חשבונית ירוקה (mock): ${GREENINVOICE_MOCK_URL}"
  # הפעלה 227: uvicorn רץ ברקע + `wait` (ולא בחזית). בחזית, bash דוחה את ה-trap עד שהפקודה מסתיימת ⇒ SIGTERM לסקריפט
  # (kill/timeout/כפתור «עצור» ב-IDE) לא עשה כלום, ואחרי SIGKILL נשארו uvicorn + ה-mock יתומים על 8000/8001
  # (הריצה הבאה דיברה עם השרת הישן ⇒ 401). `wait` נקטע ע״י האות ⇒ exit 143 ⇒ cleanup הורג את שניהם.
  DEMO=1 python3 -m uvicorn app.main:_lazy_app --factory --host 127.0.0.1 --port "$PORT" --log-level warning &
  PID=$!
  rc=0; wait "$PID" || rc=$?
  exit "$rc"
fi

LOG="$(mktemp)"
# מנהל 554: DEMO_CLOCK=1 (רק בשירות דמו) ⇒ בדיקת «הסדר שהוחמץ» בסוף; DEMO_TRIAL_START קבוע (לא יורש מהסביבה) ⇒ הניסיון
# לא נגמר באמצע הזזת השעון (14 יום מ-15.11; שעון הדמו 8.11) — אחרת ריצת הבוקר לא רצה וההסדר לא מוחמץ.
# עובד דמו + סוד TOTP בקובץ זמני ⇒ בודקים כניסה אמיתית (מייל+סיסמה+קוד) מקצה לקצה
OWN_SECRET="$(mktemp)"
export DEMO_USER_EMAIL="dana@example.co.il" DEMO_USER_PASSWORD="demo-pass-12345" DEMO_USER_SECRET_FILE="$OWN_SECRET"
DEMO=1 DEMO_CLOCK=1 DEMO_TRIAL_START=2026-11-15 python3 -m uvicorn app.main:_lazy_app --factory --host 127.0.0.1 --port "$PORT" --log-level warning >"$LOG" 2>&1 &
PID=$!
wait_up "http://127.0.0.1:${PORT}/health" "$PID" "שרת גבי" "$LOG" -f
cat "$LOG"
python3 - "$PORT" <<'PY'
import json, os, sys, urllib.error, urllib.request
base = f"http://127.0.0.1:{sys.argv[1]}"
AUTH = {"Authorization": "Bearer " + os.environ["OWNER_API_TOKEN"]}
get = lambda p, h=AUTH: urllib.request.urlopen(
    urllib.request.Request(base + p, headers=h), timeout=5).read().decode()
h = json.loads(get("/health")); assert h["dry_run"] is True, h
try:
    get("/dashboard", {}); raise AssertionError("/dashboard פתוח בלי טוקן")
except urllib.error.HTTPError as e:
    assert e.code == 401, e.code
d = json.loads(get("/dashboard")); t = d["totals"]
assert t["open_invoices"] == 8 and t["closed_invoices"] == 2, t
# חשבונית ירוקה הגיעה דרך שרת ה-mock ב-HTTP, וה-webhook של «מסמך נוצר» (קבלה) הגיע אלינו
import time
for _ in range(40):
    audit = json.loads(get("/audit"))
    if any(a["action"] == "gi_webhook" for a in audit):
        break
    time.sleep(0.25)
else:
    raise AssertionError("webhook מה-mock של חשבונית ירוקה לא הגיע")
gi = os.environ["GREENINVOICE_MOCK_URL"]
# מנהל 752: מאז 751 ה-webhook עונה רק אחרי שהסנכרון שלו הסתיים (threadpool), ושורת ה-audit נכתבת לפניו ⇒ ה-mock
# מסמן ok רק כשהתשובה חזרה. ממתינים לסימון (עד 20 שנ׳) במקום לקרוא אותו מיד — אחרת ok=None ⇒ כשל רעוע (CI, sqlcipher).
for _ in range(80):
    dl = json.loads(urllib.request.urlopen(gi + "/_mock/deliveries", timeout=5).read())["deliveries"]
    if dl and dl[0]["ok"]:
        break
    time.sleep(0.25)
assert dl and dl[0]["payload"]["type"] == 400 and dl[0]["ok"], dl
print(f"✅ חשבונית ירוקה (mock HTTP): סנכרון + webhook קבלה {dl[0]['payload']['number']} התקבל")
assert t["sent_sms"] >= 3 and t["sent_email"] >= 3 and t["pending_approval"] >= 1, t
out = json.loads(get("/outbox"))["messages"]
assert all(m["channel"] in ("sms", "email") for m in out)
assert any("pay.example/gabi-demo" in m["body"] for m in out if m["channel"] == "email"), "חסר קישור תשלום דמו"
sms = [m for m in out if m["channel"] == "sms" and "/p/" in m["body"]]
assert sms and all(m["length"]["segments"] <= 2 for m in sms), "SMS ארוך מ-2 חלקים"
code = sms[0]["body"].split("/p/")[1].split()[0]
page = get(f"/p/{code}"); assert "לתשלום מאובטח" in page and "הפסקת תזכורות" in page
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
try:
    urllib.request.build_opener(NoRedirect).open(f"{base}/p/{code}/pay", timeout=5); loc = None
except urllib.error.HTTPError as e:
    loc = e.headers.get("location")
assert loc and loc.startswith("https://pay.example/gabi-demo"), loc
# הפעלה 125: סכום חריג בהדגמה — גל שרון, 2,490 במקום 24.90 ⇒ ממתינה לאישור מפורש + התראה בתיבה
odd = [r for r in json.loads(get("/reminders?status=pending_approval&view=summary"))
       if r["block_reason"] == "amount_check"]
assert len(odd) == 1, odd
pr = json.loads(get(f"/reminders/{odd[0]['id']}/preview"))
assert [(c["number"], c["amount_agorot"]) for c in pr["amount_check"]] == [("2009", 249000)], pr["amount_check"]
assert any(m["intent"] == "amount_check" for m in json.loads(get("/owner/inbox"))), "חסרה התראת סכום חריג"
print("✅ סכום חריג בהדגמה: חשבונית 2009 ממתינה לאישור «הסכום נכון» + התראה לבעל העסק")
ui = get("/ui"); assert 'id="debts"' in ui and 'id="kpis"' in ui
import os
if os.path.isfile("web/dist/index.html"):
    assert "גבי" in get("/app/"), "הממשק המעוצב לא מוגש ב-/app/"
    print("✅ הממשק המעוצב מוגש ב-/app/")
# עמוד החייב v2: ציבורי, בלי פרטי קשר. כפתור ניטרלי אחד + דומיין היעד (review חור 4)
pv = json.loads(get(f"/api/pay/{code}", {}))
assert pv["methods"] == ["page"] and pv["pay_host"] == "pay.example" and pv["open"] \
    and "phone" not in pv, pv
if os.path.isfile("web/dist/index.html"):
    assert '<base href="/app/">' in get(f"/pay/{code}", {}), "עמוד החייב לא מוגש"
    print(f"✅ עמוד החייב v2: /pay/{code} ({pv['amount']})")
# כניסת עובד מקצה לקצה: סיסמה שגויה ⇒ 401; סיסמה+קוד TOTP ⇒ טוקן סשן שעובד; יציאה ⇒ הטוקן נסגר
sys.path.insert(0, ".")
from app import totp
from app.demo import DEMO_NOW  # שעון הדמו קבוע ⇒ קוד ה-TOTP נגזר ממנו
def post(path, body, h=None):
    rq = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST",
                                headers={"content-type": "application/json", **(h or {})})
    try:
        return 200, json.loads(urllib.request.urlopen(rq, timeout=5).read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, None
sec = open(os.environ["DEMO_USER_SECRET_FILE"]).read().strip()
em, pw = os.environ["DEMO_USER_EMAIL"], os.environ["DEMO_USER_PASSWORD"]
assert post("/auth/login", {"email": em, "password": "wrong-password-1", "code": totp.code_at(sec, DEMO_NOW.timestamp())})[0] == 401
code_, res = post("/auth/login", {"email": em, "password": pw, "code": totp.code_at(sec, DEMO_NOW.timestamp())})
assert code_ == 200 and len(res["token"]) >= 32, (code_, res)
tok = {"Authorization": "Bearer " + res["token"]}
assert json.loads(get("/dashboard", tok))["totals"]["open_invoices"] == 8
post("/auth/logout", {}, tok)
try:
    get("/dashboard", tok); raise AssertionError("הטוקן עדיין תקף אחרי יציאה")
except urllib.error.HTTPError as e:
    assert e.code == 401, e.code
print("✅ כניסת עובד (מייל+סיסמה+TOTP): כניסה, גישה ויציאה עובדים מקצה לקצה")
d2 = json.loads(get("/dashboard"))
assert len(d2["series"]) == 8 and d2["totals"]["collected_agorot"] > 0, d2["totals"]
# הפעלה 139: הלקוח בחו״ל שילם $500 ⇒ הדולר בנפרד (other_currency + other בשבוע), ה-₪ בלי שינוי
assert d2["totals"]["collected_agorot"] == 210000, d2["totals"]
assert [(o["currency"], o["collected_agorot"]) for o in d2["totals"]["other_currency"]] == [("USD", 50000)], d2["totals"]
wk = [p for p in d2["series"] if p.get("other")]
assert len(wk) == 1 and wk[0]["collected_agorot"] == 210000 \
    and wk[0]["other"] == [{"currency": "USD", "collected_agorot": 50000}], d2["series"]
print("✅ גבייה במטבע אחר: 2,100 ₪ בגרף + $500 בנפרד (בלי המרה, בלי חיבור)")
# הפעלה 201 («הבא» 2 מ-200): שינוי הגדרות רגישות (קישור תשלום + Reply-To) ⇒ מייל לבעלים לכתובת הקודמת בלבד
def put(path, body):
    rq = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="PUT",
                                headers={"content-type": "application/json", **AUTH})
    return json.loads(urllib.request.urlopen(rq, timeout=5).read())
n0 = len(json.loads(get("/outbox"))["messages"])
se0 = json.loads(get("/dashboard"))["totals"]["sent_email"]  # הפעלה 204: מייל לבעלים לא נספר
put("/api/settings", {"payment_link": "https://pay.example/gabi-other", "email_reply_to": "new-owner@example.com"})
new = json.loads(get("/outbox"))["messages"][n0:]
alert = [m for m in new if m["channel"] == "email" and "שינוי בהגדרות רגישות" in (m.get("subject") or "")]
assert len(alert) == 1 and alert[0]["to"] == "owner@example.com", new
assert "pay.example/gabi-other" in alert[0]["body"], alert[0]["body"]
assert not any(m.get("to") == "new-owner@example.com" for m in new), "המייל נשלח לכתובת החדשה"
assert any(m["intent"] == "settings_changed" for m in json.loads(get("/owner/inbox"))), "חסרה התראה בתיבה"
assert any(a["action"] == "settings_changed_email_sent" for a in json.loads(get("/audit")))
put("/api/settings", {"payment_link": "https://pay.example/gabi-demo", "email_reply_to": "owner@example.com"})
se1 = json.loads(get("/dashboard"))["totals"]["sent_email"]
assert se1 == se0, f"המייל לבעלים נספר כ«מייל שנשלח» בדשבורד: {se0} ⇒ {se1}"
assert len(json.loads(get("/outbox"))["messages"]) - n0 == 2, "ב-/outbox צריכים להיות 2 מיילים לבעלים (שינוי+החזרה)"
print("✅ שינוי הגדרות רגישות: מייל לבעלים ב-/outbox לכתובת הקודמת (owner@), לא לחדשה + התראה בתיבה; «מיילים שנשלחו» בדשבורד ללא שינוי")
# הפעלה 547 (בדיקות, «הבא» מ-539): לקוח עם חוב בשני מטבעות — 1,200 ₪ + $300 (אבי מזרחי, בדוי). שתי החשבוניות
# נוצרות ב-mock (webhook «מסמך נוצר» ⇒ סנכרון), ואז שתי הודעות נכנסות מהלקוח:
#   «איך אפשר לשלם?» ⇒ נוקבים רק בסכום שהקישור באמת גובה (מנהל 499) + טיוטה לאישור + פעולה לבעלים על ה-$
#   «שילמתי 300 דולר» ⇒ «חלקי ($300) מתוך 1,200 ₪ + $300» לבדיקת הבעלים — בלי המרה ובלי סגירה (מנהל 534)
def gpost(path, body):
    rq = urllib.request.Request(gi + path, data=json.dumps(body).encode(), method="POST",
                                headers={"content-type": "application/json"})
    return json.loads(urllib.request.urlopen(rq, timeout=5).read())
MX = {"id": "dcl11", "name": "אבי מזרחי (דמו)", "phone": "050-0000011", "emails": ["avi@example.com"]}
for i, amt, cur in ((11, "1200.00", "ILS"), (12, "300.00", "USD")):
    gpost("/_mock/documents", {"id": f"demo{i}", "number": str(2000 + i), "type": 305, "amount": amt,
                               "currency": cur, "documentDate": "2026-09-20", "dueDate": "2026-10-20",
                               "client": dict(MX)})
c_, sy = post("/sync", {}, AUTH)
assert c_ == 200 and sy["open"] == 10, (c_, sy)
t3 = json.loads(get("/dashboard"))["totals"]; t3o, oc = t3["open_agorot"], t3["other_currency"]
assert t3["open_invoices"] == 10 and t3o == 872530 + 120000, t3  # ה-₪ נכנס לשקלים, ה-$ לא מתחבר אליהם
assert [(o["currency"], o["open_invoices"], o["open_agorot"]) for o in oc] == [("USD", 1, 30000)], oc
c_, r1 = post("/inbound", {"channel": "sms", "sender": "050-0000011", "text": "איך אפשר לשלם?"}, AUTH)
assert c_ == 200 and r1["intent"] == "how_to_pay" and r1["tags"] == ["mixed_currency"], r1
assert r1["escalation"] == "normal" and not r1["auto_sent"] and r1["draft_id"], r1
assert any("$300" in a for a in r1["owner_actions"]), r1["owner_actions"]
dr = [x for x in json.loads(get("/conversation/drafts")) if x["id"] == r1["draft_id"]]
assert len(dr) == 1, dr
body1 = dr[0].get("body") or dr[0].get("text") or ""
assert body1.count("https://") == 1 and "את 1,200 ₪ בקישור" in body1 and "על $300 נשלח" in body1 \
    and "1,200 ₪ + $300" not in body1, body1
c_, r2 = post("/inbound", {"channel": "sms", "sender": "050-0000011", "text": "שילמתי 300 דולר"}, AUTH)
assert c_ == 200 and r2["intent"] == "paid_claim" and r2["tags"] == ["partial"] and not r2["auto_sent"], r2
assert "חלק ($300) מתוך 1,200 ₪ + $300" in r2["owner_summary"], r2["owner_summary"]
t4 = json.loads(get("/dashboard"))["totals"]
assert t4["open_agorot"] == t3o and t4["other_currency"][0]["open_agorot"] == 30000, t4  # טענה ≠ תשלום: אין סגירה
print("✅ חוב בשני מטבעות (1,200 ₪ + $300): «איך משלמים» ⇒ קישור רק ל-₪ + פרטים בנפרד ל-$ (טיוטה לאישור); "
      "«שילמתי 300 דולר» ⇒ חלקי מול ה-$, בלי המרה ובלי סגירה")
# הפעלה 548 (בדיקות, «הבא» 5 מ-547): הסדר תשלומים מקצה לקצה — רונית לוי (בדויה), חשבונית 1,800 ₪ ב-mock.
#   «אפשר לפרוס ל-3 תשלומים?» ⇒ הסדר מוצע (3 × 600 ₪, מדויק לאגורה), טיוטה לאישור — לא יוצא לבד
#   אישור הבעלים ⇒ approved (אישור שני ⇒ 409, אין הסדר כפול) · תשלום ראשון במקור (600 ₪, חלקי) ⇒ סנכרון ⇒
#   התקדמות 1/3 + «הבא» = תשלום 2; החשבונית נשארת פתוחה (שולם רק חלק) — בלי סגירה מוקדמת.
RL = {"id": "dcl12", "name": "רונית לוי (דמו)", "phone": "050-0000012", "emails": ["ronit@example.com"]}
gpost("/_mock/documents", {"id": "demo13", "number": "2013", "type": 305, "amount": "1800.00", "currency": "ILS",
                           "documentDate": "2026-09-25", "dueDate": "2026-10-25", "client": dict(RL)})
c_, sy = post("/sync", {}, AUTH)
assert c_ == 200 and sy["open"] == 11, (c_, sy)
c_, r3 = post("/inbound", {"channel": "sms", "sender": "050-0000012", "text": "אפשר לפרוס ל-3 תשלומים?"}, AUTH)
assert c_ == 200 and r3.get("plan_id") and not r3["auto_sent"], r3
pl = {p["id"]: p for p in json.loads(get("/plans"))}[r3["plan_id"]]
assert pl["status"] == "proposed" and pl["customer"] == RL["name"] and pl["currency"] == "ILS", pl
assert [i["amount_agorot"] for i in pl["installments"]] == [60000, 60000, 60000], pl["installments"]
c_, ap = post(f"/plans/{r3['plan_id']}/approve", {}, AUTH)
assert c_ == 200, (c_, ap)
c_, _ = post(f"/plans/{r3['plan_id']}/approve", {}, AUTH)
assert c_ == 409, f"אישור שני של אותו הסדר: {c_}"
gpost("/_mock/documents/demo13/partial", {"paid": 600})
c_, sy = post("/sync", {}, AUTH)
assert c_ == 200 and sy["open"] == 11, (c_, sy)   # שולם רק התשלום הראשון ⇒ החשבונית עדיין פתוחה
pl = {p["id"]: p for p in json.loads(get("/plans"))}[r3["plan_id"]]
pg = pl["progress"]
assert pl["status"] == "approved" and pg["done"] == 1 and pg["count"] == 3 and pg["paid_agorot"] == 60000 \
    and pg["next"]["n"] == 2 and pg["next"]["amount_agorot"] == 60000, pl
print("✅ הסדר תשלומים (1,800 ₪): «אפשר ב-3 תשלומים?» ⇒ 3 × 600 ₪ מוצע לאישור; אישור הבעלים (פעם אחת בלבד); "
      "תשלום ראשון במקור ⇒ 1/3, הבא = תשלום 2, החשבונית נשארת פתוחה")
# הפעלה 550 (בדיקות, «הבא» 2 מ-549): השלמת ההסדר — תשלום 2 (600 ₪ חלקי) ⇒ 2/3, הבא = 3, עדיין פתוחה;
#   תשלום 3 סוגר את החשבונית במקור (קבלה) ⇒ סנכרון ⇒ ההסדר completed (מנהל 552: כבר בסנכרון), 3/3, אין «הבא», החשבונית יורדת מהפתוחות.
gpost("/_mock/documents/demo13/partial", {"paid": 600})
c_, sy = post("/sync", {}, AUTH)
assert c_ == 200 and sy["open"] == 11, (c_, sy)
pl = {p["id"]: p for p in json.loads(get("/plans"))}[r3["plan_id"]]
pg = pl["progress"]
assert pl["status"] == "approved" and pg["done"] == 2 and pg["paid_agorot"] == 120000 \
    and pg["next"]["n"] == 3 and pg["next"]["amount_agorot"] == 60000, pl
gpost("/_mock/documents/demo13/pay", {})
c_, sy = post("/sync", {}, AUTH)
assert c_ == 200 and sy["open"] == 10, (c_, sy)   # התשלום האחרון סגר את החשבונית
# מנהל 552: ההסדר מסומן «הושלם» כבר בסנכרון (לא «מאושר 3/3» עד הבוקר); הריצה היומית לא משנה אותו
pl = {p["id"]: p for p in json.loads(get("/plans"))}[r3["plan_id"]]
assert pl["status"] == "completed" and pl["progress"]["done"] == 3, pl
c_, _ = post("/plan", {}, AUTH)
assert c_ == 200, c_
pl = {p["id"]: p for p in json.loads(get("/plans"))}[r3["plan_id"]]
pg = pl["progress"]
assert pl["status"] == "completed" and pg["done"] == 3 and pg["paid_agorot"] == 180000 and not pg.get("next"), pl
print("✅ השלמת ההסדר: תשלום 2 ⇒ 2/3 (הבא = 3, עדיין פתוחה); תשלום 3 סוגר במקור ⇒ ההסדר הושלם 3/3, "
      "החשבונית ירדה מהפתוחות")
# מנהל 554 (בדיקות, «הבא» 2 מ-553): הסדר שהוחמץ — יוסי כהן (בדוי), חשבונית 900 ₪, 3 × 300 ₪, אושר ולא שולם כלום.
#   השעון (DEMO_CLOCK=1, רק בשירות דמו) זז ליום האחרון של 7 ימי החסד ⇒ ריצת הבוקר ⇒ עדיין approved (בקרה, אין התראה);
#   עוד יום ⇒ missed + התראת plan_missed אחת ב«דורש טיפול» + audit; ריצה שנייה באותו יום לא מכפילה את ההתראה.
#   ההסדר של רונית (completed) לא נוגע. השעון זז רק כאן — בסוף הבדיקה, אחרי כל מה שתלוי בתאריך הדמו (TOTP/סשנים).
YK = {"id": "dcl14", "name": "יוסי כהן (דמו)", "phone": "050-0000014", "emails": ["yossi@example.com"]}
gpost("/_mock/documents", {"id": "demo14", "number": "2014", "type": 305, "amount": "900.00", "currency": "ILS",
                           "documentDate": "2026-09-25", "dueDate": "2026-10-25", "client": dict(YK)})
c_, sy = post("/sync", {}, AUTH)
assert c_ == 200 and sy["open"] == 11, (c_, sy)
c_, r4 = post("/inbound", {"channel": "sms", "sender": "050-0000014", "text": "אפשר לפרוס ל-3 תשלומים?"}, AUTH)
assert c_ == 200 and r4.get("plan_id") and not r4["auto_sent"], r4
c_, _ = post(f"/plans/{r4['plan_id']}/approve", {}, AUTH)
assert c_ == 200, c_
pm = {p["id"]: p for p in json.loads(get("/plans"))}[r4["plan_id"]]
assert pm["status"] == "approved" and [i["amount_agorot"] for i in pm["installments"]] == [30000] * 3, pm
from datetime import date as _d
missed_notes = lambda: [m for m in json.loads(get("/owner/inbox")) if m["intent"] == "plan_missed"]
today0 = _d.fromisoformat(json.loads(get("/dashboard"))["today"])
due1 = _d.fromisoformat(pm["installments"][0]["due"])
GRACE = 7
c_, adv = post(f"/demo/advance?days={(due1 - today0).days + GRACE}", {}, AUTH)
assert c_ == 200 and adv["trial_active"], (c_, adv)   # הניסיון נגמר ⇒ הסבב לא ירוץ ⇒ הבדיקה תיכשל בהסבר
c_, _ = post("/plan", {}, AUTH); assert c_ == 200, c_
pm = {p["id"]: p for p in json.loads(get("/plans"))}[r4["plan_id"]]
assert pm["status"] == "approved" and not missed_notes(), ("הוחמץ כבר ביום האחרון של החסד", pm)
c_, adv = post("/demo/advance?days=1", {}, AUTH)
assert c_ == 200 and adv["trial_active"], (c_, adv)
c_, _ = post("/plan", {}, AUTH); assert c_ == 200, c_
c_, _ = post("/plan", {}, AUTH); assert c_ == 200, c_   # ריצה שנייה באותו יום — אין התראה כפולה
plans_now = {p["id"]: p for p in json.loads(get("/plans"))}
pm = plans_now[r4["plan_id"]]
assert pm["status"] == "missed" and pm["progress"]["done"] == 0 and pm["progress"]["paid_agorot"] == 0, pm
assert plans_now[r3["plan_id"]]["status"] == "completed", plans_now[r3["plan_id"]]   # ההסדר שהושלם לא נוגע
mn = missed_notes()
assert len(mn) == 1, mn
print(f"✅ הסדר שהוחמץ (900 ₪, 3 × 300 ₪): ביום האחרון של {GRACE} ימי החסד עדיין פעיל; יום אחרי ⇒ «הוחמץ» "
      "+ התראה אחת לבעל העסק (גם בריצה שנייה); ההסדר שהושלם לא נוגע")
import http.client
hc = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=5); hc.request("GET", "/landing")
loc = hc.getresponse().getheader("location"); assert loc in ("/app/", "/ui"), f"/landing לא מפנה: {loc}"
print(f"✅ בדיקת ההדגמה עברה: {t}")
PY
# גיבוי מוצפן מתוזמן + שחזור (CLI אמיתי על DB קובץ זמני): snapshot ⇒ restore ⇒ אותו תוכן, ואין טקסט גלוי בקובץ
BK="$(mktemp -d)"
export COLLECT_MASTER_KEYS="demo:$(python3 -c 'import base64,os;print(base64.b64encode(os.urandom(32)).decode())')"
python3 - "$BK/src.sqlite3" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1]); c.execute("create table t(x text)"); c.execute("insert into t values ('סודי-דמו-123')"); c.commit()
PY
python3 -m app.backup snapshot "$BK/src.sqlite3" "$BK/snaps" 3 >/dev/null
SNAP="$(ls "$BK"/snaps/gabi-*.gbk | head -1)"
python3 -m app.backup restore "$SNAP" "$BK/restored.sqlite3" >/dev/null
python3 - "$BK" "$SNAP" <<'PY'
import sys
from app import dbcrypt
bk, snap = sys.argv[1], sys.argv[2]
assert dbcrypt.connect_existing(f"{bk}/restored.sqlite3").execute("select x from t").fetchone()[0] == "סודי-דמו-123"
assert "סודי-דמו-123".encode() not in open(snap, "rb").read(), "הגיבוי לא מוצפן"
if dbcrypt.mode() == dbcrypt.SQLCIPHER:   # שער 5: גם היעד המשוחזר מוצפן
    assert not dbcrypt.is_plaintext_sqlite(f"{bk}/restored.sqlite3"), "השחזור נכתב גלוי"
print("✅ גיבוי מוצפן + שחזור (CLI): תוכן זהה, אין טקסט גלוי בקובץ")
PY
rm -rf "$BK"
# מחיקת עסק שלם בסוף בטא (שער 8, CLI אמיתי): אין PII בקובץ אחרי, suppressions ו-audit נשארים, בלי אישור ⇒ לא נוגע
WP="$(mktemp -d)"
python3 - "$WP/live.db" <<'PY'
import sys
from app.db import DB
db = DB(sys.argv[1])
db.x("INSERT INTO customers(name,phone,email) VALUES('דנה-מחיקה','050-0007777','w@example.com')")
db.x("INSERT INTO suppressions(hash,channel,reason,created_at) VALUES('h1','sms','stop','t')")
db.conn.close()
PY
python3 -m app.wipe "$WP/live.db" >/dev/null 2>&1 && { echo "wipe רץ בלי --confirm"; exit 1; }
python3 -m app.wipe "$WP/live.db" --confirm WIPE >/dev/null
python3 - "$WP/live.db" <<'PY'
import sys
from app import dbcrypt
p = sys.argv[1]; c = dbcrypt.connect_existing(p)
if dbcrypt.mode() == dbcrypt.SQLCIPHER:
    assert not dbcrypt.is_plaintext_sqlite(p), "ה-DB אחרי wipe לא מוצפן"
assert c.execute("select count(*) from customers").fetchone()[0] == 0
assert c.execute("select count(*) from suppressions").fetchone()[0] == 1
assert "דנה-מחיקה".encode() not in open(p, "rb").read() and b"050-0007777" not in open(p, "rb").read(), "PII נשאר בקובץ"
print("✅ מחיקת עסק שלם (CLI): אין PII בקובץ, suppressions נשארו, בלי אישור לא נוגע")
PY
rm -rf "$WP"
# שער 5 · SQLCipher (רק כש-DB_ENCRYPTION=sqlcipher): מיגרציה של DB גלוי ⇒ מוצפן עם גיבוי מאומת, פעם שנייה מסרבת
if [[ "${DB_ENCRYPTION:-}" == "sqlcipher" ]]; then
  EN="$(mktemp -d)"
  DB_ENCRYPTION=off python3 - "$EN/live.db" <<'PY'
import sys
from app.db import DB
db = DB(sys.argv[1]); db.x("INSERT INTO customers(name,phone) VALUES('דנה-הצפנה','050-0008888')"); db.conn.close()
PY
  python3 -m app.db_encrypt "$EN/live.db" --confirm ENCRYPT --backup "$EN/pre.gbk" >/dev/null
  python3 -m app.db_encrypt "$EN/live.db" --confirm ENCRYPT >/dev/null 2>&1 && { echo "הצפנה כפולה לא נחסמה"; exit 1; }
  python3 - "$EN/live.db" <<'PY'
import sys
from app.db import DB
p = sys.argv[1]; raw = open(p, "rb").read()
assert raw[:16] != b"SQLite format 3\x00" and b"050-0008888" not in raw, "ה-DB לא מוצפן אחרי המיגרציה"
db = DB(p); assert db.encrypted and db.one("SELECT phone FROM customers")[0] == "050-0008888"
print("✅ SQLCipher: מיגרציה עם גיבוי מאומת, הקובץ מוצפן, נפתח במפתח, הצפנה כפולה נחסמה")
PY
  rm -rf "$EN"
fi
