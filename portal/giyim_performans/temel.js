// EXA-130: küçük arayüz yardımcıları ve kayıt servisi. Metin her zaman metin olarak yazılır, HTML olarak yorumlanmaz.
import { AY, hesapla } from './motor.js';

export const $ = s => document.querySelector(s);
const SVG = 'http://www.w3.org/2000/svg';
function doldur(e, oz, cocuk) {
  for (const [k, v] of Object.entries(oz || {})) {
    if (v == null || v === false) continue;
    if (k === 'stil') for (const [a, b] of Object.entries(v)) e.style.setProperty(a, b);
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? '' : String(v));
  }
  e.append(...cocuk.flat(4).filter(c => c != null && c !== false && c !== '').map(c => typeof c === 'number' ? String(c) : c));
  return e;
}
export const h = (ad, oz, ...cocuk) => doldur(document.createElement(ad), oz, cocuk);
export const s = (ad, oz, ...cocuk) => doldur(document.createElementNS(SVG, ad), oz, cocuk);

const CIZIM = { yukari: 'M12 19V5M6 11l6-6 6 6', asagi: 'M12 5v14M6 13l6 6 6-6', arti: 'M12 5v14M5 12h14', onay: 'M5 12l5 5L20 7', kalem: 'M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4', sil: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13', kapat: 'M6 6l12 12M18 6L6 18', liste: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01',
  saat: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M12 7v5l3 2', uyari: 'M12 3l10 18H2zM12 10v5M12 18v.5', ok: 'M5 12h14M13 6l6 6-6 6', huni: 'M3 5h18l-7 8v6l-4-2v-4z', sirala: 'M8 19V5M4 9l4-4 4 4M16 5v14M12 15l4 4 4-4', asagi: 'M6 9l6 6 6-6',
  ara: 'M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14M20 20l-4-4', geri: 'M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5',
  panel: 'M4 20V10M10 20V4M16 20v-7M22 20H2', giris: 'M4 20h4L19 9l-4-4L4 16v4zM13 7l4 4', hafta: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4M8 14h3M8 17h6', tatil: 'M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8M12 3v2M12 19v2M3 12h2M19 12h2M6 6l1 1M17 17l1 1M18 6l-1 1M7 17l-1 1', yillar: 'M12 3l9 5-9 5-9-5zM3 13l9 5 9-5', ayarlar: 'M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h0a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h0a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v0a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z' };
export const ik = k => s('svg', { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' }, s('path', { d: CIZIM[k] }));
export const dugme = (sinif, simge, ad, oz) => h('button', { type: 'button', class: ('ax-dugme ' + sinif).trim(), ...oz }, ik(simge), ad);

export const say = n => Math.round(n).toLocaleString('tr-TR');
export const isaret = n => n > 0 ? '+' + say(n) : n < 0 ? '−' + say(-n) : '0';
const kisa = t => Number(t.slice(8)) + ' ' + AY[Number(t.slice(5, 7)) - 1];
export const tam = t => `${kisa(t)} ${t.slice(0, 4)}`;
export const aralik = w => w.bas === w.bit ? kisa(w.bas) : w.bas.slice(5, 7) === w.bit.slice(5, 7) ? `${Number(w.bas.slice(8))}–${kisa(w.bit)}` : `${kisa(w.bas)} – ${kisa(w.bit)}`;

/* Ekran durumu. K: sunucudaki kayıtlar, G: görünüm */
export const K = { yillar: {}, yaz: false, neden: '', renk: { hedef: '#1d63ed', verilen: '#c2410c', version: 1 } };
function boya() { const e = document.documentElement.style; e.setProperty('--grafik-1', K.renk.hedef); e.setProperty('--grafik-2', K.renk.verilen); }
export const G = { yil: 0, ay: 0, sayfa: 'panel', aySuz: '', duz: null, hatali: new Set() };
export const yilNo = () => Object.keys(K.yillar).map(Number).sort((a, b) => a - b);
export const Y = () => K.yillar[G.yil];
/* Her yıl kendi içinde hesaplanır; önceki yılın açığı devretmez (GYP-K08). */
export const H = yil => hesapla({ ...K.yillar[yil], manuel: K.yillar[yil].kapali });

/* Kayıt servisi */
const UC = '/panel/people-v1/giyim-performans';
let csrf = '';
export class Hata extends Error { constructor(m, kod) { super(m); this.kod = kod; } }
async function iste(yol, yontem = 'GET', govde) {
  if (govde && !csrf) csrf = (await iste('/portal-v127/context')).csrf;
  let r, d = null;
  try { r = await fetch(yol, { method: yontem, credentials: 'same-origin', cache: 'no-store', headers: govde ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {}, body: govde && JSON.stringify(govde) }); } catch { throw new Hata('Bağlantı kurulamadı.', 0); }
  try { d = await r.json(); } catch { /* gövdesiz yanıt */ }
  if (!r.ok || !d) throw new Hata(r.status === 401 ? 'Oturumunuz kapandı. Yeniden giriş yapın.' : (d && d.error) || (r.status === 403 ? 'Bu işlem için yetkiniz yok.' : 'Kayıt servisi yanıt vermedi.'), r.status);
  return d;
}
export async function yukle() {
  const d = await iste(UC); K.yaz = d.yaz; K.neden = d.neden; K.renk = d.renk; boya(); K.yillar = {};
  for (const y of d.yillar) K.yillar[y.yil] = y;
}
export async function haftaYaz(kod, adet) {
  const g = K.yillar[kod.slice(0, 4)].giris, r = await iste(`${UC}/hafta/${kod}`, 'PUT', { eski: g[kod] ?? null, adet });
  if (r.adet === null) delete g[kod]; else g[kod] = r.adet;
}
export async function tatilYaz(y, resmi, kapali) { const r = await iste(`${UC}/yil/${y.yil}/tatil`, 'PUT', { version: y.version, resmi, kapali }); Object.assign(y, { resmi, kapali, version: r.version }); }
export async function ayarYaz(y, yeni) { const d = { hedef: y.hedef, arefe: y.arefe, ...yeni }, r = await iste(`${UC}/yil/${y.yil}`, 'PATCH', { version: y.version, ...d }); Object.assign(y, d, { version: r.version }); }
export async function renkYaz(yeni) { const d = { hedef: K.renk.hedef, verilen: K.renk.verilen, ...yeni }, r = await iste(`${UC}/renk`, 'PUT', { version: K.renk.version, ...d }); K.renk = { ...d, version: r.version }; boya(); }
export async function yilAc(yil, d) { const r = await iste(`${UC}/yil/${yil}`, 'PUT', d); K.yillar[yil] = { yil, ...d, resmi: null, kapali: [], giris: {}, version: r.version }; }

/* Bildirim (K-5: 8 sn, K-13: sağ üst) ve pencere */
let z; export function bildir(m, kotu) { const e = $('#bildirim'); e.textContent = m; e.classList.toggle('kotu', !!kotu); e.hidden = false; clearTimeout(z); z = setTimeout(() => { e.hidden = true; }, 8000); }
export function pencere(baslik, ic, dugmeler) {
  const p = $('#pencere');
  p.replaceChildren(h('form', { method: 'dialog' }, h('div', { class: 'ax-pencere-bas' }, h('h3', { id: 'pb' }, baslik), h('button', { class: 'ax-kapat', value: '', 'aria-label': 'Kapat' }, ik('kapat'))), ic, h('div', { class: 'ax-pencere-alt' }, dugmeler)));
  p.returnValue = ''; p.showModal(); return new Promise(c => p.addEventListener('close', () => c(p.returnValue), { once: true }));
}
export const pd = (sinif, simge, ad, value, oz) => h('button', { class: 'ax-dugme ' + sinif, value, ...oz }, ik(simge), ad);
export const sor = (baslik, metin, eylem) => pencere(baslik, h('p', null, metin), [pd('', 'kapat', 'Vazgeç', '', { autofocus: true }), pd('sil', 'sil', eylem, 'evet')]).then(v => v === 'evet');
