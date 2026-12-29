/** 📞 ליבת החיוג מהדפדפן: מי מקבל פרטי-חיבור, ומה לעולם לא יוצא מהשרת. בלי רשת — ימות מדומה. */
import { describe, expect, it } from 'vitest';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';

const { createDialer, memberOf } = createRequire(import.meta.url)('./yemotCore.js');

const ORGS = {
  'org-a': {
    manager: 'Boss@example.com', members: ['boss@example.com', 'dana@example.com', 'noext@example.com', 'five@example.com', 'udp@example.com', 'masked@example.com'],
    config: { integrations: { phone: { enabled: true } } },
    memberConfigs: { 'boss@example.com': { sipExt: '1' }, 'dana@example.com': { sipExt: '2' }, 'five@example.com': { sipExt: '5' }, 'udp@example.com': { sipExt: '3' }, 'masked@example.com': { sipExt: '4' } },
  },
  'org-b': { manager: 'eve@example.com', members: [], config: { integrations: { phone: { enabled: true } } }, memberConfigs: { 'eve@example.com': { sipExt: '1' } } },
  'org-off': { manager: 'boss@example.com', members: [], config: {}, memberConfigs: { 'boss@example.com': { sipExt: '1' } } },
  'org-gone': { deleted: true, manager: 'boss@example.com', members: [] },
};
const acc = (ext, extra = {}) => ({ id: 'user' + ext, customerExtension: ext, transport: 'wss', password: 'pw-for-' + ext + '-x', callerid: '0720000000', ...extra });
function setup({ secrets = { 'org-a': { yemotToken: 'KEY-A' } }, reply, verified = true, bossVerified = true } = {}) {
  const calls = [];
  let t = 1_000_000;
  const store = structuredClone(secrets);
  const get = createDialer({
    verifyIdToken: async (x) => { if (x === 'expired') throw new Error('x'); return { email: x, email_verified: verified }; },
    readOrg: async (s) => ORGS[s] ?? null,
    readSecrets: async (s) => store[s] ?? null,
    emailVerified: async (m) => m === 'boss@example.com' && bossVerified,
    now: () => t,
    fetchImpl: async (url, init) => {
      calls.push({ url, body: String(init.body) });
      if (reply) return reply();
      return { json: async () => ({ responseStatus: 'OK', accounts: [acc(1), acc(2, { specialCallerID: '0721111111' }), acc(3, { transport: 'udp' }), acc(4, { password: '' })] }) };
    },
  });
  return { get, calls, store, later: (ms) => { t += ms; } };
}
const codeOf = (p) => p.then(() => 'ok', (e) => e.code);

describe('📞 yemotCore', () => {
  it('עובדת מחוברת מקבלת חתימה לשלוחה שלה בלבד — בלי סיסמה ובלי מפתח', async () => {
    const s = setup();
    const v = await s.get({ org: 'org-a', idToken: 'dana@example.com' });
    expect(v).toEqual({
      username: 'user2', ha1: createHash('md5').update('user2:sip.yemot.co.il:pw-for-2-x').digest('hex'),
      realm: 'sip.yemot.co.il.wss', host: 'sip.yemot.co.il', wsUrl: 'wss://sip.yemot.co.il/ws', callerId: '0721111111',
    });
    expect(JSON.stringify(v)).not.toMatch(/pw-for|KEY-A/);
    expect(s.calls[0].url).not.toContain('KEY-A'); // המפתח בגוף ולא בכתובת
    expect(s.calls[0].body).toBe('token=KEY-A');
  });

  it('כל סירוב עם הקוד שלו, ובלי לפנות לימות כשאין הרשאה', async () => {
    const s = setup();
    const c = (org, idToken) => codeOf(s.get({ org, idToken }));
    expect(await c('root', 'boss@example.com')).toBe('bad-org');
    expect(await c('../x', 'boss@example.com')).toBe('bad-org');
    expect(await c('org-a', '')).toBe('signed-out');
    expect(await c('org-a', 'expired')).toBe('signed-out');
    expect(await c('org-a', 'eve@example.com')).toBe('not-member'); // מנהלת של ארגון אחר
    expect(await c('org-none', 'boss@example.com')).toBe('not-member');
    expect(await c('org-gone', 'boss@example.com')).toBe('not-member');
    expect(await c('org-off', 'boss@example.com')).toBe('off');
    expect(await c('org-a', 'noext@example.com')).toBe('no-ext');
    expect(await c('org-b', 'eve@example.com')).toBe('no-key'); // לא נופלים למפתח של ארגון אחר
    expect(s.calls).toHaveLength(0);
    expect(await c('org-a', 'five@example.com')).toBe('no-account');
    expect(await c('org-a', 'udp@example.com')).toBe('not-browser');
    expect(await c('org-a', 'masked@example.com')).toBe('no-password');
  });

  it('מייל שלא אומת: לא מקבל פרטים; ומי שאין לו שלוחה לא מקבל על זה הודעה', async () => {
    const s = setup({ verified: false });
    expect(await codeOf(s.get({ org: 'org-a', idToken: 'dana@example.com' }))).toBe('unverified');
    expect(await codeOf(s.get({ org: 'org-a', idToken: 'noext@example.com' }))).toBe('no-ext');
    expect(s.calls).toHaveLength(0);
    // yemotProxy נשען על memberOf — גם שם מייל לא-מאומת נעצר
    const deps = { verifyIdToken: async () => ({ email: 'boss@example.com', email_verified: false }), readOrg: async (x) => ORGS[x] };
    expect(await codeOf(memberOf({ org: 'org-a', idToken: 'x' }, deps))).toBe('unverified');
  });

  it('מנהל/ת בלי מייל מאומת: אף עובד/ת לא מקבל/ת פרטים (מי שתפס כתובת של מנהל/ת לא מחלק שלוחות)', async () => {
    const s = setup({ bossVerified: false });
    expect(await codeOf(s.get({ org: 'org-a', idToken: 'dana@example.com' }))).toBe('manager-unverified');
    expect(s.calls).toHaveLength(0);
  });

  it('בקשות מקבילות וכישלונות חוזרים לא מציפים את ימות', async () => {
    const s = setup();
    await Promise.all(Array.from({ length: 50 }, () => s.get({ org: 'org-a', idToken: 'dana@example.com' })));
    expect(s.calls).toHaveLength(1);
    const f = setup({ reply: () => ({ json: async () => ({ responseStatus: 'ERROR' }) }) });
    for (let i = 0; i < 20; i++) expect(await codeOf(f.get({ org: 'org-a', idToken: 'dana@example.com', fresh: true }))).toBe('yemot-refused');
    expect(f.calls).toHaveLength(1);
    f.later(31_000);
    await codeOf(f.get({ org: 'org-a', idToken: 'dana@example.com' }));
    expect(f.calls).toHaveLength(2);
  });

  it('סיסמה מוסתרת לא נחתמת', async () => {
    const s = setup({ reply: () => ({ json: async () => ({ responseStatus: 'OK', accounts: [acc(2, { password: '********' })] }) }) });
    expect(await codeOf(s.get({ org: 'org-a', idToken: 'dana@example.com' }))).toBe('no-password');
  });

  it('ימות לא עונה / דוחה את המפתח — קוד ברור, בלי מידע גולמי', async () => {
    const down = setup({ reply: () => { throw new Error('KEY-A leaked'); } });
    const e = await down.get({ org: 'org-a', idToken: 'dana@example.com' }).catch((x) => x);
    expect(e.code).toBe('yemot-down');
    expect(e.message).not.toContain('KEY-A');
    const refused = setup({ reply: () => ({ json: async () => ({ responseStatus: 'ERROR', message: 'KEY-A' }) }) });
    const r = await refused.get({ org: 'org-a', idToken: 'dana@example.com' }).catch((x) => x);
    expect(r.code).toBe('yemot-refused');
    expect(r.message).not.toContain('KEY-A');
  });

  it('מטמון 10 דקות; רענון לא מציף; מפתח שנמחק מפסיק לעבוד מיד', async () => {
    const s = setup();
    const ask = (fresh) => s.get({ org: 'org-a', idToken: 'dana@example.com', fresh });
    await ask(); await ask(); await ask(true);
    expect(s.calls).toHaveLength(1);
    s.later(31_000); await ask(true);
    expect(s.calls).toHaveLength(2);
    s.later(11 * 60_000); await ask();
    expect(s.calls).toHaveLength(3);
    s.store['org-a'] = { yemotToken: 'KEY-NEW' }; await ask();
    expect(s.calls).toHaveLength(4);
    s.store['org-a'] = {};
    expect(await codeOf(ask())).toBe('no-key');
  });
});
