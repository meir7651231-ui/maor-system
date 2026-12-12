# החלטה משפטית · תבניות אנגליות (BACKLOG 305) + דף הסרה דו-לשוני — גבי משפט, 12.12.2026

> **טיוטה – לבדיקת עו״ד.** לבקשת Grok. בדיקה ידנית מול `team/legal-checklist-english-templates.md` על מה שקיים ב-collect-agent:
> `app/templates_en_draft.py` (STEPS_EN · STEPS_MULTI_EN · EN_REPLY_DRAFTS), הרינדור בפועל (`templates.fields` / `render_sms` / `render_email`) ו-`/u` ב-`app/main.py`.

## השורה התחתונה
| נושא | החלטה |
|---|---|
| **הנוסח האנגלי** (16 תבניות תזכורת + 8 תשובות) | ✅ **מאושר**, עם תיקון קטן אחד (ער״ן, §2.3) |
| **הפעלה** (העברה ל-`templates.py` / `EN_APPROVED_TEMPLATES`) | ⛔ **עדיין לא.** 4 חוסמים בתשתית הרינדור (§3). מה שהלקוח מקבל בפועל הוא SMS אנגלי עם הוראת הסרה **בעברית** |
| **דף הסרה דו-לשוני (design)** | ⏳ **אין צילומים לבדוק.** `docs/screens/design-u-bilingual-*.png` לא קיים בשום ענף (נבדקו כל הענפים המרוחקים 12.12). קבעתי מראש את הנוסח האנגלי המחייב (§4). אבדוק את הצילומים כשינחתו |

## 1. בדיקה אוטומטית
- `tests/test_engine_en_templates_draft.py` (13) מריץ את הבודק המשפטי על הטיוטה. ירוק.
- `tests/test_legal_english_render.py` (חדש) בודק **את מה שהלקוח מקבל אחרי רינדור**, לא את הנוסח הגולמי. xfail strict ⇒ יעבור כשחוסמים A–C ייסגרו.

## 2. בדיקה ידנית של הנוסח
### 2.1 תזכורות (STEPS_EN / STEPS_MULTI_EN) — ✅
- **זיהוי:** `{biz}` פותח כל SMS ומופיע בנושא ובחתימה ✓. אין «collections» / «on behalf of» ✓.
- **גילוי:** «has not been marked as paid» ✓ · «at no extra cost» ✓ · «last **automatic** reminder» + «The business owner will contact you personally» ✓ · «If you've already paid — thank you, please ignore this message» ✓. אין מועד, אין «debt», אין איום ✓. אותם שדות ושלבים כמו העברית ✓.
- «reply "installments"» מזוהה כבקשת פריסה (נבדק: `installments` ⇒ plan_request) ✓.

### 2.2 תשובות (EN_REPLY_DRAFTS) — ✅
- OPT_OUT: «no more **automatic** reminders», בלי בקשת תשלום ✓ · WRONG_PERSON: בלי שם וסכום ✓ · DISPUTE / PAID_CLAIM: מאשרות קבלה ועצירה, בלי טענה על החוב ✓ · CANT_PAY / PLAN_REQUEST: «נחזור אישית», בלי הצעה אוטומטית ✓ · WHO_IS_THIS: זהה לעברית ✓.
- **בלי שם הלקוח** (frame סטטי): ✅ מקובל. החובה היא זיהוי **המלווה**, והוא שם העסק ש-`frame` מוסיף. שם הלקוח הוא נימוס, לא חובה.
- **אין תבנית** ל-PROMISE / HOW_TO_PAY / MINOR: ✅ נכון. מועד או קישור קבועים בנוסח היו מטעים, וקטין לא מקבל תשובה. מה שאין לו תבנית הולך לכרטיס.

### 2.3 תיקון אחד — DISTRESS (מצוקה בלי סיכון אובדני)
- היום: «Eran emotional support is available 24/7 at 1201».
- **לתקן ל:** «ERAN (emotional first aid) is available 24/7 at 1201.»
- הנימוק: שם הארגון באותיות גדולות כפי שהוא מוצג באנגלית, ותיאור השירות כמו בעברית («עזרה ראשונה נפשית»). **לא לטעון שהקו זמין באנגלית**: לא אימתנו זאת, ואסור להבטיח שירות של צד שלישי (שאלה לעו״ד בסעיף 5).

## 3. ⛔ חוסמי הפעלה (נבדקו ברינדור בפועל, 12.12)
| # | מה הלקוח מקבל היום עם התבנית האנגלית | דרישה | חוק |
|---|---|---|---|
| **A** | SMS: «…To pay: https://… **להסרה השיבו הסר**» / «**להפסקה: בקישור**» (`fields()` ממלא `{stop}` מ-`STOP_REPLY`/`STOP_LINK` העבריים) | `{stop}` אנגלי: «Reply STOP to opt out» (2-way) / «To opt out: use the link» (שם שולח אלפאנומרי) | §30א — הוראת הסרה שהנמען מבין |
| **B** | מייל: בסוף הטקסט «**להסרה מתזכורות:** <קישור>»; HTML `dir="rtl"`, כפתור «**לתשלום**», פוטר «**הודעה אוטומטית מטעם** … **להסרה מתזכורות**» (`render_email` קבוע בעברית) | `render_email` לפי שפה: «To unsubscribe from reminders: <link>», כפתור «Pay», פוטר «Automated message on behalf of {biz}. Unsubscribe from reminders», `dir="ltr"` | §30א · הגנת הצרכן §2 |
| **C** | שם חסר ⇒ «Hi **שלום**,» / «**שלום**, invoice…»; `{plan_cta}` = «**פריסה/תשלום**:» ; `{name}` חסר ⇒ «**לקוח/ה יקר/ה**» | ברירות מחדל אנגליות: «Hi,» · «Installments/payment» · «Dear customer» | §2 — גילוי ברור |
| **D** | `template_version()` מגבבת רק STEPS + STEPS_MULTI | לכלול את הסטים האנגליים בהעברה ל-`templates.py` (הבודק נכשל אחרת) | ר-12 |

**תשובות השיחה (EN_REPLY_DRAFTS) לא תלויות ב-A–C:** `inbox` כבר מוסיף «Reply STOP to opt out» / «To opt out: <link>» (49bbd3ea). אפשר להפעיל אותן **לפני** התזכורות, אחרי תיקון §2.3: להעתיק ל-`EN_APPROVED_TEMPLATES`.

**ער״ן (סיכון אובדני, `CRISIS_REPLY`)** נשאר עברי, ויוצא מיד גם לכותב באנגלית (הכרעת 5.12). **עדיפות 1:** נוסח אנגלי קבוע:
> «We're very sorry to hear this. We've stopped all reminders — the payment doesn't matter right now. ERAN (emotional first aid) is available 24/7 at 1201. If there is immediate danger — call MDA 101.»
>
> (מאושר משפטית. אותו תוכן כמו העברית, בלי כסף ובלי קישור.)

## 4. דף ההסרה הדו-לשוני (`/u`) — הנוסח האנגלי המחייב (לבדיקת הצילומים כשינחתו)
מראה של העברית הקיימת ב-`app/main.py` (`unsubscribe_page` / `unsubscribe_done`). הדרישות:
1. **כותרת:** «{biz} — Stop reminders» (שם העסק ראשון: זיהוי המלווה).
2. **למה קיבלתם:** תרגום של `legal.why_you_got_this(biz)` (חשבונית שהופקה עבורכם אצל {biz}).
3. **גוף:** «Stop receiving automatic reminders about invoices? This applies to all channels (SMS and email). The invoice itself is not deleted, and the business owner may contact you personally.»
4. **כפתור יחיד:** «Yes, unsubscribe me» (POST). **שווה בבולטות לכפתור העברי.** בלי «Are you sure? You may miss important updates», בלי כפתור «Keep me subscribed» בולט יותר, בלי סימון מראש, ובלי בקשת סיבה כתנאי (§30א: הסרה בלי הכבדה).
5. **אחרי הסרה:** «You've been unsubscribed. You will no longer receive automatic reminders from {biz}. The business owner may contact you if needed.»
6. **פרטיות ופוטר:** גרסה אנגלית ל-`legal.privacy_html` ול-`draft_footer`, או לפחות שורה «Privacy notice (Hebrew)» עם קישור. אסור שהאנגלית תבטיח פחות או יותר מהעברית.
7. **כיווניות:** בלוק אנגלי `dir="ltr" lang="en"`, ושם עסק עברי בתוכו לא שובר את השורה.
8. **שפה אחת לא מסתירה את השנייה:** שתי השפות גלויות בלי לחיצה (או מתג שפה בולט). הכפתור שמסיר זהה בשתיהן (אותו POST).

**נבדק 12.12 (design):** ✅ מאושר 7/8, ו-G1 🟡 (אזהרת «הקישור אישי» באנגלית). פירוט: `team/legal-review-u-bilingual-2026-12-12.md`.

## 5. לעו״ד (שאלה חדשה ב-`legal/LAWYER-QUESTIONS.md`)
42. תבניות באנגלית לחייבים דוברי אנגלית: האם נדרש נוסח אנגלי גם לדף הפרטיות המלא, או שמספיק תקציר עם הפניה לנוסח העברי המחייב? והאם מותר להפנות דובר אנגלית לער״ן (1201) בלי לדעת אם הקו זמין באנגלית, או שצריך להוסיף קו בשפה האנגלית?
