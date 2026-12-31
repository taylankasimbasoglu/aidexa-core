// EXA-130: her sütunda Sırala ve Filtrele düğmesi olan tablo (KAR-032, KAR-038).
import { h, ik, dugme, pencere, pd } from './temel.js';

let T = {}; const TABLO = {};
export const tabloSifirla = () => { T = {}; };
const bos = v => v === null || v === undefined || v === '';
const etiket = (c, x) => { const v = c.v(x); return bos(v) ? 'Girilmedi' : String(c.e ? c.e(x) : v); };
const karsilastir = (a, b) => typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b), 'tr', { numeric: true });

/* sut: {ad, v: değer, e: süzme adı, h: hücre, duz: sıralama ve süzme yok, gizli: başlık görünmez, ara: metin sütunu, sag: sağa yaslı} */
export function tablo(id, sinif, sut, sat, alt, araAc, ciz) {
  const t = T[id] || (T[id] = { sira: null, suz: {} }); TABLO[id] = { sut, sat };
  let l = sat.filter(x => Object.entries(t.suz).every(([i, d]) => d.includes(etiket(sut[i], x))));
  if (t.sira) { const c = sut[t.sira.i]; l = [...l].sort((x, y) => { const a = c.v(x), b = c.v(y); return bos(a) || bos(b) ? bos(a) - bos(b) : t.sira.yon * karsilastir(a, b); }); }
  const baslik = (c, i) => {
    if (c.duz) return h('th', { scope: 'col' }, h('span', { class: c.gizli && 'gizli' }, c.ad));
    const secili = t.sira && t.sira.i === i;
    return h('th', { scope: 'col', class: c.sag && 'sag', 'aria-sort': secili && (t.sira.yon > 0 ? 'ascending' : 'descending') }, h('span', { class: 'bas' }, h('span', null, c.ad), h('span', { class: 'basik' },
      h('button', { type: 'button', class: 'bd' + (secili ? ' etkin' : ''), id: `s-${id}-${i}`, 'aria-label': `${c.ad} sütununa göre sırala`, title: 'Sırala', onclick: () => { t.sira = { i, yon: secili ? -t.sira.yon : 1 }; ciz(`s-${id}-${i}`); } }, ik('sirala')),
      h('button', { type: 'button', class: 'bd' + (t.suz[i] ? ' etkin' : ''), id: `f-${id}-${i}`, 'aria-label': `${c.ad} sütununu filtrele`, title: 'Filtrele', onclick: () => c.ara ? araAc() : filtrele(id, i, ciz) }, ik('huni')))));
  };
  return [Object.keys(t.suz).length > 0 && h('div', { class: 'suzbilgi' }, h('span', null, `${sat.length} satırdan ${l.length} tanesi gösteriliyor`), dugme('kucuk', 'kapat', 'Filtreyi temizle', { onclick: () => { t.suz = {}; ciz(); } })),
    h('div', { class: 'ax-tablo-alan', tabindex: 0 }, h('table', { class: `ax-tablo ${sinif}` }, h('thead', null, h('tr', null, sut.map(baslik))),
      h('tbody', null, l.length ? l.map(x => h('tr', { 'data-t': x.t }, sut.map(c => h('td', { class: c.sag && 'sag' }, c.h ? c.h(x) : c.v(x))))) : h('tr', null, h('td', { colspan: sut.length }, 'Filtreye uyan satır yok.'))),
      alt && h('tfoot', null, h('tr', null, alt.map((x, i) => h('td', { class: sut[i].sag && 'sag' }, x))))))];
}

async function filtrele(id, i, ciz) {
  const { sut, sat } = TABLO[id], t = T[id];
  const ic = h('div', { class: 'suzler' }, sut.map((c, k) => {
    if (c.duz || c.ara) return null;
    const d = [...new Set([...sat].sort((x, y) => karsilastir(c.v(x) ?? '', c.v(y) ?? '')).map(x => etiket(c, x)))];
    return h('details', { open: k === i }, h('summary', null, c.ad, t.suz[k] && h('small', null, ` ${t.suz[k].length} seçili`)), h('div', { class: 'secenek' }, d.map(e => h('label', null, h('input', { type: 'checkbox', 'data-k': k, value: e, checked: !!t.suz[k] && t.suz[k].includes(e) }), ' ' + e))));
  }));
  const v = await pencere('Filtrele', ic, [pd('', 'kapat', 'Temizle', 'temizle'), pd('ana', 'onay', 'Uygula', 'uygula')]);
  if (!v) return;
  t.suz = {}; if (v === 'uygula') for (const k of ic.querySelectorAll('[data-k]:checked')) (t.suz[k.dataset.k] || (t.suz[k.dataset.k] = [])).push(k.value);
  ciz(`f-${id}-${i}`);
}
