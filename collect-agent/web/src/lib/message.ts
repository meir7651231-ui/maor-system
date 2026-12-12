// מחולל נוסחי תזכורת SMS + מייל — טהור ודטרמיניסטי.
// הנוסחים = מראה של app/templates.py כדי שהתצוגה המקדימה = מה שיישלח בפועל.
// ⚖️ חוק התקשורת סעיף 30א: תזכורת תשלום ללקוח קיים איננה "דבר פרסומת" — לכן אסור לערבב בה שיווק/מבצעים.
import type { Business, Customer, Invoice, Step } from './domain.ts';
import { siteUrl } from './site.ts';

export const STEP_LABEL: Record<Step, string> = {
  friendly: 'תזכורת ידידותית', plan_offer: 'תזכורת + אפשרות פריסה', final: 'תזכורת אחרונה',
};
// הכרעת מאיר 6.11: 3 תזכורות לכל היותר ⇒ עצירה והתראה לבעל העסק
export const STEP_ORDER: Step[] = ['friendly', 'plan_offer', 'final'];
/** כתובת הסרה בדמו (בבקאנד: `{PUBLIC_BASE_URL}/u/{unsub_token}`, service.unsub_url). */
export const demoUnsubUrl = (c: Customer) => siteUrl(`/u/${c.id}`);
/** קישור קצר בדמו (בבקאנד: `{PUBLIC_BASE_URL}/p/{short_code}`, 7 תווים, service.short_url). */
export const demoShortUrl = (inv: Invoice) => siteUrl(`/p/${inv.id.padEnd(7, 'x').slice(0, 7)}`);
// מנהל 767 · מבקר 508: ltd/inc/llc רק כמילה עצמאית (לא בתוך Vincent / Prince / Lincoln) — מראה של templates._ORG.
const ORG = /בע["״]?מ|חברת|עמותת|מרפאת|משרד|סטודיו|קבוצת|(?<!\p{L})(?:ltd|inc|llc)(?!\p{L})/iu;
/** מראה של templates._GROUP: «הורי איתי» / «משפחת כהן» נשמרים בשלמותם (לא «שלום הורי,»). */
const GROUP = /^(הורי|הוריו|הוריה|משפחת|אמא|אבא)(\s+של)?\s+\S/;
const TITLES = new Set(['מר', 'מרת', "גב'", 'גב׳', 'גברת', 'ד"ר', 'ד״ר', "דר'", 'דר׳', 'הרב', 'הרבנית',
  'עו"ד', 'עו״ד', 'רו"ח', 'רו״ח', "פרופ'", 'פרופ׳', 'פרופסור',
  'mr', 'mr.', 'mrs', 'mrs.', 'ms', 'ms.', 'dr', 'dr.', 'prof', 'prof.']);
/** מראה של templates.FIRST_MAX: שם פרטי ארוך מזה ⇒ «שלום,». */
export const FIRST_MAX = 20;
/** מראה של templates.first_name: שם פרטי; שם ארגון ⇒ מלא; תואר מוביל מדולג (הפעלה 115). */
export const firstName = (name: string) => {
  const n = (name || '').trim();
  if (!n) return '';
  if (ORG.test(n)) return n;
  if (GROUP.test(n)) return n.length <= FIRST_MAX + 12 ? n : '';
  const parts = n.split(/\s+/);
  let first = parts[0];
  if (TITLES.has(parts[0].toLowerCase()) && parts.length >= 2) first = parts.length >= 3 ? parts[1] : `${parts[0]} ${parts[1]}`;
  first = first.replace(/^[,;:.-]+|[,;:.-]+$/g, '');
  return TITLES.has(first.toLowerCase()) || first.length > FIRST_MAX ? '' : first;
};

/** השלב הבא לפי מספר התזכורות שכבר נשלחו. */
export const nextStep = (inv: Invoice): Step => STEP_ORDER[Math.min(inv.reminders.length, STEP_ORDER.length - 1)];
/** 3 תזכורות נשלחו ⇒ אין עוד אוטומטיות; בעל העסק מקבל התראה (service._notify_exhausted). */
export const remindersExhausted = (inv: Invoice) => inv.reminders.length >= STEP_ORDER.length;
/** הכרעת מאיר 6.11: אישור פרטני לכל הודעה (בטא = טיוטות בלבד) — תואם לבקאנד. */
// eslint-disable-next-line @typescript-eslint/no-unused-vars
export const requiresApproval = (_step: Step, _b: Business, _isFirstToCustomer: boolean) => true;

// ⚠️ מראה מדויקת של app/templates.py STEPS (שדות {biz} {name} {first} {num} {amount} {link} {unsub} {short} {stop} {ask} {plan_cta}).
// SMS: קישור קצר אחד `{PUBLIC_BASE_URL}/p/{code}` (עמוד תשלום/פריסה/שילמתי/הפסקה) ⇒ ≤2 חלקים.
// שינוי נוסח = לשנות קודם בבקאנד (שם נאכפים MARKETING_WORDS/THREAT_WORDS) ואז כאן.
export const TEMPLATES: Record<Step, { sms: string; subject: string; email: string }> = {
  friendly: {
    sms: '{biz}: שלום {first}, חשבונית {num} ע"ס {amount} טרם סומנה כשולמה. לתשלום: {short} {stop}',
    subject: 'תזכורת ידידותית: חשבונית {num} מ-{biz}',
    email: 'שלום {name},\n\nזו תזכורת ידידותית שחשבונית {num} על סך {amount} טרם סומנה כשולמה.\nאפשר לשלם בקישור: {link}\n\nאם כבר שילמתם — תודה רבה, ואפשר להתעלם מהודעה זו.\n\nבברכה,\n{biz}',
  },
  plan_offer: {
    sms: '{biz}: {first}, חשבונית {num} ({amount}) פתוחה, אפשר בתשלומים. {plan_cta}: {short} {stop}',
    subject: 'חשבונית {num} מ-{biz} עדיין פתוחה',
    email: 'שלום {name},\n\nחשבונית {num} על סך {amount} עדיין פתוחה.\nאם נוח לכם, אפשר לפרוס את הסכום לכמה תשלומים ללא כל תוספת — השיבו "פריסה".\nלתשלום מלא: {link}\n\nבברכה,\n{biz}',
  },
  final: {
    sms: '{biz}: {first}, תזכורת אוטומטית אחרונה לחשבונית {num} ({amount}). לתשלום: {short} {stop}',
    subject: 'תזכורת אחרונה: חשבונית {num} מ-{biz}',
    email: 'שלום {name},\n\nזו התזכורת האוטומטית האחרונה לגבי חשבונית {num} ({amount}).\nבעל העסק ייצור איתכם קשר אישית בהמשך.\nלתשלום: {link}\n\nבברכה,\n{biz}',
  },
};
/** סמלי מטבע — מראה של המילון ב-templates.fmt_amount. קוד אחר ⇒ "CODE " לפני הסכום. */
export const CURRENCY_SYM: Record<string, string> = { ILS: '₪', USD: '$', EUR: '€', GBP: '£' };
/** מראה אות-באות של templates.fmt_amount: "12,870 ₪", "24.90 ₪", "$500", "CHF 1,200.50" — אגורות רק כשאינן אפס.
 *  הפעלה 127: קודם עוגל לשקל שלם (24.90 ⇒ "25 ₪") ⇒ ה-SMS במוק שונה מזה שהשרת שולח.
 *  הפעלה 130: מקבל מטבע (ברירת מחדל ILS) — קודם תמיד ₪. divmod כמו Python (floor). */
export const fmtAmountBackend = (amount: number, currency = 'ILS') => {
  const agorot = Math.round(amount * 100);
  const whole = Math.floor(agorot / 100), frac = agorot - whole * 100;
  const s = `${whole.toLocaleString('en-US')}${frac ? '.' + String(frac).padStart(2, '0') : ''}`;
  const sym = CURRENCY_SYM[currency] ?? `${currency} `;
  return sym === '₪' ? `${s} ₪` : `${sym}${s}`;
};

function fields(inv: Invoice, c: Customer, b: Business): Record<string, string> {
  // מראה של templates.fields (two_way=False — שם שולח אלפאנומרי)
  return { biz: b.name, name: c.name || 'לקוח/ה יקר/ה', first: firstName(c.name) || 'שלום', num: inv.number,
    amount: fmtAmountBackend(inv.amount, inv.currency), link: inv.payUrl, unsub: demoUnsubUrl(c), short: demoShortUrl(inv),
    stop: 'להפסקה: בקישור', ask: '', plan_cta: 'פריסה/תשלום' };
}
const fill = (t: string, f: Record<string, string>) => t.replace(/\{(\w+)\}/g, (_, k: string) => f[k] ?? `{${k}}`);

export function buildSms(inv: Invoice, c: Customer, b: Business, step: Step): string {
  return fill(TEMPLATES[step].sms, fields(inv, c, b));
}

export interface Email { subject: string; paragraphs: string[]; cta: string; footer: string; unsub: string }
export function buildEmail(inv: Invoice, c: Customer, b: Business, step: Step): Email {
  const f = fields(inv, c, b);
  return {
    subject: fill(TEMPLATES[step].subject, f),
    paragraphs: fill(TEMPLATES[step].email, f).split('\n\n'),
    cta: 'לתשלום',
    footer: `הודעה אוטומטית מטעם ${b.name}.`,
    unsub: f.unsub,
  };
}

// מראה אות-באות של app/integrations/sms.py GSM7/GSM7_EXT/sms_segments (הפעלה 128).
// קודם: «unicode» = תו מעל 127, ואימוג'י נספר כיחידה אחת ⇒ המונה בתיבת התשובות הראה מקטע אחד
// כשהשרת (והחיוב אצל הספק) ספר שניים. GSM-7: תווי הרחבה ({ } [ ] ~ | ^ \ €) = 2 יחידות;
// é/ü/£ הם GSM-7 ולא UCS-2; ` אינו GSM-7. UCS-2: תו מחוץ ל-BMP (אימוג'י) = 2 יחידות UTF-16.
export const GSM7 = new Set([...'@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !"#¤%&\'()*+,-./0123456789:;<=>?¡'
  + 'ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà']);
export const GSM7_EXT = new Set([...'^{}\\[~]|€']);

/** ספירת מקטעי SMS. עברית ⇒ UCS-2: 70 יחידות למקטע בודד, 67 במשורשר; GSM-7: 160/153.
 *  chars = תווים (code points), כמו channels.sms_segments; segments לפי יחידות, כמו השרת. */
export function smsSegments(text: string): { chars: number; segments: number; unicode: boolean } {
  const cps = [...text];
  const chars = cps.length;
  if (cps.every(ch => GSM7.has(ch) || GSM7_EXT.has(ch))) {
    const units = cps.reduce((n, ch) => n + (GSM7_EXT.has(ch) ? 2 : 1), 0);
    return { chars, unicode: false, segments: units <= 160 ? 1 : Math.ceil(units / 153) };
  }
  const units = text.length;   // UTF-16: אימוג'י = 2 (ord > 0xFFFF בשרת)
  return { chars, unicode: true, segments: units <= 70 ? 1 : Math.ceil(units / 67) };
}
