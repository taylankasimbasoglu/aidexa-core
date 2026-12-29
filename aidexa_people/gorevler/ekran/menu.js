// Sol menü (GRV-K05) ve üstteki bildirim zili.
import * as V from './veri.js';
import { bildir, h, koru, kutuAc, kutuKapat, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { hataGoster } from './islem.js';
import { bildirimSatir, okundu, onaySayi } from './onay.js';
import { davetSayi } from './etkinlik.js';
import { kilavuzAc } from './kilavuz.js';
import { tanimAc } from './tanim.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const say = f => V.liste(g => V.acikMi(g) && f(g)).length;
// K05 sıralaması.
const ANA = [['bugun', 'gunes', V.bugunde], ['hepsi', 'gorevler', () => true], ['acil', 'uyari', V.acilMi], ['gecikmis', 'saat', V.gec]];
const AKILLI = [['onemli', 'yildiz', 'Önemli', g => g.acil], ['planli', 'takvim', 'Planlanan', g => !!g.son], ['bu', 'takvim', 'Sonraki 7 gün', V.LISTE.bu[1]], ['plansiz', 'gelen', 'Planlanmamış', g => !g.son], ['tamam', 'tik', 'Tamamlananlar', null], ['bana', 'kisi', 'Bana atanmış', g => g.benim]];

export function menuCiz(kok) {
  const oge = (anahtar, ico, ad, n, on, git, sinif = '') => h('button', { type: 'button', class: `mo ${sinif} ${on ? 'on' : ''}`.trim(), 'aria-current': on ? 'page' : null, title: ad, 'data-odak': 'm-' + anahtar, onclick: git }, ico && simge(ico), h('span', { class: 'et' }, ad), n != null && h('em', {}, String(n)));
  const fil = (k, ico, ad, n) => oge(k, ico, ad, n, S.ekran === 'gorev' && S.fil === k && !S.birim && !S.tur, () => ekran.git({ fil: k }));
  const ackapa = (ad, hedef, acik = true) => window.AidexaUI.treeToggle({ label: ad, target: hedef, open: T.menu[hedef.id] ?? acik, onToggle: v => { const { [hedef.id]: _, ...m } = T.menu; V.tercih({ menu: v === acik ? m : { ...m, [hedef.id]: v } }); } });
  const bolumK = (acik, id, ad, ...ic) => { const alt = h('div', { id, class: 'alt' }, ic); return [h('div', { class: 'mbas' }, h('span', {}, ad), ackapa(ad, alt, acik)), alt]; }, bolum = (...x) => bolumK(true, ...x);
  // Tanımlar ekranını yalnız portal yöneticisi görür (sunucu da denetler); gizlilik kuralları ve kılavuz herkese açıktır.
  const ts = S.ekran === 'tanim', yon = S.sec.yonetici, tan = (k, ico, ad, on) => oge('tanim-' + k, ico, ad, null, on, () => tanimAc(k));

  const gelen = h('div', { id: 'm-gelen', class: 'alt' }, V.GELEN.map(t => oge('gelen-' + t, null, t, say(g => g.kaynak && V.kaynakTur(g.kaynak) === t), S.ekran === 'gorev' && S.fil === 'gelen' && S.tur === t, () => ekran.git({ fil: 'gelen', tur: t }), 'ic')));
  const sabit = V.liste(g => g.kisisel.sabit), birimler = new Map();
  for (const g of V.liste(() => true)) { const k = g.birim || ''; if (!birimler.has(k)) birimler.set(k, []); birimler.get(k).push(g); }
  const birimSira = [...birimler].sort((a, b) => S.sec.birimler.findIndex(x => x.id === a[0]) >>> 0 > S.sec.birimler.findIndex(x => x.id === b[0]) >>> 0 ? 1 : -1);
  const arsivSay = k => (S.yuklu[k] ? V.hepsi().filter(k === 'cop' ? V.cop : g => g.arsivde && !V.cop(g)).length : null);

  koru(kok, () => kok.replaceChildren(
    h('button', { type: 'button', class: 'yeni', 'data-odak': 'm-yeni', onclick: () => ekran.formAc() }, simge('arti'), 'Görev oluştur'),
    ...[['panel', 'panel', 'Panel'], ['takvim', 'takvim', 'Görev takvimi'], ['matris', 'grafik', 'Öncelik matrisi'], ['odak', 'odak', 'Odak ve alışkanlık']].map(([k, ico, ad]) => oge(k === 'takvim' ? 'tak' : k, ico, ad, null, S.ekran === k, () => ekran.git({ ekran: k }))),
    ...ANA.map(([k, ico, f]) => fil(k, ico, V.LISTE[k][0], say(f))),
    h('div', { class: 'msatir' }, fil('gelen', 'gelen', 'Gelen görevler', say(g => !!g.kaynak)), ackapa('Gelen görevler', gelen)), gelen,
    ...bolum('m-plan', 'Ekip ve planlama', [['ekip', 'kisiler', 'Ekip görevleri', null], ['hedef', 'hedef', 'Hedefler', S.sec.hedefler.length]].map(([k, ico, ad, n]) => oge(k, ico, ad, n, S.ekran === k, () => ekran.git({ ekran: k })))),
    ...bolum('m-yanit', 'Yanıt bekleyenler', oge('bildirim', 'zil', 'Bildirimler', S.okunmamis, S.ekran === 'bildirim', () => ekran.git({ ekran: 'bildirim' })), oge('onay', 'tik', 'Kabul ve onay', onaySayi(), S.ekran === 'onay', () => ekran.git({ ekran: 'onay' })), oge('davet', 'takvim', 'Davetler', davetSayi(), S.ekran === 'davet', () => ekran.git({ ekran: 'davet' }))),
    ...(sabit.length || T.sabitListe.length ? bolum('m-sabit', 'Sabitlenenler', T.sabitListe.map(x => oge('sl-' + x.k, x.birim ? 'birim' : 'liste', x.ad, null, S.ekran === 'gorev' && listeAnahtar() === x.k, () => { V.tercih({ gorunum: x.gorunum }); ekran.git({ fil: x.fil, tur: x.tur, birim: x.birim, modul: x.modul }); })),
      sabit.map(g => oge('sg-' + g.id, 'igne', g.baslik, null, S.detay === g.id, () => ekran.detayAc(g.id)))) : []),
    ...bolum('m-akilli', 'Akıllı listeler', AKILLI.map(([k, ico, ad, f]) => oge(k, ico, ad, f ? say(f) : V.liste(V.bitti).length, S.ekran === 'gorev' && S.fil === k && !S.birim, () => { if (k === 'bu') V.tercih({ gorunum: 'liste', grupla: 'gun' }); if (k === 'plansiz') V.tercih({ gorunum: 'liste' }); ekran.git({ fil: k }); }))),
    ...bolum('m-birim', 'Birimler', birimSira.map(([b, gs]) => {
      const ad = V.birimAd(b), alt = h('div', { id: 'm-b-' + (b || 'yok'), class: 'alt' }, V.modulGrup(gs).map(m => oge(`b-${m.kutu}`, null, m.kisa, m.gs.filter(V.acikMi).length, S.birim === b && S.modul === m.modul && !!S.modul, () => ekran.git({ birim: b, modul: m.modul }), 'ic')));
      return [h('div', { class: 'msatir' }, oge('b-' + b, 'birim', ad, gs.filter(V.acikMi).length, S.ekran === 'gorev' && !!b && S.birim === b && !S.modul, () => ekran.git(b ? { birim: b } : { fil: 'hepsi' })), ackapa(ad, alt, false)), alt];
    })),
    oge('rapor', 'liste', 'Raporlar', null, S.ekran === 'rapor', () => ekran.git({ ekran: 'rapor' })),
    fil('arsiv', 'arsiv', 'Arşiv', arsivSay('arsiv')), fil('cop', 'cop', 'Çöp kutusu', arsivSay('cop')),
    ...bolumK(false, 'm-yonetim', 'Yönetim', yon && [oge('tanim', 'ayar', 'Tanımlar ve ayarlar', null, ts && !['oto', 'kvkk'].includes(T.tanimSekme), () => (['oto', 'kvkk'].includes(T.tanimSekme) ? tanimAc('ekip') : ekran.git({ ekran: 'tanim' }))), tan('oto', 'simsek', 'Otomasyon akışları', ts && T.tanimSekme === 'oto')], tan('kvkk', 'kilit', 'Gizlilik ve KVKK', ts && (!yon || T.tanimSekme === 'kvkk')),
      oge('kilavuz', 'yardim', 'Kullanım kılavuzu', null, S.ekran === 'kilavuz', () => kilavuzAc('hizli')))));
}

export const listeAnahtar = () => (S.modul ? `m:${S.birim}/${S.modul}` : S.birim ? 'b:' + S.birim : `f:${S.fil}${S.tur ? '/' + S.tur : ''}`);

export function zilCiz(kok) {
  const n = S.okunmamis, b = simgeDugme(`Bildirimler${n ? `, ${n} okunmamış` : ''}`, 'zil', () => zilAc(b), 'zil', { 'aria-haspopup': 'dialog', 'aria-expanded': 'false', id: 'zil' });
  if (n) b.append(h('span', { class: 'rozet-say', 'aria-hidden': 'true' }, n > 99 ? '99+' : String(n)));
  koru(kok, () => kok.replaceChildren(b));
}
async function zilAc(b) {
  const govde = h('div', {}, h('p', { class: 'soluk bosluk' }, 'Yükleniyor…')), k = kutuAc(b, govde, { sinif: 'zil-kutu', ad: 'Son bildirimler' }); if (!k) return;
  try { await V.bildirimYukle(); } catch (e) { kutuKapat(); return hataGoster(e); }
  if (!k.isConnected) return;
  govde.replaceChildren(h('div', { class: 'zil-ust' }, h('b', {}, 'Bildirimler' + (S.okunmamis ? ` · ${S.okunmamis} okunmamış` : '')), !!S.okunmamis && h('button', { type: 'button', class: 'yazi-dugme', onclick: async () => { await okundu(null); kutuKapat(true); bildir('Tüm bildirimler okundu sayıldı'); } }, 'Tümünü okundu say')),
    ...(S.bildirimler.length ? S.bildirimler.slice(0, 8).map(x => bildirimSatir(x, true)) : [h('p', { class: 'soluk bosluk' }, 'Bildirim yok.')]),
    h('button', { type: 'button', class: 'zil-alt', onclick: () => { kutuKapat(); ekran.git({ ekran: 'bildirim' }); } }, simge('sag'), 'Tüm bildirimleri gör'));
  k.yerles(); govde.querySelector('button')?.focus();
}
