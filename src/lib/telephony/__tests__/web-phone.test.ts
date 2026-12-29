/** 📞 חיוג מהדפדפן — הלוגיקה הטהורה + הגנות-מקור. השיחה עצמה נבדקת ב-e2e/yemot-dialer-smoke.mjs. */
import { describe, expect, it } from 'vitest';
import { busyDetector } from '../busyTone';
import { dialFromHref, isIsraeliDial, normalizeDial } from '../phoneNumber';
import { failReason, failurePlan, retryDelay } from '../webPhone';
import { extProblem, sipRows } from '../../../components/telephony/SipExtensions';
import { callerHash } from '../../../components/telephony/PhoneBar';
import appSrc from '../../../App.tsx?raw';
import cloudSrc from '../../cloud.ts?raw';
import engineSrc from '../webPhone.ts?raw';
import barSrc from '../../../components/telephony/PhoneBar.tsx?raw';
import panelSrc from '../../../components/platform/ManagerPanel.tsx?raw';

describe('📞 מספרים', () => {
  it('כל הצורות המקובלות הופכות למספר מקומי', () => {
    for (const x of ['052-123-4567', '+972 52-1234567', '972521234567', '00972521234567', '+972 (0)52 1234567']) expect(normalizeDial(x)).toBe('0521234567');
    expect(dialFromHref('tel:02-5000000')).toBe('025000000');
    expect(dialFromHref('tel:%2B972521234567')).toBe('0521234567');
  });
  it('חו"ל, פרימיום, מקוצר ושבור — הקישור ממשיך לעבוד כמו היום', () => {
    for (const h of ['tel:+17185550100', 'tel:1900123456', 'tel:*2700', 'tel:100', 'tel:', 'tel:%E0%A4%A', 'mailto:a@b.c', null]) expect(dialFromHref(h)).toBeNull();
    expect(isIsraeliDial('052123456')).toBe(false);
    expect(isIsraeliDial('0721234567')).toBe(true);
  });
});

/** מזין רצף [סוג, משך-במ"ש] בדגימות של 40 מ"ש; מחזיר את רגע-הזיהוי או 0. */
function play(seq: Array<['silence' | 'tone' | 'other', number]>, needed = 8): number {
  const d = busyDetector(() => needed);
  let t = 1000;
  for (const [k, ms] of seq) for (let i = 0; i < ms / 40; i++) { t += 40; if (d(k, t)) return t - 1000; }
  return 0;
}
const loop = <T,>(n: number, ...x: T[]): T[] => Array.from({ length: n }, () => x).flat();

describe('📞 צליל-תפוס', () => {
  it('חצי שנייה צליל וחצי שקט מזוהה תוך כמה שניות', () => {
    const at = play([['silence', 400], ...loop(10, ['tone', 500] as const, ['silence', 500] as const).map((x) => [...x] as ['tone' | 'silence', number])]);
    expect(at).toBeGreaterThan(3000);
    expect(at).toBeLessThan(6000);
  });
  it('צליל-חיוג, דיבור וצליל רצוף לא מנתקים', () => {
    expect(play(loop(8, ['tone', 1000] as ['tone', number], ['silence', 3000] as ['silence', number]) as never)).toBe(0);
    expect(play(loop(20, ['other', 400] as ['other', number], ['silence', 400] as ['silence', number]) as never)).toBe(0);
    expect(play([['tone', 30_000]])).toBe(0);
  });
});

describe('📞 הודעות וניסיונות', () => {
  it('למי שאין חייגן — שקט; תקלת-הגדרה — הודעה בלי לולאה; תקלת-רשת — ניסיון חוזר', () => {
    for (const c of ['off', 'no-ext', 'no-key', 'not-member']) expect(failurePlan(c)).toBe('quiet');
    for (const c of ['no-account', 'yemot-refused', 'unverified', 'not-browser']) expect(failurePlan(c)).toBe('tell');
    for (const c of ['network', 'yemot-down', 'server']) expect(failurePlan(c)).toBe('retry');
    expect([0, 1, 2, 3, 9].map(retryDelay)).toEqual([10_000, 30_000, 60_000, 300_000, 300_000]);
  });
  it('למה השיחה לא יצאה — בעברית', () => {
    expect(failReason({ incoming: false, status: 486 })).toBe('תפוס');
    expect(failReason({ incoming: false, status: 480 })).toBe('אין מענה');
    expect(failReason({ incoming: false, status: 403 })).toContain('יחידות');
    expect(failReason({ incoming: true, cause: 'Canceled' })).toBe('שיחה שלא נענתה');
    expect(failReason({ incoming: false, status: 503 })).toContain('503');
  });
  it('שיחה נכנסת פותחת את «מי מתקשר?» הקיים; מספר חסוי — חלון ריק', () => {
    expect(callerHash('0521234567')).toBe('#call=0521234567');
    expect(callerHash('')).toBe('#caller');
  });
});

describe('📞 שלוחות בפאנל-המנהל', () => {
  const rows = sipRows('Boss@x.co', ['dana@x.co', 'boss@x.co'], { 'boss@x.co': { sipExt: '1' }, 'dana@x.co': { displayName: 'דנה' } });
  it('המנהל/ת ראשון/ה, בלי כפילות', () => {
    expect(rows).toEqual([{ email: 'boss@x.co', name: '', ext: '1' }, { email: 'dana@x.co', name: 'דנה', ext: '' }]);
  });
  it('ספרות בלבד, ושלוחה אחת לכל עובד/ת', () => {
    expect(extProblem('2', 'dana@x.co', rows)).toBe('');
    expect(extProblem('', 'dana@x.co', rows)).toBe('');
    expect(extProblem('1', 'boss@x.co', rows)).toBe('');
    expect(extProblem('1', 'dana@x.co', rows)).toContain('כבר שייכת');
    expect(extProblem('2a', 'dana@x.co', rows)).toContain('ספרות');
  });
});

describe('🛡 ratchet — גידור ופרטיות', () => {
  it('כבוי כברירת-מחדל: רק integrations.phone + חבר/ת-ארגון מחובר/ת; נטען בנפרד', () => {
    expect(appSrc).toMatch(/const phoneOn = .*cloud\.membership === 'member'.*telephonyOn\(config\) && integrationOn\(config, 'phone'\);/);
    expect(appSrc).toContain('{phoneOn && (');
    expect(appSrc).toContain("import('./components/telephony/PhoneBar')");
    expect(appSrc).not.toMatch(/from '\.\/components\/telephony\/PhoneBar'/);
    expect(panelSrc).toContain("integrationOn(config, 'phone') && org && (");
  });
  it('JsSIP ב-import דינמי בלבד; הענן לא גורר את המנוע', () => {
    expect(engineSrc).toContain("import('jssip')");
    expect(engineSrc).not.toMatch(/from 'jssip'/);
    expect(cloudSrc).toContain("from './telephony/dialerTypes'");
    expect(cloudSrc).not.toContain('webPhone');
  });
  it('הדפדפן לא מכיר מפתח או סיסמה, ולא שומר את החתימה', () => {
    for (const src of [engineSrc, barSrc]) expect(src).not.toMatch(/yemotToken|password|localStorage|console\./);
  });
});
