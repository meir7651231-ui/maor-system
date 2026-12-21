// גבי עיצוב 20.12–21.12 (H10 · R4): קופסת כיסוי פרטי הקשר — משותפת להגדרות ולמסך הבית. הנוסח ב-lib/contactCoverage.ts.
import type { ReactNode } from 'react';
import { coverageNotice, type ContactCoverage } from '../lib/contactCoverage.ts';

export function CoverageBox({ c, testid, warnOnly = false, action, className = 'mt-2' }: {
  c: ContactCoverage | null | undefined; testid: string;
  /** מסך הבית: רק כשיש חשבוניות שלא תצא עליהן תזכורת (Z>0) — אחרת זה רעש */
  warnOnly?: boolean; action?: ReactNode; className?: string;
}) {
  const cn = coverageNotice(c);
  if (!cn || (warnOnly && cn.tone !== 'warn')) return null;
  return (
    <div role="status" data-testid={testid} data-tone={cn.tone}
      className={`${className} rounded-xl p-3 text-sm ${cn.tone === 'warn' ? 'bg-amber-50 border border-amber-200 text-amber-900' : 'bg-ink-50 text-ink-700'}`}>
      <p className="font-bold">📇 {cn.line}</p>
      {cn.hint && <p className="mt-1 text-ink-700" data-testid={`${testid}-hint`}>{cn.hint}</p>}
      {action}
    </div>
  );
}
