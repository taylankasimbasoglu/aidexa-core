// Grafikler görünümü ve panelle ortak çizimler. Bütün sayılar kişinin görebildiği görevlerden gelir.
import * as V from './veri.js';
import { h } from './dom.js';
import { cember, svg } from './liste.js';

// Halkanın rengi yüzdesine göre: [en az yüzde, sınıf]
const BANT = [[100, 'y5'], [90, 'y4'], [80, 'y3'], [50, 'y2'], [0, 'y1']];
export const bantSinif = p => BANT.find(x => p >= x[0])[1];
export function yuzdeHalka(p, boy, kalin) { const s = cember(p, boy, kalin, '%' + p); s.classList.add(bantSinif(p), 'h' + boy); return s; }

/** Birimlerin tamamlanma yüzdesi: [{birim, ad, moduller, acik, acil, gecikmis, tamam, n, p}]. */
export function birimler(sayim) {
  const m = new Map(); for (const x of sayim) { const k = x.birim || ''; if (!m.has(k)) m.set(k, []); m.get(k).push(x); }
  return [...m].map(([birim, moduller]) => ({ birim, ad: V.birimAd(birim), moduller, ...V.topla(moduller) }));
}
export const yuzdeler = sayim => h('div', { class: 'pn-izgara' }, birimler(sayim).map(b => h('div', { class: 'pn-kutu', role: 'img', 'aria-label': `${b.ad}: yüzde ${b.p} tamamlandı` }, yuzdeHalka(b.p, 96, 10), h('strong', {}, b.ad))));

export const lejant = (l, ...ek) => h('ul', { class: 'gr-lej' }, l.map(([ad, c]) => h('li', {}, h('i', { '--c': c }), ad)), ek);
/** Yatay çubuklar. l: [[ad, sayı]] */
export function cubuklar(l, bos = 'Veri yok.') {
  const enCok = Math.max(1, ...l.map(x => x[1]));
  return l.length ? h('ul', { class: 'gr-c' }, l.map(([ad, n]) => h('li', {}, h('span', {}, ad), h('div', { class: 'cubuk', '--p': n / enCok * 100 + '%', 'aria-hidden': 'true' }, h('i', {})), h('b', {}, String(n))))) : h('p', { class: 'soluk' }, bos);
}
export function say(l, anahtar, ad) { const m = new Map(); for (const g of l) { const k = anahtar(g); m.set(k, [ad(g), (m.get(k)?.[1] || 0) + 1]); } return [...m.values()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'tr')); }

const DILIM = [['new', '#c4b5fd'], ['doing', '#3c6da8'], ['blocked', '#e8302b'], ['review', '#f2b33d'], ['done', '#0cb387']];
function halka(l) {
  const C = 2 * Math.PI * 40, o = { cx: 50, cy: 50, r: 40, fill: 'none', 'stroke-width': 12 }, kalan = l.filter(V.acikMi).length; let sira = 0;
  const s = svg('svg', { viewBox: '0 0 100 100', width: 180, height: 180, class: 'gr-h', 'aria-hidden': 'true' }, svg('circle', { ...o, stroke: '#e9eef5' }));
  for (const [k, c] of DILIM) { const n = l.filter(g => g.durum === k).length; if (!n) continue; const u = n / l.length * C; s.append(svg('circle', { ...o, stroke: c, 'stroke-dasharray': `${u.toFixed(2)} ${C.toFixed(2)}`, 'stroke-dashoffset': (-sira).toFixed(2), transform: 'rotate(-90 50 50)' })); sira += u; }
  s.append(svg('text', { x: 50, y: 50, class: 'gr-b' }, String(kalan)), svg('text', { x: 50, y: 63, class: 'gr-k' }, 'Kalan görev')); return s;
}
export function grafikCiz(l) {
  const acik = l.filter(V.acikMi), kart = (ad, ...ic) => h('section', { class: 'kart', 'aria-label': ad }, h('h2', {}, ad), ic);
  return h('div', { class: 'gr' }, yuzdeler(V.sayim(V.liste(() => true))), h('div', { class: 'gr-izgara' },
    kart('Durum', l.length ? [halka(l), lejant(DILIM.map(([k, c]) => [`${V.durumAd(k)}: ${l.filter(g => g.durum === k).length}`, c]))] : h('p', { class: 'soluk' }, 'Veri yok.')),
    kart('Öncelik (açık görevler)', cubuklar(V.ONCELIK.map(([k, ad]) => [ad, acik.filter(g => V.oncelik(g) === k).length]))),
    kart('Birim (açık görevler)', cubuklar(say(acik, g => g.birim || '', g => V.birimAd(g.birim)))),
    kart('Personel (açık görevler)', cubuklar(say(acik, g => g.sorumlu?.key || '', g => V.ad(g.sorumlu))))));
}
