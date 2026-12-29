// Öncelik matrisi: görevler acil ve önemli oluşlarına göre dört kutuda. Kutu değişince öncelik ve son tarih değişir.
import * as V from './veri.js';
import { bildir, h, menuAc, sekmeler, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';
import { rozet } from './onay.js';
import { aramaKutu, gorevAd, halka, kisiRozet, suzgecDugme, suzgecSerit, tamKutu } from './liste.js';
import { secimKutu, topluSerit } from './toplu.js';
import { tutamak } from './surukle.js';
import { ekran } from './kopru.js';

const { S, T } = V;
const KUTU = [
  { ad: 'Hemen yap', alt: 'Acil ve önemli', ico: 'uyari', ne: 'Önceliği Kritik ya da Acil olan veya yıldızlı (Acil İşler) görevlerden son tarihi 7 gün içinde olanlar ya da süresi geçmiş olanlar. İlk bunları yapın.' },
  { ad: 'Planla', alt: 'Önemli, acil değil', ico: 'takvim', ne: 'Önemli ama son tarihi 7 günden sonra olan ya da tarihi olmayan görevler. Takvime yerleştirin.' },
  { ad: 'Devret', alt: 'Acil, önemli değil', ico: 'kisi', ne: 'Önceliği Normal ya da Düşük olup son tarihi 7 gün içinde olan görevler. Uygunsa bir ekip arkadaşına verin.' },
  { ad: 'Sonraya bırak', alt: 'Ne acil ne önemli', ico: 'gorevler', ne: 'Önemli olmayan ve son tarihi 7 günden sonra olan ya da tarihi olmayan görevler. Boş zamanınızda bakın.' },
];
const GUN = [1, 14, 3, 14]; // kutuya taşınan görevin yeni son tarihi: bugünden kaç gün sonra
const onemli = g => ['critical', 'urgent'].includes(V.oncelik(g)) || g.acil, yakin = g => !!g.son && g.son <= V.gunEkle(V.bugun(), 7);
export const kutu = g => (onemli(g) ? 0 : 2) + (yakin(g) ? 0 : 1);

async function tasi(id, i) {
  const g = S.gorevler.get(id); if (kutu(g) === i) return; if (!V.yapar(g, 'duzenle')) return bildir('Bu görevde bu işlemi yapma yetkiniz yok.', true);
  const alan = {}; if (i < 2 && !onemli(g)) alan.oncelik = 'urgent'; if (i > 1 && ['critical', 'urgent'].includes(V.oncelik(g))) alan.oncelik = 'normal';
  if (yakin(g) !== (i % 2 === 0)) Object.assign(alan, I.gunAlan(g, V.gunEkle(V.bugun(), GUN[i])));
  if (i > 1 && g.acil && !await I.yap(id, 'acil', { acil: false })) return; if (Object.keys(alan).length && !await I.duzenle(id, alan)) return;
  const y = S.gorevler.get(id); bildir(`“${y.baslik}” → ${KUTU[i].ad} · öncelik ${V.oncelikAd(V.oncelik(y))}${y.son ? ' · son tarih ' + V.tr(y.son) : ''}`);
}
const kart = g => {
  const gec = V.gec(g), ad = g.baslik;
  return h('article', { class: 'mx-k' }, tutamak(ad, 'mt-' + g.id, { sinif: 'tv-tut', ad: () => ad, birak: y => { if (y.dataset.birak.startsWith('mx')) tasi(g.id, +y.dataset.birak[2]); }, menu: b => menuAc(b, () => [{ baslik: 'Şu kutuya taşı' }, ...KUTU.map((k, i) => ({ ad: k.ad, not: k.alt, secili: kutu(g) === i, kapali: kutu(g) === i, islem: () => tasi(g.id, i) }))], 'Taşı') }),
    tamKutu(g), secimKutu(g), h('div', { class: 'mx-t' }, gorevAd(g), halka(g), h('span', { class: 'mx-d' + (gec ? ' kirmizi' : '') }, `${g.son ? (gec ? 'Süresi geçti · ' : '') + V.tr(g.son) : 'Tarih yok'} · ${V.modulAd(g.modul)}`)), rozet(g), kisiRozet(g.sorumlu),
    h('span', { class: 'mx-ac' }, simgeDugme(g.kisisel.bugun ? "Bugün'den çıkar" : "Bugün'e ekle", 'gunes', () => I.bugunTikle(g), 'mini' + (g.kisisel.bugun ? ' on' : ''), { 'aria-label': `${ad}: ${g.kisisel.bugun ? "Bugün'den çıkar" : "Bugün'e ekle"}`, 'data-odak': 'mb-' + g.id }), simgeDugme(g.kisisel.sabit ? 'Sabitlemeyi kaldır' : 'Sabitle', 'igne', () => I.sabitTikle(g), 'mini' + (g.kisisel.sabit ? ' on' : ''), { 'aria-label': `${ad}: ${g.kisisel.sabit ? 'sabitlemeyi kaldır' : 'sabitle'}`, 'data-odak': 'ms-' + g.id })));
};
const acikNe = new Set();
function bolum(i, hepsi) {
  const m = KUTU[i], s = T.matSira[i] || '', sonra = { '': 'artan', artan: 'azalan', azalan: '' }[s], n = hepsi.length, p = V.yuzde(hepsi);
  const acik = hepsi.filter(V.acikMi).sort((a, b) => (a.son || '9').localeCompare(b.son || '9') * (s === 'azalan' ? -1 : 1) || a.olusturma.localeCompare(b.olusturma));
  const sirala = () => { const { [i]: _, ...k } = T.matSira; V.tercih({ matSira: sonra ? { ...k, [i]: sonra } : k }); ekran.ciz(); };
  const suz = suzgecDugme('mf-' + i, true); suz.setAttribute('aria-label', m.ad + ' görevlerini filtrele');
  return h('section', { class: 'mx-q q' + i, 'data-birak': 'mx' + i, 'aria-label': `${m.ad}: ${m.alt}, ${acik.length} açık görev` },
    h('div', { class: 'mx-h' }, simge(m.ico), h('h2', {}, m.ad), h('b', { class: 'mx-n' }, String(acik.length)), h('span', { class: 'esne' }), simgeDugme(`Son tarihe göre sırala${s ? ` (${s})` : ''}`, 'sirala', sirala, 'mini' + (s ? ' on' : ''), { 'aria-label': `${m.ad} görevlerini son tarihe göre sırala${s ? ` (${s})` : ''}`, 'data-odak': 'mr-' + i }), suz,
      simgeDugme('Bu kutuya görev ekle', 'arti', () => ekran.formAc({ oncelik: i < 2 ? 'urgent' : 'normal', son: V.gunEkle(V.bugun(), i ? GUN[i] : 0) }), 'mx-add', { 'aria-label': m.ad + ' kutusuna görev ekle', 'data-odak': 'me-' + i })),
    h('div', { class: 'mx-o' }, h('span', { class: 'esne' }, m.alt), h('span', {}, `${n - acik.length}/${n} tamamlandı`)), h('div', { class: 'cubuk', role: 'img', '--p': p + '%', 'aria-label': `${m.ad}: yüzde ${p} tamamlandı` }, h('i', {})),
    h('details', { open: acikNe.has(i), ontoggle: e => { acikNe[e.target.open ? 'add' : 'delete'](i); } }, h('summary', { 'data-odak': 'mn-' + i }, simge('bilgi'), 'Ne demek?'), h('p', {}, m.ne)),
    acik.length ? acik.map(kart) : h('p', { class: 'soluk mx-bos' }, 'Bu kutuda açık görev yok. Görevleri buraya sürükleyebilirsiniz.'));
}
export function matrisCiz(kok) {
  const tum = V.suzulen(), mg = V.modulGrup(tum.filter(g => V.acikMi(g) && g.birim)), secili = mg.some(x => x.kutu === T.matSekme) ? T.matSekme : '', l = secili ? tum.filter(g => V.kutuKey(g) === secili) : tum;
  const eks = (sinif, ico, ad) => h('div', { class: 'mx-e ' + sinif, 'aria-hidden': 'true' }, h('span', {}, ico && simge(ico), ad));
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Öncelik matrisi'), h('p', { class: 'alt-yazi' }, 'Görevler acil ve önemli olmalarına göre dört kutuya ayrılır. Bir görevi başka kutuya sürükleyince önceliği ve son tarihi o kutuya göre değişir.')), h('div', { class: 'dugmeler' }, aramaKutu('ara-matris'), suzgecDugme('mf-ust'))),
    sekmeler('Matris birim sekmeleri', [['', 'Tümü', { sayi: tum.filter(V.acikMi).length }], ...mg.map(x => [x.kutu, x.ad, { renk: x.c, sayi: x.gs.length }])], secili, v => { V.tercih({ matSekme: v }); ekran.ciz(); }, 'msek'), suzgecSerit() || '',
    h('div', { class: 'mx' }, h('span', {}), eks('', 'saat', 'Acil'), eks('', '', 'Acil değil'), eks('mx-ey', 'yildiz', 'Önemli'), [0, 1].map(i => bolum(i, l.filter(g => kutu(g) === i))), eks('mx-ey', '', 'Önemli değil'), [2, 3].map(i => bolum(i, l.filter(g => kutu(g) === i)))), topluSerit(l));
}
