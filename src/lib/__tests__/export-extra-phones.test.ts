/**
 * ratchet — "טלפונים נוספים" בייצוא-האקסל של משפחות ותורמים (לילה 4.12.2026).
 *
 * 🐛 הבאג: ייצוא המשפחות/התורמים (הגדרות ← ייצוא) הכיר רק phone/phone2 — מספרים
 * שנשמרו ב"טלפונים נוספים" (phones[], בקשת-בעלים 13.10) או שהגיעו ממיזוג-כפולים
 * לא הגיעו לקובץ. הגיבוי-JSON שמר אותם תמיד; האקסל איבד אותם.
 * התיקון: עמודה "טלפונים נוספים" **בסוף** (עמודות קיימות לא זזות) דרך extraPhonesCell.
 */
import { describe, expect, it } from 'vitest';
import { extraPhonesCell } from '../exportRows';
import type { SupPhone } from '../../types/domain';
import exportSrc from '../../components/settings/ExportSection.tsx?raw';

describe('extraPhonesCell', () => {
  it('מספר · תווית · ממי — מופרדים ב-"; ", סדר יציב', () => {
    const phones: SupPhone[] = [
      { id: 'a', num: '054-3333333', label: 'עבודה', note: 'של סבתא' },
      { id: 'b', num: '052-1111111' },
      { id: 'c', num: '053-2222222', label: 'וואטסאפ' },
    ];
    expect(extraPhonesCell(phones)).toBe('054-3333333 (עבודה · של סבתא); 052-1111111; 053-2222222 (וואטסאפ)');
  });

  it('חסר/ריק/פגום ⇒ מחרוזת ריקה, בלי קריסה', () => {
    expect(extraPhonesCell(undefined)).toBe('');
    expect(extraPhonesCell([])).toBe('');
    expect(extraPhonesCell([{ id: 'x', num: '  ' }, null as unknown as SupPhone])).toBe('');
    expect(extraPhonesCell('050' as unknown as SupPhone[])).toBe('');
  });
});

describe('🔒 הגנת-מקור — שני הייצואים כוללים את העמודה, בסוף', () => {
  it('משפחות ותורמים: כותרת "טלפונים נוספים" + extraPhonesCell אחרי הערות', () => {
    expect(exportSrc.match(/'טלפונים נוספים'/g)?.length).toBe(2);
    expect(exportSrc).toMatch(/fmtDate\(f\.createdAt\), f\.notes,\s*extraPhonesCell\(f\.phones\)/);
    expect(exportSrc).toMatch(/sp\.notes, extraPhonesCell\(sp\.phones\)/);
    expect(exportSrc).toMatch(/'תאריך הצטרפות', 'הערות',\s*'טלפונים נוספים'/);
    expect(exportSrc).toMatch(/'דרגה', 'הערות',\s*'טלפונים נוספים'/);
  });
});
