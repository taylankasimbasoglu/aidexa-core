// Kişinin kendi görev grupları ve "Bitti" grubu; yalnız kendisi görür.
import * as V from './veri.js';
import { bildir, dsDugme, dugme, h } from './dom.js';
import { durumYap, hataGoster, kisisel, olustur, yap } from './islem.js';
import { simge } from './simge.js';
import { ekran } from './kopru.js';

const { S } = V;
export const grupListe = () => [{ id: '', ad: 'Grupsuz' }, ...S.sec.gruplar];
/** Tamamlanan görevlerin geçtiği grup; kural Tanımlar'da kapalıysa yoktur. */
export const bittiGrup = () => (S.sec.ayar.bitti_oto && S.sec.gruplar.find(o => o.bitti)) || null;

export async function grupTasi(g, id) {
  const bt = bittiGrup(), eski = g.kisisel.grup;
  if (bt && id === bt.id && !V.bitti(g)) {
    const r = await durumYap(g, 'done'); if (!r) return;
    if (!V.bitti(r)) return bildir(`Görev onaya gönderildi; onaylanınca “${bt.ad}” grubuna geçer`);
    if (r.kisisel.grup === id) return;
  } else if (bt && eski === bt.id && id !== bt.id && V.bitti(g) && !await yap(g.id, 'durum', { durum: 'new' })) return;
  await kisisel(g.id, { grup: id || null }, 'Görev taşındı');
}
export async function grupSil(o) {
  if (!await window.AidexaUI.confirm({ title: `“${o.ad}” grubu silinsin mi?`, message: 'Görevler silinmez; Grupsuz bölümüne geçer.', confirmText: 'Sil', danger: true })) return;
  try { await V.api('DELETE', '/gorevler/gruplar/' + o.id, {}); S.sec.gruplar = S.sec.gruplar.filter(x => x.id !== o.id); for (const g of V.hepsi()) if (g.kisisel.grup === o.id) g.kisisel.grup = null; ekran.ciz(); bildir('Grup silindi'); } catch (e) { await hataGoster(e); }
}

let acik = false, taslak = { ad: '', renk: '#315f97' };
/** Tablonun altındaki "Yeni grup ekle". */
export function yeniGrup() {
  if (!acik) return dugme('l-ekle', 'Yeni grup ekle', 'arti', () => { acik = true; ekran.ciz(); document.getElementById('yg-ad')?.focus(); }, { 'data-odak': 'yg-ac' });
  const kapat = () => { acik = false; taslak = { ad: '', renk: '#315f97' }; ekran.ciz(); document.querySelector('[data-odak="yg-ac"]')?.focus(); };
  const kaydet = async () => {
    const ad = taslak.ad.trim(); if (!ad) { bildir('Grup adı girin', true); return document.getElementById('yg-ad')?.focus(); }
    if (S.sec.gruplar.some(o => o.ad.toLocaleLowerCase('tr') === ad.toLocaleLowerCase('tr'))) return bildir('Bu adla bir grup var', true);
    const id = crypto.randomUUID(), o = { ad, renk: taslak.renk.toLowerCase(), sira: Math.min(1000, Math.max(-1, ...S.sec.gruplar.map(x => x.sira)) + 1), bitti: false };
    try { await V.api('PUT', '/gorevler/gruplar/' + id, o); S.sec.gruplar.push({ id, ...o }); kapat(); bildir('Grup eklendi'); } catch (e) { await hataGoster(e); }
  };
  return h('div', { class: 'satir-ekle yeni-grup' }, h('input', { type: 'text', id: 'yg-ad', maxlength: '60', placeholder: 'Grup adı', 'aria-label': 'Yeni grup adı', value: taslak.ad, oninput: e => { taslak.ad = e.target.value; }, onkeydown: e => { if (e.key === 'Enter') { e.preventDefault(); kaydet(); } else if (e.key === 'Escape') kapat(); } }),
    h('input', { type: 'color', id: 'yg-renk', 'aria-label': 'Grup rengi', value: taslak.renk, oninput: e => { taslak.renk = e.target.value; } }), dsDugme('ana', 'Kaydet', 'tik', kaydet), dsDugme('ikinci', 'Vazgeç', 'kapat', kapat));
}

/** Grubun son satırındaki "Görev ekle": yeni görev o grubun değerini alır. Değeri verilemeyen grupta (geçmiş gün, onay bekleyen) null. */
export function satirEkle(k, ad) {
  const [tur, ...kalan] = k.split(':'), v = kalan.join(':'), b = V.bugun(); if (['arsiv', 'tamam'].includes(S.fil) || k === 'd:review' || (tur === 'g' && v && v < b)) return null;
  const g = h('input', { type: 'text', class: 'sat-ekle', maxlength: '160', autocomplete: 'off', placeholder: "Görev ekle: adını yazın, Enter'a basın", 'aria-label': `${ad} grubuna görev ekle`, 'data-odak': 'se-' + k });
  let gidiyor = false;
  g.addEventListener('keydown', async e => {
    if (e.key === 'Escape') { g.value = ''; return g.blur(); } if (e.key !== 'Enter') return; e.preventDefault(); if (gidiyor) return;
    const baslik = g.value.trim(); if (!baslik) return bildir('Görev adını yazın', true); gidiyor = true;
    const ben = S.sec.kisiler.find(x => x.key === S.sec.ben), d = { baslik, kime: null, birim: S.birim || ben?.birim || null, modul: S.modul || '', son: S.fil === 'bugun' ? b : null, hizli: true };
    if (tur === 'g' && v) d.son = v; if (tur === 'oncelik') d.oncelik = v; if (tur === 'birim' && v) d.birim = v; if (tur === 'm') { const [x, y] = v.split('/'); d.birim = x || d.birim; d.modul = y; }
    if (tur === 'sorumlu' && v && v !== S.sec.ben) { d.kime = v; d.birim = S.birim || S.sec.kisiler.find(x => x.key === v)?.birim || d.birim; }
    try {
      const y = await olustur(d, ''); g.value = '';
      if (tur === 'd' && v !== 'new') await yap(y.id, 'durum', { durum: v });
      if (tur === 'p' && v !== 'yeni') await kisisel(y.id, { plan: v }, '');
      if (tur === 'ozel' && (y.kisisel.grup || '') !== v) await grupTasi(y, v);
      bildir('Görev eklendi: ' + baslik); const i = document.querySelector(`[data-odak="${CSS.escape('se-' + k)}"]`); if (i) { i.value = ''; i.focus(); }
    } catch (x) { await hataGoster(x); } finally { gidiyor = false; }
  });
  return h('div', { class: 'sat-ekle-w' }, simge('arti'), g);
}
