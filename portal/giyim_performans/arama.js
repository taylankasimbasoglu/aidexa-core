// EXA-130: arama (KAR-035). Büyüteç ya da Ctrl + K; son beş arama yalnız bu tarayıcıda tutulur.
import { $, h, ik, tam, aralik, K, G, Y, H, yilNo } from './temel.js';
import { SAYFA } from './ekranlar.js';

const ANAHTAR = 'aidexa-giyim-performans-arama', kucuk = x => x.toLocaleLowerCase('tr');
export function aramaKur(is) {
  const kap = $('#arama'), dgm = $('#aradugme'), q = $('#q'), sp = $('#arapanel'); let son = [], bulunan = [];
  try { const l = JSON.parse(localStorage.getItem(ANAHTAR)); if (Array.isArray(l)) son = l.filter(x => typeof x === 'string').slice(0, 5); } catch { /* geçmiş yok */ }
  const sakla = () => { try { localStorage.setItem(ANAHTAR, JSON.stringify(son)); } catch { /* geçmiş yalnız bu sayfada kalır */ } };
  function kayitlar() {
    const l = Object.entries(SAYFA).map(([k, ad]) => ({ ad, tur: 'Ekran', is: () => is.git(k) })), Yl = Y();
    if (K.yaz) { if (Yl) l.push({ ad: 'Tatil ekle', tur: 'Komut', ik: 'arti', is: () => { is.git('tatil'); $('#kapali-a').focus(); } }); l.push({ ad: 'Yeni takip yılı aç', tur: 'Komut', ik: 'arti', is: () => { is.git('yillar'); $('#yilform').scrollIntoView({ block: 'center' }); $('#yg').focus(); } }); }
    const temel = l.length; if (!Yl) return { l, temel };
    const s = H(G.yil), y = G.yil;
    s.aylar.forEach(a => { l.push({ ad: `${a.ad} ${y} bilgi girişi`, tur: 'Ay', is: () => is.git('giris', a.no) }, { ad: `${a.ad} ${y} haftalık hareketleri`, tur: 'Ay', is: () => is.git('hafta', a.no) }); a.haftalar.forEach(w => l.push({ ad: `${a.ad} ${y} ${w.no}. hafta (${aralik(w)})`, tur: 'Hafta', is: () => { is.git('giris', a.no); document.getElementById('g-' + w.kod).focus(); } })); });
    const gun = (t, ad) => l.push({ ad: `${ad}, ${tam(t)}`, tur: 'Tatil', is: () => { is.git('tatil'); const e = document.querySelectorAll(`[data-t="${t}"]`); e.forEach(x => x.classList.add('bulundu')); if (e[0]) e[0].scrollIntoView({ block: 'center' }); } });
    Object.entries(s.res).filter(([t]) => t.startsWith(y)).sort().forEach(([t, x]) => gun(t, x.ad)); Yl.kapali.forEach(k => gun(k.t, k.ad));
    yilNo().forEach(k => l.push({ ad: `${k} takip yılına geç`, tur: 'Yıl', is: () => is.yil(k, null, 'panel') }));
    return { l, temel };
  }
  const satir = (simge, ad, is_, ek) => h('div', { class: 'arasatir' }, h('button', { type: 'button', class: 'arasec', onclick: is_ }, ik(simge), h('span', null, ad), ek && h('small', null, ek)));
  function ekle() { const t = q.value.trim(); if (t) { son = [t, ...son.filter(x => x !== t)].slice(0, 5); sakla(); } }
  function yenile() { ciz(); q.focus(); }
  function ciz() {
    const k = kucuk(q.value.trim()).split(/\s+/).filter(Boolean), { l, temel } = kayitlar(); bulunan = k.length ? l.filter(x => k.every(p => kucuk(x.ad).includes(p))) : l.slice(0, temel);
    const gecmis = son.length ? [h('div', { class: 'arabas' }, h('span', null, 'Son aramalar'), h('button', { type: 'button', class: 'ax-dugme kucuk', onclick: () => { son = []; sakla(); yenile(); } }, ik('sil'), 'Tümünü sil')),
      ...son.map((x, i) => { const r = satir('saat', x, () => { q.value = x; yenile(); }); r.append(h('button', { type: 'button', class: 'bd', 'aria-label': `${x} aramasını sil`, onclick: () => { son = son.filter((_, n) => n !== i); sakla(); yenile(); } }, ik('kapat'))); return r; })] : [];
    sp.replaceChildren(...gecmis, h('div', { class: 'arabas' }, h('span', null, 'Eşleşen sonuçlar'), h('span', null, bulunan.length + ' kayıt')),
      ...(bulunan.length ? bulunan.map(x => satir(x.ik || 'ara', x.ad, () => { ekle(); kapat(); x.is(); }, x.tur)) : [h('p', { class: 'soluk' }, 'Eşleşen sonuç bulunamadı')]),
      h('div', { class: 'araalt' }, h('span', { class: 'tuslar' }, 'Gezinme ', ik('yukari'), ik('asagi'), ' · Seçim Enter · Kapat Esc'), h('span', { class: 'cip' }, 'Durum: Açık')));
  }
  function ac() { $('#ipucu').hidden = true; kap.classList.add('acik'); dgm.setAttribute('aria-expanded', 'true'); $('#araalan').hidden = sp.hidden = false; ciz(); q.focus(); }
  function kapat(odakla) { kap.classList.remove('acik'); dgm.setAttribute('aria-expanded', 'false'); q.value = ''; $('#araalan').hidden = sp.hidden = true; if (odakla) dgm.focus(); }
  dgm.addEventListener('click', () => sp.hidden ? ac() : kapat(true));
  q.addEventListener('input', () => { sp.hidden = false; ciz(); });
  kap.addEventListener('keydown', e => {
    const b = [...sp.querySelectorAll('.arasec')], i = b.indexOf(document.activeElement);
    if (e.key === 'Escape') { e.preventDefault(); kapat(true); }
    else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && !sp.hidden && b.length) { e.preventDefault(); const n = e.key === 'ArrowDown' ? i + 1 : i - 1; n < 0 ? q.focus() : b[Math.min(n, b.length - 1)].focus(); }
    else if (e.key === 'Enter' && e.target === q) { e.preventDefault(); ekle(); ciz(); }
  });
  document.addEventListener('pointerdown', e => { if (!sp.hidden && !kap.contains(e.target)) kapat(); });
  document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !$('#pencere').open) { e.preventDefault(); sp.hidden ? ac() : kapat(true); } });
  return ac;
}
