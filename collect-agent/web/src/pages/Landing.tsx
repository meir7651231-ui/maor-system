import { useState } from 'react';
import { Logo, LogoMark } from '../components/Logo.tsx';
import { Button } from '../components/ui.tsx';
import { go } from '../router.ts';
import { SITE_DOMAIN } from '../lib/site.ts';
import { DEFAULT_HOURLY, GABI_PRICE, timeValue } from '../lib/roi.ts';
import { fmtIls } from '../lib/format.ts';

// הכרעות מאיר (6.11, סופי): ₪119 לחודש או ₪1,190 לשנה, כולל מע״מ ככל שחל · 14 ימי ניסיון בלי כרטיס · אין מסלולים אחרים.
// מיצוב: "גבי – תזכורות תשלום" · "הכסף שלך חוזר. בלי שתצטרך לרדוף." · SMS ומייל בלבד.
// טיוטה, לא לפרסום (noindex ב-index.html). טופס רשימת ההמתנה לא שולח ולא שומר דבר.
export const PRICE = { monthly: 119, yearly: 1190, trialDays: 14 } as const;
export const TAGLINE = 'הכסף שלך חוזר. בלי שתצטרך לרדוף.';
export const PLAN_FEATURES = [
  'חיבור למערכת החשבוניות: חשבונית ירוקה או iCount (קריאה בלבד), ועם רווחית ו-EZcount דרך קובץ',
  'תזכורות ב-SMS ובמייל, עם קישור תשלום בכל הודעה',
  'כל הודעה מחכה לאישור שלכם לפני שהיא יוצאת',
  'עד 3 תזכורות לחשבונית, ואז גבי עוצר ומעדכן אתכם',
  'זיהוי תשובות: "שילמתי", "הסר", בקשת פריסה',
  'הצעות פריסה בלי ריבית, באישורכם',
];

const STEPS = [
  ['🔌', 'מחברים פעם אחת', 'מדביקים מפתח API ממערכת החשבוניות. גבי קורא רק חשבוניות פתוחות, ולא יוצר או משנה מסמכים. בפעם הראשונה מסמנים ברשימה מה עדיין פתוח ומה כבר שולם, וגבי לא מזכיר על חשבונית שלא סימנתם.'],
  ['☕', 'כל בוקר: רשימה מוכנה', 'גבי מכין תזכורות מנומסות ב-SMS ובמייל, עם קישור לעמוד התשלום של העסק.'],
  ['✅', 'מאשרים כל הודעה', 'רואים בדיוק מה יישלח ומאשרים. גבי שולח בשעות סבירות ועוצר כשהחשבונית נסגרת.'],
];

const LADDER = [
  ['יום 1', 'תזכורת ידידותית', 'bg-brand'],
  ['יום 7', 'תזכורת שנייה, עם אפשרות לתשלומים', 'bg-due'],
  ['יום 14', 'תזכורת שלישית ואחרונה', 'bg-late'],
  ['ואז', 'גבי עוצר ומעדכן אתכם. ההמשך אצלכם', 'bg-ink-900'],
] as const;

const REPLIES = [
  ['«איך משלמים?»', 'מכין מענה עם קישור התשלום, לאישורכם'],
  ['«שילמתי אתמול»', 'עוצר את התזכורות ומבקש מכם לבדוק'],
  ['«אפשר בתשלומים?»', 'מכין הצעה בלי תוספת, ומחכה לאישורכם'],
  ['«יש פה טעות»', 'עוצר הכול ומסמן אצלכם «דחוף»'],
  ['«הסר»', 'עוצר מיד את כל התזכורות אליו, ב-SMS ובמייל, ומכין אישור קצר לאישורכם'],
] as const;

const FAQ = [
  ['זה לא יפגע ביחסים עם הלקוחות?', 'הנוסחים מנומסים ועובדתיים, בלי איומים ובלי שיווק, וההודעה יוצאת בשם העסק שלכם. שום הודעה לא יוצאת בלי שאישרתם אותה.'],
  ['למי גבי שולח?', 'רק ללקוחות קיימים שלכם, על חשבוניות שהוצאתם להם. לפני כל שליחה הסכום נבדק מול החשבונית.'],
  ['עם אילו מערכות חשבוניות גבי עובד?', 'חשבונית ירוקה (morning) ו-iCount: גבי קורא חשבוניות פתוחות דרך מפתח API שאתם יוצרים בחשבון שלכם. ייתכן שנדרש מסלול Best ומעלה ב-morning; יש לאמת מול הספק. ב-iCount ה-API לא כלול במסלול Express (נכון ל-12.2026, לפי התיעוד הציבורי). רווחית: חיבור אוטומטי דרך תוסף בתשלום אצל רווחית (לפי המחירון שלהם, נכון ל-12.2026), או ייבוא קובץ. EZcount: דרך ייבוא קובץ CSV. אין API? אפשר לייבא קובץ CSV. עם API הרשימה מתעדכנת לבד כל בוקר; עם CSV היא נבנית מהקובץ האחרון שהעליתם, וגבי מזכיר לכם להעלות חדש כשהוא בן יותר מיום.'],
  ['באילו ערוצים?', 'SMS ומייל. בכל הודעה יש קישור לעמוד התשלום של העסק ואפשרות הסרה.'],
  ['מתי ההודעות נשלחות?', 'בין 08:00 ל-20:00. לא בשישי אחר הצהריים, לא בשבת ולא בחג.'],
  ['כמה תזכורות?', 'לכל היותר 3 לכל חשבונית. אחר כך גבי עוצר ומעדכן אתכם, וההחלטה מה לעשות אצלכם.'],
  ['הכסף עובר דרככם?', 'לא. הקישור מוביל לעמוד התשלום של העסק שלכם (למשל בחשבונית ירוקה, משולם או ביט). אנחנו לא מחזיקים כסף.'],
  ['זה מכתב התראה משפטי?', 'לא. אלה תזכורות עובדתיות על החשבוניות שלכם. אם שוקלים הליך משפטי, כדאי להתייעץ עם עו״ד.'],
  ['כמה זה עולה?', `₪${PRICE.monthly} לחודש או ₪${PRICE.yearly.toLocaleString('he-IL')} לשנה, כולל מע״מ ככל שחל. ${PRICE.trialDays} ימי ניסיון בלי כרטיס אשראי. אין מסלולים אחרים.`],
  ['אתם לוקחים אחוז מהכסף?', 'לא. רק מנוי קבוע.'],
] as const;

const scrollTo = (id: string) => (e: React.MouseEvent) => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' }); };

export function Landing() {
  return (
    <div className="bg-cream">
      <div role="note" className="bg-due/20 text-ink-900 text-center text-sm font-bold px-4 py-1.5">
        טיוטה, לא לפרסום · הדגמה במצב בדיקה בלבד: שום הודעה לא נשלחת באמת
      </div>
      <header className="sticky top-0 z-30 bg-cream/90 backdrop-blur border-b border-ink-200/70">
        <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
          <Logo size={34} />
          <nav className="hidden md:flex gap-6 text-sm font-medium text-ink-700" aria-label="ניווט ראשי">
            <a href="#how" onClick={scrollTo('how')}>איך זה עובד</a>
            <a href="#control" onClick={scrollTo('control')}>שליטה</a>
            <a href="#time" onClick={scrollTo('time')}>שווי הזמן</a>
            <a href="#pricing" onClick={scrollTo('pricing')}>מחיר</a>
            <a href="#/dashboard">דמו חי</a>
          </nav>
          <Button size="sm" onClick={() => go('signup')}>{PRICE.trialDays} ימי ניסיון</Button>
        </div>
      </header>

      <section className="bg-ink-900 text-white overflow-hidden">
        <div className="max-w-6xl mx-auto px-4 py-16 md:py-24 grid md:grid-cols-2 gap-12 items-center">
          <div>
            <span className="inline-block rounded-full bg-brand/15 text-brand px-3 py-1 text-sm font-bold mb-5">גבי · תזכורות תשלום לעסקים קטנים</span>
            <h1 className="text-4xl md:text-6xl font-extrabold leading-[1.1]" data-testid="hero-title">הכסף שלך חוזר.<br /><span className="text-brand">בלי שתצטרך לרדוף.</span></h1>
            <p className="text-lg md:text-xl text-ink-400 mt-6 leading-relaxed max-w-lg">
              גבי מתחבר למערכת החשבוניות שלכם (חשבונית ירוקה או iCount, ועם רווחית ו-EZcount דרך קובץ), מוצא את החשבוניות הפתוחות ומכין ללקוחות שלכם תזכורות מנומסות בשם העסק, עם קישור לתשלום. אתם מאשרים כל הודעה לפני שהיא יוצאת, תשובות הלקוחות מגיעות אליכם, ואחרי 3 תזכורות גבי עוצר ומעדכן אתכם.
            </p>
            <div className="flex flex-wrap gap-3 mt-8">
              <Button size="lg" onClick={() => go('signup')}>התחילו {PRICE.trialDays} ימי ניסיון</Button>
              <Button size="lg" variant="ghost" className="text-white hover:bg-white/10" onClick={() => go('dashboard')}>לצפייה בדמו ←</Button>
            </div>
            <p className="text-sm text-ink-400 mt-4">בלי כרטיס אשראי · ₪{PRICE.monthly} לחודש או ₪{PRICE.yearly.toLocaleString('he-IL')} לשנה אחרי הניסיון, כולל מע״מ ככל שחל · בלי אחוז מהגבייה</p>
          </div>
          <HeroPhone />
        </div>
      </section>

      <section className="border-b border-ink-200">
        <div className="max-w-6xl mx-auto px-4 py-10 grid grid-cols-2 md:grid-cols-4 gap-6 text-center">
          {[['כל', 'הודעה באישורכם'], ['3', 'תזכורות לכל היותר'], ['8:00–20:00', 'שעות שליחה'], ['0%', 'עמלה מהגבייה']].map(([n, l]) => (
            <div key={l}><div className="text-3xl md:text-4xl font-extrabold text-brand-700 font-display"><bdi dir="ltr">{n}</bdi></div><div className="text-sm text-ink-700 mt-1">{l}</div></div>
          ))}
        </div>
      </section>

      <section id="how" className="max-w-6xl mx-auto px-4 py-20">
        <h2 className="text-3xl md:text-4xl font-extrabold text-center">איך גבי עובד</h2>
        <p className="text-center text-ink-700 mt-3 text-lg">שלושה צעדים, ואתם כבר לא צריכים לעקוב בעצמכם.</p>
        <div className="grid md:grid-cols-3 gap-6 mt-12">
          {STEPS.map(([i, t, d], n) => (
            <div key={t} className="rounded-2xl border border-ink-200 bg-white p-6 relative">
              <div className="text-3xl">{i}</div>
              <div aria-hidden="true" className="absolute top-6 left-6 text-5xl font-extrabold text-ink-100 font-display">{n + 1}</div>
              <h3 className="text-xl font-extrabold mt-4">{t}</h3>
              <p className="text-ink-700 mt-2 leading-relaxed">{d}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="control" className="bg-brand-50">
        <div className="max-w-6xl mx-auto px-4 py-16 grid md:grid-cols-2 gap-10 items-start">
          <div>
            <h2 className="text-3xl font-extrabold">אתם בשליטה. תמיד.</h2>
            <ul className="mt-6 space-y-3 text-lg">
              {['שום הודעה לא יוצאת בלי שאישרתם אותה.',
                'רק ללקוחות קיימים, על חשבוניות שלכם. הסכום נבדק לפני כל שליחה.',
                'בין 08:00 ל-20:00. לא בשישי אחה״צ, לא בשבת ולא בחג.',
                'בכל הודעה יש אפשרות הסרה, והיא נכבדת מיד, ב-SMS ובמייל.',
                'בלי איומים ובלי שיווק. ניסוח עובדתי ומנומס.'].map(t => (
                <li key={t} className="flex gap-3"><span className="text-brand-700 font-bold">✓</span>{t}</li>
              ))}
            </ul>
            <div className="rounded-2xl bg-white shadow-card p-6 mt-8">
              <div className="text-sm text-ink-700 mb-3">הסולם של גבי (ימים אחרי מועד התשלום)</div>
              {LADDER.map(([d, t, c]) => (
                <div key={t} className="flex items-center gap-3 py-2.5"><span className={`h-3 w-3 rounded-full shrink-0 ${c}`} /><b className="w-16 text-right shrink-0">{d}</b><span>{t}</span></div>
              ))}
            </div>
          </div>
          <div className="rounded-2xl bg-white shadow-card p-6 overflow-x-auto">
            <table className="w-full text-right" aria-label="מה גבי עושה כשהלקוח עונה">
              <thead><tr className="text-sm text-ink-700"><th scope="col" className="pb-3 font-medium">הלקוח כותב</th><th scope="col" className="pb-3 font-medium">גבי</th></tr></thead>
              <tbody>
                {REPLIES.map(([q, a]) => (
                  <tr key={q} className="border-t border-ink-200"><td className="py-3 pl-4 font-bold whitespace-nowrap">{q}</td><td className="py-3 text-ink-700">{a}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <TimeCalculator />

      <section id="pricing" className="max-w-6xl mx-auto px-4 py-20">
        <h2 className="text-3xl md:text-4xl font-extrabold text-center">מחיר אחד. פשוט.</h2>
        <p className="text-center text-ink-700 mt-3 text-lg">{PRICE.trialDays} ימי ניסיון · בלי כרטיס אשראי · בלי אחוזים מהגבייה</p>
        <div className="mt-12 max-w-md mx-auto rounded-2xl bg-ink-900 text-white p-8 ring-4 ring-brand/30" data-testid="price-card">
          <div className="flex items-center justify-between">
            <h3 className="text-xl font-extrabold">גבי</h3>
            <span className="text-xs font-bold bg-brand text-ink-900 rounded-full px-2.5 py-1">{PRICE.trialDays} יום ניסיון</span>
          </div>
          <div className="mt-5 flex items-baseline gap-1 flex-wrap"><span className="text-5xl font-extrabold font-display num">₪{PRICE.monthly}</span><span className="text-ink-400">/חודש</span></div>
          <p className="text-ink-400 mt-1">או <b className="text-white num">₪{PRICE.yearly.toLocaleString('he-IL')}</b> לשנה</p>
          <p className="text-sm text-ink-400 mt-2">כולל מע״מ ככל שחל. ביטול בכל רגע.</p>
          <ul className="mt-6 space-y-2.5 text-sm">
            {PLAN_FEATURES.map(f => <li key={f} className="flex gap-2"><span className="text-brand">✓</span>{f}</li>)}
          </ul>
          <Button className="mt-8 w-full" size="lg" onClick={() => go('signup')}>התחילו {PRICE.trialDays} ימי ניסיון</Button>
        </div>
        <Waitlist />
      </section>

      <section className="bg-white">
        <div className="max-w-3xl mx-auto px-4 py-20">
          <h2 className="text-3xl font-extrabold text-center mb-10">שאלות נפוצות</h2>
          {FAQ.map(([q, a]) => (
            <details key={q} className="group bg-cream rounded-xl border border-ink-200 mb-3 open:shadow-card">
              <summary className="cursor-pointer list-none p-5 font-bold flex justify-between items-center">{q}<span className="text-brand-600 group-open:rotate-45 transition-transform text-2xl leading-none">+</span></summary>
              <p className="px-5 pb-5 text-ink-700 leading-relaxed">{a}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="bg-ink-900 text-white">
        <div className="max-w-6xl mx-auto px-4 py-16 text-center">
          <LogoMark size={56} dark className="mx-auto" />
          <h2 className="text-3xl md:text-4xl font-extrabold mt-5">{TAGLINE}</h2>
          <p className="text-ink-400 mt-3 text-lg">גבי מזכיר ללקוחות לשלם, בנימוס ובשמכם.</p>
          <Button size="lg" className="mt-8" onClick={() => go('signup')}>התחילו {PRICE.trialDays} ימי ניסיון</Button>
        </div>
      </section>
      <footer className="bg-ink-900 border-t border-white/10 text-ink-400 text-sm">
        <div className="max-w-6xl mx-auto px-4 py-6 flex flex-col gap-2">
          <div className="flex flex-wrap gap-4 justify-between"><span>© 2026 גבי – תזכורות תשלום</span><span>אב-טיפוס · נתוני דמו בלבד</span></div>
          <span><a href="terms.html" className="underline inline-flex items-center min-h-11">תנאי שימוש</a> · <a href="privacy.html" className="underline inline-flex items-center min-h-11">מדיניות פרטיות</a> · <a href="accessibility.html" className="underline inline-flex items-center min-h-11">הצהרת נגישות</a> (טיוטה – לבדיקת עו״ד) · [שם החברה, ח.פ., כתובת: ימולאו לפני השקה]</span>
          <span>חשבונית ירוקה ו-morning הם סימנים מסחריים של בעליהם. גבי הוא מוצר עצמאי ואינו קשור אליהם.</span>
        </div>
      </footer>
    </div>
  );
}

// טיוטה: הטופס לא שולח לשום שירות ולא שומר דבר (גם לא ב-localStorage).
function Waitlist() {
  const [email, setEmail] = useState('');
  const [msg, setMsg] = useState('');
  return (
    <form className="mt-8 max-w-md mx-auto" noValidate data-testid="waitlist"
      onSubmit={e => { e.preventDefault(); setMsg(/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()) ? 'תודה! (בטיוטה הזו הטופס לא שולח ולא שומר דבר.)' : 'נא להזין כתובת מייל תקינה.'); }}>
      <label htmlFor="wait-email" className="block text-sm text-ink-700 mb-2 text-center">רוצים לשמוע כשהבטא נפתחת?</label>
      <div className="flex gap-2">
        <input id="wait-email" type="email" dir="ltr" autoComplete="email" placeholder="המייל שלכם" value={email} onChange={e => setEmail(e.target.value)}
          className="flex-1 min-w-0 min-h-11 rounded-xl border border-ink-200 bg-white px-3" />
        <Button type="submit" variant="outline">לרשימת ההמתנה</Button>
      </div>
      <p role="status" aria-live="polite" className="text-sm text-ink-700 mt-2 min-h-5 text-center">{msg}</p>
    </form>
  );
}

function HeroPhone() {
  return (
    <div className="relative mx-auto w-[290px]" aria-hidden>
      <div className="absolute -inset-10 bg-brand/25 blur-3xl rounded-full" />
      <div className="relative rounded-[2.4rem] border-[10px] border-ink-700 bg-ink-100 overflow-hidden shadow-pop">
        <div className="bg-white px-4 py-3 text-center text-ink-900 border-b border-ink-200">
          <div className="mx-auto h-9 w-9 rounded-full bg-ink-200 grid place-items-center text-sm font-bold">L</div>
          <div className="text-xs font-bold mt-1">LotemDesign</div>
        </div>
        <div className="p-3 space-y-2 text-ink-900 text-[13px] leading-relaxed min-h-72">
          <div className="text-[10px] text-center text-ink-700">היום 09:00</div>
          <div className="bg-white rounded-2xl rounded-tr-md px-3 py-2 shadow-sm max-w-[90%]">
            סטודיו לוטם עיצוב: שלום אבי, חשבונית 1042 ע"ס 4,680 ₪ טרם סומנה כשולמה. לתשלום: <span className="text-info-ink underline">{SITE_DOMAIN}/p/k3T9xQa</span> להפסקה: בקישור
          </div>
          <div className="bg-brand text-ink-900 rounded-2xl rounded-tl-md px-3 py-2 max-w-[70%] mr-auto">תודה, משלם עכשיו 🙏</div>
          <div className="bg-white rounded-xl px-3 py-2 shadow-sm flex items-center gap-2 text-xs"><span className="text-brand-700 text-base">✓</span> שולם · ₪4,680 · התזכורות נעצרו</div>
        </div>
      </div>
    </div>
  );
}

/** מחשבון שווי הזמן (הכרעת מאיר 6.11): משווה רק לזמן העבודה שמוקדש היום למעקב. בלי הבטחת תשואה, בלי מכפיל. */
function TimeCalculator() {
  const [hours, setHours] = useState(4);
  const [hourly, setHourly] = useState(DEFAULT_HOURLY);
  const r = timeValue({ hoursPerMonth: hours, hourlyValue: hourly });
  const slider = 'w-full accent-[#10B981] h-11 cursor-pointer'; // גבי עיצוב 8.12: 44px (הפעלה 187: 40px יעד-לחיצה במובייל (היה h-2 = 8px)
  return (
    <section id="time" className="bg-ink-900 text-white" aria-labelledby="time-title">
      <div className="max-w-6xl mx-auto px-4 py-20 grid md:grid-cols-2 gap-10 items-center">
        <div>
          <h2 id="time-title" className="text-3xl md:text-4xl font-extrabold">כמה שווה הזמן שאתם רודפים אחרי תשלומים?</h2>
          <p className="text-ink-400 mt-3 text-lg">חשבון שלכם, עם המספרים שלכם. בלי הנחות ובלי הבטחות.</p>
          <div className="mt-8 space-y-6">
            <label className="block"><div className="flex justify-between text-sm"><span>שעות בחודש על מעקב ותזכורות</span><b className="num text-brand">{r.hours}</b></div>
              <input type="range" min={0} max={30} step={1} value={hours} onChange={e => setHours(+e.target.value)} className={slider} aria-label="שעות בחודש על מעקב תשלומים" data-testid="time-hours" /></label>
            <label className="block"><div className="flex justify-between text-sm"><span>כמה שווה לכם שעת עבודה</span><b className="num text-brand">{fmtIls(r.hourly)}</b></div>
              <input type="range" min={0} max={600} step={10} value={hourly} onChange={e => setHourly(+e.target.value)} className={slider} aria-label="שווי שעת עבודה" /></label>
          </div>
        </div>
        <div className="rounded-2xl bg-white text-ink-900 p-6 md:p-8 shadow-pop" data-testid="time-result">
          <div className="text-sm text-ink-700">הזמן שאתם מקדישים היום למעקב שווה</div>
          <div className="text-4xl font-extrabold font-display num text-brand-700">{fmtIls(r.timeValue)} <span className="text-base font-medium text-ink-700">בחודש</span></div>
          <div className="mt-5 rounded-xl bg-ink-50 p-4 text-sm">
            גבי עולה <b className="num">₪{GABI_PRICE}</b> לחודש (כולל מע״מ ככל שחל){r.priceInHours > 0 && <>, כמו <b className="num">{r.priceInHours}</b> שעות עבודה שלכם</>}.
          </div>
          <div className="mt-5 flex justify-end"><Button onClick={() => go('signup')}>להתחיל ניסיון</Button></div>
          <p className="text-[11px] text-ink-700 mt-4 leading-relaxed">החישוב משווה רק לזמן העבודה. אין בו התחייבות שחשבונית כלשהי תשולם, והוא לא מעריך כמה כסף יחזור. גבי מכין את התזכורות; האישור, וחלק מהזמן, נשארים אצלכם.</p>
        </div>
      </div>
    </section>
  );
}
