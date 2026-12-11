# יום ה-sandbox: בדיקת החוזה מול חשבונית ירוקה (עמוד אחד)

**מה זה:** `scripts/gi_contract_check.py` מריץ את החוזה של `tests/test_gi_contract.py` מול חשבונית ירוקה אמיתית. **קריאה בלבד**, ובלי מפתחות בקוד.

## לפני (מאיר)
1. נרשמים ל-sandbox של morning ויוצרים מפתח API (id + secret).
2. ב-sandbox יוצרים 2–3 חשבוניות פתוחות (סוג 305 או 300) ללקוחות בדיקה עם טלפון ומייל, רושמים תשלום חלקי על אחת, ומוציאים זיכוי (330) על אחרת.

## הרצה (פקודה אחת)
```bash
cd collect-agent
GREENINVOICE_API_ID=<id> GREENINVOICE_API_SECRET=<secret> \
  python3 -I scripts/gi_contract_check.py --sandbox --json sandbox-report.json
```
הסוד נקרא רק מהסביבה, ולא מודפס ולא נשמר. בלי שני המשתנים לא יוצאת שום בקשה (קוד יציאה 2).

## מה שער העלייה (`python3 -m app.golive --gi-report … --sms-report …`) דורש מהדוח
- הדוח רץ מול היעד האמיתי (sandbox / «019 האמיתי»), ואין בו אף FAIL או סטטוס לא מוכר.
- **בדיקות חובה ב-PASS** (חסרה / SKIP / GAP ⇒ חסם): חשבונית ירוקה — `token_ok`, `search_shape`, `doc_get`, `map_all`, `iter_open`; 019 — `real_test_ok`, `real_bad_token`. GAP בבדיקה אחרת לא חוסם.
- **תוקף 30 יום** לפי השדה `started` בדוח. דוח ישן, בלי `started`, או עם מועד עתידי ⇒ מריצים שוב.
- דוח «הכול דולג» או PASS יחיד על בדיקה שולית כבר לא מספיק.
- **הדוח רץ על הקוד הנוכחי.** הסקריפט כותב בדוח `code` — טביעה של קובצי החיבור (`app/codemark.py`: ה-client, השכבה שמתחתיו, הסקריפט עצמו, והמודולים שה-client מייבא למיפוי ולבניית בקשה — `contact.py`, `jsonsafe.py`, ובחשבונית ירוקה גם `security.py` ו-`integrations/sources.py`; `config.py` לא נכלל) — והשער משווה אותה לקוד שעל הדיסק. שינוי באחד מהקבצים אחרי שהדוח רץ, או דוח בלי `code` (נוצר לפני הפעלה 761) ⇒ מריצים שוב. היפוך `CONTRACT_VERIFIED_019` לבדו לא פוסל את הדוח. השדה `commit` בדוח הוא לקריאה בלבד; השער לא משווה אותו, כי commit משתנה גם בעדכון מסמך.

## קריאת התוצאה
| סימון | משמעות | מה עושים |
|---|---|---|
| ✅ PASS | השרת מתנהג כמו שהקוד מניח | כלום |
| ⚠️ GAP | השרת שונה מההנחה, אבל זה לא שובר | מעדכנים את `app/gi_mock.py` כך שיתאים לשרת |
| ❌ FAIL | הקוד שלנו לא יעבוד מול השרת | מתקנים את `app/greeninvoice.py` ואת ה-mock, ואז `pytest tests/test_gi_contract.py` |
| ⏭ SKIP | בדיקת כתיבה (טופס תשלום, לקוחות, webhook), או שאין נתונים | בודקים ידנית באישור מאיר |

**קוד יציאה:** 0 = אין FAIL · 1 = יש FAIL · 2 = חסרים מפתחות.

## מה נבדק (17 בדיקות קריאה + 3 דילוגי כתיבה)
- **טוקן:** עם grant_type, בלי grant_type, סוד שגוי, בלי טוקן.
- **‏users/me.**
- **חיפוש מסמכים:** צורה, עימוד, תקרת pageSize, סוג פסול.
- **שדות המסמך שהמיפוי צריך:** dueDate, ‏amountDueVat, ‏linkedDocumentIds.
- **פרטי קשר:** במסמך עצמו, או השלמה מ-/clients/{id}.
- **‏GET /documents/{id}:** רענון לפני שליחה (ר-4), ו-404 למסמך שלא קיים.
- **‏map_document** על כל המסמכים.
- **‏iter_open_invoices:** נתיב הסנכרון של המוצר.
- **לקוחות:** חיפוש ושליפה.

## הוכחה שזה עובד היום (בלי sandbox)
```bash
python3 -I scripts/gi_contract_check.py                                     # mock בתוך התהליך
python3 -m app.gi_mock --port 8791 --seed demo &                             # או שרת HTTP אמיתי
python3 -I scripts/gi_contract_check.py --mock-url http://127.0.0.1:8791/api/v1
```
תוצאה נוכחית (mock בתוך התהליך, עם זיכוי מקושר, תשלום חלקי וקבלה מקושרת): **19 PASS · 0 GAP · 0 FAIL · 3 SKIP**. ב-sandbox צריך שיהיו זיכוי אחד ותשלום חלקי אחד, אחרת `doc_links` ידולג ו-`doc_fields` יסמן GAP. בנוסף, `tests/test_contract_check_script.py` מוודא שאין בקשות כתיבה, שאין סודות בפלט, שאין בקשות בלי מפתחות, וש-production נדחה.
