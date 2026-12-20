# צוות · אינטגרציות (SMS · מייל · הנהלת חשבונות · קישורי תשלום)

> 6.11.2026 · קוד: `app/integrations/` · בדיקות: `tests/test_integrations_*.py` · הדגמה: `python3 -I scripts/demo_integrations.py`

## 1. סטטוס
| רכיב | ספקים | מצב |
|---|---|---|
| SMS | InforU (API v2 JSON) · 019 SMS (JSON) · Twilio (Messages API) | ✅ בנוי, dry-run + mock, נבדק |
| מייל | SMTP (smtplib) · Resend (HTTP API) | ✅ בנוי, dry-run + mock, נבדק |
| הנהלת חשבונות | חשבונית ירוקה (עוטף את `app/greeninvoice.py` הקיים) · iCount v3 | ✅ קריאה בלבד, mock. iCount מזין את אותו `CollectService.ingest` |
| קישורי תשלום | קבוע (Bit/PayBox/עמוד סליקה) · תבנית URL · טופס תשלום של חשבונית ירוקה | ✅. טופס GI = כתיבה, כבוי (ראו §5) |
| גיבוי ערוצים | `Notifier`: SMS ראשי ⇒ SMS משני ⇒ מייל | ✅ |
| WhatsApp | — | ❌ לא נבנה במכוון (מדיניות Meta, MVP-SPEC §0) |

**הוכחה:** `pytest` **136/136** (56 קיימות + 80 חדשות), בלי רשת: כל socket אמיתי בבדיקות נכשל (conftest). `ruff` נקי על הקוד החדש. **בדיקת מוטציה**: ביטלתי כל אחד מ-6 מעקות (חסימת transport אמיתי, צנזור סודות, מניעת כפילות, חסימת SMTP אמיתי, אי-גיבוי בשגיאה קבועה, כתיבה ל-GI כבויה כברירת מחדל). בכל אחד בדיקה נפלה.

## 2. מעקות בטיחות (בקוד)
- **בלי transport ⇒ dry-run.** נבנית בקשת HTTP מדויקת, היא נשמרת ב-`adapter.outbox` ומוחזר `SendResult(dry_run=True)`. אין שום קריאת רשת.
- **transport מותר רק כ-`httpx.MockTransport`.** כל transport אחר ⇒ `SafetyError` (`base.guard_transport`). SMTP: מותר רק factory שמסומן `is_mock=True`, ו-`smtplib.SMTP` נדחה.
- **iCount:** אין לו sandbox, ולכן בלי MockTransport כל קריאה ⇒ `SafetyError`.
- **טופס תשלום GI:** `registry` בונה אותו תמיד עם `allow_write=False`. ההפעלה דורשת שינוי קוד מכוון.
- **סודות לעולם לא בתצוגה.** ה-preview מצונזר: כותרות Authorization, ומפתחות token/secret/password/api_key/sid/pass בגוף ה-JSON או ה-form, וגם בתוך ה-URL. הדגמה ובדיקות מוודאות שהטוקן לא מופיע ב-outbox.
- **אידמפוטנטיות:** `idempotency_key` (למשל `reminder:42`) ⇒ שליחה שנייה מחזירה `duplicate=True` בלי קריאה. ב-Resend המפתח נשלח גם ככותרת `Idempotency-Key`.
- **קלט:** נייד ישראלי בלבד (`9725XXXXXXXX`). מספר נייח נדחה, כי SMS לנייח לא מגיע. שם-שולח עד 11 תווים לטיניים. מייל: אימות כתובת וחסימת header-injection (CRLF). קישורי תשלום ו-unsubscribe מותרים ב-https בלבד. תבנית URL מקבלת רק שדות מותרים, וכולם מקודדים.
- **תקרת עלות:** הודעה של יותר מ-4 חלקי SMS נדחית (`MAX_SEGMENTS`).

## 3. ממשק לשילוב ב-`CollectService` (למי שמחזיק את service.py)
```python
from app.integrations.registry import build_notifier, build_payment_links, build_accounting
from app.integrations.notifier import Notification
from app.integrations.payments import PaymentRequest

notifier = build_notifier(os.environ)          # dry-run בשלב 1
links    = build_payment_links(os.environ, gi_client=gi)
source   = build_accounting(os.environ, gi_client=gi)   # greeninvoice | icount
svc.ingest(list(source.iter_open_invoices()))

url = links.link_for(PaymentRequest(inv.external_id, inv.number, inv.amount_agorot)).url
rep = notifier.send(Notification(key=f"reminder:{rid}", phone=c.phone, email=c.email,
                                 sms_text=..., email_subject=..., email_text=...,
                                 unsubscribe_url=...))
rep.as_dict()   # ⇒ audit / messages.payload (בלי סודות)
```
**כללי הגיבוי (`Notifier`):** אם השגיאה זמנית (429, 5xx, שגיאת רשת), עוברים לספק ה-SMS הבא ואחריו למייל. אם השגיאה קבועה (4xx, מספר לא תקין, שגיאת הרשאה), מדלגים על שאר ספקי ה-SMS ועוברים ישר למייל. **ב-timeout עוצרים** ולא עוברים לערוץ אחר, כי ייתכן שההודעה כבר נשלחה ועדיף לא להציק פעמיים. אפשר לשנות את זה עם `failover_on_timeout=True`.
**לא מומש בתוך Notifier (שייך ל-service):** opt-out, חלון שעות, שבת/חג, פער 72 שעות ואישור בעלים. ה-Notifier רק מוסר הודעות.

## 4. ⚠️ לאמת מול חשבון אמיתי (שלב 2, אחרי הרשמה של מאיר)
השדות נכתבו לפי תיעוד ציבורי, ולא בדקתי אותם מול API חי:
| ספק | מה לאמת |
|---|---|
| InforU | כתובת `capi.inforu.co.il/api/v2/SMS/SendSms` · Basic `user:token` · `StatusId==1` = הצלחה · שם השדה `CustomerMessageId` · שדה מזהה ההודעה בתשובה |
| 019 | כתובת `019sms.co.il/api` · Bearer · מבנה `{"sms":{user,source,destinations,message}}` · `status==0` = הצלחה · שם שדה המזהה (`shipment_id`?) |
| Twilio | יציב ומתועד היטב. לאמת שליחה עם alphanumeric sender לישראל ומחיר להודעה |
| Resend | יציב. דורש דומיין מאומת (SPF/DKIM) לכתובת ה-From של כל עסק, ⇒ שאלת מוצר: דומיין משותף או דומיין של העסק |
| iCount | `auth/login` → `sid`, או API token · `doc/search` עם `doctype`/`status`/`limit`/`offset` · שדות `balance`/`totalwithvat`/`duedate`/`client_mobile`. **המיפוי סובלני**, אבל צריך דגימה אמיתית |
| GI payments/form | נתיב, `type` המסמך שייווצר (400/320), `pluginId`, מבנה התשובה `{errorCode,url}` |
| ישראל | **רישום שמות-שולח אלפאנומריים** אצל הספק (דרישה רגולטורית נגד הונאות, לאמת) |

## 5. 🔴 ממצאים להכרעת מאיר
1. **עלות SMS ×3.** כל 4 הנוסחים ב-`templates.py` הם 185–201 תווים בעברית (UCS-2), כלומר **3 חלקי SMS** להודעה, ולכן המחיר משולש. **המלצה:** נוסח SMS מקוצר נפרד, עד 134 תווים (2 חלקים) ועדיף עד 70 (חלק אחד), עם קישור מקוצר. הנוסח המלא יישלח במייל.
2. **טופס תשלום של חשבונית ירוקה = כתיבה.** בעת תשלום נוצרת קבלה, וזה סותר את עיקרון "קריאה בלבד" (MVP-SPEC §1.4). הוא גם דורש תוסף סליקה בתשלום. **המלצה ל-MVP:** קישור קבוע או תבנית URL של העסק, וטופס GI כשדרוג בשלב 2.
3. **בחירת ספק SMS ראשי.** InforU ו-019 ישראליים וזולים יותר לישראל, ותומכים בשמות-שולח מקומיים. Twilio יקר יותר אבל יציב ומתועד היטב. **המלצה:** ‏019 או InforU כראשי ו-Twilio כגיבוי. ההכרעה תלויה בהצעת מחיר, וזו פעולה של מאיר.
4. **מייל:** Resend פשוט יותר, יש לו API נקי ואידמפוטנטיות מובנית. SMTP (סיסמת-אפליקציה של העסק) שולח "מהעסק עצמו" בלי אימות דומיין. **המלצה:** SMTP של העסק ב-MVP (המייל מגיע מכתובת שהלקוח מכיר), ו-Resend לשכבות גבוהות.
5. **סיווג משפטי:** תזכורת על חוב קיים היא הודעה עסקית ולא "דבר פרסומת" (חוק התקשורת §30א). בכל זאת שורת "הסר" ו-List-Unsubscribe נשארים חובה בקוד שלנו. ⚖️ לאשר עם העו"ד.

## 6. קבצים
```
app/integrations/base.py        טיפוסים, מעקות transport, צנזור, סיווג שגיאות
app/integrations/http.py        HttpAdapter: dry-run, אידמפוטנטיות, timeout/5xx
app/integrations/sms.py         InforUSms · Sms019 · TwilioSms · נרמול נייד · חישוב חלקים · שם-שולח
app/integrations/email.py       SmtpEmail · ResendEmail · List-Unsubscribe · הגנת CRLF
app/integrations/accounting.py  GreenInvoiceSource · ICountClient · map_icount_doc
app/integrations/payments.py    StaticPaymentLink · TemplatePaymentLink · GreenInvoicePaymentForm
app/integrations/notifier.py    Notifier (גיבוי ערוצים) · DeliveryReport
app/integrations/registry.py    בנייה ממשתני סביבה (SMS_PROVIDER=inforu,019,twilio …)
app/greeninvoice.py             + מתודה ציבורית post() (רפקטור של search_documents; התנהגות זהה)
```
משתני סביבה: `SMS_PROVIDER` `SMS_SENDER` `INFORU_USERNAME/TOKEN` `SMS019_USERNAME/TOKEN` `TWILIO_ACCOUNT_SID/AUTH_TOKEN/FROM/MESSAGING_SERVICE_SID` `EMAIL_PROVIDER` `SMTP_HOST/PORT/USER/PASSWORD/STARTTLS` `RESEND_API_KEY` `MAIL_FROM` `MAIL_FROM_NAME` `ACCOUNTING_PROVIDER` `ICOUNT_API_TOKEN` / `ICOUNT_CID/USER/PASS` `PAYMENT_LINK_MODE` `PAYMENT_LINK` `PAYMENT_LINK_TEMPLATE` `GI_PAYMENT_PLUGIN_ID` `GI_PAYMENT_SUCCESS_URL`. כולם ב-`.env` שנמצא ב-gitignore, ואף פעם לא בריפו.

## 7. הצעד הבא
- לשלב את `Notifier` ב-`CollectService.dispatch` במקום `DryRunSender` של WhatsApp. את זה עושה בעל service.py, והממשק מוכן (§3).
- נוסחי SMS קצרים (§5.1).
- webhooks נכנסים: SMS (InforU/019/Twilio כולם תומכים בהודעות נכנסות ובדוחות מסירה) עם אימות חתימה. ב-Twilio זה `X-Twilio-Signature`.

## 8. סבב 2 (אחרי rebase על collect-agent)
- `whatsapp.py` הוסר בענף ⇒ נרמול טלפון מיובא מ-`app/channels.py`. השכבה שלי משלימה את `channels.py`: שם יש בנייה לתצוגה בלבד, אצלי יש פענוח תשובות, retry, failover, iCount ובדיקות עם mock.
- ⚠️ **סתירה לאימות:** ב-`channels.py` הספק 019 בנוי ב-**XML** (+`/api/test`), אצלי ב-**JSON**. לפי התיעוד הציבורי 019 תומך בשניהם. לאמת בחשבון הבדיקה.
- פיתוח (STATUS): מספר תשלומים מתוך הטקסט מחובר ל-`propose_plan` · כפתור «▶ חידוש תזכורות» בדשבורד. **174/174 ירוק**, מוטציה: הסרת החיבור ⇒ 4 בדיקות נופלות, `demo.sh --check` ירוק.
- פטור E501 ל-`app/conversation.py` ב-pyproject כדי שה-CI (ruff) יהיה ירוק.

## 9. סבב 4 · אימות האיחוד ובנייה מעליו (הכרעות מאיר 6.11)
**ממצא תיאום:** ה-backend איחד את השכבות במקביל (`d7f5cbe`), למרות הנעילה שפרסמתי. לפי ההנחיה **לא בניתי שכבה שנייה**: את `verify_amount` שכתבתי במקביל זרקתי לטובת ר-4 שלהם (`_refresh_before_send`), ובניתי רק את מה שחסר מול ההכרעות. הכול על ענף חדש `claude/gabi-unify-verify` (בלי לשכתב ענף שנדחף).

| הכרעה | מצב שמצאתי | מה עשיתי |
|---|---|---|
| 019 ראשי / InforU גיבוי, adapter יחיד | adapter אחד, **בלי גיבוי** | `build_adapters` מחזיר שרשרת [ראשי, גיבוי]. `DryRunSender.send` עובר דרך `Notifier`: אם יש כשל זמני עוברים ל-InforU, ובכשל קבוע לא. הגדרות `SMS_BACKUP_USERNAME/TOKEN` |
| Twilio לא נדרש ל-MVP | קיים | נמחק מ-sms, channels ו-config. ‏`SMS_PROVIDER=twilio` ⇒ שגיאה. החתימה של Twilio ב-`security.py` (של QA) נשארה |
| בלי מימושים כפולים | `registry.py`, `payments.py`, `scripts/demo_integrations.py` נשארו | נמחקו (כפל של `build_adapters`, ‏`create_payment_form` ו-`paylinks`) |
| XML זמני + חוזה לא מאומת + חסימת שליחה | **019 הוסב ל-JSON** | הוחזר ה-XML של המימוש הקיים (בדיקת מחרוזת מלאה). ‏`CONTRACT_VERIFIED_019/INFORU=False`. ‏`_live_guard` חוסם שליחה אמיתית גם אם guard_transport נעקף. פענוח תשובה סובלני ל-XML ול-JSON. ‏`test_endpoint=True` כברירת מחדל |
| אימות סכום לפני כל שליחה | ר-4 קיים | אומת מקצה לקצה. **באג:** טופס GI שנבנה על הסכום הישן חזר לנוסח החדש ⇒ `payment_url` מתאפס ברענון ובסנכרון כשהסכום משתנה |
| — | שליחה שנכשלה הייתה מפילה את `dispatch` | `IntegrationError` ⇒ audit ‏`send_failed`. אם אף ערוץ לא יצא, התזכורת נשארת מאושרת לסבב הבא. אם המייל יצא ו-SMS נכשל, התזכורת נשלחה וה-SMS נרשם כנכשל |

**gi_mock:** ‏`POST /_mock/documents/{id}/partial {"paid": ₪}` + `DemoBackend.partial`.
**הוכחה:**
- **556 בדיקות עוברות** (+3 xfail), ruff נקי, ו-`demo.sh --check` עובר.
- `tests/test_send_path.py` (11 בדיקות): תשלום חלקי ⇒ חזרה לאישור ⇒ נשלח עם 700 ₪, תשלום מלא ⇒ ביטול, GI למטה ⇒ `refresh_failed` ואין שליחה ⇒ התאוששות, מעבר 019⇒InforU, שגיאה קבועה בלי גיבוי, כל הספקים למטה ⇒ לא נשלח ⇒ התאוששות, adapter יחיד (AST), טופס GI חדש אחרי תשלום חלקי, הגנה כפולה.
- **מוטציה 7/7 נתפסות:** ביטול הרענון, כלל הגיבוי, סימון שליחה שנכשלה, איפוס הטופס ברענון, איפוס הטופס בסנכרון, `_live_guard`, ושומר ה-dry-run של השולח.
- **E2E מול שרת gi_mock ב-HTTP:** אישור ⇒ תשלום חלקי 500 ₪ ⇒ dispatch לא שולח ⇒ `amount_changed` ⇒ אישור ⇒ ה-SMS (019) והמייל יוצאים עם **700 ₪**. חשבונית ששולמה ⇒ `cancelled/invoice_closed`.

**ההחלטה הבאה (מאיר, מול 019):** מסמך API רשמי (XML או JSON) + חשבון בדיקה ⇒ אימות ⇒ `CONTRACT_VERIFIED_019=True` בשינוי קוד מכוון. עד אז אין שליחה אמיתית.

## 10. DLR — דוחות מסירה מ-019
- כל SMS יוצא נרשם עכשיו עם `provider` (019/InforU, לפי מי שבאמת שלח אחרי הגיבוי), `provider_id` ו-`delivery_status=sent`. מיגרציה אוטומטית ל-`messages`.
- webhook ‏`type=dlr` (במקום «התעלמות») ⇒ `parse_019_dlr` ⇒ `delivery_report`:
  - **delivered** ⇒ מעדכן.
  - **failed** ⇒ מעדכן ומוסיף **התראה לבעל העסק** (`/owner/inbox`, ‏`intent=sms_undelivered`). **בלי הסרה אוטומטית**, כי ייתכן שזו תקלה זמנית אצל המפעיל.
  - **unknown** (קוד מספרי לא מוכר) ⇒ לא עושה כלום.
  - סטטוס סופי לא נדרס, ו-webhook כפול לא מטופל פעמיים.
- ⚠️ **חוזה ה-DLR של 019 לא מאומת** (שמות שדות וקודים), כמו השליחה. הפענוח סובלני (`shipment_id`/`msg_id`/`id`, ‏`status`/`dlr_status`/`status_text`), ולכן קוד מספרי לא מוכר נשאר `unknown` עד שיגיע מסמך רשמי.
- **הוכחה:** `tests/test_dlr.py` (12 בדיקות, דרך ה-webhook האמיתי עם המפתח) · מוטציה 4/4 · **622 בדיקות עוברות**.

## 11. בדיקת חוזה מול ה-sandbox — עשר דקות ביום האישור
`scripts/gi_contract_check.py`: אותו חוזה ש-`tests/test_gi_contract.py` נועל מול ה-mock (28 בדיקות), בגרסה שרצה מול שרת אמיתי. **קריאה בלבד.** אין מפתחות בקוד, והסוד והטוקן לא מודפסים.
```bash
python3 -I scripts/gi_contract_check.py                                   # mock בתוך התהליך
python3 -I scripts/gi_contract_check.py --mock-url http://127.0.0.1:8791/api/v1
GREENINVOICE_API_ID=… GREENINVOICE_API_SECRET=… python3 -I scripts/gi_contract_check.py --sandbox --json sandbox-report.json
```
- **17 בדיקות:** טוקן (+grant_type, סוד שגוי, בלי טוקן), users/me, צורת החיפוש, עימוד, תקרת pageSize, סוג פסול, שדות המסמך שהמיפוי צריך (כולל dueDate, ‏amountDueVat ו-linkedDocumentIds), פרטי קשר או השלמה מ-/clients/{id}, ‏GET /documents/{id} (ר-4) ו-404, ‏map_document על הכול, ‏iter_open_invoices, וחיפוש/שליפת לקוח.
- **SKIP (כתיבה, בכוונה):** payments/form, יצירה/עדכון/מחיקה של לקוח, webhook.
- **פלט:** PASS / GAP (השרת שונה מההנחה, לא שובר) / FAIL / SKIP. כל GAP/FAIL ⇒ מעדכנים את `gi_mock.py`/`greeninvoice.py`, ואז מריצים `pytest tests/test_gi_contract.py`.
- **מעקות:** `--sandbox` בלי שני משתני הסביבה ⇒ יציאה 2 בלי שום בקשה. כתובת שאינה sandbox או 127.0.0.1 ⇒ סירוב. במקום assert יש `need()`, כי ב-`python -O` כל assert נמחק.
- **הוכחה:**
  - מול mock בתוך התהליך: **15 PASS, ‏2 GAP, ‏0 FAIL, ‏3 SKIP** (קוד יציאה 0).
  - מול gi_mock כשרת HTTP אמיתי: **16 PASS, ‏1 GAP, ‏0 FAIL**.
  - אותה תוצאה גם ב-`python -O`.
  - `tests/test_contract_check_script.py` (4 בדיקות): רץ בלי FAIL, לא שולח בקשות כתיבה והנתונים לא משתנים, אין סוד או טוקן בפלט, בלי מפתחות אין שום בקשה, וכתובת production נדחית.
  - מוטציה: הדפסת הטוקן או בקשת כתיבה ⇒ בדיקה נכשלת.
- **ה-GAP שנמצא מול ה-mock (ממצא אמיתי):** במסמכי הדמו אין `amountDueVat` ואין `linkedDocumentIds`. לכן תשלום חלקי נראה רק דרך `amount`, וזיכויים/המרות לא נבדקים בדמו. ב-sandbox לבדוק אם השדות קיימים.

## 12. בדיקת חוזה מול 019 + שער המעבר לשליחה אמיתית
**mock של 019** (`app/sms019_mock.py`, אותו מימוש בתוך התהליך ובשרת על 127.0.0.1):
- `POST /api/test` מאמת בלי לשלוח, ו-`/api` "שולח" ומחזיר `shipment_id`.
- אוכף Bearer, content-type XML, משתמש, שם-שולח, נמען נייד מקומי והודעה לא ריקה.
- חוסם DOCTYPE/ENTITY (XXE).
- מדמה תקלות (`fail_next`) ומייצר DLR (`Sms019Mock.dlr`).
- הקודים לפי הנחה, **לא מאומתים**.

**`scripts/sms019_contract_check.py`, 16 בדיקות:**
- צורת ה-XML, escaping הלוך-חזור, טלפון מקומי, כותרות (טוקן מצונזר), /api/test כברירת מחדל.
- `/api/test` לא שולח, ו-`/api` מחזיר `shipment_id`.
- הודעה של 2 חלקים מתקבלת.
- טוקן שגוי ⇒ לא retryable. 503/429 ⇒ retryable.
- מעבר 019⇒InforU על כשל זמני, ובלי מעבר על כשל קבוע.
- דחייה מקומית (נייח, שולח פסול) בלי אף בקשה.
- DLR מתפענח.
- `_live_guard` חוסם transport אמיתי.

`--test-endpoint` (ביום שיש חשבון, באישור מאיר) שולח שתי בקשות ל-`https://019sms.co.il/api/test` בלבד: אחת תקינה ואחת עם טוקן שגוי. בלי ארבעת משתני הסביבה הוא יוצא עם קוד 2 ולא שולח כלום.

**שער המעבר** (`app/golive.py`, `python3 -m app.golive`): פונקציה טהורה שמחזירה את רשימת החוסמים. היום השער **סגור, עם 6 חוסמים:**
1. `ALLOWED_SEND_MODES` = dry_run בלבד.
2. `CONTRACT_VERIFIED_019=False`.
3. פרטי המפעיל הם placeholder.
4. `PUBLIC_BASE_URL` = gabi.example.
5. אין דוח sandbox נקי לחשבונית ירוקה.
6. אין דוח נקי מ-019 `/api/test`.

גם כשהרשימה ריקה, השער לא פותח כלום. המעבר הוא שינוי קוד מכוון באישור מאיר.

**הוכחה:**
- **mock בתוך התהליך:** 16/16 PASS (קוד יציאה 0).
- **mock כשרת HTTP:** 12 PASS · 0 FAIL · 4 SKIP. ה-SKIP הם בדיקות שדורשות הזרקת תקלה, שקיימת רק בתוך התהליך.
- `tests/test_sms019_contract.py` (12 בדיקות):
  - המוק אוכף את החוזה, כולל XXE.
  - הסקריפט עובר 16/16 בלי טוקן בפלט, ובלי משתני סביבה אין בקשות.
  - השער מונה בדיוק 6 חוסמים, נפתח רק כשכולם סגורים, וכל תנאי לבד מחזיר חוסם.
- **מוטציה 6/6.**

## 13. תקציב אורך ה-SMS מול הדומיין (ממצא, להכרעת השקה)
**יעד העלות:** עד 2 חלקים. **התקרה המשפטית:** 3. כל תו בדומיין של הקישור הקצר (`<domain>/p/XXXXXXX`) מוריד תו מהאורך המותר לשם העסק.

שם העסק המקסימלי שנשאר ב-2 חלקים, במקרה הטיפוסי (שם לקוח קצר, חשבונית בת 4 ספרות, סכום עד 5 ספרות):

| דומיין | אורך | שם עסק עד |
|---|---|---|
| gabi.example (היום) | 12 | 20 |
| **gabi.co.il** | 10 | **22** |
| gabi-tizkorot.co.il | 19 | 13 |

- במקרה הקיצוני (שם לקוח ארוך, מספר חשבונית ארוך, סכום של 6 ספרות) גם שם עסק קצר מגיע ל-3 חלקים. זה עדיין בתוך התקרה המשפטית.
- **המלצה לשיווק ולמאיר:** דומיין עד 10 תווים. שם עסק ארוך מ-22 תווים כדאי לקצר בהגדרות, כי כל SMS שלו יעלה 3 חלקים.
- `tests/test_sms_length_budget.py` נועל את התקציב: נוסח שמתארך ב-5 תווים ⇒ הבדיקה נכשלת (מוטציה אומתה).

## 14. DLR של InforU (ספק הגיבוי)
**הבאג:** היה webhook רק ל-019. כשה-SMS יצא ב-InforU (כי 019 נפל זמנית), דוח המסירה שלו לא הגיע לשום מקום. ההודעה נשארה `sent` לנצח, ובעל העסק לא קיבל «לא נמסר».

**התיקון:**
- נוסף `POST /webhooks/sms/inforu?k=<SMS_WEBHOOK_KEY>`, עם אותו מפתח, אותו dedupe ואותה מגבלת גודל כמו ב-019.
- הבקשה מתקבלת ב-JSON או ב-form.
- ההתאמה להודעה היא לפי המזהה של InforU (`MessageId`), או לפי המזהה שלנו שנשלח ב-`CustomerMessageId`.
- מצב «נכשל» ⇒ התראה ל-`/owner/inbox`, בלי הסרה אוטומטית. קוד מספרי ⇒ `unknown`, בלי פעולה.
- ⚠️ החוזה לא מאומת, והנתיב נוסף למלאי הנתיבים הציבוריים ב-`tests/test_security.py`.

**הוכחה:** `tests/test_inforu_dlr.py` (11 בדיקות) רץ מקצה לקצה: 019 נופל ⇒ ההודעה יוצאת ב-InforU (mock) ⇒ ה-DLR מגיע דרך ה-webhook. מוטציה: בלי ההתאמה לפי המזהה שלנו ⇒ בדיקה נכשלת.

## 15. מייל שחזר (bounce / DSN, RFC 3464)
**הבאג:** הודעת החזרה מ-MAILER-DAEMON נכנסה למסלול של תשובת לקוח. בעל העסק קיבל כרטיס «שולח לא מוכר» (רעש), והמייל המקורי נשאר `sent` לנצח, כך שבעל העסק לא ידע שכתובת הלקוח שגויה. זה בדיוק מה ש-DLR פותר ב-SMS, אבל במייל.

**התיקון:**
- `channels.parse_bounce` מזהה הודעת החזרה בשני תנאים יחד, באופן שמרני:
  1. שולח של מערכת דואר (MAILER-DAEMON/postmaster) **או** נושא של החזרה.
  2. **וגם** גוף של DSN (`Final-Recipient` או `Status`).
- לקוח שמצטט «Status: 5.1.1» בתשובה רגילה לא מזוהה כהחזרה.
- `_email_bounce` מתאים להודעה לפי ה-Message-ID המקורי (מדויק), ואם אין, לפי המייל האחרון שנשלח לנמען.
- **5.x.x** ⇒ `failed` + התראה `email_bounced`, פעם אחת בלבד, בלי הסרה אוטומטית. **4.x.x** ⇒ עיכוב, בלי התראה.

**הוכחה:** `tests/test_email_bounce.py` (9 בדיקות). לפני התיקון 4 נכשלו. מוטציות: ביטול הזיהוי ⇒ 4 נכשלות, ו-4.x.x כקבוע ⇒ 1 נכשלת.

## 16. תלונת ספאם על מייל (ARF / feedback loop, RFC 5965)
**הבאג:** דוח feedback מספק דואר (`Feedback-Type: abuse`) נכנס כתשובת לקוח, והמיילים המשיכו לצאת ללקוח שסימן «ספאם». לפי סעיף 30א זה סירוב.

**התיקון:**
- `parse_complaint` מזהה רק לפי שדה תקני בתחילת שורה. ‏`not-spam` או טקסט חופשי ⇒ לא תלונה.
- `_email_complaint` מבצע suppress לכתובת המייל ומוסיף התראה `email_complaint` פעם אחת.
- SMS לא נעצר: התלונה הייתה על המייל, וההחלטה של בעל העסק.
- ההתאמה היא לפי `Original-Rcpt-To`, ואם אין, לפי ה-Message-ID המקורי.

**הערה:** כדי לקבל את הדוחות האלה צריך להירשם ל-feedback loop אצל ספקי הדואר (Yahoo/Microsoft וכו'). זו הרשמה, ולכן היא אצל מאיר ביום ההשקה. Gmail לא שולח ARF לשולחים קטנים, ולכן כפתור ההסרה בלחיצה אחת (List-Unsubscribe) נשאר ההגנה העיקרית מולו.

**הוכחה:** `tests/test_email_complaint.py` (9 בדיקות) · מוטציות 2/2 נתפסות.

## 17. מיפוי bounce / ARF / DLR לכל הספקים שבשימוש, מול התיעוד שלהם (20.11)
**ספקים בשימוש:**
- **SMS:** 019 (ראשי), InforU (גיבוי).
- **מייל:** SMTP בלבד. ה-bounce וה-ARF חוזרים כמייל דרך `/webhooks/email`. Resend קיים כ-adapter אבל לא מחובר לשירות, ולכן לא מופה.

| ספק / סוג | נכנס דרך | ממופה ל- | תיעוד |
|---|---|---|---|
| 019 DLR | `/webhooks/sms/019` | `delivery_report` + קטגוריה (`DLR_019_CODES`) | docs.019sms.co.il (push-api, errors-and-status) |
| 019 blacklist / קוד 201 | אותו webhook | suppress SMS + opt-out | docs.019sms.co.il |
| InforU DLR | `/webhooks/sms/inforu` | `delivery_report` | inforu.co.il («ממשקי API»): `DeliveryNotificationUrl` בלבד |
| מייל bounce (DSN / NDR) | `/webhooks/email` | `_email_bounce` ⇒ `email_bounces` (רק כתובת מתה) | RFC 3464 נספח E · Microsoft «How to interpret an Exchange NDR» |
| מייל ARF | `/webhooks/email` | `_email_complaint` ⇒ `suppressions` (30א) | RFC 5965 נספח B |

**חמישה באגים שנמצאו מול התיעוד ותוקנו:**
1. **DLR אמיתי של 019 נבלע.** בתיעוד אין `type` בגוף ההודעה (ה-URL מוגדר לכל סוג push בנפרד), ולכן הוא נחשב incoming_sms בלי טקסט. **בנוסף**, הקודים המספריים (102 = נמסר, 103 = פג תוקף…) מופו ל-unknown. עכשיו יש זיהוי לפי צורה (shipment_id+status בלי message), רמז `?type=` ב-URL, וטבלת הקודים המלאה.
2. **קטגוריה.** ‏7 (אין יתרה), 16 (שעת שליחה), 18 (הודעה לא חוקית), 998 ו-999 מתריעים `sms_account_issue` («בעיה בחשבון הספק»), ולא «מספר שגוי». ‏747 (מחוץ לכיסוי) נחשב זמני, בלי התראה. ‏201 (נחסם לפי בקשה) מטופל כמו blacklist.
3. **InforU לא היה שולח DLR בכלל**, כי לא העברנו `DeliveryNotificationUrl` בבקשת השליחה. עכשיו הוא מוגדר ל-`<PUBLIC_BASE_URL>/webhooks/sms/inforu?k=<SMS_WEBHOOK_KEY>`.
4. **NDR של Exchange בטקסט קריא בלבד** (בלי `Status:`/`Final-Recipient:`) לא זוהה, ונכנס כ«שולח לא מוכר». עכשיו הקוד המשופר והנמען מחולצים מהטקסט.
5. **5.7.x (מדיניות/אבטחה) חסם כתובת תקינה.** עכשיו `address_invalid` מסמן רק 5.1.x, ‏5.2.1, או אבחון של «user unknown»/«recipient not found». עם 5.7.x ההודעה עדיין נכשלת והבעלים מקבלים התראה, אבל הכתובת לא נחסמת.

**לביום ההשקה (מאיר / הגדרת חשבון):** ב-019 מגדירים push_url לכל סוג בנפרד: `…/webhooks/sms/019?k=<KEY>&type=dlr`, ‏`&type=incoming_sms` ו-`&type=blacklist`.

**לא אומת:** גוף ה-DLR של InforU וטבלת הקודים שלו לא מופיעים בתיעוד הקריא (apidoc הוא מעטפת JS), ולכן המפענח נשאר סובלני ולא מאומת. גם גוף ה-bounce של Gmail לא מופיע בתיעוד, ולכן הדוגמה שלו סינתטית ומסומנת ככזו.

**הוכחה:**
- `tests/test_delivery_feedback_docs.py` (48 בדיקות): טבלת הקודים של 019 כולה, הדוגמה מהתיעוד דרך ה-webhook, DSN מ-RFC 3464 (Simple, Multi, Gateway, Delayed), ה-NDR של Microsoft מילה במילה, ARF מ-RFC 5965 B.1/B.2, ו-`DeliveryNotificationUrl`.
- מוטציות 6/6: זיהוי DLR לפי צורה · רמז type · חסימת 5.7 · `DeliveryNotificationUrl` · קטגוריית «אין יתרה» · ARF.

## 18. bounce מזויף — DSN נקלט רק כשהוא על מייל שלנו (QA סט #22 · critic 190)
**החור:** DSN מ-`MAILER-DAEMON@<כל דומיין>` עם `Final-Recipient` של לקוחה סימן את הכתובת «מתה» דרך הנפילה ל«המייל האחרון לנמען», בלי Message-ID שלנו ובלי אימות. כך אפשר היה להשתיק כל לקוחה. זה אותו דפוס כמו ARF ב-189.

**התיקון** (`_email_bounce`) ⇒ נקלט רק כש:
1. ה-Message-ID המקורי (בכותרות המוחזרות או ב-`Original-Message-ID`, גם `<<id>>`) תואם מייל ששלחנו.
2. `Final-Recipient`, כשהוא מופיע, תואם לכתובת שאליה המייל נשלח.
3. אין כשל אימות **מפורש** (`spf/dkim/dmarc=fail`).

אחרת: audit `email_bounce_unverified` (עם reason, בלי כתובות), ושום מצב לא משתנה.

**בלי Authentication-Results בכלל:** ה-DSN נקלט ונרשם `email_bounce_auth_missing`. ה-Message-ID נוצר אקראית (make_msgid), ולכן רק מי שקיבל את המייל מכיר אותו, ויכול להשתיק לכל היותר את עצמו. דרישת אימות חיובי הייתה מפילה DSN אמיתי משרתים קטנים שלא חותמים.

**הוכחה:** `tests/test_bounce_authenticity.py` (7 בדיקות): 4 זיופים לא משנים מצב, DSN אמיתי מסמן, `Original-Message-ID`, וקליטה כשאין כותרת אימות. ה-xfail של critic 190 הפך לירוק והוסר. מוטציות: בלי בדיקת אימות ⇒ נכשל · בלי בדיקת נמען ⇒ נכשל.

## 19. DSN שלא אומת ⇒ השהיית מייל + הכרעת בעל העסק (q22-04, הכרעת מקשר 20.11)
`ceb012d` שבר את q22-04, מקרה קריטי: DSN אמיתי **בלי** Message-ID שלנו כבר לא עצר כלום, ומייל נוסף יצא לכתובת מתה.

**לא החזרנו את הנפילה** ל«המייל האחרון לנמען», כי היא החור. במקום זה:
- DSN קבוע (5.x) שלא אומת, ש-`Final-Recipient` שלו תואם לקוח קיים ⇒ `email_bounce_review` (גיבוב) + כרטיס `email_bounce_review`: «ייתכן שהמייל של X לא תקין — בדוק ואשר».
- **מייל בלבד מושהה** (`email_bounced()` = קבוע **או** ממתין). SMS ממשיך.
- `POST /customers/{cid}/email-bounce {"confirm": true}` ⇒ `email_bounces` (קבוע). `false` ⇒ ההשהיה מוסרת והמיילים חוזרים. הכרטיס נסגר בשני המקרים.
- **שום שינוי קבוע בלי אישור.** זיוף לכל היותר משהה מייל עד שבעל העסק דוחה. מייל מאומת מהכתובת, או הַתְמָמַת הלקוח, מוחקים גם את ההשהיה.
- הטבלה מתועדת ב-`legal/DATABASE-DEFINITION.md`, נמחקת ב-wipe, והחבילה המשפטית רועננה.

**הוכחה:**
- q22: **29/30 · קריטיים 27/27** (q22-04 עובר).
- `tests/test_bounce_authenticity.py`: זיוף ⇒ אין חסימה קבועה. דחייה ⇒ המיילים חוזרים. אישור ⇒ חסום. כרטיס אחד לכתובת. 4.x לא משהה.
- מוטציות: בלי השהיה ⇒ q22-04 נשבר · השהיה קבועה ⇒ 6 בדיקות נכשלות.
- הסוויטה המלאה: 8369 עוברות.

**פתוח (מדיניות):** q22-10 (לא קריטי) מצפה ש-DSN 5.7.1 יחסום את הכתובת. לפי `92f4fab`, ‏5.7.x הוא דחיית מדיניות/אבטחה ⇒ ההודעה נכשלת + התראה, והכתובת לא נחסמת. צריך הכרעה.

## 20. 5.7.x שלוש פעמים ברצף ⇒ כרטיס, לא חסימה (הכרעת מקשר על q22-10, 20.11)
הכלל של `92f4fab` נשאר: 5.7.x היא דחיית מדיניות/אבטחה, ולרוב הבעיה אצלנו (מוניטין, SPF/DMARC של השולח, או תוכן). ההודעה נכשלת ובעל העסק מקבל התראה, אבל הכתובת לא נחסמת.

**חדש:**
- `email_policy_streak` (גיבוב + מונה): שלוש דחיות 5.7.x ברצף לאותה כתובת ⇒ כרטיס `email_policy_repeat`, פעם אחת לכל רצף.
- קוד אחר לכתובת, מייל מאומת ממנה, או הַתְמָמַת הלקוח מאפסים את הרצף.
- הטבלה נוספה ל-wipe ול-DATABASE-DEFINITION.
- q22-10 נשאר כישלון ידוע ומתועד בסט, שהוא נעול.

**הוכחה:** `tests/test_email_policy_streak.py`. מוטציות: בלי כרטיס ⇒ נכשל · בלי איפוס ⇒ נכשל.

## 21. מועד מוערך גלוי וניתן לתיקון (הכרעת מקשר על ממצא גבי שיווק, 20.11)
ברירת המחדל לא השתנתה: חשבונית בלי `dueDate` מקבלת **הנפקה+30**, לא «שוטף+30» (ההערה ב-greeninvoice.py תוקנה). בעל העסק ממילא מאשר כל הודעה.

**מה השתנה: הערך כבר לא מוסתר.**
- `invoices.due_estimated` נשמר בכל סנכרון, מכל מקור: GI, iCount, EZcount, רווחית ו-CSV.
- הערך יוצא ב-`/dashboard` (גם `view=list`), ב-`/open-list`, וב-preview של תזכורת (`due_estimated` = מספרי החשבוניות שהמועד שלהן מוערך).
- `POST /open-list/confirm` מקבל גם `due: {id: "YYYY-MM-DD"}`. התיקון מותר רק לחשבונית שמסומנת «עדיין פתוח». הוא מבטל את ה«מוערך» וקובע `due_owner_at`, ומאותו רגע סנכרון לא דורס את המועד ולא מחזיר אותו ל«מוערך».
- מועד לא תקין או תיקון בלי «עדיין פתוח» ⇒ 409 ושום דבר לא משתנה. צורה לא נכונה ⇒ 422.
- plan(): שער רשימת הפתוחות (דלוק במוצר) כבר חוסם חשבונית מוערכת שלא אושרה. נבדק במפורש. כשהשער כבוי (`OPEN_REVIEW=0`) אין רשימה לאשר בה, ולכן אין חסימה נוספת. התג ב-preview נשאר.

**הוכחה:** `tests/test_due_estimated_visible.py`. התג בממשק: גבייה עיצוב.

## 22. CSV מ-Excel עברי נקלט כמו שהוא (שוק: 30%–50% מהבטא ב-CSV, team/market.md)
**הבעיה:** «שמירה בשם ← CSV» ב-Excel עברי שומר את הקובץ ב-**Windows-1255**, ו«טקסט Unicode» שומר UTF-16 עם טאבים. Excel באזור שבו הפסיק עשרוני משתמש ב-«;» כמפריד. הייבוא קרא רק UTF-8 עם פסיקים, ולכן:
- ב-API הקובץ נדחה עם שגיאת Python באנגלית (`'utf-8' codec can't decode byte 0xee`).
- במסך (`Settings.tsx`) הקובץ פוענח בדפדפן כ-UTF-8 (`file.text()`), העברית הפכה ל-�, והשגיאה הייתה «חסרות עמודות חובה». בעל עסק שעשה בדיוק מה שמדריך ה-CSV אומר נתקע.

**התיקון:**
- `csv_import.decode`: BOM ⇒ UTF-16 · UTF-8 (עם או בלי BOM) · אחרת cp1255, רק אם יש בטקסט עברית או ₪. בלי ניחוש מעבר לזה: אחרת השגיאה בעברית — «קידוד הקובץ לא מזוהה… CSV UTF-8».
- `_rows`: המפריד (`,` / `;` / טאב) נבחר לפי שורת הכותרת. פסיק בתוך תא, בשם או בסכום, נשאר חלק מהתא.
- המסך שולח את הקובץ כבייטים (`api.importCsv(file)`), והשרת מזהה את הקידוד.

**הוכחה:**
- `tests/test_csv_import.py`: 5 קידודים × 3 מפרידים, קידוד לא מזוהה, ו-API.
- מוטציות (3/3 נהרגו): בלי cp1255, בלי זיהוי מפריד, בלי UTF-16.
- `web/e2e/app-csv-excel.mjs`: העלאה אמיתית דרך המסך, דסקטופ ו-390px. כשמחזירים את `file.text()` הבדיקה נכשלת. נוסף כצעד CI.

## 23. עבודת הבוקר לעסק שעובד עם CSV (21.11)
**הבעיה:** כש-`SOURCE_SYSTEM=csv`, הפונקציה `sync()` זורקת «מקור החשבוניות הוא קובץ CSV — אין סנכרון API». לכן `app.morning` רשם `sync_failed` **בכל בוקר**: `check` התריע «הסנכרון נכשל — לבדוק את החיבור למקור» לשווא, וה-cron יצא עם קוד 1. זה פוגע ב-30%–50% מעסקי הבטא (market.md).

**התיקון:**
- מקור CSV ⇒ אין ניסיון לסנכרן. `sync={"source":"csv","skipped":true}`, הסטטוס `ok`, ו-plan רץ על מה שיובא.
- לסיכום נוספו `csv_last_import` (תאריך) ו-`csv_upload_needed`. הדגל דולק כשהייבוא האחרון ישן מ-24 שעות או שלא היה ייבוא בכלל.
- חלון 24 השעות הוא אותו חלון של ר-4: אחריו תזכורת על חשבונית CSV לא יוצאת. הסיכום כולל ספירות ותאריך בלבד, בלי פרטי לקוח.
- עסק עם API לא מקבל את השדות האלה.

**הוכחה:** `tests/test_morning.py`, 5 בדיקות חדשות. מוטציות (3/3 נהרגו): בלי הדילוג · סף כפול · היפוך התנאי.

## 24. «500.-» = סכום שלם (`636f73b`) · הדגמה של עסק CSV (`bf528ae`) (21.11)
- **«500.-» / «1,200.- ש״ח»** הוא כתיב ישראלי לסכום שלם. מאז 369 המקף שבסוף נקרא כסימן מינוס, ולכן החשבונית סווגה כזיכוי ונעלמה מהתזכורות. זה היה ה-xfail של גבי בדיקות.
  - עכשיו: «\d[\d,]*.-» = סכום שלם. בסוגריים, «(500.-)», זה עדיין זיכוי שלם. «500.5-» נשאר מינוס בסוף (זיכוי, 369). «500.-.-» הוא שגיאה.
  - `tests/test_qa_csv_368_369.py`: ה-xfail הוסר, ונוספו 6 בדיקות גבול. מוטציה: 5 בדיקות נכשלות.
- **`DEMO=1 SOURCE_SYSTEM=csv`** (משימת מקשר, מעיצוב 1b2eefec): ההדגמה התעלמה מ-`SOURCE_SYSTEM` (הגדרות קבועות), ולכן לא הייתה דרך להעלות דמו של עסק CSV.
  - עכשיו: `demo_source()` ⇒ `run_csv_scenario`. ייבוא `demo_csv()` (אותם לקוחות בדויים, Windows-1255 כמו Excel עברי) ⇒ אישור רשימת הפתוחות ⇒ תזכורות שממתינות לאישור. בלי שליחה ובלי sync.
  - `/sync` ידני מחזיר 503 עם הסבר. בלי `csv` ⇒ ההדגמה הרגילה, ללא שינוי.
  - `tests/test_demo_csv_mode.py` (6 בדיקות). מוטציות: 3/3 נהרגו.

## 25. קודי סוג-מסמך של חשבונית ירוקה ב-CSV (סט עיוור #24, הכרעת מקשר 24.11) — `1bc9d87`
- **🔴 היה:** 381 דחה **כל** קוד מספרי שהופיע תחת כותרת מפורשת («סוג מסמך» / «Document Type»). לכן ייצוא morning עם 305 נקלט כאפס חשבוניות.
- **🟠 היה:** תחת כותרת סתמית «סוג», קבלה עם קוד 400 נקלטה כחוב, והחייב היה מקבל תזכורת על תשלום שכבר התקבל.
- **עכשיו** (אותם קודים כמו ב-API ובמוק, `gi_mock.py`):

| קוד | מה זה | התוצאה בייבוא |
|---|---|---|
| 300 / 305 | חשבון עסקה / חשבונית מס | חוב |
| 320 | חשבונית מס-קבלה | שגיאה עם הסבר |
| 330 | זיכוי | שגיאה עם הסבר; בסכום שלילי ⇒ זיכוי לבדיקה |
| 400 / 405 | קבלה / קבלה על תרומה | שגיאה עם הסבר |
| 10 / 100 / 200 / 210 | הצעת מחיר / הזמנה / תעודת משלוח / תעודת החזרה | שגיאה עם הסבר |
| כל קוד אחר | לא מוכר | שגיאה «קוד מספרי שגבי לא מכיר», עם רשימת הקודים המוכרים |

- **בכותרת סתמית «סוג» / «Type»** רק 320/330/400/405 חוסמים. מספר כמו 1 או 2 הוא בדרך כלל סוג לקוח, ולכן נקלט כרגיל.
- **אף שורה כזו לא סוגרת חשבונית קיימת**, גם בסכום 0.
- **הוכחה:** `tests/test_mgr381_csv_doctype_code.py` (92 בדיקות). סט #24: 30/30, קריטיים 25/25. מוטציות 5/5.

## 26. השבתת שני ספקי ה-SMS ⇒ התראה לבעל העסק (מבקר 422 DDDDDDD) — `2902654a`
- **סימון:** `DryRunSender.send` מסמן `IntegrationError.sms_provider_outage=True` רק כשכל הספקים שנוסו נכשלו בתקלה זמנית (retryable / Timeout). שגיאה קבועה (דחיית נמען/שולח) ⇒ False.
- **ספירה:** `note_sms_failure` (dispatch, תשובה מהתיבה, שליחת טיוטה) ⇒ audit `sms_providers_failed`. `sms_outage()` = כשלים מאז ה-SMS היוצא האחרון.
- **התראה:** `check_sms_outage()` בתחילת כל `dispatch`: מעל `SMS_OUTAGE_ALERT` (שעה) ⇒ כרטיס אחד לכל השבתה (`message_id=sms_outage:<since>`) + מייל לבעל העסק; כשל במייל ⇒ `sms_outage_email_failed` (הכרטיס נשאר). SMS שיצא ⇒ `needs_owner=0` + `sms_outage_resolved`. השבתה חדשה ⇒ התראה חדשה.
- **דשבורד:** `sms_outage` (מלא + `view=list`), `null` כשאין השבתה מעל הסף.
- **הוכחה:** `tests/test_integrations_422_sms_outage.py` + `test_long_outage_alerts_owner` במבקר 422. הכול מוק (MockTransport), בלי רשת.

## 27. כתובות push של ספקי ה-SMS (יום ההשקה, עם מוק) — `91ecf550` · חוזה מול הבאנר — `90a42493`
- **`app/sms_push.py`** (טהור): `push_urls_019(base, key)` מחזיר URL לכל סוג (`type=dlr|incoming_sms|blacklist`). `inforu_dlr_url` הוא ה-DeliveryNotificationUrl ש-`build_dry_sender` משתמש בו. `check` מחזיר רשימת בעיות: http, כתובת דוגמה או מקומית, `?`/`#` בכתובת הבסיס, מפתח ריק או קצר מ-24 תווים. `mask` מסתיר את המפתח בפלט.
- **🟠 היה:** `?k={key}` בלי קידוד. מפתח עם `+` נקרא כרווח, ו-`&`/`#` חתכו אותו. התוצאה: 403 על כל DLR של InforU, בלי שום התראה.
- **הכלי:** `scripts/sms_push_setup.py` (בלי `--show-key` המפתח מוסתר; קוד יציאה 0, 1 או 2). `--self-test` מריץ שרת DEMO בתוך התהליך עם מפתח זמני שכולל `+&#`: שלושת סוגי 019 מגיעים לטיפול הנכון, המספר שהגיע ב-blacklist נחסם, InforU מחזיר 200, מפתח שגוי מחזיר 403, ושום הודעה לא נשלחת.
- **019 (לא אומת, מחכה למאיר):** כתובת קיימת לא מוחלפת אצלם (517). לכן מוחקים את הישנה ואז מגדירים. שאר החוזה ממתין למסמך ה-API ולחשבון בדיקה.
- **באנר (עיצוב, becedfff):** `test_banner_contract_matches_server_payload` מוודאת שמפתחות השרת ≡ `SmsOutage`, ש-`/ui` קורא `d.sms_outage`, ושב-`since` יש אזור זמן.

## 28. שם איש הקשר במסמך ⇒ הקשר המנוע (מנהל 673, משימת מקשר) — `7df4ff2e`
- **למה:** «מי זה דני?» — דני הוא איש הקשר שעל החשבונית, ולמנוע לא היה השם.
- **חוזה מול גבי מנוע:** `Context.doc_contacts: tuple[str, ...]` — שמות אנשי הקשר בחשבוניות הפתוחות, בלי כפילויות, לפי סדר החשבוניות (() = אין). `Context.contact_name -> str | None` — השם כשהוא יחיד; None כשאין או כשיש כמה שונים.
- **מקורות:** חשבונית ירוקה `client.contactPerson` (מחרוזת או `{name}`; השדה מתועד בלקוח, במסמך — לאמת). CSV: עמודה «איש קשר» / «שם איש קשר» / «contact person» / «contact name» (לא «contact» לבד — עמום). iCount / EZcount / Rivhit: אין שדה מוכר ⇒ ריק, עד מסמכי ה-API. `signature` של GI לא נקרא — הפורמט לא ידוע (ייתכן שזו תמונה).
- **ניקוי (`clean_contact_name`):** רווחים ושורות ⇒ רווח אחד; תווי כיווניות מוסרים; טלפון, מייל, קישור, 3+ ספרות, בלי אותיות או ארוך מ-60 ⇒ לא שם.
- **אחסון ופרטיות:** `invoices.contact_name` (המקור קובע: נמחק במקור ⇒ NULL). מתרוקן בהתממת החשבונית (90 יום). DATABASE-DEFINITION + החבילה המשפטית עודכנו.
- **הוכחה:** `tests/test_mgr673_doc_contact_name.py` (26). מוטציות 4/4 (GI · inbox · upsert · purge). נתפס בדרך: שורה חדשה בתוך שם הדביקה «דנילוי».

## 29. בלי שמות ספקי SMS לבעל העסק (הכרעת ראש צוות 8.12, ממצא עיצוב) — `03d3a268`
- **הכלל:** בכל מה שבעל העסק רואה — כרטיסים, מייל לבעלים, ממשק, **וגם `/audit`** (מוצג במסך «יומן פעולות», לא פנימי) — אין «019» או «InforU». במקומם «ספק ה-SMS» (הראשי) ו«ערוץ הגיבוי». השמות נשארים רק ביומן השרת: `logging` ‏`gabi.sms` + `IntegrationError.internal_detail`.
- **מה תוקן:** גוף כרטיס ומייל ההשבתה · `_attempts_text` (טקסט השגיאה לפי תפקיד, ותחילית «019:» מוסרת מהסיבה) · `owner_safe()` לכל טקסט שגיאה שיוצא לבעלים (כרטיס «הטיוטה לא נשלחה», audit של send_failed, sms_providers_failed, draft_send_error, sms_outage_email_failed) · `_sms_role()` ב-audit של DLR (sms_account_issue, sms_undelivered, sms_late_delivered, dlr_pending_applied).
- **`owner_safe`:** מחליף «019» רק כשהוא מילה בפני עצמה. ספרות בתוך מספר טלפון (0191234567) לא נוגעות.
- **שמירה:** `tests/test_owner_no_sms_provider_names.py` מריץ תרחיש תקלה מלא (send_failed, טיוטה שנכשלה, השבתה מעל שעה). אחר כך סורק את הכרטיסים, המיילים לבעלים, `/dashboard` (מלא + רשימה), `/owner/inbox` ו-`/audit`, ובודק שהשמות כן נמצאים ביומן השרת. מוטציות 5/5. מנהל 478/668 עודכנו לנוסח החדש.
- ✅ **נסגר בעיצוב (`d4b2d527`, 8.12; אומת שוב 15.12 — 0 התאמות ל-`019|inforu|אינפורו` + `provider` לא מוצג בשום משטח; `web/tests/no-sms-provider-names.check.ts` + `tests/test_design_owner_inbox_provider_names.py` + e2e mobile-390):** ~~בממשק עדיין מוצג שדה `provider`: תצוגת ההודעה ב-/app (`MessagePreview.tsx` — «ספק {provider}» במצב dry-run) ותצוגת ה-SMS ב-/ui (`ui.html` — `sms.provider`). `/health.sms_provider` הוא נתון הגדרה.~~

## 30. «תאריך תשלום» ככותרת CSV (מנהל 681 → אינטגרציות) — `3a8f8b1a`
- **הבעיה:** הכותרת עמומה — מועד התשלום, או היום שבו שולם? מאז 681 היא לא מופתה בכלל. לכן קובץ שבו היא **כן** המועד נקלט בלי מועד ובלי תזכורות (רק `no_due`).
- **הכרעה שמרנית מהנתונים** (`_guess_due_column`): העמודה («תאריך תשלום» / «payment date») מתפרשת כמועד רק כשכל אלה מתקיימים:
  - אין בקובץ עמודת מועד, סטטוס או «שולם»;
  - כל ערך בה הוא תאריך תקין, ולא לפני תאריך המסמך;
  - לפחות ערך אחד **בעתיד**. תשלום שכבר קרה לא יכול להיות מחר.
  אחרת: לא ממופה, כמו קודם (`no_due`). בלי `today` אין ניחוש.
- **שקיפות:** התוצאה מחזירה `due_guessed` (שם העמודה, או ""), גם ב-`/settings/source/csv`. ✅ **נסגר בעיצוב (`f4c924bf`, 8.12; אומת שוב 16.12):** `due_guessed` ב-`api.ts`, מסך הייבוא מציג «העמודה «תאריך תשלום» נקראה כמועד התשלום — בדקו» (`dueGuessedNotice`) **רק** כשהשרת פירש; מועדי עבר / עמודת מועד תקינה ⇒ בלי השורה (e2e `app-csv-no-due.mjs`).
- **הוכחה:** `tests/test_mgr681_csv_payment_date_header.py` (11), מוטציות 4/4 (בדיקת העתיד · סטטוס/שולם · תאריך המסמך · השדה ב-settings). נתפס בדרך: ערך שאינו תאריך זרק שגיאה במקום «לא מנחשים».

## 31. כשלי כתיבה ודגל ההשבתה (מנהל 825, המשך 599) — `7da47773`
- **הכרעה:** `WriteError` / `WriteTimeout` / `LocalProtocolError` **נשארים «ייתכן שיצאה»**. כתיבת הנתח האחרון יכולה להיכשל אחרי שכל הבקשה
  כבר אצל השרת (או כשהשרת ענה וסגר מוקדם); `LocalProtocolError` של h11 נזרק גם באמצע הגוף, אחרי שהכותרות יצאו. סיווג «ודאי לא יצאה»
  היה מעביר לערוץ הגיבוי ⇒ אותו SMS פעמיים לחייב. עיכוב + כרטיס «ייתכן שנשלח» לבעלים עדיף. הנימוק ב-docstring של `transport_maybe_sent`.
- **ניקוי:** `sms_provider_outage` (app/channels.py) לא מחפש עוד "Timeout" בטקסט השגיאה — כל כשל תעבורה כבר `retryable` ב-adapter.
  זה גם תיקון: דחיית 019 `status=5` שהטקסט שלה מזכיר Timeout סומנה בטעות כהשבתה (באנר + מייל לבעלים).
- **הוכחה:** `tests/test_mgr825_write_errors_and_outage_flag.py` (11, MockTransport בלבד): כשל כתיבה ב-019 ⇒ `maybe_sent`, ו-InforU לא נקרא;
  דחייה עם «Timeout» ⇒ לא השבתה; ReadTimeout/ConnectTimeout/ConnectError בשניהם ⇒ עדיין השבתה. מוטציות 3/3.

## 32. אחרי הסרה / «אל תפנו» — אף הודעה בשום ספק, גם מהתור (משפט 9d7dacf7, הוראת Grok 17.12) — `40326a93`
- **`tests/test_legal_stop_blocks_all_channels.py` (18, mock בלבד):** MockTransport ל-019 ול-InforU ו-factory מדומה ל-SMTP. כל קריאה לספק
  נספרת **בשכבת התעבורה**, כך שגם ניסיון שנכשל וגם מעבר לגיבוי נספרים. 4 סוגי עצירה: `owner_opt_out`, «הסר» ב-SMS, «הסירו אותי» במייל,
  ו-`soft_no_contact`. 5 מסלולי תור: תזכורת שנכשלה בכל הספקים (019⇒InforU⇒503) וממתינה לסבב הבא · המייל של תזכורת שה-SMS שלה יצא
  דרך failover ל-InforU · `send_unknown` (019 ReadTimeout, בלי גיבוי) · תשובה מאושרת שממתינה לחלון השליחה · «🔁 שלח שוב» לתשובה שנכשלה.
  אחרי העצירה רצים 3–5 ימים של dispatch / plan / flush, ובעל העסק מאשר כל טיוטה שממתינה (המקרה הגרוע ביותר).
- **מותר:** אחרי `owner_opt_out` — אפס הודעות. אחרי עצירה שהלקוח שלח — לכל היותר הודעה אחת, אישור העצירה: בלי סכום, בלי ₪, בלי קישור תשלום.
  הבקרה (בלי עצירה) מראה שהתור כן יוצא ב-SMS ובמייל.
- **תוצאה:** שום דבר לא נשבר. ההגנה כפולה: `_customer_block` ב-dispatch/plan, `gate` לכל הודעה, `_opt_out`⇒ביטול חשבוניות+טיוטות,
  ו-`resend_block_reason`. מוטציות: שני השערים כבויים ⇒ 17/18 נכשלות (SMS עם 1,200 ₪ וקישור תשלום יוצא); שער ה-resend+gate ⇒ 1/1.
- **⚠️ שאלת נוסח ל-legal (לא נשלח ממנה כלום):** באישור «עצרנו את התזכורות» של `soft_no_contact` יש קישור הסרה (`להפסקה: …/u/…`). הפסיקה
  §2 אומרת «בלי קישור». הבדיקה מתירה רק את קישור ההסרה (מנגנון הסירוב עצמו) ואוסרת קישור תשלום. הנוסח שייך למנוע/legal.

## 33. H10 · R4 — כיסוי פרטי קשר בסנכרון הראשון (מחקר אונבורדינג, פער G6) — `a9fa8f7f`
- **מה:** `CollectService.contact_coverage()` ⇒ `{"invoices", "sms", "email_only", "none"}` לפי **חשבונית פתוחה**. הכללים כמו בבניית התזכורת:
  SMS רק לנייד ישראלי תקין (קווי ⇒ לא), מייל רק לכתובת תקינה. לא תלוי בערוצים שנבחרו: זה מצב הנתונים במקור. מספרים בלבד, בלי PII.
- **איפה:** `GET /contact-coverage` (אימות כרגיל), וגם שדה `contacts` בתוצאת `/settings/source/csv` ו-`/import/csv` (החוזה ב-test_settings_api עודכן).
  `/sync` לא שונה: עשרות בדיקות נועלות את התשובה שלו. המסך קורא את הנתיב אחרי הסנכרון.
- **לעיצוב (R4):** *"מתוך N חשבוניות פתוחות: X עם נייד, Y עם מייל בלבד, Z בלי פרטי קשר (לא נשלח להן כלום עד שתוסיפו פרטים ב-morning)."*
- **הוכחה:** `tests/test_h10_r4_contact_coverage.py` (6). מוטציות: קווי כנייד ⇒ נתפס; ספירת סגורות ⇒ נתפס. בדיקת המייל הפסול לא ניתנת
  להפרכה מבחוץ, כי מייל פסול כבר מנוקה בקליטה. הבדיקה נשארת כהגנה כפולה.
- **§2א (משפט 17.12):** `test_legal_stop_blocks_all_channels.py` מוחמר: אחרי הסרה מלאה האישור יוצא בלי שום קישור, ובאישור `soft_no_contact`
  קישור `/u/` חובה. נמדד: «הסר» ⇒ «הבקשה התקבלה — לא יישלחו…» בלי קישור; soft ⇒ «עצרנו… להפסקה: …/u/…».
