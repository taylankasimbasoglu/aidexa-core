// Alt çubuk: her ekranın altında hızlı görünümler.
import * as V from './veri.js';
import { h, koru } from './dom.js';
import { simge } from './simge.js';
import { olusturMenu } from './etkinlik.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const kap = v => { V.tercih({ altKapali: v }); ekran.ciz(); document.querySelector('#alt-cubuk button')?.focus(); };
export function altCiz(kok) {
  const b = (ad, on, odak, git) => h('button', { type: 'button', class: on ? 'on' : '', 'aria-current': on ? 'page' : null, 'data-odak': odak, onclick: git }, ad);
  koru(kok, () => kok.replaceChildren(T.altKapali ? h('button', { type: 'button', class: 'alt-ac', 'aria-label': 'Hızlı görünümleri aç', title: 'Hızlı görünümleri aç', onclick: () => kap(false) }, simge('yukari'), 'Görünümler')
    : h('nav', { class: 'alt-cubuk', 'aria-label': 'Takvim görünümleri', 'data-kay': 'alt' }, V.TAKVIM.map(([k, ad]) => b(ad, S.ekran === 'takvim' && T.takvim === k, 'ac-' + k, () => { V.tercih({ takvim: k }); if (S.ekran === 'takvim') ekran.ciz(); else ekran.git({ ekran: 'takvim' }); })), h('i', {}),
      b('Liste', S.ekran === 'gorev' && T.gorunum === 'liste', 'ac-liste', () => { V.tercih({ gorunum: 'liste' }); ekran.git({ fil: 'hepsi' }); }), b('Matris', S.ekran === 'matris', 'ac-matris', () => ekran.git({ ekran: 'matris' })),
      h('button', { type: 'button', class: 'alt-yeni', 'data-odak': 'ac-yeni', 'aria-haspopup': 'menu', 'aria-expanded': 'false', onclick: e => olusturMenu(e.currentTarget) }, simge('arti'), 'Oluştur'), h('i', {}), h('button', { type: 'button', class: 'alt-kapat', 'aria-label': 'Hızlı görünümleri kapat', title: 'Kapat', onclick: () => kap(true) }, simge('kapat')))));
}
