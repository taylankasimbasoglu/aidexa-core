/* EXA-16: küçük arayüz yardımcıları ve kayıt servisi. Ekran metni şablonla hazırlanır, tarayıcının ayrıştırıcısıyla düğüme çevrilir; kullanıcı metni her zaman
   esc() ile geçer. Düğmeler data-a (işlem) ve data-v (değer) taşır: satır içi betik ve stil yoktur (CSP). */
'use strict';
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const tar = t => t ? t.split('-').reverse().join('.') : '';
const harf = a => a.split(' ').filter(Boolean).map(x => x[0]).slice(0, 2).join('').toLocaleUpperCase('tr');
/* Renkli simge: renkli-simge.js (KAR-053, KAR-063). Çizgi simge: simge.js. */
const R = ad => window.AidexaRenkliSimge.svg(ad);
const C = (ad, c = 'i16') => `<svg class="${c}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${SIMGE[ad][0].startsWith('ui/') ? 1.65 : 2}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${SIMGE[ad][1]}</svg>`;

function parca(html) {
  const k = document.importNode(new DOMParser().parseFromString('<template>' + html + '</template>', 'text/html').querySelector('template').content, true);
  k.querySelectorAll('script,style,link,meta,base,iframe,object,embed').forEach(e => e.remove());
  k.querySelectorAll('*').forEach(e => { for (const { name: n } of [...e.attributes]) if (n.startsWith('on') || n === 'style' || /^(href|src|action|formaction|xlink:href)$/.test(n)) e.removeAttribute(n); });
  return k;
}
const koy = (e, html) => e.replaceChildren(parca(html));

/* ---- kayıt servisi */
const UC = '/panel/people-v1/dokumantasyon';
let D = null, csrf = '', mesgul = false;
async function iste(yol, govde) {
  if (govde && !csrf) csrf = (await iste('/portal-v127/context')).csrf;
  let r, d = null;
  try { r = await fetch(yol, { method: govde ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store', headers: govde ? { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf } : {}, body: govde && JSON.stringify(govde) }); }
  catch { throw Object.assign(new Error('Bağlantı kurulamadı. İnternet bağlantınızı kontrol edip yeniden deneyin.'), { kod: 0 }); }
  try { d = await r.json(); } catch { /* gövdesiz yanıt */ }
  if (!r.ok || !d) throw Object.assign(new Error(r.status === 401 ? 'Oturumunuz kapandı. Sayfayı yenileyip yeniden giriş yapın.' : (d && d.error) || (r.status === 403 ? 'Bu işlem için yetkiniz yok.' : 'Kayıt servisi yanıt vermedi. Biraz sonra yeniden deneyin.')), { kod: r.status });
  return d;
}
const acikBelge = () => S.ekran === 'dokuman' && S.dok ? S.dok : 0;
async function yenile() { D = await iste(UC + (acikBelge() ? '?dokuman=' + acikBelge() : '')); }
/* Sürümün dosyası. islem: gor | indir; sunucu ikisini de hareketlere yazar. */
async function dosyaAl(no, islem) {
  let r; try { r = await fetch(`${UC}/dosya/${no}?islem=${islem}`, { credentials: 'same-origin', cache: 'no-store' }); if (r.ok) { const b = await r.blob(), h = r.headers.get('Content-Disposition') || '', m = /filename\*=UTF-8''([^;]+)/.exec(h), n = /filename="?([^";]+)/.exec(h); b.ad = m ? decodeURIComponent(m[1]) : n ? n[1] : 'dokuman'; return b; } } catch { throw new Error('Dosya alınamadı. İnternet bağlantınızı kontrol edip yeniden deneyin.'); }
  let d = null; try { d = await r.json(); } catch { /* gövdesiz yanıt */ } throw new Error(r.status === 401 ? 'Oturumunuz kapandı. Sayfayı yenileyip yeniden giriş yapın.' : (d && d.error) || 'Dosya alınamadı. Biraz sonra yeniden deneyin.');
}
/* Bütün yazmalar buradan geçer. Başarılıysa ekran sunucunun son hâliyle çizilir ve '' döner; olmazsa nedeni döner.
   İşlem kimliği, bağlantı koparsa yapılan tekrar denemede aynı kalır; kayıt iki kez yazılmaz. */
async function yap(tur, veri, simge) {
  if (mesgul) return 'Önceki işlem sürüyor, biraz bekleyin.';
  mesgul = true; document.body.classList.add('mesgul');
  const g = { islem: crypto.randomUUID(), tur, ...(acikBelge() ? { acik: acikBelge() } : {}), ...veri };
  try {
    let d;
    for (let n = 0; ; n++) { try { d = await iste(UC + '/islem', g); break; } catch (e) { if (e.kod || n) throw e; } }
    D = d.durum; kapat(); if (d.dokuman) belgeYerles(d.dokuman); else if (acikBelge() && !D.dokuman) git('onay'); else ciz(); tost(d.mesaj, simge); return '';
  } catch (e) {
    if (e.kod === undefined) throw e;
    if ([403, 404, 409].includes(e.kod)) { try { await yenile(); ciz(); } catch { /* eldeki kayıtlar kalır */ } }
    return e.message;
  } finally { mesgul = false; document.body.classList.remove('mesgul'); }
}

/* ---- bildirim çubuğu ve pencere */
function tost(m, s = 'arsiv-onay') { koy($('bildir'), `<div class="tost">${R(s)}<span>${esc(m)}</span></div>`); clearTimeout(tost.h); tost.h = setTimeout(() => $('bildir').replaceChildren(), 4200); }
const P = () => document.querySelector('dialog[open]');
function kapat() { P()?.close(); }
function pencere(baslik, icerik, dugmeler, sinif = '') {
  kapat(); const once = document.activeElement, p = document.createElement('dialog'); p.className = ('ax-pencere ' + sinif).trim(); p.setAttribute('aria-labelledby', 'pb');
  koy(p, `<div class="ax-pencere-bas"><h3 id="pb">${baslik}</h3></div>${icerik}<p id="hata" class="ax-hata" role="alert"></p><div class="alt">${dug(sinif ? 'Kapat' : 'Vazgeç', 'close', 'kapat')}${dugmeler}</div>`);
  p.addEventListener('close', () => { p.remove(); if (once && once.isConnected) once.focus(); }); document.body.append(p); p.showModal(); (p.querySelector('input:not([type=checkbox]),select,textarea') || p).focus(); return p;
}
const al = ad => { const e = P().querySelector(`[name="${CSS.escape(ad)}"]`); return e.type === 'checkbox' ? e.checked : e.value.trim(); };
const secili = ad => [...P().querySelectorAll(`[name="${ad}"]:checked`)].map(x => x.value);
const hata = m => { const e = $('hata'); if (e) { e.textContent = m; if (m) e.scrollIntoView({ block: 'nearest' }); } else if (m) tost(m, 'arsiv-geciken'); };

/* ---- ortak parçalar */
const dug = (y, i, a, v = '', t = '') => `<button type="button" class="ax-dugme ${t}" data-a="${a}" data-v="${esc(v)}">${C(i)}${esc(y)}</button>`;
const bas = (s, h, p, d = '') => `<div class="bas">${s}<div><h1>${h}</h1><p>${p}</p></div><div class="dz">${d}</div></div>`;
const bos = (s, b, p, d = '') => `<div class="bos">${R(s)}<b>${b}</b><p>${p}</p>${d}</div>`;
const kart = (h, ic, sag = '') => `<section class="ax-kart"><div class="ax-kart-bas"><h3>${h}</h3>${sag}</div>${ic}</section>`;
const alan = (e, ic, c = '') => `<label class="ax-alan ${c}"><span class="ax-etiket">${e}</span>${ic}</label>`;
const sec = (n, L, v, ek = '') => `<span class="ax-acilir"><select class="ax-kutu" name="${esc(n)}" ${ek}>${L.map(x => { const [a, b] = Array.isArray(x) ? x : [x, x]; return `<option value="${esc(a)}" ${String(a) === String(v) ? 'selected' : ''}>${esc(b)}</option>`; }).join('')}</select>${C('chevron-expand')}</span>`;
const met = (n, v = '', en = 120) => `<input class="ax-kutu" name="${n}" type="text" maxlength="${en}" value="${esc(v)}" autocomplete="off">`;
const yazi = n => `<textarea class="ax-kutu" name="${n}" maxlength="1000"></textarea>`;
const kutu = (n, y, c, v = '') => `<label><input type="checkbox" name="${n}" value="${esc(v)}" ${c ? 'checked' : ''}>${esc(y)}</label>`;
const unvanli = k => k.ad + (k.unvan ? ', ' + k.unvan : '');
