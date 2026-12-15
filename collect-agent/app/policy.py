"""מדיניות-שליחה: מתי מותר לפנות לחייב. טהור — בלי DB ובלי רשת.

הכרעת מאיר (6.11.2026), לאישור עו"ד:
  • 08:00–20:00 · שישי וערב חג: 08:00–12:00 בלבד (בלי שישי אחה"צ) · שבת וחג — לא שולחים
  • לוח חגים מובנה (`HOLIDAYS`, יום טוב בלבד; חושב מלוח עברי) + ימי שקט (`QUIET_DAYS`: תשעה באב,
    יום הזיכרון, יום השואה) + חגים נוספים מהגדרות העסק
  • לכל היותר הודעה יזומה אחת ל-72 שעות לאותו לקוח
  • לכל היותר **3** תזכורות ללקוח לאפיזודת חוב, בהודעה מאוחדת על כל החשבוניות (הכרעת מאיר 7.11,
    critic 15.1; השם `MAX_REMINDERS_PER_INVOICE` נשמר לתאימות); אחריהן — עצירה והתראה לבעל העסק
  • opt-out / מחלוקת / הסדר פעיל / השהיה ⇒ עצירה מלאה
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

# מקור יחיד לאזור הזמן, ולא הגדרה: חלון 08–20, שבת והחגים מוגדרים לפי שעון ישראל, וגבי פונה רק
# לחייבים בישראל. (critic 3.5: היה גם `Settings.timezone`, שלא נקרא מאף מקום — הוסר כדי שלא ייראה
# כאילו אפשר לשנות אותו; test_critic_open_items נועל.)
TZ = ZoneInfo("Asia/Jerusalem")

DAY = (time(8), time(20))
SHORT = (time(8), time(12))       # שישי / ערב חג — בלי אחר הצהריים

# weekday(): שני=0 ... ראשון=6
WINDOWS: dict[int, tuple[time, time] | None] = {
    6: DAY, 0: DAY, 1: DAY, 2: DAY, 3: DAY,   # ראשון–חמישי
    4: SHORT,                                 # שישי
    5: None,                                  # שבת
}

# יום טוב (אין שליחה) ⇒ ערב החג (חלון קצר). חושב מלוח עברי (pyluach) ונבדק ב-test_policy.
# 5787–5789. לפני 1.9.2029 יש להאריך (בדיקה נופלת כשהטבלה עומדת להיגמר).
HOLIDAYS: dict[str, str] = {
    "2026-09-12": "ראש השנה", "2026-09-13": "ראש השנה", "2026-09-21": "יום כיפור",
    "2026-09-26": "סוכות", "2026-10-03": "שמיני עצרת",
    "2027-04-22": "פסח", "2027-04-28": "שביעי של פסח", "2027-06-11": "שבועות",
    "2027-10-02": "ראש השנה", "2027-10-03": "ראש השנה", "2027-10-11": "יום כיפור",
    "2027-10-16": "סוכות", "2027-10-23": "שמיני עצרת",
    "2028-04-11": "פסח", "2028-04-17": "שביעי של פסח", "2028-05-31": "שבועות",
    "2028-09-21": "ראש השנה", "2028-09-22": "ראש השנה", "2028-09-30": "יום כיפור",
    "2028-10-05": "סוכות", "2028-10-12": "שמיני עצרת",
    "2029-03-31": "פסח", "2029-04-06": "שביעי של פסח", "2029-05-20": "שבועות",
}
# ימי שקט (הכרעת מאיר 7.11.2026, critic 3.6.6): לא חג, אבל לא שולחים תזכורת תשלום —
# תשעה באב · יום הזיכרון לחללי מערכות ישראל · יום השואה. כמו חג: אין שליחה ביום עצמו, והיום שלפניו
# (שבו הצום/יום הזיכרון נכנס בערב) מקבל חלון קצר 08:00–12:00 — שמרני. חושב מלוח עברי, עם הדחיות:
#   • תשעה באב (ט׳ באב) שחל בשבת ⇒ נדחה ליום ראשון (י׳ באב)
#   • יום השואה (כ״ז בניסן): שישי ⇒ חמישי · ראשון ⇒ שני (חוק יום הזיכרון לשואה ולגבורה)
#   • יום הזיכרון (ד׳ באייר): חמישי/שישי ⇒ רביעי · ראשון ⇒ שני (חוק יום הזיכרון לחללי מערכות ישראל)
# בדיקה עצמאית מול לוח עברי מחושב: tests/test_owner_decisions_nov7.py.
QUIET_DAYS: dict[str, str] = {
    "2027-05-04": "יום השואה", "2027-05-11": "יום הזיכרון", "2027-08-12": "תשעה באב",
    "2028-04-24": "יום השואה", "2028-05-01": "יום הזיכרון", "2028-08-01": "תשעה באב",
    "2029-04-12": "יום השואה", "2029-04-18": "יום הזיכרון", "2029-07-22": "תשעה באב",
}
HOLIDAYS_VALID_UNTIL = date(2029, 8, 31)

MIN_GAP = timedelta(hours=72)
MAX_REMINDERS_PER_INVOICE = 3
MANUAL_ONLY_AFTER_DAYS = 3 * 365   # ר-7: חשבונית מעל 3 שנים ⇒ טיפול ידני בלבד
APPROVAL_VALID_DAYS = 7           # critic סבב 31: אישור תזכורת שחיכה מעבר לזה ⇒ חוזר לאישור


def invoice_too_old(r, today: date) -> bool:
    """ר-7: חשבונית (לפי תאריך ההנפקה, אחרת המועד) מעל 3 שנים ⇒ טיפול ידני בלבד."""
    born = r["issued"] or r["due"]
    return bool(born) and (today - date.fromisoformat(born)).days > MANUAL_ONLY_AFTER_DAYS
# מנהל 765 (מבקר 340🟡 ZZ): יתרה זניחה מהמקור (שארית עיגול — 0.01 ₪ / 0.50 ₪) אינה חוב שמזכירים עליו.
# מתחת ליחידת מטבע אחת (100 אגורות / סנטים) ⇒ אין תזכורת, רק כרטיס לבעל העסק. הסף — הכרעת בעלים; ברירת מחדל שמרנית.
NEGLIGIBLE_BALANCE_AGOROT = 100


def negligible_balance(amount_agorot) -> bool:
    """טהור. יתרה חיובית מתחת לסף ⇒ True. 0 / שלילי / לא מספר ⇒ False (מטופלים במקומות אחרים)."""
    return isinstance(amount_agorot, int) and not isinstance(amount_agorot, bool) \
        and 0 < amount_agorot < NEGLIGIBLE_BALANCE_AGOROT


# הפעלה 123: סכום חריג פי 50 ומעלה מהרגיל ללקוח (חציון חשבוניותיו האחרות, אותו מטבע, ≥2) = כנראה
# נקודה עשרונית במקום הלא נכון (12,000 במקום 120). לא שולחים בלי אישור מפורש של בעל העסק.
AMOUNT_OUTLIER_FACTOR = 50
AMOUNT_OUTLIER_MIN_AGOROT = 100_000   # מתחת ל-₪1,000 אין סיכון של דרישה מופרזת שמצדיקה עצירה
AMOUNT_OUTLIER_MIN_HISTORY = 2


def amount_outlier(amount_agorot: int, history: list[int]) -> int | None:
    """הסכום הרגיל (חציון, באגורות) אם `amount_agorot` חריג לעומתו, אחרת None. טהור.
    history = סכומי החשבוניות **האחרות** של הלקוח באותו מטבע (פתוחות וסגורות). פחות מ-2 ⇒ אין
    בסיס להשוואה ⇒ None (לא מנחשים על לקוח חדש)."""
    hist = sorted(a for a in history if a and a > 0)
    if len(hist) < AMOUNT_OUTLIER_MIN_HISTORY or amount_agorot < AMOUNT_OUTLIER_MIN_AGOROT:
        return None
    n = len(hist)
    med = hist[n // 2] if n % 2 else (hist[n // 2 - 1] + hist[n // 2]) // 2
    if med <= 0 or amount_agorot < med * AMOUNT_OUTLIER_FACTOR:
        return None
    return med


RETENTION_DAYS = 90                # ר-10: חוב סגור ⇒ מחיקה/התממה אחרי 90 יום (אלא legal hold)
OWNER_HOLDS = ("minor", "deceased", "insolvency")   # ר-6: סימון בעל העסק = השהיה קשה
# מנהל 815 (משפט 15.12 §2): «אל תפנו אליי» בניסוח מסויג ⇒ המנוע משהה (`soft_no_contact`) ופותח כרטיס. חידוש תזכורות
# אחרי בקשה כזו = הכרעה של בעל העסק (§30א(ד): סירוב «בכל דרך») ⇒ עובד/ת לא מחדש/ת, כמו השהיות ר-6.
SOFT_NO_CONTACT = "soft_no_contact"
OWNER_RESUME_ONLY = (*OWNER_HOLDS, SOFT_NO_CONTACT)
OWNER_RESUME_ONLY_HE = "רק בעל העסק יכול לחדש תזכורות אחרי שהלקוח/ה ביקש/ה שלא יפנו אליו/ה"
# מנהל 774: שליחה שנקטעה באמצע (send_unknown). ההודעה נרשמת ביומן היוצאים של גבי רק אחרי שהספק ענה ⇒ נפילה
# בחלון הזה = ההודעה יצאה ללקוח ואין אותה ביומן של גבי. היה «בדקו ב«יומן יוצאים»» בלבד ⇒ בעל העסק לא מצא,
# שלח ידנית ⇒ כפילות ללקוח. ההפניה היא גם ליומן של הספק (כמו 661 / 773). נוסח לבעל העסק בלבד.
SEND_CUT_CHECK_HE = ("הודעה שיצאה ברגע הקטיעה אולי לא נרשמה ב«יומן יוצאים» של גבי — בדקו גם ביומן ההודעות "
                     "של ספק ה-SMS/המייל לפני שליחה ידנית.")
# מנהל 777 (מבקר 516 · PPPPPPPPPP): הכרטיס נפתח («נמסר לספק… בלי אישור שיצא») ואז הספק ענה בסירוב ⇒ גבי יודעת
# שההודעה לא יצאה — הכרטיס לא ממשיך לשלוח את בעל העסק לחפש אותה ביומן של הספק.
SEND_CUT_REFUSED_HE = ("ובסוף ספק השליחה סירב לקבל את ההודעה — היא לא יצאה ללקוח. היא לא תישלח שוב אוטומטית; "
                       "אם צריך, שלחו אותה ידנית.")
SEND_CUT_SHORT_HE = "השליחה נקטעה באמצע — בדקו ב«יומן יוצאים» וביומן ההודעות של ספק ה-SMS/המייל"
# מנהל 778: הרמז הקצר אחרי שהספק סירב (המשך 777) — ההודעה לא יצאה, אין מה לחפש ביומנים.
SEND_CUT_SHORT_REFUSED_HE = ("השליחה נקטעה באמצע, וספק השליחה סירב לקבל את ההודעה — היא לא יצאה ללקוח "
                             "ולא תישלח שוב אוטומטית")
HOLD_HE = {"minor": "קטין/ה", "deceased": "נפטר/ה", "insolvency": "הליך חדלות פירעון"}   # מנהל 621/628
# critic סבב 166 (ברוח 153): השהיה מגינה ⇒ עמוד החייב (/p, /pay) בלי כפתור תשלום ובלי «פריסה»/«שילמתי».
# קטין / פטירה / חדלות פירעון / מצוקה — לא מבקשים כסף בלי עין אנושית. «הפסקת תזכורות» נשארת תמיד.
LANDING_HOLDS = (*OWNER_HOLDS, "distress")


@dataclass(frozen=True)
class Policy:
    holidays: frozenset[str] = frozenset()          # חגים נוספים מהגדרות העסק
    builtin: dict[str, str] = field(default_factory=lambda: {**HOLIDAYS, **QUIET_DAYS})

    def _is_holiday(self, d: date) -> bool:
        iso = d.isoformat()
        return iso in self.holidays or iso in self.builtin

    def window(self, d: date) -> tuple[time, time] | None:
        # review/hostile-review חור 10: אחרי סוף הלוח המובנה אין לנו מידע על חגים ⇒ fail-closed
        if self._is_holiday(d) or d > HOLIDAYS_VALID_UNTIL:
            return None
        win = WINDOWS[d.weekday()]
        if win and self._is_holiday(d + timedelta(days=1)):
            return SHORT  # ערב חג = כמו שישי
        return win

    def reason_closed(self, when: datetime) -> str | None:
        """למה אסור עכשיו (לתצוגה לבעל העסק), או None אם מותר."""
        local = when.astimezone(TZ)
        d = local.date()
        if d > HOLIDAYS_VALID_UNTIL:
            return "לוח החגים המובנה פג — יש לעדכן את policy.HOLIDAYS"
        if d.isoformat() in QUIET_DAYS and d.isoformat() in self.builtin:
            return f"יום שקט ({QUIET_DAYS[d.isoformat()]})"
        if self._is_holiday(d):
            return f"חג ({self.builtin.get(d.isoformat(), 'חג')})"
        if d.weekday() == 5:
            return "שבת"
        win = self.window(d)
        if not win:
            return "שבת"
        if not (win[0] <= local.time() < win[1]):
            return f"מחוץ לשעות {win[0]:%H:%M}–{win[1]:%H:%M}"
        return None

    def can_send_at(self, when: datetime) -> bool:
        return self.reason_closed(when) is None

    def next_allowed(self, when: datetime) -> datetime:
        """הרגע המותר הקרוב (כולל when עצמו)."""
        local = when.astimezone(TZ)
        for _ in range(0, 24 * 14):  # עד שבועיים קדימה
            if self.can_send_at(local):
                return local
            win = self.window(local.date())
            if win and local.time() < win[0]:
                local = local.replace(hour=win[0].hour, minute=0, second=0, microsecond=0)
                continue
            local = (local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        raise ValueError("לא נמצא חלון שליחה בשבועיים הקרובים")


def customer_blocked(*, opted_out: bool, disputed: bool, plan_active: bool,
                     paused: str | None = None) -> str | None:
    if opted_out:
        return "opted_out"
    if disputed:
        return "disputed"
    if plan_active:
        return "plan_active"
    if paused:
        return paused  # למשל paid_claim — עד שבעל העסק בודק ומחדש
    return None


def gap_ok(last_sent: datetime | None, now: datetime) -> bool:
    return last_sent is None or now - last_sent >= MIN_GAP
