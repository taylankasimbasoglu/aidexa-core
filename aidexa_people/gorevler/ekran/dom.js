// Görevler ekranının küçük arayüz yardımcıları. Metin her zaman metin olarak yazılır (HTML olarak yorumlanmaz).
import { simge } from './simge.js';

export function h(ad, oz = {}, ...cocuk) {
  const e = document.createElement(ad);
  for (const [k, v] of Object.entries(oz || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k.startsWith('--')) e.style.setProperty(k, v);
    else if (k === 'class') e.className = v;
    else if (k === 'checked' || k === 'hidden' || k === 'disabled') e[k] = !!v;
    else if (k !== 'value') e.setAttribute(k, v === true ? '' : String(v));
  }
  e.append(...cocuk.flat(4).filter(c => c != null && c !== false));
  if (oz && oz.value != null) e.value = oz.value;
  return e;
}

export const dugme = (sinif, ad, ico, onclick, oz = {}) => h('button', { type: 'button', class: sinif, onclick, ...oz }, ico && simge(ico), ad);
// Yalnız simgeli düğme: adı hem ipucu hem erişilebilir addır.
export const simgeDugme = (ad, ico, onclick, sinif = '', oz = {}) => h('button', { type: 'button', class: ('sd ' + sinif).trim(), 'aria-label': ad, title: ad, onclick, ...oz }, simge(ico));

// Design System düğmeleri (KAR-054): ana mavi, ikinci beyaz ve mavi çerçeve, sil kırmızı.
export function dsDugme(tur, ad, ico, onclick, oz = {}) {
  const { class: ek = '', ...kalan } = oz, sinif = { ana: 'btn-primary', ikinci: 'btn-secondary', sil: 'btn-danger' }[tur];
  const b = h('button', { type: 'button', class: `ui-btn ${sinif} dg ${ek}`.trim(), ...kalan }, ico && simge(ico, 'ui-ico'), ad);
  if (onclick) b.addEventListener('click', e => window.AidexaUI.guard(b, async () => onclick(e)));
  return b;
}

// GRV-K20 seçim sekmesi. liste: [değer, ad, {simge, sayi, renk}]
export function sekmeler(ad, liste, secili, sec, odak) {
  const kap = h('div', { class: 'seg', role: 'tablist', 'aria-label': ad });
  liste.forEach(([v, metin, ek = {}]) => {
    const on = v === secili;
    kap.append(h('button', { type: 'button', role: 'tab', class: on ? 'on' : '', 'aria-selected': String(on), tabindex: on ? '0' : '-1', 'data-odak': `${odak}-${v}`, onclick: () => sec(v) },
      ek.simge && simge(ek.simge), ek.renk && h('i', { class: 'benek', '--c': ek.renk }), metin, ek.sayi != null && h('span', { class: 'say' }, String(ek.sayi))));
  });
  if (!kap.querySelector('.on')) kap.firstElementChild?.setAttribute('tabindex', '0');
  kap.addEventListener('keydown', e => {
    const n = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key], l = [...kap.children], i = l.indexOf(document.activeElement);
    if (i < 0 || (!n && e.key !== 'Home' && e.key !== 'End')) return;
    e.preventDefault(); const y = e.key === 'Home' ? l[0] : e.key === 'End' ? l.at(-1) : l[(i + n + l.length) % l.length];
    y.focus(); y.click();
  });
  return kap;
}

// Yeniden çizimde odak, imleç ve kaydırma yeri korunur. Öğe id ya da data-odak ile tanınır.
const aranabilir = e => e.closest?.('.ss')?.querySelector('select[data-odak]');
const kimlik = e => e && (e.classList.contains('ss-trigger') && aranabilir(e) ? kimlik(aranabilir(e)) : e.id ? '#' + CSS.escape(e.id) : e.dataset?.odak ? `[data-odak="${CSS.escape(e.dataset.odak)}"]` : '');
export function koru(kok, ciz) {
  const a = kok.contains(document.activeElement) ? document.activeElement : null, k = kimlik(a);
  let imlec = null; try { imlec = a && [a.selectionStart, a.selectionEnd]; } catch { /* seçimi olmayan alan */ }
  const kay = [...kok.querySelectorAll('[data-kay]')].map(e => [e.dataset.kay, e.scrollLeft, e.scrollTop]);
  ciz();
  for (const [ad, x, y] of kay) { const e = kok.querySelector(`[data-kay="${ad}"]`); if (e) { e.scrollLeft = x; e.scrollTop = y; } }
  window.AidexaSelect?.sweep();
  let y = k && kok.querySelector(k); if (y?.tagName === 'SELECT') y = y.closest('.ss')?.querySelector('.ss-trigger') || y;
  if (!y || y === document.activeElement) return;
  y.focus({ preventScroll: true });
  try { if (imlec && imlec[0] != null) y.setSelectionRange(...imlec); } catch { /* yok */ }
}

// Açık pencere varsa bildirim ve menü onun içinde durur (üst katman).
export const ust = () => [...document.querySelectorAll('dialog:modal')].at(-1) || document.body; // yana yaslı ya da küçük pencere (KAR-055) sayfayı kilitlemez
// Açık bir form varken ikincisi açılmaz; küçültülmüşse öne gelir.
export const pencereGoster = () => { const d = document.querySelector('dialog.form'); if (d) window.AidexaPencere?.goster(d); return !!d; };
/** Pencere kapanınca içindeki bildirim ve efekt sayfada kalır. */
export function pencereKapat(d) { const k = [...d.querySelectorAll('#bildirim-serit,.efekt')]; d.close(); d.remove(); ust().append(...k); }
let sayac;
export function bildir(metin, hata = false) {
  const kutu = document.getElementById('bildirim-serit') || h('div', { id: 'bildirim-serit' });
  kutu.className = hata ? 'hata' : ''; kutu.setAttribute('role', hata ? 'alert' : 'status');
  ust().append(kutu); kutu.replaceChildren(simge(hata ? 'uyari' : 'tik'), metin); kutu.hidden = false;
  clearTimeout(sayac); sayac = setTimeout(() => { kutu.hidden = true; }, hata ? 6000 : 2600);
}

// Düğmeye bağlı açılır kutu: dışarı tıklama ve Esc kapatır, odak düğmeye döner.
let acik = null;
export const kutuKapat = (odak = false) => { if (acik) acik(odak); };
export function kutuAc(dugme_, icerik, { sinif = '', rol = 'dialog', ad = '' } = {}) {
  const ayni = acik && acik.dugme === dugme_; kutuKapat(); if (ayni) return null;
  const k = h('div', { class: ('acilir ' + sinif).trim(), role: rol, 'aria-label': ad }, icerik), od = kimlik(dugme_), sar = dugme_.closest('dialog') || document.body;
  dugme_.setAttribute('aria-expanded', 'true'); sar.append(k);
  const yerles = () => {
    const d = dugme_.isConnected ? dugme_ : od && document.querySelector(od); if (!d) return;
    const r = d.getBoundingClientRect(), w = k.offsetWidth, y = k.offsetHeight, W = document.documentElement.clientWidth, H = window.innerHeight;
    k.style.setProperty('left', Math.max(8, Math.min(r.left, W - w - 8)) + 'px');
    k.style.setProperty('top', (r.bottom + 6 + y > H - 8 && r.top - 6 - y > 8 ? r.top - 6 - y : Math.max(8, Math.min(r.bottom + 6, H - y - 8))) + 'px');
  };
  const disari = e => { if (!k.contains(e.target) && !dugme_.contains(e.target)) kapat(false); };
  const tus = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); kapat(true); } };
  function kapat(odak) {
    acik = null; k.remove(); document.removeEventListener('pointerdown', disari, true); document.removeEventListener('keydown', tus, true); window.removeEventListener('resize', yerles);
    const d = dugme_.isConnected ? dugme_ : od && document.querySelector(od); d?.setAttribute('aria-expanded', 'false'); if (odak) d?.focus();
  }
  kapat.dugme = dugme_; acik = kapat;
  document.addEventListener('pointerdown', disari, true); document.addEventListener('keydown', tus, true); window.addEventListener('resize', yerles);
  yerles(); k.yerles = yerles; return k;
}

// Menü. öğe: {ad, simge, secili, kapali, not, islem, kal} ya da {baslik} ya da '-'. kal: seçince açık kalır.
export function menuAc(dugme_, ogeler, ad) {
  const govde = h('div', { class: 'menu-govde' }), k = kutuAc(dugme_, govde, { sinif: 'menu', rol: 'menu', ad }); if (!k) return;
  const ciz = () => {
    const i = [...govde.querySelectorAll('button')].indexOf(document.activeElement);
    govde.replaceChildren(...ogeler().map(o => o === '-' ? h('div', { class: 'cizgi', role: 'separator' }) : o.baslik ? h('div', { class: 'mb' }, o.baslik) :
      h('button', { type: 'button', role: o.secili == null ? 'menuitem' : o.kal ? 'menuitemcheckbox' : 'menuitemradio', 'aria-checked': o.secili == null ? null : String(!!o.secili), tabindex: '-1', disabled: o.kapali,
        onclick: () => { if (o.kal) { o.islem(); ciz(); } else { kutuKapat(true); o.islem(); } } },
      h('span', { class: 'mi' }, o.secili ? simge('tik') : o.simge && simge(o.simge)), h('span', {}, o.ad, o.not && h('small', {}, o.not)))));
    const l = [...govde.querySelectorAll('button:not(:disabled)')]; (i >= 0 ? govde.querySelectorAll('button')[i] : l.find(b => b.getAttribute('aria-checked') === 'true') || l[0])?.focus();
  };
  k.addEventListener('keydown', e => {
    const l = [...govde.querySelectorAll('button:not(:disabled)')], i = l.indexOf(document.activeElement);
    if (e.key === 'Tab') { kutuKapat(true); return; }
    const y = { ArrowDown: l[(i + 1) % l.length], ArrowUp: l[(i - 1 + l.length) % l.length], Home: l[0], End: l.at(-1) }[e.key];
    if (y) { e.preventDefault(); y.focus(); }
  });
  ciz(); k.yerles();
}

export function bosDurum(baslik, alt) {
  return h('div', { class: 'bos' }, simge('gelen', 'buyuk'), h('h3', {}, baslik), alt && h('p', {}, alt));
}
