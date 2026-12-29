// Hedefler: bağlı görevler tamamlandıkça ilerler. İlerleme sunucuda, kişinin görebildiği görevlerden hesaplanır.
import * as V from './veri.js';
import { bildir, bosDurum, dsDugme, h, simgeDugme } from './dom.js';
import { hataGoster } from './islem.js';
import { kisiSec, tarihAlan } from './liste.js';
import { ekran } from './kopru.js';

const { S } = V, DURUM = { tamam: ['Tamamlandı', 'd-done'], gecti: ['Süresi geçti', 'd-blocked'], risk: ['Risk altında', 'd-doing'], yolunda: ['Yolunda', 'mavi'] };
let yeni = { ad: '', bitis: null, kim: '' };

async function sil(x) {
  if (!await window.AidexaUI.confirm({ title: 'Hedef silinsin mi?', message: `“${x.ad}” listeden kalkar. Bağlı görevler silinmez.`, confirmText: 'Sil', danger: true })) return;
  try { await V.api('DELETE', '/gorevler/hedefler/' + x.id, {}); await V.ekranYukle(); for (const g of V.hepsi()) if (g.hedef?.id === x.id) g.hedef = null; ekran.ciz(); bildir('Hedef silindi'); } catch (e) { await hataGoster(e); }
}
async function ekle() {
  const git = id => { const e = document.getElementById(id); (e?.querySelector?.('input') || e)?.focus(); };
  if (!yeni.ad.trim()) { bildir('Hedef adı girin', true); return git('hd-ad'); } if (!yeni.bitis) { bildir('Bitiş tarihi seçin', true); return git('hd-bitis'); }
  try { await V.api('PUT', '/gorevler/hedefler/' + crypto.randomUUID(), { ad: yeni.ad, bitis: yeni.bitis, kim: yeni.kim && yeni.kim !== S.sec.ben ? yeni.kim : null }); yeni = { ad: '', bitis: null, kim: '' }; await V.ekranYukle(); ekran.ciz(); bildir('Hedef eklendi'); } catch (e) { bildir(e.message, true); }
}
function kart(x) {
  const [ad, c] = DURUM[x.durum], p = x.toplam ? Math.round(x.biten / x.toplam * 100) : 0, id = 'hd-' + x.id;
  return h('section', { class: 'kart hd-k', 'aria-labelledby': id }, h('div', { class: 'hd-b' }, h('h2', { id, class: 'esne' }, x.ad), h('span', { class: 'rozet ' + c }, ad), x.silebilir && simgeDugme(x.ad + ': hedefi sil', 'cop', () => sil(x), '', { title: 'Sil', 'data-odak': 'hs-' + x.id })), h('p', { class: 'soluk' }, `Bitiş ${V.tr(x.bitis)} · Sahibi ${x.sahip.ad}`),
    h('div', { class: 'hd-c' }, h('span', { class: 'cubuk', '--p': p + '%', role: 'progressbar', 'aria-label': x.ad + ': ilerleme', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(p) }, h('i', {})), h('b', {}, '%' + p)), h('p', { class: 'soluk' }, `${x.biten}/${x.toplam} görev tamamlandı`),
    x.gorevler.length ? h('ul', { class: 'hd-l' }, x.gorevler.map(g => h('li', { class: g.durum === 'done' ? 'bitti' : '' }, h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'hg-' + g.id, onclick: () => ekran.detayAc(g.id) }, h('span', {}, g.baslik)), h('span', { class: 'soluk' }, `${V.durumAd(g.durum)} · ${V.tr(g.son)}`)))) : h('p', { class: 'soluk' }, 'Bağlı görev yok.'));
}
export function hedefCiz(kok) {
  const uyeler = [S.sec.ben, ...S.sec.ekipler.filter(e => e.uyeler.some(u => u.key === S.sec.ben)).flatMap(e => e.uyeler.map(u => u.key))], sahip = kisiSec(S.sec.kisiler.find(k => k.key === (yeni.kim || S.sec.ben)), v => { yeni.kim = v; }, { ad: 'Sahibi', uyeler }), al = (ad, ic) => h('label', { class: 'alan' }, h('span', {}, ad), ic); sahip.id = 'hd-kim';
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Hedefler'), h('p', { class: 'alt-yazi' }, 'Hedefe bağlı görevler tamamlandıkça ilerleme kendiliğinden artar. Görevi görev detayındaki “Hedef” alanından bağlayın.'))),
    S.hedefler.length ? h('div', { class: 'hd-izgara' }, S.hedefler.map(kart)) : h('div', { class: 'kart' }, bosDurum('Henüz hedef yok', 'Aşağıdan ilk hedefinizi ekleyin.')),
    h('section', { class: 'kart', 'aria-label': 'Yeni hedef' }, h('h2', {}, 'Yeni hedef'), h('div', { class: 'fg' }, al('Hedef adı', h('input', { type: 'text', id: 'hd-ad', maxlength: '160', value: yeni.ad, oninput: e => { yeni.ad = e.target.value; }, onkeydown: e => { if (e.key === 'Enter') ekle(); } })), tarihAlan('Bitiş tarihi', yeni.bitis, v => { yeni.bitis = v; }, { id: 'hd-bitis', enAz: V.bugun() }), al('Sahibi', sahip)), h('div', { class: 'dugmeler hd-e' }, dsDugme('ana', 'Hedef ekle', 'arti', ekle, { 'data-odak': 'hd-ekle' }))));
}
