// מנהל 628 (מבקר 408 · AAAAAA 🔴): הצעת פריסה ללקוח מסומן ר-6 — הכפתור כבוי עם הסבר (השרת ממילא דוחה).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('הגנת-מקור: כרטיס הצעת הפריסה מציג ⛔ ומכבה את האישור כש-owner_hold', () => {
  const src = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(src, /\{p\.owner_hold && \([\s\S]{0,200}data-testid="plan-owner-hold"/);
  assert.match(src, /disabled=\{!!p\.owner_hold \|\|/);
  const api = readFileSync(new URL('../src/api.ts', import.meta.url), 'utf8');
  assert.match(api, /owner_hold\?: string/);
});
