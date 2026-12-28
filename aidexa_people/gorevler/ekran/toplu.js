// Toplu seçim ve işlem (GRV-K12). Kare kutu yalnız seçer; yuvarlak kutu görevi tamamlar (KAR-046).
import * as V from './veri.js';
import { bildir, dsDugme, h } from './dom.js';
import { simge } from './simge.js';
import { hataGoster } from './islem.js';
import { bittiGrup, grupListe } from './gruplar.js';
import { kisiSec, tarihAlan } from './liste.js';
import { ekran } from './kopru.js';

const { S } = V, SINIR = 100;
export const secimKutu = g => h('input', { type: 'checkbox', class: 'tsec', checked: S.toplu.has(g.id), 'aria-label': 'Toplu işlem için seç: ' + g.baslik, title: 'Toplu işlem için seç', 'data-odak': 'ts-' + g.id, onchange: e => { if (e.target.checked) S.toplu.add(g.id); else S.toplu.delete(g.id); ekran.ciz(); } });

/** Görevleri tek istekte işler; kurala takılan görev ötekileri durdurmaz. Dönüş: [işlenen sayısı, ilk neden]. */
async function gonder(idler, islem, ek) {
  let n = 0, neden = '';
  for (let i = 0; i < idler.length; i += SINIR) {
    const r = await V.api('PATCH', '/gorevler/toplu', { islem, kayitlar: idler.slice(i, i + SINIR).map(id => ({ id, version: S.gorevler.get(id).version })), ...ek });
    for (const g of r.items) { n++; if (g.gorunmuyor) S.gorevler.delete(g.id); else if (g.baslik) V.islendi(g); else Object.assign(S.gorevler.get(g.id).kisisel, { grup: g.grup }); }
    neden ||= r.kalan[0]?.neden || '';
  }
  return [n, neden];
}
let calisiyor = false;
async function uygula(ad, islem, ek, ayni) {
  if (calisiyor) return; calisiyor = true;
  const hepsi = [...S.toplu].filter(id => S.gorevler.has(id)), idler = hepsi.filter(id => !ayni(S.gorevler.get(id)));
  try {
    let [n, neden] = idler.length && islem !== 'grup' ? await gonder(idler, islem, ek) : [0, ''];
    if (idler.length && islem === 'grup') [n, neden] = await grubaTasi(idler, ek.grup);
    const k = hepsi.length - n; ekran.ciz(); bildir(`${n} görev güncellendi (${ad})${k ? ` · ${k} görev değişmedi (${neden || 'kural ya da aynı değer'})` : ''}`);
  } catch (e) { await hataGoster(e); } finally { calisiyor = false; }
}
/** Bitti grubuna taşınan görev tamamlanır, gruptan çıkarılan yeniden açılır; onaya giden görev onaylanınca taşınır. */
async function grubaTasi(idler, grup) {
  const bt = bittiGrup(), bitecek = id => bt && grup === bt.id && !V.bitti(S.gorevler.get(id)), acilacak = id => bt && grup !== bt.id && S.gorevler.get(id).kisisel.grup === bt.id && V.bitti(S.gorevler.get(id));
  const b = idler.filter(bitecek), a = idler.filter(acilacak); let neden = '';
  if (b.length) neden = (await gonder(b, 'durum', { durum: 'done' }))[1]; if (a.length) neden ||= (await gonder(a, 'durum', { durum: 'new' }))[1];
  const kalan = idler.filter(id => S.gorevler.has(id) && !bitecek(id) && !(a.includes(id) && acilacak(id))); if (!kalan.length) return [0, neden];
  const [n, n2] = await gonder(kalan, 'grup', { grup }); return [n, neden || n2 || (kalan.length < idler.length ? 'onay bekliyor' : '')];
}

export function topluSerit(liste) {
  const l = new Set(liste.map(g => g.id)); for (const id of S.toplu) if (!l.has(id)) S.toplu.delete(id); // görünmeyen görev seçili kalmaz
  const n = S.toplu.size; if (!n) return '';
  const sec = (ad, secenek, f) => h('select', { 'aria-label': ad, 'data-odak': 'tp-' + ad, onchange: e => { const v = e.target.value; e.target.value = ''; if (v) f(v); } }, h('option', { value: '' }, ad), secenek.map(([k, a]) => h('option', { value: k }, a)));
  const kisi = kisiSec(null, v => v && uygula('sorumlu: ' + V.ad(S.sec.kisiler.find(k => k.key === v)), 'ata', { kime: v }, g => g.sorumlu?.key === v), { bos: 'Sorumlu', ad: 'Sorumlu' }); kisi.dataset.odak = 'tp-kisi';
  return h('section', { class: 'toplu', 'aria-label': 'Toplu işlem' }, h('b', { role: 'status' }, simge('tik'), `${n} görev seçili`),
    sec('Durum', V.DURUM.filter(x => x[0] !== 'review'), v => uygula('durum: ' + V.durumAd(v), 'durum', { durum: v }, g => g.durum === v)), h('span', { class: 'toplu-kisi' }, kisi),
    sec('Öncelik', V.ONCELIK, v => uygula('öncelik: ' + V.oncelikAd(v), 'duzenle', { alanlar: { oncelik: v } }, g => V.oncelik(g) === v)),
    sec('Gruba taşı', grupListe().map(o => [o.id || '-', o.ad]), v => uygula('grup', 'grup', { grup: v === '-' ? null : v }, g => (g.kisisel.grup || '-') === v)),
    tarihAlan('Son tarih', null, v => v && uygula('son tarih: ' + V.tr(v), 'duzenle', { alanlar: { son: v } }, g => g.son === v), { id: 'toplu-tarih', enAz: V.bugun() }),
    dsDugme('ikinci', 'Görünenlerin tümünü seç', 'gorevler', () => { l.forEach(id => S.toplu.add(id)); ekran.ciz(); }, { class: 'kucuk', 'data-odak': 'tp-hepsi' }),
    dsDugme('sil', 'Çöpe taşı', 'cop', async () => {
      if (!await window.AidexaUI.confirm({ title: `${n} görev çöp kutusuna taşınsın mı?`, message: 'Çöp kutusundan geri alınabilir.', confirmText: 'Çöpe taşı', danger: true })) return;
      await uygula('çöp kutusuna taşındı', 'cop', {}, () => false); S.toplu.clear(); ekran.ciz();
    }, { class: 'kucuk', 'data-odak': 'tp-cop' }), dsDugme('ikinci', 'Seçimi temizle', 'kapat', () => { S.toplu.clear(); ekran.ciz(); }, { class: 'kucuk', 'data-odak': 'tp-temizle' }));
}
