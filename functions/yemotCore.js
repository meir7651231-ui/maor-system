/**
 * 📞 ליבת החיוג מהדפדפן דרך ימות המשיח — טהורה (בלי firebase), כדי שתיבדק בלי פריסה.
 * הדפדפן מקבל שם-משתמש וחתימה (HA1) של חשבון ה-SIP של אותו עובד בלבד. מפתח ה-API של
 * הארגון וסיסמת החשבון לא יוצאים מכאן, ולא נכתבים ללוג.
 *
 * מקורות: GetSipAccountsInCustomer — התיעוד של ימות (הפורום הרשמי, «API - גישת מפתחים»).
 * חישוב החתימה מול realm עם הסיומת ‎.wss — מהמדריך שקיבלנו מהלקוח; טרם אומת מול ימות.
 */
const crypto = require('crypto');

const SIP_HOST = 'sip.yemot.co.il';
const WS_URL = 'wss://sip.yemot.co.il/ws';
const API_BASE = 'https://www.call2all.co.il/ym/api/';
const TTL_MS = 10 * 60_000;
/** בקשת-רענון חוזרת בתוך החלון הזה מקבלת את מה שכבר נקרא — דפדפן תקוע לא מציף את ימות. */
const FRESH_MIN_MS = 30_000;
/** כישלון נשמר לזמן קצר, ובקשות מקבילות חולקות פנייה אחת — עובד/ת אחד/ת לא יציף את ימות. */
const FAIL_MS = 30_000;

class DialerError extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const low = (s) => String(s ?? '').trim().toLowerCase();
const validOrg = (org) => /^[a-z0-9-]{2,40}$/.test(org) && org !== 'root' && org !== 'default';

/**
 * מי מחובר, ומה הוא בארגון. ‏email_verified חובה (כמו nedarimPull): בלעדיו מי שפותח ראשון חשבון
 * עם המייל של עובד/ת היה מחייג על חשבון הארגון.
 * ‏deps: verifyIdToken(token) · readOrg(slug) ⇒ מסמך platformOrgs או null
 */
async function whoIs({ org, idToken }, deps) {
  if (!validOrg(org)) throw new DialerError(400, 'bad-org', 'ארגון לא תקין');
  if (!idToken) throw new DialerError(401, 'signed-out', 'צריך להתחבר למערכת');
  let tok;
  try {
    tok = await deps.verifyIdToken(idToken);
  } catch {
    throw new DialerError(401, 'signed-out', 'צריך להתחבר מחדש למערכת');
  }
  const email = low(tok && tok.email);
  if (!email) throw new DialerError(403, 'not-member', 'אין גישה לארגון הזה');
  const doc = await deps.readOrg(org);
  const manager = !!doc && low(doc.manager) === email;
  const member = manager || (!!doc && Array.isArray(doc.members) && doc.members.some((m) => low(m) === email));
  if (!doc || doc.deleted === true || !member) throw new DialerError(403, 'not-member', 'אין גישה לארגון הזה');
  return { email, manager, doc, verified: tok.email_verified === true };
}
const mustVerify = (who) => {
  if (!who.verified) throw new DialerError(403, 'unverified', 'כדי לחייג מהדפדפן צריך לאשר את כתובת המייל שלך');
  return who;
};
const memberOf = async (req, deps) => mustVerify(await whoIs(req, deps));

/** השלוחה שהמנהל/ת קבע/ה לעובד/ת — תמיד מהשרת, אף פעם לא ממה שהדפדפן שלח. */
function extensionOf(doc, email) {
  const cfgs = doc.memberConfigs && typeof doc.memberConfigs === 'object' ? doc.memberConfigs : {};
  const key = Object.hasOwn(cfgs, email) ? email : Object.keys(cfgs).find((k) => low(k) === email);
  const ext = String((key && cfgs[key] && cfgs[key].sipExt) ?? '').trim();
  return /^\d{1,6}$/.test(ext) ? ext : '';
}

/** deps נוספים: readSecrets(slug) · emailVerified(email) ⇒ האם לחשבון עם המייל הזה יש מייל מאומת · fetchImpl · now() */
function createDialer(deps) {
  const now = deps.now ?? Date.now;
  const cache = new Map();
  const pending = new Map();

  async function readAccount(token, ext) {
    let data = null;
    try {
      const res = await deps.fetchImpl(API_BASE + 'GetSipAccountsInCustomer', {
        method: 'POST',
        body: new URLSearchParams({ token }),
        signal: AbortSignal.timeout(10_000),
      });
      data = await res.json();
    } catch {
      throw new DialerError(502, 'yemot-down', 'ימות המשיח לא ענתה. מנסים שוב בעוד רגע');
    }
    if (!data || data.responseStatus !== 'OK' || !Array.isArray(data.accounts)) {
      throw new DialerError(502, 'yemot-refused', 'ימות המשיח לא קיבלה את המפתח של הארגון');
    }
    const acc = data.accounts.find((a) => a && String(a.customerExtension) === ext);
    if (!acc) throw new DialerError(409, 'no-account', 'השלוחה ' + ext + ' לא קיימת בימות המשיח');
    if (!/wss/i.test(String(acc.transport ?? ''))) {
      throw new DialerError(409, 'not-browser', 'השלוחה ' + ext + ' לא מוגדרת בימות המשיח לשיחות מהדפדפן');
    }
    const username = String(acc.id ?? '');
    const password = String(acc.password ?? '');
    // בלי הרשאה מתאימה הסיסמה חוזרת ריקה או כטקסט — לא חותמים על זה
    if (!/^[\w=.-]{1,64}$/.test(username) || !/^[\x21-\x7e]{6,128}$/.test(password) || /^(\*+|unauthorized|hidden|null|undefined)$/i.test(password)) {
      throw new DialerError(502, 'no-password', 'למפתח של הארגון אין הרשאה לחשבונות השיחה בימות המשיח');
    }
    return {
      username,
      ha1: crypto.createHash('md5').update(username + ':' + SIP_HOST + ':' + password).digest('hex'),
      realm: SIP_HOST + '.wss',
      host: SIP_HOST,
      wsUrl: WS_URL,
      callerId: String(acc.specialCallerID || acc.callerid || ''),
    };
  }

  return async function credentials({ org, idToken, fresh }) {
    const who = await whoIs({ org, idToken }, deps);
    const { email, doc } = who;
    if (doc.config?.integrations?.phone?.enabled !== true) throw new DialerError(404, 'off', 'החיוג מהדפדפן לא הופעל לארגון');
    const ext = extensionOf(doc, email);
    if (!ext) throw new DialerError(404, 'no-ext', 'לא נקבעה לך שלוחה');
    mustVerify(who); // רק למי שיש שלוחה — שאר העובדים לא רואים הודעה על חיוג שאין להם
    // המנהל/ת קובע/ת מי חבר/ה ואיזו שלוחה ⇒ סומכים על זה רק כשחשבון המנהל/ת מאומת (נבדק מול Auth, לא מהדפדפן)
    if (!who.manager && !(await deps.emailVerified(low(doc.manager)))) {
      throw new DialerError(403, 'manager-unverified', 'כדי להפעיל את החיוג, מנהל/ת הארגון צריך/ה להיכנס למערכת ולאשר את כתובת המייל');
    }
    // המפתח נקרא בכל בקשה, לפני המטמון: מפתח שנמחק מהכספת מפסיק לעבוד מיד
    const token = String((await deps.readSecrets(org))?.yemotToken ?? '').trim();
    if (!token) throw new DialerError(503, 'no-key', 'עוד לא הוכנס מפתח של ימות המשיח');
    const key = JSON.stringify([org, ext, crypto.createHash('sha256').update(token).digest('hex')]);
    const hit = cache.get(key);
    if (hit && now() - hit.at < (hit.error ? FAIL_MS : fresh ? FRESH_MIN_MS : TTL_MS)) {
      if (hit.error) throw hit.error;
      return hit.value;
    }
    if (!pending.has(key)) {
      const save = (entry) => { if (cache.size > 200) cache.clear(); cache.set(key, { ...entry, at: now() }); };
      pending.set(key, readAccount(token, ext)
        .then((value) => { save({ value }); return value; }, (error) => { save({ error }); throw error; })
        .finally(() => pending.delete(key)));
    }
    return pending.get(key);
  };
}

module.exports = { createDialer, memberOf, extensionOf, DialerError, SIP_HOST, WS_URL, API_BASE };
