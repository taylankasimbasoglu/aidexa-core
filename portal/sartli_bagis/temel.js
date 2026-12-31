// EXA-137: küçük arayüz yardımcıları, sayı yazımı, kayıt servisi ve ekrandaki veri. Metin her zaman metin olarak yazılır, HTML olarak yorumlanmaz.
export const $ = s => document.querySelector(s);
const SVG = 'http://www.w3.org/2000/svg';
function doldur(e, oz, cocuk) {
  for (const [k, v] of Object.entries(oz || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : String(v));
  }
  e.append(...cocuk.flat(4).filter(c => c != null && c !== false && c !== '').map(c => typeof c === 'number' ? String(c) : c));
  return e;
}
export const h = (ad, oz, ...cocuk) => doldur(document.createElement(ad), oz, cocuk);
export const IK = {
  genel: 'M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z',
  liste: 'M8.5 6H21M8.5 12H21M8.5 18H21M3.5 6h.01M3.5 12h.01M3.5 18h.01',
  ekle: 'M12 5v14M5 12h14',
  ver: 'M3 11l9-8 9 8M5 9.5V21h14V9.5M12 18l-2.8-2.8a1.8 1.8 0 0 1 2.8-2.3 1.8 1.8 0 0 1 2.8 2.3z',
  aileler: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8',
  ayar: 'M4 6h10M18 6h2M4 12h2M10 12h10M4 18h8M16 18h4M16 4v4M8 10v4M14 16v4',
  nakit: 'M2 6h20v12H2zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM5.5 12h.01M18.5 12h.01',
  kart: 'M2 5h20v14H2zM2 10h20M6 15h4',
  rapor: 'M14 2H5v20h14V7zM14 2v5h5M9 12h6M9 16h6',
  tik: 'M5 12.5l4.5 4.5L19 7.5',
  carpi: 'M6 6l12 12M18 6L6 18',
  geri: 'M20 12H5M11 6l-6 6 6 6',
  geriAl: 'M9 14L4 9l5-5M4 9h10.5a5.5 5.5 0 0 1 0 11H11',
  kalem: 'M4 20l1-4.5L16 4.5 19.5 8 8.5 19zM13.5 7L17 10.5',
  kaldir: 'M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19zM5.3 5.3l13.4 13.4',
  yok: 'M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19zM12 7v5l3 2',
  kismen: 'M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19zM12 2.5v19M12 8h8M12 12h9.5M12 16h8',
  tam: 'M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19zM8 12.5l2.8 2.8L16.2 9.5',
  ara: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l5 5',
  sart: 'M3 3h8l10 10-8 8L3 11zM7.5 7.5h.01',
  huni: 'M3 4h18l-7 9v7l-4-2v-5z',
  sirala: 'M8 20V4M4 8l4-4 4 4M16 4v16M12 16l4 4 4-4',
  takvim: 'M4 5h16v16H4zM4 10h16M8 3v4M16 3v4',
  kimlik: 'M2 5h20v14H2zM8 9a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM5 16.5a3 3 0 0 1 6 0M14 10h5M14 14h5',
  kisi: 'M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM4 21a8 8 0 0 1 16 0',
  belge: 'M9 3L7 21M17 3l-2 18M4 8.5h17M3 15.5h17',
  makbuz: 'M5 2v20l2.3-2 2.4 2 2.3-2 2.3 2 2.4-2L19 22V2zM9 8h6M9 12.5h6',
  kalan: 'M3 5h15v4M3 5v14h18V9H3M17 14h.01',
  zincir: 'M3 3h8v8H3zM13 13h8v8h-8zM7 11v6h6M10.5 14.5L13 17l-2.5 2.5',
  aktar: 'M14 2H5v20h14V7zM14 2v5h5M12 10v7M9 14l3 3 3-3',
  hata: 'M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19zM12 7v6M12 16.5h.01',
  bilgi: 'M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19zM12 11v6M12 7h.01',
  sil: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13',
  indir: 'M12 3v12M7 11l5 5 5-5M4 20h16',
  asagi: 'M6 9l6 6 6-6',
};
export const ik = k => { const p = document.createElementNS(SVG, 'path'), s = document.createElementNS(SVG, 'svg'); p.setAttribute('d', IK[k]); s.append(p); return doldur(s, { class: 'i', viewBox: '0 0 24 24', 'aria-hidden': 'true' }, []); };
export const dugme = (sinif, simge, ad, tikla, oz) => h('button', { type: 'button', class: ('ax-dugme ' + sinif).trim(), onclick: tikla, ...oz }, ik(simge), ad);
export const bag = (simge, ad, tikla, oz, sinif = '') => h('button', { type: 'button', class: ('bl ' + sinif).trim(), onclick: tikla, ...oz }, ik(simge), ad);

/* Sayı ve tarih */
const NF = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 2 });
export const nf = n => NF.format(n), tl = n => nf(n) + ' TL', kurus = n => Math.round(n * 100) / 100;
export const gun = s => s ? s.split('-').reverse().join('.') : '';
export const bugun = () => { const d = new Date(), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };
export const kucuk = x => x.toLocaleLowerCase('tr'), buyuk = x => x.trim().toLocaleUpperCase('tr');
export const sirala = (a, b) => typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b), 'tr', { numeric: true });
/* 2.500, 2500, 2500,50 ve 2500.50 yazımlarını kabul eder */
export function sayi(s) {
  const t = String(s || '').replace(/\s|TL/gi, '');
  if (/^\d+\.\d{1,2}$/.test(t)) return Number(t);
  return /^(\d+|\d{1,3}(\.\d{3})+)(,\d{1,2})?$/.test(t) ? Number(t.replace(/\./g, '').replace(',', '.')) : NaN;
}

/* Veri. K: sunucudaki kayıtlar */
export const K = { yaz: false, neden: '', sutun: {}, sart: new Map(), bagis: new Map(), cikis: new Map() };
let grup = null;
const gruplar = () => { if (!grup) { grup = new Map(); for (const c of K.cikis.values()) { const l = grup.get(c.bagis); if (l) l.push(c); else grup.set(c.bagis, [c]); } for (const l of grup.values()) l.sort((a, b) => a.tarih.localeCompare(b.tarih) || sirala(a.makbuz, b.makbuz)); } return grup; };
export const cikislar = b => gruplar().get(b.id) || [];
export const verilen = (b, haric) => kurus(cikislar(b).reduce((t, c) => c.id === haric ? t : t + c.miktar, 0));
export const kalan = (b, haric) => kurus(b.miktar - verilen(b, haric));
export const durum = b => { const k = kalan(b); return k <= 0 ? 'tam' : k < b.miktar ? 'kismen' : 'yok'; };
export const DUR = { yok: 'Verilmedi', kismen: 'Kısmen verildi', tam: 'Tamamı verildi' };
export const yaz = (b, n) => b.tur === 'kart' ? nf(n) + ' kart' : tl(n);
export const alinan = b => b.tur === 'kart' ? nf(b.miktar) + ' × ' + tl(b.birim) : tl(b.miktar);
export const sartAd = i => (K.sart.get(i) || { ad: '' }).ad;
export const sartlar = () => [...K.sart.values()].sort((a, b) => sirala(a.ad, b.ad));

/* Kayıt servisi */
const UC = '/panel/people-v1/sartli-bagis';
let csrf = '';
export class Hata extends Error { constructor(m, kod, alan) { super(m); this.kod = kod; this.alan = alan; } }
async function iste(yol, yontem = 'GET', govde, dosya) {
  if (govde && !csrf) csrf = (await iste('/portal-v127/context')).csrf;
  let r, d = null;
  try { r = await fetch(yol, { method: yontem, credentials: 'same-origin', cache: 'no-store', headers: govde ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {}, body: govde && JSON.stringify(govde) }); } catch { throw new Hata('Bağlantı kurulamadı.', 0); }
  if (r.ok && dosya) return r;
  try { d = await r.json(); } catch { /* gövdesiz yanıt */ }
  if (!r.ok || !d) throw new Hata(r.status === 401 ? 'Oturumun kapandı. Yeniden giriş yap.' : (d && d.error) || (r.status === 403 ? 'Bu işlem için yetkin yok.' : 'Kayıt servisi yanıt vermedi.'), r.status, d && d.code);
  return d;
}
const TABLO = ['sart', 'bagis', 'cikis'];
export async function yukle() {
  const d = await iste(UC); K.yaz = d.yaz; K.neden = d.neden; K.sutun = d.sutun; for (const t of TABLO) K[t] = new Map(d[t].map(r => [r.id, r])); grup = null;
}
/* Yazma: islem kimliği bağlantı koparsa yapılan tekrar denemede aynı kalır, kayıt iki kez yazılmaz. Başkası değiştirdiyse güncel kayıtlar alınır. */
async function yazdir(yol, yontem, govde) {
  const istek = { islem: crypto.randomUUID(), ...govde }; let d;
  for (let n = 0; ; n++) {
    try { d = await iste(UC + yol, yontem, istek); break; } catch (e) {
      if (e.kod === 0 && n < 1) continue;
      if ([400, 404, 409].includes(e.kod)) { try { await yukle(); } catch { /* eldeki kayıtlar kalır */ } }
      throw e;
    }
  }
  for (const t of TABLO) { for (const r of d.degisen[t]) K[t].set(r.id, r); for (const i of d.silinen[t]) K[t].delete(i); }
  grup = null;
  // Başkasının yeni eklediği bağış ya da şarta bağlı kayıt geldiyse hepsi yeniden alınır
  if (d.degisen.cikis.some(c => !K.bagis.has(c.bagis)) || d.degisen.bagis.some(b => !K.sart.has(b.sart))) try { await yukle(); } catch { /* eldeki kayıtlar kalır */ }
  return d.islem;
}
export const kaydet = (tablo, id, govde) => { const e = id && K[tablo].get(id), yeni = id || crypto.randomUUID(); return yazdir(`/${tablo}/${yeni}`, 'PUT', { version: e ? e.version : null, ...govde }).then(islem => ({ islem, id: yeni })); };
export const sil = (tablo, r) => yazdir(`/${tablo}/${r.id}`, 'DELETE', { version: r.version });
export const geriAl = islem => yazdir('/geri-al', 'POST', { geri: islem });
export const denetle = (tur, paket) => iste(UC + '/aktar/denetle', 'POST', { tur, paket });
export const aktar = (tur, paket, uygun) => yazdir('/aktar', 'POST', { tur, paket, uygun });
/* Dosya indirme: ad sunucudan gelir */
export async function indir(yol, govde) {
  const r = await iste(UC + yol, govde ? 'POST' : 'GET', govde, true), c = r.headers.get('Content-Disposition') || '', m = /filename\*=UTF-8''([^;]+)/.exec(c) || /filename="?([^";]+)/.exec(c);
  const u = URL.createObjectURL(await r.blob()), a = h('a', { href: u, download: m ? decodeURIComponent(m[1]) : 'rapor' });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000);
}
