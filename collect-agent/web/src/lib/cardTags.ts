/** מנהל 623 (STATUS «הבא» 3 של 621–622): תגי מנוע מוצגים כצ׳יפ בראש הכרטיס (inbox._CARD_TAGS).
 *  ⛔ owner_hold_money — הלקוח מסומן (קטין/ה · פטירה · חדלות פירעון) ולכן תשובת גבייה לא נוסחה.
 *  ⚠ hard_pause_money — הלקוח בהשהיה (מצוקה · עו״ד · מחלוקת) והטיוטה כוללת גבייה.
 *  עד כה ההסבר הופיע רק בתוך שורת הסיכום — בתור עמוס הכרטיס נראה כמו כל בקשת תשלום.
 *  טהור — נבדק ב-tests/card-tags.check.ts. סדר קבוע (חמור ראשון), תג לא מוכר ⇒ מושמט (שרת חדש מול ממשק ישן). */
export const HOLD_TAG = 'owner_hold_money';
export const PAUSE_TAG = 'hard_pause_money';

export type CardBadge = { tag: string; label: string; title: string; tone: 'critical' | 'warn' };

const BADGES: readonly CardBadge[] = [
  { tag: HOLD_TAG, label: '⛔ מסומן — בלי גבייה', tone: 'critical',
    title: 'הלקוח מסומן (קטין/ה, פטירה או חדלות פירעון): לא שולחים קישור תשלום, סכום או הצעה. אפשר לענות בלי גבייה, או «חידוש» בכרטיס הלקוח אם הסימון שגוי.' },
  { tag: PAUSE_TAG, label: '⚠ בהשהיה — כולל גבייה', tone: 'warn',
    title: 'הלקוח בהשהיה (מצוקה, עו״ד או מחלוקת) והטיוטה כוללת גבייה. בדקו שמתאים לשלוח לפני האישור, או ערכו לתשובה בלי גבייה.' },
];

export const cardBadges = (d: { tags?: readonly string[] | null }): CardBadge[] =>
  Array.isArray(d.tags) ? BADGES.filter(b => d.tags!.includes(b.tag)) : [];

export const BADGE_CLASS: Record<CardBadge['tone'], string> = {
  critical: 'bg-red-50 text-red-800 ring-red-300',
  warn: 'bg-amber-50 text-amber-800 ring-amber-300',
};
