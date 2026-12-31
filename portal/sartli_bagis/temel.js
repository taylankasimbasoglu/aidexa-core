// EXA-137: küçük arayüz yardımcıları, sayı yazımı, kayıt servisi ve ekrandaki veri. Metin her zaman metin olarak yazılır, HTML olarak yorumlanmaz.
import { SIMGE } from './simge.js';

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
const okuyucu = new DOMParser(), cizim = {};
/* Kütüphanedeki çizim bir kez okunur, sonra kopyası kullanılır */
export const ik = k => {
  cizim[k] ||= okuyucu.parseFromString(`<svg xmlns="${SVG}" class="i" viewBox="0 0 24 24" aria-hidden="true">${SIMGE[k][1]}</svg>`, 'image/svg+xml').documentElement;
  return document.importNode(cizim[k], true);
};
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
