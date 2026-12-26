"""חבילת «גבי מחקר» לחתימת מאיר: שומר שהחבילה שלמה ושאין בה שום פרט אמיתי או שליחה.

הכרעות מאיר 6.11: בלי הרשמה, בלי פנייה לספק, בלי פרטים אמיתיים (placeholder בלבד),
ומחירי ספקים/זמינות API מסומנים כהערכה עד אימות.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RFQ = (ROOT / "team" / "sms-rfq-draft.md").read_text(encoding="utf-8")
PKG = (ROOT / "team" / "research-signoff.md").read_text(encoding="utf-8")
MARKET = (ROOT / "team" / "market.md").read_text(encoding="utf-8")

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
IL_PHONE = re.compile(r"(?<!\d)0(?:5\d|[23489]|7\d)-?\d{7}(?!\d)")


def test_rfq_is_unsent_draft_with_placeholders_only():
    assert "לא נשלחה" in RFQ and "טיוטה" in RFQ
    for ph in ("[שם החברה בע\"מ — placeholder]", "[000000000]", "[שם איש קשר]", "[טלפון]", "[מייל]"):
        assert ph in RFQ, ph
    assert not EMAIL.search(RFQ), "כתובת מייל אמיתית בטיוטה"
    assert not IL_PHONE.search(RFQ), "מספר טלפון אמיתי בטיוטה"
    assert "019" in RFQ and "InforU" in RFQ


def test_signoff_package_complete_and_nothing_sent():
    assert "שום דבר כאן לא נשלח" in PKG
    for item in ("בקשת הצעת מחיר ל-019", "בקשת הצעת מחיר ל-InforU",
                 "הנוסח במסך החיבור", "אימות מחירון morning"):
        assert item in PKG, item
    assert not EMAIL.search(PKG) and not IL_PHONE.search(PKG)
    # הנוסח הנוכחי (הכרעה) מצוטט כפי שהוא בקוד — לא משתנה בלי חתימה
    sign = (ROOT / "web" / "src" / "pages" / "Signup.tsx").read_text(encoding="utf-8")
    current = "ייתכן שנדרש מסלול Best ומעלה ב-morning; יש לאמת מול הספק"
    assert current in sign and current in PKG


def test_market_estimates_marked_unverified():
    assert "לא מאומת" in MARKET and "הערכה" in MARKET
    assert "₪119" in MARKET and "₪1,190" in MARKET and "כולל מע\"מ" in MARKET


def test_beta_profiles_30_are_profiles_only():
    """BACKLOG מחקר #3: 30 פרופילים — בלי שמות, טלפונים, מיילים או קישורים לעסק אמיתי."""
    txt = (ROOT / "team" / "beta-profiles-30.md").read_text(encoding="utf-8")
    rows = [ln for ln in txt.splitlines() if re.match(r"^\| \d+ \|", ln)]
    assert len(rows) == 30
    assert [int(r.split("|")[1]) for r in rows] == list(range(1, 31))
    assert not EMAIL.search(txt) and not IL_PHONE.search(txt)
    assert not re.search(r"https?://", txt), "קישור לעסק אמיתי"
    assert "אין כאן אף עסק אמיתי" in txt
    counts = {}
    for r in rows:
        slot = r.split("|")[2].strip().rsplit(" ", 1)[0]
        counts[slot] = counts.get(slot, 0) + 1
    assert counts == {"מספרה": 9, "מוסך": 6, "קליניקה": 6, "לקוח רו\"ח": 9}


def test_market_differentiation_consistent_with_competitor_table():
    """§1.6 קבע: SMS ושבת אינם בידול (iCount «נודניק» ₪29 שולח SMS; morning דוחה תזכורת אחרי שבת).
    שומר שה-TL;DR וההוכחות למסרים לא חוזרים להציג אותם כבידול המוביל."""
    tldr = MARKET.split("## 1.")[0]
    assert "iCount" in tldr and "SMS ושבת אינם בידול" in tldr
    proofs = next(ln for ln in MARKET.splitlines() if ln.startswith("- **שלוש הוכחות"))
    lead = proofs.split("**גם:**")[0]
    assert "SMS" not in lead and "שבת" not in lead, "SMS/שבת שוב בראש ההוכחות"
    assert "מאשר כל הודעה" in lead


def test_competitor_table_every_row_has_source_link():
    """BACKLOG מחקר: «עם ציטוט וקישור לכל שורה» — כל שורת מתחרה ב-§1.6 נושאת קישור https."""
    sec = MARKET.split("### 1.6")[1].split("**⚠️ מה זה משנה")[0]
    rows = [ln for ln in sec.splitlines() if ln.startswith("| **")]
    names = [r.split("|")[1].strip() for r in rows]
    for must in ("iCount", "SUMIT", "ריווחית", "EZcount", "Invoice4U"):
        assert any(must in n for n in names), must
    for r in rows:
        assert re.search(r"\]\(https://", r), f"שורה בלי קישור מקור: {r[:60]}"


def test_global_competitors_sourced():
    """§1.2: שורות Chaser/InvoiceSherpa/Paidnice נושאות קישור למחירון הרשמי ותאריך קריאה."""
    sec = MARKET.split("### 1.2")[1].split("### 1.4")[0]
    for name, url in (("Chaser", "chaserhq.com/pricing"), ("InvoiceSherpa", "invoicesherpa.com/pricing"),
                      ("Paidnice", "paidnice.com/pricing")):
        row = next(ln for ln in sec.splitlines() if ln.startswith(f"| **{name}**"))
        assert url in row and "נקרא 19.11.2026" in row, name


def test_fit_model_arithmetic_and_beta_verdicts():
    """market.md §3.6 (ביקורת: «האם נועה קהל יעד ב-₪119?»): נקודת האיזון נגזרת מההנחות הכתובות,
    וכל משבצת בטא מסומנת ✅/🟡/❌ — אם מישהו משנה הנחה בלי לעדכן את המסקנה, הבדיקה נכשלת."""
    m = re.search(r"fit-model: hour_value=(\d+) minutes_per_reminder=(\d+(?:\.\d+)?) "
                  r"reminders_per_open=(\d+(?:\.\d+)?) breakeven_gross=(\d+) breakeven_net=(\d+)", MARKET)
    assert m, "חסר סימון fit-model ב-§3.6"
    hour, mins, per_open, be_gross, be_net = (float(x) for x in m.groups())
    per_invoice = hour * mins / 60 * per_open
    assert round(119 / per_invoice) == be_gross
    assert round(101 / per_invoice) == be_net          # ₪119 כולל 18% מע"מ ⇒ ~₪101 נטו
    assert "נועה" in MARKET.split("### 3.6")[1].split("## 4.")[0] and "❌ **לא קהל יעד ב-₪119.**" in MARKET
    txt = (ROOT / "team" / "beta-profiles-30.md").read_text(encoding="utf-8")
    rows = [ln for ln in txt.splitlines() if re.match(r"^\| \d+ \|", ln)]
    verdicts = [r.split("|")[7].strip()[:1] for r in rows]
    assert len(rows) == 30 and set(verdicts) <= {"✅", "🟡", "❌"}
    counts = {v: verdicts.count(v) for v in "✅🟡❌"}
    assert f"✅ {counts['✅']} · 🟡 {counts['🟡']} · ❌ {counts['❌']}" in txt, counts


def test_sender_id_rules_documented_and_enforced_in_code():
    """market.md §4.7: כלל שם השולח (≤11 לטיניים, בלי עברית) מתועד עם מקור — וגם נאכף בקוד.
    אם הקוד יתחיל לקבל שם שולח בעברית/ארוך, או שהמסמך יאבד את המקור — נכשל."""
    from app.integrations.base import IntegrationError
    from app.integrations.sms import validate_sender
    sec = MARKET.split("### 4.7")[1].split("## 6.")[0]
    assert "עד 11 תווים" in sec and "בלי עברית" in sec and "textme.co.il" in sec
    assert "אימות זהות" in sec and "beta-kit" in sec
    assert validate_sender("StudioMeir") == "StudioMeir"
    for bad in ("סטודיו", "StudioMeir12", "Studio@Meir"):
        try:
            validate_sender(bad)
        except IntegrationError:
            continue
        raise AssertionError(f"שם שולח לא תקין התקבל: {bad!r}")
    assert "§4.7" in RFQ


def test_distribution_section_sourced():
    sec = MARKET.split("### 2.5")[1].split("## 3.")[0]
    assert "greeninvoice.co.il/integrations" in sec and "ניהול קליניקות" in sec
    assert "לא נעשתה שום פנייה" in sec


def test_research_handoffs_reference_existing_sections():
    """team/research-handoffs.md: כל ממצא מפנה לסעיף קיים ב-market.md, ולכל אחד יש סטטוס.
    ממצא שסומן ✅ כטופל אצל צוות אחר — מאומת בקבצים שלו (לא טענה ריקה)."""
    txt = (ROOT / "team" / "research-handoffs.md").read_text(encoding="utf-8")
    rows = [ln for ln in txt.splitlines() if re.match(r"^\| H\d+ \|", ln)]
    assert len(rows) >= 6
    headings = set(re.findall(r"^### (\d+\.\d+[א-ת]?)", MARKET, flags=re.M))
    for r in rows:
        refs = re.findall(r"§(\d+\.\d+[א-ת]?)", r.split("|")[5])
        assert refs, f"בלי הפניה ל-market.md: {r[:40]}"
        for ref in refs:
            assert ref in headings, f"§{ref} לא קיים ב-market.md"
        assert r.split("|")[6].strip().startswith(("פתוח", "✅")), r[:40]
    # H1 מצטט את beta-kit — הטקסט באמת שם (אחרת הממצא כבר לא רלוונטי)
    assert "בערך 10 דקות" in (ROOT / "team" / "beta-kit.md").read_text(encoding="utf-8")
    # H4 מסומן ✅ — ההתנגדות באמת מופיעה אצל מכירות ושיווק
    for f in ("sales.md", "messaging.md", "marketing.md"):
        assert "נודניק" in (ROOT / "team" / f).read_text(encoding="utf-8"), f
    assert "₪29" in (ROOT / "team" / "marketing.md").read_text(encoding="utf-8")
    # H7: המקורות הנוספים באמת קיימים בקוד
    src = (ROOT / "app" / "config.py").read_text(encoding="utf-8")
    assert all(k in src for k in ("icount", "rivhit", "ezcount"))
    # H3: ההגדרה פר-עסק קיימת בקוד
    assert "sms_sender_id" in (ROOT / "app" / "settings_api.py").read_text(encoding="utf-8")


def test_outreach_pack_ready_but_unsent_and_clean():
    """team/outreach-pack.md (הכרעת ראש צוות 5.12): פנייה לגורם אמיתי = מאיר. החבילה מוכנה,
    לא נשלחה, בלי פרטי אנשים, בלי הבטחה מסחרית; כל יעד מופיע עם «למה» ונוסח."""
    txt = (ROOT / "team" / "outreach-pack.md").read_text(encoding="utf-8")
    assert "לא נשלחה ולא תישלח" in txt
    assert not EMAIL.search(txt) and not IL_PHONE.search(txt)
    targets = re.findall(r"^\| P\d+ \| \*\*([^*]+)\*\*", txt, flags=re.M)
    assert len(targets) == 6 and targets[0].startswith("morning")
    # חמש מערכות הקליניקה הן בדיוק אלה שב-market.md §2.5 (לא המצאה)
    sec = MARKET.split("### 2.5")[1].split("## 3.")[0]
    for t in targets[1:]:
        assert t.strip() in sec, t
    for bad in ("עמלה של", "% מכל", "בלעדיות מובטחת", "מאושר על ידי morning"):
        assert bad not in txt.split("## נוסח P1")[1], bad
    assert txt.count("placeholder") >= 4
    # ההכרעה על שם השולח מתועדת במחקר ובקוד אין «גבי» בתבניות ה-SMS
    assert "שם השולח הוא לפי עסק" in MARKET
    from app import templates as t
    for st in list(t.STEPS) + list(t.STEPS_MULTI):
        assert "גבי" not in re.sub(r"לגבי", "", st.sms), st.key


def test_secondary_market_sourced_and_caveated():
    """market.md §2.6: גודל השוק המשני (ריווחית/EZcount) — כל נתון עם מקור, ונתון ישן מסומן ככזה."""
    sec = MARKET.split("### 2.6")[1].split("## 3.")[0]
    assert "rivhit.co.il/about-us" in sec and "50K+" in sec
    assert "calcalist.co.il" in sec and "9.6.2021" in sec and "ישן" in sec
    assert "worldwide" in sec and "בעולם, לא רק בישראל" in sec
    assert "לא נבדקה" in sec, "חסרה הסתייגות זמינות ה-API"
    # 7.12: עלות ה-API לפי המחירונים הרשמיים — ריווחית תוסף ₪199 ⇒ CSV; EZcount כלול אך «הפקת מסמכים»
    assert "199" in sec and "CSV בלבד" in sec and "hyp.co.il/digital-invoice-pricing" in sec
    assert "הפקת מסמכים" in sec and "קריאה" in sec
    # 7.12 (המשך): בתיעוד Hyp אין רשימת מסמכים ⇒ EZcount דרך CSV; קישור לתיעוד + הסתייגות Postman
    assert "inquireInvoice" in sec and "developers.hyp.co.il" in sec
    # 8.12: אוסף ה-Postman נקרא במלואו (9 endpoints, כולם הפקה/רשות המסים) ⇒ נשלל סופית
    assert "נשלל סופית" in sec and "1.4.5" in sec and "9 endpoints" in sec
    assert "documenter.getpostman.com/view/16363118/TzkyNLWB" in sec
    assert "לא נשלל" not in sec, "נשארה הסתייגות ישנה שהאוסף לא נקרא"
    assert "EZcount וריווחית, שתיהן דרך CSV" in sec
    assert "אם הקריאה נתמכת" not in sec, "נשארה המלצה ישנה ש-EZcount הוא מקור API"


def test_open_invoice_list_api_final_check():
    """market.md §2.7 (8.12): פסיקה לכל מערכת משנית: האם ה-API מחזיר רשימת חשבוניות פתוחות, עם מקור רשמי."""
    sec = MARKET.split("### 2.7")[1].split("## 3.")[0]
    # כל פסיקה נשענת על קישור לתיעוד הרשמי
    for url in ("apiv3.icount.co.il/api/v3.php/help/methods/doc",
                "api.rivhit.co.il/online/RivhitOnlineAPI.svc/help/operations/GetCustomerOpenDocuments",
                "docs.wizcloud.co.il", "app.swaggerhub.com/apis-docs/Wizcloud/Api",
                "api.h-erp.co.il/docs/exportintro"):
        assert url in sec, url
    # שמות ה-endpoints המדויקים (לא «יש API»)
    for ep in ("doc/search", "status", "Customer.OpenDocuments", "exportData", "getDoc"):
        assert ep in sec, ep
    # הפסיקות
    assert "iCount** | ✅" in sec and "ריווחית אונליין** | ✅" in sec
    assert "(H-ERP, H-Connect)** | ❌" in sec and "EZcount** | ❌ **נשלל סופית" in sec
    assert "חשבשבת ענן (WizCloud)** | 🟡" in sec
    # הסתייגויות חובה: קיים בתיעוד ≠ נבדק; ריווחית בלי customer_id; עלות ה-API בריווחית
    assert "לא אומר \"נבדק מול חשבון אמיתי\"" in sec
    assert "customer_id" in sec and "199" in sec
    # הקוד: חשבשבת לא מקור API (רק CSV), ו-iCount/ריווחית כן
    import app.integrations.sources as S
    assert "icount" in S.SOURCE_SYSTEMS and "rivhit" in S.SOURCE_SYSTEMS
    assert not any("hashav" in k or "wiz" in k for k in S.SOURCE_SYSTEMS)
    # 12.12: השאלות הפתוחות נסגרו מהתיעוד הציבורי, ומה שנשאר מסומן «דורש חשבון בדיקה»
    assert "icount.co.il/pricing" in sec and "Express" in sec and "כלול במסלול המלא" in sec
    assert "rivhit-api.readme.io/docs/closing-documents" in sec
    assert "return all open documents on the business" in sec
    assert "docs.wizcloud.co.il/docs/rest-api" in sec and "זהה" in sec
    assert "דורש חשבון בדיקה, ממתין למאיר" in sec
    assert "מה לא נבדק" not in sec, "נשארה רשימת שאלות פתוחות ישנה"


def test_onboarding_friction_research():
    """team/research-onboarding-friction.md (17.12): מקור לכל ממצא, R1–R8, פערים מהקוד, בלי פרטי אנשים."""
    doc = (ROOT / "team" / "research-onboarding-friction.md").read_text(encoding="utf-8")
    # מקורות רשמיים למה שנשען עליו
    for url in ("greeninvoice.co.il/help-center/generating-api-key", "greeninvoice.co.il/help-center/due-report",
                "inwise.co.il", "productideas.xero.com", "chaserhq.com", "paidnice.com"):
        assert url in doc, url
    assert "מוצג פעם אחת בלבד" in doc and "חיובים פתוחים" in doc
    for r in range(1, 9):
        assert f"**R{r}." in doc, f"R{r}"
    assert "תקציר, לא אומת" in doc and "לא נבדק" in doc, "חסר סימון של מה שלא אומת"
    # הפערים מבוססים על הקוד: הטקסט שמצוטט באמת שם
    signup = (ROOT / "web" / "src" / "pages" / "Signup.tsx").read_text(encoding="utf-8")
    # G1 טופל (גבי עיצוב 20.12, H10 R1): הנוסח השגוי ירד; המסמך מתעד את היישום
    copy = (ROOT / "web" / "src" / "lib" / "connectCopy.ts").read_text(encoding="utf-8")
    assert "בשלב הבא תדביק/י מפתח API" not in signup + copy and "אחרי ההרשמה, בהגדרות" in copy
    assert "יושם בעיצוב 20.12" in doc
    # G4 (שיווק, 20.12): הדף והמסמך מסונכרנים — טופל בדף ⇔ מסומן ✅ במסמך
    landing = (ROOT / "web" / "src" / "pages" / "Landing.tsx").read_text(encoding="utf-8")
    assert ("EZcount: דרך ייבוא קובץ CSV" in landing) == ("G4 ✅" in doc), \
        "G4: הדף והמסמך לא מסונכרנים — לעדכן את המסמך"
    # R7 נשען על הקוד: רענון לפני שליחה, ושישי 08–12
    service = (ROOT / "app" / "service.py").read_text(encoding="utf-8")
    assert "def _refresh_before_send" in service
    from datetime import time

    from app.policy import WINDOWS
    assert WINDOWS[4] == (time(8), time(12)) and WINDOWS[5] is None
    # בלי פרטי אנשים: אין מייל ואין טלפון ישראלי
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", doc)
    assert not re.search(r"\b0(?:5\d|[2-9])[-\s]?\d{7}\b", doc)
    # הסיכום ב-market.md מפנה למסמך
    assert "research-onboarding-friction.md" in MARKET.split("### 2.8")[1].split("## 3.")[0]


def test_mcp_section_sourced_and_cautious():
    """market.md §2.9 (20.12): MCP של morning/iCount — מקור רשמי לכל טענה, ובלי טענה שלא נבדקה על המתחרה."""
    sec = MARKET.split("### 2.9")[1].split("## 3.")[0]
    for url in ("greeninvoice.co.il/help-center/morning-mcp", "greeninvoice.co.il/mcp", "icount.co.il/mcp"):
        assert url in sec, url
    assert "Best ומעלה" in sec and "Advanced ומעלה" in sec and "בגרסת בטא" in sec
    assert "/mcp" in sec and "קריאה בלבד" in sec
    # מה שגבי עושה נשען על הקוד, ומה שלא נבדק על ה-AI מסומן ככזה
    assert "app/policy.py" in sec and "_refresh_before_send" in sec
    assert "לא נבדק" in sec and "לא טוענים" in sec
    from datetime import time

    from app.policy import WINDOWS
    assert WINDOWS[6] == (time(8), time(20)) and WINDOWS[4] == (time(8), time(12))
    # הסדר: לא לבנות עכשיו, הכרעה של מאיר
    assert "לא עכשיו" in sec and "מאיר" in sec


def test_handoff_closures_verified_in_files():
    """research-handoffs.md (20.12): כל סגירה ✅ של H1/H10-R4/H11/H12-מכירות — מאומתת בקבצים של הצוות המקבל."""
    root = ROOT
    def rd(p):
        return (root / p).read_text(encoding="utf-8")
    # H1: זמן ההקמה ב-beta-kit כולל את אימות שם השולח
    assert "אימות שם השולח ל-SMS" in rd("team/beta-kit.md")
    # H10 · R4: שרת + מסך
    assert '@app.get("/contact-coverage"' in rd("app/main.py") and "def contact_coverage" in rd("app/service.py")
    assert "contactCoverage" in rd("web/src/pages/Settings.tsx")
    # H10: תוויות המקורות תואמות את §2.6–§2.7
    labels = rd("web/src/lib/settings.ts")
    assert "ייבוא קובץ בלבד" in labels and "תוסף בתשלום" in labels
    # H11: EZcount בלי «בבדיקה» בדף הנחיתה
    assert "EZcount: דרך ייבוא קובץ CSV" in rd("web/src/pages/Landing.tsx")
    assert "EZcount: דרך ייבוא קובץ CSV" in rd("marketing/landing/index.html")
    # H12 (מכירות): ההתנגדות בתסריט ובחבילה
    for p in ("sales/call-script.md", "team/sales.md"):
        assert "אני פשוט אשאל את ChatGPT" in rd(p), p
    # H10 · R1/R2/R3/R7 (עיצוב ceee28d5): הנוסח במסך תואם את המחקר ואת הקוד
    copy = rd("web/src/lib/connectCopy.ts")
    assert "בשלב הבא תדביק/י מפתח API" not in rd("web/src/pages/Signup.tsx")
    assert "אחרי ההרשמה, בהגדרות" in copy and "מוצג פעם אחת בלבד" in copy and "חיובים פתוחים" in copy
    # R7: שישי בבוקר מותר (WINDOWS[4] = 08–12) ⇒ הנוסח לא שולל את שישי כולו
    assert "לא בשישי אחה״צ" in copy and "08:00 ל-20:00" in copy
    from datetime import time

    from app.policy import WINDOWS
    assert WINDOWS[4] == (time(8), time(12))


def test_competitor_prices_refreshed():
    """רענון 20.12: מחירון morning הרשמי נקרא ישירות; מחירי המתחרים נבדקו שוב.

    אם מישהו מחזיר את הטענה שהדף חוסם fetch, או מוחק את תאריך הבדיקה — נכשל.
    """
    text = MARKET
    s14 = text[text.index("### 1.4 morning"):text.index("### 1.4א")]
    assert "greeninvoice.co.il/pricing" in s14
    assert "20.12.2026" in s14
    assert "דף המחירים הרשמי חוסם" not in s14
    for price in ("348 ₪", "540 ₪", "888 ₪", "1,548 ₪", "155 ₪"):
        assert price in s14, price
    # שיוך ה-API למסלול עדיין לא מאומת — אסור להציג אותו כוודאי
    assert "🟡 API" in s14
    s12 = text[text.index("### 1.2 עולם"):text.index("### 1.4 morning")]
    assert s12.count("נבדק שוב 20.12.2026") == 3
    s16 = text[text.index("### 1.6"):text.index("### 1.3")]
    assert "icount.co.il/pricing" in s16 and "₪29 לחודש" in s16


def test_beta_kit_leftover_tracked():
    """שארית H11 ב-beta-kit (21.12): כל עוד סעיף הגישה מציג את ריווחית בלי «תוסף בתשלום»,
    חייבת להיות שורה פתוחה ב-BACKLOG תחת מכירות. אחרי התיקון — לסמן אותה ✅."""
    kit = (ROOT / "team" / "beta-kit.md").read_text(encoding="utf-8")
    backlog = (ROOT / "team" / "BACKLOG.md").read_text(encoding="utf-8")
    access = next(ln for ln in kit.splitlines() if ln.startswith("4. **גישה:**"))
    sales = backlog.split("## גבי מכירות")[1].split("\n## ")[0]
    still_open = "רווחית" in access and "תוסף בתשלום" not in access
    tracked_open = "- [ ] 🟡 **beta-kit: שארית H11" in sales
    assert still_open == tracked_open, "beta-kit ו-BACKLOG לא מסונכרנים לגבי שארית H11"
    # H10 R6 (26.12): המסך הראשון קיים (`cb39fa61`) ⇒ השורה סגורה. אם הכרטיס יוסר מהבית, הבדיקה נכשלת
    dash = (ROOT / "web" / "src" / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
    fp = (ROOT / "web" / "src" / "lib" / "firstPreview.ts").read_text(encoding="utf-8")
    assert "<FirstPreviewCard" in dash and "אף תזכורת לא נשלחת עד שתאשר/י אותה" in fp
    assert "- [x] ✅ **H10 R6" in backlog.split("## גבייה עיצוב")[1].split("\n## ")[0]
    design = backlog.split("## גבייה עיצוב")[1].split("\n## ")[0]
    assert "H10 R5" in design and "H10 R6" in design
    assert "H10 R5, חלק הסטטוס" in backlog.split("## גבי חיבורים")[1].split("\n## ")[0]
    # R5 נוסח: עד 25.12 היה חסום (אין מעבר-למייל בקוד). מאז חיבורים §37 (`33af809a`) המעבר אמיתי ⇒ ההרשמה אומרת
    # «עד שהאימות יסתיים, התזכורות יוצאות במייל» — רק כשה-SMS נבחר, ורק כל עוד השרת באמת עושה את זה.
    signup = (ROOT / "web" / "src" / "pages" / "Signup.tsx").read_text(encoding="utf-8")
    copy = (ROOT / "web" / "src" / "lib" / "connectCopy.ts").read_text(encoding="utf-8")
    assert "עד שהאימות יסתיים, התזכורות יוצאות במייל" in copy
    assert "{f.sms && <div" in signup and "SMS_VERIFY_NOTE" in signup
    note = copy.split("export const SMS_VERIFY_NOTE")[1].split(";")[0]
    assert "וידאו" not in note and "תעודה מזהה" not in note, "תהליך האימות אצל הספק לא מאומת (מסמך 019)"
    integ = (ROOT / "team" / "integrations.md").read_text(encoding="utf-8")
    assert "## 37. R5/H3" in integ, "ההבטחה נשענת על §37 — אם המעבר למייל הוסר, להחזיר את החסימה"
    svc = (ROOT / "app" / "service.py").read_text(encoding="utf-8")
    assert "sms_sender_unverified_email" in svc, "אין מעבר אוטומטי למייל בשרת ⇒ הנוסח בהרשמה לא נכון"
    assert "- [x] ✅ **H10 R5, חלק הנוסח" in design
