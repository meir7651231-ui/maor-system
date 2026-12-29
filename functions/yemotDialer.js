/**
 * 📞 yemotDialer — פרטי-החיבור לחיוג מהדפדפן (ימות המשיח), לעובד/ת המחובר/ת בלבד.
 * ‏POST ‎{org, fresh}‎ + ‏Authorization: Bearer <Firebase ID token>. הלוגיקה והבדיקות: yemotCore.js.
 * דורש: integrations.phone.enabled בקונפיג-הארגון · yemotToken בכספת · sipExt בכרטיס-העובד.
 */
const { onRequest } = require('firebase-functions/v2/https');
const { getFirestore } = require('firebase-admin/firestore');
const { getAuth } = require('firebase-admin/auth');
const { createDialer, DialerError } = require('./yemotCore');

const read = async (path) => {
  const d = await getFirestore().doc(path).get();
  return d.exists ? (d.data() ?? {}) : null;
};
const credentials = createDialer({
  verifyIdToken: (t) => getAuth().verifyIdToken(t),
  readOrg: (slug) => read('platformOrgs/' + slug),
  readSecrets: (slug) => read('orgSecrets/' + slug),
  emailVerified: async (email) => {
    try { const u = await getAuth().getUserByEmail(email); return u.emailVerified === true && !u.disabled; } catch (e) {
      if (e && (e.code === 'auth/user-not-found' || e.code === 'auth/invalid-email')) return false;
      throw e;
    }
  },
  fetchImpl: (...a) => fetch(...a),
});

exports.yemotDialer = onRequest({ maxInstances: 5 }, async (req, res) => {
  res.set('Access-Control-Allow-Origin', '*');
  res.set('Access-Control-Allow-Headers', 'Authorization, Content-Type');
  res.set('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.set('Cache-Control', 'no-store');
  if (req.method === 'OPTIONS') return res.status(204).send('');
  if (req.method !== 'POST') return res.status(405).send('POST only');
  const bearer = /^Bearer (.+)$/i.exec(req.get('authorization') || '');
  const body = req.body && typeof req.body === 'object' ? req.body : {};
  try {
    const value = await credentials({ org: String(body.org ?? ''), idToken: bearer && bearer[1], fresh: body.fresh === true });
    return res.status(200).json({ ok: true, ...value });
  } catch (e) {
    if (e instanceof DialerError) return res.status(e.status).json({ ok: false, code: e.code, error: e.message });
    console.error('yemotDialer:', String((e && e.code) || 'error')); // בלי הודעה גולמית — שלא ידלוף פרט ללוג
    return res.status(500).json({ ok: false, code: 'server', error: 'שגיאת שרת. מנסים שוב בעוד רגע' });
  }
});
