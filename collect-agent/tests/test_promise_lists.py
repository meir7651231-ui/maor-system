"""רשימות ההבטחה (✓) — «אתה בשליטה», כרטיס המחיר, דפי הענף, ספריית הנוסחים — כל שורה מול הקוד.

השאלות והתשובות, הפוסטים ודפי הענף כבר נעולים (test_landing_claims / test_posts_claims / test_vertical_faq_claims),
אבל רשימות ה-✓ — המקום הכי בולט בדף — לא: «רק ללקוחות קיימים, על חשבוניות שלך», «הסרה… נכבדת מיד», «זיהוי
תשובות», «(יום 1, יום 7…, יום 14)», «עד 2 הודעות SMS». נועל: כל שורה בכל רשימה ממופה לבדיקה (שורה חדשה בלי
מיפוי ⇒ נכשל), וכל בדיקה רצה מול הקוד — «נכבדת מיד» אפילו מקצה לקצה על השירות האמיתי.
"""
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L = _load("test_landing_claims")
P = _load("test_posts_claims")
V = _load("test_vertical_faq_claims")


def _existing_customers_only():
    """תזכורת נבנית רק על חשבונית (invoice_id NOT NULL) — אין ייבוא רשימת אנשי קשר, אין פנייה למי שאין לו חשבונית."""
    schema = (ROOT / "app/db.py").read_text("utf-8")
    block = schema[schema.index("CREATE TABLE IF NOT EXISTS reminders"):]
    return "invoice_id INTEGER NOT NULL REFERENCES invoices(id)" in block[:400]


def _unsub_honoured_now():
    """מקצה לקצה: תזכורות → הלקוח מסיר בקישור → כל התזכורות שלו מבוטלות, ותכנון חדש לא יוצר לו."""
    svc = V._svc("barber")
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    rids = svc.plan()

    def cust(rid):
        return svc.db.one("SELECT i.customer_id c FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                          "WHERE r.id=?", (rid,))["c"]
    cid = cust(rids[0])
    svc.db.x("UPDATE customers SET email='client@example.com' WHERE id=?", (cid,))
    if not svc.unsubscribe(svc.new_unsub_token(cid)):
        return False
    # פסיקת משפט 15.12 §1: הסרה עוצרת את כל התזכורות **בכל הערוצים** ⇒ הטלפון וגם המייל ברשימת ההסרה
    if {r["channel"] for r in svc.db.q("SELECT channel FROM suppressions")} != {"sms", "email"}:
        return False
    rows = svc.db.q("SELECT r.status FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=?",
                    (cid,))
    return all(r["status"] == "cancelled" for r in rows) and not [x for x in svc.plan() if cust(x) == cid]


def _replies_detected():
    from app import conversation as c
    return (L._respond("שילמתי").intent == c.Intent.PAID_CLAIM and L._respond("הסר").intent == c.Intent.OPT_OUT
            and L._respond("אפשר בתשלומים?").intent == c.Intent.PLAN_REQUEST)


def _ladder():
    from app.service import STEP_OFFSETS_DAYS
    return STEP_OFFSETS_DAYS == (1, 7, 14) and L._max_three()


def _two_sms_parts():
    return "def test_library_is_fresh_against_product_templates" in (ROOT / "tests/test_template_library.py").read_text(
        "utf-8") and "sms_segments" in (ROOT / "marketing/library/build.py").read_text("utf-8")


def _morning():
    return (ROOT / "app/morning.py").is_file() and P._finds_unpaid_itself()


CLAIMS = {
    "לא יוצאת בלי שאישר": L._approve_each, "כל הודעה באישורך": L._approve_each,
    "כל הודעה מחכה לאישור שלכם": L._approve_each, "אתה מאשר כל הודעה": L._approve_each,
    "רק ללקוחות קיימים": _existing_customers_only, "הסכום נבדק לפני כל ש": L._amount_checked,
    "בין 08:00 ל-20:00": L._hours,
    "אפשרות הסרה, והיא נכבדת מיד, ב-SMS ובמייל": _unsub_honoured_now,
    "בלי איומים ובלי שיווק": P._no_threats_no_marketing, "בלי איומים": P._no_threats_no_marketing,
    "אנחנו לא מחזיקים כסף": L._no_money,
    "SMS ומייל עם קישור תשלום": L._channels_link_unsub,
    "ב-SMS ובמייל, עם קישור תשלום בכל הודעה": L._channels_link_unsub,
    "עם קישור לתשלום": L._channels_link_unsub,
    "עד 3 תזכורות לחשבונית": L._max_three, "(יום 1, יום 7 עם אפשרות לתשלומים, יום 14)": _ladder,
    "זיהוי תשובות": _replies_detected,
    "הצעות פריסה בלי ריבית": L._plan,
    "(קריאה בלבד)": L._read_only,
    "עד 2 הודעות SMS": _two_sms_parts,
    "ומכין את התזכורות האלה כל בוקר": _morning,
    "כולל מע״מ ככל שחל": L._price,
}


def _items():
    out = []
    static = (ROOT / "marketing/landing/index.html").read_text(encoding="utf-8")
    out += [("דף סטטי", x) for x in re.findall(r"<li>([^<]+)</li>", static)]
    tsx = (ROOT / "web/src/pages/Landing.tsx").read_text(encoding="utf-8")
    feats = tsx[tsx.index("export const PLAN_FEATURES"):]
    out += [("/app/ מחיר", x) for x in re.findall(r"^\s+'([^']+)',?$", feats[:feats.index("];")], re.M)]
    ctrl = tsx[tsx.index('<section id="control"'):]
    ctrl = ctrl[ctrl.index("{['"):ctrl.index("].map")]
    out += [("/app/ שליטה", x) for x in re.findall(r"'([^']+)'", ctrl)]
    vert = (ROOT / "marketing/landing/for/build.py").read_text(encoding="utf-8")
    out += [("דפי ענף", x) for x in re.findall(r"<li>([^<{]+)</li>", vert)]
    lib = (ROOT / "marketing/library/build.py").read_text(encoding="utf-8")
    out += [("ספרייה · אמון", x.strip()) for x in re.search(r'<p class="trust">([^<]+)</p>', lib).group(1).split("·")]
    out += [("ספרייה · CTA", re.search(r"(גבי מתחבר[^<]+)</p>", lib).group(1))]
    return out


def test_found_all_lists():
    where = {w for w, _ in _items()}
    assert {"דף סטטי", "/app/ מחיר", "/app/ שליטה", "דפי ענף", "ספרייה · אמון", "ספרייה · CTA"} <= where
    assert len(_items()) >= 25


@pytest.mark.parametrize("where,line", _items(), ids=[f"{w}·{t[:30]}" for w, t in _items()])
def test_every_promise_is_mapped_and_true_in_code(where, line):
    if line in ("בלי שיווק",):   # חלק מ«בלי איומים · בלי שיווק» בשורת האמון — נבדק יחד עם «בלי איומים»
        line = "בלי איומים"
    hits = [k for k in CLAIMS if k in line]
    assert hits, f"{where}: הבטחה בלי בדיקה מול הקוד — להוסיף ל-CLAIMS: «{line}»"
    for k in hits:
        assert CLAIMS[k](), f"{where}: «{k}» כבר לא נכון בקוד"


# ── פסיקות 15.12 + «אין סובלנות אוטומטית לתשלום-יתר» ⇒ אין הבטחה הפוכה באף נכס שיווקי ─────────────────────
# (א) «אל תפנו אליי»/הסרה: עוצרת הכול בכל הערוצים, וחידוש = רק בעל העסק, רק בבקשה מפורשת של הלקוח.
# (ב) תשלום-יתר («שילמתי 2400» על חוב 1,200, «פעמיים», «100.5%»): אין עיגול/קיזוז/החזר אוטומטי — כרטיס
#     `overpaid_claim` לבעל העסק, «לבדוק כמה התקבל בפועל».
FORBIDDEN = {
    "חידוש אוטומטי אחרי הסרה": r"(?:חוזרות|מתחדשות|ממשיכות)\s+לבד|חידוש\s+אוטומטי|מחדש\s+(?:לבד|אוטומטית)",
    "הסרה רק בערוץ אחד": r"הסרה\s+(?:רק\s+)?(?:מ|ב)-?SMS\s+בלבד|הסרה\s+רק\s+(?:מ|ב)מייל",
    "טיפול אוטומטי בתשלום-יתר": r"מחזיר\w*\s+(?:את\s+ה)?עודף|החזר\s+אוטומטי|מקזז\w*|זיכוי\s+אוטומטי"
                                r"|(?:סוגר|סוגרת|מסמן)\w*\s+(?:לבד|אוטומטית)\s+(?:את\s+)?(?:ה)?חשבונית",
}
ASSETS = [*(ROOT / "marketing").glob("*.md"), *(ROOT / "marketing/seo").glob("*.md"),
          ROOT / "marketing/landing/index.html", *(ROOT / "marketing/landing/for").glob("*.html"),
          ROOT / "marketing/library/index.html", ROOT / "marketing/faq/index.html",
          ROOT / "web/src/pages/Landing.tsx", ROOT / "team/messaging.md", ROOT / "team/beta-kit.md"]


@pytest.mark.parametrize("p", ASSETS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_promise_against_the_rulings(p):
    t = p.read_text(encoding="utf-8")
    bad = [f"{k}: «{m.group(0)}»" for k, rx in FORBIDDEN.items() for m in re.finditer(rx, t)]
    assert not bad, f"{p.relative_to(ROOT)}: {bad}"


def test_overpayment_goes_to_owner_not_auto():
    """הקוד: טענת תשלום-יתר ⇒ תג overpaid_claim, עצירה, אין שליחה אוטומטית."""
    from app import conversation as c
    d = L._respond("שילמתי 2400")   # החוב בהקשר: 1,800 ₪
    assert "overpaid_claim" in d.tags and d.auto_send is False and d.stop != c.Stop.NONE
