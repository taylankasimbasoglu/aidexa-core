// Pano görünümü: durum sütunları, kartlar ve ⋮⋮ tutamakla taşıma (GRV-K15).
import * as V from './veri.js';
import { bosDurum, h, menuAc } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { rozet } from './onay.js';
import { gorevAd, grupTikle, halka, oncelikEt, tamKutu, ucNokta, yildiz } from './liste.js';
import { secimKutu } from './toplu.js';
import { tutamak as tut } from './surukle.js';
import { ekran } from './kopru.js';

const { S, T } = V;
export function panoCiz(l) {
  if (!V.ayirAcik()) return pano(l);
  const m = V.modulGrup(l); if (!m.length) return bosDurum('Bu listede görev yok', 'Yeni bir görev ekleyin ya da başka bir birim veya kategori seçin.');
  return h('div', {}, m.map(x => {
    const on = !T.kapaliGrup.includes(x.k), n = x.gs.filter(V.gec).length;
    return h('section', { class: 'kart serit', '--c': x.c, 'aria-label': x.ad }, h('button', { type: 'button', class: 'serit-bas', 'aria-expanded': String(on), 'data-odak': 'gr-' + x.k, onclick: () => grupTikle(x.k) }, h('b', {}, x.ad), h('span', { class: 'soluk' }, `${x.gs.length} görev`), !!n && h('span', { class: 'gun gec' }, `${n} gecikmiş`), simge(on ? 'yukari' : 'asagi')), on && pano(x.gs, x));
  }));
}
const pano = (l, kutu = null) => h('div', { class: 'pano', 'data-kay': 'pano' + (kutu?.k || '') }, V.DURUM.map(([d, ad]) => {
  const a = l.filter(g => g.durum === d);
  return h('section', { class: 'kol', 'aria-label': ad, 'data-birak': d }, h('div', { class: 'kol-bas' }, h('b', {}, ad), h('em', {}, String(a.length))), a.length ? a.map(kart) : h('p', { class: 'soluk bosluk' }, 'Görev yok'),
    S.fil !== 'arsiv' && h('button', { type: 'button', class: 'kol-ekle', onclick: () => ekran.formAc(kutu ? { birim: kutu.birim, modul: kutu.modul } : {}) }, simge('arti'), 'Görev ekle'));
}));
function kart(g) {
  const p = g.panoda && g.asamalar.length;
  return h('article', { class: 'pk' + (V.gec(g) ? ' gec' : '') + (V.bitti(g) ? ' bitti' : ''), 'data-gorev': g.id },
    h('div', { class: 'pk-bas' }, tutamak(g), tamKutu(g), secimKutu(g), h('span', { class: 'esne' }, gorevAd(g), ' ', rozet(g), halka(g)), yildiz(g), ucNokta(g)),
    h('div', { class: 'pk-alt' }, V.gec(g) ? h('span', { class: 'gun gec' }, simge('saat'), V.gunOnce(g.son) + ' geçti') : h('span', { class: 'gun' }, simge('takvim'), V.tr(g.son)), oncelikEt(g)),
    h('div', { class: 'pk-alt' }, h('span', { class: 'etiket' }, simge('birim'), V.birimAd(g.birim)), h('span', { class: 'etiket' }, V.modulAd(g.modul)), g.kaynak && h('span', { class: 'etiket mavi' }, simge('birim'), 'Gönderen: ' + V.birimAd(g.kaynak)), !!g.asamalar.length && h('span', { class: 'etiket' }, simge('tik'), `${V.biten(g)}/${g.asamalar.length}`), g.kayit && h('span', { class: 'etiket mavi' }, simge('baglanti'), g.kayit)),
    p && h('ul', { class: 'pk-liste' }, g.asamalar.map(a => h('li', { class: a.bitti ? 'bitti' : '' }, a.bitti ? simge('tik') : h('i', {}), a.ad))));
}

/** Yalnız tutamaktan sürüklenir; klavyede Enter ya da boşluk taşıma menüsünü açar. */
function tutamak(g) {
  const guncel = () => S.gorevler.get(g.id);
  return tut(g.baslik, 'tt-' + g.id, { ad: () => g.baslik, birak: y => I.durumYap(guncel(), y.dataset.birak), menu: b => menuAc(b, () => [{ baslik: 'Şu duruma taşı' }, ...V.DURUM.filter(x => x[0] !== 'review').map(([k, ad]) => ({ ad, secili: guncel().durum === k, kapali: guncel().durum === k, islem: () => I.durumYap(guncel(), k) }))], 'Taşı') });
}
