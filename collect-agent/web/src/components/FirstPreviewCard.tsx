// R6: «ככה ייראו התזכורות» — כרטיס בראש הבית עד שיוצאת התזכורת הראשונה. מציג את הנוסח האמיתי של
// התזכורת הראשונה בתור (GET /reminders/{rid}/preview — קריאה בלבד, לא משנה מצב) ופותח את מסך התצוגה
// והאישור הקיים. אין כאן כפתור שליחה: האישור נשאר במקום אחד בלבד (MessagePreview).
import { useEffect, useState } from 'react';
import { api } from '../api.ts';
import { FIRST_PREVIEW_CTA, FIRST_PREVIEW_HEAD, FIRST_PREVIEW_PROMISE, FIRST_PREVIEW_SAMPLE, FIRST_PREVIEW_WAIT,
  channelLabel, pickSample, type FirstPreviewMode, type SampleMsg } from '../lib/firstPreview.ts';
import { Button } from './ui.tsx';
import { fmtPhone } from '../lib/format.ts';

export function FirstPreviewCard({ mode, reminderId, name, onOpen }: {
  mode: FirstPreviewMode; reminderId?: number; name?: string; onOpen: () => void }) {
  const [sample, setSample] = useState<SampleMsg | null>(null);
  useEffect(() => {
    setSample(null);
    if (mode !== 'preview' || !reminderId) return;
    let dead = false;
    api.preview(reminderId).then(v => { if (!dead) setSample(pickSample(v.messages)); }).catch(() => { /* הכרטיס עובד גם בלי הדוגמה */ });
    return () => { dead = true; };
  }, [mode, reminderId]);
  if (!mode) return null;
  return (
    <section data-testid="first-preview" aria-labelledby="first-preview-h"
      className="rounded-2xl border border-brand-100 bg-brand-50 p-4 md:p-5">
      <h2 id="first-preview-h" className="text-lg font-extrabold text-ink-900">{FIRST_PREVIEW_HEAD}</h2>
      <p className="mt-1 font-bold text-ink-900" data-testid="first-preview-promise">🔒 {FIRST_PREVIEW_PROMISE}</p>
      {mode === 'waiting' && <p className="mt-2 text-sm text-ink-700" data-testid="first-preview-wait">{FIRST_PREVIEW_WAIT}</p>}
      {mode === 'preview' && <>
        {sample && <div className="mt-3" data-testid="first-preview-sample">
          <p className="text-sm text-ink-700">{FIRST_PREVIEW_SAMPLE} {name && <b className="text-ink-900">{name}</b>}
            {' · '}{channelLabel(sample.channel)} <span className="num" dir="ltr">{sample.channel === 'sms' ? fmtPhone(sample.to) : sample.to}</span></p>
          <p className="mt-2 rounded-xl bg-white ring-1 ring-inset ring-brand-100 p-3 text-ink-900 whitespace-pre-wrap break-words"
            data-testid="first-preview-body">{sample.body}</p>
        </div>}
        <div className="mt-3"><Button onClick={onOpen} data-testid="first-preview-open">{FIRST_PREVIEW_CTA}</Button></div>
      </>}
    </section>
  );
}
