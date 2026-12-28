// Etkinlik ve davetler: "Oluştur" menüsü, etkinlik penceresi, ayrıntı ve Davetler ekranı. Etkinlik Benim Sayfam takviminde de görünür; davet yalnız AIDEXA bildirimiyle gider.
import * as V from './veri.js';
import { bildir, bosDurum, dsDugme, h, menuAc, pencereKapat, simgeDugme } from './dom.js';
import { basHarf, kisiSec, tarihAlan } from './liste.js';
import { ekran } from './kopru.js';

const { S } = V, YANIT = { bekliyor: ['Yanıt bekleniyor', 'bekler'], kabul: ['Katılıyor', 'd-done'], belki: ['Belki', 'mavi'], ret: ['Katılmıyor', 'red'] }, SEC = [['kabul', 'Katılıyorum', 'tik'], ['belki', 'Belki', 'saat'], ['ret', 'Katılmıyorum', 'kapat']];
const gelecek = o => o.gun >= V.bugun(), bul = id => S.etkinlikler.find(o => o.id === id), yaz = o => { S.etkinlikler = [...S.etkinlikler.filter(x => x.id !== o.id), o].sort((a, b) => (a.gun + (a.saat || '')).localeCompare(b.gun + (b.saat || ''))); };
const zaman = o => V.tr(o.gun) + (o.saat ? ` · ${o.saat}–${o.bitis}` : ' · Tüm gün');
const rozet = k => h('span', { class: 'rozet ' + YANIT[k][1] }, YANIT[k][0]);
export const davetSayi = () => S.etkinlikler.filter(o => gelecek(o) && o.yanitim === 'bekliyor').length;

/** Görev ya da etkinlik seçtiren "Oluştur" menüsü. */
export const olusturMenu = (b, gun = null) => menuAc(b, () => [{ ad: 'Görev', simge: 'gorev-ekle', islem: () => ekran.formAc(gun ? { son: gun } : {}) }, { ad: 'Etkinlik', simge: 'takvim', islem: () => etkinlikForm({ gun }) }], 'Oluştur');
export const olusturDugme = (odak, gun) => { const b = dsDugme('ana', 'Oluştur', 'arti', () => olusturMenu(b, gun), { 'data-odak': odak, 'aria-haspopup': 'menu', 'aria-expanded': 'false' }); return b; };

async function hata(e, d) { bildir(e.message, true); if (e.kod === 409 || e.kod === 404) { try { await V.etkinlikYukle(); } catch { /* bağlantı yok */ } if (d) pencereKapat(d); ekran.ciz(); } }
async function yanitla(o, yanit, sonra) {
  if (o.yanitim === yanit) return;
  try { yaz(await V.api('PATCH', '/gorevler/etkinlikler/' + o.id, { yanit })); ekran.ciz(); bildir('Yanıtınız: ' + YANIT[yanit][0]); sonra?.(); } catch (e) { await hata(e); }
}
const yanitlar = (o, sonra) => h('div', { class: 'dugmeler', role: 'group', 'aria-label': o.baslik + ': yanıtınız' }, SEC.map(([k, ad, ico]) => dsDugme(o.yanitim === k ? 'ana' : 'ikinci', ad, ico, () => yanitla(o, k, sonra), { class: 'kucuk', 'aria-pressed': String(o.yanitim === k), 'data-odak': `ey-${o.id}-${k}` })));
const govdesi = (o, davetliler) => ({ version: o.version, baslik: o.baslik, gun: o.gun, saat: o.saat, bitis: o.bitis, yer: o.yer, aciklama: o.aciklama, davetliler });

function pencere(baslik, icerik, kapat, odakla) {
  const geri = document.activeElement, d = h('dialog', { class: 'form', 'aria-labelledby': 'e-ad', oncancel: e => { e.preventDefault(); if (e.target === d) kapat(); } }, h('div', { class: 'form-g' }, h('h2', { id: 'e-ad' }, baslik), icerik));
  d.bitir = () => { pencereKapat(d); if (geri?.isConnected) geri.focus(); }; document.body.append(d); d.showModal(); window.AidexaSelect?.sweep(); odakla?.(d); return d;
}

/* Ayrıntı */
export function etkinlikAc(id) {
  if (document.querySelector('dialog.form')) return; const o0 = bul(id); if (!o0) return bildir('Etkinlik bulunamadı; iptal edilmiş olabilir.', true);
  const yer = h('div', {}), d = pencere('Etkinlik', yer, () => d.bitir()); d.classList.add('et-d');
  const ciz = () => {
    const o = bul(id), od = document.activeElement?.dataset?.odak; if (!o) return d.bitir(); const acik = gelecek(o), haric = [o.duzenleyen.key, ...o.davetliler.map(k => k.key)];
    const davet = o.benim && acik && kisiSec(null, async v => { if (!v) return; try { yaz(await V.api('PUT', '/gorevler/etkinlikler/' + id, govdesi(o, [...o.davetliler.map(k => k.key), v]))); ekran.ciz(); ciz(); bildir('Davet gönderildi'); } catch (e) { await hata(e, d); } }, { bos: 'Katılımcı davet et…', ad: 'Katılımcı davet et', haric }); if (davet) davet.id = 'e-davet';
    const kisi = (k, ek) => h('li', {}, h('span', { class: 'avatar', 'aria-hidden': 'true' }, basHarf(k.ad)), h('span', { class: 'esne' }, k.ad, !k.yanit && h('span', { class: 'soluk' }, ' · düzenleyen')), ek);
    yer.replaceChildren(h('h3', { class: 'et-b' }, o.baslik), h('p', {}, zaman(o)), h('p', { class: 'soluk' }, o.yer || 'Konum yok'), o.aciklama ? h('p', { class: 'et-n' }, o.aciklama) : '',
      h('ul', { class: 'et-k', 'aria-label': 'Katılımcılar' }, kisi(o.duzenleyen), o.davetliler.map(k => kisi(k, rozet(k.yanit)))), davet ? h('div', { class: 'alan' }, davet) : '',
      o.yanitim && acik ? h('div', { class: 'et-y' }, h('b', {}, 'Yanıtınız:'), yanitlar(o, ciz)) : '', !acik ? h('p', { class: 'soluk' }, 'Bu etkinlik geçti; yanıt ve değişiklik kapalı.') : '',
      h('div', { class: 'ayak' }, o.benim && dsDugme('sil', 'Sil', 'cop', () => sil(o, d)), o.benim && acik && dsDugme('ikinci', 'Düzenle', 'takvim', () => { d.bitir(); etkinlikForm({ o }); }), dsDugme('ana', 'Kapat', 'tik', () => d.bitir(), { 'data-odak': 'e-kapat' })));
    window.AidexaSelect?.sweep(); (od && yer.querySelector(`[data-odak="${od}"]`) || yer.querySelector('[data-odak=e-kapat]')).focus();
  };
  ciz();
}
async function sil(o, d) {
  if (!await window.AidexaUI.confirm({ title: 'Etkinlik silinsin mi?', message: `“${o.baslik}” takvimden kalkar${o.davetliler.length && gelecek(o) ? ', katılımcılara iptal bildirimi gider' : ''}.`, confirmText: 'Sil', danger: true })) return;
  try { await V.api('DELETE', '/gorevler/etkinlikler/' + o.id, { version: o.version }); S.etkinlikler = S.etkinlikler.filter(x => x.id !== o.id); d.bitir(); ekran.ciz(); bildir('Etkinlik silindi'); } catch (e) { await hata(e, d); }
}

/* Oluşturma ve düzenleme */
export function etkinlikForm({ gun = null, o = null } = {}) {
  if (document.querySelector('dialog.form')) return;
  const f = o ? { ...govdesi(o, o.davetliler.map(k => k.key)), saat: o.saat || '', bitis: o.bitis || '' } : { version: null, baslik: '', gun, saat: '', bitis: '', yer: '', aciklama: '', davetliler: [] }, ilk = JSON.stringify(f), id = o?.id || crypto.randomUUID();
  const kapat = async () => { if (JSON.stringify(f) !== ilk && !await window.AidexaUI.confirm({ title: 'Yazdıklarınız silinsin mi?', message: 'Etkinlik kaydedilmedi.', confirmText: 'Kaydetmeden kapat', danger: true })) return; d.bitir(); };
  const al = (ad, ic, tam) => h('label', { class: 'alan' + (tam ? ' tam' : '') }, h('span', {}, ad), ic), gir = (alan, oz) => h('input', { id: 'e-' + alan, value: f[alan], oninput: e => { f[alan] = e.target.value; }, ...oz });
  const kisiYer = h('div', { class: 'alan tam', role: 'group', 'aria-label': 'Katılımcılar' }), bosYer = h('div', { class: 'alan tam', 'aria-live': 'polite' }), uyari = h('p', { class: 'hata-yazi', role: 'alert' }), saat = gir('saat', { type: 'time' }), bitis = gir('bitis', { type: 'time' }); let istek = 0;
  const bosCiz = async () => {
    const no = ++istek, yaz_ = (...ic) => bosYer.replaceChildren(h('span', {}, 'Uygun zaman aralıkları'), ...ic); if (!f.gun) return yaz_(h('p', { class: 'soluk' }, 'Önce etkinlik gününü seçin.'));
    try {
      const l = (await V.api('PATCH', '/gorevler/bos-saat', { gun: f.gun, kim: f.davetliler, haric: o?.id || null })).saatler; if (no !== istek || !d.isConnected) return;
      yaz_(h('p', { class: 'soluk' }, `${V.tr(f.gun)} için sizin ve katılımcıların boş olduğu 1 saatlik aralıklar (08:00–18:00). Seçince saat dolar.`), l.length ? h('div', { class: 'cipler dar' }, l.map(s => { const son = String(+s.slice(0, 2) + 1).padStart(2, '0') + ':00', on = f.saat === s && f.bitis === son; return h('button', { type: 'button', class: 'cip' + (on ? ' on' : ''), 'aria-pressed': String(on), 'data-saat': s, onclick: () => { saat.value = f.saat = s; bitis.value = f.bitis = son; bosYer.querySelectorAll('.cip').forEach(c => { const x = c.dataset.saat === s; c.classList.toggle('on', x); c.setAttribute('aria-pressed', String(x)); }); } }, `${s}–${son}`); })) : h('p', { class: 'soluk' }, 'Bu gün ortak boş saat yok.'));
    } catch (e) { if (no === istek) yaz_(h('p', { class: 'soluk' }, 'Uygun saatler okunamadı. ' + e.message)); }
  };
  const kisiCiz = odak => {
    const kisi = k => S.sec.kisiler.find(x => x.key === k) || o?.davetliler.find(x => x.key === k), s = kisiSec(null, v => { if (!v) return; f.davetliler.push(v); kisiCiz(true); bosCiz(); }, { bos: 'Katılımcı ekle…', ad: 'Katılımcı ekle', haric: [S.sec.ben, ...f.davetliler] }); s.id = 'e-kisi';
    kisiYer.replaceChildren(h('span', {}, 'Katılımcılar (davet gönderilir)'), f.davetliler.length ? h('div', { class: 'cipler dar' }, f.davetliler.map(k => h('span', { class: 'cip etiketli' }, kisi(k)?.ad || 'Kayıt yok', simgeDugme((kisi(k)?.ad || 'Katılımcı') + ': çıkar', 'kapat', () => { f.davetliler = f.davetliler.filter(x => x !== k); kisiCiz(true); bosCiz(); }, 'mini')))) : h('p', { class: 'soluk' }, 'Katılımcı eklenmedi'), s);
    window.AidexaSelect?.sweep(); if (odak) (s.closest('.ss')?.querySelector('.ss-trigger') || s).focus();
  };
  const yanlis = (m, alan) => { uyari.textContent = m; d.querySelector('#e-' + alan)?.focus(); };
  const kaydet = async () => {
    uyari.textContent = ''; if (!f.baslik.trim()) return yanlis('Etkinlik adı zorunlu.', 'baslik'); if (d.querySelector('#e-gun .hatali') || !f.gun) return yanlis(f.gun ? 'Etkinlik gününü düzeltin.' : 'Etkinlik gününü seçin.', 'gun-0');
    if (!f.saat !== !f.bitis) return yanlis('Başlangıç ve bitiş saatini birlikte seçin.', f.saat ? 'bitis' : 'saat'); if (f.saat && f.bitis <= f.saat) return yanlis('Bitiş saati başlangıç saatinden sonra olmalı.', 'bitis');
    try { yaz(await V.api('PUT', '/gorevler/etkinlikler/' + id, { ...f, saat: f.saat || null, bitis: f.bitis || null })); d.bitir(); ekran.ciz(); bildir(o ? 'Etkinlik güncellendi' : f.davetliler.length ? 'Etkinlik eklendi, davetler gönderildi' : 'Etkinlik eklendi'); } catch (e) { uyari.textContent = e.message; if (e.kod === 409) V.etkinlikYukle().then(() => ekran.ciz()).catch(() => {}); }
  };
  const d = pencere(o ? 'Etkinliği düzenle' : 'Yeni etkinlik', [h('div', { class: 'fg' }, al('Etkinlik adı', gir('baslik', { type: 'text', maxlength: '160' }), true), tarihAlan('Etkinlik günü', f.gun, v => { f.gun = v; bosCiz(); }, { id: 'e-gun', enAz: V.bugun() }), al('Konum', gir('yer', { type: 'text', maxlength: '160', placeholder: 'Toplantı salonu, çevrim içi bağlantı…' })),
    al('Başlangıç saati', saat), al('Bitiş saati', bitis), kisiYer, bosYer, al('Açıklama', h('textarea', { rows: '3', maxlength: '500', id: 'e-aciklama', value: f.aciklama, oninput: e => { f.aciklama = e.target.value; } }), true), h('p', { class: 'soluk tam' }, 'Etkinliği yalnız siz ve katılımcılar görür; Benim Sayfam takviminde de yer alır. Saat seçmezseniz tüm gün sayılır.')), uyari,
  h('div', { class: 'ayak' }, dsDugme('ikinci', 'Vazgeç', 'kapat', kapat), dsDugme('ana', 'Kaydet', 'tik', kaydet))], kapat, x => { kisiCiz(); x.querySelector('#e-baslik').focus(); });
  bosCiz();
}

/* Davetler ekranı */
export function davetCiz(kok) {
  const l = S.etkinlikler.filter(o => o.yanitim && gelecek(o));
  kok.replaceChildren(h('div', { class: 'baslik' }, h('div', {}, h('h1', {}, 'Davetler'), h('p', { class: 'alt-yazi' }, 'Size gönderilen etkinlik davetleri. Yanıtınız düzenleyene ve takvime yansır.'))),
    h('div', { class: 'kart sifir' }, l.length ? l.map(o => h('div', { class: 'onay-satir ic' }, h('div', { class: 'esne' }, h('button', { type: 'button', class: 'gorev-ad', 'data-odak': 'ed-' + o.id, onclick: () => etkinlikAc(o.id) }, o.baslik), ' ', rozet(o.yanitim), h('div', { class: 'soluk' }, `${zaman(o)} · ${o.yer || 'Konum yok'} · Düzenleyen: ${o.duzenleyen.ad}`)), yanitlar(o))) : bosDurum('Davet yok', 'Size gönderilen etkinlik davetleri burada görünür.')));
}
