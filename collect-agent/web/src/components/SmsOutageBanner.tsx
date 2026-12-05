import { useApp } from '../store.tsx';
import { smsOutageSince, smsOutageText } from '../lib/smsOutage.ts';

/** 2902654a: שני ספקי ה-SMS נכשלים מעל שעה ⇒ באנר בבית; יורד מעצמו כש-/dashboard.sms_outage מתרוקן. צבעים ≥4.5:1. */
export function SmsOutageBanner() {
  const { smsOutage } = useApp();
  const text = smsOutageText(smsOutage);
  if (!text) return null;
  const since = smsOutageSince(smsOutage);
  return (
    <div role="alert" data-testid="sms-outage-banner" className="rounded-2xl border border-red-300 bg-red-50 text-ink-900 p-4 flex items-start gap-3">
      <span aria-hidden className="text-xl">📵</span>
      <div className="flex-1 min-w-0">
        <p className="font-extrabold text-red-900">{text}</p>
        <p className="text-sm">{since && <>מאז <span className="num whitespace-nowrap" data-testid="sms-outage-since">{since}</span>. </>}מיילים ממשיכים לצאת כרגיל. אין צורך לאשר שוב.</p>
      </div>
    </div>
  );
}
