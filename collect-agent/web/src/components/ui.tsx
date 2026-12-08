import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from 'react';
import type { InvoiceStatus } from '../lib/domain.ts';
import { showMoreLabel } from '../lib/paging.ts';

type Variant = 'primary' | 'dark' | 'ghost' | 'outline' | 'danger';
const VARIANT: Record<Variant, string> = {
  primary: 'bg-brand text-ink-900 hover:bg-[#34D399] shadow-sm',
  dark: 'bg-ink-900 text-white hover:bg-ink-800',
  ghost: 'text-ink-700 hover:bg-ink-100',
  outline: 'border border-ink-200 bg-white text-ink-800 hover:bg-ink-50',
  danger: 'text-critical-ink hover:bg-red-50',
};
export function Button({ variant = 'primary', size = 'md', className = '', ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: 'sm' | 'md' | 'lg' }) {
  const sz = size === 'sm' ? 'h-11 sm:h-9 min-w-11 px-3 text-sm' : size === 'lg' ? 'h-13 px-7 text-lg' : 'h-11 px-5';
  return <button {...p} className={`inline-flex items-center justify-center gap-2 rounded-xl font-bold transition-colors disabled:opacity-50 cursor-pointer ${sz} ${VARIANT[variant]} ${className}`} />;
}

// מנהל 436: Card בלע data-testid/id (ב-TS מאפיין עם מקף לא נבדק) ⇒ `business-export` (מנהל 429) לא הגיע ל-DOM. מעבירים הלאה.
export function Card({ children, className = '', ...p }: HTMLAttributes<HTMLDivElement> & { children: ReactNode; 'data-testid'?: string }) {
  return <div {...p} className={`bg-white rounded-2xl shadow-card border border-ink-200/60 ${className}`}>{children}</div>;
}

const STATUS: Record<InvoiceStatus, [string, string]> = {
  open: ['פתוחה', 'bg-amber-50 text-amber-700 ring-amber-200'],
  reminded: ['נשלחה תזכורת', 'bg-sky-50 text-sky-700 ring-sky-200'],
  promised: ['הבטיח לשלם', 'bg-violet-50 text-violet-700 ring-violet-200'],
  paid: ['שולמה', 'bg-brand-50 text-brand-700 ring-brand-100'],
  disputed: ['במחלוקת', 'bg-red-50 text-red-700 ring-red-200'],
};
export function StatusBadge({ status }: { status: InvoiceStatus }) {
  const [label, cls] = STATUS[status];
  return <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ring-inset whitespace-nowrap ${cls}`}>{label}</span>;
}

export function LateBadge({ days }: { days: number }) {
  if (days <= 0) return <span className="text-xs text-ink-500">בעוד {Math.abs(days)} ימים</span>;
  const cls = days > 60 ? 'text-critical-ink' : days > 30 ? 'text-late-ink' : 'text-due-ink';
  return <span className={`text-sm font-bold ${cls}`}><span className="num">{days}</span> ימי איחור</span>;
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="block text-sm font-bold text-ink-800 mb-1.5">{label}</span>
      {children}
      {hint && <span className="block text-xs text-ink-500 mt-1">{hint}</span>}
    </label>
  );
}
export const inputCls = 'w-full h-11 rounded-xl border border-ink-200 bg-white px-3.5 text-ink-900 placeholder:text-ink-400 focus:border-brand focus:ring-2 focus:ring-brand/30 outline-none disabled:bg-ink-50 disabled:text-ink-500 disabled:cursor-not-allowed';

export function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={() => onChange(!checked)}
      className="group relative inline-flex h-11 w-14 shrink-0 items-center justify-center rounded-full cursor-pointer">
      {/* גבי עיצוב 8.12 (Grok, 390px): המתג נראה 28×48 אבל יעד הלחיצה 44×56 */}
      <span aria-hidden className={`relative h-7 w-12 rounded-full transition-colors ${checked ? 'bg-brand' : 'bg-ink-200'}`}>
        <span className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition-all ${checked ? 'right-6' : 'right-1'}`} />
      </span>
    </button>
  );
}

/** תג «🔒 בעל העסק בלבד» — אותו דפוס בכל המסכים (הגדרות, חידוש השהיית-בעלים, ייצוא, סגירת בקשת מחיקה). */
export function OwnerBadge({ testId = 'owner-only-badge' }: { testId?: string }) {
  return <span data-testid={testId} className="ms-2 align-middle whitespace-nowrap rounded-full bg-ink-100 px-2 py-0.5 text-xs font-bold text-ink-700">🔒 בעל העסק בלבד</span>;
}

// מבקר 319: «הצג עוד» לרשימות ארוכות (lib/paging.ts) — רק כשיש מוסתרות; יעד מגע 40px
export function ShowMore({ hidden, next, onMore, testId = 'show-more' }: { hidden: number; next: number; onMore: () => void; testId?: string }) {
  if (hidden <= 0) return null;
  return (
    <div className="mt-3 flex justify-center">
      <Button variant="outline" size="sm" data-testid={testId} data-hidden={hidden} onClick={onMore}>{showMoreLabel(hidden, next)}</Button>
    </div>
  );
}
