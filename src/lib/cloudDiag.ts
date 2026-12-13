/**
 * 🩺 אבחון-ענן — הכרעה טהורה (13.12.2026). מקבל את תוצאות probeCloud + מה שנטען במכשיר,
 * ומחזיר שורה תחתונה בעברית פשוטה: מה הבעיה ולמה. בלי store/DOM — נבדק ביחידה.
 */
import type { CloudProbe } from './cloud';

export type DiagKind = 'network' | 'stream' | 'permission' | 'membership' | 'empty' | 'not-loaded' | 'ok' | 'unknown';
export interface DiagVerdict { kind: DiagKind; title: string; detail: string }

const NET_CODES = new Set(['unavailable', 'timeout', 'deadline-exceeded', 'Failed to fetch', 'TypeError: Failed to fetch']);
const isNet = (c?: string | number) => typeof c === 'string' && (NET_CODES.has(c) || /fetch|network|timeout|unavailable/i.test(c));

export function diagVerdict(p: CloudProbe, localCounts: { families: number; supporters: number }): DiagVerdict {
  const rows = p.rows;
  const denied = rows.filter((r) => r.code === 'permission-denied');
  const net = rows.filter((r) => !r.ok && isNet(r.code));
  const okRows = rows.filter((r) => r.ok);
  const cloudTotal = okRows.reduce((n, r) => n + (r.count ?? 0), 0);
  if (isNet(p.https.status) || (net.length && net.length >= rows.length - 1)) {
    return { kind: 'network', title: 'המחשב לא מצליח להגיע לענן', detail: 'החיבור לשרת הנתונים של Google נחסם או נקטע. הסיבה השכיחה: סינון אינטרנט (נטפרי/אתרוג/רימון) או רשת חלשה. יש לבקש מהסינון לפתוח את firestore.googleapis.com.' };
  }
  // אומת באמולטור מול ה-Rules האמיתיים (13.12): מייל שנשמר ברשימה באות-גדולה/רווח ⇒ **הכול** permission-denied,
  // כולל מסמך-הארגון עצמו — אז אי-אפשר לראות את הרשימה, וזו ההכרעה.
  if (p.org?.code === 'permission-denied') {
    return { kind: 'membership', title: 'הענן לא מזהה את המייל הזה כחבר בארגון', detail: 'הענן חוסם אפילו את פרטי הארגון — המייל לא רשום, או רשום באותיות גדולות/עם רווח (המערכת מכניסה, הענן מסרב). תיקון: לוח בקרה ← הארגון ← «עדכון מנהל» או הוספת חבר/ה עם המייל ' + p.email.toLowerCase() + ' באותיות קטנות; ואז יציאה וכניסה מחדש.' };
  }
  if (p.org && !p.org.code && p.org.exists && !p.org.inMembersExact && !p.org.managerExact) {
    return {
      kind: 'membership',
      title: 'המייל לא רשום בארגון בדיוק כפי שהענן בודק',
      detail: p.org.inMembersLoose || p.org.managerLoose
        ? 'המייל מופיע ברשימה אבל באותיות גדולות או עם רווח — המערכת מכניסה, הענן מסרב. תיקון: לוח בקרה ← הארגון ← «עדכון מנהל» עם המייל באותיות קטנות.'
        : 'המייל לא מופיע ברשימת החברים ולא כמנהל. תיקון: לוח בקרה ← הארגון ← הוספה כחבר/ה או «עדכון מנהל».',
    };
  }
  // ערוץ-חי תקוע (13.12, דוח-אמת מהלקוח החי): ספירות ו-HTTPS עוברים מהר, אבל קריאת meta מהערוץ-החי
  // נתקעת ⇒ הסנכרון נשאר "connecting" והמסך ריק/איטי. לא הרשאה ולא נתונים — דרך-ההעברה.
  const meta = rows.find((r) => r.name === 'meta');
  if (meta && !meta.ok && isNet(meta.code) && okRows.length >= rows.length - 1 && okRows.length > 0) {
    const kb = p.https.bytes !== undefined ? Math.round(p.https.bytes / 1024) : undefined;
    const big = kb !== undefined && kb > 400;
    return {
      kind: 'stream',
      title: 'הנתונים בענן תקינים — אבל החיבור החי למחשב הזה נתקע',
      detail: (big ? 'קובץ ההגדרות של הארגון גדול מאוד (' + kb + 'KB) — זו כנראה הסיבה. ' : '')
        + (p.compat
          ? 'מצב התאימות כבר דלוק במחשב הזה ועדיין נתקע — יש לשלוח את הדוח הזה.'
          : 'הסיבה השכיחה: סינון אינטרנט שמעכב חיבור חי. פתרון: ללחוץ למטה על «🛜 הפעלת מצב תאימות לאינטרנט מסונן» (משפיע רק על המחשב הזה), ואז לחכות שהמערכת תיטען מחדש.'),
    };
  }
  if (denied.length) {
    return { kind: 'permission', title: 'הענן מסרב לתת נתונים לחשבון הזה', detail: 'נחסמו: ' + denied.map((r) => r.name).join(', ') + '. אם יש לחשבון הגבלת ייעודים בכרטיס-העובד — לבטל אותה, או להגדיר אותו כמנהל.' };
  }
  if (okRows.length === rows.length && cloudTotal === 0) {
    return { kind: 'empty', title: 'הענן עונה — אבל הארגון הזה ריק', detail: 'אין נתונים בכתובת הארגון שנבחר (' + p.slug + '). ייתכן שהנתונים נמצאים בארגון אחר או בשורש.' };
  }
  if (cloudTotal > 0 && localCounts.families + localCounts.supporters === 0) {
    return { kind: 'not-loaded', title: 'הנתונים קיימים בענן — אבל לא נטענו למכשיר', detail: 'בענן יש ' + cloudTotal.toLocaleString('he-IL') + ' רשומות. לרענן את הדף ולהמתין כמה דקות; אם לא עוזר — לשלוח את הדוח הזה.' };
  }
  if (cloudTotal > 0) return { kind: 'ok', title: 'הענן תקין והנתונים נטענו', detail: 'בענן ' + cloudTotal.toLocaleString('he-IL') + ' רשומות.' };
  return { kind: 'unknown', title: 'לא ברור — שלחו את הדוח', detail: 'חלק מהבדיקות נכשלו בקודים: ' + rows.filter((r) => !r.ok).map((r) => r.name + '=' + r.code).join(', ') };
}

/** דוח-טקסט להעתקה (וואטסאפ/מייל) — ספירות וקודים בלבד, בלי תוכן רשומות. */
export function diagReport(p: CloudProbe, v: DiagVerdict, extra: Record<string, string>): string {
  const lines = [
    '🩺 אבחון ענן — ' + v.title,
    v.detail,
    '',
    'ארגון: ' + p.slug + (p.cloudRoot ? ' (שורש)' : ''),
    'חשבון: ' + p.email + (p.emailVerified ? ' · מאומת' : ' · לא מאומת'),
    'HTTPS לענן: ' + p.https.status + ' (' + p.https.ms + 'ms)' + (p.https.bytes !== undefined ? ' · גודל meta ' + Math.round(p.https.bytes / 1024) + 'KB' : ''),
    'מצב תאימות: ' + (p.compat ? 'דלוק' : 'כבוי'),
  ];
  if (p.org) {
    lines.push(p.org.code
      ? 'מסמך הארגון: ' + p.org.code
      : 'רישום: חבר=' + (p.org.inMembersExact ? 'כן' : p.org.inMembersLoose ? 'כן-אבל-אותיות/רווח' : 'לא') + ' · מנהל=' + (p.org.managerExact ? 'כן' : p.org.managerLoose ? 'כן-אבל-אותיות/רווח' : 'לא') + ' · ייעודים מוגבלים=' + (p.org.designations ?? 0));
  }
  for (const [k, val] of Object.entries(extra)) lines.push(k + ': ' + val);
  lines.push('');
  for (const r of p.rows) lines.push((r.ok ? '✓ ' : '✗ ') + r.name + ': ' + (r.ok ? (r.exists !== undefined ? (r.exists ? 'קיים' : 'לא קיים') : String(r.count)) : r.code) + ' · ' + r.ms + 'ms');
  return lines.join('\n');
}
