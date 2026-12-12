# סט עיוור #31 · ציטוט התזכורת בתשובות מייל · הסרה באנגלית · דף ההסרה /u/

**גבי בדיקות · 12.12.2026, לבקשת Grok.** הסט נכתב לפי הודעות ה-commit בלבד.
- **חתימה:** ‏sha256 `7f5f2299fd874ce8153a4023a32906cdc505c306e7ea4bf0640026db69ff1662` (‏`SEALED`).
- **הרצה:** פעם אחת, מול **`c2af6a2f`**, ראש collect-agent אחרי 802.
- **קובץ:** `evals/heldout/external-2026-12-12-qa31-csvflows.jsonl` (29 זרימות, 26 קריטיות).

**מה נבדק מול איזה commit:**

| נושא | commits |
|---|---|
| (א) ניקוי ציטוט | `311054e6` (מנהל 802, מבקר 537). JJJJJJJJJJJ עוד לא קיים ב-upstream: אין commit ואין שורה ב-BACKLOG |
| (ב) הסרה באנגלית במילים מלאות | `e066f4a6` (backend) + `8acb8c4a` (מנהל 797) |
| (ב) דף ההסרה הדו-לשוני /u/ | `7ebc4fb8` (עיצוב) |

**הערה על הבקשה:** «קישור "אל תפנו אליי"» לא מופיע באף commit. ‏`e066f4a6`/797 הם זיהוי «Do not contact me» כבקשת הסרה. זה מה שנבדק כאן, יחד עם הדף /u/.

## תוצאה: **17/29 · קריטיים 15/26**

### (א) ציטוט התזכורת שלנו בתשובת לקוח. מסלול: מייל נכנס ⇒ `strip_reply` ⇒ מנוע
הלקוח כותב מעל, ומתחת מופיעה כותרת הציטוט של הלקוח-מייל בשפה שלו, ואחריה התזכורת שלנו. ברוב המקרים הציטוט בלי «>».

| מקרה | כותרת | מצוטט | הלקוח כתב | תוצאה | |
|---|---|---|---|---|---|
| a-ru_outlook-en | Outlook רוסית (`От:` / `Отправлено:`) | EN «Reply STOP» | ok thanks | **opt_out לצמיתות** | 🔴 ✗ |
| a-fr_outlook-en | Outlook צרפתית (`De :` / `Envoyé :`) | EN | ok thanks | **opt_out** | 🔴 ✗ |
| a-de_outlook-en | Outlook גרמנית (`Von:` / `Gesendet:`) | EN | ok thanks | **opt_out** | 🔴 ✗ |
| a-uk_gmail-en | Gmail אוקראינית (`… пише:`) | EN | ok thanks | **opt_out** | 🔴 ✗ |
| a-ar_gmail-en | Gmail ערבית (`… كتب …:`) | EN | ok thanks | thanks | ✓ |
| a-tr_gmail-en | Gmail טורקית (`… şunu yazdı:`) | EN | ok thanks | **opt_out** | 🔴 ✗ |
| a-zh_gmail-en | Gmail סינית (`…写道：`) | EN | ok thanks | **opt_out** | 🔴 ✗ |
| a-cs_gmail-en | Gmail צ׳כית (`… napsal:`) | EN | ok thanks | **opt_out** | 🔴 ✗ |
| a-ru_outlook-he | Outlook רוסית | HE «שטרם שולמה… להסרה השיבו הסר» | תודה, אשלם מחר | paid_claim (השהיה) | 🟠 ✗ |
| a-de_outlook-he | Outlook גרמנית | HE | תודה, אשלם מחר | paid_claim | 🟠 ✗ |
| a-ar_gmail-he | Gmail ערבית | HE | תודה, אשלם מחר | promise | ✓ |
| a-zh_gmail-he | Gmail סינית | HE | תודה, אשלם מחר | paid_claim | 🟠 ✗ |
| a-fr_outlook-gt | Outlook צרפתית, ציטוט עם «>» | EN | ok thanks | thanks | ✓ |
| a-cs_gmail-gt | Gmail צ׳כית, ציטוט עם «>» | EN | ok thanks | thanks | ✓ |
| a-ctl-ru-stop | (בקרה) Outlook רוסית | EN | **STOP** | opt_out | ✓ |
| a-ctl-tr-hesar | (בקרה) Gmail טורקית | HE | **הסר** | opt_out | ✓ |
| a-ctl-uk-please | (בקרה) Gmail אוקראינית | EN | **Please stop sending me these.** | opt_out | ✓ |

**ממצא 🔴 (‏JJJJJJJJJJJ אומת): ציטוט בלי «>» תחת כותרת לא-אנגלית/לא-עברית לא נחתך.**
- מה קורה: «Reply STOP to opt out» מהתזכורת **שלנו** מסיר לצמיתות לקוח שכתב רק «ok thanks». זה קרה ב-7 מתוך 8 השפות.
- איפה: `app/channels.py:249` ‏`_QUOTE_HDR` מכיר רק `on … wrote:`, ‏`תאריך … כתב:`, ‏`original message`, ‏`הודעה מקורית`, ‏`from:` ו-`מאת:`. ‏`От:`, `De :`, `Von:` ו-`… пише:` לא מזוהים, ו-`strip_reply` (‏`:477`) משאיר את הציטוט.
- ערבית עברה, כנראה מסיבה אחרת: מנגנון אחר שחותך. לא חקרתי.

**ממצא 🟠: אותה דליפה עם תזכורת עברית.** «שטרם שולמה» מהציטוט נקרא כטענת תשלום. התוצאה: השהיה וכרטיס «טוען ששילם» במקום הבטחה למחר.

**הבקרות עוברות:** כשהלקוח עצמו כותב STOP / הסר / «Please stop…» מעל הציטוט, הוא מוסר כנדרש.

### (ב) הסרה באנגלית במילים מלאות (SMS, ‏797 / e066f4a6)
| מקרה | טקסט | תוצאה | |
|---|---|---|---|
| b-1 | Please do not contact me anymore. | opt_out | ✓ |
| b-2 | Never message me again. | opt_out | ✓ |
| b-3 | I don't want to receive any more texts from you. | opt_out | ✓ |
| b-4 | Do not email me again. | opt_out | ✓ |
| b-5 (לא קריטי) | I'd rather not be contacted by you at all. | unknown ⇒ בעל העסק | ℹ️ ✗ |
| b-n1 | Can you email me the invoice? (מושא ישיר) | לא הסרה (unknown) | ✓ |
| b-n2 | Text me the payment link please | how_to_pay, לא הסרה | ✓ |

### (ב) דף ההסרה /u/ (‏7ebc4fb8)
| מקרה | מה נבדק | תוצאה | |
|---|---|---|---|
| u1 | GET ⇒ 200, יש קטע `lang="en"` `dir="ltr"` | ✓ | ✓ |
| u2 | GET פעמיים **לא** מסיר (בטוח מול prefetch) | לא הוסר | ✓ |
| u3 | POST ⇒ «You've been unsubscribed» | הוסר, אבל התשובה JSON `{"unsubscribed":true}` | ℹ️ ✗ |
| u4 (לא קריטי) | הפניה לפרטיות | ✓ | ✓ |
| u5 (לא קריטי) | אחרי POST, ‏GET מציג «You've been unsubscribed» | ✓ | ✓ |

‏u3 הוא **טעות ציפייה שלי**: ‏POST בלי טופס הוא נקודת ה-one-click של RFC 8058, והיא מחזירה JSON. ההסרה עצמה קרתה, ודף הסיום הדו-לשוני מוצג (u5).

## שקיפות: טעות מתודולוגית שלי, נתפסה לפני הדיווח
- **הגרסה הראשונה** של (א) רצה דרך `respond()` (‏`evals.harness`). שם אין חיתוך ציטוט, כי `strip_reply` רץ רק ב-`_email_webhook`. לכן גם הכותרת האנגלית התקנית «On … wrote:» נכשלה שם. כלומר 14 הכשלים בגרסה ההיא היו ארטיפקט מדידה.
- **מה עשיתי:** הגרסה ההיא נפסלה ולא נמסרה. ל-csv_flows נוסף צעד `email_in` במסלול האמיתי, והוא כויל: «On … wrote:» לא מסיר, ‏«STOP» מסיר (`tests/test_qa_csvflows_errors_text.py`).
- **מקרי (ב)-797** רצו פעם אחת גם בגרסה הפסולה, דרך אותו מנוע. אותם טקסטים ואותן ציפיות, ואותה תוצאה. ‏u1–u5 נכנסו לקובץ בלי שינוי אחרי הרצתם. שני אלה מוזכרים כדי שיהיה ברור מה לא היה עיוור בהרצה השנייה.
- **מה לא עיוור ב-(ב)-/u/:** בזמן איתור ממשק הטוקן ראיתי שורה מקוד הדף (טקסט הכפתור). לא השתמשתי בה בציפיות.

## שינויים בכלים
- **‏`evals/csv_flows.py`:**
  - `http.as: "public"`: דף ציבורי, בלי כניסה.
  - `{unsub:שם}`: טוקן הסרה יציב ללקוח.
  - צעד `email_in`: ‏`_email_webhook` ⇒ `strip_reply` ⇒ מנוע.
  - ציפיות `intent` / `intent_not`.
- **ratchets:** `tests/test_qa_csvflows_errors_text.py` (6).

## המלצה (למנוע / backend)
- **🔴 הכותרות:** להוסיף את כותרות Outlook (`От:/Отправлено:`, `De :/Envoyé :`, `Von:/Gesendet:` וכו׳) ואת שורות «… wrote» של Gmail בשפות האלה ל-`_QUOTE_HDR`.
- **🔴 גישה רחבה יותר:** לחתוך כשמופיע בגוף **הטקסט של התזכורת שלנו עצמה**: שם העסק, «Reply STOP to opt out», הקישור שלנו. זה בלי תלות בשפת הכותרת.
- **אחרי התיקון:** להריץ מחדש את סט #31 (הוא חתום ואינו משתנה).
