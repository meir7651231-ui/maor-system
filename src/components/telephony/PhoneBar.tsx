/**
 * 📞 חיוג מהדפדפן — החיבור היחיד לכל האפליקציה + סרגל-השיחה (מענה · השתקה · ניתוק).
 * נטען (lazy) רק בארגון שבו integrations.phone דלוק, אחרי הכניסה. לא מחובר / מספר בחו"ל ⇒ כל
 * כפתורי 📞 עובדים בדיוק כמו היום. שום מסך או כפתור קיים לא משתנה: מאזין אחד על קישורי tel:.
 */
import { useEffect, useRef, useState } from 'react';
import { PHONE_IDLE, WebPhone, loadSip, type PhoneState, type PhoneView } from '../../lib/telephony/webPhone';
import { dialFromHref } from '../../lib/telephony/phoneNumber';
import { nsLsKey } from '../../store/persist';
import { Btn } from '../ui';

const TITLES: Partial<Record<PhoneState, string>> = { calling: 'מחייג…', ringing: 'מצלצל…', incoming: 'שיחה נכנסת', active: 'בשיחה' };

const clock = (ms: number) => { const s = Math.max(0, Math.floor(ms / 1000)); return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0'); };

/** ‏onIncoming פותח את «מי מתקשר?» דרך state ולא דרך ה-hash — שינוי-hash סוגר מסכים פתוחים. */
export function PhoneBar(props: { onIncoming: (number: string) => void }) {
  const [v, setV] = useState<PhoneView>(PHONE_IDLE);
  const [now, setNow] = useState(0);
  const ref = useRef<WebPhone | null>(null);
  const incoming = useRef(props.onIncoming);
  useEffect(() => { incoming.current = props.onIncoming; });

  useEffect(() => {
    const phone = new WebPhone({
      loadSip,
      credentials: async (fresh) => (await import('../../store/cloudSync')).fetchDialerCredentials(fresh),
      onIncoming: (n) => incoming.current(n),
    });
    ref.current = phone;
    const off = phone.subscribe(setV);

    const onClick = (e: MouseEvent) => {
      if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      const link = (e.target as Element | null)?.closest?.('a[href^="tel:"]');
      if (!link || (!phone.canDial && !phone.busy)) return;
      const n = dialFromHref(link.getAttribute('href'));
      if (!n) return;
      e.preventDefault(); // בלי stopPropagation: הפעולות הקיימות של הקישור נשמרות
      void phone.dial(n);
    };
    document.addEventListener('click', onClick, true);

    // ימות לא תומכת בשני מכשירים על אותו חשבון ⇒ רק לשונית אחת מתחברת, והבאה מחליפה אותה כשהיא נסגרת
    const abort = new AbortController();
    let release = () => {};
    let held = !navigator.locks;
    const run = () => { held = true; void phone.connect(); };
    if (navigator.locks) {
      navigator.locks.request(nsLsKey('maor_webphone'), { signal: abort.signal }, () => {
        if (abort.signal.aborted) return undefined;
        run();
        return new Promise<void>((r) => { release = r; });
      }).catch(() => {});
    } else run();

    const bye = () => phone.disconnect();
    const back = (e: PageTransitionEvent) => { if (e.persisted && held) run(); }; // חזרה עם כפתור «אחורה»
    const guard = (e: BeforeUnloadEvent) => { if (phone.busy) e.preventDefault(); };
    window.addEventListener('pagehide', bye);
    window.addEventListener('pageshow', back);
    window.addEventListener('beforeunload', guard);
    return () => {
      window.removeEventListener('pagehide', bye);
      window.removeEventListener('pageshow', back);
      window.removeEventListener('beforeunload', guard);
      document.removeEventListener('click', onClick, true);
      abort.abort();
      phone.disconnect();
      release();
      off();
      ref.current = null;
    };
  }, []);

  useEffect(() => {
    if (!v.answeredAt) return;
    setNow(Date.now());
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [v.answeredAt]);

  const inCall = !!TITLES[v.state];
  // הודעת-סיום («השיחה הסתיימה») נעלמת לבד; הודעת-חיבור נשארת עד שסוגרים או מצליחים
  useEffect(() => {
    if (inCall || !v.message || v.canRetry) return;
    const t = setTimeout(() => ref.current?.dismiss(), 8000);
    return () => clearTimeout(t);
  }, [inCall, v.message, v.canRetry]);

  const sendMail = async () => {
    try {
      await (await import('../../store/cloudSync')).resendEmailVerification();
      ref.current?.tell('שלחנו קישור למייל שלך. לוחצים עליו, חוזרים לכאן ולוחצים «ניסיון חוזר»');
    } catch {
      ref.current?.tell('השליחה נכשלה. מנסים שוב בעוד דקה');
    }
  };

  if (!inCall && !v.message) return null;
  return (
    <div className="phone-bar" role="region" aria-label="שיחת טלפון">
      <span role="status" aria-live="polite" style={{ minWidth: 0 }}>
        {inCall ? (
          <>
            <b>📞 {TITLES[v.state]}</b> <span dir="ltr">{v.number || (v.state === 'incoming' ? 'מספר חסוי' : '')}</span>
            {!v.answeredAt && v.state !== 'incoming' && v.callerId && <span className="phone-bar-sub"> · יוצג <span dir="ltr">{v.callerId}</span></span>}
            {v.message && <span className="phone-bar-sub"> · {v.message}</span>}
          </>
        ) : <>📞 {v.message}</>}
      </span>
      {v.state === 'active' && <span dir="ltr">{clock(now - v.answeredAt)}</span>}
      {v.state === 'incoming' && <Btn kind="primary" onClick={() => void ref.current?.answer()}>מענה</Btn>}
      {v.state === 'active' && <Btn onClick={() => ref.current?.toggleMute()}>{v.muted ? 'ביטול השתקה' : 'השתקה'}</Btn>}
      {inCall && <Btn kind="danger" onClick={() => ref.current?.hangup()}>ניתוק</Btn>}
      {!inCall && v.needsMail && <Btn sm onClick={() => void sendMail()}>לשלוח לי קישור לאישור</Btn>}
      {!inCall && v.canRetry && <Btn sm onClick={() => ref.current?.retry()}>ניסיון חוזר</Btn>}
      {!inCall && <Btn sm onClick={() => ref.current?.dismiss()} title="סגירת ההודעה">✕</Btn>}
    </div>
  );
}
