// Zaman çizelgesi: her görev başlangıç tarihinden son tarihine uzanan bir çubuk, bağımlılık mor ok.
import * as V from './veri.js';
import { bosDurum, h } from './dom.js';
import { gorevAd, kisiRozet, svg } from './liste.js';
import { lejant } from './grafik.js';
import { ekran } from './kopru.js';

const GUN = 26, SATIR = 34, BAS = 40, SINIR = 365; // piksel; çizelge bugünden en çok bir yıl öncesine ve sonrasına uzanır
const arasi = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5), sikistir = (t, a, b) => (t < a ? a : t > b ? b : t);

export function cizelgeCiz(liste) {
  const ilk = g => g.baslangic || g.son, l = liste.filter(g => g.son).sort((a, b) => ilk(a).localeCompare(ilk(b)) || a.son.localeCompare(b.son) || a.olusturma.localeCompare(b.olusturma)), tarihsiz = liste.length - l.length;
  const altNot = tarihsiz ? h('p', { class: 'soluk zc-not' }, `${tarihsiz} tarihsiz görev çizelgede gösterilmez.`) : null;
  if (!l.length) return h('div', { class: 'kart sifir' }, bosDurum('Zaman çizelgesinde gösterilecek görev yok', 'Son tarihi olan görevler burada çubuk olarak görünür.'), altNot);
  const b = V.bugun(), enBas = ilk(l[0]), enSon = l.reduce((m, g) => (g.son > m ? g.son : m), l[0].son), A = V.gunEkle(b, -SINIR), Z = V.gunEkle(b, SINIR), kesik = enBas < A || enSon > Z;
  const bas = V.gunEkle(sikistir(enBas, A, Z), -2), son = V.gunEkle(sikistir(enSon, A, Z), 2), n = arasi(bas, son) + 1, W = n * GUN, H = BAS + l.length * SATIR, x = t => arasi(bas, sikistir(t, bas, son)) * GUN, y = i => BAS + i * SATIR;
  const s = svg('svg', { width: W, height: H, class: 'zc', role: 'group', 'aria-label': `Zaman çizelgesi: ${l.length} görev, ${V.tr(bas)} – ${V.tr(son)}` }), sira = new Map(l.map((g, i) => [g.id, i]));
  for (let i = 0; i < n; i++) {
    const d = V.gunEkle(bas, i), hg = new Date(Date.parse(d)).getUTCDay();
    if (hg === 0 || hg === 6) s.append(svg('rect', { x: i * GUN, y: 0, width: GUN, height: H, class: 'zc-hs' }));
  }
  for (let i = 0; i < n; i++) {
    const d = V.gunEkle(bas, i);
    s.append(svg('text', { x: i * GUN + GUN / 2, y: 30, class: 'zc-g' + (d === b ? ' on' : '') }, String(+d.slice(8))));
    if (d.endsWith('-01') || (!i && +d.slice(8) < 26)) s.append(svg('text', { x: i * GUN + 3, y: 13, class: 'zc-a' }, `${V.ayAd(d)} ${d.slice(0, 4)}`)); // ay sonunda başlayan çizelgede iki ay adı üst üste binmez
  }
  l.forEach((_, i) => s.append(svg('line', { x1: 0, x2: W, y1: y(i), y2: y(i), class: 'zc-c' })));
  if (b >= bas && b <= son) s.append(svg('line', { x1: x(b) + GUN / 2, x2: x(b) + GUN / 2, y1: 34, y2: H, class: 'zc-b' }));
  l.forEach((g, i) => {
    const c = V.DURUM.find(z => z[0] === g.durum)?.[2] || '#8a94a3', ad = `${g.baslik}, ${V.tr(ilk(g))} – ${V.tr(g.son)}, ${V.durumAd(g.durum)}`;
    const k = svg('g', { class: 'zc-k', role: 'button', tabindex: 0, 'aria-label': ad, 'data-odak': 'zc-' + g.id }, svg('title', {}, ad), svg('rect', { x: x(ilk(g)) + 2, y: y(i) + 7, width: Math.max(GUN - 4, x(g.son) - x(ilk(g)) + GUN - 4), height: SATIR - 14, rx: 6, fill: c }));
    k.addEventListener('click', () => ekran.detayAc(g.id)); k.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); ekran.detayAc(g.id); } }); s.append(k);
  });
  l.forEach((g, i) => {
    const o = sira.get(g.once?.id); if (o === undefined) return;
    const x1 = x(l[o].son) + GUN - 2, y1 = y(o) + SATIR / 2, x2 = x(ilk(g)) + 2, y2 = y(i) + SATIR / 2, orta = Math.max(x1 + 8, x2 - 8);
    s.append(svg('path', { d: `M${x1} ${y1} H${orta} V${y2} H${x2 - 1}`, class: 'zc-o' }), svg('path', { d: `M${x2 - 7} ${y2 - 4} L${x2 - 1} ${y2} L${x2 - 7} ${y2 + 4}`, class: 'zc-o' }));
  });
  const yeni = !document.querySelector('.zc-kay'), kay = h('div', { class: 'zc-kay', 'data-kay': 'cizelge' }, s);
  if (yeni) queueMicrotask(() => { kay.scrollLeft = x(b) - 4 * GUN; }); // ilk açılışta bugün görünür; sonraki çizimlerde kaydırma yeri korunur
  return h('section', { class: 'kart sifir', 'aria-label': 'Zaman çizelgesi' }, h('div', { class: 'zc-bas' }, h('h2', {}, 'Zaman çizelgesi'), h('p', { class: 'soluk' }, `${l.length} görev · çubuk başlangıç tarihinden son tarihe uzanır, mor ok bağımlılığı gösterir`)),
    h('div', { class: 'zc-ic' }, h('div', { class: 'zc-sol' }, h('div', { class: 'zc-sb' }, 'Görev'), l.map(g => h('div', { class: 'zc-s', title: g.baslik }, kisiRozet(g.sorumlu), gorevAd(g)))), kay),
    lejant([...V.DURUM.map(([, ad, c]) => [ad, c]), ['Bağımlılık', '#6b4fbb'], ['Bugün', '#c0392b']]), kesik && h('p', { class: 'soluk zc-not' }, 'Çizelge bugünden bir yıl öncesi ve sonrasıyla sınırlıdır; daha uzak tarihli görevler kenarda görünür.'), altNot);
}
