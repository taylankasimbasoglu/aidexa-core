// Panel: özet kutuları ve kartlar. Kart seçimi, sırası, birim sekmesi ve kapatılan birimler kişinin hesabında saklanır.
import * as V from './veri.js';
import { dsDugme, h, menuAc, sekmeler } from './dom.js';
import { simge } from './simge.js';
import { rozet } from './onay.js';
import { aramaKutu, gorevAd, suzgecDugme, suzgecSerit, svg } from './liste.js';
import { birimler, cubuklar, lejant, say, yuzdeHalka, yuzdeler } from './grafik.js';
import { tutamak } from './surukle.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const KISI = { trend: '', bolum: '' }; // grafiklerdeki kişi seçimi; sayfadan çıkınca sıfırlanır
const kart = (ad, ...ic) => h('section', { class: 'kart', 'aria-label': ad }, h('h2', {}, ad), ic);
const listeAc = (fil, sekme) => { V.tercih({ sekme: { ...T.sekme, [fil]: sekme } }); S.gizle = false; ekran.git({ fil }); };

const satir = g => h('div', { class: 'onay-satir' }, h('div', { class: 'esne' }, gorevAd(g), ' ', g.durum !== 'review' && rozet(g), h('div', { class: 'soluk' }, `${V.modulAd(g.modul)} · ${V.ad(g.sorumlu)}`)),
  h('span', { class: 'pn-son' + (V.gec(g) ? ' kirmizi' : '') }, 'Son tarih: ' + V.tr(g.son)), h('span', { class: 'rozet d-' + g.durum }, V.durumAd(g.durum)));
const sirali = l => [...l].sort((a, b) => (a.son || '9').localeCompare(b.son || '9'));
const listeKart = (ad, l) => kart(ad, l.length ? sirali(l).slice(0, 6).map(satir) : h('p', { class: 'soluk' }, 'Görev yok.'));
const dagilim = (ad, l) => { const dolu = l.filter(x => x[2]); return kart(ad, h('div', { class: 'dagilim genis', role: 'img', 'aria-label': l.map(x => `${x[0]}: ${x[2]}`).join(', ') }, dolu.map(([a, c, n]) => h('i', { title: `${a}: ${n}`, '--c': c, '--n': n }))), lejant(l.map(([a, c, n]) => [`${a}: ${n}`, c]))); };
function kisiSecim(k, ad, l) {
  const kisiler = [...new Map(l.filter(g => g.sorumlu).map(g => [g.sorumlu.key, V.ad(g.sorumlu)]))].sort((a, b) => a[1].localeCompare(b[1], 'tr')); if (!kisiler.some(x => x[0] === KISI[k])) KISI[k] = '';
  return h('select', { class: 'pn-kisi', 'data-searchable': '', 'aria-label': ad + ': kişi', 'data-odak': 'pk-' + k, value: KISI[k], onchange: e => { KISI[k] = e.target.value; ekran.ciz(); } }, h('option', { value: '' }, 'Kişi: Hepsi'), kisiler.map(([v, a]) => h('option', { value: v }, a)));
}
const kisinin = (k, l) => (KISI[k] ? l.filter(g => g.sorumlu?.key === KISI[k]) : l);

function istatistik(s, sekme) {
  const t = V.topla(s), kutu = (fil, ad, ico, n) => h('button', { type: 'button', class: 'pn-stat', title: ad + ' listesini aç', 'aria-label': `${ad}: ${n}, listeyi aç`, 'data-odak': 'pst-' + fil, onclick: () => listeAc(fil, sekme) }, h('span', {}, simge(ico), ad), h('b', {}, String(n)));
  return h('div', { class: 'pn-ust' }, kutu('acik', 'Açık görev', 'gorevler', t.acik), kutu('acil', 'Acil / kritik', 'uyari', t.acil), kutu('gecikmis', 'Süresi geçmiş', 'saat', t.gecikmis), kutu('tamam', 'Tamamlanan', 'tik', t.tamam));
}
function birimKart(s) {
  const kutu = m => {
    const { p, n } = V.topla([m]), git = () => (m.birim && m.modul ? ekran.git({ birim: m.birim, modul: m.modul }) : listeAc('hepsi', m.kutu));
    return h('button', { type: 'button', class: 'pn-kutu', title: m.kisa + ' görevlerini aç', 'aria-label': `${m.kisa}: yüzde ${p} tamamlandı, ${m.acik} açık, ${m.gecikmis} gecikmiş, ${m.acil} acil. Görevleri aç`, 'data-odak': 'pm-' + m.kutu, onclick: git }, yuzdeHalka(p, 56, 7),
      h('span', { class: 'esne' }, h('strong', {}, m.kisa), h('span', { class: 'soluk' }, `${m.tamam}/${n} tamam · ${m.acik} açık`, !!m.gecikmis && [' · ', h('span', { class: 'kirmizi' }, m.gecikmis + ' gecikmiş')], !!m.acil && ` · ${m.acil} acil`)));
  };
  return kart('Birimlere göre tamamlanma', birimler(s).map(b => {
    const alt = h('div', { id: 'pb-' + (b.birim || 'yok'), class: 'pn-izgara' }, b.moduller.map(kutu)), ac = window.AidexaUI.treeToggle({ label: b.ad, target: alt, open: !T.panelKapali.includes(b.birim), onToggle: v => V.tercih({ panelKapali: v ? T.panelKapali.filter(x => x !== b.birim) : [...T.panelKapali, b.birim] }) }); ac.dataset.odak = 'pt-' + b.birim;
    return h('div', { class: 'pn-birim' }, h('div', { class: 'pn-bb' }, yuzdeHalka(b.p, 44, 5), h('b', { class: 'esne' }, b.ad), h('span', { class: 'soluk' }, `%${b.p} · ${b.acik} açık${b.gecikmis ? ` · ${b.gecikmis} gecikmiş` : ''}`), ac), alt);
  }), s.length ? h('p', { class: 'soluk pn-dip' }, 'Bir modüle basınca o modülün görevleri açılır.') : h('p', { class: 'soluk' }, 'Görev yok.'));
}
function yaklasan(l) {
  const m = new Map(); for (const g of sirali(l.filter(V.acikMi))) { const k = g.birim || ''; if (!m.has(k)) m.set(k, []); if (m.get(k).length < 5) m.get(k).push(g); }
  const yer = id => S.sec.birimler.findIndex(x => x.id === id) >>> 0;
  return kart('Yaklaşan görevler', m.size ? [...m].sort((a, b) => yer(a[0]) - yer(b[0])).map(([b, gs]) => [h('h3', { class: 'pn-ara' }, V.birimAd(b)), gs.map(satir)]) : h('p', { class: 'soluk' }, 'Açık görev yok.'));
}
/** Son 30 gün: gri son tarihi gelenler, yeşil o gün tamamlananlar (gerçek tamamlanma günü). */
function trend(tum) {
  const l = kisinin('trend', tum), b = V.bugun(), gun = [...Array(30)].map((_, i) => V.gunEkle(b, i - 29)), W = 560, H = 160, tamG = l.filter(g => V.bitti(g) && g.tamamlanma).map(g => V.gunu(g.tamamlanma));
  const gelen = gun.map(d => l.filter(g => g.son === d).length), tam = gun.map(d => tamG.filter(t => t === d).length), enCok = Math.max(1, ...gelen, ...tam), X = i => (20 + i * (W - 30) / 29).toFixed(1), Y = v => (H - 20 - v / enCok * (H - 40)).toFixed(1), yol = a => a.map((v, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(v)}`).join(' '), top = a => a.reduce((x, y) => x + y, 0), kisa = t => V.tr(t).slice(0, 5);
  return h('section', { class: 'kart', 'aria-label': 'Zamana göre tamamlanma' }, h('div', { class: 'pn-kb' }, h('h2', {}, 'Zamana göre tamamlanma (son 30 gün)'), kisiSecim('trend', 'Zamana göre tamamlanma', tum)),
    svg('svg', { viewBox: `0 0 ${W} ${H}`, class: 'pn-cizgi', role: 'img', 'aria-label': `Son 30 günde ${top(gelen)} görevin son tarihi geldi, ${top(tam)} görev tamamlandı` }, svg('line', { x1: 20, y1: H - 20, x2: W - 10, y2: H - 20, stroke: '#e1e6ee' }), svg('path', { d: yol(gelen), class: 'gri' }), svg('path', { d: yol(tam), class: 'yesil' }),
      ...gun.flatMap((d, i) => (tam[i] || gelen[i] ? [svg('circle', { cx: X(i), cy: Y(tam[i]), r: tam[i] ? 3 : 0 }), svg('rect', { x: X(i) - 9, y: 10, width: 18, height: H - 30, fill: 'transparent' }, svg('title', {}, `${V.tr(d)} · son tarihi gelen ${gelen[i]}, tamamlanan ${tam[i]}`))] : [])), svg('text', { x: 20, y: H - 4 }, kisa(gun[0])), svg('text', { x: W - 10, y: H - 4, 'text-anchor': 'end' }, kisa(b))),
    lejant([[`Son tarihi gelen: ${top(gelen)}`, '#8a94a3'], [`Tamamlanan: ${top(tam)}`, '#2e9e5b']]));
}
const ONC = { critical: '#c0392b', urgent: '#e0962b', normal: '#315f97', low: '#8a94a3' };
/** Kartlar: anahtar → [ad, çizim(görevler, sayım, sekme)]. Aynı anahtarlar kurallar.py'dedir. */
export const KART = {
  stat: ['İstatistikler', (l, s, sekme) => istatistik(s, sekme)], yuzde: ['Birim yüzdeleri', (l, s) => yuzdeler(s)], birim: ['Birimlere göre tamamlanma', (l, s) => birimKart(s)], yak: ['Yaklaşan görevler', yaklasan],
  gec: ['Süresi geçmiş görevler', l => listeKart('Süresi geçmiş görevler', l.filter(V.gec))], bana: ['Bana atanan görevler', l => listeKart('Bana atanan görevler', l.filter(g => g.benim && V.acikMi(g)))],
  buhafta: ['Bu hafta bitecekler', l => listeKart('Bu hafta bitecekler', l.filter(g => V.acikMi(g) && V.LISTE.bu[1](g)))], takili: ['Takılı görevler', l => listeKart('Takılı görevler', l.filter(g => g.durum === 'blocked'))],
  durum: ['Durum dağılımı', l => dagilim('Durum dağılımı', V.DURUM.map(([k, ad, c]) => [ad, c, l.filter(g => g.durum === k).length]))], oncelik: ['Öncelik dağılımı', l => dagilim('Öncelik dağılımı (açık görevler)', V.ONCELIK.map(([k, ad]) => [ad, ONC[k], l.filter(g => V.acikMi(g) && V.oncelik(g) === k).length]))],
  trend: ['Zamana göre tamamlanma', trend],
  bolum: ['Modüle göre açık görevler', tum => { const l = tum.filter(V.acikMi); return h('section', { class: 'kart', 'aria-label': 'Modüle göre açık görevler' }, h('div', { class: 'pn-kb' }, h('h2', {}, 'Modüle göre açık görevler'), kisiSecim('bolum', 'Modüle göre açık görevler', l)), cubuklar(say(kisinin('bolum', l), V.kutuKey, g => V.modulAd(g.modul)), 'Açık görev yok.')); }],
  disgelen: ['Ekibime dışarıdan gelenler', l => listeKart('Ekibime başka birimden gelen görevler', l.filter(g => V.acikMi(g) && g.disaridan && g.amirim))],
};
const sira = () => [...T.panelSira.filter(k => KART[k]), ...Object.keys(KART).filter(k => !T.panelSira.includes(k))], acik = () => sira().filter(k => T.panelKart.includes(k));
/** Kartı, görünen kartlar arasında hedefin yerine koyar. */
function tasi(k, hedef) { if (!hedef || k === hedef) return; const s = sira(), asagi = s.indexOf(k) < s.indexOf(hedef); s.splice(s.indexOf(k), 1); s.splice(s.indexOf(hedef) + (asagi ? 1 : 0), 0, k); V.tercih({ panelSira: s }); ekran.ciz(); }
function kartTutamak(k) {
  const ad = KART[k][0], komsu = n => { const l = acik(); return l[l.indexOf(k) + n]; };
  return tutamak(ad, 'pt-' + k, { sinif: 'pn-tut', ad: () => ad, birak: y => tasi(k, y.dataset.birak.slice(3)), menu: b => menuAc(b, () => [{ ad: 'Yukarı taşı', simge: 'yukari', kapali: !komsu(-1), islem: () => tasi(k, komsu(-1)) }, { ad: 'Aşağı taşı', simge: 'asagi', kapali: !komsu(1), islem: () => tasi(k, komsu(1)) }], 'Kartı taşı') });
}
async function kartSec() {
  const govde = h('div', {}), ciz = () => {
    const od = document.activeElement?.dataset?.odak;
    govde.replaceChildren(h('p', { class: 'soluk' }, 'Eklemek ya da kaldırmak istediğiniz kartı seçin.'), h('div', { class: 'pn-sec' }, Object.entries(KART).map(([k, [ad]]) => { const on = T.panelKart.includes(k); return h('button', { type: 'button', class: 'pn-kutu' + (on ? ' on' : ''), 'aria-pressed': String(on), 'data-odak': 'ps-' + k, onclick: () => { V.tercih({ panelKart: on ? T.panelKart.filter(x => x !== k) : [...T.panelKart, k] }); ciz(); ekran.ciz(); } }, h('span', { class: 'esne' }, h('strong', {}, ad), h('span', { class: 'soluk' }, on ? 'Panelde' : 'Panelde değil')), simge(on ? 'tik' : 'arti')); })));
    if (od) govde.querySelector(`[data-odak="${od}"]`)?.focus();
  };
  ciz(); await window.AidexaUI.dialog({ title: 'Panele widget ekle', body: govde, actions: [{ kind: 'approve', label: 'Tamam', value: true }] }); document.querySelector('[data-odak="pn-kartlar"]')?.focus();
}
export function panelCiz(kok) {
  const tum = V.suzulen(), sayim = V.sayim(tum), secili = sayim.some(x => x.kutu === T.panelSekme) ? T.panelSekme : '', l = secili ? tum.filter(g => V.kutuKey(g) === secili) : tum, s = secili ? sayim.filter(x => x.kutu === secili) : sayim, l2 = acik();
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Panel'), h('p', { class: 'alt-yazi' }, 'Görev durumu özeti.'))),
    sekmeler('Panel birim sekmeleri', [['', 'Tümü', { sayi: V.topla(sayim).acik }], ...sayim.map(x => [x.kutu, x.ad, { renk: x.c, sayi: x.acik }])], secili, v => { V.tercih({ panelSekme: v }); ekran.ciz(); }, 'psek'),
    secili ? h('p', { class: 'soluk pn-not' }, 'Paneldeki tüm kartlar yalnız ', h('b', {}, sayim.find(x => x.kutu === secili).ad), ' görevlerini gösteriyor. Sekmedeki sayılar açık görev sayısıdır.') : '',
    h('div', { class: 'ust-arac' }, aramaKutu('ara-panel'), suzgecDugme('sz-panel'), h('span', { class: 'esne' }), dsDugme('ana', 'Görev oluştur', 'arti', () => ekran.formAc(), { 'data-odak': 'pn-yeni' }), dsDugme('ikinci', 'Görevlere git', 'gorevler', () => ekran.git({ fil: 'hepsi' }), { 'data-odak': 'pn-git' }), dsDugme('ikinci', 'Kartlar', 'ayar', kartSec, { 'data-odak': 'pn-kartlar', 'aria-haspopup': 'dialog' })), suzgecSerit() || '',
    S.ozet ? h('p', { class: 'not-serit' }, simge('bilgi'), 'Görev sayısı çok fazla. Süzgeç yokken özet kutuları ve yüzdeler bütün görevleri sayar; öteki kartlar yalnız ilk 1000 kaydı gösterir.') : '',
    ...l2.map(k => h('div', { class: 'pn-k', 'data-birak': 'pn-' + k }, kartTutamak(k), KART[k][1](l, s, secili))), l2.length ? '' : h('p', { class: 'kart soluk' }, 'Panelde kart yok. "Kartlar" düğmesinden ekleyebilirsiniz.'));
}
