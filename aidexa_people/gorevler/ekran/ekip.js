// Ekip görevleri: kişinin üyesi olduğu ekipler, üyelere verilen görevler ve kişi başına iş yükü. Sayılar sunucudan, yalnız kişinin görebildiği görevlerden gelir.
import * as V from './veri.js';
import { bosDurum, dsDugme, h, sekmeler, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { basHarf, durumSec, gorevAd, oncelikEt, uyari } from './liste.js';
import { tanimAc } from './tanim.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const ROL = { sahip: 'Sahip', icerik: 'İçerik düzenleyici', salt: 'Salt okunur', ozel: 'Özel izinler' }, SAYI = [['acik', 'Açık', ''], ['baslamadi', 'Başlatılmadı', 'd-new'], ['suruyor', 'Devam ediyor', 'd-doing'], ['tamam', 'Tamamlandı', 'd-done'], ['gecikmis', 'Gecikmiş', 'd-blocked']];
const SIRA = [['baslik', 'Görev adı', (a, b) => a.baslik.localeCompare(b.baslik, 'tr')], ['oncelik', 'Öncelik', (a, b) => yer(V.ONCELIK, V.oncelik(a)) - yer(V.ONCELIK, V.oncelik(b))], ['durum', 'Durum', (a, b) => yer(V.DURUM, a.durum) - yer(V.DURUM, b.durum)]];
const yer = (l, k) => l.findIndex(x => x[0] === k), sirali = {}; // kişi → {k, azalan}; sayfadan çıkınca sıfırlanır
const sonra = (a, b) => (a.son || '9').localeCompare(b.son || '9');

const sayilar = s => h('div', { class: 'ek-say' }, SAYI.map(([k, ad, c]) => h('span', { class: ('rozet ' + (k === 'gecikmis' && !s[k] ? '' : c)).trim() }, `${ad} ${s[k]}`)));
const kart = (ad, ...ic) => h('section', { class: 'kart', 'aria-label': ad }, h('h2', {}, ad), ic);

function banaVerilen(s) {
  const l = V.liste(g => g.benim && V.acikMi(g)).sort(sonra).slice(0, 6);
  return kart('Bana verilenler', sayilar(s), l.length ? l.map(g => h('div', { class: 'onay-satir' }, h('div', { class: 'esne' }, gorevAd(g)), h('span', { class: 'soluk' + (V.gec(g) ? ' kirmizi' : '') }, `${V.durumAd(g.durum)} · ${V.tr(g.son)}`))) : h('p', { class: 'soluk' }, 'Açık göreviniz yok.'));
}
function uyeGorev(u) {
  const o = sirali[u.key], f = SIRA.find(x => x[0] === o?.k)?.[2] || sonra, l = V.liste(g => g.sorumlu?.key === u.key && V.acikMi(g)).sort((a, b) => f(a, b) * (o?.azalan ? -1 : 1));
  const bas = ([k, ad]) => { const on = o?.k === k, azalan = on && !o.azalan; return h('th', { scope: 'col', 'aria-sort': on ? (o.azalan ? 'descending' : 'ascending') : 'none' }, h('span', { class: 'kb' }, ad, simgeDugme(`${ad}: ${azalan ? 'azalan' : 'artan'} sırala`, on ? (o.azalan ? 'asagi' : 'yukari') : 'sirala', () => { sirali[u.key] = { k, azalan }; ekran.ciz(); }, 'mini' + (on ? ' on' : ''), { 'data-odak': `es-${u.key}-${k}` }))); };
  return h('section', { class: 'kart sifir', 'aria-label': `${u.ad}: verilen görevler` }, h('h2', { class: 'ek-b' }, `${u.ad} · verilen görevler`), l.length ? h('div', { class: 'tablo-kap', 'data-kay': 'ek-' + u.key, tabindex: '0', role: 'region', 'aria-label': `${u.ad}: görev tablosu` }, h('table', { class: 'tablo' }, h('thead', {}, h('tr', {}, SIRA.map(bas))), h('tbody', {}, l.map(g => h('tr', {},
    h('td', { class: 'k-baslik' }, gorevAd(g), h('div', { class: 'ek-alt' }, h('span', { class: V.gec(g) ? 'kirmizi' : 'soluk' }, (V.gec(g) ? 'Son tarih geçti · ' : '') + V.tr(g.son)), h('span', { class: 'rozet' }, V.modulAd(g.modul)))), h('td', {}, oncelikEt(g)), h('td', {}, durumSec(g))))))) : h('p', { class: 'soluk bosluk' }, 'Açık görev yok.'));
}
function isYuku(e) {
  const l = e.uyeler.filter(u => u.yuk), sutun = [['Atanan', y => y.atanan], ['Biten', y => y.biten], ['Açık', y => y.donem_acik], ['Geciken', y => y.gecikmis], ['Zamanında %', y => (y.biten ? '%' + Math.round(y.zamaninda / y.biten * 100) : '—')]];
  return h('section', { class: 'kart sifir', 'aria-label': 'Kişi başına iş yükü' }, h('h2', { class: 'ek-b' }, `Kişi başına iş yükü · ${V.ayAd(S.ekip.bas)} ${S.ekip.bas.slice(0, 4)}`), h('p', { class: 'soluk ek-not' }, `${e.amir ? 'Ekip amiri olarak ekibinizi görüyorsunuz.' : 'Yalnız kendi satırınızı görüyorsunuz.'} Yalnız görebildiğiniz görevler sayılır.`),
    h('div', { class: 'tablo-kap', 'data-kay': 'yuk', tabindex: '0', role: 'region', 'aria-label': 'İş yükü tablosu' }, h('table', { class: 'tablo ek-yuk' }, h('thead', {}, h('tr', {}, h('th', { scope: 'col' }, 'Kişi'), sutun.map(x => h('th', { scope: 'col' }, x[0])))), h('tbody', {}, l.map(u => h('tr', {}, h('th', { scope: 'row' }, h('span', { class: 'ek-kisi' }, h('span', { class: 'avatar', 'aria-hidden': 'true' }, basHarf(u.ad)), u.ad)), sutun.map(([ad, f]) => h('td', { class: ad === 'Geciken' && f(u.yuk) ? 'kirmizi' : '' }, String(f(u.yuk))))))))));
}
export function ekipCiz(kok) {
  const { ben, ekipler } = S.ekip, e = ekipler.find(x => x.id === T.ekipSekme) || ekipler[0];
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Ekip görevleri'), h('p', { class: 'alt-yazi' }, e ? `${e.birim ? V.birimAd(e.birim) + ' · ' : ''}${e.ad}: üyelere verilen görevler ve durumları` : 'Ekip oluşturulunca üyelere verilen görevleri buradan takip edin.')), S.sec.yonetici && dsDugme('ikinci', 'Ekipleri yönet', 'ayar', () => tanimAc('ekip'), { 'data-odak': 'ek-yonet' })), uyari('acik'), banaVerilen(ben),
    ...(!e ? [h('div', { class: 'kart' }, bosDurum('Henüz ekip yok', S.sec.yonetici ? 'Tanımlar ekranından ekip oluşturun.' : 'Bir ekibe eklendiğinizde ekibin görevleri burada görünür.'), S.sec.yonetici && h('div', { class: 'dugmeler orta' }, dsDugme('ana', 'Tanımlara git', 'ayar', () => tanimAc('ekip'))))] : [
      sekmeler('Ekip seç', ekipler.map(x => [x.id, x.ad, { simge: 'kisiler' }]), e.id, v => { V.tercih({ ekipSekme: v }); ekran.ciz(); }, 'esek'),
      h('ul', { class: 'ek-izgara', 'aria-label': e.ad + ' üyeleri' }, e.uyeler.map(u => h('li', { class: 'kart' }, h('div', { class: 'ek-kisi' }, h('span', { class: 'avatar', 'aria-hidden': 'true' }, basHarf(u.ad)), h('div', {}, h('b', {}, u.ad), h('div', { class: 'soluk' }, ROL[u.rol]))), sayilar(u.sayi)))),
      ...e.uyeler.map(uyeGorev), isYuku(e)]));
}
