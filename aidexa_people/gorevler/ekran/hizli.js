// Hızlı ekleme: yazıdaki tarih, saat, kişi, öncelik ve etiket sözcüklerini görev alanlarına çevirir.
import * as V from './veri.js';
import { bildir, dsDugme, h } from './dom.js';
import { simge } from './simge.js';
import * as I from './islem.js';

const { S } = V;
const GUN = [['cumartesi', 6], ['pazartesi', 1], ['çarşamba', 3], ['perşembe', 4], ['pazar', 0], ['salı', 2], ['cuma', 5]];
const kucuk = s => s.toLocaleLowerCase('tr'), iki = s => s.padStart(2, '0');
const gecerli = t => { const d = new Date(t + 'T00:00:00Z'); return !Number.isNaN(+d) && d.toISOString().slice(0, 10) === t; };

/** Dönüş: {baslik, tarih, saat, oncelik, etiket, kisi, hata}. kisiler: [{key, ad}]. Kişi yalnız tek kişiyle eşleşirse atanır. */
export function coz(yazi, bugun = V.bugun(), kisiler = S.sec?.kisiler || []) {
  let t = ' ' + String(yazi || '').normalize('NFC').replace(/\s+/g, ' ').trim() + ' ';
  const r = { baslik: '', tarih: '', saat: '', oncelik: 'normal', etiket: [], kisi: null, hata: '' };
  // f 'false' dönerse sözcük başlıkta kalır.
  const al = (re, f) => { const m = kucuk(t).match(re); if (!m || f(m, t.slice(m.index, m.index + m[0].length)) === false) return false; t = t.slice(0, m.index) + ' ' + t.slice(m.index + m[0].length); return true; };
  while (al(/\s#([\p{L}\d_-]{1,40})(?=\s)/u, (m, o) => { const e = o.trim().slice(1); if (!r.etiket.some(x => kucuk(x) === kucuk(e))) r.etiket.push(e); })) { /* bütün etiketler */ }
  kisiAl(al, kisiler, r);
  if (!al(/\s(?:saat\s*)?([01]?\d|2[0-3]):([0-5]\d)(?=\s)/u, m => { r.saat = iki(m[1]) + ':' + m[2]; })) al(/\ssaat\s*([01]?\d|2[0-3])(?:\.([0-5]\d))?(?=\s)/u, m => { r.saat = iki(m[1]) + ':' + (m[2] || '00'); });
  const gun = n => () => { r.tarih = V.gunEkle(bugun, n); }, bu = new Date(Date.parse(bugun)).getUTCDay();
  const tarih = m => { let y = m[3] || bugun.slice(0, 4), d = `${y}-${iki(m[2])}-${iki(m[1])}`; if (!m[3] && d < bugun) d = +y + 1 + d.slice(4); if (!gecerli(d)) return false; r.tarih = d; };
  al(/\s(\d{1,2})[./](\d{1,2})(?:[./](\d{4}))?(?=\s)/u, tarih) || al(/\sbugün(?=\s)/u, gun(0)) || al(/\s(?:öbür\s?gün|yarından sonra)(?=\s)/u, gun(2)) || al(/\syarın(?=\s)/u, gun(1)) || al(/\s(?:haftaya|gelecek hafta)(?=\s)/u, gun(7)) || al(/\say\s?sonu(?=\s)/u, () => { r.tarih = V.aySonu(bugun); })
    || GUN.some(([ad, i]) => al(new RegExp(`\\s(?:bu\\s|gelecek\\s)?${ad}(?:ya|ye|a|e|ı|i|u|ü)?(?:\\sgünü)?(?=\\s)`, 'u'), gun((i - bu + 7) % 7 || 7)));
  al(/\skritik(?=\s)/u, () => { r.oncelik = 'critical'; }) || al(/\s(?:acil|önemli|!)(?=\s)/u, () => { r.oncelik = 'urgent'; }) || al(/\s(?:düşük öncelik|düşük)(?=\s)/u, () => { r.oncelik = 'low'; });
  const b = t.replace(/\s+/g, ' ').trim(); r.baslik = b && b[0].toLocaleUpperCase('tr') + b.slice(1); return r;
}
const kacis = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), EK = "(?:['’](?:ya|ye|a|e|na|ne))?";
/** "@ren", "@ren kato" ya da yalın ad soyad. Birden çok ya da hiç eşleşmeyen @ad sessizce geçilmez. */
function kisiAl(al, kisiler, r) {
  const l = kisiler.map(k => ({ k, ad: kucuk(k.ad.normalize('NFC').replace(/\s+/g, ' ').trim()) })).filter(x => x.ad), tam = m => l.filter(x => x.ad === m).length === 1;
  for (const x of [...l].sort((a, b) => b.ad.length - a.ad.length)) if (x.ad.includes(' ') && tam(x.ad) && al(new RegExp(`\\s@?${kacis(x.ad)}${EK}(?=\\s)`, 'u'), () => { r.kisi = x.k; })) return;
  al(/\s@([\p{L}\d.-]+)(?:['’][\p{L}]+)?(?=\s)/u, m => {
    const u = l.filter(x => x.ad.split(' ').some(p => p === m[1])), y = u.length ? u : l.filter(x => x.ad.split(' ').some(p => p.startsWith(m[1])));
    if (y.length === 1) r.kisi = y[0].k; else r.hata = y.length ? `“@${m[1]}” birden çok kişiyle eşleşiyor; adını ve soyadını yazın` : `“@${m[1]}” adında kişi bulunamadı`;
  });
}

const onizle = (yer, v, bugune) => {
  if (!v.trim()) return yer.replaceChildren(); const r = coz(v), et = (ico, m, s = 'etiket') => h('span', { class: s }, ico && simge(ico), m), o = V.ONCELIK.find(x => x[0] === r.oncelik);
  yer.replaceChildren(et('gorevler', r.baslik || '(başlık yok)'), et('takvim', r.tarih || bugune ? V.tr(r.tarih || V.bugun()) : 'Tarih yok'), ...(r.saat ? [et('saat', r.saat)] : []), et(o[2], o[1], 'rozet o-' + o[0]), ...(r.kisi ? [et('kisi', r.kisi.ad)] : []), ...r.etiket.map(e => et('etiket', e)), ...(r.hata ? [h('span', { class: 'hata-yazi' }, r.hata)] : []));
};
async function ekle(g, bugune) {
  const r = coz(g.value), hata = r.hata || (!r.baslik && 'Görev adı yazın') || (r.baslik.length > 160 && 'Görev adı en çok 160 karakter olabilir'); if (hata) { bildir(hata, true); return g.focus(); }
  const ben = S.sec.kisiler.find(k => k.key === S.sec.ben), kime = r.kisi && r.kisi.key !== S.sec.ben ? r.kisi : null, son = r.tarih || (bugune ? V.bugun() : null), id = g.id;
  try {
    const y = await I.olustur({ baslik: r.baslik, kime: kime?.key || null, birim: S.birim || kime?.birim || ben?.birim || null, modul: S.modul || '', son, saat: r.saat || null, oncelik: r.oncelik, etiketler: r.etiket, hizli: true }, '');
    bildir(!son && y.son ? 'Tarih yazılmadığı için son tarih bugün olarak verildi' : `Eklendi: ${r.baslik}${son ? ' · ' + V.tr(son) : ''}${r.saat ? ' ' + r.saat : ''}${kime ? ' · ' + kime.ad : ''}`);
    taslak[id] = ''; const e = document.getElementById(id); if (e) { e.value = ''; e.focus(); e.dispatchEvent(new Event('input')); }
  } catch (e) { await I.hataGoster(e); }
}
const taslak = {}; // ekran yeniden çizilince yazılan kaybolmaz
function kutu(id, bugune, yerTutucu, ad) {
  const on = h('div', { class: 'hz-on', id: id + '-on', 'aria-live': 'polite' }), g = h('input', { type: 'text', id, maxlength: '300', autocomplete: 'off', placeholder: yerTutucu, 'aria-label': ad, 'aria-describedby': on.id, value: taslak[id] || '', oninput: e => { taslak[id] = e.target.value; onizle(on, e.target.value, bugune); }, onkeydown: e => { if (e.key === 'Enter') { e.preventDefault(); gonder.click(); } } });
  const gonder = dsDugme('ikinci', 'Ekle', 'arti', () => ekle(g, bugune), { 'data-odak': id + '-ekle' }); onizle(on, g.value, bugune);
  return [h('div', { class: 'satir-ekle' }, simge('arti'), g, gonder), on];
}
export const hizliKutu = () => (['cop', 'arsiv', 'tamam', 'bugun'].includes(S.fil) ? '' : h('section', { class: 'kart hizli', 'aria-label': 'Hızlı ekle' }, kutu('hz', false, 'Hızlı ekle: örn. yarın 10:00 rapor hazırla #Rapor acil', 'Hızlı görev ekle'),
  h('p', { class: 'soluk' }, 'Anladığı sözcükler: bugün, yarın, öbür gün, haftaya, ay sonu, gün adları (cuma…), 28.12 tarih, 10:00 ya da saat 10, acil, kritik, düşük, #etiket, @kişi.')));
export const bugunKutu = () => h('div', { class: 'kart hizli' }, kutu('bugun-yeni', true, 'Bugüne görev ekle: örn. 14:00 stoğu say #Depo acil', 'Bugüne görev ekle'));
