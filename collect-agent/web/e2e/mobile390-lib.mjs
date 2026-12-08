// גבי עיצוב 8.12 (Grok): מדידות 390px — גלישה אופקית, טקסט חתוך, יעד-לחיצה < 44px. רץ בתוך הדף (page.evaluate).
// חריגים מכוונים: (א) תוכן בתוך מכל עם overflow-x:auto/scroll (טבלה שגוללת בכוונה, עם רמז-גלילה) — לא «גלישה של הדף»;
// (ב) קישור בתוך שורת טקסט (WCAG 2.5.8 «inline») — היעד הוא השורה; (ג) רכיבים מוסתרים / sr-only / aria-hidden.
export function measure390(minTarget = 44) {
  const W = document.documentElement.clientWidth, out = { pageScroll: document.documentElement.scrollWidth - W, overflow: [], clipped: [], small: [] };
  const vis = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 0 && r.height > 0 && !e.closest('[aria-hidden="true"],.sr-only,[hidden]'); };
  const scrollerOf = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll') return p; } return null; };
  const name = e => { const t = (e.getAttribute('aria-label') || e.innerText || e.value || e.getAttribute('title') || '').trim().replace(/\s+/g, ' ').slice(0, 50);
    const id = e.getAttribute('data-testid') || e.id; return `${e.tagName.toLowerCase()}${id ? '#' + id : ''}${t ? ` «${t}»` : ''}`; };
  for (const e of document.body.querySelectorAll('*')) {
    if (!vis(e)) continue;
    const r = e.getBoundingClientRect();
    if ((r.right > W + 1 || r.left < -1) && !scrollerOf(e) && getComputedStyle(e).position !== 'fixed') out.overflow.push(`${name(e)} [${Math.round(r.left)}..${Math.round(r.right)}]`);
    const s = getComputedStyle(e);
    if (e.children.length === 0 && (e.innerText || '').trim() && (s.overflowX === 'hidden' || s.overflowX === 'clip' || s.textOverflow === 'ellipsis' || s.webkitLineClamp !== 'none') && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2)
      && !e.nextElementSibling?.matches('[aria-expanded="false"]'))   // קיצור עם «הצגת המלא» צמוד = מכוון
      out.clipped.push(name(e));
  }
  const inlineInText = e => { if (e.tagName !== 'A') return false; const p = e.parentElement; if (!p) return false;
    return getComputedStyle(e).display === 'inline' && (p.innerText || '').trim().length > (e.innerText || '').trim().length + 3; };
  for (const e of document.body.querySelectorAll('a[href],button,select,input:not([type=hidden]),textarea,summary,[role=button],[role=switch],[role=tab],[role=link],label:has(> input[type=checkbox]),label:has(> input[type=radio])')) {
    if (!vis(e) || inlineInText(e)) continue;
    if (e.matches('input[type=checkbox],input[type=radio]') && e.closest('label')) continue;   // היעד = התווית
    const r = e.getBoundingClientRect();
    if (r.height < minTarget - 0.5 || r.width < minTarget - 0.5) out.small.push(`${name(e)} ${Math.round(r.width)}×${Math.round(r.height)}`);
  }
  for (const k of ['overflow', 'clipped', 'small']) out[k] = [...new Set(out[k])];
  return out;
}
