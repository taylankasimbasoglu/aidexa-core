// Görev işlemleri. Her işlem sunucuya gider; ekran yalnız sunucunun döndürdüğü hâli gösterir.
import * as V from './veri.js';
import { bildir, h, menuAc } from './dom.js';
import { efekt } from './efekt.js';
import { grupListe, grupTasi } from './gruplar.js';
import { ekran } from './kopru.js';

const kuyruk = new Map();
/** Aynı görevin işlemleri sırayla gider; sürüm numarası her zaman son yanıttan alınır. */
const sirala = (id, is) => { const p = (kuyruk.get(id) || Promise.resolve()).then(is, is); kuyruk.set(id, p.catch(() => {})); return p; };

export async function hataGoster(e) {
  bildir(e instanceof V.Hata ? e.message : 'İşlem tamamlanamadı. Listeyi yenileyip tekrar deneyin.', true);
  if (e.kod === 409 || e.kod === 404) await tazele(false);
  ekran.ciz(true); // alanlar kayıtlı değere döner
}
export async function tazele(haber = true) {
  try { await V.yukle(...new Set(['acik', 'biten', ...Object.keys(V.S.yuklu)])); await V.etkinlikYukle(); if (V.S.ekran !== 'davet') await V.ekranYukle(); ekran.ciz(); if (haber) bildir('Liste yenilendi'); }
  catch (e) { bildir(e.message, true); }
}

/** Sayıları sunucudan gelen ekranda (Ekip görevleri, Hedefler) görev değişince sayılar arkadan yenilenir. */
const sayiTaze = () => { if (['ekip', 'hedef'].includes(V.S.ekran)) V.ekranYukle().then(() => ekran.ciz()).catch(() => {}); };

/** Dönüş: güncel görev; hata olursa null. */
export async function yap(id, islem, ek = {}, haber = '') {
  try {
    const r = await sirala(id, () => V.api('PATCH', '/gorevler/kayit/' + id, { version: V.S.gorevler.get(id).version, islem, ...ek }));
    if (r.gorunmuyor) { V.S.gorevler.delete(id); if (V.S.detay === id) ekran.detayKapat(); } else V.islendi(r);
    ekran.ciz(); if (haber) bildir(haber); sayiTaze(); return r;
  } catch (e) { await hataGoster(e); return null; }
}
/** Her görevin kendi değişikliği (takvimde birlikte taşıma). Biri kurala takılırsa ötekiler sürer. liste: [[görev, alanlar]]. Dönüş: [işlenen sayısı, ilk neden]. */
export async function ayriDuzenle(liste) {
  let n = 0, neden = '', eski = false;
  for (const [{ id }, alanlar] of liste) {
    try { V.islendi(await sirala(id, () => V.api('PATCH', '/gorevler/kayit/' + id, { version: V.S.gorevler.get(id).version, islem: 'duzenle', alanlar }))); n++; }
    catch (e) { neden ||= e.message; eski ||= e.kod === 409 || e.kod === 404; if (!e.kod) break; }
  }
  if (eski) await tazele(false); return [n, neden];
}
export const saatEkle = (s, dk) => { const t = Math.min(+s.slice(0, 2) * 60 + +s.slice(3) + dk, 1439); return String(Math.floor(t / 60)).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0'); };
/** Son tarihi ve istenirse saati değişen görevin alanları: kaç gün ve kaç saat sürdüğü korunur. */
export function gunAlan(g, t, saat = '') {
  const a = t === g.son ? {} : { son: t }, b = !g.baslangic ? null : g.son ? V.gunEkle(g.baslangic, Math.round((Date.parse(t) - Date.parse(g.son)) / 864e5)) : g.baslangic > t ? t : g.baslangic;
  if (b !== g.baslangic) a.baslangic = b; if (saat && saat !== g.saat) { a.saat = saat; if (g.bitis) a.bitis = saatEkle(saat, (Date.parse('2000-01-01T' + g.bitis) - Date.parse('2000-01-01T' + g.saat)) / 6e4); }
  return a;
}
export const duzenle = (id, alanlar, haber = '') => yap(id, 'duzenle', { alanlar }, haber);
/** Kurulan hatırlatıcının zamanı gelince bildirimler yenilenir; ayrı bir sunucu zamanlayıcısı yoktur. */
let bakildi = new Date().toISOString();
export async function hatirlat() {
  const an = new Date().toISOString(), zamani = g => new Date(g.kisisel.hatirlatici + ':00+03:00').toISOString(), l = V.hepsi().filter(g => g.kisisel.hatirlatici && V.acikMi(g) && zamani(g) > bakildi && zamani(g) <= an); if (!l.length) { bakildi = an; return; }
  try { await V.bildirimYukle(); bakildi = an; } catch { return; } // bağlantı gelince yeniden denenir
  ekran.ciz(); dispatchEvent(new Event('aidexa:bildirim-yenile')); for (const g of l) if (V.S.bildirimler.some(b => b.tur === 'hatirlatici' && b.gorev === g.id)) bildir('Hatırlatıcı: ' + g.baslik);
}
export async function kisisel(id, alan, haber) {
  try { await sirala(id, () => V.api('PATCH', `/gorevler/kayit/${id}/kisisel`, alan)); Object.assign(V.S.gorevler.get(id).kisisel, alan); ekran.ciz(); if (haber) bildir(haber); return true; }
  catch (e) { await hataGoster(e); return false; }
}

const ONCE = 'Görev kabul ve onaydan geçmeden ';
export async function durumYap(g, d) {
  if (d === 'review') d = 'done';
  if (d === g.durum || (d === 'done' && g.durum === 'review' && !V.yapar(g, 'onayla'))) { if (g.durum === 'review') bildir('Onay bekleniyor: ' + V.ad(g.veren)); return ekran.ciz(); }
  if (d === 'done' && g.durum === 'review') return onayla(g);
  if (V.bekliyor(g)) { bildir(ONCE + (d === 'done' ? 'tamamlanamaz' : 'başlatılamaz'), true); return ekran.ciz(); }
  if (!V.yapar(g, 'durum')) { bildir('Bu görevin durumunu değiştirme yetkiniz yok.', true); return ekran.ciz(); }
  const r = await yap(g.id, 'durum', { durum: d }); if (!r) return;
  if (r.durum === 'done') efekt(false); else if (r.durum === 'review') efekt(true); else bildir('Durum güncellendi'); return r;
}
/** Yuvarlak kutu ve "Görevi tamamla" düğmesi. */
export const tamamla = g => durumYap(g, V.bitti(g) ? (g.ise_baslatma ? 'doing' : 'new') : 'done');
export async function onayla(g) { const r = await yap(g.id, 'onayla'); if (r) efekt(false); }

/** Gerekçe penceresi: boş gerekçe gönderilmez. */
export async function gerekceli(g, islem, baslik, soru, haber) {
  const alan = h('textarea', { rows: '3', maxlength: '500', 'aria-label': soru }), uyari = h('p', { class: 'hata-yazi', role: 'alert' }); let metin = '';
  alan.addEventListener('input', () => { metin = alan.value.trim(); });
  for (;;) {
    alan.value = metin; const v = await window.AidexaUI.dialog({ title: baslik, body: h('div', { class: 'gerekce' }, h('label', {}, soru, alan), uyari), actions: [{ kind: 'cancel', label: 'Vazgeç', value: false }, { kind: 'send', label: 'Gönder', value: true }] });
    if (!v) return;
    if (metin) break; uyari.textContent = 'Gerekçe yazmadan gönderilemez.';
  }
  await yap(g.id, islem, { gerekce: metin }, haber);
}
export const kabulRet = g => gerekceli(g, 'kabul_ret', 'Görevi geri çevir', 'Geri çevirme gerekçesini yazın', 'Görev geri çevrildi');
export const amirRet = g => gerekceli(g, 'amir_ret', 'Onay verme', 'Onay vermeme gerekçesini yazın', 'Amir onayı verilmedi');
export const geriGonder = g => gerekceli(g, 'geri_gonder', 'Görevi geri gönder', 'Geri gönderme gerekçesini yazın (neyin düzeltilmesi gerekiyor?)', `Görev ${V.ad(g.sorumlu)} kişisine geri gönderildi`);

export async function copAt(g) {
  if (!await window.AidexaUI.confirm({ title: 'Görev çöp kutusuna taşınsın mı?', message: `“${g.baslik}” Çöp kutusundan geri alınabilir.`, confirmText: 'Sil', danger: true })) return;
  if (await yap(g.id, 'cop', {}, 'Çöp kutusuna taşındı') && V.S.detay === g.id) ekran.detayKapat();
}
export const arsivTikle = g => yap(g.id, g.arsivde ? 'arsivden' : 'arsiv', {}, g.arsivde ? 'Görev arşivden çıkarıldı' : 'Görev arşivlendi');
export const acilTikle = g => yap(g.id, 'acil', { acil: !g.acil }, g.acil ? 'Acil İşler listesinden çıkarıldı' : 'Acil İşler listesine eklendi');
export const sabitTikle = g => kisisel(g.id, { sabit: !g.kisisel.sabit }, g.kisisel.sabit ? 'Sabitleme kaldırıldı' : 'Görev sabitlendi');
export const bugunTikle = g => kisisel(g.id, { bugun: !g.kisisel.bugun }, g.kisisel.bugun ? 'Bugün listesinden çıkarıldı' : 'Bugün listesine eklendi');
export const planYap = (g, plan) => kisisel(g.id, { plan }, 'Planım güncellendi');

export async function olustur(d, haber = 'Görev eklendi') {
  const id = crypto.randomUUID(); await V.api('PUT', '/gorevler/kayit/' + id, d);
  const g = V.ayarla(await V.api('GET', '/gorevler/kayit/' + id)); ekran.ciz(); if (haber) bildir(haber); sayiTaze(); return g;
}
export async function yenile(id) { V.ayarla(await V.api('GET', '/gorevler/kayit/' + id)); ekran.ciz(); }
export async function baglantiKopyala(g) {
  const u = location.href.split('#')[0] + '#gorev-' + g.id;
  try { await navigator.clipboard.writeText(u); bildir('Görev bağlantısı kopyalandı'); }
  catch { const i = h('input', { value: u, readonly: true, 'aria-label': 'Görev bağlantısı' }); setTimeout(() => i.select(), 0); await window.AidexaUI.dialog({ title: 'Görev bağlantısını kopyalayın', body: i, actions: [{ kind: 'cancel', label: 'Kapat', value: null }] }); }
}
async function kopyala(g) {
  const b = V.bugun(), son = g.son && g.son < b ? b : g.son || b, d = { baslik: (g.baslik.slice(0, 151) + ' (kopya)'), ...(g.notlar ? { notlar: g.notlar } : { aciklama: g.aciklama }), kime: V.benimMi(g.sorumlu) ? null : g.sorumlu?.key || null, birim: g.birim, modul: g.modul, oncelik: V.oncelik(g), son, baslangic: g.baslangic && g.baslangic > son ? null : g.baslangic,
    saat: g.saat, bitis: g.bitis, etiketler: g.etiketler, kaynak: g.kaynak, kayit: g.kayit, gorunurluk: g.gorunurluk, panoda: g.panoda, yineleme: g.yineleme, renk: g.renk, asamalar: g.asamalar.map(a => ({ ad: a.ad, kim: a.sorumlu?.key || null })) };
  try { await olustur(d, 'Görev kopyalandı'); } catch (e) { await hataGoster(e); }
}

/** Görevin ⋮ menüsü. */
export function gorevMenu(dugme, id) {
  menuAc(dugme, () => {
    const g = V.S.gorevler.get(id), b = V.bugun(), r = [], d = V.yapar(g, 'duzenle');
    if (d) r.push({ ad: g.son === b ? 'Son tarihi 7 gün sonraya al' : 'Son tarihi bugüne al', simge: 'takvim', islem: () => duzenle(id, { son: g.son === b ? V.gunEkle(b, 7) : b }, 'Son tarih güncellendi') });
    r.push({ ad: 'Kopyala', simge: 'kopya', islem: () => kopyala(g) }, { ad: 'Görev bağlantısını kopyala', simge: 'baglanti', islem: () => baglantiKopyala(g) });
    if (d) r.push('-', { baslik: 'Modüle taşı' }, ...V.S.sec.moduller.map(m => ({ ad: m.ad, secili: g.modul === m.id, kapali: g.modul === m.id, islem: () => duzenle(id, { modul: m.id }, 'Modül değiştirildi') })));
    r.push('-', { ad: g.kisisel.bugun ? "Bugün'den çıkar" : "Bugün'e ekle", simge: 'gunes', islem: () => bugunTikle(g) }, { ad: g.kisisel.sabit ? 'Sabitlemeyi kaldır' : 'Sabitle', simge: 'igne', islem: () => sabitTikle(g) },
      '-', { baslik: 'Planıma al' }, ...V.PLAN.map(([k, a]) => ({ ad: a, secili: g.kisisel.plan === k, kapali: g.kisisel.plan === k, islem: () => planYap(g, k) })),
      '-', { baslik: 'Gruba taşı' }, ...grupListe().map(o => ({ ad: o.ad, secili: (g.kisisel.grup || '') === o.id, kapali: (g.kisisel.grup || '') === o.id, islem: () => grupTasi(g, o.id) })));
    if (V.yapar(g, 'cop')) r.push('-', { ad: 'Sil', simge: 'cop', islem: () => copAt(g) });
    return r;
  }, 'Görev seçenekleri');
}
