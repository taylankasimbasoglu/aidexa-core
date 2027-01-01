// EXA-137: liste araması (KAR-035). Büyüteç ya da Ctrl + K. Son beş arama yalnız sayfa açıkken tutulur: içinde kişi adı olabilir, tarayıcıya yazılmaz.
import { h, ik, nf } from './temel.js';

const SON = {}, EN_COK = 8;
/* id: metin alanının kimliği · deger: açılıştaki arama · ayar: { ad, degis(metin), kayitlar() → { l: [{ ad, ek, q }], n } } */
export function aramaKutusu(id, deger, { ad, degis, kayitlar, maxlength = 120 }) {
  let son = SON[id] || [];
  const q = h('input', { type: 'text', id, autocomplete: 'off', maxlength, 'aria-label': 'Ara: ' + ad, placeholder: ad + ' ara...' }), panel = h('div', { class: 'arapanel', id: id + '-p', hidden: true });
  const sil = h('button', { type: 'button', class: 'bd', 'aria-label': 'Aramayı temizle', title: 'Aramayı temizle', onclick: () => { yaz(''); kapat(true); } }, ik('carpi')), alan = h('div', { class: 'araalan', hidden: true }, q, sil, h('kbd', null, 'Ctrl + K'));
  const dgm = h('button', { type: 'button', class: 'aradugme', id: id + '-d', 'aria-label': 'Ara', 'aria-expanded': 'false', 'aria-controls': id + '-p', title: 'Ara (Ctrl + K)', onclick: () => panel.hidden ? ac() : kapat(true) }, ik('ara')), kap = h('div', { class: 'arama', role: 'search' }, dgm, alan, panel);
  q.value = deger;
  const yaz = v => { q.value = v; sil.hidden = !v; degis(v); };
  const ekle = () => { const t = q.value.trim(); if (t) SON[id] = son = [t, ...son.filter(x => x !== t)].slice(0, 5); };
  const satir = (simge, ad_, tikla, ek) => h('div', { class: 'arasatir' }, h('button', { type: 'button', class: 'arasec', onclick: tikla }, ik(simge), h('span', null, ad_), ek && h('small', null, ek)));
  const yenile = () => { ciz(); q.focus(); };
  function ciz() {
    const { l, n } = kayitlar(EN_COK);
    panel.replaceChildren(...(son.length ? [h('div', { class: 'arabas' }, h('span', null, 'Son aramalar'), h('button', { type: 'button', class: 'bl', onclick: () => { SON[id] = son = []; yenile(); } }, ik('sil'), 'Tümünü sil')),
      ...son.map(x => { const r = satir('yok', x, () => { yaz(x); yenile(); }); r.append(h('button', { type: 'button', class: 'bd', 'aria-label': `${x} aramasını sil`, onclick: () => { SON[id] = son = son.filter(y => y !== x); yenile(); } }, ik('carpi'))); return r; })] : []),
      h('div', { class: 'arabas' }, h('span', null, 'Eşleşen sonuçlar'), h('span', null, nf(n) + ' kayıt')),
      ...(l.length ? l.map(x => satir('ara', x.ad, () => { yaz(x.q); ekle(); kapat(true); }, x.ek)) : [h('p', null, 'Eşleşen sonuç bulunamadı')]),
      n > l.length ? h('p', null, `İlk ${nf(l.length)} kayıt görünüyor, hepsi tabloda.`) : '', h('div', { class: 'araalt' }, h('span', null, 'Gezinme ', h('span', { role: 'img', 'aria-label': 'yukarı ve aşağı ok' }, ik('okYukari'), ik('okAsagi')), ' · Seçim Enter · Kapat Esc'), h('span', { class: 'cip' }, 'Durum: Açık')));
  }
  /* Arama yazılıyken alan kapanmaz; hangi aramanın uygulandığı hep görünür */
  const gorun = acik => { panel.hidden = !acik; alan.hidden = !acik && !q.value; kap.classList.toggle('acik', !alan.hidden); dgm.setAttribute('aria-expanded', String(acik)); sil.hidden = !q.value; };
  function ac() { ciz(); gorun(true); q.focus(); }
  function kapat(odakla) { gorun(false); if (odakla) dgm.focus(); }
  q.addEventListener('input', () => { yaz(q.value); ciz(); gorun(true); });
  q.addEventListener('click', () => { if (panel.hidden) ac(); });
  kap.addEventListener('keydown', e => {
    if (e.key === 'Tab') setTimeout(() => { if (!kap.contains(document.activeElement)) kap.kapat(); });
    const b = [...panel.querySelectorAll('.arasec')], i = b.indexOf(document.activeElement);
    if (e.key === 'Escape') { e.preventDefault(); kapat(true); }
    else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && !panel.hidden && b.length) { e.preventDefault(); const n = e.key === 'ArrowDown' ? i + 1 : i - 1; n < 0 ? q.focus() : b[Math.min(n, b.length - 1)].focus(); }
    else if (e.key === 'Enter' && e.target === q) { e.preventDefault(); ekle(); kapat(true); }
  });
  gorun(false); dgm.ac = ac; kap.kapat = () => { if (!panel.hidden) kapat(); }; return kap;
}
/* Basma bitince kapanır: basarken kapansa satır kayar, tıklama boşa giderdi */
document.addEventListener('click', e => document.querySelectorAll('.arama').forEach(k => { if (!k.contains(e.target)) k.kapat(); }), true);
document.addEventListener('keydown', e => { const d = (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && document.querySelector('.aradugme'); if (d) { e.preventDefault(); d.click(); } });
